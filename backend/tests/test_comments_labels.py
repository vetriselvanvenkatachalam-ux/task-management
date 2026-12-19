from app.core.security import create_access_token
from app.database.mysql import get_db
from app.models import User


def seed_user(client, email="owner-comments@example.test"):
    gen = client.app.dependency_overrides[get_db]()
    db = next(gen)
    user = User(email=email, full_name="Test User", password_hash="test-only")
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    try:
        next(gen)
    except StopIteration:
        pass
    return user_id


def setup_project_task(client, headers):
    project = client.post("/api/v1/projects", headers=headers, json={"name": "Collaboration"})
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    task = client.post("/api/v1/tasks", headers=headers, json={"project_id": project_id, "title": "Implement comments"})
    assert task.status_code == 201, task.text
    return project_id, task.json()["id"]


def test_comment_crud_and_authorization(client):
    owner_id = seed_user(client)
    owner_headers = {"Authorization": f"Bearer {create_access_token(owner_id)}"}
    _, task_id = setup_project_task(client, owner_headers)

    created = client.post(f"/api/v1/tasks/{task_id}/comments", headers=owner_headers, json={"body": "Initial note"})
    assert created.status_code == 201, created.text
    comment_id = created.json()["id"]
    assert client.get(f"/api/v1/tasks/{task_id}/comments", headers=owner_headers).json()[0]["body"] == "Initial note"
    updated = client.patch(f"/api/v1/comments/{comment_id}", headers=owner_headers, json={"body": "Updated note"})
    assert updated.status_code == 200 and updated.json()["body"] == "Updated note"

    outsider_id = seed_user(client, "outsider-comments@example.test")
    outsider_headers = {"Authorization": f"Bearer {create_access_token(outsider_id)}"}
    assert client.get(f"/api/v1/tasks/{task_id}/comments", headers=outsider_headers).status_code == 403
    assert client.delete(f"/api/v1/comments/{comment_id}", headers=outsider_headers).status_code == 403
    assert client.delete(f"/api/v1/comments/{comment_id}", headers=owner_headers).status_code == 204


def test_label_crud_and_task_association(client):
    user_id = seed_user(client, "labels-owner@example.test")
    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
    project_id, task_id = setup_project_task(client, headers)

    created = client.post(f"/api/v1/projects/{project_id}/labels", headers=headers, json={"name": "Backend", "color": "#123ABC"})
    assert created.status_code == 201, created.text
    label_id = created.json()["id"]
    assert client.get(f"/api/v1/projects/{project_id}/labels", headers=headers).json()[0]["name"] == "Backend"
    assert client.post(f"/api/v1/tasks/{task_id}/labels/{label_id}", headers=headers).status_code == 204
    assert client.post(f"/api/v1/tasks/{task_id}/labels/{label_id}", headers=headers).status_code == 204
    updated = client.patch(f"/api/v1/labels/{label_id}", headers=headers, json={"name": "API", "color": "#ABCDEF"})
    assert updated.status_code == 200 and updated.json()["name"] == "API"
    assert client.delete(f"/api/v1/tasks/{task_id}/labels/{label_id}", headers=headers).status_code == 204
    assert client.delete(f"/api/v1/labels/{label_id}", headers=headers).status_code == 204


def test_label_validation_and_missing_resources(client):
    user_id = seed_user(client, "labels-validation@example.test")
    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
    project_id, task_id = setup_project_task(client, headers)
    invalid = client.post(f"/api/v1/projects/{project_id}/labels", headers=headers, json={"name": "Invalid", "color": "red"})
    assert invalid.status_code == 422
    assert client.get("/api/v1/tasks/99999/comments", headers=headers).status_code == 404
    assert client.delete("/api/v1/labels/99999", headers=headers).status_code == 404


def test_task_label_listing_and_due_date_update(client):
    user_id = seed_user(client, "task-label-due@example.test")
    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
    project_id, task_id = setup_project_task(client, headers)
    label = client.post(f"/api/v1/projects/{project_id}/labels", headers=headers, json={"name": "Frontend"})
    assert label.status_code == 201, label.text
    label_id = label.json()["id"]
    assert client.get(f"/api/v1/tasks/{task_id}/labels", headers=headers).json() == []
    assert client.post(f"/api/v1/tasks/{task_id}/labels/{label_id}", headers=headers).status_code == 204
    listed = client.get(f"/api/v1/tasks/{task_id}/labels", headers=headers)
    assert listed.status_code == 200 and listed.json()[0]["id"] == label_id

    due = client.patch(f"/api/v1/tasks/{task_id}", headers=headers, json={"due_at": "2027-01-15T12:00:00Z"})
    assert due.status_code == 200 and due.json()["due_at"] == "2027-01-15T12:00:00+00:00"
    cleared = client.patch(f"/api/v1/tasks/{task_id}", headers=headers, json={"due_at": None})
    assert cleared.status_code == 200 and cleared.json()["due_at"] is None


