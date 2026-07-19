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
        DATABASE=os.path.join(
            app.instance_path,
            "cinema_stub.db",
        ),
    )

    os.makedirs(
        app.instance_path,
        exist_ok=True,
    )

    from app import db

    db.init_app(app)

    with app.app_context():
        database = db.get_db()

        movies_table = database.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'movies'
            """
        ).fetchone()

        if movies_table is None:
            db.init_db()
        
        if app.config["DEMO_MODE"]:
            db.seed_demo_db()

    from app.routes import main

    app.register_blueprint(main)

    return app