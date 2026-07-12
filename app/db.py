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


@click.command("init-db")
def init_db_command():
    """ターミナルからデータベースを初期化する。"""

    init_db()
    click.echo("Initialized the Cinema Stub database.")


def init_app(app):
    """データベース機能をFlaskアプリへ登録する。"""

    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)