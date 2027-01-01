"""The VoxCPM2 runtime ReadEase downloads: one pinned `tar.xz` of the frozen
`voxcpm-server` (scripts/build-voxcpm-runtime.sh).

Each app version pins exactly one runtime: its version, address, SHA-256, size
and unpacked size are the constants below. A runtime counts as installed only
when its `ready.json` equals the pin. With an empty pin `has_pin()` is false,
nothing is ever fetched, and a runtime put on this Mac by hand works under the
old rule (an executable file).

Install is one safe sequence: fetch through the shared hash-checking fetcher,
unpack into `voxcpm-runtime/.staging-*` (the `data` tar filter, our own checks
on top, a size cap, a cancel point per entry), run `voxcpm-server --version`
from staging, swap it into place keeping the old folder until then, and write
`ready.json` last. Any failure, or a cancel, removes the staging folder and
leaves the old runtime as it was.
"""

from __future__ import annotations

import errno
import json
import os
import posixpath
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Callable

from vieneu_reader.speech.kokoro import EnglishModelError, _fetch
from vieneu_reader.speech.voxcpm.model import (
    DISK_MESSAGE, FAILED_MESSAGE, MISMATCH_MESSAGE, NO_RUNTIME_MESSAGE, START_MESSAGE, VoxcpmModelError,
)

# ---- the pin ----------------------------------------------------------------

#: What `voxcpm-server --version` prints and the ready line reports. The frozen
#: server carries its own copy (native/voxcpm-server/voxcpm_server.py); a test
#: keeps the two equal. Bump with every runtime that is published. The first
#: one is "2": "1" keyed the audio of a hand-installed runtime (`+rt-1`) for a
#: while, and a published "1" would replay it.
RUNTIME_VERSION = "2"
URL = "https://github.com/wblekhoa/readease/releases/download/voxcpm-runtime-2/voxcpm-runtime-2-arm64.tar.xz"
SHA256 = "f0f02004ecb31bc7d19e7f5462c655f864e27311488f5894bb40281f63f77bc0"
#: The archive's size, for the progress bar and the disk check.
BYTES = 79_982_796
#: The sum of its regular files' sizes once unpacked (the build script prints
#: it), for the disk check and the unpack's size cap.
UNPACKED_BYTES = 361_243_629

#: Tests may point the fetch at a local server. Only the address: the hash is
#: the constant above, never read from the environment.
URL_ENV = "READEASE_VOXCPM_RUNTIME_URL"

# ---- where it lives ---------------------------------------------------------

DIRECTORY = "voxcpm-runtime"
EXECUTABLE = Path("voxcpm-server") / "voxcpm-server"
MARKER = "ready.json"
_TOP = "voxcpm-server"
_STAGING = ".staging-"
_DOWNLOAD = ".download-"
_ARCHIVE = ".download-runtime.tar.xz"

# ---- limits -----------------------------------------------------------------

#: The download's share of the install's progress; the unpack takes the rest.
DOWNLOAD_SHARE = 0.85
_UNPACK_END = 0.98
#: What an archive may unpack to beyond UNPACKED_BYTES (zip-bomb guard).
UNPACK_MARGIN = 64 << 20
#: The real runtime holds a few thousand entries.
MAX_MEMBERS = 100_000
#: The first launch of a freshly unpacked build can be slow (macOS scans it
#: once; measured 30.9 s on an M4 Max); `--version` loads no model. The same
#: allowance as the engine's own start.
VERSION_TIMEOUT_SECONDS = 180.0
#: How often the `--version` wait looks for a cancel.
_VERSION_POLL_SECONDS = 0.1
#: The tar `data` filter was fixed for link and path escapes in 3.13.4 [from
#: training - may be stale]; an older Python must not unpack a download.
PYTHON_FLOOR = (3, 13, 4)


def _below_floor() -> bool:
    """Whether this Python is older than the floor; says why on stderr (the
    user sees one fixed sentence, the cause goes to the log)."""

    version = tuple(sys.version_info[:3])
    if version >= PYTHON_FLOOR:
        return False
    wanted = ".".join(map(str, PYTHON_FLOOR))
    print(f"VoxCPM2 runtime: Python {'.'.join(map(str, version))} is older than {wanted}, "
          "whose tar data filter the unpack needs", file=sys.stderr)
    return True


def has_pin() -> bool:
    """Whether this build pins a runtime it can download."""

    return bool(
        URL and re.fullmatch(r"[0-9a-f]{64}", SHA256) and BYTES > 0 and UNPACKED_BYTES > 0
    )


def download_url() -> str:
    return os.environ.get(URL_ENV) or URL


def _root(models_path: Path) -> Path:
    return Path(models_path) / DIRECTORY


def _has_executable(models_path: Path) -> bool:
    path = _root(models_path) / EXECUTABLE
    return path.is_file() and os.access(path, os.X_OK)


