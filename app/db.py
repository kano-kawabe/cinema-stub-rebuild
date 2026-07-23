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

@click.command("migrate-achievements")
@click.option(
    "--username",
    prompt="Username",
)
def migrate_achievements_command(username):
    """achievementsテーブルをユーザー別へ移行する。"""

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

    existing_milestones = db.execute(
        """
        SELECT milestone
        FROM achievements
        ORDER BY milestone
        """
    ).fetchall()

    milestones = [
        row["milestone"]
        for row in existing_milestones
    ]

    db.execute(
        """
        DROP TABLE achievements
        """
    )

    db.execute(
        """
        CREATE TABLE achievements (
            user_id INTEGER NOT NULL,
            milestone INTEGER NOT NULL
                CHECK (milestone IN (10, 30, 50, 100)),
            unlocked_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

            PRIMARY KEY (user_id, milestone),

            CONSTRAINT achievements_user_id_fkey
                FOREIGN KEY (user_id)
                REFERENCES users (id)
                ON DELETE CASCADE
        )
        """
    )

    for milestone in milestones:
        db.execute(
            """
            INSERT INTO achievements (
                user_id,
                milestone
            )
            VALUES (%s, %s)
            """,
            (
                user["id"],
                milestone,
            ),
        )

    db.commit()

    click.echo("Migrated achievements.")

def init_app(app):
    """データベース機能をFlaskアプリへ登録する。"""

    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_user_command)
    app.cli.add_command(reset_password_command)
    app.cli.add_command(migrate_achievements_command)