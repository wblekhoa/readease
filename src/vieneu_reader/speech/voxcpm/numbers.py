"""Numbers as words for the VoxCPM2 voices, in the sentence's language.

The VoxCPM2 runtime has no text normaliser and no language parameter: handed
"Chương 04" it was heard reading the digits in Chinese (owner, 14/11/2026).
The other local voices spell numbers inside their own front ends - VieNeu
through sea_g2p, Kokoro through `speech/english/numbers.py` - so this module
does the same job for VoxCPM2, and only that job (RE-VOICE-018):

* only number spans change - the digits and what belongs to them (a decimal
  or thousands separator, "%", a date's or a clock's separator, a currency
  sign, a unit glued to the number in Vietnamese); every other character of
  the sentence, its case and punctuation included, is kept as written;
* text with no ASCII digit comes back as the very same string.

Vietnamese spans are read by sea_g2p, one span at a time with the word in
front of it (so "ngày", "thứ", "lúc" pick the reading), never a whole
sentence: on whole sentences it lowercases, rewrites punctuation and spells
English words. A few of its span readings are replaced by rules here: a lone
leading zero ("04" is "bốn", not "không bốn"), a bare "a/b" (a fraction or a
date, never "a trên b"), and the dollar sign (it answers with markup).
"""

from __future__ import annotations

import re
from threading import Lock
from typing import Any

from vieneu_reader.speech.english.numbers import cardinal, decimal, ordinal, year

_VI_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
_EN_DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")

#: A plain run of at least this many digits is a phone number or a code, and
#: is read digit by digit.
_DIGIT_RUN = 8

_DIGIT = re.compile(r"[0-9]")

# One Vietnamese span: an optional dollar sign; digits with the separators
# Vietnamese writes inside a number, a date or a clock ("3,5", "1.000.000",
# "14/11/2026", "7:30", "07h30", "8h"); then "%" or a lowercase unit glued
# to it ("100m2", "50.000đ", "5kg").
_VI_SPAN = re.compile(
    r"(?P<sign>\$\s?)?"
    r"(?P<number>[0-9]+(?:[.,:/][0-9]+)*(?:h(?:[0-9]{2})?(?![^\W\d_]))?)"
    r"(?P<tail>%|[a-zđ]{1,3}[23²³]?(?![^\W\d_]))?"
)
# The word written right before a span, which sea_g2p reads it by.
_CUE = re.compile(r"([^\W\d_]+)[ \t]+$")
# A cue that makes "a/b" a date sea_g2p reads well.
_VI_DATE_CUES = frozenset({"ngày", "tháng", "hôm", "từ", "đến", "tới"})

_EN_CURRENCIES = {"$": ("dollar", "cent"), "£": ("pound", "penny"), "€": ("euro", "cent")}
_EN_SCALES = ("thousand", "million", "billion", "trillion")
# One English span: an optional currency sign; a number with thousands
# commas or a decimal point; then a clock's minutes, an ordinal suffix, "%",
# or (after a currency sign) a scale word.
_EN_SPAN = re.compile(
    r"(?P<sign>[$£€])?"
    r"(?P<number>[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)"
    r"(?:(?P<minutes>:[0-9]{2})(?![0-9])"
    r"|(?P<suffix>st|nd|rd|th)(?![^\W\d_])"
    r"|(?P<percent>%)"
    r"|(?P<scale>\s(?:" + "|".join(_EN_SCALES) + r"))\b)?"
)

_normaliser: Any = None
_normaliser_lock = Lock()


def has_digit(text: str) -> bool:
    return _DIGIT.search(text) is not None


def spell_numbers(text: str, language: str) -> str:
    """`text` with each number span spelled out in `language` ("vi" or
    "en"); text without a digit is returned unchanged."""

    if not _DIGIT.search(text):
        return text
    if language == "en":
        return _EN_SPAN.sub(lambda match: _glued(text, match, _english(match)), text)
    return _VI_SPAN.sub(lambda match: _glued(text, match, _vietnamese(text, match)), text)


def _glued(text: str, match: re.Match, words: str) -> str:
    """Words for a span written against a letter ("mp3", "5GB") get a space
    on that side, so they are not read as one word with it."""

    start, end = match.span()
    if start and text[start - 1].isalpha():
        words = " " + words
    if end < len(text) and text[end].isalpha():
        words = words + " "
    return words


# ---- Vietnamese --------------------------------------------------------


def _vietnamese_normaliser() -> Any:
    """sea_g2p's normaliser, made once (it loads its dictionary)."""

    global _normaliser
    with _normaliser_lock:
        if _normaliser is None:
            from sea_g2p import Normalizer

            _normaliser = Normalizer("vi")
        return _normaliser


