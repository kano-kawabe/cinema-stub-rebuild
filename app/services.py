import random

from concurrent.futures import ThreadPoolExecutor

import requests

import re

import unicodedata

from datetime import datetime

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
    "tmdb_id": movie.get("id"),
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


def get_tmdb_movie_details(movie_id, token):
    """TMDBから統計に使う映画情報を取得する。"""

    if movie_id is None or not token:
        return None

    headers = {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }
    params = {
        "language": "ja-JP",
        "append_to_response": "credits",
    }

    try:
        response = requests.get(
            f"{TMDB_MOVIE_URL}/{movie_id}",
            headers=headers,
            params=params,
            timeout=10,
        )
        response.raise_for_status()
        movie = response.json()
    except (requests.RequestException, ValueError):
        return None

    genres = [
        genre["name"].strip()
        for genre in movie.get("genres", [])
        if isinstance(genre, dict)
        and isinstance(genre.get("name"), str)
        and genre["name"].strip()
    ]

    cast_ids = []
    cast_names = []
    seen_cast_ids = set()
    cast_members = (movie.get("credits") or {}).get("cast", [])

    if not isinstance(cast_members, list):
        cast_members = []

    for cast_member in sorted(
        cast_members,
        key=lambda member: (
            member.get("order", 10_000)
            if isinstance(member, dict)
            and isinstance(member.get("order"), int)
            else 10_000
        ),
    ):
        if not isinstance(cast_member, dict):
            continue

        cast_id = cast_member.get("id")
        cast_name = cast_member.get("name")

        if (
            not isinstance(cast_id, int)
            or cast_id in seen_cast_ids
            or not isinstance(cast_name, str)
            or not cast_name.strip()
        ):
            continue

        seen_cast_ids.add(cast_id)
        cast_ids.append(cast_id)
        cast_names.append(cast_name.strip())

        if len(cast_ids) == 5:
            break

    return {
        "tmdb_id": movie.get("id"),
        "runtime_minutes": movie.get("runtime"),
        "genres": genres,
        "cast_ids": cast_ids,
        "cast_names": cast_names,
    }


def find_tmdb_movie_metadata(
    title,
    release_date,
    token,
):
    """保存済みのタイトルと公開日から同じTMDB作品を探す。"""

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

    try:
        response = requests.get(
            TMDB_SEARCH_URL,
            headers=headers,
            params=params,
            timeout=10,
        )
        response.raise_for_status()
        candidates = response.json().get("results", [])
    except (requests.RequestException, ValueError):
        return None

    normalized_title = normalize_movie_title(title)
    title_matches = [
        candidate
        for candidate in candidates
        if normalized_title
        in {
            normalize_movie_title(candidate.get("title", "")),
            normalize_movie_title(
                candidate.get("original_title", "")
            ),
        }
    ]

    if release_date:
        exact_matches = [
            candidate
            for candidate in title_matches
            if candidate.get("release_date") == release_date
        ]

        if len(exact_matches) != 1:
            return None

        selected_movie = exact_matches[0]
    else:
        if len(title_matches) != 1:
            return None

        selected_movie = title_matches[0]

    return get_tmdb_movie_details(
        selected_movie.get("id"),
        token,
    )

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


def search_tmdb_suggestions(title, token, limit=8):
    """TMDBから入力補完用の軽量な映画候補を取得する。"""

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
            timeout=6,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
    except (requests.RequestException, ValueError) as error:
        raise MovieSearchError(
            "Movie search could not be completed."
        ) from error

    normalized_query = normalize_movie_title(title)
    matching_results = []

    for movie in results:
        localized_title = normalize_movie_title(
            movie.get("title", "")
        )
        original_title = normalize_movie_title(
            movie.get("original_title", "")
        )

        if (
            normalized_query in localized_title
            or normalized_query in original_title
        ):
            matching_results.append(movie)

    matching_results.sort(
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

    safe_limit = max(1, min(int(limit), 8))

    return [
        {
            "title": movie.get("title"),
            "original_title": movie.get("original_title"),
            "poster_path": movie.get("poster_path"),
            "release_date": movie.get("release_date"),
            "tmdb_id": movie.get("id"),
        }
        for movie in matching_results[:safe_limit]
    ]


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
        movie_details = list(
            executor.map(
                lambda movie: get_tmdb_movie_details(
                    movie.get("id"),
                    token,
                ),
                selected_movies,
            )
        )

    movies = []

    for movie, details in zip(selected_movies, movie_details):
        details = details or {}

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
                "genres": [
                    genre_map[genre_id]
                    for genre_id in movie.get("genre_ids", [])
                    if genre_id in genre_map
                ],
                "runtime": details.get("runtime_minutes"),
                "cast_ids": details.get("cast_ids", []),
                "cast_names": details.get("cast_names", []),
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
    tmdb_id=None,
    runtime_minutes=None,
    genres=None,
    cast_ids=None,
    cast_names=None,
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
            release_date,
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s
        )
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
            tmdb_id,
            runtime_minutes,
            genres or [],
            cast_ids or [],
            cast_names or [],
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
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names,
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
    tmdb_id=None,
):
    """同じ作品をCollectionへ登録済みの回数を返す。"""

    normalized_title = normalize_movie_title(title)

    if not normalized_title:
        return 0

    watch_count = 0

    for movie in get_movies(user_id):
        if tmdb_id is not None and movie["tmdb_id"] is not None:
            if movie["tmdb_id"] == tmdb_id:
                watch_count += 1

            continue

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


