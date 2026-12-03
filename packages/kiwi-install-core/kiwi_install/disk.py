"""Partitioning, encryption, formatting and mounting."""
import json
import os
import time

from . import probe
from .config import firmware
from .util import REPORTER, InstallError, output, run, settle

ESP_GUID = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
ROOT_TYPE = "8304"            # Linux x86-64 root (/)
ESP_MIB = 1024
BOOT_MIB = 1024
LUKS_NAME = "kiwiroot"

BTRFS_SUBVOLS = [            # (subvolume, mount point)
    ("@", "/"),
    ("@home", "/home"),
    ("@log", "/var/log"),
    ("@cache", "/var/cache"),
    ("@snapshots", "/.snapshots"),
]
BTRFS_OPTS = "noatime,compress=zstd:1"


class Layout:
    """What was created, for mounting, fstab and the bootloader."""

    def __init__(self, disk):
        self.disk = disk               # whole disk holding the root (for BIOS grub)
        self.root_part = None          # partition with the root filesystem (or LUKS)
        self.root_dev = None           # device to mount as / (mapper device if encrypted)
        self.esp = None                # EFI system partition
        self.boot = None               # separate /boot (encrypted installs)
        self.luks_uuid = None
        self.filesystem = "btrfs"
        self.extra = []                # manual mode: [(dev, mountpoint, fstype)]
        self.mounts = []               # [(dev, target_path, fstype, options)], in mount order


def _parts_of(disk):
    data = json.loads(output(["lsblk", "-J", "-o", "PATH,PARTN,TYPE", disk]))
    # Partitions are usually children of the disk, but without a udev database
    # (containers, some live setups) lsblk lists them next to it: accept both.
    found, todo = {}, list(data["blockdevices"])
    while todo:
        k = todo.pop()
        todo.extend(k.get("children") or [])
        if k["type"] == "part":
            n = k.get("partn") or _sysfs_partn(k["path"])
            if n:
                found[int(n)] = k["path"]
    return found


def _sysfs_partn(path):
    """Partition number from sysfs (lsblk leaves PARTN empty without udev)."""
    try:
        with open(f"/sys/class/block/{os.path.basename(path)}/partition") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def _reread(disk):
    run(["partprobe", disk], check=False)
    settle()


def _wait_for(path, timeout=10):
    end = time.time() + timeout
    while not os.path.exists(path):
        if time.time() > end:
            raise InstallError(f"device {path} did not appear")
        settle()


def _await_new_partition(disk, before, timeout=10):
    """Re-read the partition table until a partition not in `before` shows up."""
    end = time.time() + timeout
    while True:
        _reread(disk)
        new = set(_parts_of(disk)) - before
        if new:
            return new
        if time.time() > end:
            raise InstallError("the new partition did not appear")
        time.sleep(0.5)


def _new_gpt_partition(disk, start, end, typecode, name):
    """Create a GPT partition in [start, end] (sgdisk syntax), return its path."""
    before = set(_parts_of(disk))
    run(["sgdisk", "-n", f"0:{start}:{end}", "-t", f"0:{typecode}", "-c", f"0:{name}", disk])
    new = _await_new_partition(disk, before)
    path = _parts_of(disk)[new.pop()]
    _wait_for(path)
    return path


def _new_mbr_partition(disk, start_mib, size_mib, ptype="83"):
    before = set(_parts_of(disk))
    size = f"{size_mib}MiB" if size_mib else ""
    run(["sfdisk", "--append", "--no-reread", disk], input=f"{start_mib}MiB,{size},{ptype}\n")
    new = _await_new_partition(disk, before)
    path = _parts_of(disk)[new.pop()]
    _wait_for(path)
    return path


def _table(disk):
    return output(["lsblk", "-dno", "PTTYPE", disk]).strip()


def _existing_esp(disk):
    for d in probe.disks():
        if d["path"] == disk:
            for p in d["partitions"]:
                if p["esp"] and p["size"] >= 100 * 1024 * 1024:
                    return p["path"]
    return None


