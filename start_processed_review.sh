#!/bin/zsh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

START_INDEX="${1:-1}"

exec "$SCRIPT_DIR/.venv-microscopy/bin/python" "$SCRIPT_DIR/annotation_app.py" --start "$START_INDEX" --processed
