import uuid
from flask import Blueprint, current_app, jsonify, request

from database import get_db
from mcq_generator import MCQGenerationEngine
from mcq_generator.llm_client import LLMClient
from models.schemas import serialize_doc, utc_now_iso
from services import ProgressService
from .helpers import resolve_user_id

mcq_bp = Blueprint("mcq", __name__, url_prefix="/api/mcq")


def _build_engine() -> MCQGenerationEngine:
    cfg = current_app.config
    llm = LLMClient(
        provider=cfg.get("LLM_PROVIDER", "auto"),
        gemini_api_key=cfg.get("GEMINI_API_KEY", ""),
        gemini_model=cfg.get("GEMINI_MODEL", "gemini-2.5-flash"),
        groq_api_key=cfg.get("GROQ_API_KEY", ""),
        groq_model=cfg.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        openai_api_key=cfg.get("OPENAI_API_KEY", ""),
        openai_base_url=cfg.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        openai_model=cfg.get("OPENAI_MODEL", "gpt-4o-mini"),
    )
    return MCQGenerationEngine(db=get_db(), llm_client=llm)


def _public_question(q: dict) -> dict:
    return {
        "question_uid": q["question_uid"],
        "question": q["question"],
        "options": q["options"],
        "difficulty": q.get("difficulty", "medium"),
        "question_type": q.get("question_type", "direct_line"),
        "structured_data": q.get("structured_data"),
        "topic": q.get("topic", q.get("folder") or q.get("category", "Generalities")),
        "category": q.get("category", "Generalities"),
        "folder": q.get("folder", q.get("category", "Generalities")),
        "folders": q.get("folders", [q.get("folder", "Generalities")]),
        "section_heading": q.get("section_heading", q.get("folder", "Generalities")),
        "book_line": q.get("book_line", q.get("evidence_quote", "")),
        "chapter": q.get("chapter", "Materia Medica"),
        "remedy": q.get("remedy", "General Materia Medica"),
        "page_number": q.get("page_number", 1),
    }


@mcq_bp.post("/generate")
def generate_mcqs():
    db = get_db()
    if db.extracted_content.count_documents({"is_excluded": {"$ne": True}}) == 0:
        return jsonify({
            "error": "No extracted PDF content found. Please upload and process Allen's Keynotes.pdf first."
        }), 400

    data = request.get_json(silent=True) or {}
    count = int(data.get("count", current_app.config.get("BATCH_GENERATION_SIZE", 10)))
    category = data.get("category")
    folder = data.get("folder")
    chapter = data.get("chapter")
    remedy = data.get("remedy")
    difficulty = (data.get("difficulty") or "mixed").lower()

    engine = _build_engine()
    user_id = resolve_user_id()
    generated = engine.generate_batch(
        count=count,
        category=category,
        chapter=chapter,
        remedy=remedy,
        folder=folder,
        difficulty=difficulty,
        user_id=user_id,
    )

    return jsonify({
        "generated_count": len(generated),
        "provider": engine.llm.active_provider(),
        "questions": [_public_question(q) for q in generated],
    }), 201


@mcq_bp.get("/questions")
def get_questions():
    db = get_db()
    user_id = resolve_user_id()

    if db.extracted_content.count_documents({"is_excluded": {"$ne": True}}) == 0:
        return jsonify({
            "error": "Allen's Keynotes PDF has not been processed yet.",
            "needs_pdf": True,
            "questions": [],
        }), 200

    mode = request.args.get("mode", "folder")
    category = request.args.get("category")
    folder = request.args.get("folder")
    question_type = request.args.get("question_type", "all")
    chapter = request.args.get("chapter")
    remedy = request.args.get("remedy")
    difficulty = (request.args.get("difficulty") or "mixed").lower()
    batch_size = max(1, min(int(request.args.get("batch_size", 25)), 100))
    attempt_id = (request.args.get("attempt_id") or "").strip()

    exclude_raw = request.args.get("exclude_uids", "")
    exclude_uids = [u.strip() for u in exclude_raw.split(",") if u.strip()]

    retry_raw = request.args.get("retry_uids", "")
    retry_uids = [u.strip() for u in retry_raw.split(",") if u.strip()]

    if retry_uids:
        questions = list(db.questions.find({"question_uid": {"$in": retry_uids}, "verified": True}))
        total_available = len(questions)
    else:
        engine = _build_engine()
        questions = engine.get_questions_for_user(
            user_id=user_id,
            count=batch_size,
            category=category,
            chapter=chapter,
            remedy=remedy,
            folder=folder,
            question_type=question_type,
            difficulty=difficulty,
            exclude_uids=exclude_uids,
            auto_generate=True,
        )
        total_available = engine.count_available_for_scope(
            category=category,
            chapter=chapter,
            remedy=remedy,
            folder=folder,
            question_type=question_type,
            difficulty=difficulty,
        )

    # Create or update in-progress test_attempts session
    q_uids = [q["question_uid"] for q in questions]
    now = utc_now_iso()
    settings = {
        "mode": mode,
        "category": category or "all",
        "folder": folder or "all",
        "question_type": question_type or "all",
        "chapter": chapter or "all",
        "remedy": remedy or "all",
        "difficulty": difficulty,
        "unlimited": False,
    }

    ProgressService(db).save_last_settings(user_id, settings)

    existing_attempt = (
        db.test_attempts.find_one({"attempt_id": attempt_id, "user_id": user_id})
        if attempt_id
        else None
    )

    if existing_attempt and existing_attempt.get("status") == "in_progress":
        db.test_attempts.update_one(
            {"attempt_id": attempt_id},
            {
                "$addToSet": {"question_uids": {"$each": q_uids}},
                "$set": {"updated_at": now},
            },
        )
    else:
        attempt_id = f"att_{uuid.uuid4().hex[:12]}"
        db.test_attempts.insert_one(
            {
                "attempt_id": attempt_id,
                "user_id": user_id,
                "settings": settings,
                "question_uids": q_uids,
                "answers": {},
                "status": "in_progress",
                "started_at": now,
                "updated_at": now,
                "submitted_at": None,
            }
        )

    return jsonify({
        "attempt_id": attempt_id,
        "batch_count": len(questions),
        "total_available": total_available,
        "total_pool_size": db.questions.count_documents({"verified": True}),
        "questions": [_public_question(q) for q in questions],
    }), 200


