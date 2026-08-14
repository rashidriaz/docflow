from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ConversionResult:
    source_path: Path
    output_path: Path | None
    success: bool
    error_message: str = ""
