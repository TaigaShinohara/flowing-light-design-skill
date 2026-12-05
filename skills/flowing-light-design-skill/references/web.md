# web.md ― Web / Space / Chrome 拡張の実装レシピ

CSS 変数を正本トークンとして置き、コンポーネントは**意味名の変数だけ**を参照する（意味名は tokens.md）。トークンと共通クラスはアプリ全体で読み込む 1 ファイル（テーマ層）にだけ置き、ページ・画面側の style に hex を書いたら適用未完了（quality.md 項目 2、`scripts/check-theme-layer.sh` で点検）。

このレシピは Chromium で動作確認済み（リングの周回に継ぎ目がないこと、マスクの縁、コンソールエラーなし）。数値はすべて tokens.md の推奨値。

## トークン（テーマ層）

```css
:root{
  color-scheme: light dark;

  /* --- palette（生の色。コンポーネントは直接参照しない）--- */
  --flowing-blue-0:#4285F4;  --flowing-blue-1:#35A5F5;  --flowing-blue-2:#01C6E0;
  --flowing-red-0:#EA4335;   --flowing-red-1:#F2604C;   --flowing-red-2:#FF7A9E;
  --flowing-yellow-0:#FBBC05;--flowing-yellow-1:#FFCE3D;
  --flowing-green-0:#34A853; --flowing-green-2:#8FE388;
  --flowing-bridge-br:#8F6BF0; --flowing-bridge-ry:#FF9A52;

  /* --- 意味名：リング／インジケーター（ライトは白地 3:1 以上のリング色、ダークは基色→高輝度側）--- */
  --flowing-primary-0: light-dark(#3A7BE8, #4285F4);
  --flowing-primary-1: light-dark(#1F87D8, #35A5F5);
  --flowing-primary-2: light-dark(#0089A3, #01C6E0);
  --flowing-accent-0:  light-dark(#E53B2E, #EA4335);
  --flowing-accent-1:  light-dark(#E0384F, #F2604C);
  --flowing-accent-2:  light-dark(#D6336C, #FF7A9E);

  /* --- 意味名：グロー（装飾。モード非依存の高輝度ペア）--- */
  --flowing-glow-0:var(--flowing-blue-0);
  --flowing-glow-1:var(--flowing-blue-1);
  --flowing-glow-2:var(--flowing-blue-2);

  /* --- 折り返し（先頭色＝末尾色にして周回の継ぎ目を消す）--- */
  --flowing-primary-loop: linear-gradient(90deg,
    var(--flowing-primary-0), var(--flowing-primary-1), var(--flowing-primary-2),
    var(--flowing-primary-1), var(--flowing-primary-0));
  --flowing-glow-gradient: linear-gradient(90deg,
    var(--flowing-glow-0), var(--flowing-glow-1), var(--flowing-glow-2),
    var(--flowing-glow-1), var(--flowing-glow-0));
  /* ロゴ・アイコン・スプラッシュ専用（画面内の通常パーツでは使わない）*/
  --flowing-full: linear-gradient(100deg,
    var(--flowing-blue-0), var(--flowing-blue-1), var(--flowing-blue-2), var(--flowing-bridge-br),
    var(--flowing-red-0), var(--flowing-red-1), var(--flowing-red-2), var(--flowing-bridge-ry),
    var(--flowing-yellow-0), var(--flowing-yellow-1), var(--flowing-green-2), var(--flowing-green-0));

  /* --- 数値 --- */
  --flowing-ring-width:2px;
  --flowing-pulse-period:3.2s;
  --flowing-listen-period:1.6s;
  --flowing-flow-period:2.4s;
  --flowing-glow-idle:.25;   /* ライト。ダークは下で上書き */
  --flowing-glow-active:.55;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){ --flowing-glow-idle:.35; --flowing-glow-active:.70; }
}
:root[data-theme="dark"]{ color-scheme:dark; --flowing-glow-idle:.35; --flowing-glow-active:.70; }
:root[data-theme="light"]{ color-scheme:light; }

/* --- 段階（アプリで 1 つ。data-flowing-stage をルートに付ける）---
   1 必要な瞬間だけ（既定）：待機は無発光
   2 光が主役：待機は Idle で静止
   3 常時・弱く：待機は Idle↔Idle+.15 を 3.2 秒で脈動 */
:root,
:root[data-flowing-stage="1"]{ --flowing-glow-idle-shown:0; --flowing-ring-idle-shown:0; }
:root[data-flowing-stage="2"]{ --flowing-glow-idle-shown:var(--flowing-glow-idle); --flowing-ring-idle-shown:.5; }
:root[data-flowing-stage="3"]{ --flowing-glow-idle-shown:var(--flowing-glow-idle); --flowing-ring-idle-shown:0; }
```

