DESTDIR ?=
PYDIR = $(DESTDIR)/usr/lib/python3/dist-packages/kiwi_nest
all:
	python3 -m py_compile kiwi_nest/*.py helper/nest-helper
check:
	python3 -m unittest discover -s tests
install:
	for po in po/*.po; do [ -e "$$po" ] || continue; lang=$$(basename $$po .po); \
		install -d $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES; \
		msgfmt --check -o $(DESTDIR)/usr/share/locale/$$lang/LC_MESSAGES/kiwi-nest.mo $$po; done
	install -d $(PYDIR)/qml
	install -m644 kiwi_nest/*.py $(PYDIR)/
	install -m644 kiwi_nest/qml/*.qml $(PYDIR)/qml/
	install -Dm755 bin/kiwi-nest $(DESTDIR)/usr/bin/kiwi-nest
	install -Dm755 helper/nest-helper $(DESTDIR)/usr/libexec/kiwi-nest/nest-helper
	install -Dm644 data/org.kiwilinux.nest.desktop $(DESTDIR)/usr/share/applications/org.kiwilinux.nest.desktop
	install -Dm644 data/org.kiwilinux.nest.policy $(DESTDIR)/usr/share/polkit-1/actions/org.kiwilinux.nest.policy
	install -Dm644 data/kiwi-nest.svg $(DESTDIR)/usr/share/icons/hicolor/scalable/apps/kiwi-nest.svg
clean:
	rm -rf kiwi_nest/__pycache__ helper/__pycache__ tests/__pycache__
.PHONY: all check install clean
