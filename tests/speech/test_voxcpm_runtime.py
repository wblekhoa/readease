"""The pinned VoxCPM2 runtime: fetched, checked, unpacked safely and versioned.

Every install here replaces the shipped pin with one of its own, by patching the module constants and a fetcher that copies a local archive.
Nothing touches the network, and the hash is only ever the patched constant.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
import unicodedata
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from vieneu_reader.speech.kokoro import EnglishModelError
from vieneu_reader.speech.voxcpm import model as voxcpm_model
from vieneu_reader.speech.voxcpm import runtime

TOP = "voxcpm-server"
URL = "https://example.invalid/voxcpm-runtime-1.tar.xz"


def server_script(version: str = "1") -> bytes:
    """A stand-in `voxcpm-server`: answers --version, nothing else."""

    return f'#!/bin/sh\nif [ "$1" = "--version" ]; then echo {version}; exit 0; fi\nexit 3\n'.encode()


class Cancelled(BaseException):
    """What the server's progress callback raises on a cancel."""


def archive_of(path: Path, entries) -> Path:
    """A .tar.xz holding `entries`, each a function that adds itself to the tar."""

    with tarfile.open(path, "w:xz") as tar:
        for add in entries:
            add(tar)
    return path


def directory(name: str):
    def add(tar):
        info = tarfile.TarInfo(name)
        info.type = tarfile.DIRTYPE
        info.mode = 0o755
        tar.addfile(info)
    return add


def regular(name: str, data: bytes = b"data", mode: int = 0o644):
    def add(tar):
        info = tarfile.TarInfo(name)
        info.size = len(data)
        info.mode = mode
        tar.addfile(info, io.BytesIO(data))
    return add


def link(name: str, target: str, kind=tarfile.SYMTYPE):
    def add(tar):
        info = tarfile.TarInfo(name)
        info.type = kind
        info.linkname = target
        tar.addfile(info)
    return add


def device(name: str):
    def add(tar):
        info = tarfile.TarInfo(name)
        info.type = tarfile.CHRTYPE
        info.devmajor, info.devminor = 1, 3
        tar.addfile(info)
    return add


def runtime_entries(version: str = "1"):
    """The shape of the real archive: one top folder, an executable, data, and
    a relative symlink inside it (the real one holds two, `libmlx.dylib`)."""

    return [
        directory(TOP),
        regular(f"{TOP}/{TOP}", server_script(version), 0o755),
        directory(f"{TOP}/_internal"),
        regular(f"{TOP}/_internal/libmlx.real", b"L" * 2000),
        link(f"{TOP}/_internal/libmlx.dylib", "libmlx.real"),
    ]


def unpacked_size(path: Path) -> int:
    with tarfile.open(path) as tar:
        return sum(member.size for member in tar if member.isreg())


class RuntimeTestCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.models = self.work / "models"
        self.models.mkdir()
        self.root = self.models / runtime.DIRECTORY
        self.calls: list[tuple[str, str]] = []
        self.caps: list[int | None] = []

    def pin(self, archive: Path, *, version: str = "1", sha256: str | None = None):
        """Pin `archive` for the rest of the test."""

        patches = [
            mock.patch.object(runtime, "RUNTIME_VERSION", version),
            mock.patch.object(runtime, "URL", URL),
            mock.patch.object(runtime, "SHA256", sha256 or hashlib.sha256(archive.read_bytes()).hexdigest()),
            mock.patch.object(runtime, "BYTES", archive.stat().st_size),
            # At least 1: an archive with no regular file is still a pin.
            mock.patch.object(runtime, "UNPACKED_BYTES", max(unpacked_size(archive), 1)),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def fetcher(self, archive: Path):
        """The shared fetcher's contract, from a local file: checks the hash it
        is given, lands the file at `target`, reports the bytes."""

        def fetch(url, target, expected, progress, expected_bytes=None):
            self.calls.append((url, expected))
            self.caps.append(expected_bytes)
            data = archive.read_bytes()
            if expected_bytes is not None and len(data) > expected_bytes:
                raise EnglishModelError("too many bytes")
            if expected is not None and hashlib.sha256(data).hexdigest() != expected:
                raise EnglishModelError("mismatch")
            Path(target).write_bytes(data)
            progress(len(data))
        return fetch

    def install(self, archive: Path, progress=None, **pin):
        self.pin(archive, **pin)
        runtime.install(self.models, progress or (lambda fraction: None), fetch=self.fetcher(archive))

    def make(self, entries, name: str = "runtime.tar.xz") -> Path:
        return archive_of(self.work / name, entries)

    def side_load(self, marker: dict | None = None):
        """A runtime already on this Mac: an executable, and a marker if given."""

        executable = self.root / runtime.EXECUTABLE
        executable.parent.mkdir(parents=True)
        executable.write_bytes(server_script())
        executable.chmod(0o755)
        (executable.parent / "old.txt").write_text("old")
        if marker is not None:
            (self.root / runtime.MARKER).write_text(json.dumps(marker))

    def assert_nothing_installed(self):
        """No runtime, no marker, no staging folder, no archive."""

        leftovers = sorted(path.name for path in self.root.iterdir()) if self.root.exists() else []
        self.assertEqual(leftovers, [])

    def assert_refused(self, entries, *, message=voxcpm_model.FAILED_MESSAGE, **options):
        archive = self.make(entries)
        with self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            self.install(archive, **options)
        self.assertEqual(str(raised.exception), message)
        self.assert_nothing_installed()
        return raised.exception


class PinTests(RuntimeTestCase):
    def test_A4_this_build_pins_the_published_runtime_at_its_own_release_tag(self):
        # The tag names the version, so a new runtime cannot keep an old address.
        self.assertTrue(runtime.has_pin())
        self.assertEqual(
            runtime.URL,
            "https://github.com/wblekhoa/readease/releases/download/"
            f"voxcpm-runtime-{runtime.RUNTIME_VERSION}/voxcpm-runtime-{runtime.RUNTIME_VERSION}-arm64.tar.xz")
        self.assertGreater(runtime.UNPACKED_BYTES, runtime.BYTES)

    def test_A4_without_a_pin_nothing_is_fetched(self):
        fetch = mock.Mock()
        with mock.patch.multiple(runtime, URL="", SHA256="", BYTES=0, UNPACKED_BYTES=0), \
                self.assertRaises(voxcpm_model.VoxcpmModelError):
            runtime.install(self.models, lambda fraction: None, fetch=fetch)
        fetch.assert_not_called()
        self.assertFalse(self.root.exists())

    def test_A4_a_pin_needs_both_the_address_and_the_hash(self):
        digest = "a" * 64
        for url, sha256 in (("", digest), (URL, ""), ("", "")):
            with mock.patch.object(runtime, "URL", url), mock.patch.object(runtime, "SHA256", sha256), \
                    mock.patch.object(runtime, "BYTES", 10), mock.patch.object(runtime, "UNPACKED_BYTES", 20):
                self.assertFalse(runtime.has_pin(), (url, sha256))
        with mock.patch.object(runtime, "URL", URL), mock.patch.object(runtime, "SHA256", digest), \
                mock.patch.object(runtime, "BYTES", 10), mock.patch.object(runtime, "UNPACKED_BYTES", 20):
            self.assertTrue(runtime.has_pin())
        # A hash that is not 64 hex digits is not a pin either.
        with mock.patch.object(runtime, "URL", URL), mock.patch.object(runtime, "SHA256", "abc"), \
                mock.patch.object(runtime, "BYTES", 10), mock.patch.object(runtime, "UNPACKED_BYTES", 20):
            self.assertFalse(runtime.has_pin())

    def test_A4_the_address_can_be_overridden_for_tests_and_the_hash_never(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        real_hash = runtime.SHA256
        with mock.patch.dict(os.environ, {
            runtime.URL_ENV: "http://127.0.0.1:8765/runtime.tar.xz",
            # None of these may reach the hash, whatever they are called.
            "READEASE_VOXCPM_RUNTIME_SHA256": "b" * 64,
            "VOXCPM_RUNTIME_SHA256": "b" * 64,
            "SHA256": "b" * 64,
        }):
            runtime.install(self.models, lambda fraction: None, fetch=self.fetcher(archive))
        self.assertEqual(self.calls, [("http://127.0.0.1:8765/runtime.tar.xz", real_hash)])

    def test_A4_an_address_override_without_a_pinned_hash_still_fetches_nothing(self):
        fetch = mock.Mock()
        with mock.patch.dict(os.environ, {runtime.URL_ENV: "http://127.0.0.1:8765/x.tar.xz"}), \
                mock.patch.multiple(runtime, URL="", SHA256="", BYTES=0, UNPACKED_BYTES=0):
            self.assertFalse(runtime.has_pin())
            with self.assertRaises(voxcpm_model.VoxcpmModelError):
                runtime.install(self.models, lambda fraction: None, fetch=fetch)
        fetch.assert_not_called()

    def test_the_default_fetch_is_the_shared_hash_checking_one(self):
        from vieneu_reader.speech.kokoro import _fetch
        import inspect

        self.assertIs(inspect.signature(runtime.install).parameters["fetch"].default, _fetch)

    def test_the_server_and_the_engine_name_the_same_version(self):
        import importlib.util

        path = Path(__file__).resolve().parents[2] / "native" / "voxcpm-server" / "voxcpm_server.py"
        spec = importlib.util.spec_from_file_location("voxcpm_server_version", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.VERSION, runtime.RUNTIME_VERSION)


    def test_S1_the_first_published_runtime_is_version_two(self):
        # Version "1" keyed hand-installed audio (`+rt-1`) between two commits;
        # a published "1" would replay it.
        self.assertEqual(runtime.RUNTIME_VERSION, "2")


class ReadyTests(RuntimeTestCase):
    def test_A6_with_a_pin_a_runtime_is_ready_only_when_the_marker_equals_it(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        # Side-loaded, no marker: counts as absent once there is a pin.
        self.side_load()
        self.assertFalse(runtime.is_current(self.models))
        # A marker of another build is not it.
        for marker in (
            {"version": "0", "sha256": runtime.SHA256},
            {"version": runtime.RUNTIME_VERSION, "sha256": "c" * 64},
            {"version": runtime.RUNTIME_VERSION},
            [],
        ):
            (self.root / runtime.MARKER).write_text(json.dumps(marker))
            self.assertFalse(runtime.is_current(self.models), marker)
        (self.root / runtime.MARKER).write_text("not json")
        self.assertFalse(runtime.is_current(self.models))
        (self.root / runtime.MARKER).write_text(
            json.dumps({"version": runtime.RUNTIME_VERSION, "sha256": runtime.SHA256}))
        self.assertTrue(runtime.is_current(self.models))
        # The marker alone is not a runtime.
        (self.root / runtime.EXECUTABLE).chmod(0o644)
        self.assertFalse(runtime.is_current(self.models))

    @mock.patch.multiple(runtime, URL="", SHA256="", BYTES=0, UNPACKED_BYTES=0)
    def test_A6_with_no_pin_the_executable_bit_still_decides(self):
        self.assertFalse(runtime.is_current(self.models))
        self.side_load()
        self.assertTrue(runtime.is_current(self.models))
        (self.root / runtime.EXECUTABLE).chmod(0o644)
        self.assertFalse(runtime.is_current(self.models))


class InstallTests(RuntimeTestCase):
    def test_A5_a_good_archive_is_installed_checked_and_marked(self):
        archive = self.make(runtime_entries())
        seen: list[float] = []
        self.install(archive, seen.append)

        executable = self.root / runtime.EXECUTABLE
        self.assertTrue(executable.is_file() and os.access(executable, os.X_OK))
        # The relative symlink inside the folder survives the data filter.
        inside = self.root / TOP / "_internal" / "libmlx.dylib"
        self.assertTrue(inside.is_symlink())
        self.assertEqual(os.readlink(inside), "libmlx.real")
        self.assertEqual(
            json.loads((self.root / runtime.MARKER).read_text()),
            {"version": "1", "sha256": runtime.SHA256},
        )
        self.assertTrue(runtime.is_current(self.models))
        # Only the runtime and its marker remain: no staging folder, no archive.
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [runtime.MARKER, TOP])
        self.assertEqual(self.calls, [(URL, runtime.SHA256)])
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(seen[-1], 1.0)

    def test_A5_a_side_loaded_runtime_is_replaced_and_its_folder_deleted(self):
        self.side_load()
        archive = self.make(runtime_entries())
        self.install(archive)

        self.assertFalse((self.root / TOP / "old.txt").exists())
        self.assertTrue(runtime.is_current(self.models))
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [runtime.MARKER, TOP])

    def test_A5_a_failed_install_keeps_the_old_runtime(self):
        self.side_load()
        archive = self.make(runtime_entries("0"))
        with self.assertRaises(voxcpm_model.VoxcpmModelError):
            self.install(archive)

        self.assertTrue((self.root / TOP / "old.txt").is_file())
        self.assertTrue((self.root / runtime.EXECUTABLE).is_file())
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [TOP])

    def test_A5_a_swap_that_cannot_finish_puts_the_old_runtime_back(self):
        self.side_load()
        archive = self.make(runtime_entries())
        real = os.rename

        def rename(source, target, *args, **kwargs):
            if Path(source).parent.name.startswith(".staging-") and Path(target) == self.root / TOP:
                raise OSError("cannot rename")
            return real(source, target, *args, **kwargs)

        with mock.patch.object(runtime.os, "rename", side_effect=rename), \
                self.assertRaises(voxcpm_model.VoxcpmModelError):
            self.install(archive)

        self.assertTrue((self.root / TOP / "old.txt").is_file())
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [TOP])

    # ---- hostile archives: each leaves no runtime and no staging folder ----

    def test_A5_path_traversal_is_refused_and_writes_nothing_outside(self):
        for name in (f"{TOP}/../../escape.txt", f"{TOP}/_internal/../../../escape.txt", "../escape.txt"):
            with self.subTest(name=name):
                self.assert_refused([directory(TOP), regular(name)])
                self.assertFalse((self.models / "escape.txt").exists())
                self.assertFalse((self.work / "escape.txt").exists())

    def test_A5_an_absolute_name_is_refused_not_quietly_made_relative(self):
        outside = self.work / "absolute.txt"
        self.assert_refused([directory(TOP), regular(str(outside))])
        self.assertFalse(outside.exists())

    def test_A5_entries_outside_the_one_top_folder_are_refused(self):
        self.assert_refused([directory(TOP), regular("other/file.txt")])
        self.assert_refused([regular("stray.txt")])

    def test_A5_a_symlink_that_escapes_the_folder_is_refused(self):
        for target in ("../../outside", "../../../etc", "/etc", "/", ".."):
            with self.subTest(target=target):
                self.assert_refused([directory(TOP), link(f"{TOP}/evil", target)])

    def test_A5_a_file_written_through_a_symlink_is_refused(self):
        outside = self.work / "outside"
        outside.mkdir()
        self.assert_refused([directory(TOP), link(f"{TOP}/door", str(outside)), regular(f"{TOP}/door/pwned")])
        self.assertEqual(list(outside.iterdir()), [])

    def test_A5_hard_links_and_device_files_are_refused(self):
        self.assert_refused([directory(TOP), regular(f"{TOP}/a"), link(f"{TOP}/b", f"{TOP}/a", tarfile.LNKTYPE)])
        self.assert_refused([directory(TOP), device(f"{TOP}/null")])

    def test_A5_an_archive_that_unpacks_far_past_its_pin_is_refused(self):
        # The zip-bomb guard: a header that declares more than the pin plus
        # the margin is refused before a byte of it is written.
        archive = self.make(runtime_entries() + [regular(f"{TOP}/bomb.bin", b"\0" * 400_000)])
        self.pin(archive)
        with mock.patch.object(runtime, "UNPACKED_BYTES", 3_000), mock.patch.object(runtime, "UNPACK_MARGIN", 1_000), \
                self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            runtime.install(self.models, lambda fraction: None, fetch=self.fetcher(archive))
        self.assertEqual(str(raised.exception), voxcpm_model.FAILED_MESSAGE)
        self.assert_nothing_installed()

    def test_A5_a_hash_mismatch_installs_nothing(self):
        self.assert_refused(runtime_entries(), message=voxcpm_model.MISMATCH_MESSAGE, sha256="d" * 64)

    def test_A5_a_fetch_that_fails_installs_nothing(self):
        archive = self.make(runtime_entries())
        self.pin(archive)

        def broken(url, target, expected, progress, expected_bytes=None):
            Path(target).write_bytes(b"half")
            raise ConnectionError("offline")

        with self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            runtime.install(self.models, lambda fraction: None, fetch=broken)
        self.assertEqual(str(raised.exception), voxcpm_model.FAILED_MESSAGE)
        self.assert_nothing_installed()

    def test_a_full_disk_while_unpacking_says_so(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        full = OSError(28, "No space left on device")
        with mock.patch.object(runtime, "_unpack", side_effect=full), \
                self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            runtime.install(self.models, lambda fraction: None, fetch=self.fetcher(archive))
        self.assertEqual(str(raised.exception), voxcpm_model.DISK_MESSAGE)
        self.assert_nothing_installed()

    def test_A5_a_cancel_in_the_middle_of_the_unpack_leaves_nothing(self):
        archive = self.make(runtime_entries())
        staged_when_cancelled: list[bool] = []

        def progress(fraction: float) -> None:
            # Past the download's share of the bar: this is the unpack.
            if fraction > runtime.DOWNLOAD_SHARE and list(self.root.glob(".staging-*/" + TOP + "/*")):
                staged_when_cancelled.append(True)
                raise Cancelled()

        self.pin(archive)
        with self.assertRaises(Cancelled):
            runtime.install(self.models, progress, fetch=self.fetcher(archive))
        self.assertEqual(staged_when_cancelled, [True])
        self.assert_nothing_installed()

    def test_A5_a_cancel_during_the_download_leaves_nothing(self):
        archive = self.make(runtime_entries())
        self.pin(archive)

        def progress(fraction: float) -> None:
            if fraction > 0:
                raise Cancelled()

        with self.assertRaises(Cancelled):
            runtime.install(self.models, progress, fetch=self.fetcher(archive))
        self.assert_nothing_installed()

    def test_A5_a_runtime_that_reports_another_version_is_refused(self):
        self.assert_refused(runtime_entries("0"), message=voxcpm_model.START_MESSAGE)

    def test_A5_a_runtime_that_will_not_run_is_refused(self):
        entries = [directory(TOP), regular(f"{TOP}/{TOP}", b"\x7fELF not a program", 0o755)]
        self.assert_refused(entries, message=voxcpm_model.START_MESSAGE)
        # No executable in it at all.
        self.assert_refused([directory(TOP), regular(f"{TOP}/readme.txt")], message=voxcpm_model.START_MESSAGE)

    def test_A5_a_runtime_that_hangs_on_version_is_stopped_and_refused(self):
        hang = b"#!/bin/sh\nexec sleep 30\n"
        with mock.patch.object(runtime, "VERSION_TIMEOUT_SECONDS", 0.5):
            self.assert_refused([directory(TOP), regular(f"{TOP}/{TOP}", hang, 0o755)],
                                message=voxcpm_model.START_MESSAGE)

    # ---- findings of the review (S3, S4, N1, N2, N3) ----------------------

    def test_S3_the_fetch_is_capped_at_the_pinned_archive_size(self):
        archive = self.make(runtime_entries())
        self.install(archive)
        self.assertEqual(self.caps, [runtime.BYTES])
        self.assertEqual(runtime.BYTES, archive.stat().st_size)

    def test_S3_an_archive_bigger_than_the_pin_installs_nothing(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        with mock.patch.object(runtime, "BYTES", archive.stat().st_size - 1), \
                self.assertRaises(voxcpm_model.VoxcpmModelError):
            runtime.install(self.models, lambda fraction: None, fetch=self.fetcher(archive))
        self.assert_nothing_installed()

    def test_N1_a_path_through_a_symlink_made_earlier_is_refused(self):
        # `s -> .` then `s/t -> ..`: each link passes the lexical check, but the
        # second one is written through the first and points out of the folder.
        self.assert_refused([directory(TOP), link(f"{TOP}/s", "."), link(f"{TOP}/s/t", "..")])
        self.assertFalse((self.root / "t").exists())

    def test_N1_a_file_below_a_symlinked_folder_is_refused_even_when_it_stays_inside(self):
        self.assert_refused([directory(TOP), directory(f"{TOP}/real"), link(f"{TOP}/alias", "real"),
                             regular(f"{TOP}/alias/file")])

    def test_N1_a_link_beside_a_link_is_still_fine(self):
        archive = self.make(runtime_entries() + [link(f"{TOP}/_internal/libjaccl.dylib", "libmlx.real")])
        self.install(archive)
        self.assertTrue((self.root / TOP / "_internal" / "libjaccl.dylib").is_symlink())

    def test_N2_a_python_older_than_the_data_filter_fixes_is_refused_before_any_fetch(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        fetch = mock.Mock()
        with mock.patch.object(runtime.sys, "version_info", (3, 13, 3, "final", 0)), \
                mock.patch.object(runtime.sys, "stderr", io.StringIO()), \
                self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            runtime.install(self.models, lambda fraction: None, fetch=fetch)
        self.assertEqual(str(raised.exception), voxcpm_model.NO_RUNTIME_MESSAGE)
        fetch.assert_not_called()
        self.assertFalse(self.root.exists())

    def test_N2_the_floor_is_a_data_filter_release_and_this_python_meets_it(self):
        self.assertGreaterEqual(runtime.PYTHON_FLOOR, (3, 13, 4))
        self.assertGreaterEqual(tuple(runtime.sys.version_info[:3]), runtime.PYTHON_FLOOR)

    def test_N3_a_failed_move_back_keeps_the_old_folder(self):
        self.side_load()
        archive = self.make(runtime_entries())
        real = os.rename

        def rename(source, target, *args, **kwargs):
            # The new runtime cannot go in, and the old one cannot come back.
            if Path(source).parent.name.startswith(".staging-") and Path(target) == self.root / TOP:
                raise OSError("cannot rename in")
            if Path(source).name.startswith(".staging-old-"):
                raise OSError("cannot rename back")
            return real(source, target, *args, **kwargs)

        with mock.patch.object(runtime.os, "rename", side_effect=rename), \
                self.assertRaises(voxcpm_model.VoxcpmModelError):
            self.install(archive)

        kept = [path for path in self.root.iterdir() if path.name.startswith(".staging-old-")]
        self.assertEqual(len(kept), 1)
        self.assertTrue((kept[0] / runtime.EXECUTABLE.name).is_file())
        self.assertTrue((kept[0] / "old.txt").is_file())

    def test_S4_the_version_check_allows_a_slow_first_launch(self):
        # Measured at 30.9 s on an M4 Max; the engine's own start allows 180 s.
        self.assertEqual(runtime.VERSION_TIMEOUT_SECONDS, 180.0)

    def test_S4_a_cancel_while_the_version_check_waits_stops_it_at_once(self):
        pids = self.work / "pid"
        hang = f"#!/bin/sh\necho $$ > {pids}\nexec sleep 30\n".encode()
        archive = self.make([directory(TOP), regular(f"{TOP}/{TOP}", hang, 0o755)])

        def progress(fraction: float) -> None:
            if pids.exists():  # the runtime is up and silent: the check is waiting
                raise Cancelled()

        began = time.monotonic()
        with self.assertRaises(Cancelled):
            self.install(archive, progress)
        self.assertLess(time.monotonic() - began, 2.0)
        self.assert_nothing_installed()
        pid = int(pids.read_text())
        with self.assertRaises(ProcessLookupError):  # reaped, not left sleeping
            os.kill(pid, 0)

    # ---- review of the runtime download (S2, N1, N5) -----------------------

    def test_S2_a_link_met_earlier_is_found_whatever_the_case_of_the_path(self):
        # APFS ignores case: `S -> .` then `s/t -> ..` writes through the link.
        links: set[str] = set()
        runtime._checked(tarfile.TarInfo(TOP), links)
        first = tarfile.TarInfo(f"{TOP}/S")
        first.type, first.linkname = tarfile.SYMTYPE, "."
        runtime._checked(first, links)
        second = tarfile.TarInfo(f"{TOP}/s/t")
        second.type, second.linkname = tarfile.SYMTYPE, ".."
        with self.assertRaises(runtime._Unsafe):
            runtime._checked(second, links)

    def test_S2_a_link_met_earlier_is_found_whatever_the_unicode_form_of_the_path(self):
        links: set[str] = set()
        first = tarfile.TarInfo(unicodedata.normalize("NFC", f"{TOP}/caf\u00e9"))
        first.type, first.linkname = tarfile.SYMTYPE, "."
        runtime._checked(first, links)
        below = tarfile.TarInfo(unicodedata.normalize("NFD", f"{TOP}/caf\u00e9/file"))
        below.type = tarfile.REGTYPE
        with self.assertRaises(runtime._Unsafe):
            runtime._checked(below, links)

    def test_S2_an_install_refuses_the_mixed_case_path_through_a_link(self):
        self.assert_refused([directory(TOP), link(f"{TOP}/S", "."), link(f"{TOP}/s/t", "..")])

    def test_S2_a_relative_link_and_a_versions_current_layout_still_install(self):
        archive = self.make(runtime_entries() + [
            directory(f"{TOP}/Versions"),
            directory(f"{TOP}/Versions/A"),
            regular(f"{TOP}/Versions/A/lib", b"L" * 100),
            link(f"{TOP}/Versions/Current", "A"),
            link(f"{TOP}/lib", "Versions/Current/lib"),
        ])
        self.install(archive)
        self.assertTrue((self.root / TOP / "Versions" / "Current").is_symlink())
        self.assertTrue((self.root / TOP / "lib").is_symlink())
        self.assertEqual((self.root / TOP / "lib").read_bytes(), b"L" * 100)

    def test_a_detached_child_holding_the_output_cannot_stretch_the_version_check(self):
        # The child leaves the runtime's group (a new session), so the group kill
        # cannot reach it: the check still ends at its own timeout and keeps
        # looking for a cancel while it waits.
        pids = self.work / "detached"
        # The runtime exits only after the child is in its own session.
        code = ("import os, time; os.setsid(); "
                f"open({str(pids)!r}, 'w').write(str(os.getpid())); time.sleep(8)")
        sleeper = f"{shlex.quote(sys.executable)} -c {shlex.quote(code)}"
        script = (f"#!/bin/sh\n{sleeper} &\nwhile [ ! -s {shlex.quote(str(pids))} ]; do sleep 0.02; done\n"
                  "echo 1\nexit 0\n").encode()
        archive = self.make([directory(TOP), regular(f"{TOP}/{TOP}", script, 0o755)])

        def reap():
            if pids.exists():
                try:
                    os.kill(int(pids.read_text()), 9)
                except (ProcessLookupError, ValueError):
                    pass
        self.addCleanup(reap)

        looks = []
        began = time.monotonic()
        with mock.patch.object(runtime, "VERSION_TIMEOUT_SECONDS", 1.0), \
                self.assertRaises(voxcpm_model.VoxcpmModelError):
            self.install(archive, lambda fraction: looks.append(time.monotonic()))
        # The child really left the runtime's session before the verdict.
        self.assertTrue(pids.exists(), "the child never reached its own session")
        child = int(pids.read_text())
        self.assertEqual(os.getsid(child), child)
        self.assertNotEqual(os.getsid(child), os.getsid(0))
        self.assertLess(time.monotonic() - began, 3.0)
        self.assert_nothing_installed()
        self.assertGreater(len([at for at in looks if at - began > 0.5]), 3)

    def test_N1_a_runtime_that_leaves_a_child_holding_its_output_is_judged_within_seconds(self):
        pids = self.work / "child"
        script = f"#!/bin/sh\nsleep 30 &\necho $! > {pids}\necho 1\nexit 0\n".encode()
        archive = self.make([directory(TOP), regular(f"{TOP}/{TOP}", script, 0o755)])

        def reap():
            if pids.exists():
                try:
                    os.kill(int(pids.read_text()), 9)
                except (ProcessLookupError, ValueError):
                    pass
        self.addCleanup(reap)

        began = time.monotonic()
        with mock.patch.object(runtime, "VERSION_TIMEOUT_SECONDS", 1.5):
            self.install(archive)  # it printed the version and exited: accepted
        self.assertLess(time.monotonic() - began, 1.5)
        child = int(pids.read_text())
        for _ in range(20):  # the group kill is sent; the system reaps it a moment later
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        with self.assertRaises(ProcessLookupError):
            os.kill(child, 0)

    def test_N5_the_python_floor_refusal_says_why_on_stderr_and_shows_the_usual_sentence(self):
        archive = self.make(runtime_entries())
        self.pin(archive)
        with mock.patch.object(runtime.sys, "version_info", (3, 13, 3, "final", 0)), \
                mock.patch.object(runtime.sys, "stderr", io.StringIO()) as err, \
                self.assertRaises(voxcpm_model.VoxcpmModelError) as raised:
            runtime.install(self.models, lambda fraction: None, fetch=mock.Mock())
        self.assertEqual(str(raised.exception), voxcpm_model.NO_RUNTIME_MESSAGE)
        self.assertIn("3.13.4", err.getvalue())
        self.assertIn("3.13.3", err.getvalue())

    def test_N5_check_unpack_applies_the_same_floor(self):
        archive = self.make(runtime_entries())
        destination = self.work / "out"
        destination.mkdir()
        with mock.patch.object(runtime.sys, "version_info", (3, 13, 3, "final", 0)), \
                mock.patch.object(runtime.sys, "stderr", io.StringIO()), \
                self.assertRaises(runtime._Unsafe):
            runtime.check_unpack(archive, destination)
        self.assertEqual(list(destination.iterdir()), [])


class KeepingTests(RuntimeTestCase):
    def test_staging_folders_and_cut_off_downloads_are_swept_and_the_runtime_is_not(self):
        self.side_load({"version": "1", "sha256": "e" * 64})
        (self.root / ".staging-abc" / TOP).mkdir(parents=True)
        (self.root / ".staging-abc" / TOP / "half").write_bytes(b"h" * 10)
        (self.root / ".download-runtime.tar.xz").write_bytes(b"d" * 10)
        (self.root / ".download-xyz.tmp").write_bytes(b"d" * 10)
        elsewhere = self.work / "elsewhere"
        elsewhere.mkdir()
        (self.root / ".staging-link").symlink_to(elsewhere)

        runtime.sweep(self.models)

        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [runtime.MARKER, TOP])
        self.assertTrue(elsewhere.is_dir())

    def test_sweep_of_a_missing_folder_is_quiet(self):
        runtime.sweep(self.models)

    def test_an_install_sweeps_what_an_earlier_one_left(self):
        (self.root / ".staging-old" / TOP).mkdir(parents=True)
        self.install(self.make(runtime_entries()))
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), [runtime.MARKER, TOP])

    def test_installed_size_counts_the_runtime_and_not_staging_or_downloads(self):
        self.side_load({"version": "1", "sha256": "e" * 64})
        executable = self.root / runtime.EXECUTABLE
        base = executable.stat().st_size + len("old") + len(json.dumps({"version": "1", "sha256": "e" * 64}))
        (self.root / ".staging-abc").mkdir()
        (self.root / ".staging-abc" / "big").write_bytes(b"s" * 5000)
        (self.root / ".download-runtime.tar.xz").write_bytes(b"d" * 5000)
        (self.root / TOP / "link").symlink_to(self.work)
        self.assertEqual(runtime.installed_size(self.models), base)
        self.assertEqual(runtime.installed_size(self.work / "nowhere"), 0)

    def test_remove_deletes_the_whole_runtime_folder(self):
        self.side_load({"version": "1", "sha256": "e" * 64})
        self.assertTrue(runtime.remove(self.models))
        self.assertFalse(self.root.exists())
        self.assertFalse(runtime.remove(self.models))

    def test_remove_refuses_a_folder_that_is_a_link(self):
        elsewhere = self.work / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "keep").write_text("k")
        self.root.symlink_to(elsewhere)
        with self.assertRaises(ValueError):
            runtime.remove(self.models)
        self.assertTrue((elsewhere / "keep").is_file())


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "build-voxcpm-runtime.sh"


