"""Every Vietnamese sentence the engine can say must have an English one.

The table used to live in the Qt shell (`ui/i18n.py`) and this guard imported
it. That shell is being removed, and `app/src/i18n.ts` — the shell that
actually ships — is where the two tables now live. So the oracle is read from
there: by regex, because a Python test cannot import TypeScript. Same shape as
the tab-name guard and `test_shell_fault_codes.py`.

Membership is a containment check on the JSON form of the sentence. Both sides
escape the same way (`\\"` inside a string, no `\\u` for Vietnamese), so a
quoted literal matches a whole table entry and nothing smaller.
"""

from __future__ import annotations

import ast
import json
import re
import unicodedata
import unittest
from pathlib import Path

import vieneu_reader
from vieneu_reader.provenance import REQUIRED_NOTICE


PACKAGE_ROOT = Path(vieneu_reader.__file__).resolve().parent
SHELL_I18N = Path(__file__).resolve().parents[1] / "app" / "src" / "i18n.ts"

_SHELL = SHELL_I18N.read_text(encoding="utf-8")


def _region(start: str, end: str) -> str:
    """The source between two declarations, so a match means a table entry.

    A rename on the shell side lands here rather than three tests later with
    an empty table and nothing to report.
    """

    if start not in _SHELL or end not in _SHELL:
        raise AssertionError(
            f"{SHELL_I18N.name} no longer declares {start!r}..{end!r}; this "
            "guard reads the shipping tables by name and has just lost one"
        )
    opened = _SHELL.index(start)
    closed = _SHELL.index(end, opened)
    return _SHELL[opened:closed]


# The static interface table and the engine-sentence table, as source text.
TEXT_REGION = _region("export const TEXT = {", "export type TextKey")
RUNTIME_REGION = _region("const RUNTIME_EN", "const RUNTIME_PATTERNS")
PATTERN_REGION = _region("const RUNTIME_PATTERNS", "const ENGINE_REFUSAL")

# `new RegExp("...")` — the first argument, still JSON-escaped, so `json.loads`
# gives back the pattern source Python can compile.
_TS_STRING = r'"(?:[^"\\]|\\.)*"'
RUNTIME_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(json.loads(literal))
    for literal in re.findall(rf"new RegExp\(({_TS_STRING})", PATTERN_REGION)
)

# An f-string piece is translated as part of the whole message, so a piece of a
# known pattern is already covered. These unescaped sources are only ever used
# for that literal containment check; they are never compiled again.
PATTERN_LITERALS: tuple[str, ...] = tuple(
    pattern.pattern.replace("\\", "") for pattern in RUNTIME_PATTERNS
)


def _is_a_table_entry(text: str, region: str) -> bool:
    return json.dumps(text, ensure_ascii=False) in region


PACKAGE_ROOT = Path(vieneu_reader.__file__).resolve().parent

# The two base letters and the tone marks that make a string Vietnamese.
VIETNAMESE_LETTERS = "đĐăĂâÂêÊôÔơƠưƯ"

