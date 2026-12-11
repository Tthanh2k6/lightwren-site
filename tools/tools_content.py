"""Content for the /projects/<slug>/ pages. Every fact here comes from the repo README,
package metadata or git tags in D:\\Project\\1-dang-ban\\<repo>. Sections hold ready HTML."""

GH = "https://github.com/Tthanh2k6/"
MIT = "https://opensource.org/licenses/MIT"


def pre(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<pre class="code"><code>{s}</code></pre>'


TOOLS = []


def add(**kw):
    TOOLS.append(kw)


# ---------------------------------------------------------------- cdp-share
add(
    slug="cdp-share", name="cdp-share", cat="agents", glyph="link",
    headline="One approved Chrome debugging connection for many tools",
    desc="A local daemon that lets chrome-devtools-mcp, Playwright and Puppeteer share one approved Chrome remote-debugging connection, so you click Allow once.",
    dek="Chrome 144 and later asks you to click Allow for every new DevTools Protocol connection to your everyday Chrome. cdp-share keeps one approved connection open and gives each client its own sessions.",
    card="A local daemon for Node 20 or later with no runtime dependencies. Point chrome-devtools-mcp, Playwright or Puppeteer at it instead of at Chrome.",
    version="0.2.1", lang="JavaScript", license="MIT",
    facts=[("v0.2.1, 26 Nov 2026", GH + "cdp-share/tags"), ("MIT license", GH + "cdp-share/blob/main/LICENSE"), ("Node 20 or later", None)],
    cmd="npx -y cdp-share",
    side_cmds=[("Start the daemon", "npx -y cdp-share"), ("Check it", "npx cdp-share status")],
    side_facts=["tested on Chrome 157 with remote debugging on", "one Allow click, then 3 Playwright, 2 Puppeteer and 2 chrome-devtools-mcp connections", "CI on Linux, macOS and Windows, Node 20 and 22"],
    links=[("README", GH + "cdp-share#readme"), ("npm", "https://www.npmjs.com/package/cdp-share")],
    sections=[
        ("problem", "The problem it solves", """
    <p>Chrome 144 and later shows an "Allow remote debugging" prompt for every new DevTools Protocol connection to your everyday Chrome. If an agent reconnects on every step, or you run two MCP servers against the same browser, you click Allow over and over. The two clients can also step on each other's sessions.</p>
    <p>cdp-share is a local daemon. It holds one approved connection and hands each client its own CDP sessions. It needs Node 20 or later and Chrome with remote debugging turned on.</p>"""),
        ("how", "What each client sees", """
    <p>All clients see the same tabs. Each client's commands, events and one-time page setup (init scripts, auto-attach) stay separate from the others. A few details from the README:</p>
    <ul>
      <li><code>Browser.close</code> from a client is ignored, so a script that ends with <code>browser.close()</code> does not close your Chrome.</li>
      <li>Browser contexts a client creates, for example <code>browser.newContext()</code> in Playwright, are closed when that client disconnects. Tabs in the default context stay open.</li>
      <li>Commands still in flight when a client disconnects are dropped.</li>
      <li>Anything that reads <code>/json/version</code> and opens <code>webSocketDebuggerUrl</code> should work the same way.</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>Open <code>chrome://inspect/#remote-debugging</code> in Chrome and turn on remote debugging. Then start the daemon and click Allow when Chrome asks:</p>""" + pre("npx -y cdp-share") + """
    <p>It prints the address to use and goes to the background. Point your clients at <code>http://127.0.0.1:9333</code> instead of Chrome. For chrome-devtools-mcp, the MCP config looks like this:</p>""" + pre("""{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest", "--browserUrl", "http://127.0.0.1:9333"]
    }
  }
}""") + """
    <p>Playwright uses <code>chromium.connectOverCDP('http://127.0.0.1:9333')</code> and Puppeteer uses <code>puppeteer.connect({ browserURL: 'http://127.0.0.1:9333' })</code>. <code>npx cdp-share status</code> prints the upstream state and the connected clients as JSON, and <code>npx cdp-share stop</code> stops the daemon.</p>"""),
        ("options", "Options worth knowing", """
    <ul>
      <li><code>--token auto</code> generates a token and requires it on every connection. The README recommends it, because without a token any program on the machine that can reach the port gets the approved connection.</li>
      <li><code>--log audit.jsonl</code> writes one JSON line per connect, disconnect and command. Command parameters are not logged, so typed text and passwords stay out of the file.</li>
      <li><code>--include-url</code> and <code>--exclude-url</code> take a regex and hide matching tabs from clients.</li>
      <li><code>--no-focus</code> opens new tabs in the background and answers focus commands without bringing Chrome to the front.</li>
      <li><code>--chrome http://127.0.0.1:9222</code> connects to a Chrome started the old way, with <code>--remote-debugging-port=9222</code>.</li>
    </ul>
    <p>Every option also has an environment variable, such as <code>CDP_SHARE_PORT</code> or <code>CDP_SHARE_TOKEN</code>. From Node, <code>startCdpShare()</code> starts the same daemon in code.</p>"""),
        ("limits", "Limits and security", """
    <p>Remote debugging gives full control of the browser, including every site you are signed in to. The README says cdp-share does not make that safer by itself. It listens on <code>127.0.0.1</code> only and rejects requests with a foreign <code>Host</code> header or a web page <code>Origin</code>.</p>
    <ul>
      <li>With a token set, <code>--browserUrl</code> cannot send it, so use the printed ws URL with <code>--wsEndpoint</code>.</li>
      <li>The token is stored in plain text in <code>~/.cdp-share/&lt;port&gt;.json</code>. Any process running as your user can read it.</li>
      <li>The URL filter checks a tab's URL only. A client already attached to a tab stays attached if the tab later navigates to a hidden URL.</li>
      <li>An init script registered by one client can miss the first moments of a tab that another client created.</li>
      <li>Against a real, signed-in Chrome profile it has only been tried on Windows 11 so far. The README asks for reports from other systems.</li>
    </ul>"""),
        ("links", "Links", """
    <p>cdp-share started as the keep-alive bridge inside <a href="https://browser.lightwren.com/">turbo-browser-mcp</a>, my browser MCP server. Source, issues and the release list are on <a href="https://github.com/Tthanh2k6/cdp-share">GitHub</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- mcp-diet
add(
    slug="mcp-diet", name="mcp-diet", cat="agents", glyph="gauge",
    headline="See what your agent loads before you type anything",
    desc="A local CLI that measures the tokens your coding agent loads at session start: MCP tool schemas, skill frontmatter and always-loaded rule files.",
    dek="Coding agents load skills, MCP tool schemas and global rule files into the context window before your first prompt. mcp-diet adds that up from your local configs and tells you when it gets heavy.",
    card="A Node CLI with no dependencies. It reads Claude Code, Antigravity/Gemini and Codex configs on your machine and never runs your MCP servers.",
    version="0.2.0", lang="JavaScript", license="MIT",
    facts=[("v0.2.0 (package.json)", GH + "mcp-diet/blob/main/package.json"), ("MIT license", GH + "mcp-diet/blob/main/LICENSE"), ("Node.js 20 or newer", None)],
    cmd="npx mcp-diet audit",
    side_cmds=[("Run the audit", "npx mcp-diet audit"), ("Use it as a check", "npx mcp-diet audit --strict")],
    side_facts=["reads configs locally", "env values are dropped, only a key count is kept", "run the test suite with npm test"],
    links=[("README", GH + "mcp-diet#readme"), ("npm", "https://www.npmjs.com/package/mcp-diet")],
    sections=[
        ("problem", "The problem it solves", """
    <p>Active skill frontmatter, enabled MCP tool schemas and global rule files all count against the context window before you say a word. Nobody sees that cost, because it sits in config files spread over several folders. mcp-diet measures it locally.</p>
    <p>The README example shows the shape of the result: a session-start footprint of about 28,838 tokens on one machine, with two rule files over the 15 KB limit. Those numbers come from that example run, not from a benchmark.</p>"""),
        ("how", "What it checks", """
    <p>It auto-discovers local configs for Claude Code, Antigravity/Gemini, Codex and <code>~/.agents/skills</code>, then reports on four things:</p>
    <ul>
      <li>active skills per agent, with an estimate of the frontmatter tokens loaded at session start</li>
      <li>enabled and disabled MCP servers, with a warning when several servers of one category are on together (browser, database, search, memory, git, desktop)</li>
      <li>always-loaded rule files, in KB and estimated tokens, against a threshold (default 15 KB)</li>
      <li>executable scripts (<code>.ps1</code>, <code>.sh</code>, <code>.bat</code>, <code>.cmd</code>, <code>.exe</code>, <code>.vbs</code>) inside active skill folders, to help audit trust boundaries and prompt-injection surfaces</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>It needs Node.js 20 or newer. From a local clone, use <code>node bin/mcp-diet.mjs audit</code>.</p>""" + pre("npx mcp-diet audit") + """
    <p>The output has three parts: active skills, MCP servers and category overlaps, and rule file sizes, followed by a summary with the estimated session-start footprint.</p>"""),
        ("options", "Examples", """
    <p>Fail a CI job or a session-start check when the setup gets too heavy:</p>""" + pre("npx mcp-diet audit --strict --skills-max 16 --rules-max-kb 15") + """
    <p><code>--strict</code> exits with code 1 when active skills exceed <code>--skills-max</code>, a rule file exceeds <code>--rules-max-kb</code>, or several MCP servers of the same category are enabled at once.</p>""" + pre("npx mcp-diet audit --strict --fail-on-scripts") + """
    <p>This variant also fails when an active skill folder contains shell or batch scripts. For a machine-readable report, add <code>--json</code>. <code>--config-dir</code> and <code>--workspace-dir</code> point the scan at another home directory or a workspace with local <code>CLAUDE.md</code> or <code>GEMINI.md</code> files.</p>"""),
        ("limits", "Secret safety and limits", """
    <p>mcp-diet never executes MCP servers and never prints environment variable values. Any <code>env</code> block in <code>.claude.json</code>, <code>mcp_config.json</code> or <code>config.toml</code> is dropped during parsing, and only the number of configured keys is recorded. Sensitive command-line arguments such as <code>--api-key</code>, <code>--token</code>, connection strings and common token prefixes are replaced with <code>[REDACTED]</code>.</p>
    <p>Token counts are estimates. The README's output labels them "est." and shows them with a "~".</p>"""),
        ("links", "Links", """
    <p>Source, issues and the test suite are on <a href="https://github.com/Tthanh2k6/mcp-diet">GitHub</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- turbo-desktop
add(
    slug="turbo-desktop", name="turbo-desktop", cat="agents", glyph="window",
    headline="Let an agent drive Windows apps through UI Automation",
    desc="An MCP server that lets an AI agent operate Windows 10 and 11 apps through UI Automation in the background, with approve and stop from your phone.",
    dek="Instead of a screenshot and click loop, the agent reads a compact UI Automation tree and acts through UIA patterns. Secret windows and password fields are blocked in code.",
    card="A Python MCP server for Windows 10 and 11, with an optional hub and Android app for approvals and a STOP button. It installs into Claude Desktop, Claude Code, Cursor and Windsurf.",
    version="0.2.0", lang="Python", license="MIT",
    facts=[("v0.2.0, 26 Nov 2026", GH + "turbo-desktop/tags"), ("MIT license", GH + "turbo-desktop/blob/main/LICENSE"), ("Windows 10 or 11, Python 3.12 or newer", None)],
    cmd="uvx turbo-desktop-mcp --install --client all",
    side_cmds=[("Install into your clients", "uvx turbo-desktop-mcp --install --client all"), ("Preview the changes", "uvx turbo-desktop-mcp --install --client all --dry-run")],
    side_facts=["desktop-mcp suite: 237 tests", "hub and relay suites: 125 tests", "Android JVM tests: 22 tests", "field run, 20 Nov 2026: 29 of 30 desktop tasks passed"],
    links=[("README", GH + "turbo-desktop#readme"), ("desktop-mcp guide", GH + "turbo-desktop/blob/main/desktop-mcp/README.md")],
    sections=[
        ("problem", "The problem it solves", """
    <p>A screenshot and mouse-click loop sends a full PNG on every step, moves your physical cursor and steals window focus. Any mouse movement from you can derail the click. It can also expose <code>.env</code> files and password managers to the model.</p>
    <p>turbo-desktop reads apps as a compact UI Automation (UIA) control tree and acts through UIA patterns in the background. In the README's comparison over 4 tasks, screenshots cost 19,664 tokens and the compact tree with delta diffs cost 2,313, which is 8.5 times fewer. The task list is in <code>desktop-mcp/BENCH.md</code> in the repo.</p>"""),
        ("how", "How it works", """
    <ol class="steps">
      <li><code>windows_list</code> lists top-level windows (<code>w1</code>, <code>w2</code>), hides secret windows and flags elevated processes as not actionable.</li>
      <li><code>inspect_compact</code> returns one line per actionable control, such as <code>[w1:e12] &lt;Button&gt; "Save"</code>. After the first read, <code>onlyChanged: true</code> returns only what changed.</li>
      <li><code>act</code> and <code>batch_actions</code> use UIA patterns (<code>Invoke</code>, <code>Value</code>, <code>SelectionItem</code>, <code>Toggle</code>) first, so the cursor and focus stay untouched. When real input is needed, it waits for 5 seconds of user idle and locks physical input for that step.</li>
      <li>Custom-drawn windows with an empty UIA tree fall back to the built-in Windows OCR.</li>
      <li>Screen text is wrapped in <code>&lt;&lt;&lt;SCREEN_CONTENT ...&gt;&gt;&gt;</code> boundaries so text inside untrusted windows is marked as data.</li>
    </ol>
    <p>The server exposes 9 tools: <code>windows_list</code>, <code>inspect_compact</code>, <code>act</code>, <code>batch_actions</code>, <code>launch_app</code>, <code>wait_for</code>, <code>window_control</code>, <code>screenshot</code> and <code>system_state</code>.</p>"""),
        ("start", "Quick start", """
    <p>This registers the server in Claude Desktop, Claude Code, Cursor and Windsurf. Add <code>--dry-run</code> to preview the config paths without writing files, or use <code>--client claude-desktop</code> for a single client.</p>""" + pre("uvx turbo-desktop-mcp --install --client all") + """
    <p>The agent then lists windows, reads one as a tree and acts by ref:</p>""" + pre("""act(ref="w1:e12", action="click", settleMs=300)
act(window="w1", action="press_keys", keys="Ctrl+S")""") + """
    <p><code>settleMs</code> waits until the tree stops changing before the next snapshot. The keyboard form helps with WinForms menu items that open a modal dialog.</p>"""),
        ("options", "The phone side and the safety floor", """
    <p>The repo has four parts: the standalone MCP server, a FastAPI control hub for the PC, a Kotlin Android client called Turbo Remote, and a Wake-on-LAN relay. The phone side is optional.</p>
    <p>Three presets (<code>easy</code>, <code>balanced</code>, <code>strict</code>) in <code>turbo-desktop.toml</code> share a floor that cannot be turned off:</p>
    <ul>
      <li><code>Ctrl+Alt+Shift+K</code> on the PC, or the red STOP button in the Android app, stops the agent and blocks every tool call until resumed. Pressing <code>Esc</code> three times releases the input lock.</li>
      <li>UIA <code>IsPassword</code> fields are never read or typed. Windows that match secret patterns (<code>.env</code>, <code>.pem</code>, <code>.kdbx</code>, password managers) are denied across inspect, act, screenshot and OCR.</li>
      <li>Requests from outside localhost need an ECDSA P-256 signature within a 60 second window.</li>
      <li>Tool calls and approval decisions go into an append-only audit log chained with SHA-256.</li>
    </ul>"""),
        ("limits", "Known limits", """
    <ul>
      <li>Elevated windows, UAC prompts and the lock screen cannot be driven from a non-admin process.</li>
      <li>Calling <code>Invoke</code> on a WinForms menu item that opens a modal dialog blocks inside the target app. <code>act</code> returns after 2.5 seconds with <code>pending: true</code>. Prefer a keyboard shortcut.</li>
      <li>Windows DPAPI protects stored hub keys against copying to another machine, not against malware running as the same Windows user.</li>
      <li>Wake-on-LAN needs wired Ethernet, BIOS or NIC magic-packet support, and an always-on device on the same LAN.</li>
      <li>In the 20 Nov 2026 field run, the one skipped task was the UWP Calculator inside desktop isolation.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/turbo-desktop">GitHub</a>. The same idea for phones is <a href="/projects/turbo-android/">turbo-android</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- turbo-android
add(
    slug="turbo-android", name="turbo-android", cat="agents", glyph="phone",
    headline="Let an agent use an Android phone over adb, no root",
    desc="A zero-dependency Node MCP server that lets an AI agent read an Android screen, tap, type (Vietnamese included) and open apps over adb, with banking and password apps blocked.",
    dek="The agent reads the accessibility tree, taps and types through adb. Banking apps, e-wallets and password managers are refused at the code level.",
    card="An MCP server for Node 20 or newer and adb. It works on Windows, macOS and Linux, with USB or Wireless debugging turned on.",
    version="0.1.0", lang="JavaScript", license="MIT",
    facts=[("v0.1.0, 26 Nov 2026", GH + "turbo-android/tags"), ("MIT license", GH + "turbo-android/blob/main/LICENSE"), ("Node 20 or newer, adb", None)],
    cmd="claude mcp add turbo-android -- npx -y turbo-android-mcp",
    side_cmds=[("Install for Claude Code", "claude mcp add turbo-android -- npx -y turbo-android-mcp"), ("Run the tests from source", "node --test test/*.test.mjs")],
    side_facts=["12 screen and app tools over adb", "7 root tools hidden from tools/list", "no root needed in adb mode"],
    links=[("README", GH + "turbo-android#readme"), ("turbo-browser-mcp", GH + "turbo-browser-mcp")],
    sections=[
        ("problem", "The problem it solves", """
    <p>An AI coding agent needs a way to read an Android screen, tap, type and open apps, and you may not want it near your banking or password apps. turbo-android lets it do that over <code>adb</code>, with no root, and blocks those apps.</p>
    <p>It is a zero-dependency Node.js MCP server. Over <code>adb</code> it exposes 12 screen and app tools and hides the 7 root tools, so the model does not spend context on commands it cannot call.</p>"""),
        ("how", "What it does", """
    <ul>
      <li><code>ui_tree</code> dumps the accessibility hierarchy with <code>uiautomator dump --windows</code>, strips system bars and lists clickable or text nodes with center coordinates, capped at 6,000 characters. <code>onlyChanged: true</code> returns a <code>+</code>, <code>~</code>, <code>-</code> diff against the previous snapshot.</li>
      <li><code>tap</code>, <code>type_text</code> and <code>batch_actions</code> accept an <code>index</code>, <code>text</code> or <code>id</code> from the latest tree.</li>
      <li>ASCII text goes through <code>input text</code>. Accented Vietnamese, CJK and emoji are sent as Base64 broadcasts to a companion service, <code>TurboImeService</code>, which restores your previous keyboard afterwards.</li>
      <li>A CDP bridge on port 9333 finds Chrome, Brave and WebView debugging sockets and forwards them to <a href="https://github.com/Tthanh2k6/turbo-browser-mcp">turbo-browser-mcp</a>, since browsers often show an empty tree to <code>uiautomator</code>.</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>Turn on USB or Wireless debugging on the device and make sure <code>adb</code> works. Then register the server:</p>""" + pre("claude mcp add turbo-android -- npx -y turbo-android-mcp") + """
    <p>For clients that read an <code>mcpServers</code> JSON file (Cursor, Claude Desktop, Antigravity):</p>""" + pre("""{
  "mcpServers": {
    "turbo-android": {
      "command": "npx",
      "args": ["-y", "turbo-android-mcp"],
      "env": { "TURBO_ANDROID_ADB": "adb", "TURBO_ANDROID_SERIAL": "", "TURBO_ANDROID_LANG": "en" }
    }
  }
}""")),
        ("options", "Settings and tools", """
    <ul>
      <li><code>TURBO_ANDROID_ADB</code> sets the adb binary, default <code>adb</code>.</li>
      <li><code>TURBO_ANDROID_SERIAL</code> picks the device when several are connected.</li>
      <li><code>TURBO_ANDROID_LANG</code> is <code>en</code> or <code>vi</code> for tool output and errors.</li>
      <li><code>screenshot</code> returns a PNG, downscaled to 1024 pixels on the long side by default when Python and Pillow are available.</li>
      <li><code>batch_actions</code> runs several steps (<code>tap</code>, <code>type_text</code>, <code>swipe</code>, <code>key</code>, <code>wait</code>, <code>open_app</code>, <code>open_settings</code>, <code>ui_tree</code>) in one call.</li>
    </ul>"""),
        ("limits", "Safety boundaries and limits", """
    <p>Deny zones apply to every screen read, tap, swipe, text input, app launch and CDP attach. They cover banking and e-wallet apps (<code>momo</code>, <code>zalopay</code>, <code>vnpay</code>, <code>shopeepay</code>, <code>paypal</code>, <code>vcb</code>, <code>techcombank</code>, <code>mbbank</code>, <code>bidv</code>, <code>vietinbank</code>), VNeID, password managers and the KernelSU root manager.</p>
    <ul>
      <li>Nodes marked as password fields are masked, and <code>type_text</code> refuses to run when a password field is focused. You type credentials yourself.</li>
      <li>The audit log is chained with SHA-256 and redacts Bearer tokens, URL token parameters, JWTs and long hex secrets.</li>
      <li>The repo also holds an on-device daemon and a Kotlin control app for rooted tablets with a Debian chroot. The README calls that advanced mode. The 7 root tools only appear there, and mutating ones ask for approval on the Android screen.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/turbo-android">GitHub</a>. For the Windows version of the same approach, see <a href="/projects/turbo-desktop/">turbo-desktop</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- supabase-rls-plugin
add(
    slug="supabase-rls-plugin", name="supabase-rls-plugin", cat="security", glyph="plug",
    headline="Supabase Row Level Security rules for Cursor",
    desc="A Cursor plugin with Supabase RLS rules, a quick-check skill and a read-only MCP server that finds RLS mistakes without a service_role key.",
    dek="Apps built fast with Lovable, Bolt, v0 or Cursor often ship a table with no RLS, or with a using (true) policy. This plugin stops the agent from writing those mistakes and helps find the ones already there.",
    card="A rule file, a skill and an MCP config entry. The check reads catalog metadata from a query you run yourself and needs no service_role key or database password.",
    version="0.3.1", lang="Markdown", license="MIT",
    facts=[("v0.3.1 (plugin.json)", GH + "supabase-rls-plugin/blob/main/.cursor-plugin/plugin.json"), ("MIT license", GH + "supabase-rls-plugin/blob/main/LICENSE"), ("Needs Cursor and uv", None)],
    cmd="uvx supabase-rls-check sql --print-sql > check.sql",
    side_cmds=[("Print the catalog query", "uvx supabase-rls-check sql --print-sql > check.sql"), ("Explain one rule", "uvx supabase-rls-check explain policy_true")],
    side_facts=["12 rules in supabase-rls.mdc", "MCP server pinned to supabase-rls-check 0.6.3", "4 local tools"],
    links=[("README", GH + "supabase-rls-plugin#readme"), ("supabase-rls-check", GH + "supabase-rls-check")],
    sections=[
        ("problem", "The problem it solves", """
    <p>Fast-built apps tend to ship a table without Row Level Security, or with a <code>using (true)</code> policy, and nobody notices until the data is public. The plugin is aimed at those apps. It gives Cursor, or another agent that reads <code>.mdc</code> rules and MCP config, three things: rules for writing policies, a skill for checking a project, and a read-only MCP server.</p>"""),
        ("how", "What is in it", """
    <ul>
      <li><code>rules/supabase-rls.mdc</code> applies when the agent edits <code>.sql</code> files. It has twelve rules: RLS on every new table, no <code>true</code> policies on writable tables, <code>(select auth.uid())</code> instead of <code>auth.uid()</code>, no <code>user_metadata</code> in policies, <code>security definer</code> functions with an empty <code>search_path</code>, <code>security_invoker</code> views, private buckets, and no <code>service_role</code> key in frontend env variables.</li>
      <li><code>skills/supabase-rls-quick-check/</code> holds the steps for a read-only check of a project you own: print a catalog query, run it in the SQL Editor, analyse the CSV, and explain each finding from Critical to Low.</li>
      <li><code>.mcp.json</code> starts the open-source <a href="https://github.com/Tthanh2k6/supabase-rls-check">supabase-rls-check</a> server, pinned to 0.6.3, with four local tools: <code>analyze_sql_export</code>, <code>explain_rule</code>, <code>scan_public_env</code> and <code>diff_results</code>.</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>You can install the whole plugin or copy the pieces into your project: the rule into <code>.cursor/rules/</code>, the <code>supabase-rls-check</code> entry from <code>.mcp.json</code> into <code>.cursor/mcp.json</code>, and the skill folder. To run the check by hand:</p>""" + pre("""uvx supabase-rls-check sql --print-sql > check.sql
# run check.sql in the Supabase SQL Editor and export the result as CSV
uvx supabase-rls-check report --from check_result.csv --out-dir rls-report --i-own-this-project""")),
        ("options", "Example: explaining a rule", """
    <p>The <code>explain_rule</code> tool, or the CLI, describes each rule in plain terms. The README shows this output for <code>uvx supabase-rls-check explain policy_true</code>, trimmed:</p>""" + pre("""Rule: policy_true
Severity: High
Title: Unconditional policy expression

Example remediation (review and test on staging first):
DROP POLICY IF EXISTS "allow_everyone" ON public.your_table;
CREATE POLICY "authenticated_own_rows" ON public.your_table
  FOR SELECT TO authenticated
  USING ((SELECT auth.uid()) = user_id);""") + """
    <p>The reasoning behind it is that permissive policies combine with OR, so one broad <code>USING (true)</code> policy overrides stricter ones on the same command.</p>"""),
        ("limits", "Limits", """
    <ul>
      <li>The check reads catalog metadata (<code>pg_class</code>, <code>pg_policies</code>, <code>pg_proc</code>, <code>storage.buckets</code>) from a query you run yourself. It never writes to your database.</li>
      <li>It reviews configuration and does not attack the API, so zero findings do not prove the app is safe.</li>
      <li>The generated <code>fix.sql</code> is wrapped in <code>BEGIN ... ROLLBACK</code>. Review it and try it on a staging copy first.</li>
      <li>Only run it on a project you own.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/supabase-rls-plugin">GitHub</a>. The MCP server it starts lives in <a href="https://github.com/Tthanh2k6/supabase-rls-check">supabase-rls-check</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- supabase-multitenant-rls
add(
    slug="supabase-multitenant-rls", name="supabase-multitenant-rls", cat="security", glyph="layers",
    headline="A tested migration for tenant isolation on Supabase",
    desc="A reference migration and 19 tests for tenant isolation in a shared Postgres schema on Supabase, separated by Row Level Security.",
    dek="Many customers in the same tables, kept apart by Row Level Security. This is a worked example to copy, with tests that sign in as real users and try to cross the boundary. There is no UI.",
    card="A SQL migration plus a pytest suite that runs against a throwaway PostgreSQL 15 database.",
    version="", lang="SQL", license="MIT",
    facts=[("19 tests, CI run 13 Nov 2026", GH + "supabase-multitenant-rls/actions"), ("MIT license", GH + "supabase-multitenant-rls/blob/main/LICENSE"), ("PostgreSQL 15 or newer", None)],
    cmd="python -m pip install -r requirements-dev.txt",
    side_cmds=[("Install test dependencies", "python -m pip install -r requirements-dev.txt")],
    side_facts=["CI ran 13 Nov 2026: 19 passed", "CI then runs supabase-rls-check v0.6.3 and fails on any finding", "last commit 16 Nov 2026"],
    links=[("README", GH + "supabase-multitenant-rls#readme"), ("Migration", GH + "supabase-multitenant-rls/blob/main/supabase/migrations/20261110000000_tenancy.sql")],
    sections=[
        ("problem", "The problem it solves", """
    <p>In a multi-tenant app, many customers (tenants) share the same tables, and Row Level Security keeps them apart. This repo is for developers building that kind of app on Supabase who want a worked example to copy. It holds one migration and a test suite. It has no UI.</p>"""),
        ("how", "What the migration does", """
    <ul>
      <li>Every tenant-owned row has <code>tenant_id</code>, and every table has RLS enabled.</li>
      <li>Tenant data tables use <code>FORCE ROW LEVEL SECURITY</code>, so a backend that connects as the table owner, an ORM on the <code>postgres</code> user for example, is filtered too.</li>
      <li>Membership checks run in <code>SECURITY DEFINER</code> helpers in a <code>private</code> schema the API does not expose, with <code>search_path = ''</code>.</li>
      <li>Child rows reference their parent with <code>(id, tenant_id)</code>, so a document in tenant A cannot point at a project in tenant B.</li>
      <li>Roles (<code>owner</code>, <code>admin</code>, <code>member</code>) live in a <code>memberships</code> table. Nothing is read from <code>user_metadata</code>, which users can edit themselves.</li>
      <li>New tenants come from <code>create_tenant()</code>. Storage uses one private bucket with files under <code>&lt;tenant_id&gt;/...</code>, and <code>anon</code> gets no table grants.</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>You need Python and a PostgreSQL 15 or newer server where your user can create databases:</p>""" + pre("""python -m pip install -r requirements-dev.txt
DATABASE_URL=postgresql://postgres@127.0.0.1:5432/postgres python -m pytest -v""") + """
    <p>The tests create a throwaway database, load a minimal stand-in for Supabase's <code>auth</code> and <code>storage</code> schemas, apply the migration, and drop the database at the end. On a real Supabase project, apply only the migration with <code>supabase db push</code> or the SQL editor. Do not run the stub there.</p>"""),
        ("options", "What the tests try", """
    <p><code>tests/test_isolation.py</code> signs in as real users by setting <code>request.jwt.claims</code> the way PostgREST does. A few of the attempts and the expected result:</p>
    <ul>
      <li>List projects, documents and tenants: only your tenant's rows.</li>
      <li>Insert a row with another tenant's <code>tenant_id</code>: error <code>42501</code>.</li>
      <li>Update your row's <code>tenant_id</code> to another tenant: <code>42501</code>.</li>
      <li>Attach a document to another tenant's project: <code>23503</code>, from the composite foreign key.</li>
      <li>A member adds a member, or claims <code>admin</code> in <code>user_metadata</code>: <code>42501</code>.</li>
      <li><code>anon</code> reads tables or calls <code>create_tenant</code>: permission denied.</li>
    </ul>"""),
        ("limits", "Limits", """
    <ul>
      <li>The stub imitates <code>auth.uid()</code>, <code>auth.jwt()</code> and <code>storage.foldername()</code>. Behaviour on a real Supabase project should be confirmed on a staging project before you rely on it.</li>
      <li><code>memberships</code> is not forced on purpose, because forcing it would make the helpers recurse through its own policies.</li>
      <li>Column-level secrets such as salary, cost price or API tokens need a separate table or a <code>security_invoker</code> view. RLS filters rows, not columns.</li>
      <li>Subdomain routing, invitations by email and billing are out of scope.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/supabase-multitenant-rls">GitHub</a>. CI also runs <a href="https://github.com/Tthanh2k6/supabase-rls-check">supabase-rls-check</a> on the migrated schema.</p>"""),
    ],
)

# ---------------------------------------------------------------- vn-sme-offline-tools
add(
    slug="vn-sme-offline-tools", name="vn-sme-offline-tools", cat="business", glyph="receipt",
    headline="Nine single-file business tools that run in the browser",
    desc="Nine single-page browser tools for Vietnamese small businesses: VietQR cashier, receivables aging, quotes and fleet reconciliation. No server, data stays on your device.",
    dek="Each tool is one HTML page with plain JavaScript. There is no server, build step or account, and your data stays on your device.",
    card="Demos and templates for hộ kinh doanh and small companies. The README says to adapt the fields to your own business before relying on the numbers.",
    version="", lang="HTML", license="MIT",
    facts=[("Live demo on GitHub Pages", "https://tthanh2k6.github.io/vn-sme-offline-tools/"), ("Code MIT, fonts SIL OFL 1.1", GH + "vn-sme-offline-tools/blob/main/LICENSE"), ("Chrome, Edge or Firefox", None)],
    cmd="git clone https://github.com/Tthanh2k6/vn-sme-offline-tools.git",
    side_cmds=[("Get the files", "git clone https://github.com/Tthanh2k6/vn-sme-offline-tools.git")],
    side_facts=["9 tools, one HTML file each", "no frameworks, no third-party scripts", "last commit 10 Dec 2026"],
    links=[("Live demo", "https://tthanh2k6.github.io/vn-sme-offline-tools/"), ("README", GH + "vn-sme-offline-tools#readme")],
    sections=[
        ("problem", "The problem it solves", """
    <p>These are nine single-page browser tools for Vietnamese small businesses: a VietQR cashier, receivables aging, quotes, fleet reconciliation and more. There is no server, and your data stays on your device. Each tool is a plain HTML file you can open from a folder.</p>
    <p>The README is clear about the status: demos and templates. Names, tax IDs, phone numbers and bank accounts in the sample data are placeholders, so enter your own details before using the QR codes.</p>"""),
        ("how", "The nine tools", """
    <ul>
      <li>VietQR cashier with voice alert: builds a VietQR per order, reads the amount aloud when a payment is confirmed, keeps a reconciliation ledger.</li>
      <li>B2B receivables aging: imports CSV or TSV, buckets invoices by days overdue, prints an A4 confirmation letter with a VietQR, drafts Zalo reminders at 3 levels.</li>
      <li>Wholesale and corporate gift quote builder: volume-tier discounts, VAT split between 8% and 10% lines, a deposit VietQR and a printable A4 quote.</li>
      <li>Clinic and academy commission and installment tracker.</li>
      <li>Import landed cost: allocates freight, insurance, port fees and duties to each line.</li>
      <li>E-invoice XML and marketplace fee reconciler: reads .xml or .zip invoices, removes duplicates, flags tax-ID format issues, reconciles Shopee and TikTok Shop payouts.</li>
      <li>Fleet fuel, toll and driver pay reconciler.</li>
      <li>Year-end party check-in and lucky draw, using <code>crypto.getRandomValues</code>.</li>
      <li>Nail salon booking page template, with name, address, hours and currency from URL parameters.</li>
    </ul>"""),
        ("start", "Quick start", """
    <p>Open the <a href="https://tthanh2k6.github.io/vn-sme-offline-tools/">live demo</a>, or clone the repo and open <code>index.html</code> in Chrome, Edge or Firefox. Keep the folder structure, because the pages load fonts from <code>assets/fonts/</code>.</p>""" + pre("git clone https://github.com/Tthanh2k6/vn-sme-offline-tools.git")),
        ("options", "Example: the fleet reconciler", """
    <p><code>tools/fleet-reconciler.html</code> loads sample data for a distribution fleet. With that sample, the summary row shows 1.820 km driven and a fuel norm of 333,0 L against 375,2 L actually filled, which is 45,5 L over. VETC toll reconciliation comes to 1.767.000 đ, and driver pay is 5.192.771 đ after deducting excess fuel and wrong-route tolls.</p>
    <p>You can import your own trip sheet from <code>.xlsx</code> or CSV. It reads <code>.xlsx</code> without a library, by unzipping the workbook with the browser's <code>DecompressionStream</code>. Exports are CSV with a UTF-8 BOM so Excel shows Vietnamese correctly, and printable pages use <code>@media print</code> for A4.</p>"""),
        ("limits", "Known gaps", """
    <ul>
      <li>The Apps Script that would receive SePay or Casso payment notifications is not in the repository. Without it the cashier cannot see real bank transfers, and the voice alert runs only from the simulation buttons.</li>
      <li>The party check-in badge is a decorative pattern, not a scannable QR code. Guests check in by typing the ticket code or with a keyboard-mode barcode scanner.</li>
      <li>The nail salon booking form is not connected to anything. It only shows a confirmation popup.</li>
      <li>The fleet reconciler rejects old <code>.xls</code> files. Save them as <code>.xlsx</code> or CSV first.</li>
      <li>Three optional features use the network and stay off until configured: a Google Apps Script webhook, a published Google Sheets CSV price list, and the public <code>img.vietqr.io</code> QR image API.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/vn-sme-offline-tools">GitHub</a>. The README also lists a 41-second silent video tour.</p>"""),
    ],
)

# ---------------------------------------------------------------- n8n-vn-sme-pack
add(
    slug="n8n-vn-sme-pack", name="n8n-vn-sme-pack", cat="automation", glyph="flow",
    headline="n8n workflows for Vietnamese shops, plus an audit script",
    desc="Three n8n workflows for small shops in Vietnam (Fanpage AI chatbot, Zalo OA order sync, 7am report) and a static audit script that flags workflows with weak error handling.",
    dek="A Fanpage chatbot that answers from your Google Sheets price list, a Zalo OA order sync that skips duplicates, and a 7am revenue and low-stock report. A standalone Python script audits workflow exports.",
    card="Workflow JSON files, CSV templates for the three Google Sheets tabs, and an offline audit script that uses only the Python standard library. The README is mostly in Vietnamese.",
    version="", lang="Python", license="",
    facts=[("3 workflows, plus 3 watchdog and alert workflows", GH + "n8n-vn-sme-pack/tree/main/workflows"), ("Last commit 10 Dec 2026", GH + "n8n-vn-sme-pack/commits/main"), ("n8n, Google Sheets", None)],
    cmd="python -X utf8 audit/n8n_audit.py workflows/",
    side_cmds=[("Audit the exports", "python -X utf8 audit/n8n_audit.py workflows/"), ("Run the tests", "python -X utf8 -m unittest discover -s tests -v")],
    side_facts=["audit run, 10 Dec 2026: high=0, med=6, low=2", "static audit, makes no network requests", "workflows 04 to 06 import inactive"],
    links=[("README", GH + "n8n-vn-sme-pack#readme"), ("Audit script", GH + "n8n-vn-sme-pack/blob/main/audit/n8n_audit.py")],
    sections=[
        ("problem", "The problem it solves", """
    <p>The pack is three n8n workflows for shops and small businesses in Vietnam, with Google Sheets as the data source: an AI chatbot for a Facebook Fanpage, an order sync from Zalo OA, and a morning report. Because the chatbot reads prices and stock straight from the sheet, the AI does not make up prices.</p>
    <p>You need an n8n instance (self-hosted or cloud), a Google account, a Facebook Fanpage with a Meta app for the token, a Telegram bot, and a Google Gemini API key for workflow 01. Workflow 02 needs Zalo OA to send webhooks to n8n.</p>"""),
        ("how", "The three workflows", """
    <ol class="steps">
      <li><code>01_fanpage_ai_cskh_sheets</code> is a Fanpage chatbot that runs around the clock. It verifies the Meta webhook, filters <code>is_echo</code> messages, drops duplicate webhooks for 24 hours by <code>message_id</code>, and reads price and stock from Google Sheets. It tags <code>[CHUYEN_NHAN_VIEN]</code> and alerts the owner on Telegram when a customer leaves a phone number, asks for wholesale prices or complains.</li>
      <li><code>02_zalo_oa_order_sync_dedup</code> syncs Zalo OA orders to Google Sheets. It normalises Vietnamese phone numbers, looks up <code>Message_ID</code>, skips events already saved and appends or updates new ones.</li>
      <li><code>03_bao_cao_7h_sang_canh_bao_ton</code> runs at 07:00 (<code>Asia/Ho_Chi_Minh</code>), totals yesterday's orders and revenue, counts orders waiting for confirmation, and lists SKUs at or under their alert threshold.</li>
    </ol>"""),
        ("start", "Quick start", """
    <p>Create a Google Sheets file with three tabs and fill them from the CSV files in <code>templates/</code>. In n8n, import <code>06_error_alert.json</code> first, then 01 to 03, and bind your Google Sheets, Gemini and Telegram credentials. Then set these environment variables on n8n:</p>""" + pre("""SHOP_SHEET_ID=<ID of the Google Sheets file>
META_VERIFY_TOKEN=<webhook verify token you choose>
META_PAGE_ACCESS_TOKEN=<Fanpage send token>
OWNER_TELEGRAM_CHAT_ID=<chat that gets new-order alerts and the 7am report>""")),
        ("options", "The audit script", """
    <p><code>audit/n8n_audit.py</code> reads one export, an array export or a folder, and makes no network requests.</p>""" + pre("""python -X utf8 audit/n8n_audit.py workflows/04_watchdog_executions.json
python -X utf8 audit/n8n_audit.py workflows --out audit-report.md
python -X utf8 audit/n8n_audit.py workflows --json --out audit-report.json""") + """
    <p>Workflows 04 to 06 support monitoring on a client's instance: a watchdog that checks executions every 15 minutes, a daily canary lead, and an error alert sent to Telegram. They import inactive, and you configure their nodes and credentials first.</p>"""),
        ("limits", "Limits", """
    <ul>
      <li>The README's own audit run on 10 Dec 2026 reported <code>high=0, med=6, low=2</code> across all six exports. The README calls this a static audit of templates with placeholders, not a production smoke test.</li>
      <li>Audit findings are heuristics and need manual review. They cannot prove idempotency or bounded execution at runtime.</li>
      <li>The Zalo order sync runs lookup and upsert as separate steps, so a duplicate is still possible if events run at the same time.</li>
      <li>A watchdog on the same n8n instance cannot detect a full n8n outage. The README suggests external uptime monitoring for that.</li>
      <li>Local tests do not replace an import and a credential-backed test on your own n8n.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/n8n-vn-sme-pack">GitHub</a>. If your workflows call APIs that rate-limit, see <a href="/projects/n8n-retry-after/">n8n-retry-after</a>.</p>"""),
    ],
)

# ---------------------------------------------------------------- n8n-retry-after
add(
    slug="n8n-retry-after", name="n8n-retry-after", cat="automation", glyph="retry",
    headline="Respect the Retry-After header in n8n",
    desc="An n8n workflow and a small JavaScript function that wait as long as an API's Retry-After header asks before retrying a 429 or 503.",
    dek="n8n's Retry On Fail waits a fixed time and ignores Retry-After. This workflow reads the header as seconds, as an HTTP date, or falls back to exponential backoff when it is missing.",
    card="An importable retry loop, a Code node snippet, and plain JavaScript with 13 tests that run on Node 18 or newer with no dependencies.",
    version="0.1.0", lang="JavaScript", license="MIT",
    facts=[("v0.1.0 (package.json)", GH + "n8n-retry-after/blob/main/package.json"), ("MIT license", GH + "n8n-retry-after/blob/main/LICENSE"), ("13 tests, Node 18 or newer", None)],
    cmd="npm test",
    side_cmds=[("Run the tests", "npm test")],
    side_facts=["n8n Retry On Fail waits at most 5000 ms in the node editor", "default budget 60 s, 5 attempts", "last commit 16 Nov 2026"],
    links=[("README", GH + "n8n-retry-after#readme"), ("Forum question", "https://community.n8n.io/t/327880")],
    sections=[
        ("problem", "The problem it solves", """
    <p>When an API answers <code>429</code> or <code>503</code>, it often says how long to wait in a <code>Retry-After</code> header. n8n's own Retry On Fail waits a fixed time between tries, at most 5000 ms in the node editor, and ignores the header. The header can also be a date instead of a number of seconds, or be missing. That comes up on the n8n forum in <a href="https://community.n8n.io/t/327880">How do you handle Retry-After when it's a date instead of seconds, or missing entirely?</a></p>"""),
        ("how", "What it decides", """
    <p><code>nextDelay</code> in <code>src/retryAfter.js</code> takes the status, headers and attempt number and returns one of four actions: <code>retry</code>, <code>defer</code>, <code>give_up</code> or <code>done</code>. The README shows a run with the clock fixed at 10:00:00 GMT, jitter off and default options:</p>""" + pre("""429, Retry-After: 30                             -> retry    waiting 30000ms
503, Retry-After: Mon, 16 Nov 2026 10:00:45 GMT  -> retry    waiting 45000ms
429, no header, attempt 3                        -> retry    waiting 4000ms (exponential backoff)
429, Retry-After: 3600                           -> defer    exceeds budget 60000ms
429, attempt 6                                   -> give_up  exceeds maxAttempts 5
200                                              -> done     not in retryable set [429, 503]""") + """
    <p><code>defer</code> is for waits longer than you want to hold an execution open. The workflow sends those items to a placeholder node where you connect your own queue.</p>"""),
        ("start", "Quick start", """
    <p>For the whole workflow, use Import from File in n8n and pick <code>workflows/http-request-with-retry-after.json</code>. For your own workflow, paste <code>snippets/code-node.js</code> into a Code node set to "Run Once for Each Item". To run the tests:</p>""" + pre("npm test")),
        ("options", "How the workflow is wired", """
    <ol class="steps">
      <li><code>Config</code> sets <code>url</code>, <code>method</code> (<code>GET</code>), <code>maxAttempts</code> (5), <code>budgetSeconds</code> (60) and <code>attempt</code> (1).</li>
      <li><code>HTTP Request</code> has "Include Response Headers and Status" and "Never Error" on, so a <code>429</code> reaches the next node instead of stopping the run.</li>
      <li><code>Decide</code>, a Code node, runs <code>nextDelay</code>.</li>
      <li><code>retry</code> goes to <code>Wait</code> for the rounded-up seconds, then <code>Next attempt</code> adds 1 and loops back. <code>defer</code> goes to a re-queue placeholder. <code>done</code> and <code>give_up</code> end the loop.</li>
    </ol>
    <p>The 60 second default budget is there because the n8n Wait node keeps waits under 65 seconds in memory and offloads longer ones to the database.</p>"""),
        ("limits", "Limits", """
    <ul>
      <li>The sample loop handles one item at a time, because <code>Decide</code> reads the attempt count from the last <code>Next attempt</code> run. For many URLs, call it as a sub-workflow per item, for example from Loop Over Items.</li>
      <li><code>defer</code> only routes the item. Connecting a real queue (a table, Redis, a scheduled re-run) is up to you.</li>
      <li>The functions are unit tested. The workflow JSON has not been run against every n8n version.</li>
    </ul>"""),
        ("links", "Links", """
    <p>Source and issues are on <a href="https://github.com/Tthanh2k6/n8n-retry-after">GitHub</a>. For ready-made shop workflows, see <a href="/projects/n8n-vn-sme-pack/">n8n-vn-sme-pack</a>.</p>"""),
    ],
)

CATS = [
    ("agents", "Agents and browsers"),
    ("security", "Supabase security"),
    ("automation", "Automation and data"),
    ("business", "Small business"),
]

# short line for the index page (same as the home shelf)
SHORT = {
    "cdp-share": "One Chrome debug port, many tools",
    "mcp-diet": "Counts what agents load before you type",
    "turbo-desktop": "Drives Windows apps through UI Automation",
    "turbo-android": "Drives Android over ADB, no root",
    "supabase-rls-plugin": "Supabase RLS rules for Cursor",
    "supabase-multitenant-rls": "Tenant isolation migration with tests",
    "vn-sme-offline-tools": "Nine business tools in single HTML files",
    "n8n-vn-sme-pack": "n8n shop workflows and an audit script",
    "n8n-retry-after": "Honours Retry-After in n8n",
}
