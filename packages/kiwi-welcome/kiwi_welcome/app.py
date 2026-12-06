"""Kiwi Welcome: first-boot guide and system setup for Kiwi Linux."""
import argparse
import json
import os
import subprocess
import sys
import threading
from collections import deque

from PySide6.QtCore import Property, QObject, QProcess, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

from orchard import ops
from orchard.catalog import Catalog, installed_debs, installed_flatpaks
from orchard.gui import ThemeIcons, icon_url

from . import drivers, i18n
from .i18n import _

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.expanduser("~/.config/kiwi-welcome.conf")


def live_session():
    try:
        return "boot=live" in open("/proc/cmdline").read()
    except OSError:
        return False


def read_conf():
    conf = {}
    try:
        with open(CONFIG) as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    conf[k] = v
    except OSError:
        pass
    return conf


def write_conf(**kw):
    conf = read_conf()
    conf.update({k: str(v) for k, v in kw.items()})
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        f.writelines(f"{k}={v}\n" for k, v in conf.items())


def root(cmd):
    return cmd if os.geteuid() == 0 else ["pkexec"] + cmd


class Backend(QObject):
    appsChanged = Signal()
    driversChanged = Signal()
    systemChanged = Signal()
    queueChanged = Signal()
    logLine = Signal(str)
    message = Signal(str)
    taskFinished = Signal(str, bool)       # task id, ok
    _catalogReady = Signal()

    def __init__(self):
        super().__init__()
        with open(os.path.join(HERE, "apps.json")) as f:
            self._groups = json.load(f)["categories"]
        self._selected = set()
        self._catalog = None
        self._icons = {}            # app ref -> icon URL from the catalog (filled in start())
        self._debs = installed_debs()
        self._flatpaks = installed_flatpaks()
        self._drivers = drivers.detect()
        self._driver_sel = {d["id"] for d in self._drivers if d["recommended"] and not d["installed"]}
        self._queue = deque()
        self._current = None
        self._proc = None
        self._buf = b""
        self._progress = -1.0
        self._status = ""
        self._error = ""
        self._branch = self._read_branch()
        self._kernel = self._read_kernel()
        self._catalogReady.connect(self.appsChanged)

    def start(self):
        # Load the catalog and look up the app icons off the GUI thread; groups()
        # is re-evaluated on every selection and must stay cheap.
        def work():
            icons = {}
            try:
                cat = Catalog().load()
                for g in self._groups:
                    for a in g["apps"]:
                        v = cat.resolve(a["ref"], plain_debs=False)
                        if v and v.get("icon") and not v["icon"].startswith("theme:"):
                            icons[a["ref"]] = icon_url(v["icon"])
            except Exception:
                cat = None
            self._catalog, self._icons = cat, icons
            self._catalogReady.emit()
        threading.Thread(target=work, daemon=True).start()

    # --- apps -------------------------------------------------------------------
    def _installed(self, ref):
        kind, name = ref.split(":", 1)
        return name in self._debs if kind == "apt" else name in self._flatpaks

    @Property("QVariantList", notify=appsChanged)
    def groups(self):
        res = []
        for g in self._groups:
            apps = []
            for a in g["apps"]:
                icon = self._icons.get(a["ref"]) or "image://theme/" + a.get("icon", "application-x-executable")
                apps.append({"name": a["name"], "ref": a["ref"], "summary": _(a["summary"]), "icon": icon,
                             "source": "Flathub" if a["ref"].startswith("flatpak:") else "Debian",
                             "installed": self._installed(a["ref"]), "selected": a["ref"] in self._selected})
            res.append({"id": g["id"], "name": _(g["name"]), "icon": "image://theme/" + g["icon"], "apps": apps})
        return res

    @Slot(str, bool)
    def select(self, ref, on):
        (self._selected.add if on else self._selected.discard)(ref)
        self.appsChanged.emit()

    @Property(int, notify=appsChanged)
    def selectedCount(self):
        return len(self._selected)

    @Slot()
    def installSelected(self):
        refs = sorted(self._selected)
        debs = [r.split(":", 1)[1] for r in refs if r.startswith("apt:")]
        fps = [r.split(":", 1)[1] for r in refs if r.startswith("flatpak:")]
        if debs:
            self._enqueue("apps", (_("Installing 1 app from Debian") if len(debs) == 1
                           else _("Installing {n} apps from Debian").format(n=len(debs))),
                          ops.apt_cmd("install", debs), "apt")
        if fps:
            self._enqueue("apps", (_("Installing 1 app from Flathub") if len(fps) == 1
                           else _("Installing {n} apps from Flathub").format(n=len(fps))),
                          ops.flatpak_cmd("install", fps), "flatpak")
        self._selected.clear()
        self.appsChanged.emit()

    @Slot()
    def openOrchard(self):
        subprocess.Popen(["kiwi-orchard"], start_new_session=True)

    # --- drivers ------------------------------------------------------------------
    @Property("QVariantList", notify=driversChanged)
    def drivers(self):
        return [dict(d, selected=d["id"] in self._driver_sel) for d in self._drivers]

    @Slot(str, bool)
    def selectDriver(self, did, on):
        (self._driver_sel.add if on else self._driver_sel.discard)(did)
        self.driversChanged.emit()

    @Slot()
    def installDrivers(self):
        pkgs = sorted({p for d in self._drivers if d["id"] in self._driver_sel and not d["installed"]
                       for p in d["packages"]})
        if pkgs:
            self._enqueue("drivers", _("Installing drivers"), ops.apt_cmd("install", pkgs), "apt")

    # --- branch and kernel ------------------------------------------------------------
    def _read_branch(self):
        try:
            return subprocess.run(["kiwi-branch", "get"], capture_output=True, text=True).stdout.strip() or "testing"
        except FileNotFoundError:
            return "testing"

    def _read_kernel(self):
        st = {"enabled": "no", "installed": "none", "running": os.uname().release}
        try:
            out = subprocess.run(["kiwi-kernel-update", "status", "--machine"], capture_output=True, text=True).stdout
            st.update(dict(line.split("=", 1) for line in out.splitlines() if "=" in line))
        except FileNotFoundError:
            pass
        return st

    @Property(str, notify=systemChanged)
    def branch(self):
        return self._branch

    @Property(bool, notify=systemChanged)
    def kernelUpdates(self):
        return self._kernel.get("enabled") == "yes"

    @Property(str, notify=systemChanged)
    def kernelInfo(self):
        k = self._kernel
        if k.get("installed") not in ("", "none", None):
            return _("Running {running}, installed CachyOS {installed}").format(running=k.get("running"),
                                                                                installed=k["installed"])
        return _("Running {running}").format(running=k.get("running"))

    @Slot(str)
    def setBranch(self, branch):
        self._enqueue("branch", _("Switching to Debian {branch}").format(branch=branch),
                      root(["kiwi-branch", "set", branch, "--machine"]), "branch")

    @Slot(bool)
    def setKernelUpdates(self, on):
        self._enqueue("kernel", _("Turning kernel updates on") if on else _("Turning kernel updates off"),
                      root(["kiwi-kernel-update", "enable" if on else "disable"]), "plain")

    @Slot()
    def updateEverything(self):
        self._enqueue("update", _("Refreshing package lists"), ops.apt_cmd("refresh"), "apt")
        self._enqueue("update", _("Updating Debian packages"), ops.apt_cmd("upgrade"), "apt")
        if ops.has_flatpak():
            self._enqueue("update", _("Updating Flatpak apps"), ops.flatpak_cmd("upgrade"), "flatpak")

    # --- settings -------------------------------------------------------------------------
    @Property(bool, constant=True)
    def autostart(self):
        return read_conf().get("autostart", "true") == "true"

    @Slot(bool)
    def setAutostart(self, on):
        write_conf(autostart="true" if on else "false")

    @Property(bool, constant=True)
    def live(self):
        return live_session()

    @Slot(str)
    def run(self, what):
        cmds = {"settings": ["systemsettings"], "website": ["xdg-open", "https://kiwi-linux.github.io"],
                "snapshots": ["xdg-open", "https://kiwi-linux.github.io/#faq"]}
        subprocess.Popen(cmds[what], start_new_session=True)

    # --- task queue ---------------------------------------------------------------------
    @Property(bool, notify=queueChanged)
    def working(self):
        return self._current is not None

    @Property(str, notify=queueChanged)
    def status(self):
        return self._status

    @Property(float, notify=queueChanged)
    def progress(self):
        return self._progress

    @Property(int, notify=queueChanged)
    def waiting(self):
        return len(self._queue)

    def _enqueue(self, tid, title, cmd, kind):
        self._queue.append({"id": tid, "title": title, "cmd": cmd, "kind": kind})
        self.queueChanged.emit()
        if self._current is None:
            self._next()

    def _next(self):
        if not self._queue:
            self._current = None
            self._status = ""
            self._progress = -1.0
            self.queueChanged.emit()
            return
        t = self._current = self._queue.popleft()
        self._status, self._progress, self._error, self._buf = t["title"], -1.0, "", b""
        self.queueChanged.emit()
        self.logLine.emit("── " + t["title"])
        p = self._proc = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(self._read)
        p.finished.connect(self._done)
        p.start(t["cmd"][0], t["cmd"][1:])

    def _read(self):
        self._buf += bytes(self._proc.readAllStandardOutput())
        parts = self._buf.replace(b"\r", b"\n").split(b"\n")
        self._buf = parts.pop()
        kind = self._current["kind"]
        for raw in parts:
            line = raw.decode(errors="replace").rstrip()
            if not line:
                continue
            if kind == "branch":
                if line.startswith("@step "):
                    steps = {"snapshot": 0.05, "sources": 0.1, "update": 0.15, "upgrade": 0.3}
                    sid = line.split()[1]
                    self._progress = steps.get(sid, self._progress)
                    self._status = {"snapshot": _("Taking a snapshot"), "sources": _("Writing the new sources"),
                                    "update": _("Refreshing package lists"),
                                    "upgrade": _("Upgrading the system (this can take a while)")}.get(sid, line)
                    self.queueChanged.emit()
                elif line.startswith("@error "):
                    self._error = line[7:]
                elif line.startswith("@info "):
                    self.logLine.emit(line[6:])
                else:
                    self.logLine.emit(line)
                continue
            if kind in ("apt", "flatpak"):
                ev = ops.parse_progress(line, kind)
                if ev.get("type") == "progress":
                    self._progress = ev["percent"] / 100.0
                    self.queueChanged.emit()
                    continue
                if ev.get("type") == "error":
                    self._error = ev["message"]
                if ev.get("type") in ("log", "error"):
                    self.logLine.emit(ev["message"])
                continue
            self.logLine.emit(line)

    def _done(self, code, _status):
        t = self._current
        ok = code == 0
        if not ok:
            if code in (126, 127) and not self._error:
                self._error = _("permission was not granted")
            self.message.emit(_("{task} failed: {reason}").format(
                task=t["title"], reason=self._error or _("exit code {code}").format(code=code)))
        self._proc.deleteLater()
        self._proc = None
        # refresh what changed
        if t["id"] in ("apps", "update"):
            self._debs, self._flatpaks = installed_debs(), installed_flatpaks()
            self.appsChanged.emit()
        if t["id"] in ("drivers", "update"):
            self._drivers = drivers.detect()
            self._driver_sel = {d["id"] for d in self._drivers if d["id"] in self._driver_sel and not d["installed"]}
            self._debs = installed_debs()
            self.driversChanged.emit()
        if t["id"] in ("branch", "kernel"):
            self._branch, self._kernel = self._read_branch(), self._read_kernel()
            self.systemChanged.emit()
        self.taskFinished.emit(t["id"], ok)
        self._next()


