import sqlite3

import click
from flask import current_app, g


def get_db():
    """リクエスト中に使用するデータベース接続を取得する。"""

    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(error=None):
    """使用後のデータベース接続を閉じる。"""

    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """schema.sqlを読み込み、データベースを初期化する。"""

    db = get_db()

    with current_app.open_resource("schema.sql") as schema_file:
        db.executescript(
            schema_file.read().decode("utf-8")
        )

def seed_demo_db():
    """Add demo data only when both tables are empty."""

    db = get_db()

    movie_count = db.execute(
        "SELECT COUNT(*) FROM movies"
    ).fetchone()[0]

    watch_list_count = db.execute(
        "SELECT COUNT(*) FROM watch_list"
    ).fetchone()[0]

    if movie_count > 0 or watch_list_count > 0:
        return False

    with current_app.open_resource("seed_demo.sql") as seed_file:
        db.executescript(
            seed_file.read().decode("utf-8")
        )

    db.commit()

    return True


@click.command("init-db")
def init_db_command():
    """ターミナルからデータベースを初期化する。"""

    init_db()
    click.echo("Initialized the Cinema Stub database.")

@click.command("add-favorite-column")
def add_favorite_column_command():
    """既存データを残したままfavoriteカラムを追加する。"""

    db = get_db()

    columns = db.execute(
        "PRAGMA table_info(movies)"
    ).fetchall()

    column_names = [
        column["name"]
        for column in columns
    ]

    if "favorite" in column_names:
        click.echo("favorite column already exists.")
        return

    db.execute(
        """
        ALTER TABLE movies
        ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0
        """
    )
    db.commit()

    click.echo("Added favorite column.")


def init_app(app):
    """データベース機能をFlaskアプリへ登録する。"""

    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(add_favorite_column_command)