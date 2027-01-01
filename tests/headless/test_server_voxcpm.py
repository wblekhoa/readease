"""The VoxCPM2 voices on the wire: listed only once on this Mac, routed by
their `voxcpm:` id, and prepared or removed by name."""

from __future__ import annotations

import io
import json
import queue
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from vieneu_reader.domain.models import Voice
from vieneu_reader.headless import server as server_module
from vieneu_reader.headless.server import _Session, serve
from vieneu_reader.speech.contracts import SynthesisSettings
from vieneu_reader.speech.voxcpm import engine as voxcpm_engine
from vieneu_reader.speech.voxcpm.voices import VOICES

from tests.headless import test_server_english as english_tests
from tests.headless.test_server_english import FakeEnglish, FakeVietnamese, _chunk

GIB = 1 << 30

VIETNAMESE = "Đọc sách là nghe bằng mắt, và đoạn này đến từ một cuốn sách tiếng Việt."


class FakeVoxcpm(FakeEnglish):
    engine_version = "fake-voxcpm"
    model_revision = "voxcpm-1"
    is_runtime_ready = True
    runtime_current = True
    has_runtime_pin = False
    remaining = 3_221_000_000
    archive = 0
    #: None: the weights are there exactly when the voices are ready.
    weights = None

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        #: The reading language each sentence was sent with.
        self.languages: list = []

    @property
    def is_weights_ready(self) -> bool:
        return self.ready if self.weights is None else self.weights

    def download_bytes(self) -> int:
        return self.remaining + self.archive

    def voices(self) -> tuple[Voice, ...]:
        return tuple(Voice(id=voice.id, label=voice.label) for voice in VOICES[:2])

    def gender_of(self, voice_id: str) -> str | None:
        return next((voice.gender for voice in VOICES if voice.id == voice_id), None)

    @staticmethod
    def languages_of(voice_id: str) -> tuple[str, ...]:
        return voxcpm_engine.VoxcpmSpeechEngine.languages_of(voice_id)

    def stream(self, text, voice_id, settings, *, language=None):
        self.requests.append((text, voice_id))
        self.languages.append(language)
        yield _chunk()

    spoken_text = staticmethod(voxcpm_engine.spoken_text)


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
        self.assertEqual(listed[0]["languages"], ["vi"])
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

    def _status(self, voxcpm: FakeVoxcpm, machine: str = "arm64", memory: "int | None" = 16 * GIB) -> dict:
        with mock.patch.object(server_module.platform, "machine", return_value=machine), \
                mock.patch.object(server_module, "_physical_memory", return_value=memory):
            replies = run_server([{"id": 1, "method": "model.status"}], voxcpm)
        return replies[0]["result"]["voxcpm"]

    def test_status_says_ready_supported_and_size(self) -> None:
        block = self._status(FakeVoxcpm(ready=False))
        self.assertFalse(block["ready"])
        self.assertIs(block["supported"], True)
        self.assertTrue(block["runtime"])
        self.assertGreater(block["download_bytes"], 3_000_000_000)

    def test_A8_status_says_whether_a_runtime_can_be_downloaded_and_is_current(self) -> None:
        # No pin ships yet: nothing to download, whatever the Mac.
        block = self._status(FakeVoxcpm())
        self.assertIs(block["runtime_download"], False)
        self.assertIs(block["runtime_current"], True)
        # A pin, a Mac that can run it, and a runtime that is not the pinned one.
        voxcpm = FakeVoxcpm(ready=False)
        voxcpm.has_runtime_pin = True
        voxcpm.runtime_current = False
        voxcpm.is_runtime_ready = False
        voxcpm.archive = 87_000_000
        block = self._status(voxcpm)
        self.assertIs(block["runtime_download"], True)
        self.assertIs(block["runtime_current"], False)
        self.assertIs(block["runtime"], False)
        # download_bytes is the engine's: remaining weights plus the archive.
        self.assertEqual(block["download_bytes"], 3_221_000_000 + 87_000_000)
        # The same pin on a Mac that cannot run it offers nothing.
        for machine, memory in (("x86_64", 64 * GIB), ("arm64", 8 * GIB), ("arm64", None)):
            self.assertIs(self._status(voxcpm, machine=machine, memory=memory)["runtime_download"], False)

    def test_status_says_unsupported_off_apple_silicon_or_under_16_gb(self) -> None:
        self.assertIs(self._status(FakeVoxcpm(), machine="x86_64", memory=64 * GIB)["supported"], False)
        self.assertIs(self._status(FakeVoxcpm(), memory=8 * GIB)["supported"], False)
        self.assertIs(self._status(FakeVoxcpm(), memory=None)["supported"], False)

    def test_status_says_whether_the_weights_are_whole_apart_from_the_runtime(self) -> None:
        # RE-VOICE-017: weights on disk, no runtime - Remove still has something to take.
        voxcpm = FakeVoxcpm(ready=False)
        voxcpm.is_runtime_ready = False
        voxcpm.weights = True
        block = self._status(voxcpm)
        self.assertIs(block["weights_ready"], True)
        self.assertIs(block["ready"], False)
        self.assertIs(self._status(FakeVoxcpm(ready=False))["weights_ready"], False)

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
        # Listed after the download, gone after the removal: the shell lists again on each.
        events = [reply for reply in replies if reply.get("event") == "voices"]
        self.assertEqual(events, [{"event": "voices", "providers": ["local"]}] * 2)


    def test_status_counts_the_catalogue_voices(self) -> None:
        # RE-VOICE-001: the page shows how many voices the library brings.
        self.assertEqual(self._status(FakeVoxcpm(ready=False))["voices"], len(VOICES))

    def test_a_voice_declared_english_lists_english(self) -> None:
        # RE-VOICE-016: the listing says what each voice declares, not a fixed pair.
        class English(FakeVoxcpm):
            @staticmethod
            def languages_of(voice_id):
                return ("en",) if voice_id == "voxcpm:ong-khang" else ("vi",)

        replies = run_server([{"id": 1, "method": "voices"}], English(ready=True))
        listed = {voice["id"]: voice for voice in replies[0]["result"]["voices"]}
        self.assertEqual(listed["voxcpm:bao-lam"]["languages"], ["vi"])
        self.assertEqual(listed["voxcpm:ong-khang"]["languages"], ["en"])


