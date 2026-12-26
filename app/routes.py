import json
import random

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    current_app,
    jsonify,
    session,
    g,
)

from functools import wraps
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)
from datetime import date, datetime, timezone

from app.achievement_catalog import (
    DOUBLE_FEATURE_ACHIEVEMENT,
    FAN_FAVORITE_ACHIEVEMENT,
    FIVE_STAR_CLUB_ACHIEVEMENT,
    build_achievement_stamps,
)

from app.services import (
    delete_movie_by_id,
    delete_watch_movie_by_id,
    get_movie_by_id,
    get_movies,
    get_watch_list,
    save_movie,
    update_movie,
    save_watch_movie,
    get_watch_movie_by_id,
    toggle_favorite,
    search_movies, 
    search_tmdb_movies,
    search_tmdb_suggestions,
    unlock_new_achievements,
    get_unlocked_achievements,
    unlock_special_achievement,
    count_movie_watches,
    get_unlocked_special_achievements,
    group_movie_watches,
    build_viewing_stats,
    get_annual_best,
    get_annual_best_candidates,
    save_annual_best,
    sync_missing_movie_metadata,
    sync_double_feature_achievement,
    sync_five_star_club_achievement,
    sync_fan_favorite_achievement,
    MovieSearchError,
)
from app.time_utils import (
    JAPAN_TIMEZONE,
    now_in_japan,
    today_in_japan,
)

def create_barcode(ticket_number):
    generator = random.Random(str(ticket_number))

    barcode = []

    for _ in range(46):
        value = generator.random()

        if value < 0.18:
            barcode.append("gap")
        elif value < 0.62:
            barcode.append("thin")
        else:
            barcode.append("thick")

    return barcode


def parse_candidate_genres(raw_genres):
    """候補画面から送られたジャンルを安全な文字列配列にする。"""

    if not raw_genres:
        return []

    try:
        genres = json.loads(raw_genres)
    except (TypeError, ValueError):
        return []

    if not isinstance(genres, list):
        return []

    return [
        genre.strip()
        for genre in genres
        if isinstance(genre, str) and genre.strip()
    ]


def parse_candidate_cast(raw_cast_ids, raw_cast_names):
    """候補画面から送られた主要キャストを安全な配列にする。"""

    try:
        cast_ids = json.loads(raw_cast_ids or "[]")
        cast_names = json.loads(raw_cast_names or "[]")
    except (TypeError, ValueError):
        return [], []

    if not isinstance(cast_ids, list) or not isinstance(cast_names, list):
        return [], []

    safe_cast_ids = []
    safe_cast_names = []
    seen_cast_ids = set()

    for cast_id, cast_name in zip(cast_ids, cast_names):
        if (
            not isinstance(cast_id, int)
            or cast_id in seen_cast_ids
            or not isinstance(cast_name, str)
            or not cast_name.strip()
        ):
            continue

        seen_cast_ids.add(cast_id)
        safe_cast_ids.append(cast_id)
        safe_cast_names.append(cast_name.strip())

        if len(safe_cast_ids) == 5:
            break

    return safe_cast_ids, safe_cast_names

main = Blueprint("main", __name__)

@main.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
        return

    from app.db import get_db

    g.user = get_db().execute(
        """
        SELECT id, username
        FROM users
        WHERE id = %s
        """,
        (user_id,),
    ).fetchone()

def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("main.login"))

        return view(**kwargs)

    return wrapped_view


def is_demo_user():
    return (
        g.user is not None
        and g.user["username"]
        == current_app.config["DEMO_USERNAME"]
    )


def is_demo_read_only():
    return (
        is_demo_user()
        and current_app.config["DEMO_READ_ONLY"]
    )


def reject_demo_write(endpoint, **url_values):
    """Redirect shared demo users before a persistent write."""

    if not is_demo_read_only():
        return None

    flash("Demo account is read-only.", "error")

    return redirect(url_for(endpoint, **url_values))

