"""The headless engine server: what a Tauri (or any) shell will talk to.

These tests drive the protocol with a fake engine - no Qt, no model - because
the server's job is faithful plumbing: sentences in, PCM frames and pauses out,
and a stop that actually stops.
"""

from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import threading
import time
import unittest

import numpy as np

from vieneu_reader.domain.models import AudioChunk, Voice, stable_id

# The repository refuses invented identities: the hash must be real hex and
# the id must be derived from it, exactly as the importers derive it.
BOOK_HASH = "a" * 64
BOOK_ID = stable_id(BOOK_HASH, "epub")


def build_book(chapter_specs: list[tuple[str, list[tuple[str, str]]]]):
    """A BookDocument with the derived identities the repository enforces.

    Each spec is (chapter_title, [(text, kind), ...]); ids come from
    stable_id exactly as the importers derive them.
    """
    from vieneu_reader.domain.models import BookDocument, Chapter, Segment

    chapters = []
    for chapter_index, (title, segment_specs) in enumerate(chapter_specs):
        chapter_id = stable_id(BOOK_ID, "chapter", str(chapter_index))
        segments = tuple(
            Segment(
                id=stable_id(chapter_id, "segment", str(segment_index)),
                chapter_id=chapter_id,
                ordinal=segment_index,
                text=text,
                kind=kind,
            )
            for segment_index, (text, kind) in enumerate(segment_specs)
        )
        chapters.append(Chapter(
            id=chapter_id, title=title, ordinal=chapter_index,
            segments=segments,
        ))
    return BookDocument(
        id=BOOK_ID, title="Sách thử", source_format="epub",
        source_hash=BOOK_HASH, chapters=tuple(chapters),
    )
from vieneu_reader.domain.prosody import SENTENCE_PAUSE_MS
from vieneu_reader.headless.server import PROTOCOL_VERSION, serve
from vieneu_reader.playback.time_stretch import SAMPLE_RATE


def _chunk(samples: np.ndarray) -> AudioChunk:
    return AudioChunk(pcm=samples.astype(np.float32).tobytes(), sample_rate=SAMPLE_RATE)


def _first_audio(replies) -> dict:
    """The first CHUNK of a reading, past the position that announces it.

    A plain read used to open with audio. It now says where it is first -
    every utterance is addressable, so that a reading can be resumed in
    another voice - and these tests are about what the audio does, not about
    that announcement.
    """
    while True:
        message = json.loads(replies.readline())
        if message.get("event") != "position":
            return message




def _close_streams(*streams) -> None:
    """The four pipe ends a streaming test opens, closed when it ends."""
    for stream in streams:
        with contextlib.suppress(OSError, ValueError):
            stream.close()

class FakeEngine:
    engine_version = "fake-1"

    def __init__(self, chunks_per_sentence: int = 2, chunk_delay: float = 0.0):
        self.chunks_per_sentence = chunks_per_sentence
        self.chunk_delay = chunk_delay
        self.requests: list[tuple[str, str]] = []

    def voices(self) -> tuple[Voice, ...]:
        return (Voice(id="adam", label="Adam - Nam Bộ"),)

    def stream(self, text: str, voice_id: str, settings):
        self.requests.append((text, voice_id))
        for _ in range(self.chunks_per_sentence):
            if self.chunk_delay:
                time.sleep(self.chunk_delay)
            yield _chunk(np.full(480, 0.25, dtype=np.float32))


def run_server(requests: list[dict], engine, repository=None, service=None,
               settings_path=None, notes_deps=None, audio_cache=None) -> list[dict]:
    reader = io.StringIO("".join(json.dumps(request) + "\n" for request in requests))
    writer = io.StringIO()
    serve(reader, writer, engine, repository=repository, service=service,
          settings_path=settings_path, notes_deps=notes_deps,
          audio_cache=audio_cache)
    return [json.loads(line) for line in writer.getvalue().splitlines()]


