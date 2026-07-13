import random

from app.db import get_db


SEAT_ROWS = "ABCDEFGHIJK"


def create_seat():
    """映画館の座席番号をランダムに作る。"""

    row = random.choice(SEAT_ROWS)
    number = random.randint(1, 20)

    return f"{row}-{number}"


def create_ticket_number(movie_id):
    """映画IDから6桁のチケット番号を作る。"""

    return f"{movie_id:06d}"


def save_movie(title, watch_date, rating, memory):
    """入力された映画をデータベースへ保存する。"""

    db = get_db()

    next_movie_id = db.execute(
        """
        SELECT COALESCE(MAX(id), 0) + 1
        FROM movies
        """
    ).fetchone()[0]

    ticket_number = create_ticket_number(next_movie_id)
    seat = create_seat()

    db.execute(
        """
        INSERT INTO movies (
            title,
            watch_date,
            rating,
            memory,
            ticket_number,
            seat
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            title,
            watch_date,
            rating,
            memory,
            ticket_number,
            seat,
        ),
    )

    db.commit()

def get_movies():
    """登録済みの映画を新しく登録した順で取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            watch_date,
            rating,
            memory,
            favorite,
            ticket_number,
            seat,
            created_at
        FROM movies
        ORDER BY id DESC
        """
    ).fetchall()

def search_movies(keyword):
    """映画タイトルにキーワードを含む映画を取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            watch_date,
            rating,
            memory,
            favorite,
            ticket_number,
            seat,
            created_at
        FROM movies
        WHERE title LIKE ?
        ORDER BY id DESC
        """,
        (f"%{keyword}%",),
    ).fetchall()

def delete_movie_by_id(movie_id):
    """指定されたIDの映画をデータベースから削除する。"""

    db = get_db()

    db.execute(
        """
        DELETE FROM movies
        WHERE id = ?
        """,
        (movie_id,),
    )

    db.commit()

def get_movie_by_id(movie_id):
    """指定されたIDの映画を1件取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            watch_date,
            rating,
            memory,
            favorite,
            ticket_number,
            seat,
            created_at
        FROM movies
        WHERE id = ?
        """,
        (movie_id,),
    ).fetchone()

def update_movie(movie_id, title, watch_date, rating, memory):
    """指定された映画の内容を更新する。"""

    db = get_db()

    db.execute(
        """
        UPDATE movies
        SET
            title = ?,
            watch_date = ?,
            rating = ?,
            memory = ?
        WHERE id = ?
        """,
        (
            title,
            watch_date,
            rating,
            memory,
            movie_id,
        ),
    )

def get_watch_list():
    """Watch Listを新しく追加した順で取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            created_at
        FROM watch_list
        ORDER BY id DESC
        """
    ).fetchall()

    db.commit()

def get_watch_movie_by_id(movie_id):
    """Watch Listから指定された映画を1件取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            created_at
        FROM watch_list
        WHERE id = ?
        """,
        (movie_id,),
    ).fetchone()

def delete_watch_movie_by_id(movie_id):
    """Watch Listから指定された映画を削除する。"""

    db = get_db()

    db.execute(
        """
        DELETE FROM watch_list
        WHERE id = ?
        """,
        (movie_id,),
    )

    db.commit()

def toggle_favorite(movie_id):
    """お気に入り状態を切り替える。"""

    db = get_db()

    db.execute(
        """
        UPDATE movies
        SET favorite = CASE
            WHEN favorite = 1 THEN 0
            ELSE 1
        END
        WHERE id = ?
        """,
        (movie_id,),
    )

    db.commit()

def save_watch_movie(title):
    """Watch Listへ映画を追加する。"""

    db = get_db()

    db.execute(
        """
        INSERT INTO watch_list (
            title
        )
        VALUES (?)
        """,
        (title,),
    )

    db.commit()

def save_movie_from_watch_list(title):
    """Watch ListからCollectionへ映画を追加する。"""

    save_movie(
        title=title,
        watch_date="",
        rating=3,
        memory="",
    )