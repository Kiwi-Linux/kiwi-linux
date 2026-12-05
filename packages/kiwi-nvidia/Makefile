DESTDIR ?=
all:
install:
	install -Dm644 files/nvidia-archive-keyring.gpg $(DESTDIR)/usr/share/keyrings/kiwi-nvidia-archive-keyring.gpg
	install -Dm644 files/kiwi-nvidia.sources $(DESTDIR)/etc/apt/sources.list.d/kiwi-nvidia.sources
	install -Dm644 files/kiwi-nvidia.pref $(DESTDIR)/etc/apt/preferences.d/kiwi-nvidia
	install -Dm644 files/kiwi-nvidia.conf $(DESTDIR)/etc/modprobe.d/kiwi-nvidia.conf
clean:
.PHONY: all install clean
