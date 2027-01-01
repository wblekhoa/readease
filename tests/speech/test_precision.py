"""Choosing a model build must reach every place that build is remembered."""

import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from vieneu_reader.playback.preferences import VoicePreferenceStore
from vieneu_reader.speech.cache import audio_cache_key
from vieneu_reader.speech.contracts import SynthesisSettings
from vieneu_reader.speech.preferences import (
    ENVIRONMENT_KEY,
    SETTINGS_KEY,
    VoiceQualityPreferenceStore,
)
from vieneu_reader.speech.vieneu import (
    CODEC_DIRECTORY,
    CODEC_FILES,
    CODEC_REVISION,
    MODEL_DIRECTORY,
    MODEL_FILES,
    DEFAULT_PRECISION,
    MODEL_REVISION,
    PRECISIONS,
    VieNeuSpeechEngine,
)


class PrecisionEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.models = Path(self.temp_dir.name) / "Models"

    def tearDown(self):
        self.temp_dir.cleanup()

    def engine(self, precision):
        return VieNeuSpeechEngine(
            self.models,
            sdk_factory=lambda **kwargs: None,
            precision=precision,
        )

    def test_an_unknown_build_is_refused_rather_than_guessed(self):
        with self.assertRaises(ValueError):
            self.engine("fp16")

    def test_the_shipped_default_is_the_small_fast_one(self):
        self.assertEqual(DEFAULT_PRECISION, "int8")
        self.assertEqual(self.engine(DEFAULT_PRECISION).precision, "int8")

    def test_each_build_reads_from_its_own_folder(self):
        for precision, subfolder in PRECISIONS.items():
            with self.subTest(precision=precision):
                engine = self.engine(precision)
                self.assertEqual(engine._onnx_directory.name, subfolder)

    def test_the_two_builds_never_share_an_audio_cache_entry(self):
        """Both live in one repo revision, so the revision alone cannot separate
        them. Without this, switching would keep serving the other build."""
        settings = SynthesisSettings()
        keys = {
            precision: audio_cache_key(
                "Xin chào",
                "Adam",
                self.engine(precision).engine_version,
                self.engine(precision).model_revision,
                settings,
            )
            for precision in PRECISIONS
        }
        self.assertEqual(len(set(keys.values())), len(PRECISIONS), keys)

    def test_the_revision_still_names_the_pinned_commit(self):
        for precision in PRECISIONS:
            with self.subTest(precision=precision):
                self.assertIn(MODEL_REVISION, self.engine(precision).model_revision)

    def test_each_build_has_its_own_readiness_record(self):
        markers = {p: self.engine(p)._ready_marker for p in PRECISIONS}
        self.assertEqual(len(set(markers.values())), len(PRECISIONS), markers)

    # RE-VOICE-002
    def test_preparing_downloads_only_the_chosen_build(self):
        for precision, subfolder in PRECISIONS.items():
            with self.subTest(precision=precision):
                seen = []

                def downloader(**kwargs):
                    seen.append(kwargs.get("allow_patterns"))
                    return ""

                engine = VieNeuSpeechEngine(
                    self.models,
                    sdk_factory=lambda **kwargs: None,
                    model_downloader=downloader,
                    precision=precision,
                )
                with self.assertRaises(Exception):
                    engine.prepare_model(lambda *_: None)
                self.assertIn([f"{subfolder}/*"], seen)

    def test_the_chosen_build_is_what_the_sdk_is_asked_for(self):
        for precision in PRECISIONS:
            with self.subTest(precision=precision):
                engine = self.engine(precision)
                self.assertEqual(
                    engine._sdk_arguments(prepared=False)["precision"], precision
                )


