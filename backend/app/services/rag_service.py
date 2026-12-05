import json
from pathlib import Path
import chromadb
import faiss
import numpy as np
from docx import Document as DocxDocument
from flask import current_app
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

_EMBEDDER_CACHE: dict[str, SentenceTransformer] = {}


def get_embedding_model(model_name: str | None = None) -> SentenceTransformer:
    name = model_name or current_app.config.get(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    if name not in _EMBEDDER_CACHE:
        _EMBEDDER_CACHE[name] = SentenceTransformer(name)
    return _EMBEDDER_CACHE[name]


def embed_texts(texts: list[str], model_name: str | None = None) -> np.ndarray:
    """Encode strings into L2-normalized float32 vectors."""
    if not texts:
        return np.zeros((0, 384), dtype="float32")
    model = get_embedding_model(model_name)
    vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
    return np.asarray(vectors, dtype="float32")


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
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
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


class VectorStoreService:
    """Dual-backend vector service backed by ChromaDB and FAISS."""

    def _get_chroma_collection(self):
        chroma_dir = Path(current_app.config["VECTOR_STORE_DIR"]) / "chroma"
        chroma_dir.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(chroma_dir))
        name = current_app.config.get("CHROMA_COLLECTION_NAME", "curricuforge_knowledge")
        return client.get_or_create_collection(
            name=name, metadata={"hnsw:space": "cosine"}
        )

    def _faiss_paths(self) -> tuple[Path, Path]:
        faiss_dir = Path(current_app.config["FAISS_INDEX_DIR"])
        faiss_dir.mkdir(parents=True, exist_ok=True)
        return faiss_dir / "index.faiss", faiss_dir / "metadata.json"

    def _load_faiss(self) -> tuple[faiss.Index | None, list[dict]]:
        index_path, meta_path = self._faiss_paths()
        if not index_path.exists() or not meta_path.exists():
            return None, []
        index = faiss.read_index(str(index_path))
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        return index, metadata

    def _save_faiss(self, index: faiss.Index | None, metadata: list[dict]) -> None:
        index_path, meta_path = self._faiss_paths()
        if index is None or not metadata:
            if index_path.exists():
                index_path.unlink()
            if meta_path.exists():
                meta_path.unlink()
            return
        faiss.write_index(index, str(index_path))
        meta_path.write_text(json.dumps(metadata), encoding="utf-8")

    def index_document(
        self,
        user_id: int,
        document_id: int,
        title: str,
        subject: str,
        filename: str,
        chunks: list[str],
    ) -> int:
        if not chunks:
            return 0
        vectors = embed_texts(chunks)

        # 1. Index in ChromaDB
        collection = self._get_chroma_collection()
        ids = [f"doc_{document_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "user_id": int(user_id),
                "document_id": int(document_id),
                "title": title,
                "subject": subject,
                "filename": filename,
                "chunk_index": i,
            }
            for i in range(len(chunks))
        ]
        collection.upsert(
            ids=ids,
            embeddings=vectors.tolist(),
            documents=chunks,
            metadatas=metadatas,
        )

        # 2. Index in FAISS (IndexFlatIP over normalized vectors == cosine similarity)
        index, existing_meta = self._load_faiss()
        dim = vectors.shape[1]
        if index is None:
            index = faiss.IndexFlatIP(dim)
        index.add(vectors)
        for i, chunk in enumerate(chunks):
            existing_meta.append(
                {
                    "user_id": int(user_id),
                    "document_id": int(document_id),
                    "title": title,
                    "subject": subject,
                    "filename": filename,
                    "chunk_index": i,
                    "text": chunk,
                }
            )
        self._save_faiss(index, existing_meta)
        return len(chunks)

    def delete_document_vectors(self, document_id: int) -> None:
        # 1. Remove from ChromaDB
        collection = self._get_chroma_collection()
        try:
            collection.delete(where={"document_id": int(document_id)})
        except Exception:
            pass

        # 2. Rebuild FAISS index without deleted document chunks
        _, existing_meta = self._load_faiss()
        remaining = [m for m in existing_meta if m.get("document_id") != int(document_id)]
        if not remaining:
            self._save_faiss(None, [])
            return
        texts = [m["text"] for m in remaining]
        vectors = embed_texts(texts)
        new_index = faiss.IndexFlatIP(vectors.shape[1])
        new_index.add(vectors)
        self._save_faiss(new_index, remaining)

    def search_chroma(self, user_id: int, query: str, top_k: int = 5) -> list[dict]:
        collection = self._get_chroma_collection()
        if collection.count() == 0:
            return []
        q_vec = embed_texts([query])[0].tolist()
        res = collection.query(
            query_embeddings=[q_vec],
            n_results=top_k,
            where={"user_id": int(user_id)},
            include=["documents", "metadatas", "distances"],
        )
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        results = []
        for text, meta, dist in zip(docs, metas, dists):
            results.append(
                {
                    "document_id": meta.get("document_id"),
                    "title": meta.get("title", ""),
                    "subject": meta.get("subject", ""),
                    "filename": meta.get("filename", ""),
                    "chunk_index": meta.get("chunk_index", 0),
                    "text": text,
                    "score": max(0.0, 1.0 - float(dist)),
                    "source_engine": "chromadb",
                }
            )
        return results

    def search_faiss(self, user_id: int, query: str, top_k: int = 5) -> list[dict]:
        index, metadata = self._load_faiss()
        if index is None or not metadata or index.ntotal == 0:
            return []
        q_vec = embed_texts([query])
        search_k = min(index.ntotal, max(top_k * 4, 20))
        scores, indices = index.search(q_vec, search_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(metadata):
                continue
            item = metadata[idx]
            if item.get("user_id") != int(user_id):
                continue
            results.append(
                {
                    "document_id": item.get("document_id"),
                    "title": item.get("title", ""),
                    "subject": item.get("subject", ""),
                    "filename": item.get("filename", ""),
                    "chunk_index": item.get("chunk_index", 0),
                    "text": item.get("text", ""),
                    "score": float(score),
                    "source_engine": "faiss",
                }
            )
            if len(results) >= top_k:
                break
        return results

    def retrieve_context(
        self, user_id: int, query: str, engine: str = "both", top_k: int = 5
    ) -> list[dict]:
        """Retrieve relevant knowledge chunks from ChromaDB, FAISS, or both."""
        results: list[dict] = []
        if engine in {"chroma", "both"}:
            results.extend(self.search_chroma(user_id, query, top_k=top_k))
        if engine in {"faiss", "both"}:
            results.extend(self.search_faiss(user_id, query, top_k=top_k))

        # Deduplicate by (document_id, chunk_index) keeping highest score
        deduped: dict[tuple, dict] = {}
        for r in results:
            key = (r.get("document_id"), r.get("chunk_index"))
            if key not in deduped or r["score"] > deduped[key]["score"]:
                deduped[key] = r
            elif r["source_engine"] != deduped[key]["source_engine"]:
                deduped[key]["source_engine"] = "chromadb+faiss"

        ranked = sorted(deduped.values(), key=lambda x: x["score"], reverse=True)
        return ranked[:top_k]
