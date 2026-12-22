"""arabic-agent-toolkit: correct Arabic text utilities for AI agents.

Zero-dependency Python library, CLI, and MCP stdio server.
"""

from .calendar import HijriDate, gregorian_to_hijri, hijri_to_gregorian
from .numbers import number_to_words
from .text import (
    convert_digits,
    detect_direction,
    normalize_arabic,
    rtl_ratio,
    slugify_arabic,
    text_stats,
    wrap_bidi,
)

__version__ = "0.1.0"

__all__ = [
    "HijriDate",
    "__version__",
    "convert_digits",
    "detect_direction",
    "gregorian_to_hijri",
    "hijri_to_gregorian",
    "normalize_arabic",
    "number_to_words",
    "rtl_ratio",
    "slugify_arabic",
    "text_stats",
    "wrap_bidi",
]
