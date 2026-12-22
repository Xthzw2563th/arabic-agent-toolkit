"""Arabic text normalization, digits, slugs, direction, and statistics."""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

DigitSystem = Literal["western", "arabic-indic", "eastern-arabic-indic"]
Direction = Literal["rtl", "ltr", "neutral"]

_DIACRITICS = re.compile(
    "[\u064b-\u065f\u0670\u06d6-\u06dc\u06df-\u06e4\u06e7\u06e8\u06ea-\u06ed]"
)
_TATWEEL = "\u0640"
_ALEF_FORMS = str.maketrans(
    {
        "\u0622": "\u0627",  # آ -> ا
        "\u0623": "\u0627",  # أ -> ا
        "\u0625": "\u0627",  # إ -> ا
        "\u0671": "\u0627",  # ٱ -> ا
        "\u0672": "\u0627",
        "\u0673": "\u0627",
        "\u0675": "\u0627",
    }
)

_WESTERN = "0123456789"
_ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
_EASTERN_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"
_DIGIT_SYSTEMS: dict[str, str] = {
    "western": _WESTERN,
    "latin": _WESTERN,
    "ascii": _WESTERN,
    "arabic-indic": _ARABIC_INDIC,
    "arabic": _ARABIC_INDIC,
    "eastern-arabic-indic": _EASTERN_ARABIC_INDIC,
    "eastern": _EASTERN_ARABIC_INDIC,
    "persian": _EASTERN_ARABIC_INDIC,
}
_ALL_DIGITS = _WESTERN + _ARABIC_INDIC + _EASTERN_ARABIC_INDIC


def normalize_arabic(
    text: str,
    *,
    strip_diacritics: bool = True,
    strip_tatweel: bool = True,
    normalize_alef: bool = True,
    alef_maksura_to_ya: bool = True,
    ta_marbuta_to_ha: bool = False,
    collapse_whitespace: bool = False,
) -> str:
    """Normalize Arabic text for search, matching, and agent tooling.

    The defaults remove vocalization marks (tashkeel) and tatweel, fold the
    alef variants (أ إ آ ٱ) to plain alef (ا), and fold alef maksura (ى) to
    ya (ي). Folding ta marbuta (ة) to ha (ه) is lossy and therefore opt-in.

    >>> normalize_arabic("السَّلَامُ عَلَيْكُم")
    'السلام عليكم'
    >>> normalize_arabic("مدرسةٌ جميلة", ta_marbuta_to_ha=True)
    'مدرسه جميله'
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    result = unicodedata.normalize("NFC", text)
    if strip_diacritics:
        result = _DIACRITICS.sub("", result)
    if strip_tatweel:
        result = result.replace(_TATWEEL, "")
    if normalize_alef:
        result = result.translate(_ALEF_FORMS)
    if alef_maksura_to_ya:
        result = result.replace("ى", "ي")
    if ta_marbuta_to_ha:
        result = result.replace("ة", "ه")
    if collapse_whitespace:
        result = " ".join(result.split())
    return result


def convert_digits(text: str, to: str = "arabic-indic") -> str:
    """Convert every digit in *text* to the requested digit system.

    ``to`` accepts ``"western"`` (0123), ``"arabic-indic"`` (٠١٢٣), and
    ``"eastern-arabic-indic"`` (۰۱۲۳), plus a few obvious aliases. Non-digit
    characters are left untouched.

    >>> convert_digits("عام 2026", to="arabic-indic")
    'عام ٢٠٢٦'
    >>> convert_digits("٢٠٢٦", to="western")
    '2026'
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    try:
        target = _DIGIT_SYSTEMS[to.lower()]
    except KeyError:
        choices = ", ".join(sorted(set(_DIGIT_SYSTEMS)))
        raise ValueError(f"unknown digit system {to!r}; choose one of: {choices}") from None
    table: dict[int, str] = {}
    for system in (_WESTERN, _ARABIC_INDIC, _EASTERN_ARABIC_INDIC):
        for index, char in enumerate(system):
            table[ord(char)] = target[index]
    return text.translate(table)


# A deliberately simple, deterministic, letter-by-letter transliteration.
# It is meant for stable URL slugs, not for linguistic transcription.
_TRANSLITERATION: dict[str, str] = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ٱ": "a", "ب": "b", "پ": "p",
    "ت": "t", "ث": "th", "ج": "j", "چ": "ch", "ح": "h", "خ": "kh",
    "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "ژ": "zh", "س": "s",
    "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a",
    "غ": "gh", "ف": "f", "ڤ": "v", "ق": "q", "ك": "k", "گ": "g",
    "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "a", "و": "w",
    "ؤ": "w", "ي": "y", "ى": "a", "ئ": "y", "ء": "",
}


