"""Find the chunks that best match a question, by meaning and by keywords.

Run from the repository root:
    python -m rag.search "What is S2F22 for?"
    python -m rag.search "What is S2F22 for?" --full    # print the complete chunks
"""

import re
import sqlite3
import sys
from typing import NamedTuple

import numpy as np

from rag.index import DATABASE, embed


class Result(NamedTuple):
    source: str
    pages: str  # like "8" or "8-9", "" for files without pages
    text: str
    vector_rank: int  # 1 = closest in meaning
    keyword_rank: int | None  # 1 = best keyword match, None = no word in common

    @property
    def location(self) -> str:
        """Where to find the text, like 'folder/file.pdf, page 8-9'."""
        return f"{self.source}, page {self.pages}" if self.pages else self.source


def simplify(text: str) -> str:
    """Lowercase, and separate letters from digits: 'S2F22' and 'S2,F22' -> 's 2 f 22'."""
    return " ".join(re.findall(r"[^\W\d_]+|\d+", text.lower()))


def rank_by_vector(question: str, vectors: np.ndarray) -> list[int]:
    """Return all row numbers, closest in meaning first."""
    scores = vectors @ embed([question])[0]
    return np.argsort(-scores).tolist()


def rank_by_keyword(question: str, texts: list[str]) -> list[int]:
    """Return the row numbers that share a word with the question, best match first."""
    # Each word becomes a quoted phrase: "what" OR "is" OR "s 2 f 22" OR "for"
    phrases = [f'"{simplify(word)}"' for word in question.split() if simplify(word)]
    if not phrases:
        return []

    database = sqlite3.connect(":memory:")
    database.execute("CREATE VIRTUAL TABLE words USING fts5(text)")
    database.executemany(
        "INSERT INTO words (rowid, text) VALUES (?, ?)",
        [(number, simplify(text)) for number, text in enumerate(texts)],
    )
    rows = database.execute(
        "SELECT rowid FROM words WHERE words MATCH ? ORDER BY rank", [" OR ".join(phrases)]
    ).fetchall()
    database.close()
    return [number for (number,) in rows]


def search(question: str, count: int = 5) -> list[Result]:
    """Return the `count` best chunks, combining both rankings."""
    database = sqlite3.connect(DATABASE)
    rows = database.execute("SELECT source, pages, text, vector FROM chunks").fetchall()
    database.close()
    texts = [text for _, _, text, _ in rows]
    vectors = np.array([np.frombuffer(vector, dtype=np.float32) for _, _, _, vector in rows])

    by_vector = {row: rank for rank, row in enumerate(rank_by_vector(question, vectors), start=1)}
    by_keyword = {row: rank for rank, row in enumerate(rank_by_keyword(question, texts), start=1)}

    def points(row: int) -> float:
        """Reciprocal rank fusion: a good rank in either list gives many points."""
        total = 1 / (60 + by_vector[row])
        if row in by_keyword:
            total += 1 / (60 + by_keyword[row])
        return total

    best = sorted(by_vector, key=points, reverse=True)[:count]
    return [Result(*rows[i][:3], by_vector[i], by_keyword.get(i)) for i in best]


def preview(text: str, question: str, line_count: int = 3) -> str:
    """Return a few lines, starting at the one that best matches the question's words."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    words = {f" {simplify(word)} " for word in question.split() if simplify(word)}

    def match(line: str) -> int:
        return sum(len(word) for word in words if word in f" {simplify(line)} ")

    start = max(range(len(lines)), key=lambda i: match(lines[i]), default=0)
    return "\n".join(f"    {line[:110]}" for line in lines[start : start + line_count])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    full = "--full" in sys.argv
    arguments = [argument for argument in sys.argv[1:] if argument != "--full"]
    if len(arguments) != 1:
        sys.exit('Usage: python -m rag.search "your question" [--full]')

    for number, result in enumerate(search(arguments[0]), start=1):
        print(f"{number}. {result.location}")
        print(f"   rank by meaning: {result.vector_rank}, by keyword: {result.keyword_rank or '-'}")
        print(result.text if full else preview(result.text, arguments[0]))
        print()
