"""Qt WebChannel bridge between the React UI (docflow/ui) and the existing
Python backend. Holds the exact same state a MainViewModel would (settings,
files, progress, log) and, on every mutation, serializes the whole thing to
JSON and emits it via `stateChanged` -- one wholesale snapshot rather than
many granular signals, so the React side has a single source of truth and
the bridge surface stays small. All business logic (scanning, converting,
settings persistence) is delegated to the same use-cases/worker MainWindow
used -- this file only adapts that to a web-friendly shape.
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from docflow.features.conversion.dtos import ConversionProgressDTO, ConversionRequestDTO, ConversionResultDTO
from docflow.features.conversion.use_case import ConvertDocumentsUseCase
from docflow.features.file_browser.dtos import ScannedFileDTO
from docflow.features.file_browser.use_case import ScanFolderUseCase
from docflow.features.settings.dtos import SettingsDTO
from docflow.features.settings.use_case import LoadSettingsUseCase, SaveSettingsUseCase
from docflow.presentation.view_models.file_vm import FileViewModel, from_scanned_file
from docflow.presentation.view_models.main_vm import MainViewModel
from docflow.presentation.worker import ConversionWorker


def _now_ms() -> int:
    return int(datetime.now().timestamp() * 1000)


def _file_to_json(f: FileViewModel) -> dict:
    return {
        "path": f.path,
        "name": f.name,
        "sizeDisplay": f.size_display,
        "extensionDisplay": f.extension_display,
        "status": f.status,
        "errorMessage": f.error_message,
        "selected": f.selected,
        "outputPath": f.output_path,
        "startedAt": f.started_at,
        "finishedAt": f.finished_at,
    }


class Bridge(QObject):
    stateChanged = pyqtSignal(str)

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

        self._vm = MainViewModel(settings=self._load_settings.execute())
        self._output_paths: dict[str, str] = {}
        self._workers: set[ConversionWorker] = set()
        self._file_workers: dict[str, ConversionWorker] = {}
        self._global_total = 0
        self._global_completed = 0
        self._current_status_line = ""
        self._log: list[str] = []

    # ── State snapshot ──────────────────────────────────────────────────

    def _append_log(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"[{ts}] {msg}")
        self._log = self._log[-200:]

    def _push_state(self) -> None:
        s = self._vm.settings
        payload = {
            "theme": s.theme,
            "outputDir": s.output_dir,
            "folderPath": self._vm.folder_path,
            "files": [_file_to_json(f) for f in self._vm.files],
            "filterText": self._vm.filter_text,
            "isConverting": self._vm.is_converting,
            "completed": self._global_completed,
            "total": self._global_total,
            "currentStatusLine": self._current_status_line,
            "log": self._log,
            "settings": {
                "threads": s.threads,
                "imageMode": s.image_mode,
                "ollamaEndpoint": s.ollama_endpoint,
                "ollamaModel": s.ollama_model,
                "enablePlugins": s.enable_plugins,
                "rememberFolder": s.remember_folder,
                "ocrEnabled": s.ocr_enabled,
                "ocrLanguage": s.ocr_language,
            },
            "needsOutputDir": not bool(s.output_dir),
        }
        self.stateChanged.emit(json.dumps(payload))

    # ── Slots: file intake ────────────────────────────────────────────

    @pyqtSlot()
    def request_state(self) -> None:
        self._push_state()

    @pyqtSlot()
    def pick_folder(self) -> None:
        from PyQt6.QtWidgets import QFileDialog

        path = QFileDialog.getExistingDirectory(None, "Choose Folder")
        if not path:
            return
        result = self._scan.execute(path)
        self._vm.folder_path = path
        self._vm.files = [from_scanned_file(f) for f in result.files]
        self._append_log(f"Loaded folder: {path} ({len(result.files)} files)")
        if self._vm.settings.remember_folder:
            self._vm.settings.last_folder = path
            self._save_settings.execute(self._vm.settings)
        self._push_state()

    @pyqtSlot()
    def pick_files(self) -> None:
        from PyQt6.QtWidgets import QFileDialog

        paths, _ = QFileDialog.getOpenFileNames(None, "Choose Files")
        new_vms = [
            from_scanned_file(
                ScannedFileDTO(
                    path=p,
                    name=Path(p).name,
                    size_bytes=Path(p).stat().st_size,
                    extension=Path(p).suffix,
                )
            )
            for p in paths
            if Path(p).exists()
        ]
        self._vm.files.extend(new_vms)
        if new_vms:
            self._append_log(f"Added {len(new_vms)} file(s)")
        self._push_state()

    @pyqtSlot()
    def pick_output_dir(self) -> None:
        from PyQt6.QtWidgets import QFileDialog

        path = QFileDialog.getExistingDirectory(None, "Choose Output Folder")
        if not path:
            return
        self._vm.settings.output_dir = path
        self._save_settings.execute(self._vm.settings)
        self._push_state()

    @pyqtSlot(str)
    def remove_file(self, path: str) -> None:
        self._vm.files = [f for f in self._vm.files if f.path != path]
        self._push_state()

    @pyqtSlot(str, bool)
    def toggle_select(self, path: str, selected: bool) -> None:
        for f in self._vm.files:
            if f.path == path:
                f.selected = selected
                break
        self._push_state()

    @pyqtSlot()
    def select_all(self) -> None:
        for f in self._vm.files:
            f.selected = True
        self._push_state()

    @pyqtSlot()
    def deselect_all(self) -> None:
        for f in self._vm.files:
            f.selected = False
        self._push_state()

    @pyqtSlot(str)
    def set_filter(self, text: str) -> None:
        self._vm.filter_text = text
        self._push_state()

    @pyqtSlot()
    def clear_all(self) -> None:
        if self._vm.is_converting:
            return
        self._vm.files = []
        self._vm.folder_path = ""
        self._global_total = 0
        self._global_completed = 0
        self._current_status_line = ""
        self._append_log("Cleared all files")
        self._push_state()

    @pyqtSlot(str)
    def open_file(self, path: str) -> None:
        if path and os.path.exists(path):
            os.startfile(path)  # noqa: S606 -- user-chosen local file, same as the old MainWindow

    @pyqtSlot()
    def open_output_folder(self) -> None:
        path = self._vm.settings.output_dir
        if path and os.path.isdir(path):
            os.startfile(path)  # noqa: S606

    @pyqtSlot()
    def toggle_theme(self) -> None:
        s = self._vm.settings
        s.theme = "light" if s.theme == "dark" else "dark"
        self._save_settings.execute(s)
        self._push_state()

    @pyqtSlot(str)
    def save_settings(self, patch_json: str) -> None:
        patch = json.loads(patch_json)
        s = self._vm.settings
        field_map = {
            "threads": "threads",
            "imageMode": "image_mode",
            "ollamaEndpoint": "ollama_endpoint",
            "ollamaModel": "ollama_model",
            "enablePlugins": "enable_plugins",
            "rememberFolder": "remember_folder",
            "ocrEnabled": "ocr_enabled",
            "ocrLanguage": "ocr_language",
        }
        for js_key, py_attr in field_map.items():
            if js_key in patch:
                setattr(s, py_attr, patch[js_key])
        self._save_settings.execute(s)
        self._push_state()

    # ── Slots: conversion ─────────────────────────────────────────────

    def _start_conversion(self, paths: list[str]) -> None:
        if not paths or not self._vm.settings.output_dir:
            return
        for p in paths:
            self._append_log(f"Starting: {Path(p).name}")

        is_first = not self._workers
        self._vm.is_converting = True
        if is_first:
            self._global_total = 0
            self._global_completed = 0
        self._global_total += len(paths)

        for f in self._vm.files:
            if f.path in paths:
                f.status = "converting"
                f.started_at = _now_ms()
                f.finished_at = None
        self._push_state()

        request = ConversionRequestDTO(
            source_paths=paths, output_dir=self._vm.settings.output_dir, threads=self._vm.settings.threads
        )
        worker = ConversionWorker(self._make_convert, self._vm.settings, request, parent=self)
        self._workers.add(worker)
        for p in paths:
            self._file_workers[p] = worker
        worker.file_done.connect(self._on_file_done)
        worker.progress.connect(self._on_progress)
        worker.finished_all.connect(lambda results, w=worker: self._on_worker_finished(results, w))
        worker.init_failed.connect(lambda msg, w=worker, ps=paths: self._on_init_failed(msg, w, ps))
        worker.status.connect(self._on_status)
        worker.start()

    @pyqtSlot(str)
    def start_conversion(self, paths_json: str) -> None:
        paths = json.loads(paths_json) if paths_json else [f.path for f in self._vm.files if f.selected]
        self._start_conversion(paths)

    @pyqtSlot(str)
    def convert_single(self, path: str) -> None:
        file_vm = next((f for f in self._vm.files if f.path == path), None)
        if file_vm and file_vm.status == "converting":
            return
        self._start_conversion([path])

    @pyqtSlot()
    def stop_all(self) -> None:
        self._append_log("Stopping all conversions…")
        for w in self._workers:
            w.cancel()

    @pyqtSlot(str)
    def stop_file(self, path: str) -> None:
        self._append_log(f"Stopping: {Path(path).name}")
        worker = self._file_workers.get(path)
        if worker:
            worker.cancel()

    def _on_status(self, msg: str) -> None:
        self._current_status_line = msg
        self._append_log(msg)
        self._push_state()

    def _on_progress(self, p: ConversionProgressDTO) -> None:
        self._push_state()

    def _on_file_done(self, result: ConversionResultDTO) -> None:
        self._global_completed += 1
        name = Path(result.source_path).name
        if result.success:
            self._append_log(f"Done: {name} -> {Path(result.output_path).name}")
        else:
            self._append_log(f"Error: {name} - {result.error_message}")
        status = "done" if result.success else "error"
        for f in self._vm.files:
            if f.path == result.source_path:
                f.status = status
                f.error_message = result.error_message
                f.finished_at = _now_ms()
                if result.success:
                    f.output_path = result.output_path
                break
        self._push_state()

    def _on_init_failed(self, error_msg: str, worker: ConversionWorker, paths: list[str]) -> None:
        self._append_log(f"Converter init failed: {error_msg}")
        results = [
            ConversionResultDTO(source_path=p, output_path="", success=False, error_message=error_msg)
            for p in paths
        ]
        for p in paths:
            for f in self._vm.files:
                if f.path == p:
                    f.status = "error"
                    f.error_message = error_msg
        self._on_worker_finished(results, worker)

    def _on_worker_finished(self, results: list[ConversionResultDTO], worker: ConversionWorker) -> None:
        self._workers.discard(worker)
        self._file_workers = {p: w for p, w in self._file_workers.items() if w is not worker}
        if not self._workers:
            self._vm.is_converting = False
            self._current_status_line = ""
        self._push_state()
