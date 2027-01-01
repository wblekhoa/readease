"""ReadEase's on-demand VoxCPM2 voice download (plan: ai-memory/plans/voxcpm2-local-voice.md)."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from vieneu_reader.speech.kokoro import EnglishModelError
from vieneu_reader.speech.voxcpm import model as voxcpm

GIB = 1 << 30


class VoxcpmModelTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.models = Path(folder.name)
        # The real weights are 3.2 GB; the checks are the same on small files.
        self.payloads = {"config.json": b"{}", "model.safetensors": b"w" * 300}
        files = tuple((n, hashlib.sha256(p).hexdigest(), len(p)) for n, p in self.payloads.items())
        patch = mock.patch.object(voxcpm, "MODEL_FILES", files)
        patch.start()
        self.addCleanup(patch.stop)

    def fetcher(self, payloads):
        calls = []

        def fetch(url, target, expected, progress):
            calls.append(url)
            body = payloads[url.rsplit("/", 1)[1]]
            if hashlib.sha256(body).hexdigest() != expected:
                raise EnglishModelError("mismatch")
            target.write_bytes(body)
            progress(len(body))
        return fetch, calls

    def test_every_file_lands_pinned_and_the_model_is_ready(self):
        fetch, calls = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        self.assertFalse(model.is_model_ready)
        seen = []
        model.prepare_model(lambda fraction, message: seen.append(fraction))
        self.assertTrue(model.is_model_ready)
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(voxcpm.MODEL_REVISION in url for url in calls))
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(seen[-1], 1.0)
        model.prepare_model(lambda *_: None)
        self.assertEqual(len(calls), 2)

    def test_a_retry_after_a_failure_fetches_only_what_is_missing(self):
        fetch, calls = self.fetcher({**self.payloads, "model.safetensors": b"broken"})
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        with self.assertRaises(voxcpm.VoxcpmModelError) as raised:
            model.prepare_model(lambda *_: None)
        self.assertIn("không khớp", str(raised.exception))
        self.assertFalse(model.is_model_ready)
        fetch, calls = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.prepare_model(lambda *_: None)
        self.assertTrue(model.is_model_ready)
        self.assertEqual([url.rsplit("/", 1)[1] for url in calls], ["model.safetensors"])

    def test_a_network_failure_is_said_as_one(self):
        def fetch(*_):
            raise OSError("offline")
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        with self.assertRaises(voxcpm.VoxcpmModelError) as raised:
            model.prepare_model(lambda *_: None)
        self.assertIn("kết nối mạng", str(raised.exception))

    def test_remove_deletes_the_model_folder_only(self):
        fetch, _ = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.prepare_model(lambda *_: None)
        (self.models / "other").mkdir()
        self.assertTrue(model.remove())
        self.assertFalse(model.is_model_ready)
        self.assertTrue((self.models / "other").is_dir())
        self.assertFalse(model.remove())

    def test_remove_refuses_a_model_folder_that_is_a_link(self):
        elsewhere = self.models / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "keep.bin").write_bytes(b"k")
        (self.models / voxcpm.MODEL_DIRECTORY).symlink_to(elsewhere, target_is_directory=True)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=self.fetcher(self.payloads)[0])
        with self.assertRaises(ValueError):
            model.remove()
        self.assertTrue((elsewhere / "keep.bin").is_file())

    def test_a_cut_off_file_beside_whole_weights_is_swept(self):
        fetch, calls = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.prepare_model(lambda *_: None)
        stale = model.path / ".download-abc123.tmp"
        stale.write_bytes(b"p" * 1000)
        model.prepare_model(lambda *_: None)
        self.assertFalse(stale.exists())
        self.assertEqual(len(calls), 2)

    def test_remove_takes_a_cut_off_file_with_the_weights(self):
        fetch, _ = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.prepare_model(lambda *_: None)
        (model.path / ".download-abc123.tmp").write_bytes(b"p" * 1000)
        self.assertTrue(model.remove())
        self.assertFalse(model.path.exists())

    def test_a_new_download_sweeps_what_a_cut_off_one_left(self):
        fetch, _ = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.path.mkdir(parents=True)
        stale = model.path / ".download-abc123.tmp"
        stale.write_bytes(b"p" * 1000)
        model.prepare_model(lambda *_: None)
        self.assertTrue(model.is_model_ready)
        self.assertFalse(stale.exists())

    def test_offered_only_on_apple_silicon_with_16_gb(self):
        self.assertTrue(voxcpm.is_supported("arm64", 16 * GIB))
        self.assertTrue(voxcpm.is_supported("arm64", 64 * GIB))
        self.assertFalse(voxcpm.is_supported("arm64", 8 * GIB))
        self.assertFalse(voxcpm.is_supported("x86_64", 64 * GIB))
        self.assertFalse(voxcpm.is_supported("arm64", None))

    def test_remaining_bytes_is_what_is_not_on_disk_at_its_size_and_never_hashes(self):
        model = voxcpm.VoxcpmModel(self.models)
        total = sum(len(body) for body in self.payloads.values())
        self.assertEqual(model.remaining_bytes(), total)
        model.path.mkdir()
        (model.path / "config.json").write_bytes(self.payloads["config.json"])
        (model.path / "model.safetensors").write_bytes(b"cut")
        self.assertEqual(model.remaining_bytes(), len(self.payloads["model.safetensors"]))
        with mock.patch.object(voxcpm, "_sha256", side_effect=AssertionError("must not hash")):
            self.assertEqual(model.remaining_bytes(), len(self.payloads["model.safetensors"]))

    def test_remaining_bytes_is_zero_once_the_model_is_ready(self):
        fetch, _ = self.fetcher(self.payloads)
        model = voxcpm.VoxcpmModel(self.models, file_fetcher=fetch)
        model.prepare_model(lambda *_: None)
        self.assertEqual(model.remaining_bytes(), 0)


if __name__ == "__main__":
    unittest.main()
