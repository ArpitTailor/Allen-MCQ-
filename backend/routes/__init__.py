from .auth_routes import auth_bp
from .pdf_routes import pdf_bp
from .knowledge_routes import knowledge_bp
from .mcq_routes import mcq_bp
from .user_routes import user_bp

__all__ = ["auth_bp", "pdf_bp", "knowledge_bp", "mcq_bp", "user_bp"]