## 光る縁（入力欄・検索バー・カードの合図）

面は塗らず、縁だけにグラデーションを流す。内側の背景色に依存しない（マスクで縁だけ抜く）。折り返しグラデーションを `background-size:200%` にし、`background-position-x` を 0%→200%（ちょうど 1 タイル分）動かすと、継ぎ目なく周回する。

```css
.fl-ring{ position:relative; border-radius:var(--fl-radius,999px); isolation:isolate; }
.fl-ring::before{
  content:""; position:absolute; inset:0; border-radius:inherit; pointer-events:none;
  padding:var(--flowing-ring-width);
  background:var(--flowing-primary-loop); background-size:200% 100%;
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor;
          mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
          mask-composite:exclude;
  opacity:var(--flowing-ring-idle-shown);       /* 段階1＝見えない */
  transition:opacity .4s ease-in-out;
}
.fl-ring.is-listening::before{ opacity:1; }
.fl-ring.is-thinking::before{
  opacity:1; animation:fl-flow var(--flowing-flow-period) linear infinite;
}
.fl-ring.is-ready::before{ animation:fl-ring-ready 1.8s ease-in-out 1; }   /* 0.6秒ピーク→1.2秒で待機へ */
.fl-ring.is-accent::before{
  background-image:linear-gradient(90deg,
    var(--flowing-accent-0), var(--flowing-accent-1), var(--flowing-accent-2),
    var(--flowing-accent-1), var(--flowing-accent-0));
}
@keyframes fl-flow{ from{background-position-x:0%} to{background-position-x:200%} }
@keyframes fl-ring-ready{
  0%,100%{opacity:var(--flowing-ring-idle-shown)} 33.3%{opacity:1}
}
```

## 背後のグロー（装飾。対象の短辺からぼかし半径を出す）

```css
.fl-glow{ position:relative; isolation:isolate; --fl-short:40px; /* 対象の短辺。コンポーネントごとに指定 */
  --flowing-glow-blur:calc(var(--fl-short) * .8); }          /* 0.6〜1.0 倍の範囲 */
.fl-glow::before{
  content:""; position:absolute; inset:calc(var(--flowing-glow-blur) * -.15); z-index:-1;
  border-radius:inherit; pointer-events:none;
  background:var(--flowing-glow-gradient); background-size:200% 100%;
  filter:blur(var(--flowing-glow-blur));
  opacity:var(--flowing-glow-idle-shown);
  transition:opacity .4s ease-in-out;
}
.fl-glow.is-listening::before{ animation:fl-glow-listen var(--flowing-listen-period) ease-in-out infinite; }
.fl-glow.is-thinking::before{ opacity:calc((var(--flowing-glow-idle) + var(--flowing-glow-active)) / 2); }
.fl-glow.is-ready::before{ animation:fl-glow-ready 1.8s ease-in-out 1; }
/* 段階3：待機の脈動（他の状態クラスが無いときだけ） */
:root[data-flowing-stage="3"] .fl-glow:not(.is-listening):not(.is-thinking):not(.is-ready)::before{
  animation:fl-glow-idle var(--flowing-pulse-period) ease-in-out infinite;
}
@keyframes fl-glow-listen{
  0%,100%{opacity:var(--flowing-glow-idle); transform:scale(1)}
  50%{opacity:var(--flowing-glow-active); transform:scale(1.03)}
}
@keyframes fl-glow-ready{
  0%,100%{opacity:var(--flowing-glow-idle-shown)} 33.3%{opacity:var(--flowing-glow-active)}
}
@keyframes fl-glow-idle{
  0%,100%{opacity:var(--flowing-glow-idle); transform:scale(1)}
  50%{opacity:calc(var(--flowing-glow-idle) + .15); transform:scale(1.03)}
}
```

