#!/bin/bash
# Build the Kiwi CachyOS kernel .debs locally in Docker.
#   kernel/build.sh            full build  -> out/kernel/
#   KIWI_FAST=1 kernel/build.sh   -O2 test build
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$ROOT/out/kernel"
docker volume create kiwi-kernel >/dev/null
docker run --rm \
    -v kiwi-kernel:/work \
    -v "$ROOT/kernel:/kiwi:ro,z" \
    -v "$ROOT/out/kernel:/out/kernel:z" \
    -e KIWI_REV -e KIWI_CACHY_REF -e KIWI_SKIP_VERIFY -e KIWI_FAST -e KIWI_INFO_ONLY \
    debian:testing bash -c '/kiwi/build-cachyos-deb.sh /out/kernel && chown -R '"$(id -u):$(id -g)"' /out/kernel'
