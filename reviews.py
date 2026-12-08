import db


def get_reviews(movie_id):
    sql = """
        SELECT reviews.content, reviews.rating, reviews.user_id, users.username
        FROM reviews
        JOIN users ON reviews.user_id = users.id
        WHERE reviews.movie_id = ?
        ORDER BY reviews.id DESC
    """
    return db.query(sql, [movie_id])


def add_review(movie_id, user_id, rating, content):
    sql = """
        INSERT INTO reviews (movie_id, user_id, rating, content)
        SELECT id, ?, ?, ?
        FROM movies
        WHERE id = ?
        ON CONFLICT (movie_id, user_id) DO NOTHING
    """
    db.execute(sql, [user_id, rating, content, movie_id])
