from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class IDocumentConverter(Protocol):
    def convert(self, source_path: Path, output_path: Path) -> Path:
        """Convert source_path, writing output near output_path.

        Returns the actual path written -- usually output_path unchanged, but a
        converter may need a different extension for its output format (e.g.
        docling writing real HTML tables instead of markdown).
        """
        ...
