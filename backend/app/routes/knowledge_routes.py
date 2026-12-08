from pathlib import Path
from flask import Blueprint, current_app, g, jsonify, request
from app.database.db import get_db, log_activity
from app.services.rag_service import (
    VectorStoreService,
    chunk_text,
    extract_text_from_file,
)
from app.utils.security import safe_upload_path, token_required

knowledge_bp = Blueprint("knowledge", __name__, url_prefix="/api/knowledge")


@knowledge_bp.post("/upload")
@token_required
def upload_document():
    user_id = g.current_user["id"]
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Empty filename."}), 400

    ext = Path(uploaded.filename).suffix.lower().lstrip(".")
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"pdf", "docx", "txt", "md"})
    if ext not in allowed:
        return jsonify(
            {"error": f"Unsupported file format '.{ext}'. Allowed: {', '.join(sorted(allowed))}"}
        ), 400

    title = str(request.form.get("title") or Path(uploaded.filename).stem).strip()[:200]
    subject = str(request.form.get("subject") or "General").strip()[:120]

    try:
        stored_name, target_path = safe_upload_path(
            current_app.config["UPLOAD_FOLDER"], uploaded.filename
        )
    except ValueError:
        return jsonify({"error": "Invalid file path."}), 400

    uploaded.save(str(target_path))
    file_size = target_path.stat().st_size

    try:
        raw_text = extract_text_from_file(str(target_path), ext)
    except Exception as exc:
        target_path.unlink(missing_ok=True)
        return jsonify({"error": f"Could not extract text from file: {exc}"}), 400

    if not raw_text.strip():
        target_path.unlink(missing_ok=True)
        return jsonify({"error": "Uploaded document contains no extractable text."}), 400

    chunks = chunk_text(
        raw_text,
        chunk_size=current_app.config.get("RAG_CHUNK_SIZE", 800),
        overlap=current_app.config.get("RAG_CHUNK_OVERLAP", 120),
    )

    db = get_db()
    cur = db.execute(
        """
        INSERT INTO uploaded_documents (
            user_id, title, subject, original_filename, stored_filename,
            file_type, file_size, chunk_count, chroma_collection, faiss_indexed
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            user_id,
            title,
            subject,
            uploaded.filename[:255],
            stored_name,
            ext,
            file_size,
            len(chunks),
            current_app.config.get("CHROMA_COLLECTION_NAME", "curricuforge_knowledge"),
        ),
    )
    document_id = cur.lastrowid
    db.commit()

    try:
        vs = VectorStoreService()
        indexed_count = vs.index_document(
            user_id=user_id,
            document_id=document_id,
            title=title,
            subject=subject,
            filename=uploaded.filename,
            chunks=chunks,
        )
        db.execute(
            "UPDATE uploaded_documents SET chunk_count = ?, faiss_indexed = 1 WHERE id = ?",
            (indexed_count, document_id),
        )
        db.commit()
    except Exception as exc:
        db.execute("DELETE FROM uploaded_documents WHERE id = ?", (document_id,))
        db.commit()
        target_path.unlink(missing_ok=True)
        return jsonify({"error": f"Vector indexing failed: {exc}"}), 500

    row = db.execute(
        "SELECT * FROM uploaded_documents WHERE id = ?", (document_id,)
    ).fetchone()
    log_activity(user_id, "rag_upload", f"Indexed reference document '{title}'")
    return jsonify({"document": dict(row)}), 201


@knowledge_bp.get("/documents")
@token_required
def list_documents():
    db = get_db()
    subject = str(request.args.get("subject", "")).strip()
    if subject:
        rows = db.execute(
            "SELECT * FROM uploaded_documents WHERE user_id = ? AND lower(subject) LIKE lower(?) ORDER BY id DESC",
            (g.current_user["id"], f"%{subject}%"),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM uploaded_documents WHERE user_id = ? ORDER BY id DESC",
            (g.current_user["id"],),
        ).fetchall()
    return jsonify({"documents": [dict(r) for r in rows]}), 200


@knowledge_bp.delete("/documents/<int:document_id>")
@token_required
def delete_document(document_id: int):
    user_id = g.current_user["id"]
    db = get_db()
    row = db.execute(
        "SELECT * FROM uploaded_documents WHERE id = ? AND user_id = ?",
        (document_id, user_id),
    ).fetchone()
    if not row:
        return jsonify({"error": "Document not found."}), 404

    vs = VectorStoreService()
    vs.delete_document_vectors(document_id)

    upload_path = Path(current_app.config["UPLOAD_FOLDER"]) / row["stored_filename"]
    upload_path.unlink(missing_ok=True)

    db.execute(
        "DELETE FROM uploaded_documents WHERE id = ? AND user_id = ?",
        (document_id, user_id),
    )
    db.commit()
    log_activity(user_id, "rag_delete", f"Removed reference document '{row['title']}'")
    return jsonify({"message": "Document removed successfully."}), 200


@knowledge_bp.post("/search")
@token_required
def search_knowledge():
    data = request.get_json(silent=True) or {}
    query = str(data.get("query", "")).strip()
    if not query:
        return jsonify({"error": "Search query is required."}), 400
    engine = str(data.get("engine", "both")).lower()
    if engine not in {"chroma", "faiss", "both"}:
        engine = "both"
    top_k = min(20, max(1, int(data.get("top_k", 5))))

    vs = VectorStoreService()
    results = vs.retrieve_context(
        user_id=g.current_user["id"],
        query=query,
        engine=engine,
        top_k=top_k,
    )
    subject = str(data.get("subject", "")).strip().lower()
    if subject:
        results = [r for r in results if subject in str(r.get("subject", "")).lower()]
    return jsonify({"results": results, "engine": engine}), 200