def group_movie_watches(movie_rows):
    """同じ作品の鑑賞記録を、新しい鑑賞を先頭にまとめる。"""

    groups = []

    for movie in movie_rows:
        normalized_title = normalize_movie_title(movie["title"])
        release_date = movie["release_date"]
        tmdb_id = movie["tmdb_id"]
        matched_group = None

        for group in groups:
            same_tmdb_movie = (
                tmdb_id is not None
                and tmdb_id in group["tmdb_ids"]
            )
            release_dates_match = (
                not release_date
                or not group["release_dates"]
                or release_date in group["release_dates"]
            )
            same_legacy_movie = (
                normalized_title == group["normalized_title"]
                and release_dates_match
            )

            if same_tmdb_movie or same_legacy_movie:
                matched_group = group
                break

        if matched_group is None:
            matched_group = {
                "normalized_title": normalized_title,
                "release_dates": set(),
                "tmdb_ids": set(),
                "movies": [],
            }
            groups.append(matched_group)

        if release_date:
            matched_group["release_dates"].add(release_date)

        if tmdb_id is not None:
            matched_group["tmdb_ids"].add(tmdb_id)

        matched_group["movies"].append(movie)

    return [group["movies"] for group in groups]


def build_viewing_stats(movie_rows, selected_year):
    """鑑賞記録から月別・年別の本数グラフ用データを作る。"""

    month_labels = (
        "JAN",
        "FEB",
        "MAR",
        "APR",
        "MAY",
        "JUN",
        "JUL",
        "AUG",
        "SEP",
        "OCT",
        "NOV",
        "DEC",
    )
    valid_watch_records = []

    for movie in movie_rows:
        try:
            watched_on = datetime.strptime(
                movie["watch_date"],
                "%Y-%m-%d",
            ).date()
        except (TypeError, ValueError):
            continue

        valid_watch_records.append((movie, watched_on))

    watch_dates = [
        watched_on
        for _, watched_on in valid_watch_records
    ]

    yearly_totals = {}
    genre_totals = {}
    face_totals = {}
    metadata_missing_count = 0
    cast_metadata_missing_count = 0

    for movie, watched_on in valid_watch_records:
        yearly_totals[watched_on.year] = (
            yearly_totals.get(watched_on.year, 0) + 1
        )

        genres = movie.get("genres") or []

        if not genres:
            metadata_missing_count += 1
        else:
            for genre in set(genres):
                if not isinstance(genre, str) or not genre.strip():
                    continue

                genre_name = genre.strip()
                genre_totals[genre_name] = (
                    genre_totals.get(genre_name, 0) + 1
                )

        cast_ids = movie.get("cast_ids") or []
        cast_names = movie.get("cast_names") or []

        if not cast_names:
            cast_metadata_missing_count += 1
            continue

        tmdb_id = movie.get("tmdb_id")
        film_key = (
            ("tmdb", tmdb_id)
            if tmdb_id is not None
            else (
                "title",
                normalize_movie_title(movie.get("title", "")),
                movie.get("release_date") or "",
            )
        )
        seen_faces = set()

        for index, cast_name in enumerate(cast_names[:5]):
            if not isinstance(cast_name, str) or not cast_name.strip():
                continue

            cast_id = (
                cast_ids[index]
                if index < len(cast_ids)
                and isinstance(cast_ids[index], int)
                else None
            )
            face_key = (
                ("tmdb", cast_id)
                if cast_id is not None
                else (
                    "name",
                    normalize_movie_title(cast_name),
                )
            )

            if face_key in seen_faces:
                continue

            seen_faces.add(face_key)
            face = face_totals.setdefault(
                face_key,
                {
                    "name": cast_name.strip(),
                    "viewing_count": 0,
                    "films": set(),
                },
            )
            face["viewing_count"] += 1
            face["films"].add(film_key)

    available_years = sorted(
        set(yearly_totals) | {selected_year}
    )
    selected_year_index = available_years.index(selected_year)
    previous_year = (
        available_years[selected_year_index - 1]
        if selected_year_index > 0
        else None
    )
    next_year = (
        available_years[selected_year_index + 1]
        if selected_year_index < len(available_years) - 1
        else None
    )

    monthly_totals = [0] * 12

    for watched_on in watch_dates:
        if watched_on.year == selected_year:
            monthly_totals[watched_on.month - 1] += 1

    monthly_max = max(monthly_totals, default=0)
    yearly_max = max(yearly_totals.values(), default=0)
    genre_max = max(genre_totals.values(), default=0)

    def bar_height(count, maximum):
        if count <= 0 or maximum <= 0:
            return 0

        return max(8, round((count / maximum) * 100))

    monthly_counts = [
        {
            "month": month_number,
            "label": month_labels[month_number - 1],
            "count": count,
            "height": bar_height(count, monthly_max),
        }
        for month_number, count in enumerate(
            monthly_totals,
            start=1,
        )
    ]
    annual_counts = [
        {
            "year": year,
            "count": yearly_totals.get(year, 0),
            "height": bar_height(
                yearly_totals.get(year, 0),
                yearly_max,
            ),
        }
        for year in available_years
    ]
    genre_counts = [
        {
            "genre": genre,
            "count": count,
            "width": bar_height(count, genre_max),
        }
        for genre, count in sorted(
            genre_totals.items(),
            key=lambda item: (-item[1], item[0]),
        )[:8]
    ]
    frequent_faces = [
        {
            "name": face["name"],
            "viewing_count": face["viewing_count"],
            "film_count": len(face["films"]),
        }
        for face in sorted(
            face_totals.values(),
            key=lambda face: (
                -face["viewing_count"],
                -len(face["films"]),
                face["name"].casefold(),
            ),
        )[:8]
    ]

    busiest_month_count = monthly_max
    busiest_month = None

    if busiest_month_count > 0:
        busiest_month_index = monthly_totals.index(
            busiest_month_count
        )
        busiest_month = month_labels[busiest_month_index]

    return {
        "selected_year": selected_year,
        "selected_year_count": sum(monthly_totals),
        "all_time_count": len(watch_dates),
        "busiest_month": busiest_month,
        "busiest_month_count": busiest_month_count,
        "previous_year": previous_year,
        "next_year": next_year,
        "monthly_counts": monthly_counts,
        "annual_counts": annual_counts,
        "genre_counts": genre_counts,
        "frequent_faces": frequent_faces,
        "metadata_missing_count": metadata_missing_count,
        "cast_metadata_missing_count": cast_metadata_missing_count,
        "metadata_complete_count": (
            len(watch_dates) - metadata_missing_count
        ),
    }


