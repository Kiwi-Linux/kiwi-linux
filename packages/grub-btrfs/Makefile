# grub-btrfs (upstream v4.14, https://github.com/Antynea/grub-btrfs) for Kiwi Linux
DESTDIR ?=
all:
install:
	install -Dm755 upstream/41_snapshots-btrfs $(DESTDIR)/etc/grub.d/41_snapshots-btrfs
	install -Dm644 upstream/config $(DESTDIR)/etc/default/grub-btrfs/config
	install -Dm755 upstream/grub-btrfsd $(DESTDIR)/usr/bin/grub-btrfsd
	install -Dm644 upstream/manpages/grub-btrfs.8.man $(DESTDIR)/usr/share/man/man8/grub-btrfs.8
	install -Dm644 upstream/manpages/grub-btrfsd.8.man $(DESTDIR)/usr/share/man/man8/grub-btrfsd.8
	install -Dm755 initramfs/hook $(DESTDIR)/usr/share/initramfs-tools/hooks/grub-btrfs-overlay
	install -Dm755 initramfs/local-bottom $(DESTDIR)/usr/share/initramfs-tools/scripts/local-bottom/grub-btrfs-overlay
clean:
.PHONY: all install clean
