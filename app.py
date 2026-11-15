import secrets
import sqlite3

from flask import Flask
from flask import abort, flash, redirect, render_template, request, session

import config
import movies
import users


app = Flask(__name__)
app.secret_key = config.secret_key


def require_login():
    if "user_id" not in session:
        abort(403)


def check_csrf():
    if "csrf_token" not in request.form:
        abort(403)
    if request.form["csrf_token"] != session.get("csrf_token"):
        abort(403)


@app.route("/")
def index():
    all_movies = movies.get_movies()
    return render_template("index.html", movies=all_movies)


@app.route("/movie/<int:movie_id>")
def show_movie(movie_id):
    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)
    return render_template("show_movie.html", movie=movie)


@app.route("/find_movie")
def find_movie():
    query = request.args.get("query", "").strip()
    if query:
        results = movies.find_movies(query)
    else:
        results = []
    return render_template("find_movie.html", query=query, results=results)


@app.route("/new_movie")
def new_movie():
    require_login()
    return render_template("new_movie.html")


@app.route("/create_movie", methods=["POST"])
def create_movie():
    require_login()
    check_csrf()

    title = request.form["title"].strip()
    director = request.form["director"].strip()
    description = request.form["description"].strip()
    if not title or len(title) > 100:
        abort(403)
    if not director or len(director) > 100:
        abort(403)
    if not description or len(description) > 2000:
        abort(403)

    try:
        release_year = int(request.form["release_year"])
    except ValueError:
        abort(403)
    if not 1 <= release_year <= 9999:
        abort(403)

    movie_id = movies.add_movie(
        title, release_year, director, description, session["user_id"]
    )
    return redirect("/movie/" + str(movie_id))


@app.route("/edit_movie/<int:movie_id>")
def edit_movie(movie_id):
    require_login()
    movie = movies.get_movie(movie_id)
    if not movie:
        abort(404)
    if movie["user_id"] != session["user_id"]:
        abort(403)
    return render_template("edit_movie.html", movie=movie)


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

    title = request.form["title"].strip()
    director = request.form["director"].strip()
    description = request.form["description"].strip()
    if not title or len(title) > 100:
        abort(403)
    if not director or len(director) > 100:
        abort(403)
    if not description or len(description) > 2000:
        abort(403)

    try:
        release_year = int(request.form["release_year"])
    except ValueError:
        abort(403)
    if not 1 <= release_year <= 9999:
        abort(403)

    movies.update_movie(movie_id, title, release_year, director, description)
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
    username = request.form["username"].strip()
    password1 = request.form["password1"]
    password2 = request.form["password2"]
    filled = {"username": username}

    if not username or len(username) > 30:
        flash("VIRHE: tunnuksen tulee olla 1–30 merkkiä pitkä")
        return render_template("register.html", filled=filled)
    if not password1 or len(password1) > 100:
        flash("VIRHE: salasanan tulee olla 1–100 merkkiä pitkä")
        return render_template("register.html", filled=filled)
    if password1 != password2:
        flash("VIRHE: salasanat eivät ole samat")
        return render_template("register.html", filled=filled)

    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        flash("VIRHE: tunnus on jo varattu")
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
