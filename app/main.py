from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os

from app.database import engine, get_db, Base
from app import crud, schemas, migrations
from app.auth import create_access_token, get_current_user

Base.metadata.create_all(bind=engine)
migrations.run_migrations()

app = FastAPI(title="Todo App", version="1.0.0")

static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir, html=True), name="static")


@app.get("/")
def serve_ui():
    from fastapi.responses import FileResponse
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ── Auth ──────────────────────────────────────────────────────────────────────

@app.post(
    "/auth/register",
    status_code=status.HTTP_201_CREATED,
    response_model=schemas.UserResponse,
)
def register(user_data: schemas.UserRegister, db: Session = Depends(get_db)):
    existing = crud.get_user_by_email(db, user_data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    return crud.create_user(
        db, user_data.email, user_data.password,
        user_data.security_question, user_data.security_answer,
    )


@app.post("/auth/login", response_model=schemas.Token)
def login(user_data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = crud.authenticate_user(db, user_data.email, user_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(data={"sub": str(user.id)})
    return schemas.Token(access_token=token)


@app.get("/auth/me", response_model=schemas.UserResponse)
def get_me(current_user=Depends(get_current_user)):
    return current_user


@app.put("/auth/change-password")
def change_password(
    data: schemas.ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not crud.change_password(db, current_user.id, data.old_password, data.new_password):
        raise HTTPException(status_code=400, detail="Invalid current password")
    return {"message": "Password changed successfully"}


@app.post(
    "/auth/forgot-password/question",
    response_model=schemas.ForgotPasswordQuestionResponse,
)
def forgot_password_question(data: schemas.ForgotPasswordQuestionRequest, db: Session = Depends(get_db)):
    question = crud.get_security_question(db, data.email)
    if not question:
        raise HTTPException(status_code=404, detail="Email not found or no security question set")
    return schemas.ForgotPasswordQuestionResponse(email=data.email, security_question=question)


@app.post("/auth/forgot-password/reset")
def forgot_password_reset(data: schemas.ForgotPasswordResetRequest, db: Session = Depends(get_db)):
    if not crud.reset_password_with_answer(db, data.email, data.security_answer, data.new_password):
        raise HTTPException(status_code=400, detail="Invalid answer or email")
    return {"message": "Password reset successfully. Please log in."}


# ── Todos ─────────────────────────────────────────────────────────────────────

@app.get("/todos", response_model=list[schemas.TodoResponse])
def list_todos(
    completed: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return crud.get_todos(
        db, current_user.id,
        completed=completed, search=search, priority=priority, category=category,
    )


@app.post("/todos", status_code=status.HTTP_201_CREATED, response_model=schemas.TodoResponse)
def create_todo(
    todo: schemas.TodoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return crud.create_todo(db, todo, current_user.id)


@app.get("/todos/categories", response_model=list[str])
def list_categories(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return crud.get_categories(db, current_user.id)


@app.put("/todos/reorder")
def reorder_todos(
    data: schemas.TodoReorder,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    count = crud.reorder_todos(db, current_user.id, data.order)
    return {"updated_count": count}


@app.put("/todos/batch/complete", response_model=schemas.BatchResponse)
def batch_mark_complete(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    count = crud.mark_all_complete(db, current_user.id)
    return schemas.BatchResponse(updated_count=count)


@app.delete("/todos/batch/completed", response_model=schemas.BatchResponse)
def batch_delete_completed(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    count = crud.delete_completed(db, current_user.id)
    return schemas.BatchResponse(deleted_count=count)


@app.get("/todos/{todo_id}", response_model=schemas.TodoResponse)
def get_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todo = crud.get_todo(db, todo_id, current_user.id)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.put("/todos/{todo_id}", response_model=schemas.TodoResponse)
def update_todo(
    todo_id: int,
    todo_update: schemas.TodoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todo = crud.update_todo(db, todo_id, current_user.id, todo_update)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not crud.delete_todo(db, todo_id, current_user.id):
        raise HTTPException(status_code=404, detail="Todo not found")
