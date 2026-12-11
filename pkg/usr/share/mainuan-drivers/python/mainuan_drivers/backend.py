"""Objects the QML interface talks to."""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Optional

from PySide6.QtCore import (Property, QFileSystemWatcher, QObject, QProcess, QProcessEnvironment, QTimer, QUrl, Signal,
                            Slot)
from PySide6.QtCore import QByteArray, Qt as _Qt
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider

from . import __version__, hardware, i18n, pages

SHARE = Path(os.environ.get("MAINUAN_DRIVERS_SHARE", "/usr/share/mainuan-drivers"))
HELPER = os.environ.get("MAINUAN_DRIVERS_HELPER", "/usr/lib/mainuan-drivers/helper.py")
NEEDS_SCAN = {"hardware", "nvidia", "amd", "intel", "wifi", "vm", "printers_w", "graphics"}
CREATOR = "David Caixinha"


class Translator(QObject):
    @Slot(str, result=str)
    def t(self, key: str) -> str:
        return i18n.t(key)

    @Slot(str, "QVariantList", result=str)
    def tf(self, key: str, args) -> str:
        text = i18n.t(key)
        for i, a in enumerate(args):
            text = text.replace("{%d}" % i, str(a))
            if i == 0:
                text = text.replace("{name}", str(a))
        return text

    language = Property(str, lambda self: i18n.language(), constant=True)


class AppService(QObject):
    themeChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dark = False
        self._accent = "#1fa3b8"
        self._kde = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "kdeglobals"
        self._watcher = QFileSystemWatcher(self)
        if self._kde.exists():
            self._watcher.addPath(str(self._kde))
        self._watcher.fileChanged.connect(self._changed)
        hints = QGuiApplication.styleHints()
        try:
            hints.colorSchemeChanged.connect(lambda *_: self._refresh())
        except Exception:
            pass
        self._refresh()

    def _changed(self, path: str) -> None:
        if path not in self._watcher.files() and os.path.exists(path):
            self._watcher.addPath(path)
        QTimer.singleShot(200, self._refresh)

    def _refresh(self) -> None:
        from PySide6.QtCore import Qt
        dark, accent = self._dark, self._accent
        scheme = QGuiApplication.styleHints().colorScheme()
        known = scheme != Qt.ColorScheme.Unknown
        if known:
            dark = scheme == Qt.ColorScheme.Dark
        try:
            general, section = {}, ""
            for line in self._kde.read_text(errors="replace").splitlines():
                line = line.strip()
                if line.startswith("["):
                    section = line
                elif section == "[General]" and "=" in line:
                    k, v = line.split("=", 1)
                    general[k] = v
            if not known:
                dark = "dark" in general.get("ColorScheme", "").lower()
            rgb = [int(x) for x in general.get("AccentColor", "").split(",")]
            if len(rgb) == 3:
                accent = "#%02x%02x%02x" % tuple(rgb)
        except (OSError, ValueError):
            pass
        if (dark, accent) != (self._dark, self._accent):
            self._dark, self._accent = dark, accent
            self.themeChanged.emit()

    darkTheme = Property(bool, lambda self: self._dark, notify=themeChanged)
    accentColor = Property(str, lambda self: self._accent, notify=themeChanged)
    appVersion = Property(str, lambda self: __version__, constant=True)
    creator = Property(str, lambda self: CREATOR, constant=True)
    logoSource = Property(str, lambda self: QUrl.fromLocalFile(str(SHARE / "logoMainuanDrivers.png")).toString(),
                          constant=True)
    navigation = Property("QVariantList", lambda self: pages.navigation(), constant=True)