class VieneuRemoveTests(unittest.TestCase):
    def test_removing_a_vieneu_build_relists_the_voices(self) -> None:
        # RE-VOICE-003: the build in use can go, and the voice list follows.
        class Removable(FakeVietnamese):
            def remove_build(self, precision):
                return precision == "fp32"

        reader = io.StringIO("".join(json.dumps(request) + "\n" for request in [
            {"id": 9, "method": "model.remove_build", "params": {"precision": "fp32"}},
            {"id": 10, "method": "model.remove_build", "params": {"precision": "int8"}},
        ]))
        writer = io.StringIO()
        serve(reader, writer, Removable())
        replies = [json.loads(line) for line in writer.getvalue().splitlines()]

        self.assertEqual(replies[0]["result"], {"removed": True})
        self.assertEqual(replies.count({"event": "voices", "providers": ["local"]}), 1)


class VoxcpmRemoveTests(unittest.TestCase):
    def test_a_removed_runtime_is_forgotten_as_warm(self) -> None:
        voxcpm = FakeVoxcpm(ready=True)
        session = _Session(io.StringIO(""), io.StringIO(), FakeVietnamese(), voxcpm_engine=voxcpm)
        session._warmed.add(voxcpm)

        session._model_remove_build(1, {"engine": "voxcpm"})

        self.assertEqual(voxcpm.removed, 1)
        # A later download must be warmed again, not skipped as already warm.
        self.assertNotIn(voxcpm, session._warmed)


class VoxcpmLanguageTests(unittest.TestCase):
    """RE-VOICE-018: VoxCPM2 is told the reading's language, the fallback for a
    sentence too short to tell its own; the other voices' calls are unchanged."""

    def test_the_reading_language_reaches_the_voxcpm_engine(self) -> None:
        voxcpm = FakeVoxcpm()
        text = VIETNAMESE + " He was born in 1984 and paid 3 dollars."
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 2, "method": "read", "params": {"text": text, "voice_id": "voxcpm:thu-ha"}}],
                voxcpm, settings_path=Path(directory) / "settings.json",
            )
        self.assertTrue(replies[-1]["ok"], replies[-1])
        self.assertEqual([said for said, _ in voxcpm.requests][-1], "He was born in 1984 and paid 3 dollars.")
        self.assertEqual(voxcpm.languages, ["vi", "vi"])

    def test_the_cache_keys_voxcpm_audio_on_the_text_it_is_sent(self) -> None:
        voxcpm = FakeVoxcpm()
        english = FakeEnglish()
        session = _Session(io.StringIO(""), io.StringIO(), FakeVietnamese(),
                           audio_cache=object(), english_engine=english, voxcpm_engine=voxcpm)
        session._cache_reading = True
        settings = SynthesisSettings()

        def key(engine, language):
            return session._sentence_cache_key(engine, "Chapter 4.", "voxcpm:thu-ha", settings, language)

        # "Chapter 4." is too short to tell: a Vietnamese book says "bốn", an
        # English one "four", and neither may be replayed for the other.
        self.assertNotEqual(key(voxcpm, "vi"), key(voxcpm, "en"))
        # The other engines key on the sentence as before.
        self.assertEqual(key(english, "vi"), key(english, "en"))


