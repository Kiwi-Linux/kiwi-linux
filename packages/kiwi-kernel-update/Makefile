DESTDIR ?=
all:
install:
	install -Dm755 files/kiwi-kernel-update $(DESTDIR)/usr/sbin/kiwi-kernel-update
	install -Dm644 files/org.kiwilinux.kernel-update.policy $(DESTDIR)/usr/share/polkit-1/actions/org.kiwilinux.kernel-update.policy
clean:
.PHONY: all install clean
