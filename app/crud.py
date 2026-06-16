from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session, joinedload
from app import models, schemas
from app.auth import hash_password, verify_password, hash_answer, verify_answer


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()


def create_user(
    db: Session,
    email: str,
    password: str,
    security_question: Optional[str] = None,
    security_answer: Optional[str] = None,
) -> models.User:
    hashed = hash_password(password)
    answer_hash = hash_answer(security_answer) if security_answer else None
    user = models.User(
        email=email,
        hashed_password=hashed,
        security_question=security_question,
        security_answer_hash=answer_hash,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[models.User]:
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def change_password(db: Session, user_id: int, old_password: str, new_password: str) -> bool:
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user or not verify_password(old_password, user.hashed_password):
        return False
    user.hashed_password = hash_password(new_password)
    db.commit()
    return True


def get_security_question(db: Session, email: str) -> Optional[str]:
    user = get_user_by_email(db, email)
    if not user or not user.security_question:
        return None
    return user.security_question


def reset_password_with_answer(
    db: Session, email: str, security_answer: str, new_password: str
) -> bool:
    user = get_user_by_email(db, email)
    if not user or not user.security_answer_hash:
        return False
    if not verify_answer(security_answer, user.security_answer_hash):
        return False
    user.hashed_password = hash_password(new_password)
    db.commit()
    return True


def _build_todo_query(db: Session, user_id: int):
    return (
        db.query(models.Todo)
        .options(joinedload(models.Todo.children))
        .filter(models.Todo.user_id == user_id, models.Todo.parent_id.is_(None))
    )


def get_todo(db: Session, todo_id: int, user_id: int) -> Optional[models.Todo]:
    return (
        db.query(models.Todo)
        .options(joinedload(models.Todo.children))
        .filter(models.Todo.id == todo_id, models.Todo.user_id == user_id)
        .first()
    )


def get_todos(
    db: Session,
    user_id: int,
    completed: Optional[bool] = None,
    search: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
) -> list[models.Todo]:
    query = _build_todo_query(db, user_id)
    if completed is not None:
        query = query.filter(models.Todo.completed == completed)
    if search:
        like = f"%{search}%"
        query = query.filter(
            models.Todo.title.ilike(like) | models.Todo.description.ilike(like)
        )
    if priority:
        query = query.filter(models.Todo.priority == priority)
    if category:
        query = query.filter(models.Todo.category == category)
    query = query.order_by(
        models.Todo.priority.desc(), models.Todo.position.asc(), models.Todo.created_at.desc()
    )
    return query.all()


def get_categories(db: Session, user_id: int) -> list[str]:
    results = (
        db.query(models.Todo.category)
        .filter(models.Todo.user_id == user_id, models.Todo.category.isnot(None))
        .distinct()
        .all()
    )
    return [r[0] for r in results if r[0]]


def _compute_next_date(current_date: datetime, recurrence_type: str) -> datetime:
    if recurrence_type == "daily":
        return current_date + timedelta(days=1)
    elif recurrence_type == "weekly":
        return current_date + timedelta(weeks=1)
    elif recurrence_type == "monthly":
        return current_date + timedelta(days=30)
    return current_date


def create_todo(
    db: Session, todo: schemas.TodoCreate, user_id: int
) -> models.Todo:
    next_date = None
    if todo.recurrence_type and todo.due_date:
        next_date = _compute_next_date(todo.due_date, todo.recurrence_type)
    db_todo = models.Todo(
        title=todo.title,
        description=todo.description,
        due_date=todo.due_date,
        priority=todo.priority or "medium",
        category=todo.category,
        parent_id=todo.parent_id,
        recurrence_type=todo.recurrence_type,
        recurrence_next_date=next_date,
        user_id=user_id,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo


def update_todo(
    db: Session, todo_id: int, user_id: int, todo_update: schemas.TodoUpdate
) -> Optional[models.Todo]:
    db_todo = get_todo(db, todo_id, user_id)
    if db_todo is None:
        return None
    update_data = todo_update.model_dump(exclude_unset=True)

    if update_data.get("completed") and db_todo.recurrence_type:
        now = datetime.utcnow()
        base_date = db_todo.due_date or now
        db_todo.recurrence_next_date = _compute_next_date(base_date, db_todo.recurrence_type)
        update_data["completed"] = False
        update_data["due_date"] = db_todo.recurrence_next_date
        update_data.pop("recurrence_next_date", None)
        for key, value in update_data.items():
            setattr(db_todo, key, value)
        db.commit()
        db.refresh(db_todo)
        new_todo = models.Todo(
            title=db_todo.title,
            description=db_todo.description,
            due_date=db_todo.recurrence_next_date,
            priority=db_todo.priority,
            category=db_todo.category,
            recurrence_type=db_todo.recurrence_type,
            recurrence_next_date=_compute_next_date(db_todo.recurrence_next_date, db_todo.recurrence_type),
            parent_id=db_todo.parent_id,
            user_id=user_id,
        )
        db.add(new_todo)
        db.commit()
        db.refresh(new_todo)
        return db_todo

    for key, value in update_data.items():
        setattr(db_todo, key, value)
    db.commit()
    db.refresh(db_todo)
    return db_todo


def delete_todo(db: Session, todo_id: int, user_id: int) -> bool:
    db_todo = get_todo(db, todo_id, user_id)
    if db_todo is None:
        return False
    db.delete(db_todo)
    db.commit()
    return True


def reorder_todos(db: Session, user_id: int, order: list[schemas.TodoReorderItem]) -> int:
    count = 0
    for item in order:
        todo = (
            db.query(models.Todo)
            .filter(models.Todo.id == item.id, models.Todo.user_id == user_id)
            .first()
        )
        if todo:
            todo.position = item.position
            count += 1
    db.commit()
    return count


def mark_all_complete(db: Session, user_id: int) -> int:
    result = (
        db.query(models.Todo)
        .filter(models.Todo.user_id == user_id, models.Todo.completed == False)
        .update({"completed": True})
    )
    db.commit()
    return result


def delete_completed(db: Session, user_id: int) -> int:
    result = (
        db.query(models.Todo)
        .filter(models.Todo.user_id == user_id, models.Todo.completed == True)
        .delete()
    )
    db.commit()
    return result
