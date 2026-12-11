"""Build projects/<slug>/index.html for every tool in tools_content.py, plus projects/index.html.
Usage: python -X utf8 tools/build_tools.py"""
import html, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog as bc          # glyphs and tile markup shared with the home shelf
import tools_content as tc

esc = lambda s: html.escape(s, quote=True)
GH = tc.GH


def sprite(glyphs):
    syms = "".join(f'<symbol id="g-{g}" viewBox="0 0 24 24">{bc.GLYPHS[g]}</symbol>' for g in glyphs)
    return f'<svg class="sprite" aria-hidden="true" focusable="false"><defs>{syms}</defs></svg>'


def fact(text, href):
    t = esc(text)
    return f'        <li><a href="{esc(href)}">{t}</a></li>' if href else f'        <li>{t}</li>'


def build_tool(t, tpl):
    slug = t["slug"]
    url = f"https://lightwren.com/projects/{slug}/"
    ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "@id": url + "#code",
        "name": t["name"],
        "description": t["desc"],
        "url": url,
        "codeRepository": GH + slug,
        "programmingLanguage": t["lang"],
        "author": {"@id": "https://lightwren.com/#thanh"},
        "inLanguage": "en",
    }
    if t["license"]:
        ld["license"] = tc.MIT
    if t["version"]:
        ld["version"] = t["version"]
    body = "\n".join(f'    <h2 id="{i}">{esc(h)}</h2>{b.rstrip()}' for i, h, b in t["sections"])
    toc = "\n".join(f'        <li><a href="#{i}">{esc(h)}</a></li>' for i, h, _ in t["sections"])
    side_cmds = "\n".join(
        f'        <span>{esc(lab)}</span>\n        <div class="n-card-cmd"><code>{esc(c)}</code><button type="button" data-track="copy {esc(slug)} cmd (side)" data-copy="{esc(c)}">Copy</button></div>'
        for lab, c in t["side_cmds"])
    side_facts = "\n".join(f"        <li>{esc(f)}</li>" for f in t["side_facts"])
    side_links = "".join(f'<a href="{esc(h)}">{esc(l)}</a>' for l, h in t["links"] + [("Report a problem", GH + slug + "/issues")])
    card_links = "".join(f'<a href="{esc(h)}">{esc(l)}</a>' for l, h in [("GitHub", GH + slug)] + t["links"][:1])
    rep = {
        "NAME": esc(t["name"]), "SLUG": slug, "HEADLINE": esc(t["headline"]), "HEADLINE_T": esc(t["headline"]),
        "DESC": esc(t["desc"]), "DEK": esc(t["dek"]), "CARD": esc(t["card"]),
        "VER_SP": esc(" " + t["version"]) if t["version"] else "",
        "JSONLD": json.dumps(ld, indent=2, ensure_ascii=False),
        "SPRITE": sprite([t["glyph"]]),
        "TILE": bc.tile(t["cat"], t["glyph"]),
        "FACTS": "\n".join(fact(*f) for f in t["facts"]),
        "CMD_H": esc(t["cmd"]), "CMD_A": esc(t["cmd"]),
        "CARD_LINKS": card_links, "TOC": toc, "BODY": body,
        "SIDE_CMDS": side_cmds, "SIDE_FACTS": side_facts, "SIDE_LINKS": side_links,
    }
    out = tpl
    for k, v in rep.items():
        out = out.replace(f"@@{k}@@", v)
    assert "@@" not in out, [l for l in out.splitlines() if "@@" in l][:3]
    d = ROOT / "projects" / slug
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(out, encoding="utf-8")