class ExistingInstallTests(unittest.TestCase):
    """Nobody who already has the model should be asked to download it again."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.models = Path(self.temp_dir.name) / "Models"
        self.models.mkdir(parents=True)
        # Exactly what a pre-existing install has on disk.
        (self.models / ".vieneu-ready.json").write_text(
            json.dumps(
                {
                    "codec_revision": CODEC_REVISION,
                    "engine_version": "3.3.0",
                    "model_revision": MODEL_REVISION,
                },
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        (self.models / ".vieneu-ready.json").chmod(0o600)

    def tearDown(self):
        self.temp_dir.cleanup()

    def engine(self, precision):
        return VieNeuSpeechEngine(
            self.models, sdk_factory=lambda **kwargs: None, precision=precision
        )

    def test_the_readiness_record_from_before_this_choice_still_counts(self):
        self.assertTrue(self.engine("int8")._marker_matches())

    def test_but_it_does_not_vouch_for_a_build_it_never_saw(self):
        self.assertFalse(self.engine("fp32")._marker_matches())

    def test_a_newer_engine_still_trusts_it_because_the_files_did_not_change(self):
        # The record names the SDK that wrote it; this engine is newer. The
        # pinned files are the same ones, so an upgrade must not send an
        # install that already has them back to the network.
        self.assertNotEqual(self.engine("int8").engine_version, "3.3.0")
        self.assertTrue(self.engine("int8")._marker_matches())

    def test_but_a_record_of_other_files_never_counts(self):
        for key in ("codec_revision", "model_revision"):
            with self.subTest(key=key):
                marker = {
                    "codec_revision": CODEC_REVISION,
                    "engine_version": "3.3.0",
                    "model_revision": MODEL_REVISION,
                    key: "somewhere-else",
                }
                (self.models / ".vieneu-ready.json").write_text(
                    json.dumps(marker, sort_keys=True), encoding="utf-8"
                )
                self.assertFalse(self.engine("int8")._marker_matches())


class WholeBuildTests(unittest.TestCase):
    """Whether a build is whole is the engine's call: files, codec, marker."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.models = Path(self.temp_dir.name) / "Models"

    def tearDown(self):
        self.temp_dir.cleanup()

    def engine(self, precision="int8"):
        return VieNeuSpeechEngine(
            self.models, sdk_factory=lambda **kwargs: None, precision=precision
        )

    def lay_down(self, precision, *, codec=True, marker=True, skip=None):
        folder = self.models / MODEL_DIRECTORY / PRECISIONS[precision]
        folder.mkdir(parents=True, exist_ok=True)
        for name in MODEL_FILES:
            if name != skip:
                (folder / name).write_bytes(b"x")
        if codec:
            root = self.models / CODEC_DIRECTORY
            root.mkdir(parents=True, exist_ok=True)
            for name in CODEC_FILES:
                (root / name).write_bytes(b"x")
        if marker:
            self.engine(precision)._write_ready_marker()

    def test_a_build_with_everything_is_whole(self):
        self.lay_down("int8")
        self.lay_down("fp32")
        self.assertEqual(self.engine().builds_ready(), {"int8": True, "fp32": True})

    def test_the_spare_build_is_judged_like_the_one_in_use(self):
        self.lay_down("fp32")
        self.assertEqual(self.engine("int8").builds_ready(), {"int8": False, "fp32": True})
        self.assertTrue(self.engine("fp32").is_model_ready)

    def test_a_missing_model_file_is_not_whole(self):
        self.lay_down("int8", skip="vieneu_backbone_shared.data")
        self.assertFalse(self.engine().builds_ready()["int8"])

    def test_a_missing_codec_is_not_whole(self):
        self.lay_down("int8", codec=False)
        self.assertFalse(self.engine().builds_ready()["int8"])

    def test_a_missing_ready_marker_is_not_whole(self):
        self.lay_down("int8", marker=False)
        self.assertFalse(self.engine().builds_ready()["int8"])

    def test_a_marker_for_the_other_build_does_not_vouch(self):
        self.lay_down("fp32")
        self.lay_down("int8", marker=False)
        self.assertEqual(self.engine("fp32").builds_ready(), {"int8": False, "fp32": True})


