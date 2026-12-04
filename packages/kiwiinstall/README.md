# kiwiinstall

The terminal installer of [Kiwi Linux](https://kiwi-linux.github.io): the same choices as
[Kinstaller](https://github.com/Kiwi-Linux/kinstaller), in whiptail menus.

```
kiwiinstall                              # menus, then install
kiwiinstall --save-config my.json        # choose everything, save, do not install
kiwiinstall --config my.json --unattended
```

Installation itself is done by [kiwi-install-core](https://github.com/Kiwi-Linux/kiwi-install-core).

## Where it is developed

This repository is a mirror of [`packages/kiwiinstall`](https://github.com/Kiwi-Linux/kiwi-linux/tree/main/packages/kiwiinstall)
in [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux), where Kiwi Linux is
built. Please open issues and pull requests there.

## Building

```
dpkg-buildpackage -b -us -uc
```

Packages are published in the Kiwi apt repository, <https://kiwi-linux.github.io/apt>.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
