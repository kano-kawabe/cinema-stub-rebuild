import os

from dotenv import load_dotenv
from flask import Flask


def create_app():
    load_dotenv()

    app = Flask(
        __name__,
        instance_relative_config=True,
    )

    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        TMDB_TOKEN=os.getenv("TMDB_TOKEN"),
        DEMO_MODE=os.getenv("DEMO_MODE", "false").lower() == "true",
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
                    NOT NULL DEFAULT '{}'::TEXT[]
            """
        )

        database.execute(
            """
            ALTER TABLE watch_list
                ADD COLUMN IF NOT EXISTS tmdb_id BIGINT,
                ADD COLUMN IF NOT EXISTS runtime_minutes INTEGER,
                ADD COLUMN IF NOT EXISTS genres TEXT[]
                    NOT NULL DEFAULT '{}'::TEXT[]
            """
        )

        database.commit()

    from app.routes import main

    app.register_blueprint(main)

    return app
