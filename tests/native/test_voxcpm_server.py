"""The VoxCPM2 runtime server (native/voxcpm-server/voxcpm_server.py).

It runs inside a different Python (3.12, with MLX), so these tests never import
the real `mlx`: a driver script injects stub `mlx` / `mlx_audio` modules and runs
`main()` in a child process. A child, because `main()` redirects file
descriptor 1 for good and must not do that to the test runner.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


SERVER = Path(__file__).resolve().parents[2] / "native" / "voxcpm-server" / "voxcpm_server.py"

# Runs main() with stub MLX modules. The stub model yields three segments
# (100, 200, 300 samples of 0.1, 0.2, 0.3) and, like a native library, writes
# straight to file descriptor 1 while it works; "silent" yields none.
DRIVER = r'''
import importlib.util, os, sys, types
import numpy as np

path = sys.argv[1]
arguments = sys.argv[2:]


def stub(name, **attributes):
    module = types.ModuleType(name)
    module.__dict__.update(attributes)
    sys.modules[name] = module
    return module


class Segment:
    def __init__(self, audio):
        self.audio = audio


class Model:
    def generate(self, text, ref_audio, ref_text):
        os.write(1, b"native library output\n")
        print("python library output", flush=True)
        if text == "boom":
            raise RuntimeError("boom")
        if text == "silent":
            return
        for count, value in ((100, 0.1), (200, 0.2), (300, 0.3)):
            yield Segment(np.full(count, value, dtype="float32"))


core = stub("mlx.core", metal=types.SimpleNamespace(is_available=lambda: True))
stub("mlx", core=core)
stub("mlx_audio")
stub("mlx_audio.tts")
stub("mlx_audio.tts.utils", load=lambda directory: Model())

spec = importlib.util.spec_from_file_location("voxcpm_server", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.argv = ["voxcpm-server", *arguments]
raise SystemExit(module.main())
'''

# `--version` must not touch MLX: any import of it fails loudly here.
VERSION_DRIVER = r'''
import importlib.util, sys
sys.modules["mlx"] = None
sys.modules["mlx.core"] = None
sys.modules["mlx_audio"] = None
spec = importlib.util.spec_from_file_location("voxcpm_server", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
sys.argv = ["voxcpm-server", *sys.argv[2:]]
raise SystemExit(module.main())
'''


def run_server(requests: list[dict], *arguments: str) -> tuple[list[str], str, int]:
    """(stdout lines, stderr, exit code) of `main()` fed `requests` on stdin."""

    done = subprocess.run(
        [sys.executable, "-c", DRIVER, str(SERVER), *(arguments or ("model-directory",))],
        input="".join(json.dumps(request) + "\n" for request in requests),
        capture_output=True,
        text=True,
        timeout=60,
    )
    return done.stdout.splitlines(), done.stderr, done.returncode


class VoxcpmServerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def request(self, text: str = "Xin chào.", name: str = "sentence.f32") -> dict:
        return {"text": text, "ref_audio": "voice.wav", "ref_text": "x", "out": str(self.folder / name)}

    def test_A1_native_output_on_fd_1_cannot_corrupt_the_replies(self):
        lines, stderr, code = run_server([self.request()])

        self.assertEqual(code, 0)
        # Every stdout line is a protocol line: the ready line, then the reply.
        documents = [json.loads(line) for line in lines]
        self.assertEqual(len(documents), 2)
        self.assertIs(documents[0]["ready"], True)
        self.assertIs(documents[1]["ok"], True)
        # What the libraries wrote - through fd 1 and through print - went to stderr.
        self.assertIn("native library output", stderr)
        self.assertIn("python library output", stderr)

    def test_A2_every_segment_the_model_yields_is_joined(self):
        lines, _, _ = run_server([self.request()])

        # Only JSON lines: this test is about the audio, not about stray output (A1).
        replies = [json.loads(line) for line in lines if line.startswith("{")]
        self.assertEqual(replies[1], {"ok": True, "samples": 600})
        audio = np.fromfile(self.folder / "sentence.f32", dtype="<f4")
        expected = np.concatenate([
            np.full(100, 0.1, dtype="<f4"), np.full(200, 0.2, dtype="<f4"), np.full(300, 0.3, dtype="<f4"),
        ])
        np.testing.assert_array_equal(audio, expected)

    def test_a_sentence_with_no_audio_or_an_error_fails_alone(self):
        lines, _, _ = run_server([
            self.request("silent", "a.f32"), self.request("boom", "b.f32"), self.request("Xin chào.", "c.f32"),
        ])

        replies = [json.loads(line) for line in lines if line.startswith("{")][1:]
        self.assertEqual([reply["ok"] for reply in replies], [False, False, True])
        self.assertIn("RuntimeError: boom", replies[1]["error"])

    def test_A3_version_prints_and_exits_without_loading_a_model(self):
        from vieneu_reader.speech.voxcpm import runtime

        done = subprocess.run(
            [sys.executable, "-c", VERSION_DRIVER, str(SERVER), "--version"],
            capture_output=True, text=True, timeout=60,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), runtime.RUNTIME_VERSION)

    def test_A3_the_ready_line_carries_the_same_version(self):
        from vieneu_reader.speech.voxcpm import runtime

        lines, _, _ = run_server([])

        ready = json.loads(lines[0])
        self.assertEqual(ready["version"], runtime.RUNTIME_VERSION)
        self.assertIs(ready["metal"], True)

    def test_without_a_model_directory_it_says_how_to_run(self):
        lines, stderr, code = run_server([], *("one", "two"))

        self.assertEqual((lines, code), ([], 2))
        self.assertIn("usage", stderr)


if __name__ == "__main__":
    unittest.main()
