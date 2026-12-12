#!/usr/bin/env bash
# Real-stack smoke test (needs Docker Engine + Compose v2 and access to the image registries).
# Uses only the fake dev values from .env.example. Never removes volumes.
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -f .env ] || cp .env.example .env
dc() { docker compose --env-file .env -f deploy/compose/compose.dev.yml "$@"; }

on_exit() {
  rc=$?
  if [ "$rc" -ne 0 ]; then echo "::group::compose ps/logs (failure)"; dc ps -a || true; dc logs --no-color --tail=80 || true; echo "::endgroup::"; fi
  dc down --remove-orphans || true      # no -v: named volumes are preserved on purpose
  exit "$rc"
}
trap on_exit EXIT

docker version --format 'docker {{.Server.Version}}'; docker compose version
dc config --quiet && echo "compose config: OK"

# MinIO is intentionally NOT started here: the pinned image tag is not pullable from the registry
# (upstream stopped publishing images). Open owner decision: docs/DECISIONS.md V-04 / P-15.
SERVICES="db redis migrate backend worker beat"
echo "minio: NOT VERIFIED (image not pullable; owner decision pending)"
# shellcheck disable=SC2086
dc up --build -d --wait --wait-timeout 300 $SERVICES
dc ps -a

mig=$(dc ps -a -q migrate)
[ "$(docker inspect -f '{{.State.ExitCode}}' "$mig")" = "0" ] && echo "migrate: exit 0"

for s in db redis backend worker beat; do
  cid=$(dc ps -q "$s")
  state=$(docker inspect -f '{{.State.Status}}' "$cid")
  health=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$cid")
  restarts=$(docker inspect -f '{{.RestartCount}}' "$cid")
  echo "$s: state=$state health=$health restarts=$restarts"
  [ "$state" = "running" ] && [ "$restarts" = "0" ]
  [ "$health" = "healthy" ] || [ "$health" = "none" ]
done

base=http://localhost:8000/api/v1
curl -fsS "$base/health/live"; echo
curl -fsS "$base/health/ready"; echo
curl -fsS "$base/schema/" | head -n 3

# Logs: no Python tracebacks, no secret values (the fake dev values are checked as canaries).
logs=$(dc logs --no-color 2>&1)
if grep -q "Traceback" <<<"$logs"; then echo "traceback found in logs"; exit 1; fi
for v in DJANGO_SECRET_KEY POSTGRES_PASSWORD MINIO_ROOT_PASSWORD; do
  val=$(grep -E "^$v=" .env | cut -d= -f2-)
  if grep -qF -- "$val" <<<"$logs"; then echo "secret value of $v leaked into logs"; exit 1; fi
done
echo "logs: clean"

# Real dependency outage and recovery: readiness must drop to 503 (without leaking connection
# details) while liveness stays 200, and must recover once the dependency is back.
code() { curl -s -o /dev/null -w '%{http_code}' "$base/health/$1"; }
wait_code() {  # wait_code <expected-http-code> <live|ready>; bounded retry, no fixed sleeps
  for _ in $(seq 1 30); do [ "$(code "$2")" = "$1" ] && return 0; sleep 2; done
  echo "timeout: health/$2 never returned $1"; return 1
}
for dep in redis db; do
  dc stop "$dep"
  wait_code 503 ready
  [ "$(code live)" = "200" ]
  body=$(curl -s "$base/health/ready")
  if grep -qiE "redis://|postgres://|password" <<<"$body"; then echo "connection details leaked: $body"; exit 1; fi
  echo "$dep down: ready=503 live=200 (no connection details in body)"
  dc start "$dep"
  wait_code 200 ready
  echo "$dep recovered: ready=200"
done

# Outage logs may legitimately contain errors, but must still never contain secret values.
logs=$(dc logs --no-color 2>&1)
for v in DJANGO_SECRET_KEY POSTGRES_PASSWORD; do
  val=$(grep -E "^$v=" .env | cut -d= -f2-)
  if grep -qF -- "$val" <<<"$logs"; then echo "secret value of $v leaked into logs after outage"; exit 1; fi
done
echo "logs after outage: no secret values"

dc down --remove-orphans
docker volume ls --format '{{.Name}}' | grep -q 'hamdanesh-dev_pgdata' && echo "volume pgdata preserved after down"
trap - EXIT
