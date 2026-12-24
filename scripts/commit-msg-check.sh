#!/usr/bin/env bash
# Conventional Commits, and no authorship given to an AI: commit-msg-check.sh <file>
set -euo pipefail

message=$(grep -v '^#' "$1" || true)
subject=${message%%$'\n'*}
types='feat|fix|refactor|test|docs|chore|perf|build|ci|style|revert'
authorship='^co-authored-by:|generated (with|by)|gerado (por|com) (ia|claude|codex)|🤖'

merging() { git rev-parse --quiet --verify MERGE_HEAD >/dev/null; }

if ! merging && [[ ! "$subject" =~ ^($types)(\([a-z0-9-]+\))?!?:\ .+ ]]; then
  echo "✘ use Conventional Commits, as in \"feat: adiciona perfis\": $subject" >&2
  exit 1
fi
if grep -qiE "$authorship" <<<"$message"; then
  echo "✘ the message gives authorship to an AI" >&2
  exit 1
fi