@main.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        attempt_key = username.casefold()

        from app.db import get_db

        db = get_db()
        attempt = db.execute(
            """
            SELECT failed_count, locked_until
            FROM login_attempts
            WHERE username = %s
            """,
            (attempt_key,),
        ).fetchone()

        if attempt is not None and attempt["locked_until"] is not None:
            if attempt["locked_until"] > datetime.now(timezone.utc):
                flash(
                    "Too many failed attempts. Try again later.",
                    "error",
                )
                return render_template("login.html")

            db.execute(
                """
                DELETE FROM login_attempts
                WHERE username = %s
                """,
                (attempt_key,),
            )
            db.commit()

        user = db.execute(
            """
            SELECT id, username, password_hash
            FROM users
            WHERE username = %s
            """,
            (username,),
        ).fetchone()

        error = None

        if user is None:
            error = "Username or password is incorrect."
        elif not check_password_hash(
            user["password_hash"],
            password,
        ):
            error = "Username or password is incorrect."

        if error is None:
            db.execute(
                """
                DELETE FROM login_attempts
                WHERE username = %s
                """,
                (attempt_key,),
            )
            db.commit()
            session.clear()
            session["user_id"] = user["id"]

            return redirect(url_for("main.index"))

        failed_attempt = db.execute(
            """
            INSERT INTO login_attempts (
                username,
                failed_count,
                locked_until,
                updated_at
            )
            VALUES (%s, 1, NULL, CURRENT_TIMESTAMP)
            ON CONFLICT (username) DO UPDATE SET
                failed_count =
                    login_attempts.failed_count + 1,
                locked_until = CASE
                    WHEN login_attempts.failed_count + 1 >= 5
                    THEN CURRENT_TIMESTAMP
                        + INTERVAL '15 minutes'
                    ELSE NULL
                END,
                updated_at = CURRENT_TIMESTAMP
            RETURNING failed_count
            """,
            (attempt_key,),
        ).fetchone()
        db.commit()

        if failed_attempt["failed_count"] >= 5:
            error = "Too many failed attempts. Try again later."

        flash(error, "error")

    return render_template("login.html")


@main.route("/demo-login", methods=("POST",))
def demo_login():
    if not current_app.config["DEMO_MODE"]:
        return redirect(url_for("main.login"))

    from app.db import get_db

    user = get_db().execute(
        """
        SELECT id
        FROM users
        WHERE username = %s
        """,
        (current_app.config["DEMO_USERNAME"],),
    ).fetchone()

    if user is None:
        flash("Demo account is not available.", "error")
        return redirect(url_for("main.login"))

    session.clear()
    session["user_id"] = user["id"]

    if current_app.config["DEMO_READ_ONLY"]:
        flash("Read-only demo screening started.", "success")
    else:
        flash("Demo screening started.", "success")

    return redirect(url_for("main.index"))


@main.route("/logout", methods=("POST",))
def logout():
    session.clear()

    flash("Logged out.", "success")

    return redirect(url_for("main.login"))

@main.route("/movies/autocomplete")
@login_required
def autocomplete_movies():
    keyword = request.args.get("q", "").strip()

    if len(keyword) < 2:
        return jsonify([])

    try:
        movies = search_tmdb_suggestions(
            title=keyword,
            token=current_app.config["TMDB_TOKEN"],
        )
    except MovieSearchError:
        return jsonify(
            {
                "error": (
                    "Movie search could not be completed."
                )
            }
        ), 503

    return jsonify(movies[:8])


def save_collection_movie_and_redirect(
    *,
    title,
    watch_date,
    viewing_method,
    rating,
    memory,
    poster_path=None,
    release_date=None,
    tmdb_id=None,
    runtime_minutes=None,
    genres=None,
    cast_ids=None,
    cast_names=None,
):
    """映画を保存し、通常のCollection画面へ移動する。"""

    previous_watch_count = count_movie_watches(
        user_id=g.user["id"],
        title=title,
        release_date=release_date,
        tmdb_id=tmdb_id,
    )

    new_movie_id = save_movie(
        user_id=g.user["id"],
        title=title,
        watch_date=watch_date,
        viewing_method=viewing_method,
        rating=int(rating),
        memory=memory,
        poster_path=poster_path,
        release_date=release_date,
        tmdb_id=tmdb_id,
        runtime_minutes=runtime_minutes,
        genres=genres,
        cast_ids=cast_ids,
        cast_names=cast_names,
    )

    new_achievements = unlock_new_achievements(
        g.user["id"]
    )

    new_five_star_club = (
        sync_five_star_club_achievement(
            g.user["id"]
        )
    )

    flash("Added to Collection.", "success")

    collection_params = {
        "issued": new_movie_id,
    }

    if new_achievements:
        collection_params["achievement"] = (
            new_achievements[-1]
        )

    if new_five_star_club:
        collection_params["special_achievement"] = (
            FIVE_STAR_CLUB_ACHIEVEMENT
        )

    if previous_watch_count == 1:
        unlock_special_achievement(
            g.user["id"],
            DOUBLE_FEATURE_ACHIEVEMENT,
        )

        collection_params["double_feature"] = (
            new_movie_id
        )

    return redirect(
        url_for(
            "main.collection",
            **collection_params,
        )
    )

