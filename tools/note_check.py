"""Check a lightwren note against what HN rewards (study of 54,854 stories, 60 days to 12/12/2026).

Usage: python -X utf8 tools/note_check.py notes/<slug>/index.html ["Title as it will be submitted"]
Layer 2 of the note pipeline (layer 1 is slop_lint.py, layer 3 a read-through with stop-slop/humanizer,
layer 4 an independent review). Exit code 1 when a hard rule fails.
"""
import html
import re
import sys

AI_TITLE = re.compile(r"\b(AI|LLMs?|GPT|Claude|agents?|agentic|MCP)\b")
MARKETING = re.compile(r"\b(best|ultimate|revolution\w*|10x|game.?changer|powerful|seamless|effortless|blazing)\b", re.I)
STOCK = re.compile(r"(?i)\b(delve|crucial|leverage|seamless|robust|landscape|tapestry|pivotal|game.?changer|unlock|empower|in today's|testament|showcase|vibrant|meticulous)\b")
CONTRAST = re.compile(r"(?i)\b(isn't|is not|not just|not only|not merely)\b[^.]{0,60}\b(it's|but|it is)\b")


def prose(page):
    m = re.search(r"(?is)<article[^>]*>(.*?)</article>", page) or re.search(r"(?is)<main[^>]*>(.*?)</main>", page)
    core = m.group(1) if m else page
    core = re.sub(r"(?is)<(pre|code|script|style|figure|table|svg)[^>]*>.*?</\1>", " ", core)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", core))).strip(), core


def main():
    path = sys.argv[1]
    title = sys.argv[2] if len(sys.argv) > 2 else None
    page = open(path, encoding="utf8").read()
    text, core = prose(page)
    words = len(text.split())
    per1k = lambda n: 1000 * n / max(words, 1)
    first = len(re.findall(r"\b(I|my|me|I'm|I've|I'd)\b", text))
    rows, hard = [], False

    def row(name, value, ok, target, is_hard=False):
        nonlocal hard
        hard |= is_hard and not ok
        rows.append(f"{'OK  ' if ok else ('FAIL' if is_hard else 'WARN')}  {name:<32} {value:<12} target {target}")

    row("prose words", words, 900 <= words <= 1800, "900-1800 (HN hits median 1,352)")
    row("first person per 1k words", f"{per1k(first):.1f}", per1k(first) >= 4, ">= 4 (hits 7.5, misses 0.8)")
    row("em/en dashes in prose", text.count("—") + text.count(" – "), text.count("—") + text.count(" – ") == 0, "0", True)
    row("stock AI words", len(STOCK.findall(text)), not STOCK.search(text), "0", True)
    row("not-X-but-Y contrasts", len(CONTRAST.findall(text)), len(CONTRAST.findall(text)) <= 1, "<= 1")
    paras = [p for p in (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in re.findall(r"(?is)<p[^>]*>(.*?)</p>", core)) if len(p.split()) >= 8]
    if paras:
        fw = len(paras[0].split())
        row("first paragraph words", fw, fw <= 60, "<= 60, says what happened")
    row("has a date", bool(re.search(r"<time|datetime=", page)), bool(re.search(r"<time|datetime=", page)), "yes")
    if title:
        tw = len(title.split())
        row("title words", tw, 5 <= tw <= 11, "5-11")
        row("title AI/MCP/agent words", bool(AI_TITLE.search(title)), not AI_TITLE.search(title), "none (AI titles 0.100 vs 0.141, MCP 0.056)")
        row("title marketing words", bool(MARKETING.search(title)), not MARKETING.search(title), "none", True)
        row("title has a number or concrete object", bool(re.search(r"\d|\$", title)), bool(re.search(r"\d|\$", title)), "number helps (0.166 vs 0.133)")
        row("title starts Show HN", title.startswith("Show HN"), not title.startswith("Show HN"), "prefer a plain article title (Show HN 0.062)")
    print("\n".join(rows))
    print("\nPost at 00:00-11:00 VN (best 06h), Sat/Sun best; avoid 13:00-20:00 VN.")
    sys.exit(1 if hard else 0)


if __name__ == "__main__":
    main()
