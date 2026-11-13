"""The VoxCPM2 voices on the wire: listed only once on this Mac, routed by
their `voxcpm:` id, and prepared or removed by name."""

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from vieneu_reader.domain.models import Voice
from vieneu_reader.headless.server import serve
from vieneu_reader.speech.voxcpm.voices import VOICES

from tests.headless.test_server_english import FakeEnglish, FakeVietnamese, _chunk

VIETNAMESE = "Đọc sách là nghe bằng mắt, và đoạn này đến từ một cuốn sách tiếng Việt."


class FakeVoxcpm(FakeEnglish):
    engine_version = "fake-voxcpm"
    model_revision = "voxcpm-1"
    is_runtime_ready = True

    def voices(self) -> tuple[Voice, ...]:
        return tuple(Voice(id=voice.id, label=voice.label) for voice in VOICES[:2])

    def gender_of(self, voice_id: str) -> str | None:
        return next((voice.gender for voice in VOICES if voice.id == voice_id), None)

    def stream(self, text, voice_id, settings):
        self.requests.append((text, voice_id))
        yield _chunk()


def run_server(requests, voxcpm, settings_path=None) -> list[dict]:
    reader = io.StringIO("".join(json.dumps(request) + "\n" for request in requests))
    writer = io.StringIO()
    serve(reader, writer, FakeVietnamese(), settings_path=settings_path, voxcpm_engine=voxcpm)
    return [json.loads(line) for line in writer.getvalue().splitlines()]


class VoxcpmOnTheWireTests(unittest.TestCase):
    def test_listed_only_once_on_this_mac_under_their_engine(self) -> None:
        absent = run_server([{"id": 1, "method": "voices"}], FakeVoxcpm(ready=False))
        present = run_server([{"id": 1, "method": "voices"}], FakeVoxcpm(ready=True))

        self.assertEqual([voice["id"] for voice in absent[0]["result"]["voices"]], ["adam"])
        listed = present[0]["result"]["voices"][1:]
        self.assertEqual([voice["id"] for voice in listed], ["voxcpm:bao-lam", "voxcpm:ong-khang"])
        self.assertEqual(listed[0]["engine"], "voxcpm")
        self.assertEqual(listed[0]["gender"], "male")
        self.assertEqual(listed[0]["languages"], ["vi", "en"])
        self.assertFalse(listed[0]["paid"])
        self.assertEqual(listed[0]["label"], "Bảo Lâm — Nam · Trầm ấm, chậm rãi")

    def _read(self, voxcpm: FakeVoxcpm):
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 2, "method": "read", "params": {"text": VIETNAMESE, "voice_id": "voxcpm:thu-ha"}}],
                voxcpm, settings_path=Path(directory) / "settings.json",
            )
        return replies[-1]

    def test_a_voxcpm_voice_is_read_by_the_voxcpm_engine(self) -> None:
        voxcpm = FakeVoxcpm()
        reply = self._read(voxcpm)
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(voxcpm.requests[0][1], "voxcpm:thu-ha")

    def test_a_voxcpm_voice_whose_model_is_gone_is_refused_as_missing(self) -> None:
        voxcpm = FakeVoxcpm(ready=False)
        reply = self._read(voxcpm)
        self.assertFalse(reply["ok"])
        self.assertIn("voice_unavailable: model_missing", reply["error"])
        self.assertEqual(voxcpm.requests, [])

    def test_status_says_ready_supported_and_size(self) -> None:
        replies = run_server([{"id": 1, "method": "model.status"}], FakeVoxcpm(ready=False))
        block = replies[0]["result"]["voxcpm"]
        self.assertFalse(block["ready"])
        self.assertIsInstance(block["supported"], bool)
        self.assertTrue(block["runtime"])
        self.assertGreater(block["download_bytes"], 3_000_000_000)

    def test_prepare_and_remove_by_name(self) -> None:
        voxcpm = FakeVoxcpm(ready=False)
        replies = run_server(
            [
                {"id": 1, "method": "model.prepare", "params": {"engine": "voxcpm"}},
                {"id": 2, "method": "model.remove_build", "params": {"engine": "voxcpm"}},
            ],
            voxcpm,
        )
        self.assertEqual(voxcpm.prepared, 1)
        self.assertEqual(voxcpm.removed, 1)
        results = [reply.get("result") for reply in replies if "result" in reply]
        self.assertIn({"ready": True}, results)
        self.assertIn({"removed": True}, results)


if __name__ == "__main__":
    unittest.main()
