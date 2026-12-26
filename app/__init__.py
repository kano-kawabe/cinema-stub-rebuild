import hmac
import os
import secrets

from dotenv import load_dotenv
from flask import Flask, abort, request, session


def create_app():
    load_dotenv()

    app = Flask(
        __name__,
        instance_relative_config=True,
    )

    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY environment variable is required.")

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=(
            os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
        ),
        TMDB_TOKEN=os.getenv("TMDB_TOKEN"),
        DEMO_MODE=os.getenv("DEMO_MODE", "false").lower() == "true",
        DEMO_USERNAME=os.getenv("DEMO_USERNAME", "portfolio_demo"),
        DEMO_READ_ONLY=(
            os.getenv("DEMO_READ_ONLY", "true").lower() == "true"
        ),
        DATABASE_URL=os.getenv("DATABASE_URL"),
    )

    from app import db

    db.init_app(app)

    def generate_csrf_token():
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    @app.before_request
    def validate_csrf_token():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None

        expected_token = session.get("_csrf_token", "")
        submitted_token = (
            request.form.get("csrf_token")
            or request.headers.get("X-CSRFToken", "")
        )

        if not expected_token or not hmac.compare_digest(
            expected_token,
            submitted_token,
        ):
            abort(400)

        return None

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": generate_csrf_token}

    from app.routes import main

    app.register_blueprint(main)

    return app
