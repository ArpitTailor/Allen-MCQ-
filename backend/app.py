import logging
import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from database import init_db, mongo_manager
from mcq_generator.llm_client import LLMClient
from models.schemas import EDUCATIONAL_DISCLAIMER
from routes import auth_bp, knowledge_bp, mcq_bp, pdf_bp, user_bp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app(test_config: dict = None, mongo_client=None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}},
        supports_credentials=True,
    )
    JWTManager(app)

    init_db(
        uri=app.config["MONGO_URI"],
        db_name=app.config["MONGO_DB_NAME"],
        client=mongo_client,
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(pdf_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(mcq_bp)
    app.register_blueprint(user_bp)

    @app.get("/api/health")
    def health():
        db_ok = mongo_manager.ping()
        llm = LLMClient(
            provider=app.config.get("LLM_PROVIDER", "auto"),
            gemini_api_key=app.config.get("GEMINI_API_KEY", ""),
            groq_api_key=app.config.get("GROQ_API_KEY", ""),
            openai_api_key=app.config.get("OPENAI_API_KEY", ""),
        )
        chunks_count = 0
        questions_count = 0
        if db_ok:
            chunks_count = mongo_manager.db.extracted_content.count_documents(
                {"is_excluded": {"$ne": True}}
            )
            questions_count = mongo_manager.db.questions.count_documents({"verified": True})

        return jsonify({
            "status": "ok" if db_ok else "degraded",
            "database_connected": db_ok,
            "llm_provider": llm.active_provider(),
            "extracted_chunks": chunks_count,
            "verified_questions": questions_count,
            "disclaimer": EDUCATIONAL_DISCLAIMER,
        }), 200

    @app.errorhandler(413)
    def too_large(_e):
        return jsonify({"error": "Uploaded file exceeds 150 MB limit."}), 413

    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({"error": "Endpoint not found."}), 404

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5055"))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_ENV") == "development")