@main.route("/", methods=("GET", "POST"))
@login_required
def index():
    if request.method == "POST":
        title = request.form["title"].strip()
        watch_date = request.form["watch_date"]
        viewing_method = request.form.get(
            "viewing_method",
            "theater",
        )
        rating = request.form["rating"]
        memory = request.form["memory"].strip()

        error = validate_movie_form(
            title=title,
            watch_date=watch_date,
            viewing_method=viewing_method,
            rating=rating,
        )

        if error is not None:
            flash(error, "error")
        else:
            search_error = False

            try:
                movies = search_tmdb_movies(
                    title=title,
                    token=current_app.config["TMDB_TOKEN"],
                )
            except MovieSearchError:
                movies = []
                search_error = True

            if not search_error and len(movies) == 1:
                demo_redirect = reject_demo_write("main.index")

                if demo_redirect is not None:
                    return demo_redirect

                selected_movie = movies[0]

                return save_collection_movie_and_redirect(
                    title=selected_movie.get("title") or title,
                    watch_date=watch_date,
                    viewing_method=viewing_method,
                    rating=rating,
                    memory=memory,
                    poster_path=selected_movie.get("poster_path"),
                    release_date=selected_movie.get("release_date"),
                    tmdb_id=selected_movie.get("tmdb_id"),
                    runtime_minutes=selected_movie.get("runtime"),
                    genres=selected_movie.get("genres", []),
                    cast_ids=selected_movie.get("cast_ids", []),
                    cast_names=selected_movie.get("cast_names", []),
                )

            return render_template(
                "movie_candidates.html",
                movies=movies,
                search_error=search_error,
                search_query=title,
                form_data={
                    "watch_date": watch_date,
                    "viewing_method": viewing_method,
                    "rating": rating,
                    "memory": memory,
                },
            )

    movies = get_movies(g.user["id"])
    today = now_in_japan()

    return render_template(
        "issue.html",
        movies=movies,
        today=today,
    )

@main.route("/movies/from-candidate", methods=("POST",))
@login_required
def create_movie_from_candidate():
    demo_redirect = reject_demo_write("main.index")

    if demo_redirect is not None:
        return demo_redirect

    title = request.form["title"].strip()
    poster_path = request.form.get("poster_path", "").strip() or None
    release_date = request.form.get("release_date", "").strip() or None
    tmdb_id = request.form.get("tmdb_id", type=int)
    runtime_minutes = request.form.get("runtime_minutes", type=int)
    genres = parse_candidate_genres(
        request.form.get("genres", "")
    )
    cast_ids, cast_names = parse_candidate_cast(
        request.form.get("cast_ids", ""),
        request.form.get("cast_names", ""),
    )
    watch_date = request.form["watch_date"]
    viewing_method = request.form.get(
        "viewing_method",
        "theater",
    )
    rating = request.form["rating"]
    memory = request.form["memory"].strip()

    error = validate_movie_form(
        title=title,
        watch_date=watch_date,
        viewing_method=viewing_method,
        rating=rating,
    )

    if error is not None:
        flash(error, "error")
        return redirect(url_for("main.index"))

    return save_collection_movie_and_redirect(
        title=title,
        watch_date=watch_date,
        viewing_method=viewing_method,
        rating=rating,
        memory=memory,
        poster_path=poster_path,
        release_date=release_date,
        tmdb_id=tmdb_id,
        runtime_minutes=runtime_minutes,
        genres=genres,
        cast_ids=cast_ids,
        cast_names=cast_names,
    )

