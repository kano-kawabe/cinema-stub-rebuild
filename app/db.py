import click
import psycopg

from flask import current_app, g
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash


def get_db():
    """リクエスト中に使用するPostgres接続を取得する。"""

    if "db" not in g:
        g.db = psycopg.connect(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
        )

    return g.db


def close_db(error=None):
    """使用後のデータベース接続を閉じる。"""

    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """schema.sqlを読み込み、Postgresを初期化する。"""

    db = get_db()

    with current_app.open_resource("schema.sql") as schema_file:
        schema = schema_file.read().decode("utf-8")

    with db.cursor() as cursor:
        cursor.execute(schema)

    db.commit()


@click.command("init-db")
def init_db_command():
    """ターミナルからデータベースを初期化する。"""

    click.confirm(
        "This will DROP all tables and delete all data. Continue?",
        abort=True,
    )
    init_db()
    click.echo("Initialized the Cinema Stub database.")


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
        WHERE username = %s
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
        VALUES (%s, %s)
        """,
        (
            username,
            generate_password_hash(password),
        ),
    )

    db.commit()

    click.echo("Created user.")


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
        WHERE username = %s
        """,
        (username,),
    ).fetchone()

    if user is None:
        click.echo("User not found.")
        return

    db.execute(
        """
        UPDATE users
        SET password_hash = %s
        WHERE id = %s
        """,
        (
            generate_password_hash(password),
            user["id"],
        ),
    )

    db.commit()

    click.echo("Password updated.")


def init_app(app):
    """データベース機能をFlaskアプリへ登録する。"""

    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_user_command)
    app.cli.add_command(reset_password_command)
