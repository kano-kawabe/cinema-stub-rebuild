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

    with app.app_context():
        database = db.get_db()

        users_table = database.execute(
            """
            SELECT to_regclass('public.users') AS table_name
            """
        ).fetchone()

        if users_table["table_name"] is None:
            db.init_db()
        database.execute(
            """
            ALTER TABLE movies
            ADD COLUMN IF NOT EXISTS viewing_method TEXT
                NOT NULL DEFAULT 'theater'
            """
        )

        database.execute(
            """
            ALTER TABLE movies
                ADD COLUMN IF NOT EXISTS tmdb_id BIGINT,
                ADD COLUMN IF NOT EXISTS runtime_minutes INTEGER,
                ADD COLUMN IF NOT EXISTS genres TEXT[]
                    NOT NULL DEFAULT '{}'::TEXT[],
                ADD COLUMN IF NOT EXISTS cast_ids BIGINT[]
                    NOT NULL DEFAULT '{}'::BIGINT[],
                ADD COLUMN IF NOT EXISTS cast_names TEXT[]
                    NOT NULL DEFAULT '{}'::TEXT[]
            """
        )

        database.execute(
            """
            ALTER TABLE watch_list
                ADD COLUMN IF NOT EXISTS tmdb_id BIGINT,
                ADD COLUMN IF NOT EXISTS runtime_minutes INTEGER,
                ADD COLUMN IF NOT EXISTS genres TEXT[]
                    NOT NULL DEFAULT '{}'::TEXT[],
                ADD COLUMN IF NOT EXISTS cast_ids BIGINT[]
                    NOT NULL DEFAULT '{}'::BIGINT[],
                ADD COLUMN IF NOT EXISTS cast_names TEXT[]
                    NOT NULL DEFAULT '{}'::TEXT[]
            """
        )

        database.execute(
            """
            CREATE TABLE IF NOT EXISTS annual_best (
                user_id INTEGER NOT NULL,
                best_year INTEGER NOT NULL
                    CHECK (best_year BETWEEN 1900 AND 2100),
                rank_position INTEGER NOT NULL
                    CHECK (rank_position BETWEEN 1 AND 5),
                movie_id INTEGER NOT NULL,

                PRIMARY KEY (
                    user_id,
                    best_year,
                    rank_position
                ),
                UNIQUE (
                    user_id,
                    best_year,
                    movie_id
                ),

                CONSTRAINT annual_best_user_id_fkey
                    FOREIGN KEY (user_id)
                    REFERENCES users (id)
                    ON DELETE CASCADE,

                CONSTRAINT annual_best_movie_id_fkey
                    FOREIGN KEY (movie_id)
                    REFERENCES movies (id)
                    ON DELETE CASCADE
            )
            """
        )

        database.execute(
            """
            CREATE TABLE IF NOT EXISTS login_attempts (
                username TEXT PRIMARY KEY,
                failed_count INTEGER NOT NULL DEFAULT 0,
                locked_until TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        database.commit()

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