# Vietnamese that is correct as it is: the product name, the legally fixed
# notice, the label of the Vietnamese option itself, and the sentences the
# Vietnamese voice speaks instead of the interface showing them.
UNTRANSLATED_BY_DESIGN: frozenset[tuple[str, str]] = frozenset(
    {
        ("identity.py", "ReadEase — Thư Âm"),
        ("provenance.py", "ReadEase — Thư Âm"),
        ("provenance.py", REQUIRED_NOTICE),
        # Same class: the two sentences the voice SAYS between sentences of
        # the book, in the language of the book. They carry their English on
        # the next line of the same dict, and
        # `tests/headless/test_server.py::SpokenCueTests` checks that every
        # language the app reads in has a line - which is more than a table
        # lookup ever checked about them.
        ("headless/utterances.py", "Xem hình {number}."),
        ("headless/utterances.py", "Nói thêm, {text}"),
        # The words a contents line opens with when it names a chapter or a
        # part, and the one word of a Vietnamese number that is not a digit
        # of its own ("hai MƯƠI mốt") - the same matcher as the contents
        # column's (`app/src/ui/contents.ts`), reading book titles to decide
        # where the voice marks a division (HIG 5.1). Never shown.
        ("domain/divisions.py", r"^(chương|chapter|phần|part|quyển)\s+(.+)$"),
        ("domain/divisions.py", "mươi"),
        # Same class (RE-LIB-011): the chapter-line matcher for plain text and
        # the Word heading-style matcher - data for a matcher, never shown.
        ("importers/text.py", r"^(?:chương|chuong|phần|phan|chapter|part|hồi|quyển)\s+"),
        ("importers/text.py", r"^(?i:chương|chuong|phần|phan|chapter|part|hồi|quyển)\s+(?:\d+|(?i:[ivxlcdm]+))\s+(\w)[^.!?…]{0,60}$"),
        ("importers/text.py", r"(?:\d+|[ivxlcdm]+|thứ\s+\w+|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười(?:\s+\w+)?"
                              r"|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|[a-z]+teen|twenty(?:-\w+)?)"),
        ("importers/text.py", r"^(?:heading|tieude|titre|überschrift|ueberschrift)\s*([12])$|^title$"),
        ("domain/divisions.py", "chương"),
        # Abbreviations the sentence splitter matches against. They are data
        # for a matcher, never text anyone reads, so there is nothing to
        # translate; an English build must still not split "ĐH. Bách Khoa".
        ("domain/prosody.py", "đh"),
        # Same class: the conjunctions and reference nouns the enumerator
        # rule matches ("hoặc (b)", "mục (b)") are matcher data for
        # Vietnamese book text, not words the app says to anyone.
        (
            "domain/prosody.py",
            r"\s*(?:,\s*)?\b(hoặc|hay|và|rồi|cũng như)\s+\(([a-z])\)",
        ),
        (
            "domain/prosody.py",
            r"\b(mục|điểm|phần|khoản|ý|câu|trường hợp|phương án|lựa chọn)\s+\(([a-z])\)",
        ),
        ("domain/prosody.py", "cđ"),
        # The Vietnamese alphabet itself, used to recognise which language a
        # book is written in. An alphabet has no translation - the English
        # build needs these exact letters to tell a Vietnamese book from an
        # English one, which is what keeps the Vietnamese model away from
        # English text.
        ("domain/language.py", "ăâđêôơưĂÂĐÊÔƠƯ"),
        # The English voices' labels are written in the shape the Vietnamese
        # catalogue uses ("Heart — Nữ · Mỹ"), and the shell says each field
        # in the interface language through the same word table it uses for
        # the Vietnamese ones (`voiceDescriptionShown`); "Mỹ" is in that
        # table, and `voiceShortlist.test.ts` pins it.
        ("speech/kokoro.py", "Mỹ"),
        # The VoxCPM2 voices: each name is a person's name and stays as it
        # is; each character is said in the interface language through the
        # same word table (`voiceDescriptionShown`, voices.trait_*); the
        # reference text is what the voice's clip says, sent to the model
        # and never shown.
        *(("speech/voxcpm/voices.py", word) for word in (
            "Bảo Lâm",
            "Ông Khang",
            "Hoàng Nam",
            "Khải Minh",
            "Tấn Lộc",
            "Minh Khôi",
            "Thu Hà",
            "Bà Lan",
            "Thanh Vân",
            "Ngọc Trâm",
            "Hoài Thương",
            "Diễm My",
            "Hạ Vy",
            "Trầm ấm, chậm rãi",
            "Ông cụ kể chuyện",
            "Phát thanh viên",
            "Trầm, bí ẩn",
            "Trẻ, trầm tĩnh",
            "Giọng miền Nam",
            "Trẻ, hài hước",
            "Ấm áp, dịu dàng",
            "Bà kể chuyện",
            "Trẻ, dịu dàng",
            "Trẻ, vui tươi",
            "Xin chào, tôi sẽ đọc sách cho bạn nghe hôm nay, chậm rãi và rõ ràng từng chữ.",
        )),
        # RE-VOICE-018: what the VoxCPM2 voice is sent in place of a number -
        # spoken words, the cue words a Vietnamese date is read by, and the
        # span matcher (its unit class holds "đ"). Never shown.
        ("speech/voxcpm/numbers.py",
         r"(?P<sign>\$\s?)?"
         r"(?P<number>[0-9]+(?:[.,:/][0-9]+)*(?:h(?:[0-9]{2})?(?![^\W\d_]))?)"
         r"(?P<tail>%|[a-zđ]{1,3}[23²³]?(?![^\W\d_]))?"),
        *(("speech/voxcpm/numbers.py", word) for word in (
            "hôm", "ngày", "tháng", "đến", " đô la", " phần trăm",
        )),
        # The division words a Roman numeral can stand behind. Matcher data
        # for Vietnamese book text, like the two rules above - an English
        # build reading a Vietnamese book still has to know that "Phần II"
        # is a number.
        *(("domain/prosody.py", cue) for cue in (
            "chương", "quyển", "tập", "mục", "hồi", "kỳ", "phụ lục",
        )),
        # What the voice SAYS in place of a web address, in the language of
        # the book it is reading. Not shown anywhere; there is no screen to
        # translate it on.
        ("domain/prosody.py", "đường dẫn"),
        ("domain/prosody.py", "địa chỉ"),
        ("domain/prosody.py", "địa chỉ "),
        ("domain/prosody.py", " chấm "),
        # Abbreviations the voice SDK leaves half-read, written out for the
        # Vietnamese voice only (RE-PLAY-018). Spoken, never shown.
        ("domain/prosody.py", "Thạc sĩ"),
        ("domain/prosody.py", "Thành phố"),
        ("domain/prosody.py", r"quý \1 năm \2"),
        ("domain/prosody.py", "ô kê"),
        # Everyday forms the SDK misread, written as it reads them right
        # (RE-PLAY-028). Spoken, never shown.
        ("domain/prosody.py", r"\$\s?(\d+(?:[.,]\d+)*(?:\s*(?:nghìn|triệu|tỷ))?)"),
        ("domain/prosody.py", r"(\d+(?:[.,]\d+)*(?:\s*(?:nghìn|triệu|tỷ))?)\s*USD\b"),
        ("domain/prosody.py", " đến "),
        ("domain/prosody.py", r"thứ \1"),
        ("domain/prosody.py", "chủ nhật"),
        ("domain/prosody.py", r"\1 đến "),
        ("domain/prosody.py", r"\1 đô la"),
        ("domain/prosody.py", r"\1 đô la Mỹ"),
        ("domain/prosody.py", "Nhà xuất bản"),
        ("domain/prosody.py", "Sách đã dẫn"),
        ("domain/prosody.py", "Tài liệu đã dẫn"),
        ("domain/prosody.py", "Hà Nội:"),
        ("domain/prosody.py", r"(?<![\w])(Nxb|nxb|Sđd|sđd|Tlđd|tlđd)(?:\.(?=\s+\w|[,;:]))?(?![\w])"),
        ("domain/prosody.py", "sđd"),
        ("domain/prosody.py", "tlđd"),
        # The default voice's id (RE-VOICE-009): a name, the same in every
        # language, as the voice catalogue shows it.
        ("playback/preferences.py", "Đức Trí"),
        # The footnote-shape matchers (16/09): the openers and publisher
        # words that make a note a bibliographic reference rather than words
        # ("Sđd., tr. 45", "NXB Trẻ, 2015"). Matcher data for book text,
        # never shown; an English build reading a Vietnamese document still
        # has to know "Sđd." is a reference and not a remark.
        (
            "domain/prosody.py",
            r"^\s*(?:sđd|s\.đ\.d|nt\b|ntr\b|ibid|id\.|op\.\s*cit|loc\.\s*cit|xem thêm|see also|cf\.|xem\b)",
        ),
        (
            "domain/prosody.py",
            r"\b(?:nxb|nhà xuất bản|press|publishing|publishers|university|éditions|editions|verlag|"
            r"books|journal|tạp chí|vol\.|no\.|số\s+\d|tập\s+\d)\b",
        ),
        # The words that GOVERN a citation ("Theo (Nguyễn, 2019)"), so the
        # author is kept where dropping the whole parenthesis would leave
        # "Theo," with a hole after it; and the "và" that replaces the "&"
        # between two authors, said in the language of the governing word.
        # Matcher data and a spoken word, never shown.
        (
            "domain/prosody.py",
            r"(?P<governor>\b(?:theo|như|xem|according to|see|cf\.)\s+)?\s?\((?P<inside>[^()]{1,80})\)",
        ),
        ("domain/prosody.py", "và"),
        # The figure-label matcher: the words a Vietnamese (or English) book
        # opens a caption with - "Hình 1.1.", "Figure 3". Matcher data for
        # book text, never shown; an English build reading a Vietnamese book
        # still has to recognise "Hình 1.1" as the book's own label.
        (
            "domain/presentation.py",
            r"^\s*(hình|ảnh|minh họa|figure|fig\.?)\s*(\d+(?:[.\-–]\d+)*[a-z]?)(?!\w)",
        ),
        # The words a figure, table or section number follows ("Hình 2.8",
        # "Bảng 1.10"), so its parts are read as numbers and not as a
        # decimal. Matcher data for book text, never shown.
        (
            "domain/prosody.py",
            r"(?<![\w])(?P<label>hình|ảnh|bảng|biểu đồ|sơ đồ|minh họa|mục|chương|phần|phụ lục|ví dụ|"
            r"figure|fig\.|table|section|chapter|appendix|example|equation)"
            r"(?P<gap>\s+)(?P<number>\d{1,3}(?:\.\d{1,3})+)(?![\d.]\d|,\d)",
        ),
        # What the Vietnamese voice says for a symbol it has no word for
        # (audit 14/12): "~30" after none of these words is "khoảng 30",
        # "2x" "2 lần", "1920×1080" "nhân", "★★★★☆" "4 trên 5 sao", and a
        # full hour "9:00" "9 giờ". Spoken, never shown.
        *(("domain/prosody.py", word) for word in (
            "chừng", "cỡ", "gần", "tầm", "xấp xỉ", "độ", " lần", " nhân ",
            "{n} trên {total} sao", r"\1 giờ",
        )),
        # The content-pattern detectors: a translator's image annotation and
        # a prose reference to a numbered figure. Matcher data for book text.
        (
            "domain/content_patterns.py",
            r"^\s*(chú giải ảnh|mô tả ảnh|image description)\s*:",
        ),
        (
            "domain/content_patterns.py",
            r"\(\s*(?:xem\s+)?(?:hình|ảnh|minh họa|figure|fig\.?)\s*"
            r"(\d+(?:[.\-–]\d+)*[a-z]?)\s*\)",
        ),
    }
)


