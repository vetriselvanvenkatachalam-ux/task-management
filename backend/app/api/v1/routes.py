from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.api.v1.dependencies import get_current_user_id
from app.core.cache import delete_cached_keys, get_cached_json, set_cached_json
from app.database.mysql import get_db
from app.database.mongodb import get_mongo
from app.models import Comment, Label, ProjectMember, Task, TaskLabel, User
from app.schemas.domain import (ProjectCreate, ProjectRead, ProjectUpdate, TaskCreate, TaskRead, TaskUpdate, CommentCreate, CommentUpdate, CommentRead, LabelCreate, LabelUpdate, LabelRead, ProjectMemberCreate, ProjectMemberRoleUpdate, ProjectMemberRead)
from app.services.domain import (
    add_outbox_event, create_project, create_task, delete_task, list_projects, list_tasks,
    require_project_access, update_project, delete_project, update_task,
)

router = APIRouter(prefix="/api/v1")

@router.post("/projects", response_model=ProjectRead, status_code=201, tags=["projects"])
def post_project(payload: ProjectCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    project = create_project(db, user_id, payload.name, payload.description)
    delete_cached_keys(f"projects:user:{user_id}")
    return project

@router.get("/projects", response_model=list[ProjectRead], tags=["projects"])
def get_projects(user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    key = f"projects:user:{user_id}"
    cached = get_cached_json(key)
    if cached is not None:
        return cached
    projects = [ProjectRead.model_validate(p).model_dump(mode="json") for p in list_projects(db, user_id)]
    set_cached_json(key, projects)
    return projects

@router.patch("/projects/{project_id}", response_model=ProjectRead, tags=["projects"])
def patch_project(project_id: int, payload: ProjectUpdate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    project = update_project(db, user_id, project_id, payload.model_dump(exclude_unset=True))
    delete_cached_keys(f"projects:user:{user_id}")
    return project

@router.delete("/projects/{project_id}", status_code=204, tags=["projects"])
def remove_project(project_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    delete_project(db, user_id, project_id)
    delete_cached_keys(f"projects:user:{user_id}")
    return Response(status_code=204)

@router.post("/tasks", response_model=TaskRead, status_code=201, tags=["tasks"])
def post_task(payload: TaskCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    data = payload.model_dump()
    if data.get("due_at") is not None:
        data["due_at"] = data["due_at"].isoformat()
    task = create_task(db, user_id, data)
    delete_cached_keys(f"tasks:project:{task.project_id}")
    return task

@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead], tags=["tasks"])
def get_tasks(project_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    # Always authorize before reading a shared cache entry.
    require_project_access(db, project_id, user_id)
    key = f"tasks:project:{project_id}"
    cached = get_cached_json(key)
    if cached is not None:
        return cached
    tasks = [TaskRead.model_validate(t).model_dump(mode="json") for t in list_tasks(db, user_id, project_id)]
    set_cached_json(key, tasks)
    return tasks

@router.patch("/tasks/{task_id}", response_model=TaskRead, tags=["tasks"])
def patch_task(task_id: int, payload: TaskUpdate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    existing = db.get(Task, task_id)
    project_id = existing.project_id if existing else None
    data = payload.model_dump(exclude_unset=True)
    if data.get("due_at") is not None:
        data["due_at"] = data["due_at"].isoformat()
    task = update_task(db, user_id, task_id, data)
    if project_id is not None:
        delete_cached_keys(f"tasks:project:{project_id}")
    return task

@router.delete("/tasks/{task_id}", status_code=204, tags=["tasks"])
def remove_task(task_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    existing = db.get(Task, task_id)
    project_id = existing.project_id if existing else None
    delete_task(db, user_id, task_id)
    if project_id is not None:
        delete_cached_keys(f"tasks:project:{project_id}")
    return Response(status_code=204)


# Comments are scoped to tasks; only their author may edit or delete them.
@router.post("/tasks/{task_id}/comments", response_model=CommentRead, status_code=201, tags=["comments"])
def post_comment(task_id: int, payload: CommentCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_project_access(db, task.project_id, user_id)
    comment = Comment(task_id=task_id, author_id=user_id, body=payload.body.strip())
    if not comment.body:
        raise HTTPException(422, "Comment body cannot be blank")
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment

@router.get("/tasks/{task_id}/comments", response_model=list[CommentRead], tags=["comments"])
def get_comments(task_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_project_access(db, task.project_id, user_id)
    return db.query(Comment).filter(Comment.task_id == task_id).order_by(Comment.created_at.asc(), Comment.id.asc()).all()

@router.patch("/comments/{comment_id}", response_model=CommentRead, tags=["comments"])
def patch_comment(comment_id: int, payload: CommentUpdate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(404, "Comment not found")
    task = db.get(Task, comment.task_id)
    require_project_access(db, task.project_id, user_id)
    if comment.author_id != user_id:
        raise HTTPException(403, "Only the comment author can edit it")
    comment.body = payload.body.strip()
    if not comment.body:
        raise HTTPException(422, "Comment body cannot be blank")
    db.commit()
    db.refresh(comment)
    return comment

@router.delete("/comments/{comment_id}", status_code=204, tags=["comments"])
def remove_comment(comment_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(404, "Comment not found")
    task = db.get(Task, comment.task_id)
    require_project_access(db, task.project_id, user_id)
    if comment.author_id != user_id:
        raise HTTPException(403, "Only the comment author can delete it")
    db.delete(comment)
    db.commit()
    return Response(status_code=204)

# Labels belong to a project. Any member can view/create; managers control edits/deletes.
@router.post("/projects/{project_id}/labels", response_model=LabelRead, status_code=201, tags=["labels"])
def post_label(project_id: int, payload: LabelCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    require_project_access(db, project_id, user_id)
    label = Label(project_id=project_id, name=payload.name.strip(), color=payload.color)
    if not label.name:
        raise HTTPException(422, "Label name cannot be blank")
    db.add(label)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A label with this name already exists in the project")
    db.refresh(label)
    return label

@router.get("/projects/{project_id}/labels", response_model=list[LabelRead], tags=["labels"])
def get_labels(project_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    require_project_access(db, project_id, user_id)
    return db.query(Label).filter(Label.project_id == project_id).order_by(Label.name.asc()).all()

@router.patch("/labels/{label_id}", response_model=LabelRead, tags=["labels"])
def patch_label(label_id: int, payload: LabelUpdate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    label = db.get(Label, label_id)
    if label is None:
        raise HTTPException(404, "Label not found")
    require_project_access(db, label.project_id, user_id, manager=True)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(label, key, value.strip() if key == "name" else value)
    if not label.name:
        raise HTTPException(422, "Label name cannot be blank")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A label with this name already exists in the project")
    db.refresh(label)
    return label

@router.delete("/labels/{label_id}", status_code=204, tags=["labels"])
def remove_label(label_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    label = db.get(Label, label_id)
    if label is None:
        raise HTTPException(404, "Label not found")
    require_project_access(db, label.project_id, user_id, manager=True)
    db.delete(label)
    db.commit()
    return Response(status_code=204)

@router.get("/tasks/{task_id}/labels", response_model=list[LabelRead], tags=["labels"])
def get_task_labels(task_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    require_project_access(db, task.project_id, user_id)
    return db.query(Label).join(TaskLabel, TaskLabel.label_id == Label.id).filter(TaskLabel.task_id == task_id).order_by(Label.name.asc()).all()

@router.post("/tasks/{task_id}/labels/{label_id}", status_code=204, tags=["labels"])
def attach_label(task_id: int, label_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    label = db.get(Label, label_id)
    if task is None or label is None:
        raise HTTPException(404, "Task or label not found")
    require_project_access(db, task.project_id, user_id)
    if task.project_id != label.project_id:
        raise HTTPException(400, "Task and label must belong to the same project")
    if db.get(TaskLabel, (task_id, label_id)) is None:
        db.add(TaskLabel(task_id=task_id, label_id=label_id))
        db.commit()
    return Response(status_code=204)

@router.delete("/tasks/{task_id}/labels/{label_id}", status_code=204, tags=["labels"])
def detach_label(task_id: int, label_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    label = db.get(Label, label_id)
    if task is None or label is None:
        raise HTTPException(404, "Task or label not found")
    require_project_access(db, task.project_id, user_id)
    if task.project_id != label.project_id:
        raise HTTPException(400, "Task and label must belong to the same project")
    association = db.get(TaskLabel, (task_id, label_id))
    if association is not None:
        db.delete(association)
        db.commit()
    return Response(status_code=204)


@router.get("/projects/{project_id}/members", response_model=list[ProjectMemberRead], tags=["project members"])
def get_project_members(project_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    require_project_access(db, project_id, user_id)
    rows = db.query(ProjectMember, User).join(User, User.id == ProjectMember.user_id).filter(
        ProjectMember.project_id == project_id
    ).order_by(ProjectMember.id.asc()).all()
    return [
        {"id": member.id, "project_id": member.project_id, "user_id": user.id,
         "email": user.email, "full_name": user.full_name, "role": member.role}
        for member, user in rows
    ]


@router.post("/projects/{project_id}/members", response_model=ProjectMemberRead, status_code=201, tags=["project members"])
def post_project_member(project_id: int, payload: ProjectMemberCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    project = require_project_access(db, project_id, user_id, manager=True)
    target = db.query(User).filter(User.email == str(payload.email).lower(), User.is_active.is_(True)).first()
    if target is None:
        raise HTTPException(404, "Active user not found; ask them to register first")
    existing = db.query(ProjectMember).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == target.id).first()
    if existing is not None:
        raise HTTPException(409, "User is already a project member")
    if payload.role == "PROJECT_MANAGER" and project.owner_id != user_id:
        raise HTTPException(403, "Only the project owner can appoint project managers")
    member = ProjectMember(project_id=project_id, user_id=target.id, role=payload.role)
    db.add(member)
    db.flush()
    add_outbox_event(db, "project", project_id, "project.member_added", {
        "project_id": project_id, "member_id": member.id, "user_id": target.id, "role": member.role,
    })
    db.commit()
    db.refresh(member)
    return {"id": member.id, "project_id": project_id, "user_id": target.id,
            "email": target.email, "full_name": target.full_name, "role": member.role}


@router.patch("/projects/{project_id}/members/{member_id}", response_model=ProjectMemberRead, tags=["project members"])
def patch_project_member(project_id: int, member_id: int, payload: ProjectMemberRoleUpdate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    project = require_project_access(db, project_id, user_id, manager=True)
    member = db.query(ProjectMember).filter(ProjectMember.id == member_id, ProjectMember.project_id == project_id).first()
    if member is None:
        raise HTTPException(404, "Project member not found")
    if member.user_id == project.owner_id:
        raise HTTPException(409, "The project owner's role cannot be changed")
    if payload.role == "PROJECT_MANAGER" and project.owner_id != user_id:
        raise HTTPException(403, "Only the project owner can appoint project managers")
    member.role = payload.role
    target = db.get(User, member.user_id)
    add_outbox_event(db, "project", project_id, "project.member_role_updated", {
        "project_id": project_id, "member_id": member.id, "user_id": member.user_id, "role": member.role,
    })
    db.commit()
    db.refresh(member)
    return {"id": member.id, "project_id": project_id, "user_id": target.id,
            "email": target.email, "full_name": target.full_name, "role": member.role}


@router.delete("/projects/{project_id}/members/{member_id}", status_code=204, tags=["project members"])
def remove_project_member(project_id: int, member_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    project = require_project_access(db, project_id, user_id, manager=True)
    member = db.query(ProjectMember).filter(ProjectMember.id == member_id, ProjectMember.project_id == project_id).first()
    if member is None:
        raise HTTPException(404, "Project member not found")
    if member.user_id == project.owner_id:
        raise HTTPException(409, "The project owner cannot be removed")
    if project.owner_id != user_id and member.role in ("ADMIN", "PROJECT_MANAGER"):
        raise HTTPException(403, "Only the project owner can remove another project manager")
    add_outbox_event(db, "project", project_id, "project.member_removed", {
        "project_id": project_id, "member_id": member.id, "user_id": member.user_id, "role": member.role,
    })
    db.delete(member)
    db.commit()
    return Response(status_code=204)


@router.get("/projects/{project_id}/activity", tags=["activity"])
def get_project_activity(
    project_id: int,
    limit: int = Query(default=50, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Read the asynchronous MongoDB activity projection for an accessible project."""
    require_project_access(db, project_id, user_id)
    collection = get_mongo()["activity_events"]
    cursor = collection.find(
        {"payload.project_id": project_id},
        {"_id": 0, "event_id": 1, "aggregate_type": 1, "aggregate_id": 1,
         "event_type": 1, "payload": 1, "occurred_at": 1},
    ).sort("occurred_at", -1).limit(limit)
    return list(cursor)
