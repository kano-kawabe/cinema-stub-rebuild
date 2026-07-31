import random

from concurrent.futures import ThreadPoolExecutor

import requests

import re

import unicodedata

from app.db import get_db
from app.achievement_catalog import (
    ACHIEVEMENT_MILESTONES,
    DOUBLE_FEATURE_ACHIEVEMENT,
    FAN_FAVORITE_ACHIEVEMENT,
    FIVE_STAR_CLUB_ACHIEVEMENT,
)


SEAT_ROWS = "ABCDEFGHIJK"

TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
TMDB_GENRE_URL = "https://api.themoviedb.org/3/genre/movie/list"
TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie"


class MovieSearchError(RuntimeError):
    """Raised when movie search could not be completed."""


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

    try:
        response = requests.get(
            TMDB_GENRE_URL,
            headers=headers,
            params=params,
            timeout=10,
        )

        response.raise_for_status()
        genres = response.json().get("genres", [])

    except (requests.RequestException, ValueError):
        return {}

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

    try:
        response = requests.get(
            f"{TMDB_MOVIE_URL}/{movie_id}",
            headers=headers,
            params=params,
            timeout=10,
        )

        response.raise_for_status()

    except requests.RequestException:
        return None

    movie = response.json()

    return movie.get("runtime")

def normalize_movie_title(title):
    """検索用に映画タイトルを正規化する。"""

    if not title:
        return ""

    normalized_title = unicodedata.normalize(
        "NFKC",
        title,
    ).casefold()

    return re.sub(
        r"[・･:：\s\-‐‑‒–—―]",
        "",
        normalized_title,
    )

