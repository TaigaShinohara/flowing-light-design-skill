# Flowing Light Design Skill（流光デザイン）

![流光デザイン](assets/promo.webp)

Google が 2026 年 12 月に詳述した 10 年ぶりのデザイン刷新（中心の比喩は “energy”）を再現し、**アプリ全体**へ適用するための AI エージェント用スキルです。

発光グラデーションを装飾ではなく、AI やシステムの状態（聞いている／考えている／手伝える）の合図として使います。「流光」は本スキルでの呼び名で、Google の公式名称ではありません。

## 特徴

- **光は状態の言葉**：光る要素すべてに「どの状態の合図か」を対応づける。対応のない発光は付けない
- **アプリ全体適用が義務**：全画面・全パーツ・アプリアイコン・スプラッシュ・ウィジェット・通知表現をカバレッジ表で棚卸しし、全行が埋まるまで納品しない
- **段階はアプリ単位で1つ**：実用アプリは「必要な瞬間だけ」、対話アプリは「光が主役」、アンビエントは「常時・弱く」。画面ごとに変えない
- **色相シフト（hue-shifting）**：明るくなるにつれて色相をずらす（赤→暖かいピンク、青→電気的なシアン）。白へ薄めるだけのグラデーションは禁止
- **実装はテーマ層だけ**：色・周期・グラデーションはテーマ／デザインシステム層の意味名トークンに一元化し、画面への直書きを禁止
- **クオリティゲート12項目**：全体カバレッジ、コントラスト 4.5:1、点滅禁止、「動きを減らす」設定への対応まで点検してから納品

## 構成

| ファイル | 内容 |
| --- | --- |
| `skills/flowing-light-design-skill/SKILL.md` | スキル本体（3原則、全体適用、段階、状態と光の対応、進め方） |
| `skills/flowing-light-design-skill/references/tokens.md` | 色ペア・発光・脈動の数値と、テーマ層の意味名トークンの正本 |
| `skills/flowing-light-design-skill/references/web.md` | Web / Space / Chrome 拡張の実装レシピ（CSS） |
| `skills/flowing-light-design-skill/references/native.md` | Android Compose / Flutter の実装レシピ |
| `skills/flowing-light-design-skill/references/quality.md` | カバレッジ表とクオリティゲート12項目 |
| `skills/flowing-light-design-skill/skill.yaml` | Muse 用スキル定義 |
| `skills/flowing-light-design-skill/agents/openai.yaml` | Codex 用インターフェース定義 |

## 使い方

スキル対応の AI エージェント（Claude / Codex 等）に `skills/flowing-light-design-skill/` を読み込ませ、「流光で」「Gemini みたいに光らせて」などと指定してデザイン・実装を依頼するだけです。既存プロジェクトにアート方針（色の役割）がある場合はそれが正本で、本スキルは色ペアの作り方だけをその役割色へ適用します。

## 出典

Google Design が 2026-12-02 に公開した「AI時代のブランド進化」の詳述。高輝度側の色の hex は Google 未公開のため、本スキルの tokens.md では再現用の近似値であることを明記しています。

## License

MIT License