def validate_movie_form(
    title,
    watch_date,
    rating,
    viewing_method="theater",
):
    """映画登録フォームの入力内容を確認する。"""

    if not title:
        return "Enter a movie title."

    if not watch_date:
        return "Enter a watch date."

    try:
        watched_on = datetime.strptime(
            watch_date,
            "%Y-%m-%d",
        ).date()
    except ValueError:
        return "Enter a valid watch date."

    if watched_on > today_in_japan():
        return "Watch date cannot be in the future."

    if viewing_method not in {
        "theater",
        "streaming",
    }:
        return "Choose where you watched the movie."

    if not rating:
        return "Select a rating."

    try:
        rating_number = int(rating)
    except ValueError:
        return "Enter a valid rating."

    if rating_number not in range(1, 6):
        return "Rating must be between 1 and 5."

    return None

@main.route("/collection")
@login_required
def collection():
    keyword = request.args.get("keyword", "").strip()
    page = request.args.get("page", 1, type=int)

    all_movie_rows = get_movies(g.user["id"])

    today = today_in_japan()

    anniversary_movies = []

    for movie_row in all_movie_rows:
        try:
            watched_on = datetime.strptime(
                movie_row["watch_date"],
                "%Y-%m-%d",
            ).date()
        except (TypeError, ValueError):
            continue

        years_ago = today.year - watched_on.year

        if (
            years_ago > 0
            and watched_on.month == today.month
            and watched_on.day == today.day
        ):
            anniversary_movie = dict(movie_row)
            anniversary_movie["years_ago"] = years_ago

            anniversary_movies.append(
                anniversary_movie
            )

    if keyword:
        movie_rows = search_movies(
            keyword,
            g.user["id"],
        )
    else:
        movie_rows = all_movie_rows

    grouped_movie_rows = group_movie_watches(movie_rows)

    per_page = 10
    total_movies = len(grouped_movie_rows)
    total_pages = max(
        1,
        (total_movies + per_page - 1) // per_page,
    )

    page = max(1, min(page, total_pages))

    start_index = (page - 1) * per_page
    end_index = start_index + per_page

    page_movie_groups = grouped_movie_rows[
        start_index:end_index
    ]

    movies = []

    for movie_group_rows in page_movie_groups:
        movie_group = []

        for movie_row in movie_group_rows:
            movie = dict(movie_row)
            movie["barcode"] = create_barcode(
                movie["ticket_number"]
            )
            movie_group.append(movie)

        movies.append(movie_group)

    return render_template(
        "collection.html",
        movies=movies,
        keyword=keyword,
        page=page,
        total_pages=total_pages,
        total_movies=total_movies,
        anniversary_movies=anniversary_movies,
    )

@main.route("/achievements")
@login_required
def achievements():
    user_id = g.user["id"]
    active_view = request.args.get("view", "stamps")
    legacy_book_view = request.args.get("book")

    if active_view in {"faces", "best"} or legacy_book_view == "best":
        active_view = "stats"
    elif active_view not in {"stamps", "stats"}:
        active_view = "stamps"

    current_year = now_in_japan().year
    requested_year = request.args.get(
        "year",
        type=int,
    )
    selected_year = (
        requested_year
        if requested_year is not None
        and 1900 <= requested_year <= 2100
        else current_year
    )

    if not is_demo_read_only():
        # 機能追加前に達成していたDOUBLE FEATUREも補完する
        sync_double_feature_achievement(user_id)
        # 機能追加前の⭐5作品も数えて補完する
        sync_five_star_club_achievement(user_id)
        sync_fan_favorite_achievement(user_id)

    unlocked_milestones = get_unlocked_achievements(
        user_id
    )
    unlocked_special = (
        get_unlocked_special_achievements(user_id)
    )

    stamps = build_achievement_stamps(
        unlocked_milestones,
        unlocked_special,
    )
    movie_rows = get_movies(user_id)
    stats = build_viewing_stats(
        movie_rows,
        selected_year,
    )
    annual_best = get_annual_best(
        user_id,
        selected_year,
    )
    annual_best_candidates = get_annual_best_candidates(
        movie_rows,
        selected_year,
        [movie["id"] for movie in annual_best],
    )

    return render_template(
        "achievements.html",
        stamps=stamps,
        active_view=active_view,
        stats=stats,
        annual_best=annual_best,
        annual_best_candidates=annual_best_candidates,
    )


