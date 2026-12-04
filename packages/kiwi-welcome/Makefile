DESTDIR ?=
PYDIR = $(DESTDIR)/usr/lib/python3/dist-packages/kiwi_welcome
all:
	python3 -m py_compile kiwi_welcome/*.py
	python3 -c 'import json; json.load(open("kiwi_welcome/apps.json"))'
install:
	for po in po/*.po; do [ -e "$$po" ] || continue; lang=$$(basename $$po .po); \
		install -d $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES; \
		msgfmt --check -o $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES/kiwi-welcome.mo $$po; done
	install -d $(PYDIR)/qml
	install -m644 kiwi_welcome/*.py kiwi_welcome/apps.json $(PYDIR)/
	install -m644 kiwi_welcome/qml/*.qml $(PYDIR)/qml/
	install -Dm755 bin/kiwi-welcome $(DESTDIR)/usr/bin/kiwi-welcome
	install -d $(DESTDIR)/usr/share/applications
	msgfmt --desktop --template data/org.kiwilinux.welcome.desktop -d po -o $(DESTDIR)/usr/share/applications/org.kiwilinux.welcome.desktop
	install -d $(DESTDIR)/etc/xdg/autostart
	msgfmt --desktop --template data/org.kiwilinux.welcome-autostart.desktop -d po -o $(DESTDIR)/etc/xdg/autostart/org.kiwilinux.welcome.desktop
clean:
	rm -rf kiwi_welcome/__pycache__
.PHONY: all install clean