def main():
    ap = argparse.ArgumentParser(prog="kiwi-welcome")
    ap.add_argument("--autostart", action="store_true", help="started at login: only show if wanted")
    ap.add_argument("--page", default="", help="open a page: apps, drivers, system")
    a, qt_args = ap.parse_known_args()
    if a.autostart and (live_session() or read_conf().get("autostart", "true") != "true"):
        return 0

    if not os.environ.get("QT_QUICK_CONTROLS_STYLE") and os.path.isdir(
            "/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/desktop"):
        os.environ["QT_QUICK_CONTROLS_STYLE"] = "org.kde.desktop"
    app = QGuiApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("kiwi-welcome")
    app.setApplicationDisplayName("Kiwi Welcome")
    i18n.install(app, "kiwi-welcome", HERE)
    app.setDesktopFileName("org.kiwilinux.welcome")
    app.setWindowIcon(QIcon.fromTheme("kiwi-mascot"))

    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.addImageProvider("theme", ThemeIcons())
    ctx = engine.rootContext()
    ctx.setContextProperty("backend", backend)
    ctx.setContextProperty("startPage", a.page)
    art = "/usr/share/kiwi/artwork"
    if not os.path.isdir(art):
        art = os.path.join(HERE, "..", "..", "kiwi-artwork", "src")
    ctx.setContextProperty("artDir", QUrl.fromLocalFile(os.path.abspath(art)).toString())
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        return 1
    backend.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
