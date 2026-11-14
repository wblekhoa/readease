"""The VoxCPM2 engine adapter, against a stand-in runtime on real pipes."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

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

# Stand-ins for a runtime that misbehaves. Each "hang" lasts until the engine
# closes its stdin, or 3 s at most, so a test that fails cannot hang the suite.
_HANG = "import select, sys; select.select([sys.stdin], [], [], 3)\n"
NEVER_READY = _HANG
NOT_JSON_READY = "print('loading weights', flush=True)\n" + _HANG
# Writes half a ready line, then the marker file named by argv[1]: the test
# waits for the marker, so the half line is on the pipe before the clock runs.
PARTIAL_READY = textwrap.dedent("""
    import sys
    sys.stdout.write('{"ready": tr'); sys.stdout.flush()
    open(sys.argv[1], "w").close()
""") + _HANG
HANGS_ON_A_SENTENCE = textwrap.dedent("""
    import json, sys
    print(json.dumps({"ready": True}), flush=True)
    sys.stdin.readline()
""") + _HANG
DIES_MID_SENTENCE = textwrap.dedent("""
    import json, sys
    print(json.dumps({"ready": True}), flush=True)
    sys.stdin.readline()
    sys.stdout.write('{"ok": tr')
    sys.stdout.flush()
    sys.exit(1)
""")
# Every reply carries a second line nobody asked for, in the same write.
CHATTY_AFTER_REPLY = textwrap.dedent("""
    import json, sys
    import numpy as np
    print(json.dumps({"ready": True}), flush=True)
    for line in sys.stdin:
        request = json.loads(line)
        np.full(4800, 0.1, dtype="<f4").tofile(request["out"])
        sys.stdout.write(json.dumps({"ok": True}) + "\\n" + json.dumps({"ok": True, "stale": 1}) + "\\n")
        sys.stdout.flush()
