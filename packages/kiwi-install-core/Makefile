DESTDIR ?=
PYDIR = $(DESTDIR)/usr/lib/python3/dist-packages/kiwi_install
all:
	python3 -m py_compile kiwi_install/*.py
install:
	install -d $(PYDIR)
	install -m644 kiwi_install/*.py $(PYDIR)/
	install -Dm755 bin/kiwi-install $(DESTDIR)/usr/sbin/kiwi-install
clean:
	rm -rf kiwi_install/__pycache__
.PHONY: all install clean
