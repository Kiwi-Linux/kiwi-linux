# kiwi-artwork — renders SVG sources and installs Kiwi branding.
DESTDIR ?=
PREFIX  ?= /usr
SHARE    = $(DESTDIR)$(PREFIX)/share
ICONSIZES = 16 22 24 32 48 64 128 256 512
LNF      = org.kiwilinux.desktop
BUILD    = build

all: $(BUILD)/.stamp

$(BUILD)/.stamp: src/kiwi-logo.svg src/kiwi-mascot.svg src/kiwi-wallpaper.svg
	mkdir -p $(BUILD)
	for s in $(ICONSIZES); do \
		rsvg-convert -w $$s -h $$s src/kiwi-logo.svg   -o $(BUILD)/kiwi-logo-$$s.png; \
		rsvg-convert -w $$s -h $$s src/kiwi-mascot.svg -o $(BUILD)/kiwi-mascot-$$s.png; \
	done
	rsvg-convert -w 3840 -h 2160 src/kiwi-wallpaper.svg -o $(BUILD)/wallpaper-3840x2160.png
	rsvg-convert -w 1920 -h 1080 src/kiwi-wallpaper.svg -o $(BUILD)/wallpaper-1920x1080.png
	rsvg-convert -w 400  -h 225  src/kiwi-wallpaper.svg -o $(BUILD)/wallpaper-preview.png
	touch $@

install: all
	# Icons (logo doubles as distributor-logo / start-menu icon)
	for s in $(ICONSIZES); do \
		d=$(SHARE)/icons/hicolor/$${s}x$${s}/apps; install -d $$d; \
		install -m644 $(BUILD)/kiwi-logo-$$s.png   $$d/kiwi-logo.png; \
		install -m644 $(BUILD)/kiwi-mascot-$$s.png $$d/kiwi-mascot.png; \
		ln -sf kiwi-logo.png $$d/distributor-logo-kiwi.png; \
	done
	install -d $(SHARE)/icons/hicolor/scalable/apps
	install -m644 src/kiwi-logo.svg   $(SHARE)/icons/hicolor/scalable/apps/kiwi-logo.svg
	install -m644 src/kiwi-mascot.svg $(SHARE)/icons/hicolor/scalable/apps/kiwi-mascot.svg
	ln -sf kiwi-logo.svg $(SHARE)/icons/hicolor/scalable/apps/distributor-logo-kiwi.svg
	# Raw sources for other Kiwi apps
	install -d $(SHARE)/kiwi/artwork
	install -m644 src/*.svg $(SHARE)/kiwi/artwork/
	install -m644 $(BUILD)/kiwi-logo-512.png   $(SHARE)/kiwi/artwork/kiwi-logo.png
	install -m644 $(BUILD)/kiwi-mascot-512.png $(SHARE)/kiwi/artwork/kiwi-mascot.png
	# Plasma wallpaper package
	install -d $(SHARE)/wallpapers/Kiwi/contents/images
	install -m644 wallpaper/metadata.json $(SHARE)/wallpapers/Kiwi/metadata.json
	install -m644 $(BUILD)/wallpaper-3840x2160.png $(SHARE)/wallpapers/Kiwi/contents/images/3840x2160.png
	install -m644 $(BUILD)/wallpaper-1920x1080.png $(SHARE)/wallpapers/Kiwi/contents/images/1920x1080.png
	install -m644 $(BUILD)/wallpaper-preview.png   $(SHARE)/wallpapers/Kiwi/contents/screenshot.png
	# Colour scheme
	install -d $(SHARE)/color-schemes
	install -m644 colors/KiwiDark.colors $(SHARE)/color-schemes/KiwiDark.colors
	# Plasma global theme (look-and-feel)
	install -d $(SHARE)/plasma/look-and-feel/$(LNF)/contents/previews
	install -m644 lookandfeel/metadata.json $(SHARE)/plasma/look-and-feel/$(LNF)/metadata.json
	install -m644 lookandfeel/contents/defaults $(SHARE)/plasma/look-and-feel/$(LNF)/contents/defaults
	install -d $(SHARE)/plasma/look-and-feel/$(LNF)/contents/layouts
	install -m644 lookandfeel/contents/layouts/org.kde.plasma.desktop-layout.js $(SHARE)/plasma/look-and-feel/$(LNF)/contents/layouts/
	install -m644 $(BUILD)/wallpaper-preview.png $(SHARE)/plasma/look-and-feel/$(LNF)/contents/previews/preview.png
	install -m644 $(BUILD)/wallpaper-preview.png $(SHARE)/plasma/look-and-feel/$(LNF)/contents/previews/fullscreenpreview.jpg
	# System-wide Plasma defaults
	install -d $(DESTDIR)/etc/xdg
	install -m644 xdg/kdeglobals $(DESTDIR)/etc/xdg/kdeglobals
	install -m644 xdg/plasmarc   $(DESTDIR)/etc/xdg/plasmarc

clean:
	rm -rf $(BUILD)

.PHONY: all install clean

install: install-plasma-updates
install-plasma-updates:
	install -d $(SHARE)/plasma/shells/org.kde.plasma.desktop/contents/updates
	install -m644 plasma-updates/kiwi-wallpaper.js $(SHARE)/plasma/shells/org.kde.plasma.desktop/contents/updates/kiwi-wallpaper.js
.PHONY: install-plasma-updates

install: install-boot
install-boot:
	# Plymouth (two-step; spinner frames are linked in by postinst)
	install -d $(SHARE)/plymouth/themes/kiwi
	install -m644 plymouth/kiwi.plymouth $(SHARE)/plymouth/themes/kiwi/kiwi.plymouth
	install -m644 $(BUILD)/kiwi-logo-128.png $(SHARE)/plymouth/themes/kiwi/watermark.png
	# SDDM (Breeze greeter with Kiwi wallpaper)
	install -Dm644 sddm/theme.conf.user $(SHARE)/sddm/themes/breeze/theme.conf.user
	install -Dm644 sddm/kiwi.conf $(DESTDIR)/etc/sddm.conf.d/kiwi.conf
.PHONY: install-boot
