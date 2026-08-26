from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

from docflow.domain.ports.converter_port import IDocumentConverter
from docflow.features.conversion.dtos import (
    ConversionProgressDTO,
    ConversionRequestDTO,
    ConversionResultDTO,
)


class ConvertDocumentsUseCase:
    def __init__(self, converter: IDocumentConverter) -> None:
        self._converter = converter

    def execute(
        self,
        request: ConversionRequestDTO,
        on_file_done: Callable[[ConversionResultDTO], None] | None = None,
        on_progress: Callable[[ConversionProgressDTO], None] | None = None,
        should_stop: Callable[[], bool] | None = None,
        on_status: Callable[[str], None] | None = None,
    ) -> list[ConversionResultDTO]:
        output_dir = Path(request.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        results: list[ConversionResultDTO] = []
        total = len(request.source_paths)
        completed = 0

        # ponytail: single pool per run; per-user isolation not needed at this scale
        with ThreadPoolExecutor(max_workers=request.threads) as pool:
            futures = {
                pool.submit(self._convert_one, src, output_dir, on_status): src
                for src in request.source_paths
            }
            for future in as_completed(futures):
                if should_stop and should_stop():
                    for f in futures:
                        f.cancel()
                    break
                result: ConversionResultDTO = future.result()
                results.append(result)
                completed += 1
                if on_file_done:
                    on_file_done(result)
                if on_progress:
                    on_progress(ConversionProgressDTO(
                        completed=completed,
                        total=total,
                        current_file=Path(result.source_path).name,
                    ))

        return results

    def _convert_one(
        self,
        source_path: str,
        output_dir: Path,
        on_status: Callable[[str], None] | None = None,
    ) -> ConversionResultDTO:
        src = Path(source_path)
        out = output_dir / (src.stem + src.suffix + ".html")
        try:
            actual_out = self._converter.convert(src, out, on_status)
            return ConversionResultDTO(
                source_path=source_path,
                output_path=str(actual_out),
                success=True,
            )
        except Exception as exc:
            return ConversionResultDTO(
                source_path=source_path,
                output_path="",
                success=False,
                error_message=str(exc),
            )
