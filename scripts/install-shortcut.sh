#!/usr/bin/env bash
# Adds the application to the GNOME menu, pointing to this folder.
set -euo pipefail
cd "$(dirname "$0")/.."

file=$(scripts/tropeiro --install-shortcut)
desktop-file-validate "$file"
echo "$file"
