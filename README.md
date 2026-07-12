# Cinema Stub

映画館の半券をコレクションするように、
鑑賞した映画と思い出を記録するWebアプリです。

## Concept

映画レビューを投稿するためのアプリではなく、
自分だけの映画の思い出を半券として残すことを目的にしています。

## Tech Stack

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript

## Status

Currently under development.

## Database Design

### movies

- id
- title
- watch_date
- rating
- memory
- poster_path
- ticket_number
- seat
- created_at

### watch_list

- id
- title
- created_at