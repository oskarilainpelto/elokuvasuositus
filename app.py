import secrets
import sqlite3

from flask import Flask
from flask import abort, flash, redirect, render_template, request, session, url_for

import config
import movies
import reviews
import users


app = Flask(__name__)
app.secret_key = config.secret_key

GENRES = ("toiminta", "komedia", "draama", "kauhu", "dokumentti", "jännitys")
AGE_LIMITS = ("S", "7", "12", "16", "18")
MAX_REVIEW_LENGTH = 2000


def require_login():
    if "user_id" not in session:
        abort(403)


def check_csrf():
    if "csrf_token" not in request.form:
        abort(403)
    if request.form["csrf_token"] != session.get("csrf_token"):
        abort(403)


def validate_movie(form):
    fields = ("title", "release_year", "director", "genre", "age_limit", "description")
    filled = {field: form.get(field, "") for field in fields}
    movie_data = {field: value.strip() for field, value in filled.items()}
    errors = []

    if not movie_data["title"]:
        errors.append("Anna elokuvan nimi.")
    elif len(movie_data["title"]) > 100:
        errors.append("Elokuvan nimi saa olla enintään 100 merkkiä.")

    try:
        release_year = int(movie_data["release_year"])
    except ValueError:
        release_year = None
    if release_year is None or not 1 <= release_year <= 9999:
        errors.append("Anna julkaisuvuodeksi kokonaisluku väliltä 1–9999.")
    movie_data["release_year"] = release_year

    if not movie_data["director"]:
        errors.append("Anna elokuvan ohjaaja.")
    elif len(movie_data["director"]) > 100:
        errors.append("Ohjaajan nimi saa olla enintään 100 merkkiä.")

    genre = filled["genre"] or None
    if genre and genre not in GENRES:
        errors.append("Valitse elokuvan genre luettelosta.")
    movie_data["genre"] = genre

    age_limit = filled["age_limit"] or None
    if age_limit and age_limit not in AGE_LIMITS:
        errors.append("Valitse elokuvan ikäraja luettelosta.")
    movie_data["age_limit"] = age_limit

    if not movie_data["description"]:
        errors.append("Anna elokuvan kuvaus.")
    elif len(movie_data["description"]) > 2000:
        errors.append("Elokuvan kuvaus saa olla enintään 2000 merkkiä.")

    return filled, movie_data, errors


@app.route("/")
def index():
    all_movies = movies.get_movies()
    return render_template("index.html", movies=all_movies)


@app.route("/movie/<int:movie_id>", methods=["GET", "POST"])
def show_movie(movie_id):
    if request.method == "POST":
        require_login()
        check_csrf()

    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)

    filled = {}
    if request.method == "POST":
        filled = {field: request.form.get(field, "") for field in ("content", "rating")}
        content = filled["content"].replace("\r\n", "\n").strip()
        rating = filled["rating"]
        errors = []

        if not content:
            errors.append("Kirjoita arvostelu.")
        elif len(content) > MAX_REVIEW_LENGTH:
            errors.append(f"Arvostelu saa olla enintään {MAX_REVIEW_LENGTH} merkkiä.")
        if rating not in ("1", "2", "3", "4", "5"):
            errors.append("Valitse arvosana väliltä 1–5.")

        if not errors:
            reviews.add_review(movie_id, session["user_id"], int(rating), content)
            return redirect(url_for("show_movie", movie_id=movie_id))

        for error in errors:
            flash(f"VIRHE: {error}")

    movie_reviews = reviews.get_reviews(movie_id)
    average_rating = None
    if movie_reviews:
        average_rating = sum(review["rating"] for review in movie_reviews) / len(movie_reviews)

    has_review = any(review["user_id"] == session.get("user_id") for review in movie_reviews)
    return render_template(
        "show_movie.html", movie=movie, reviews=movie_reviews,
        average_rating=average_rating, has_review=has_review, filled=filled,
        max_review_length=MAX_REVIEW_LENGTH
    )


@app.route("/user/<int(max=999999999):user_id>")
def show_user(user_id):
    user = users.get_user(user_id)
    if not user:
        abort(404)
    user_movies = movies.get_movies_by_user(user_id)
    return render_template("user.html", user=user, movies=user_movies)


