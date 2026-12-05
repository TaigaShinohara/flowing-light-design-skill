#!/usr/bin/env python3
"""tokens.md のリング色が非テキスト 3:1（WCAG 1.4.11）を満たすか検証する。

使い方: python3 scripts/contrast.py [tokens.md のパス]
- 「## ライト用リング色」節の全 hex を 白 / #F7F7F5 / #ECECEA に対して検証
- 「## ダーク用リング色」節の全 hex を #161617 / #232324 に対して検証
失敗があれば終了コード 1。
"""
import re
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent / "references" / "tokens.md"
SECTIONS = {
    "## ライト用リング色": ["#FFFFFF", "#F7F7F5", "#ECECEA"],
    "## ダーク用リング色": ["#161617", "#232324"],
}
THRESHOLD = 3.0


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def section(text: str, header: str) -> str:
    start = text.index(header)
    m = re.search(r"\n## ", text[start + len(header):])
    return text[start: start + len(header) + (m.start() if m else len(text))]


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    text = path.read_text(encoding="utf-8")
    failed = 0
    for header, surfaces in SECTIONS.items():
        found = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}", section(text, header))}
        colors = sorted(found - set(surfaces))  # 地の色（説明文中の hex）は検証対象から除く
        if not colors:
            print(f"ERROR: {header} に色がありません")
            return 1
        for c in colors:
            for s in surfaces:
                ratio = contrast(c, s)
                ok = ratio >= THRESHOLD
                failed += not ok
                print(f"{'OK  ' if ok else 'FAIL'} {c} on {s}: {ratio:.2f}:1  ({header[3:]})")
    print("\n結果:", "全て 3:1 以上" if not failed else f"{failed} 件が 3:1 未満")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
