"""Structure-aware pauses and speech-text shaping for natural reading.

Every duration here is the silence ReadEase itself injects at a boundary,
on top of the roughly 250-400 ms the voice already leaves at the seams of
two synthesized clips. Injected silence rides through the playback
time-stretcher, so at faster reading rates every pause shortens with the
speech.
"""

from __future__ import annotations

import re
import unicodedata

from collections.abc import Mapping, Sequence

from vieneu_reader.domain.models import Segment, SegmentJoint
from vieneu_reader.domain.markdown import strip_strong

SENTENCE_ENDINGS = frozenset(".!?…")
_TRAILING_CLOSERS = frozenset("\"'”’»›)]}")
_BULLET_GLYPHS = frozenset("•◦▪●‣·*")

# A new chapter or part with the chime off (HIG 5.1). It was 1200 - only
# 200 more than the rest before any heading, so a new chapter sounded like
# a new section (tier 2, 25/09; provisional until the owner hears it).
CHAPTER_PAUSE_MS = 2000
LINE_PAUSE_MS = 250
# One sentence to the next inside a paragraph. The voice is asked to read each
# sentence on its own, which leaves about 250 ms at the seam by itself; this
# tops it up to something the ear reads as a full stop without turning it into
# a paragraph break. It was 100, and a full stop then came out no longer than
# a comma - 0.35 s against the model's own 0.50-0.65 when it reads a stop
# inside one run (audit 23/09, three voices); the owner chose 250 by ear
# (24/09). The English voice's seam is trimmed to the same ~250 ms
# (`kokoro.trim_edges`), so one number sets both.
SENTENCE_PAUSE_MS = 250
BLOCK_PAUSE_MS = 450
# A change of scene - "* * *", "-o0o-", a `<hr/>` - is a silence the ear
# can tell from a paragraph's (HIG 5.1, 24/09). Provisional: the owner hears
# it before it is settled.
SCENE_PAUSE_MS = 1600
# The chapter that stands right after its part's title: the part's chime
# already announced the arrival, so this one is a longer rest, not a second
# sound (HIG 5.1, 24/09). Provisional, like the scene rest.
PART_TO_CHAPTER_MS = 1500

# Pauses inside a segment are baked into the audio that gets cached, so the
# cache has to know which reading produced it. Deriving this from the pause
# itself means tuning the pause re-renders exactly what it invalidates.
READING_REVISION = f"sentences-{SENTENCE_PAUSE_MS}"

# A terminal mark, any closing quotes or brackets, then the gap before whatever
# comes next. Only a sentence's end is a cut: a colon and a dash used to be
# cuts too, and each piece then reached the Vietnamese SDK without a closing
# mark - which it FORCES to a full stop, so "Anh ấy nói:" was read as
# "anh ấy nói." with a falling voice and a sentence's pause (audit 23/09).
# Left in the sentence they are read as the commas the SDK turns them into;
# the one dash it drops, the attached one, is `speak_attached_dashes`' job.
_SENTENCE_BOUNDARY = re.compile(r"[.!?…]+[\"\'”’»›)\]}]*\s+")
_SENTENCE_OPENERS = frozenset("(\"'“‘«[-—–")
# Titles and initials end in a period and are followed by a capitalised name,
# which is exactly what a sentence boundary looks like.
_ABBREVIATIONS = frozenset(
    {
        "tp", "ts", "gs", "pgs", "ths", "th", "bs", "ks", "cn", "đh", "cđ",
        "vs", "vd", "tr", "st", "mr", "mrs", "ms", "dr", "prof", "no",
        # English references and months (audit 23/09): "on Jan. 5, 2024"
        # was cut in two in the middle of a date, "see pp. 12" after "pp.".
        # One list for both languages - none of these is a Vietnamese word.
        "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
        "oct", "nov", "dec", "pp", "vol", "vols", "ch", "chap", "fig", "figs",
        "eq", "eqs", "ed", "eds", "al", "cf", "eg", "ie", "jr", "sr",
    }
)

# A heading is READ differently, not only paused around (owner, 16/09:
# "đổi giọng điệu hoặc đọc to hơn một xíu các tiêu đề"). Neither local
# model takes a pitch or a tone, so the heading is set apart with what the
# pipe does control: a touch slower, a touch louder, and more air on both
# sides. Both are applied after the sentence cache, so the cached voice is
# the same audio either way.
HEADING_RATE = 0.92
HEADING_GAIN = 1.26  # +2 dB

# Two headings in a row are one name read in two breaths - "Chương 1",
# then its title - not two sections (tier 2, 25/09; provisional).
HEADING_PAIR_MS = 500

_AFTER_KIND_MS = {
    "heading": 850,
    "paragraph": BLOCK_PAUSE_MS,
    "list_item": 300,
    "quote": 550,
    "caption": BLOCK_PAUSE_MS,
    "preformatted": BLOCK_PAUSE_MS,
}
_BEFORE_KIND_MS = {
    "heading": 1000,
    "paragraph": 0,
    "list_item": 300,
    "quote": 550,
    "caption": 0,
    "preformatted": 0,
}


# Marks books put on a line of their own between scenes. A run of three or
# more ("* * *", "---", "• • •") or one of the ornaments that never stand
# for anything else. A lone dash or an ellipsis is a beat in a dialogue, not
# a change of scene, so neither is here.
_BREAK_GLYPHS = frozenset("*⁂❖✱✲✳✴✵✶✷✸✹✺✻✼✽✾❀❁❃❊❋✦✧◆◇♦•·°~＊#§¶─━—–-_=")
_BREAK_ALONE = frozenset("⁂❖§✽✾❀❁❃❊❋✦✧◆◇♦¶")
# "o0o", "-oOo-", "~o0o~": letters o and the digit 0, framed or not. It has
# to have the zero or mix the cases - "ooo" and "OOO" are words people write.
_BREAK_OOO = re.compile(r"[oO0]{3,7}")


def is_scene_break(text: str) -> bool:
    """A line that marks a change of scene and says nothing (HIG 5.1)."""

    marks = "".join(text.split())
    if not marks or len(marks) > 24:
        return False
    if all(character in _BREAK_GLYPHS for character in marks):
        return len(marks) >= 3 or any(character in _BREAK_ALONE for character in marks)
    core = marks.strip("".join(_BREAK_GLYPHS))
    if not _BREAK_OOO.fullmatch(core):
        return False
    return "0" in core or ("o" in core and "O" in core)


def final_punctuation(text: str) -> str:
    """Return the closing punctuation mark, looking through quote closers."""

    for character in reversed(text):
        if character in _TRAILING_CLOSERS or character.isspace():
            continue
        if character in SENTENCE_ENDINGS or character in ",;:":
            return character
        return ""
    return ""


def ends_sentence(text: str) -> bool:
    return final_punctuation(text) in SENTENCE_ENDINGS


def _split_pause_ms(previous_text: str) -> int:
    return SENTENCE_PAUSE_MS if ends_sentence(previous_text) else 0


def _opens_a_sentence(character: str) -> bool:
    return (
        character.isupper()
        or character.isdigit()
        or character in _SENTENCE_OPENERS
    )


def _is_abbreviation(text: str, mark_index: int) -> bool:
    cursor = mark_index
    while cursor > 0 and (text[cursor - 1].isalnum() or text[cursor - 1] == "."):
        cursor -= 1
    token = text[cursor:mark_index]
    letters = token.replace(".", "")
    if not letters:
        return False
    if len(letters) == 1 and letters.isalpha():
        # An initial, as in "T. P. Hồ Chí Minh".
        return True
    return letters.lower() in _ABBREVIATIONS


def _boundaries(text: str) -> list[int]:
    """Offsets where the voice should take a breath inside one paragraph."""

    cuts: set[int] = set()
    for match in _SENTENCE_BOUNDARY.finditer(text):
        following = match.end()
        if following >= len(text) or not _opens_a_sentence(text[following]):
            continue
        if _is_abbreviation(text, match.start()):
            continue
        cuts.add(following)
    return sorted(cuts)


def split_sentences(text: str) -> tuple[str, ...]:
    """Split one paragraph into the sentences the voice reads one at a time.

    Only a real full stop cuts: not "TS. Nguyễn Văn A", not "3.5", not "Jan.
    5". A colon or a dash stays inside its sentence, where the voice reads it
    as a comma - a pause with the voice still going on - instead of a falling
    full stop (HIG 5.1, 24/09).
    """

    parts: list[str] = []
    start = 0
    for cut in _boundaries(text):
        piece = text[start:cut].strip()
        if piece:
            parts.append(piece)
            start = cut
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    return tuple(parts)


