# Test Cases
- Health endpoint returns 200 and service status.
- Invalid task input returns 422.
- Unauthenticated requests return 401.
- Non-member cannot read or mutate project tasks.
- Assignee must be a project member.
- Task update commits MySQL transaction and invalidates cache.
- Duplicate outbox event does not duplicate activity.
- Redis outage falls back to MySQL.
