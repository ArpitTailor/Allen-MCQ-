import logging
import os
import re
import threading
import uuid
from typing import Any, Dict, List, Optional
from pymongo.database import Database

from models.schemas import ALLENS_CATEGORIES, utc_now_iso
from .extractor import PDFExtractor
from .knowledge_parser import AllensKnowledgeParser

logger = logging.getLogger(__name__)


class PDFProcessingPipeline:
    """Asynchronous pipeline that reads all pages of Allen's Keynotes and indexes them in MongoDB."""

    def __init__(self, db: Database, ocr_enabled: bool = True) -> None:
        self.db = db
        self.extractor = PDFExtractor(ocr_enabled=ocr_enabled)
        self._active_jobs: Dict[str, threading.Thread] = {}

    def register_pdf(self, file_path: str, original_filename: str, uploaded_by: str = "system") -> Dict[str, Any]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        sha256 = self.extractor.compute_sha256(file_path)
        existing = self.db.pdf_documents.find_one({"sha256": sha256})
        if existing:
            return existing

        total_pages = self.extractor.get_page_count(file_path)
        doc_id = f"pdf_{uuid.uuid4().hex[:12]}"
        record = {
            "document_id": doc_id,
            "filename": original_filename,
            "file_path": os.path.abspath(file_path),
            "file_size_bytes": os.path.getsize(file_path),
            "sha256": sha256,
            "total_pages": total_pages,
            "processed_pages": 0,
            "extracted_chunks": 0,
            "excluded_pages": 0,
            "ocr_pages": 0,
            "status": "uploaded",  # uploaded | processing | completed | failed
            "error": None,
            "uploaded_by": uploaded_by,
            "uploaded_at": utc_now_iso(),
            "processed_at": None,
        }
        self.db.pdf_documents.insert_one(record)
        return record

    def start_processing_async(self, document_id: str, force: bool = False) -> Dict[str, Any]:
        doc = self.db.pdf_documents.find_one({"document_id": document_id})
        if not doc:
            raise ValueError(f"Document '{document_id}' not found")

        if doc.get("status") == "completed" and not force:
            return {"status": "already_completed", "document": doc}

        existing_thread = self._active_jobs.get(document_id)
        if existing_thread and existing_thread.is_alive():
            return {"status": "already_processing", "document": doc}

        self.db.pdf_documents.update_one(
            {"document_id": document_id},
            {"$set": {"status": "processing", "error": None, "processed_pages": 0}},
        )

        worker = threading.Thread(
            target=self.process_document_sync,
            args=(document_id, force),
            daemon=True,
        )
        self._active_jobs[document_id] = worker
        worker.start()
        return {"status": "started", "document_id": document_id}

    def process_document_sync(self, document_id: str, force: bool = False) -> Dict[str, Any]:
        doc = self.db.pdf_documents.find_one({"document_id": document_id})
        if not doc:
            raise ValueError(f"Document '{document_id}' not found")

        if doc.get("status") == "completed" and not force:
            return doc

        file_path = doc["file_path"]
        if not os.path.exists(file_path):
            self.db.pdf_documents.update_one(
                {"document_id": document_id},
                {"$set": {"status": "failed", "error": f"File missing at {file_path}"}},
            )
            raise FileNotFoundError(file_path)

        if force:
            self.db.extracted_content.delete_many({"document_id": document_id})
            self.db.topics.delete_many({"document_id": document_id})

        parser = AllensKnowledgeParser()
        parser.reset_state()

        batch: List[Dict[str, Any]] = []
        topic_stats: Dict[str, Dict[str, Any]] = {}
        processed_pages = 0
        excluded_pages = 0
        ocr_pages = 0
        total_chunks = 0

        try:
            self.db.pdf_documents.update_one(
                {"document_id": document_id},
                {"$set": {"status": "processing", "error": None}},
            )

            for page in self.extractor.iter_pages(file_path):
                processed_pages += 1
                if page.extraction_method == "ocr":
                    ocr_pages += 1

                parsed = parser.parse_page(
                    document_id=document_id,
                    page_number=page.page_number,
                    raw_text=page.raw_text,
                    extraction_method=page.extraction_method,
                )

                if parsed["excluded"]:
                    excluded_pages += 1
                else:
                    for chunk in parsed["chunks"]:
                        batch.append(chunk)
                        total_chunks += 1
                        self._accumulate_topic(topic_stats, document_id, chunk)

                if len(batch) >= 50:
                    self._flush_chunks(batch)
                    batch = []

                if processed_pages % 15 == 0:
                    self.db.pdf_documents.update_one(
                        {"document_id": document_id},
                        {
                            "$set": {
                                "processed_pages": processed_pages,
                                "extracted_chunks": total_chunks,
                                "excluded_pages": excluded_pages,
                                "ocr_pages": ocr_pages,
                            }
                        },
                    )

            if batch:
                self._flush_chunks(batch)

            self._save_topics(document_id, topic_stats)

            self.db.pdf_documents.update_one(
                {"document_id": document_id},
                {
                    "$set": {
                        "status": "completed",
                        "processed_pages": processed_pages,
                        "extracted_chunks": total_chunks,
                        "excluded_pages": excluded_pages,
                        "ocr_pages": ocr_pages,
                        "processed_at": utc_now_iso(),
                        "error": None,
                    }
                },
            )
            return self.db.pdf_documents.find_one({"document_id": document_id}) or doc
        except Exception as exc:
            logger.exception("Error processing PDF %s", document_id)
            self.db.pdf_documents.update_one(
                {"document_id": document_id},
                {"$set": {"status": "failed", "error": str(exc)}},
            )
            raise

    def _flush_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        for chunk in chunks:
            self.db.extracted_content.update_one(
                {"chunk_id": chunk["chunk_id"]},
                {"$set": chunk},
                upsert=True,
            )

    @staticmethod
    def _slugify(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")

    def _accumulate_topic(
        self,
        topic_stats: Dict[str, Dict[str, Any]],
        document_id: str,
        chunk: Dict[str, Any],
    ) -> None:
        category = chunk["category"]
        remedy = chunk["remedy"]
        chapter = chunk["chapter"]
        key = f"{category}::{remedy}"
        slug = self._slugify(f"{category}-{remedy}")
        if key not in topic_stats:
            topic_stats[key] = {
                "document_id": document_id,
                "slug": slug,
                "name": remedy,
                "category": category if category in ALLENS_CATEGORIES else "Materia Medica",
                "chapter": chapter,
                "remedy": remedy,
                "chunk_count": 0,
                "page_start": chunk["page_number"],
                "page_end": chunk["page_number"],
            }
        entry = topic_stats[key]
        entry["chunk_count"] += 1
        entry["page_start"] = min(entry["page_start"], chunk["page_number"])
        entry["page_end"] = max(entry["page_end"], chunk["page_number"])

    def _save_topics(self, document_id: str, topic_stats: Dict[str, Dict[str, Any]]) -> None:
        for topic in topic_stats.values():
            self.db.topics.update_one(
                {"document_id": document_id, "slug": topic["slug"]},
                {"$set": topic},
                upsert=True,
            )