@main.route("/achievements/year-best", methods=("POST",))
@login_required
def update_annual_best():
    selected_year = request.form.get("year", type=int)
    current_year = now_in_japan().year

    if (
        selected_year is None
        or not 1900 <= selected_year <= 2100
    ):
        selected_year = current_year

    demo_redirect = reject_demo_write(
        "main.achievements",
        view="stats",
        year=selected_year,
    )

    if demo_redirect is not None:
        return demo_redirect

    raw_movie_ids = request.form.getlist("movie_ids")
    raw_best_movie_id = request.form.get("best_movie_id")

    try:
        if raw_best_movie_id:
            best_movie_id = int(raw_best_movie_id)
            existing_best = get_annual_best(
                g.user["id"],
                selected_year,
            )
            # MY BEST FILMを変えても、旧BEST 5の2位以下は消さない。
            preserved_ids = [
                movie["id"]
                for movie in existing_best[1:]
                if movie["id"] != best_movie_id
            ]
            movie_ids = [best_movie_id, *preserved_ids][:5]
        else:
            movie_ids = [
                int(movie_id)
                for movie_id in raw_movie_ids
                if movie_id
            ]
        save_annual_best(
            g.user["id"],
            selected_year,
            movie_ids,
        )
    except (TypeError, ValueError):
        flash("MY BEST FILM COULD NOT BE SAVED", "error")
    else:
        flash("MY BEST FILM SAVED", "success")

    return redirect(
        url_for(
            "main.achievements",
            view="stats",
            year=selected_year,
        )
    )


@main.route("/stats/sync-metadata", methods=("POST",))
@login_required
def sync_stats_metadata():
    requested_year = request.form.get("year", type=int)
    return_view = request.form.get("view", "stats")

    if return_view != "stats":
        return_view = "stats"
    current_year = now_in_japan().year
    selected_year = (
        requested_year
        if requested_year is not None
        and 1900 <= requested_year <= 2100
        else current_year
    )

    demo_redirect = reject_demo_write(
        "main.achievements",
        view=return_view,
        year=selected_year,
    )

    if demo_redirect is not None:
        return demo_redirect

    tmdb_token = current_app.config["TMDB_TOKEN"]

    if not tmdb_token:
        flash("FILM DATA SYNC IS NOT AVAILABLE", "error")
        return redirect(
            url_for(
                "main.achievements",
                view=return_view,
                year=selected_year,
            )
        )

    updated_count, skipped_count = (
        sync_missing_movie_metadata(
            g.user["id"],
            tmdb_token,
        )
    )

    if updated_count:
        message = f"FILM DATA SYNCED — {updated_count} TICKETS"

        if skipped_count:
            message += f" / {skipped_count} SKIPPED"

        flash(message, "success")
    elif skipped_count:
        flash(
            "NO FILM DATA UPDATED — TRY AGAIN OR CHECK TITLES",
            "error",
        )
    else:
        flash("FILM DATA IS ALREADY UP TO DATE", "success")

    return redirect(
        url_for(
            "main.achievements",
            view=return_view,
            year=selected_year,
        )
    )

@main.route("/watch-list", methods=("GET", "POST"))
@login_required
def watch_list():
    if request.method == "POST":
        title = request.form["title"].strip()

        if not title:
            flash("Enter a movie title.", "error")
        else:
            search_error = False

            try:
                movies = search_tmdb_movies(
                    title=title,
                    token=current_app.config["TMDB_TOKEN"],
                )
            except MovieSearchError:
                movies = []
                search_error = True

            return render_template(
                "movie_candidates.html",
                movies=movies,
                search_error=search_error,
                search_query=title,
                candidate_mode="watch_list",
                form_data={
                    "watch_date": "",
                    "viewing_method": "theater",
                    "rating": "",
                    "memory": "",
                },
            )

    movies = get_watch_list(g.user["id"])

    today = today_in_japan()
    pickable_movie_ids = set()

    for movie in movies:
        try:
            release_date = datetime.strptime(
                movie["release_date"],
                "%Y-%m-%d",
            ).date()
        except (TypeError, ValueError):
            continue

        if release_date <= today:
            pickable_movie_ids.add(movie["id"])

    return render_template(
        "watch_list.html",
        movies=movies,
        pickable_movie_ids=pickable_movie_ids,
    )

