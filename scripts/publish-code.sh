#!/usr/bin/env bash
#
# code.sonagi.space 게시 스크립트
#   JupyterLite 정적 사이트를 빌드해 Cloudflare Pages `sonagi-code`에 올린다.
#
# 사용법
#   ./scripts/publish-code.sh              # 빌드 + 배포
#   ./scripts/publish-code.sh --no-deploy  # 빌드만
#
# 환경변수
#   PAGES_PROJECT (기본 sonagi-code)
#   PAGES_BRANCH  (기본 main)
#   JUPYTER       (기본: 저장소 .venv/bin/jupyter, 없으면 PATH의 jupyter)
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$ROOT/dist"
PROJECT="${PAGES_PROJECT:-sonagi-code}"
BRANCH="${PAGES_BRANCH:-main}"

DEPLOY=1
for arg in "$@"; do
  case "$arg" in
    --no-deploy) DEPLOY=0 ;;
    -h|--help) sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "알 수 없는 옵션: $arg (--no-deploy / --help)" >&2; exit 2 ;;
  esac
done

if [ -z "${JUPYTER:-}" ]; then
  if [ -x "$ROOT/.venv/bin/jupyter" ]; then
    JUPYTER="$ROOT/.venv/bin/jupyter"
  else
    JUPYTER="jupyter"
  fi
fi

echo "== JupyterLite 빌드: $DIST"
rm -rf "$DIST"
"$JUPYTER" lite build --lite-dir "$ROOT" --contents "$ROOT/examples" --output-dir "$DIST"

if [ ! -s "$DIST/index.html" ]; then
  echo "❌ dist/index.html 이 비어 있습니다. 배포를 중단합니다." >&2
  exit 1
fi

echo "== 결과: $(du -sh "$DIST" | cut -f1) · $(find "$DIST" -type f | wc -l) files"

if [ "$DEPLOY" = 0 ]; then
  echo "== 빌드만 완료 (--no-deploy)"
  exit 0
fi

echo "== Cloudflare Pages 배포: $PROJECT ($BRANCH)"
npx --yes wrangler@latest pages deploy "$DIST" \
  --project-name "$PROJECT" \
  --branch "$BRANCH" \
  --commit-dirty=true

echo "== 완료: https://code.sonagi.space"
