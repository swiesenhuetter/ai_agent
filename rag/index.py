"""Turn chunks into vectors and store both in data/index.db.

Run from the repository root:
    python -m rag.index
"""

import sqlite3

import numpy as np
from ollama import Client

from backends import PROVIDERS
from pdf_reader import DATA_DIRECTORY
from rag.chunking import page_ranges, read_text, split_text

# The documents in the knowledge base, relative to data/. Add more here.
SOURCES = [
    "SECS-GEM/SECS_II_Reference.md",
    "secs_spec-main/SEMI E5-0301 SEMI EQUIPMENT COMMUNICATIONS STANDARD 2 MESSAGE CONTENT.pdf",
    "secs_spec-main/SEMI E37-0298 HIGH-SPEED SECS MESSAGE SERVICES (HSMS) GENERIC.pdf",
    "INSPHERE Documentation/SecsToHost.Net 3.x - E122 TSEM.pdf",
    "INSPHERE Documentation/SecsToHost.Net 3.x Quickstart Guide.pdf",
    "INSPHERE Documentation/SecsToHost.Net 3.x Release Notes.pdf",
    "INSPHERE Documentation/SecsToHost.Net 3.x User Guide.pdf",
    "INSPHERE Documentation/SWIFT User Guide.pdf",
]

DATABASE = DATA_DIRECTORY / "index.db"
MODEL = "bge-m3"
BATCH_SIZE = 32  # how many chunks are sent to the server at once

# Same server as the chat; the Ollama client wants the address without "/v1".
client = Client(host=PROVIDERS["local"]["base_url"].removesuffix("/v1"))


def embed(texts: list[str]) -> np.ndarray:
    """Return one vector (a row of 1024 numbers) per text."""
    # truncate=False: report an error for a text that is too long, don't silently cut it
    response = client.embed(model=MODEL, input=texts, truncate=False)
    return np.array(response["embeddings"], dtype=np.float32)


def build_index() -> None:
    """Chunk and embed all SOURCES, then replace the contents of the database."""
    rows = []
    for source in SOURCES:
        chunks = split_text(read_text(source))
        pages = page_ranges(chunks)
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start : start + BATCH_SIZE]
            for page, text, vector in zip(pages[start:], batch, embed(batch)):
                rows.append((source, page, text, vector.tobytes()))
        print(f"{len(chunks):>5} chunks embedded: {source}")

    database = sqlite3.connect(DATABASE)
    with database:  # all or nothing: an error keeps the old contents
        database.execute("BEGIN")
        database.execute("DROP TABLE IF EXISTS chunks")
        database.execute("CREATE TABLE chunks (source TEXT, pages TEXT, text TEXT, vector BLOB)")
        database.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?)", rows)
    database.close()
    print(f"{len(rows):>5} chunks stored in {DATABASE}")


if __name__ == "__main__":
    build_index()
