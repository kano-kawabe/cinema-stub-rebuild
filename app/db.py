import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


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

@click.command("add-users-table")
def add_users_table_command():
    """既存データを残したままusersテーブルを追加する。"""

    db = get_db()

    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    db.commit()

    click.echo("Added users table.")

@click.command("create-user")
@click.option(
    "--username",
    prompt="Username",
)
@click.option(
    "--password",
    prompt="Password",
    hide_input=True,
    confirmation_prompt=True,
)
def create_user_command(username, password):
    """ログイン用ユーザーを1件作成する。"""

    db = get_db()

    existing_user = db.execute(
        """
        SELECT id
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()

    if existing_user is not None:
        click.echo("Username already exists.")
        return

    db.execute(
        """
        INSERT INTO users (
            username,
            password_hash
        )
        VALUES (?, ?)
        """,
        (
            username,
            generate_password_hash(password),
        ),
    )

    db.commit()

    click.echo("Created user.")

def init_app(app):
    """データベース機能をFlaskアプリへ登録する。"""

    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(add_favorite_column_command)
    app.cli.add_command(add_users_table_command)
    app.cli.add_command(create_user_command)
    app.cli.add_command(add_user_columns_command)
    app.cli.add_command(reset_password_command)

@click.command("add-user-columns")
@click.option(
    "--username",
    prompt="Username",
)
def add_user_columns_command(username):
    """既存データを残して、映画データをユーザーへ紐づける。"""

    db = get_db()

    user = db.execute(
        """
        SELECT id
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()

    if user is None:
        click.echo("User not found.")
        return

    movie_columns = db.execute(
        "PRAGMA table_info(movies)"
    ).fetchall()

    movie_column_names = [
        column["name"]
        for column in movie_columns
    ]

    if "user_id" not in movie_column_names:
        db.execute(
            """
            ALTER TABLE movies
            ADD COLUMN user_id INTEGER
            REFERENCES users (id)
            """
        )

    watch_list_columns = db.execute(
        "PRAGMA table_info(watch_list)"
    ).fetchall()

    watch_list_column_names = [
        column["name"]
        for column in watch_list_columns
    ]

    if "user_id" not in watch_list_column_names:
        db.execute(
            """
            ALTER TABLE watch_list
            ADD COLUMN user_id INTEGER
            REFERENCES users (id)
            """
        )

    db.execute(
        """
        UPDATE movies
        SET user_id = ?
        WHERE user_id IS NULL
        """,
        (user["id"],),
    )

    db.execute(
        """
        UPDATE watch_list
        SET user_id = ?
        WHERE user_id IS NULL
        """,
        (user["id"],),
    )

    db.commit()

    click.echo("Linked existing data to user.")

@click.command("reset-password")
@click.option(
    "--username",
    prompt="Username",
)
@click.option(
    "--password",
    prompt="New password",
    hide_input=True,
    confirmation_prompt=True,
)
def reset_password_command(username, password):
    """既存ユーザーのパスワードを変更する。"""

    db = get_db()

    user = db.execute(
        """
        SELECT id
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()

    if user is None:
        click.echo("User not found.")
        return

    db.execute(
        """
        UPDATE users
        SET password_hash = ?
        WHERE id = ?
        """,
        (
            generate_password_hash(password),
            user["id"],
        ),
    )

    db.commit()

    click.echo("Password updated.")
