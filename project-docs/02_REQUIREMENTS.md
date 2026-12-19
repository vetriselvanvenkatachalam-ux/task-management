# Requirements
## Functional
- Register/login/refresh/logout; secure password hashing.
- CRUD users, projects, members, tasks, comments, labels.
- Task title, description, status, priority, creator, assignee, due date, project and timestamps.
- Filter/paginate by project, assignee, status, priority and due date.
- Activity timeline, flexible metadata, notifications and dashboard metrics.
## Roles
ADMIN: platform administration. PROJECT_MANAGER: manage project and membership. MEMBER: manage permitted tasks. VIEWER: read-only project access.
## Non-functional
Object-level authorization; input validation; least-privilege DB access; secrets outside source; cache outage falls back to MySQL; idempotent activity processing; automated tests; structured logs and recoverable backups.