def build_index(tpl):
    labels = dict(tc.CATS)
    groups, toc = [], []
    for c, label in tc.CATS:
        rows = "".join(
            f'<li><a href="/projects/{t["slug"]}/" data-track="project {esc(t["slug"])}">{bc.tile(c, t["glyph"])}'
            f'<span class="t"><strong>{esc(t["name"])}</strong><small>{esc(bc.SHORT[t["name"]])}</small></span></a></li>'
            for t in tc.TOOLS if t["cat"] == c)
        groups.append(f'    <section class="p-group" aria-labelledby="g-{c}"><h2 id="g-{c}"><i class="dot c-{c}"></i>{esc(label)}</h2><ul class="p-list">{rows}</ul></section>')
        toc.append(f'        <li><a href="#g-{c}">{esc(label)}</a></li>')
    glyphs = sorted({t["glyph"] for t in tc.TOOLS})
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Projects", "url": "https://lightwren.com/projects/",
          "author": {"@id": "https://lightwren.com/#thanh"},
          "mainEntity": {"@type": "ItemList", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "url": f"https://lightwren.com/projects/{t['slug']}/", "name": t["name"]}
              for i, t in enumerate(tc.TOOLS)]}}
    s = tpl
    # head
    s = s.replace("@@NAME@@: @@HEADLINE_T@@ · Lightwren", "Projects: nine small tools for agents, Supabase, n8n and small business · Lightwren")
    s = s.replace("@@NAME@@: @@HEADLINE_T@@", "Projects: nine small tools by Tran Trung Thanh")
    s = s.replace("@@DESC@@", "Nine tools with a page each: Chrome and Android and Windows control for AI agents, Supabase Row Level Security, n8n workflows and browser tools for Vietnamese small businesses.")
    s = s.replace("projects/@@SLUG@@/", "projects/").replace('property="og:type" content="article"', 'property="og:type" content="website"')
    s = s.replace("@@JSONLD@@", json.dumps(ld, indent=2, ensure_ascii=False)).replace("@@SPRITE@@", sprite(glyphs))
    s = s.replace('<a href="https://github.com/Tthanh2k6/@@SLUG@@">GitHub</a>', '<a href="https://github.com/Tthanh2k6">GitHub</a>')
    # title block + card
    a = s.index('<div class="n-head">'); b = s.index('<div class="n-wrap">')
    head = '''<div class="n-head">
    <div class="n-title">
      <p class="n-eyebrow"><span>9 projects</span><time datetime="2026-12-11">11 Dec 2026</time></p>
      <h1>Projects</h1>
      <p class="n-dek">Small tools I wrote while working with AI agents, Supabase, n8n and Vietnamese small businesses. Each has its own page with the problem, a quick start and the limits, all taken from the repo's README.</p>
      <p class="n-by">Tran Trung Thanh · developer in Vietnam</p>
    </div>

    <aside class="n-card" aria-labelledby="card-h">
      <p class="n-card-k">Elsewhere</p>
      <h2 id="card-h">turbo-browser-mcp</h2>
      <p>My browser MCP server has its own site with install steps for each client.</p>
      <p class="n-card-links"><a href="https://browser.lightwren.com/">Project site</a><a href="https://github.com/Tthanh2k6">All repos</a></p>
    </aside>
  </div>

  '''
    s = s[:a] + head + s[b:]
    # toc, body, side
    a = s.index('<ol>\n@@TOC@@'); b = s.index('</ol>', a) + 5
    s = s[:a] + "<ol>\n" + "\n".join(toc) + "\n      </ol>" + s[b:]
    a = s.index('<article id="text"'); b = s.index('</article>') + len('</article>')
    s = s[:a] + '<article id="text" class="n-body p-body">\n' + "\n".join(groups) + "\n  </article>" + s[b:]
    a = s.index('<section class="n-end"'); b = s.index('</section>', a) + len('</section>')
    s = s[:a] + '''<section class="n-end" aria-labelledby="end-h">
    <h2 id="end-h" class="sr">About the author</h2>
    <p>I'm Tran Trung Thanh. I build tools for people who work with AI agents, and I check the apps those agents build. Questions: <a href="mailto:hello@lightwren.com">hello@lightwren.com</a>.</p>
    <p><a href="/">More on lightwren.com</a></p>
  </section>''' + s[b:]
    a = s.index('<aside class="n-side"'); b = s.index('</aside>', a) + len('</aside>')
    s = s[:a] + '''<aside class="n-side" aria-label="More">
    <div class="n-stick">
      <p>More from this site</p>
      <p class="n-side-links"><a href="/notes/">Notes</a><a href="https://browser.lightwren.com/">turbo-browser-mcp</a><a href="https://github.com/Tthanh2k6">GitHub profile</a></p>
    </div>
  </aside>''' + s[b:]
    assert "@@" not in s, [l for l in s.splitlines() if "@@" in l][:3]
    (ROOT / "projects" / "index.html").write_text(s, encoding="utf-8")


def main():
    tpl = (ROOT / "tools" / "tool_template.html").read_text(encoding="utf-8")
    for t in tc.TOOLS:
        build_tool(t, tpl)
    build_index(tpl)
    print(f"built {len(tc.TOOLS)} tool pages + index")


if __name__ == "__main__":
    main()
