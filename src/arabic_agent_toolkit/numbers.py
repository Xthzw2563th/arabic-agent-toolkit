"""Arabic number-to-words conversion for integers."""

from __future__ import annotations

MAX_NUMBER = 999_999_999

_ONES = [
    "صفر", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة",
    "ستة", "سبعة", "ثمانية", "تسعة", "عشرة",
]
_TEENS = [
    "عشرة", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر",
    "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر",
]
_TENS = {
    20: "عشرون", 30: "ثلاثون", 40: "أربعون", 50: "خمسون",
    60: "ستون", 70: "سبعون", 80: "ثمانون", 90: "تسعون",
}
_HUNDREDS = {
    100: "مائة", 200: "مائتان", 300: "ثلاثمائة", 400: "أربعمائة",
    500: "خمسمائة", 600: "ستمائة", 700: "سبعمائة", 800: "ثمانمائة",
    900: "تسعمائة",
}


def _below_hundred(value: int) -> str:
    """Words for 1..99."""
    if value < 10:
        return _ONES[value]
    if value < 20:
        return _TEENS[value - 10]
    tens, ones = divmod(value, 10)
    if ones == 0:
        return _TENS[tens * 10]
    return f"{_ONES[ones]} و{_TENS[tens * 10]}"


def _below_thousand(value: int) -> str:
    """Words for 1..999."""
    hundreds, rest = divmod(value, 100)
    parts: list[str] = []
    if hundreds:
        parts.append(_HUNDREDS[hundreds * 100])
    if rest:
        parts.append(_below_hundred(rest))
    return " و".join(parts)


def _group(value: int, singular: str, dual: str, plural: str, accusative: str) -> str:
    """Words for one thousands/millions group (value is 1..999)."""
    if value == 1:
        return singular
    if value == 2:
        return dual
    if 3 <= value <= 10:
        return f"{_ONES[value]} {plural}"
    if 11 <= value <= 99:
        return f"{_below_hundred(value)} {accusative}"
    # 100..999: the counted noun follows the final component, e.g.
    # مائة ألف (100), مائة وألف (101), مائة وثلاثة آلاف (103),
    # مائة وثلاثة وعشرون ألفًا (123).
    hundreds, rest = divmod(value, 100)
    head = _HUNDREDS[hundreds * 100]
    if rest == 0:
        return f"{head} {singular}"
    if rest == 1:
        return f"{head} و{singular}"
    if rest == 2:
        return f"{head} و{dual}"
    if 3 <= rest <= 10:
        return f"{head} و{_ONES[rest]} {plural}"
    return f"{head} و{_below_hundred(rest)} {accusative}"


def number_to_words(number: int) -> str:
    """Convert an integer to Arabic words (masculine form).

    Supports ``-999,999,999`` through ``999,999,999``.

    >>> number_to_words(0)
    'صفر'
    >>> number_to_words(42)
    'اثنان وأربعون'
    >>> number_to_words(2026)
    'ألفان وستة وعشرون'
    >>> number_to_words(1_000_000)
    'مليون'
    """
    if isinstance(number, bool) or not isinstance(number, int):
        raise TypeError("number must be an integer")
    if abs(number) > MAX_NUMBER:
        raise ValueError(f"number must be between -{MAX_NUMBER} and {MAX_NUMBER}")
    if number == 0:
        return _ONES[0]
    if number < 0:
        return "سالب " + number_to_words(-number)

    millions, remainder = divmod(number, 1_000_000)
    thousands, units = divmod(remainder, 1_000)

    parts: list[str] = []
    if millions:
        parts.append(_group(millions, "مليون", "مليونان", "ملايين", "مليونًا"))
    if thousands:
        parts.append(_group(thousands, "ألف", "ألفان", "آلاف", "ألفًا"))
    if units:
        parts.append(_below_thousand(units))
    return " و".join(parts)
