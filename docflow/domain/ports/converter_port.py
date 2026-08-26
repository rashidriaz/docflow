from pathlib import Path
from typing import Callable, Protocol, runtime_checkable


@runtime_checkable
class IDocumentConverter(Protocol):
    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        """Convert source_path, writing output near output_path.

        Returns the actual path written -- usually output_path unchanged, but a
        converter may need a different extension for its output format (e.g.
        docling writing real HTML tables instead of markdown).

        on_progress, if given, may be called zero or more times with a short
        human-readable status string during a single file's conversion (e.g.
        "pages 21-40 of 64"). Single-shot converters can ignore it entirely --
        it exists for converters that internally process one file in chunks
        (large PDFs), where a whole file can take minutes and the per-file
        progress the use case already reports gives no feedback until it's
        completely done.
        """
        ...
