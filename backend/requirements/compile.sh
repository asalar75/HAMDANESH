#!/usr/bin/env bash
# Regenerate requirements/{prod,dev}.lock (hash-pinned) with the pinned uv (requirements/uv.txt).
# Usage (from backend/):  bash requirements/compile.sh [--clean]
#   --clean  ignore the existing lock files (a from-scratch resolve; picks the newest allowed versions)
# Installing from the result stays plain pip:  pip install --require-hashes -r requirements/dev.lock
set -euo pipefail
cd "$(dirname "$0")/.."
tool="$(mktemp -d)"
trap 'rm -rf "$tool"' EXIT
python3 -m venv "$tool/venv"
"$tool/venv/bin/pip" install --quiet --require-virtualenv -r requirements/uv.txt
uv="$tool/venv/bin/uv"
"$uv" --version
[ "${1:-}" = "--clean" ] && rm -f requirements/prod.lock requirements/dev.lock
common=(--python-version 3.13 --python-platform linux --generate-hashes --no-header --no-annotate --quiet)
header() {  # $1 = name, $2 = extra flag text
  cat <<HDR
# Hash-pinned lock for backend/pyproject.toml ($1). Generated, do not edit by hand.
# Regenerate (from backend/):  bash requirements/compile.sh [--clean]   (uv pinned in requirements/uv.txt)
# Install:  pip install --require-hashes -r requirements/$1.lock
# Generated with: $("$uv" --version)
HDR
}
for spec in "prod:" "dev:--extra dev"; do
  name="${spec%%:*}"; extra="${spec#*:}"
  out="requirements/$name.lock"; tmp="$(mktemp)"
  [ -f "$out" ] && grep -v '^#' "$out" > "$tmp" || : > "$tmp"      # keep existing pins unless --clean
  # shellcheck disable=SC2086
  "$uv" pip compile pyproject.toml $extra "${common[@]}" -o "$tmp"
  { header "$name"; cat "$tmp"; } > "$out"; rm -f "$tmp"
done
echo "locks written: requirements/prod.lock requirements/dev.lock"