@main.route("/watch-list/from-candidate", methods=("POST",))
@login_required
def create_watch_movie_from_candidate():
    demo_redirect = reject_demo_write("main.watch_list")

    if demo_redirect is not None:
        return demo_redirect

    title = request.form["title"].strip()
    poster_path = request.form.get("poster_path", "").strip() or None
    release_date = request.form.get("release_date", "").strip() or None
    tmdb_id = request.form.get("tmdb_id", type=int)
    runtime_minutes = request.form.get("runtime_minutes", type=int)
    genres = parse_candidate_genres(
        request.form.get("genres", "")
    )
    cast_ids, cast_names = parse_candidate_cast(
        request.form.get("cast_ids", ""),
        request.form.get("cast_names", ""),
    )

    if not title:
        flash("Enter a movie title.", "error")
        return redirect(url_for("main.watch_list"))

    added = save_watch_movie(
        user_id=g.user["id"],
        title=title,
        poster_path=poster_path,
        release_date=release_date,
        tmdb_id=tmdb_id,
        runtime_minutes=runtime_minutes,
        genres=genres,
        cast_ids=cast_ids,
        cast_names=cast_names,
    )

    if added is False:
        flash("Already in Watch List.", "error")
        return redirect(url_for("main.watch_list"))

    flash("Added to Watch List.", "success")

    return redirect(
        url_for(
            "main.watch_list",
            added="1",
        )
    )

@main.route(
    "/watch-list/<int:movie_id>/watched",
    methods=("GET", "POST"),
)
@login_required
def watch_to_collection(movie_id):
    watch_movie = get_watch_movie_by_id(
        movie_id,
        g.user["id"],
    )

    if watch_movie is None:
        flash("Movie not found in Watch List.", "error")
        return redirect(url_for("main.watch_list"))

    movie = {
        "title": watch_movie["title"],
        "poster_path": watch_movie["poster_path"],
        "release_date": watch_movie["release_date"],
        "tmdb_id": watch_movie["tmdb_id"],
        "runtime_minutes": watch_movie["runtime_minutes"],
        "genres": watch_movie["genres"],
        "cast_ids": watch_movie["cast_ids"],
        "cast_names": watch_movie["cast_names"],
        "watch_date": now_in_japan().strftime("%Y-%m-%d"),
        "viewing_method": "theater",
        "rating": "",
        "memory": "",
    }

    if request.method == "POST":
        demo_redirect = reject_demo_write("main.watch_list")

        if demo_redirect is not None:
            return demo_redirect

        title = request.form["title"].strip()
        watch_date = request.form["watch_date"]
        viewing_method = request.form.get(
            "viewing_method",
            "theater",
        )
        rating = request.form["rating"]
        memory = request.form["memory"].strip()

        error = validate_movie_form(
            title=title,
            watch_date=watch_date,
            viewing_method=viewing_method,
            rating=rating,
        )

        if error is not None:
            flash(error, "error")
        else:
            previous_watch_count = count_movie_watches(
                user_id=g.user["id"],
                title=title,
                release_date=movie["release_date"],
                tmdb_id=movie["tmdb_id"],
            )            
            
            new_movie_id = save_movie(
                user_id=g.user["id"],
                title=title,
                watch_date=watch_date,
                viewing_method=viewing_method,
                rating=int(rating),
                memory=memory,
                poster_path=movie["poster_path"],
                release_date=movie["release_date"],
                tmdb_id=movie["tmdb_id"],
                runtime_minutes=movie["runtime_minutes"],
                genres=movie["genres"],
                cast_ids=movie["cast_ids"],
                cast_names=movie["cast_names"],
            )
        
            new_achievements = unlock_new_achievements(
                g.user["id"]
            )

            new_five_star_club = (
                sync_five_star_club_achievement(
                    g.user["id"]
                )
            )

            delete_watch_movie_by_id(
                movie_id,
                g.user["id"],
            )

            flash("Added to Collection.", "success")

            collection_params = {
                "issued": new_movie_id,
            }

            if new_achievements:
                collection_params["achievement"] = (
                    new_achievements[-1]
                )

            if new_five_star_club:
                collection_params["special_achievement"] = (
                    FIVE_STAR_CLUB_ACHIEVEMENT
                )

            if previous_watch_count == 1:
                unlock_special_achievement(
                    g.user["id"],
                    DOUBLE_FEATURE_ACHIEVEMENT,
                )

                collection_params["double_feature"] = (
                    new_movie_id
                )

            return redirect(
                url_for(
                    "main.collection",
                    **collection_params,
                )
            )

    return render_template(
        "watch_to_collection.html",
        movie=movie,
    )