def _vietnamese(text: str, match: re.Match) -> str:
    number = match.group("number")
    tail = match.group("tail") or ""
    glued_before = match.start() > 0 and text[match.start() - 1].isalpha()
    cue_match = None if glued_before else _CUE.search(text, 0, match.start())
    cue = cue_match.group(1) if cue_match else ""
    if match.group("sign"):
        return f"{_vi_number(number, cue)} đô la"
    if tail and tail != "%":
        # A unit glued to the number ("100m2", "50.000đ") is read with it,
        # unless a letter is glued in front too ("A4b"), or sea_g2p cannot.
        unit = None if glued_before else _sea(number + tail, cue)
        return unit if unit is not None else f"{_vi_number(number, cue)} {tail}"
    if tail == "%":
        spoken = _sea(number + tail, cue)
        return spoken if spoken is not None else f"{_vi_number(number, cue)} phần trăm"
    return _vi_number(number, cue)


def _vi_number(number: str, cue: str) -> str:
    if number.isdigit():
        if len(number) >= _DIGIT_RUN:
            return _vi_digits(number)
        if number.startswith("0") and len(number) > 1:
            if len(number) <= 3 and number[1] != "0":
                number = number[1:]  # "04" is "bốn", "050" is "năm mươi"
            else:
                return _vi_digits(number)  # "007", "0123"
    halves = number.split("/")
    if (
        len(halves) == 2
        and all(half.isdigit() and len(half) <= 2 for half in halves)
        and cue.lower() not in _VI_DATE_CUES
    ):
        spoken = _vi_fraction_or_date(int(halves[0]), int(halves[1]))
        if spoken is not None:
            return spoken
    spoken = _sea(number, cue)
    return spoken if spoken is not None else _vi_digits(number)


def _vi_fraction_or_date(top: int, bottom: int) -> str | None:
    """A bare "a/b": "3/4" is "ba phần tư", "14/11" and "3/2" (the street)
    are dates. sea_g2p says "ba trên bốn" for all of them."""

    if 0 < top < bottom <= 10:
        under = "tư" if bottom == 4 else _sea(str(bottom), "")
        over = _sea(str(top), "")
        if under is None or over is None:
            return None
        return f"{over} phần {under}"
    if 1 <= top <= 31 and 1 <= bottom <= 12:
        return _sea(f"{top}/{bottom}", "ngày")
    return None


def _sea(span: str, cue: str) -> str | None:
    """sea_g2p's reading of `span`, read after `cue` when there is one; None
    when its answer still has a digit, markup or nothing at all."""

    normaliser = _vietnamese_normaliser()
    spoken = None
    if cue:
        whole = str(normaliser.normalize(f"{cue} {span}")).strip()
        head = cue.lower() + " "
        if whole.lower().startswith(head):
            spoken = whole[len(head):].strip()
    if spoken is None:
        spoken = str(normaliser.normalize(span)).strip()
    if not spoken or _DIGIT.search(spoken) or "<" in spoken or ">" in spoken:
        return None
    return spoken


def _vi_digits(number: str) -> str:
    """Digit by digit; a separator becomes a pause between words."""

    return " ".join(_VI_DIGITS[int(c)] for c in number if c.isdigit())


# ---- English -----------------------------------------------------------


def _english(match: re.Match) -> str:
    number = match.group("number")
    sign = match.group("sign")
    if sign:
        return _en_money(number, sign, match.group("scale"))
    if match.group("minutes"):
        return _en_clock(number, match.group("minutes")[1:])
    if match.group("suffix") and "." not in number:
        return ordinal(int(number.replace(",", "")))
    spoken = _en_number(number)
    if match.group("percent"):
        return f"{spoken} percent"
    return spoken + (match.group("scale") or "")


def _en_number(number: str) -> str:
    if "," in number:
        number = number.replace(",", "")
    if "." in number:
        return decimal(number)
    if len(number) >= _DIGIT_RUN:
        return _en_digits(number)
    if number.startswith("0") and len(number) > 1:
        if len(number) <= 3 and number[1] != "0":
            number = number[1:]  # "Chapter 04" is "four"
        else:
            return _en_digits(number)  # "007", "0123"
    value = int(number)
    if len(number) == 4 and 1100 <= value <= 2099:
        return year(value)
    return cardinal(value)


def _en_money(number: str, sign: str, scale: str | None) -> str:
    unit, cent = _EN_CURRENCIES[sign]
    if scale:
        return f"{_en_number(number)}{scale} {unit}s"
    whole, _, fraction = number.replace(",", "").partition(".")
    units = int(whole or "0")
    cents = int((fraction + "00")[:2]) if fraction else 0
    if len(fraction) > 2:
        return f"{decimal(whole + '.' + fraction)} {unit}s"
    main = f"{cardinal(units)} {unit}" + ("" if units == 1 else "s")
    if not cents:
        return main
    if not units:
        plural = "pence" if cent == "penny" else f"{cent}s"
        return f"{cardinal(cents)} {cent if cents == 1 else plural}"
    return f"{main} {cardinal(cents)}"


def _en_clock(hours: str, minutes: str) -> str:
    hour = cardinal(int(hours))
    value = int(minutes)
    if value == 0:
        return f"{hour} o'clock"
    if value < 10:
        return f"{hour} oh {_EN_DIGITS[value]}"
    return f"{hour} {cardinal(value)}"


def _en_digits(number: str) -> str:
    return " ".join(_EN_DIGITS[int(c)] for c in number if c.isdigit())
