# web.md ― Web / Space / Chrome 拡張の実装レシピ

CSS 変数を正本トークンとして置き、コンポーネントは変数だけを参照する。画面ごとに色を直書きしない。トークンと共通クラスはアプリ全体で読み込む1ファイル（テーマ層）にだけ置き、ページ・画面側の style に hex を書いたら適用未完了とする（quality.md 項目2）。

## トークン

```css
:root{
  --fl-blue:#4285F4; --fl-blue-mid:#35A5F5; --fl-blue-hi:#01C6E0;
  --fl-red:#EA4335;  --fl-red-mid:#F2604C;  --fl-red-hi:#FF7A9E;
  --fl-yellow:#FBBC05; --fl-yellow-mid:#FFCE3D; --fl-yellow-hi:#FFE98A;
  --fl-green:#34A853; --fl-green-mid:#4CC36B; --fl-green-hi:#8FE388;
  --fl-grad: linear-gradient(100deg,
    var(--fl-blue), var(--fl-blue-hi) 22%,
    var(--fl-red) 45%, var(--fl-red-hi) 58%,
    var(--fl-yellow) 78%, var(--fl-green));
}
```

## 光る縁（入力欄・検索バー・カードの合図）

面そのものは塗らず、縁だけにグラデーションを流す。

```css
.fl-ring{
  border-radius:999px;
  padding:1.5px;               /* 縁の太さ */
  background:var(--fl-grad);
  background-size:220% 220%;
}
.fl-ring > .fl-inner{
  border-radius:inherit;
  background:var(--hatch-widget-surface, #fff);
}
/* 考えている間だけ流す */
.fl-ring.is-thinking{ animation: fl-flow 2.4s linear infinite; }
@keyframes fl-flow{
  0%{background-position:0% 50%} 100%{background-position:220% 50%}
}
```

## 背後のグロー

```css
.fl-glow{ position:relative; }
.fl-glow::before{
  content:""; position:absolute; inset:-6px; z-index:-1;
  border-radius:inherit;
  background:var(--fl-grad);
  filter:blur(14px);
  opacity:.35;                 /* 待機。活動中ピークは .55〜.7 */
}
.fl-glow.is-listening::before{ animation: fl-pulse 1.6s ease-in-out infinite; }
@keyframes fl-pulse{
  0%,100%{opacity:.3; transform:scale(1)}
  50%{opacity:.6; transform:scale(1.03)}
}
```

## 流れるプログレス（生成中）

```css
.fl-progress{
  height:4px; border-radius:999px; overflow:hidden;
  background:color-mix(in srgb, currentColor 12%, transparent);
}
.fl-progress > i{
  display:block; height:100%; width:40%;
  background:var(--fl-grad); background-size:220% 220%;
  animation: fl-slide 1.8s ease-in-out infinite, fl-flow 2.4s linear infinite;
}
@keyframes fl-slide{
  0%{transform:translateX(-110%)} 100%{transform:translateX(280%)}
}
```

## 動きを減らす設定（必須）

```css
@media (prefers-reduced-motion: reduce){
  .fl-ring, .fl-glow::before, .fl-progress > i{ animation:none !important; }
}
```

## 注意

- `.fl-glow::before` は `z-index:-1` で親の背景より後ろへ行くことがある。親に `isolation:isolate` を付け、グローがページ背景の後ろに隠れないことをライト／ダーク両方で確認する。
- `backdrop-filter` のガラスと組み合わせる場合は simple_glass の web.md を正本とし、本書は縁とグローだけを足す。
- グラデーション文字（background-clip:text）はロゴと大きな見出しだけ。本文・ボタンラベルには使わない。
- blur は広い面積に常時かけない（描画負荷）。グローは合図要素の背後だけに限定する。
