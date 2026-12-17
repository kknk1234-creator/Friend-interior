#!/usr/bin/env bash
# 배포: main을 최신으로 올린 뒤 gh-pages(실제 GitHub Pages 소스)에 같은 내용으로 미러 push
# 사용: tools/deploy.sh "커밋 메시지"
set -euo pipefail
cd "$(dirname "$0")/.."
MSG="${1:-deploy}"
git add -A
git -c user.name='프렌드인테리어' -c user.email='kknk1234@gmail.com' commit -qm "$MSG" || echo "(main 변경 없음)"
git push -q origin main
MAIN=$(git rev-parse --short HEAD)
git fetch -q origin gh-pages:refs/remotes/origin/gh-pages -f
git checkout -q gh-pages
git reset -q --hard origin/gh-pages
git read-tree --reset -u main
git -c user.name='프렌드인테리어' -c user.email='kknk1234@gmail.com' commit -qm "gh-pages 미러: main($MAIN) — $MSG"
git push -q origin gh-pages
git checkout -q main
echo "deployed main=$MAIN gh-pages=$(git rev-parse --short origin/gh-pages 2>/dev/null || echo '?')"
