import pymupdf


def read_pdf(pdf_path: str) -> str:
    """Extract text from a PDF, keeping page boundaries in the result."""
    with pymupdf.open(pdf_path) as document:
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
