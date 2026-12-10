from dataclasses import dataclass
from pathlib import Path
import re

import pymupdf


class PDFExtractionError(Exception):
    """Base error raised when text extraction from a PDF fails."""


class InvalidPDFError(PDFExtractionError):
    """Raised when a file is not a valid, readable, unencrypted PDF."""


class ScannedPDFError(PDFExtractionError):
    """Raised when a PDF appears to be an image-only scan without selectable text."""


@dataclass
class PDFExtractionResult:
    text: str
    page_count: int
    image_count: int
    is_scanned: bool = False


def clean_extracted_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def inspect_and_extract_pdf(file_path: str | Path) -> PDFExtractionResult:
    path = Path(file_path)
    if not path.exists():
        raise InvalidPDFError(f"Resume file not found: {path}")

    header = path.read_bytes()[:8]
    if not header.startswith(b"%PDF"):
        raise InvalidPDFError("Uploaded file is not a valid PDF document (missing %PDF header).")

    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise InvalidPDFError(f"Failed to open PDF document: {exc}") from exc

    try:
        if doc.needs_pass:
            raise InvalidPDFError("Password-protected PDFs cannot be parsed. Please upload an unlocked PDF.")

        page_count = len(doc)
        if page_count == 0:
            raise InvalidPDFError("The uploaded PDF contains zero pages.")

        pages_text: list[str] = []
        image_count = 0
        for page in doc:
            image_count += len(page.get_images(full=True))
            page_text = page.get_text("text")
            if page_text:
                pages_text.append(page_text)

        combined = clean_extracted_text("\n".join(pages_text))
        if len(combined) < 25:
            if image_count > 0:
                raise ScannedPDFError(
                    "Scanned PDF detected: the document contains embedded images with no selectable text. "
                    "Please upload a text-based PDF or run OCR before parsing."
                )
            raise PDFExtractionError(
                "No readable text could be extracted from the PDF. Please upload a valid text-based resume."
            )

        return PDFExtractionResult(
            text=combined,
            page_count=page_count,
            image_count=image_count,
            is_scanned=False,
        )
    finally:
        doc.close()


def extract_text_from_pdf(file_path: str | Path) -> str:
    return inspect_and_extract_pdf(file_path).text
