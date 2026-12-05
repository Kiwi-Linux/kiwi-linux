#!/bin/bash
# Build the Kiwi Linux live ISO.
#   build/build.sh [--branch stable|testing|sid] [--edition standard|nvidia] [--release]
#                  [--no-packages] [--local-kernel | --debian-kernel] [--clean]
#
# Kernel: the newest kernel-* release of Kiwi-Linux/apt (the same packages the apt
# repo serves, so installed systems don't see them as updates). --local-kernel uses
# out/kernel/ from kernel/build.sh instead; --debian-kernel uses Debian's stock kernel.
# Kiwi packages are built with a +git<time>.<commit> version suffix, like the apt repo.
# Output: out/iso/kiwi-linux-<branch>-<date>-amd64.iso (+ .sha256, .log)
# --release names it after VERSION instead: kiwi-linux-<version>[-<branch>]-amd64.iso
# (branch only when it is not testing).
# --edition nvidia adds NVIDIA's driver, built for the ISO's kernel (build/editions/nvidia),
# and puts "nvidia" in the name: kiwi-linux-nvidia-<branch>-<date>-amd64.iso,
# kiwi-linux-<version>-nvidia-amd64.iso.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BRANCH=testing; PACKAGES=1; CLEAN=0; KERNEL=cachyos; RELEASE=0; EDITION=standard
while (($#)); do
    case "$1" in
        --branch) BRANCH=$2; shift;;
        --edition) EDITION=$2; shift;;
        --no-packages) PACKAGES=0;;
        --clean) CLEAN=1;;
        --release) RELEASE=1;;
        --debian-kernel) KERNEL=debian;;
        --local-kernel) KERNEL=local;;
        *) echo "unknown option $1" >&2; exit 2;;
    esac; shift
done
case "$BRANCH" in stable|testing|sid) ;; *) echo "bad branch $BRANCH" >&2; exit 2;; esac
case "$EDITION" in standard|nvidia) ;; *) echo "bad edition $EDITION" >&2; exit 2;; esac
ED=; [[ $EDITION == standard ]] || ED=$EDITION-

VERSION=$(cat "$ROOT/VERSION")
base=$(sed -n '1s/.*(\([^)]*\)).*/\1/p' "$ROOT/packages/kiwi-base/debian/changelog")
base=${base%%[+~]*}   # 14.26.12+1 = a kiwi-base fix within release 14.26.12
[[ $base == "$VERSION" ]] || { echo "VERSION ($VERSION) and kiwi-base ($base) differ; use tools/set-version" >&2; exit 1; }
ISO_NAME=
if ((RELEASE)); then
    ISO_NAME=kiwi-linux-$VERSION-${ED}amd64
    [[ $BRANCH == testing ]] || ISO_NAME=kiwi-linux-$VERSION-$BRANCH-${ED}amd64
fi

if ((PACKAGES)); then
    # Same version scheme as the apt repo's package CI, so the ISO and the repo agree
    suffix=git$(date -u +%Y%m%d%H%M)
    rev=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || true)
    KIWI_VERSION_SUFFIX=${KIWI_VERSION_SUFFIX:-$suffix${rev:+.$rev}} "$ROOT/packages/build.sh"
fi
ls "$ROOT"/out/debs/*.deb >/dev/null

# Packages that go into the image: Kiwi packages (+ the CachyOS kernel)
STAGE=$ROOT/out/iso-debs
rm -rf "$STAGE"; mkdir -p "$STAGE"
cp "$ROOT"/out/debs/*.deb "$STAGE"/
# kiwi-nvidia (NVIDIA's repository) belongs to the NVIDIA edition only
[[ $EDITION == nvidia ]] || rm -f "$STAGE"/kiwi-nvidia_*.deb
if [[ $KERNEL == cachyos ]]; then
    tag=$(gh release list --repo Kiwi-Linux/apt --limit 100 --json tagName,publishedAt \
          --jq '[.[] | select(.tagName | startswith("kernel-"))] | sort_by(.publishedAt) | reverse | .[0].tagName')
    [[ -n $tag ]] || { echo "no kernel release found; use --local-kernel or --debian-kernel" >&2; exit 1; }
    KDIR=$ROOT/out/kernel-release/$tag
    if ! ls "$KDIR"/linux-image-*.deb "$KDIR"/linux-headers-*.deb >/dev/null 2>&1; then
        echo "Downloading kernel release $tag"
        mkdir -p "$KDIR"
        gh release download "$tag" --repo Kiwi-Linux/apt -p 'linux-image-*.deb' -p 'linux-headers-*.deb' \
            -D "$KDIR" --clobber
    fi
elif [[ $KERNEL == local ]]; then
    KDIR=$ROOT/out/kernel
    ls "$KDIR"/linux-image-*.deb >/dev/null || { echo "no kernel in out/kernel; run kernel/build.sh" >&2; exit 1; }
    KERNEL=cachyos
fi
if [[ $KERNEL == cachyos ]]; then
    # live-build installs every .deb it is given: only the image, not the headers
    # (except the NVIDIA edition, whose driver is built against them)
    cp "$KDIR"/linux-image-*.deb "$STAGE"/
    if [[ $EDITION == nvidia ]]; then
        ls "$KDIR"/linux-headers-*.deb >/dev/null || { echo "no kernel headers in $KDIR" >&2; exit 1; }
        cp "$KDIR"/linux-headers-*.deb "$STAGE"/
    fi
fi

docker build -q -t kiwi-livebuild "$ROOT/build" >/dev/null
((CLEAN)) && docker volume rm -f kiwi-build >/dev/null
docker volume create kiwi-build >/dev/null

docker run --rm --privileged \
    -v kiwi-build:/build \
    -v "$ROOT/build/config:/kiwi/config:ro,z" \
    -v "$ROOT/build/lb-build.sh:/kiwi/lb-build.sh:ro,z" \
    -v "$ROOT/build/editions:/kiwi/editions:ro,z" \
    -v "$STAGE:/kiwi/debs:ro,z" \
    -v "$ROOT/out:/out:z" \
    -e KIWI_BRANCH="$BRANCH" -e KIWI_KERNEL="$KERNEL" -e KIWI_ISO_NAME="$ISO_NAME" -e KIWI_EDITION="$EDITION" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
    kiwi-livebuild /kiwi/lb-build.sh
