#!/usr/bin/env bash
# Commits only on the working branches of Git Flow, never on main or develop.
set -euo pipefail

allowed='^((feature|hotfix)/[a-z0-9]+(-[a-z0-9]+)*|release/[0-9]+\.[0-9]+\.[0-9]+)$'
branch=${1:-$(git branch --show-current)}

if [[ ! "$branch" =~ $allowed ]]; then
  echo "✘ no commits on '$branch': use feature/<name>, hotfix/<name> or release/<x.y.z>" >&2
  exit 1
fi
