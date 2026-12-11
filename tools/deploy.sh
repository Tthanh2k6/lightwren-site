#!/usr/bin/env bash
# Deploy lightwren.com: staging first, real-browser QA, then production, QA again.
# Usage: bash tools/deploy.sh            (staging + QA, stops before production)
#        bash tools/deploy.sh --prod     (staging + QA, then production + QA)
# Needs: `npx wrangler login` done once on this machine. Bump ?v= in note_template.html
# when notes.css changes, and the t.js ?v= hash (md5 first 8) when t.js changes. Never request
# a new ?v= URL before the deploy finishes. Stats: https://lightwren.com/stats?key=<STATS_KEY secret>
set -euo pipefail
cd "$(dirname "$0")/.."
SITE="$PWD"
DIST="$SITE/.dist"; rm -rf "$DIST"; mkdir -p "$DIST"
SHOTS="${TMPDIR:-/tmp}/lightwren-qa"; mkdir -p "$SHOTS"

echo "== build dist ($DIST)"
python - "$SITE" "$DIST" <<'EOF'
import os, shutil, sys
src, dst = sys.argv[1], sys.argv[2]
skip_dirs = {'.git', 'tools', 'functions', 'migrations', '.wrangler', '.dist', 'node_modules'}; skip_files = {'README.md', '.gitignore', 'wrangler.toml'}
for root, dirs, files in os.walk(src):
    dirs[:] = [d for d in dirs if d not in skip_dirs]
    for f in files:
        if root == src and f in skip_files: continue
        rel = os.path.relpath(os.path.join(root, f), src)
        os.makedirs(os.path.join(dst, os.path.dirname(rel)), exist_ok=True)
        shutil.copy2(os.path.join(root, f), os.path.join(dst, rel))
EOF

echo "== slop lint (notes + home)"
python -X utf8 "$HOME/.claude/skills/slop-check/slop_lint.py" index.html styles.css notes 404.html --min med || true

echo "== deploy staging"
npx wrangler d1 migrations apply lightwren-analytics --remote
npx wrangler pages deploy "$DIST" --project-name lightwren --branch staging --commit-dirty=true
echo "== QA staging"
( cd "$SHOTS" && python "$SITE/tools/qa.py" https://staging.lightwren.pages.dev staging ) | tee "$SHOTS/staging.txt"
grep -q '^PASS' "$SHOTS/staging.txt" || { echo "STAGING QA FAILED, not deploying production"; exit 1; }

if [[ "${1:-}" != "--prod" ]]; then echo "Staging OK. Screenshots: $SHOTS. Re-run with --prod to ship."; exit 0; fi

echo "== deploy production"
npx wrangler pages deploy "$DIST" --project-name lightwren --branch main --commit-dirty=true
echo "== QA production"
( cd "$SHOTS" && python "$SITE/tools/qa.py" https://lightwren.com prod ) | tee "$SHOTS/prod.txt"
grep -q '^PASS' "$SHOTS/prod.txt" || { echo "PRODUCTION QA FAILED"; exit 1; }
echo "Production OK. Screenshots: $SHOTS"
