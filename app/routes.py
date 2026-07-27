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

from zoneinfo import ZoneInfo
from functools import wraps
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)
from datetime import datetime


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
    unlock_new_achievements,
    get_unlocked_achievements,
    DOUBLE_FEATURE_ACHIEVEMENT,
    unlock_special_achievement,
    count_movie_watches,
    get_unlocked_special_achievements,
    sync_double_feature_achievement,
    FIVE_STAR_CLUB_ACHIEVEMENT,
    sync_five_star_club_achievement,
    FAN_FAVORITE_ACHIEVEMENT,
    sync_fan_favorite_achievement,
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

@main.route("/register")
def register():
    return render_template("register.html")

@main.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        from app.db import get_db

        user = get_db().execute(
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
            session.clear()
            session["user_id"] = user["id"]

            return redirect(url_for("main.index"))

        flash(error, "error")

    return render_template("login.html")


@main.route("/logout")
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

    movies = search_tmdb_movies(
        title=keyword,
        token=current_app.config["TMDB_TOKEN"],
    )

    return jsonify(movies[:8])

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
            movies = search_tmdb_movies(
                title=title,
                token=current_app.config["TMDB_TOKEN"],
            )

            return render_template(
                "movie_candidates.html",
                movies=movies,
                form_data={
                    "watch_date": watch_date,
                    "viewing_method": viewing_method,
                    "rating": rating,
                    "memory": memory,
                },
            )

    movies = get_movies(g.user["id"])
    today = datetime.now()

    return render_template(
        "issue.html",
        movies=movies,
        today=today,
    )

@main.route("/movies/from-candidate", methods=("POST",))
@login_required
def create_movie_from_candidate():
    title = request.form["title"].strip()
    poster_path = request.form.get("poster_path", "").strip() or None
    release_date = request.form.get("release_date", "").strip() or None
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

    previous_watch_count = count_movie_watches(
        user_id=g.user["id"],
        title=title,
        release_date=release_date,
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
        return "鑑賞日を入力してください。"

    if viewing_method not in {
        "theater",
        "streaming",
    }:
        return "Choose where you watched the movie."

    if not rating:
        return "評価を選択してください。"

    try:
        rating_number = int(rating)
    except ValueError:
        return "評価が正しくありません。"

    if rating_number not in range(1, 6):
        return "評価は1から5までで選択してください。"

    return None

@main.route("/collection")
@login_required
def collection():
    keyword = request.args.get("keyword", "").strip()
    page = request.args.get("page", 1, type=int)

    all_movie_rows = get_movies(g.user["id"])

    today = datetime.now(
        ZoneInfo("Asia/Tokyo")
    ).date()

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

    per_page = 10
    total_movies = len(movie_rows)
    total_pages = max(
        1,
        (total_movies + per_page - 1) // per_page,
    )

    page = max(1, min(page, total_pages))

    start_index = (page - 1) * per_page
    end_index = start_index + per_page

    page_movie_rows = movie_rows[
        start_index:end_index
    ]

    movies = []

    for movie_row in page_movie_rows:
        movie = dict(movie_row)
        movie["barcode"] = create_barcode(
            movie["ticket_number"]
        )
        movies.append(movie)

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

    stamps = [
        {
            "key": "double_feature",
            "name": "DOUBLE FEATURE",
            "description": "Watched the same movie twice.",
            "unlocked": (
                DOUBLE_FEATURE_ACHIEVEMENT
                in unlocked_special
            ),
        },

        {
            "key": "five_star_club",
            "name": "FIVE STAR CLUB",
            "description": "Gave 10 movies a five-star rating.",
            "unlocked": (
                FIVE_STAR_CLUB_ACHIEVEMENT
                in unlocked_special
            ),
        },

        {
            "key": "fan_favorite",
            "name": "FAN FAVORITE",
            "description": "Saved 50 favorite movie memories.",
            "unlocked": (
                FAN_FAVORITE_ACHIEVEMENT
                in unlocked_special
            ),
        },

        {
            "key": "first_reel",
            "name": "FIRST REEL",
            "description": "Collected 10 ticket stubs.",
            "unlocked": 10 in unlocked_milestones,
        },
        {
            "key": "feature_presentation",
            "name": "FEATURE PRESENTATION",
            "description": "Collected 30 ticket stubs.",
            "unlocked": 30 in unlocked_milestones,
        },
        {
            "key": "silver_screen",
            "name": "SILVER SCREEN",
            "description": "Collected 50 ticket stubs.",
            "unlocked": 50 in unlocked_milestones,
        },
        {
            "key": "grand_finale",
            "name": "GRAND FINALE",
            "description": "Collected 100 ticket stubs.",
            "unlocked": 100 in unlocked_milestones,
        },
    ]

    return render_template(
        "achievements.html",
        stamps=stamps,
    )

@main.route("/watch-list", methods=("GET", "POST"))
@login_required
def watch_list():
    if request.method == "POST":
        title = request.form["title"].strip()

        if not title:
            flash("Enter a movie title.", "error")
        else:
            movies = search_tmdb_movies(
                title=title,
                token=current_app.config["TMDB_TOKEN"],
            )

            return render_template(
                "movie_candidates.html",
                movies=movies,
                candidate_mode="watch_list",
                form_data={
                    "watch_date": "",
                    "viewing_method": "theater",
                    "rating": "",
                    "memory": "",
                },
            )

    movies = get_watch_list(g.user["id"])

    return render_template(
        "watch_list.html",
        movies=movies,
    )

@main.route("/watch-list/from-candidate", methods=("POST",))
@login_required
def create_watch_movie_from_candidate():
    title = request.form["title"].strip()
    poster_path = request.form.get("poster_path", "").strip() or None
    release_date = request.form.get("release_date", "").strip() or None

    if not title:
        flash("Enter a movie title.", "error")
        return redirect(url_for("main.watch_list"))

    save_watch_movie(
        user_id=g.user["id"],
        title=title,
        poster_path=poster_path,
        release_date=release_date,
    )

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
        "watch_date": "",
        "viewing_method": "theater",
        "rating": "",
        "memory": "",
    }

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
            previous_watch_count = count_movie_watches(
                user_id=g.user["id"],
                title=title,
                release_date=movie["release_date"],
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

@main.route("/about")
@login_required
def about():
    return render_template("about.html")