@mcq_bp.post("/answer")
def submit_single_answer():
    db = get_db()
    user_id = resolve_user_id()
    data = request.get_json(silent=True) or {}

    question_uid = (data.get("question_uid") or "").strip()
    selected_option = (data.get("selected_option") or "").strip().upper()
    attempt_id = (data.get("attempt_id") or "").strip()

    if not question_uid or selected_option not in ("A", "B", "C", "D"):
        return jsonify({"error": "question_uid and valid selected_option (A-D) are required."}), 400

    question = db.questions.find_one({"question_uid": question_uid})
    if not question:
        return jsonify({"error": "Question not found."}), 404

    if not attempt_id:
        attempt_id = f"att_{uuid.uuid4().hex[:12]}"

    attempt = db.test_attempts.find_one({"attempt_id": attempt_id})
    if attempt and attempt.get("status") == "submitted":
        return jsonify({"error": "This test has already been submitted."}), 400

    # Enforce question locking once answered within this attempt
    if attempt and question_uid in (attempt.get("answers") or {}):
        prev = attempt["answers"][question_uid]
        return jsonify({
            "locked": True,
            "already_answered": True,
            "question_uid": question_uid,
            "selected_option": prev["selected_option"],
            "correct_option": question["correct_option"],
            "is_correct": prev["is_correct"],
            "explanation": question["explanation"],
            "evidence_quote": question.get("evidence_quote", ""),
            "remedy": question.get("remedy"),
            "page_number": question.get("page_number"),
            "message": "Correct Answer!" if prev["is_correct"] else "Incorrect Answer!",
        }), 200

    is_correct = selected_option == question["correct_option"]
    answer_record = {
        "selected_option": selected_option,
        "correct_option": question["correct_option"],
        "is_correct": is_correct,
        "answered_at": utc_now_iso(),
    }

    if attempt:
        db.test_attempts.update_one(
            {"attempt_id": attempt_id},
            {
                "$set": {
                    f"answers.{question_uid}": answer_record,
                    "updated_at": utc_now_iso(),
                },
                "$addToSet": {"question_uids": question_uid},
            },
        )
    else:
        db.test_attempts.insert_one(
            {
                "attempt_id": attempt_id,
                "user_id": user_id,
                "settings": {"mode": "practice"},
                "question_uids": [question_uid],
                "answers": {question_uid: answer_record},
                "status": "in_progress",
                "started_at": utc_now_iso(),
                "updated_at": utc_now_iso(),
                "submitted_at": None,
            }
        )

    ProgressService(db).record_answer(
        user_id=user_id,
        attempt_id=attempt_id,
        question_doc=question,
        selected_option=selected_option,
        is_correct=is_correct,
    )

    updated_attempt = db.test_attempts.find_one({"attempt_id": attempt_id}) or {}
    ans_map = updated_attempt.get("answers") or {}
    correct_count = sum(1 for a in ans_map.values() if a.get("is_correct"))
    attempted_count = len(ans_map)

    return jsonify({
        "attempt_id": attempt_id,
        "locked": True,
        "question_uid": question_uid,
        "selected_option": selected_option,
        "correct_option": question["correct_option"],
        "is_correct": is_correct,
        "message": "Correct Answer!" if is_correct else "Incorrect Answer!",
        "explanation": question["explanation"],
        "evidence_quote": question.get("evidence_quote", ""),
        "remedy": question.get("remedy"),
        "category": question.get("category"),
        "page_number": question.get("page_number"),
        "attempt_stats": {
            "attempted": attempted_count,
            "correct": correct_count,
            "wrong": attempted_count - correct_count,
        },
    }), 200


