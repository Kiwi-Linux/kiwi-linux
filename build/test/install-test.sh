#!/bin/bash
# End-to-end installer test without a VM for the install itself:
# runs kiwi-install in a privileged container against a loop-device disk
# image, using the ISO as the live medium. Boot the result with test-vm.sh.
#
#   build/test/install-test.sh [--bios] [--fs btrfs|ext4] [--boot grub|systemd-boot]
#                              [--encrypt] [--no-password] [--iso FILE] [--disk out/test/disk.img]
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
FW=uefi FS=btrfs BOOT=grub ENC=false NOPW=false
ISO=$(ls -t "$ROOT"/out/iso/*.iso | head -1)
DISK=$ROOT/out/test/disk.img
while [[ $# -gt 0 ]]; do
    case $1 in
        --bios) FW=bios;; --fs) FS=$2; shift;; --boot) BOOT=$2; shift;;
        --encrypt) ENC=true;; --no-password) NOPW=true;; --iso) ISO=$(realpath "$2"); shift;; --disk) DISK=$2; shift;;
        *) echo "unknown option $1" >&2; exit 2;;
    esac; shift
done
mkdir -p "$(dirname "$DISK")"
rm -f "$DISK"
truncate -s 32G "$DISK"
cat > "$(dirname "$DISK")/install.json" <<JSON
{
  "firmware": "$FW",
  "disk": {"mode": "erase", "device": "@LOOP@", "filesystem": "$FS", "bootloader": "$BOOT",
           "encrypt": $ENC, "passphrase": "kiwi", "efi_nvram": false},
  "locale": "en_GB.UTF-8", "keyboard": {"layout": "gb", "variant": ""},
  "timezone": "Europe/London", "hostname": "kiwi-test",
  "user": {"name": "tester", "fullname": "Test User", "password": "$([[ $NOPW == true ]] || echo kiwi)",
           "no_password": $NOPW, "autologin": true},
  "branch": "testing", "kernel_updates": true, "os_prober": false,
  "medium": "/run/kiwi-medium"
}
JSON
docker run --rm --privileged -v /dev:/dev \
    -v "$ROOT/out:/out:z" -v "$(dirname "$ISO"):/iso:ro,z" \
    -e ISO="/iso/$(basename "$ISO")" -e DISK="/out/test/$(basename "$DISK")" \
    debian:testing bash -c '
set -euo pipefail
apt-get update -qq
# No udev here: with the host /dev mounted, a container udevd would re-apply
# Debian rules (and group ids) to the host device nodes.
printf "#!/bin/sh\nexit 101\n" > /usr/sbin/policy-rc.d; chmod +x /usr/sbin/policy-rc.d
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3 util-linux gdisk parted \
    fdisk dosfstools btrfs-progs e2fsprogs cryptsetup-bin squashfs-tools openssl kmod >/dev/null
dpkg --ignore-depends=udev,cryptsetup -i /out/debs/kiwi-install-core_*.deb >/dev/null
if dpkg -s udev >/dev/null 2>&1; then echo "udev got installed; refusing to continue" >&2; exit 1; fi
mkdir -p /run/kiwi-medium
mount -o loop,ro "$ISO" /run/kiwi-medium
LOOP=$(losetup -f --show -P "$DISK")
# udev would make this link; grub-btrfs needs it on encrypted installs
( while sleep 1; do
      [ -e /dev/mapper/kiwiroot ] || continue
      u=$(blkid -p -o value -s UUID /dev/mapper/kiwiroot || true)
      [ -n "$u" ] && [ ! -e "/dev/disk/by-uuid/$u" ] && ln -s /dev/mapper/kiwiroot "/dev/disk/by-uuid/$u" && echo "$u" >> /tmp/links
  done ) & LINKER=$!
trap "kill $LINKER 2>/dev/null || true; for u in \$(cat /tmp/links 2>/dev/null); do rm -f /dev/disk/by-uuid/\$u; done; umount -R /mnt/kiwi-target 2>/dev/null || true; cryptsetup close kiwiroot 2>/dev/null || true; losetup -d $LOOP || true; umount /run/kiwi-medium || true" EXIT
sed "s#@LOOP@#$LOOP#" /out/test/install.json > /tmp/install.json
kiwi-install validate --config /tmp/install.json
kiwi-install install --config /tmp/install.json
'
echo "Installed to $DISK. Boot it: build/test-vm.sh --disk-image $DISK$([[ $FW == bios ]] && echo ' --bios')"