def is_vietnamese(text: str) -> bool:
    for character in text:
        if character in VIETNAMESE_LETTERS:
            return True
        decomposed = unicodedata.normalize("NFD", character)
        if len(decomposed) > 1 and decomposed[0].isascii() and decomposed[0].isalpha():
            return True
    return False


def has_english(text: str) -> bool:
    if _is_a_table_entry(text, RUNTIME_REGION) or _is_a_table_entry(text, TEXT_REGION):
        return True
    if any(pattern.fullmatch(text) for pattern in RUNTIME_PATTERNS):
        return True
    return any(text in literal for literal in PATTERN_LITERALS)


def docstring_nodes(tree: ast.Module) -> set[int]:
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    identifiers: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, documented) or not node.body:
            continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            identifiers.add(id(first.value))
    return identifiers


def vietnamese_constants() -> list[tuple[str, int, str]]:
    """Every Vietnamese string the package can put in front of a person."""

    constants: list[tuple[str, int, str]] = []
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        module = path.relative_to(PACKAGE_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        docstrings = docstring_nodes(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or id(node) in docstrings:
                continue
            if isinstance(node.value, str) and is_vietnamese(node.value):
                constants.append((module, node.lineno, node.value))
    return sorted(constants)


class TranslationCoverageTests(unittest.TestCase):
    def test_every_vietnamese_string_has_an_english_translation(self) -> None:
        missing = [
            f"{module}:{line} {value!r}"
            for module, line, value in vietnamese_constants()
            if (module, value) not in UNTRANSLATED_BY_DESIGN and not has_english(value)
        ]

        self.assertEqual(
            missing,
            [],
            "Vietnamese text can reach the interface with no English translation:\n"
            + "\n".join(missing),
        )

    def test_untranslated_allowlist_still_describes_the_source(self) -> None:
        present = {(module, value) for module, _line, value in vietnamese_constants()}

        self.assertEqual(UNTRANSLATED_BY_DESIGN - present, set())


class TheOracleWasFoundTests(unittest.TestCase):
    """A rename on the shell side would otherwise empty this file's teeth.

    Every check above passes trivially against an empty table: nothing is
    missing when nothing is expected. So the sizes are pinned first.
    """

    def test_the_shipping_tables_are_where_this_file_looks(self) -> None:
        self.assertGreater(len(RUNTIME_REGION), 5_000)
        self.assertGreater(len(TEXT_REGION), 5_000)
        self.assertGreater(len(RUNTIME_PATTERNS), 10)
        # A sentence known to be in each table, so a region that stops being
        # the table it is named after does not stay green.
        self.assertTrue(
            _is_a_table_entry(
                "PDF không có lớp văn bản; bản MVP chưa hỗ trợ OCR.", RUNTIME_REGION
            )
        )
        self.assertTrue(_is_a_table_entry("Thư viện", TEXT_REGION))


if __name__ == "__main__":
    unittest.main()
