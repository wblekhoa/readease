"""The pinned VoxCPM2 runtime: fetched, checked, unpacked safely and versioned.

No pin ships yet (URL and hash are empty), so every install here injects a pin
by patching the module constants and a fetcher that copies a local archive.
Nothing touches the network, and the hash is only ever the patched constant.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import tarfile
import tempfile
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

    def pin(self, archive: Path, *, version: str = "1", sha256: str | None = None):
        """Pin `archive` for the rest of the test."""

        patches = [
            mock.patch.object(runtime, "RUNTIME_VERSION", version),
            mock.patch.object(runtime, "URL", URL),
            mock.patch.object(runtime, "SHA256", sha256 or hashlib.sha256(archive.read_bytes()).hexdigest()),
            mock.patch.object(runtime, "BYTES", archive.stat().st_size),
            mock.patch.object(runtime, "UNPACKED_BYTES", unpacked_size(archive)),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def fetcher(self, archive: Path):
        """The shared fetcher's contract, from a local file: checks the hash it
        is given, lands the file at `target`, reports the bytes."""

        def fetch(url, target, expected, progress):
            self.calls.append((url, expected))
            data = archive.read_bytes()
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
    def test_A4_this_build_ships_no_pin_and_so_fetches_nothing(self):
        # The constants as committed: nothing published yet.
        self.assertEqual((runtime.URL, runtime.SHA256, runtime.BYTES, runtime.UNPACKED_BYTES), ("", "", 0, 0))
        self.assertFalse(runtime.has_pin())
        fetch = mock.Mock()
        with self.assertRaises(voxcpm_model.VoxcpmModelError):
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
        with mock.patch.dict(os.environ, {runtime.URL_ENV: "http://127.0.0.1:8765/x.tar.xz"}):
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

        def broken(url, target, expected, progress):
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


if __name__ == "__main__":
    unittest.main()