def is_current(models_path: Path) -> bool:
    """With a pin: the marker equals it, and the executable is there. With no
    pin: the old rule, an executable file, so a runtime put there by hand
    keeps working."""

    if not _has_executable(models_path):
        return False
    if not has_pin():
        return True
    try:
        marker = json.loads((_root(models_path) / MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return marker == {"version": RUNTIME_VERSION, "sha256": SHA256}


def sweep(models_path: Path) -> None:
    """A cut-off install leaves a `.staging-*` folder (hundreds of MB) or a
    `.download-*` file; the next job sweeps them, as it does the weights'."""

    root = _root(models_path)
    try:
        entries = list(root.iterdir())
    except OSError:
        return
    for entry in entries:
        if not entry.name.startswith((_STAGING, _DOWNLOAD)):
            continue
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink(missing_ok=True)
        except OSError:
            pass  # what is left is swept next time


def installed_size(models_path: Path) -> int:
    """The runtime on disk: no links, no staging folder, no cut-off download."""

    root = _root(models_path)
    total = 0
    try:
        if not root.is_dir() or root.is_symlink():
            return 0
        for path in root.rglob("*"):
            top = path.relative_to(root).parts[0]
            if top.startswith((_STAGING, _DOWNLOAD)):
                continue
            if path.is_file() and not path.is_symlink():
                total += path.stat().st_size
    except OSError:
        pass
    return total


def remove(models_path: Path) -> bool:
    root = _root(models_path)
    if root.is_symlink():
        raise ValueError("refusing to remove an unexpected path")
    try:
        shutil.rmtree(root)
    except FileNotFoundError:
        return False
    return True


# ---- install ----------------------------------------------------------------


class _Unsafe(Exception):
    """The archive holds something this installer will not unpack."""


def _failure(error: BaseException) -> VoxcpmModelError:
    if isinstance(error, OSError) and error.errno == errno.ENOSPC:
        return VoxcpmModelError(DISK_MESSAGE)
    return VoxcpmModelError(FAILED_MESSAGE)


def install(
    models_path: Path,
    progress: Callable[[float], None],
    *,
    fetch: Callable[..., None] = _fetch,
) -> None:
    """Fetch and install the pinned runtime. `progress` gets 0..1 and is the
    cancel point: whatever it raises (a cancel is a BaseException) ends the
    install after the cleanup in `finally`."""

    if not has_pin():
        raise VoxcpmModelError(FAILED_MESSAGE)
    if _below_floor():
        raise VoxcpmModelError(NO_RUNTIME_MESSAGE)  # before any byte is fetched
    root = _root(models_path)
    if root.is_symlink():
        raise VoxcpmModelError(FAILED_MESSAGE)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    sweep(models_path)
    archive = root / _ARCHIVE
    staging = Path(tempfile.mkdtemp(prefix=_STAGING, dir=root))
    try:
        progress(0.0)

        def landed(count: int) -> None:
            progress(DOWNLOAD_SHARE * min(count, BYTES) / BYTES)

        try:
            fetch(download_url(), archive, SHA256, landed, expected_bytes=BYTES)
        except EnglishModelError as error:  # the shared fetcher's hash mismatch
            raise VoxcpmModelError(MISMATCH_MESSAGE) from error
        except Exception as error:  # a cancel is a BaseException and passes through
            raise _failure(error) from error
        try:
            _unpack(archive, staging, progress)
        except VoxcpmModelError:
            raise
        except Exception as error:  # noqa: BLE001 - unsafe, damaged or out of space; a cancel passes
            raise _failure(error) from error
        archive.unlink(missing_ok=True)  # its 87 MB are not needed past here
        _check_version(staging / _TOP / _TOP, lambda: progress(_UNPACK_END))
        progress(_UNPACK_END + 0.01)
        _swap(root, staging)
        progress(1.0)
    finally:
        archive.unlink(missing_ok=True)
        shutil.rmtree(staging, ignore_errors=True)


def _folded(name: str) -> str:
    return unicodedata.normalize("NFD", name).casefold()


def _checked(member: tarfile.TarInfo, links: set[str]) -> None:
    """Our own refusals, before the `data` filter's: that filter strips a
    leading slash instead of refusing it, and cannot know our one top folder.
    `links` holds the symlinks met so far: nothing may be written below one,
    since a link checked by its name alone can be made to point anywhere by
    a path that runs through an earlier link. Names are compared as APFS
    does, ignoring case and Unicode form, so `S -> .` then `s/t` is caught."""

    name = member.name
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or "\\" in name:
        raise _Unsafe(f"unsafe name {name!r}")
    if path.parts[0] != _TOP:
        raise _Unsafe(f"{name!r} is outside {_TOP}/")
    for depth in range(1, len(path.parts)):
        if _folded("/".join(path.parts[:depth])) in links:
            raise _Unsafe(f"{name!r} passes through a link")
    if member.isreg() or member.isdir():
        return
    if member.issym():
        target = member.linkname
        if not target or PurePosixPath(target).is_absolute():
            raise _Unsafe(f"{name!r} links to {target!r}")
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
        if resolved != _TOP and not resolved.startswith(_TOP + "/"):
            raise _Unsafe(f"{name!r} links outside the folder")
        links.add(_folded("/".join(path.parts)))
        return
    raise _Unsafe(f"{name!r} is a hard link or a special file")


def _unpack(
    archive: Path,
    staging: Path,
    progress: Callable[[float], None],
    limit: int | None = None,
) -> None:
    limit = UNPACKED_BYTES + UNPACK_MARGIN if limit is None else limit
    total = max(UNPACKED_BYTES, 1)
    done = 0
    count = 0
    links: set[str] = set()
    with tarfile.open(archive, mode="r|xz") as tar:
        for member in tar:
            count += 1
            if count > MAX_MEMBERS:
                raise _Unsafe("too many entries")
            _checked(member, links)
            if member.isreg():
                done += member.size
                if done > limit:
                    raise _Unsafe("the archive unpacks past its pinned size")
            # The cancel point: once per entry, before it is written.
            progress(DOWNLOAD_SHARE + (_UNPACK_END - DOWNLOAD_SHARE) * min(done, total) / total)
            tar.extract(member, path=staging, filter="data")


#: What `check_unpack` allows an archive to hold before a pin says how much.
_CHECK_LIMIT = 4 << 30


def check_unpack(archive: Path, destination: Path) -> None:
    """Unpack `archive` into the existing folder `destination` exactly as the
    install does (the same checks, the `data` filter, the size cap), for the
    build script's `verify` step. Raises `_Unsafe` (or a `tarfile` error) on
    anything the install would refuse."""

    if _below_floor():
        raise _Unsafe("this Python is older than the tar data filter's fixes")
    _unpack(archive, destination, lambda fraction: None, UNPACKED_BYTES + UNPACK_MARGIN if UNPACKED_BYTES else _CHECK_LIMIT)


def _kill_group(process: subprocess.Popen) -> None:
    """Kill the runtime's whole group, whether or not it has exited: a child
    it left behind may hold its output. No group left is no error."""

    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        if process.poll() is None:
            process.kill()


def _check_version(executable: Path, cancel_point: Callable[[], None] = lambda: None) -> None:
    """The unpacked runtime must run and say the pinned version, before it is
    allowed anywhere near the real folder. `cancel_point` runs every tenth of
    a second while it is waited on: whatever it raises (a cancel) kills the
    runtime and its children and propagates."""

    environment = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    if not (executable.is_file() and os.access(executable, os.X_OK)):
        raise VoxcpmModelError(START_MESSAGE)
    try:
        process = subprocess.Popen(
            [str(executable), "--version"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors="replace",
            env=environment,
            start_new_session=True,  # one group, so a hung child cannot outlive the kill
        )
    except OSError as error:
        raise VoxcpmModelError(START_MESSAGE) from error
    deadline = time.monotonic() + VERSION_TIMEOUT_SECONDS
    group_stopped = False
    try:
        while True:
            cancel_point()
            left = deadline - time.monotonic()
            if left <= 0:
                raise VoxcpmModelError(START_MESSAGE)
            try:
                output, _ = process.communicate(timeout=min(_VERSION_POLL_SECONDS, left))
                break
            except subprocess.TimeoutExpired:
                if not group_stopped and process.poll() is not None:
                    # It exited but a child still holds its output open: stop
                    # the group once. A child that left the group keeps the
                    # output, so the wait goes on under the same timeout and
                    # cancel point; the output is read when it closes.
                    _kill_group(process)
                    group_stopped = True
    finally:
        _kill_group(process)
        process.wait()
        if process.stdout is not None:
            process.stdout.close()
    if process.returncode != 0 or output.strip() != RUNTIME_VERSION:
        raise VoxcpmModelError(START_MESSAGE)


def _swap(root: Path, staging: Path) -> None:
    """Put the staged runtime in place, the old folder kept until it is."""

    target = root / _TOP
    marker = root / MARKER
    marker.unlink(missing_ok=True)  # a half-swapped folder must read as absent
    retired = None
    try:
        if target.exists() or target.is_symlink():
            retired = root / f"{_STAGING}old-{secrets.token_hex(4)}"
            os.rename(target, retired)
        try:
            os.rename(staging / _TOP, target)
        except OSError:
            if retired is not None:
                old, retired = retired, None  # from here the finally must not delete it
                os.rename(old, target)
            raise
        temporary = root / f"{_DOWNLOAD}marker.tmp"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"version": RUNTIME_VERSION, "sha256": SHA256}))
        os.replace(temporary, marker)  # last: ready only now
    except OSError as error:
        raise _failure(error) from error
    finally:
        if retired is not None:
            shutil.rmtree(retired, ignore_errors=True)
