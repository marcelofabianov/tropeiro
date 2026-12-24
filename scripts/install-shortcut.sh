#!/usr/bin/env bash
# Adds the application to the GNOME menu, pointing to this folder.
set -euo pipefail
cd "$(dirname "$0")/.."

root=$(pwd -P)
folder="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
file="$folder/io.github.marcelofabianov.Tropeiro.desktop"

mkdir -p "$folder"
content=$(<assets/tropeiro.desktop.in)
printf '%s\n' "${content//@ROOT@/$root}" >"$file"
desktop-file-validate "$file"
echo "$file"
