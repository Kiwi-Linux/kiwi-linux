DESTDIR ?=
all:
	python3 -m py_compile kiwiinstall.py
install:
	install -Dm755 kiwiinstall.py $(DESTDIR)/usr/bin/kiwiinstall
clean:
	rm -rf __pycache__
.PHONY: all install clean
