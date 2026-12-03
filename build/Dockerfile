# Build environment for the Kiwi Linux live ISO.
FROM debian:testing
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      live-build debootstrap xorriso squashfs-tools mtools dosfstools rsync \
      grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed \
      ca-certificates cpio zstd apt-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /build
