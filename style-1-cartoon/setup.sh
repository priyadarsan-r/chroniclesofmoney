#!/bin/sh
# One-time setup: Python packages, a headless browser, and the free voice model (about 350 MB). Needs ffmpeg.
set -e; cd "$(dirname "$0")"
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/playwright install chromium
mkdir -p models; U=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -f models/kokoro.onnx ] || curl -fL -o models/kokoro.onnx $U/kokoro-v1.0.onnx
[ -f models/voices.bin ] || curl -fL -o models/voices.bin $U/voices-v1.0.bin
