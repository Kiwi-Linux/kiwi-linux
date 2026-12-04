"""The install configuration (install.json) shared by Kinstaller and kiwiinstall.

Example:
{
  "version": 1,
  "firmware": "auto",                       # auto | uefi | bios
  "disk": {
    "mode": "erase",                        # erase | alongside | free | manual
    "device": "/dev/nvme0n1",
    "filesystem": "btrfs",                  # btrfs | ext4
    "bootloader": "grub",                   # grub | systemd-boot (UEFI only)
    "encrypt": false, "passphrase": "",
    "alongside": {"partition": "/dev/nvme0n1p3", "shrink_to_mib": 120000},
    "free": {"start_mib": null, "end_mib": null},      # null = largest free region
    "manual": [{"device": "/dev/sda2", "mountpoint": "/", "format": true, "filesystem": "btrfs"}],
    "efi_nvram": true                       # register the boot entry in firmware
  },
  "locale": "en_US.UTF-8",
  "keyboard": {"layout": "us", "variant": "", "model": "pc105"},
  "timezone": "Europe/Berlin",
  "hostname": "kiwi",
  "user": {"name": "anna", "fullname": "Anna", "password": "...", "password_hash": "", "autologin": false,
           "no_password": false},          # true: no password at all (login, sudo and admin prompts)
  "root_password": "",                      # empty: root account locked (use sudo)
  "branch": "testing",                      # stable | testing | sid
  "kernel_updates": true,
  "os_prober": true,                        # list other systems in the GRUB menu
  "source": "auto",                         # squashfs to install, auto = live medium
  "medium": "auto"                          # live medium (offline package pool)
}
"""
import copy
import json
import os
import re

DEFAULTS = {
    "version": 1,
    "firmware": "auto",
    "disk": {
        "mode": "erase",
        "device": "",
        "filesystem": "btrfs",
        "bootloader": "grub",
        "encrypt": False,
        "passphrase": "",
        "alongside": {"partition": "", "shrink_to_mib": 0},
        "free": {"start_mib": None, "end_mib": None},
        "manual": [],
        "efi_nvram": True,
    },
    "locale": "en_US.UTF-8",
    "keyboard": {"layout": "us", "variant": "", "model": "pc105"},
    "timezone": "UTC",
    "hostname": "kiwi",
    "user": {"name": "", "fullname": "", "password": "", "password_hash": "", "autologin": False,
             "no_password": False},
    "root_password": "",
    "branch": "testing",
    "kernel_updates": True,
    "os_prober": True,
    "source": "auto",
    "medium": "auto",
}

RESERVED_USERS = {
    "root", "daemon", "bin", "sys", "sync", "games", "man", "lp", "mail", "news", "uucp",
    "proxy", "www-data", "backup", "list", "irc", "nobody", "systemd-network", "messagebus",
    "sddm", "admin", "sudo", "users", "adm",
}
USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
HOST_RE = re.compile(r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)$")


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path):
    with open(path) as f:
        return merge(DEFAULTS, json.load(f))


def save(cfg, path, include_secrets=False):
    """Save a config. Plain-text passwords are replaced by hashes unless asked."""
    data = copy.deepcopy(cfg)
    if not include_secrets:
        pw = data["user"].get("password")
        if pw:
            from .users import hash_password
            data["user"]["password_hash"] = hash_password(pw)
            data["user"]["password"] = ""
        if data.get("root_password"):
            from .users import hash_password
            data["root_password_hash"] = hash_password(data["root_password"])
            data["root_password"] = ""
        data["disk"]["passphrase"] = ""
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    os.chmod(path, 0o600)


def firmware(cfg):
    fw = cfg.get("firmware", "auto")
    if fw in ("uefi", "bios"):
        return fw
    return "uefi" if os.path.isdir("/sys/firmware/efi") else "bios"


def validate(cfg):
    """Return a list of human-readable problems (empty = OK)."""
    errs = []
    d = cfg["disk"]
    fw = firmware(cfg)
    if d["mode"] not in ("erase", "alongside", "free", "manual"):
        errs.append(f"unknown disk mode '{d['mode']}'")
    if d["mode"] != "manual" and not d.get("device"):
        errs.append("no disk selected")
    if d["filesystem"] not in ("btrfs", "ext4"):
        errs.append("filesystem must be btrfs or ext4")
    if d["bootloader"] not in ("grub", "systemd-boot"):
        errs.append("bootloader must be grub or systemd-boot")
    if d["bootloader"] == "systemd-boot" and fw != "uefi":
        errs.append("systemd-boot needs a UEFI system; use GRUB on BIOS")
    if d["encrypt"] and not d.get("passphrase"):
        errs.append("encryption needs a passphrase")
    if d["encrypt"] and d["mode"] == "manual":
        errs.append("encryption is only available with automatic partitioning")
    if d["mode"] == "alongside":
        a = d["alongside"]
        if not a.get("partition"):
            errs.append("choose the partition to shrink")
        if not a.get("shrink_to_mib") or a["shrink_to_mib"] < 1024:
            errs.append("choose the new size of the partition to shrink")
    if d["mode"] == "manual":
        mps = [p.get("mountpoint") for p in d["manual"]]
        if "/" not in mps:
            errs.append("manual partitioning needs a partition mounted at /")
        if fw == "uefi" and "/boot/efi" not in mps:
            errs.append("manual partitioning on UEFI needs an EFI system partition at /boot/efi")
        if len(set(mps)) != len(mps):
            errs.append("a mount point is used twice")
    u = cfg["user"]
    if not USER_RE.match(u.get("name", "")):
        errs.append("user name must start with a letter and use only a-z, 0-9, '-' and '_'")
    elif u["name"] in RESERVED_USERS:
        errs.append(f"user name '{u['name']}' is reserved")
    if not u.get("no_password") and not (u.get("password") or u.get("password_hash")):
        errs.append("the user needs a password")
    if not HOST_RE.match(cfg.get("hostname", "")):
        errs.append("computer name may use letters, digits and '-' (max 63)")
    if cfg.get("branch") not in ("stable", "testing", "sid"):
        errs.append("branch must be stable, testing or sid")
    if not cfg.get("timezone") or not os.path.exists(os.path.join("/usr/share/zoneinfo", cfg["timezone"])):
        errs.append(f"unknown time zone '{cfg.get('timezone')}'")
    return errs
