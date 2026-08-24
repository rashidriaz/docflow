from pathlib import Path
from typing import Callable

from docflow.domain.ports.llm_port import ILLMProvider


class MarkItDownAdapter:
    """IDocumentConverter backed by Microsoft markItDown.

    Handles only what docling doesn't cover (JSON, XML) -- everything docling
    understands natively (PDF, DOCX, PPTX, XLSX, XLS, HTML, CSV) routes through
    DoclingAdapter instead, via RoutingAdapter. Neither JSON nor XML carry
    embedded images worth OCR'ing, so this adapter has no OCR path.
    """

    def __init__(
        self,
        llm_provider: ILLMProvider,
        enable_plugins: bool = False,
    ) -> None:
        from markitdown import MarkItDown

        client = llm_provider.get_openai_compatible_client() if llm_provider.is_available() else None
        model = llm_provider.get_model_name() if llm_provider.is_available() else None
        self._md = MarkItDown(
            llm_client=client,
            llm_model=model,
            enable_plugins=enable_plugins,
        )

    def convert(
        self,
        source_path: Path,
        output_path: Path,
        on_progress: Callable[[str], None] | None = None,
    ) -> Path:
        from markdown_it import MarkdownIt

        # JSON/XML convert in one shot; no sub-file progress to report.
        result = self._md.convert(str(source_path))
        body = MarkdownIt().render(result.text_content)
        html_path = output_path.with_suffix(".html")
        html_path.write_text(
            f"<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body>{body}</body></html>",
            encoding="utf-8",
        )
        return html_path
