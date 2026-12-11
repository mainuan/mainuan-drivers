import os
import signal
import sys
from pathlib import Path

from . import __version__, i18n


def main() -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtCore import QLocale, QUrl
    from PySide6.QtGui import QGuiApplication, QIcon
    from PySide6.QtQml import QQmlApplicationEngine
    from . import backend

    app = QGuiApplication(sys.argv)
    app.setApplicationName("mainuan-drivers")
    app.setApplicationDisplayName("Mainuan Drivers")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("org.mainuan.Drivers")
    app.setWindowIcon(QIcon.fromTheme("mainuan-drivers", QIcon(str(backend.SHARE / "logoMainuanDrivers.png"))))
    i18n.set_language(i18n.detect(QLocale.system().uiLanguages()))
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    engine = QQmlApplicationEngine()
    engine.addImageProvider("mdicon", backend.IconProvider())
    tr = backend.Translator()
    appsvc = backend.AppService()
    drivers = backend.DriverService()
    ctx = engine.rootContext()
    ctx.setContextProperty("tr", tr)
    ctx.setContextProperty("app", appsvc)
    ctx.setContextProperty("drivers", drivers)
    qml = backend.SHARE / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    if not engine.rootObjects():
        return 1
    return app.exec()