def _block_pause_ms(current_kind: str, next_kind: str) -> int:
    if current_kind == "heading" and next_kind == "heading":
        return HEADING_PAIR_MS
    after = _AFTER_KIND_MS[current_kind]
    if current_kind == "list_item" and next_kind != "list_item":
        # Leaving a list closes a block, not just one more item.
        after = _AFTER_KIND_MS["paragraph"]
    return max(after, _BEFORE_KIND_MS[next_kind])


def pause_after_ms(
    current: Segment,
    next_segment: Segment | None,
    *,
    divisions: Mapping[str, str] | None = None,
) -> int:
    """Silence to add between one segment's audio and the next one's.

    `divisions` is the book's plan of what each seam opens
    (`domain.divisions.division_plan`, HIG 5.1). With it, a new FILE is only
    a new chapter when the plan says so; without it - the Qt coordinator -
    every new file is one, as it always was.
    """

    if next_segment is None:
        return 0
    if divisions is None:
        if next_segment.chapter_id != current.chapter_id:
            return CHAPTER_PAUSE_MS
    else:
        opens = divisions.get(next_segment.id)
        if opens == "part-chapter":
            return PART_TO_CHAPTER_MS
        if opens in ("part", "chapter"):
            return CHAPTER_PAUSE_MS
        if is_scene_break(next_segment.text):
            # The mark itself carries the whole rest.
            return 0
        if opens == "scene" or is_scene_break(current.text):
            return SCENE_PAUSE_MS
        if opens == "continue":
            # A sentence that runs over a PDF's page break goes on.
            return 0
    if next_segment.joint == "split":
        return _split_pause_ms(current.text)
    if next_segment.joint == "line":
        return LINE_PAUSE_MS
    return _block_pause_ms(current.kind, next_segment.kind)


def selection_pause_ms(previous_text: str, next_joint: SegmentJoint) -> int:
    """Silence between two parts of transient text (paste, selection)."""

    if next_joint == "split":
        return _split_pause_ms(previous_text)
    if next_joint == "line":
        return LINE_PAUSE_MS
    return BLOCK_PAUSE_MS


def _core_letters(token: str) -> str:
    return "".join(character for character in token if character.isalpha())


def _has_vowel(word: str) -> bool:
    decomposed = unicodedata.normalize("NFD", word.lower())
    return any(character in "aeiouy" for character in decomposed)


def _is_shouted(token: str) -> bool:
    letters = _core_letters(token)
    # A word with no vowel is an abbreviation - BBC, TP, HCM - and lowercasing
    # it would ask the voice to pronounce letters that are meant to be spelled.
    return len(letters) >= 2 and letters.isupper() and _has_vowel(letters)


# A Vietnamese syllable ends in a vowel or c, ch, m, n, ng, nh, p, t. In
# Vietnamese text, a two-letter capitals token that ends any other way - UX,
# UF - is an acronym, not a shouted word: lowered, "UX" was read as one
# syllable. Two letters only: "LOOK RIGHT" is still a shouted phrase.
_VI_FINAL_LETTERS = frozenset("aeiouycghmnpt")


def _is_kept_capital(token: str, vietnamese: bool = False) -> bool:
    """Capitals that stay capitals inside a shouted run: a lone letter ("Ý"
    in "LƯU Ý"), an abbreviation with no vowel (TP), an acronym (UX)."""

    letters = _core_letters(token)
    if not letters or not letters.isupper():
        return False
    if len(letters) == 1 or not _has_vowel(letters):
        return True
    return (
        vietnamese
        and len(letters) == 2
        and letters.isascii()
        and letters[-1].lower() not in _VI_FINAL_LETTERS
    )


def _starts_with_capital(token: str) -> bool:
    return any(character.isalpha() for character in token) and next(
        character for character in token if character.isalpha()
    ).isupper()


def unshout(text: str) -> str:
    """Lower the case of words written in capitals for emphasis.

    Set text and headings often arrive shouted - LOOK RIGHT, CHƯƠNG MỘT - and
    the voice reads capitals more slowly and less predictably than ordinary
    words. Only a run of at least two shouted words is touched, so a lone
    acronym in a normal sentence keeps its capitals; inside the run a lone
    letter, an abbreviation or an acronym ("LƯU Ý", "VỀ UX") keeps them too.

    A shouted run that opens the text and runs straight into a sentence is a
    box title the book set on a line of its own - "LƯU Ý · TỦ SÁCH KHỞI ĐẦU
    VỀ UX" over the note it heads, which a blockquote flattens into one
    block (owner, 14/12). It ends with a full stop, or the voice reads the
    title into the first word of the note with no rest at all.
    """

    tokens = text.split(" ")
    vietnamese = any(not character.isascii() and character.isalpha() for character in text)
    kept = [_is_kept_capital(token, vietnamese) for token in tokens]
    shouted = [_is_shouted(token) and not kept[index] for index, token in enumerate(tokens)]
    result = list(tokens)
    start = 0
    while start < len(tokens):
        if not (shouted[start] or kept[start]):
            start += 1
            continue
        end = start
        while end < len(tokens) and (shouted[end] or kept[end]):
            end += 1
        loud = sum(shouted[start:end])
        # In Vietnamese text, a run of short ASCII words is a row of
        # acronyms - "UX; UI; HCI", "AI ML" - not a shouted phrase; "LOOK
        # RIGHT" is still lowered.
        acronyms = vietnamese and all(
            _core_letters(token).isascii() and len(_core_letters(token)) <= 3
            for token in tokens[start:end]
        )
        if not acronyms and (loud >= 2 or (start == 0 and loud >= 1 and end - start >= 2)):
            for index in range(start, end):
                if shouted[index]:
                    result[index] = tokens[index].lower()
            if start == 0:
                # Ordinary prose still opens with a capital; a shouted heading
                # should end up looking like a sentence, not like a whisper.
                result[0] = _capitalise_first(result[0])
                if (
                    end < len(tokens)
                    and _starts_with_capital(tokens[end])
                    and result[end - 1][-1:].isalnum()
                ):
                    result[end - 1] += "."
        start = end
    return " ".join(result)


def _capitalise_first(token: str) -> str:
    for index, character in enumerate(token):
        if character.isalpha():
            return token[:index] + character.upper() + token[index + 1 :]
    return token


# "#1" is an ordinal in print ("Sự thật #1", "#2. Thế giới đã thay đổi") but
# the voice has no way to know that; it was handed the raw "#1" and read it
# however the model felt like. Spoken Vietnamese says "thứ nhất", and the
# words are irregular at exactly the places a naive "thứ " + digits gets wrong:
# 1 → nhất, 4 → tư, and inside compounds 1 → mốt, 4 → tư, 5 → lăm.
_ORDINAL_MARK = re.compile(r"(?<![\w#])#(\d{1,3})(?!\w)")
_UNITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")

# The language the VOICE is reading in, which is not the same question as the
# language of the interface. Everything below that turns writing into speech -
# a number, a Roman numeral, a web address - has to answer in the language
# being read, or an English book gets "Part hai" in the middle of a sentence.
# Vietnamese stays the default: it is what every existing caller means.
SPEECH_LANGUAGES = ("vi", "en")
DEFAULT_SPEECH_LANGUAGE = "vi"
_EN_UNITS = (
    "zero", "one", "two", "three", "four",
    "five", "six", "seven", "eight", "nine",
)
_EN_TEENS = (
    "ten", "eleven", "twelve", "thirteen", "fourteen",
    "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
)
_EN_TENS = (
    "", "", "twenty", "thirty", "forty",
    "fifty", "sixty", "seventy", "eighty", "ninety",
)


def speech_language(value: object) -> str:
    """The reading language named by `value`, or Vietnamese."""
    text = str(value or "").strip().lower()
    return text if text in SPEECH_LANGUAGES else DEFAULT_SPEECH_LANGUAGE


def _english_cardinal(number: int) -> str:
    if number < 1 or number > 99:
        return str(number)
    if number < 10:
        return _EN_UNITS[number]
    if number < 20:
        return _EN_TEENS[number - 10]
    tens, unit = divmod(number, 10)
    # Hyphenated the way English writes it; the voice reads the hyphen as the
    # single word it is.
    return _EN_TENS[tens] if unit == 0 else f"{_EN_TENS[tens]}-{_EN_UNITS[unit]}"


