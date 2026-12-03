#!/bin/bash
# Runs INSIDE the build container. Build tree lives in /build (a Docker volume,
# so device nodes work and the package cache survives between builds).
set -euo pipefail
BRANCH=${KIWI_BRANCH:-testing}
STAMP=$(date -u +%Y%m%d)
WORK=/build/work

mkdir -p "$WORK"
cd "$WORK"
# Fresh config every time; keep cache/ between builds.
if [ -d config ]; then lb clean noauto || true; fi
rm -rf config auto
rsync -a /kiwi/config/ "$WORK/config/"
mv config/auto ./auto
sed -i "s/\${KIWI_BRANCH:-testing}/$BRANCH/" config/hooks/normal/*.hook.chroot config/hooks/normal/*.hook.binary
if [ "${KIWI_KERNEL:-cachyos}" = debian ]; then
    sed -i 's/^linux-headers-cachyos-bore$/linux-headers-amd64/' config/package-lists/kiwi-local.list.chroot
fi

# Local Kiwi packages
mkdir -p config/packages.chroot
cp /kiwi/debs/*.deb config/packages.chroot/

# Keep the log even when the build fails
trap 'mkdir -p /out/iso; cp build.log "/out/iso/kiwi-linux-$BRANCH-$STAMP-amd64.iso.log" 2>/dev/null; chown -R "${HOST_UID:-0}:${HOST_GID:-0}" /out/iso' EXIT

KIWI_BRANCH=$BRANCH KIWI_KERNEL=${KIWI_KERNEL:-cachyos} lb config
rm -f "$WORK"/*.iso
lb build

iso=$(ls -1 "$WORK"/*.iso | head -1)
name=kiwi-linux-$BRANCH-$STAMP-amd64.iso
mkdir -p /out/iso
cp "$iso" "/out/iso/$name"
(cd /out/iso && sha256sum "$name" > "$name.sha256")
chown -R "${HOST_UID:-0}:${HOST_GID:-0}" /out/iso
echo "ISO: out/iso/$name"
