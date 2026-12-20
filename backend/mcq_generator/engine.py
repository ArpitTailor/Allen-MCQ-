import hashlib
import json
import logging
import random
import re
import uuid
from typing import Any, Dict, List, Optional
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from models.schemas import ALLENS_CATEGORIES, DIFFICULTY_LEVELS, utc_now_iso
from .llm_client import LLMClient
from .local_generator import LocalGroundedGenerator
from .verifier import MCQVerifier

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """You are a senior Homeopathic Materia Medica examiner creating examination-grade MCQs strictly from H.C. Allen's "Keynotes and Characteristics with Comparisons".
RULES:
1. Use ONLY the provided PDF passages. NEVER invent symptoms, modalities, remedies, or page numbers.
2. Each question must have 4 options (A, B, C, D) and EXACTLY ONE correct answer.
3. Vary question styles across conceptual, factual, comparative, and examination-oriented.
4. Write clear, simple English explanations that:
   - State why the correct answer is right using the remedy and keynote.
   - Explain why the other options are incorrect based on the textbook context.
   - Cite the exact PDF page_number.
5. Return ONLY a JSON array of question objects with keys:
   question, options (object with keys A, B, C, D), correct_option ("A"|"B"|"C"|"D"),
   explanation, difficulty ("easy"|"medium"|"hard"),
   question_type ("conceptual"|"factual"|"comparative"|"examination-oriented"),
   remedy, category, chapter, page_number (integer), evidence_quote, source_chunk_id.
"""


