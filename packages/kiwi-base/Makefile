DESTDIR ?=
all:
install:
	install -Dm644 files/usr/lib/os-release.kiwi $(DESTDIR)/usr/lib/os-release
	install -Dm755 files/usr/sbin/kiwi-branch $(DESTDIR)/usr/sbin/kiwi-branch
	install -d $(DESTDIR)/usr/share/kiwi/sources
	install -m644 files/usr/share/kiwi/sources/* $(DESTDIR)/usr/share/kiwi/sources/
	install -Dm644 files/etc/flatpak/remotes.d/flathub.flatpakrepo $(DESTDIR)/etc/flatpak/remotes.d/flathub.flatpakrepo
	install -Dm644 files/usr/share/kiwi/fastfetch/kiwi.txt $(DESTDIR)/usr/share/kiwi/fastfetch/kiwi.txt
	install -Dm644 files/etc/fastfetch/config.jsonc $(DESTDIR)/etc/fastfetch/config.jsonc
	install -Dm644 files/usr/share/polkit-1/actions/org.kiwilinux.branch.policy $(DESTDIR)/usr/share/polkit-1/actions/org.kiwilinux.branch.policy
	# Kiwi archive key: added once the repo signing key exists (see PLAN.md step 8)
	if [ -f files/usr/share/keyrings/kiwi-archive-keyring.gpg ]; then \
		install -Dm644 files/usr/share/keyrings/kiwi-archive-keyring.gpg $(DESTDIR)/usr/share/keyrings/kiwi-archive-keyring.gpg; fi
clean:
.PHONY: all install clean