def search_tmdb_movies(title, token):
    """TMDBから映画候補を最大5件取得する。"""

    if not title:
        return []

    if not token:
        raise MovieSearchError(
            "Movie search is not configured."
        )

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }

    params = {
        "query": title,
        "language": "ja-JP",
    }

    try:
        response = requests.get(
            TMDB_SEARCH_URL,
            headers=headers,
            params=params,
            timeout=10,
        )

        response.raise_for_status()
        results = response.json().get("results", [])

    except (requests.RequestException, ValueError) as error:
        raise MovieSearchError(
            "Movie search could not be completed."
        ) from error

    normalized_query = normalize_movie_title(title)

    def matches_query(movie):
        localized_title = normalize_movie_title(
            movie.get("title", "")
        )
        original_title = normalize_movie_title(
            movie.get("original_title", "")
        )

        return (
            normalized_query in localized_title
            or normalized_query in original_title
        )

    matching_results = [
        movie
        for movie in results
        if matches_query(movie)
    ]

    # 完全な検索語で見つからない場合は、
    # 冒頭の文字で広めに検索してから正規化タイトルで絞り込む
    if not matching_results and len(normalized_query) >= 2:
        fallback_params = {
            "query": normalized_query[:2],
            "language": "ja-JP",
        }

        try:
            fallback_response = requests.get(
                TMDB_SEARCH_URL,
                headers=headers,
                params=fallback_params,
                timeout=10,
            )

            fallback_response.raise_for_status()

            fallback_results = fallback_response.json().get(
                "results",
                [],
            )

        except (requests.RequestException, ValueError) as error:
            raise MovieSearchError(
                "Movie search could not be completed."
            ) from error

        combined_results = results + fallback_results
        unique_results = {}

        for movie in combined_results:
            movie_id = movie.get("id")

            if movie_id is not None:
                unique_results[movie_id] = movie

        matching_results = [
            movie
            for movie in unique_results.values()
            if matches_query(movie)
        ]

    results = matching_results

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
    user_id,
    title,
    watch_date,
    rating,
    memory,
    viewing_method="theater",
    poster_path=None,
    release_date=None,
):
    """ログイン中のユーザーのCollectionへ映画を保存する。"""

    db = get_db()

    next_movie_id = db.execute(
        """
        SELECT COALESCE(MAX(id), 0) + 1 AS next_id
        FROM movies
        """
    ).fetchone()["next_id"]

    ticket_number = create_ticket_number(next_movie_id)
    seat = create_seat()

    saved_movie = db.execute(
        """
        INSERT INTO movies (
            user_id,
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            ticket_number,
            seat,
            poster_path,
            release_date
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (
            user_id,
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            ticket_number,
            seat,
            poster_path,
            release_date,
        ),
    ).fetchone()

    db.commit()

    return saved_movie["id"]

def get_movies(user_id):
    """ログイン中のユーザーの映画を新しい順で取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            favorite,
            ticket_number,
            seat,
            poster_path,
            release_date,
            created_at
        FROM movies
        WHERE user_id = %s
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()

def count_movie_watches(
    user_id,
    title,
    release_date=None,
):
    """同じ作品をCollectionへ登録済みの回数を返す。"""

    normalized_title = normalize_movie_title(title)

    if not normalized_title:
        return 0

    watch_count = 0

    for movie in get_movies(user_id):
        if (
            normalize_movie_title(movie["title"])
            != normalized_title
        ):
            continue

        saved_release_date = movie["release_date"]

        if (
            release_date
            and saved_release_date
            and saved_release_date != release_date
        ):
            continue

        watch_count += 1

    return watch_count

def unlock_new_achievements(user_id):
    """ログイン中のユーザーが新しく満たした鑑賞本数実績を保存する。"""

    db = get_db()

    collection_count = db.execute(
        """
        SELECT COUNT(*) AS collection_count
        FROM movies
        WHERE user_id = %s
        """,
        (user_id,),
    ).fetchone()["collection_count"]

    unlocked_rows = db.execute(
        """
        SELECT milestone
        FROM achievements
        WHERE user_id = %s
        """,
        (user_id,),
    ).fetchall()

    unlocked_milestones = {
        row["milestone"]
        for row in unlocked_rows
    }

    new_achievements = [
        milestone
        for milestone in ACHIEVEMENT_MILESTONES
        if (
            collection_count >= milestone
            and milestone not in unlocked_milestones
        )
    ]

    for milestone in new_achievements:
        db.execute(
            """
            INSERT INTO achievements (
                user_id,
                milestone
            )
            VALUES (%s, %s)
            """,
            (
                user_id,
                milestone,
            ),
        )

    db.commit()

    return new_achievements


def get_unlocked_achievements(user_id):
    """ログイン中のユーザーが解除した鑑賞本数実績を取得する。"""

    db = get_db()

    unlocked_rows = db.execute(
        """
        SELECT milestone
        FROM achievements
        WHERE user_id = %s
        ORDER BY milestone
        """,
        (user_id,),
    ).fetchall()

    return {
        row["milestone"]
        for row in unlocked_rows
    }

def ensure_special_achievements_table():
    """特殊スタンプ用テーブルを既存DBにも安全に追加する。"""
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS special_achievements (
            user_id INTEGER NOT NULL,
            achievement_key TEXT NOT NULL,
            unlocked_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

            PRIMARY KEY (user_id, achievement_key),

            CONSTRAINT special_achievements_user_id_fkey
                FOREIGN KEY (user_id)
                REFERENCES users (id)
                ON DELETE CASCADE
        )
        """
    )
    db.commit()


def unlock_special_achievement(user_id, achievement_key):
    """特殊スタンプを未取得の場合だけ保存する。"""
    ensure_special_achievements_table()
    db = get_db()

    unlocked = db.execute(
        """
        INSERT INTO special_achievements (
            user_id,
            achievement_key
        )
        VALUES (%s, %s)
        ON CONFLICT (user_id, achievement_key)
        DO NOTHING
        RETURNING achievement_key
        """,
        (user_id, achievement_key),
    ).fetchone()

    db.commit()
    return unlocked is not None


def get_unlocked_special_achievements(user_id):
    """取得済み特殊スタンプを取得する。"""
    ensure_special_achievements_table()
    db = get_db()

    rows = db.execute(
        """
        SELECT achievement_key, unlocked_at
        FROM special_achievements
        WHERE user_id = %s
        ORDER BY unlocked_at
        """,
        (user_id,),
    ).fetchall()

    return {
        row["achievement_key"]: row["unlocked_at"]
        for row in rows
    }

def sync_double_feature_achievement(user_id):
    """過去のCollectionからDOUBLE FEATURE取得済みか確認する。"""
    unlocked = get_unlocked_special_achievements(user_id)

    if DOUBLE_FEATURE_ACHIEVEMENT in unlocked:
        return False

    for movie in get_movies(user_id):
        watch_count = count_movie_watches(
            user_id=user_id,
            title=movie["title"],
            release_date=movie["release_date"],
        )

        if watch_count >= 2:
            return unlock_special_achievement(
                user_id,
                DOUBLE_FEATURE_ACHIEVEMENT,
            )

    return False

def sync_five_star_club_achievement(user_id):
    """⭐5の映画を10本集めた実績を確認する。"""
    unlocked = get_unlocked_special_achievements(user_id)

    if FIVE_STAR_CLUB_ACHIEVEMENT in unlocked:
        return False

    db = get_db()

    five_star_count = db.execute(
        """
        SELECT COUNT(*) AS five_star_count
        FROM movies
        WHERE user_id = %s
          AND rating = 5
        """,
        (user_id,),
    ).fetchone()["five_star_count"]

    if five_star_count >= 10:
        return unlock_special_achievement(
            user_id,
            FIVE_STAR_CLUB_ACHIEVEMENT,
        )

    return False

def sync_fan_favorite_achievement(user_id):
    """お気に入りを50本集めた実績を確認する。"""
    unlocked = get_unlocked_special_achievements(user_id)

    if FAN_FAVORITE_ACHIEVEMENT in unlocked:
        return False

    db = get_db()

    favorite_count = db.execute(
        """
        SELECT COUNT(*) AS favorite_count
        FROM movies
        WHERE user_id = %s
          AND favorite = 1
        """,
        (user_id,),
    ).fetchone()["favorite_count"]

    if favorite_count >= 50:
        return unlock_special_achievement(
            user_id,
            FAN_FAVORITE_ACHIEVEMENT,
        )

    return False

def search_movies(keyword, user_id):
    """ログイン中のユーザーの映画をタイトルから検索する。"""

    normalized_keyword = normalize_movie_title(keyword)

    if not normalized_keyword:
        return []

    movies = get_movies(user_id)

    return [
        movie
        for movie in movies
        if normalized_keyword
        in normalize_movie_title(movie["title"])
    ]

def delete_movie_by_id(movie_id, user_id):
    """ログイン中のユーザーの映画だけ削除する。"""

    db = get_db()

    db.execute(
        """
        DELETE FROM movies
        WHERE id = %s
          AND user_id = %s
        """,
        (
            movie_id,
            user_id,
        ),
    )

    db.commit()

def get_movie_by_id(movie_id, user_id):
    """ログイン中のユーザーの映画を1件取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            id,
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            favorite,
            ticket_number,
            seat,
            poster_path,
            release_date,
            created_at
        FROM movies
        WHERE id = %s
          AND user_id = %s
        """,
        (
            movie_id,
            user_id,
        ),
    ).fetchone()

def update_movie(
    movie_id,
    user_id,
    title,
    watch_date,
    rating,
    memory,
    viewing_method="theater",
):
    """ログイン中のユーザーの映画を更新する。"""

    db = get_db()

    db.execute(
        """
        UPDATE movies
        SET
            title = %s,
            watch_date = %s,
            viewing_method = %s,
            rating = %s,
            memory = %s
        WHERE id = %s
          AND user_id = %s
        """,
        (
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            movie_id,
            user_id,
        ),
    )

    db.commit()

def get_watch_list(user_id):
    """ログイン中のユーザーのWatch Listを新しい順で取得する。"""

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
        WHERE user_id = %s
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()

def get_watch_movie_by_id(movie_id, user_id):
    """ログイン中のユーザーのWatch Listから1件取得する。"""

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
        WHERE id = %s
          AND user_id = %s
        """,
        (
            movie_id,
            user_id,
        ),
    ).fetchone()

