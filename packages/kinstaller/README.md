# Kinstaller

The graphical installer of [Kiwi Linux](https://kiwi-linux.github.io) (PySide6/QML).

It erases a disk, installs next to another system, uses free space or lets you partition
by hand, with optional LUKS encryption, Btrfs or ext4, and GRUB or systemd-boot on UEFI or
BIOS. It writes an `install.json` and runs `kiwi-install` from
[kiwi-install-core](https://github.com/Kiwi-Linux/kiwi-install-core) to do the work, and
can hand over to the terminal installer, [kiwiinstall](https://github.com/Kiwi-Linux/kiwiinstall).

Translations: German, Spanish, French, Italian, Polish, Swedish, Brazilian Portuguese, Russian, Japanese (`po/`). The interface
switches language as soon as one is picked.

## Where it is developed

This repository is a mirror of [`packages/kinstaller`](https://github.com/Kiwi-Linux/kiwi-linux/tree/main/packages/kinstaller)
in [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux), where Kiwi Linux is
built. Please open issues and pull requests there.

## Building

```
dpkg-buildpackage -b -us -uc
```

Packages are published in the Kiwi apt repository, <https://kiwi-linux.github.io/apt>.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
