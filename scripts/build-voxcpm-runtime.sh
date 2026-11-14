#!/bin/bash
# Freeze the VoxCPM2 runtime (native/voxcpm-server) into one onedir folder,
# build/voxcpm-runtime/voxcpm-server/, for the readers who choose a VoxCPM2
# voice, then package and check it for download. It is not bundled with the
# app (about 420 MB); the engine downloads the pinned archive into its models
# folder, under voxcpm-runtime/ (src/vieneu_reader/speech/voxcpm/runtime.py).
#
#   VOXCPM_PYTHON=/path/to/python ./scripts/build-voxcpm-runtime.sh [build]
#   ./scripts/build-voxcpm-runtime.sh package    # tar.xz + the numbers to pin
#   ./scripts/build-voxcpm-runtime.sh verify     # check the archive as shipped
#
# VOXCPM_PYTHON is a Python 3.12 that already has native/voxcpm-server/
# requirements.txt installed (arm64, macOS 15+). Measured 2026-11-13: the
# frozen server runs with Metal from `env -i`, offline, real-time factor ~0.35
# on an M4 Max; its very first launch takes ~30 s, later ones ~2 s.
#
# `package` prints the SHA-256, BYTES and UNPACKED_BYTES to put in runtime.py
# with RUNTIME_VERSION and URL. Nothing is signed or uploaded here: signing,
# notarizing and the release are separate, owner-approved steps.
set -euo pipefail
project_root="$(cd "$(dirname "$0")/.." && pwd)"
work="$project_root/build/voxcpm-runtime"
folder="$work/voxcpm-server"

# The version the runtime must report: runtime.py owns it.
pinned_version() {
  sed -n 's/^RUNTIME_VERSION = "\(.*\)"$/\1/p' \
    "$project_root/src/vieneu_reader/speech/voxcpm/runtime.py"
}

archive_path() {
  echo "$work/voxcpm-runtime-$(pinned_version)-arm64.tar.xz"
}

# Sum of the regular files' sizes, the way runtime.py counts UNPACKED_BYTES
# (not `du`, which counts blocks).
unpacked_bytes() {
  find "$1" -type f -exec stat -f %z {} + | awk '{ total += $1 } END { print total + 0 }'
}

build() {
  local python="${VOXCPM_PYTHON:?set VOXCPM_PYTHON to a Python with native/voxcpm-server/requirements.txt}"
  mkdir -p "$work"
  "$python" -m PyInstaller --noconfirm --clean --onedir \
    --name voxcpm-server \
    --collect-all mlx --collect-all mlx_audio \
    --distpath "$work" --workpath "$work/pyinstaller" --specpath "$work" \
    "$project_root/native/voxcpm-server/voxcpm_server.py" >"$work/build.log" 2>&1 \
    || { tail -20 "$work/build.log" >&2; exit 1; }
  echo "voxcpm runtime: $(du -sh "$folder" | cut -f1) at $folder"
}

# One top folder, voxcpm-server/, in a tar.xz. COPYFILE_DISABLE keeps macOS
# from adding `._*` AppleDouble files; the two relative symlinks
# (libmlx.dylib, libjaccl.dylib) are kept as links, which zip would lose.
package() {
  [ -x "$folder/voxcpm-server" ] || { echo "no built runtime at $folder: run build first" >&2; exit 1; }
  local archive
  archive="$(archive_path)"
  rm -f "$archive"
  COPYFILE_DISABLE=1 tar --no-xattrs -C "$work" -cJf "$archive" voxcpm-server
  echo "archive:        $archive"
  echo "SHA256:         $(shasum -a 256 "$archive" | cut -d' ' -f1)"
  echo "BYTES:          $(stat -f %z "$archive")"
  echo "UNPACKED_BYTES: $(unpacked_bytes "$folder")"
  echo "RUNTIME_VERSION: $(pinned_version)"
}

# Check the archive as the engine will meet it: one top folder, no absolute or
# parent paths, no AppleDouble files, the symlinks kept, and a fresh unpack
# that runs `--version` and prints the pinned version.
verify() {
  local archive scratch version
  archive="$(archive_path)"
  [ -f "$archive" ] || { echo "no archive at $archive: run package first" >&2; exit 1; }
  version="$(pinned_version)"
  [ -n "$version" ] || { echo "RUNTIME_VERSION not found in runtime.py" >&2; exit 1; }
  if tar -tJf "$archive" | grep -Ev '^voxcpm-server(/|$)' | grep -q .; then
    echo "verify: an entry is outside voxcpm-server/" >&2; exit 1
  fi
  if tar -tJf "$archive" | grep -Eq '(^|/)\.\./|^/|(^|/)\._'; then
    echo "verify: an absolute, parent or AppleDouble entry" >&2; exit 1
  fi
  echo "symlinks: $(tar -tvJf "$archive" | grep -c '^l')"
  scratch="$(mktemp -d)"
  trap 'rm -rf "$scratch"' EXIT
  tar -xJf "$archive" -C "$scratch"
  local reported
  reported="$("$scratch/voxcpm-server/voxcpm-server" --version)"
  [ "$reported" = "$version" ] || { echo "verify: runtime says '$reported', pinned '$version'" >&2; exit 1; }
  echo "verify: ok, version $reported, unpacked $(unpacked_bytes "$scratch/voxcpm-server") bytes"
}

case "${1:-build}" in
  build) build ;;
  package) package ;;
  verify) verify ;;
  *) echo "usage: $0 [build|package|verify]" >&2; exit 2 ;;
esac
