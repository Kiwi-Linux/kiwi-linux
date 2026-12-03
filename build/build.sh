#!/bin/bash
# Build the Kiwi Linux live ISO.
#   build/build.sh [--branch stable|testing|sid] [--no-packages] [--clean]
# Output: out/iso/kiwi-linux-<branch>-<date>-amd64.iso (+ .sha256, .log)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BRANCH=testing; PACKAGES=1; CLEAN=0
while (($#)); do
    case "$1" in
        --branch) BRANCH=$2; shift;;
        --no-packages) PACKAGES=0;;
        --clean) CLEAN=1;;
        *) echo "unknown option $1" >&2; exit 2;;
    esac; shift
done
case "$BRANCH" in stable|testing|sid) ;; *) echo "bad branch $BRANCH" >&2; exit 2;; esac

if ((PACKAGES)); then "$ROOT/packages/build.sh"; fi
ls "$ROOT"/out/debs/*.deb >/dev/null

docker build -q -t kiwi-livebuild "$ROOT/build" >/dev/null
((CLEAN)) && docker volume rm -f kiwi-build >/dev/null
docker volume create kiwi-build >/dev/null

docker run --rm --privileged \
    -v kiwi-build:/build \
    -v "$ROOT/build/config:/kiwi/config:ro,z" \
    -v "$ROOT/build/lb-build.sh:/kiwi/lb-build.sh:ro,z" \
    -v "$ROOT/out/debs:/kiwi/debs:ro,z" \
    -v "$ROOT/out:/out:z" \
    -e KIWI_BRANCH="$BRANCH" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
    kiwi-livebuild /kiwi/lb-build.sh
