"""Tabular (civil) Islamic calendar conversion.

This module implements the arithmetic/tabular Islamic calendar, also called
the civil calendar. It is deterministic and round-trips exactly, but it can
differ by a day from observation-based calendars (such as Umm al-Qura), so
every public result is labeled as tabular.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

# Julian Day Number of 1 Muharram 1 AH in the civil (tabular) calendar.
_ISLAMIC_EPOCH_JDN = 1_948_440
# date.toordinal() + this offset == Julian Day Number.
_ORDINAL_TO_JDN = 1_721_425

MONTH_NAMES_AR = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]
MONTH_NAMES_EN = [
    "Muharram", "Safar", "Rabi' al-awwal", "Rabi' al-thani", "Jumada al-ula",
    "Jumada al-akhirah", "Rajab", "Sha'ban", "Ramadan", "Shawwal",
    "Dhu al-Qa'dah", "Dhu al-Hijjah",
]


@dataclass(frozen=True)
class HijriDate:
    """A date in the tabular (civil) Islamic calendar."""

    year: int
    month: int
    day: int

    def isoformat(self) -> str:
        """Return ``YYYY-MM-DD`` with zero padding."""
        return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"

    @property
    def month_name_ar(self) -> str:
        return MONTH_NAMES_AR[self.month - 1]

    @property
    def month_name_en(self) -> str:
        return MONTH_NAMES_EN[self.month - 1]

    def __str__(self) -> str:
        return f"{self.day} {self.month_name_en} {self.year} AH (tabular)"


def is_hijri_leap_year(year: int) -> bool:
    """Return True if *year* is a leap year in the 30-year tabular cycle."""
    return ((11 * year + 14) % 30) < 11


def hijri_month_length(year: int, month: int) -> int:
    """Return the number of days in a tabular Hijri month."""
    if not 1 <= month <= 12:
        raise ValueError("month must be between 1 and 12")
    if month == 12:
        return 30 if is_hijri_leap_year(year) else 29
    return 30 if month % 2 == 1 else 29


def _validate_hijri(year: int, month: int, day: int) -> None:
    if year < 1:
        raise ValueError("Hijri year must be at least 1")
    length = hijri_month_length(year, month)  # also validates month
    if not 1 <= day <= length:
        raise ValueError(f"day must be between 1 and {length} for {year}-{month:02d}")


def hijri_to_jdn(year: int, month: int, day: int) -> int:
    """Convert a tabular Hijri date to a Julian Day Number."""
    _validate_hijri(year, month, day)
    return (
        _ISLAMIC_EPOCH_JDN
        - 1
        + day
        + math.ceil(29.5 * (month - 1))
        + (year - 1) * 354
        + (3 + 11 * year) // 30
    )


def jdn_to_hijri(jdn: int) -> HijriDate:
    """Convert a Julian Day Number to a tabular Hijri date."""
    if jdn < _ISLAMIC_EPOCH_JDN:
        raise ValueError("date is before 1 Muharram 1 AH (tabular)")
    year = (30 * (jdn - _ISLAMIC_EPOCH_JDN)) // 10631 + 1
    # Correct possible off-by-one from the integer approximation.
    while hijri_to_jdn(year + 1, 1, 1) <= jdn:
        year += 1
    while hijri_to_jdn(year, 1, 1) > jdn:
        year -= 1
    month = min(12, math.ceil((jdn - hijri_to_jdn(year, 1, 1)) / 29.5) + 1)
    while month > 1 and hijri_to_jdn(year, month, 1) > jdn:
        month -= 1
    while month < 12 and hijri_to_jdn(year, month + 1, 1) <= jdn:
        month += 1
    day = jdn - hijri_to_jdn(year, month, 1) + 1
    return HijriDate(year=year, month=month, day=day)


def gregorian_to_hijri(value: date) -> HijriDate:
    """Convert a Gregorian ``datetime.date`` to a tabular Hijri date.

    >>> gregorian_to_hijri(date(2023, 7, 19)).isoformat()
    '1445-01-01'
    """
    if not isinstance(value, date):
        raise TypeError("value must be a datetime.date")
    return jdn_to_hijri(value.toordinal() + _ORDINAL_TO_JDN)


def hijri_to_gregorian(year: int, month: int, day: int) -> date:
    """Convert a tabular Hijri date to a Gregorian ``datetime.date``.

    >>> hijri_to_gregorian(1445, 1, 1).isoformat()
    '2023-07-19'
    """
    jdn = hijri_to_jdn(year, month, day)
    return date.fromordinal(jdn - _ORDINAL_TO_JDN)
