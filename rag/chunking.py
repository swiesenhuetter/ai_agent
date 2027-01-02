"""Split any text into overlapping chunks of whole lines.

Run from the repository root:
    python -m rag.chunking                      # uses the SECS-II reference
    python -m rag.chunking "SECS-GEM/README.md" # any text file or PDF, path relative to data/
"""

import re
import sys

from pdf_reader import DATA_DIRECTORY, read_pdf

DEFAULT_SOURCE = "SECS-GEM/SECS_II_Reference.md"
OUTPUT_DIRECTORY = DATA_DIRECTORY / "chunks"


def read_text(source: str) -> str:
    """Return the text of a PDF or any other text file in data/."""
    if source.lower().endswith(".pdf"):
        return read_pdf(source)
    return (DATA_DIRECTORY / source).read_text(encoding="utf-8")


def split_text(text: str, size: int = 1500, overlap: int = 225) -> list[str]:
    """Pack lines into chunks of up to `size` characters.

    Each chunk repeats up to `overlap` characters from the end of the previous one.
    A single line longer than `size` is kept whole.
    """
    chunks, current = [], []
    for line in text.splitlines():
        if current and len("\n".join(current + [line])) > size:
            chunks.append("\n".join(current))  # chunk is full: save it
            while len("\n".join(current)) > overlap:  # keep only the last lines
                current.pop(0)
        current.append(line)
    if current:
        chunks.append("\n".join(current))  # the last chunk
    return chunks


def page_ranges(chunks: list[str]) -> list[str]:
    """Return the pages each chunk covers, like "8" or "8-9"; "" if there are no pages.

    read_pdf() writes a line "Page 9:" at the start of every page. A chunk without such
    a line continues the page of the chunk before it.
    """
    ranges = []
    current = None  # the last page number seen so far
    for chunk in chunks:
        found = [int(number) for number in re.findall(r"^Page (\d+):$", chunk, re.MULTILINE)]
        if not found:
            first = last = current
        else:
            last = found[-1]
            if chunk.startswith(f"Page {found[0]}:") or current is None:
                first = found[0]
            else:  # the chunk begins with the end of an earlier page
                first = min(current, found[0] - 1)
        current = last
        ranges.append("" if last is None else str(last) if first == last else f"{first}-{last}")
    return ranges


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # the text contains characters like '→'

    source = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SOURCE
    chunks = split_text(read_text(source))

    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    output = OUTPUT_DIRECTORY / f"{(DATA_DIRECTORY / source).name}.txt"
    with output.open("w", encoding="utf-8") as file:
        for number, chunk in enumerate(chunks, start=1):
            file.write(f"--- chunk {number} ({len(chunk)} characters) ---\n{chunk}\n\n")

    sizes = [len(chunk) for chunk in chunks]
    print(f"{source}: {len(chunks)} chunks, {min(sizes)} to {max(sizes)} characters")
    print(f"All chunks written to {output}")