class RemovingAnUnusedBuildTests(unittest.TestCase):
    """One build is downloaded at a time; the other must not be stuck there."""

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.models = Path(self.temp_dir.name) / "Models"
        self.root = self.models / MODEL_DIRECTORY
        for subfolder, size in (("onnx_int8", 1200), ("onnx_update", 3400)):
            (self.root / subfolder).mkdir(parents=True)
            (self.root / subfolder / "vieneu_backbone_shared.data").write_bytes(
                b"x" * size
            )
        self.codec = self.models / CODEC_DIRECTORY
        self.codec.mkdir(parents=True)
        (self.codec / "keep-me").write_bytes(b"codec")

    def tearDown(self):
        self.temp_dir.cleanup()

    def engine(self, precision):
        return VieNeuSpeechEngine(
            self.models, sdk_factory=lambda **kwargs: None, precision=precision
        )

    def test_it_reports_what_each_build_is_taking_up(self):
        sizes = self.engine("int8").installed_builds()

        self.assertEqual(sizes["int8"], 1200)
        self.assertEqual(sizes["fp32"], 3400)

    def test_a_build_that_was_never_downloaded_reads_as_nothing(self):
        shutil.rmtree(self.root / "onnx_update")

        self.assertEqual(self.engine("int8").installed_builds()["fp32"], 0)

    def test_the_build_not_in_use_can_be_removed(self):
        removed = self.engine("fp32").remove_build("int8")

        self.assertTrue(removed)
        self.assertFalse((self.root / "onnx_int8").exists())
        # And nothing else went with it.
        self.assertTrue((self.root / "onnx_update").exists())
        self.assertTrue((self.codec / "keep-me").exists())

    # RE-VOICE-003
    def test_the_build_in_use_can_be_removed_and_is_released(self):
        """The reader may remove the build in use after confirming; the loaded
        SDK is dropped first, so nothing keeps reading files that are gone."""
        engine = self.engine("fp32")
        engine._sdk = object()

        removed = engine.remove_build("fp32")

        self.assertTrue(removed)
        self.assertIsNone(engine._sdk)
        self.assertFalse((self.root / "onnx_update").exists())
        # The other build and the codec stay.
        self.assertTrue((self.root / "onnx_int8").exists())
        self.assertTrue((self.codec / "keep-me").exists())

    def test_a_build_this_version_does_not_know_is_refused(self):
        with self.assertRaises(ValueError):
            self.engine("int8").remove_build("fp16")

    def test_removing_it_also_drops_its_readiness_record(self):
        engine = self.engine("int8")
        engine._write_ready_marker()
        marker = engine._ready_marker
        self.assertTrue(marker.exists())

        self.engine("fp32").remove_build("int8")

        self.assertFalse(marker.exists())

    def test_removing_one_that_is_already_gone_says_so_without_raising(self):
        engine = self.engine("fp32")
        engine.remove_build("int8")

        self.assertFalse(engine.remove_build("int8"))


class VoiceQualityPreferenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "settings.json"
        self.store = VoiceQualityPreferenceStore(self.path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_nothing_saved_yet_means_the_shipped_default(self):
        self.assertEqual(self.store.load(), DEFAULT_PRECISION)

    def test_a_saved_choice_comes_back(self):
        self.store.save("fp32")
        self.assertEqual(VoiceQualityPreferenceStore(self.path).load(), "fp32")

    def test_a_build_this_version_does_not_know_falls_back(self):
        self.path.write_text(json.dumps({SETTINGS_KEY: "fp16"}), encoding="utf-8")
        self.assertEqual(self.store.load(), DEFAULT_PRECISION)

    def test_saving_it_keeps_the_other_preferences(self):
        VoicePreferenceStore(self.path).save("Ngọc Linh", 1.5)
        self.store.save("fp32")
        stored = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(stored["voice"], "Ngọc Linh")
        self.assertEqual(stored[SETTINGS_KEY], "fp32")

    def test_the_environment_can_try_a_build_without_saving_it(self):
        self.store.save("int8")
        with patch.dict(os.environ, {ENVIRONMENT_KEY: "fp32"}):
            self.assertEqual(self.store.load(), "fp32")
        self.assertEqual(self.store.load(), "int8")

    def test_refusing_to_save_a_build_that_does_not_exist(self):
        with self.assertRaises(ValueError):
            self.store.save("fp16")


if __name__ == "__main__":
    unittest.main()
