#!/usr/bin/env bash
# One-time setup in a fresh session: Python deps + Kokoro voice model (Apache-2.0).
set -e
pip install --break-system-packages -q pycairo kokoro-onnx soundfile scipy numpy
mkdir -p models
[ -f models/kokoro.onnx ] || curl -sSL -o models/kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f models/voices.bin ] || curl -sSL -o models/voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
echo "setup ok"
