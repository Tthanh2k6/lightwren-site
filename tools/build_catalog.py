"""Rebuild the "All tools" catalog block in index.html (between the CATALOG markers)
and the icon sprite. Edit TOOLS here, then: python -X utf8 tools/build_catalog.py"""
import pathlib, re, html

ROOT = pathlib.Path(__file__).resolve().parents[1]
GH = "https://github.com/Tthanh2k6/"

CATS = [
    ("agents", "Agents and browsers"),
    ("security", "Supabase security"),
    ("automation", "Automation and data"),
    ("mobile", "Mobile"),
    ("business", "Small business"),
    ("lab", "Experiments"),
]

# (category, name, url, one line, tags, glyph)
TOOLS = [
    ("agents", "cdp-share", GH + "cdp-share", "Lets several tools share one approved Chrome debugging connection instead of each opening their own.", "npm", "link"),
    ("agents", "mcp-diet", GH + "mcp-diet", "Shows how much of an agent's context goes to tools and skills before you type anything. Written after finding 1,587 skills loaded on every prompt.", "npm · CLI", "gauge"),
    ("agents", "turbo-desktop", GH + "turbo-desktop", "Drives Windows apps through UI Automation and OCR instead of sending screenshots.", "MCP · Python", "window"),
    ("agents", "turbo-android", GH + "turbo-android", "Drives an Android phone over ADB without root, with deny zones for banking and password screens.", "MCP · Node", "phone"),
    ("agents", "remote-contract-jobs", GH + "remote-contract-jobs", "Remote contract and part-time developer jobs from public feeds, filtered for location, video-call and ID-document blockers.", "CLI · MCP", "case"),
    ("agents", "chatbot-eval-harness", GH + "chatbot-eval-harness", "Tests an AI docs chatbot the way a QA engineer would: Playwright end-to-end tests and 40 promptfoo evals behind a CI gate.", "Playwright · promptfoo", "bubble"),
    ("security", "supabase-rls-plugin", GH + "supabase-rls-plugin", "Cursor plugin with Supabase RLS rules, a quick-check skill and a read-only MCP server.", "Cursor", "plug"),
    ("security", "supabase-multitenant-rls", GH + "supabase-multitenant-rls", "Reference migration and tests for tenant isolation on a shared Postgres schema.", "SQL · tests", "layers"),
    ("automation", "n8n-vn-sme-pack", GH + "n8n-vn-sme-pack", "n8n workflows for Vietnamese shops, plus an audit script that flags workflows with no error handling.", "n8n", "flow"),
    ("automation", "n8n-retry-after", GH + "n8n-retry-after", "Handles HTTP Retry-After in n8n: an importable retry loop, a Code node snippet and plain JS with tests.", "n8n · JS", "retry"),
    ("automation", "n8n-lead-followup-drafts", GH + "n8n-lead-followup-drafts", "Writes follow-up emails from a Google Sheet as Gmail drafts. It never sends, and re-runs don't create duplicates.", "n8n", "mail"),
    ("automation", "web-scraping-showcase", GH + "web-scraping-showcase", "Scraping and hidden JSON API examples in Python: async httpx, Playwright and an XHR sniffer.", "Python", "brackets"),
    ("automation", "market-data-pipeline", GH + "market-data-pipeline", "Free market data (indices, FX, crypto, commodities, bonds) into Supabase on a schedule, with validation.", "Python · Supabase", "chart"),
    ("automation", "ai-automation-and-rag-toolkit", GH + "ai-automation-and-rag-toolkit", "Hybrid RAG search (BM25 plus vectors), FastAPI structured outputs, Apps Script route planning and RLS tests.", "Python", "search"),
    ("automation", "discord-membership-bot", GH + "discord-membership-bot", "Keeps a paid Discord role in sync with Stripe, Whop or Zapier/Make subscriptions and posts Shopify order alerts.", "Node", "chat"),
    ("automation", "Apify Actors (5)", GH + "?tab=repositories&q=apify", "Price and stock monitor, lead enricher, clinic contact enricher, route optimiser and Malaysian property data.", "Python · Apify", "box"),
    ("mobile", "rn-upgrade-check", GH + "rn-upgrade-check", "Checks a React Native or Expo package.json for archived, unmaintained and New-Architecture-unready libraries.", "CLI", "package"),
    ("mobile", "expo-build-doctor", GH + "expo-build-doctor", "Static pre-flight check for Expo app.json, eas.json and store submission readiness.", "CLI", "wrench"),
    ("mobile", "expo-upgrade-casebook", GH + "expo-upgrade-casebook", "Expo SDK 49 to 58 on a real app, one commit per step, with every error and its fix written down.", "Case study", "book"),
    ("mobile", "GiuThongBao", GH + "GiuThongBao", "Android app that keeps push notifications arriving on time on Xiaomi HyperOS and MIUI.", "Kotlin", "bell"),
    ("mobile", "GhiChu", GH + "GhiChu", "Android notes and schedule app with a Gemini assistant, an AES-256-GCM private vault and Supabase sync.", "Kotlin", "note"),
    ("mobile", "moto-nav", GH + "moto-nav", "Motorcycle navigation: an Android app sends route frames over BLE to a small ESP32 screen.", "Kotlin · C++", "compass"),
    ("business", "vn-sme-offline-tools", "https://tthanh2k6.github.io/vn-sme-offline-tools/", "VietQR, debt aging, quotes and fuel reconciliation, each in a single HTML file with no server.", "HTML", "receipt"),
    ("business", "DiemDanhQR", GH + "DiemDanhQR", "Phone web app that scans member QR codes and marks attendance in Google Sheets.", "PWA · Apps Script", "qr"),
    ("lab", "AI_Lab", GH + "AI_Lab", "Nine browser games for watching game AI work: minimax, MCTS, Q-learning and neuroevolution.", "TypeScript", "dice"),
]