def get_annual_best(user_id, selected_year):
    """指定した年の年間ベストを順位順で取得する。"""

    db = get_db()

    return db.execute(
        """
        SELECT
            annual_best.rank_position,
            movies.id,
            movies.title,
            movies.watch_date,
            movies.rating,
            movies.poster_path,
            movies.release_date
        FROM annual_best
        JOIN movies
            ON movies.id = annual_best.movie_id
        WHERE annual_best.user_id = %s
          AND annual_best.best_year = %s
          AND annual_best.rank_position <= 5
          AND movies.user_id = %s
        ORDER BY annual_best.rank_position
        """,
        (
            user_id,
            selected_year,
            user_id,
        ),
    ).fetchall()


def get_annual_best_candidates(
    movie_rows,
    selected_year,
    preferred_movie_ids=None,
):
    """指定した年に観た作品を、同一作品をまとめて返す。"""

    preferred_movie_ids = set(preferred_movie_ids or [])
    movies_in_year = []

    for movie in movie_rows:
        try:
            watched_on = datetime.strptime(
                movie["watch_date"],
                "%Y-%m-%d",
            ).date()
        except (TypeError, ValueError):
            continue

        if watched_on.year == selected_year:
            movies_in_year.append(movie)

    candidates = []

    for movie_group in group_movie_watches(movies_in_year):
        preferred_movie = next(
            (
                movie
                for movie in movie_group
                if movie["id"] in preferred_movie_ids
            ),
            None,
        )
        candidates.append(preferred_movie or movie_group[0])

    return sorted(
        candidates,
        key=lambda movie: (
            movie["title"].casefold(),
            movie["watch_date"],
        ),
    )


