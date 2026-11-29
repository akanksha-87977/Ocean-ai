"""Chunking + TF-IDF retrieval. Pure sklearn, no external service."""
from __future__ import annotations
import re
from pathlib import Path
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Chunk:
    text: str
    source: str
    chunk_id: str


def chunk_text(text: str, source: str, chunk_size: int = 600, overlap: int = 80) -> list[Chunk]:
    # Split on paragraph boundaries first, then pack to chunk_size.
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if len(buf) + len(p) + 2 <= chunk_size:
            buf = (buf + "\n\n" + p).strip()
        else:
            if buf:
                chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)
    # Apply overlap by carrying tail of previous chunk
    out = []
    for i, c in enumerate(chunks):
        t = c if i == 0 else chunks[i - 1][-overlap:] + "\n" + c
        out.append(Chunk(text=t, source=source, chunk_id=f"{source}#{i}"))
    return out


def load_documents(docs_dir: str | Path, chunk_size: int = 600, overlap: int = 80) -> tuple[list[Chunk], list[str]]:
    docs_dir = Path(docs_dir)
    chunks, sources = [], []
    for p in sorted(docs_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in {".txt", ".md", ".csv", ".pdf"}:
            if p.suffix.lower() == ".pdf":
                try:
                    import fitz
                    text = "\n".join(page.get_text() for page in fitz.open(p))
                except Exception:
                    text = p.read_bytes().decode("utf-8", errors="ignore")
            else:
                text = p.read_text(encoding="utf-8", errors="ignore")
            sources.append(p.name)
            chunks.extend(chunk_text(text, p.name, chunk_size, overlap))
    return chunks, sources


class Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=8000)
        self.matrix = self.vectorizer.fit_transform([c.text for c in chunks]) if chunks else None

    def search(self, query: str, top_k: int = 4, min_score: float = 0.05) -> list[tuple[Chunk, float]]:
        if self.matrix is None:
            return []
        q = self.vectorizer.transform([query])
        scores = cosine_similarity(q, self.matrix)[0]
        ranked = sorted(zip(self.chunks, scores), key=lambda x: -x[1])
        return [(c, float(s)) for c, s in ranked[:top_k] if s >= min_score]