class VoxcpmSlowOpeningTests(unittest.TestCase):
    """RE-VOICE-023: macOS checks the runtime the first time it opens (up to
    46 s measured). The engine keeps answering all that while, and Stop stops."""

    class Opening(FakeVoxcpm):
        """Says nothing until `open` is set, as a runtime still starting."""

        def __init__(self) -> None:
            super().__init__()
            self.open, self.asked, self.cancels = threading.Event(), threading.Event(), 0

        def cancel(self) -> None:
            self.cancels += 1

        def stream(self, text, voice_id, settings, *, language=None):
            self.asked.set()
            self.open.wait(10)
            yield from super().stream(text, voice_id, settings, language=language)

    def setUp(self) -> None:
        self.voxcpm = self.Opening()
        self.lines: "queue.Queue[str | None]" = queue.Queue()
        self.replies: "queue.Queue[dict]" = queue.Queue()
        replies = self.replies

        class Writer(io.StringIO):
            def write(self, line: str) -> int:
                replies.put(json.loads(line))
                return len(line)

        self.server = threading.Thread(target=serve, args=(iter(self.lines.get, None), Writer(), FakeVietnamese()),
                                       kwargs={"voxcpm_engine": self.voxcpm}, daemon=True)
        self.server.start()
        self.addCleanup(self._finish)
        self.say(1, "read", text=VIETNAMESE, voice_id="voxcpm:thu-ha")
        self.assertTrue(self.voxcpm.asked.wait(5))

    def _finish(self) -> None:
        self.voxcpm.open.set()
        self.lines.put(None)
        self.server.join(10)
        self.assertFalse(self.server.is_alive())

    def say(self, request_id: int, method: str, **params) -> None:
        self.lines.put(json.dumps({"id": request_id, "method": method, "params": params}))

    def reply_to(self, request_id: int) -> dict:
        while True:
            reply = self.replies.get(timeout=2)
            if reply.get("id") == request_id and "ok" in reply:
                return reply

    def test_other_requests_are_answered_while_the_voice_opens(self) -> None:
        self.say(2, "ping")
        self.assertTrue(self.reply_to(2)["ok"])
        self.voxcpm.open.set()
        self.assertEqual(self.reply_to(1)["result"]["stopped"], False)

    def test_stop_ends_the_reading_before_the_voice_has_opened(self) -> None:
        self.say(2, "stop")
        self.assertTrue(self.reply_to(2)["result"]["stopped"])
        ended = self.reply_to(1)["result"]
        self.assertEqual((ended["stopped"], ended["voiced_frames"]), (True, 0))
        self.assertEqual(self.voxcpm.cancels, 1)
        # The stop was for that reading: the next one speaks.
        self.voxcpm.open.set()
        self.say(3, "read", text=VIETNAMESE, voice_id="voxcpm:thu-ha")
        self.assertEqual(self.reply_to(3)["result"]["stopped"], False)

    def test_a_voice_that_cannot_open_fails_the_reading_with_its_reason(self) -> None:
        def broken(*_, **__):
            raise RuntimeError("Không khởi động được giọng VoxCPM2.")
            yield

        self.voxcpm.open.set()
        self.reply_to(1)
        self.voxcpm.stream = broken
        self.say(4, "read", text=VIETNAMESE, voice_id="voxcpm:thu-ha")
        self.assertIn("Không khởi động được giọng VoxCPM2.", self.reply_to(4)["error"])


class VoxcpmIdleReleaseTests(unittest.TestCase):
    """RE-VOICE-005: the VoxCPM2 runtime holds about 7 GB, so it is released
    when idle even when it speaks the saved voice; restarting it on the next
    sentence takes about 2 s. The other local models keep the saved voice warm."""

    Releasable = english_tests.IdleModelReleaseTests.Releasable

    def _session(self, saved_voice: str):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        settings_path = Path(directory.name) / "settings.json"
        settings_path.write_text(json.dumps({"voice": saved_voice}), encoding="utf-8")
        vietnamese = self.Releasable(FakeVietnamese())
        english = self.Releasable(FakeEnglish(ready=True))
        voxcpm = self.Releasable(FakeVoxcpm(ready=True))
        session = _Session(io.StringIO(""), io.StringIO(), vietnamese, settings_path=settings_path,
                           english_engine=english, voxcpm_engine=voxcpm)
        return session, vietnamese, english, voxcpm

    def test_a_saved_voxcpm_voice_is_released_when_idle(self) -> None:
        session, vietnamese, english, voxcpm = self._session("voxcpm:thu-ha")
        session._warmed.add(voxcpm)

        released = session._release_idle_models(now=10_000.0)

        self.assertEqual(released, [vietnamese, english, voxcpm])
        self.assertEqual(voxcpm.calls, [server_module.IDLE_RELEASE_SECONDS])
        # It may warm again when a VoxCPM2 voice is chosen.
        self.assertNotIn(voxcpm, session._warmed)

    def test_a_saved_english_voice_is_still_kept_beside_voxcpm(self) -> None:
        session, vietnamese, english, voxcpm = self._session("af_heart")

        self.assertEqual(session._release_idle_models(now=10_000.0), [vietnamese, voxcpm])
        self.assertEqual(english.calls, [])


if __name__ == "__main__":
    unittest.main()
