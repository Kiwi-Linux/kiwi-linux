"""Kinstaller backend: holds the install.json being edited and talks to kiwi-install."""
import copy
import json
import os
import re
import shutil
import subprocess
import tempfile

from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot

from kiwi_install import config as cfglib
from kiwi_install import probe
from kiwi_install import requirements

from .i18n import _

MIB = 1024 ** 2


def step_title(step_id, english):
    """kiwi-install reports steps in English; show them in the user's language."""
    titles = {
        "partition": _("Preparing the disk"), "format": _("Creating file systems"),
        "copy": _("Copying Kiwi Linux to the disk"), "configure": _("Setting up the system"),
        "users": _("Creating your account"), "cleanup": _("Removing live-session software"),
        "initramfs": _("Preparing the boot files"), "bootloader": _("Installing the boot loader"),
        "finish": _("Finishing"),
    }
    return titles.get(step_id, english)


def N_(text):
    return text


# kiwi-install-core's validate() speaks English; these are the messages the GUI can run into
PROBLEMS = (
    N_("no disk selected"), N_("filesystem must be btrfs or ext4"),
    N_("bootloader must be grub or systemd-boot"), N_("systemd-boot needs a UEFI system; use GRUB on BIOS"),
    N_("encryption needs a passphrase"), N_("encryption is only available with automatic partitioning"),
    N_("choose the partition to shrink"), N_("choose the new size of the partition to shrink"),
    N_("manual partitioning needs a partition mounted at /"),
    N_("manual partitioning on UEFI needs an EFI system partition at /boot/efi"),
    N_("a mount point is used twice"),
    N_("user name must start with a letter and use only a-z, 0-9, '-' and '_'"),
    N_("the user needs a password"), N_("computer name may use letters, digits and '-' (max 63)"),
)


def problem_text(msg):
    m = re.match(r"user name '(.*)' is reserved$", msg)
    if m:
        return _("user name '{name}' is reserved").format(name=m.group(1))
    return _(msg) if msg in PROBLEMS else msg


def privileged(cmd):
    """Prefix cmd so it runs as root: directly, with passwordless sudo (live session), or pkexec."""
    if os.geteuid() == 0:
        return cmd
    if shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
        return ["sudo", "-n"] + cmd
    return ["pkexec"] + cmd


