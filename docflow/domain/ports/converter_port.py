from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class IDocumentConverter(Protocol):
    def convert(self, source_path: Path, output_path: Path) -> None: ...
