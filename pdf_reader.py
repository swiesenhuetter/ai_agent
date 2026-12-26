from pathlib import Path

import pymupdf


DATA_DIRECTORY = Path(__file__).resolve().parent / "data"


def _resolve_pdf_path(pdf_path: str) -> Path:
    path = Path(pdf_path)
    if ".." in path.parts:
        raise ValueError("PDF paths cannot contain '..'.")

    data_directory = DATA_DIRECTORY.resolve()
    candidate = path if path.is_absolute() else data_directory / path
    resolved_path = candidate.resolve(strict=True)
    if not resolved_path.is_relative_to(data_directory):
        raise PermissionError("PDF path must be inside the data/ directory.")
    if not resolved_path.is_file():
        raise ValueError("PDF path must refer to a file.")
    return resolved_path


def read_pdf(pdf_path: str) -> str:
    """Extract text from a PDF, keeping page boundaries in the result."""
    resolved_path = _resolve_pdf_path(pdf_path)
    with pymupdf.open(resolved_path) as document:
        pages = []
        for page_number in range(document.page_count):
            page = document.load_page(page_number)
            extracted_text = page.get_text("text")
            if not isinstance(extracted_text, str):
                raise TypeError("PyMuPDF returned non-text content for text extraction.")
            page_text = extracted_text.strip()
            if page_text:
                pages.append(f"Page {page_number + 1}:\n{page_text}")

    if not pages:
        return "No extractable text found. The PDF may be scanned or contain no text."
    return "\n\n".join(pages)
