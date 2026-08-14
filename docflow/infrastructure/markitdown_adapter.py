import base64
import io
import re
from pathlib import Path

from docflow.domain.ports.llm_port import ILLMProvider

_EMBEDDED_IMAGE_RE = re.compile(r'!\[.*?\]\((data:image/[^;]+;base64,[^)]*)\)')


class MarkItDownAdapter:
    """IDocumentConverter backed by Microsoft markItDown."""

    def __init__(
        self,
        llm_provider: ILLMProvider,
        enable_plugins: bool = False,
        ocr_language: str | None = None,
    ) -> None:
        from markitdown import MarkItDown

        client = llm_provider.get_openai_compatible_client() if llm_provider.is_available() else None
        model = llm_provider.get_model_name() if llm_provider.is_available() else None
        self._md = MarkItDown(
            llm_client=client,
            llm_model=model,
            enable_plugins=enable_plugins,
        )
        self._ocr_language = ocr_language

    def convert(self, source_path: Path, output_path: Path) -> None:
        # keep_data_uris=True preserves full base64 so we can OCR embedded images
        result = self._md.convert(str(source_path), keep_data_uris=bool(self._ocr_language))
        text = result.text_content
        if self._ocr_language:
            text = self._ocr_embedded_images(text)
        output_path.write_text(text, encoding="utf-8")

    def _ocr_embedded_images(self, text: str) -> str:
        import pytesseract
        from PIL import Image

        def _ocr(match: re.Match) -> str:
            try:
                b64 = match.group(1).split(";base64,", 1)[1]
                img = Image.open(io.BytesIO(base64.b64decode(b64)))
                return pytesseract.image_to_string(img, lang=self._ocr_language, timeout=30).strip()
            except Exception:
                return ""

        return _EMBEDDED_IMAGE_RE.sub(_ocr, text)
