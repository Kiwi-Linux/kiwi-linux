"""Kinstaller: the graphical Kiwi Linux installer."""
import argparse
import os
import sys

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

from . import i18n
from .backend import Backend

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(prog="kinstaller", description="Install Kiwi Linux")
    ap.add_argument("--demo", action="store_true", help="fake disks and a fake install (for testing the UI)")
    ap.add_argument("--page", type=int, default=0, help=argparse.SUPPRESS)
    a, qt_args = ap.parse_known_args()

    if not os.environ.get("QT_QUICK_CONTROLS_STYLE") and os.path.isdir(
            "/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/desktop"):
        os.environ["QT_QUICK_CONTROLS_STYLE"] = "org.kde.desktop"

    app = QGuiApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("kinstaller")
    i18n.install(app, "kinstaller", HERE)
    app.setApplicationDisplayName(i18n._("Install Kiwi Linux"))
    app.setDesktopFileName("org.kiwilinux.kinstaller")
    app.setWindowIcon(QIcon.fromTheme("kiwi-logo"))

    backend = Backend(demo=a.demo)
    engine = QQmlApplicationEngine()
    backend.engine = engine
    engine.rootContext().setContextProperty("backend", backend)
    engine.rootContext().setContextProperty("startPage", a.page)
    engine.rootContext().setContextProperty("artDir", QUrl.fromLocalFile(_art_dir()).toString())
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        return 1
    backend.refresh()
    return app.exec()


def _art_dir():
    for d in ("/usr/share/kiwi/artwork", os.path.join(HERE, "..", "..", "kiwi-artwork", "src")):
        if os.path.isdir(d):
            return os.path.abspath(d)
    return "/usr/share/kiwi/artwork"


if __name__ == "__main__":
    sys.exit(main())
