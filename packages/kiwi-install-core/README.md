# kiwi-install-core

The installation engine shared by [Kinstaller](https://github.com/Kiwi-Linux/kinstaller)
and [kiwiinstall](https://github.com/Kiwi-Linux/kiwiinstall), both installers of
[Kiwi Linux](https://kiwi-linux.github.io).

`kiwi-install install --config CONFIG.json` partitions and formats the disk (optionally with LUKS),
copies the live system, sets up users, locale and time zone, removes live-session
software, and installs GRUB or systemd-boot. The `kiwi_install` Python package also
probes disks and validates configurations for the installers.

## Where it is developed

This repository is a mirror of [`packages/kiwi-install-core`](https://github.com/Kiwi-Linux/kiwi-linux/tree/main/packages/kiwi-install-core)
in [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux), where Kiwi Linux is
built. Please open issues and pull requests there.

## Building

```
dpkg-buildpackage -b -us -uc
```

Packages are published in the Kiwi apt repository, <https://kiwi-linux.github.io/apt>.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