""")
# Every line reaches the pipe in two writes, split inside a UTF-8 character.
SPLIT_LINES = textwrap.dedent("""
    import json, sys, time
    import numpy as np

    def send(document):
        line = json.dumps(document, ensure_ascii=False).encode("utf-8") + b"\\n"
        cut = line.index("ọ".encode("utf-8")) + 1
        sys.stdout.buffer.write(line[:cut]); sys.stdout.flush()
        time.sleep(0.05)
        sys.stdout.buffer.write(line[cut:]); sys.stdout.flush()

    send({"ready": True, "voice": "giọng"})
    for line in sys.stdin:
        request = json.loads(line)
        np.full(4800, 0.1, dtype="<f4").tofile(request["out"])
        send({"ok": True, "note": "đọc xong"})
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
        self.spawned: list[list[str]] = []
        self.processes: list[subprocess.Popen] = []
        self.model = ReadyModel(self.models / "weights")
        self.engine = self.engine_on(FAKE_SERVER, start_timeout=30)

    def engine_on(self, source: str, **options) -> voxcpm.VoxcpmSpeechEngine:
        """An engine whose runtime is `source`, run by this Python."""

        script = self.models / f"fake_server_{len(self.processes)}_{id(source)}.py"
        script.write_text(source)
        spawn = options.pop("process_factory", None) or self.spawner(script)
        engine = voxcpm.VoxcpmSpeechEngine(self.models, model=self.model, process_factory=spawn, **options)
        self.addCleanup(engine._stop)
        return engine

    def spawner(self, script: Path):
        def spawn(argv):
            self.spawned.append(argv)
            process = subprocess.Popen(
                [sys.executable, str(script), *argv[1:]],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            )
            self.processes.append(process)
            return process
        return spawn

    def audio(self, chunks) -> np.ndarray:
        return np.concatenate([np.frombuffer(chunk.pcm, dtype="<f4") for chunk in chunks])

    def assert_fails_fast(self, engine, text="Xin chào.") -> voxcpm.VoxcpmSpeechError:
        began = time.monotonic()
        with self.assertRaises(voxcpm.VoxcpmSpeechError) as raised:
            list(engine.stream(text, "voxcpm:bao-lam"))
        self.assertLess(time.monotonic() - began, 2.5)
        # Nothing is left running: the failed runtime was stopped and reaped.
        self.assertTrue(self.processes)
        self.assertTrue(all(process.poll() is not None for process in self.processes))
        return raised.exception

    # ---- a runtime that misbehaves ----------------------------------------

    def test_a_runtime_that_never_says_ready_times_out(self):
        engine = self.engine_on(NEVER_READY, start_timeout=0.3)
        self.assertIn("không trả lời", str(self.assert_fails_fast(engine)))

    def test_a_ready_line_that_is_not_json_stops_the_runtime(self):
        engine = self.engine_on(NOT_JSON_READY, start_timeout=5)
        self.assert_fails_fast(engine)
        # The unconfirmed runtime is not kept for the next sentence.
        self.assert_fails_fast(engine)
        self.assertEqual(len(self.spawned), 2)

    def test_half_a_ready_line_with_no_newline_still_times_out(self):
        marker = self.models / "half-line-written"
        script = self.models / "partial_ready.py"
        script.write_text(PARTIAL_READY)

        def spawn(argv):
            process = subprocess.Popen(
                [sys.executable, str(script), str(marker)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            )
            self.spawned.append(argv)
            self.processes.append(process)
            # The engine's clock starts when it begins to read, so the half
            # line is on the pipe first: the partial-line path is what times out.
            deadline = time.monotonic() + 10
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(marker.exists())
            return process

        engine = self.engine_on(PARTIAL_READY, process_factory=spawn, start_timeout=0.5)
        self.assertIn("không trả lời", str(self.assert_fails_fast(engine)))

    def test_a_hung_sentence_times_out_and_stops_the_runtime(self):
        engine = self.engine_on(HANGS_ON_A_SENTENCE, start_timeout=5, sentence_timeout=0.3)
        self.assertIn("dừng giữa chừng", str(self.assert_fails_fast(engine)))

    def test_a_runtime_that_dies_mid_sentence_says_so_and_restarts_next_time(self):
        """Regression guard: this already held before the reply reader was
        rewritten (it passed on db66867), so it protects that behaviour and
        is not proof of a fix."""
        engine = self.engine_on(DIES_MID_SENTENCE, start_timeout=5)
        self.assertIn("dừng giữa chừng", str(self.assert_fails_fast(engine)))
        self.assert_fails_fast(engine)
        self.assertEqual(len(self.spawned), 2)

    def test_lines_split_inside_a_character_are_read_whole(self):
        engine = self.engine_on(SPLIT_LINES, start_timeout=5)
        self.assertTrue(engine.warm())
        self.assertTrue(list(engine.stream("Một.", "voxcpm:bao-lam")))
        self.assertTrue(list(engine.stream("Hai.", "voxcpm:bao-lam")))
        self.assertEqual(len(self.spawned), 1)

    def test_warm_says_no_when_the_runtime_cannot_be_started(self):
        def refuse(argv):
            raise ValueError("bad argument")
        engine = self.engine_on(FAKE_SERVER, process_factory=refuse)
        self.assertFalse(engine.warm())

    def test_remove_waits_for_a_runtime_that_is_starting(self):
        entered, go_on = threading.Event(), threading.Event()
        spawn = self.spawner(self.models / "slow_server.py")
        (self.models / "slow_server.py").write_text(FAKE_SERVER)

        def slow_spawn(argv):
            entered.set()
            go_on.wait(5)
            return spawn(argv)

        engine = self.engine_on(FAKE_SERVER, process_factory=slow_spawn, start_timeout=30)
        warmed: list[bool] = []
        starting = threading.Thread(target=lambda: warmed.append(engine.warm()))
        starting.start()
        self.assertTrue(entered.wait(5))
        removing = threading.Thread(target=engine.remove)
        removing.start()
        removing.join(0.2)
        # The weights are not taken from under a runtime that is loading them.
        self.assertEqual(self.model.removed, 0)
        go_on.set()
        starting.join(10)
        removing.join(10)
        self.assertEqual(warmed, [True])
        self.assertEqual(self.model.removed, 1)
        # Removed after the start, so the runtime it started is stopped.
        self.assertEqual(len(self.processes), 1)
        self.assertIsNotNone(self.processes[0].poll())

    def test_remove_does_not_wait_for_a_runtime_that_never_says_ready(self):
        engine = self.engine_on(NEVER_READY, start_timeout=30)
        warmed: list[bool] = []
        starting = threading.Thread(target=lambda: warmed.append(engine.warm()))
        starting.start()
        deadline = time.monotonic() + 5
        while engine._starting is None and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIsNotNone(engine._starting)
        removed: list[bool] = []
        removing = threading.Thread(target=lambda: removed.append(engine.remove()))
        began = time.monotonic()
        removing.start()
        removing.join(2)
        self.assertFalse(removing.is_alive(), "remove is stuck behind the start")
        self.assertLess(time.monotonic() - began, 2.0)
        starting.join(5)
        # The warm-up that was cut short ends cleanly, with a plain False.
        self.assertEqual(warmed, [False])
        self.assertEqual(removed, [True])
        self.assertEqual(self.model.removed, 1)
        self.assertTrue(all(process.poll() is not None for process in self.processes))

    def test_a_spawn_failure_in_stream_is_a_speech_error(self):
        for failure in (OSError("no exec"), ValueError("bad argument")):
            def refuse(argv, failure=failure):
                raise failure
            engine = self.engine_on(FAKE_SERVER, process_factory=refuse)
            with self.assertRaises(voxcpm.VoxcpmSpeechError):
                list(engine.stream("Xin chào.", "voxcpm:bao-lam"))

    def test_a_line_nobody_asked_for_restarts_the_runtime(self):
        engine = self.engine_on(CHATTY_AFTER_REPLY, start_timeout=5)
        self.assertTrue(list(engine.stream("Một.", "voxcpm:bao-lam")))
        # The unsolicited line is not taken as the reply to the next sentence.
        self.assertTrue(list(engine.stream("Hai.", "voxcpm:bao-lam")))
        self.assertEqual(len(self.spawned), 2)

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

    def test_installed_size_skips_links_and_unfinished_downloads(self):
        self.model.path.mkdir()
        (self.model.path / "model.safetensors").write_bytes(b"x" * 10)
        # Left by a download that was cut off; swept by the next one.
        (self.model.path / ".download-abc123.tmp").write_bytes(b"p" * 1000)
        elsewhere = self.models / "elsewhere.bin"
        elsewhere.write_bytes(b"e" * 5000)
        (self.model.path / "linked.bin").symlink_to(elsewhere)
        self.assertEqual(self.engine.installed_size(), 10)

    def test_installed_size_survives_a_folder_it_cannot_read(self):
        self.model.path.mkdir()
        with mock.patch.object(Path, "rglob", side_effect=PermissionError("denied")):
            self.assertEqual(self.engine.installed_size(), 0)

    def test_weights_ready_is_said_apart_from_the_runtime(self):
        self.engine.runtime_path.unlink()
        self.assertTrue(self.engine.is_weights_ready)
        self.assertFalse(self.engine.is_model_ready)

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
