from dataclasses import dataclass


@dataclass
class ScannedFileDTO:
    name: str
    path: str
    size_bytes: int
    extension: str


@dataclass
class FolderScanResultDTO:
    folder_path: str
    files: list[ScannedFileDTO]
    total_count: int
