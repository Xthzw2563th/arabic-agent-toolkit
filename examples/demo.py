"""Small demo of arabic-agent-toolkit.

Run after installing the package (``pip install .`` from the repo root):

    python examples/demo.py
"""

from datetime import date

from arabic_agent_toolkit import (
    convert_digits,
    detect_direction,
    gregorian_to_hijri,
    normalize_arabic,
    number_to_words,
    slugify_arabic,
    text_stats,
)

TEXT = "السَّلَامُ عَلَيْكُم! أهلًا بكم في عام 2026."

print("original:      ", TEXT)
print("normalized:    ", normalize_arabic(TEXT))
print("arabic digits: ", convert_digits(TEXT, to="arabic-indic"))
print("2026 in words: ", number_to_words(2026))
print("slug:          ", slugify_arabic("ذكاء اصطناعي بالعربية"))
print("direction:     ", detect_direction(TEXT))
print("stats:         ", text_stats(TEXT))
print("today (Hijri): ", gregorian_to_hijri(date.today()), "| tabular/civil")