def _unmount_disk(disk):
    """Release everything on the target disk (automounts, swap, LUKS)."""
    data = json.loads(output(["lsblk", "-J", "-o", "PATH,TYPE,MOUNTPOINTS", disk]))

    def walk(n):
        for c in n.get("children") or []:
            yield from walk(c)
        yield n
    for n in (x for top in data["blockdevices"] for x in walk(top)):
        for m in n.get("mountpoints") or []:
            if m == "[SWAP]":
                run(["swapoff", n["path"]], check=False)
            elif m:
                run(["umount", "-R", m], check=False)
        if n["type"] == "crypt":
            run(["cryptsetup", "close", n["path"]], check=False)


# --- partitioning modes -------------------------------------------------------

def partition_erase(cfg, layout):
    disk = cfg["disk"]["device"]
    fw = firmware(cfg)
    encrypt = cfg["disk"]["encrypt"]
    REPORTER.log(f"Erasing {disk}")
    _unmount_disk(disk)
    run(["wipefs", "-a", disk])
    run(["sgdisk", "--zap-all", disk])
    run(["sgdisk", "-o", disk])
    _reread(disk)
    if fw == "uefi":
        layout.esp = _new_gpt_partition(disk, 0, f"+{ESP_MIB}M", "ef00", "EFI")
    else:
        _new_gpt_partition(disk, 0, "+1M", "ef02", "BIOS boot")
    if encrypt and cfg["disk"]["bootloader"] == "grub":
        layout.boot = _new_gpt_partition(disk, 0, f"+{BOOT_MIB}M", "8300", "Kiwi boot")
    layout.root_part = _new_gpt_partition(disk, 0, 0, ROOT_TYPE, "Kiwi Linux")


def _install_into_region(cfg, layout, start_mib, end_mib):
    """Create Kiwi's partitions inside a free region of the disk."""
    disk = cfg["disk"]["device"]
    fw = firmware(cfg)
    encrypt = cfg["disk"]["encrypt"]
    table = _table(disk)
    if table == "gpt":
        s = int(start_mib) + 1
        e = int(end_mib) - 1
        cur = s
        if fw == "uefi":
            layout.esp = _existing_esp(disk)
            if layout.esp:
                REPORTER.log(f"Using existing EFI system partition {layout.esp}")
            else:
                layout.esp = _new_gpt_partition(disk, f"{cur}M", f"{cur + ESP_MIB - 1}M", "ef00", "EFI")
                cur += ESP_MIB
        else:
            has_bios = any(p["parttype"] == "21686148-6449-6e6f-744e-656564454649"
                           for d in probe.disks() if d["path"] == disk for p in d["partitions"])
            if not has_bios:
                _new_gpt_partition(disk, f"{cur}M", f"{cur + 1}M", "ef02", "BIOS boot")
                cur += 2
        if encrypt and cfg["disk"]["bootloader"] == "grub":
            layout.boot = _new_gpt_partition(disk, f"{cur}M", f"{cur + BOOT_MIB - 1}M", "8300", "Kiwi boot")
            cur += BOOT_MIB
        layout.root_part = _new_gpt_partition(disk, f"{cur}M", f"{e}M", ROOT_TYPE, "Kiwi Linux")
    elif table == "dos":
        if fw == "uefi":
            layout.esp = _existing_esp(disk)
            if not layout.esp:
                raise InstallError("UEFI install on an MBR disk needs an existing EFI system partition")
        s = int(start_mib) + 1
        if encrypt and cfg["disk"]["bootloader"] == "grub":
            layout.boot = _new_mbr_partition(disk, s, BOOT_MIB)
            s += BOOT_MIB
        layout.root_part = _new_mbr_partition(disk, s, int(end_mib) - s - 1)
    else:
        raise InstallError(f"{disk} has no partition table; choose 'erase' instead")


def partition_free(cfg, layout):
    disk = cfg["disk"]["device"]
    want = cfg["disk"].get("free") or {}
    regions = probe.free_regions(disk, min_mib=probe.MIN_INSTALL_MIB)
    if want.get("start_mib") is not None:
        regions = [r for r in regions if r["start_mib"] <= want["start_mib"] + 1 and
                   (want.get("end_mib") is None or r["end_mib"] >= want["end_mib"] - 1)]
    if not regions:
        raise InstallError(f"no free space of at least {probe.MIN_INSTALL_MIB // 1024} GiB on {disk}")
    r = max(regions, key=lambda x: x["size_mib"])
    start = want.get("start_mib") if want.get("start_mib") is not None else r["start_mib"]
    end = want.get("end_mib") if want.get("end_mib") is not None else r["end_mib"]
    REPORTER.log(f"Installing into free space {start:.0f}-{end:.0f} MiB on {disk}")
    _install_into_region(cfg, layout, start, end)


