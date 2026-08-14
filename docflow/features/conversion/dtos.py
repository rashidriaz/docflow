from dataclasses import dataclass


@dataclass
class ConversionRequestDTO:
    source_paths: list[str]
    output_dir: str
    threads: int


@dataclass
class ConversionProgressDTO:
    completed: int
    total: int
    current_file: str


@dataclass
class ConversionResultDTO:
    source_path: str
    output_path: str
    success: bool
    error_message: str = ""
