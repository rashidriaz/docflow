import os
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QByteArray, Qt, QTimer
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from docflow.features.conversion.dtos import ConversionProgressDTO, ConversionRequestDTO, ConversionResultDTO
from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.presentation.dialogs.settings_dialog import SettingsDialog
from docflow.presentation.dialogs.welcome_dialog import WelcomeDialog
from docflow.presentation.theme import DARK, LIGHT, ColorTokens, apply_titlebar_theme, build_stylesheet, get_tokens
from docflow.presentation.view_models.file_vm import FileViewModel, from_scanned_file
from docflow.presentation.view_models.main_vm import MainViewModel
from docflow.presentation.widgets.drop_zone import DropZone
from docflow.presentation.widgets.file_list_widget import FileListWidget
from docflow.presentation.widgets.progress_panel import ProgressPanel
from docflow.presentation.worker import ConversionWorker

_LOGO_PATH = Path(__file__).parent.parent.parent / "resources" / "logo.svg"


class MainWindow(QMainWindow):
    def __init__(
        self,
        scan_use_case: ScanFolderUseCase,
        load_settings: LoadSettingsUseCase,
        save_settings: SaveSettingsUseCase,
        convert_use_case_factory: Callable[[SettingsDTO], ConvertDocumentsUseCase],
    ) -> None:
        super().__init__()
        self._scan = scan_use_case
        self._load_settings = load_settings
        self._save_settings = save_settings
        self._make_convert = convert_use_case_factory
        self._worker: ConversionWorker | None = None
        self._vm = MainViewModel(settings=self._load_settings.execute())
        self._setup_window()
        self._setup_ui()
        self._setup_shortcuts()
        self._apply_theme()
        QTimer.singleShot(0, self._check_first_run)

    # ── Window setup ──────────────────────────────────────────────────────────

    def _setup_window(self) -> None:
        self.setWindowTitle("DocFlow")
        self.setMinimumSize(640, 480)
        self.resize(1020, 700)
        if _LOGO_PATH.exists():
            self.setWindowIcon(QIcon(str(_LOGO_PATH)))
        geo = self._vm.settings.window_geometry
        if geo:
            self.restoreGeometry(QByteArray.fromBase64(geo.encode()))
            self._clamp_to_screen()

    def _clamp_to_screen(self) -> None:
        screen = QApplication.primaryScreen().availableGeometry()
        geo = self.frameGeometry()
        geo.moveRight(min(geo.right(), screen.right()))
        geo.moveBottom(min(geo.bottom(), screen.bottom()))
        geo.moveLeft(max(geo.left(), screen.left()))
        geo.moveTop(max(geo.top(), screen.top()))
        self.move(geo.topLeft())

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+A"), self).activated.connect(self._on_select_all)
        QShortcut(QKeySequence("Delete"), self).activated.connect(self._on_delete_selected)
        QShortcut(QKeySequence("Return"), self).activated.connect(self._on_convert)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self._on_deselect_all)

    # ── UI construction ───────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_header())
        root_layout.addWidget(self._build_output_bar())   # ← top, not bottom
        root_layout.addWidget(self._build_content(), stretch=1)
        root_layout.addWidget(self._build_action_bar())

    def _build_header(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("header")
        frame.setFixedHeight(54)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(10)

        # Logo icon
        if _LOGO_PATH.exists():
            logo_icon = QLabel()
            logo_icon.setPixmap(QIcon(str(_LOGO_PATH)).pixmap(26, 26))
            logo_icon.setStyleSheet("background: transparent;")
            layout.addWidget(logo_icon)

        logo_text = QLabel("DocFlow")
        logo_text.setObjectName("title")
        layout.addWidget(logo_text)
        layout.addStretch()

        self._theme_btn = QPushButton("☀" if self._vm.settings.theme == "dark" else "🌙")
        self._theme_btn.setObjectName("ghost")
        self._theme_btn.setFixedSize(34, 34)
        self._theme_btn.setToolTip("Toggle theme")
        self._theme_btn.clicked.connect(self._toggle_theme)

        settings_btn = QPushButton("⚙  Settings")
        settings_btn.setObjectName("ghost")
        settings_btn.clicked.connect(self._open_settings)

        layout.addWidget(self._theme_btn)
        layout.addWidget(settings_btn)
        return frame

    def _build_output_bar(self) -> QFrame:
        """Output folder row — sits at the top, always visible."""
        frame = QFrame()
        frame.setObjectName("output_bar")
        frame.setFixedHeight(42)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(18, 0, 14, 0)
        layout.setSpacing(8)

        icon = QLabel("📂")
        icon.setStyleSheet("font-size: 14px; background: transparent;")
        icon.setFixedWidth(20)

        self._output_label = QLabel(
            self._vm.settings.output_dir or "No output folder — click Change to set one"
        )
        self._output_label.setObjectName("muted")
        self._output_label.setStyleSheet("font-size: 12px; background: transparent;")
        self._output_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        change_btn = QPushButton("Change")
        change_btn.setObjectName("ghost")
        change_btn.setFixedHeight(26)
        change_btn.clicked.connect(self._on_change_output_dir)

        self._open_output_btn = QPushButton("Open Folder")
        self._open_output_btn.setObjectName("ghost")
        self._open_output_btn.setFixedHeight(26)
        self._open_output_btn.setEnabled(bool(self._vm.settings.output_dir))
        self._open_output_btn.clicked.connect(self._on_open_output)

        layout.addWidget(icon)
        layout.addWidget(self._output_label)
        layout.addWidget(change_btn)
        layout.addWidget(self._open_output_btn)
        return frame

    def _build_content(self) -> QWidget:
        widget = QWidget()
        widget.setObjectName("content_area")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 12, 16, 8)
        layout.setSpacing(8)

        self._drop_zone = DropZone()
        self._drop_zone.folder_selected.connect(self._on_folder_selected)
        self._drop_zone.files_selected.connect(self._on_files_added)
        if self._vm.folder_path:
            self._drop_zone.set_current_path(self._vm.folder_path)

        layout.addWidget(self._drop_zone)
        layout.addWidget(self._build_file_list_header())

        self._file_list = FileListWidget()
        self._file_list.selection_changed.connect(self._on_selection_changed)
        self._file_list.remove_requested.connect(self._on_file_removed)
        self._file_list.open_requested.connect(self._on_open_file)
        self._file_list.convert_requested.connect(self._on_convert_single)
        layout.addWidget(self._file_list, stretch=1)

        return widget

    def _build_file_list_header(self) -> QFrame:
        widget = QFrame()
        widget.setObjectName("filter_bar")
        widget.setFixedHeight(50)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self._count_label = QLabel("No folder selected")
        self._count_label.setObjectName("muted")
        self._count_label.setStyleSheet("font-size: 12px;")

        select_all = QPushButton("All")
        select_all.setObjectName("ghost")
        select_all.setFixedHeight(26)
        select_all.clicked.connect(self._on_select_all)

        sep = QLabel("|")
        sep.setObjectName("muted")

        deselect = QPushButton("None")
        deselect.setObjectName("ghost")
        deselect.setFixedHeight(26)
        deselect.clicked.connect(self._on_deselect_all)

        self._filter_input = QLineEdit()
        self._filter_input.setPlaceholderText("Filter files...")
        self._filter_input.setFixedWidth(180)
        self._filter_input.setFixedHeight(34)
        self._filter_input.textChanged.connect(self._on_filter_changed)

        layout.addWidget(self._count_label)
        layout.addWidget(select_all)
        layout.addWidget(sep)
        layout.addWidget(deselect)
        layout.addStretch()
        layout.addWidget(self._filter_input)
        return widget

    def _build_action_bar(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("action_bar")
        frame.setFixedHeight(62)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(18, 8, 18, 8)
        layout.setSpacing(16)

        self._progress = ProgressPanel()
        self._progress.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setObjectName("ghost")
        self._cancel_btn.setVisible(False)
        self._cancel_btn.clicked.connect(self._on_cancel)

        self._convert_btn = QPushButton("Convert")
        self._convert_btn.setObjectName("accent")
        self._convert_btn.setEnabled(False)
        self._convert_btn.clicked.connect(self._on_convert)

        layout.addWidget(self._progress, stretch=1)
        layout.addWidget(self._cancel_btn)
        layout.addWidget(self._convert_btn)
        return frame

    # ── Theme ─────────────────────────────────────────────────────────────────

    def _apply_theme(self) -> None:
        dark = self._vm.settings.theme == "dark"
        tokens = get_tokens(dark)
        QApplication.instance().setStyleSheet(build_stylesheet(tokens))
        self._file_list.update_theme(tokens)
        apply_titlebar_theme(int(self.winId()), dark)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        apply_titlebar_theme(int(self.winId()), self._vm.settings.theme == "dark")

    def _toggle_theme(self) -> None:
        s = self._vm.settings
        s.theme = "light" if s.theme == "dark" else "dark"
        self._theme_btn.setText("☀" if s.theme == "dark" else "🌙")
        self._apply_theme()
        self._save_settings.execute(s)

    # ── First run ─────────────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:
        self._vm.settings.window_geometry = self.saveGeometry().toBase64().data().decode()
        self._save_settings.execute(self._vm.settings)
        super().closeEvent(event)

    def _check_first_run(self) -> None:
        if not self._vm.has_output_dir:
            dlg = WelcomeDialog(self)
            dlg.output_dir_chosen.connect(self._on_output_dir_chosen)
            dlg.exec()

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_folder_selected(self, path: str) -> None:
        result = self._scan.execute(path)
        self._vm.folder_path = path
        self._vm.files = [from_scanned_file(f) for f in result.files]

        if self._vm.settings.remember_folder:
            self._vm.settings.last_folder = path
            self._save_settings.execute(self._vm.settings)

        self._drop_zone.set_current_path(path)
        self._file_list.populate(self._vm.files)
        self._update_count_label()
        self._update_convert_btn()

    def _on_file_removed(self, path: str) -> None:
        self._vm.files = [f for f in self._vm.files if f.path != path]
        self._update_count_label()
        self._update_convert_btn()

    def _on_open_file(self, path: str) -> None:
        if os.path.exists(path):
            os.startfile(path)
        elif self._vm.settings.output_dir and os.path.isdir(self._vm.settings.output_dir):
            os.startfile(self._vm.settings.output_dir)

    def _on_selection_changed(self, path: str, selected: bool) -> None:
        for f in self._vm.files:
            if f.path == path:
                f.selected = selected
                break
        self._update_convert_btn()

    def _on_select_all(self) -> None:
        for f in self._vm.files:
            f.selected = True
        self._file_list.select_all()
        self._update_convert_btn()

    def _on_deselect_all(self) -> None:
        for f in self._vm.files:
            f.selected = False
        self._file_list.deselect_all()
        self._update_convert_btn()

    def _on_filter_changed(self, text: str) -> None:
        self._vm.filter_text = text
        self._file_list.apply_filter(text)
        self._update_count_label()

    def _on_change_output_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose Output Folder")
        if path:
            self._on_output_dir_chosen(path)

    def _on_output_dir_chosen(self, path: str) -> None:
        self._vm.settings.output_dir = path
        self._save_settings.execute(self._vm.settings)
        self._output_label.setText(path)
        self._open_output_btn.setEnabled(True)
        self._update_convert_btn()

    def _on_open_output(self) -> None:
        path = self._vm.settings.output_dir
        if path and os.path.isdir(path):
            os.startfile(path)

    def _on_convert(self) -> None:
        self._start_conversion(self._file_list.selected_paths)

    def _on_convert_single(self, path: str) -> None:
        if self._vm.is_converting:
            return  # one batch at a time
        self._start_conversion([path])

    def _start_conversion(self, paths: list[str]) -> None:
        if not paths or not self._vm.settings.output_dir:
            return

        self._vm.is_converting = True
        self._vm.completed = 0
        self._vm.total = len(paths)
        self._progress.reset()
        self._progress.start(len(paths))
        self._convert_btn.setEnabled(False)
        self._cancel_btn.setVisible(True)
        self._file_list.set_interactive(False)

        for path in paths:
            self._file_list.update_file_status(path, "converting")
            self._file_list.lock_file(path)

        request = ConversionRequestDTO(
            source_paths=paths,
            output_dir=self._vm.settings.output_dir,
            threads=self._vm.settings.threads,
        )
        use_case = self._make_convert(self._vm.settings)
        self._worker = ConversionWorker(use_case, request, parent=self)
        self._worker.file_done.connect(self._on_file_done)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_all.connect(self._on_conversion_finished)
        self._worker.start()

    def _on_file_done(self, result: ConversionResultDTO) -> None:
        status = "done" if result.success else "error"
        self._file_list.update_file_status(
            result.source_path,
            status,
            output_path=result.output_path if result.success else "",
            error=result.error_message,
        )

    def _on_progress(self, p: ConversionProgressDTO) -> None:
        self._vm.completed = p.completed
        self._progress.update(p.completed, p.total, p.current_file)

    def _on_files_added(self, paths: list[str]) -> None:
        from docflow.features.file_browser.dtos import ScannedFileDTO
        new_vms = [
            from_scanned_file(ScannedFileDTO(
                path=p,
                name=Path(p).name,
                size_bytes=Path(p).stat().st_size,
                extension=Path(p).suffix,
            ))
            for p in paths
            if Path(p).exists()
        ]
        self._vm.files.extend(new_vms)
        self._file_list.append_items(new_vms)
        self._update_count_label()
        self._update_convert_btn()

    def _on_delete_selected(self) -> None:
        self._file_list.remove_selected()

    def _on_cancel(self) -> None:
        if self._worker:
            self._worker.cancel()
        self._cancel_btn.setVisible(False)

    def _on_conversion_finished(self, results: list[ConversionResultDTO]) -> None:
        self._vm.is_converting = False
        succeeded = sum(1 for r in results if r.success)
        failed = len(results) - succeeded
        self._progress.finish(succeeded, len(results), failed)
        self._cancel_btn.setVisible(False)
        self._file_list.set_interactive(True)
        self._update_convert_btn()
        self._worker = None

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self._vm.settings, self)
        if dlg.exec() and dlg.result_settings:
            theme_changed = dlg.result_settings.theme != self._vm.settings.theme
            self._vm.settings = dlg.result_settings
            self._save_settings.execute(self._vm.settings)
            self._output_label.setText(self._vm.settings.output_dir or "No output folder set")
            self._open_output_btn.setEnabled(bool(self._vm.settings.output_dir))
            if theme_changed:
                self._theme_btn.setText("☀" if self._vm.settings.theme == "dark" else "🌙")
                self._apply_theme()

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _update_count_label(self) -> None:
        visible = self._file_list.visible_count
        total = len(self._vm.files)
        if total == 0:
            self._count_label.setText("No files found")
        elif visible == total:
            self._count_label.setText(f"{total} file{'s' if total != 1 else ''} found")
        else:
            self._count_label.setText(f"{visible} of {total} files")

    def _update_convert_btn(self) -> None:
        count = sum(1 for f in self._vm.visible_files if f.selected)
        has_output = self._vm.has_output_dir
        enabled = count > 0 and has_output and not self._vm.is_converting
        self._convert_btn.setEnabled(enabled)
        self._convert_btn.setText(
            f"Convert All ({count})" if count > 0 else "Convert All"
        )
