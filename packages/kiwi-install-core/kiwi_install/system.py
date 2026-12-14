"""Copying and configuring the installed system, and the bootloader."""
import glob
import os
import re
import shutil
import subprocess

from . import disk as disklib
from .config import firmware
from .users import create_user
from .util import REPORTER, InstallError, output, run, write_file

LIVE_PACKAGES = ["live-boot", "live-boot-initramfs-tools", "live-boot-doc", "live-config",
                 "live-config-systemd", "live-config-doc", "live-tools", "user-setup",
                 "kinstaller", "kiwiinstall"]


# --- source ---------------------------------------------------------------------

def find_medium(cfg):
    m = cfg.get("medium", "auto")
    if m and m != "auto":
        return m
    for cand in ("/run/live/medium", "/lib/live/mount/medium"):
        if os.path.isdir(os.path.join(cand, "live")):
            return cand
    return None


def find_source(cfg):
    s = cfg.get("source", "auto")
    if s and s != "auto":
        return s
    medium = find_medium(cfg)
    if medium:
        sq = sorted(glob.glob(os.path.join(medium, "live", "*.squashfs")))
        if sq:
            return sq[0]
    raise InstallError("cannot find the system image (filesystem.squashfs); are you running the live system?")


def copy_system(cfg, target, p0, p1):
    src = find_source(cfg)
    REPORTER.log(f"Unpacking {src}")
    proc = subprocess.Popen(["unsquashfs", "-f", "-percentage", "-d", target, src],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        line = line.strip()
        if line.isdigit():
            REPORTER.progress(p0 + (p1 - p0) * int(line) / 100)
    if proc.wait() != 0:
        raise InstallError("copying the system failed (unsquashfs)")


# --- chroot ---------------------------------------------------------------------

class Chroot:
    """Bind-mount the API filesystems (and the live medium) into the target."""

    def __init__(self, target, medium=None, uefi=False):
        self.target, self.medium, self.uefi = target, medium, uefi
        self.mounted = []

    def _bind(self, src, rel, *extra):
        dst = os.path.join(self.target, rel)
        os.makedirs(dst, exist_ok=True)
        run(["mount", *extra, src, dst], quiet=True)
        self.mounted.append(dst)

    def __enter__(self):
        self._bind("/dev", "dev", "--bind")
        self._bind("/dev/pts", "dev/pts", "--bind")
        self._bind("proc", "proc", "-t", "proc")
        self._bind("sysfs", "sys", "-t", "sysfs")
        if self.uefi and os.path.isdir("/sys/firmware/efi/efivars"):
            self._bind("efivarfs", "sys/firmware/efi/efivars", "-t", "efivarfs")
        self._bind("tmpfs", "run", "-t", "tmpfs")
        if self.medium:
            self._bind(self.medium, "run/kiwi-medium", "--bind")
        # Name resolution for apt's network fallback: use the live system's
        # resolv.conf for the duration of the install, then put the original back.
        self.resolv = os.path.join(self.target, "etc/resolv.conf")
        self.resolv_backup = self.resolv + ".kiwi-install"
        if os.path.exists("/etc/resolv.conf"):
            if os.path.lexists(self.resolv):
                os.rename(self.resolv, self.resolv_backup)
            shutil.copyfile("/etc/resolv.conf", self.resolv)
        return self

    def __exit__(self, *exc):
        for m in reversed(self.mounted):
            run(["umount", "-l", m], check=False, quiet=True)
        if os.path.lexists(self.resolv_backup):
            if os.path.lexists(self.resolv):
                os.remove(self.resolv)
            os.rename(self.resolv_backup, self.resolv)


# --- configuration ----------------------------------------------------------------

def write_fstab(layout, target):
    lines = ["# /etc/fstab: created by the Kiwi Linux installer", "# <device> <mount point> <type> <options> <dump> <pass>"]
    for dev, mp, fs, opts in layout.mounts:
        u = disklib.uuid(dev)
        passno = "0" if fs == "btrfs" else ("1" if mp == "/" else "2")
        lines.append(f"UUID={u}\t{mp}\t{fs}\t{opts}\t0\t{passno}")
    write_file(os.path.join(target, "etc/fstab"), "\n".join(lines) + "\n")
    if layout.luks_uuid:
        write_file(os.path.join(target, "etc/crypttab"),
                   f"{disklib.LUKS_NAME}\tUUID={layout.luks_uuid}\tnone\tluks,discard\n")


def configure_locale(cfg, target):
    loc = cfg["locale"]
    gen = os.path.join(target, "etc/locale.gen")
    wanted = {loc, "en_US.UTF-8"}
    lines = []
    if os.path.exists(gen):
        with open(gen) as f:
            for line in f:
                name = line.lstrip("# ").split(" ")[0]
                lines.append(line.lstrip("# ") if name in wanted and line.startswith("#") else line)
    have = {l.split()[0] for l in lines if l.strip() and not l.startswith("#")}
    for w in wanted - have:
        lines.append(f"{w} UTF-8\n")
    write_file(gen, "".join(lines))
    run(["locale-gen"], chroot=target)
    write_file(os.path.join(target, "etc/default/locale"), f"LANG={loc}\n")
    write_file(os.path.join(target, "etc/locale.conf"), f"LANG={loc}\n")


def configure_keyboard(cfg, target):
    kb = cfg["keyboard"]
    write_file(os.path.join(target, "etc/default/keyboard"),
               f'XKBMODEL="{kb.get("model") or "pc105"}"\nXKBLAYOUT="{kb["layout"]}"\n'
               f'XKBVARIANT="{kb.get("variant") or ""}"\nXKBOPTIONS=""\nBACKSPACE="guess"\n')
    write_file(os.path.join(target, "etc/X11/xorg.conf.d/00-keyboard.conf"),
               'Section "InputClass"\n    Identifier "system-keyboard"\n    MatchIsKeyboard "on"\n'
               f'    Option "XkbLayout" "{kb["layout"]}"\n    Option "XkbModel" "{kb.get("model") or "pc105"}"\n'
               f'    Option "XkbVariant" "{kb.get("variant") or ""}"\nEndSection\n')


def configure_time_and_host(cfg, target):
    tz = cfg["timezone"]
    lt = os.path.join(target, "etc/localtime")
    if os.path.lexists(lt):
        os.remove(lt)
    os.symlink(f"/usr/share/zoneinfo/{tz}", lt)
    write_file(os.path.join(target, "etc/timezone"), tz + "\n")
    host = cfg["hostname"]
    write_file(os.path.join(target, "etc/hostname"), host + "\n")
    write_file(os.path.join(target, "etc/hosts"),
               f"127.0.0.1\tlocalhost\n127.0.1.1\t{host}\n\n"
               "::1\tlocalhost ip6-localhost ip6-loopback\nff02::1\tip6-allnodes\nff02::2\tip6-allrouters\n")


def remove_live_bits(target):
    installed = output(["dpkg-query", "-W", "-f=${Package} ${db:Status-Abbrev}\n"], chroot=target)
    present = [l.split()[0] for l in installed.splitlines() if len(l.split()) > 1 and l.split()[1] == "ii"]
    purge = [p for p in LIVE_PACKAGES if p in present]
    if purge:
        run(["apt-get", "-y", "purge", *purge], chroot=target)
    for f in ("usr/lib/live/config/2000-kiwi-live", "etc/sddm.conf"):
        p = os.path.join(target, f)
        if os.path.lexists(p):
            os.remove(p)
    # Fresh identity for the new machine
    write_file(os.path.join(target, "etc/machine-id"), "")
    dbus_id = os.path.join(target, "var/lib/dbus/machine-id")
    if os.path.lexists(dbus_id):
        os.remove(dbus_id)
        os.symlink("/etc/machine-id", dbus_id)


def configure_snapper(layout, target):
    """Snapper 'root' config on the @snapshots subvolume (btrfs only)."""
    if layout.filesystem != "btrfs":
        return
    snaps = os.path.join(target, ".snapshots")
    run(["umount", snaps])
    os.rmdir(snaps)
    run(["snapper", "--no-dbus", "-c", "root", "create-config", "/"], chroot=target)
    # snapper made a nested .snapshots subvolume; replace it with @snapshots
    run(["btrfs", "subvolume", "delete", snaps])
    os.makedirs(snaps)
    run(["mount", "-o", f"subvol=@snapshots,{disklib.BTRFS_OPTS}", layout.root_dev, snaps])
    os.chmod(snaps, 0o750)
    conf = os.path.join(target, "etc/snapper/configs/root")
    with open(conf) as f:
        text = f.read()
    for key, val in (("TIMELINE_CREATE", "no"), ("NUMBER_LIMIT", "15"), ("NUMBER_LIMIT_IMPORTANT", "5"),
                     ("ALLOW_GROUPS", "sudo")):
        text = re.sub(rf'^{key}=.*$', f'{key}="{val}"', text, flags=re.M)
    write_file(conf, text, 0o640)
    run(["systemctl", "enable", "snapper-cleanup.timer"], chroot=target, check=False)
    run(["systemctl", "disable", "snapper-timeline.timer"], chroot=target, check=False)
    if os.path.exists(os.path.join(target, "usr/lib/systemd/system/grub-btrfsd.service")):
        run(["systemctl", "enable", "grub-btrfsd.service"], chroot=target, check=False)


def configure_kiwi(cfg, target):
    run(["kiwi-branch", "init", cfg["branch"]], chroot=target)
    if os.path.exists(os.path.join(target, "usr/sbin/kiwi-kernel-update")):
        action = "enable" if cfg.get("kernel_updates", True) else "disable"
        run(["systemctl", action, "kiwi-kernel-update.timer"], chroot=target, check=False)


# --- bootloader -------------------------------------------------------------------

def _pool_apt(target):
    """apt options that use only the live medium's offline package pool."""
    medium = os.path.join(target, "run/kiwi-medium")
    dists = os.path.join(medium, "dists")
    if not os.path.isdir(dists):
        return None
    suites = [d for d in os.listdir(dists) if os.path.isdir(os.path.join(dists, d)) and not os.path.islink(os.path.join(dists, d))]
    if not suites:
        return None
    comps = []
    rel = os.path.join(dists, suites[0], "Release")
    if os.path.exists(rel):
        with open(rel) as f:
            for line in f:
                if line.startswith("Components:"):
                    comps = line.split()[1:]
    lst = os.path.join(target, "run/kiwi-pool.list")
    write_file(lst, f"deb [trusted=yes] file:/run/kiwi-medium {suites[0]} {' '.join(comps or ['main'])}\n")
    return ["-o", "Dir::Etc::sourcelist=/run/kiwi-pool.list", "-o", "Dir::Etc::sourceparts=-",
            "-o", "APT::Get::List-Cleanup=0"]


def install_from_pool(target, packages):
    opts = _pool_apt(target)
    if opts:
        run(["apt-get", *opts, "update"], chroot=target)
        r = run(["apt-get", *opts, "-y", "--no-install-recommends", "install", *packages], chroot=target, check=False)
        if r.returncode == 0:
            return
        REPORTER.log("offline package pool incomplete, trying the network")
    run(["apt-get", "update"], chroot=target)
    run(["apt-get", "-y", "--no-install-recommends", "install", *packages], chroot=target)


def kernel_cmdline(layout):
    parts = [f"root=UUID={disklib.uuid(layout.root_dev)}", "rw"]
    if layout.filesystem == "btrfs":
        parts.append("rootflags=subvol=@")
    parts += ["quiet", "splash"]
    return " ".join(parts)


def configure_grub_defaults(target, os_prober=True):
    path = os.path.join(target, "etc/default/grub")
    text = open(path).read() if os.path.exists(path) else ""

    def setv(key, val):
        nonlocal text
        if re.search(rf"^#?\s*{key}=", text, flags=re.M):
            text = re.sub(rf"^#?\s*{key}=.*$", f"{key}={val}", text, count=1, flags=re.M)
        else:
            text += f"{key}={val}\n"
    setv("GRUB_DISTRIBUTOR", '"Kiwi Linux"')
    setv("GRUB_TIMEOUT", "3")
    setv("GRUB_CMDLINE_LINUX_DEFAULT", '"quiet splash"')
    # os-prober adds other installed systems (Windows, other Linux) to the menu
    setv("GRUB_DISABLE_OS_PROBER", "false" if os_prober else "true")
    write_file(path, text)


def install_grub(cfg, layout, target):
    fw = firmware(cfg)
    configure_grub_defaults(target, cfg.get("os_prober", True))
    if fw == "uefi":
        install_from_pool(target, ["grub-efi-amd64"])
        args = ["grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi",
                "--bootloader-id=kiwi", "--recheck"]
        if not cfg["disk"].get("efi_nvram", True):
            args.append("--no-nvram")
        run(args, chroot=target)
        # Fallback path (EFI/BOOT/BOOTX64.EFI) for firmware that forgets boot entries
        run(["grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi",
             "--removable", "--no-nvram"], chroot=target)
    else:
        install_from_pool(target, ["grub-pc"])
        run(["grub-install", "--target=i386-pc", "--recheck", layout.disk], chroot=target)
        byid = _disk_by_id(layout.disk) or layout.disk
        run(["debconf-set-selections"], chroot=target,
            input=f"grub-pc grub-pc/install_devices multiselect {byid}\n")
    run(["update-grub"], chroot=target)


def _disk_by_id(dev):
    for p in glob.glob("/dev/disk/by-id/*"):
        if "-part" not in p and os.path.realpath(p) == os.path.realpath(dev):
            return p
    return None


def install_systemd_boot(cfg, layout, target):
    write_file(os.path.join(target, "etc/kernel/cmdline"), kernel_cmdline(layout) + "\n")
    # systemd-boot pulls in the signed or unsigned EFI binaries, whichever the pool has
    install_from_pool(target, ["systemd-boot"])
    args = ["bootctl", "install", "--esp-path=/boot/efi"]
    if not cfg["disk"].get("efi_nvram", True):
        args.append("--no-variables")
    run(args, chroot=target)
    for vmlinuz in sorted(glob.glob(os.path.join(target, "boot/vmlinuz-*"))):
        ver = os.path.basename(vmlinuz)[len("vmlinuz-"):]
        run(["kernel-install", "add", ver, f"/boot/vmlinuz-{ver}", f"/boot/initrd.img-{ver}"], chroot=target)
    # The first match is the newest kernel. Not "@saved": that stays on the kernel used
    # last, so kernel updates would never start.
    path = os.path.join(target, "etc/kernel/entry-token")
    default = open(path).read().strip() + "-*" if os.path.exists(path) else "*"
    write_file(os.path.join(target, "boot/efi/loader/loader.conf"),
               f"timeout 3\ndefault {default}\nconsole-mode keep\neditor no\n")


def install_bootloader(cfg, layout, target):
    if cfg["disk"]["bootloader"] == "systemd-boot":
        install_systemd_boot(cfg, layout, target)
    else:
        install_grub(cfg, layout, target)
    # The offline pool's package lists are not needed after installation
    for f in glob.glob(os.path.join(target, "var/lib/apt/lists/_run_kiwi-medium_*")):
        os.remove(f)


def rebuild_initramfs(target):
    run(["update-initramfs", "-c", "-k", "all"], chroot=target, check=False)
    run(["update-initramfs", "-u", "-k", "all"], chroot=target)
