CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE movies (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    release_year INTEGER NOT NULL CHECK (release_year BETWEEN 1 AND 9999),
    director TEXT NOT NULL,
    genre TEXT CHECK (genre IN ('toiminta', 'komedia', 'draama', 'kauhu', 'dokumentti', 'jännitys')),
    age_limit TEXT CHECK (age_limit IN ('S', '7', '12', '16', '18')),
    description TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    movie_id INTEGER NOT NULL REFERENCES movies ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users,
    rating INTEGER NOT NULL CHECK (typeof(rating) = 'integer' AND rating BETWEEN 1 AND 5),
    content TEXT NOT NULL,
    UNIQUE (movie_id, user_id)
);
