from flask import request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request


def resolve_user_id() -> str:
    """Resolve authenticated user ID from JWT, or fall back to X-Client-Id header / anonymous."""
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if identity:
            return str(identity)
    except Exception:
        pass

    client_id = (request.headers.get("X-Client-Id") or "").strip()
    if client_id:
        return f"client_{client_id[:36]}"
    return "guest_default"