def ordinal_words(number: int) -> str:
    """'thứ nhất' … 'thứ chín mươi chín'; digits past that (the model reads them)."""
    if number < 1 or number > 99:
        return f"thứ {number}"
    if number == 1:
        return "thứ nhất"
    if number == 4:
        return "thứ tư"
    if number < 10:
        return f"thứ {_UNITS[number]}"
    tens, unit = divmod(number, 10)
    head = "mười" if tens == 1 else f"{_UNITS[tens]} mươi"
    if unit == 0:
        return f"thứ {head}"
    if unit == 1:
        tail = "một" if tens == 1 else "mốt"
    elif unit == 4:
        tail = "bốn" if tens == 1 else "tư"
    elif unit == 5:
        tail = "lăm"
    else:
        tail = _UNITS[unit]
    return f"thứ {head} {tail}"


def spell_ordinal_marks(
    text: str, language: str = DEFAULT_SPEECH_LANGUAGE
) -> str:
    """'#1' → 'thứ nhất' for the voice; the page keeps its '#1'.

    English print says the same thing with a different word: "#1" is read
    "number one", not an ordinal, so the English side is not a translation of
    the Vietnamese one.
    """
    if speech_language(language) == "en":
        return _ORDINAL_MARK.sub(
            lambda m: f"number {_english_cardinal(int(m.group(1)))}", text
        )
    return _ORDINAL_MARK.sub(lambda m: ordinal_words(int(m.group(1))), text)


# An em or en dash with a word on each side ("kể—99 xu", "mép đường—rất khó").
# The Vietnamese SDK turns a SPACED dash into a comma, and a pause, but drops
# an attached one outright: "kể chín mươi chín xu", straight through - the
# owner's own complaint on 02/09. A dash between two DIGITS is a range the SDK
# reads as "đến" and is left alone.
_ATTACHED_DASH = re.compile(r"(?<=\S)[—–](?=\S)")


def speak_attached_dashes(text: str) -> str:
    """'kể—99 xu' → 'kể, 99 xu' for the Vietnamese voice; '1975—1980' stays."""

    def comma(match: re.Match[str]) -> str:
        before, after = text[match.start() - 1], text[match.end()]
        return match.group(0) if before.isdigit() and after.isdigit() else ", "

    return _ATTACHED_DASH.sub(comma, text)


# Step and breadcrumb separators: "Khám phá > Xác định > Hình thành ý tưởng",
# "Lên kế hoạch → Làm → Kiểm tra", "Trang chủ | Tin tức". Measured on sea-g2p
# 0.9.1 (14/12): ">" came out "lớn hơn" at every step, "A -> B" "a sang bê",
# and "»", "|", "•", "➜", "▸", "⟶" were dropped with no pause at all, so the
# steps ran together; "·" was read "nhân". Kokoro's G2P drops all of them,
# and reads "5 > 3" as "five three".
#
# Between words, a ">" or an arrow is a step forward and is read "tới" ("to"
# in English), the owner's own reading (14/12): "khám phá tới xác định tới
# hình thành ý tưởng". A list separator ("|", "•", "·", a spaced "/") is
# read as a comma, the short rest a reader gives a list. A ">" with a number
# or a one-letter variable beside it ("5 > 3", "x > y", "giá > 100 nghìn")
# is a comparison and is left to the SDK, which says "lớn hơn"; English says
# "greater than" in `speak_english_forms`.
_STEP_ARROW = r"-{1,2}>|={1,2}>|[→⟶⟹➔➜➝➞➡⮕⇨⇾▸▶►]"
_STEP_SEPARATOR = re.compile(
    rf"(?P<arrow>\s*(?:{_STEP_ARROW})\s*|\s+[»›]\s+)"
    # Not the ">" of ">=", "<>", "->" or "=>": those are comparisons or arrows.
    r"|(?P<gt>\s*(?<![-=<>])>{1,2}(?![=>])\s*)"
    # Only as spaced separators: "«Chào»", "km/h", "a|b" and the middle dot
    # of "kg·m" stay what they are.
    r"|(?P<list>\s+[|•·/]\s+)"
)
_STEP_WORDS = {"vi": "tới", "en": "to"}
_STEP_WORD = re.compile(r"[^\W\d_]{2,}")
_STEP_EDGE = "\"'“”‘’«»()[]{}*_"


def _side_token(side: str, *, last: bool) -> str:
    tokens = side.split()
    if not tokens:
        return ""
    return (tokens[-1] if last else tokens[0]).strip(_STEP_EDGE)


def _is_word(token: str) -> bool:
    """A word of two letters or more: not "5", not "x", not "100"."""

    return bool(token) and not any(c.isdigit() for c in token) and bool(
        _STEP_WORD.search(token)
    )


def speak_step_separators(text: str, language: str = DEFAULT_SPEECH_LANGUAGE) -> str:
    """'Khám phá > Xác định' → 'Khám phá tới Xác định'; 'A | B' → 'A, B'.

    For both voices ("to" in English); '5 > 3' and 'x > y' stay comparisons.
    """

    matches = list(_STEP_SEPARATOR.finditer(text))
    if not matches:
        return text
    step = f" {_STEP_WORDS[speech_language(language)]} "
    out: list[str] = []
    cursor = 0
    for index, match in enumerate(matches):
        kind = match.lastgroup
        segment_start = matches[index - 1].end() if index else 0
        segment_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        before = text[segment_start : match.start()]
        after = text[match.end() : segment_end]
        previous, following = _side_token(before, last=True), _side_token(after, last=False)
        replacement = match.group(0)
        if kind == "gt":
            chained = any(
                0 <= other < len(matches) and matches[other].lastgroup == "gt"
                for other in (index - 1, index + 1)
            )
            if _is_word(previous) and _is_word(following):
                replacement = step
            elif chained and _STEP_WORD.search(before) and _is_word(following):
                # "Bước 1 > Bước 2 > Bước 3": a step is not always one word.
                # A number after the sign is still a comparison, chained or
                # not: "giá > 100 nghìn và nặng > 20 kg".
                replacement = step
        elif kind == "arrow" and not before.strip() and index == 0 and following:
            # "→ Bước tiếp theo": an arrow opening a line is a bullet, not
            # "đến" (audit 14/12).
            replacement = ""
        elif previous and following and not (previous[-1].isdigit() and following[0].isdigit()):
            # "Tháng 1 → 3" is a range the SDK reads "đến"; it stays.
            replacement = step if kind == "arrow" else ", "
        out.append(text[cursor : match.start()])
        out.append(replacement)
        cursor = match.end()
    out.append(text[cursor:])
    return "".join(out)


# A figure, table or section number: "Hình 2.8", "Bảng 1.10", "Mục 2.3.4",
# "Figure 12.10". sea-g2p 0.9.1 reads the part after the dot digit by digit,
# as a decimal (14/12): "Bảng 1.10" came out "một chấm một không", and
# "Hình 12.10" "mười hai chấm một không". Kokoro reads "1.10" as "one point
# one zero". The parts are numbers in their own right, so each is said as
# one: "một chấm mười", "one point ten". Only after a label word, so a price
# ("2.8 triệu") or a decimal is left alone.
_NUMBERED_LABEL = re.compile(
    r"(?<![\w])(?P<label>hình|ảnh|bảng|biểu đồ|sơ đồ|minh họa|mục|chương|phần|phụ lục|ví dụ|"
    r"figure|fig\.|table|section|chapter|appendix|example|equation)"
    r"(?P<gap>\s+)(?P<number>\d{1,3}(?:\.\d{1,3})+)(?![\d.]\d|,\d)",
    re.IGNORECASE,
)
_NUMBER_DOT = {"vi": " chấm ", "en": " point "}


def speak_numbered_labels(text: str, language: str = DEFAULT_SPEECH_LANGUAGE) -> str:
    """'Bảng 1.10' → 'Bảng 1 chấm 10'; 'Figure 2.10' → 'Figure 2 point 10'."""

    dot = _NUMBER_DOT[speech_language(language)]
    return _NUMBERED_LABEL.sub(
        lambda m: m.group("label") + m.group("gap") + dot.join(m.group("number").split(".")),
        text,
    )


