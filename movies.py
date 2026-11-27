import db


def get_movies():
    sql = """
        SELECT movies.id, movies.title, movies.release_year, movies.director,
               movies.user_id, users.username
        FROM movies
        JOIN users ON movies.user_id = users.id
        ORDER BY movies.id DESC
    """
    return db.query(sql)


def get_movies_by_user(user_id):
    sql = """
        SELECT id, title, release_year, director
        FROM movies
        WHERE user_id = ?
        ORDER BY id DESC
    """
    return db.query(sql, [user_id])


def get_movie(movie_id):
    sql = """
        SELECT movies.id, movies.title, movies.release_year, movies.director,
               movies.description, movies.user_id, users.username
        FROM movies
        JOIN users ON movies.user_id = users.id
        WHERE movies.id = ?
    """
    result = db.query(sql, [movie_id])
    return result[0] if result else None


def add_movie(title, release_year, director, description, user_id):
    sql = """
        INSERT INTO movies (title, release_year, director, description, user_id)
        VALUES (?, ?, ?, ?, ?)
    """
    db.execute(sql, [title, release_year, director, description, user_id])
    return db.last_insert_id()


def update_movie(movie_id, title, release_year, director, description):
    sql = """
        UPDATE movies
        SET title = ?, release_year = ?, director = ?, description = ?
        WHERE id = ?
    """
    db.execute(sql, [title, release_year, director, description, movie_id])


def remove_movie(movie_id):
    sql = "DELETE FROM movies WHERE id = ?"
    db.execute(sql, [movie_id])


def find_movies(query):
    sql = """
        SELECT id, title, release_year, director
        FROM movies
        WHERE title LIKE ? OR director LIKE ? OR description LIKE ?
        ORDER BY id DESC
    """
    like = "%" + query + "%"
    return db.query(sql, [like, like, like])
