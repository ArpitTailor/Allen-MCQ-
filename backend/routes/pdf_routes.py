import os
from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from database import get_db
from models.schemas import serialize_doc
from pdf_processor import PDFProcessingPipeline
from .helpers import resolve_user_id

pdf_bp = Blueprint("pdf", __name__, url_prefix="/api/pdf")


@pdf_bp.post("/upload")
def upload_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No PDF file provided in 'file' form field."}), 400

    file = request.files["file"]
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only .pdf files are supported."}), 400

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = secure_filename(file.filename) or "Allens_Keynotes.pdf"
    save_path = os.path.join(upload_dir, safe_name)
    file.save(save_path)

    pipeline = PDFProcessingPipeline(
        db=get_db(),
        ocr_enabled=current_app.config.get("OCR_ENABLED", True),
    )
    user_id = resolve_user_id()
    doc = pipeline.register_pdf(save_path, file.filename, uploaded_by=user_id)

    auto_process = request.form.get("auto_process", "true").lower() in ("1", "true", "yes")
    if auto_process and doc.get("status") != "completed":
        pipeline.start_processing_async(doc["document_id"])
        doc = get_db().pdf_documents.find_one({"document_id": doc["document_id"]})

    return jsonify({"document": serialize_doc(doc)}), 201


@pdf_bp.post("/process")
def process_pdf():
    data = request.get_json(silent=True) or {}
    document_id = data.get("document_id")
    force = bool(data.get("force", False))
    sync_mode = bool(data.get("sync", False))
    db = get_db()

    pipeline = PDFProcessingPipeline(
        db=db,
        ocr_enabled=current_app.config.get("OCR_ENABLED", True),
    )

    if not document_id:
        # Look for an existing uploaded document or default Allen's Keynotes.pdf path
        existing = db.pdf_documents.find_one(sort=[("uploaded_at", -1)])
        if existing:
            document_id = existing["document_id"]
        else:
            default_path = current_app.config.get("DEFAULT_PDF_PATH", "")
            candidate_paths = [
                default_path,
                os.path.abspath(os.path.join(os.path.dirname(current_app.root_path), "Allen's Keynotes.pdf")),
                os.path.abspath(os.path.join(current_app.root_path, "Allen's Keynotes.pdf")),
            ]
            found_path = next((p for p in candidate_paths if p and os.path.exists(p)), None)
            if not found_path:
                return jsonify({
                    "error": "No PDF document found. Upload Allen's Keynotes.pdf using /api/pdf/upload first."
                }), 404
            doc = pipeline.register_pdf(found_path, os.path.basename(found_path), uploaded_by=resolve_user_id())
            document_id = doc["document_id"]

    if sync_mode:
        doc = pipeline.process_document_sync(document_id, force=force)
        return jsonify({"status": "completed", "document": serialize_doc(doc)}), 200

    res = pipeline.start_processing_async(document_id, force=force)
    doc = db.pdf_documents.find_one({"document_id": document_id})
    return jsonify({"job": res, "document": serialize_doc(doc)}), 202


@pdf_bp.get("/status")
@pdf_bp.get("/status/<document_id>")
def pdf_status(document_id=None):
    db = get_db()
    if document_id:
        doc = db.pdf_documents.find_one({"document_id": document_id})
        if not doc:
            return jsonify({"error": "Document not found"}), 404
        return jsonify({"document": serialize_doc(doc)}), 200

    docs = list(db.pdf_documents.find().sort("uploaded_at", -1).limit(10))
    total_chunks = db.extracted_content.count_documents({"is_excluded": {"$ne": True}})
    total_questions = db.questions.count_documents({"verified": True})
    return jsonify({
        "documents": serialize_doc(docs),
        "latest_document": serialize_doc(docs[0]) if docs else None,
        "total_extracted_chunks": total_chunks,
        "total_verified_questions": total_questions,
    }), 200

