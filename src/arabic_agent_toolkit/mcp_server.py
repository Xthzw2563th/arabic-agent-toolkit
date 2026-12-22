"""A zero-dependency MCP server speaking JSON-RPC 2.0 over stdio.

Messages are newline-delimited JSON, as used by the Model Context Protocol
stdio transport. The server implements ``initialize``, ``ping``,
``tools/list``, and ``tools/call``; notifications receive no response.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any, Callable, TextIO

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

PROTOCOL_VERSION = "2024-11-05"


def _tool(name: str, description: str, properties: dict[str, Any],
          required: list[str]) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


_TEXT = {"type": "string", "description": "Input text."}

TOOLS: list[dict[str, Any]] = [
    _tool(
        "normalize_arabic",
        "Normalize Arabic text: strip diacritics/tatweel, fold alef forms and "
        "alef maksura. Optionally fold ta marbuta to ha.",
        {
            "text": _TEXT,
            "strip_diacritics": {"type": "boolean", "default": True},
            "strip_tatweel": {"type": "boolean", "default": True},
            "normalize_alef": {"type": "boolean", "default": True},
            "alef_maksura_to_ya": {"type": "boolean", "default": True},
            "ta_marbuta_to_ha": {"type": "boolean", "default": False},
            "collapse_whitespace": {"type": "boolean", "default": False},
        },
        ["text"],
    ),
    _tool(
        "convert_digits",
        "Convert digits between western (0123), arabic-indic (٠١٢٣), and "
        "eastern-arabic-indic (۰۱۲۳).",
        {
            "text": _TEXT,
            "to": {
                "type": "string",
                "enum": ["western", "arabic-indic", "eastern-arabic-indic"],
                "default": "arabic-indic",
            },
        },
        ["text"],
    ),
    _tool(
        "number_to_words",
        "Convert an integer between -999,999,999 and 999,999,999 to Arabic words.",
        {"number": {"type": "integer"}},
        ["number"],
    ),
    _tool(
        "slugify_arabic",
        "Transliterate Arabic text into a lowercase URL slug.",
        {"text": _TEXT},
        ["text"],
    ),
    _tool(
        "detect_direction",
        "Detect dominant text direction (rtl/ltr/neutral), RTL ratio, and a "
        "bidi-isolate-wrapped copy of the text.",
        {"text": _TEXT},
        ["text"],
    ),
    _tool(
        "text_stats",
        "Character, word, Arabic-word, and sentence counts plus direction "
        "and a reading-time estimate.",
        {"text": _TEXT},
        ["text"],
    ),
    _tool(
        "gregorian_to_hijri",
        "Convert a Gregorian ISO date (YYYY-MM-DD) to the tabular (civil) "
        "Islamic calendar. Tabular dates can differ by a day from "
        "observation-based calendars.",
        {"date": {"type": "string", "description": "ISO date, e.g. 2026-12-22."}},
        ["date"],
    ),
    _tool(
        "hijri_to_gregorian",
        "Convert a tabular (civil) Hijri date to a Gregorian ISO date. "
        "Tabular dates can differ by a day from observation-based calendars.",
        {
            "year": {"type": "integer"},
            "month": {"type": "integer", "minimum": 1, "maximum": 12},
            "day": {"type": "integer", "minimum": 1, "maximum": 30},
        },
        ["year", "month", "day"],
    ),
]


def _gregorian_to_hijri(args: dict[str, Any]) -> dict[str, Any]:
    result = gregorian_to_hijri(date.fromisoformat(str(args["date"])))
    return {
        "hijri": result.isoformat(),
        "year": result.year,
        "month": result.month,
        "day": result.day,
        "month_name_ar": result.month_name_ar,
        "month_name_en": result.month_name_en,
        "calendar": "tabular (civil) Islamic",
    }


def _hijri_to_gregorian(args: dict[str, Any]) -> dict[str, Any]:
    result = hijri_to_gregorian(int(args["year"]), int(args["month"]), int(args["day"]))
    return {"gregorian": result.isoformat(), "calendar": "tabular (civil) Islamic"}


_HANDLERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "normalize_arabic": lambda a: normalize_arabic(
        a["text"],
        strip_diacritics=a.get("strip_diacritics", True),
        strip_tatweel=a.get("strip_tatweel", True),
        normalize_alef=a.get("normalize_alef", True),
        alef_maksura_to_ya=a.get("alef_maksura_to_ya", True),
        ta_marbuta_to_ha=a.get("ta_marbuta_to_ha", False),
        collapse_whitespace=a.get("collapse_whitespace", False),
    ),
    "convert_digits": lambda a: convert_digits(a["text"], to=a.get("to", "arabic-indic")),
    "number_to_words": lambda a: number_to_words(a["number"]),
    "slugify_arabic": lambda a: slugify_arabic(a["text"]),
    "detect_direction": lambda a: {
        "direction": detect_direction(a["text"]),
        "rtl_ratio": round(rtl_ratio(a["text"]), 4),
        "wrapped": wrap_bidi(a["text"]),
    },
    "text_stats": lambda a: text_stats(a["text"]),
    "gregorian_to_hijri": _gregorian_to_hijri,
    "hijri_to_gregorian": _hijri_to_gregorian,
}


class JsonRpcError(Exception):
    """An error that maps directly onto a JSON-RPC error response."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def handle_message(message: Any) -> dict[str, Any] | None:
    """Handle one decoded JSON-RPC message; return a response or ``None``.

    ``None`` is returned for notifications, which must not be answered.
    """
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid Request")
    method = message.get("method")
    message_id = message.get("id")
    is_notification = "id" not in message
    if not isinstance(method, str):
        return None if is_notification else _error(message_id, -32600, "Invalid Request")
    params = message.get("params") or {}
    if not isinstance(params, dict):
        return None if is_notification else _error(message_id, -32602, "Invalid params")

    try:
        if method == "initialize":
            result: Any = {
                "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "arabic-agent-toolkit", "version": __version__},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            result = _call_tool(params)
        elif is_notification:
            return None  # e.g. notifications/initialized, notifications/cancelled
        else:
            raise JsonRpcError(-32601, f"Method not found: {method}")
    except JsonRpcError as exc:
        return None if is_notification else _error(message_id, exc.code, exc.message)

    if is_notification:
        return None
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _call_tool(params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    arguments = params.get("arguments") or {}
    if not isinstance(arguments, dict):
        raise JsonRpcError(-32602, "Invalid params: arguments must be an object")
    handler = _HANDLERS.get(name) if isinstance(name, str) else None
    if handler is None:
        raise JsonRpcError(-32602, f"Unknown tool: {name!r}")
    try:
        value = handler(arguments)
    except (KeyError, TypeError, ValueError) as exc:
        return {
            "content": [{"type": "text", "text": f"Error: {exc}"}],
            "isError": True,
        }
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": False}


def _error(message_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    }


def serve(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run the MCP stdio loop until EOF. Returns a process exit code."""
    source = stdin if stdin is not None else sys.stdin
    sink = stdout if stdout is not None else sys.stdout
    for line in source:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response: dict[str, Any] | None = _error(None, -32700, "Parse error")
        else:
            response = handle_message(message)
        if response is not None:
            sink.write(json.dumps(response, ensure_ascii=False) + "\n")
            sink.flush()
    return 0


def main() -> int:
    """Console entry point for the MCP server."""
    return serve()
