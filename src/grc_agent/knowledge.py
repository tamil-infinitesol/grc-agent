"""Local knowledge base with keyword (BM25) retrieval.

Drop .md, .txt, .csv or .pdf files into the knowledge/ folder and the agent cites them.
Retrieval runs locally, so only the few most relevant excerpts are sent to Gemini with each
request, never whole documents.
"""

from __future__ import annotations

import csv
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED = {".md", ".txt", ".csv", ".pdf"}
TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")
STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it its of on or that the this to was "
    "were will with shall must may any all each other such which not no".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


@dataclass
class Chunk:
    source: str
    locator: str
    text: str
    tokens: list[str] = field(default_factory=list, repr=False)

    @property
    def citation(self) -> str:
        return f"{self.source} — {self.locator}"


def _split_text(text: str, size: int = 1500, overlap: int = 200) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= size:
        return [text] if text else []
    parts, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):  # prefer to break on a paragraph or sentence boundary
            cut = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if cut > start + size // 2:
                end = cut + 1
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [p for p in parts if p]


def _load_csv(path: Path) -> list[Chunk]:
    chunks = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=1):
            values = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            ident = next(iter(values.values()), "") or f"row {i}"
            body = "; ".join(f"{k}: {v}" for k, v in values.items() if v)
            chunks.append(Chunk(path.name, f"row {ident}", body))
    return chunks


def _load_pdf(path: Path) -> list[Chunk]:
    from pypdf import PdfReader

    chunks = []
    for page_no, page in enumerate(PdfReader(str(path)).pages, start=1):
        for j, part in enumerate(_split_text(page.extract_text() or "")):
            chunks.append(Chunk(path.name, f"p.{page_no}" + (f" part {j + 1}" if j else ""), part))
    return chunks


def load_documents(folder: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    if not folder.exists():
        return chunks
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() not in SUPPORTED or path.name.startswith(("README", "NOTICE")):
            continue
        if path.suffix.lower() == ".csv":
            chunks.extend(_load_csv(path))
        elif path.suffix.lower() == ".pdf":
            chunks.extend(_load_pdf(path))
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")
            for j, part in enumerate(_split_text(text), start=1):
                chunks.append(Chunk(path.name, f"section {j}", part))
    for c in chunks:
        c.tokens = tokenize(c.text)
    return chunks


class KnowledgeBase:
    """BM25 index over document chunks."""

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self._tf = [Counter(c.tokens) for c in chunks]
        self._len = [len(c.tokens) for c in chunks]
        self._avg = (sum(self._len) / len(self._len)) if chunks else 0.0
        df: Counter[str] = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        n = len(chunks)
        self._idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    @classmethod
    def from_folder(cls, folder: Path) -> KnowledgeBase:
        return cls(load_documents(folder))

    @property
    def sources(self) -> dict[str, int]:
        return dict(Counter(c.source for c in self.chunks))

    def search(self, query: str, k: int = 6) -> list[tuple[Chunk, float]]:
        q = tokenize(query)
        if not q or not self.chunks:
            return []
        scored = []
        for i, tf in enumerate(self._tf):
            score = 0.0
            for term in q:
                f = tf.get(term)
                if not f:
                    continue
                norm = f + self.k1 * (1 - self.b + self.b * self._len[i] / (self._avg or 1))
                score += self._idf.get(term, 0.0) * f * (self.k1 + 1) / norm
            if score > 0:
                scored.append((i, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [(self.chunks[i], s) for i, s in scored[:k]]

    def context_block(self, query: str, k: int = 6, max_chars: int = 9000) -> str:
        """Format the top excerpts as a citeable context block for the prompt."""
        hits = self.search(query, k)
        if not hits:
            return ""
        out, used = [], 0
        for n, (chunk, _) in enumerate(hits, start=1):
            piece = f"[K{n}] ({chunk.citation})\n{chunk.text}\n"
            if used + len(piece) > max_chars:
                break
            out.append(piece)
            used += len(piece)
        return "\n".join(out)