# Symbols neither voice has a word for, found by an audit of everyday book
# and web text through both voices (14/12). sea-g2p drops "✓", "✗", "★",
# "⌘" and the Unicode minus silently ("−5°C" came out "năm độ"); Kokoro's
# G2P has no entry for them either and its fallback invents a word, "ˈɛks",
# for each. "~30 phút" became "khoảng khoảng", "2x" "hai ích", and "#UX"
# "thăng UX". Each is said the way a reader says it, in the voice's language.
_STAR_RATING = re.compile(r"[★☆]{2,10}")
_CHECK_MARK = re.compile(r"\s*[✓✔☑✅✗✘☒❌]\uFE0F?\s*")
_KEY_GLYPHS = {"⌘": "Command", "⌥": "Option", "⇧": "Shift", "⌃": "Control"}
_KEY_GLYPH = re.compile(r"\s*([⌘⌥⇧⌃])\s*")
_KEY_WORDS = re.compile(r"(?<![\w])(Cmd|Ctrl)(?![\w])")
_UNICODE_MINUS = re.compile(r"(?<![\w])−(?=\d)")
_TIMES = re.compile(r"(?<=\d)\s?[x×](?=[\s.,;:!?)]|$)")
_BY = re.compile(r"(?<=\d)\s?[x×]\s?(?=\d)")
_TILDE = re.compile(r"(?P<word>\b\w+\s+)?~\s?(?=\d)")
_TILDE_WORDS = {
    "vi": ("khoảng", {"khoảng", "chừng", "tầm", "độ", "cỡ", "gần", "xấp xỉ"}),
    "en": ("about", {"about", "around", "approximately", "roughly", "nearly", "some"}),
}
_HASHTAG = re.compile(r"(?<![\w#&])#(?=[^\W\d_])")
_SYMBOL_WORDS = {
    "vi": {"stars": "{n} trên {total} sao", "times": " lần", "by": " nhân ", "minus": "-"},
    "en": {"stars": "{n} out of {total} stars", "times": " times", "by": " by ", "minus": "minus "},
}


# What is still a pictograph after `speak_symbols` - an emoji, a dingbat, a
# "™" - goes before the English G2P, whose fallback otherwise invents a word
# for it ("ˈɛks"). The Vietnamese SDK already drops these on its own.
def drop_unspoken_symbols(text: str) -> str:
    """Pictographs out of what the English voice is asked to say."""

    kept = []
    for character in text:
        category = unicodedata.category(character)
        if category in ("So", "Co", "Cs") or character in "\uFE0F\u200D":
            if character == "©":
                kept.append(" copyright ")
            else:
                kept.append(" ")
            continue
        kept.append(character)
    return re.sub(r"[ ]{2,}", " ", "".join(kept)).strip()


def speak_symbols(text: str, language: str = DEFAULT_SPEECH_LANGUAGE) -> str:
    """'★★★★☆' → '4 trên 5 sao', '2x' → '2 lần', '~30' → 'khoảng 30',
    '⌘C' → 'Command C', '#UX' → 'hashtag UX', '✓ Xong ✗ Chưa' → 'Xong, Chưa'."""

    language = speech_language(language)
    words = _SYMBOL_WORDS[language]

    def stars(match: re.Match[str]) -> str:
        run = match.group(0)
        return words["stars"].format(n=run.count("★"), total=len(run))

    def check(match: re.Match[str]) -> str:
        before = match.string[: match.start()].rstrip()
        after = match.string[match.end() :]
        if not before or not after.strip() or before[-1] in ".,;:!?…":
            return " " if before and after.strip() else ""
        return ", "

    def tilde(match: re.Match[str]) -> str:
        said, already = _TILDE_WORDS[language]
        word = match.group("word") or ""
        if word.strip().lower() in already:
            return word
        return f"{word}{said} "

    spoken = _STAR_RATING.sub(stars, text)
    spoken = _CHECK_MARK.sub(check, spoken)
    if _KEY_GLYPH.search(spoken):
        spoken = _KEY_GLYPH.sub(lambda m: f" {_KEY_GLYPHS[m.group(1)]} ", spoken).strip()
    spoken = _KEY_WORDS.sub(lambda m: "Command" if m.group(1) == "Cmd" else "Control", spoken)
    spoken = _UNICODE_MINUS.sub(words["minus"], spoken)
    spoken = _BY.sub(words["by"], spoken)
    spoken = _TIMES.sub(words["times"], spoken)
    spoken = _TILDE.sub(tilde, spoken)
    return _HASHTAG.sub(
        lambda m: "" if spoken[m.end() :].lower().startswith("hashtag") else "hashtag ", spoken
    )


# Vietnamese abbreviations the voice SDK's own normaliser leaves half-done,
# measured on sea-g2p 0.9.1 (15/10): "ThS. Trần B" came out "thạc sĩ. trần
# bê" and "TP. Đà Nẵng" "thành phố. đà nẵng" - a full stop in mid-sentence,
# where the voice falls and rests; "Tr. 45" stayed "tr."; and "Q1/2025" was
# read "quý một hai không hai lăm" (the SDK reads "quý 1/2025" right). The
# words are written out here, before the SDK; GS., TS., PGS., BS., KS., Q.,
# P., v.v. are already read right and are left to it. RE-PLAY-018.
_VI_TITLE_WITH_DOT = re.compile(r"\b(ThS|TP|Tp)\.(?=\s+\w)")
_VI_TITLES = {"ThS": "Thạc sĩ", "TP": "Thành phố", "Tp": "Thành phố"}
_VI_PAGE = re.compile(r"\b[Tt]r\.\s*(?=\d)")
_VI_QUARTER = re.compile(r"\bQ([1-4])\s*[/-]\s*((?:19|20)\d\d)\b")
# Citation words the SDK spells letter by letter (probe 15/10): "Nxb." →
# "nxb.", "Sđd" → "sđd", and "H.:" (the place of publication) → "hát". The
# dot after one is the abbreviation's, unless the sentence ends there.
_VI_CITATION = re.compile(r"(?<![\w])(Nxb|nxb|Sđd|sđd|Tlđd|tlđd)(?:\.(?=\s+\w|[,;:]))?(?![\w])")
_VI_CITATION_WORDS = {"nxb": "Nhà xuất bản", "sđd": "Sách đã dẫn", "tlđd": "Tài liệu đã dẫn"}
_VI_HANOI_IMPRINT = re.compile(r"(?<![\w])H\.\s*:")
# The SDK reads a lone "OK" by Vietnamese letter names, "ô ca" (RE-PLAY-019):
# 0 of 3 renders heard as "OK", 3 of 3 once written "ô kê". Measured on 15/10
# with 19 other tech terms the SDK already reads right raw - a respelling made
# them worse (KPI 3/3 → 0/3), so only this one is rewritten.
_VI_OK = re.compile(r"(?<![\w-])(?:OK|Ok)(?![\w-])")


# Forms the SDK normaliser misreads, found by probing 44 everyday forms on
# 20/10 (RE-PLAY-028). Each rewrite produces a spelling the SDK was checked to
# read right: "100m2" → "một trăm mét vuông" where "100m²" lost "vuông";
# "8h đến 17h" where "8h-17h" lost "đến"; "thứ 2 đến thứ 6" where "T2-T6"
# was spelled "tê hai tê sáu"; "đô la" where "$"/"USD" became "u s d".
_VI_UNIT_POWER = re.compile(r"(?<=\d)(\s*(?:[kcdm]?m))([²³])")
_VI_HOUR_RANGE = re.compile(r"\b(\d{1,2}h(?:\d{2})?)\s*[-–]\s*(?=\d{1,2}h\b|\d{1,2}h\d{2}\b)")
_VI_WEEKDAY_RUN = re.compile(r"(?<![\w-])(?:T[2-7]|CN)(?:\s*[-–,/]\s*(?:T[2-7]|CN))+(?![\w-])")
_VI_DOLLAR_SIGN = re.compile(r"\$\s?(\d+(?:[.,]\d+)*(?:\s*(?:nghìn|triệu|tỷ))?)")
_VI_USD_AFTER_AMOUNT = re.compile(r"(\d+(?:[.,]\d+)*(?:\s*(?:nghìn|triệu|tỷ))?)\s*USD\b")


