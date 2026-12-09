import re
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.database.db import get_db

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def extract_text_from_file(file_path: str, file_type: str) -> str:
    """Extract readable text from PDF, DOCX, TXT, or MD documents."""
    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        reader = PdfReader(file_path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    if ext == "docx":
        doc = DocxDocument(file_path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts).strip()
    if ext in {"txt", "md"}:
        return Path(file_path).read_text(encoding="utf-8", errors="ignore").strip()
    raise ValueError(f"Unsupported file type: {file_type}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split document text into overlapping chunks preserving word boundaries."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            space_idx = cleaned.rfind(" ", start, end)
            if space_idx > start + chunk_size // 2:
                end = space_idx
        segment = cleaned[start:end].strip()
        if segment:
            chunks.append(segment)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - overlap)
    return chunks


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_PATTERN.findall(text.lower()))


class VectorStoreService:
    """Lightweight SQLite-backed keyword retrieval for uploaded references."""

    def index_document(
        self,
        user_id: int,
        document_id: int,
        title: str,
        subject: str,
        filename: str,
        chunks: list[str],
    ) -> int:
        db = get_db()
        db.execute("DELETE FROM knowledge_chunks WHERE document_id = ?", (document_id,))
        db.executemany(
            """
            INSERT INTO knowledge_chunks (
                user_id, document_id, title, subject, filename, chunk_index, text
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    int(user_id),
                    int(document_id),
                    title,
                    subject,
                    filename,
                    index,
                    chunk,
                )
                for index, chunk in enumerate(chunks)
            ],
        )
        db.commit()
        return len(chunks)

    def delete_document_vectors(self, document_id: int) -> None:
        db = get_db()
        db.execute("DELETE FROM knowledge_chunks WHERE document_id = ?", (document_id,))
        db.commit()

    def retrieve_context(
        self, user_id: int, query: str, engine: str = "keyword", top_k: int = 5
    ) -> list[dict]:
        query_terms = _tokens(query)
        if not query_terms:
            return []

        rows = get_db().execute(
            """
            SELECT document_id, title, subject, filename, chunk_index, text
            FROM knowledge_chunks
            WHERE user_id = ?
            """,
            (int(user_id),),
        ).fetchall()

        results = []
        for row in rows:
            body_terms = _tokens(row["text"])
            metadata_terms = _tokens(f'{row["title"]} {row["subject"]}')
            matched_terms = query_terms & (body_terms | metadata_terms)
            if not matched_terms:
                continue

            weighted_matches = sum(
                2 if term in metadata_terms else 1 for term in matched_terms
            )
            max_score = len(query_terms) * 2
            results.append(
                {
                    "document_id": row["document_id"],
                    "title": row["title"],
                    "subject": row["subject"],
                    "filename": row["filename"],
                    "chunk_index": row["chunk_index"],
                    "text": row["text"],
                    "score": weighted_matches / max_score,
                    "source_engine": "sqlite_keyword",
                }
            )

        results.sort(key=lambda result: result["score"], reverse=True)
        return results[: max(1, int(top_k))]
