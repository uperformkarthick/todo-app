# AGENTS.md

## Commands

```bash
# Local dev
pip install -r requirements.txt
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Docker
docker compose up -d --build     # rebuild + restart
docker compose down               # stop
docker logs todo-app-todo-app-1   # view logs
```

No linter, formatter, or test suite is configured.

## Architecture

Single-process FastAPI app with SQLite. One HTML file (`static/index.html`) contains all frontend logic — vanilla JS + CSS, no framework, no build step.

### Backend files

| File | Role |
|------|------|
| `app/main.py` | All route definitions + app creation |
| `app/models.py` | SQLAlchemy ORM models |
| `app/schemas.py` | Pydantic request/response models |
| `app/crud.py` | Database operations |
| `app/auth.py` | JWT creation/verification, password & security-answer hashing (bcrypt) |
| `app/database.py` | Engine, session factory, `Base`, `get_db` dependency |
| `app/migrations.py` | Runs on startup — see Migration section below |

### Frontend

All in `static/index.html`: auth screens, todo list, modals, JavaScript. Relevant DOM IDs for agents: `addForm`, `editForm`, `subtaskForm`, `addTitle`, `addDueDate`, `addPriority`, `addCategory`, `addRecurrence`, `editModal`, `subtaskModal`, `deleteModal`, `settingsModal`.

## Database & Migrations

**SQLite** at `data/todos.db`. The data directory is mounted as a Docker volume and gitignored — no seed data is committed.

**Schema versioning**: on startup, `main.py` calls:
1. `Base.metadata.create_all()` — creates tables with full current schema if DB doesn't exist
2. `migrations.run_migrations()` — runs ALTER TABLE statements for any missing columns

**How migrations work**: a `schema_version` table tracks which migrations have run. On a fresh clone, `create_all` creates tables with all columns, and `run_migrations` detects this by checking if the `users` table already has `security_answer_hash` (the last migration's column). If yes, it marks version 9 and skips all ALTER statements. On an existing DB that's behind, only unapplied migrations run.

**To add a new column**: update `models.py`, then add an ALTER TABLE entry to `migrations.py` with the next version number. Update `MIGRATION_COUNT` inside `run_migrations()` and the `_has_column` check target to the new column name.

**Gotcha**: the `Todo` model has a self-referential `children` relationship for subtasks. The `children` field returns `None` on new records, so `schemas.py` uses a validator to coerce `None` to `[]` (`TodoResponse.children`).

## Auth

- JWT tokens (HS256) with 24h expiry
- `SECRET_KEY` comes from the `SECRET_KEY` env var (docker-compose sets a placeholder — change it in production)
- Security answers for password reset are case-insensitive (lowercased before hashing)
- Endpoint: `/auth/forgot-password/question` returns the user's security question by email; `/auth/forgot-password/reset` accepts the answer + new password

## Recurring Tasks

When a recurring task is marked complete:
1. The original task's `completed` stays `false`, `due_date` advances by the recurrence interval
2. A **new** todo record is created for the next occurrence (one tick ahead)
3. This prevents one-off completions from breaking the recurrence chain

## API Response Shape

`GET /todos` returns a nested tree — each todo has a `children` array of subtasks. The response model validates `children` from `None` to `[]` via a Pydantic `@field_validator(mode="before")`. The CRUD layer uses `joinedload(Todo.children)` to eager-load children and avoids N+1 queries.

To-do list ordering: `priority DESC, position ASC, created_at DESC` (high first, then by drag position, then newest).

## Drag & Drop Reorder

Only top-level items (depth 0) are draggable. On drop, the frontend reorders the local array, re-renders, and sends `PUT /todos/reorder` with `{order: [{id, position}]}`.

## Responsive Behavior

Single breakpoint at 640px (`@media (max-width: 640px)`). Stacks form rows, toolbar, and filters vertically; makes modals scrollable.
