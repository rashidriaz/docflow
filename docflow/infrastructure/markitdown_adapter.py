from pathlib import Path

from docflow.domain.ports.llm_port import ILLMProvider


class MarkItDownAdapter:
    """IDocumentConverter backed by Microsoft markItDown."""

    def __init__(self, llm_provider: ILLMProvider, enable_plugins: bool = False) -> None:
        from markitdown import MarkItDown

        client = llm_provider.get_openai_compatible_client() if llm_provider.is_available() else None
        model = llm_provider.get_model_name() if llm_provider.is_available() else None
        self._md = MarkItDown(
            llm_client=client,
            llm_model=model,
            enable_plugins=enable_plugins,
        )

    def convert(self, source_path: Path, output_path: Path) -> None:
        result = self._md.convert(str(source_path))
        output_path.write_text(result.text_content, encoding="utf-8")
