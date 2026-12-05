#!/bin/bash
# Build the CachyOS BORE kernel as Debian packages, with Debian's GCC.
#
# Runs inside a Debian container (testing). Mirrors CachyOS's linux-cachyos-bore
# PKGBUILD defaults (BORE, CachyOS config, 1000 Hz, full tickless, full preempt,
# -O3, THP always), with these Kiwi differences:
#   * generic x86-64 target instead of -march=native (runs on any x86-64 PC)
#   * GCC, no LTO, so DKMS modules (NVIDIA etc.) build against the headers
#   * packaged with the kernel's bindeb-pkg + metapackages for apt upgrades
#
# Usage:  build-cachyos-deb.sh [OUTDIR]
# Env:    KIWI_REV=N            Debian revision (default: KIWI_REV_DEFAULT below)
#         KIWI_CACHY_REF=master linux-cachyos git ref to take PKGBUILD/config from
#         KIWI_SKIP_VERIFY=1    skip the GPG check of the source tarball (local tests only)
#         KIWI_FAST=1           -O2 instead of -O3 (quicker test builds)
#         KIWI_INFO_ONLY=1      only resolve and print the upstream version
#         KIWI_CONFIG_ONLY=1    stop after configuring and print the debug/BTF options
set -euo pipefail

OUT=${1:-/out/kernel}
REF=${KIWI_CACHY_REF:-master}
RAW=https://raw.githubusercontent.com/CachyOS/linux-cachyos/$REF/linux-cachyos-bore
WORK=${KIWI_KERNEL_WORK:-/work}
FLAVOUR=cachyos-bore
# CachyOS kernel release signing keys (from the PKGBUILD's validpgpkeys)
KEYS=(E18447AC260021D31F3FF6C4C8A2A4774B8B63C4 E8B9AA39F054E30E8290D492C3C4820857F654FE)

log() { echo -e "\n==> $*"; }

export DEBIAN_FRONTEND=noninteractive
if [[ ${KIWI_INFO_ONLY:-} != 1 ]] || ! command -v curl >/dev/null; then
    log "Installing build dependencies"
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends \
        build-essential bc bison flex libssl-dev libelf-dev libdw-dev dwarves cpio kmod \
        rsync python3 perl zstd xz-utils curl ca-certificates gnupg dpkg-dev fakeroot debhelper \
        rustc rust-src bindgen libclang-dev >/dev/null
fi

mkdir -p "$WORK" "$OUT"
cd "$WORK"

log "Reading CachyOS PKGBUILD ($REF)"
curl -fsSL "$RAW/PKGBUILD" -o PKGBUILD
curl -fsSL "$RAW/config"   -o config
get() { sed -n "s/^$1=\(.*\)$/\1/p" PKGBUILD | head -1 | tr -d "\"'"; }
MAJOR=$(get _major); MINOR=$(get _minor); TAGREL=$(get _tagrel); PKGREL=$(get pkgrel)
[[ -n $MAJOR && -n $MINOR && -n $TAGREL && -n $PKGREL ]] || { echo "could not parse PKGBUILD" >&2; exit 1; }
PKGVER=$MAJOR.$MINOR
SRCNAME=cachyos-$PKGVER-$TAGREL
KREL=$PKGVER-$PKGREL-$FLAVOUR                 # uname -r, e.g. 7.3.7-2-cachyos-bore
# Raise KIWI_REV_DEFAULT when Kiwi changes the build (config etc.) so apt sees an upgrade:
#   2 = BTF + sched_ext enabled (2026-12-04)
KIWI_REV_DEFAULT=2
DEBVER=$PKGVER.$PKGREL-${KIWI_REV:-$KIWI_REV_DEFAULT}   # e.g. 7.3.7.2-2
echo "upstream: $SRCNAME  kernel release: $KREL  deb version: $DEBVER"
cat > "$OUT/kernel-info.env" <<EOF
KERNEL_PKGVER=$PKGVER
KERNEL_PKGREL=$PKGREL
KERNEL_RELEASE=$KREL
KERNEL_DEBVER=$DEBVER
EOF
[[ ${KIWI_INFO_ONLY:-} == 1 ]] && exit 0