@mcq_bp.post("/submit")
def submit_test():
    db = get_db()
    user_id = resolve_user_id()
    data = request.get_json(silent=True) or {}
    attempt_id = (data.get("attempt_id") or "").strip()
    client_question_uids = data.get("question_uids") or []

    if not attempt_id:
        return jsonify({"error": "attempt_id is required to submit a test."}), 400

    attempt = db.test_attempts.find_one({"attempt_id": attempt_id})
    if not attempt:
        return jsonify({"error": "Test attempt not found."}), 404

    all_q_uids = list(dict.fromkeys((attempt.get("question_uids") or []) + client_question_uids))
    answers = attempt.get("answers") or {}
    questions = list(db.questions.find({"question_uid": {"$in": all_q_uids}}))
    q_map = {q["question_uid"]: q for q in questions}

    total_questions = len(all_q_uids)
    attempted_count = len(answers)
    correct_count = sum(1 for a in answers.values() if a.get("is_correct"))
    wrong_count = attempted_count - correct_count
    unanswered_count = max(0, total_questions - attempted_count)
    accuracy_pct = round((correct_count / attempted_count) * 100, 1) if attempted_count else 0.0
    performance_pct = round((correct_count / total_questions) * 100, 1) if total_questions else 0.0

    review_items = []
    incorrect_uids = []
    for uid in all_q_uids:
        q = q_map.get(uid)
        if not q:
            continue
        ans = answers.get(uid)
        is_corr = ans.get("is_correct") if ans else None
        if ans and not is_corr:
            incorrect_uids.append(uid)
        review_items.append({
            "question_uid": uid,
            "question": q["question"],
            "options": q["options"],
            "selected_option": ans.get("selected_option") if ans else None,
            "correct_option": q["correct_option"],
            "is_correct": is_corr,
            "status": "correct" if is_corr is True else ("wrong" if is_corr is False else "unanswered"),
            "explanation": q["explanation"],
            "evidence_quote": q.get("evidence_quote", ""),
            "remedy": q.get("remedy"),
            "category": q.get("category"),
            "chapter": q.get("chapter"),
            "difficulty": q.get("difficulty"),
            "page_number": q.get("page_number"),
        })

    summary = {
        "total_questions": total_questions,
        "attempted_count": attempted_count,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "unanswered_count": unanswered_count,
        "total_score": correct_count,
        "accuracy_percentage": accuracy_pct,
        "performance_percentage": performance_pct,
        "incorrect_question_uids": incorrect_uids,
    }

    submitted_at = utc_now_iso()
    db.test_attempts.update_one(
        {"attempt_id": attempt_id},
        {
            "$set": {
                "status": "submitted",
                "question_uids": all_q_uids,
                "summary": summary,
                "submitted_at": submitted_at,
                "updated_at": submitted_at,
            }
        },
    )

    return jsonify({
        "attempt_id": attempt_id,
        "user_id": user_id,
        "submitted_at": submitted_at,
        "summary": summary,
        "review_items": review_items,
    }), 200


@mcq_bp.get("/results")
def get_results():
    db = get_db()
    user_id = resolve_user_id()
    attempt_id = (request.args.get("attempt_id") or "").strip()

    if attempt_id:
        attempt = db.test_attempts.find_one({"attempt_id": attempt_id})
        if not attempt:
            return jsonify({"error": "Result not found."}), 404
        all_q_uids = attempt.get("question_uids") or []
        answers = attempt.get("answers") or {}
        q_map = {
            q["question_uid"]: q
            for q in db.questions.find({"question_uid": {"$in": all_q_uids}})
        }
        review_items = []
        for uid in all_q_uids:
            q = q_map.get(uid)
            if not q:
                continue
            ans = answers.get(uid)
            is_corr = ans.get("is_correct") if ans else None
            review_items.append({
                "question_uid": uid,
                "question": q["question"],
                "options": q["options"],
                "selected_option": ans.get("selected_option") if ans else None,
                "correct_option": q["correct_option"],
                "is_correct": is_corr,
                "status": "correct" if is_corr is True else ("wrong" if is_corr is False else "unanswered"),
                "explanation": q["explanation"],
                "remedy": q.get("remedy"),
                "category": q.get("category"),
                "page_number": q.get("page_number"),
            })
        return jsonify({
            "attempt": serialize_doc(attempt),
            "summary": attempt.get("summary"),
            "review_items": review_items,
        }), 200

    attempts = list(
        db.test_attempts.find({"user_id": user_id, "status": "submitted"})
        .sort("submitted_at", -1)
        .limit(20)
    )
    return jsonify({"results": serialize_doc(attempts)}), 200


@mcq_bp.get("/explanation")
def get_explanation():
    db = get_db()
    question_uid = (request.args.get("question_uid") or "").strip()
    if not question_uid:
        return jsonify({"error": "question_uid query parameter is required."}), 400

    q = db.questions.find_one({"question_uid": question_uid})
    if not q:
        return jsonify({"error": "Question not found."}), 404

    return jsonify({
        "question_uid": q["question_uid"],
        "correct_option": q["correct_option"],
        "correct_text": q["options"].get(q["correct_option"], ""),
        "explanation": q["explanation"],
        "evidence_quote": q.get("evidence_quote", ""),
        "remedy": q.get("remedy"),
        "category": q.get("category"),
        "chapter": q.get("chapter"),
        "page_number": q.get("page_number"),
    }), 200

