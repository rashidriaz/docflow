import sys
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QByteArray, QUrl
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QMainWindow

from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.presentation.app_icon import build_app_icon
from docflow.presentation.web_bridge import Bridge

if getattr(sys, "frozen", False):
    _UI_INDEX = Path(sys._MEIPASS) / "docflow" / "ui" / "dist" / "index.html"  # type: ignore[attr-defined]
else:
    _UI_INDEX = Path(__file__).parent.parent.parent / "docflow" / "ui" / "dist" / "index.html"


class MainWindow(QMainWindow):
    def __init__(
        self,
        scan_use_case: ScanFolderUseCase,
        load_settings: LoadSettingsUseCase,
        save_settings: SaveSettingsUseCase,
        convert_use_case_factory: Callable[[SettingsDTO], ConvertDocumentsUseCase],
    ) -> None:
        super().__init__()
        self.setWindowTitle("DocFlow")
        self.setMinimumSize(640, 480)
        self.resize(1100, 760)
        self.setWindowIcon(build_app_icon())

        self._bridge = Bridge(
            scan_use_case=scan_use_case,
            load_settings=load_settings,
            save_settings=save_settings,
            convert_use_case_factory=convert_use_case_factory,
        )

        self._view = QWebEngineView()
        self.setCentralWidget(self._view)

        self._channel = QWebChannel()
        self._channel.registerObject("bridge", self._bridge)
        self._view.page().setWebChannel(self._channel)

        geo = self._bridge._vm.settings.window_geometry
        if geo:
            self.restoreGeometry(QByteArray.fromBase64(geo.encode()))
            self._clamp_to_screen()

        if _UI_INDEX.exists():
            self._view.load(QUrl.fromLocalFile(str(_UI_INDEX)))
        else:
            self._view.setHtml(
                "<body style='background:#0b0d12;color:#fff;font-family:sans-serif;"
                "padding:40px'><h2>UI build missing</h2>"
                "<p>Run <code>npm run build</code> in docflow/ui, then relaunch.</p></body>"
            )

    def _clamp_to_screen(self) -> None:
        screen = QApplication.primaryScreen().availableGeometry()
        geo = self.frameGeometry()
        geo.moveRight(min(geo.right(), screen.right()))
        geo.moveBottom(min(geo.bottom(), screen.bottom()))
        geo.moveLeft(max(geo.left(), screen.left()))
        geo.moveTop(max(geo.top(), screen.top()))
        self.move(geo.topLeft())

    def closeEvent(self, event) -> None:
        s = self._bridge._vm.settings
        s.window_geometry = self.saveGeometry().toBase64().data().decode()
        self._bridge._save_settings.execute(s)
        super().closeEvent(event)
