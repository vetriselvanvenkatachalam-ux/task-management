from sqlalchemy import select
from app.core.security import create_access_token
from app.database.mysql import get_db
from app.models import OutboxEvent, User

def test_project_and_task_changes_write_transactional_outbox_events(client):
    gen = client.app.dependency_overrides[get_db]()
    db = next(gen)
    user = User(email="outbox-owner@example.test", full_name="Outbox Owner", password_hash="test-only")
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    try:
        next(gen)
    except StopIteration:
        pass

    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
    project = client.post("/api/v1/projects", headers=headers, json={"name": "Outbox Project"})
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    task = client.post("/api/v1/tasks", headers=headers, json={"project_id": project_id, "title": "Outbox Task"})
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]
    assert client.patch(f"/api/v1/tasks/{task_id}", headers=headers, json={"status": "DONE"}).status_code == 200
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers).status_code == 204

    gen = client.app.dependency_overrides[get_db]()
    db = next(gen)
    events = db.scalars(select(OutboxEvent).order_by(OutboxEvent.id)).all()
    assert [event.event_type for event in events] == [
        "project.created", "task.created", "task.updated", "task.deleted"
    ]
    assert all(event.processed_at is None for event in events)
    try:
        next(gen)
    except StopIteration:
        pass
