import uuid
from typing import Any, Dict, Optional, Tuple
import bcrypt
from flask_jwt_extended import create_access_token
from pymongo.database import Database

from models.schemas import serialize_doc, utc_now_iso


class AuthService:
    """Handles student registration, login, and instant guest session creation."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

    def register_user(self, name: str, email: str, password: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        norm_email = email.strip().lower()
        if not norm_email or "@" not in norm_email:
            return None, "Please enter a valid email address."
        if len(password) < 6:
            return None, "Password must be at least 6 characters."
        if self.db.users.find_one({"email": norm_email}):
            return None, "An account with this email already exists."

        user_id = f"usr_{uuid.uuid4().hex[:12]}"
        user_doc = {
            "user_id": user_id,
            "name": (name or "Homeopathy Student").strip()[:80],
            "email": norm_email,
            "password_hash": self.hash_password(password),
            "role": "student",
            "is_guest": False,
            "created_at": utc_now_iso(),
        }
        self.db.users.insert_one(user_doc)
        token = create_access_token(identity=user_id, additional_claims={"role": "student"})
        safe_user = serialize_doc({k: v for k, v in user_doc.items() if k != "password_hash"})
        return {"user": safe_user, "access_token": token}, None

    def login_user(self, email: str, password: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        norm_email = email.strip().lower()
        user = self.db.users.find_one({"email": norm_email})
        if not user or not user.get("password_hash"):
            return None, "Invalid email or password."
        if not self.verify_password(password, user["password_hash"]):
            return None, "Invalid email or password."

        token = create_access_token(identity=user["user_id"], additional_claims={"role": user.get("role", "student")})
        safe_user = serialize_doc({k: v for k, v in user.items() if k != "password_hash"})
        return {"user": safe_user, "access_token": token}, None

    def create_or_resume_guest(self, guest_id: Optional[str] = None) -> Dict[str, Any]:
        if guest_id:
            existing = self.db.users.find_one({"user_id": guest_id})
            if existing:
                token = create_access_token(identity=existing["user_id"], additional_claims={"role": "guest"})
                safe = serialize_doc({k: v for k, v in existing.items() if k != "password_hash"})
                return {"user": safe, "access_token": token}

        user_id = f"gst_{uuid.uuid4().hex[:12]}"
        guest_doc = {
            "user_id": user_id,
            "name": "Student Guest",
            "email": f"{user_id}@guest.local",
            "password_hash": "",
            "role": "guest",
            "is_guest": True,
            "created_at": utc_now_iso(),
        }
        self.db.users.insert_one(guest_doc)
        token = create_access_token(identity=user_id, additional_claims={"role": "guest"})
        safe = serialize_doc({k: v for k, v in guest_doc.items() if k != "password_hash"})
        return {"user": safe, "access_token": token}

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        user = self.db.users.find_one({"user_id": user_id}, {"password_hash": 0})
        return serialize_doc(user)

