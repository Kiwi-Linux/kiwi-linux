DESTDIR ?=
PYDIR = $(DESTDIR)/usr/lib/python3/dist-packages/kinstaller
all:
	python3 -m py_compile kinstaller/*.py
install:
	for po in po/*.po; do [ -e "$$po" ] || continue; lang=$$(basename $$po .po); \
		install -d $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES; \
		msgfmt --check -o $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES/kinstaller.mo $$po; done
	install -d $(PYDIR)/qml
	install -m644 kinstaller/*.py $(PYDIR)/
	install -m644 kinstaller/qml/*.qml $(PYDIR)/qml/
	install -Dm755 bin/kinstaller $(DESTDIR)/usr/bin/kinstaller
	install -d $(DESTDIR)/usr/share/applications
	msgfmt --desktop --template data/org.kiwilinux.kinstaller.desktop -d po -o $(DESTDIR)/usr/share/applications/org.kiwilinux.kinstaller.desktop
	install -d $(DESTDIR)/usr/share/applications
	msgfmt --desktop --template data/kiwiinstall.desktop -d po -o $(DESTDIR)/usr/share/applications/kiwiinstall.desktop
clean:
	rm -rf kinstaller/__pycache__
.PHONY: all install clean
