"""
API v1 blueprint registration.

All route blueprints are registered here and exposed via
``register_blueprints(app)``, which is called from the application factory.
"""

from __future__ import annotations

from flask import Flask, jsonify


def register_blueprints(app: Flask) -> None:
    """Register all v1 API blueprints on *app*."""
    from app.api.v1.auth_routes import auth_bp
    from app.api.v1.users_routes import users_bp
    from app.api.v1.applications_routes import applications_bp
    from app.api.v1.agents_routes import agents_bp
    from app.api.v1.webhooks_routes import webhooks_bp

    api_prefix = "/api/v1"

    app.register_blueprint(auth_bp, url_prefix=f"{api_prefix}/auth")
    app.register_blueprint(users_bp, url_prefix=f"{api_prefix}/users")
    app.register_blueprint(applications_bp, url_prefix=f"{api_prefix}/applications")
    app.register_blueprint(agents_bp, url_prefix=f"{api_prefix}/agents")
    app.register_blueprint(webhooks_bp, url_prefix=f"{api_prefix}/webhooks")

    @app.route("/")
    @app.route("/api/v1/health")
    def health():
        return jsonify({"status": "ok", "version": "v1"}), 200
