from flask import Blueprint, jsonify, request

from database import get_db
from services import ProgressService
from .helpers import resolve_user_id

user_bp = Blueprint("user", __name__, url_prefix="/api/user")


@user_bp.get("/progress")
def get_progress():
    user_id = resolve_user_id()
    service = ProgressService(get_db())
    return jsonify(service.get_progress(user_id)), 200


@user_bp.get("/history")
def get_history():
    user_id = resolve_user_id()
    limit = max(1, min(int(request.args.get("limit", 25)), 100))
    service = ProgressService(get_db())
    return jsonify(service.get_history(user_id, limit=limit)), 200


@user_bp.get("/practised")
def get_practised():
    user_id = resolve_user_id()
    status_filter = (request.args.get("status") or "all").lower()
    folder = request.args.get("folder") or "all"
    limit = max(1, min(int(request.args.get("limit", 200)), 500))
    service = ProgressService(get_db())
    return jsonify(
        service.get_practised_questions(
            user_id=user_id,
            status_filter=status_filter,
            folder=folder,
            limit=limit,
        )
    ), 200

