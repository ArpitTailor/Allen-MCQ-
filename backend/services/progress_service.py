from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pymongo.database import Database

from models.schemas import serialize_doc, utc_now_iso


class ProgressService:
    """Computes and persists student learning progress, daily statistics, and history."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def record_answer(
        self,
        user_id: str,
        attempt_id: str,
        question_doc: Dict[str, Any],
        selected_option: str,
        is_correct: bool,
    ) -> None:
        now = utc_now_iso()
        today_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Update question_history (idempotent per attempt_id + question_uid)
        self.db.question_history.update_one(
            {
                "user_id": user_id,
                "attempt_id": attempt_id,
                "question_uid": question_doc["question_uid"],
            },
            {
                "$set": {
                    "user_id": user_id,
                    "attempt_id": attempt_id,
                    "question_uid": question_doc["question_uid"],
                    "selected_option": selected_option,
                    "correct_option": question_doc["correct_option"],
                    "is_correct": is_correct,
                    "category": question_doc.get("category", "Materia Medica"),
                    "chapter": question_doc.get("chapter", "Materia Medica"),
                    "remedy": question_doc.get("remedy", "General Materia Medica"),
                    "difficulty": question_doc.get("difficulty", "medium"),
                    "page_number": question_doc.get("page_number", 1),
                    "answered_at": now,
                }
            },
            upsert=True,
        )

        # Ensure user_progress document exists
        progress = self.db.user_progress.find_one({"user_id": user_id})
        if not progress:
            progress = {
                "user_id": user_id,
                "total_attempted": 0,
                "total_correct": 0,
                "total_wrong": 0,
                "overall_accuracy": 0.0,
                "daily_stats": {},
                "category_stats": {},
                "last_practice_settings": {},
                "updated_at": now,
            }

        total_attempted = int(progress.get("total_attempted", 0)) + 1
        total_correct = int(progress.get("total_correct", 0)) + (1 if is_correct else 0)
        total_wrong = int(progress.get("total_wrong", 0)) + (0 if is_correct else 1)
        accuracy = round((total_correct / total_attempted) * 100, 1) if total_attempted else 0.0

        daily_stats = dict(progress.get("daily_stats") or {})
        day_entry = daily_stats.get(today_key, {"attempted": 0, "correct": 0, "wrong": 0})
        day_entry["attempted"] = int(day_entry.get("attempted", 0)) + 1
        day_entry["correct"] = int(day_entry.get("correct", 0)) + (1 if is_correct else 0)
        day_entry["wrong"] = int(day_entry.get("wrong", 0)) + (0 if is_correct else 1)
        daily_stats[today_key] = day_entry

        cat = question_doc.get("category", "Materia Medica")
        category_stats = dict(progress.get("category_stats") or {})
        cat_entry = category_stats.get(cat, {"attempted": 0, "correct": 0})
        cat_entry["attempted"] = int(cat_entry.get("attempted", 0)) + 1
        cat_entry["correct"] = int(cat_entry.get("correct", 0)) + (1 if is_correct else 0)
        category_stats[cat] = cat_entry

        self.db.user_progress.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "total_attempted": total_attempted,
                    "total_correct": total_correct,
                    "total_wrong": total_wrong,
                    "overall_accuracy": accuracy,
                    "daily_stats": daily_stats,
                    "category_stats": category_stats,
                    "updated_at": now,
                }
            },
            upsert=True,
        )

    def save_last_settings(self, user_id: str, settings: Dict[str, Any]) -> None:
        self.db.user_progress.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "last_practice_settings": settings,
                    "updated_at": utc_now_iso(),
                }
            },
            upsert=True,
        )

    def get_progress(self, user_id: str) -> Dict[str, Any]:
        doc = self.db.user_progress.find_one({"user_id": user_id})
        if not doc:
            return {
                "user_id": user_id,
                "total_attempted": 0,
                "total_correct": 0,
                "total_wrong": 0,
                "overall_accuracy": 0.0,
                "daily_series": [],
                "category_breakdown": [],
                "last_practice_settings": None,
                "active_attempt": None,
            }

        daily_stats = doc.get("daily_stats") or {}
        daily_series = [
            {
                "date": day,
                "attempted": vals.get("attempted", 0),
                "correct": vals.get("correct", 0),
                "wrong": vals.get("wrong", 0),
                "accuracy": round(
                    (vals.get("correct", 0) / vals["attempted"]) * 100, 1
                )
                if vals.get("attempted", 0)
                else 0.0,
            }
            for day, vals in sorted(daily_stats.items())[-14:]
        ]

        cat_stats = doc.get("category_stats") or {}
        category_breakdown = [
            {
                "category": cat,
                "attempted": vals.get("attempted", 0),
                "correct": vals.get("correct", 0),
                "accuracy": round(
                    (vals.get("correct", 0) / vals["attempted"]) * 100, 1
                )
                if vals.get("attempted", 0)
                else 0.0,
            }
            for cat, vals in sorted(cat_stats.items())
        ]

        active_attempt = self.db.test_attempts.find_one(
            {"user_id": user_id, "status": "in_progress"},
            sort=[("started_at", -1)],
        )

        return {
            "user_id": user_id,
            "total_attempted": doc.get("total_attempted", 0),
            "total_correct": doc.get("total_correct", 0),
            "total_wrong": doc.get("total_wrong", 0),
            "overall_accuracy": doc.get("overall_accuracy", 0.0),
            "daily_series": daily_series,
            "category_breakdown": category_breakdown,
            "last_practice_settings": doc.get("last_practice_settings"),
            "active_attempt": serialize_doc(active_attempt),
        }

    def get_history(self, user_id: str, limit: int = 20) -> Dict[str, Any]:
        attempts = list(
            self.db.test_attempts.find({"user_id": user_id})
            .sort("started_at", -1)
            .limit(limit)
        )
        recent_questions = list(
            self.db.question_history.find({"user_id": user_id})
            .sort("answered_at", -1)
            .limit(limit)
        )
        return {
            "attempts": serialize_doc(attempts),
            "recent_answers": serialize_doc(recent_questions),
        }

    def get_practised_questions(
        self,
        user_id: str,
        status_filter: str = "all",
        folder: str = "all",
        limit: int = 200,
    ) -> Dict[str, Any]:
        """Return all MCQs already practised by the user with latest status, options & explanations."""
        raw_history = list(
            self.db.question_history.find({"user_id": user_id}).sort("answered_at", -1)
        )
        # Keep the latest attempt record per unique question_uid
        latest_by_uid: Dict[str, Dict[str, Any]] = {}
        for row in raw_history:
            uid = row.get("question_uid")
            if uid and uid not in latest_by_uid:
                latest_by_uid[uid] = row

        all_uids = list(latest_by_uid.keys())
        q_docs = {
            q["question_uid"]: q
            for q in self.db.questions.find({"question_uid": {"$in": all_uids}})
        }

        items: List[Dict[str, Any]] = []
        wrong_uids: List[str] = []
        correct_count = 0
        wrong_count = 0

        for uid, ans in latest_by_uid.items():
            q = q_docs.get(uid)
            if not q:
                continue
            is_corr = bool(ans.get("is_correct"))
            if is_corr:
                correct_count += 1
            else:
                wrong_count += 1
                wrong_uids.append(uid)

            q_folder = q.get("folder") or ans.get("category") or "Generalities"
            if folder and folder.lower() != "all" and q_folder != folder and folder not in (q.get("folders") or []):
                continue
            if status_filter == "correct" and not is_corr:
                continue
            if status_filter == "wrong" and is_corr:
                continue

            items.append(
                {
                    "question_uid": uid,
                    "question": q.get("question", ""),
                    "options": q.get("options", {}),
                    "correct_option": q.get("correct_option", ans.get("correct_option")),
                    "selected_option": ans.get("selected_option"),
                    "is_correct": is_corr,
                    "explanation": q.get("explanation", ""),
                    "book_line": q.get("book_line", q.get("evidence_quote", "")),
                    "remedy": q.get("remedy", ans.get("remedy", "")),
                    "folder": q_folder,
                    "question_type": q.get("question_type", "direct_line"),
                    "structured_data": q.get("structured_data"),
                    "page_number": q.get("page_number", ans.get("page_number", 1)),
                    "answered_at": ans.get("answered_at"),
                }
            )
            if len(items) >= limit:
                break

        return {
            "total_practised": len(latest_by_uid),
            "total_correct": correct_count,
            "total_wrong": wrong_count,
            "wrong_question_uids": wrong_uids,
            "items": serialize_doc(items),
        }