def save_annual_best(user_id, selected_year, movie_ids):
    """指定した年の年間ベストを、渡された順番で保存する。"""

    if len(movie_ids) > 5 or len(movie_ids) != len(set(movie_ids)):
        raise ValueError("Annual best must contain up to 5 unique movies.")

    db = get_db()

    if movie_ids:
        owned_movies = db.execute(
            """
            SELECT
                id,
                title,
                watch_date,
                release_date,
                tmdb_id
            FROM movies
            WHERE user_id = %s
              AND id = ANY(%s)
            """,
            (
                user_id,
                movie_ids,
            ),
        ).fetchall()

        valid_ids = set()

        for movie in owned_movies:
            try:
                watched_on = datetime.strptime(
                    movie["watch_date"],
                    "%Y-%m-%d",
                ).date()
            except (TypeError, ValueError):
                continue

            if watched_on.year == selected_year:
                valid_ids.add(movie["id"])

        if valid_ids != set(movie_ids):
            raise ValueError("Annual best includes an invalid movie.")

        if len(group_movie_watches(owned_movies)) != len(movie_ids):
            raise ValueError("Annual best includes the same film twice.")

    db.execute(
        """
        DELETE FROM annual_best
        WHERE user_id = %s
          AND best_year = %s
        """,
        (
            user_id,
            selected_year,
        ),
    )

    for rank_position, movie_id in enumerate(movie_ids, start=1):
        db.execute(
            """
            INSERT INTO annual_best (
                user_id,
                best_year,
                rank_position,
                movie_id
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                user_id,
                selected_year,
                rank_position,
                movie_id,
            ),
        )

    db.commit()


def sync_missing_movie_metadata(user_id, token):
    """既存のCollectionへ上映時間・ジャンル・主要キャストを補完する。"""

    if not token:
        return 0, 0

    db = get_db()
    missing_rows = db.execute(
        """
        SELECT id, title, release_date, tmdb_id
        FROM movies
        WHERE user_id = %s
          AND (
              tmdb_id IS NULL
              OR COALESCE(cardinality(genres), 0) = 0
              OR COALESCE(cardinality(cast_names), 0) = 0
          )
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()

    grouped_rows = {}

    for movie in missing_rows:
        if movie["tmdb_id"] is not None:
            key = ("tmdb", movie["tmdb_id"])
        else:
            key = (
                "title",
                normalize_movie_title(movie["title"]),
                movie["release_date"] or "",
            )

        grouped_rows.setdefault(key, []).append(movie)

    def fetch_group(item):
        key, movies = item
        example = movies[0]

        if example["tmdb_id"] is not None:
            metadata = get_tmdb_movie_details(
                example["tmdb_id"],
                token,
            )
        else:
            metadata = find_tmdb_movie_metadata(
                title=example["title"],
                release_date=example["release_date"],
                token=token,
            )

        return key, metadata

    fetched_metadata = []

    if grouped_rows:
        with ThreadPoolExecutor(max_workers=5) as executor:
            fetched_metadata = list(
                executor.map(
                    fetch_group,
                    grouped_rows.items(),
                )
            )

    updated_count = 0
    skipped_count = 0

    for key, metadata in fetched_metadata:
        movies = grouped_rows[key]

        if (
            metadata is None
            or not metadata["genres"]
            or not metadata["cast_names"]
        ):
            skipped_count += len(movies)
            continue

        movie_ids = [movie["id"] for movie in movies]

        db.execute(
            """
            UPDATE movies
            SET
                tmdb_id = %s,
                runtime_minutes = COALESCE(
                    %s,
                    runtime_minutes
                ),
                genres = %s,
                cast_ids = %s,
                cast_names = %s
            WHERE user_id = %s
              AND id = ANY(%s)
            """,
            (
                metadata["tmdb_id"],
                metadata["runtime_minutes"],
                metadata["genres"],
                metadata["cast_ids"],
                metadata["cast_names"],
                user_id,
                movie_ids,
            ),
        )
        updated_count += len(movies)

    db.commit()

    return updated_count, skipped_count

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
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names,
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
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names,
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
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names,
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
    tmdb_id=None,
    runtime_minutes=None,
    genres=None,
    cast_ids=None,
    cast_names=None,
):
    """ログイン中のユーザーのWatch Listへ映画を追加する。"""

    db = get_db()

    db.execute(
        """
        INSERT INTO watch_list (
            user_id,
            title,
            poster_path,
            release_date,
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            user_id,
            title,
            poster_path,
            release_date,
            tmdb_id,
            runtime_minutes,
            genres or [],
            cast_ids or [],
            cast_names or [],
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

