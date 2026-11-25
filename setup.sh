#!/bin/zsh
# One-time setup: creates .venv (Python 3.11) and installs everything. Needs ffmpeg on PATH.
set -e; cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found. Install it:  brew install ffmpeg"; exit 1; }
PY=$(command -v python3.11 || true); [ -z "$PY" ] && { echo "Python 3.11 not found. Install it:  brew install python@3.11"; exit 1; }
$PY -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -r requirements.txt
echo "Setup done. Start the UI with ./run.sh"
