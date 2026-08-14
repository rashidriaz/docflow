from pathlib import Path

from docflow.features.file_browser.dtos import FolderScanResultDTO, ScannedFileDTO

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls",
    ".html", ".htm", ".csv", ".json", ".xml", ".zip",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".wav", ".mp3",
})


class ScanFolderUseCase:
    def execute(self, folder_path: str) -> FolderScanResultDTO:
        root = Path(folder_path)
        files = [
            ScannedFileDTO(
                name=f.name,
                path=str(f),
                size_bytes=f.stat().st_size,
                extension=f.suffix.lower(),
            )
            for f in sorted(root.iterdir())
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        return FolderScanResultDTO(
            folder_path=str(root),
            files=files,
            total_count=len(files),
        )