class Backend(QObject):
    configChanged = Signal()
    probeChanged = Signal()
    busyChanged = Signal()
    installStep = Signal(str, str)        # id, title
    installProgress = Signal(float)
    installLog = Signal(str)
    installFinished = Signal(bool, str)   # ok, error message
    minSizeReady = Signal(str, int)       # partition, MiB (0 = unknown)

    def __init__(self, demo=False):
        super().__init__()
        self._cfg = cfglib.merge(cfglib.DEFAULTS, {})
        self._probe = {"firmware": cfglib.firmware(self._cfg), "disks": [], "memory": 0,
                       "network": False, "other_systems": []}
        self._probe["requirements"] = requirements.check(self._probe)
        self._busy = False
        self._demo = demo
        self._proc = None
        self._buf = b""
        self._error = ""
        try:
            self._cfg["timezone"] = os.path.realpath("/etc/localtime").split("/zoneinfo/", 1)[1]
        except IndexError:
            pass
        self._locales = probe.locales()
        self._timezones = probe.timezones()
        self._keymaps = probe.keymaps()

    # --- static lists ---------------------------------------------------------
    @Property("QVariantList", constant=True)
    def locales(self):
        return self._locales

    @Property("QVariantList", constant=True)
    def timezones(self):
        return self._timezones

    @Property("QVariantList", constant=True)
    def regions(self):
        return sorted({z.split("/")[0] for z in self._timezones if "/" in z}) + ["UTC"]

    @Slot(str, result="QVariantList")
    def cities(self, region):
        return [z.split("/", 1)[1] for z in self._timezones if z.startswith(region + "/")]

    @Property("QVariantList", constant=True)
    def keymaps(self):
        return [{"layout": k["layout"], "description": k["description"]} for k in self._keymaps]

    @Slot(str, result="QVariantList")
    def variants(self, layout):
        for k in self._keymaps:
            if k["layout"] == layout:
                return [{"name": "", "description": _("Default")}] + k["variants"]
        return [{"name": "", "description": _("Default")}]

    @Slot(str)
    def applyKeyboard(self, layout):
        """Switch the live session's layout so the user can try it."""
        if shutil.which("setxkbmap") and os.environ.get("DISPLAY"):
            subprocess.Popen(["setxkbmap", layout], stderr=subprocess.DEVNULL)

    # --- probing --------------------------------------------------------------
    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    def _set_busy(self, b):
        self._busy = b
        self.busyChanged.emit()

    @Property("QVariantMap", notify=probeChanged)
    def system(self):
        return self._probe

    @Slot()
    def refresh(self):
        if self._demo:
            self._probe = _demo_probe()
            self.probeChanged.emit()
            self.configChanged.emit()
            return
        self._set_busy(True)
        proc = QProcess(self)
        cmd = privileged(["kiwi-install", "probe"])
        proc.finished.connect(lambda *_: self._probe_done(proc))
        proc.start(cmd[0], cmd[1:])

    def _probe_done(self, proc):
        try:
            data = json.loads(bytes(proc.readAllStandardOutput()).decode() or "{}")
        except ValueError:
            data = {}
        if data:
            # The CPU and graphics card are readable without root; fill them in if
            # an older kiwi-install did not report them, then rate the PC.
            data.setdefault("cpu", probe.cpu())
            data.setdefault("gpus", probe.gpus())
            data.setdefault("nvidia_edition", os.path.exists("/etc/apt/sources.list.d/kiwi-nvidia.sources"))
            data["requirements"] = requirements.check(data)
            self._probe = data
            self._cfg["firmware"] = "auto"
            disks = [d for d in data.get("disks", []) if not d.get("live_medium")]
            if not self._cfg["disk"]["device"] and disks:
                self._cfg["disk"]["device"] = disks[0]["path"]
        self.probeChanged.emit()
        self.configChanged.emit()
        self._set_busy(False)
        proc.deleteLater()

    @Slot(str)
    def requestMinSize(self, partition):
        if self._demo:
            self.minSizeReady.emit(partition, 60000)
            return
        proc = QProcess(self)
        cmd = privileged(["kiwi-install", "min-size", partition])

        def done(*_):
            try:
                mib = json.loads(bytes(proc.readAllStandardOutput()).decode()).get("min_mib") or 0
            except ValueError:
                mib = 0
            self.minSizeReady.emit(partition, int(mib))
            proc.deleteLater()
        proc.finished.connect(done)
        proc.start(cmd[0], cmd[1:])

    @Slot(result=bool)
    def openPartitionEditor(self):
        for app in ("partitionmanager", "gparted"):
            if shutil.which(app):
                subprocess.Popen([app])
                return True
        return False

    # --- configuration --------------------------------------------------------
    @Property("QVariantMap", notify=configChanged)
    def config(self):
        return self._cfg

    @Property(str, notify=configChanged)
    def firmware(self):
        return self._probe.get("firmware") or cfglib.firmware(self._cfg)

    engine = None          # set by main(), for switching the UI language

    @Slot(str)
    def setUiLanguage(self, locale):
        """Show Kinstaller in the language just picked for the new system (e.g. de_DE.UTF-8)."""
        if self.engine is not None:
            from . import i18n
            i18n.switch(self.engine, "kinstaller", os.path.dirname(os.path.abspath(__file__)),
                        locale.split(".")[0])

    @Slot(str, "QVariant")
    def set(self, path, value):
        """Set a dotted key, e.g. set("disk.mode", "erase")."""
        node = self._cfg
        keys = path.split(".")
        for k in keys[:-1]:
            node = node[k]
        if hasattr(value, "toVariant"):
            value = value.toVariant()
        node[keys[-1]] = value
        if path == "disk.device":
            self._cfg["disk"]["manual"] = []
            self._cfg["disk"]["alongside"] = {"partition": "", "shrink_to_mib": 0}
        self.configChanged.emit()

    @Slot(str, str, bool, str)
    def setManual(self, device, mountpoint, fmt, filesystem):
        parts = [p for p in self._cfg["disk"]["manual"] if p["device"] != device]
        if mountpoint:
            parts.append({"device": device, "mountpoint": mountpoint, "format": fmt, "filesystem": filesystem})
        self._cfg["disk"]["manual"] = parts
        self.configChanged.emit()

    @Slot(result="QVariantList")
    def problems(self):
        cfg = copy.deepcopy(self._cfg)
        if self._probe.get("firmware"):
            cfg["firmware"] = self._probe["firmware"]
        return [problem_text(e) for e in cfglib.validate(cfg)]

    @Slot(str, result=bool)
    def validUser(self, name):
        return bool(cfglib.USER_RE.match(name)) and name not in cfglib.RESERVED_USERS

    @Slot(str, result=bool)
    def validHost(self, name):
        return bool(cfglib.HOST_RE.match(name))

    @Slot(str, result=bool)
    def saveConfig(self, path):
        try:
            cfglib.save(self._cfg, path.replace("file://", ""))
            return True
        except OSError:
            return False

    # --- installing -----------------------------------------------------------
    @Slot()
    def install(self):
        if self._demo:
            self._demo_install()
            return
        fd, path = tempfile.mkstemp(prefix="kinstaller-", suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump(self._cfg, f)
        self._cfg_path = path
        self._error = ""
        self._proc = QProcess(self)
        self._proc.readyReadStandardOutput.connect(self._read)
        self._proc.finished.connect(self._finished)
        cmd = privileged(["kiwi-install", "install", "--json", "--config", path])
        self._proc.start(cmd[0], cmd[1:])

    def _read(self):
        self._buf += bytes(self._proc.readAllStandardOutput())
        while b"\n" in self._buf:
            line, self._buf = self._buf.split(b"\n", 1)
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            t = ev.get("type")
            if t == "step":
                self.installStep.emit(ev["id"], step_title(ev["id"], ev["title"]))
                self.installProgress.emit(ev["progress"])
            elif t == "progress":
                self.installProgress.emit(ev["progress"])
            elif t == "log":
                self.installLog.emit(ev["message"])
            elif t == "error":
                self._error = ev["message"]
                self.installLog.emit("error: " + ev["message"])

    def _finished(self, code, _status):
        try:
            os.remove(self._cfg_path)
        except OSError:
            pass
        ok = code == 0 and not self._error
        if not ok and not self._error:
            err = bytes(self._proc.readAllStandardError()).decode().strip()
            self._error = err.splitlines()[-1] if err else f"the installer stopped (exit code {code})"
        self.installFinished.emit(ok, self._error)

    def _demo_install(self):
        from PySide6.QtCore import QTimer
        steps = [("partition", "Preparing the disk", 0.01), ("copy", "Copying Kiwi Linux to the disk", 0.10),
                 ("configure", "Setting up the system", 0.71), ("users", "Creating your account", 0.76),
                 ("bootloader", "Installing the boot loader", 0.92)]
        state = {"i": 0, "p": 0.0}

        def tick():
            p = state["p"] = state["p"] + 0.01
            for sid, title, at in steps:
                if abs(p - at) < 0.005:
                    self.installStep.emit(sid, step_title(sid, title))
            self.installProgress.emit(min(p, 1.0))
            if p >= 1.0:
                timer.stop()
                self.installFinished.emit(True, "")
        timer = QTimer(self)
        timer.timeout.connect(tick)
        timer.start(40)

    # --- leaving --------------------------------------------------------------
    @Slot()
    def terminalInstaller(self):
        term = next((t for t in ("konsole", "x-terminal-emulator", "xterm") if shutil.which(t)), None)
        if term:
            subprocess.Popen([term, "-e", "/usr/bin/kiwiinstall"])

    @Slot()
    def reboot(self):
        subprocess.Popen(["systemctl", "reboot"])


def _demo_probe():
    g = 1024 ** 3
    p = _demo_probe_data(g)
    p["requirements"] = requirements.check(p)
    return p


def _demo_probe_data(g):
    return {
        "cpu": {"model": "AMD Ryzen 5 5600X 6-Core Processor", "threads": 12},
        "gpus": [{"vendor": "nvidia", "device": "0x2484"}], "nvidia_edition": False,
        "firmware": "uefi", "memory": 8 * g, "network": True, "other_systems": [
            {"device": "/dev/nvme0n1p3", "name": "Windows Boot Manager"}],
        "disks": [
            {"path": "/dev/nvme0n1", "size": 512 * g, "model": "Samsung SSD 980", "transport": "nvme", "ssd": True,
             "table": "gpt", "live_medium": False, "free": [], "partitions": [
                 {"path": "/dev/nvme0n1p1", "size": 100 * MIB, "fstype": "vfat", "label": "", "esp": True},
                 {"path": "/dev/nvme0n1p2", "size": 16 * MIB, "fstype": None, "label": "", "esp": False},
                 {"path": "/dev/nvme0n1p3", "size": 400 * g, "fstype": "ntfs", "label": "Windows", "esp": False},
                 {"path": "/dev/nvme0n1p4", "size": 100 * g, "fstype": "ext4", "label": "data", "esp": False}]},
            {"path": "/dev/sda", "size": 1000 * g, "model": "WDC WD10EZEX", "transport": "sata",
             "table": "gpt", "live_medium": False, "free": [{"start_mib": 1, "end_mib": 953868, "size_mib": 953867}],
             "partitions": []},
        ]}
