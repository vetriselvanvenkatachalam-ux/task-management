import json
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import OutboxEvent, Project, ProjectMember, Task, User

def add_outbox_event(db: Session, aggregate_type: str, aggregate_id: int, event_type: str, payload: dict) -> None:
    db.add(OutboxEvent(
        event_id=uuid4().hex,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=json.dumps(payload, default=str),
    ))

def require_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "Invalid user")
    return user

def require_project_access(db: Session, project_id: int, user_id: int, manager: bool = False) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    member = db.scalar(select(ProjectMember).where(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id,
    ))
    if project.owner_id != user_id and member is None:
        raise HTTPException(403, "Project access denied")
    if manager and project.owner_id != user_id and (member is None or member.role not in ("ADMIN", "PROJECT_MANAGER")):
        raise HTTPException(403, "Project manager role required")
    return project

def create_project(db: Session, user_id: int, name: str, description: str | None):
    require_user(db, user_id)
    project = Project(name=name, description=description, owner_id=user_id)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user_id, role="ADMIN"))
    add_outbox_event(db, "project", project.id, "project.created", {
        "project_id": project.id, "name": project.name, "owner_id": user_id,
    })
    db.commit()
    db.refresh(project)
    return project

def list_projects(db: Session, user_id: int):
    return db.scalars(
        select(Project)
        .outerjoin(ProjectMember, ProjectMember.project_id == Project.id)
        .where((Project.owner_id == user_id) | (ProjectMember.user_id == user_id))
        .distinct()
        .order_by(Project.id.desc())
    ).all()

def create_task(db: Session, user_id: int, data: dict):
    project = require_project_access(db, data["project_id"], user_id)
    if project.is_archived:
        raise HTTPException(409, "Archived projects are read-only")
    if data.get("assignee_id") is not None:
        require_project_access(db, data["project_id"], data["assignee_id"])
    task = Task(**data, creator_id=user_id)
    db.add(task)
    db.flush()
    add_outbox_event(db, "task", task.id, "task.created", {
        "task_id": task.id, "project_id": task.project_id, "title": task.title,
        "status": task.status, "priority": task.priority, "creator_id": user_id,
    })
    db.commit()
    db.refresh(task)
    return task

def list_tasks(db: Session, user_id: int, project_id: int):
    require_project_access(db, project_id, user_id)
    return db.scalars(select(Task).where(Task.project_id == project_id).order_by(Task.id.desc())).all()

def update_task(db: Session, user_id: int, task_id: int, changes: dict):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    project = require_project_access(db, task.project_id, user_id)
    if project.is_archived:
        raise HTTPException(409, "Archived projects are read-only")
    if changes.get("assignee_id") is not None:
        require_project_access(db, task.project_id, changes["assignee_id"])
    for key, value in changes.items():
        if value is not None or key in ("assignee_id", "due_at"):
            setattr(task, key, value)
    task.version += 1
    add_outbox_event(db, "task", task.id, "task.updated", {
        "task_id": task.id, "project_id": task.project_id, "title": task.title,
        "status": task.status, "priority": task.priority, "version": task.version,
    })
    db.commit()
    db.refresh(task)
    return task

def delete_task(db: Session, user_id: int, task_id: int):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    project = require_project_access(db, task.project_id, user_id, manager=True)
    if project.is_archived:
        raise HTTPException(409, "Archived projects are read-only")
    add_outbox_event(db, "task", task.id, "task.deleted", {
        "task_id": task.id, "project_id": task.project_id, "title": task.title,
    })
    db.delete(task)
    db.commit()


def update_project(db: Session, user_id: int, project_id: int, changes: dict):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    if project.owner_id != user_id:
        raise HTTPException(403, "Only the project owner can edit or archive this project")
    for key, value in changes.items():
        if value is None and key != "description":
            continue
        if key == "name" and value is not None:
            value = value.strip()
            if not value:
                raise HTTPException(422, "Project name cannot be blank")
        setattr(project, key, value)
    event_type = "project.archived" if changes.get("is_archived") is True else "project.restored" if changes.get("is_archived") is False else "project.updated"
    add_outbox_event(db, "project", project.id, event_type, {
        "project_id": project.id, "name": project.name, "owner_id": project.owner_id,
        "is_archived": project.is_archived,
    })
    db.commit()
    db.refresh(project)
    return project

def delete_project(db: Session, user_id: int, project_id: int) -> None:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    if project.owner_id != user_id:
        raise HTTPException(403, "Only the project owner can delete this project")
    add_outbox_event(db, "project", project.id, "project.deleted", {
        "project_id": project.id, "name": project.name, "owner_id": project.owner_id,
    })
    db.delete(project)
    db.commit()
