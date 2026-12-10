# lightwren.com

Static site for lightwren.com (Cloudflare Pages). No build step: deploy the folder as is.

`tools/og.html` + `tools/shots.py` regenerate `og.png` and QA screenshots.

Deploy: `npx wrangler pages deploy . --project-name lightwren`
