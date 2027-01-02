import os
from flask import Flask, jsonify
from sqlalchemy import text
from app.config import config_map
from app.extensions import db, migrate, login_manager, csrf, limiter


def create_app(config_name: str | None = None) -> Flask:
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map["development"]))

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = "auth.login_page"
    login_manager.login_message_category = "warning"

    # Import models so Flask-Migrate / Alembic discovers all 16 tables
    from app import models  # noqa: F401
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    
    from app.routes.venues import venues_bp
    app.register_blueprint(venues_bp)
    
    from app.routes.search import search_bp
    app.register_blueprint(search_bp)
    
    from app.routes.details import details_bp
    app.register_blueprint(details_bp)
    
    from app.routes.availability import availability_bp
    app.register_blueprint(availability_bp)
    
    from app.routes.inquiries import inquiries_bp
    app.register_blueprint(inquiries_bp)

    # Health check endpoint (confirms app + database connectivity)
    @app.route("/health")
    @limiter.exempt
    def health_check():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "ok", "database": "connected"}), 200
        except Exception as exc:
            return jsonify({"status": "error", "database": str(exc)}), 500

    # Register basic JSON error handlers
    @app.errorhandler(404)
    def not_found(err):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(err):
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    return app