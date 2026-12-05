#!/usr/bin/env bash
# テーマ層の外に流光の色値が直書きされていないか点検する（クオリティゲート2）。
# 使い方: scripts/check-theme-layer.sh <ソースのルート> <テーマ層のパス正規表現>
#   例: scripts/check-theme-layer.sh app/src 'theme/|FlowingTokens|flowing_tokens|tokens\.css'
# tokens.md に載っている全 hex（#RRGGBB／0xFFRRGGBB／RRGGBB 形式）を、テーマ層以外のファイルから探す。
# 1 件でも見つかれば終了コード 1。
set -euo pipefail

src="${1:?ソースのルートを指定してください}"
theme="${2:?テーマ層のパス正規表現を指定してください}"
tokens="$(cd "$(dirname "$0")/.." && pwd)/references/tokens.md"

hexes="$(grep -oE '#[0-9A-Fa-f]{6}' "$tokens" | tr -d '#' | tr 'a-f' 'A-F' | sort -u | paste -sd'|' -)"
pattern="(#|0x[Ff]{2}|0X[Ff]{2})(${hexes})\b"

includes=()
for ext in kt java dart swift css scss html js jsx ts tsx vue svelte xml; do includes+=(--include="*.${ext}"); done

hits="$(grep -rniE "${includes[@]}" "$pattern" "$src" 2>/dev/null \
        | grep -vE "$theme" || true)"

if [ -n "$hits" ]; then
  echo "NG: テーマ層の外に流光の色値が直書きされています"
  echo "$hits"
  exit 1
fi
echo "OK: テーマ層の外に流光の色値の直書きはありません"