# "9:00–17:00" came out "chín giờ không phút mười bảy giờ không phút" (audit
# 14/12): the dash between two clock times was dropped, and every full hour
# took a "không phút". A full hour is said "9 giờ"; a range gets its "đến".
_VI_CLOCK_RANGE = re.compile(r"(?<![\d:])(\d{1,2}:\d{2})\s*[–—-]\s*(?=\d{1,2}:\d{2}(?![\d:]))")
_VI_FULL_HOUR = re.compile(r"(?<![\d:.,])([01]?\d|2[0-3]):00(?![\d:])")


def _vi_unit_powers(text: str) -> str:
    return _VI_UNIT_POWER.sub(lambda m: m.group(1) + ("2" if m.group(2) == "²" else "3"), text)


def _weekday_run(match: re.Match) -> str:
    run = re.sub(r"\s*[-–]\s*", " đến ", match.group(0))
    run = re.sub(r"\bT([2-7])\b", r"thứ \1", run)
    return re.sub(r"\bCN\b", "chủ nhật", run)


def speak_vietnamese_abbreviations(text: str) -> str:
    """'ThS. A' → 'Thạc sĩ A', 'TP. Huế' → 'Thành phố Huế', 'tr. 45' → 'trang 45',
    'Q1/2025' → 'quý 1 năm 2025', 'OK' → 'ô kê',
    'Nxb.'/'Sđd'/'Tlđd' and an imprint's 'H.:' in words, 'm²' as 'm2', '8h-17h' and
    'T2-T6' as ranges, '$'/'USD' as đô la - for the Vietnamese voice only."""

    text = _VI_TITLE_WITH_DOT.sub(lambda m: _VI_TITLES[m.group(1)], text)
    text = _VI_PAGE.sub("trang ", text)
    text = _VI_OK.sub("ô kê", text)
    text = _VI_CITATION.sub(lambda m: _VI_CITATION_WORDS[m.group(1).lower()], text)
    text = _VI_HANOI_IMPRINT.sub("Hà Nội:", text)
    text = _vi_unit_powers(text)
    text = _VI_CLOCK_RANGE.sub(r"\1 đến ", text)
    text = _VI_FULL_HOUR.sub(r"\1 giờ", text)
    text = _VI_HOUR_RANGE.sub(r"\1 đến ", text)
    text = _VI_WEEKDAY_RUN.sub(_weekday_run, text)
    text = _VI_DOLLAR_SIGN.sub(r"\1 đô la", text)
    text = _VI_USD_AFTER_AMOUNT.sub(r"\1 đô la Mỹ", text)
    return _VI_QUARTER.sub(r"quý \1 năm \2", text)


# English clock times, ranges and references, written out before the G2P sees
# them (HIG 5.1, audit 23/09). The English G2P has no normaliser of its own:
# measured on it, every "digit:digit" and every dash-joined pair of numbers
# came out as a nonsense word - "10:30" as ˈæksˌæk, "1990–2000" as
# ˌæɡəɡɡˌIkˈɑɡ - and "pp." as "pip". The Vietnamese voice needs none of this:
# its SDK already says "mười giờ ba mươi phút" and "đến". Every rewrite below
# was tried on the G2P and read right.
_EN_MONTHS = {
    "Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April",
    "Jun": "June", "Jul": "July", "Aug": "August", "Sep": "September",
    "Sept": "September", "Oct": "October", "Nov": "November", "Dec": "December",
}
_EN_MONTH_BEFORE_DAY = re.compile(r"\b(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.\s+(?=\d)")
_EN_REFERENCE_WORDS = {
    "pp": "pages", "p": "page", "vol": "volume", "vols": "volumes",
    "ch": "chapter", "chap": "chapter", "fig": "figure", "figs": "figures",
}
_EN_REFERENCE = re.compile(r"\b(pp|p|vols|vol|chap|ch|figs|fig)\.\s*(?=\d)", re.IGNORECASE)
# "pp. 12-15": a hyphen after "pages" is a page range, whatever else a
# hyphen between two numbers may be.
_EN_PAGE_RANGE = re.compile(r"\b(pages)\s+(\d+)\s*-\s*(?=\d)", re.IGNORECASE)
_EN_CLOCK_SECONDS = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2}):(\d{2})(?![\d:])")
_EN_CLOCK = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])(\s*[ap]\.?m\.?(?![a-z]))?", re.IGNORECASE)
_EN_COLON_PAIR = re.compile(r"(?<![\d:])(\d+):(\d+)(?![\d:])")
_EN_DASH_RANGE = re.compile(r"(\d)\s*[–—]\s*(?=\d)")
# A hyphen joins too much to be read as "to" in general - "2024-05-01",
# "COVID-19", "555-1234", a 2-1 score - so only a span of YEARS is a range.
# Kokoro's G2P has no word for a comparison sign and drops it: "5 > 3" was
# "five three". Read as words when a number follows ("> 100", "5 > 3") or a
# one-letter variable stands on each side ("x >= y"); "<b>" and anything
# else is left as it was.
_EN_COMPARISON_WORDS = {
    ">=": "greater than or equal to", "≥": "greater than or equal to",
    "<=": "less than or equal to", "≤": "less than or equal to",
    ">": "greater than", "<": "less than", "≠": "not equal to", "!=": "not equal to",
}
# Not the ">" of an arrow ("1 -> 2", "=>"), which is a mapping, not "greater".
_EN_COMPARISON = re.compile(r"\s*(?<![-=<>])(>=|<=|!=|[≥≤≠<>])(?![>=])\s*")
_EN_OPERAND_BEFORE = re.compile(r"(?:\d|(?<!\w)[A-Za-z])$")
_EN_OPERAND_AFTER = re.compile(r"^(?:[-−]?\d|[A-Za-z](?![\w<>]))")
_NUMBER_AFTER = re.compile(r"^[-−]?\d")


def _comparison(match: re.Match[str]) -> str:
    before, after = match.string[: match.start()], match.string[match.end() :]
    number_after = bool(_NUMBER_AFTER.match(after))
    variables = bool(_EN_OPERAND_AFTER.match(after) and _EN_OPERAND_BEFORE.search(before))
    if number_after or variables:
        lead = " " if before.strip() else ""
        return f"{lead}{_EN_COMPARISON_WORDS[match.group(1)]} "
    return match.group(0)


_EN_YEAR_RANGE = re.compile(r"(?<![\d-])(1[5-9]\d\d|20\d\d)-(\d{4}|\d{2})(?![\d-])")


# Units, degrees and squares the G2P turned into invented words (audit
# 14/12): "3km" was ˈɛkm, "100km/h" ˈækmˌɛm, "25°C" ˈæksˌis, and "50m²" lost
# its square to the footnote-mark stripper. A bare "m" is left alone: after a
# number it is as often minutes as metres.
_EN_UNIT_WORDS = {
    "km/h": "kilometers per hour", "kph": "kilometers per hour", "mph": "miles per hour",
    "km": "kilometers", "kg": "kilograms", "cm": "centimeters", "mm": "millimeters",
    "mg": "milligrams", "ml": "milliliters", "kb": "kilobytes", "mb": "megabytes",
    "gb": "gigabytes", "tb": "terabytes", "hz": "hertz", "khz": "kilohertz",
    "mhz": "megahertz", "ghz": "gigahertz", "kw": "kilowatts", "kwh": "kilowatt hours",
    "mah": "milliamp hours",
}
_EN_UNIT = re.compile(
    r"(?<![\w.])(\d+(?:[.,]\d+)?)\s?(km/h|kph|mph|km|kg|cm|mm|mg|ml|KB|MB|GB|TB|kHz|MHz|GHz|Hz|kWh|kW|mAh)(?![\w/])"
)
_EN_DEGREES = re.compile(r"(\d)\s?°\s?([CF])?(?![a-zA-Z])")
_EN_UNIT_POWER = re.compile(r"(?<=\d)\s?(km|cm|mm|m)([²³])")
_EN_POWER_UNITS = {"km": "kilometers", "cm": "centimeters", "mm": "millimeters", "m": "meters"}
_EN_CLOCK_RANGE = re.compile(
    r"(?<![\d:])(\d{1,2}:\d{2}(?:\s*[ap]\.?m\.?)?)\s*[–—-]\s*(?=\d{1,2}:\d{2}(?![\d:]))", re.IGNORECASE
)


# An email address and a handle: the G2P read an address as one
# invented word and dropped the "@" of "@readease" (audit 14/12). The
# Vietnamese SDK already says "a còng … chấm …".
_EN_EMAIL = re.compile(r"(?<![\w.@])([A-Za-z0-9][\w.+-]*)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)(?![\w@])")
_EN_HANDLE = re.compile(r"(?<![\w@])@(?=[A-Za-z_]\w)")


