def test_register_login_and_me(client):
    payload={"email":"new-user@example.com","full_name":"New User","password":"VeryStrongPass123!"}
    registered=client.post("/api/v1/auth/register",json=payload)
    assert registered.status_code==201,registered.text
    assert "password_hash" not in registered.json()
    duplicate=client.post("/api/v1/auth/register",json=payload)
    assert duplicate.status_code==409
    login=client.post("/api/v1/auth/login",json={"email":payload["email"],"password":payload["password"]})
    assert login.status_code==200,login.text
    assert "access_token" not in login.json()
    assert "taskflow_access" in login.cookies and "taskflow_refresh" in login.cookies
    assert "httponly" in login.headers.get("set-cookie", "").lower()
    me=client.get("/api/v1/auth/me")
    assert me.status_code==200 and me.json()["email"]==payload["email"]
    assert "password_hash" not in me.json()


def test_cookie_auth_requires_csrf_and_refresh_rotates(client):
    payload={"email":"cookie-user@example.com","full_name":"Cookie User","password":"VeryStrongPass123!"}
    assert client.post("/api/v1/auth/register",json=payload).status_code==201
    login=client.post("/api/v1/auth/login",json={"email":payload["email"],"password":payload["password"]})
    assert login.status_code==200
    old_refresh=login.cookies.get("taskflow_refresh")
    csrf=client.cookies.get("taskflow_csrf")
    assert csrf
    denied=client.post("/api/v1/projects",json={"name":"Missing CSRF"})
    assert denied.status_code==403
    allowed=client.post("/api/v1/projects",headers={"X-CSRF-Token":csrf},json={"name":"CSRF protected"})
    assert allowed.status_code==201,allowed.text
    refreshed=client.post("/api/v1/auth/refresh",headers={"X-CSRF-Token":csrf})
    assert refreshed.status_code==200,refreshed.text
    new_refresh=client.cookies.get("taskflow_refresh")
    assert new_refresh and new_refresh != old_refresh
    assert client.get("/api/v1/auth/me").status_code==200
    new_csrf=client.cookies.get("taskflow_csrf")
    logged_out=client.post("/api/v1/auth/logout",headers={"X-CSRF-Token":new_csrf})
    assert logged_out.status_code==204
    assert client.get("/api/v1/auth/me").status_code==401


def test_login_rejects_wrong_password(client):
    payload={"email":"wrong-pass@example.com","full_name":"User","password":"CorrectPassword123!"}
    assert client.post("/api/v1/auth/register",json=payload).status_code==201
    response=client.post("/api/v1/auth/login",json={"email":payload["email"],"password":"WrongPassword123!"})
    assert response.status_code==401

def test_protected_route_rejects_missing_and_invalid_token(client):
    assert client.get("/api/v1/projects").status_code==401
    assert client.get("/api/v1/projects",headers={"Authorization":"Bearer invalid"}).status_code==401
