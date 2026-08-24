"""Phase 2 visual test — GUI with mock use cases (no markItDown needed).

Run: python tests/test_phase2.py

Simulates 6 files in the list. Hit Convert to watch the animated progress.
Every 5th file is made to fail so the error badge is visible.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from docflow.features.conversion.dtos import (
    ConversionProgressDTO,
    ConversionRequestDTO,
    ConversionResultDTO,
)
from docflow.features.file_browser.dtos import FolderScanResultDTO, ScannedFileDTO
from docflow.features.settings.dtos import SettingsDTO


class _MockScanUseCase:
    def execute(self, folder_path: str) -> FolderScanResultDTO:
        files = [
            ScannedFileDTO("annual_report_2024.pdf",  f"{folder_path}/annual_report_2024.pdf",  2_400_000, ".pdf"),
            ScannedFileDTO("q3_presentation.pptx",    f"{folder_path}/q3_presentation.pptx",    1_100_000, ".pptx"),
            ScannedFileDTO("budget_overview.xlsx",     f"{folder_path}/budget_overview.xlsx",      456_000, ".xlsx"),
            ScannedFileDTO("product_design_doc.docx", f"{folder_path}/product_design_doc.docx",   789_000, ".docx"),
            ScannedFileDTO("meeting_notes.html",       f"{folder_path}/meeting_notes.html",        124_000, ".html"),
            ScannedFileDTO("raw_data_export.csv",      f"{folder_path}/raw_data_export.csv",        67_000, ".csv"),
        ]
        return FolderScanResultDTO(folder_path=folder_path, files=files, total_count=len(files))


class _MockLoadSettingsUseCase:
    def execute(self) -> SettingsDTO:
        return SettingsDTO(output_dir="C:/Users/Demo/DocFlow Output", theme="dark")


class _MockSaveSettingsUseCase:
    def execute(self, settings: SettingsDTO) -> None:
        pass


class _MockConvertUseCase:
    def execute(
        self,
        request: ConversionRequestDTO,
        on_file_done=None,
        on_progress=None,
    ) -> list[ConversionResultDTO]:
        results = []
        for i, path in enumerate(request.source_paths):
            time.sleep(0.6)
            success = i % 5 != 4
            result = ConversionResultDTO(
                source_path=path,
                output_path=path.rsplit(".", 1)[0] + ".html" if success else "",
                success=success,
                error_message="" if success else "Simulated read error",
            )
            if on_file_done:
                on_file_done(result)
            if on_progress:
                on_progress(ConversionProgressDTO(
                    completed=i + 1,
                    total=len(request.source_paths),
                    current_file=Path(path).name,
                ))
            results.append(result)
        return results


def _mock_convert_factory(settings: SettingsDTO) -> _MockConvertUseCase:
    return _MockConvertUseCase()


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    from docflow.presentation.app import DocFlowApp

    app = QApplication(sys.argv)
    app.setApplicationName("DocFlow — Visual Test")

    window = DocFlowApp.create_window(
        scan_use_case=_MockScanUseCase(),
        load_settings=_MockLoadSettingsUseCase(),
        save_settings=_MockSaveSettingsUseCase(),
        convert_use_case_factory=_mock_convert_factory,
    )
    window.show()
    sys.exit(app.exec())
