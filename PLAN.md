# Kiwi Linux — Project Plan

Debian-based, KDE Plasma 6, systemd + glibc, CachyOS (BORE) kernel. x86_64 only.
Mascot: **Kiwi the Bird**. Logo: **kiwi fruit**.

## Agreed decisions

| Topic | Decision |
|---|---|
| GUI stack | Python 3 + PySide6 / QML (Kirigami style) for all GUI apps |
| Kernel | GitHub Actions rebuilds `linux-cachyos` (BORE) from CachyOS patches + config with Debian GCC → `.deb` in the Kiwi apt repo. DKMS/NVIDIA safe. |
| Installer default | Btrfs (subvolumes `@`, `@home`, `@log`, `@cache`, `@snapshots`) + Snapper + GRUB + grub-btrfs. ext4 and systemd-boot selectable. |
| Branch switching | Stable / Testing / Sid. Upward = repoint sources + `apt full-upgrade`. Downward = repoint sources + `full-upgrade` only (no forced downgrade); the system "catches up" over time. User is told so. |
| ISO default branch | Debian Testing |
| Build host | `live-build` inside a privileged Debian Docker container (host is Fedora) |
| GitHub org | `Kiwi-Linux` — main repo `Kiwi-Linux/kiwi-linux`, apt repo served at `https://kiwi-linux.github.io/apt` |
| Package manager | **Kiwi Orchard** (`orchard` CLI) |
| Website | `website/` → `Kiwi-Linux/kiwi-linux.github.io`; simple static product page, dark-green accent, no gradients/effects |

## Repository layout

```
KiwiLinux/
├── PLAN.md
├── website/                # kiwi-linux.github.io (static site)
├── build/                  # ISO build: Dockerfile, live-build config, build.sh
├── packages/               # one Debian source package per component
│   ├── kiwi-artwork/       # logo, mascot, wallpaper, Plymouth, SDDM, Plasma look-and-feel
│   ├── kiwi-base/          # os-release, apt sources/keyring, branch-switch helper, defaults
│   ├── kiwi-install-core/  # shared installer backend (JSON config → installed system)
│   ├── kinstaller/         # GUI installer (PySide6/QML)
│   ├── kiwiinstall/        # TUI installer (archinstall-like)
│   ├── kiwi-welcome/       # first-boot welcome / setup app
│   ├── kiwi-orchard/       # apt + Flatpak package manager (Shelly-like)
│   ├── kiwi-nest/          # snapshots: list, restore, storage (Snapper/Btrfs)
│   └── kiwi-kernel-update/ # boot-time CachyOS kernel updater (systemd)
├── kernel/                 # linux-cachyos .deb build scripts
└── .github/workflows/      # kernel CI, package CI, apt repo publishing, ISO CI
```

## Components

**kiwi-base**: `/etc/os-release` (ID=kiwi, ID_LIKE=debian), Kiwi apt repo + signing key,
`kiwi-branch` CLI (privileged helper used by Welcome: rewrites deb822 sources for
stable/testing/sid, takes a Snapper snapshot, runs `apt full-upgrade`), Flathub remote.

**kiwi-install-core**: Python library + CLI `kiwi-install --config install.json`.
Steps: partition → format → mount subvols → unsquash live rootfs → fstab →
locale/keyboard/timezone → user + sudo → bootloader → snapper config → remove live-only pkgs.
Emits JSON progress events on stdout so both frontends consume it identically.

**kinstaller**: Welcome → Language/Keyboard → Timezone → Disk (Erase / Alongside / Manual) →
User → Summary → Install (progress, Kiwi animation) → Done. Builds an `install.json`,
runs core via pkexec. "Drop to terminal installer" button opens `kiwiinstall`.

**kiwiinstall**: Menu-driven TUI (archinstall-style) producing the same `install.json`;
supports `--config file.json` for unattended installs and `--save-config`.

**kiwi-welcome**: Pages — Welcome · Debian branch · Kernel auto-update toggle ·
Drivers (NVIDIA etc.) · App categories (Browsers, Gaming, Development, Office, Media,
Creative, Communication, Utilities; each entry apt or Flatpak) · Flathub · Finish.
Autostarts on first login; "show on startup" toggle.

**kiwi-orchard** (package manager): unified search over apt + Flatpak, app details,
install/remove, updates view (apt + Flatpak), source badges. Root actions through a
small polkit-authorized helper (`kiwi-orchard-helper`). Also a `orchard` CLI.

**kiwi-nest** (snapshots): lists Snapper's snapshots, restores the whole system (swaps `@`
for a writable copy and fixes the boot menu) or single files, disk check, cleanup limits.
Root actions through `nest-helper` (polkit).

**kiwi-kernel-update**: `kiwi-kernel-update.service` (oneshot, after network-online,
timeout-bounded) → `apt-get update` limited to the Kiwi repo → installs newer
`linux-image-cachyos` if present, keeps previous kernel as fallback, notifies the user.
Enabled/disabled from Kiwi Welcome (`systemctl enable/disable`). Config in `/etc/kiwi/kernel-update.conf`.

**kiwi-artwork**: SVG kiwi-fruit logo, SVG Kiwi-the-bird mascot (used in installer,
welcome, Plymouth), wallpapers, SDDM theme, Plymouth theme, Plasma color scheme
+ look-and-feel package, GRUB theme.

## Build steps (order of work)

1. ✅ Repo skeleton + artwork (logo, mascot, colours) + `kiwi-base` + website
2. ✅ ISO build pipeline (Docker + live-build) producing a bootable Plasma live ISO with Kiwi branding
   - `build/build.sh [--branch stable|testing|sid] [--no-packages] [--clean]` → `out/iso/`
   - `build/test-vm.sh [--bios] [--disk 40G] [--headless DIR]` boots it in QEMU/KVM
3. ✅ Kernel: `linux-cachyos` .deb build script + CI workflow + `kiwi-kernel-update`
   - `kernel/build.sh` builds locally → `out/kernel/`; CI in `Kiwi-Linux/apt` (`apt-repo/` here) every 6 h
   - apt repo: .debs as release assets, signed index deployed to Pages (`https://kiwi-linux.github.io/apt`)
   - Secure Boot: not supported yet (unsigned kernel). Future: MOK-signed kernel + shim.
4. ✅ `kiwi-install-core` + `kiwiinstall` (TUI) — installs tested with `build/test/install-test.sh`
   (UEFI+Btrfs+GRUB, BIOS+ext4+GRUB, UEFI+LUKS+systemd-boot) and booted in QEMU
5. ✅ `kinstaller` (GUI)
6. ✅ `kiwi-orchard` (package manager: `kiwi-orchard` window + `orchard` CLI, AppStream catalog over apt + Flathub)
7. ✅ `kiwi-welcome`
8. Apt repo publishing CI ✅, ISO CI ✅ (`.github/workflows/iso.yml`), README ✅;
   ISO hosting on SourceForge (`X.Y.Z/`, `weekly/<branch>/`; needs the `SF_*` secrets); open: more polish
