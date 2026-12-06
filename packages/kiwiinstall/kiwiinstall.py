#!/usr/bin/python3
"""kiwiinstall: menu-driven terminal installer for Kiwi Linux.

  kiwiinstall                         interactive menu
  kiwiinstall --config install.json   start from a saved configuration
  kiwiinstall --config install.json --unattended   install without questions
  kiwiinstall --dry-run               show the resulting configuration, install nothing

Configurations are the same install.json files Kinstaller uses.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from kiwi_install import config as cfglib
from kiwi_install import probe

TITLE = "Kiwi Linux installer"
GIB = 1024 ** 3
MIB = 1024 ** 2
COMMON_LOCALES = ["en_US.UTF-8", "en_GB.UTF-8", "de_DE.UTF-8", "fr_FR.UTF-8", "es_ES.UTF-8",
                  "it_IT.UTF-8", "pt_BR.UTF-8", "nl_NL.UTF-8", "pl_PL.UTF-8", "ru_RU.UTF-8",
                  "uk_UA.UTF-8", "cs_CZ.UTF-8", "sv_SE.UTF-8", "tr_TR.UTF-8", "ja_JP.UTF-8",
                  "zh_CN.UTF-8", "ko_KR.UTF-8"]


# --- whiptail helpers -------------------------------------------------------------

def _size():
    cols, rows = shutil.get_terminal_size((80, 24))
    return max(20, rows - 4), max(60, min(cols - 4, 100))


def wt(*args):
    """Run whiptail; return (ok, answer)."""
    h, w = _size()
    cmd = ["whiptail", "--title", TITLE, "--backtitle", "Kiwi Linux · terminal installer"] + list(args)
    # whiptail draws on the terminal and writes the answer to stderr
    cmd = [str(c).replace("{H}", str(h)).replace("{W}", str(w)) for c in cmd]
    r = subprocess.run(cmd, stderr=subprocess.PIPE, text=True)
    return r.returncode == 0, r.stderr.strip()


def menu(text, items, default=None):
    """items: [(tag, description)]. Returns the tag or None."""
    h, w = _size()
    args = ["--menu", text, "{H}", "{W}", str(max(1, h - 8))]
    if default:
        args = ["--default-item", default] + args
    for tag, desc in items:
        args += [tag, desc]
    ok, ans = wt(*args)
    return ans if ok else None


def inputbox(text, init=""):
    ok, ans = wt("--inputbox", text, "10", "{W}", init)
    return ans if ok else None


def password(text):
    while True:
        ok, a = wt("--passwordbox", text, "10", "{W}")
        if not ok:
            return None
        ok, b = wt("--passwordbox", "Type it again to confirm:", "10", "{W}")
        if not ok:
            return None
        if a and a == b:
            return a
        msg("The two entries do not match (or are empty). Try again.")


def yesno(text, default_no=False):
    args = ["--yesno", text, "{H}", "{W}"]
    if default_no:
        args.insert(0, "--defaultno")
    return wt(*args)[0]


def msg(text):
    wt("--msgbox", text, "{H}", "{W}")


def human(nbytes):
    return f"{nbytes / GIB:.1f} GiB" if nbytes >= GIB else f"{nbytes / MIB:.0f} MiB"


# --- settings -----------------------------------------------------------------------

class Installer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.fw = cfglib.firmware(cfg)

    # Language / keyboard / time ------------------------------------------------
    def pick_locale(self):
        items = [(l, "") for l in COMMON_LOCALES] + [("other", "Show all languages...")]
        sel = menu("System language:", items, self.cfg["locale"] if self.cfg["locale"] in COMMON_LOCALES else None)
        if sel == "other":
            sel = menu("All languages:", [(l, "") for l in probe.locales()], self.cfg["locale"])
        if sel:
            self.cfg["locale"] = sel

    def pick_keyboard(self):
        maps = probe.keymaps()
        lay = menu("Keyboard layout:", [(m["layout"], m["description"]) for m in maps], self.cfg["keyboard"]["layout"])
        if not lay:
            return
        variants = next((m["variants"] for m in maps if m["layout"] == lay), [])
        var = ""
        if variants:
            v = menu(f"Variant of '{lay}':", [("default", "Default")] + [(x["name"], x["description"]) for x in variants])
            var = "" if v in (None, "default") else v
        self.cfg["keyboard"].update({"layout": lay, "variant": var})
        if os.environ.get("DISPLAY") is None:
            subprocess.run(["loadkeys", lay], capture_output=True)

    def pick_timezone(self):
        zones = probe.timezones()
        regions = sorted({z.split("/")[0] for z in zones if "/" in z}) + ["UTC"]
        cur = self.cfg["timezone"]
        reg = menu("Time zone region:", [(r, "") for r in regions], cur.split("/")[0])
        if not reg:
            return
        if reg == "UTC":
            self.cfg["timezone"] = "UTC"
            return
        cities = [z for z in zones if z.startswith(reg + "/")]
        city = menu(f"Time zone in {reg}:", [(c.split("/", 1)[1], "") for c in cities],
                    cur.split("/", 1)[1] if cur.startswith(reg + "/") else None)
        if city:
            self.cfg["timezone"] = f"{reg}/{city}"

    # Disk -------------------------------------------------------------------------
    def disk_summary(self):
        d = self.cfg["disk"]
        if d["mode"] == "manual":
            return f"manual ({len(d['manual'])} partitions)"
        if not d["device"]:
            return "not chosen"
        what = {"erase": "erase whole disk", "alongside": "alongside (shrink "
                + os.path.basename(d["alongside"].get("partition") or "?") + ")",
                "free": "use free space"}[d["mode"]]
        return f"{d['device']}: {what}"

    def pick_disk(self):
        disks = [x for x in probe.disks() if not x["live_medium"]]
        if not disks:
            msg("No disk found to install to.")
            return
        items = [(x["path"], f"{human(x['size'])}  {x['model'] or x['transport'] or ''}") for x in disks]
        dev = menu("Install Kiwi Linux on which disk?", items, self.cfg["disk"]["device"] or None)
        if not dev:
            return
        disk = next(x for x in disks if x["path"] == dev)
        modes = [("erase", "Erase the disk and install Kiwi Linux")]
        shrinkable = [p for p in disk["partitions"] if p["fstype"] in ("ntfs", "ext4", "btrfs")]
        if shrinkable:
            modes.append(("alongside", "Install alongside: shrink a partition to make room"))
        if any(r["size_mib"] >= probe.MIN_INSTALL_MIB for r in disk["free"]):
            modes.append(("free", "Use the free (unpartitioned) space"))
        modes.append(("manual", "Manual: choose partitions and mount points yourself"))
        mode = menu(f"How should {dev} be used?", modes)
        if not mode:
            return
        d = self.cfg["disk"]
        d["device"], d["mode"] = dev, mode
        if mode == "alongside":
            self._pick_shrink(shrinkable)
        elif mode == "manual":
            self._manual(disk)

    def _pick_shrink(self, parts):
        items = [(p["path"], f"{p['fstype']}  {human(p['size'])}  {p['label'] or ''}") for p in parts]
        part = menu("Which partition should be shrunk to make room?", items)
        if not part:
            return
        size = next(p["size"] for p in parts if p["path"] == part) // MIB
        minimum = probe.min_size_mib(part) or 0
        room = size - minimum
        if room < probe.MIN_INSTALL_MIB:
            msg(f"{part} cannot give up enough space (Kiwi Linux needs at least "
                f"{probe.MIN_INSTALL_MIB // 1024} GiB).")
            return
        suggest = max(minimum, size - max(probe.MIN_INSTALL_MIB, room // 2))
        ans = inputbox(f"{part} is {size // 1024} GiB. It can shrink to {minimum // 1024 + 1} GiB at most.\n\n"
                       "New size of the existing partition in GiB:", str(suggest // 1024))
        try:
            new = int(float(ans) * 1024)
        except (TypeError, ValueError):
            return
        if new < minimum or size - new < probe.MIN_INSTALL_MIB:
            msg("That size does not leave a valid amount of space.")
            return
        self.cfg["disk"]["alongside"] = {"partition": part, "shrink_to_mib": new}

    def _manual(self, disk):
        d = self.cfg["disk"]
        if yesno("Do you want to edit the partitions first (cfdisk)?"):
            subprocess.run(["cfdisk", disk["path"]])
            disk = next(x for x in probe.disks() if x["path"] == disk["path"])
        assign = {p["device"]: p for p in d["manual"]}
        while True:
            items = []
            for p in disk["partitions"]:
                a = assign.get(p["path"])
                role = f"→ {a['mountpoint']} ({'format ' + a['filesystem'] if a.get('format') else 'keep'})" if a else ""
                items.append((p["path"], f"{p['fstype'] or '-':6} {human(p['size']):>10}  {role}"))
            items.append(("done", "Done"))
            sel = menu("Assign mount points (/ is required"
                       + (", and /boot/efi on UEFI" if self.fw == "uefi" else "") + "):", items)
            if sel in (None, "done"):
                break
            mps = [("/", "System"), ("/home", "Personal files"), ("/boot", "Boot files"),
                   ("/boot/efi", "EFI system partition"), ("other", "Other..."), ("none", "Do not use")]
            mp = menu(f"Mount {sel} at:", mps)
            if mp is None:
                continue
            if mp == "none":
                assign.pop(sel, None)
                continue
            if mp == "other":
                mp = inputbox("Mount point (for example /data):", "/")
                if not mp or not mp.startswith("/"):
                    continue
            if mp == "/boot/efi":
                fmt = yesno(f"Format {sel} (FAT32)? Say No to keep an existing EFI partition shared with another system.",
                            default_no=True)
                assign[sel] = {"device": sel, "mountpoint": mp, "format": fmt, "filesystem": "vfat"}
                continue
            fs = menu(f"File system for {mp}:", [("btrfs", "Btrfs (snapshots)"), ("ext4", "ext4"),
                                                 ("keep", "Keep the existing data (no format)")])
            if fs is None:
                continue
            if fs == "keep":
                cur = next(p["fstype"] for p in disk["partitions"] if p["path"] == sel)
                assign[sel] = {"device": sel, "mountpoint": mp, "format": False, "filesystem": cur}
            else:
                assign[sel] = {"device": sel, "mountpoint": mp, "format": True, "filesystem": fs}
        d["manual"] = list(assign.values())

    def pick_filesystem(self):
        sel = menu("File system for Kiwi Linux:", [
            ("btrfs", "Btrfs with automatic snapshots (recommended)"),
            ("ext4", "ext4, classic, no snapshots")], self.cfg["disk"]["filesystem"])
        if sel:
            self.cfg["disk"]["filesystem"] = sel

    def pick_bootloader(self):
        items = [("grub", "GRUB: boot menu with snapshots and other systems (recommended)")]
        if self.fw == "uefi":
            items.append(("systemd-boot", "systemd-boot: simple and fast (UEFI only)"))
        sel = menu("Boot loader:", items, self.cfg["disk"]["bootloader"])
        if sel:
            self.cfg["disk"]["bootloader"] = sel

    def pick_encryption(self):
        d = self.cfg["disk"]
        if yesno("Encrypt the system partition (LUKS2)?\n\nYou will need the passphrase every time "
                 "the computer starts. If you forget it, your data cannot be recovered.", default_no=not d["encrypt"]):
            pw = password("Encryption passphrase:")
            if pw:
                d["encrypt"], d["passphrase"] = True, pw
        else:
            d["encrypt"], d["passphrase"] = False, ""

    # Identity --------------------------------------------------------------------
    def pick_hostname(self):
        h = inputbox("Computer name (shown on the network):", self.cfg["hostname"])
        if h:
            self.cfg["hostname"] = h

    def pick_user(self):
        u = self.cfg["user"]
        full = inputbox("Your full name:", u.get("fullname", ""))
        if full is None:
            return
        suggestion = u.get("name") or "".join(c for c in full.split(" ")[0].lower() if c.isalnum()) or "user"
        name = inputbox("User name (used to log in):", suggestion)
        if not name:
            return
        if not cfglib.USER_RE.match(name) or name in cfglib.RESERVED_USERS:
            msg("User names start with a letter and use a-z, 0-9, '-' and '_'.")
            return
        if yesno(f"Protect {name} with a password?\n\nNo: no password at all. Anyone at this computer "
                 "can log in and change the system, and sudo never asks."):
            pw = password(f"Password for {name}:")
            if pw is None:
                return
            u.update({"fullname": full, "name": name, "password": pw, "password_hash": "", "no_password": False})
        else:
            u.update({"fullname": full, "name": name, "password": "", "password_hash": "", "no_password": True})
        u["autologin"] = yesno("Log in automatically when the computer starts?", default_no=True)

    def pick_root(self):
        if yesno("Set a separate root password?\n\nNo (recommended): the root account stays locked and "
                 "your user administers the system with sudo.", default_no=True):
            pw = password("Root password:")
            if pw:
                self.cfg["root_password"] = pw
        else:
            self.cfg["root_password"] = ""

    def pick_branch(self):
        sel = menu("Debian branch to follow:", [
            ("stable", "Stable: changes rarely, security and bug fixes"),
            ("testing", "Testing: recent software, tried for a while (recommended)"),
            ("sid", "Sid: newest packages first")], self.cfg["branch"])
        if sel:
            self.cfg["branch"] = sel

    def toggle_kernel_updates(self):
        self.cfg["kernel_updates"] = yesno(
            "Check for a new CachyOS kernel after every boot and install it automatically?",
            default_no=not self.cfg["kernel_updates"])

    # Save / load / install ---------------------------------------------------------
    def save(self):
        path = inputbox("Save the configuration to (passwords are stored as hashes; "
                        "the encryption passphrase is not saved):", "/root/kiwi-install.json")
        if path:
            cfglib.save(self.cfg, path)
            msg(f"Saved to {path}")

    def load(self):
        path = inputbox("Load a configuration from:", "/root/kiwi-install.json")
        if path:
            try:
                self.cfg = cfglib.load(path)
            except (OSError, ValueError) as e:
                msg(f"Could not load {path}:\n{e}")

    def summary(self):
        c, d = self.cfg, self.cfg["disk"]
        return "\n".join([
            f"Disk:          {self.disk_summary()}",
            f"File system:   {d['filesystem']}{'  (encrypted)' if d['encrypt'] else ''}",
            f"Boot loader:   {d['bootloader']} ({self.fw.upper()})",
            f"Language:      {c['locale']}",
            f"Keyboard:      {c['keyboard']['layout']} {c['keyboard'].get('variant') or ''}",
            f"Time zone:     {c['timezone']}",
            f"Computer name: {c['hostname']}",
            f"User:          {c['user'].get('name') or '-'}",
            f"Debian branch: {c['branch']}",
            f"Kernel updates:{' on' if c['kernel_updates'] else ' off'}",
        ])

    def install(self, ask=True):
        errs = cfglib.validate(self.cfg)
        if errs:
            if ask:
                msg("Please fix these first:\n\n- " + "\n- ".join(errs))
            else:
                print("Configuration problems:\n- " + "\n- ".join(errs), file=sys.stderr)
            return False
        d = self.cfg["disk"]
        warn = {"erase": f"ALL DATA ON {d['device']} WILL BE ERASED.",
                "alongside": f"{d['alongside']['partition']} will be shrunk. Make sure you have a backup.",
                "free": "Kiwi Linux will be installed into the free space.",
                "manual": "Partitions marked for formatting will be erased."}[d["mode"]]
        if ask and not yesno(f"{self.summary()}\n\n{warn}\n\nStart the installation?", default_no=True):
            return False
        fd, path = tempfile.mkstemp(prefix="kiwi-install-", suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump(self.cfg, f)
        os.system("clear")
        print("Installing Kiwi Linux. This takes a few minutes.\n")
        r = subprocess.run(["kiwi-install", "install", "--config", path])
        os.remove(path)
        if r.returncode != 0:
            print("\nThe installation failed. Details: /var/log/kiwi-install.log")
            input("Press Enter to go back to the menu...")
            return False
        if ask and yesno("Kiwi Linux is installed. Restart now?"):
            subprocess.run(["systemctl", "reboot"])
        return True

    # Main menu ------------------------------------------------------------------------
    def run(self):
        while True:
            c, d = self.cfg, self.cfg["disk"]
            items = [
                ("1", f"Language          {c['locale']}"),
                ("2", f"Keyboard          {c['keyboard']['layout']} {c['keyboard'].get('variant') or ''}"),
                ("3", f"Time zone         {c['timezone']}"),
                ("4", f"Disk              {self.disk_summary()}"),
                ("5", f"File system       {d['filesystem']}"),
                ("6", f"Boot loader       {d['bootloader']}"),
                ("7", f"Encryption        {'on' if d['encrypt'] else 'off'}"),
                ("8", f"Computer name     {c['hostname']}"),
                ("9", f"User account      {c['user'].get('name') or 'not set'}{' (no password)' if c['user'].get('no_password') else ''}"),
                ("10", f"Root password     {'set' if c.get('root_password') else 'locked (use sudo)'}"),
                ("11", f"Debian branch     {c['branch']}"),
                ("12", f"Kernel updates    {'on' if c['kernel_updates'] else 'off'}"),
                ("S", "Save configuration"),
                ("L", "Load configuration"),
                ("I", "Install"),
                ("Q", "Quit"),
            ]
            sel = menu(f"Firmware: {self.fw.upper()}. Choose a setting to change, then Install.", items)
            actions = {"1": self.pick_locale, "2": self.pick_keyboard, "3": self.pick_timezone,
                       "4": self.pick_disk, "5": self.pick_filesystem, "6": self.pick_bootloader,
                       "7": self.pick_encryption, "8": self.pick_hostname, "9": self.pick_user,
                       "10": self.pick_root, "11": self.pick_branch, "12": self.toggle_kernel_updates,
                       "S": self.save, "L": self.load}
            if sel in (None, "Q"):
                if yesno("Quit the installer?"):
                    return 0
            elif sel == "I":
                if self.install():
                    return 0
            else:
                actions[sel]()


def system_check():
    """Show how this PC compares with the minimum and recommended requirements."""
    req = probe.summary()["requirements"]
    mark = {"recommended": "[ok]", "minimum": "[ ! ]", "below": "[ X ]", None: "[ - ]"}
    lines = []
    for it in req["items"]:
        v, lvl = it["value"], it["level"]
        if it["id"] == "cpu":
            t = f"Processor threads: {v}" + ("" if lvl == "recommended" else f" ({it['recommended']}+ recommended)")
        elif it["id"] == "memory":
            t = f"Memory: {human(v)}" + ("" if lvl == "recommended" else f" ({human(it['recommended'])} recommended)")
        elif it["id"] == "disk":
            t = (f"Largest disk: {human(v)}" if v else "No disk found to install to") + (
                "" if lvl == "recommended" else f" ({human(it['minimum'])} needed, {human(it['recommended'])} recommended)")
        elif it["id"] == "ssd":
            t = "Solid-state drive (SSD)" if v else "Hard disk: works, but an SSD is much faster"
        elif it["id"] == "firmware":
            t = "UEFI firmware" if v == "uefi" else "BIOS (legacy) firmware: supported, UEFI recommended"
        elif it["id"] == "network":
            t = "Internet connection" if v else "No internet connection (optional)"
        elif it["id"] == "graphics":
            if not it["nvidia"]:
                continue
            t = ("NVIDIA graphics: NVIDIA's driver is included" if it["nvidia_edition"]
                 else "NVIDIA graphics: the NVIDIA edition of Kiwi Linux includes NVIDIA's driver")
        else:
            continue
        lines.append(f"{mark[lvl]} {t}")
    verdict = {"recommended": "Your PC meets the recommended requirements.",
               "minimum": "Your PC meets the minimum requirements. Kiwi Linux will run, but some things may be slower.",
               "below": "Your PC is below the minimum requirements. Installing may fail, or Kiwi Linux may run poorly."}
    msg(verdict[req["overall"]] + "\n\n" + "\n".join(lines))


def main():
    ap = argparse.ArgumentParser(prog="kiwiinstall", description="Kiwi Linux terminal installer")
    ap.add_argument("--config", help="start from this install.json")
    ap.add_argument("--unattended", action="store_true", help="install the --config without asking")
    ap.add_argument("--dry-run", action="store_true", help="print the configuration instead of installing")
    ap.add_argument("--save-config", metavar="PATH", help="save the configuration chosen in the menu and exit")
    a = ap.parse_args()

    if os.geteuid() != 0 and not a.dry_run:
        os.execvp("sudo", ["sudo", sys.executable, os.path.abspath(__file__)] + sys.argv[1:])

    cfg = cfglib.load(a.config) if a.config else cfglib.merge(cfglib.DEFAULTS, {})
    if not a.config:
        # Pre-fill from the live session
        try:
            tz = os.path.realpath("/etc/localtime").split("/zoneinfo/", 1)[1]
            cfg["timezone"] = tz
        except IndexError:
            pass
    inst = Installer(cfg)
    if a.unattended:
        if not a.config:
            ap.error("--unattended needs --config")
        return 0 if inst.install(ask=False) else 1
    if a.dry_run and a.config:
        print(json.dumps(cfg, indent=2))
        errs = cfglib.validate(cfg)
        print("\nOK" if not errs else "\nProblems:\n- " + "\n- ".join(errs))
        return 0 if not errs else 1
    if a.save_config:
        inst.install = lambda ask=True: (cfglib.save(inst.cfg, a.save_config), True)[1]
    else:
        system_check()
    return inst.run()


if __name__ == "__main__":
    sys.exit(main())
