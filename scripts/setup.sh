#!/usr/bin/env bash
# Prepares development: tools in .venv and the git hooks.
set -euo pipefail
cd "$(dirname "$0")/.."

# PyGObject comes from the distribution, so .venv must see the system packages.
[[ -d .venv ]] || uv venv --quiet --system-site-packages --python /usr/bin/python3 .venv
uv sync --quiet --locked
git config core.hooksPath .githooks
