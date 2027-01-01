"""RE-VOICE-018: the VoxCPM2 voices hear numbers as words, in the sentence's
language, and nothing else of the sentence changes.

The runtime has no text normaliser and no language parameter: handed "04" in
a Vietnamese sentence it was heard reading Chinese (owner, 14/11). Every row
below is checked on the text that actually reaches the runtime, through a
stand-in runtime on real pipes that records what it was asked to say.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from vieneu_reader.domain.prosody import speakable_text
from vieneu_reader.speech.cache import audio_cache_key
from vieneu_reader.speech.contracts import SynthesisSettings
from vieneu_reader.speech.voxcpm import engine as voxcpm
from vieneu_reader.speech.voxcpm import numbers, runtime

from tests.speech.test_voxcpm_engine import ReadyModel

# Speaks every sentence as a short tone and appends what it was asked to say
# to the log named by its last argument.
RECORDING_SERVER = textwrap.dedent("""
    import json, sys
    import numpy as np
    log = sys.argv[-1]
    print(json.dumps({"ready": True}), flush=True)
    for line in sys.stdin:
        request = json.loads(line)
        with open(log, "a", encoding="utf-8") as sink:
            sink.write(json.dumps(request["text"], ensure_ascii=False) + "\\n")
        np.full(4800, 0.1, dtype="<f4").tofile(request["out"])
        print(json.dumps({"ok": True}), flush=True)
