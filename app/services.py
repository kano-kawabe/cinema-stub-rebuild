import random

from concurrent.futures import ThreadPoolExecutor

import requests

import re

from app.db import get_db


SEAT_ROWS = "ABCDEFGHIJK"
TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
TMDB_GENRE_URL = "https://api.themoviedb.org/3/genre/movie/list"
TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie"

def search_tmdb_movie(title, token):
    """TMDBから映画を検索し、最初の1件を返す。"""

    if not title or not token:
        return None

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }

    params = {
        "query": title,
        "language": "ja-JP",
    }

    response = requests.get(
        TMDB_SEARCH_URL,
        headers=headers,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    movie = results[0]

    return {
    "title": movie.get("title", title),
    "poster_path": movie.get("poster_path"),
    "release_date": movie.get("release_date"),
}

def get_tmdb_genres(token):
    """TMDBのジャンル一覧を取得する。"""

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }

    params = {
        "language": "ja-JP",
    }

    response = requests.get(
        TMDB_GENRE_URL,
        headers=headers,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    genres = response.json().get("genres", [])

    return {
        genre["id"]: genre["name"]
        for genre in genres
    }

def get_tmdb_runtime(movie_id, token):
    """TMDBから上映時間を取得する。"""

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }

    params = {
        "language": "ja-JP",
    }

    response = requests.get(
        f"{TMDB_MOVIE_URL}/{movie_id}",
        headers=headers,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    movie = response.json()

    return movie.get("runtime")

def normalize_movie_title(title):
    """検索用に映画タイトルを正規化する。"""

    if not title:
        return ""

    title = title.lower()

    # 記号・空白を削除
    title = re.sub(r"[・･\-\‐\-\–\—:：\s]", "", title)

    return title

def search_tmdb_movies(title, token):
    """TMDBから映画候補を最大5件取得する。"""

    if not title or not token:
        return []

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }

    params = {
        "query": title,
        "language": "ja-JP",
    }

    response = requests.get(
        TMDB_SEARCH_URL,
        headers=headers,
        params=params,
        timeout=10,
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    normalized_query = normalize_movie_title(title)

    genre_map = get_tmdb_genres(token)

    results.sort(
        key=lambda movie: (
            not normalize_movie_title(
                movie.get("title", "")
            ).startswith(normalized_query),
            not normalize_movie_title(
                movie.get("original_title", "")
            ).startswith(normalized_query),
            -movie.get("popularity", 0),
        )
    )

    selected_movies = results[:5]

    with ThreadPoolExecutor(max_workers=5) as executor:
        runtimes = list(
            executor.map(
                lambda movie: get_tmdb_runtime(movie.get("id"), token),
                selected_movies,
            )
        )

    movies = []

    for movie, runtime in zip(selected_movies, runtimes):
        movies.append(
            {
                "title": movie.get("title"),
                "original_title": movie.get("original_title"),
                "poster_path": movie.get("poster_path"),
                "release_date": movie.get("release_date"),
                "tmdb_id": movie.get("id"),
                "popularity": movie.get("popularity", 0),
                "genre": (
                    genre_map.get(movie["genre_ids"][0])
                    if movie.get("genre_ids")
                    else None
                ),
                "runtime": runtime,
            }
        )

    return movies


def create_seat():
    """映画館の座席番号をランダムに作る。"""

    row = random.choice(SEAT_ROWS)
    number = random.randint(1, 20)

    return f"{row}-{number}"


def create_ticket_number(movie_id):
    """映画IDから6桁のチケット番号を作る。"""

    return f"{movie_id:06d}"


def save_movie(
    title,
    watch_date,
    rating,
    memory,
    poster_path=None,
    release_date=None,

):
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
        seat,
        poster_path,
        release_date
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        title,
        watch_date,
        rating,
        memory,
        ticket_number,
        seat,
        poster_path,
        release_date,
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
            poster_path,
            release_date,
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
            poster_path,
            release_date,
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
            poster_path,
            release_date,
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
    db.commit()

def get_watch_list():
    """Watch Listを新しく追加した順で取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            poster_path,
            release_date,
            created_at
        FROM watch_list
        ORDER BY id DESC
        """
    ).fetchall()

def get_watch_movie_by_id(movie_id):
    """Watch Listから指定された映画を1件取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            poster_path,
            release_date,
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

def save_watch_movie(
    title,
    poster_path=None,
    release_date=None,
):
    """Watch Listへ映画を追加する。"""

    db = get_db()

    db.execute(
        """
        INSERT INTO watch_list (
        title,
        poster_path,
        release_date
    )
    VALUES (?, ?, ?)
        """,
        (
            title,
            poster_path,
            release_date,
        ),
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