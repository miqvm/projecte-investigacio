#!/bin/bash
# Everything that must pass before a commit. Always uses the agent database.
set -euo pipefail
export ENVIRONMENT=AGENT
cd "$(dirname "$0")/.."

uv run ruff check .
uv run ruff format --check .

if ! diff <(uv export --quiet --no-dev --no-hashes --no-header) requirements.txt; then
    echo "requirements.txt is out of date. Run:"
    echo "  uv export --quiet --no-dev --no-hashes --no-header -o requirements.txt"
    exit 1
fi

cd src
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test