@app.route("/find_movie")
def find_movie():
    query = request.args.get("query", "").strip()
    filled = {field: request.args.get(field, "") for field in ("genre", "age_limit")}
    searching = bool(query or filled["genre"] or filled["age_limit"])
    results = movies.find_movies(query, **filled) if searching else []
    return render_template(
        "find_movie.html", query=query, filled=filled, searching=searching,
        results=results, genres=GENRES, age_limits=AGE_LIMITS
    )


@app.route("/new_movie")
def new_movie():
    require_login()
    return render_template("new_movie.html", filled={}, genres=GENRES, age_limits=AGE_LIMITS)


@app.route("/create_movie", methods=["POST"])
def create_movie():
    require_login()
    check_csrf()

    filled, movie_data, errors = validate_movie(request.form)
    if errors:
        for error in errors:
            flash(f"VIRHE: {error}")
        return render_template("new_movie.html", filled=filled, genres=GENRES, age_limits=AGE_LIMITS)

    movie_id = movies.add_movie(user_id=session["user_id"], **movie_data)
    return redirect("/movie/" + str(movie_id))


@app.route("/edit_movie/<int:movie_id>")
def edit_movie(movie_id):
    require_login()
    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)
    if movie["user_id"] != session["user_id"]:
        abort(403)
    return render_template(
        "edit_movie.html", movie=movie, filled=movie, genres=GENRES, age_limits=AGE_LIMITS
    )


@app.route("/update_movie", methods=["POST"])
def update_movie():
    require_login()
    check_csrf()

    movie_id = request.form["movie_id"]
    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)
    if movie["user_id"] != session["user_id"]:
        abort(403)

    filled, movie_data, errors = validate_movie(request.form)
    if errors:
        for error in errors:
            flash(f"VIRHE: {error}")
        return render_template(
            "edit_movie.html", movie=movie, filled=filled, genres=GENRES, age_limits=AGE_LIMITS
        )

    movies.update_movie(movie_id, **movie_data)
    return redirect("/movie/" + str(movie_id))


@app.route("/remove_movie/<int:movie_id>", methods=["GET", "POST"])
def remove_movie(movie_id):
    require_login()
    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)
    if movie["user_id"] != session["user_id"]:
        abort(403)

    if request.method == "GET":
        return render_template("remove_movie.html", movie=movie)

    check_csrf()
    if "remove" in request.form:
        movies.remove_movie(movie_id)
        return redirect("/")
    return redirect("/movie/" + str(movie_id))


@app.route("/register")
def register():
    return render_template("register.html", filled={})


@app.route("/create", methods=["POST"])
def create():
    filled = {"username": request.form.get("username", "")}
    username = filled["username"].strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")
    errors = []
    username_taken_message = "Tunnus on jo varattu. Valitse toinen tunnus."

    if not username or len(username) > 30:
        errors.append("Anna 1–30 merkin pituinen tunnus.")
    elif users.username_exists(username):
        errors.append(username_taken_message)

    if not password1 or len(password1) > 100:
        errors.append("Anna 1–100 merkin pituinen salasana.")
    if not password2:
        errors.append("Kirjoita salasana uudelleen.")
    elif len(password2) > 100:
        errors.append("Salasanan vahvistus saa olla enintään 100 merkkiä.")
    elif password1 and password1 != password2:
        errors.append("Salasanat eivät täsmää. Kirjoita sama salasana molempiin kenttiin.")

    if errors:
        for error in errors:
            flash(f"VIRHE: {error}")
        return render_template("register.html", filled=filled)

    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        flash(f"VIRHE: {username_taken_message}")
        return render_template("register.html", filled=filled)

    flash("Tunnus luotu. Voit nyt kirjautua sisään.")
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", filled={})

    username = request.form["username"].strip()
    password = request.form["password"]
    user_id = users.check_login(username, password)

    if user_id:
        session.clear()
        session["user_id"] = user_id
        session["username"] = username
        session["csrf_token"] = secrets.token_hex(16)
        return redirect("/")

    flash("VIRHE: väärä tunnus tai salasana")
    return render_template("login.html", filled={"username": username})


@app.route("/logout", methods=["POST"])
def logout():
    require_login()
    check_csrf()
    session.clear()
    return redirect("/")
