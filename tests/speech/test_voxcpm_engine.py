"""The VoxCPM2 engine adapter, against a stand-in runtime on real pipes."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import numpy as np

from vieneu_reader.speech.voxcpm import engine as voxcpm
from vieneu_reader.speech.voxcpm.voices import VOICE_IDS, VOICES, voice_of

# Speaks every sentence as a 0.5 s tone at 0.5 full scale; "boom" fails.
FAKE_SERVER = textwrap.dedent("""
    import json, sys
    import numpy as np
    print(json.dumps({"ready": True, "metal": False}), flush=True)
    for line in sys.stdin:
        request = json.loads(line)
        if request["text"].startswith("boom"):
            print(json.dumps({"ok": False, "error": "boom"}), flush=True)
            continue
        t = np.arange(24000) / 48000
        np.asarray(0.5 * np.sin(2 * np.pi * 220 * t), dtype="<f4").tofile(request["out"])
        print(json.dumps({"ok": True, "samples": 24000}), flush=True)
""")


class ReadyModel:
    is_model_ready = True

    def __init__(self, path: Path):
        self.path = path
        self.removed = 0

    def remove(self) -> bool:
        self.removed += 1
        return True


class VoxcpmEngineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.models = Path(folder.name)
        runtime = self.models / voxcpm.RUNTIME_DIRECTORY / voxcpm.RUNTIME_EXECUTABLE
        runtime.parent.mkdir(parents=True)
        runtime.write_text("#!/bin/sh\n")
        runtime.chmod(0o755)
        script = self.models / "fake_server.py"
        script.write_text(FAKE_SERVER)
        self.spawned: list[list[str]] = []

        def spawn(argv):
            self.spawned.append(argv)
            return subprocess.Popen(
                [sys.executable, str(script), *argv[1:]],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            )

        self.model = ReadyModel(self.models / "weights")
        self.engine = voxcpm.VoxcpmSpeechEngine(self.models, model=self.model, process_factory=spawn, start_timeout=30)
        self.addCleanup(self.engine._stop)

    def audio(self, chunks) -> np.ndarray:
        return np.concatenate([np.frombuffer(chunk.pcm, dtype="<f4") for chunk in chunks])

    def test_fourteen_named_voices_each_with_its_clip(self):
        self.assertEqual(len(VOICES), 14)
        self.assertEqual(len(VOICE_IDS), 14)
        for voice in VOICES:
            self.assertTrue(voice.id.startswith("voxcpm:"))
            # Two parts: never read as a paid `provider:model:voice` id.
            self.assertEqual(voice.id.count(":"), 1)
            self.assertTrue(voice.clip.is_file(), voice.slug)
            self.assertIn(voice.gender, ("male", "female"))
        self.assertEqual(sum(voice.gender == "male" for voice in VOICES), 7)

    def test_speaks_a_sentence_at_48k_in_slices_and_levels_it(self):
        chunks = list(self.engine.stream("Xin chào.", "voxcpm:thu-ha"))
        self.assertTrue(all(chunk.sample_rate == 48_000 for chunk in chunks))
        self.assertGreater(len(chunks), 1)
        audio = self.audio(chunks)
        # Raised by the voice's gain, then held under the ceiling.
        self.assertLessEqual(float(np.abs(audio).max()), voxcpm.LIMIT_CEILING + 1e-6)
        self.assertGreater(float(np.abs(audio).max()), 0.6)
        self.assertEqual(len(self.spawned), 1)
        self.assertEqual(self.spawned[0][1], str(self.model.path))

    def test_the_runtime_stays_warm_between_sentences(self):
        list(self.engine.stream("Một.", "voxcpm:bao-lam"))
        list(self.engine.stream("Hai.", "voxcpm:ha-vy"))
        self.assertEqual(len(self.spawned), 1)

    def test_a_failed_sentence_says_so_and_the_next_one_still_reads(self):
        with self.assertRaises(voxcpm.VoxcpmSpeechError):
            list(self.engine.stream("boom", "voxcpm:bao-lam"))
        self.assertTrue(list(self.engine.stream("Tiếp.", "voxcpm:bao-lam")))

    def test_unknown_voice_and_empty_text_are_refused(self):
        with self.assertRaises(ValueError):
            list(self.engine.stream("Xin chào.", "voxcpm:nobody"))
        with self.assertRaises(ValueError):
            list(self.engine.stream("   ", "voxcpm:bao-lam"))

    def test_cancel_drops_the_rest_of_a_sentence(self):
        stream = self.engine.stream("Xin chào.", "voxcpm:bao-lam")
        next(stream)
        self.engine.cancel()
        self.assertEqual(list(stream), [])

    def test_idle_release_stops_the_runtime_and_the_next_sentence_restarts_it(self):
        list(self.engine.stream("Một.", "voxcpm:bao-lam"))
        self.assertFalse(self.engine.release_if_idle(60))
        self.assertTrue(self.engine.release_if_idle(0, now=self.engine._last_used + 1))
        list(self.engine.stream("Hai.", "voxcpm:bao-lam"))
        self.assertEqual(len(self.spawned), 2)

    def test_not_ready_without_the_runtime_and_refuses_to_download(self):
        self.engine.runtime_path.unlink()
        self.assertFalse(self.engine.is_model_ready)
        with self.assertRaises(voxcpm.VoxcpmModelError):
            self.engine.prepare_model(lambda progress, message: None)
        with self.assertRaises(voxcpm.VoxcpmSpeechError):
            list(self.engine.stream("Xin chào.", "voxcpm:bao-lam"))

    def test_installed_size_counts_the_weights_not_the_runtime(self):
        self.assertEqual(self.engine.installed_size(), 0)
        self.model.path.mkdir()
        (self.model.path / "model.safetensors").write_bytes(b"x" * 10)
        self.assertEqual(self.engine.installed_size(), 10)

    def test_remove_takes_the_weights_and_keeps_the_runtime(self):
        self.assertTrue(self.engine.remove())
        self.assertEqual(self.model.removed, 1)
        self.assertTrue(self.engine.runtime_path.is_file())

    def test_cache_identity_names_the_voices(self):
        self.assertIn("+voxcpm-", self.engine.model_revision)
        self.assertEqual(self.engine.gender_of("voxcpm:gia-phong"), "male")
        self.assertEqual(voice_of("voxcpm:diem-my").name, "Diễm My")


class LimiterTests(unittest.TestCase):
    def test_quiet_audio_passes_unchanged(self):
        audio = np.full(4800, 0.2, dtype=np.float32)
        self.assertTrue(np.allclose(voxcpm.limit(audio), audio))

    def test_a_peak_is_held_under_the_ceiling(self):
        audio = np.full(48000, 0.2, dtype=np.float32)
        audio[24000:24100] = 1.5
        out = voxcpm.limit(audio)
        self.assertLessEqual(float(np.abs(out).max()), voxcpm.LIMIT_CEILING + 1e-6)
        # Far from the peak, nothing moved.
        self.assertTrue(np.allclose(out[:20000], 0.2))


if __name__ == "__main__":
    unittest.main()
