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
import os, shutil, subprocess, sys
src, dst = sys.argv[1], sys.argv[2]
# Only files git tracks are shipped, so scratch files left in this folder never go public. `git add` new pages first.
skip_dirs = ('tools/', 'functions/', 'migrations/'); skip_files = {'README.md', '.gitignore', 'wrangler.toml'}
for rel in subprocess.run(['git', '-C', src, 'ls-files', '-z'], capture_output=True, check=True, text=True, encoding='utf8').stdout.split('\0'):
    if not rel or rel in skip_files or rel.startswith(skip_dirs): continue
    os.makedirs(os.path.join(dst, os.path.dirname(rel)), exist_ok=True)
    shutil.copy2(os.path.join(src, rel), os.path.join(dst, rel))
left = subprocess.run(['git', '-C', src, 'ls-files', '--others', '--exclude-standard'], capture_output=True, check=True, text=True, encoding='utf8').stdout.split()
if left: print('not shipped (untracked):', ', '.join(left))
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