class ProtocolTests(unittest.TestCase):
    # RE-PLAY-008
    def test_markdown_bold_is_removed_only_from_speech_and_its_estimate(self):
        raw = "**Câu chuyện.** Vy quay lại."
        engine = FakeEngine(chunks_per_sentence=1)
        replies = run_server([
            {"id": 1, "method": "text.parts", "params": {"text": raw}},
            {"id": 2, "method": "estimate", "params": {"text": raw, "voice_id": "adam"}},
            {"id": 3, "method": "read", "params": {"text": raw, "voice_id": "adam"}},
        ], engine)
        by_id = {reply["id"]: reply for reply in replies if "id" in reply}
        self.assertEqual(by_id[1]["result"]["parts"][0]["text"], raw)
        self.assertEqual([text for text, _ in engine.requests], ["Câu chuyện.", "Vy quay lại."])
        self.assertEqual(by_id[2]["result"]["chars"], len("Câu chuyện. Vy quay lại."))

    def test_bold_spanning_speech_chunks_keeps_source_parts_and_ids(self):
        from vieneu_reader.headless.utterances import _text_utterances
        from vieneu_reader.speech.contracts import SynthesisSettings
        from vieneu_reader.domain.segmenter import split_transient_parts

        raw = "**" + "nhóm làm việc " * 30 + "kết thúc.**"
        settings = SynthesisSettings(max_chars=80)
        utterances = _text_utterances(raw, settings)
        original = split_transient_parts(raw, settings.max_chars)
        self.assertGreater(len(utterances), 1)
        self.assertEqual([u.source for u in utterances], [p.text for p in original])
        self.assertEqual([u.segment_id for u in utterances], [f"part-{i}" for i in range(len(original))])
        self.assertEqual(" ".join(u.text for u in utterances), raw[2:-2])

    def test_code_spanning_chunks_keeps_literal_bold_marks(self):
        from vieneu_reader.headless.utterances import _text_utterances
        from vieneu_reader.speech.contracts import SynthesisSettings

        raw = "`" + "word " * 9 + "**literal** " + "word " * 9 + "`"
        utterances = _text_utterances(raw, SynthesisSettings(max_chars=40))
        # The backticks are the code's frame, not words (06/10); what they
        # frame stays literal, bold marks included.
        self.assertEqual(" ".join(u.text for u in utterances).strip(), raw.strip("` "))

    def test_ping_names_the_contract_a_shell_depends_on(self) -> None:
        replies = run_server([{"id": 1, "method": "ping"}], FakeEngine())

        self.assertEqual(len(replies), 1)
        reply = replies[0]
        self.assertTrue(reply["ok"])
        self.assertEqual(reply["result"]["protocol"], PROTOCOL_VERSION)
        self.assertEqual(reply["result"]["sample_rate"], SAMPLE_RATE)
        self.assertEqual(reply["result"]["engine"], "fake-1")

    def test_voices_come_back_with_ids_and_labels(self) -> None:
        replies = run_server([{"id": 2, "method": "voices"}], FakeEngine())

        self.assertEqual(
            replies[0]["result"]["voices"],
            # `paid` is additive: the shell needs to know which voices cost
            # money BEFORE one is chosen, not after it refuses. `languages`
            # is the same shape of answer for a different question: the local
            # model reads Vietnamese and nothing else, and a reader in
            # English has to be able to see that before pressing read.
            [{
                "id": "adam",
                "label": "Adam - Nam Bộ",
                "paid": False,
                "languages": ["vi"],
                # Which engine speaks it, so the shell can group by engine.
                "engine": "vieneu",
            }],
        )

    def _read_in(self, language: str, text: str) -> list[dict]:
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            return run_server(
                [
                    {"id": 1, "method": "config.set",
                     "params": {"key": "ui_language", "value": language}},
                    {"id": 3, "method": "read",
                     "params": {"text": text, "voice_id": "adam"}},
                ],
                FakeEngine(),
                settings_path=settings,
            )

    def test_the_local_voice_reads_whatever_language_it_is_handed(self) -> None:
        # VieNeu is published as a Vietnamese model, and reading English
        # with it sounds like it. Until 15/09 the engine refused that by
        # name; the owner's decision that day is that no voice is refused
        # for the language in front of it - the shell suggests the language's
        # own voice, and the reader chooses. So an English sentence, on a
        # Vietnamese voice, in either interface language, is READ.
        for setting in ("vi", "en"):
            with self.subTest(setting=setting):
                replies = self._read_in(setting, "This is an English sentence.")
                self.assertTrue(replies[-1]["ok"])
                self.assertTrue(
                    any(reply.get("event") == "chunk" and reply.get("from_voice")
                        for reply in replies),
                )

    def test_the_local_voice_still_reads_vietnamese(self) -> None:
        replies = self._read_in("vi", "Câu tiếng Việt.")

        self.assertTrue(replies[-1]["ok"])

    def test_a_scrap_too_short_to_judge_is_read_either_way(self) -> None:
        # "Ok." is not evidence of a language; it is cut by the setting's
        # language and read all the same.
        self.assertTrue(self._read_in("vi", "Ok.")[-1]["ok"])
        self.assertTrue(self._read_in("en", "Ok.")[-1]["ok"])

    def test_a_local_voice_whose_model_is_not_on_this_mac_is_refused_by_name(self) -> None:
        # Since 15/09 the Vietnamese model is a download the reader chooses,
        # like the English one. A voice remembered from before its model was
        # removed - or never fetched - is refused with the reason the shell
        # has a sentence for, not with a stack trace out of the SDK.
        engine = FakeEngine()
        engine.is_model_ready = False  # type: ignore[attr-defined]
        replies = run_server(
            [{"id": 3, "method": "read",
              "params": {"text": "Câu tiếng Việt.", "voice_id": "adam"}}],
            engine,
        )

        self.assertFalse(replies[-1]["ok"])
        self.assertIn("voice_unavailable: model_missing", replies[-1]["error"])
        self.assertEqual(engine.requests, [])

    def test_an_absent_model_keeps_its_voices_out_of_the_catalogue(self) -> None:
        # With no model on disk and no remembered list, `voices()` loads the
        # SDK - the one call that cannot succeed - so the catalogue does not
        # ask. What it lists is what can speak; the shell offers the download.
        engine = FakeEngine()
        engine.is_model_ready = False  # type: ignore[attr-defined]
        replies = run_server([{"id": 1, "method": "voices"}], engine)

        self.assertTrue(replies[0]["ok"])
        self.assertEqual(replies[0]["result"]["voices"], [])

    def test_an_estimate_names_the_language_the_passage_is_in(self) -> None:
        # The paste screen learns the passage's language from nowhere else,
        # and the shell's hint - "this is English, the voice in use is a
        # Vietnamese one" - stands on this answer.
        replies = run_server(
            [
                {"id": 1, "method": "estimate",
                 "params": {"text": "Reading is the art of listening with your eyes, "
                                    "and this paragraph came out of a browser.",
                            "voice_id": "adam"}},
                {"id": 2, "method": "estimate",
                 "params": {"text": "Đọc là nghe bằng mắt, và đoạn này chép từ trình duyệt.",
                            "voice_id": "adam"}},
            ],
            FakeEngine(),
        )

        self.assertEqual(replies[0]["result"]["language"], "en")
        self.assertEqual(replies[1]["result"]["language"], "vi")

    def test_read_streams_voice_frames_with_a_rest_between_sentences(self) -> None:
        engine = FakeEngine(chunks_per_sentence=2)
        replies = run_server(
            [{
                "id": 3,
                "method": "read",
                "params": {"text": "Câu một. Câu hai.", "voice_id": "adam"},
            }],
            engine,
        )

        events = [reply for reply in replies if reply.get("event") == "chunk"]
        done = replies[-1]
        # Two sentences of two frames each, plus one rest between them.
        self.assertEqual(len(events), 5)
        self.assertEqual([event["from_voice"] for event in events],
                         [True, True, False, True, True])
        self.assertTrue(done["ok"])
        self.assertEqual(done["result"]["voiced_frames"], 4)
        self.assertFalse(done["result"]["stopped"])
        # The engine was asked sentence by sentence, so prosody stays honest.
        self.assertEqual([text for text, _ in engine.requests],
                         ["Câu một.", "Câu hai."])
        # The rest is real silence of the canonical length.
        rest = events[2]
        pcm = np.frombuffer(base64.b64decode(rest["pcm"]), dtype=np.float32)
        self.assertEqual(len(pcm), SAMPLE_RATE * SENTENCE_PAUSE_MS // 1000)
        self.assertEqual(float(np.abs(pcm).max()), 0.0)

    # RE-PLAY-009
    def test_a_faster_rate_shortens_the_rest_exactly(self) -> None:
        replies = run_server(
            [{
                "id": 4,
                "method": "read",
                "params": {"text": "Câu một. Câu hai.", "voice_id": "adam",
                            "rate": 2.0},
            }],
            FakeEngine(chunks_per_sentence=1),
        )

        rests = [reply for reply in replies
                 if reply.get("event") == "chunk" and not reply["from_voice"]]
        pcm = np.frombuffer(base64.b64decode(rests[0]["pcm"]), dtype=np.float32)
        self.assertEqual(len(pcm), SAMPLE_RATE * SENTENCE_PAUSE_MS // 1000 // 2)

    def test_unknown_method_answers_instead_of_dying(self) -> None:
        replies = run_server(
            [{"id": 9, "method": "dance"}, {"id": 10, "method": "ping"}],
            FakeEngine(),
        )

        self.assertFalse(replies[0]["ok"])
        self.assertIn("dance", replies[0]["error"])
        # The server survived to answer the next request.
        self.assertTrue(replies[1]["ok"])

    def test_read_speaks_the_speakable_form_not_the_raw_text(self) -> None:
        """The Qt paste path lowercases shouted runs before synthesis, because
        ALL CAPS runs 13-18% longer and less stably. The pipe must read the
        same book aloud the same way."""
        from vieneu_reader.domain.prosody import speakable_text

        raw = "THÔNG BÁO KHẨN CẤP toàn hệ thống."
        engine = FakeEngine(chunks_per_sentence=1)
        run_server(
            [{"id": 7, "method": "read",
              "params": {"text": raw, "voice_id": "adam"}}],
            engine,
        )

        expected = speakable_text(raw)
        self.assertNotEqual(expected, raw, "fixture no longer exercises unshout")
        self.assertEqual(engine.requests[0][0], expected)

    def _two_chapter_book(self, root):
        from vieneu_reader.storage.repository import LibraryRepository

        repository = LibraryRepository(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        book = build_book([
            ("Một", [("Đoạn một của chương đầu.", "paragraph"),
                      ("Đoạn hai của chương đầu.", "paragraph")]),
            ("Hai", [("Đoạn mở chương sau.", "heading"),
                      ("Đoạn đầu của chương sau.", "paragraph")]),
        ])
        source = root / "book.epub"
        source.write_bytes(b"fixture")
        repository.add_book(book, source)
        return repository, book

    def test_a_heading_is_read_slower_and_a_touch_louder(self) -> None:
        """Owner, 16/09: "đổi giọng điệu hoặc đọc to hơn một xíu các tiêu đề".
        Neither local model takes a tone, so the heading is set apart by
        what the pipe controls: its own slower rate and +2 dB - applied to
        the model's samples after the cache, so the voice's output is the
        same audio either way."""
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.domain.prosody import HEADING_GAIN, HEADING_RATE

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, book = self._two_chapter_book(root)
            settings = root / "settings.json"
            settings.write_text('{"chapter_chime": "off"}', encoding="utf-8")
            # Half a second per sentence: the stretcher works in 2048-sample
            # frames and drops a clip shorter than one, so the fake voice's
            # 480-sample sentence would vanish under any rate but 1.0.
            engine = FakeEngine(chunks_per_sentence=50)
            replies = run_server(
                [{"id": 9, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}}],
                engine, repository=repository, settings_path=settings,
            )
            # Voice frames, grouped by the position that preceded them.
            by_segment: dict[str, list[np.ndarray]] = {}
            current = None
            for reply in replies:
                if reply.get("event") == "position":
                    current = reply["segment_id"]
                elif reply.get("event") == "chunk" and reply["from_voice"] and current:
                    by_segment.setdefault(current, []).append(
                        np.frombuffer(base64.b64decode(reply["pcm"]), dtype=np.float32))
            flat = [segment for chapter in book.chapters for segment in chapter.segments]
            paragraph = np.concatenate(by_segment[flat[0].id])
            heading = np.concatenate(by_segment[flat[2].id])
            # The fake voice gives every sentence the same 24000 samples at
            # 0.25; the heading comes out longer (about 1/0.92, less the
            # stretcher's frame rounding) and 26% taller.
            self.assertEqual(paragraph.size, 24000)
            self.assertGreater(heading.size / 24000, 1.05)
            self.assertLess(heading.size / 24000, 1 / HEADING_RATE + 0.01)
            self.assertAlmostEqual(float(paragraph.max()), 0.25, places=3)
            self.assertAlmostEqual(float(heading.max()), 0.25 * HEADING_GAIN, places=2)

    # RE-PLAY-006
    def test_a_chime_opens_each_later_chapter_unless_turned_off(self) -> None:
        """Owner, 16/09: "nhạc chờ ngắn giữa các chương". The chime the
        reader keeps sounds between chapters, in place of the flat rest, as
        frames that are not the voice's; the first chapter of a reading gets
        none, and "off" brings the 2000 ms rest back. Since 25/09 a chapter
        opens with the family's LONG sound ("Chương dài, mục ngắn")."""
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.speech.chimes import load_part_chime

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, book = self._two_chapter_book(root)
            settings = root / "settings.json"
            settings.write_text('{"chapter_chime": "marimba"}', encoding="utf-8")
            replies = run_server(
                [{"id": 10, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}}],
                FakeEngine(chunks_per_sentence=1), repository=repository, settings_path=settings,
            )
            rests = [np.frombuffer(base64.b64decode(r["pcm"]), dtype=np.float32)
                     for r in replies if r.get("event") == "chunk" and not r["from_voice"]]
            sounding = [r for r in rests if np.abs(r).max() > 0]
            chime = load_part_chime("marimba")
            self.assertEqual(sum(r.size for r in sounding), chime.size)
            self.assertTrue(np.array_equal(np.concatenate(sounding), chime))
            # Exactly one chime: two chapters, one boundary, none at the start
            # - an 800 ms settling before it and a 700 ms breath after, both
            # silent (25/09, tier 2; 300 and 500 before).
            silent = [r.size for r in rests if np.abs(r).max() == 0]
            self.assertEqual(silent.count(SAMPLE_RATE * 800 // 1000), 1)
            self.assertEqual(silent.count(SAMPLE_RATE * 700 // 1000), 1)
            self.assertNotIn(SAMPLE_RATE * 2000 // 1000, silent)

    def test_read_book_walks_positions_pauses_and_progress(self) -> None:
        from vieneu_reader.domain.prosody import pause_after_ms
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [("Đoạn một của chương đầu.", "paragraph"),
                          ("Đoạn hai của chương đầu.", "paragraph")]),
                ("Hai", [("Đoạn mở chương sau.", "heading")]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            flat = [segment for chapter in book.chapters
                    for segment in chapter.segments]

            engine = FakeEngine(chunks_per_sentence=1)
            # This receipt is about the SILENCES; the chime that stands in
            # for the chapter rest by default has its own receipt below.
            settings = root / "settings.json"
            settings.write_text('{"chapter_chime": "off"}', encoding="utf-8")
            replies = run_server(
                [{"id": 8, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam",
                              "rate": 1.0}}],
                engine, repository=repository, settings_path=settings,
            )

            positions = [reply["segment_id"] for reply in replies
                         if reply.get("event") == "position"]
            self.assertEqual(positions, [segment.id for segment in flat])

            done = replies[-1]
            self.assertTrue(done["ok"])
            self.assertFalse(done["result"]["stopped"])

            # The rest before the next chapter's heading must be the prosody
            # table's own answer, not a hardcoded number.
            rests = [reply for reply in replies
                     if reply.get("event") == "chunk"
                     and not reply["from_voice"]]
            expected_ms = pause_after_ms(flat[1], flat[2])
            longest = max(
                len(base64.b64decode(rest["pcm"])) // 4 for rest in rests
            )
            self.assertEqual(longest, SAMPLE_RATE * expected_ms // 1000)

            # Production alone remembers nothing: no shell reported the ear
            # reaching any of these positions, so a restart must not resume
            # past content nobody heard (F2 of the 05/09 audit).
            self.assertIsNone(repository.load_progress(BOOK_ID))

    def test_an_english_book_is_read_by_the_vietnamese_model_and_says_so(self) -> None:
        # The language seam at the level it matters: a reader whose
        # INTERFACE is Vietnamese, opening an English book. The book decides
        # its language - cut as English, and named in the estimate for the
        # shell's hint - and the voice the reader chose reads it (15/09).
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("One", [
                    ("Reading is the art of listening with your eyes.", "paragraph"),
                    ("This chapter explains why the market changed.", "paragraph"),
                ]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            engine = FakeEngine()
            replies = run_server(
                [
                    {"id": 7, "method": "estimate",
                     "params": {"book_id": BOOK_ID, "voice_id": "adam"}},
                    {"id": 8, "method": "read.book",
                     "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
                ],
                engine, repository=repository,
                settings_path=root / "settings.json",
            )

        self.assertEqual(replies[0]["result"]["language"], "en")
        self.assertTrue(replies[-1]["ok"])
        self.assertEqual(
            [text for text, _ in engine.requests],
            ["Reading is the art of listening with your eyes.",
             "This chapter explains why the market changed."],
        )

    def test_a_vietnamese_book_reads_as_it_always_did(self) -> None:
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [
                    ("Đoạn một của chương đầu, viết bằng tiếng Việt.", "paragraph"),
                    ("Đoạn hai của chương đầu, cũng tiếng Việt.", "paragraph"),
                ]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            replies = run_server(
                [{"id": 8, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}}],
                FakeEngine(), repository=repository,
                settings_path=root / "settings.json",
            )

        self.assertTrue(replies[-1]["ok"])

    def _shelf_with(self, chapters):
        """A one-book library on a temp root, plus the pieces to drive it."""
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        repository = LibraryRepository(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        book = build_book(chapters)
        source = root / "book.epub"
        source.write_bytes(b"fixture")
        repository.add_book(book, source)
        return repository, root

    ENGLISH_BOOK = [
        ("One", [
            ("Reading is the art of listening with your eyes.", "paragraph"),
            ("This chapter explains why the market changed.", "paragraph"),
        ]),
    ]

    VIETNAMESE_BOOK = [
        ("Một", [
            ("Họ có thể xuất thân từ kỹ thuật, thiết kế hình ảnh, viết tài "
             "liệu kỹ thuật, quản lý dự án và nhiều lĩnh vực khác.", "paragraph"),
            ("Đây là một cộng đồng đa dạng, và điều đó không ngăn họ bắt "
             "đầu công việc của mình.", "paragraph"),
        ]),
    ]

    def test_a_word_cannot_unprove_what_the_text_proves(self) -> None:
        """The tap that once left a Vietnamese book unreadable by every voice.

        Found on the owner's own shelf (12/09): a book 29.1% Vietnamese by
        orthography, stored as `en` by one tap on the other option, and from
        then on refused by the local voice as English - with no other voice
        on the machine to read it. Until 10/09 the refusal named the wrong
        fix; from 10/09 it named the right one; both left the reader doing by
        hand what the engine already knew. The marks are on the page: a word
        may fill the gap the text leaves, not deny what it proves.
        """

        repository, root = self._shelf_with(self.VIETNAMESE_BOOK)
        replies = run_server(
            [
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "en"}},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertFalse(replies[0]["ok"])
        self.assertIn("language_proven", replies[0]["error"])
        self.assertIsNone(repository.book_language(BOOK_ID))
        self.assertTrue(replies[-1]["ok"])

    def test_a_row_an_older_build_stored_is_inert_not_fatal(self) -> None:
        # The owner's own row: `en` on a Vietnamese book, written by a build
        # that let the word win outright. Nothing deletes it - it is a
        # reader's data - but the shelf and the reading both say what the
        # words say, and the book is read.
        repository, root = self._shelf_with(self.VIETNAMESE_BOOK)
        repository.set_book_language(BOOK_ID, "en")
        replies = run_server(
            [
                {"id": 1, "method": "library.list"},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        shelved = replies[0]["result"]["books"][0]
        self.assertEqual(shelved["language"], "vi")
        self.assertEqual(shelved["language_detected"], "vi")
        self.assertTrue(shelved["language_set"])
        self.assertTrue(replies[-1]["ok"])
        self.assertEqual(repository.book_language(BOOK_ID), "en")

    def test_the_guard_is_only_as_wide_as_the_proof(self) -> None:
        # Where the text proves nothing, every word is still the reader's to
        # give and to take back: English on an English book, and withdrawing
        # it. The word that FILLS the gap - Vietnamese on a book that reads as
        # English - is `test_a_reader_can_say_a_book_is_vietnamese_after_all`.
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "en"}},
                {"id": 6, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": None}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertTrue(replies[0]["ok"])
        self.assertEqual(
            replies[0]["result"],
            {"language": "en", "language_set": True, "language_detected": "en"},
        )
        self.assertTrue(replies[1]["ok"])

    def test_a_book_that_really_is_english_is_still_read_as_english(self) -> None:
        """The control. A book whose own words are English stays English -
        cut as English, listed as English - whatever voice reads it; the
        reader's word can fill a gap the text leaves, never overrule it."""

        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 7, "method": "estimate",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam"}},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertEqual(replies[0]["result"]["language"], "en")
        self.assertTrue(replies[-1]["ok"])

    def test_a_reader_can_say_a_book_is_vietnamese_after_all(self) -> None:
        # The case with no way out before this: a Vietnamese book that lost
        # its diacritics reads as English, is refused by the Vietnamese voice,
        # and cannot be read at all. The reader's word has to outrank the
        # text, or the guard is worse than the problem it prevents.
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "vi"}},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertTrue(replies[0]["ok"])
        self.assertEqual(
            replies[0]["result"],
            # Both, always: what the book is read in, and what its own words
            # say. The shell offers a suggestion off the difference.
            {"language": "vi", "language_set": True, "language_detected": "en"},
        )
        self.assertTrue(replies[-1]["ok"])

    def test_withdrawing_the_word_gives_the_text_its_vote_back(self) -> None:
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "vi"}},
                {"id": 6, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": None}},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertEqual(
            replies[1]["result"],
            {"language": "en", "language_set": False, "language_detected": "en"},
        )
        self.assertTrue(replies[-1]["ok"])

    def test_the_shelf_says_which_language_and_who_decided(self) -> None:
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 1, "method": "library.list"},
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "vi"}},
                {"id": 2, "method": "library.list"},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        before = replies[0]["result"]["books"][0]
        after = replies[2]["result"]["books"][0]
        self.assertEqual((before["language"], before["language_set"]), ("en", False))
        self.assertEqual((after["language"], after["language_set"]), ("vi", True))
        # The text says the same thing throughout; only the decision moved.
        self.assertEqual(before["language_detected"], "en")
        self.assertEqual(after["language_detected"], "en")

    def test_the_shelf_asks_each_book_its_language_once(self) -> None:
        # It used to ask for the language and then ask AGAIN whether that had
        # been set, reading the same row twice for every book on every shelf
        # open. Counted rather than asserted by eye: an extra query is
        # invisible on a shelf of nine and is not on a shelf of two hundred.
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        repository.set_book_language(BOOK_ID, "vi")
        asked: list[str] = []
        honest = repository.book_language

        def counted(book_id: str):
            asked.append(book_id)
            return honest(book_id)

        repository.book_language = counted  # type: ignore[method-assign]
        replies = run_server(
            [{"id": 1, "method": "library.list"}],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertEqual(asked, [BOOK_ID])
        shelved = replies[0]["result"]["books"][0]
        self.assertEqual((shelved["language"], shelved["language_set"]), ("vi", True))

    def test_a_decision_survives_the_next_launch(self) -> None:
        # "khi user chỉnh thì lưu lại, không cần tự động detect lại vào lần
        # sau" (owner, 07/09). Two SEPARATE servers over the same library,
        # which is what closing and reopening the app is: the second one has
        # an empty memo cache and no idea what the first was told.
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        run_server(
            [{"id": 5, "method": "book.set_language",
              "params": {"book_id": BOOK_ID, "language": "vi"}}],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        later = run_server(
            [
                {"id": 1, "method": "library.list"},
                {"id": 8, "method": "read.book",
                 "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        shelved = later[0]["result"]["books"][0]
        self.assertEqual(shelved["language"], "vi")
        self.assertTrue(shelved["language_set"])
        # And the text still reads as what it is, so the shell can still
        # offer to change its mind.
        self.assertEqual(shelved["language_detected"], "en")
        self.assertTrue(later[-1]["ok"])

    def test_a_book_is_read_once_however_often_it_is_listed(self) -> None:
        # 2.34 ms a book on the owner's shelf: nothing once, half a second
        # every time a two-hundred-book shelf is opened. A book's words do
        # not change while it sits there.
        from unittest.mock import patch

        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        with patch(
            "vieneu_reader.headless.server.language_of_texts",
            side_effect=lambda *a, **k: "en",
        ) as reader:
            replies = run_server(
                [
                    {"id": 1, "method": "library.list"},
                    {"id": 2, "method": "library.list"},
                    {"id": 3, "method": "library.list"},
                ],
                FakeEngine(), repository=repository,
                settings_path=root / "settings.json",
            )

        self.assertEqual(reader.call_count, 1)
        for reply in replies:
            self.assertEqual(reply["result"]["books"][0]["language_detected"], "en")

    def test_a_language_nobody_can_read_is_refused_at_the_pipe(self) -> None:
        # An open string column reached over a pipe would put whatever
        # arrived in front of the transforms that turn writing into words.
        repository, root = self._shelf_with(self.ENGLISH_BOOK)
        replies = run_server(
            [
                {"id": 5, "method": "book.set_language",
                 "params": {"book_id": BOOK_ID, "language": "klingon"}},
                {"id": 6, "method": "book.set_language",
                 "params": {"book_id": "no-such-book", "language": "vi"}},
            ],
            FakeEngine(), repository=repository,
            settings_path=root / "settings.json",
        )

        self.assertFalse(replies[0]["ok"])
        self.assertIn("klingon", replies[0]["error"])
        self.assertFalse(replies[1]["ok"])
        self.assertIn("unknown book", replies[1]["error"])

    def test_read_book_without_a_voice_writes_no_progress(self) -> None:
        """Progress is saved with the reading's voice when the shell reports
        the ear reaching a position, so a request the voice would reject must
        be refused up front. On 02/09 a probe with no voice_id left a row with
        an empty voice - and the library loader, which requires one, then
        failed library.list for every book."""
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Đoạn một.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            engine = FakeEngine(chunks_per_sentence=1)
            replies = run_server(
                [{"id": 12, "method": "read.book", "params": {"book_id": book.id}},
                 {"id": 13, "method": "library.list"}],
                engine, repository=repository,
            )

            self.assertFalse(replies[0]["ok"])
            self.assertIn("voice", replies[0]["error"])
            self.assertEqual(engine.requests, [])
            self.assertIsNone(repository.load_progress(book.id))
            # The library is still usable afterwards.
            self.assertTrue(replies[1]["ok"])

    def test_read_book_with_an_impossible_rate_writes_no_progress(self) -> None:
        """The loader's other refusal: a stored rate outside 0.5-2.0."""
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Đoạn một.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            engine = FakeEngine(chunks_per_sentence=1)
            replies = run_server(
                [{"id": 14, "method": "read.book",
                  "params": {"book_id": book.id, "voice_id": "adam", "rate": 5}},
                 {"id": 15, "method": "library.list"}],
                engine, repository=repository,
            )

            self.assertFalse(replies[0]["ok"])
            self.assertIn("rate", replies[0]["error"])
            self.assertEqual(engine.requests, [])
            self.assertIsNone(repository.load_progress(book.id))
            self.assertTrue(replies[1]["ok"])

    # RE-PLAY-001
    def test_read_book_resumes_from_saved_progress(self) -> None:
        from vieneu_reader.storage.repository import LibraryRepository, Progress
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [(f"Đoạn số {index}.", "paragraph")
                          for index in range(3)]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            flat = list(book.chapters[0].segments)
            repository.save_progress(Progress(
                book_id=BOOK_ID, segment_id=flat[1].id,
                playback_rate=1.0, voice_id="adam",
            ))

            replies = run_server(
                [{"id": 9, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam"}}],
                FakeEngine(chunks_per_sentence=1), repository=repository,
            )

            positions = [reply["segment_id"] for reply in replies
                         if reply.get("event") == "position"]
            self.assertEqual(positions, [flat[1].id, flat[2].id])

    def test_library_list_names_books_and_the_saved_position(self) -> None:
        from vieneu_reader.storage.repository import LibraryRepository, Progress
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Một.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            first = book.chapters[0].segments[0]
            repository.save_progress(Progress(
                book_id=BOOK_ID, segment_id=first.id,
                playback_rate=1.25, voice_id="adam",
            ))

            replies = run_server(
                [{"id": 10, "method": "library.list"},
                 {"id": 11, "method": "book.open",
                  "params": {"book_id": BOOK_ID}}],
                FakeEngine(), repository=repository,
            )

            listing = replies[0]["result"]["books"]
            self.assertEqual(len(listing), 1)
            row = listing[0]
            self.assertEqual(row["id"], BOOK_ID)
            self.assertEqual(row["title"], "Sách thử")
            self.assertEqual(row["source_format"], "epub")
            self.assertEqual(row["segment_id"], first.id)
            # Two books can share a title; what tells them apart is when they
            # arrived, how big the copy is, and their shape.
            self.assertEqual(row["chapters"], 1)
            self.assertEqual(row["size_bytes"], len(b"fixture"))
            self.assertRegex(row["imported_at"], r"^\d{4}-\d{2}-\d{2}")
            # When a passage of it was last heard: the shelf's order among
            # the books being read (owner, 23/09).
            self.assertRegex(row["listened_at"], r"^\d{4}-\d{2}-\d{2}")
            opened = replies[1]["result"]
            self.assertEqual(opened["book"]["title"], "Sách thử")
            self.assertEqual(
                opened["book"]["chapters"][0]["segments"][0]["text"], "Một.")
            # The page needs to know a cut paragraph from a new one.
            self.assertEqual(
                opened["book"]["chapters"][0]["segments"][0]["joint"], "block")
            self.assertEqual(opened["progress"]["segment_id"], first.id)
            self.assertEqual(opened["progress"]["rate"], 1.25)

    # RE-LIB-007
    def test_import_and_remove_walk_through_the_real_service(self) -> None:
        """The pipe must import with the same locks, dedupe and managed copy
        the Qt app uses, and removal must not touch the source file."""
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tests.importers.epub_fixture import make_epub
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            sources = root / "sources"
            sources.mkdir()
            source = make_epub(sources)

            replies = run_server(
                [{"id": 20, "method": "library.import",
                  "params": {"path": str(source)}},
                 {"id": 21, "method": "library.list"}],
                FakeEngine(), repository=repository, service=service,
            )

            imported = replies[0]["result"]
            self.assertTrue(replies[0]["ok"])
            self.assertFalse(imported["was_existing"])
            self.assertEqual(len(replies[1]["result"]["books"]), 1)
            book_id = imported["book_id"]

            # Importing the same file again is a no-op with a truthful flag.
            again = run_server(
                [{"id": 22, "method": "library.import",
                  "params": {"path": str(source)}}],
                FakeEngine(), repository=repository, service=service,
            )
            self.assertTrue(again[0]["result"]["was_existing"])

            removed = run_server(
                [{"id": 23, "method": "library.remove",
                  "params": {"book_id": book_id}},
                 {"id": 24, "method": "library.list"}],
                FakeEngine(), repository=repository, service=service,
            )
            self.assertTrue(removed[0]["ok"])
            self.assertEqual(removed[1]["result"]["books"], [])
            # The user's own file is never the app's to delete.
            self.assertTrue(source.exists())
            # And the managed copy is gone with the record.
            self.assertEqual(list(paths.books.glob("*")), [])

    def test_book_open_carries_the_publishers_contents(self) -> None:
        """HIG 3.25: the tree rides with the book, each line placed on a
        stored segment. A book without one answers an empty list, and the
        shell lists the chapters as it always did."""
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tests.importers.epub_fixture import make_epub, make_epub_with_contents
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            sources = root / "sources"
            sources.mkdir()
            imported = run_server(
                [{"id": 1, "method": "library.import",
                  "params": {"path": str(make_epub_with_contents(sources))}},
                 {"id": 2, "method": "library.import",
                  "params": {"path": str(make_epub(sources, name="plain.epub"))}}],
                FakeEngine(), repository=repository, service=service,
            )
            tree_id = imported[0]["result"]["book_id"]
            plain_id = imported[1]["result"]["book_id"]

            opened = run_server(
                [{"id": 3, "method": "book.open", "params": {"book_id": tree_id}},
                 {"id": 4, "method": "book.open", "params": {"book_id": plain_id}}],
                FakeEngine(), repository=repository, service=service,
            )

            book = opened[0]["result"]["book"]
            text = {s["id"]: s["text"] for c in book["chapters"] for s in c["segments"]}
            self.assertEqual(
                [(line["title"], line["level"], text[line["segment_id"]]) for line in book["toc"]],
                [
                    ("Lời tựa lạc chỗ", 1, "Bờ bên kia"),
                    ("Phần Một: Những con đường", 1, "Phần sách"),
                    ("Chương 1 Bến sông", 2, "Chương 1"),
                    ("Con thuyền", 3, "Con thuyền"),
                    ("Mái chèo", 4, "Mái chèo"),
                    ("Mốc giữa đoạn", 3, "Câu có một mốc đứng trước chữ đầu."),
                    ("Mốc không có trên trang", 3, "Chương 1"),
                    ("Chương 2 Bờ bên kia", 2, "Bờ bên kia"),
                ],
            )
            self.assertEqual(opened[1]["result"]["book"]["toc"], [])

    def test_an_epub_and_a_pdf_land_in_the_same_library(self) -> None:
        """Two formats, one shelf. The Qt shell's own smoke asserted this and
        the pipe never did, so the assurance was about to leave with a shell
        nobody ships (07/09). PDF is the one that carries its own extractor,
        so "it imports at all" is not a given."""
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tests.importers.epub_fixture import make_epub
        from tests.importers.pdf_fixture import make_text_pdf
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            sources = root / "sources"
            sources.mkdir()

            replies = run_server(
                [{"id": 20, "method": "library.import",
                  "params": {"path": str(make_epub(sources))}},
                 {"id": 21, "method": "library.import",
                  "params": {"path": str(make_text_pdf(sources))}},
                 {"id": 22, "method": "library.list"}],
                FakeEngine(), repository=repository, service=service,
            )

        self.assertTrue(replies[0]["ok"], replies[0])
        self.assertTrue(replies[1]["ok"], replies[1])
        shelved = replies[2]["result"]["books"]
        self.assertEqual(len(shelved), 2)
        self.assertEqual(
            sorted(book["source_format"] for book in shelved), ["epub", "pdf"]
        )
        # Every book on the shelf is readable: a format that imports but
        # produces no segments would list fine and speak nothing.
        for book in shelved:
            self.assertGreater(book["chapters"], 0, book["source_format"])

    def test_reading_pasted_text_never_moves_a_book_the_reader_was_in(self) -> None:
        """A pasted passage is transient. It must not move where the reader
        had got to in a book - and the shell reports the ear for whatever it
        is playing, so the engine is what has to refuse.

        Also from the Qt shell's smoke (`paste_progress_immutable`), where it
        would have died with that shell."""
        from vieneu_reader.storage.repository import LibraryRepository, Progress
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [("Đoạn một của chương đầu.", "paragraph"),
                          ("Đoạn hai của chương đầu.", "paragraph")]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            where = book.chapters[0].segments[-1].id
            repository.save_progress(Progress(
                book_id=BOOK_ID, segment_id=where,
                playback_rate=1.25, voice_id="adam",
            ))
            before = repository.load_progress(BOOK_ID)

            replies = run_server(
                [
                    {"id": 30, "method": "read",
                     "params": {"text": "Một đoạn dán tạm thời, không thuộc cuốn nào.",
                                "voice_id": "adam"}},
                    # The shell says the ear arrived, exactly as it does for a
                    # book. Nothing is listening for a pasted reading, so this
                    # must fall on the floor rather than on the book.
                    {"method": "progress.reached",
                     "params": {"id": 30, "segment_id": "part-0"}},
                ],
                FakeEngine(), repository=repository,
                settings_path=root / "settings.json",
            )

            self.assertTrue(replies[-1]["ok"])
            self.assertEqual(repository.load_progress(BOOK_ID), before)

    def test_import_reports_a_broken_book_as_an_error_reply(self) -> None:
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            broken = root / "hong.epub"
            broken.write_bytes(b"not an epub at all")

            replies = run_server(
                [{"id": 25, "method": "library.import",
                  "params": {"path": str(broken)}}],
                FakeEngine(), repository=repository, service=service,
            )

            self.assertFalse(replies[0]["ok"])
            self.assertTrue(replies[0]["error"])

    def test_a_pdf_with_no_text_layer_is_refused_and_leaves_the_shelf_empty(self) -> None:
        """A rejected import must not leave half a book behind.

        The Qt smoke used to be the only place this was checked, through a
        window. The reply is the importer's own sentence about OCR; what
        matters as much is that the shelf afterwards is the shelf before.
        """
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        from tests.importers.pdf_fixture import make_blank_pdf

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            scan = make_blank_pdf(root / "scan.pdf")

            replies = run_server(
                [
                    {"id": 30, "method": "library.import",
                     "params": {"path": str(scan)}},
                    {"id": 31, "method": "library.list"},
                ],
                FakeEngine(), repository=repository, service=service,
            )

            self.assertFalse(replies[0]["ok"])
            self.assertIn("OCR", replies[0]["error"])
            self.assertTrue(replies[1]["ok"])
            self.assertEqual(replies[1]["result"]["books"], [])
            self.assertEqual(repository.count_books(), 0)

    def test_one_unreadable_reading_position_does_not_hide_the_shelf(self) -> None:
        """A corrupt progress row costs that book its place, not the library.

        The Qt shell kept the book on the shelf and simply did not restore
        where the voice was; this path called `load_progress` once per book
        with nothing catching it, so a single bad row answered "thư viện
        hỏng" for EVERY book. The owner reads real books daily and the only
        way back would have been editing SQLite by hand.
        """

        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        from tests.importers.epub_fixture import make_epub

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            sources = root / "sources"
            sources.mkdir()
            stored = service.import_book(make_epub(sources))
            segment_id = stored.book.chapters[0].segments[0].id
            # A rate no build can have written on purpose - the shape of a
            # row left behind by a crash mid-write, or by a build whose rate
            # range was wider than this one's.
            with repository._connection:
                repository._connection.execute(
                    "INSERT INTO progress(book_id, segment_id, playback_rate, "
                    "voice_id) VALUES (?, ?, ?, ?)",
                    (stored.book.id, segment_id, "oops", "Adam"),
                )

            replies = run_server(
                [{"id": 26, "method": "library.list"},
                 {"id": 27, "method": "book.open",
                  "params": {"book_id": stored.book.id}}],
                FakeEngine(), repository=repository, service=service,
                settings_path=root / "settings.json",
            )

            self.assertTrue(replies[0]["ok"], replies[0].get("error"))
            books = replies[0]["result"]["books"]
            self.assertEqual([book["id"] for book in books], [stored.book.id])
            # Listed as a book nobody has started, which the shelf already
            # knows how to draw.
            self.assertIsNone(books[0]["segment_id"])
            self.assertIsNone(books[0]["progress_ratio"])
            self.assertIsNone(books[0]["progress_chapter"])
            # And it OPENS. Listing a book the reader cannot open would be
            # half a fix: the torn bookmark is not the book, and the text
            # itself was never in question.
            self.assertTrue(replies[1]["ok"], replies[1].get("error"))
            repository.close()

    def test_model_status_reports_the_build_in_use(self) -> None:
        engine = FakeEngine()
        engine.precision = "fp32"
        engine.is_model_ready = lambda: True
        engine.installed_builds = lambda: {"fp32": 625_000_000}

        replies = run_server([{"id": 30, "method": "model.status"}], engine)

        result = replies[0]["result"]
        self.assertTrue(result["ready"])
        self.assertEqual(result["precision"], "fp32")
        self.assertEqual(result["installed"], {"fp32": 625_000_000})
        # This Mac's RAM, so the shell can suggest the lighter build on 8 GB.
        self.assertIsInstance(result["memory_bytes"], int)
        self.assertGreater(result["memory_bytes"], 1024 ** 3)

    def test_model_status_leaves_out_whole_when_the_engine_cannot_say(self) -> None:
        engine = FakeEngine()
        engine.installed_builds = lambda: {"fp32": 625_000_000}
        self.assertFalse(hasattr(engine, "builds_ready"))

        result = run_server([{"id": 32, "method": "model.status"}], engine)[0]["result"]

        self.assertNotIn("whole", result)
        self.assertEqual(result["installed"], {"fp32": 625_000_000})

    def test_model_status_reports_which_builds_are_whole(self) -> None:
        engine = FakeEngine()
        engine.precision = "int8"
        engine.is_model_ready = lambda: False
        engine.installed_builds = lambda: {"int8": 166_000_000, "fp32": 625_000_000}
        engine.builds_ready = lambda: {"int8": False, "fp32": True}

        result = run_server([{"id": 31, "method": "model.status"}], engine)[0]["result"]

        self.assertEqual(result["whole"], {"int8": False, "fp32": True})
        # Additive: what was there stays.
        self.assertEqual(result["installed"], {"int8": 166_000_000, "fp32": 625_000_000})
        self.assertFalse(result["ready"])

    def test_a_crashing_handler_answers_and_the_server_survives(self) -> None:
        """model.status once killed the whole server on a fresh data root:
        one handler exception must become one error reply, never a dead pipe."""
        engine = FakeEngine()

        def explode() -> bool:
            raise RuntimeError("marker files unreadable")

        engine.is_model_ready = explode
        replies = run_server(
            [{"id": 40, "method": "model.status"},
             {"id": 41, "method": "ping"}],
            engine,
        )

        self.assertFalse(replies[0]["ok"])
        self.assertIn("marker", replies[0]["error"])
        self.assertTrue(replies[1]["ok"], "the server died with the handler")

    def test_config_round_trips_only_known_keys(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            replies = run_server(
                [{"id": 50, "method": "config.set",
                  "params": {"key": "tauri_selection_shortcut",
                              "value": "alt+super+k"}},
                 {"id": 51, "method": "config.get",
                  "params": {"key": "tauri_selection_shortcut"}},
                 {"id": 52, "method": "config.get",
                  "params": {"key": "password"}},
                 # The shell writes this one on every voice toggle and reads
                 # it back on every launch; it round-trips like the rest.
                 {"id": 53, "method": "config.set",
                  "params": {"key": "voice_shortlist",
                              "value": '["Adam","Trúc Ly"]'}},
                 {"id": 54, "method": "config.get",
                  "params": {"key": "voice_shortlist"}}],
                FakeEngine(), settings_path=settings,
            )

        self.assertTrue(replies[0]["ok"])
        self.assertEqual(replies[1]["result"]["value"], "alt+super+k")
        # An open key-value store over a pipe is an attack surface; only the
        # keys the shell actually owns exist.
        self.assertFalse(replies[2]["ok"])
        self.assertTrue(replies[3]["ok"])
        self.assertEqual(replies[4]["result"]["value"], '["Adam","Trúc Ly"]')

    def test_translation_preferences_round_trip_without_passage_data(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path
        value = {"enabled": True, "provider": "apple", "source": "auto", "target": "en", "model": "", "voice": "af_heart"}
        with TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            replies = run_server([
                {"id": 1, "method": "config.set", "params": {"key": "selection_translation", "value": value}},
                {"id": 2, "method": "config.get", "params": {"key": "selection_translation"}},
            ], FakeEngine(), settings_path=settings)
            self.assertTrue(replies[0]["ok"])
            self.assertEqual(replies[1]["result"]["value"], value)

    def test_every_config_key_the_shell_asks_for_is_a_known_key(self) -> None:
        """The allow-list has to cover what the shell actually sends.

        `voice_shortlist` was sent on every launch and was not in the set, so
        the engine answered "unknown config key" - and the shell, which reads
        a refusal as a result, threw inside its voice-loading chain and put
        "could not fetch the voice list" on screen under a voice list it had
        already fetched (owner, 05/09). Two symptoms, one missing string.

        Nothing else could catch it: MOCK_AUDIT counts methods, not keys, and
        the harness answers config.get for any key at all - so the shell was
        tested against a store more permissive than the engine.
        """
        import re
        from pathlib import Path

        from vieneu_reader.headless.server import _Session

        source_root = Path(__file__).resolve().parents[2] / "app" / "src"
        asked: dict[str, str] = {}
        for path in source_root.rglob("*.ts*"):
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r'key: "([a-z_]+)"', text):
                asked.setdefault(match.group(1), str(path))
            # `remember("voice_shortlist", …)` is the same request wearing a
            # helper, and was the shape that got away.
            for match in re.finditer(r'remember\(\s*"([a-z_]+)"', text):
                asked.setdefault(match.group(1), str(path))

        self.assertIn("voice_shortlist", asked, "the shell stopped asking for it")
        unknown = {key: where for key, where in asked.items()
                   if key not in _Session._CONFIG_KEYS}
        self.assertEqual(
            unknown, {},
            "the shell sends config keys the engine refuses: "
            + ", ".join(f"{key} ({where})" for key, where in sorted(unknown.items())),
        )

    def test_model_prepare_streams_progress_then_finishes(self) -> None:
        engine = FakeEngine()

        def prepare(report):
            report(0.5, "Đang tải…")
            report(1.0, "Xong.")

        engine.prepare_model = prepare
        replies = run_server([{"id": 60, "method": "model.prepare"}], engine)

        events = [r for r in replies if r.get("event") == "model_progress"]
        self.assertEqual([e["progress"] for e in events], [0.5, 1.0])
        reply = next(r for r in replies if r.get("id") == 60 and "ok" in r)
        self.assertTrue(reply["ok"])
        # The model's voices just became listable: the shell re-lists on
        # this event, so a Mac that fetched the Vietnamese model second
        # sees its twenty voices without a relaunch.
        self.assertEqual(replies[-1], {"event": "voices", "providers": ["local"]})

    # RE-VOICE-004
    def test_a_download_can_be_abandoned_from_the_shell(self) -> None:
        """453MB with no way out is not a download, it is a hostage.

        The Qt setup screen could cancel; the rewrite lost that until
        2026-09-02. The progress callback is the cancel point, because it is
        the only moment a long download hands control back. The word is the
        download's own since 16/09: `stop` is for the voice (below).
        """
        engine = FakeEngine()
        reported: list[float] = []

        def prepare(report):
            for step in range(1, 40):
                report(step / 40, "Đang tải…")
                reported.append(step / 40)

        engine.prepare_model = prepare
        replies = run_server([
            {"id": 70, "method": "model.prepare"},
            {"id": 71, "method": "model.cancel"},
        ], engine)

        cancel = next(r for r in replies if r.get("id") == 71)
        self.assertEqual(cancel["result"], {"cancelled": True})
        done = [r for r in replies if r.get("id") == 70 and "ok" in r]
        self.assertEqual(len(done), 1)
        self.assertTrue(done[0]["result"]["cancelled"])
        self.assertFalse(done[0]["result"]["ready"])
        # It really stopped early rather than finishing and claiming a cancel.
        self.assertLess(len(reported), 40)

    def test_a_cancel_with_nothing_downloading_says_so(self) -> None:
        replies = run_server([{"id": 72, "method": "model.cancel"}], FakeEngine())

        self.assertEqual(replies[0]["result"], {"cancelled": False})

    def test_a_stop_during_a_download_stops_the_reading_queued_behind_it(self) -> None:
        """Đọc pressed while a model downloads, then Dừng (16/09).

        The read waits behind the download by design. The stop used to be
        spent on the download instead - cancelling what nobody meant to
        cancel - and the read then ran AFTER it, for a shell that had
        already dropped its id: no credits came, and past the window the
        engine waited for room forever, every later reading queued behind
        it. The person saw the voice never come back until a relaunch.
        Now the stop answers the queued reading and the download goes on.
        """
        engine = FakeEngine()
        reported: list[float] = []

        def prepare(report):
            for step in range(1, 40):
                report(step / 40, "Đang tải…")
                reported.append(step / 40)

        engine.prepare_model = prepare
        replies = run_server([
            {"id": 70, "method": "model.prepare"},
            {"id": 73, "method": "read",
             "params": {"text": "Câu này không bao giờ được đọc.", "voice_id": "adam"}},
            {"id": 71, "method": "stop"},
        ], engine)

        stop = next(r for r in replies if r.get("id") == 71)
        self.assertEqual(stop["result"], {"stopped": True})
        read = next(r for r in replies if r.get("id") == 73 and "ok" in r)
        self.assertEqual(read["result"], {"frames": 0, "voiced_frames": 0, "stopped": True})
        # Not a frame of it, and the model never asked to speak it.
        self.assertEqual([r for r in replies if r.get("id") == 73 and r.get("event") == "chunk"], [])
        self.assertEqual(engine.requests, [])
        # The download the person did not cancel finished.
        done = next(r for r in replies if r.get("id") == 70 and "ok" in r)
        self.assertEqual(done["result"], {"ready": True})
        self.assertEqual(len(reported), 39)

    def test_a_cancel_reaches_a_download_still_queued_behind_a_reading(self) -> None:
        """Huỷ tải pressed before the download even began - the reading it
        waits behind is still streaming. The cancel is not lost on the
        reading: the queued download is answered as cancelled and never
        starts."""
        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.005)
        started: list[float] = []

        def prepare(report):
            started.append(0.0)
            report(1.0, "Xong.")

        engine.prepare_model = prepare
        replies = run_server([
            {"id": 74, "method": "read",
             "params": {"text": "Một câu dài đang đọc.", "voice_id": "adam"}},
            {"id": 75, "method": "model.prepare"},
            {"id": 76, "method": "model.cancel"},
        ], engine)

        cancelled = next(r for r in replies if r.get("id") == 75 and "ok" in r)
        self.assertEqual(cancelled["result"], {"ready": False, "cancelled": True})
        self.assertEqual(started, [])
        # The reading it was queued behind was not what the cancel was for.
        reading = next(r for r in replies if r.get("id") == 74 and "ok" in r)
        self.assertFalse(reading["result"]["stopped"])

    def test_set_precision_persists_and_demands_a_restart(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.speech.preferences import VoiceQualityPreferenceStore

        with TemporaryDirectory() as directory:
            settings = Path(directory) / "settings.json"
            replies = run_server(
                [{"id": 61, "method": "model.set_precision",
                  "params": {"precision": "fp32"}}],
                FakeEngine(), settings_path=settings,
            )
            self.assertTrue(replies[0]["result"]["restart_required"])
            self.assertEqual(VoiceQualityPreferenceStore(settings).load(), "fp32")

    def _notes_fixture(self, *, copyable: int, already: int = 0,
                        books_running=False, backup_fails=False,
                        copy_raises=None):
        """Injectable notes machinery mirroring the real shapes."""
        from types import SimpleNamespace
        from vieneu_reader.integrations import apple_books as reading
        from vieneu_reader.integrations import apple_books_writer as writing

        annotations = []
        for index in range(copyable):
            annotations.append(SimpleNamespace(
                kind=2, has_note=False, note=None,
                selected_text=f"đoạn {index}", location=f"loc-{index}",
            ))
        items = [SimpleNamespace(annotation=a, verdict="same-edition")
                 for a in annotations]
        for index in range(already):
            a = SimpleNamespace(kind=2, has_note=False, note=None,
                                 selected_text="cũ", location=f"old-{index}")
            items.append(SimpleNamespace(annotation=a, verdict="already-there"))
        plan = SimpleNamespace(
            source=SimpleNamespace(title="Bản A"),
            target=SimpleNamespace(title="Bản B"),
            same_edition=True,
            items=tuple(items),
            copyable=tuple(i for i in items if i.verdict == "same-edition"),
        )
        written = {"count": 0}

        def copy(database, source, target, *, backup, only_locations,
                 books_is_running):
            if copy_raises is not None:
                raise copy_raises
            written["count"] = len(only_locations)
            return len(only_locations)

        def back_up(database, destination):
            if backup_fails:
                raise OSError("disk full")
            return destination / "backup.sqlite"

        deps = {
            "library": SimpleNamespace(
                books=lambda: (),
                annotation_database=__import__("pathlib").Path("/tmp/fake.sqlite"),
            ),
            "plan": lambda source, target: plan,
            "copy": copy,
            "back_up": back_up,
            "prune": lambda root: 0,
            "books_running": lambda: books_running,
            "errors": reading,
            "writer_errors": writing,
        }
        return deps, written

    # RE-NOTE-003
    def test_notes_transfer_backs_up_then_copies_only_the_copyable(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        deps, written = self._notes_fixture(copyable=3, already=2)
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 70, "method": "notes.transfer",
                  "params": {"source": "a", "target": "b"}}],
                FakeEngine(), settings_path=Path(directory) / "settings.json",
                notes_deps=deps,
            )
        result = replies[0]["result"]
        self.assertEqual(result["outcome"], "copied")
        self.assertEqual(result["written"], 3)
        self.assertEqual(written["count"], 3)

    # RE-NOTE-004
    def test_notes_transfer_refuses_while_books_is_open(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        deps, written = self._notes_fixture(copyable=3, books_running=True)
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 71, "method": "notes.transfer",
                  "params": {"source": "a", "target": "b"}}],
                FakeEngine(), settings_path=Path(directory) / "settings.json",
                notes_deps=deps,
            )
        self.assertEqual(replies[0]["result"]["outcome"], "books_open")
        self.assertEqual(written["count"], 0)

    # RE-NOTE-004
    def test_notes_transfer_writes_nothing_when_backup_fails(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        deps, written = self._notes_fixture(copyable=3, backup_fails=True)
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 72, "method": "notes.transfer",
                  "params": {"source": "a", "target": "b"}}],
                FakeEngine(), settings_path=Path(directory) / "settings.json",
                notes_deps=deps,
            )
        self.assertEqual(replies[0]["result"]["outcome"], "backup_failed")
        self.assertEqual(written["count"], 0, "wrote despite no backup")

    # RE-NOTE-003
    def test_notes_transfer_reports_all_already_there(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        deps, _ = self._notes_fixture(copyable=0, already=4)
        with TemporaryDirectory() as directory:
            replies = run_server(
                [{"id": 73, "method": "notes.transfer",
                  "params": {"source": "a", "target": "b"}}],
                FakeEngine(), settings_path=Path(directory) / "settings.json",
                notes_deps=deps,
            )
        result = replies[0]["result"]
        self.assertEqual(result["outcome"], "all_already_there")
        self.assertEqual(result["count"], 4)

    def test_the_server_imports_without_qt_installed(self) -> None:
        """The packaged sidecar ships without PySide6. The venv hides this
        class of break - PySide6 is always importable here - so the test
        poisons the import instead."""
        import subprocess
        import sys as _sys

        probe = (
            "import sys; sys.modules['PySide6'] = None; "
            "import vieneu_reader.headless.server; print('QT_FREE_OK')"
        )
        result = subprocess.run(
            [_sys.executable, "-c", probe],
            capture_output=True, text=True, timeout=60,
            env={"PYTHONPATH": "src", "HOME": "/tmp", "PATH": "/usr/bin:/bin"},
            cwd=str(__import__("pathlib").Path(__file__).resolve().parents[2]),
        )
        self.assertIn("QT_FREE_OK", result.stdout, result.stderr[-500:])

    def test_reading_a_book_announces_each_picture_where_it_sits(self) -> None:
        """A listener cannot see the page. When the reading reaches a picture
        the voice says "Xem hình N." - numbered per chapter, placed before or
        after its anchor as the book laid it out - and the position event for
        that cue carries the figure id so the shell can show the picture at
        the moment the ear hears the cue (owner's call, 2026-09-02).
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([(
                "Một",
                [("Đoạn đầu.", "paragraph"), ("Đoạn hai.", "paragraph")],
            )])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            first, second = book.chapters[0].segments
            figures = (
                SimpleNamespace(
                    id="fig-a", number=41, chapter_id=book.chapters[0].id,
                    anchor_segment_id=first.id, placement="after",
                    media_type="image/png", alt_text="Image",
                    alt_is_generic=True, asset_path="a.png", width=None, height=None,
                    label=None, caption_segment_id=None, duplicate_of=None,
                ),
                SimpleNamespace(
                    id="fig-b", number=42, chapter_id=book.chapters[0].id,
                    anchor_segment_id=second.id, placement="before",
                    media_type="image/png", alt_text="Sơ đồ thật",
                    alt_is_generic=False, asset_path="b.png", width=None, height=None,
                    label=None, caption_segment_id=None, duplicate_of=None,
                ),
            )
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id, figures=figures,
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            replies = run_server([
                {"id": 90, "method": "book.open", "params": {"book_id": book.id}},
                {"id": 91, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            # book.open: numbered per chapter (not the domain's 41/42), and the
            # generic alt is flagged so the shell can hide the word "Image".
            opened = replies[0]["result"]["book"]["chapters"][0]["figures"]
            self.assertEqual([f["number"] for f in opened], [1, 2])
            self.assertEqual([f["alt_is_generic"] for f in opened], [True, False])

            # What the voice was asked to say, in order.
            spoken = [text for text, _voice in engine.requests]
            self.assertEqual(spoken, [
                "Đoạn đầu.", "Xem hình 1.", "Xem hình 2.", "Đoạn hai.",
            ])

            # And the cue's position carries the figure, the prose's does not.
            positions = [r for r in replies if r.get("event") == "position"]
            self.assertEqual(
                [p.get("figure_id") for p in positions],
                [None, "fig-a", "fig-b", None],
            )
        # A second-chapter picture starts again at 1 - that is the promise.

    def test_an_ordered_list_is_numbered_on_the_page_and_in_the_voice(self) -> None:
        """HIG 3 / 5.1 (24/09): an `<ol>` item's number rides with its
        segment in book.open, and the voice says it with a comma - "1, …",
        the rule the owner chose for "(a)" - not "1.", which the splitter
        would cut off into a sentence of its own. Unmarked items say nothing
        extra, and the stored text is what book.open shows."""
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([(
                "Một",
                [("Chuẩn bị nguyên liệu.", "list_item"),
                 ("Nấu trong mười phút.", "list_item"),
                 ("Muối và tiêu.", "list_item")],
            )])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            first, second, plain = book.chapters[0].segments
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id, figures=(),
                markers=(
                    SimpleNamespace(segment_id=first.id, label="1.", spoken="1"),
                    SimpleNamespace(segment_id=second.id, label="II.", spoken="2"),
                ),
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            replies = run_server([
                {"id": 92, "method": "book.open", "params": {"book_id": book.id}},
                {"id": 93, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            segments = replies[0]["result"]["book"]["chapters"][0]["segments"]
            self.assertEqual(
                [(s["text"], s.get("marker")) for s in segments],
                [("Chuẩn bị nguyên liệu.", "1."),
                 ("Nấu trong mười phút.", "II."),
                 ("Muối và tiêu.", None)],
            )
            self.assertEqual(
                [text for text, _voice in engine.requests],
                ["1, Chuẩn bị nguyên liệu.", "2, Nấu trong mười phút.", "Muối và tiêu."],
            )
            self.assertEqual(plain.text, "Muối và tiêu.")

    def test_a_book_that_numbers_its_own_figures_is_not_numbered_again(self) -> None:
        """Three announcements for one picture (owner, 05/09): the voice said
        "Xem hình 1", the page said "Hình 1 · Hình 1.1. …", and then the
        caption "Hình 1.1. …" was read as a paragraph. The book had already
        named the figure. So: a figure with a caption is announced BY its
        caption - no cue in front of it, and the caption's position carries
        the figure so the picture still comes into view as the ear gets
        there. A figure whose only label is in its alt keeps a cue, but with
        the book's number: "Xem hình 1.2", not "Xem hình 2".
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([(
                "Một",
                [("Đoạn đầu (xem Hình 1.1).", "paragraph"),
                 ("Hình 1.1. Sơ đồ thứ nhất.", "caption"),
                 ("Đoạn hai.", "paragraph")],
            )])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            prose, caption, more = book.chapters[0].segments
            figures = (
                SimpleNamespace(
                    id="fig-a", number=1, chapter_id=book.chapters[0].id,
                    anchor_segment_id=prose.id, placement="after",
                    media_type="image/png", alt_text="Hình 1.1. Sơ đồ thứ nhất.",
                    alt_is_generic=False, asset_path="a.png", width=None, height=None,
                    label="Hình 1.1", caption_segment_id=caption.id,
                    duplicate_of=None,
                ),
                SimpleNamespace(
                    id="fig-b", number=2, chapter_id=book.chapters[0].id,
                    anchor_segment_id=more.id, placement="after",
                    media_type="image/png", alt_text="Hình 1.2. Không có chú thích.",
                    alt_is_generic=False, asset_path="b.png", width=None, height=None,
                    label="Hình 1.2", caption_segment_id=None,
                    duplicate_of=None,
                ),
            )
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id, figures=figures,
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            replies = run_server([
                {"id": 92, "method": "book.open", "params": {"book_id": book.id}},
                {"id": 93, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            opened = replies[0]["result"]["book"]["chapters"][0]["figures"]
            self.assertEqual(
                [(f["label"], f["caption_segment_id"]) for f in opened],
                [("Hình 1.1", caption.id), ("Hình 1.2", None)],
            )
            spoken = [text for text, _voice in engine.requests]
            # The caption is read as the book wrote it - split into its
            # sentences like any paragraph - and NOT preceded by "Xem hình".
            self.assertEqual(spoken, [
                "Đoạn đầu (xem Hình 1 chấm 1).",
                "Hình 1 chấm 1.", "Sơ đồ thứ nhất.",
                "Đoạn hai.",
                "Xem hình 1 chấm 2.",
            ])
            positions = [r for r in replies if r.get("event") == "position"]
            self.assertEqual(
                [(p["segment_id"], p.get("figure_id")) for p in positions],
                [(prose.id, None), (caption.id, "fig-a"), (more.id, None),
                 (more.id, "fig-b")],
            )

    def test_a_translated_copy_of_a_picture_is_shown_but_announced_once(self) -> None:
        """BookStudio books carry the original figure and, after its caption,
        a translated copy plus an "image annotation" paragraph. The owner
        wants the page to keep everything (05/09: "giữ hiển thị đầy đủ để
        user có thể xem lại") and the voice to be lean: one announcement,
        one number shared by both pictures, and the caption's position
        pointing at the ORIGINAL so the page comes to the first picture.
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([(
                "Một",
                [("Đoạn đầu.", "paragraph"),
                 ("Hình 1.3. Sơ đồ.", "caption"),
                 ("Chú giải ảnh: Sơ đồ cho thấy ba lớp.", "paragraph"),
                 ("Đoạn sau.", "paragraph")],
            )])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            prose, caption, annotation, after = book.chapters[0].segments
            figures = (
                SimpleNamespace(
                    id="fig-orig", number=1, chapter_id=book.chapters[0].id,
                    anchor_segment_id=prose.id, placement="after",
                    media_type="image/png", alt_text="Hình 1.3. Sơ đồ.",
                    alt_is_generic=False, asset_path="a.png", width=None, height=None,
                    label="Hình 1.3", caption_segment_id=caption.id, duplicate_of=None,
                ),
                SimpleNamespace(
                    id="fig-copy", number=2, chapter_id=book.chapters[0].id,
                    anchor_segment_id=caption.id, placement="after",
                    media_type="image/png", alt_text="Hình 1.3 đã Việt hóa.",
                    alt_is_generic=False, asset_path="a.vi.png", width=None, height=None,
                    label="Hình 1.3", caption_segment_id=caption.id, duplicate_of="fig-orig",
                ),
                SimpleNamespace(
                    id="fig-next", number=3, chapter_id=book.chapters[0].id,
                    anchor_segment_id=after.id, placement="after",
                    media_type="image/png", alt_text="Image",
                    alt_is_generic=True, asset_path="b.png", width=None, height=None,
                    label=None, caption_segment_id=None, duplicate_of=None,
                ),
            )
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id, figures=figures,
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            replies = run_server([
                {"id": 94, "method": "book.open", "params": {"book_id": book.id}},
                {"id": 95, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            opened = replies[0]["result"]["book"]["chapters"][0]["figures"]
            # All three are on the page; the copy shares the original's
            # number, and the picture after them is number 2, not 3.
            self.assertEqual(
                [(f["id"], f["number"], f["duplicate_of"]) for f in opened],
                [("fig-orig", 1, None), ("fig-copy", 1, "fig-orig"), ("fig-next", 2, None)],
            )
            spoken = [text for text, _voice in engine.requests]
            # The annotation is read once, as prose (it is the only
            # description a listener gets); the copy adds nothing spoken.
            # Its colon stays inside the sentence (HIG 5.1, 24/09).
            self.assertEqual(spoken, [
                "Đoạn đầu.",
                "Hình 1 chấm 3.", "Sơ đồ.",
                "Chú giải ảnh: Sơ đồ cho thấy ba lớp.",
                "Đoạn sau.",
                "Xem hình 2.",
            ])
            positions = [r for r in replies if r.get("event") == "position"]
            self.assertEqual(
                [(p["segment_id"], p.get("figure_id")) for p in positions],
                [(prose.id, None), (caption.id, "fig-orig"), (annotation.id, None),
                 (after.id, None), (after.id, "fig-next")],
            )

    def test_reading_a_book_says_a_footnote_after_the_sentence_it_belongs_to(self) -> None:
        """A footnote is written for an eye that can glance down and come back.

        An ear cannot. So the number is not spoken, the sentence carrying it
        is finished first, and then the note is announced and read - "Nói
        thêm, …" (owner, 04/09). The pieces stay on the anchor's segment id,
        the way a figure cue does, so following-along and resuming are
        unchanged.
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([(
                "Một",
                [
                    ("Nên đọc thứ gì tiếp theo 6 - dù bị ép đọc. Câu sau.",
                     "paragraph"),
                    ("Đoạn không có chú.", "paragraph"),
                ],
            )])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            anchor_segment = book.chapters[0].segments[0]
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id,
                figures=(),
                notes=(SimpleNamespace(
                    id="note-a",
                    label="6",
                    chapter_id=book.chapters[0].id,
                    anchor_segment_id=anchor_segment.id,
                    offset=25,
                    length=1,
                    text="Benoit Mandelbrot nhớ về giai đoạn ấy.",
                ),),
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            replies = run_server([
                {"id": 92, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            # Joined, because an utterance is still cut into sentences on
            # the way to the engine - that splitting is not what is being
            # pinned here, the ORDER is.
            spoken = [text for text, _voice in engine.requests]
            cue = "Nói thêm, Benoit Mandelbrot nhớ về giai đoạn ấy."
            self.assertEqual(
                " ".join(spoken),
                "Nên đọc thứ gì tiếp theo - dù bị ép đọc. "
                f"{cue} Câu sau. Đoạn không có chú.",
            )
            # The number itself is never said: it is a pointer for the eye,
            # and the thing it pointed at has just been read out loud.
            self.assertNotIn("6", " ".join(spoken))
            self.assertEqual(spoken.index(cue) + 1, spoken.index("Câu sau."))
            # Three utterances, one place in the book: the shell follows the
            # segment, so the paragraph does not jump while the note is read.
            positions = [r for r in replies if r.get("event") == "position"]
            self.assertEqual(
                [p["segment_id"] for p in positions][:3],
                [anchor_segment.id] * 3,
            )

    def test_a_note_read_in_place_is_not_read_again_at_the_back_of_the_book(self) -> None:
        """The notes chapter is the SAME words, a second time, with no
        sentence left to belong to.

        Once a note has been spoken where its number stood, reading it again
        at the end costs the same characters over (a real book: 29,320 of
        them) and gives a listener eighty paragraphs of context-free
        footnote (owner, 04/09: "đọc lại … mất ngữ cảnh và cũng chả có giá
        trị gì"). The paragraphs stay on the page - they are the book - the
        voice just does not say them twice.
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [("Câu có chú thích 1 ở đây.", "paragraph")]),
                ("Chú thích", [
                    ("Chú thích", "heading"),
                    ("1. Lời chú thích.", "paragraph"),
                ]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            anchor_segment = book.chapters[0].segments[0]
            notes_chapter = book.chapters[1]
            presentation = SimpleNamespace(contents=(), chapters=[
                SimpleNamespace(
                    chapter_id=book.chapters[0].id,
                    figures=(),
                    notes=(SimpleNamespace(
                        id="note-a", label="1",
                        chapter_id=book.chapters[0].id,
                        anchor_segment_id=anchor_segment.id,
                        offset=17, length=1,
                        text="Lời chú thích.",
                    ),),
                    spoken_elsewhere=(),
                ),
                SimpleNamespace(
                    chapter_id=notes_chapter.id,
                    figures=(),
                    notes=(),
                    spoken_elsewhere=(notes_chapter.segments[1].id,),
                ),
            ])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            run_server([
                {"id": 93, "method": "read.book",
                 "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service)

            spoken = " ".join(text for text, _voice in engine.requests)
            self.assertEqual(
                spoken, "Câu có chú thích ở đây. Nói thêm, Lời chú thích."
            )
            # Its own heading goes too: a chapter that WAS the notes has
            # nothing left to announce.
            self.assertNotIn("Chú thích.", spoken.replace("Nói thêm, ", ""))

    def _book_with_two_notes(self, root):
        """A sentence with a bibliographic note and a sentence with a
        commentary note, plus the notes chapter at the back."""
        from types import SimpleNamespace
        from vieneu_reader.storage.repository import LibraryRepository

        repository = LibraryRepository(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        book = build_book([
            ("Một", [("Thị trường không đoán được (Trần, 2019) đâu 1.", "paragraph"),
                      ("Câu này có lời bàn 2.", "paragraph")]),
            ("Chú thích", [("Chú thích", "heading"),
                           ("1. Sđd., tr. 45.", "paragraph"),
                           ("2. Lời bàn thứ nhất. Lời bàn thứ hai. Lời bàn thứ ba.", "paragraph")]),
        ])
        source = root / "book.epub"
        source.write_bytes(b"fixture")
        repository.add_book(book, source)
        first, second = book.chapters[0].segments
        notes_chapter = book.chapters[1]
        presentation = SimpleNamespace(contents=(), chapters=[
            SimpleNamespace(
                chapter_id=book.chapters[0].id, figures=(),
                notes=(
                    SimpleNamespace(id="n1", label="1", chapter_id=book.chapters[0].id,
                                    anchor_segment_id=first.id, offset=len(first.text) - 2, length=1,
                                    text="Sđd., tr. 45."),
                    SimpleNamespace(id="n2", label="2", chapter_id=book.chapters[0].id,
                                    anchor_segment_id=second.id, offset=len(second.text) - 2, length=1,
                                    text="Lời bàn thứ nhất. Lời bàn thứ hai. Lời bàn thứ ba."),
                ),
                spoken_elsewhere=(),
            ),
            SimpleNamespace(chapter_id=notes_chapter.id, figures=(), notes=(),
                            spoken_elsewhere=tuple(s.id for s in notes_chapter.segments[1:])),
        ])
        service = SimpleNamespace(presentation_for=lambda book, path: presentation,
                                  assets_for=lambda book, path, figures: {})
        return repository, service, book

    def test_notes_are_read_short_by_default_and_citations_not_at_all(self) -> None:
        """Owner, 16/09: "tối ưu nội dung khi đọc các ref để tránh dài dòng".
        A bibliographic note says nothing to the ear; a commentary note is
        cut to its first two sentences; an in-text citation goes too. The
        estimate counts the words that are actually sent."""
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, service, book = self._book_with_two_notes(root)
            settings = root / "settings.json"
            settings.write_text('{"chapter_chime": "off"}', encoding="utf-8")
            engine = FakeEngine()
            replies = run_server([
                {"id": 94, "method": "estimate", "params": {"book_id": book.id, "voice_id": "adam"}},
                {"id": 95, "method": "read.book", "params": {"book_id": book.id, "voice_id": "adam"}},
            ], engine, repository=repository, service=service, settings_path=settings)

            spoken = " ".join(text for text, _voice in engine.requests)
            self.assertEqual(
                spoken,
                "Thị trường không đoán được đâu. Câu này có lời bàn. "
                "Nói thêm, Lời bàn thứ nhất. Lời bàn thứ hai.",
            )
            # The estimate counts what the reading sends, give or take the
            # space between two sentences of one utterance (it counts the
            # utterance, the reading sends sentences): the citation and the
            # third sentence of the note are in neither.
            estimate = next(r for r in replies if r.get("id") == 94)["result"]["chars"]
            sent = sum(len(t) for t, _ in engine.requests)
            self.assertTrue(sent <= estimate <= sent + 3, (sent, estimate))

    def test_notes_can_be_read_whole_or_not_at_all(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        for mode, expected in (
            ("full", "Thị trường không đoán được (Trần, 2019) đâu. Nói thêm, Sách đã dẫn, trang 45. "
                     "Câu này có lời bàn. Nói thêm, Lời bàn thứ nhất. Lời bàn thứ hai. Lời bàn thứ ba."),
            ("off", "Thị trường không đoán được đâu. Câu này có lời bàn."),
        ):
            with self.subTest(mode=mode), TemporaryDirectory() as directory:
                root = Path(directory)
                repository, service, book = self._book_with_two_notes(root)
                settings = root / "settings.json"
                settings.write_text(f'{{"chapter_chime": "off", "note_reading": "{mode}"}}', encoding="utf-8")
                engine = FakeEngine()
                run_server([{"id": 96, "method": "read.book", "params": {"book_id": book.id, "voice_id": "adam"}}],
                           engine, repository=repository, service=service, settings_path=settings)
                self.assertEqual(" ".join(text for text, _voice in engine.requests), expected)

    def test_reading_from_a_note_already_read_carries_on_instead_of_restarting(self) -> None:
        """A finger on a paragraph means "read from here", never "start over".

        A suppressed segment has no utterance of its own, and the resume
        used to answer "not found" with 0 - the top of the book. On a book
        somebody is eight hours into, that is the worst answer available.
        """
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [
                ("Đoạn đầu.", "paragraph"),
                ("Đoạn đã đọc rồi.", "paragraph"),
                ("Đoạn sau.", "paragraph"),
            ])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            first, hidden, after = book.chapters[0].segments
            presentation = SimpleNamespace(contents=(), chapters=[SimpleNamespace(
                chapter_id=book.chapters[0].id,
                figures=(), notes=(),
                spoken_elsewhere=(hidden.id,),
            )])
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                assets_for=lambda book, path, figures: {},
            )
            engine = FakeEngine()
            run_server([
                {"id": 94, "method": "read.book", "params": {
                    "book_id": book.id, "voice_id": "adam",
                    "segment_id": hidden.id,
                }},
            ], engine, repository=repository, service=service)

            self.assertEqual(
                [text for text, _voice in engine.requests], ["Đoạn sau."]
            )

    def test_book_open_lists_figures_and_book_figure_serves_bytes(self) -> None:
        """EPUB figures ride the same pipe: refs inline in book.open, bytes
        lazily per figure - a whole art book must not sit inside one reply."""
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Đoạn có hình.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            segment = book.chapters[0].segments[0]
            figure = SimpleNamespace(
                id="fig-1", number=1, chapter_id=book.chapters[0].id,
                anchor_segment_id=segment.id, placement="after",
                media_type="image/png", alt_text="Sơ đồ", alt_is_generic=False,
                label=None, caption_segment_id=None, duplicate_of=None,
                # Deliberately NOT the id: a fixture where the two are the
                # same string cannot tell a correct lookup from the wrong one.
                asset_path="OEBPS/images/one.png",
                width=1200, height=800,
            )
            presentation = SimpleNamespace(
                contents=(),
                chapters=[SimpleNamespace(
                    chapter_id=book.chapters[0].id, figures=(figure,),
                )],
            )
            service = SimpleNamespace(
                presentation_for=lambda book, path: presentation,
                # Keyed the way the real `load_epub_assets` keys it: by the
                # member name inside the archive. The old fake answered to the
                # figure id instead, which is what let a caller that asked by
                # id pass this test while no figure ever loaded (2026-09-02).
                assets_for=lambda book, path, figures: {
                    "OEBPS/images/one.png": b"\x89PNG-fake-bytes",
                },
            )

            replies = run_server(
                [{"id": 80, "method": "book.open",
                  "params": {"book_id": BOOK_ID}},
                 {"id": 81, "method": "book.figure",
                  "params": {"book_id": BOOK_ID, "figure_id": "fig-1"}},
                 {"id": 82, "method": "book.figure",
                  "params": {"book_id": BOOK_ID, "figure_id": "missing"}}],
                FakeEngine(), repository=repository, service=service,
            )

        listed = replies[0]["result"]["book"]["chapters"][0]["figures"]
        self.assertEqual(listed, [{
            "id": "fig-1", "anchor_segment_id": segment.id,
            "placement": "after", "alt": "Sơ đồ",
            "number": 1, "alt_is_generic": False,
            "label": None, "caption_segment_id": None, "duplicate_of": None,
            # Its size, read off the image at import: the page keeps the
            # room before the bytes arrive (campaign 26/09).
            "width": 1200, "height": 800,
        }])
        served = replies[1]["result"]
        self.assertEqual(served["media_type"], "image/png")
        self.assertEqual(
            base64.b64decode(served["data"]), b"\x89PNG-fake-bytes")
        self.assertFalse(replies[2]["ok"])

    def test_book_cover_serves_bytes_or_null_fields(self) -> None:
        """No cover is an ordinary answer for a shelf, not an error."""
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Đoạn.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            covers = {book.id: (b"\xff\xd8-jpeg", "image/jpeg")}
            service = SimpleNamespace(
                cover_for=lambda stored, path: covers.get(stored.id),
            )
            replies = run_server(
                [{"id": 60, "method": "book.cover", "params": {"book_id": BOOK_ID}},
                 {"id": 61, "method": "book.cover", "params": {"book_id": "nope"}}],
                FakeEngine(), repository=repository, service=service,
            )
            self.assertEqual(replies[0]["result"]["media_type"], "image/jpeg")
            self.assertEqual(base64.b64decode(replies[0]["result"]["data"]), b"\xff\xd8-jpeg")
            self.assertFalse(replies[1]["ok"])

            covers.clear()
            replies = run_server(
                [{"id": 62, "method": "book.cover", "params": {"book_id": BOOK_ID}}],
                FakeEngine(), repository=repository, service=service,
            )
            self.assertTrue(replies[0]["ok"])
            self.assertEqual(replies[0]["result"], {"media_type": None, "data": None})

    def test_the_shelf_says_which_voice_last_read_each_book(self) -> None:
        """RE-VOICE-019: the voice library names the books a voice has read;
        a book nobody started has none."""
        from vieneu_reader.storage.repository import LibraryRepository, Progress
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([("Một", [("Một.", "paragraph")])])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            fresh = run_server([{"id": 1, "method": "library.list"}], FakeEngine(),
                               repository=repository)
            repository.save_progress(Progress(
                book_id=BOOK_ID, segment_id=book.chapters[0].segments[0].id,
                playback_rate=1.0, voice_id="voxcpm:thu-ha",
            ))
            read = run_server([{"id": 1, "method": "library.list"}], FakeEngine(),
                              repository=repository)

        self.assertIsNone(fresh[0]["result"]["books"][0]["voice_id"])
        self.assertEqual(read[0]["result"]["books"][0]["voice_id"], "voxcpm:thu-ha")

    def test_a_damaged_book_keeps_its_place_on_the_shelf_marked(self) -> None:
        """One row the engine cannot decode is listed as damaged, beside the
        healthy book; its cover is the ordinary "none"; removing it works.
        Skipped, it would be a ghost the same file could not replace."""
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository
        from tests.importers.epub_fixture import make_epub
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths.create(root / "app-data")
            repository = LibraryRepository(paths.database)
            self.addCleanup(repository.close)
            service = LibraryService(paths, repository)
            sources = root / "sources"
            sources.mkdir()
            healthy = service.import_book(
                make_epub(sources, name="healthy.epub", title="Cuốn lành"))
            damaged = service.import_book(
                make_epub(sources, name="damaged.epub", title="Cuốn hỏng"))
            with repository._connection:
                repository._connection.execute(
                    "UPDATE books SET document_json = '{' WHERE id = ?",
                    (damaged.book.id,))

            replies = run_server(
                [{"id": 80, "method": "library.list"},
                 {"id": 81, "method": "book.cover",
                  "params": {"book_id": damaged.book.id}},
                 {"id": 82, "method": "library.remove",
                  "params": {"book_id": damaged.book.id}},
                 {"id": 83, "method": "library.list"}],
                FakeEngine(), repository=repository, service=service,
            )

            self.assertTrue(replies[0]["ok"], replies[0])
            rows = {row["id"]: row for row in replies[0]["result"]["books"]}
            self.assertEqual(set(rows), {healthy.book.id, damaged.book.id})
            self.assertFalse(rows[healthy.book.id]["damaged"])
            broken = rows[damaged.book.id]
            self.assertTrue(broken["damaged"])
            self.assertEqual(broken["title"], "Cuốn hỏng")
            self.assertEqual(broken["source_format"], "epub")
            self.assertIsNone(broken["segment_id"])
            self.assertEqual(broken["chapters"], 0)
            self.assertGreater(broken["size_bytes"], 0)
            self.assertRegex(broken["imported_at"], r"^\d{4}-\d{2}-\d{2}")
            self.assertIsNone(broken["listened_at"])
            self.assertIsNone(broken["voice_id"])
            self.assertTrue(replies[1]["ok"], replies[1])
            self.assertEqual(replies[1]["result"], {"media_type": None, "data": None})
            self.assertTrue(replies[2]["ok"], replies[2])
            self.assertEqual(
                [row["id"] for row in replies[3]["result"]["books"]],
                [healthy.book.id],
            )

    def test_library_list_says_how_far_and_in_which_chapter(self) -> None:
        from vieneu_reader.storage.repository import LibraryRepository, Progress
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [("A.", "paragraph"), ("B.", "paragraph")]),
                ("Hai", [("C.", "paragraph"), ("D.", "paragraph")]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)
            third = book.chapters[1].segments[0]

            before = run_server([{"id": 70, "method": "library.list"}],
                                FakeEngine(), repository=repository)
            repository.save_progress(Progress(
                book_id=book.id, segment_id=third.id, playback_rate=1.0, voice_id="adam",
            ))
            after = run_server([{"id": 71, "method": "library.list"}],
                               FakeEngine(), repository=repository)

        row = before[0]["result"]["books"][0]
        self.assertIsNone(row["progress_ratio"])
        self.assertIsNone(row["progress_chapter"])
        row = after[0]["result"]["books"][0]
        self.assertEqual(row["progress_ratio"], 0.5)
        self.assertEqual(row["progress_chapter"], "Hai")

    def _apple_fixture(self, root, *, extra_highlight: bool = False):
        """A tiny unpacked EPUB on disk, an Apple Books reader stub, and a repository."""
        from types import SimpleNamespace
        from vieneu_reader.integrations.apple_books import Annotation
        from vieneu_reader.storage.repository import LibraryRepository
        from tests.importers.epub_fixture import make_epub
        from zipfile import ZipFile

        repository = LibraryRepository(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        packed = make_epub(root, name="seed.epub", title="Thiên Nga Đen")
        folder = root / "Thiên Nga Đen.epub"
        with ZipFile(packed) as archive:
            archive.extractall(folder)
        apple_book = SimpleNamespace(asset_id="A1", title="Thiên Nga Đen", edition_id="e", reading_progress=0.0, path=str(folder))
        notes = {"A1": (
            Annotation("A1", 2, "epubcfi(/6/4!/4/2)", selected_text="Nội dung chương hai", note="hay", style=3),
            Annotation("A1", 2, "epubcfi(/6/4!/4/2)", selected_text="không có trong sách"),
            Annotation("A1", 3, "epubcfi(/6/4!/4/2)"),
        ) + ((
            # A highlight with no note of its own - the kind a mode of
            # "notes" does not carry. Off by default so the counts every
            # other test asserts stay where they are.
            Annotation("A1", 2, "epubcfi(/6/2!/4/2)", selected_text="Nội dung chương một", style=1),
        ) if extra_highlight else ())}
        library = SimpleNamespace(
            books=lambda: (apple_book,),
            book=lambda asset_id: apple_book,
            annotations=lambda asset_id: notes.get(asset_id, ()),
            annotations_for=lambda *ids: {i: notes.get(i, ()) for i in ids},
        )
        return repository, library

    def test_the_shelf_says_which_books_are_paired_with_apple_books(self) -> None:
        # The badge on the shelf reports the LINK, so the flag has to follow
        # the link and nothing else: a book imported by hand is not paired,
        # and one imported from Apple Books is - without the shelf going and
        # reading Apple's own database to find out.
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}

            def flags():
                reply = run_server(
                    [{"id": 9, "method": "library.list"}],
                    FakeEngine(), repository=repository, service=service,
                    notes_deps=deps,
                )[0]
                return {
                    book["title"]: book["from_apple_books"]
                    for book in reply["result"]["books"]
                }

            # A book that arrived by hand: the flag has to be False for it,
            # or a hardcoded True would pass this test just as well.
            from tests.importers.epub_fixture import make_epub
            sources = root / "by-hand"
            sources.mkdir()
            run_server(
                [{"id": 1, "method": "library.import",
                  "params": {"path": str(make_epub(sources))}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )
            by_hand = flags()
            self.assertEqual(len(by_hand), 1, by_hand)
            self.assertFalse(any(by_hand.values()), by_hand)

            run_server(
                [{"id": 2, "method": "applebooks.import", "params": {"asset_id": "A1"}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )
            both = flags()
            self.assertEqual(len(both), 2, both)
            self.assertEqual(sorted(both.values()), [False, True], both)

    def test_apple_books_shelf_import_and_note_sync_round_trip(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}
            replies = run_server(
                [{"id": 1, "method": "applebooks.shelf"},
                 {"id": 2, "method": "applebooks.import", "params": {"asset_id": "A1"}},
                 {"id": 3, "method": "applebooks.shelf"},
                 {"id": 4, "method": "applebooks.import", "params": {"asset_id": "A1"}},
                 {"id": 5, "method": "applebooks.sync_notes", "params": {"asset_id": "A1"}},
                 {"id": 6, "method": "library.list"}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )
            before = replies[0]["result"]["books"][0]
            self.assertEqual((before["status"], before["highlights"]), ("importable", 2))
            imported = replies[1]["result"]
            self.assertFalse(imported["was_existing"])
            after = replies[2]["result"]["books"][0]
            self.assertEqual((after["status"], after["book_id"]), ("linked", imported["book_id"]))
            # The same folder again is the same book, by bytes and by link.
            self.assertTrue(replies[3]["result"]["was_existing"])
            synced = replies[4]["result"]
            self.assertEqual((synced["matched"], synced["unmatched"], synced["skipped"]), (1, 1, 1))
            self.assertEqual(len(replies[5]["result"]["books"]), 1)

            opened = run_server(
                [{"id": 7, "method": "book.open", "params": {"book_id": imported["book_id"]}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )[0]["result"]
            self.assertEqual(len(opened["annotations"]), 1)
            self.assertEqual(opened["annotations"][0]["note"], "hay")
            segment_ids = {s["id"] for c in opened["book"]["chapters"] for s in c["segments"]}
            self.assertIn(opened["annotations"][0]["segment_id"], segment_ids)

    def test_a_plain_read_says_which_part_it_is_speaking(self) -> None:
        events = run_server(
            [{"id": 1, "method": "read", "params": {
                "text": "Câu một. Câu hai.\n\nĐoạn sau.", "voice_id": "v",
            }}],
            FakeEngine(),
        )
        parts = [e["segment_id"] for e in events if e.get("event") == "position"]
        self.assertEqual(parts, ["part-0", "part-1"])

    def test_a_plain_read_can_carry_on_from_the_part_it_reached(self) -> None:
        # What changing the voice mid-reading needs: the same text, resumed
        # where the ear was, not restarted from the top.
        engine = FakeEngine()
        events = run_server(
            [{"id": 1, "method": "read", "params": {
                "text": "Câu một.\n\nĐoạn hai.\n\nĐoạn ba.",
                "voice_id": "v", "segment_id": "part-2",
            }}],
            engine,
        )
        parts = [e["segment_id"] for e in events if e.get("event") == "position"]
        self.assertEqual(parts, ["part-2"])
        self.assertNotIn("Câu một.", " ".join(t for t, _ in engine.requests))

    def test_a_plain_read_refuses_a_part_it_does_not_have(self) -> None:
        reply = run_server(
            [{"id": 1, "method": "read", "params": {
                "text": "Một câu.", "voice_id": "v", "segment_id": "part-9",
            }}],
            FakeEngine(),
        )[0]
        self.assertFalse(reply["ok"])

    def test_the_parts_a_reader_can_see_are_the_parts_the_voice_will_speak(self) -> None:
        """The one property the whole following-along feature rests on.

        The shell paints a marker on the part whose id arrives in a
        `position` event. If the list it paints onto were built by a second
        rule, the day the two rules disagreed the marker would sit on the
        wrong paragraph and nothing would say so.
        """

        passage = "Câu một. Câu hai.\n\nĐoạn sau, dài hơn một chút."

        listed = run_server(
            [{"id": 1, "method": "text.parts", "params": {"text": passage}}],
            FakeEngine(),
        )[0]["result"]["parts"]
        spoken = run_server(
            [{"id": 1, "method": "read", "params": {
                "text": passage, "voice_id": "v",
            }}],
            FakeEngine(),
        )

        self.assertEqual(
            [part["segment_id"] for part in listed],
            [e["segment_id"] for e in spoken if e.get("event") == "position"],
        )

    def test_the_parts_come_back_as_written_not_as_pronounced(self) -> None:
        """A reader is checking what was CAPTURED off the screen.

        `speakable_text` lowers a shouted run on the way to the voice. Show
        that rewrite back and the passage stops matching the page it was
        taken from, which is the one thing this list is for.
        """

        parts = run_server(
            [{"id": 1, "method": "text.parts", "params": {
                "text": "NHÀ XUẤT BẢN nói thế.",
            }}],
            FakeEngine(),
        )[0]["result"]["parts"]

        self.assertEqual(parts[0]["text"], "NHÀ XUẤT BẢN nói thế.")

    def test_nothing_captured_lists_nothing_rather_than_failing(self) -> None:
        # The shell asks the moment a reading starts; an empty ask is a
        # question, not a fault.
        parts = run_server(
            [{"id": 1, "method": "text.parts", "params": {"text": "   "}}],
            FakeEngine(),
        )[0]
        self.assertTrue(parts["ok"])
        self.assertEqual(parts["result"]["parts"], [])

    # RE-NOTE-002
    def test_apple_books_note_sync_modes_keep_what_was_asked_for(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}
            imported = run_server(
                [{"id": 1, "method": "applebooks.import", "params": {"asset_id": "A1"}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )[0]["result"]["book_id"]
            def synced(mode):
                run_server(
                    [{"id": 2, "method": "applebooks.sync_notes", "params": {"asset_id": "A1", "mode": mode}}],
                    FakeEngine(), repository=repository, service=service, notes_deps=deps,
                )
                return [(a.selected_text, a.note) for a in repository.annotations_for(imported)]
            self.assertEqual(synced("highlights"), [("Nội dung chương hai", None)])
            self.assertEqual(synced("notes"), [("Nội dung chương hai", "hay")])
            self.assertEqual(synced("both"), [("Nội dung chương hai", "hay")])
            bad = run_server(
                [{"id": 3, "method": "applebooks.sync_notes", "params": {"asset_id": "A1", "mode": "all"}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )[0]
            self.assertFalse(bad["ok"])

    # RE-NOTE-002
    def test_a_narrower_sync_mode_also_drops_what_it_no_longer_covers(self) -> None:
        # Pinning what HAPPENS, because until now nothing did, and what
        # happens is easy to be surprised by: `sync_notes` replaces every
        # `source=applebooks` row for the book, so a mode of "notes" does not
        # merely decline to bring plain highlights over - it removes the ones
        # an earlier "both" already brought.
        #
        # Nothing is lost: Apple Books is the source of truth, so syncing
        # "both" again puts it straight back, which the last assertion proves.
        # Whether the menu should read as "bring only notes" (a filter on the
        # transfer) or "hold only notes" (a filter on the mirror) is the
        # owner's call - this test says which one it is today, so a change
        # would have to be a decision rather than an accident.
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root, extra_highlight=True)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}
            book_id = run_server(
                [{"id": 1, "method": "applebooks.import", "params": {"asset_id": "A1"}}],
                FakeEngine(), repository=repository, service=service, notes_deps=deps,
            )[0]["result"]["book_id"]

            def synced(mode):
                reply = run_server(
                    [{"id": 2, "method": "applebooks.sync_notes",
                      "params": {"asset_id": "A1", "mode": mode}}],
                    FakeEngine(), repository=repository, service=service, notes_deps=deps,
                )[0]["result"]
                held = [a.selected_text for a in repository.annotations_for(book_id)]
                return reply, sorted(held)

            reply, held = synced("both")
            self.assertEqual(held, ["Nội dung chương hai", "Nội dung chương một"])
            self.assertEqual(reply["matched"], 2)

            reply, held = synced("notes")
            self.assertEqual(held, ["Nội dung chương hai"])
            # And the reply counts it as skipped-on-the-way-in. It does not
            # say that one already here was removed, which is why the shell
            # cannot tell the person either.
            self.assertEqual((reply["matched"], reply["skipped"]), (1, 2))

            _reply, held = synced("both")
            self.assertEqual(held, ["Nội dung chương hai", "Nội dung chương một"])

    # RE-NOTE-001
    def test_a_deleted_highlight_does_not_come_back_on_the_next_sync(self) -> None:
        # The whole point of deleting: a sync is a mirror of Apple Books, so
        # without a tombstone the next one would put the highlight straight
        # back (owner, 03/09: "xoá hẳn luôn").
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}
            def call(n, method, params):
                return run_server(
                    [{"id": n, "method": method, "params": params}],
                    FakeEngine(), repository=repository, service=service,
                    notes_deps=deps,
                )[0]
            book_id = call(1, "applebooks.import", {"asset_id": "A1"})["result"]["book_id"]
            call(2, "applebooks.sync_notes", {"asset_id": "A1"})
            carried = repository.annotations_for(book_id)
            self.assertTrue(carried)

            gone = call(3, "annotations.delete", {
                "book_id": book_id, "annotation_id": carried[0].id,
            })
            self.assertTrue(gone["result"]["removed"])
            self.assertEqual(repository.annotations_for(book_id), ())

            call(4, "applebooks.sync_notes", {"asset_id": "A1"})
            self.assertEqual(repository.annotations_for(book_id), ())
            self.assertIn(carried[0].id, repository.forgotten_annotations(book_id))

    def test_deleting_a_highlight_that_is_not_there_says_so(self) -> None:
        # The real "not there" case is a stale id on a book that DOES exist -
        # a second window removed it first, say. It answers rather than
        # throwing, so the shell can tell "gone" from "never here".
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            def call(n, params):
                return run_server(
                    [{"id": n, "method": "annotations.delete", "params": params}],
                    FakeEngine(), repository=repository, service=service,
                    notes_deps={"library": library},
                )[0]
            book_id = run_server(
                [{"id": 0, "method": "applebooks.import", "params": {"asset_id": "A1"}}],
                FakeEngine(), repository=repository, service=service,
                notes_deps={"library": library},
            )[0]["result"]["book_id"]

            reply = call(1, {"book_id": book_id, "annotation_id": "khong-co"})
            self.assertTrue(reply["ok"])
            self.assertFalse(reply["result"]["removed"])

            bad = call(2, {"book_id": book_id})
            self.assertFalse(bad["ok"])

    # RE-NOTE-001
    def test_a_note_written_here_is_not_overwritten_by_the_next_sync(self) -> None:
        # The mirror runs the other way too: the highlight comes from Apple
        # Books, so a note rewritten in this app is not over there, and a
        # wholesale replace would put the original text back while the
        # person watched. Same tombstone argument, opposite direction.
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            deps = {"library": library}
            def call(n, method, params):
                return run_server(
                    [{"id": n, "method": method, "params": params}],
                    FakeEngine(), repository=repository, service=service,
                    notes_deps=deps,
                )[0]
            book_id = call(1, "applebooks.import", {"asset_id": "A1"})["result"]["book_id"]
            call(2, "applebooks.sync_notes", {"asset_id": "A1"})
            carried = repository.annotations_for(book_id)
            self.assertTrue(carried)

            saved = call(3, "annotations.update", {
                "book_id": book_id, "annotation_id": carried[0].id,
                "note": "chữ của tôi",
            })
            self.assertTrue(saved["result"]["updated"])

            call(4, "applebooks.sync_notes", {"asset_id": "A1"})
            kept = {item.id: item.note for item in repository.annotations_for(book_id)}
            self.assertEqual(kept[carried[0].id], "chữ của tôi")

            missing = call(5, "annotations.update", {
                "book_id": book_id, "annotation_id": "khong-co", "note": "x",
            })
            self.assertTrue(missing["ok"])
            self.assertFalse(missing["result"]["updated"])

            bad = call(6, "annotations.update", {"book_id": book_id})
            self.assertFalse(bad["ok"])

    def test_apple_books_refuses_what_it_cannot_read(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, library = self._apple_fixture(root)
            (root / "Thiên Nga Đen.epub" / "META-INF" / "encryption.xml").write_bytes(
                b"""<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
                <EncryptedData xmlns="http://www.w3.org/2001/04/xmlenc#"><CipherData>
                <CipherReference URI="OEBPS/chapter-1.xhtml"/></CipherData></EncryptedData></encryption>"""
            )
            service = LibraryService(AppPaths.create(root / "app"), repository)
            replies = run_server(
                [{"id": 1, "method": "applebooks.shelf"},
                 {"id": 2, "method": "applebooks.import", "params": {"asset_id": "A1"}},
                 {"id": 3, "method": "applebooks.sync_notes", "params": {"asset_id": "A1"}}],
                FakeEngine(), repository=repository, service=service, notes_deps={"library": library},
            )
            self.assertEqual(replies[0]["result"]["books"][0]["status"], "encrypted")
            self.assertIn("encrypted", replies[1]["error"])
            self.assertIn("not_in_library", replies[2]["error"])

    def test_a_stop_then_read_supersedes_the_reading_in_flight(self) -> None:
        """The shell cancels before it starts, and this is why it must.

        A read arriving mid-stream is DEFERRED by design, not merged: without
        the stop in front of it the engine finishes the old text first, which
        is what made an impatient second click buy a second full reading
        instead of a new one (2026-09-02).
        """
        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.01)
        request_read, request_write = os.pipe()
        reply_read, reply_write = os.pipe()
        reader = os.fdopen(request_read, "r")
        writer = os.fdopen(reply_write, "w")
        requests = os.fdopen(request_write, "w")
        replies = os.fdopen(reply_read, "r")
        self.addCleanup(_close_streams, requests, reader, writer, replies)

        server = threading.Thread(
            target=serve, args=(reader, writer, engine), daemon=True
        )
        server.start()
        try:
            requests.write(json.dumps({
                "id": 10,
                "method": "read",
                "params": {"text": "Câu thứ nhất.", "voice_id": "adam"},
            }) + "\n")
            requests.flush()
            self.assertEqual(_first_audio(replies)["event"], "chunk")

            # Exactly the pair the Rust client sends when a reading starts
            # while another one is running.
            requests.write(json.dumps({"id": 11, "method": "stop"}) + "\n")
            requests.write(json.dumps({
                "id": 12,
                "method": "read",
                "params": {"text": "Câu thứ hai.", "voice_id": "adam"},
            }) + "\n")
            requests.flush()

            first_done = None
            chunks_after_cut = 0
            second_chunks = 0
            second_done = None
            for line in replies:
                message = json.loads(line)
                if message.get("id") == 10 and "ok" in message:
                    first_done = message
                elif message.get("id") == 10 and message.get("event") == "chunk":
                    if first_done is None:
                        continue
                    chunks_after_cut += 1
                elif message.get("id") == 12 and message.get("event") == "chunk":
                    second_chunks += 1
                elif message.get("id") == 12 and "ok" in message:
                    second_done = message
                    break

            self.assertIsNotNone(first_done)
            self.assertTrue(first_done["result"]["stopped"])
            # The superseded reading emits nothing once it has closed out.
            self.assertEqual(chunks_after_cut, 0)
            # And the new one really runs, rather than being swallowed.
            self.assertGreater(second_chunks, 0)
            self.assertIsNotNone(second_done)
            self.assertFalse(second_done["result"]["stopped"])
        finally:
            requests.close()
            reader.close()

    def test_a_second_stop_covers_the_reading_the_first_stop_left_queued(self) -> None:
        """Two quick presses while listening - a paragraph double-clicked,
        Đọc twice, the voice switched twice. The shell sends stop+read for
        each and keeps the LAST id. The engine spent one stop on the reading
        in flight and then ran the first queued read for a shell that had
        already dropped its id: nobody credited its frames, and past the
        window it waited for room forever, the wanted reading queued behind
        it (reproduced on the 0.1.3 engine, 16/09). A stop covers every
        reading asked for before it, queued or streaming.
        """
        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.01)
        with _live_server(engine) as (requests, replies):
            _say(requests, {"id": 10, "method": "read",
                            "params": {"text": "Câu thứ nhất.", "voice_id": "adam", "window": 2}})
            _until(replies, lambda m: m.get("event") == "chunk")
            # Both pairs in one breath, the way two Tauri threads deliver them.
            requests.write("".join(json.dumps(r) + "\n" for r in [
                {"id": 11, "method": "stop"},
                {"id": 12, "method": "read",
                 "params": {"text": "Câu bị bỏ qua.", "voice_id": "adam", "window": 2}},
                {"id": 13, "method": "stop"},
                {"id": 14, "method": "read",
                 "params": {"text": "Câu được muốn.", "voice_id": "adam", "window": 2}},
            ]))
            requests.flush()
            # A ping is answered even by a wedged engine (from its wait for
            # room), so the receipt ends cleanly either way instead of
            # hanging the suite on a regression: by the time it is answered,
            # a working engine has been streaming the wanted reading for a
            # second and more.
            time.sleep(1.5)
            _say(requests, {"id": 15, "method": "ping"})
            seen = _until(replies, lambda m: m.get("id") == 15)

        first = next(m for m in seen if m.get("id") == 10 and "ok" in m)
        self.assertTrue(first["result"]["stopped"])
        skipped = next((m for m in seen if m.get("id") == 12 and "ok" in m), None)
        self.assertIsNotNone(skipped, "the queued reading was never answered: it ran, and is waiting for room")
        self.assertEqual(skipped["result"], {"frames": 0, "voiced_frames": 0, "stopped": True})
        self.assertEqual([m for m in seen if m.get("id") == 12 and m.get("event") == "chunk"], [])
        # The wanted reading streams - with a window of 2 and no credits,
        # it would have sat behind the skipped one for good.
        self.assertGreater(len([m for m in seen if m.get("id") == 14 and m.get("event") == "chunk"]), 0)
        self.assertEqual([text for text, _ in engine.requests], ["Câu thứ nhất.", "Câu được muốn."])

    def test_quick_requests_are_answered_while_a_reading_streams(self) -> None:
        """Listening is not a modal state. Switching to the library, saving a
        speed change, loading a picture that scrolled into view - all of that
        used to wait until the reading ended (6.56 s for six sentences, minutes
        for a chapter, past the shell's 30 s timeout), which the person saw as
        the app hanging (2026-09-02). Quick, harmless requests are answered
        between chunks now; the heavy ones still wait their turn.
        """
        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.01)
        request_read, request_write = os.pipe()
        reply_read, reply_write = os.pipe()
        reader = os.fdopen(request_read, "r")
        writer = os.fdopen(reply_write, "w")
        requests = os.fdopen(request_write, "w")
        replies = os.fdopen(reply_read, "r")
        self.addCleanup(_close_streams, requests, reader, writer, replies)
        server = threading.Thread(
            target=serve, args=(reader, writer, engine), daemon=True
        )
        server.start()
        try:
            requests.write(json.dumps({
                "id": 20, "method": "read",
                "params": {"text": "Một câu rất dài.", "voice_id": "adam"},
            }) + "\n")
            requests.flush()
            self.assertEqual(_first_audio(replies)["event"], "chunk")
            requests.write(json.dumps({"id": 21, "method": "ping"}) + "\n")
            requests.write(json.dumps({"id": 22, "method": "stop"}) + "\n")
            requests.flush()

            order = []
            for line in replies:
                message = json.loads(line)
                if "ok" in message:
                    order.append(message["id"])
                if message.get("id") == 20 and "ok" in message:
                    break
            # The ping came back BEFORE the reading closed out - it did not
            # wait in the deferred queue behind the whole utterance.
            self.assertEqual(order.index(21) < order.index(20), True)
        finally:
            requests.close()
            reader.close()

    def test_the_parts_of_a_passage_arrive_while_that_passage_is_being_read(self) -> None:
        """The one moment this call exists for is the one it was in danger of
        missing.

        The shell asks for the parts the instant a scanned passage STARTS
        being read - that is when the reader wants to follow along. Held in
        the deferred queue like a heavy request, the answer would arrive
        after the reading had finished, and the screen would sit on "Đang mở
        nội dung..." for the whole passage. The harness answers instantly and
        would never have shown it.
        """

        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.01)
        request_read, request_write = os.pipe()
        reply_read, reply_write = os.pipe()
        reader = os.fdopen(request_read, "r")
        writer = os.fdopen(reply_write, "w")
        requests = os.fdopen(request_write, "w")
        replies = os.fdopen(reply_read, "r")
        self.addCleanup(_close_streams, requests, reader, writer, replies)
        server = threading.Thread(
            target=serve, args=(reader, writer, engine), daemon=True
        )
        server.start()
        try:
            passage = "Một câu rất dài."
            requests.write(json.dumps({
                "id": 40, "method": "read",
                "params": {"text": passage, "voice_id": "adam"},
            }) + "\n")
            requests.flush()
            self.assertEqual(_first_audio(replies)["event"], "chunk")
            requests.write(json.dumps({
                "id": 41, "method": "text.parts", "params": {"text": passage},
            }) + "\n")
            requests.write(json.dumps({"id": 42, "method": "stop"}) + "\n")
            requests.flush()

            order, parts = [], None
            for line in replies:
                message = json.loads(line)
                if "ok" not in message:
                    continue
                order.append(message["id"])
                if message["id"] == 41:
                    parts = message["result"]["parts"]
                if message["id"] == 40:
                    break
            self.assertLess(order.index(41), order.index(40))
            self.assertEqual([part["segment_id"] for part in parts], ["part-0"])
        finally:
            requests.close()
            reader.close()

    # RE-PLAY-007
    def test_stop_interrupts_a_reading_mid_stream(self) -> None:
        engine = FakeEngine(chunks_per_sentence=200, chunk_delay=0.01)
        request_read, request_write = os.pipe()
        reply_read, reply_write = os.pipe()
        reader = os.fdopen(request_read, "r")
        writer = os.fdopen(reply_write, "w")
        requests = os.fdopen(request_write, "w")
        replies = os.fdopen(reply_read, "r")
        self.addCleanup(_close_streams, requests, reader, writer, replies)

        server = threading.Thread(
            target=serve, args=(reader, writer, engine), daemon=True
        )
        server.start()
        try:
            requests.write(json.dumps({
                "id": 5,
                "method": "read",
                "params": {"text": "Một câu rất dài.", "voice_id": "adam"},
            }) + "\n")
            requests.flush()
            first = _first_audio(replies)
            self.assertEqual(first["event"], "chunk")
            requests.write(json.dumps({"id": 6, "method": "stop"}) + "\n")
            requests.flush()

            done = None
            for line in replies:
                message = json.loads(line)
                if message.get("id") == 5 and "ok" in message:
                    done = message
                    break
            self.assertIsNotNone(done)
            self.assertTrue(done["result"]["stopped"])
            self.assertLess(done["result"]["voiced_frames"], 200)
        finally:
            requests.close()
            server.join(timeout=5)
            self.assertFalse(server.is_alive(), "server did not exit at EOF")
            for stream in (reader, writer, replies):
                stream.close()


if __name__ == "__main__":
    unittest.main()


class ListeningProgressReceipts(unittest.TestCase):
    """F2 of the 05/09 product audit: who says a position was HEARD.

    `read.book` used to write progress the moment it EMITTED a position,
    before the engine had produced a single frame for that utterance. With
    no player in the loop at all, every segment was persisted and the read
    reported success - so a restart resumed past content nobody heard.

    Now the engine does not persist LISTENING progress during PRODUCTION.
    The shell, which owns the ear, says `progress.reached` for a position
    when playback gets there, and only then is the book's progress written -
    with the rate and voice of the reading that position belongs to. Pinned
    red on 05/09 (`expectedFailure`), green with the fix the same day.
    Goal contract: Apps/ai-memory/plans/readease-playback-reliability.md.
    """

    def _library(self, root, repository_class=None):
        from vieneu_reader.storage.repository import LibraryRepository

        repository = (repository_class or LibraryRepository)(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        book = build_book([
            ("Một", [("Đoạn một của chương đầu.", "paragraph"),
                      ("Đoạn hai của chương đầu.", "paragraph")]),
        ])
        source = root / "book.epub"
        source.write_bytes(b"fixture")
        repository.add_book(book, source)
        flat = [segment for chapter in book.chapters for segment in chapter.segments]
        return repository, flat

    # RE-PLAY-002
    def test_the_shell_reporting_the_ear_writes_progress_for_that_reading(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            repository, flat = self._library(Path(directory))
            replies = run_server(
                [{"id": 21, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.25}},
                 # The shell's word, mid-stream: the ear got to the first one.
                 {"method": "progress.reached",
                  "params": {"id": 21, "segment_id": flat[0].id}}],
                FakeEngine(chunks_per_sentence=1), repository=repository,
            )

            self.assertTrue(replies[-1]["ok"])
            # No reply to the report: it carried no id and asked nothing.
            self.assertEqual([r for r in replies if r.get("id") is None], [])
            progress = repository.load_progress(BOOK_ID)
            self.assertIsNotNone(progress)
            self.assertEqual(progress.segment_id, flat[0].id)
            self.assertEqual(progress.playback_rate, 1.25)
            self.assertEqual(progress.voice_id, "adam")

    def test_only_hearing_a_passage_moves_when_the_book_was_last_heard(self) -> None:
        """`listened_at` orders the shelf's books being read (owner, 23/09),
        so it has to mean what it says: the ear, not the eye. Opening the
        book leaves it; a passage the shell reports heard moves it."""
        import sqlite3
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.storage.repository import Progress

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, flat = self._library(root)
            self.assertIsNone(repository.listened_at(BOOK_ID))
            repository.save_progress(Progress(
                book_id=BOOK_ID, segment_id=flat[0].id,
                playback_rate=1.25, voice_id="adam",
            ))
            other = sqlite3.connect(root / "reader.sqlite3")
            try:
                with other:
                    other.execute("UPDATE progress SET updated_at = '2020-01-01 00:00:00'")
            finally:
                other.close()
            self.assertEqual(repository.listened_at(BOOK_ID), "2020-01-01 00:00:00")

            run_server(
                [{"id": 23, "method": "book.open", "params": {"book_id": BOOK_ID}}],
                FakeEngine(), repository=repository,
            )
            self.assertEqual(repository.listened_at(BOOK_ID), "2020-01-01 00:00:00")

            run_server(
                [{"id": 24, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.25}},
                 {"method": "progress.reached",
                  "params": {"id": 24, "segment_id": flat[1].id}}],
                FakeEngine(chunks_per_sentence=1), repository=repository,
            )
            self.assertGreater(repository.listened_at(BOOK_ID), "2020-01-01 00:00:00")

    def test_a_report_for_another_reading_writes_nothing(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            repository, flat = self._library(Path(directory))
            replies = run_server(
                [{"id": 22, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam"}},
                 {"method": "progress.reached",
                  "params": {"id": 99, "segment_id": flat[0].id}}],
                FakeEngine(chunks_per_sentence=1), repository=repository,
            )

            self.assertTrue(replies[-1]["ok"])
            self.assertIsNone(repository.load_progress(BOOK_ID))

    def test_a_report_arriving_after_the_reply_still_lands(self) -> None:
        """The ear reaches the last utterances after the engine has replied,
        so the report for them comes through the idle dispatcher, not the
        streaming poll."""
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            repository, flat = self._library(Path(directory))
            engine = FakeEngine(chunks_per_sentence=1)
            with _live_server(engine, repository=repository) as (requests, replies):
                _say(requests, {"id": 23, "method": "read.book",
                                "params": {"book_id": BOOK_ID, "voice_id": "adam"}})
                _until(replies, lambda m: m.get("id") == 23 and "ok" in m)
                self.assertIsNone(repository.load_progress(BOOK_ID))

                _say(requests, {"method": "progress.reached",
                                "params": {"id": 23, "segment_id": flat[1].id}})
                # A ping after it proves the report was processed before the
                # assertion runs, rather than racing it.
                _say(requests, {"id": 24, "method": "ping"})
                _until(replies, lambda m: m.get("id") == 24)
                progress = repository.load_progress(BOOK_ID)
                self.assertIsNotNone(progress)
                self.assertEqual(progress.segment_id, flat[1].id)

    def test_read_book_does_not_persist_listening_progress_during_production(self) -> None:
        from vieneu_reader.storage.repository import LibraryRepository
        from tempfile import TemporaryDirectory
        from pathlib import Path

        class Recording(LibraryRepository):
            def __init__(self, path):
                super().__init__(path)
                self.saves = []

            def save_progress(self, progress):
                self.saves.append(progress.segment_id)
                super().save_progress(progress)

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = Recording(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            book = build_book([
                ("Một", [("Đoạn một của chương đầu.", "paragraph"),
                          ("Đoạn hai của chương đầu.", "paragraph")]),
            ])
            source = root / "book.epub"
            source.write_bytes(b"fixture")
            repository.add_book(book, source)

            replies = run_server(
                [{"id": 21, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam", "rate": 1.0}}],
                FakeEngine(chunks_per_sentence=1), repository=repository,
            )

            self.assertTrue(replies[-1]["ok"])
            # Nothing was played - there is no player here - so nothing was
            # heard, so nothing should have been remembered as heard.
            self.assertEqual(
                repository.saves, [],
                f"progress was persisted during production for {repository.saves}",
            )


@contextlib.contextmanager
def _live_server(engine, **kwargs):
    """serve() on a pipe that stays open, the way the shell drives it.

    Yields (requests, replies). On exit stdin is closed and the replies are
    drained until the server finishes, so a reading still streaming when a
    test is done ends cleanly instead of writing into a closed pipe.
    """
    request_read, request_write = os.pipe()
    reply_read, reply_write = os.pipe()
    reader = os.fdopen(request_read, "r")
    writer = os.fdopen(reply_write, "w")
    requests = os.fdopen(request_write, "w")
    replies = os.fdopen(reply_read, "r")

    def run() -> None:
        try:
            serve(reader, writer, engine, **kwargs)
        finally:
            writer.close()

    server = threading.Thread(target=run, daemon=True)
    server.start()
    try:
        yield requests, replies
    finally:
        requests.close()
        for _ in replies:
            pass
        server.join(timeout=10)
        replies.close()
        reader.close()


def _say(requests, request: dict) -> None:
    requests.write(json.dumps(request) + "\n")
    requests.flush()


def _until(replies, done) -> list[dict]:
    """Every line up to and including the first one `done` accepts."""
    seen: list[dict] = []
    while True:
        line = replies.readline()
        if not line:
            raise AssertionError(f"server closed before: {seen}")
        message = json.loads(line)
        seen.append(message)
        if done(message):
            return seen


def _frames(messages) -> int:
    return sum(1 for m in messages if m.get("event") in {"chunk", "position", "sentence"})


class RemainingTimeReceipts(unittest.TestCase):
    """HIG 3.24: "còn ~N phút" - how long the rest of a reading takes.

    The engine says it, at every position and in the estimate, because the
    engine alone has both exact numbers: the characters it will SAY (not
    the ones displayed) and the seconds of audio it has already produced.
    Until a voice has been heard for ten seconds the language's measured
    default stands in; after that the reading's own pace does.
    """

    def _library(self, root):
        from vieneu_reader.storage.repository import LibraryRepository

        repository = LibraryRepository(root / "reader.sqlite3")
        self.addCleanup(repository.close)
        # Three one-sentence paragraphs of 146 characters in one chapter,
        # one in the next - Vietnamese, so the Vietnamese default applies.
        paragraph = ("Mưa rơi trên mái nhà " * 7)[:145] + "."
        assert len(paragraph) == 146
        book = build_book([
            ("Một", [(paragraph, "paragraph")] * 3),
            ("Hai", [(paragraph, "paragraph")]),
        ])
        source = root / "book.epub"
        source.write_bytes(b"fixture")
        repository.add_book(book, source)
        settings = root / "settings.json"
        settings.write_text('{"chapter_chime": "off"}', encoding="utf-8")
        flat = [segment for chapter in book.chapters for segment in chapter.segments]
        return repository, settings, flat

    # RE-PLAY-023: sentence counts contain no private text and ride the ear's queue.
    def test_sentence_progress_counts_sentences_inside_a_paragraph(self) -> None:
        replies = run_server(
            [{"id": 3, "method": "read", "params": {
                "text": "Hello world. Another sentence!\n\nLast sentence.",
                "sentence_progress": True,
                "voice_id": "adam", "rate": 1.0,
            }}], FakeEngine(chunks_per_sentence=1),
        )
        progress = [r for r in replies if r.get("event") == "sentence"]
        self.assertEqual([(r["current"], r["total"]) for r in progress],
                         [(1, 3), (2, 3), (3, 3)])
        self.assertTrue(all(set(r) == {"event", "id", "current", "total"} for r in progress))

    def test_every_position_says_how_long_the_rest_of_the_reading_takes(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, settings, flat = self._library(root)
            replies = run_server(
                [{"id": 3, "method": "read.book",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam",
                              "rate": 1.0, "chapters": 1}}],
                FakeEngine(chunks_per_sentence=1),
                repository=repository, settings_path=settings,
            )
            positions = [reply for reply in replies if reply.get("event") == "position"]
            self.assertEqual([p["segment_id"] for p in positions],
                             [s.id for s in flat[:3]], "the chapter, not the book")
            # 146 characters each; the fake engine's 480-sample chunks are
            # nowhere near ten seconds, so the Vietnamese default (14.5/s)
            # is what the forecast rests on: 438 → 30 s, 292 → 20 s, 146 → 10 s.
            self.assertEqual([p["remaining_s"] for p in positions], [30, 20, 10])

    def test_the_estimate_forecasts_from_where_the_voice_resumes(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, settings, flat = self._library(root)
            replies = run_server(
                [{"id": 1, "method": "estimate",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam",
                              "chapters": 1, "rate": 1.0}},
                 {"id": 2, "method": "estimate",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam",
                              "segment_id": flat[2].id, "chapters": 1,
                              "rate": 1.0}},
                 {"id": 3, "method": "estimate",
                  "params": {"book_id": BOOK_ID, "voice_id": "adam",
                              "segment_id": flat[2].id, "chapters": None,
                              "rate": 2.0}}],
                FakeEngine(), repository=repository, settings_path=settings,
            )
            whole, resumed, doubled = (reply["result"] for reply in replies)
            self.assertEqual(whole["remaining_s"], 30)
            # The money still quotes the whole chapter (a ceiling); the
            # time is from the third paragraph, where the voice would start.
            self.assertEqual(resumed["chars"], whole["chars"])
            self.assertEqual(resumed["remaining_s"], 10)
            # To the end of the book, at twice the speed: 292 chars → 10 s.
            self.assertEqual(doubled["remaining_s"], 10)

    def test_a_reading_teaches_the_pace_the_next_estimate_uses(self) -> None:
        from tempfile import TemporaryDirectory
        from pathlib import Path

        class SlowVoice(FakeEngine):
            """Four seconds of audio a sentence: 146 chars in 4 s is ~37
            chars/s, well away from the 14.5 default, and three of them
            settle the measurement (12 s > 10 s)."""

            def stream(self, text, voice_id, settings):
                self.requests.append((text, voice_id))
                yield _chunk(np.full(4 * SAMPLE_RATE, 0.25, dtype=np.float32))

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository, settings, flat = self._library(root)
            # Over live pipes, so the estimate is asked AFTER the reading
            # has been heard - a batch answers the quick request first.
            request_read, request_write = os.pipe()
            reply_read, reply_write = os.pipe()
            reader = os.fdopen(request_read, "r")
            writer = os.fdopen(reply_write, "w")
            requests = os.fdopen(request_write, "w")
            replies = os.fdopen(reply_read, "r")
            self.addCleanup(_close_streams, requests, reader, writer, replies)
            server = threading.Thread(
                target=serve, args=(reader, writer, SlowVoice()),
                kwargs={"repository": repository, "settings_path": settings},
                daemon=True,
            )
            server.start()
            try:
                _say(requests, {"id": 3, "method": "read.book",
                                "params": {"book_id": BOOK_ID, "voice_id": "adam",
                                           "rate": 1.0, "chapters": 1}})
                reading = _until(replies, lambda m: m.get("id") == 3 and "ok" in m)
                frames = [m for m in reading if m.get("event") == "chunk"]
                heard = sum(len(base64.b64decode(f["pcm"])) // 4 for f in frames) / SAMPLE_RATE
                self.assertGreater(heard, 12, "three paragraphs of four seconds")

                _say(requests, {"id": 4, "method": "estimate",
                                "params": {"book_id": BOOK_ID, "voice_id": "adam",
                                           "segment_id": flat[3].id, "chapters": None,
                                           "rate": 1.0}})
                learned = _until(replies, lambda m: m.get("id") == 4)[-1]["result"]
                # What one paragraph actually took, pauses included, is what
                # the next paragraph is forecast at - within a second - and
                # nothing like the default's 10 s.
                self.assertAlmostEqual(learned["remaining_s"], heard / 3, delta=1.0)

                _say(requests, {"id": 5, "method": "estimate",
                                "params": {"book_id": BOOK_ID, "voice_id": "eve",
                                           "segment_id": flat[3].id, "chapters": None,
                                           "rate": 1.0}})
                other = _until(replies, lambda m: m.get("id") == 5)[-1]["result"]
                # Another voice has taught nothing yet: the default.
                self.assertEqual(other["remaining_s"], 10)
            finally:
                requests.close()
                server.join(timeout=5)
                replies.close()


class FlowControlReceipts(unittest.TestCase):
    """F1 of the 05/09 product audit, the engine's half.

    The shell's audio queue is bounded, and while the player is paused it
    drains nothing. An engine that kept writing frames filled that queue,
    the shell's reader blocked on it, and every reply - `model.status`, the
    voice list, a config save - sat behind the audio in the same stdout
    until the 30 s timeout. To the person: pause, then the app hangs.

    So the shell asks for a `window`, and the engine writes no more frames
    than it has been given room for. Waiting for room is not deafness: the
    quick requests are still answered from the wait. These tests are
    CAUSAL, not timed - a reply to a later request proves the earlier lines
    were processed, and the frame count at that moment is the claim.
    """

    SENTENCE_PROGRESS = False
    WINDOW = 2
    TEXT = "Câu một. Câu hai. Câu ba. Câu bốn."

    @contextlib.contextmanager
    def _stalled(self):
        """A reading that has spent its window and is waiting for room."""
        with _live_server(FakeEngine(chunks_per_sentence=3)) as (requests, replies):
            _say(requests, {"id": 3, "method": "read",
                            "params": {"text": self.TEXT, "voice_id": "adam",
                                       "window": self.WINDOW,
                                       "sentence_progress": self.SENTENCE_PROGRESS}})
            seen: list[dict] = []
            while _frames(seen) < self.WINDOW:
                seen.extend(_until(replies, lambda m: True))
            yield requests, replies, seen

    def test_a_spent_window_still_answers_quick_requests(self) -> None:
        with self._stalled() as (requests, replies, seen):
            _say(requests, {"id": 4, "method": "ping"})
            more = _until(replies, lambda m: m.get("id") == 4)
            self.assertTrue(more[-1]["ok"])
            # The ping was answered, so stdin was being read - and not one
            # frame beyond the window went out while it was.
            self.assertEqual(_frames(seen) + _frames(more), self.WINDOW)

    def test_one_credit_releases_one_frame(self) -> None:
        with self._stalled() as (requests, replies, seen):
            _say(requests, {"method": "audio.credit", "params": {"id": 3, "frames": 1}})
            _say(requests, {"id": 5, "method": "ping"})
            first = _until(replies, lambda m: m.get("id") == 5)
            # The credit and the ping can be absorbed in the same poll, in
            # which case the ping is answered BEFORE the frame the credit
            # buys goes out. A second ping closes that window: by its reply
            # the credit has been spent, and spent exactly once.
            _say(requests, {"id": 6, "method": "ping"})
            second = _until(replies, lambda m: m.get("id") == 6)
            self.assertEqual(_frames(first) + _frames(second), 1)
            # No reply to the credit itself.
            self.assertEqual([m for m in first + second if m.get("id") is None], [])

    def test_a_credit_for_another_reading_buys_nothing(self) -> None:
        with self._stalled() as (requests, replies, seen):
            _say(requests, {"method": "audio.credit", "params": {"id": 99, "frames": 5}})
            _say(requests, {"id": 6, "method": "ping"})
            more = _until(replies, lambda m: m.get("id") == 6)
            self.assertEqual(_frames(more), 0)

    def test_a_stop_while_waiting_for_room_ends_the_reading(self) -> None:
        with self._stalled() as (requests, replies, seen):
            _say(requests, {"id": 7, "method": "stop"})
            more = _until(replies, lambda m: m.get("id") == 3 and "ok" in m)
            stop = next(m for m in more if m.get("id") == 7)
            self.assertTrue(stop["result"]["stopped"])
            self.assertTrue(more[-1]["result"]["stopped"])
            self.assertEqual(_frames(more), 0)

    def test_quick_requests_while_stalled_answer_within_the_budget(self) -> None:
        """Q2 of the goal contract (owner, 05/09): a request sent while the
        player is paused answers in under 500 ms at p95. Before the window,
        it answered when the reading ended - or never."""
        with self._stalled() as (requests, replies, seen):
            latencies = []
            for n in range(20):
                began = time.monotonic()
                _say(requests, {"id": 100 + n, "method": "ping"})
                _until(replies, lambda m, n=n: m.get("id") == 100 + n)
                latencies.append(time.monotonic() - began)
            latencies.sort()
            p95 = latencies[int(len(latencies) * 0.95) - 1]
            self.assertLess(p95, 0.5, f"p95 {p95 * 1000:.0f} ms; all {[round(l * 1000) for l in latencies]}")

    def test_closing_stdin_releases_the_window(self) -> None:
        """A batch caller writes one read and closes: it must still get the
        whole reading, credits or not."""
        with self._stalled() as (requests, replies, seen):
            requests.close()
            more = _until(replies, lambda m: m.get("id") == 3 and "ok" in m)
            self.assertFalse(more[-1]["result"]["stopped"])
            self.assertGreater(_frames(seen) + _frames(more), self.WINDOW)



class SentenceFlowControlReceipts(FlowControlReceipts):
    # RE-PLAY-023: the menu's extra frames preserve the same bounded protocol.
    SENTENCE_PROGRESS = True

class SpokenCueTests(unittest.TestCase):
    """The two sentences the voice says that are not in the book.

    They are indexed by the language being READ, so a language the app can
    read in but a cue has no line for is a `KeyError` in the middle of a
    reading. Their English used to be checked by accident - the Qt shell's
    translation table happened to carry a copy - and that shell is gone, so
    the guard has to be here, where the sentences live.
    """

    def test_every_spoken_cue_has_a_line_in_every_language_the_app_reads(self) -> None:
        from vieneu_reader.domain.prosody import SPEECH_LANGUAGES
        from vieneu_reader.headless.server import FIGURE_CUE, NOTE_CUE

        for name, cue, placeholder in (
            ("FIGURE_CUE", FIGURE_CUE, "{number}"),
            ("NOTE_CUE", NOTE_CUE, "{text}"),
        ):
            with self.subTest(cue=name):
                self.assertEqual(sorted(cue), sorted(SPEECH_LANGUAGES))
                for language, sentence in cue.items():
                    # A translation that dropped the slot reads the cue and
                    # then says nothing about what it was cueing.
                    self.assertIn(
                        placeholder,
                        sentence,
                        f"{name}[{language!r}] no longer carries {placeholder}",
                    )


class DivisionReadingTests(unittest.TestCase):
    """Where a reading marks a new part or chapter (HIG 5.1, 24/09), checked
    by WHERE the chime falls - the passage each one opens - not by how many.
    Before: a book of 3 chapters in 2 parts chimed 8 times, at front-matter
    pages and at a converter's file split; a one-file book never chimed; a
    PDF without bookmarks chimed mid-sentence at every page."""

    def _read(self, make_book, *, chime="marimba", start_text=None):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from vieneu_reader.config import AppPaths
        from vieneu_reader.importers.service import LibraryService
        from vieneu_reader.storage.repository import LibraryRepository

        with TemporaryDirectory() as directory:
            root = Path(directory)
            repository = LibraryRepository(root / "reader.sqlite3")
            self.addCleanup(repository.close)
            service = LibraryService(AppPaths.create(root / "app"), repository)
            stored = service.import_book(make_book(root)).book
            settings = root / "settings.json"
            settings.write_text(json.dumps({"chapter_chime": chime}), encoding="utf-8")
            engine = FakeEngine(chunks_per_sentence=1)
            params = {"book_id": stored.id, "voice_id": "adam", "rate": 1.0}
            if start_text is not None:
                # "Read from here" on the passage with these words.
                params["segment_id"] = next(
                    s.id for c in stored.chapters for s in c.segments if s.text == start_text
                )
            replies = run_server(
                [{"id": 1, "method": "read.book", "params": params}],
                engine, repository=repository, service=service, settings_path=settings,
            )
        texts = {s.id: s.text for c in stored.chapters for s in c.segments}
        return replies, texts, engine

    @staticmethod
    def _opened_by_chime(replies, texts):
        opened, pending = [], False
        for message in replies:
            if message.get("event") == "chunk" and not message["from_voice"]:
                pcm = np.frombuffer(base64.b64decode(message["pcm"]), dtype=np.float32)
                if np.abs(pcm).max() > 0:
                    pending = True
            elif message.get("event") == "position" and pending:
                opened.append(texts[message["segment_id"]])
                pending = False
        return opened

    @staticmethod
    def _sounds_before(replies, texts):
        """{passage: the sound played just before it} - the chime or the
        part's own sound, joined from the half-second frames it is sent in."""
        sounds, pending = {}, []
        for message in replies:
            if message.get("event") == "chunk" and not message["from_voice"]:
                pcm = np.frombuffer(base64.b64decode(message["pcm"]), dtype=np.float32)
                if np.abs(pcm).max() > 0:
                    pending.append(pcm)
            elif message.get("event") == "position" and pending:
                sounds[texts[message["segment_id"]]] = np.concatenate(pending)
                pending = []
        return sounds

    @staticmethod
    def _rests(replies):
        return [
            np.frombuffer(base64.b64decode(m["pcm"]), dtype=np.float32).size
            for m in replies
            if m.get("event") == "chunk" and not m["from_voice"]
            and np.abs(np.frombuffer(base64.b64decode(m["pcm"]), dtype=np.float32)).max() == 0
        ]

    def test_the_chimes_fall_where_the_contents_opens_a_part_or_a_chapter(self) -> None:
        from tests.importers.epub_fixture import (
            DIVISIONS_NAV, DIVISIONS_PAGES, DIVISIONS_SPINE, make_structured_epub,
        )

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="divisions.epub", pages=DIVISIONS_PAGES, spine=DIVISIONS_SPINE, nav=DIVISIONS_NAV,
        ))
        # None between the front-matter pages, none at the file a converter
        # split off chapter 1, and one for a part and its first chapter.
        self.assertEqual(self._opened_by_chime(replies, texts), ["PHẦN MỘT", "Chương 2", "PHẦN HAI"])

    def test_the_printed_contents_page_is_passed_over(self) -> None:
        """HIG 5.1, 25/09: the page stays; the voice goes straight on."""
        from tests.importers.epub_fixture import (
            DIVISIONS_NAV, DIVISIONS_PAGES, DIVISIONS_SPINE, make_structured_epub,
        )

        replies, texts, engine = self._read(lambda root: make_structured_epub(
            root, name="divisions.epub", pages=DIVISIONS_PAGES, spine=DIVISIONS_SPINE, nav=DIVISIONS_NAV,
        ))
        # Its three lines are the only passages with these exact words: the
        # part page says "PHẦN MỘT", chapter 1 says "Chương 1" and "Bến sông".
        printed = {"Mục lục", "Phần Một: Những con đường", "Chương 1. Bến sông"}
        followed = [texts[m["segment_id"]] for m in replies if m.get("event") == "position"]
        self.assertFalse(printed & set(followed))
        self.assertFalse([t for t, _voice in engine.requests if "Mục lục" in t])
        # Straight from the copyright page's last line to the first part.
        at = followed.index("In lần thứ nhất.")
        self.assertEqual(followed[at + 1], "PHẦN MỘT")

    def test_reading_from_a_line_of_the_printed_contents_starts_after_it(self) -> None:
        from tests.importers.epub_fixture import (
            DIVISIONS_NAV, DIVISIONS_PAGES, DIVISIONS_SPINE, make_structured_epub,
        )

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="divisions.epub", pages=DIVISIONS_PAGES, spine=DIVISIONS_SPINE, nav=DIVISIONS_NAV,
        ), start_text="Chương 1. Bến sông")
        followed = [texts[m["segment_id"]] for m in replies if m.get("event") == "position"]
        # Not the top of the book, and not the line itself: the first
        # passage after it that the voice reads.
        self.assertEqual(followed[0], "PHẦN MỘT")

    def test_parts_and_chapters_open_long_and_first_level_sections_short(self) -> None:
        """HIG 5.1, 25/09 ("Chương dài, mục ngắn"): a part and a chapter open
        with the long sound, a first-level section with the short one; a
        section straight under its chapter's title is that chapter's
        arrival, and a subsection keeps the heading's rest."""
        from vieneu_reader.speech.chimes import load_chime, load_part_chime, load_section_chime
        from tests.importers.epub_fixture import (
            SECTIONS_NAV, SECTIONS_PAGES, SECTIONS_SPINE, make_structured_epub,
        )

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="sections.epub", pages=SECTIONS_PAGES, spine=SECTIONS_SPINE, nav=SECTIONS_NAV,
        ))
        sounds = self._sounds_before(replies, texts)
        long, short = load_part_chime("marimba"), load_section_chime("marimba")
        self.assertGreater(long.size, load_chime("marimba").size)
        self.assertLess(short.size, load_chime("marimba").size)
        self.assertEqual(sorted(sounds), ["1.2 Con đò", "2.1 Mùa nước nổi", "Chương 2", "PHẦN MỘT"])
        self.assertTrue(np.array_equal(sounds["PHẦN MỘT"], long))
        self.assertTrue(np.array_equal(sounds["Chương 2"], long))
        self.assertTrue(np.array_equal(sounds["1.2 Con đò"], short))
        self.assertTrue(np.array_equal(sounds["2.1 Mùa nước nổi"], short))
        # A section's sound sits in 400 ms of quiet on each side.
        self.assertEqual(self._rests(replies).count(SAMPLE_RATE * 400 // 1000), 4)

    def test_every_family_opens_a_section_with_its_own_short_sound(self) -> None:
        from vieneu_reader.speech.chimes import load_chime, load_section_chime
        from tests.importers.epub_fixture import (
            SECTIONS_NAV, SECTIONS_PAGES, SECTIONS_SPINE, make_structured_epub,
        )

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="sections.epub", pages=SECTIONS_PAGES, spine=SECTIONS_SPINE, nav=SECTIONS_NAV,
        ), chime="harp")
        sounds = self._sounds_before(replies, texts)
        # Harp has no longer sound: its chime opens a chapter, as before.
        self.assertTrue(np.array_equal(sounds["Chương 2"], load_chime("harp")))
        self.assertTrue(np.array_equal(sounds["1.2 Con đò"], load_section_chime("harp")))

    def test_with_the_chime_off_a_section_rests_like_a_heading(self) -> None:
        from tests.importers.epub_fixture import (
            SECTIONS_NAV, SECTIONS_PAGES, SECTIONS_SPINE, make_structured_epub,
        )

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="sections.epub", pages=SECTIONS_PAGES, spine=SECTIONS_SPINE, nav=SECTIONS_NAV,
        ), chime="off")
        self.assertEqual(self._sounds_before(replies, texts), {})
        self.assertNotIn(SAMPLE_RATE * 400 // 1000, self._rests(replies))

    def test_a_family_without_a_part_sound_opens_a_part_with_its_chime(self) -> None:
        from vieneu_reader.speech.chimes import load_chime, load_part_chime
        from tests.importers.epub_fixture import (
            DIVISIONS_NAV, DIVISIONS_PAGES, DIVISIONS_SPINE, make_structured_epub,
        )

        self.assertTrue(np.array_equal(load_part_chime("harp"), load_chime("harp")))
        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="divisions.epub", pages=DIVISIONS_PAGES, spine=DIVISIONS_SPINE, nav=DIVISIONS_NAV,
        ), chime="harp")
        sounds = self._sounds_before(replies, texts)
        self.assertTrue(np.array_equal(sounds["PHẦN MỘT"], load_chime("harp")))
        self.assertTrue(np.array_equal(sounds["Chương 2"], load_chime("harp")))

    def test_a_book_in_one_file_chimes_at_its_chapters(self) -> None:
        from tests.importers.epub_fixture import ONE_FILE_NAV, ONE_FILE_PAGES, make_structured_epub

        replies, texts, _engine = self._read(lambda root: make_structured_epub(
            root, name="one-file.epub", pages=ONE_FILE_PAGES, spine=("book",), nav=ONE_FILE_NAV,
        ))
        self.assertEqual(
            self._opened_by_chime(replies, texts),
            ["Chương 2. Mùa nước nổi", "Chương 3. Lên núi"],
        )

    def test_a_scene_break_is_a_silence_the_voice_never_hears_about(self) -> None:
        from vieneu_reader.domain.prosody import SCENE_PAUSE_MS
        from tests.importers.epub_fixture import (
            DIVISIONS_NAV, DIVISIONS_PAGES, DIVISIONS_SPINE, make_structured_epub,
        )

        replies, _texts, engine = self._read(lambda root: make_structured_epub(
            root, name="divisions.epub", pages=DIVISIONS_PAGES, spine=DIVISIONS_SPINE, nav=DIVISIONS_NAV,
        ))
        said = [text.strip() for text, _voice in engine.requests]
        self.assertTrue(said)
        for mark in ("* * *", "-o0o-", ""):
            self.assertNotIn(mark, said)
        # "* * *" in chapter 1 and the `<hr/>` in chapter 2 (the "-o0o-" at
        # the end of the split file gives way to the next chapter's chime).
        self.assertEqual(self._rests(replies).count(SAMPLE_RATE * SCENE_PAUSE_MS // 1000), 2)

    def test_a_pdf_without_bookmarks_reads_on_across_its_pages(self) -> None:
        from tests.importers.pdf_fixture import make_pdf

        replies, texts, _engine = self._read(lambda root: make_pdf(
            root / "khong-bookmark.pdf",
            pages=(
                ((50, 720, "Ong lao cheo thuyen va khong noi"),),
                ((50, 720, "mot loi nao suot quang duong."),),
                ((50, 720, "Ben song vang nguoi."),),
            ),
        ))
        self.assertEqual(self._opened_by_chime(replies, texts), [])
        # The sentence that runs over the first page break gets no rest at
        # all; the one that ended at the second gets a paragraph's.
        rests_before = []
        silence = 0
        for message in replies:
            if message.get("event") == "chunk":
                pcm = np.frombuffer(base64.b64decode(message["pcm"]), dtype=np.float32)
                silence = silence + pcm.size if not message["from_voice"] else 0
            elif message.get("event") == "position":
                rests_before.append(silence)
                silence = 0
        from vieneu_reader.domain.prosody import BLOCK_PAUSE_MS
        self.assertEqual(rests_before, [0, 0, SAMPLE_RATE * BLOCK_PAUSE_MS // 1000])
