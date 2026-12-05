#!/bin/bash
# Runs INSIDE the build container. Build tree lives in /build (a Docker volume,
# so device nodes work and the package cache survives between builds).
set -euo pipefail
BRANCH=${KIWI_BRANCH:-testing}
STAMP=$(date -u +%Y%m%d)
# Release builds pass KIWI_ISO_NAME (e.g. kiwi-linux-14.26.12-amd64); snapshots are dated
EDITION=${KIWI_EDITION:-standard}
ED=; [ "$EDITION" = standard ] || ED=$EDITION-
NAME=${KIWI_ISO_NAME:-kiwi-linux-$ED$BRANCH-$STAMP-amd64}
WORK=/build/work

mkdir -p "$WORK"
cd "$WORK"
# Fresh config every time; keep cache/ between builds.
if [ -d config ]; then lb clean noauto || true; fi
rm -rf config auto
rsync -a /kiwi/config/ "$WORK/config/"
mv config/auto ./auto
# Editions add to the standard config (build/editions/<edition>/config)
if [ "$EDITION" != standard ]; then
    rsync -a "/kiwi/editions/$EDITION/config/" "$WORK/config/"
    if [ "$EDITION" = nvidia ] && [ "${KIWI_KERNEL:-cachyos}" = debian ]; then
        echo linux-headers-amd64 >> config/package-lists/kiwi-nvidia.list.chroot
    fi
    # NVIDIA's driver can drop out of Testing (release-critical bugs). Keep the
    # build working by falling back to Unstable for the NVIDIA packages only: pinned
    # below Testing, so Unstable is used just when Testing has no version at all.
    # Build-time only (.chroot): the image does not keep these sources.
    if [ "$EDITION" = nvidia ] && [ "$BRANCH" = testing ]; then
        mkdir -p config/archives
        echo "deb http://deb.debian.org/debian sid main contrib non-free non-free-firmware" \
            > config/archives/kiwi-nvidia-sid.list.chroot
        cat > config/archives/kiwi-nvidia-sid.pref.chroot <<PREF
Package: nvidia-* libnvidia-* firmware-nvidia-* libcuda1 libnvcuvid1 libnvidia-encode1 libgl1-nvidia-* libegl-nvidia* libgles-nvidia* libglx-nvidia* xserver-xorg-video-nvidia glx-alternative-nvidia glx-diversions
Pin: release n=sid
Pin-Priority: 100

Package: *
Pin: release n=sid
Pin-Priority: -1
PREF
    fi
fi
sed -i "s/\${KIWI_BRANCH:-testing}/$BRANCH/" config/hooks/normal/*.hook.chroot config/hooks/normal/*.hook.binary

# Local Kiwi packages
mkdir -p config/packages.chroot
cp /kiwi/debs/*.deb config/packages.chroot/

# Keep the log even when the build fails
trap 'mkdir -p /out/iso; cp build.log "/out/iso/$NAME.iso.log" 2>/dev/null; chown -R "${HOST_UID:-0}:${HOST_GID:-0}" /out/iso' EXIT

KIWI_BRANCH=$BRANCH KIWI_KERNEL=${KIWI_KERNEL:-cachyos} lb config
rm -f "$WORK"/*.iso
lb build

iso=$(ls -1 "$WORK"/*.iso | head -1)
name=$NAME.iso
mkdir -p /out/iso
cp "$iso" "/out/iso/$name"
(cd /out/iso && sha256sum "$name" > "$name.sha256")
chown -R "${HOST_UID:-0}:${HOST_GID:-0}" /out/iso
echo "ISO: out/iso/$name"