def _en_email(match: re.Match[str]) -> str:
    def spoken(part: str) -> str:
        return " dot ".join(piece for piece in part.split(".") if piece)

    return f"{spoken(match.group(1))} at {spoken(match.group(2))}"


def _en_unit(match: re.Match[str]) -> str:
    number, unit = match.group(1), match.group(2)
    word = _EN_UNIT_WORDS[unit.lower()]
    if number == "1" and "hertz" not in word:
        # "1 kilogram", "1 mile per hour".
        word = re.sub(r"s\b(?! per)", "", word, count=1) if " per " not in word else word.replace("s per", " per").replace("  ", " ")
    return f"{number} {word}"


def _en_unit_powers(text: str) -> str:
    return _EN_UNIT_POWER.sub(
        lambda m: f" {'square' if m.group(2) == '²' else 'cubic'} {_EN_POWER_UNITS[m.group(1)]}", text
    )


def _same_case(word: str, written: str) -> str:
    return word[:1].upper() + word[1:] if written[:1].isupper() else word


def _clock(match: re.Match[str]) -> str:
    hour, minute, meridiem = match.group(1), match.group(2), match.group(3) or ""
    if int(hour) > 24 or int(minute) > 59:
        return f"{hour} {minute}{meridiem}"
    if minute == "00":
        # "5:00" is "five o'clock", but "10:00 a.m." is "ten a.m.".
        return f"{hour}{meridiem}" if meridiem else f"{hour} o'clock"
    if minute.startswith("0"):
        return f"{hour} oh {minute[1]}{meridiem}"
    return f"{hour} {minute}{meridiem}"


def speak_english_forms(text: str) -> str:
    """Clock times, number ranges and page references as the English voice
    says them: "10:30" → "10 30", "12–15" → "12 to 15", "pp. 7" → "pages 7".

    A colon pair that is not a clock reads as two numbers when its second
    side has two digits or more ("John 3:16" → "3 16", a verse) and as a
    ratio otherwise ("1:3" → "1 to 3").
    """

    spoken = _EN_MONTH_BEFORE_DAY.sub(lambda m: f"{_EN_MONTHS[m.group(1)]} ", text)
    spoken = _EN_REFERENCE.sub(
        lambda m: f"{_same_case(_EN_REFERENCE_WORDS[m.group(1).lower()], m.group(1))} ", spoken
    )
    spoken = _EN_PAGE_RANGE.sub(lambda m: f"{m.group(1)} {m.group(2)} to ", spoken)
    spoken = _EN_CLOCK_SECONDS.sub(
        lambda m: f"{m.group(1)} {m.group(2)}" + ("" if m.group(3) == "00" else f" {m.group(3)}"),
        spoken,
    )
    spoken = _EN_CLOCK_RANGE.sub(lambda m: f"{m.group(1)} to ", spoken)
    spoken = _EN_CLOCK.sub(_clock, spoken)
    spoken = _EN_COLON_PAIR.sub(
        lambda m: f"{m.group(1)} {m.group(2)}" if len(m.group(2)) > 1 else f"{m.group(1)} to {m.group(2)}",
        spoken,
    )
    spoken = _EN_DASH_RANGE.sub(lambda m: f"{m.group(1)} to ", spoken)
    spoken = _EN_COMPARISON.sub(_comparison, spoken)
    spoken = _EN_DEGREES.sub(
        lambda m: f"{m.group(1)} degrees" + {"C": " Celsius", "F": " Fahrenheit", None: ""}[m.group(2)], spoken
    )
    spoken = _EN_UNIT.sub(_en_unit, spoken)
    spoken = _EN_EMAIL.sub(_en_email, spoken)
    spoken = _EN_HANDLE.sub("at ", spoken)
    return _EN_YEAR_RANGE.sub(lambda m: f"{m.group(1)} to {m.group(2)}", spoken)


# Footnote numbers set as superscripts. Six in the owner's library, every one a
# note mark ("Tang.³", "người³"); none arithmetic. A superscript right after a
# digit IS arithmetic ("10³") and is left alone.
_NOTE_MARK = re.compile(r"(?<!\d)[\u00b2\u00b3\u00b9\u2070\u2074-\u2079]+")


_LEADING_ZERO = re.compile(r"^\s*0+(?=\d)")


# Inline enumerators "(a) … (b) …". The owner's library has 31, all of them
# opening a phrase in a list, none a reference. The ear chose (02/09, four
# renders of the same sentence) the letter kept and a pause after it: "a,
# nhiệm vụ hiện tại, hoặc b, sở thích" - not deleted, not "một là / hai là".
# "book(s)" has no space before the bracket and is not an enumerator.
_ENUMERATOR = re.compile(r"(?<!\S)\(([a-z])\)")
_ENUMERATOR_AFTER_CONJUNCTION = re.compile(
    r"\s*(?:,\s*)?\b(hoặc|hay|và|rồi|cũng như)\s+\(([a-z])\)"
)
# "mục (b)", "điểm (c)": a reference to an item, spoken as its name, no pause.
_ENUMERATOR_REFERENCE = re.compile(
    r"\b(mục|điểm|phần|khoản|ý|câu|trường hợp|phương án|lựa chọn)\s+\(([a-z])\)"
)


def speak_enumerators(text: str) -> str:
    """Turn "(a)" markers into something the voice can phrase.

    An enumerator becomes the letter plus a pause ("a, "); when a conjunction
    leads into it the pause moves in front of the conjunction, which is how
    the sentence was read in the render the owner picked. A reference
    ("mục (b)") keeps its letter and takes no pause.
    """

    spoken = _ENUMERATOR_REFERENCE.sub(lambda m: f"{m.group(1)} {m.group(2)}", text)
    spoken = _ENUMERATOR_AFTER_CONJUNCTION.sub(lambda m: f", {m.group(1)} {m.group(2)},", spoken)
    return _ENUMERATOR.sub(lambda m: f"{m.group(1)},", spoken)


# Web addresses. A URL is written for a reader who can copy it; spoken
# whole it is unusable - "w w w chấm flickr chấm com gạch chéo photos gạch
# chéo…" - and the owner asked for the site to be named instead (05/09).
#
# So: the scheme goes, "www" goes, the PATH goes, and what is left is said
# with "chấm" for the dots, behind the words "địa chỉ" so the listener knows
# a link is being named rather than a word being spelled. The page keeps the
# address in full; only the voice shortens it.
#
# 165 addresses in the owner's library. The final label has to be a real
# top-level domain or nothing is a link: the same sweep matched "1.000/năm"
# as a domain the moment that rule was missing.
_LINK_TLDS = frozenset({
    "com", "org", "net", "edu", "gov", "info", "io", "co", "me", "app",
    "dev", "ai", "tv", "blog", "news", "xyz",
    "vn", "uk", "us", "is", "ly", "ch", "de", "fr", "jp", "cn", "au", "ca",
})
_LINK = re.compile(
    r"(?<![\w@/.])(?:https?://)?"
    r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,6}"
    r"(?:/[^\s<>]*)?"
)
_LINK_TAIL = ".,;:!?…)]}»”’\"'"
#: Words that already announce a link. "tại địa chỉ www.x.com" must not
#: become "tại địa chỉ địa chỉ x chấm com".
_LINK_ANNOUNCED = ("địa chỉ", "đường dẫn", "trang", "website", "url", "link")
#: Same three parts in English: what the dots are called, what announces a
#: link, and the words that already did the announcing.
_LINK_WORDS = {
    "vi": (" chấm ", "địa chỉ ", _LINK_ANNOUNCED),
    "en": (
        " dot ",
        "the address ",
        ("address", "link", "url", "website", "site", "at", "page"),
    ),
}


def speak_links(text: str, language: str = DEFAULT_SPEECH_LANGUAGE) -> str:
    """Say the site a link points at, not the link."""

    separator, prefix, announced = _LINK_WORDS[speech_language(language)]

    def spoken(match: "re.Match[str]") -> str:
        hit = match.group(0)
        tail = ""
        while hit and hit[-1] in _LINK_TAIL:
            tail = hit[-1] + tail
            hit = hit[:-1]
        host = re.sub(r"^https?://", "", hit).split("/", 1)[0]
        host = re.sub(r"^www\d*\.", "", host, flags=re.IGNORECASE)
        labels = [label for label in host.split(".") if label]
        if len(labels) < 2 or labels[-1].lower() not in _LINK_TLDS:
            return match.group(0)
        said = separator.join(labels)
        before = match.string[:match.start()].rstrip().lower()
        if any(before.endswith(word) for word in announced):
            return f"{said}{tail}"
        return f"{prefix}{said}{tail}"

    return _LINK.sub(spoken, text)