""")

VOICE = "voxcpm:bao-lam"

# The diagnosis table (phase 0d), as (session language, input, text the
# runtime must receive). Two rows differ from the table, on purpose:
# "7:30" is read "bảy giờ ba mươi phút" - the Vietnamese normaliser's reading,
# complete and natural - and "0912345678" spells the expected text out.
TABLE = (
    ("vi", "Chương 04", "Chương bốn"),
    ("vi", "Năm 2026", "Năm hai nghìn không trăm hai mươi sáu"),
    ("vi", "năm 1945", "năm một nghìn chín trăm bốn mươi lăm"),
    ("vi", "3,5 triệu", "ba phẩy năm triệu"),
    ("vi", "0,5", "không phẩy năm"),
    ("vi", "1.000.000 đồng", "một triệu đồng"),
    ("vi", "ngày 14/11", "ngày mười bốn tháng mười một"),
    ("vi", "ngày 04/11/2026",
     "ngày bốn tháng mười một năm hai nghìn không trăm hai mươi sáu"),
    ("vi", "10%", "mười phần trăm"),
    ("vi", "lúc 7:30", "lúc bảy giờ ba mươi phút"),
    ("vi", "07h30", "bảy giờ ba mươi phút"),
    ("vi", "Gọi 0912345678", "Gọi không chín một hai ba bốn năm sáu bảy tám"),
    ("vi", "007", "không không bảy"),
    ("vi", "thứ 2, lần thứ 4", "thứ hai, lần thứ tư"),
    ("vi", "3/4", "ba phần tư"),
    ("en", "Chapter 04 of 12", "Chapter four of twelve"),
    ("en", "born in 1984", "born in nineteen eighty-four"),
    ("en", "3.5 million ; $3.50", "three point five million ; three dollars fifty"),
    ("en", "10%", "ten percent"),
    ("en", "1st, 4th", "first, fourth"),
    ("en", "7:30 pm", "seven thirty pm"),
)

# Forms a book really hands the voice: what `speakable_text` leaves behind
# ("7 30 pm", "20 đô la", "100m2") and digits glued to letters.
MORE = (
    ("en", "7 30 pm", "seven thirty pm"),
    ("en", "$1,250 and $0.75", "one thousand two hundred fifty dollars and seventy-five cents"),
    ("en", "$1", "one dollar"),
    ("en", "$3.5 million", "three point five million dollars"),
    ("en", "Room 101, 22nd floor", "Room one hundred one, twenty-second floor"),
    ("en", "7:05", "seven oh five"),
    ("en", "7:00", "seven o'clock"),
    ("en", "Bond 007", "Bond zero zero seven"),
    ("vi", "Giá 20 đô la", "Giá hai mươi đô la"),
    ("vi", "Giá $5", "Giá năm đô la"),
    ("vi", "Đường 3/2", "Đường ba tháng hai"),
    ("vi", "Hẹn 14/11", "Hẹn mười bốn tháng mười một"),
    ("vi", "Diện tích 100m2", "Diện tích một trăm mét vuông"),
    ("vi", "Giá 50.000đ", "Giá năm mươi nghìn đồng"),
    ("vi", "tháng 11/2026", "tháng mười một năm hai nghìn không trăm hai mươi sáu"),
    ("vi", "Chương 4.", "Chương bốn."),
)

# Glued and odd forms: whatever they become, no digit may reach the runtime.
GLUED = (
    "mp3", "v2.0", "COVID-19", "H2O", "3D", "5GB", "1984-1990", "4K", "x2",
    "Q3", "B2B", "0", "00", "05", "050", "0123", "12345678", "1,000",
    "4th", "A4b", "12ab", "3.5th", "$ 5", "€2", "2026-11-14", "-5",
    "h2o2", "A4b2", "x²", "100m²", "Chương ０４", "٤٥", "0912-345-678", "2-1",
)

# Phone numbers written in groups (finding 4): a run of digit groups whose
# first group starts with "0" and that holds 9 to 11 digits in all is read
# digit by digit, zero included, in either language.
PHONES = (
    ("vi", "Gọi 0912 345 678", "Gọi không chín một hai ba bốn năm sáu bảy tám"),
    ("vi", "090 123 4567", "không chín không một hai ba bốn năm sáu bảy"),
    ("vi", "Gọi 0912.345.678.", "Gọi không chín một hai ba bốn năm sáu bảy tám."),
    ("en", "Call 0912 345 678", "Call zero nine one two three four five six seven eight"),
    ("en", "090 123 4567", "zero nine zero one two three four five six seven"),
    ("en", "Call 0912.345.678.", "Call zero nine one two three four five six seven eight."),
)

# Amounts written with thousands groups stay amounts.
AMOUNTS = (
    ("vi", "1 000 000 đồng", "một triệu đồng"),
    ("vi", "1.000.000 đồng", "một triệu đồng"),
    ("vi", "Giá 12 500 000 đồng", "Giá mười hai triệu năm trăm nghìn đồng"),
    ("en", "1,000,000 people", "one million people"),
    ("en", "1 000 000 people", "one million people"),
    ("vi", "1 000 000 000 đồng", "một tỷ đồng"),
    ("vi", "1 050 000 000 đồng", "một tỷ không trăm năm mươi triệu đồng"),
    ("en", "3 000 000 000 people", "three billion people"),
)

# A hyphen or an en dash between two numbers or two clocks, and inside an
# ISO date (finding 5). Each input is checked both as written and as
# `speakable_text` hands it on, which is what really reaches the engine.
RANGES = (
    ("vi", "10-12", "mười đến mười hai"),
    ("vi", "2026-11-14", "ngày mười bốn tháng mười một năm hai nghìn không trăm hai mươi sáu"),
    ("vi", "trang 10–12", "trang mười đến mười hai"),
    ("en", "7:30-9:00", "seven thirty to nine o'clock"),
    ("en", "10-12", "ten to twelve"),
    ("en", "2026-11-14", "November fourteenth twenty twenty-six"),
    ("en", "pages 10–12", "pages ten to twelve"),
    ("en", "trang 10–12", "trang ten to twelve"),
)


class RecordingRuntime:
    """One stand-in runtime for a test class; `said()` is what it was asked."""

    def __init__(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        runtime = root / voxcpm.RUNTIME_DIRECTORY / voxcpm.RUNTIME_EXECUTABLE
        runtime.parent.mkdir(parents=True)
        runtime.write_text("#!/bin/sh\n")
        runtime.chmod(0o755)
        script = root / "recording_server.py"
        script.write_text(RECORDING_SERVER)
        self.log = root / "said.jsonl"
        self.log.touch()

        def spawn(argv):
            return subprocess.Popen(
                [sys.executable, str(script), *argv[1:], str(self.log)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
            )

        self.engine = voxcpm.VoxcpmSpeechEngine(
            root, model=ReadyModel(root / "weights"), process_factory=spawn, start_timeout=30,
        )

    def say(self, text: str, language: str | None) -> str:
        """What the runtime received for `text` read in `language`."""

        before = len(self.said())
        chunks = list(self.engine.stream(text, VOICE, SynthesisSettings(), language=language))
        assert chunks, "the stand-in runtime said nothing"
        said = self.said()
        assert len(said) == before + 1, said
        return said[-1]

    def said(self) -> list[str]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def close(self) -> None:
        self.engine._stop()
        self.folder.cleanup()


class NumbersReachTheRuntimeSpelledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # The recording runtime is side-loaded: it counts only without a pin.
        unpinned = mock.patch.multiple(runtime, URL="", SHA256="", BYTES=0, UNPACKED_BYTES=0)
        unpinned.start()
        cls.addClassCleanup(unpinned.stop)
        cls.runtime = RecordingRuntime()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.runtime.close()

    def test_RE_VOICE_018_every_row_of_the_table(self) -> None:
        for language, written, expected in TABLE:
            with self.subTest(language=language, written=written):
                self.assertEqual(self.runtime.say(written, language), expected)

    def test_RE_VOICE_018_forms_a_book_really_hands_the_voice(self) -> None:
        for language, written, expected in MORE:
            with self.subTest(language=language, written=written):
                self.assertEqual(self.runtime.say(written, language), expected)

    def test_RE_VOICE_018_no_digit_reaches_the_runtime(self) -> None:
        for language in ("vi", "en"):
            for written in GLUED + tuple(row[1] for row in TABLE + MORE):
                with self.subTest(language=language, written=written):
                    said = self.runtime.say(written, language)
                    self.assertFalse(any(character.isdigit() for character in said), said)
                    self.assertNotIn("<", said)

    def test_RE_VOICE_018_digits_glued_between_letters_are_spelled(self) -> None:
        self.assertEqual(self.runtime.say("h2o2", "vi"), "h hai o hai")
        self.assertEqual(self.runtime.say("A4b2", "vi"), "A bốn b hai")
        self.assertEqual(self.runtime.say("h2o2", "en"), "h two o two")

    def test_RE_VOICE_018_unicode_digits_are_read_as_numbers(self) -> None:
        self.assertEqual(self.runtime.say("Chương ０４", "vi"), "Chương bốn")
        self.assertEqual(self.runtime.say("Chương ٤", "vi"), "Chương bốn")
        self.assertEqual(self.runtime.say("Chapter ０４", "en"), "Chapter four")

    def test_RE_VOICE_018_grouped_phone_numbers_are_read_digit_by_digit(self) -> None:
        for language, written, expected in PHONES:
            with self.subTest(language=language, written=written):
                self.assertEqual(self.runtime.say(written, language), expected)

    def test_RE_VOICE_018_thousands_groups_stay_amounts(self) -> None:
        for language, written, expected in AMOUNTS:
            with self.subTest(language=language, written=written):
                self.assertEqual(self.runtime.say(written, language), expected)

    def test_RE_VOICE_018_a_dash_between_numbers_is_spoken(self) -> None:
        for language, written, expected in RANGES:
            for arriving in (written, speakable_text(written, language=language)):
                with self.subTest(language=language, written=written, arriving=arriving):
                    self.assertEqual(self.runtime.say(arriving, language), expected)
        # The reading step writes a full hour as "9 giờ"; a raw clock keeps its minutes.
        self.assertEqual(self.runtime.say("7:30-9:00", "vi"), "bảy giờ ba mươi phút đến chín giờ không phút")
        self.assertEqual(
            self.runtime.say(speakable_text("7:30-9:00", language="vi"), "vi"), "bảy giờ ba mươi phút đến chín giờ")
        # A word before the dash, a minus sign, a falling pair (a score) and
        # a code led by a letter are not ranges.
        self.assertEqual(self.runtime.say("COVID-19", "vi"), "COVID-mười chín")
        self.assertEqual(self.runtime.say("-5", "en"), "-five")
        self.assertEqual(self.runtime.say("tỉ số 2-1", "vi"), "tỉ số hai-một")
        self.assertEqual(self.runtime.say("Q1-2025", "en"), "Q one-twenty twenty-five")

    def test_RE_VOICE_018_glued_digits_keep_the_letters_as_written(self) -> None:
        self.assertEqual(self.runtime.say("COVID-19 và mp3", "vi"), "COVID-mười chín và mp ba")
        self.assertEqual(self.runtime.say("COVID-19 and mp3", "en"), "COVID-nineteen and mp three")

    def test_RE_VOICE_018_text_without_digits_is_byte_identical(self) -> None:
        for language in ("vi", "en", None):
            for written in (
                "Chương Bốn: “Người lạ” — đến từ Hà Nội?!",
                "He said: 'NASA, iPhone & Ph.D.' (sic) …",
                "Năm mươi năm sau.",
            ):
                with self.subTest(language=language, written=written):
                    self.assertEqual(self.runtime.say(written, language), written)

    def test_RE_VOICE_018_the_rest_of_the_sentence_is_kept_as_written(self) -> None:
        self.assertEqual(
            self.runtime.say("Hẹn Lan ngày 14/11 lúc 7:30, ở Quận 1!", "vi"),
            "Hẹn Lan ngày mười bốn tháng mười một lúc bảy giờ ba mươi phút, ở Quận một!",
        )

    def test_RE_VOICE_018_language_is_read_per_sentence_with_the_session_as_fallback(self) -> None:
        # A Vietnamese book: a short sentence says too little, so the
        # session's language decides; a long English one speaks for itself.
        self.assertEqual(
            self.runtime.say("Tôi đọc Chapter 4 hôm qua.", "vi"),
            "Tôi đọc Chapter bốn hôm qua.",
        )
        self.assertEqual(
            self.runtime.say("He was born in 1984 and paid 3 dollars.", "vi"),
            "He was born in nineteen eighty-four and paid three dollars.",
        )

    def test_RE_VOICE_018_no_language_given_falls_back_to_vietnamese(self) -> None:
        self.assertEqual(self.runtime.say("Chương 04", None), "Chương bốn")

    def test_RE_VOICE_018_a_speller_failure_is_logged_and_spells_digit_by_digit(self) -> None:
        with mock.patch.object(numbers, "spell_numbers", side_effect=RuntimeError("boom")), \
                mock.patch("sys.stderr", new_callable=io.StringIO) as log:
            self.assertEqual(self.runtime.say("Chương 04", "vi"), "Chương không bốn")
            self.assertEqual(self.runtime.say("Chapter ０４, 2-1.", "en"), "Chapter zero four, two-one.")
        self.assertIn("RuntimeError", log.getvalue())
        self.assertNotIn("Chương", log.getvalue())

    def test_RE_VOICE_018_without_sea_g2p_digits_are_still_spelled(self) -> None:
        with mock.patch.dict(sys.modules, {"sea_g2p": None}), \
                mock.patch.object(numbers, "_normaliser", None), \
                mock.patch("sys.stderr", new_callable=io.StringIO) as log:
            self.assertEqual(self.runtime.say("Chương 04", "vi"), "Chương không bốn")
        self.assertRegex(log.getvalue(), r"ImportError|ModuleNotFoundError")


class SpokenTextTests(unittest.TestCase):
    def test_RE_VOICE_018_spoken_text_is_what_stream_sends(self) -> None:
        self.assertEqual(voxcpm.spoken_text("Chương 04", "vi"), "Chương bốn")
        self.assertEqual(voxcpm.spoken_text("Chapter 4.", "en"), "Chapter four.")
        self.assertEqual(voxcpm.spoken_text("Chapter 4.", "vi"), "Chapter bốn.")

    def test_RE_VOICE_018_the_vietnamese_normaliser_is_made_once(self) -> None:
        numbers.spell_numbers("Chương 4", "vi")
        first = numbers._vietnamese_normaliser()
        numbers.spell_numbers("Năm 2026", "vi")
        self.assertIs(numbers._vietnamese_normaliser(), first)


class CacheIdentityTests(unittest.TestCase):
    def test_RE_VOICE_018_audio_made_from_digits_is_not_replayed(self) -> None:
        self.assertNotEqual(voxcpm.ENGINE_VERSION, "voxcpm2-mlx-1")
        settings = SynthesisSettings()
        before = audio_cache_key("Chương 04", VOICE, "voxcpm2-mlx-1", "r", settings, "headless-sentence-1")
        after = audio_cache_key("Chương 04", VOICE, voxcpm.ENGINE_VERSION, "r", settings, "headless-sentence-1")
        self.assertNotEqual(before, after)


if __name__ == "__main__":
    unittest.main()
