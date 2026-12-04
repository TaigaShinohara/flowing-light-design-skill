# native.md ― Android Compose / Flutter の実装レシピ

## Android Jetpack Compose

色ペアはテーマ層の1ファイル（例：`FlowingTokens.kt`）にだけ定義し、共通コンポーネントから参照する。画面側のファイルに色値を書かない。

```kotlin
// テーマ層に1回だけ置く（tokens.md が正本）
object FlowingTokens {
    val Blue = listOf(Color(0xFF4285F4), Color(0xFF35A5F5), Color(0xFF01C6E0))
    val Red  = listOf(Color(0xFFEA4335), Color(0xFFF2604C), Color(0xFFFF7A9E))
    val Full = Blue + Red + listOf(Color(0xFFFBBC05), Color(0xFF34A853))
}

// 考えている間だけ流れる縁。待機中はアニメーション自体を起動しない
// （rememberInfiniteTransition を常時回すと待機中も再描画が続くため、
//   thinking の時だけアニメーション側を合成する）
@Composable
fun FlowingRing(thinking: Boolean, content: @Composable () -> Unit) {
    var shift = 0f
    if (thinking) {
        val transition = rememberInfiniteTransition(label = "fl")
        shift = transition.animateFloat(
            initialValue = 0f, targetValue = 1000f,
            animationSpec = infiniteRepeatable(tween(2400, easing = LinearEasing)),
            label = "shift"
        ).value
    }
    val brush = Brush.linearGradient(
        colors = FlowingTokens.Full,
        start = Offset(shift, 0f), end = Offset(shift + 600f, 300f)
    )
    Box(Modifier.border(2.dp, brush, RoundedCornerShape(999.dp)).padding(2.dp)) { content() }
}
```

- グローは `Modifier.shadow()` の色付き版が標準 API に無いため、背後に同形を置いて `blur()`（API 31+）するか、Canvas で radialGradient を描く。方式はプロジェクト内で1つに統一する。
- 脈動は `animateFloat` で alpha 0.25↔0.40、周期 3200ms、EaseInOut。点滅は作らない。
- システムの「アニメーションを削除」設定（Settings.Global の animator duration scale = 0）を尊重し、その場合は静止グラデーションにする。

## Flutter

```dart
// 流れるグラデーションの縁（考えている間だけアニメーション）
class FlowingRing extends StatelessWidget {
  const FlowingRing({super.key, required this.thinking, required this.child});
  final bool thinking;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final grad = const LinearGradient(colors: [
      Color(0xFF4285F4), Color(0xFF01C6E0),
      Color(0xFFEA4335), Color(0xFFFF7A9E),
      Color(0xFFFBBC05), Color(0xFF34A853),
    ]);
    return AnimatedContainer(
      duration: const Duration(milliseconds: 600),
      padding: const EdgeInsets.all(2),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(999),
        gradient: thinking ? grad : null,
        color: thinking ? null : Colors.transparent,
      ),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(999),
          color: Theme.of(context).colorScheme.surface,
        ),
        child: child,
      ),
    );
  }
}
```

- 流れの位相アニメーションが要る場合は `AnimationController`（2400ms、repeat）で Gradient の begin/end をずらす。画面が非表示になったら止める。
- グローは背後に同形 Container を置き `ImageFilter.blur(sigmaX: 14, sigmaY: 14)` でぼかす。広い面積には使わない。
- `MediaQuery.disableAnimations` が true の場合はアニメーションを止め、静止グラデーションにする。

## 共通の注意

- 光るコンポーネントは共通部品として1実装だけ置き、画面側は「状態」を渡すだけにする（画面ごとに色や周期を変えない）。
- 段階はアプリ単位で1つ。段階2と決めたアプリでは全画面で地をグレースケールに落とす。段階1・3のアプリでは全画面でプロジェクトの紙色を保つ。画面単位で切り替えない。
- Flutter の色リストも `flowing_tokens.dart` 等のテーマ層1ファイルにだけ置き、各 Widget に色値を直書きしない。上記の FlowingRing 内の色リストはトークン参照へ置き換えて使う。
- 発光の見え方は実機パネルで変わる。実機確認が要る項目は待ち行列に置き、JVM 側では状態と色値のテストで担保する。
