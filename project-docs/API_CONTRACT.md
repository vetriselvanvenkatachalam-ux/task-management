# API Contract (planned)
Base path: /api/v1
- POST /auth/register, POST /auth/login, POST /auth/refresh
- GET /users/me
- GET/POST /projects; GET/PATCH/DELETE /projects/{project_id}
- POST/DELETE /projects/{project_id}/members/{user_id}
- GET/POST /tasks; GET/PATCH/DELETE /tasks/{task_id}
- GET/POST /tasks/{task_id}/comments
- GET /tasks/{task_id}/activities
- GET /dashboard
Task filters: project_id, assignee_id, status, priority, due_before, due_after, page, page_size.
All endpoints require authentication except register/login/health. Authorization is checked per resource.

## Authentication endpoints
| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | /api/v1/auth/register | No | Create an account |
| POST | /api/v1/auth/login | No | Validate credentials and return a bearer access token |
| GET | /api/v1/auth/me | Bearer JWT | Return the authenticated user's public profile |

Project and task endpoints require a valid Authorization: Bearer access_token header.
