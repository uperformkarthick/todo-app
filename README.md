# Todo App

A full-featured Todo application with JWT authentication, built with FastAPI + SQLite backend and vanilla JS frontend. Fully containerized with Docker.

## Features

- **Dark mode** with system preference detection
- **Priority levels** (High / Medium / Low)
- **Due dates** with overdue highlighting
- **Categories** with autocomplete and filtering
- **Recurring tasks** (Daily / Weekly / Monthly)
- **Subtasks** with nested rendering and progress bars
- **Drag & drop** reordering
- **Search** with debounced filtering
- **Batch operations** (Mark all complete / Clear completed)
- **Security question** based password reset
- **Change password** while logged in
- **Loading states** and toast notifications
- **Responsive design** (mobile-friendly)
- **Delete confirmation** with subtask warnings

## Quick Start

### Docker Compose (recommended)

```bash
docker compose up --build
```

### Docker

```bash
docker build -t todo-app .
docker run -p 8000:8000 -v $(pwd)/data:/app/data todo-app
```

### Local Development

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open http://localhost:8000

## API Endpoints

### Auth

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Register with optional security Q&A |
| POST | `/auth/login` | Login, returns JWT |
| GET | `/auth/me` | Get current user |
| PUT | `/auth/change-password` | Change password (authenticated) |
| POST | `/auth/forgot-password/question` | Get security question by email |
| POST | `/auth/forgot-password/reset` | Reset password via security answer |

### Todos

| Method | Path | Description |
|--------|------|-------------|
| GET | `/todos` | List todos (`?search=&completed=&priority=&category=`) |
| POST | `/todos` | Create todo (supports `due_date`, `priority`, `category`, `recurrence_type`, `parent_id`) |
| GET | `/todos/categories` | List user's distinct categories |
| GET | `/todos/{id}` | Get single todo (includes subtasks) |
| PUT | `/todos/{id}` | Update todo |
| DELETE | `/todos/{id}` | Delete todo (cascades to subtasks) |
| PUT | `/todos/reorder` | Reorder todos (`{order: [{id, position}]}`) |
| PUT | `/todos/batch/complete` | Mark all as complete |
| DELETE | `/todos/batch/completed` | Delete all completed |
