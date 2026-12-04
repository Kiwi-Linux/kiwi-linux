#!/bin/bash
# Build the Kiwi Linux live ISO.
#   build/build.sh [--branch stable|testing|sid] [--release] [--no-packages] [--debian-kernel] [--clean]
#
# Kernel: the CachyOS BORE kernel .debs from out/kernel/ (kernel/build.sh), or,
# if there are none, the newest kernel-* release of Kiwi-Linux/apt.
# --debian-kernel uses Debian's stock kernel instead.
# Output: out/iso/kiwi-linux-<branch>-<date>-amd64.iso (+ .sha256, .log)
# --release names it after VERSION instead: kiwi-linux-<version>[-<branch>]-amd64.iso
# (branch only when it is not testing).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BRANCH=testing; PACKAGES=1; CLEAN=0; KERNEL=cachyos; RELEASE=0
while (($#)); do
    case "$1" in
        --branch) BRANCH=$2; shift;;
        --no-packages) PACKAGES=0;;
        --clean) CLEAN=1;;
        --release) RELEASE=1;;
        --debian-kernel) KERNEL=debian;;
        *) echo "unknown option $1" >&2; exit 2;;
    esac; shift
done
case "$BRANCH" in stable|testing|sid) ;; *) echo "bad branch $BRANCH" >&2; exit 2;; esac

VERSION=$(cat "$ROOT/VERSION")
base=$(sed -n '1s/.*(\([^)]*\)).*/\1/p' "$ROOT/packages/kiwi-base/debian/changelog")
base=${base%%[+~]*}   # 13.26.12+1 = a kiwi-base fix within release 13.26.12
[[ $base == "$VERSION" ]] || { echo "VERSION ($VERSION) and kiwi-base ($base) differ; use tools/set-version" >&2; exit 1; }
ISO_NAME=
if ((RELEASE)); then
    ISO_NAME=kiwi-linux-$VERSION-amd64
    [[ $BRANCH == testing ]] || ISO_NAME=kiwi-linux-$VERSION-$BRANCH-amd64
fi

if ((PACKAGES)); then "$ROOT/packages/build.sh"; fi
ls "$ROOT"/out/debs/*.deb >/dev/null

# Packages that go into the image: Kiwi packages (+ the CachyOS kernel)
STAGE=$ROOT/out/iso-debs
rm -rf "$STAGE"; mkdir -p "$STAGE"
cp "$ROOT"/out/debs/*.deb "$STAGE"/
if [[ $KERNEL == cachyos ]]; then
    if ! ls "$ROOT"/out/kernel/linux-image-cachyos-bore_*.deb >/dev/null 2>&1; then
        echo "No local kernel in out/kernel: downloading the newest Kiwi kernel release"
        tag=$(gh release list --repo Kiwi-Linux/apt --limit 100 --json tagName,createdAt \
              --jq '[.[] | select(.tagName | startswith("kernel-"))] | sort_by(.createdAt) | reverse | .[0].tagName')
        [[ -n $tag ]] || { echo "no kernel release found; run kernel/build.sh or use --debian-kernel" >&2; exit 1; }
        mkdir -p "$ROOT/out/kernel"
        gh release download "$tag" --repo Kiwi-Linux/apt -p '*.deb' -D "$ROOT/out/kernel" --clobber
    fi
    # live-build installs every .deb it is given: only the image, not the headers
    cp "$ROOT"/out/kernel/linux-image-*.deb "$STAGE"/
fi

docker build -q -t kiwi-livebuild "$ROOT/build" >/dev/null
((CLEAN)) && docker volume rm -f kiwi-build >/dev/null
docker volume create kiwi-build >/dev/null

docker run --rm --privileged \
    -v kiwi-build:/build \
    -v "$ROOT/build/config:/kiwi/config:ro,z" \
    -v "$ROOT/build/lb-build.sh:/kiwi/lb-build.sh:ro,z" \
    -v "$STAGE:/kiwi/debs:ro,z" \
    -v "$ROOT/out:/out:z" \
    -e KIWI_BRANCH="$BRANCH" -e KIWI_KERNEL="$KERNEL" -e KIWI_ISO_NAME="$ISO_NAME" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
    kiwi-livebuild /kiwi/lb-build.sh
