DROP TABLE IF EXISTS movies;
DROP TABLE IF EXISTS watch_list;
DROP TABLE IF EXISTS achievements;
DROP TABLE IF EXISTS users;


CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    watch_date TEXT NOT NULL,
    rating INTEGER NOT NULL
        CHECK (rating BETWEEN 1 AND 5),
    memory TEXT,
    favorite INTEGER NOT NULL DEFAULT 0,
    poster_path TEXT,
    release_date TEXT,
    ticket_number TEXT NOT NULL UNIQUE,
    seat TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);


CREATE TABLE watch_list (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    poster_path TEXT,
    release_date TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);


CREATE TABLE achievements (
    milestone INTEGER PRIMARY KEY
        CHECK (milestone IN (10, 30, 50, 100)),
    unlocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);