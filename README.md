# arabic-agent-toolkit

[![CI](https://github.com/Xthzw2563th/arabic-agent-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Xthzw2563th/arabic-agent-toolkit/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**Your AI agent can write Arabic — but can it normalize it, count it, slugify
it, and convert its dates without hallucinating?**

`arabic-agent-toolkit` gives agents (and humans) correct, deterministic Arabic
text utilities as a **zero-dependency Python library, a CLI, and an MCP stdio
server**. No API keys, no model calls, no guessing: the same input always
produces the same output, and every function is covered by tests.

```python
from arabic_agent_toolkit import normalize_arabic, number_to_words, slugify_arabic

normalize_arabic("السَّلَامُ عَلَيْكُم")   # 'السلام عليكم'
number_to_words(2026)                    # 'ألفان وستة وعشرون'
slugify_arabic("ذكاء اصطناعي ٢٠٢٦")     # 'dhka-astnaay-2026'
```

## Why?

LLMs are surprisingly unreliable at mechanical Arabic text work: stripping
tashkeel, folding alef forms, converting ٢٠٢٦ ↔ 2026, spelling numbers in
words, detecting RTL text, or converting Hijri dates. This toolkit turns
those into tools your agent can call instead of improvising.

## Install

From GitHub:

```bash
pip install git+https://github.com/Xthzw2563th/arabic-agent-toolkit.git
```

Requires Python 3.10+. There are no runtime dependencies.

## Quickstart (library)

```python
from datetime import date

from arabic_agent_toolkit import (
    convert_digits,
    detect_direction,
    gregorian_to_hijri,
    normalize_arabic,
    number_to_words,
    slugify_arabic,
    text_stats,
    wrap_bidi,
)

normalize_arabic("أهلًا وسهلًا بمدرسةِ النورِ", ta_marbuta_to_ha=True)
# 'اهلا وسهلا بمدرسه النور'

convert_digits("عام 2026", to="arabic-indic")        # 'عام ٢٠٢٦'
convert_digits("٢٠٢٦", to="eastern-arabic-indic")    # '۲۰۲۶'
number_to_words(123456)
# 'مائة وثلاثة وعشرون ألفًا وأربعمائة وستة وخمسون'
slugify_arabic("مشروع ذكاء اصطناعي")                # 'mshrwa-dhka-astnaay'
detect_direction("مرحبا بالعالم")                    # 'rtl'
wrap_bidi("مرحبا")                                   # bidi-isolate wrapped
text_stats("مرحبا بالعالم. كيف حالك؟")
# {'chars': 24, 'words': 4, 'arabic_words': 4, 'sentences': 2,
#  'direction': 'rtl', 'rtl_ratio': 1.0, 'reading_time_seconds': 2, ...}
gregorian_to_hijri(date(2023, 7, 19)).isoformat()    # '1445-01-01' (tabular)
```

## Quickstart (CLI)

```bash
arabic-agent-toolkit normalize "السَّلَامُ عَلَيْكُم"
# السلام عليكم

arabic-agent-toolkit digits "عام 2026" --to arabic-indic
# عام ٢٠٢٦

arabic-agent-toolkit number 2026
# ألفان وستة وعشرون

arabic-agent-toolkit slug "ذكاء اصطناعي"
# dhka-astnaay

arabic-agent-toolkit direction "مرحبا بالعالم"
# rtl (rtl_ratio=1.00)

arabic-agent-toolkit stats "مرحبا بالعالم. كيف حالك؟" --json
arabic-agent-toolkit hijri 2026-12-22 --to hijri
arabic-agent-toolkit hijri 1445-01-01 --to gregorian
arabic-agent-toolkit --help
```

`python -m arabic_agent_toolkit ...` works too.

## Quickstart (MCP server)

Run the Model Context Protocol server over stdio:

```bash
arabic-agent-toolkit mcp
```

Add it to Claude Code, Cursor, or any MCP client:

```json
{
  "mcpServers": {
    "arabic-agent-toolkit": {
      "command": "arabic-agent-toolkit",
      "args": ["mcp"]
    }
  }
}
```

The server speaks JSON-RPC 2.0 (newline-delimited) and exposes eight tools:
`normalize_arabic`, `convert_digits`, `number_to_words`, `slugify_arabic`,
`detect_direction`, `text_stats`, `gregorian_to_hijri`, and
`hijri_to_gregorian`.

## Features

| Feature | Library | CLI | MCP tool |
| --- | --- | --- | --- |
| Normalize Arabic (diacritics, tatweel, alef forms, ى→ي, optional ة→ه) | `normalize_arabic` | `normalize` | `normalize_arabic` |
| Digits: Western ↔ Arabic-Indic (٠١٢٣) ↔ Eastern Arabic-Indic (۰۱۲۳) | `convert_digits` | `digits` | `convert_digits` |
| Number to Arabic words (0 … 999,999,999, negatives too) | `number_to_words` | `number` | `number_to_words` |
| Arabic → URL slug via transliteration | `slugify_arabic` | `slug` | `slugify_arabic` |
| RTL detection, RTL ratio, bidi-isolate wrapping | `detect_direction`, `rtl_ratio`, `wrap_bidi` | `direction` | `detect_direction` |
| Text stats + reading-time estimate | `text_stats` | `stats` | `text_stats` |
| Gregorian ↔ Hijri (tabular/civil) conversion | `gregorian_to_hijri`, `hijri_to_gregorian` | `hijri` | `gregorian_to_hijri`, `hijri_to_gregorian` |

## Limitations

- **Hijri dates are tabular (civil), not observation-based.** They are
  deterministic and round-trip exactly, but can differ by a day from the
  Umm al-Qura or local moon-sighting calendars. Every result is labeled
  "tabular".
- **Slug transliteration is letter-by-letter**, designed for stable URLs,
  not linguistic transcription (e.g. `السلام` → `alslam`).
- **Number-to-words uses the masculine form** and covers integers up to
  999,999,999. Fractions and ordinals are not supported yet.
- Normalization is intentionally conservative: it does not stem, lemmatize,
  or correct spelling.

## Development

```bash
git clone https://github.com/Xthzw2563th/arabic-agent-toolkit.git
cd arabic-agent-toolkit
pip install -e .
python -m unittest discover -s tests -v
python examples/demo.py
```

## قسم عربي

أدوات عربية صحيحة وحتمية لوكلاء الذكاء الاصطناعي، بدون أي مكتبات خارجية:
تطبيع النص العربي (إزالة التشكيل والتطويل وتوحيد الألف)، التحويل بين
الأرقام الغربية والعربية المشرقية والمغربية، كتابة الأعداد بالحروف حتى
٩٩٩٬٩٩٩٬٩٩٩، تحويل النص إلى رابط URL، كشف اتجاه النص RTL، إحصائيات النص
ووقت القراءة، والتحويل بين التاريخين الميلادي والهجري (التقويم الحسابي
المدني). تعمل كمكتبة بايثون، ومن سطر الأوامر، وكخادم MCP يتصل بـ Claude
Code وCursor وغيرهما.

```bash
pip install git+https://github.com/Xthzw2563th/arabic-agent-toolkit.git
arabic-agent-toolkit normalize "السَّلَامُ عَلَيْكُم"
```

ملاحظة: التاريخ الهجري هنا حسابي (مدني)، وقد يختلف بيوم عن تقويم أم القرى
أو رؤية الهلال.

## License

MIT — see [LICENSE](LICENSE).
