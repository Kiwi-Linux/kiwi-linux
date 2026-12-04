#!/bin/bash
# Build Kiwi .deb packages inside a Debian container.
#   packages/build.sh [package ...]     (default: all packages)
# Output: out/debs/*.deb
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
IMAGE=${KIWI_BUILD_IMAGE:-debian:testing}
pkgs=("$@")
if ((${#pkgs[@]} == 0)); then
    for d in "$ROOT"/packages/*/debian; do pkgs+=("$(basename "$(dirname "$d")")"); done
fi
mkdir -p "$ROOT/out/debs"
docker run --rm -v "$ROOT:/src:z" -e PKGS="${pkgs[*]}" -e KIWI_VERSION_SUFFIX="${KIWI_VERSION_SUFFIX:-}" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" "$IMAGE" bash -euc '
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq && apt-get install -y -qq --no-install-recommends build-essential devscripts equivs >/dev/null
    for p in $PKGS; do
        echo "=== $p"
        rm -rf /work && mkdir -p /work && cp -a /src/packages/$p /work/$p && cd /work/$p
        if [ -n "$KIWI_VERSION_SUFFIX" ]; then sed -i "1s/(\([^)]*\))/(\1+$KIWI_VERSION_SUFFIX)/" debian/changelog; fi
        mk-build-deps -i -r -t "apt-get -y -qq --no-install-recommends" debian/control >/dev/null
        dpkg-buildpackage -b -us -uc
        for d in /work/*.deb; do rm -f /src/out/debs/"$(dpkg-deb -f "$d" Package)"_*.deb; done
        cp /work/*.deb /src/out/debs/
    done
    chown -R $HOST_UID:$HOST_GID /src/out
'
ls -1 "$ROOT/out/debs"
