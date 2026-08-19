"""Convert the rasterized (scan-like) sample invoice with docling, forcing full OCR --
this is the real test since the earlier PDF-text-layer run never exercised OCR at all."""
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption, ImageFormatOption

SRC = Path(__file__).parent / "sample_invoice_scan.png"

pipeline_options = PdfPipelineOptions()
pipeline_options.do_ocr = True
pipeline_options.do_table_structure = True

converter = DocumentConverter(
    format_options={
        InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline_options),
    }
)
result = converter.convert(str(SRC))
doc = result.document

md_out = Path(__file__).parent / "docling_ocr_output.md"
json_out = Path(__file__).parent / "docling_ocr_output.json"
md_out.write_text(doc.export_to_markdown(), encoding="utf-8")
json_out.write_text(doc.model_dump_json(indent=2), encoding="utf-8")

print("--- MARKDOWN (OCR path) ---")
print(doc.export_to_markdown())
print(f"\nwrote {md_out} and {json_out}")
