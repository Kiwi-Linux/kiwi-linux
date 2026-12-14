"""Kiwi Nest window: system snapshots, restoring them, and the health of the disk."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading

from PySide6.QtCore import Property, QObject, QProcess, QSize, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPixmap
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider

from . import i18n, snapshots
from .i18n import _

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = "/usr/libexec/kiwi-nest/nest-helper"
SETTINGS = ("NUMBER_LIMIT", "NUMBER_LIMIT_IMPORTANT", "TIMELINE_CREATE", "TIMELINE_LIMIT_HOURLY",
            "TIMELINE_LIMIT_DAILY", "TIMELINE_LIMIT_WEEKLY", "TIMELINE_LIMIT_MONTHLY")
SHOWN_CHANGES = 500


class ThemeIcons(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, name, size, requested):
        px = requested.width() if requested.width() > 0 else 64
        pm = QIcon.fromTheme(name).pixmap(QSize(px, px))
        if pm.isNull():                     # no icon theme at all: a plain tile
            pm = QPixmap(px, px)
            pm.fill(QColor("#5A8F29"))
        if size is not None:
            size.setWidth(pm.width())
            size.setHeight(pm.height())
        return pm


def describe(row):
    """(title, icon) of a snapshot, in plain words."""
    d = row["detail"]
    return {
        "software": (_("Before a software change"), "update-none"),
        "kernel": (_("Before kernel {version}").format(version=d), "cpu"),
        "branch": (_("Before switching to {branch}").format(branch=d.capitalize()), "vcs-branch"),
        "restore": (_("Before restoring snapshot {number}").format(number=d), "edit-undo"),
        "files": (_("Before restoring files from snapshot {number}").format(number=d), "edit-undo"),
        "undo": (_("Before undoing an update"), "edit-undo"),
        "schedule": (_("Scheduled"), "chronometer"),
        "startup": (_("At startup"), "system-reboot"),
    }.get(row["kind"], (d or _("Snapshot"), "camera-photo"))


class Backend(QObject):
    snapshotsChanged = Signal()
    changesChanged = Signal()
    settingsChanged = Signal()
    storageChanged = Signal()
    taskChanged = Signal()
    restoredChanged = Signal()
    message = Signal(str)
    _post = Signal(object)                 # run a callable in the GUI thread

    def __init__(self):
        super().__init__()
        self._rows = []
        self._state = "loading"            # loading, ready, unavailable
        self._problem = ""
        self._changes = []
        self._changes_for = 0
        self._changes_state = ""           # "", loading, ready, error
        self._settings = {}
        self._exclusive = {}
        self._scrub = {}
        self._task = ""
        self._title = ""
        self._status = ""
        self._progress = -1.0
        self._proc = None
        self._buf = b""
        self._result = {}
        self._error = ""
        self._on_ok = None
        self._busy = False
        self._restored = snapshots.restart_pending()
        self._booted = snapshots.booted_snapshot()
        self._post.connect(lambda fn: fn())

    # --- background work ---------------------------------------------------------
    def _work(self, job, ok=None, fail=None):
        def body():
            try:
                res = job()
            except Exception as e:
                text = str(e)
                self._post.emit(lambda: (fail or self.message.emit)(text))
                return
            if ok:
                self._post.emit(lambda: ok(res))
        threading.Thread(target=body, daemon=True).start()

    # --- snapshots -----------------------------------------------------------------
    @Slot()
    def refresh(self):
        def ok(rows):
            self._rows, self._state = rows, "ready"
            self.snapshotsChanged.emit()

        def fail(text):
            self._rows, self._state, self._problem = [], "unavailable", text
            self.snapshotsChanged.emit()
        self._work(snapshots.list_all, ok, fail)

    @Property(str, notify=snapshotsChanged)
    def state(self):
        return self._state

    @Property(str, notify=snapshotsChanged)
    def problem(self):
        return self._problem

    @Property("QVariantList", notify=snapshotsChanged)
    def snapshots(self):
        res = []
        for r in self._rows:
            title, icon = describe(r)
            res.append({"number": r["number"], "title": title, "icon": icon, "date": r["date"],
                        "protected": r["protected"], "manual": r["kind"] == "manual",
                        "space": sum(self._exclusive.get(str(n), 0) for n in r["members"]),
                        "measured": all(str(n) in self._exclusive for n in r["members"])})
        return res

    def _row(self, number):
        return next((r for r in self._rows if r["number"] == number), None)

    def _edit(self, job, ok_text=""):
        if self._busy:
            return
        self._busy = True
        self.taskChanged.emit()

        def finish(text):
            self._busy = False
            self.taskChanged.emit()
            if text:
                self.message.emit(text)
            self.refresh()
        self._work(job, lambda _r: finish(ok_text), finish)

    @Property(bool, notify=taskChanged)
    def busy(self):
        return self._busy or bool(self._task)

    @Slot(str)
    def create(self, description):
        self._edit(lambda: snapshots.create(description or _("Snapshot")), _("Snapshot created."))

    @Slot(int, str)
    def rename(self, number, description):
        self._edit(lambda: snapshots.rename(number, description))

    @Slot(int, bool)
    def protect(self, number, on):
        row = self._row(number)
        if row:
            self._edit(lambda: snapshots.protect(row, on))

    @Slot(int)
    def remove(self, number):
        row = self._row(number)
        if row:
            self._edit(lambda: snapshots.delete(row["members"]), _("Snapshot deleted."))

    # --- what changed since a snapshot -------------------------------------------------
    @Slot(int)
    def loadChanges(self, number):
        if self._changes_for == number and self._changes_state in ("loading", "ready"):
            return
        self._changes, self._changes_for, self._changes_state = [], number, "loading"
        self.changesChanged.emit()

        def done(state, rows):
            if self._changes_for == number:
                self._changes, self._changes_state = rows, state
                self.changesChanged.emit()
        self._work(lambda: snapshots.changes(number), lambda rows: done("ready", rows),
                   lambda text: (done("error", []), self.message.emit(text)))

    @Property(str, notify=changesChanged)
    def changesState(self):
        return self._changes_state

    @Property(int, notify=changesChanged)
    def changeCount(self):
        return len(self._changes)

    @Slot(str, result="QVariantList")
    def findChanges(self, text):
        low = text.strip().lower()
        res = []
        for c in self._changes:
            if low in c["path"].lower():
                res.append(c)
                if len(res) == SHOWN_CHANGES:
                    break
        return res

    # --- tasks that need root -------------------------------------------------------------
    def _start(self, task, title, args, on_ok, stdin=None):
        if self._task or self._busy:
            return
        self._task, self._title, self._status, self._progress = task, title, title, -1.0
        self._buf, self._result, self._error, self._on_ok = b"", {}, "", on_ok
        self.taskChanged.emit()
        helper = os.environ.get("NEST_HELPER", HELPER)
        cmd = ([] if os.geteuid() == 0 else ["pkexec"]) + [helper] + args
        p = self._proc = QProcess(self)
        p.readyReadStandardOutput.connect(self._read)
        p.finished.connect(self._finished)
        p.errorOccurred.connect(self._broken)
        p.start(cmd[0], cmd[1:])
        if stdin is not None:
            p.write((json.dumps(stdin) + "\n").encode())

    def _read(self):
        self._buf += bytes(self._proc.readAllStandardOutput())
        *lines, self._buf = self._buf.split(b"\n")
        for raw in lines:
            try:
                ev = json.loads(raw)
            except ValueError:
                continue
            if ev.get("type") == "progress":
                self._progress = ev["percent"] / 100.0
                self._status = ev.get("text") or self._title
                self.taskChanged.emit()
            elif ev.get("type") == "error":
                self._error = ev["message"]
            elif ev.get("type") == "result":
                self._result = ev

    def _broken(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._error = _("pkexec is not installed")
            self._finished(127, None)

    def _finished(self, code, _status):
        if self._proc is None:
            return
        self._proc.deleteLater()
        self._proc = None
        title, ok, result = self._title, self._on_ok, self._result
        self._task = self._title = self._status = ""
        self._progress = -1.0
        self.taskChanged.emit()
        if code:
            reason = self._error or (_("permission was not granted") if code in (126, 127)
                                     else _("exit code {code}").format(code=code))
            self.message.emit(_("{task} failed: {reason}").format(task=title, reason=reason))
            self.settingsChanged.emit()
        elif ok:
            ok(result)
        self.refresh()

    @Property(str, notify=taskChanged)
    def task(self):
        return self._task

    @Property(str, notify=taskChanged)
    def status(self):
        return self._status

    @Property(float, notify=taskChanged)
    def progress(self):
        return self._progress

    # --- restoring ---------------------------------------------------------------------------
    @Property(int, constant=True)
    def bootedSnapshot(self):
        return self._booted

    @Property(bool, notify=restoredChanged)
    def restored(self):
        return self._restored

    @Slot(int)
    def restore(self, number):
        def ok(_result):
            self._restored = True
            self.restoredChanged.emit()
        self._start("restore", _("Restoring the system"), ["restore", str(number)], ok)

    @Slot(int, "QVariantList")
    def restoreFiles(self, number, paths):
        def ok(result):
            self._changes_state = ""
            self.loadChanges(number)
            n = result.get("files", 0)
            self.message.emit(_("1 file was restored.") if n == 1
                              else _("{count} files were restored.").format(count=n))
        self._start("files", _("Restoring files"), ["restore-files", str(number)], ok, stdin=list(paths))

    @Slot()
    def restart(self):
        # Plasma first: it lets open apps save their work
        for cmd in (["busctl", "--user", "call", "org.kde.Shutdown", "/Shutdown", "org.kde.Shutdown",
                     "logoutAndReboot"], ["systemctl", "reboot"]):
            if shutil.which(cmd[0]) and subprocess.run(cmd, capture_output=True).returncode == 0:
                return
        self.message.emit(_("Could not restart. Please restart from the application menu."))

    # --- storage -------------------------------------------------------------------------------
    @Property("QVariantMap", notify=storageChanged)
    def disk(self):
        st = os.statvfs("/")
        total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
        return {"total": total, "free": free, "used": max(0, total - free)}

    @Slot()
    def measure(self):
        def ok(result):
            self._exclusive = result.get("exclusive", {})
            self.snapshotsChanged.emit()
            self.storageChanged.emit()
        self._start("storage", _("Measuring snapshots"), ["storage"], ok)

    @Property(bool, notify=storageChanged)
    def measured(self):
        return bool(self._exclusive)

    @Slot()
    def scrub(self):
        def ok(result):
            self._scrub = result
            self.storageChanged.emit()
        self._scrub = {}
        self.storageChanged.emit()
        self._start("scrub", _("Checking the disk"), ["scrub"], ok)

    @Slot()
    def cancelScrub(self):
        if self._task == "scrub" and self._proc:
            self._proc.write(b"cancel\n")

    @Property(str, notify=storageChanged)
    def scrubResult(self):
        """'', cancelled, clean, corrected or damaged"""
        s = self._scrub
        if not s:
            return ""
        if s.get("cancelled"):
            return "cancelled"
        if s.get("uncorrectable"):
            return "damaged"
        if s.get("found"):
            return "corrected" if s.get("corrected") else "damaged"
        return "clean"

    # --- settings --------------------------------------------------------------------------------
    @Slot()
    def loadSettings(self):
        def ok(conf):
            self._settings = {k: str(conf.get(k, "")) for k in SETTINGS}
            self.settingsChanged.emit()
        self._work(snapshots.config, ok, lambda _t: None)

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self):
        # limits can be ranges ("2-10"): the upper end is what people see
        res = {k: int(v.split("-")[-1]) if v.split("-")[-1].isdigit() else 0
               for k, v in self._settings.items() if k != "TIMELINE_CREATE"}
        res["TIMELINE_CREATE"] = self._settings.get("TIMELINE_CREATE") == "yes"
        res["loaded"] = bool(self._settings)
        return res

    @Slot("QVariantMap")
    def saveSettings(self, values):
        args = [f"{k}={('yes' if v else 'no') if k == 'TIMELINE_CREATE' else int(v)}"
                for k, v in values.items() if k in SETTINGS]

        def ok(_result):
            self.message.emit(_("Settings saved."))
            self.loadSettings()
        self._start("settings", _("Saving the settings"), ["configure"] + args, ok)


def main():
    ap = argparse.ArgumentParser(prog="kiwi-nest")
    ap.add_argument("--page", choices=["snapshots", "restore", "storage", "settings"], default="",
                    help="open this page")
    a, qt_args = ap.parse_known_args()

    if not os.environ.get("QT_QUICK_CONTROLS_STYLE") and os.path.isdir(
            "/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/desktop"):
        os.environ["QT_QUICK_CONTROLS_STYLE"] = "org.kde.desktop"
    app = QGuiApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("kiwi-nest")
    app.setApplicationDisplayName("Kiwi Nest")
    i18n.install(app, "kiwi-nest", HERE)
    app.setDesktopFileName("org.kiwilinux.nest")
    app.setWindowIcon(QIcon.fromTheme("kiwi-nest", QIcon.fromTheme("document-revert")))

    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.addImageProvider("theme", ThemeIcons())
    ctx = engine.rootContext()
    ctx.setContextProperty("backend", backend)
    ctx.setContextProperty("startPage", a.page or ("restore" if backend.bootedSnapshot else "snapshots"))
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        return 1
    backend.refresh()
    backend.loadSettings()
    code = app.exec()
    del engine                             # before the backend its pages use
    return code


if __name__ == "__main__":
    sys.exit(main())
