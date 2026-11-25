#!/bin/zsh
cd "$(dirname "$0")" && PYTORCH_ENABLE_MPS_FALLBACK=1 exec .venv/bin/python -W ignore make_video.py "$@"
