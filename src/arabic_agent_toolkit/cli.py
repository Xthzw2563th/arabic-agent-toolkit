"""Command-line interface for arabic-agent-toolkit."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from . import __version__
from .calendar import gregorian_to_hijri, hijri_to_gregorian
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

_EPILOG = """examples:
  arabic-agent-toolkit normalize "السَّلَامُ عَلَيْكُم"
  arabic-agent-toolkit digits "عام 2026" --to arabic-indic
  arabic-agent-toolkit number 2026
  arabic-agent-toolkit slug "ذكاء اصطناعي"
  arabic-agent-toolkit direction "مرحبا بالعالم"
  arabic-agent-toolkit stats "مرحبا بالعالم. كيف حالك؟" --json
  arabic-agent-toolkit hijri 2026-12-22 --to hijri
  arabic-agent-toolkit hijri 1445-01-01 --to gregorian
  arabic-agent-toolkit mcp
"""


def _add_text_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("text", nargs="+", help="Text to process (quote it if it has spaces).")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser (exposed for testing and docs)."""
    parser = argparse.ArgumentParser(
        prog="arabic-agent-toolkit",
        description="Correct Arabic text utilities for AI agents: library, CLI, and MCP server.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("normalize", help="Normalize Arabic text.")
    _add_text_argument(p)
    p.add_argument("--keep-diacritics", action="store_true", help="Keep tashkeel marks.")
    p.add_argument("--keep-tatweel", action="store_true", help="Keep tatweel (ـ).")
    p.add_argument("--no-normalize-alef", action="store_true", help="Keep أ إ آ ٱ as-is.")
    p.add_argument("--keep-alef-maksura", action="store_true", help="Keep ى instead of folding to ي.")
    p.add_argument("--ta-marbuta-to-ha", action="store_true", help="Fold ة to ه (lossy).")
    p.add_argument("--collapse-whitespace", action="store_true", help="Collapse whitespace runs.")

    p = sub.add_parser("digits", help="Convert between digit systems.")
    _add_text_argument(p)
    p.add_argument(
        "--to",
        default="arabic-indic",
        choices=["western", "arabic-indic", "eastern-arabic-indic"],
        help="Target digit system (default: arabic-indic).",
    )

    p = sub.add_parser("number", help="Convert an integer to Arabic words.")
    p.add_argument("number", type=int, help="Integer between -999,999,999 and 999,999,999.")

    p = sub.add_parser("slug", help="Transliterate Arabic text into a URL slug.")
    _add_text_argument(p)

    p = sub.add_parser("direction", help="Detect dominant text direction.")
    _add_text_argument(p)
    p.add_argument("--wrap", action="store_true", help="Print the text wrapped in bidi isolates.")
    p.add_argument("--json", action="store_true", help="Print JSON instead of plain text.")

    p = sub.add_parser("stats", help="Print text statistics.")
    _add_text_argument(p)
    p.add_argument("--json", action="store_true", help="Print JSON instead of plain text.")

    p = sub.add_parser(
        "hijri",
        help="Convert between Gregorian and tabular (civil) Hijri dates.",
    )
    p.add_argument("date", help="ISO date, YYYY-MM-DD.")
    p.add_argument(
        "--to",
        required=True,
        choices=["hijri", "gregorian"],
        help="Convert TO this calendar. Hijri means tabular (civil).",
    )

    sub.add_parser("mcp", help="Run the MCP stdio server (JSON-RPC 2.0, newline-delimited).")
    return parser


def _parse_iso_date(value: str) -> tuple[int, int, int]:
    parts = value.split("-")
    if len(parts) != 3:
        raise ValueError(f"expected YYYY-MM-DD, got {value!r}")
    year, month, day = (int(part) for part in parts)
    return year, month, day


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "mcp":
            from .mcp_server import serve

            return serve()

        if args.command == "number":
            print(number_to_words(args.number))
            return 0

        if args.command == "hijri":
            year, month, day = _parse_iso_date(args.date)
            if args.to == "hijri":
                result = gregorian_to_hijri(date(year, month, day))
                print(f"{result.isoformat()} ({result.month_name_ar}, tabular/civil Hijri)")
            else:
                result_date = hijri_to_gregorian(year, month, day)
                print(f"{result_date.isoformat()} (from tabular/civil Hijri)")
            return 0

        text = " ".join(args.text)
        if args.command == "normalize":
            print(
                normalize_arabic(
                    text,
                    strip_diacritics=not args.keep_diacritics,
                    strip_tatweel=not args.keep_tatweel,
                    normalize_alef=not args.no_normalize_alef,
                    alef_maksura_to_ya=not args.keep_alef_maksura,
                    ta_marbuta_to_ha=args.ta_marbuta_to_ha,
                    collapse_whitespace=args.collapse_whitespace,
                )
            )
        elif args.command == "digits":
            print(convert_digits(text, to=args.to))
        elif args.command == "slug":
            print(slugify_arabic(text))
        elif args.command == "direction":
            if args.wrap:
                print(wrap_bidi(text))
            elif args.json:
                print(
                    json.dumps(
                        {
                            "direction": detect_direction(text),
                            "rtl_ratio": round(rtl_ratio(text), 4),
                            "wrapped": wrap_bidi(text),
                        },
                        ensure_ascii=False,
                    )
                )
            else:
                print(f"{detect_direction(text)} (rtl_ratio={rtl_ratio(text):.2f})")
        elif args.command == "stats":
            stats = text_stats(text)
            if args.json:
                print(json.dumps(stats, ensure_ascii=False))
            else:
                for key, value in stats.items():
                    print(f"{key}: {value}")
    except (TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
