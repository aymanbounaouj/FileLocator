"""Create only synthetic fixtures for testing an installed MSIX."""
import argparse
from pathlib import Path

from docx import Document
from openpyxl import Workbook

from filelocator.store_probe import FIXTURE_MARKER, PHRASES
from ocr_fixtures import render_sample
from packed_smoke import generate, generate_large_pdf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    folder.mkdir()
    (folder / "synthetic-review-marker.txt").write_text(FIXTURE_MARKER, encoding="ascii")
    documents = folder / "documents"
    documents.mkdir()
    generate(documents, ocr=False)
    generate_large_pdf(documents)
    document = Document()
    document.add_paragraph("portable marker")
    document.save(documents / "z-doc.docx")
    book = Workbook()
    book.active["A1"] = "portable marker"
    book.save(documents / "z-sheet.xlsx")

    ocr = folder / "ocr"
    ocr.mkdir()
    for language, phrase in PHRASES.items():
        sample = render_sample(language, phrase, "arial.ttf")
        sample.save(ocr / f"sample-{language}.png", dpi=(150, 150))
        sample.save(ocr / f"sample-{language}.pdf")
