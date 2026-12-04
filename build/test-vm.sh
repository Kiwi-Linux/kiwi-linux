#!/bin/bash
# Boot a Kiwi Linux ISO in QEMU/KVM.
#
#   build/test-vm.sh [--bios] [--disk SIZE] [--headless DIR] [ISO]
#
#   --bios          legacy BIOS instead of UEFI (OVMF)
#   --disk SIZE     attach a blank virtio disk (e.g. 40G), kept in out/vm/
#   --disk-image F  boot an installed disk image (raw, or .qcow2) instead of the ISO
#                   (fresh UEFI variables, so it must boot via the fallback path)
#   --headless DIR  no window; serial log + a screenshot every 15 s into DIR
#                   (stops after $KIWI_VM_TIMEOUT seconds, default 300)
#
# ISO defaults to the newest out/iso/*.iso.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
UEFI=1; DISK=""; HEADLESS=""; ISO=""; IMAGE=""
while (($#)); do
    case "$1" in
        --bios) UEFI=0;;
        --disk) DISK=$2; shift;;
        --disk-image) IMAGE=$2; shift;;
        --headless) HEADLESS=$2; shift;;
        *) ISO=$1;;
    esac; shift
done
if [[ -z $IMAGE ]]; then
    [[ -n $ISO ]] || ISO=$(ls -1t "$ROOT"/out/iso/*.iso | head -1)
    [[ -f $ISO ]] || { echo "no ISO found" >&2; exit 1; }
fi

VMDIR=$ROOT/out/vm; mkdir -p "$VMDIR"
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
    accel=(-enable-kvm -cpu host)
else
    echo "warning: /dev/kvm not usable, falling back to slow software emulation" >&2
    accel=(-accel tcg,thread=multi -cpu max)
fi
args=("${accel[@]}" -machine q35 -smp 4 -m 6144
      -device virtio-vga -device virtio-net-pci,netdev=n0 -netdev user,id=n0
      -device qemu-xhci -device usb-tablet)
if [[ -n $IMAGE ]]; then
    fmt=raw; [[ $IMAGE == *.qcow2 ]] && fmt=qcow2
    args+=(-drive "file=$IMAGE,if=virtio,format=$fmt" -boot order=c)
else
    args+=(-cdrom "$ISO" -boot order=dc)
fi

if ((UEFI)); then
    OVMF=/usr/share/edk2/ovmf
    if [[ -n $IMAGE || ! -f $VMDIR/OVMF_VARS.fd ]]; then cp "$OVMF/OVMF_VARS.fd" "$VMDIR/OVMF_VARS.fd"; fi
    args+=(-drive if=pflash,format=raw,readonly=on,file=$OVMF/OVMF_CODE.fd
           -drive if=pflash,format=raw,file=$VMDIR/OVMF_VARS.fd)
fi
if [[ -n $DISK ]]; then
    img=$VMDIR/disk.qcow2
    [[ -f $img ]] || qemu-img create -q -f qcow2 "$img" "$DISK"
    args+=(-drive file=$img,if=virtio,format=qcow2)
fi

if [[ -z $HEADLESS ]]; then
    exec qemu-system-x86_64 "${args[@]}" -display gtk,zoom-to-fit=on
fi

mkdir -p "$HEADLESS"
MON=$HEADLESS/monitor.sock
rm -f "$MON"
qemu-system-x86_64 "${args[@]}" -display none \
    -serial "file:$HEADLESS/serial.log" -monitor "unix:$MON,server,nowait" &
QPID=$!
trap 'kill $QPID 2>/dev/null || true' EXIT
end=$((SECONDS + ${KIWI_VM_TIMEOUT:-300}))
n=0
while kill -0 $QPID 2>/dev/null && ((SECONDS < end)); do
    sleep "${KIWI_VM_INTERVAL:-15}"
    n=$((n + 1))
    f=$(printf '%s/shot-%03d.ppm' "$HEADLESS" "$n")
    echo "screendump $f" | socat - "UNIX-CONNECT:$MON" >/dev/null 2>&1 || true
    [[ -f $f ]] && magick "$f" "${f%.ppm}.png" 2>/dev/null && rm -f "$f"
done
echo "quit" | socat - "UNIX-CONNECT:$MON" >/dev/null 2>&1 || true
echo "screenshots in $HEADLESS"
