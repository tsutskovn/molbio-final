#!/bin/zsh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ -z "$1" ]; then
  echo "Usage: ./open_annotation_by_index.command 1"
  exit 1
fi

exec "$SCRIPT_DIR/.venv-microscopy/bin/python" "$SCRIPT_DIR/open_annotation_by_index.py" "$1"
