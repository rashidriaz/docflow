"""Exercise the ACTUAL docflow conversion pipeline (RoutingAdapter -> DoclingAdapter),
not the standalone docling prototype script, against the synthetic sample invoice."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from docflow.infrastructure.docling_adapter import DoclingAdapter
from docflow.infrastructure.markitdown_adapter import MarkItDownAdapter
from docflow.infrastructure.null_llm_adapter import NullLLMAdapter
from docflow.infrastructure.routing_adapter import RoutingAdapter
from docflow.infrastructure.tesseract_adapter import TesseractOCRAdapter

SRC = Path(__file__).parent / "sample_invoice.pdf"
OUT = Path(__file__).parent / "real_adapter_output.md"

md_adapter = MarkItDownAdapter(NullLLMAdapter(), enable_plugins=False, ocr_language="eng")
docling_adapter = DoclingAdapter(ocr_language="eng")
ocr_adapter = TesseractOCRAdapter("eng")
router = RoutingAdapter(md_adapter, docling_adapter, ocr_adapter)

router.convert(SRC, OUT)
print(OUT.read_text(encoding="utf-8"))
