from dataclasses import dataclass

from docflow.features.file_browser.dtos import ScannedFileDTO


@dataclass
class FileViewModel:
    name: str
    path: str
    size_display: str
    extension_display: str
    status: str          # "ready" | "converting" | "done" | "error"
    error_message: str = ""
    selected: bool = True
    output_path: str = ""
    started_at: int | None = None   # epoch ms, set when conversion starts
    finished_at: int | None = None  # epoch ms, set when it's done/errored


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1_024:
        return f"{size_bytes} B"
    if size_bytes < 1_024 ** 2:
        return f"{size_bytes / 1_024:.1f} KB"
    return f"{size_bytes / 1_024 ** 2:.1f} MB"


def from_scanned_file(dto: ScannedFileDTO) -> FileViewModel:
    return FileViewModel(
        name=dto.name,
        path=dto.path,
        size_display=_format_size(dto.size_bytes),
        extension_display=dto.extension.lstrip(".").upper(),
        status="ready",
    )