def partition_alongside(cfg, layout):
    """Shrink an existing partition, then install into the space it frees."""
    disk = cfg["disk"]["device"]
    part = cfg["disk"]["alongside"]["partition"]
    new_mib = int(cfg["disk"]["alongside"]["shrink_to_mib"])
    fs = output(["lsblk", "-no", "FSTYPE", part]).strip()
    minimum = probe.min_size_mib(part)
    if minimum and new_mib < minimum:
        raise InstallError(f"{part} cannot be smaller than {minimum} MiB")
    REPORTER.log(f"Shrinking {part} ({fs}) to {new_mib} MiB")
    run(["umount", part], check=False)
    if fs == "ntfs":
        run(["ntfsresize", "--force", "--no-action", "--size", f"{new_mib}M", part])
        run(["ntfsresize", "--force", "--force", "--size", f"{new_mib}M", part], input="y\n")
    elif fs == "ext4":
        run(["e2fsck", "-f", "-y", part], check=False)
        run(["resize2fs", part, f"{new_mib}M"])
    elif fs == "btrfs":
        mnt = "/run/kiwi-shrink"
        os.makedirs(mnt, exist_ok=True)
        run(["mount", part, mnt])
        try:
            run(["btrfs", "filesystem", "resize", f"{new_mib}M", mnt])
        finally:
            run(["umount", mnt], check=False)
    else:
        raise InstallError(f"shrinking {fs or 'this'} partitions is not supported")
    num = str(_sysfs_partn(part) or output(["lsblk", "-no", "PARTN", part]).strip())
    # Shrink the partition itself (sfdisk keeps the start, type and GUID).
    run(["sfdisk", "--no-reread", "-N", num, disk], input=f",{new_mib}MiB\n")
    _reread(disk)
    if fs == "ntfs":
        run(["ntfsfix", "-d", part], check=False)
    # Install into the free space right after it.
    regions = probe.free_regions(disk, min_mib=probe.MIN_INSTALL_MIB)
    if not regions:
        raise InstallError("not enough free space after shrinking")
    pstart = float(output(["parted", "-m", "-s", disk, "unit", "MiB", "print"]).split(f"\n{num}:")[1].split(":")[0].rstrip("MiB"))
    after = [r for r in regions if r["start_mib"] >= pstart] or regions
    r = min(after, key=lambda x: x["start_mib"])
    _install_into_region(cfg, layout, r["start_mib"], r["end_mib"])


def partition_manual(cfg, layout):
    """Use partitions the user prepared; format the ones marked for it."""
    for p in cfg["disk"]["manual"]:
        mp, dev = p["mountpoint"], p["device"]
        if mp == "/":
            layout.root_part = dev
            layout.filesystem = p.get("filesystem") or "btrfs"
        elif mp == "/boot/efi":
            layout.esp = dev
        elif mp == "/boot":
            layout.boot = dev
        else:
            layout.extra.append((dev, mp, p.get("filesystem") or "ext4", p.get("format", False)))
    layout.disk = "/dev/" + output(["lsblk", "-no", "PKNAME", layout.root_part]).strip()


# --- encryption, formatting, mounting -------------------------------------------

def encrypt_root(cfg, layout):
    passphrase = cfg["disk"]["passphrase"]
    REPORTER.log("Encrypting the system partition (LUKS2)")
    run(["cryptsetup", "luksFormat", "--type", "luks2", "--batch-mode", "--key-file", "-",
         layout.root_part], input=passphrase)
    run(["cryptsetup", "open", "--key-file", "-", layout.root_part, LUKS_NAME], input=passphrase)
    layout.luks_uuid = output(["cryptsetup", "luksUUID", layout.root_part]).strip()
    layout.root_dev = f"/dev/mapper/{LUKS_NAME}"


def mkfs(dev, fstype, label):
    if fstype == "btrfs":
        run(["mkfs.btrfs", "-f", "-L", label, dev])
    elif fstype == "ext4":
        run(["mkfs.ext4", "-F", "-q", "-L", label, dev])
    elif fstype == "vfat":
        run(["mkfs.vfat", "-F", "32", "-n", label, dev])
    else:
        raise InstallError(f"unsupported filesystem {fstype}")


