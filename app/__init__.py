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
        SECRET_KEY="development-key",
        TMDB_TOKEN=os.getenv("TMDB_TOKEN"),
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

    from app.routes import main

    app.register_blueprint(main)

    return app