# Roman numerals after a division word: "Phần II" is a number the author
# WROTE as a number, and the voice read it as the letter - "phần y" (owner,
# 05/09). Sixty-one of them in the library, every single one behind "Phần".
#
# The cue word is the whole safety of this. A bare uppercase [IVXLC] run is
# not a numeral in any useful sense: the same sweep found "OS X" six times,
# and initials like "Catherine V" - both would become numbers under a rule
# that only looked at the letters. So a numeral is only a numeral when a
# word that names a division of a book stands in front of it.
_ROMAN_CUES = (
    "phần", "chương", "quyển", "tập", "mục", "hồi", "kỳ", "phụ lục",
    "chapter", "part", "book", "volume", "section", "appendix",
)
_ROMAN_NUMERAL = re.compile(
    r"\b(" + "|".join(_ROMAN_CUES) + r")(\s+)([IVXLC]+)\b",
    re.IGNORECASE,
)
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def cardinal_words(number: int, language: str = DEFAULT_SPEECH_LANGUAGE) -> str:
    """'một' … 'chín mươi chín'; anything else stays a digit for the model."""
    if speech_language(language) == "en":
        return _english_cardinal(number)
    if number < 1 or number > 99:
        return str(number)
    if number < 10:
        return _UNITS[number]
    tens, unit = divmod(number, 10)
    head = "mười" if tens == 1 else f"{_UNITS[tens]} mươi"
    if unit == 0:
        return head
    if unit == 1:
        tail = "một" if tens == 1 else "mốt"
    elif unit == 5:
        tail = "lăm"
    else:
        tail = _UNITS[unit]
    return f"{head} {tail}"


def roman_value(token: str) -> int | None:
    """The number a Roman numeral spells, or None if it does not spell one.

    Checked by writing the answer back out: "IIII" and "VV" parse to 4 and
    10 under a naive sum, and neither is a numeral anybody wrote. Only a
    token that round-trips is treated as one.
    """

    total = 0
    previous = 0
    for character in reversed(token):
        value = _ROMAN_VALUES.get(character)
        if value is None:
            return None
        total = total - value if value < previous else total + value
        previous = max(previous, value)
    if total < 1 or total > 399:
        return None
    return total if _roman_form(total) == token else None


def _roman_form(number: int) -> str:
    out = []
    for value, glyph in (
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ):
        while number >= value:
            out.append(glyph)
            number -= value
    return "".join(out)


def speak_roman_numerals(
    text: str, language: str = DEFAULT_SPEECH_LANGUAGE
) -> str:
    """"Phần II" → "Phần hai" for the voice; the page keeps its "II"."""

    def spoken(match: "re.Match[str]") -> str:
        number = roman_value(match.group(3))
        if number is None:
            return match.group(0)
        said = cardinal_words(number, language)
        return f"{match.group(1)}{match.group(2)}{said}"

    return _ROMAN_NUMERAL.sub(spoken, text)


def drop_note_marks(text: str) -> str:
    """Take the footnote superscripts out of what the voice says.

    They are for the eye - the page keeps them - and spoken they land as a
    stray "ba" in the middle of a sentence, glued to the word before it.

    Only the SUPERSCRIPT glyphs, and that is not the whole problem: a book
    whose references are ordinary digits inside a link ("tiếp theo 6 - dù")
    reads them as numbers, and no character here can tell that "6" from any
    other. Those are removed by position instead - see `speak_with_notes`,
    which knows where each reference is because the note it points at was
    found with it.
    """

    return _NOTE_MARK.sub("", text)


#: Punctuation that should not be left stranded behind a removed reference
#: number: "(tương lai) 2 ." has to close as "(tương lai)." and not "…) .".
_CLINGING = ".,;:!?…)]}»”’"

# ── References, read for the ear (owner, 16/09: "tối ưu nội dung khi đọc
# các ref để tránh dài dòng") ─────────────────────────────────────────────
#
# A footnote is one of two things. A BIBLIOGRAPHIC one names where a claim
# came from - author, title, publisher, year, page, an address - and read
# aloud it is a list nobody can use with their ears. A COMMENTARY one says
# something more, and that is worth hearing, though a long one hijacks the
# paragraph it hangs from. So a note is classified by its shape, and the
# reader chooses between hearing every note whole (`full`), the commentary
# ones cut short (`short`, the default), or none (`off`). The page shows
# every note either way.
NOTE_READINGS = ("full", "short", "off")
DEFAULT_NOTE_READING = "short"
SHORT_NOTE_SENTENCES = 2
SHORT_NOTE_WORDS = 40

_CITATION_OPENERS = re.compile(
    r"^\s*(?:sđd|s\.đ\.d|nt\b|ntr\b|ibid|id\.|op\.\s*cit|loc\.\s*cit|xem thêm|see also|cf\.|xem\b)",
    re.IGNORECASE,
)
_YEAR = re.compile(r"\b(?:1[5-9]\d\d|20\d\d)[a-z]?\b")
_PAGE = re.compile(r"(?:^|[\s,(])(?:tr\.|trang\s+\d|p\.|pp\.|§)\s*\d", re.IGNORECASE)
_PUBLISHER = re.compile(
    r"\b(?:nxb|nhà xuất bản|press|publishing|publishers|university|éditions|editions|verlag|"
    r"books|journal|tạp chí|vol\.|no\.|số\s+\d|tập\s+\d)\b",
    re.IGNORECASE,
)
_ADDRESS = re.compile(r"https?://|www\.|\bdoi[:\s]|\bisbn\b", re.IGNORECASE)


def note_is_citation(body: str) -> bool:
    """Whether a footnote is a bibliographic reference rather than words."""

    text = body.strip()
    if not text:
        return False
    if _CITATION_OPENERS.match(text):
        return True
    if _ADDRESS.search(text) and len(text.split()) <= 30:
        return True
    has_year = bool(_YEAR.search(text))
    if has_year and (_PAGE.search(text) or _PUBLISHER.search(text)):
        return True
    words = text.split()
    if len(words) <= 25:
        # A short note that is mostly names, numbers and punctuation is a
        # reference; prose has small words in it.
        shaped = sum(
            1 for word in words
            if word[:1].isupper() or word[:1].isdigit() or not word[:1].isalnum()
        )
        if shaped / len(words) >= 0.6 and (has_year or _PAGE.search(text)):
            return True
    return False


def shorten_note(body: str) -> str:
    """The first sentences of a commentary note, within a word budget."""

    sentences = split_sentences(body.strip()) or (body.strip(),)
    kept: list[str] = []
    words = 0
    for sentence in sentences[:SHORT_NOTE_SENTENCES]:
        count = len(sentence.split())
        if kept and words + count > SHORT_NOTE_WORDS:
            break
        if not kept and count > SHORT_NOTE_WORDS:
            # One long sentence: cut at the budget, on a word, with an
            # ellipsis the voice renders as a trailing-off pause.
            kept.append(" ".join(sentence.split()[:SHORT_NOTE_WORDS]).rstrip(",;:") + "…")
            words = SHORT_NOTE_WORDS
            break
        kept.append(sentence)
        words += count
    return " ".join(kept)


def spoken_note(body: str, reading: str) -> str | None:
    """What the voice says for a footnote under a reading mode, or None
    for nothing at all."""

    if reading == "off":
        return None
    if reading == "full":
        return body.strip() or None
    if note_is_citation(body):
        return None
    return shorten_note(body) or None


# In-text citations are for the eye too: "(Trần, 2019)", "(Nguyễn & Trần,
# 2019, tr. 12)", "[12]", "[3–5]". Spoken they are a stumble in the middle
# of the sentence that cites. A parenthesis with a year in it and no verb's
# worth of words is a citation; a longer aside is left alone.
_BRACKET_CITATION = re.compile(r"\s?\[\d+(?:\s*[,;–-]\s*\d+)*\](?:,?\s?\[\d+(?:\s*[,;–-]\s*\d+)*\])*")
# The word before a citation, captured so a citation that is the OBJECT of
# the sentence keeps its author: "Theo (Nguyễn, 2019), …" is "Theo Nguyễn",
# not "Theo," - the citation was the only thing the word had to govern.
_PAREN_CITATION = re.compile(
    r"(?P<governor>\b(?:theo|như|xem|according to|see|cf\.)\s+)?\s?\((?P<inside>[^()]{1,80})\)",
    re.IGNORECASE,
)
_CITATION_AUTHOR = re.compile(r"^\s*(?P<author>[^,\d]{1,60}?)\s*,?\s*(?:1[5-9]\d\d|20\d\d)[a-z]?\b")


