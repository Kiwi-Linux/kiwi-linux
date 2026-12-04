# Kiwi Welcome

The first-login guide of [Kiwi Linux](https://kiwi-linux.github.io) (PySide6/QML).

- Pick apps by category and install them from Debian or Flathub.
- Install drivers for the detected hardware: NVIDIA, AMD and Intel graphics extras,
  Broadcom Wi-Fi, CPU microcode, printers and scanners, gaming tools.
- Choose the Debian branch (Stable, Testing, Sid) and switch later.
- Turn automatic CachyOS kernel updates on or off.

Translations: German, Spanish, French, Italian, Polish, Swedish, Brazilian Portuguese, Russian, Japanese (`po/`).

## Where it is developed

This repository is a mirror of [`packages/kiwi-welcome`](https://github.com/Kiwi-Linux/kiwi-linux/tree/main/packages/kiwi-welcome)
in [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux), where Kiwi Linux is
built. Please open issues and pull requests there.

## Building

```
dpkg-buildpackage -b -us -uc
```

Packages are published in the Kiwi apt repository, <https://kiwi-linux.github.io/apt>.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