def run_script(code: str, **environment) -> subprocess.CompletedProcess:
    """Run `code` in bash after sourcing the build script. Sourcing defines its
    functions and runs nothing: no build, no package, no verify."""

    return subprocess.run(
        ["bash", "-c", f'source "{SCRIPT}"\n{code}'],
        capture_output=True, text=True, timeout=60,
        env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": os.environ.get("HOME", "/"), **environment},
    )


@unittest.skipUnless(sys.platform == "darwin", "the build script is for macOS (bsdtar)")
class BuildScriptTests(RuntimeTestCase):
    def package_flags(self) -> list[str]:
        done = run_script('printf "%s\\n" "${TAR_PACKAGE_FLAGS[@]}"')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.split()

    def test_B2_the_package_step_writes_fixed_owners_and_no_mac_metadata(self):
        flags = self.package_flags()
        folder = self.work / "build"
        (folder / TOP).mkdir(parents=True)
        target = folder / TOP / "file.txt"
        target.write_text("x")
        # Things the builder's Mac would otherwise leak into the headers.
        # Each must really be set, or the check below proves nothing: say so
        # and skip where this volume cannot hold one.
        for command in (["xattr", "-w", "com.example.note", "secret", str(target)],
                        ["chmod", "+a", "everyone allow read", str(target)],
                        ["chflags", "nodump", str(target)]):
            done = subprocess.run(command, capture_output=True, text=True)
            if done.returncode != 0:
                self.skipTest(f"{command[0]} unsupported here (exit {done.returncode}): {done.stderr.strip()}")
        archive = self.work / "throwaway.tar.xz"
        done = subprocess.run(["tar", *flags, "-C", str(folder), "-cJf", str(archive), TOP],
                              capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "COPYFILE_DISABLE": "1"})
        self.assertEqual(done.returncode, 0, done.stderr)
        with tarfile.open(archive) as tar:
            members = tar.getmembers()
            self.assertEqual(sorted(member.name for member in members), [TOP, f"{TOP}/file.txt"])
            for member in members:
                self.assertEqual((member.uid, member.gid, member.uname, member.gname), (0, 0, "root", "wheel"), member.name)
                leaked = [key for key in member.pax_headers
                          if key.startswith(("LIBARCHIVE.", "SCHILY.", "APPLE.")) or "xattr" in key or "acl" in key or "fflags" in key]
                self.assertEqual(leaked, [], member.name)

    def test_B2_the_package_step_really_uses_those_flags(self):
        text = SCRIPT.read_text()
        package = text[text.index("package() {"):text.index("# Check the archive as the engine")]
        self.assertIn('tar "${TAR_PACKAGE_FLAGS[@]}"', package)

    def archive(self, entries) -> Path:
        return archive_of(self.work / f"a{len(list(self.work.iterdir()))}.tar.xz", entries)

    def test_S2_a_bad_entry_is_found_even_when_it_comes_first_in_a_long_listing(self):
        # `tar -t | grep -q` under pipefail reads a match as a failure (SIGPIPE).
        filler = [regular(f"{TOP}/{'d' * 80}/{number}") for number in range(4000)]
        for bad in ("stray.txt", f"{TOP}/../escape"):
            with self.subTest(bad=bad):
                archive = self.archive([regular(bad)] + [directory(TOP)] + filler)
                done = run_script(f'check_names "{archive}"')
                self.assertNotEqual(done.returncode, 0, done.stdout)
                self.assertIn("verify:", done.stderr)

    def test_N3_an_archive_with_every_entry_outside_the_top_folder_is_refused(self):
        # With no line inside voxcpm-server/, the old `grep -v | grep -q` form
        # read the first grep's match as a failure and passed the archive.
        archive = self.archive([regular("a/one"), regular("b/two"), regular("c/three")])
        done = run_script(f'check_names "{archive}"')
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn("outside voxcpm-server/", done.stderr)

    def test_N2_every_python_call_in_the_script_skips_bytecode(self):
        text = SCRIPT.read_text()
        calls = [line for line in text.splitlines() if '"$python" ' in line and " -I" in line]
        self.assertTrue(calls)
        for line in calls:
            self.assertIn(" -I -B ", line, line)

    def test_N5_package_prints_the_archive_path_relative_to_the_repository(self):
        root = self.work / "repo"
        runtime_file = root / "src/vieneu_reader/speech/voxcpm/runtime.py"
        runtime_file.parent.mkdir(parents=True)
        runtime_file.write_text('RUNTIME_VERSION = "2"\n')
        built = root / "build/voxcpm-runtime/voxcpm-server"
        built.mkdir(parents=True)
        (built / "voxcpm-server").write_text("#!/bin/sh\n")
        (built / "voxcpm-server").chmod(0o755)
        done = run_script(f'project_root="{root}"; work="{root}/build/voxcpm-runtime"; folder="$work/voxcpm-server"; package')
        self.assertEqual(done.returncode, 0, done.stderr)
        line = next(row for row in done.stdout.splitlines() if row.startswith("archive:"))
        self.assertEqual(line.split()[1], "build/voxcpm-runtime/voxcpm-runtime-2-arm64.tar.xz")
        self.assertNotIn(str(root), done.stdout)

    def test_S2_a_clean_archive_passes_the_name_check(self):
        done = run_script(f'check_names "{self.archive(runtime_entries())}"')
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_S2_the_archive_is_listed_once_to_a_file(self):
        text = SCRIPT.read_text()
        verifying = text[text.index("check_names() {"):text.index("check_unpack() {")]
        self.assertEqual(verifying.count("tar -t"), 1)
        self.assertNotIn("| grep -q", text)

    def test_S5_the_verify_unpack_is_the_engines_own_and_refuses_what_it_refuses(self):
        for name, entries in {
            "hard link": [directory(TOP), regular(f"{TOP}/a"), link(f"{TOP}/b", f"{TOP}/a", tarfile.LNKTYPE)],
            "device": [directory(TOP), device(f"{TOP}/null")],
            "apple double": [directory(TOP), regular(f"{TOP}/._libmlx.dylib")],
            "link out": [directory(TOP), link(f"{TOP}/evil", "../../x")],
            "through a link": [directory(TOP), directory(f"{TOP}/real"), link(f"{TOP}/alias", "real"),
                               regular(f"{TOP}/alias/file")],
        }.items():
            with self.subTest(name):
                destination = self.work / f"out-{name.replace(' ', '-')}"
                destination.mkdir()
                done = run_script(f'check_unpack "{self.archive(entries)}" "{destination}"',
                                  READEASE_PYTHON=sys.executable)
                self.assertNotEqual(done.returncode, 0, done.stdout)
                self.assertIn("verify:", done.stderr)

    def test_S5_a_good_archive_unpacks_with_its_link_and_executable_bit(self):
        destination = self.work / "out"
        destination.mkdir()
        done = run_script(f'check_unpack "{self.archive(runtime_entries())}" "{destination}"',
                          READEASE_PYTHON=sys.executable)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((destination / TOP / "_internal" / "libmlx.dylib").is_symlink())
        self.assertTrue(os.access(destination / TOP / TOP, os.X_OK))

    def test_the_script_is_valid_bash(self):
        done = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