@main.route("/movies/<int:movie_id>/delete", methods=("POST",))
@login_required
def delete_movie(movie_id):
    if is_demo_user():
        flash(
            "Movies cannot be deleted from the demo account.",
            "error",
        )
        return redirect(url_for("main.collection"))

    delete_movie_by_id(
        movie_id,
        g.user["id"],
    )

    flash("Removed from Collection.", "success")

    return redirect(url_for("main.collection"))

@main.route(
    "/movies/<int:movie_id>/favorite",
    methods=("POST",),
)
@login_required
def toggle_movie_favorite(movie_id):
    demo_redirect = reject_demo_write("main.collection")

    if demo_redirect is not None:
        return demo_redirect

    favorite_added = toggle_favorite(
        movie_id,
        g.user["id"],
    )

    new_fan_favorite = False

    if favorite_added is True:
        new_fan_favorite = (
            sync_fan_favorite_achievement(
                g.user["id"]
            )
        )

    flash("Favorite updated.", "success")

    collection_params = {}

    if new_fan_favorite:
        collection_params["heart_rain"] = "1"

    return redirect(
        url_for(
            "main.collection",
            **collection_params,
        )
    )

@main.route("/watch-list/<int:movie_id>/delete", methods=("POST",))
@login_required
def delete_watch_list_movie(movie_id):
    if is_demo_user():
        flash(
            "Watch List items cannot be deleted from the demo account.",
            "error",
        )
        return redirect(url_for("main.watch_list"))

    delete_watch_movie_by_id(
        movie_id,
        g.user["id"],
    )

    flash("Removed from Watch List.", "success")

    return redirect(url_for("main.watch_list"))

@main.route("/movies/<int:movie_id>/edit", methods=("GET", "POST"))
@login_required
def edit_movie(movie_id):
    movie = get_movie_by_id(
        movie_id,
        g.user["id"],
    )

    if movie is None:
        flash("Movie not found.", "error")
        return redirect(url_for("main.collection"))

    if request.method == "POST":
        demo_redirect = reject_demo_write("main.collection")

        if demo_redirect is not None:
            return demo_redirect

        title = request.form["title"].strip()
        watch_date = request.form["watch_date"]
        viewing_method = request.form.get(
            "viewing_method",
            "theater",
        )
        rating = request.form["rating"]
        memory = request.form["memory"].strip()

        error = validate_movie_form(
            title=title,
            watch_date=watch_date,
            viewing_method=viewing_method,
            rating=rating,
        )

        if error is not None:
            flash(error, "error")
        else:
            update_movie(
                movie_id=movie_id,
                user_id=g.user["id"],
                title=title,
                watch_date=watch_date,
                viewing_method=viewing_method,
                rating=int(rating),
                memory=memory,
            )

            new_five_star_club = (
                sync_five_star_club_achievement(
                    g.user["id"]
                )
            )

            flash("Ticket updated.", "success")

            collection_params = {
                "reprinted": movie_id,
            }

            if new_five_star_club:
                collection_params["special_achievement"] = (
                    FIVE_STAR_CLUB_ACHIEVEMENT
                )

            return redirect(
                url_for(
                    "main.collection",
                    **collection_params,
                )
            )

    return render_template(
        "edit.html",
        movie=movie,
    )

