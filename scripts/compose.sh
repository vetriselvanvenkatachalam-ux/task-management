#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export DOCKER_CONFIG="${TASK_DOCKER_CONFIG:-/tmp/task-management-docker-config}"
mkdir -p "$DOCKER_CONFIG"
if [[ ! -f "$DOCKER_CONFIG/config.json" ]]; then
  printf '{"auths":{}}\n' > "$DOCKER_CONFIG/config.json"
fi
exec docker compose -f "$ROOT/infrastructure/docker-compose.yml" "$@"
