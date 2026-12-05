# ios.md ― iOS（SwiftUI）の実装レシピ

数値は tokens.md の推奨値、意味名は tokens.md の対応表と同じ名前を使う。

> **検証状況**：本書の Swift コードは、この環境にコンパイラが無いため**未コンパイル**。組み込み時に必ずビルドし、実機で確認すること。確認できなかった項目は報告の「未確認事項」に書く。

## 方針

- SwiftUI に「リピートするグラデーション」はない。流れは `AngularGradient` を回転させて作る（円環の縁は回転が自然で、折り返し色列なら継ぎ目が出ない）。
- 流れる縁は `TimelineView(.animation)` を **Thinking の間だけ**合成する。待機中は静止ビューで、更新が走らない。
- 「動きを減らす」は `@Environment(\.accessibilityReduceMotion)`、非表示時の停止は `@Environment(\.scenePhase)`。
- 色はテーマ層の 1 ファイル（`FlowingTokens.swift`）にだけ置く。Asset Catalog の Color Set に Light/Dark を持たせる運用でもよいが、その場合も hex の正本は tokens.md。

## テーマ層（`FlowingTokens.swift`）

```swift
import SwiftUI

enum FlowingState { case idle, listening, thinking, ready }
enum FlowingStage { case onDemand, hero, ambient }   // 段階 1 / 2 / 3

enum FlowingTokens {
    static let stage: FlowingStage = .onDemand       // アプリで 1 つ

    private static func loop(_ a: Color, _ b: Color, _ c: Color) -> [Color] { [a, b, c, b, a] }
    static func primary(dark: Bool) -> [Color] {
        dark ? loop(Color(hex: 0x4285F4), Color(hex: 0x35A5F5), Color(hex: 0x01C6E0))
             : loop(Color(hex: 0x3A7BE8), Color(hex: 0x1F87D8), Color(hex: 0x0089A3))
    }
    static func accent(dark: Bool) -> [Color] {
        dark ? loop(Color(hex: 0xEA4335), Color(hex: 0xF2604C), Color(hex: 0xFF7A9E))
             : loop(Color(hex: 0xE53B2E), Color(hex: 0xE0384F), Color(hex: 0xD6336C))
    }
    static let glowPrimary = Color(hex: 0x35A5F5)
    static let full: [Color] = [                      // ロゴ・アイコン・スプラッシュ専用
        0x4285F4, 0x35A5F5, 0x01C6E0, 0x8F6BF0, 0xEA4335, 0xF2604C,
        0xFF7A9E, 0xFF9A52, 0xFBBC05, 0xFFCE3D, 0x8FE388, 0x34A853,
    ].map { Color(hex: $0) }

    static func glowIdle(dark: Bool) -> Double { dark ? 0.35 : 0.25 }
    static func glowActive(dark: Bool) -> Double { dark ? 0.70 : 0.55 }

    static let pulsePeriod = 3.2, listenPeriod = 1.6, flowPeriod = 2.4
    static let ringWidth: CGFloat = 2
    static let glowBlurRatio: CGFloat = 0.8          // 短辺に対する倍率（0.6〜1.0）
}

extension Color {
    init(hex: UInt32) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255)
    }
}
```

## 共通部品（`FlowingRing.swift`）

```swift
import SwiftUI

struct FlowingRing<Content: View>: View {
    let state: FlowingState
    @ViewBuilder var content: () -> Content

    @Environment(\.colorScheme) private var scheme
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.scenePhase) private var scenePhase

    private var idleRing: Double { FlowingTokens.stage == .hero ? 0.5 : 0 }

    var body: some View {
        let colors = FlowingTokens.primary(dark: scheme == .dark)
        content()
            .padding(FlowingTokens.ringWidth)
            .overlay { ring(colors) }
            .animation(.easeInOut(duration: 0.4), value: state)
    }

    @ViewBuilder
    private func ring(_ colors: [Color]) -> some View {
        if state == .thinking && !reduceMotion && scenePhase == .active {
            // Thinking の間だけ TimelineView を合成（待機中は何も更新しない）
            TimelineView(.animation) { ctx in
                let t = ctx.date.timeIntervalSinceReferenceDate
                let angle = (t.truncatingRemainder(dividingBy: FlowingTokens.flowPeriod) / FlowingTokens.flowPeriod) * 360
                Capsule().strokeBorder(
                    AngularGradient(colors: colors, center: .center, angle: .degrees(angle)),
                    lineWidth: FlowingTokens.ringWidth)
            }
        } else {
            // 静止：動きを減らす設定でも合図は残す
            Capsule()
                .strokeBorder(AngularGradient(colors: colors, center: .center),
                              lineWidth: FlowingTokens.ringWidth)
                .opacity(state == .idle ? idleRing : 1)
        }
    }
}
```

- グロー：背後に同形（`Capsule().fill(FlowingTokens.glowPrimary)`）を置き、`.blur(radius: 短辺 * FlowingTokens.glowBlurRatio / 2)` と `.opacity(...)`（`glowIdle/glowActive`）をかける。脈動は `withAnimation(.easeInOut(duration: listenPeriod / 2).repeatForever(autoreverses: true))` を **Listening の間だけ**起動する。`reduceMotion` なら起動せず `glowActive` で静止。広い面積には使わない。
- 状態の通知（光以外の手がかり）：可視の短い文言を併記し、状態が変わったら次で読み上げる。

```swift
UIAccessibility.post(notification: .announcement, argument: "回答を考えています")
```

- 完了（Ready）：0.6 秒でピーク → 1.2 秒で待機へ、1 回だけ。`withAnimation(.easeOut(duration: 0.6)) { glow = active }` のあと `withAnimation(.easeInOut(duration: 1.2)) { glow = shownIdle }`。
- ホーム画面ウィジェット（WidgetKit）は連続アニメーションができない。光は**静止状態の表現**（assets.md）だけにする。