def slugify_arabic(text: str, *, separator: str = "-") -> str:
    """Turn Arabic (or mixed) text into a lowercase URL slug.

    Arabic letters are transliterated with a fixed table, Arabic-Indic digits
    become Western digits, and every run of non-alphanumeric characters
    becomes a single separator.

    >>> slugify_arabic("ذكاء اصطناعي ٢٠٢٦!")
    'dhka-astnaay-2026'
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if len(separator) != 1:
        raise ValueError("separator must be a single character")
    cleaned = normalize_arabic(
        text, alef_maksura_to_ya=False, ta_marbuta_to_ha=False
    )
    cleaned = convert_digits(cleaned, to="western")
    pieces: list[str] = []
    for char in cleaned:
        if char in _TRANSLITERATION:
            pieces.append(_TRANSLITERATION[char])
        elif char.isascii() and char.isalnum():
            pieces.append(char.lower())
        else:
            pieces.append(separator)
    slug = re.sub(re.escape(separator) + r"+", separator, "".join(pieces))
    return slug.strip(separator)


def _is_rtl_char(char: str) -> bool:
    code = ord(char)
    return (
        0x0590 <= code <= 0x05FF  # Hebrew
        or 0x0600 <= code <= 0x06FF  # Arabic
        or 0x0750 <= code <= 0x077F  # Arabic Supplement
        or 0x08A0 <= code <= 0x08FF  # Arabic Extended-A
        or 0xFB1D <= code <= 0xFDFF  # Hebrew/Arabic presentation forms-A
        or 0xFE70 <= code <= 0xFEFF  # Arabic presentation forms-B
    )


def _is_ltr_char(char: str) -> bool:
    if not char.isalpha():
        return False
    code = ord(char)
    return code < 0x0590 or 0x1E00 <= code <= 0x1EFF


def rtl_ratio(text: str) -> float:
    """Return the share of directional characters that are right-to-left.

    Digits, spaces, and punctuation are ignored. Text with no directional
    characters returns ``0.0``.
    """
    rtl = sum(1 for char in text if _is_rtl_char(char) and char.isalpha())
    ltr = sum(1 for char in text if _is_ltr_char(char))
    total = rtl + ltr
    return rtl / total if total else 0.0


def detect_direction(text: str) -> Direction:
    """Detect the dominant text direction: ``"rtl"``, ``"ltr"``, or ``"neutral"``."""
    ratio = rtl_ratio(text)
    if ratio == 0.0:
        # Distinguish "pure LTR" from "no directional characters at all".
        return "ltr" if any(_is_ltr_char(char) for char in text) else "neutral"
    return "rtl" if ratio >= 0.5 else "ltr"


def wrap_bidi(text: str, direction: Direction | None = None) -> str:
    """Wrap *text* in Unicode bidi isolates so it embeds safely in other text.

    RTL text gets U+2067 RIGHT-TO-LEFT ISOLATE, LTR text gets U+2066
    LEFT-TO-RIGHT ISOLATE, and both are closed with U+2069 POP DIRECTIONAL
    ISOLATE. Neutral text is returned unchanged unless a direction is given.
    """
    resolved = direction or detect_direction(text)
    if resolved == "rtl":
        return "\u2067" + text + "\u2069"
    if resolved == "ltr":
        return "\u2066" + text + "\u2069"
    return text


_ARABIC_LETTER = re.compile(r"[\u0621-\u064a\u066e-\u06d3\u06fa-\u06fc\u06ff]")
_SENTENCE_SPLIT = re.compile(r"[.!?؟…]+(?:\s|$)")


def text_stats(text: str, *, words_per_minute: int = 150) -> dict[str, object]:
    """Compute basic statistics for Arabic or mixed text.

    Returns character/word/sentence counts, the number of words containing
    Arabic letters, the dominant direction, the RTL ratio, and a reading-time
    estimate (150 words per minute by default).
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if words_per_minute <= 0:
        raise ValueError("words_per_minute must be positive")
    words = text.split()
    sentences = [part for part in _SENTENCE_SPLIT.split(text.strip()) if part.strip()]
    reading_seconds = round(len(words) / words_per_minute * 60) if words else 0
    return {
        "chars": len(text),
        "chars_no_spaces": sum(1 for char in text if not char.isspace()),
        "words": len(words),
        "arabic_words": sum(1 for word in words if _ARABIC_LETTER.search(word)),
        "sentences": len(sentences),
        "lines": len(text.splitlines()) if text else 0,
        "direction": detect_direction(text),
        "rtl_ratio": round(rtl_ratio(text), 4),
        "reading_time_seconds": reading_seconds,
        "reading_time_minutes": round(reading_seconds / 60, 2),
    }
