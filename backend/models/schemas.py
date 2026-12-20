from datetime import datetime, timezone
from typing import Any, Dict, List

ALLENS_CATEGORIES: List[str] = [
    "Materia Medica",
    "Individual Remedies",
    "Keynote Symptoms",
    "Mental Generals",
    "Physical Generals",
    "Modalities",
    "Comparisons and Relations",
    "Repertorial Index",
    "Bowel Nosodes",
]

STUDY_FOLDERS: List[Dict[str, str]] = [
    {"id": "Mind", "name": "Mind", "description": "Mental state, emotions, delusions, fears, and mental generals"},
    {"id": "Physical General", "name": "Physical General", "description": "Physical generals, appetite, thirst, cravings, sleep, and fever"},
    {"id": "Constitution", "name": "Constitution", "description": "Constitutional make-up, temperament, and diathesis"},
    {"id": "Family Name", "name": "Family Name", "description": "Botanical natural order, common name, or source of the medicine"},
    {"id": "Abdomen", "name": "Abdomen", "description": "Abdomen, stomach, gastro-intestinal tract, liver, stool, and rectum"},
    {"id": "Male", "name": "Male", "description": "Male reproductive system and sexual symptoms"},
    {"id": "Female", "name": "Female", "description": "Female reproductive system, menses, leucorrhea, pregnancy, and lactation"},
    {"id": "Generalities", "name": "Generalities", "description": "Generalities, modalities, characteristic keynotes, and general systems"},
    {"id": "Relation", "name": "Relation", "description": "Complementary, compare, similar, antidote, inimical, and follows well"},
]

DIFFICULTY_LEVELS: List[str] = ["easy", "medium", "hard"]

QUESTION_TYPES: List[str] = [
    "direct_line",
    "statement_wise",
    "match_column",
]

EDUCATIONAL_DISCLAIMER: str = (
    "Educational Use Only: This platform generates study questions strictly from "
    "H.C. Allen's historical homeopathic textbook 'Keynotes and Characteristics with "
    "Comparisons'. It does not provide medical advice, clinical diagnosis, or "
    "personalized prescriptions."
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def serialize_doc(doc: Any) -> Any:
    """Convert MongoDB ObjectId and datetime fields into JSON-safe values."""
    if doc is None:
        return None
    if isinstance(doc, list):
        return [serialize_doc(item) for item in doc]
    if isinstance(doc, dict):
        result: Dict[str, Any] = {}
        for key, value in doc.items():
            if key == "_id":
                continue
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, (dict, list)):
                result[key] = serialize_doc(value)
            else:
                result[key] = value
        return result
    return doc