def delete_watch_movie_by_id(movie_id, user_id):
    """ログイン中のユーザーのWatch Listから削除する。"""

    db = get_db()

    db.execute(
        """
        DELETE FROM watch_list
        WHERE id = %s
          AND user_id = %s
        """,
        (
            movie_id,
            user_id,
        ),
    )

    db.commit()

def toggle_favorite(movie_id, user_id):
    """お気に入りを切り替え、変更後の状態を返す。"""
    db = get_db()

    updated_movie = db.execute(
        """
        UPDATE movies
        SET favorite = CASE
            WHEN favorite = 1 THEN 0
            ELSE 1
        END
        WHERE id = %s
          AND user_id = %s
        RETURNING favorite
        """,
        (
            movie_id,
            user_id,
        ),
    ).fetchone()

    db.commit()

    if updated_movie is None:
        return None

    return updated_movie["favorite"] == 1

def save_watch_movie(
    user_id,
    title,
    poster_path=None,
    release_date=None,
):
    """ログイン中のユーザーのWatch Listへ映画を追加する。"""

    db = get_db()

    db.execute(
        """
        INSERT INTO watch_list (
            user_id,
            title,
            poster_path,
            release_date
        )
        VALUES (%s, %s, %s, %s)
        """,
        (
            user_id,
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