SHORT = {'cdp-share': 'One Chrome debug port, many tools', 'mcp-diet': 'Counts what agents load before you type', 'turbo-desktop': 'Drives Windows apps through UI Automation', 'turbo-android': 'Drives Android over ADB, no root', 'remote-contract-jobs': 'Remote dev jobs with blockers filtered out', 'chatbot-eval-harness': 'QA tests and evals for docs chatbots', 'supabase-rls-plugin': 'RLS rules and checks inside Cursor', 'supabase-multitenant-rls': 'Tenant isolation migration, with tests', 'n8n-vn-sme-pack': 'n8n workflows for Vietnamese shops', 'n8n-retry-after': 'Retry-After handling for n8n', 'n8n-lead-followup-drafts': 'AI follow-ups saved as Gmail drafts', 'web-scraping-showcase': 'Scraping and hidden API examples', 'market-data-pipeline': 'Market data into Supabase on a schedule', 'ai-automation-and-rag-toolkit': 'Hybrid RAG, FastAPI and Apps Script samples', 'discord-membership-bot': 'Paid Discord roles synced with Stripe', 'Apify Actors (5)': 'Scrapers and enrichers on Apify', 'rn-upgrade-check': 'Flags risky React Native libraries', 'expo-build-doctor': 'Pre-flight check before Expo builds', 'expo-upgrade-casebook': 'Expo SDK 49 to 58, every error logged', 'GiuThongBao': 'On-time push notifications on Xiaomi', 'GhiChu': 'Notes app with an encrypted vault', 'moto-nav': 'Bike navigation on a small ESP32 screen', 'vn-sme-offline-tools': 'Shop tools in single HTML files', 'DiemDanhQR': 'QR attendance into Google Sheets', 'AI_Lab': 'Browser games that show game AI at work'}

# column layout: which kinds stack in which column
COLUMNS = [["agents", "security"], ["automation"], ["mobile", "business", "lab"]]

