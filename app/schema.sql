DROP TABLE IF EXISTS movies;
DROP TABLE IF EXISTS watch_list;


CREATE TABLE movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE watch_list (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    poster_path TEXT,
    release_date TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);