「聞いている」で入力レベルに追従させるときは、JS から `--fl-level`（0〜1）を渡し、`transform:scale(calc(1 + var(--fl-level) * .1))`（±10%）にする。`animation` と同じプロパティを奪い合うので、追従する間は `fl-glow-listen` の `transform` を外す。

## 流れるプログレス（生成中）

```css
.fl-progress{
  height:4px; border-radius:999px; overflow:hidden;
  background:color-mix(in srgb, currentColor 12%, transparent);
}
.fl-progress > i{
  display:block; height:100%; width:40%;
  background:var(--flowing-primary-loop); background-size:200% 100%;
  animation:fl-slide 1.8s ease-in-out infinite, fl-flow var(--flowing-flow-period) linear infinite;
}
@keyframes fl-slide{ 0%{transform:translateX(-110%)} 100%{transform:translateX(280%)} }
```

## 状態の通知（光以外の手がかり・必須）

光はスクリーンリーダーに伝わらない。**可視の短い文言**を併記し、同じ文言を `role="status"` の領域へ流す。

```html
<div class="fl-ring is-thinking"> … </div>
<span class="fl-label">考え中…</span>
<span class="fl-sr-only" role="status" aria-live="polite">回答を考えています</span>
```

```css
.fl-sr-only{
  position:absolute; width:1px; height:1px; margin:-1px; padding:0; overflow:hidden;
  clip-path:inset(50%); white-space:nowrap; border:0;
}
```

- 状態が変わるたびに文言を差し替える（待機に戻ったら空にする）。毎秒更新しない。
- `.fl-label` は本文と同じコントラスト（4.5:1）で表示する。

## 動きの配慮（必須）

```css
/* 画面が非表示の間は止める（バッテリー） */
[data-fl-paused] .fl-ring::before,
[data-fl-paused] .fl-glow::before,
[data-fl-paused] .fl-progress > i{ animation-play-state:paused !important; }

/* 「動きを減らす」：動きだけ止め、合図は静止グラデーションで残す */
@media (prefers-reduced-motion: reduce){
  .fl-ring::before, .fl-glow::before, .fl-progress > i{ animation:none !important; }
  .fl-glow.is-listening::before{ opacity:var(--flowing-glow-active); }
  .fl-progress > i{ width:100%; opacity:.6; }   /* 不確定の進捗を「40%」に見せない */
}
```

```js
const root = document.documentElement;
document.addEventListener('visibilitychange', () =>
  root.toggleAttribute('data-fl-paused', document.hidden));
// is-ready は 1 回きり。終わったらクラスを外す
document.addEventListener('animationend', e => {
  if (e.animationName === 'fl-ring-ready' || e.animationName === 'fl-glow-ready')
    e.target.classList.remove('is-ready');
});
```

## 注意

- ライトのリングには必ず「ライト用リング色」（意味名 `--flowing-primary-*`）を使う。`--flowing-blue-*` 等の生の色をリングに使うと、黄・シアン側が白地で 3:1 を割る。
- `.fl-glow::before` は親に `isolation:isolate`（上記に含む）を付け、グローがページ背景の後ろに隠れないことをライト／ダーク両方で確認する。
- ガラス（`backdrop-filter`）と組み合わせる場合、ガラス側の質感はプロジェクトの方針に従い、本書は縁とグローだけを足す。
- グラデーション文字（`background-clip:text`）はロゴと大きな見出しだけ。本文・ボタンラベルには使わない。
- blur は広い面積に常時かけない（描画負荷）。グローは合図要素の背後だけに限定する。
- `light-dark()` と `color-mix()` は 2024 年以降のブラウザ前提。古い環境では `:root[data-theme]` ごとに値を並べて定義する。
