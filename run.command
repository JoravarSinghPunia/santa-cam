#!/bin/bash
# First run sets everything up (a few minutes), later runs start straight away.
cd "$(dirname "$0")" || exit 1
set -e
if ! cmp -s requirements.txt .env/installed.txt; then
  command -v python3 >/dev/null || { echo "Python 3 is needed: install it from python.org, then run this again."; exit 1; }
  echo "Setting up, only when something is new..."
  python3 -m venv .setup
  .setup/bin/python -m pip install -q --upgrade pip uv
  .setup/bin/uv venv -q --allow-existing -p 3.11 .env
  .setup/bin/uv pip install -q -p .env/bin/python -r requirements.txt
  cp requirements.txt .env/installed.txt
fi
if [ ! -f assets/rvm.onnx ]; then
  echo "Downloading the cut-out model (15 MB, first run only)..."
  curl -fL --progress-bar -o assets/rvm.onnx.part https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx
  mv assets/rvm.onnx.part assets/rvm.onnx
fi
exec .env/bin/python santa_cam.py "$@"