log "Downloading sources"
BASE=https://github.com/CachyOS/linux/releases/download/$SRCNAME
[[ -f $SRCNAME.tar.gz ]] || curl -fsSL --retry 3 -o "$SRCNAME.tar.gz" "$BASE/$SRCNAME.tar.gz"
curl -fsSL --retry 3 -o "$SRCNAME.tar.gz.asc" "$BASE/$SRCNAME.tar.gz.asc"
curl -fsSL --retry 3 -o 0001-bore-cachy.patch \
    "https://raw.githubusercontent.com/cachyos/kernel-patches/master/$MAJOR/sched/0001-bore-cachy.patch"

if [[ ${KIWI_SKIP_VERIFY:-} == 1 ]]; then
    echo "WARNING: skipping signature verification"
else
    log "Verifying source signature"
    export GNUPGHOME=$WORK/gnupg; rm -rf "$GNUPGHOME"; mkdir -m700 "$GNUPGHOME"
    for ks in hkps://keyserver.ubuntu.com hkps://keys.openpgp.org; do
        gpg -q --keyserver "$ks" --recv-keys "${KEYS[@]}" 2>/dev/null && break || true
    done
    gpg --verify "$SRCNAME.tar.gz.asc" "$SRCNAME.tar.gz" 2>&1 | tee verify.log
    grep -q "Good signature" verify.log
    vfpr=$(gpg --status-fd 1 --verify "$SRCNAME.tar.gz.asc" "$SRCNAME.tar.gz" 2>/dev/null | awk '/VALIDSIG/{print $NF}')
    printf '%s\n' "${KEYS[@]}" | grep -qx "$vfpr" || { echo "signed by unexpected key $vfpr" >&2; exit 1; }
fi

log "Unpacking and patching"
rm -rf "$SRCNAME"
tar -xf "$SRCNAME.tar.gz"
cd "$SRCNAME"
patch -Np1 < ../0001-bore-cachy.patch
echo "-$PKGREL"     > localversion.10-pkgrel
echo "-$FLAVOUR"    > localversion.20-pkgname
cp ../config .config

log "Configuring"
c=scripts/config
# Generic x86-64 (Kiwi ships one kernel for every PC)
$c -e GENERIC_CPU -d MZEN4 -d X86_NATIVE_CPU --set-val X86_64_VERSION 1
$c -e CACHY -e SCHED_BORE
$c -e LTO_NONE
$c -d HZ_300 -e HZ_1000 --set-val HZ 1000
$c -d HZ_PERIODIC -d NO_HZ_IDLE -d CONTEXT_TRACKING_FORCE -e NO_HZ_FULL_NODEF -e NO_HZ_FULL -e NO_HZ -e NO_HZ_COMMON -e CONTEXT_TRACKING
$c -e PREEMPT -d PREEMPT_LAZY
$c -d TRANSPARENT_HUGEPAGE_MADVISE -e TRANSPARENT_HUGEPAGE_ALWAYS
if [[ ${KIWI_FAST:-} == 1 ]]; then
    $c -d CC_OPTIMIZE_FOR_PERFORMANCE_O3 -e CC_OPTIMIZE_FOR_PERFORMANCE
else
    $c -d CC_OPTIMIZE_FOR_PERFORMANCE -e CC_OPTIMIZE_FOR_PERFORMANCE_O3
fi
# BTF type info: needed by sched_ext (the scx schedulers) and BPF tools.
# BTF is generated from DWARF, so debug info has to be on (and not reduced or
# split); modules are stripped at install and the -dbg package is not published.
$c -e DEBUG_KERNEL -d DEBUG_INFO_NONE -e DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT \
   -d DEBUG_INFO_REDUCED -d DEBUG_INFO_SPLIT \
   -e DEBUG_INFO_BTF -e DEBUG_INFO_BTF_MODULES -e SCHED_CLASS_EXT
