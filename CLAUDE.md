# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A small Django 6.1 + Django REST Framework user service backed by PostgreSQL. One project package (`config/`) and one app (`api/`). The endpoint reference with sample requests and responses is in [API.md](API.md). Keep it in sync when you change views, serializers or URLs.

## Setup & commands

The virtualenv lives in `userenv/` (not committed).

```bash
source userenv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in DJANGO_SECRET_KEY and DB_* values

python manage.py runserver                 # dev server
python manage.py makemigrations api        # after changing api/models.py
python manage.py migrate
python manage.py test api                  # full suite (needs a Postgres user allowed to CREATE DATABASE)
python manage.py test api.tests.LoginTests.test_wrong_password_returns_401   # single test
gunicorn config.wsgi:application           # production-style server
```

## Configuration

- `config/settings.py` loads `.env` via python-dotenv. `DJANGO_SECRET_KEY` is **required** (read with `os.environ[...]`, so startup fails without it). `DJANGO_DEBUG` defaults to False; `DJANGO_ALLOWED_HOSTS` is comma-separated.
- The database is always PostgreSQL (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`). The `db.sqlite3` file in the repo root is not used by settings.
- `PASSWORD_HASHERS` puts Argon2 first, so new hashes are Argon2. This requires `argon2-cffi`, which is in `requirements.txt`.

## Architecture

Request flow: `config/urls.py` mounts `api.urls` at the root → function-based DRF views (`@api_view`) in `api/views.py` → serializers in `api/serializers.py` → `UpscUser` model in `api/models.py`.

- **Model:** `UpscUser` extends the abstract `BaseModel`, which adds `createdAt` (`auto_now_add`) and `updatedAt` (`auto_now`). The primary key is Django's implicit `id`. The public identifier is `userId` (`USER-` + 12 uppercase hex characters from `generateUserId()`, unique, `editable=False`). Lookups by ID in the API use `userId`, never `id`.
- **Passwords:** `UpscUser` is a standalone model, not Django's `AbstractUser`, so it has no `set_password()`. Hashing is done explicitly: `UpscSerializer.create()` calls `make_password()`, and `userLogin` calls `check_password()`. Any new code that writes `password` must hash it the same way. `password` is `write_only` in the serializer, so it never appears in responses.
- **Validation and errors:** views return `400` with `serializer.errors`, `404` via `get_object_or_404`, and `401` for a failed login. The login request is validated with `LoginSerializer` and reads `request.data`, so it accepts both JSON and form bodies.
- **Login does not create a session or token.** It only checks the credentials and returns the user.

## Migrations

- `0001_initial` originally listed the old plain-Python `BaseModel` in `bases`. That was changed to `bases=(models.Model,)` because a `Model` subclass there causes an MRO error. `0001` still imports `api.models.generateUserId`, so don't rename that function.
- `0004_dedupe_userids_hash_passwords` is a one-way data migration. It reassigns duplicate `userId`s (the first holder keeps theirs) and hashes any password that `identify_hasher` doesn't recognise. Its reverse is a no-op. `DedupeMigrationTests` covers it by migrating back to `0003` and forward again.
