#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for cmd in uv ffmpeg ffprobe git; do
    command -v "$cmd" >/dev/null || { echo "Thiếu $cmd. Xem README.md" >&2; exit 1; }
done
if [ ! -x .venv/bin/python ]; then uv venv --python 3.11 .venv; fi
.venv/bin/python -c 'import sys; assert sys.version_info[:2]==(3,11), "DVI requires Python 3.11"'
deps=portable/requirements.txt
if [ "$(uname -s)-$(uname -m)" = Darwin-arm64 ]; then deps=portable/requirements-macos-arm64.lock; fi
uv pip install --python .venv/bin/python -r "$deps"
uv pip check --python .venv/bin/python
.venv/bin/python -B -m unittest discover -s tests
echo "Bước tiếp theo, xem README.md để tải hoặc kiểm tra Cohere."
