#!/usr/bin/env bash
# Runs a group of tests in parallel parts: test.sh <unit|integration|e2e> [parts]
set -euo pipefail
cd "$(dirname "$0")/.."

group=${1:?usage: test.sh <unit|integration|e2e> [parts]}
parts=${2:-1}
logs=$(mktemp -d)
trap 'rm -rf "$logs"' EXIT

pids=()
for ((part = 1; part <= parts; part++)); do
  timeout 100 .venv/bin/coverage run -m pytest "tests/$group" --shard "$part/$parts" \
    >"$logs/$part" 2>&1 &
  pids+=($!)
done

failed=0
for index in "${!pids[@]}"; do
  log="$logs/$((index + 1))"
  if wait "${pids[$index]}"; then
    echo "$group $((index + 1))/$parts: $(tail -n 1 "$log")"
  else
    failed=1
    cat "$log"
  fi
done
exit "$failed"