class DriverService(QObject):
    pageLoaded = Signal(str, "QVariantMap")
    busyChanged = Signal()
    logAppended = Signal(str)
    jobChanged = Signal()
    jobFinished = Signal(bool)
    notice = Signal(str, str)
    _built = Signal(str, object)
    _scanned = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scan: Optional[dict] = None
        self._scan_lock = threading.Lock()
        self._proc: Optional[QProcess] = None
        self._title = ""
        self._status = ""  # "", running, done, failed
        self._log = ""
        self._built.connect(self._on_built)

    # ---- properties
    busy = Property(bool, lambda self: self._proc is not None, notify=busyChanged)
    jobTitle = Property(str, lambda self: self._title, notify=jobChanged)
    jobStatus = Property(str, lambda self: self._status, notify=jobChanged)
    jobLog = Property(str, lambda self: self._log, notify=jobChanged)

    # ---- pages
    def _ensure_scan(self) -> dict:
        with self._scan_lock:
            if self._scan is None:
                self._scan = hardware.scan()
            return self._scan

    @Slot(str)
    def loadPage(self, page_id: str) -> None:
        def work():
            try:
                scan = self._ensure_scan() if page_id in NEEDS_SCAN else None
                data = pages.build_page(page_id, scan)
            except Exception as exc:  # never leave the page on "loading"
                data = {"id": page_id, "title": page_id, "intro": str(exc), "color": "#1fa3b8", "sections": [],
                        "hero": {}, "heroActions": []}
            self._built.emit(page_id, data)

        threading.Thread(target=work, daemon=True).start()

    def _on_built(self, page_id: str, data) -> None:
        self.pageLoaded.emit(page_id, data)

    @Slot()
    def rescan(self) -> None:
        with self._scan_lock:
            self._scan = None

    # ---- actions
    @Slot("QVariantMap")
    def runAction(self, action) -> None:
        kind = action.get("kind")
        if kind == "url":
            QDesktopServices.openUrl(QUrl(action.get("url", "")))
        elif kind == "job":
            self.startJob(str(action.get("op", "")), [str(a) for a in action.get("args", [])],
                          str(action.get("title", "")))
        elif kind == "local":
            fn = action.get("fn")
            if fn == "scan":
                self.rescan()
                self.jobFinished.emit(True)
            elif fn == "nvidia-update":
                self._nvidia_update()

    def _nvidia_update(self) -> None:
        def work():
            r = hardware.nvidia_update_check()
            if r.get("error"):
                text = i18n.pick("Não foi possível contactar o servidor da NVIDIA. Verifique a ligação à Internet.",
                                 "Could not reach the NVIDIA server. Check your Internet connection.")
            elif not r.get("installed"):
                text = i18n.pick("Não há nenhum driver NVIDIA instalado.", "No NVIDIA driver is installed.")
            elif r["update"]:
                text = i18n.pick("Instalado: {i}\nMais recente: {l}\n\nHá uma atualização disponível. Reinstale o ramo "
                                 "do seu driver para a obter.",
                                 "Installed: {i}\nLatest: {l}\n\nAn update is available. Reinstall your driver "
                                 "branch to get it.").format(i=r["installed"], l=r["latest"])
            else:
                text = i18n.pick("O driver {i} está atualizado.", "Driver {i} is up to date.").format(i=r["installed"])
            self._notice_signal(i18n.pick("Atualizações NVIDIA", "NVIDIA updates"), text)

        threading.Thread(target=work, daemon=True).start()

    def _notice_signal(self, title: str, text: str) -> None:
        self.notice.emit(title, text)

    def startJob(self, op: str, args, title: str) -> None:
        if self._proc is not None:
            return
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("LANG", env.value("LANG", "C.UTF-8"))
        proc.setProcessEnvironment(env)
        proc.readyReadStandardOutput.connect(self._read)
        proc.finished.connect(self._finished)
        proc.errorOccurred.connect(self._error)
        self._proc, self._title, self._status, self._log = proc, title, "running", ""
        self.busyChanged.emit()
        self.jobChanged.emit()
        if os.environ.get("MAINUAN_DRIVERS_NO_PKEXEC") == "1":  # development only
            proc.start("python3", [HELPER, op, *args])
        else:
            proc.start("pkexec", ["/usr/bin/python3", HELPER, op, *args])

    def _read(self) -> None:
        if self._proc is None:
            return
        text = bytes(self._proc.readAllStandardOutput()).decode("utf-8", "replace").replace("\r", "\n")
        if text:
            self._log += text
            if len(self._log) > 200000:
                self._log = self._log[-150000:]
            self.logAppended.emit(text)
            self.jobChanged.emit()

    def _finished(self, code, _status) -> None:
        self._read()
        ok = code == 0
        if code in (126, 127) and not self._log.strip():
            self._log = i18n.t("job_cancelled") + "\n"
        self._status = "done" if ok else "failed"
        proc, self._proc = self._proc, None
        if proc is not None:
            proc.deleteLater()
        self.rescan()
        self.busyChanged.emit()
        self.jobChanged.emit()
        self.jobFinished.emit(ok)

    def _error(self, err) -> None:
        if self._proc is not None and self._proc.state() == QProcess.ProcessState.NotRunning and \
                err == QProcess.ProcessError.FailedToStart:
            self._log += i18n.t("job_failed", name=self._title) + "\n"
            self._finished(127, None)

    @Slot()
    def dismissJob(self) -> None:
        if self._proc is None:
            self._status, self._log, self._title = "", "", ""
            self.jobChanged.emit()


class IconProvider(QQuickImageProvider):
    """image://mdicon/<name>/<rrggbb>: a line icon of qml/icons painted in the given colour.

    It works with every Qt Quick renderer, including the software one used in virtual machines.
    """

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._cache = {}

    def requestImage(self, ident, size, requested):
        from PySide6.QtSvg import QSvgRenderer
        name, _, color = ident.partition("/")
        side = max(requested.width(), requested.height(), 24) if requested.isValid() else 48
        image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        path = SHARE / "qml" / "icons" / (os.path.basename(name) + ".svg")
        if not color or len(color) != 6 or not all(c in "0123456789abcdefABCDEF" for c in color):
            color = "888888"
        try:
            svg = self._cache.get(path) or path.read_text(encoding="utf-8")
            self._cache[path] = svg
            renderer = QSvgRenderer(QByteArray(svg.replace("#fff", "#" + color).encode("utf-8")))
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
        except OSError:
            pass
        size.setWidth(side)
        size.setHeight(side)
        return image