class MCQGenerationEngine:
    """Orchestrates continuous batch generation, verification, deduplication, and retrieval."""

    def __init__(self, db: Database, llm_client: LLMClient) -> None:
        self.db = db
        self.llm = llm_client
        self.verifier = MCQVerifier()
        self.local_gen = LocalGroundedGenerator()

    @staticmethod
    def compute_content_hash(question: str, options: Dict[str, str]) -> str:
        norm_q = re.sub(r"\s+", " ", question.strip().lower())
        norm_opts = sorted(re.sub(r"\s+", " ", v.strip().lower()) for v in options.values())
        payload = norm_q + "||" + "||".join(norm_opts)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _build_chunk_filter(
        self,
        category: Optional[str] = None,
        chapter: Optional[str] = None,
        remedy: Optional[str] = None,
        folder: Optional[str] = None,
    ) -> Dict[str, Any]:
        query: Dict[str, Any] = {"is_excluded": {"$ne": True}}
        if category and category.lower() != "all":
            query["category"] = category
        if folder and folder.lower() != "all":
            query["$or"] = [{"folder": folder}, {"folders": folder}]
        if chapter and chapter.lower() != "all":
            query["chapter"] = chapter
        if remedy and remedy.lower() != "all":
            query["remedy"] = remedy
        return query

    def _sample_chunks(
        self,
        limit: int,
        category: Optional[str] = None,
        chapter: Optional[str] = None,
        remedy: Optional[str] = None,
        folder: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = self._build_chunk_filter(category=category, chapter=chapter, remedy=remedy, folder=folder)
        pipeline = [{"$match": query}, {"$sample": {"size": limit}}]
        sampled = list(self.db.extracted_content.aggregate(pipeline))
        if not sampled and query != {"is_excluded": {"$ne": True}}:
            # Fallback to broader pool only when no folder filter was requested
            if not folder or folder.lower() == "all":
                sampled = list(
                    self.db.extracted_content.aggregate(
                        [{"$match": {"is_excluded": {"$ne": True}}}, {"$sample": {"size": limit}}]
                    )
                )
        return sampled

    def generate_batch(
        self,
        count: int = 10,
        category: Optional[str] = None,
        chapter: Optional[str] = None,
        remedy: Optional[str] = None,
        folder: Optional[str] = None,
        difficulty: str = "mixed",
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        count = max(1, min(count, 30))
        chunks = self._sample_chunks(
            limit=max(16, count * 2),
            category=category,
            chapter=chapter,
            remedy=remedy,
            folder=folder,
        )
        if not chunks:
            return []

        peer_chunks = self._sample_chunks(limit=40)
        created_questions: List[Dict[str, Any]] = []

        # Attempt LLM generation first if an API key/provider is active
        if self.llm.active_provider() != "local":
            llm_candidates = self._generate_with_llm(
                chunks=chunks[: min(len(chunks), 8)],
                count=count,
                difficulty=difficulty,
            )
            chunk_map = {c["chunk_id"]: c for c in chunks}
            for item in llm_candidates:
                src_chunk = chunk_map.get(item.get("source_chunk_id")) or self._find_best_chunk(item, chunks)
                saved = self._verify_and_store(item, src_chunk, difficulty_override=difficulty)
                if saved:
                    created_questions.append(saved)
                if len(created_questions) >= count:
                    break

        created_questions.extend(
            self._exhaustive_generate(chunks=chunks, target_folder=folder, limit=count, difficulty=difficulty)
            if False else []
        )

        # Top up remaining batch items using the deterministic PDF-grounded generator
        variant = random.randint(0, 10)
        attempts = 0
        while len(created_questions) < count and attempts < len(chunks) * 3:
            chunk = chunks[attempts % len(chunks)]
            diff = (
                random.choice(DIFFICULTY_LEVELS)
                if difficulty == "mixed" or difficulty not in DIFFICULTY_LEVELS
                else difficulty
            )
            candidates = self.local_gen.generate_from_chunk(
                chunk=chunk,
                peer_chunks=peer_chunks,
                difficulty=diff,
                variant_index=variant + attempts,
                target_folder=folder if folder and folder.lower() != "all" else None,
            )
            for cand in candidates:
                saved = self._verify_and_store(cand, chunk, difficulty_override=difficulty)
                if saved:
                    created_questions.append(saved)
                if len(created_questions) >= count:
                    break
            attempts += 1

        return created_questions

    def generate_maximum_for_folder(self, folder: str) -> Dict[str, int]:
        """
        Exhaustively extract EVERY possible unique MCQ from all chunks belonging to `folder`:
          - direct_line    : one MCQ per valid verbatim book line
          - statement_wise : pairs of verbatim lines per remedy
          - match_column   : 4-remedy matching columns per group of 4 distinct remedies
        Returns exact counts created per format.
        """
        all_remedies = [
            r for r in self.db.extracted_content.distinct("remedy")
            if r and r not in ("General Materia Medica", "Repertorial Index")
        ]
        chunks = list(
            self.db.extracted_content.find(
                {"is_excluded": {"$ne": True}, "$or": [{"folder": folder}, {"folders": folder}]}
            ).sort("page_number", 1)
        )
        if not chunks or len(all_remedies) < 4:
            return {"direct_line": 0, "statement_wise": 0, "match_column": 0}

        counts = {"direct_line": 0, "statement_wise": 0, "match_column": 0}
        per_remedy_items: Dict[str, List[Dict[str, Any]]] = {}
        match_pool: List[Dict[str, Any]] = []
        seen_line_per_remedy = set()

        for chunk in chunks:
            rem = chunk.get("remedy", "General Materia Medica")
            if rem in ("General Materia Medica", "Repertorial Index"):
                continue

            other_rems = [r for r in all_remedies if r != rem]
            # 1. All Direct Line MCQs for this chunk
            direct_cands = self.local_gen.build_direct_line_mcqs_for_chunk(
                chunk=chunk,
                other_remedies=other_rems,
                target_folder=folder,
            )
            for cand in direct_cands:
                saved = self._verify_and_store(cand, chunk, difficulty_override="mixed")
                if saved:
                    counts["direct_line"] += 1

            # Collect clean verbatim lines per remedy for Statement-wise & Match-the-Column
            for ln in self.local_gen._get_verbatim_candidates(chunk):
                if self.local_gen._contains_remedy_name(ln, rem):
                    continue
                dedup_key = (rem.lower(), ln.lower())
                if dedup_key in seen_line_per_remedy:
                    continue
                seen_line_per_remedy.add(dedup_key)
                item = {
                    "remedy": rem,
                    "line": ln,
                    "page_number": chunk.get("page_number", 1),
                    "chapter": chunk.get("chapter", folder),
                    "section_heading": chunk.get("section_heading", folder),
                    "chunk": chunk,
                }
                per_remedy_items.setdefault(rem, []).append(item)
                match_pool.append(item)

        # 2. All Statement-wise MCQs (paired lines per remedy)
        for rem, items in per_remedy_items.items():
            other_rems = [r for r in all_remedies if r != rem]
            stmt_cands = self.local_gen.build_statement_wise_mcqs(
                remedy=rem,
                lines_with_meta=items,
                other_remedies=other_rems,
                folder=folder,
            )
            for idx, cand in enumerate(stmt_cands):
                src_chunk = items[(idx * 2) % len(items)]["chunk"]
                saved = self._verify_and_store(cand, src_chunk, difficulty_override="medium")
                if saved:
                    counts["statement_wise"] += 1

        # 3. Match the Column MCQs (groups of 4 distinct remedies)
        match_cands = self.local_gen.build_match_column_mcqs(items=match_pool, folder=folder)
        chunk_by_rem = {items[0]["remedy"]: items[0]["chunk"] for items in per_remedy_items.values() if items}
        for cand in match_cands:
            first_rem = (cand.get("remedy") or "").split(",")[0].strip()
            src_chunk = chunk_by_rem.get(first_rem) or chunks[0]
            saved = self._verify_and_store(cand, src_chunk, difficulty_override="hard")
            if saved:
                counts["match_column"] += 1

        return counts

    def _generate_with_llm(
        self,
        chunks: List[Dict[str, Any]],
        count: int,
        difficulty: str,
    ) -> List[Dict[str, Any]]:
        passages = []
        for c in chunks:
            passages.append(
                {
                    "source_chunk_id": c["chunk_id"],
                    "page_number": c["page_number"],
                    "remedy": c["remedy"],
                    "chapter": c["chapter"],
                    "category": c["category"],
                    "text": c["text"][:1000],
                }
            )
        diff_note = (
            "a balanced mix of easy, medium, and hard"
            if difficulty == "mixed"
            else f"'{difficulty}' difficulty"
        )
        prompt = (
            f"Generate {count} unique, non-overlapping examination MCQs at {diff_note} "
            f"strictly grounded in these Allen's Keynotes passages:\n\n"
            f"{json.dumps(passages, ensure_ascii=False)}"
        )
        result = self.llm.generate_mcqs_json(prompt=prompt, system_instruction=SYSTEM_INSTRUCTION)
        return result or []

    @staticmethod
    def _find_best_chunk(item: Dict[str, Any], chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        target_page = item.get("page_number")
        target_remedy = (item.get("remedy") or "").lower()
        for c in chunks:
            if target_page and c.get("page_number") == target_page:
                return c
            if target_remedy and c.get("remedy", "").lower() == target_remedy:
                return c
        return chunks[0]

    def _verify_and_store(
        self,
        candidate: Dict[str, Any],
        source_chunk: Dict[str, Any],
        difficulty_override: str = "mixed",
    ) -> Optional[Dict[str, Any]]:
        enriched = dict(candidate)
        enriched.setdefault("page_number", source_chunk.get("page_number", 1))
        enriched.setdefault("remedy", source_chunk.get("remedy", "General Materia Medica"))
        enriched.setdefault("chapter", source_chunk.get("chapter", "Materia Medica"))
        category = enriched.get("category") or source_chunk.get("category", "Materia Medica")
        if category not in ALLENS_CATEGORIES:
            category = source_chunk.get("category", "Materia Medica")
        enriched["category"] = category
        enriched["topic"] = enriched.get("topic") or enriched.get("folder") or category
        folder = enriched.get("folder") or source_chunk.get("folder") or "Physical Generals"
        folders = enriched.get("folders") or source_chunk.get("folders") or [folder]

        ok, reason = self.verifier.verify(enriched, source_chunk)
        if not ok:
            logger.debug("Discarded unverified MCQ (%s)", reason)
            return None

        diff = (enriched.get("difficulty") or "medium").lower()
        if diff not in DIFFICULTY_LEVELS:
            diff = "medium"
        if difficulty_override in DIFFICULTY_LEVELS:
            diff = difficulty_override

        content_hash = self.compute_content_hash(enriched["question"], enriched["options"])
        if self.db.questions.find_one({"content_hash": content_hash}):
            return None

        doc = {
            "question_uid": f"q_{uuid.uuid4().hex[:14]}",
            "content_hash": content_hash,
            "document_id": source_chunk.get("document_id"),
            "source_chunk_id": source_chunk.get("chunk_id"),
            "question": enriched["question"].strip(),
            "options": {k: enriched["options"][k].strip() for k in ("A", "B", "C", "D")},
            "correct_option": enriched["correct_option"].strip().upper(),
            "explanation": enriched["explanation"].strip(),
            "evidence_quote": (enriched.get("evidence_quote") or "").strip(),
            "structured_data": enriched.get("structured_data"),
            "difficulty": diff,
            "question_type": enriched.get("question_type", "factual"),
            "topic": enriched["topic"],
            "category": category,
            "folder": folder,
            "folders": folders,
            "section_heading": enriched.get("section_heading") or source_chunk.get("section_heading") or folder,
            "book_line": (enriched.get("book_line") or enriched.get("evidence_quote") or "").strip(),
            "chapter": enriched["chapter"],
            "remedy": enriched["remedy"],
            "page_number": int(enriched["page_number"]),
            "verified": True,
            "generation_source": enriched.get("generation_source", self.llm.active_provider()),
            "created_at": utc_now_iso(),
        }

        try:
            self.db.questions.insert_one(doc)
            return doc
        except DuplicateKeyError:
            return None

    def get_questions_for_user(
        self,
        user_id: str,
        count: int = 20,
        category: Optional[str] = None,
        chapter: Optional[str] = None,
        remedy: Optional[str] = None,
        folder: Optional[str] = None,
        question_type: Optional[str] = None,
        difficulty: str = "mixed",
        exclude_uids: Optional[List[str]] = None,
        auto_generate: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Fetch unseen verified questions matching filters (no infinite duplicate loops;
        returns up to the exact maximum unique MCQs available for the scope).
        """
        count = max(1, min(count, 100))
        seen_uids = set(exclude_uids or [])
        if user_id:
            history_cursor = self.db.question_history.find(
                {"user_id": user_id},
                {"question_uid": 1},
            )
            for row in history_cursor:
                seen_uids.add(row["question_uid"])

        query: Dict[str, Any] = {"verified": True}
        if category and category.lower() != "all":
            query["category"] = category
        if folder and folder.lower() != "all":
            query["$or"] = [{"folder": folder}, {"folders": folder}]
        if question_type and question_type.lower() != "all":
            query["question_type"] = question_type
        if chapter and chapter.lower() != "all":
            query["chapter"] = chapter
        if remedy and remedy.lower() != "all":
            query["remedy"] = remedy
        if difficulty and difficulty.lower() in DIFFICULTY_LEVELS:
            query["difficulty"] = difficulty.lower()
        if seen_uids:
            query["question_uid"] = {"$nin": list(seen_uids)}

        existing = list(
            self.db.questions.aggregate([{"$match": query}, {"$sample": {"size": count}}])
        )

        # Only generate when DB doesn't yet hold any questions for this scope (tests / initial cold start)
        scope_base_query = {k: v for k, v in query.items() if k != "question_uid"}
        if len(existing) < count and auto_generate and self.db.questions.count_documents(scope_base_query) < count:
            needed = count - len(existing)
            newly_generated = self.generate_batch(
                count=max(needed, 6),
                category=category,
                chapter=chapter,
                remedy=remedy,
                folder=folder,
                difficulty=difficulty,
                user_id=user_id,
            )
            existing_uids = {q["question_uid"] for q in existing}
            for q in newly_generated:
                if q["question_uid"] not in existing_uids and q["question_uid"] not in seen_uids:
                    existing.append(q)
                    existing_uids.add(q["question_uid"])
                if len(existing) >= count:
                    break

        return existing[:count]

    def count_available_for_scope(
        self,
        category: Optional[str] = None,
        chapter: Optional[str] = None,
        remedy: Optional[str] = None,
        folder: Optional[str] = None,
        question_type: Optional[str] = None,
        difficulty: str = "mixed",
    ) -> int:
        query: Dict[str, Any] = {"verified": True}
        if category and category.lower() != "all":
            query["category"] = category
        if folder and folder.lower() != "all":
            query["$or"] = [{"folder": folder}, {"folders": folder}]
        if question_type and question_type.lower() != "all":
            query["question_type"] = question_type
        if chapter and chapter.lower() != "all":
            query["chapter"] = chapter
        if remedy and remedy.lower() != "all":
            query["remedy"] = remedy
        if difficulty and difficulty.lower() in DIFFICULTY_LEVELS:
            query["difficulty"] = difficulty.lower()
        return self.db.questions.count_documents(query)

