"""
CLI utility to ingest Allen's Keynotes.pdf directly into MongoDB
and optionally pre-generate an initial verified batch of MCQs.

Usage:
    python ingest_pdf.py --pdf "../Allen's Keynotes.pdf" --pregenerate 30
"""
import argparse
import os

from config import Config
from database import init_db
from mcq_generator import MCQGenerationEngine
from mcq_generator.llm_client import LLMClient
from pdf_processor import PDFProcessingPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Allen's Keynotes PDF into MongoDB.")
    parser.add_argument(
        "--pdf",
        default=Config.DEFAULT_PDF_PATH,
        help="Path to Allen's Keynotes.pdf",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-extraction even if this PDF hash already exists.",
    )
    parser.add_argument(
        "--pregenerate",
        type=int,
        default=20,
        help="Number of initial MCQs to generate and verify after ingestion.",
    )
    args = parser.parse_args()

    pdf_path = os.path.abspath(args.pdf)
    if not os.path.exists(pdf_path):
        raise SystemExit(f"PDF not found: {pdf_path}")

    db = init_db(Config.MONGO_URI, Config.MONGO_DB_NAME)
    pipeline = PDFProcessingPipeline(db=db, ocr_enabled=Config.OCR_ENABLED)
    doc = pipeline.register_pdf(pdf_path, os.path.basename(pdf_path), uploaded_by="cli")
    print(f"Registered PDF '{doc['filename']}' ({doc['total_pages']} pages) -> {doc['document_id']}")

    result = pipeline.process_document_sync(doc["document_id"], force=args.force)
    print(
        f"Extraction complete: {result['processed_pages']}/{result['total_pages']} pages, "
        f"{result['extracted_chunks']} knowledge chunks, {result['excluded_pages']} excluded pages."
    )

    if args.pregenerate > 0:
        llm = LLMClient(
            provider=Config.LLM_PROVIDER,
            gemini_api_key=Config.GEMINI_API_KEY,
            gemini_model=Config.GEMINI_MODEL,
            groq_api_key=Config.GROQ_API_KEY,
            groq_model=Config.GROQ_MODEL,
            openai_api_key=Config.OPENAI_API_KEY,
            openai_base_url=Config.OPENAI_BASE_URL,
            openai_model=Config.OPENAI_MODEL,
        )
        engine = MCQGenerationEngine(db=db, llm_client=llm)
        created = engine.generate_batch(count=args.pregenerate, difficulty="mixed")
        print(f"Generated and verified {len(created)} initial MCQs (provider: {llm.active_provider()}).")


if __name__ == "__main__":
    main()

