#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT_DIR/.env.production"
COMPOSE_FILE="$ROOT_DIR/infrastructure/docker-compose.production.yml"

# An isolated, empty Docker config avoids invoking desktop credential helpers
# for public image pulls. No registry login is required for this stack.
export DOCKER_CONFIG="${DOCKER_CONFIG:-${XDG_CACHE_HOME:-$HOME/.cache}/task-management-docker-config}"
mkdir -p "$DOCKER_CONFIG"
chmod 700 "$DOCKER_CONFIG"

compose() {
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"
}

init_env() {
  if [[ -e "$ENV_FILE" ]]; then
    echo "Refusing to overwrite existing $ENV_FILE"
    exit 1
  fi
  local origin="${PUBLIC_ORIGIN:-}"
  if [[ -z "$origin" ]]; then
    read -r -p "Public HTTPS origin (example: https://tasks.example.com): " origin
  fi
  origin="${origin%/}"
  if [[ ! "$origin" =~ ^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?$ ]]; then
    echo "PUBLIC_ORIGIN must be an HTTPS origin without a path (example: https://tasks.example.com)."
    exit 1
  fi
  command -v openssl >/dev/null || { echo "openssl is required"; exit 1; }
  umask 077
  {
    printf 'SECRET_KEY=%s\n' "$(openssl rand -hex 32)"
    printf 'MYSQL_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'MYSQL_ROOT_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'REDIS_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'MONGO_ROOT_USERNAME=task_admin\n'
    printf 'MONGO_ROOT_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'MONGO_APP_USERNAME=task_management_app\n'
    printf 'MONGO_APP_PASSWORD=%s\n' "$(openssl rand -hex 32)"
    printf 'PUBLIC_ORIGIN=%s\n' "$origin"
    printf 'WEB_PORT=8080\n'
  } > "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  echo "Created $ENV_FILE with generated credentials (not displayed)."
  echo "Keep this file private and back it up securely."
}

case "${1:-help}" in
  init)
    init_env
    ;;
  config)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose config -q
    echo "Production Compose configuration is valid."
    ;;
  build)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose build api worker web
    ;;
  up)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose up -d --build
    compose ps
    ;;
  ps)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose ps
    ;;
  logs)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose logs -f --tail=100 "${@:2}"
    ;;
  down)
    [[ -f "$ENV_FILE" ]] || { echo "Run '$0 init' first."; exit 1; }
    compose down
    ;;
  help|--help|-h)
    cat <<USAGE
Usage: $0 <command>

  init             Generate strong local credentials (does not print them)
  config           Validate production Compose configuration
  build            Build API, worker, and frontend images
  up               Start the production stack
  ps               Show service status
  logs [service]   Follow service logs
  down             Stop containers (persistent volumes are retained)

Docker uses a private, empty credential configuration for public image pulls;
no Docker Hub password or Linux password is needed for these commands.
USAGE
    ;;
  *)
    echo "Unknown command: $1" >&2
    exit 2
    ;;
esac
