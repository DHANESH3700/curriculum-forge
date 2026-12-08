import os
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge
from app.config import Config
from app.database.db import close_db, init_db
from app.routes.ai_routes import ai_bp
from app.routes.auth_routes import auth_bp
from app.routes.curriculum_routes import curricula_bp
from app.routes.dashboard_routes import dashboard_bp
from app.routes.export_routes import export_bp
from app.routes.knowledge_routes import knowledge_bp
from app.routes.feature_routes import feature_bp
from app.routes.question_bank_routes import question_bank_bp, question_template_bp


def create_app(config_overrides: dict | None = None) -> Flask:
    """Application factory for CurricuForge Flask backend."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)
    os.makedirs(app.config["VECTOR_STORE_DIR"], exist_ok=True)
    os.makedirs(app.config["FAISS_INDEX_DIR"], exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    init_db(app.config["DATABASE_PATH"])
    app.teardown_appcontext(close_db)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        expose_headers=["Content-Disposition"],
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(curricula_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(feature_bp)
    app.register_blueprint(question_bank_bp)
    app.register_blueprint(question_template_bp)

    @app.get("/api/health")
    def health_check():
        return jsonify(
            {
                "status": "ok",
                "service": "CurricuForge API",
                "groq_configured": bool(
                    app.config.get("GROQ_API_KEY")
                    and app.config.get("GROQ_API_KEY") != "your_groq_api_key_here"
                ),
                "primary_model": app.config.get("GROQ_PRIMARY_MODEL"),
                "fast_model": app.config.get("GROQ_FAST_MODEL"),
                "embedding_model": app.config.get("EMBEDDING_MODEL"),
            }
        ), 200

    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(err):
        limit_mb = app.config.get("MAX_CONTENT_LENGTH_MB", 10)
        return jsonify(
            {"error": f"Uploaded file exceeds the {limit_mb} MB size limit."}
        ), 413

    @app.errorhandler(404)
    def handle_not_found(err):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.errorhandler(500)
    def handle_server_error(err):
        return jsonify({"error": "An internal server error occurred."}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host="0.0.0.0",
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
