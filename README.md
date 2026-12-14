# Kiwi Linux

A Debian-based desktop with KDE Plasma, the CachyOS BORE kernel and a few tools of its own.
Website: <https://kiwi-linux.github.io>

- **Debian underneath:** follow Stable, Testing or Sid and switch between them at any time
  (`kiwi-branch`, or Kiwi Welcome).
- **CachyOS BORE kernel:** rebuilt as Debian packages by CI and kept up to date by
  `kiwi-kernel-update` after each boot. You can turn this off.
- **Kinstaller:** a graphical installer. It can hand over to **kiwiinstall**, a menu-driven
  terminal installer. Both write the same `install.json`. The default layout is Btrfs with
  Snapper snapshots, which show up in the GRUB menu.
- **Kiwi Orchard:** apps from Debian and Flathub in one place, plus the `orchard` command.
- **Kiwi Nest:** system snapshots: go back to an earlier state, whole or single files.
- **Kiwi Welcome:** runs on first login to pick apps by category, install drivers,
  choose a branch and set up kernel updates.
- Mascot: Kiwi the Bird. Logo: a kiwi slice.

## Repository

| Path | What |
|---|---|
| `packages/` | One Debian source package per component (see below) |
| `kernel/` | Builds the CachyOS BORE kernel as `.deb` (`kernel/build.sh`) |
| `build/` | Live ISO: Docker + live-build config, `build.sh`, VM and install tests |
| `apt-repo/` | Published to [Kiwi-Linux/apt](https://github.com/Kiwi-Linux/apt): repo scripts and CI |
| `website/` | Published to [Kiwi-Linux/kiwi-linux.github.io](https://github.com/Kiwi-Linux/kiwi-linux.github.io) |
| `.github/workflows/iso.yml` | Weekly, on-demand and tagged ISO builds (standard and NVIDIA editions), uploaded to [SourceForge](https://sourceforge.net/projects/kiwilinux/files/) |

### Packages

| Package | Purpose |
|---|---|
| `kiwi-base` | os-release, apt sources and keyring, `kiwi-branch`, Flathub remote |
| `kiwi-artwork` | Logo, mascot, wallpaper, Plymouth, SDDM, Plasma colours and layout |
| `kiwi-kernel-update` | Boot-time kernel updater (systemd timer) |
| `kiwi-install-core` | Installer backend: `kiwi-install install --config install.json` |
| `kiwiinstall` | Terminal installer (whiptail menus) |
| `kinstaller` | Graphical installer (PySide6/QML) |
| `kiwi-orchard` | Software manager: `kiwi-orchard` window, `orchard` CLI, polkit helper |
| `kiwi-nest` | Snapshots: `kiwi-nest` window, restores, disk check, polkit helper |
| `kiwi-welcome` | First-boot guide and setup |
| `grub-btrfs` | Snapshot entries in the GRUB menu (vendored upstream v4.14) |

The apps also have their own repositories, with their history:
[orchard](https://github.com/Kiwi-Linux/orchard), [nest](https://github.com/Kiwi-Linux/nest),
[welcome](https://github.com/Kiwi-Linux/welcome),
[kinstaller](https://github.com/Kiwi-Linux/kinstaller), [kiwiinstall](https://github.com/Kiwi-Linux/kiwiinstall)
and [kiwi-install-core](https://github.com/Kiwi-Linux/kiwi-install-core). They are mirrors:
work happens here, and `tools/sync-app-repos` pushes it to them.

## Building

You need Docker, and for the VM tests QEMU/KVM with OVMF.

```sh
packages/build.sh                 # all Kiwi packages -> out/debs
kernel/build.sh                   # CachyOS kernel -> out/kernel (optional; else the newest CI build is used)
build/build.sh                    # live ISO -> out/iso   (--branch stable|testing|sid, --edition nvidia, --debian-kernel)
build/test-vm.sh                  # boot the newest ISO   (--bios, --headless DIR)
build/test/install-test.sh        # install to out/test/disk.img without a VM (--bios, --fs, --boot, --encrypt, --no-password)
build/test-vm.sh --disk-image out/test/disk.img   # boot what was installed
```

The kernel and package CI live in the apt repository. They rebuild the kernel when CachyOS
tags a new release, rebuild the Kiwi packages when `packages/` changes, and publish to
<https://kiwi-linux.github.io/apt> (suite `kiwi`, component `main`).

## Versioning

Kiwi Linux versions are `<Debian major>.<YY>.<MM>[.<n>]`, where the Debian major is
that of Debian Testing, which the default ISO follows: **14.26.12** is the December
2026 release on Debian 14 (Forky), and **14.26.12.1** would be a second update in the
same month. When Forky becomes Debian's stable release and Testing moves on, the
first number moves with it. The version lives in `VERSION` and in `kiwi-base`, which writes
it into `/usr/lib/os-release` (so installed systems pick up new versions through
apt). To cut a release:

```
tools/set-version 14.27.1          # updates VERSION and kiwi-base's changelog
$EDITOR docs/release-notes/14.27.1.md   # required: the tag build stops without it
git add -A && git commit -m "Kiwi Linux 14.27.1" && git tag v14.27.1 && git push --follow-tags
```

The tag builds `kiwi-linux-14.27.1-amd64.iso` and the NVIDIA edition
`kiwi-linux-14.27.1-nvidia-amd64.iso`, uploads them to SourceForge (`14.27.1/` and
`nvidia/14.27.1/`, with the release notes as each folder's README) and creates a GitHub
release with the notes. Weekly builds go to `weekly/<branch>/` and `nvidia/weekly/<branch>/`.

## Translations

Welcome, Orchard, Nest and Kinstaller use gettext catalogs in `packages/<app>/po/`
(currently de, es, fr, it, ja, pl, pt_BR, ru, sv; Nest has a template but no translations yet). QML marks strings with `qsTr()`, Python with `_()`;
the menu entries in `data/*.desktop` are translated from the same catalogs.

```
tools/i18n/kiwi-i18n new it            # start po/it.po in every app
tools/i18n/kiwi-i18n update            # after changing strings: refresh templates and catalogs
tools/i18n/kiwi-i18n stats             # what is left to translate
```

Keep `{name}` and `%1` placeholders as they are. Catalogs are compiled when the
packages build.

## Installing unattended

```sh
kiwiinstall --save-config my.json        # choose everything in the menus, save, do not install
kiwiinstall --config my.json --unattended
```

`kiwi-install defaults` prints every option, and `kiwi-install validate --config my.json` checks a file.

## System requirements

| | Minimum | Recommended |
|---|---|---|
| Processor | 64-bit x86, 2 threads | 4 threads or more |
| Memory | 2 GiB | 8 GiB |
| Disk | 20 GiB | 64 GiB, SSD |
| Firmware | BIOS or UEFI | UEFI |

Both installers check the PC against these on their first screen. The numbers live in
`packages/kiwi-install-core/kiwi_install/requirements.py`.