def format_all(cfg, layout, fresh_esp):
    d = cfg["disk"]
    if d["mode"] != "manual":
        layout.filesystem = d["filesystem"]
    if layout.esp and fresh_esp:
        mkfs(layout.esp, "vfat", "EFI")
    if layout.boot and (d["mode"] != "manual" or any(
            p["mountpoint"] == "/boot" and p.get("format") for p in d["manual"])):
        mkfs(layout.boot, "ext4", "kiwi-boot")
    if d["encrypt"]:
        encrypt_root(cfg, layout)
    else:
        layout.root_dev = layout.root_part
    root_format = d["mode"] != "manual" or any(p["mountpoint"] == "/" and p.get("format", True) for p in d["manual"])
    if root_format:
        mkfs(layout.root_dev, layout.filesystem, "kiwi")
    for dev, mp, fs, fmt in layout.extra:
        if fmt:
            mkfs(dev, fs, os.path.basename(mp) or "data")


def mount_all(layout, target):
    os.makedirs(target, exist_ok=True)
    if layout.filesystem == "btrfs":
        top = "/run/kiwi-btrfs-top"
        os.makedirs(top, exist_ok=True)
        run(["mount", layout.root_dev, top])
        existing = output(["btrfs", "subvolume", "list", top])
        for sv, _ in BTRFS_SUBVOLS:
            if f" path {sv}\n" not in existing + "\n":
                run(["btrfs", "subvolume", "create", f"{top}/{sv}"])
        run(["umount", top])
        for sv, mp in BTRFS_SUBVOLS:
            path = os.path.join(target, mp.lstrip("/"))
            os.makedirs(path, exist_ok=True)
            opts = f"subvol={sv},{BTRFS_OPTS}"
            run(["mount", "-o", opts, layout.root_dev, path])
            layout.mounts.append((layout.root_dev, mp, "btrfs", opts))
    else:
        run(["mount", "-o", "noatime", layout.root_dev, target])
        layout.mounts.append((layout.root_dev, "/", layout.filesystem, "noatime"))
    if layout.boot:
        path = os.path.join(target, "boot")
        os.makedirs(path, exist_ok=True)
        run(["mount", layout.boot, path])
        layout.mounts.append((layout.boot, "/boot", "ext4", "noatime"))
    if layout.esp:
        path = os.path.join(target, "boot/efi")
        os.makedirs(path, exist_ok=True)
        run(["mount", "-o", "umask=0077", layout.esp, path])
        layout.mounts.append((layout.esp, "/boot/efi", "vfat", "umask=0077"))
    for dev, mp, fs, _ in sorted(layout.extra, key=lambda e: e[1].count("/")):
        path = os.path.join(target, mp.lstrip("/"))
        os.makedirs(path, exist_ok=True)
        run(["mount", dev, path])
        layout.mounts.append((dev, mp, fs, "defaults"))


def prepare(cfg, target):
    """Run the configured partitioning mode; return a mounted Layout."""
    d = cfg["disk"]
    layout = Layout(d.get("device"))
    if d["mode"] == "erase":
        partition_erase(cfg, layout)
        fresh_esp = True
    elif d["mode"] == "free":
        partition_free(cfg, layout)
        fresh_esp = layout.esp is not None and output(["lsblk", "-no", "FSTYPE", layout.esp]).strip() != "vfat"
    elif d["mode"] == "alongside":
        partition_alongside(cfg, layout)
        fresh_esp = layout.esp is not None and output(["lsblk", "-no", "FSTYPE", layout.esp]).strip() != "vfat"
    else:
        partition_manual(cfg, layout)
        fresh_esp = any(p["mountpoint"] == "/boot/efi" and p.get("format") for p in d["manual"])
    REPORTER.step("format", "Creating file systems", 0.07)
    format_all(cfg, layout, fresh_esp)
    mount_all(layout, target)
    return layout


def uuid(dev):
    return output(["blkid", "-s", "UUID", "-o", "value", dev]).strip()


def unmount(target):
    run(["umount", "-R", target], check=False)
    if os.path.exists(f"/dev/mapper/{LUKS_NAME}"):
        run(["cryptsetup", "close", LUKS_NAME], check=False)
