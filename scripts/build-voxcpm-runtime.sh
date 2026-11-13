#!/bin/bash
# Freeze the VoxCPM2 runtime (native/voxcpm-server) into one onedir folder,
# build/voxcpm-runtime/voxcpm-server/, for the readers who choose a VoxCPM2
# voice. It is not bundled with the app (about 420 MB); the engine looks for
# it in its models folder, under voxcpm-runtime/.
#
#   VOXCPM_PYTHON=/path/to/python ./scripts/build-voxcpm-runtime.sh
#
# VOXCPM_PYTHON is a Python 3.12 that already has native/voxcpm-server/
# requirements.txt installed (arm64, macOS 15+). Measured 2026-11-13: the
# frozen server runs with Metal from `env -i`, offline, real-time factor ~0.35
# on an M4 Max; its very first launch takes ~30 s, later ones ~2 s.
set -euo pipefail
project_root="$(cd "$(dirname "$0")/.." && pwd)"
python="${VOXCPM_PYTHON:?set VOXCPM_PYTHON to a Python with native/voxcpm-server/requirements.txt}"
work="$project_root/build/voxcpm-runtime"
mkdir -p "$work"
"$python" -m PyInstaller --noconfirm --clean --onedir \
  --name voxcpm-server \
  --collect-all mlx --collect-all mlx_audio \
  --distpath "$work" --workpath "$work/pyinstaller" --specpath "$work" \
  "$project_root/native/voxcpm-server/voxcpm_server.py" >"$work/build.log" 2>&1 \
  || { tail -20 "$work/build.log" >&2; exit 1; }
echo "voxcpm runtime: $(du -sh "$work/voxcpm-server" | cut -f1) at $work/voxcpm-server"
