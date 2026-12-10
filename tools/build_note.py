"""Build notes/reading-structured-data/index.html from the template and the measured payloads.

Usage: python -X utf8 tools/build_note.py <dir with raw.html aria.txt structured.txt runs.json>
The payload files come from a rerun of the turbo-browser-mcp v0.7.6 test fixture (test/v076.test.mjs).
"""
import html
import json
import pathlib
import re
import sys

import tiktoken

src = pathlib.Path(sys.argv[1])
root = pathlib.Path(__file__).resolve().parent.parent
enc = tiktoken.get_encoding("o200k_base")

raw = (src / "raw.html").read_text(encoding="utf8")
aria = (src / "aria.txt").read_text(encoding="utf8")
structured = (src / "structured.txt").read_text(encoding="utf8")
runs = json.loads((src / "runs.json").read_text(encoding="utf8"))["runs"]


def tok(s):
    return len(enc.encode(s))


def esc_mark(s, word):
    out = html.escape(s)
    return out.replace(word, f"<mark>{word}</mark>")


counts = {"raw": tok(raw), "aria": tok(aria), "structured": tok(structured)}
first_ms = round(runs[0])
warm = sorted(runs[1:])
warm_ms = f"{warm[0]:.1f}–{warm[-1]:.1f}".replace("–", " to ")

pretty = json.dumps(json.loads(structured), indent=2, ensure_ascii=False)

tpl = (root / "tools" / "note_template.html").read_text(encoding="utf8")
fill = {
    "RAW_TOK": f"{counts['raw']:,}",
    "ARIA_TOK": f"{counts['aria']:,}",
    "ST_TOK": f"{counts['structured']:,}",
    "RAW_N": str(counts["raw"]),
    "ARIA_N": str(counts["aria"]),
    "ST_N": str(counts["structured"]),
    "RAW_CHARS": f"{len(raw):,}",
    "ARIA_CHARS": f"{len(aria):,}",
    "ST_CHARS": f"{len(structured):,}",
    "RAW_BODY": esc_mark(raw, "stockCount"),
    "ARIA_BODY": html.escape(aria),
    "ST_BODY": esc_mark(structured, "stockCount"),
    "ST_PRETTY": esc_mark(pretty, "stockCount"),
    "FIRST_MS": str(first_ms),
    "WARM_MS": warm_ms,
    "PCT_VS_ARIA": f"{100 * (1 - counts['structured'] / counts['aria']):.1f}",
}
for k, v in fill.items():
    tpl = tpl.replace("{{" + k + "}}", v)
left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
assert not left, left
out = root / "notes" / "reading-structured-data" / "index.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(tpl, encoding="utf8")
print(out, counts, first_ms, warm_ms)