@main.route("/change-password", methods=("GET", "POST"))
@login_required
def change_password():
    if is_demo_user():
        flash(
            "Password changes are disabled for the demo account.",
            "error",
        )
        return redirect(url_for("main.settings"))

    if request.method == "POST":
        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        from app.db import get_db

        db = get_db()

        user = db.execute(
            """
            SELECT password_hash
            FROM users
            WHERE id = %s
            """,
            (g.user["id"],),
        ).fetchone()

        error = None

        if not check_password_hash(
            user["password_hash"],
            current_password,
        ):
            error = "Current password is incorrect."
        elif len(new_password) < 8:
            error = "New password must be at least 8 characters."
        elif new_password != confirm_password:
            error = "New passwords do not match."
        elif current_password == new_password:
            error = "Choose a different password."

        if error is not None:
            flash(error, "error")
        else:
            db.execute(
                """
                UPDATE users
                SET password_hash = %s
                WHERE id = %s
                """,
                (
                    generate_password_hash(new_password),
                    g.user["id"],
                ),
            )

            db.commit()

            flash("Password updated.", "success")

            return redirect(url_for("main.index"))

    return render_template("change_password.html")

@main.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


def backup_json_default(value):
    """JSONへ保存する日付と日時をISO形式へ変換する。"""

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=JAPAN_TIMEZONE)

        return value.astimezone(JAPAN_TIMEZONE).isoformat()

    if isinstance(value, date):
        return value.isoformat()

    raise TypeError(
        f"{type(value).__name__} is not JSON serializable"
    )


@main.route("/settings/export")
@login_required
def export_backup():
    """ログイン中のユーザーの映画記録をJSONで書き出す。"""

    from app.db import get_db

    db = get_db()
    user_id = g.user["id"]

    def fetch_rows(query):
        return [
            dict(row)
            for row in db.execute(
                query,
                (user_id,),
            ).fetchall()
        ]

    movies = fetch_rows(
        """
        SELECT
            id,
            title,
            watch_date,
            viewing_method,
            rating,
            memory,
            favorite,
            poster_path,
            release_date,
            tmdb_id,
            runtime_minutes,
            genres,
            cast_ids,
            cast_names,
            ticket_number,
            seat,
            created_at
        FROM movies
        WHERE user_id = %s
        ORDER BY id
        """
    )

    watch_list = fetch_rows(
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
        ORDER BY id
        """
    )

    achievements = fetch_rows(
        """
        SELECT milestone, unlocked_at
        FROM achievements
        WHERE user_id = %s
        ORDER BY milestone
        """
    )

    annual_best = fetch_rows(
        """
        SELECT best_year, rank_position, movie_id
        FROM annual_best
        WHERE user_id = %s
        ORDER BY best_year, rank_position
        """
    )

    special_table = db.execute(
        """
        SELECT to_regclass(
            'public.special_achievements'
        ) AS table_name
        """
    ).fetchone()

    if special_table["table_name"] is None:
        special_achievements = []
    else:
        special_achievements = fetch_rows(
            """
            SELECT achievement_key, unlocked_at
            FROM special_achievements
            WHERE user_id = %s
            ORDER BY unlocked_at, achievement_key
            """
        )

    exported_at = now_in_japan()
    backup = {
        "format": "cinema-stub-backup",
        "schema_version": 1,
        "exported_at": exported_at,
        "account": {
            "username": g.user["username"],
        },
        "movies": movies,
        "watch_list": watch_list,
        "achievements": achievements,
        "special_achievements": special_achievements,
        "annual_best": annual_best,
    }

    payload = json.dumps(
        backup,
        ensure_ascii=False,
        indent=2,
        default=backup_json_default,
    ) + "\n"

    filename = (
        "cinema-stub-backup-"
        f"{exported_at.strftime('%Y-%m-%d')}.json"
    )
    response = current_app.response_class(
        payload,
        mimetype="application/json",
    )
    response.headers["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )
    response.headers["Cache-Control"] = "no-store"

    return response

@main.route("/about")
@login_required
def about():
    return render_template("about.html")