def test_project_activity_requires_membership_and_returns_projection(client, monkeypatch):
    from datetime import datetime, timezone
    import app.api.v1.routes as routes

    user_id = seed_user(client, "activity-owner@example.test")
    headers = {"Authorization": f"Bearer {create_access_token(user_id)}"}
    project = client.post("/api/v1/projects", headers=headers, json={"name": "Activity"})
    project_id = project.json()["id"]

    class Cursor:
        def sort(self, *_args): return self
        def limit(self, *_args): return self
        def __iter__(self):
            return iter([{"event_id": "evt-1", "event_type": "project.created", "payload": {"project_id": project_id}, "occurred_at": datetime.now(timezone.utc)}])

    class Collection:
        def find(self, query, projection):
            assert query == {"payload.project_id": project_id}
            assert projection["_id"] == 0
            return Cursor()

    class Database:
        def __getitem__(self, name):
            assert name == "activity_events"
            return Collection()

    monkeypatch.setattr(routes, "get_mongo", lambda: Database())
    response = client.get(f"/api/v1/projects/{project_id}/activity", headers=headers)
    assert response.status_code == 200 and response.json()[0]["event_id"] == "evt-1"

    outsider_id = seed_user(client, "activity-outsider@example.test")
    outsider_headers = {"Authorization": f"Bearer {create_access_token(outsider_id)}"}
    assert client.get(f"/api/v1/projects/{project_id}/activity", headers=outsider_headers).status_code == 403
    assert client.get(f"/api/v1/projects/{project_id}/activity?limit=500", headers=headers).status_code == 422


def test_project_member_management_and_role_authorization(client):
    owner_id = seed_user(client, "members-owner@example.com")
    member_id = seed_user(client, "members-user@example.com")
    outsider_id = seed_user(client, "members-outsider@example.com")
    owner_headers = {"Authorization": f"Bearer {create_access_token(owner_id)}"}
    member_headers = {"Authorization": f"Bearer {create_access_token(member_id)}"}
    outsider_headers = {"Authorization": f"Bearer {create_access_token(outsider_id)}"}
    project = client.post("/api/v1/projects", headers=owner_headers, json={"name": "Member management"})
    project_id = project.json()["id"]

    added = client.post(f"/api/v1/projects/{project_id}/members", headers=owner_headers,
                        json={"email": "members-user@example.com", "role": "MEMBER"})
    assert added.status_code == 201, added.text
    member_record = added.json()
    assert member_record["user_id"] == member_id and member_record["role"] == "MEMBER"
    assert client.post(f"/api/v1/projects/{project_id}/members", headers=owner_headers,
                       json={"email": "members-user@example.com"}).status_code == 409
    assert client.get(f"/api/v1/projects/{project_id}/members", headers=member_headers).status_code == 200
    assert client.get(f"/api/v1/projects/{project_id}/members", headers=outsider_headers).status_code == 403

    promoted = client.patch(f"/api/v1/projects/{project_id}/members/{member_record['id']}",
                            headers=owner_headers, json={"role": "PROJECT_MANAGER"})
    assert promoted.status_code == 200 and promoted.json()["role"] == "PROJECT_MANAGER"

    added_by_manager = client.post(f"/api/v1/projects/{project_id}/members", headers=member_headers,
                                   json={"email": "members-outsider@example.com", "role": "MEMBER"})
    assert added_by_manager.status_code == 201
    outsider_record = added_by_manager.json()
    assert client.patch(f"/api/v1/projects/{project_id}/members/{outsider_record['id']}",
                        headers=member_headers, json={"role": "PROJECT_MANAGER"}).status_code == 403
    assert client.delete(f"/api/v1/projects/{project_id}/members/{member_record['id']}", headers=member_headers).status_code == 403
    assert client.delete(f"/api/v1/projects/{project_id}/members/{outsider_record['id']}", headers=member_headers).status_code == 204
    assert client.delete(f"/api/v1/projects/{project_id}/members/{member_record['id']}", headers=owner_headers).status_code == 204

    members = client.get(f"/api/v1/projects/{project_id}/members", headers=owner_headers).json()
    owner_record = next(item for item in members if item["user_id"] == owner_id)
    assert owner_record["role"] == "ADMIN"
    assert client.delete(f"/api/v1/projects/{project_id}/members/{owner_record['id']}", headers=owner_headers).status_code == 409
    assert client.post(f"/api/v1/projects/{project_id}/members", headers=owner_headers,
                       json={"email": "not-registered@example.com"}).status_code == 404
