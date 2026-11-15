"""Finding the Apple Books databases: a folder macOS will not list is not a missing one.

Only temporary folders are used here; the real Books container is never touched.
"""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from vieneu_reader.integrations import apple_books
from vieneu_reader.integrations.apple_books import (
    AppleBooksLibrary,
    AppleBooksNotPermitted,
    AppleBooksUnavailable,
)

_AS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


class _Container(unittest.TestCase):
    """A stand-in Books container the lookup is pointed at."""

    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        patch = mock.patch.object(apple_books, "_LIBRARY_CONTAINER", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def _folder(self, name: str) -> Path:
        folder = self.root / name
        folder.mkdir()
        return folder

    def _unreadable(self, folder: Path) -> None:
        os.chmod(folder, 0)
        # Restored before the temporary folder is removed.
        self.addCleanup(os.chmod, folder, 0o700)


class LocatingTheDatabasesTests(_Container):
    @unittest.skipIf(_AS_ROOT, "root can list any folder")
    def test_a_folder_macos_will_not_list_is_not_permitted(self) -> None:
        self._unreadable(self._folder("BKLibrary"))
        self._unreadable(self._folder("AEAnnotation"))
        with self.assertRaises(AppleBooksNotPermitted):
            apple_books.default_library_database()
        with self.assertRaises(AppleBooksNotPermitted):
            apple_books.default_annotation_database()

    @unittest.skipIf(_AS_ROOT, "root can list any folder")
    def test_every_reader_reports_the_refusal_not_a_missing_library(self) -> None:
        self._unreadable(self._folder("BKLibrary"))
        self._unreadable(self._folder("AEAnnotation"))
        library = AppleBooksLibrary()
        with self.assertRaises(AppleBooksNotPermitted):
            library.books()
        with self.assertRaises(AppleBooksNotPermitted):
            library.annotations("S")
        with self.assertRaises(AppleBooksNotPermitted):
            library.annotation_database

    def test_no_folder_is_unavailable_not_refused(self) -> None:
        self.assertIsNone(apple_books.default_library_database())
        self.assertIsNone(apple_books.default_annotation_database())
        with self.assertRaises(AppleBooksUnavailable):
            AppleBooksLibrary().books()

    def test_a_folder_without_a_database_is_unavailable(self) -> None:
        self._folder("BKLibrary")
        self.assertIsNone(apple_books.default_library_database())

    def test_the_most_recently_written_database_wins(self) -> None:
        folder = self._folder("BKLibrary")
        old, new = folder / "BKLibrary-9.sqlite", folder / "BKLibrary-10.sqlite"
        old.write_bytes(b"")
        new.write_bytes(b"")
        os.utime(old, (1, 1))
        os.utime(new, (2, 2))
        (folder / "BKLibrary-11.sqlite-wal").write_bytes(b"")
        self.assertEqual(apple_books.default_library_database(), new)


class TheContainerStaysUntouchedUntilAskedTests(unittest.TestCase):
    def test_building_a_library_or_giving_paths_does_not_look(self) -> None:
        with mock.patch.object(
            apple_books, "_newest", side_effect=AssertionError("looked")
        ):
            AppleBooksLibrary()
            library = AppleBooksLibrary(Path("a"), Path("b"))
            self.assertEqual(library.annotation_database, Path("b"))


if __name__ == "__main__":
    unittest.main()