def drop_citations(text: str) -> str:
    """Take in-text citations out of what the voice says."""

    def parenthesis(match: re.Match[str]) -> str:
        inside = match.group("inside")
        if not (_YEAR.search(inside) and len(inside.split()) <= 8):
            return match.group(0)
        governor = match.group("governor")
        if governor:
            author = _CITATION_AUTHOR.match(inside)
            if author:
                return governor + author.group("author").replace("&", "và" if _looks_vietnamese(governor) else "and")
            return governor.rstrip()
        return ""

    spoken = _BRACKET_CITATION.sub("", text)
    spoken = _PAREN_CITATION.sub(parenthesis, spoken)
    # A comma or a stop that stood after the citation now follows a space.
    return re.sub(r"\s+([.,;:!?…])", r"\1", spoken)


def _looks_vietnamese(word: str) -> bool:
    return word.strip().lower() in {"theo", "như", "xem"}


def _text_without_labels(
    text: str, marks: Sequence[tuple[int, int]]
) -> tuple[str, tuple[int, ...]]:
    """The sentence without its reference numbers, and where they had been.

    The number is for the eye. Left in, the voice reads "sáu" in the middle
    of a clause, glued to the word before it - and now that the note itself
    is spoken, the number is not even the pointer it was on paper.
    """

    kept: list[str] = []
    positions: list[int] = []
    cursor = 0
    for offset, length in marks:
        kept.append(text[cursor:offset])
        positions.append(sum(len(piece) for piece in kept))
        cursor = offset + length
    kept.append(text[cursor:])
    joined = "".join(kept)

    # Close the gap the number left - a doubled space, or a space now
    # standing in front of the punctuation that used to follow the number -
    # and carry the positions across the same edit.
    out: list[str] = []
    moved: list[int] = []
    at = 0
    for index, character in enumerate(joined):
        while at < len(positions) and positions[at] == index:
            moved.append(len(out))
            at += 1
        if character == " ":
            if not out or out[-1] == " ":
                continue
            ahead = index + 1
            while ahead < len(joined) and joined[ahead] == " ":
                ahead += 1
            # Looks PAST the gap the number left, so "lai) 2 ." closes as
            # "lai)." and not "lai) .".
            if ahead < len(joined) and joined[ahead] in _CLINGING:
                continue
        out.append(character)
    while at < len(positions):
        moved.append(len(out))
        at += 1

    clean = "".join(out)
    lead = len(clean) - len(clean.lstrip())
    trimmed = clean.strip()
    return trimmed, tuple(
        min(max(position - lead, 0), len(trimmed)) for position in moved
    )


def sentence_end_at_or_after(text: str, position: int) -> int:
    """Where the sentence holding ``position`` finishes.

    A note belongs to a sentence, not to a word: read at the number itself
    it cuts the clause in half, and the listener loses both halves. So the
    sentence is finished first and the note follows it whole.
    """

    for index in range(min(position, len(text)), len(text)):
        if text[index] in SENTENCE_ENDINGS:
            end = index + 1
            while end < len(text) and text[end] in _TRAILING_CLOSERS:
                end += 1
            return end
    return len(text)


def speak_with_notes(
    text: str, notes: Sequence[tuple[int, int, str]]
) -> tuple[tuple[str, bool], ...]:
    """One segment's text broken into what the voice says, in order.

    Each piece is ``(text, is_note)``. Notes attached to the same sentence
    come out after it in the order the page prints them; a segment with no
    notes comes back as itself, so the caller has one path, not two.
    """

    if not notes:
        # Untouched, not stripped: `speakable_text` decides what a segment
        # says, and the estimate re-derives its number from that same
        # function. Trimming here would make the price and the reading
        # disagree by however much whitespace the book happened to carry.
        return ((text, False),) if text.strip() else ()
    clean, positions = _text_without_labels(text, [(at, size) for at, size, _ in notes])
    cuts = [sentence_end_at_or_after(clean, position) for position in positions]
    pieces: list[tuple[str, bool]] = []
    cursor = 0
    index = 0
    while index < len(cuts):
        here = cuts[index]
        same = index
        while same < len(cuts) and cuts[same] == here:
            same += 1
        chunk = clean[cursor:here].strip()
        if chunk:
            pieces.append((chunk, False))
        for order in range(index, same):
            body = notes[order][2].strip()
            if body:
                pieces.append((body, True))
        cursor = here
        index = same
    tail = clean[cursor:].strip()
    if tail:
        pieces.append((tail, False))
    return tuple(pieces)


def speakable_text(
    text: str,
    kind: str = "paragraph",
    language: str = DEFAULT_SPEECH_LANGUAGE,
    *,
    citations: bool = False,
    markdown: bool = True,
) -> str:
    """Shape one segment's text for the voice without touching the display.

    Bullet glyphs derail the voice (one probe read two words for four
    seconds), so they are dropped; a heading left without any terminal
    punctuation tends to end mid-air, so it is spoken with a final period.

    Two more things the eye reads and the ear cannot: a Roman numeral after
    a division word ("Phần II"), which came out as a letter, and a web
    address, which came out spelled character by character.

    `language` is the language being READ. It only reaches the transforms that
    have to produce words - numbers, Roman numerals, the word for a dot in an
    address. Dropping note marks, de-shouting, bullets and the heading's final
    period are the same job in either language.
    """

    if is_scene_break(text):
        # "* * *" is a silence, not "sao sao sao" (HIG 5.1, 24/09).
        return ""
    # Roman numerals BEFORE unshout: "II" is all-caps and vowel-less, and a
    # de-shouted "ii" is no longer a numeral anything can recognise.
    # Transient callers resolve emphasis across all source parts first, so
    # code spans crossing a chunk boundary must not be interpreted again.
    spoken = strip_strong(text) if markdown and kind != "preformatted" else text
    # Before the note marks go: "100m²" is a unit, not a footnote, and
    # the mark stripper would leave "100m" (RE-PLAY-028).
    if speech_language(language) != "en":
        spoken = _vi_unit_powers(spoken)
    else:
        spoken = _en_unit_powers(spoken)
    spoken = drop_note_marks(spoken)
    if kind != "preformatted":
        # Before the language forms: "5 > 3" must still be a comparison when
        # English turns it into words, and a breadcrumb never reaches them.
        spoken = speak_step_separators(speak_symbols(spoken, language), language)
        spoken = speak_numbered_labels(spoken, language)
    if citations:
        # `citations` says the in-text ones may go too - the reader's
        # `note_reading` is anything but "full" (16/09).
        spoken = drop_citations(spoken)
    if speech_language(language) == "en":
        spoken = drop_unspoken_symbols(speak_english_forms(spoken))
    else:
        # The English G2P keeps an attached dash as a mark Kokoro pauses at;
        # the Vietnamese SDK would drop it (HIG 5.1).
        spoken = speak_vietnamese_abbreviations(speak_attached_dashes(spoken))
    spoken = speak_roman_numerals(speak_enumerators(spoken), language)
    spoken = spell_ordinal_marks(unshout(speak_links(spoken, language)), language)
    stripped = spoken.lstrip()
    while stripped and stripped[0] in _BULLET_GLYPHS:
        # A Markdown bullet is one star followed by whitespace. Incomplete
        # bold and literal stars must not lose only their opening delimiter.
        if stripped[0] == "*" and (len(stripped) < 2 or not stripped[1].isspace()):
            break
        stripped = stripped[1:].lstrip()
    if stripped:
        spoken = stripped
    if kind == "heading":
        # "01", "07": the numbered-principle headings the owner's library has
        # 203 of. Spoken with the zero ("không một") they are wrong; the page
        # keeps the zero-padded label, the voice says the number.
        spoken = _LEADING_ZERO.sub("", spoken)
        if not final_punctuation(spoken):
            spoken = f"{spoken}."
    return spoken
