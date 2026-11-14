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
#                                                (READEASE_PYTHON: the Python that runs the
#                                                 engine's own unpack checks; default .venv)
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
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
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

# What the archive carries of the builder: nothing. Owner fields are fixed
# (root:wheel, 0:0) so no account name or uid of this Mac reaches a header, and
# no extended attributes, AppleDouble files, ACLs or file flags are written.
TAR_PACKAGE_FLAGS=(
  --uid 0 --gid 0 --uname root --gname wheel
  --no-xattrs --no-mac-metadata --no-acls --no-fflags
)

# One top folder, voxcpm-server/, in a tar.xz. COPYFILE_DISABLE keeps macOS
# from adding `._*` AppleDouble files; the two relative symlinks
# (libmlx.dylib, libjaccl.dylib) are kept as links, which zip would lose.
package() {
  [ -x "$folder/voxcpm-server" ] || { echo "no built runtime at $folder: run build first" >&2; exit 1; }
  local archive
  archive="$(archive_path)"
  rm -f "$archive"
  COPYFILE_DISABLE=1 tar "${TAR_PACKAGE_FLAGS[@]}" -C "$work" -cJf "$archive" voxcpm-server
  echo "archive:        ${archive#"$project_root"/}"
  echo "SHA256:         $(shasum -a 256 "$archive" | cut -d' ' -f1)"
  echo "BYTES:          $(stat -f %z "$archive")"
  echo "UNPACKED_BYTES: $(unpacked_bytes "$folder")"
  echo "RUNTIME_VERSION: $(pinned_version)"
}

# grep as a yes/no question about a file: 0 a match, 1 none; any other
# status (an error) stops the script rather than read as "none".
has() {
  local status=0
  grep -q "$@" || status=$?
  [ "$status" -le 1 ] || { echo "verify: grep failed ($status)" >&2; exit 1; }
  return "$status"
}

# The names, from one listing kept in a file (a pipe into `grep -q` reads a
# match as a failure under pipefail): one top folder, no absolute or parent
# entry (AppleDouble files: see check_unpack).
check_names() {
  local listing
  listing="$(mktemp)"
  tar -tJf "$1" >"$listing" || { rm -f "$listing"; echo "verify: cannot list $1" >&2; return 1; }
  if has -Ev '^voxcpm-server(/|$)' "$listing"; then
    rm -f "$listing"; echo "verify: an entry is outside voxcpm-server/" >&2; return 1
  fi
  if has -E '(^|/)\.\./|^/' "$listing"; then
    rm -f "$listing"; echo "verify: an absolute or parent entry" >&2; return 1
  fi
  rm -f "$listing"
}

# Unpack with the engine's own checks (runtime.check_unpack: hard links,
# devices, links out of the folder or written through, setuid, size cap, the
# tar `data` filter), not with `tar -x`, which does none of them.
check_unpack() {
  local python="${READEASE_PYTHON:-$project_root/.venv/bin/python}"
  "$python" -I -B -c '
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from vieneu_reader.speech.voxcpm import runtime
runtime.check_unpack(Path(sys.argv[2]), Path(sys.argv[3]))
' "$project_root/src" "$1" "$2" || { echo "verify: the engine would refuse this archive" >&2; return 1; }
  # bsdtar hides `._*` entries from `tar -t` (it reads them as metadata), so
  # they are looked for in what the engine's unpack wrote.
  if [ -n "$(find "$2" -name '._*' -print -quit)" ]; then
    echo "verify: an AppleDouble entry" >&2; return 1
  fi
}

# Check the archive as the engine will meet it: the names, a fresh unpack by
# the engine's own rules, and `--version` printing the pinned version.
verify() {
  local archive scratch version reported
  archive="$(archive_path)"
  [ -f "$archive" ] || { echo "no archive at $archive: run package first" >&2; exit 1; }
  version="$(pinned_version)"
  [ -n "$version" ] || { echo "RUNTIME_VERSION not found in runtime.py" >&2; exit 1; }
  check_names "$archive" || exit 1
  scratch="$(mktemp -d)"
  trap 'rm -rf "$scratch"' EXIT
  check_unpack "$archive" "$scratch" || exit 1
  echo "symlinks: $(find "$scratch/voxcpm-server" -type l | wc -l | tr -d ' ')"
  reported="$("$scratch/voxcpm-server/voxcpm-server" --version)"
  [ "$reported" = "$version" ] || { echo "verify: runtime says '$reported', pinned '$version'" >&2; exit 1; }
  echo "verify: ok, version $reported, unpacked $(unpacked_bytes "$scratch/voxcpm-server") bytes"
}

# Run only when executed, not when sourced (the tests source it for the checks).
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  case "${1:-build}" in
    build) build ;;
    package) package ;;
    verify) verify ;;
    *) echo "usage: $0 [build|package|verify]" >&2; exit 2 ;;
  esac
fi
