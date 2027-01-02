"""Step 1 of the RAG pipeline: turn files in data/ into Document records.

Run from the repository root:
    python -m rag.loaders                 # overview of everything that is loaded
    python -m rag.loaders E030 53         # show page 53 of the file matching "E030"
"""

import sys
from collections import Counter
from dataclasses import dataclass
from typing import Iterator

from pdf_reader import DATA_DIRECTORY, read_pdf_pages

# Which files belong to the knowledge base, as glob patterns relative to data/.
INCLUDE = [
    "SECS-GEM/*.md",
    "python_secsgem/docs/**/*.md",
    "python_secsgem/samples/**/*.py",
    "python_secsgem/secsgem/**/*.py",
    "python_secsgem/secsgem/secs/*.yaml",
    "secs_spec-main/*.pdf",
]

# Files matched above that we leave out again.
EXCLUDE = {
    "secs_spec-main/secsgem.pdf",  # manual for the outdated version 0.0.3
    "secs_spec-main/DISCO_homepage.pdf",  # website text, not SECS/GEM
    "secs_spec-main/DAD3240  切割机  产品信息  DISCO Corporation.pdf",  # product sheet
}


@dataclass(frozen=True)
class Document:
    """A piece of text plus the metadata that says where it came from."""

    text: str
    source: str  # path relative to data/, always with forward slashes
    page: int | None = None  # page in the PDF file, starting at 1; None for other files


def find_sources() -> list[str]:
    """Return the relative path of every file that belongs to the knowledge base."""
    found = {
        path.relative_to(DATA_DIRECTORY).as_posix()
        for pattern in INCLUDE
        for path in DATA_DIRECTORY.glob(pattern)
        if path.is_file()
    }
    return sorted(found - EXCLUDE)


def load_source(source: str) -> Iterator[Document]:
    """Load one file: a PDF gives one Document per page, other files give one in total."""
    if source.lower().endswith(".pdf"):
        for page_number, text in read_pdf_pages(source):
            yield Document(text, source, page_number)
    else:
        text = (DATA_DIRECTORY / source).read_text(encoding="utf-8")
        if text.strip():
            yield Document(text, source)


def load_documents() -> Iterator[Document]:
    """Load every file of the knowledge base."""
    for source in find_sources():
        yield from load_source(source)


def _print_overview() -> None:
    files, documents, characters = Counter(), Counter(), Counter()
    for source in find_sources():
        file_type = source.rsplit(".", 1)[-1]
        files[file_type] += 1
        for document in load_source(source):
            documents[file_type] += 1
            characters[file_type] += len(document.text)

    print(f"{'type':<6}{'files':>7}{'documents':>11}{'characters':>12}")
    for file_type in sorted(files):
        print(f"{file_type:<6}{files[file_type]:>7}{documents[file_type]:>11}{characters[file_type]:>12,}")
    print(f"{'total':<6}{files.total():>7}{documents.total():>11}{characters.total():>12,}")


def _print_document(name: str, page: int | None) -> None:
    matches = [source for source in find_sources() if name.lower() in source.lower()]
    if len(matches) != 1:
        print(f"'{name}' matches {len(matches)} files, please be more specific:")
        for source in matches[:20]:
            print(f"  {source}")
        return

    for document in load_source(matches[0]):
        if page is None or document.page == page:
            print(f"source: {document.source}\npage:   {document.page}\n\n{document.text}")
            return
    print(f"{matches[0]} has no text on page {page}.")


if __name__ == "__main__":
    # Windows consoles and pipes may not use UTF-8, but the documents need it.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) > 1:
        _print_document(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        _print_overview()
