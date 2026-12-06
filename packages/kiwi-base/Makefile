DESTDIR ?=
# The Kiwi Linux version is kiwi-base's own version (see tools/set-version)
KIWI_VERSION := $(shell dpkg-parsechangelog -SVersion | sed 's/[+~].*//')
all:
install:
	install -d $(DESTDIR)/usr/lib
	sed 's/@VERSION@/$(KIWI_VERSION)/g' files/usr/lib/os-release.kiwi > $(DESTDIR)/usr/lib/os-release
	chmod 644 $(DESTDIR)/usr/lib/os-release
	install -Dm755 files/usr/sbin/kiwi-branch $(DESTDIR)/usr/sbin/kiwi-branch
	install -d $(DESTDIR)/usr/share/kiwi/sources
	install -m644 files/usr/share/kiwi/sources/* $(DESTDIR)/usr/share/kiwi/sources/
	install -Dm644 files/etc/flatpak/remotes.d/flathub.flatpakrepo $(DESTDIR)/etc/flatpak/remotes.d/flathub.flatpakrepo
	install -Dm644 files/usr/share/kiwi/fastfetch/kiwi.txt $(DESTDIR)/usr/share/kiwi/fastfetch/kiwi.txt
	install -Dm644 files/etc/fastfetch/config.jsonc $(DESTDIR)/etc/fastfetch/config.jsonc
	install -Dm644 files/etc/profile.d/kiwi-sbin.sh $(DESTDIR)/etc/profile.d/kiwi-sbin.sh
	install -Dm644 files/usr/share/keyrings/kiwi-mozilla-archive-keyring.gpg $(DESTDIR)/usr/share/keyrings/kiwi-mozilla-archive-keyring.gpg
	install -Dm644 files/etc/apt/sources.list.d/kiwi-mozilla.sources $(DESTDIR)/etc/apt/sources.list.d/kiwi-mozilla.sources
	install -Dm644 files/etc/apt/preferences.d/kiwi-mozilla $(DESTDIR)/etc/apt/preferences.d/kiwi-mozilla
	install -Dm644 files/usr/share/polkit-1/actions/org.kiwilinux.branch.policy $(DESTDIR)/usr/share/polkit-1/actions/org.kiwilinux.branch.policy
	# Kiwi archive key: added once the repo signing key exists (see PLAN.md step 8)
	if [ -f files/usr/share/keyrings/kiwi-archive-keyring.gpg ]; then \
		install -Dm644 files/usr/share/keyrings/kiwi-archive-keyring.gpg $(DESTDIR)/usr/share/keyrings/kiwi-archive-keyring.gpg; fi
clean:
.PHONY: all install clean