# Distribution build: no host-specific key paths
$c --set-str SYSTEM_TRUSTED_KEYS "" --set-str SYSTEM_REVOCATION_KEYS ""
$c --set-str DRM_PANIC_SCREEN_QR_CODE_URL ""

make olddefconfig >/dev/null
if ! make rustavailable >/dev/null 2>&1; then
    echo "Rust toolchain not usable for this kernel: disabling CONFIG_RUST"
    $c -d RUST
    make olddefconfig >/dev/null
fi
got=$(make -s kernelrelease)
[[ $got == "$KREL" ]] || { echo "kernelrelease is $got, expected $KREL" >&2; exit 1; }
for opt in SCHED_BORE CACHY DEBUG_INFO_BTF DEBUG_INFO_BTF_MODULES SCHED_CLASS_EXT; do grep -q "^CONFIG_$opt=y" .config || { echo "CONFIG_$opt not set" >&2; exit 1; }; done

if [[ ${KIWI_CONFIG_ONLY:-} == 1 ]]; then   # check the configuration without building
    grep -E "^CONFIG_(DEBUG_INFO[A-Z_0-9]*|SCHED_CLASS_EXT|SCHED_BORE)=" .config; exit 0
fi
log "Building $KREL with $(gcc --version | head -1) on $(nproc) CPUs"
make -j"$(nproc)" bindeb-pkg \
    KDEB_PKGVERSION="$DEBVER" KDEB_COMPRESS=xz \
    INSTALL_MOD_STRIP=1 \
    KBUILD_BUILD_HOST=kiwi-linux KBUILD_BUILD_USER=kiwi \
    DEBFULLNAME="Kiwi Linux Team" DEBEMAIL=team@kiwi-linux.github.io

cd "$WORK"
log "Collecting packages"
rm -f "$OUT"/*.deb
cp linux-image-"$KREL"_"$DEBVER"_amd64.deb linux-headers-"$KREL"_"$DEBVER"_amd64.deb "$OUT"/
# linux-libc-dev and -dbg are deliberately NOT published (Debian's libc headers stay).

log "Building metapackages"
meta() { # name, depends, description, [provides]
    local d; d=$(mktemp -d)
    mkdir -p "$d/DEBIAN" "$d/usr/share/doc/$1"
    cat > "$d/DEBIAN/control" <<EOF
Package: $1
Version: $DEBVER
Architecture: amd64
Maintainer: Kiwi Linux Team <team@kiwi-linux.github.io>
Section: kernel
Priority: optional
Depends: $2${4:+
Provides: $4}
Homepage: https://kiwi-linux.github.io
Description: $3
 Metapackage that always depends on the newest CachyOS BORE kernel built
 for Kiwi Linux (currently $KREL).
EOF
    echo "Metapackage for the CachyOS BORE kernel ($KREL)." > "$d/usr/share/doc/$1/README"
    dpkg-deb -Zxz --root-owner-group --build "$d" "$OUT/${1}_${DEBVER}_amd64.deb" >/dev/null
    rm -rf "$d"
}
meta linux-image-$FLAVOUR   "linux-image-$KREL (= $DEBVER), initramfs-tools | linux-initramfs-tool, kmod" \
    "CachyOS BORE kernel image (latest)"
# Provides lets DKMS drivers (NVIDIA, Broadcom) see that headers are installed,
# instead of pulling in Debian's linux-headers-amd64.
# libelf: the headers' objtool needs it to link modules (DKMS fails without it).
meta linux-headers-$FLAVOUR "linux-headers-$KREL (= $DEBVER), libelf1t64 | libelf1" "CachyOS BORE kernel headers (latest)" \
    "linux-headers-generic, linux-headers"
meta linux-cachyos "linux-image-$FLAVOUR (= $DEBVER), linux-headers-$FLAVOUR (= $DEBVER)" \
    "CachyOS BORE kernel with headers (latest)"

ls -la "$OUT"
