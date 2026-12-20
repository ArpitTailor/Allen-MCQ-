from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from database import get_db
from services import AuthService

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    service = AuthService(get_db())
    result, error = service.register_user(name=name, email=email, password=password)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(result), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    service = AuthService(get_db())
    result, error = service.login_user(email=email, password=password)
    if error:
        return jsonify({"error": error}), 401
    return jsonify(result), 200


@auth_bp.post("/guest")
def guest_session():
    data = request.get_json(silent=True) or {}
    guest_id = data.get("guest_id")
    service = AuthService(get_db())
    result = service.create_or_resume_guest(guest_id=guest_id)
    return jsonify(result), 200


@auth_bp.get("/me")
@jwt_required()
def me():
    user_id = get_jwt_identity()
    service = AuthService(get_db())
    user = service.get_user(str(user_id))
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user": user}), 200