# 24x24 stroke glyphs (white on the category tile)
GLYPHS = {
    "cursor": '<path d="M6 4l12 7-5 1.5L10.5 18z"/>',
    "shield": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "terminal": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 10l3 2-3 2M12 15h5"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "gauge": '<path d="M4 16a8 8 0 1 1 16 0"/><path d="M12 16l4-5"/>',
    "window": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 6.5h.01M10 6.5h.01"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18h2"/>',
    "case": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 12h18"/>',
    "bubble": '<path d="M4 5h16v10H9l-5 4z"/><path d="M9 10l2 2 4-4"/>',
    "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "flow": '<rect x="3" y="4" width="6" height="5" rx="1"/><rect x="15" y="15" width="6" height="5" rx="1"/><path d="M6 9v4a3 3 0 0 0 3 3h6"/>',
    "retry": '<path d="M20 12a8 8 0 1 1-2.3-5.7"/><path d="M20 4v4h-4"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    "brackets": '<path d="M8 4H5v16h3M16 4h3v16h-3"/><path d="M10 12h4"/>',
    "chart": '<path d="M4 20V4M4 20h16"/><path d="M8 15l4-4 3 3 5-6"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    "chat": '<path d="M5 6h14v9h-6l-4 3v-3H5z"/>',
    "box": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    "package": '<rect x="4" y="8" width="16" height="12" rx="1.5"/><path d="M3 4h18v4H3zM10 12h4"/>',
    "wrench": '<path d="M15 4a5 5 0 0 0-4.6 6.9L4 17.3 6.7 20l6.4-6.4A5 5 0 0 0 20 9l-3 1-2-2 1-3z"/>',
    "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>',
    "note": '<path d="M5 3h10l4 4v14H5z"/><path d="M9 11h6M9 15h6"/>',
    "compass": '<circle cx="12" cy="12" r="8.5"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "receipt": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "qr": '<rect x="4" y="4" width="6" height="6"/><rect x="14" y="4" width="6" height="6"/><rect x="4" y="14" width="6" height="6"/><path d="M14 14h2v2M18 18h2v2M14 20h2"/>',
    "dice": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M9 9h.01M15 15h.01M15 9h.01M9 15h.01"/>',
}


def esc(s):
    return html.escape(s, quote=True)


def sprite():
    syms = "".join(f'<symbol id="g-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in GLYPHS.items())
    return f'<svg class="sprite" aria-hidden="true" focusable="false"><defs>{syms}</defs></svg>'


def tile(cat, glyph, cls="tile"):
    return f'<span class="{cls} c-{cat}" aria-hidden="true"><svg><use href="#g-{glyph}"/></svg></span>'


def catalog():
    labels = dict(CATS)
    cols = []
    for col in COLUMNS:
        groups = []
        for c in col:
            items = [t for t in TOOLS if t[0] == c]
            rows = "".join(
                f'<li><a href="{esc(url)}" title="{esc(line)}" data-track="tool {esc(name)}">{tile(cat, glyph, "tile sm")}'
                f'<span><strong>{esc(name)}</strong><small>{esc(SHORT[name])}</small></span></a></li>'
                for cat, name, url, line, tags, glyph in items)
            groups.append(f'<div class="kind"><h3><i class="dot c-{c}"></i>{esc(labels[c])} <span class="num">{len(items)}</span></h3><ul>{rows}</ul></div>')
        cols.append('<div class="shelf-col">' + "".join(groups) + '</div>')
    return '<div class="shelf">\n        ' + "\n        ".join(cols) + '\n      </div>', len(TOOLS)


def main():
    p = ROOT / "index.html"
    s = p.read_text(encoding="utf-8")
    body, n = catalog()
    s = re.sub(r"(<!-- CATALOG -->).*?(<!-- /CATALOG -->)", lambda m: m.group(1) + "\n      " + body + "\n      " + m.group(2), s, flags=re.S)
    s = re.sub(r"(<!-- SPRITE -->).*?(<!-- /SPRITE -->)", lambda m: m.group(1) + sprite() + m.group(2), s, flags=re.S)
    p.write_text(s, encoding="utf-8")
    print(f"catalog: {n} tools")


if __name__ == "__main__":
    main()
