from flask import Blueprint, jsonify, request

from database import get_db
from models.schemas import ALLENS_CATEGORIES, STUDY_FOLDERS, serialize_doc

knowledge_bp = Blueprint("knowledge", __name__, url_prefix="/api")


@knowledge_bp.get("/folders")
def get_folders():
    """Return structured study folders (Constitution, Family Name, Skin, GIT, CVS, etc.)."""
    db = get_db()

    chunk_agg = list(
        db.extracted_content.aggregate(
            [
                {"$match": {"is_excluded": {"$ne": True}}},
                {"$unwind": {"path": "$folders", "preserveNullAndEmptyArrays": False}},
                {"$group": {"_id": "$folders", "chunks": {"$sum": 1}}},
            ]
        )
    )
    chunk_counts = {row["_id"]: row["chunks"] for row in chunk_agg if row.get("_id")}

    q_agg = list(
        db.questions.aggregate(
            [
                {"$match": {"verified": True}},
                {"$unwind": {"path": "$folders", "preserveNullAndEmptyArrays": False}},
                {"$group": {"_id": "$folders", "questions": {"$sum": 1}}},
            ]
        )
    )
    q_counts = {row["_id"]: row["questions"] for row in q_agg if row.get("_id")}

    folders = [
        {
            "id": item["id"],
            "name": item["name"],
            "description": item["description"],
            "extracted_chunks": chunk_counts.get(item["id"], 0),
            "available_questions": q_counts.get(item["id"], 0),
        }
        for item in STUDY_FOLDERS
    ]

    return jsonify({"folders": folders}), 200


@knowledge_bp.get("/topics")
def get_topics():
    db = get_db()
    category_filter = request.args.get("category")

    match_stage = {"is_excluded": {"$ne": True}}
    if category_filter and category_filter.lower() != "all":
        match_stage["category"] = category_filter

    # Aggregate category counts from extracted_content
    cat_agg = list(
        db.extracted_content.aggregate(
            [
                {"$match": {"is_excluded": {"$ne": True}}},
                {"$group": {"_id": "$category", "chunks": {"$sum": 1}}},
            ]
        )
    )
    chunk_counts = {row["_id"]: row["chunks"] for row in cat_agg if row.get("_id")}

    q_agg = list(
        db.questions.aggregate(
            [
                {"$match": {"verified": True}},
                {"$group": {"_id": "$category", "questions": {"$sum": 1}}},
            ]
        )
    )
    q_counts = {row["_id"]: row["questions"] for row in q_agg if row.get("_id")}

    categories = [
        {
            "name": cat,
            "extracted_chunks": chunk_counts.get(cat, 0),
            "available_questions": q_counts.get(cat, 0),
        }
        for cat in ALLENS_CATEGORIES
    ]

    topic_query = {}
    if category_filter and category_filter.lower() != "all":
        topic_query["category"] = category_filter

    topics = list(
        db.topics.find(topic_query).sort([("chunk_count", -1), ("name", 1)]).limit(300)
    )

    return jsonify({
        "categories": categories,
        "topics": serialize_doc(topics),
    }), 200


@knowledge_bp.get("/chapters")
def get_chapters():
    db = get_db()
    chapters_agg = list(
        db.extracted_content.aggregate(
            [
                {"$match": {"is_excluded": {"$ne": True}}},
                {
                    "$group": {
                        "_id": "$chapter",
                        "remedy": {"$first": "$remedy"},
                        "category": {"$first": "$category"},
                        "chunk_count": {"$sum": 1},
                        "page_start": {"$min": "$page_number"},
                        "page_end": {"$max": "$page_number"},
                    }
                },
                {"$sort": {"page_start": 1, "_id": 1}},
            ]
        )
    )

    chapters = [
        {
            "name": row["_id"],
            "remedy": row.get("remedy"),
            "category": row.get("category"),
            "chunk_count": row.get("chunk_count", 0),
            "page_start": row.get("page_start", 1),
            "page_end": row.get("page_end", 1),
        }
        for row in chapters_agg
        if row.get("_id")
    ]

    remedies = sorted(
        {
            row["remedy"]
            for row in chapters
            if row.get("remedy") and row["remedy"] not in ("General Materia Medica", "Repertorial Index")
        }
    )

    return jsonify({
        "chapters": chapters,
        "remedies": remedies,
        "total_chapters": len(chapters),
        "total_remedies": len(remedies),
    }), 200

