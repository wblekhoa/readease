from __future__ import annotations

import tomllib
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ProjectContractTests(unittest.TestCase):
    def test_project_metadata_pins_supported_runtime_and_dependencies(self) -> None:
        pyproject_path = PROJECT_ROOT / "pyproject.toml"

        self.assertTrue(pyproject_path.is_file())
        with pyproject_path.open("rb") as pyproject_file:
            project = tomllib.load(pyproject_file)["project"]

        self.assertEqual(project["requires-python"], ">=3.13,<3.14")
        # This list is spelled out so a dependency cannot arrive unnoticed.
        # numpy was added deliberately when playback started stretching audio
        # to change speed without changing pitch; vieneu already brought it,
        # so the bundle did not grow - only the declaration is new.
        self.assertEqual(
            project["dependencies"],
            [
                "vieneu==3.6.3",
                "numpy>=2,<3",
                # pypdfium2 replaced QtPdf for PDF extraction so the headless
                # sidecar can import books without a Qt runtime. PySide6 left
                # with the last three modules that imported it (12/09/2026);
                # the shipped app is a Rust host, a WebKit view and a
                # PyInstaller sidecar, none of which touch Qt.
                "pypdfium2>=5.13.0",
                # The English voice's part-of-speech tagger (15/09/2026):
                # spaCy, and its small English pipeline, which is a wheel
                # on the models' release page rather than on PyPI. The
                # bundle grows by the two of them; the Kokoro model itself
                # is a download, never a dependency.
                "spacy>=3.8,<3.9",
                "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
                # Brought by huggingface_hub already; named because the
                # English lexicon download calls it directly.
                "requests>=2.32,<3",
                # Brought by vieneu already (14/11/2026); named because the
                # VoxCPM2 voice spells Vietnamese numbers with it directly.
                "sea-g2p==0.9.1",
                # Brought by gradio already; named because cover import
                # opens images with it directly, and so the 2026 security
                # advisories (fixed in 13.0.0) cannot come back by way of
                # a looser transitive pin.
                "pillow>=13,<14",
            ],
        )

    def test_verification_script_exists_and_is_executable(self) -> None:
        verification_script = PROJECT_ROOT / "scripts" / "verify.sh"

        self.assertTrue(verification_script.is_file())
        self.assertNotEqual(verification_script.stat().st_mode & 0o111, 0)


if __name__ == "__main__":
    unittest.main()
