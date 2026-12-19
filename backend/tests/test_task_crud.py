from app.database.mysql import get_db
from app.models import User
from app.core.security import create_access_token

def seed_user(client):
    app=client.app
    db_gen=app.dependency_overrides[get_db]()
    db=next(db_gen)
    user=User(email="owner@example.test",full_name="Project Owner",password_hash="test-only")
    db.add(user);db.commit();db.refresh(user)
    uid=user.id
    try: next(db_gen)
    except StopIteration: pass
    return uid

def test_project_and_task_crud(client):
    user_id=seed_user(client)
    headers={"Authorization":f"Bearer {create_access_token(user_id)}"}
    project=client.post("/api/v1/projects",headers=headers,json={"name":"Demo Project","description":"CRUD test"})
    assert project.status_code==201,project.text
    project_id=project.json()["id"]
    listed=client.get("/api/v1/projects",headers=headers)
    assert listed.status_code==200 and listed.json()[0]["id"]==project_id
    created=client.post("/api/v1/tasks",headers=headers,json={"project_id":project_id,"title":"Build API","priority":"HIGH"})
    assert created.status_code==201,created.text
    task_id=created.json()["id"]
    got=client.get(f"/api/v1/projects/{project_id}/tasks",headers=headers)
    assert got.status_code==200 and got.json()[0]["id"]==task_id
    updated=client.patch(f"/api/v1/tasks/{task_id}",headers=headers,json={"status":"IN_PROGRESS"})
    assert updated.status_code==200 and updated.json()["status"]=="IN_PROGRESS"
    deleted=client.delete(f"/api/v1/tasks/{task_id}",headers=headers)
    assert deleted.status_code==204

def test_project_routes_require_identity(client):
    response=client.get("/api/v1/projects")
    assert response.status_code==401

def test_user_without_membership_cannot_read_project_tasks(client):
    owner_id=seed_user(client)
    headers={"Authorization":f"Bearer {create_access_token(owner_id)}"}
    project=client.post("/api/v1/projects",headers=headers,json={"name":"Private"})
    project_id=project.json()["id"]
    # Insert a second account through the test database dependency.
    gen=client.app.dependency_overrides[get_db]();db=next(gen)
    outsider=User(email="outsider@example.test",full_name="Outsider",password_hash="test-only")
    db.add(outsider);db.commit();db.refresh(outsider);outsider_id=outsider.id
    try: next(gen)
    except StopIteration: pass
    denied=client.get(f"/api/v1/projects/{project_id}/tasks",headers={"Authorization":f"Bearer {create_access_token(outsider_id)}"})
    assert denied.status_code==403


def test_project_owner_can_edit_archive_restore_and_delete(client):
    owner_id = seed_user(client)
    headers = {"Authorization": f"Bearer {create_access_token(owner_id)}"}
    project = client.post("/api/v1/projects", headers=headers, json={"name": "Lifecycle", "description": "Before"})
    project_id = project.json()["id"]
    edited = client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"name": "Lifecycle Updated", "description": "After"})
    assert edited.status_code == 200 and edited.json()["name"] == "Lifecycle Updated"
    archived = client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"is_archived": True})
    assert archived.status_code == 200 and archived.json()["is_archived"] is True
    blocked = client.post("/api/v1/tasks", headers=headers, json={"project_id": project_id, "title": "Not allowed"})
    assert blocked.status_code == 409
    restored = client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"is_archived": False})
    assert restored.status_code == 200 and restored.json()["is_archived"] is False
    assert client.post("/api/v1/tasks", headers=headers, json={"project_id": project_id, "title": "Allowed again"}).status_code == 201
    assert client.delete(f"/api/v1/projects/{project_id}", headers=headers).status_code == 204
    assert client.patch(f"/api/v1/projects/{project_id}", headers=headers, json={"name": "Gone"}).status_code == 404


def test_only_project_owner_can_edit_archive_or_delete(client):
    owner_id = seed_user(client)
    owner_headers = {"Authorization": f"Bearer {create_access_token(owner_id)}"}
    project = client.post("/api/v1/projects", headers=owner_headers, json={"name": "Owner only"})
    project_id = project.json()["id"]
    gen = client.app.dependency_overrides[get_db]()
    db = next(gen)
    other = User(email="other-owner@example.test", full_name="Other", password_hash="test-only")
    db.add(other); db.commit(); db.refresh(other); other_id = other.id
    try: next(gen)
    except StopIteration: pass
    other_headers = {"Authorization": f"Bearer {create_access_token(other_id)}"}
    assert client.patch(f"/api/v1/projects/{project_id}", headers=other_headers, json={"name": "Hijack"}).status_code == 403
    assert client.patch(f"/api/v1/projects/{project_id}", headers=other_headers, json={"is_archived": True}).status_code == 403
    assert client.delete(f"/api/v1/projects/{project_id}", headers=other_headers).status_code == 403
    assert client.delete(f"/api/v1/projects/{project_id}", headers=owner_headers).status_code == 204
