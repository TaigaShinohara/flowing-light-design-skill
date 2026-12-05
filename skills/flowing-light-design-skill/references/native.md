# native.md ― Android Compose / Flutter の実装レシピ

iOS（SwiftUI）は ios.md。数値は tokens.md の推奨値、意味名は tokens.md の対応表と同じ名前を使う。

> **検証状況**：Web のレシピ（web.md）はブラウザで動作確認済み。本書の Compose／Flutter のコードは、この環境にコンパイラが無いため**未コンパイル**。API は標準ライブラリのみで書いているが、組み込み時に必ずビルドし、実機（特にグローの見え方）で確認すること。確認できなかった項目は報告の「未確認事項」に書く。

## 共通の設計

- 色・周期・不透明度は**テーマ層の 1 ファイル**（`FlowingTokens`）にだけ置く。画面側のファイルに色値を書かない（`scripts/check-theme-layer.sh` で点検）。
- 状態は `FlowingState`（Idle / Listening / Thinking / Ready）で渡す。画面側は状態を渡すだけで、色や周期を決めない。
- 段階（1/2/3）は `FlowingTokens.stage` にアプリで 1 つだけ持つ。
- 周回するグラデーションは**折り返し**（先頭色＝末尾色）＋**リピート**で継ぎ目を消す。`Clamp`（既定）のまま位置をずらすと、枠内が末尾色の単色になる。
- 動き・「動きを減らす」・非表示時の停止はコンポーネント内で処理する。画面ごとに実装しない。

## Android Jetpack Compose

### テーマ層（`FlowingTokens.kt`）

```kotlin
import androidx.compose.ui.graphics.Color

enum class FlowingState { Idle, Listening, Thinking, Ready }
enum class FlowingStage { OnDemand, Hero, Ambient }   // 段階 1 / 2 / 3

object FlowingTokens {
    // アプリで 1 つ。既定は段階 1
    val stage = FlowingStage.OnDemand

    // 意味名 flowingPrimary / flowingAccent：リング用（ライトは白地 3:1 以上）。折り返し済み
    private fun loop(a: Color, b: Color, c: Color) = listOf(a, b, c, b, a)
    fun primary(dark: Boolean) =
        if (dark) loop(Color(0xFF4285F4), Color(0xFF35A5F5), Color(0xFF01C6E0))
        else      loop(Color(0xFF3A7BE8), Color(0xFF1F87D8), Color(0xFF0089A3))
    fun accent(dark: Boolean) =
        if (dark) loop(Color(0xFFEA4335), Color(0xFFF2604C), Color(0xFFFF7A9E))
        else      loop(Color(0xFFE53B2E), Color(0xFFE0384F), Color(0xFFD6336C))

    // 意味名 flowingGlowPrimary：グロー用（装飾。モード非依存）
    val glowPrimary = Color(0xFF35A5F5)

    // 意味名 flowingFull：ロゴ・アイコン・スプラッシュ専用（橋渡し色込み）
    val full = listOf(
        Color(0xFF4285F4), Color(0xFF35A5F5), Color(0xFF01C6E0), Color(0xFF8F6BF0),
        Color(0xFFEA4335), Color(0xFFF2604C), Color(0xFFFF7A9E), Color(0xFFFF9A52),
        Color(0xFFFBBC05), Color(0xFFFFCE3D), Color(0xFF8FE388), Color(0xFF34A853),
    )

    fun glowIdle(dark: Boolean) = if (dark) 0.35f else 0.25f
    fun glowActive(dark: Boolean) = if (dark) 0.70f else 0.55f

    const val PulsePeriodMs = 3200
    const val ListenPeriodMs = 1600
    const val FlowPeriodMs = 2400
    const val ReadyPeakMs = 600
    const val ReadySettleMs = 1200
    const val GlowBlurRatio = 0.8f       // 短辺に対する倍率（0.6〜1.0）
    const val RingWidthDp = 2f
}
```

### 共通部品（`FlowingComponents.kt`）

```kotlin
import android.provider.Settings
import androidx.compose.animation.core.*
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.TileMode
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp

/** システムの「アニメーションを削除」（animator duration scale = 0）を尊重する */
@Composable
fun rememberFlowingReduceMotion(): Boolean {
    val context = LocalContext.current
    return remember(context) {
        Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
    }
}

/** 光る縁。Thinking の間だけ流れる。待機中はアニメーションを一切起動しない */
@Composable
fun FlowingRing(
    state: FlowingState,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit,
) {
    val dark = isSystemInDarkTheme()
    val reduce = rememberFlowingReduceMotion()
    val colors = FlowingTokens.primary(dark)

    // 流れの位相（0→1 で 1 タイル分）。Thinking 以外は位相 0 の定数
    val phase: State<Float> =
        if (state == FlowingState.Thinking && !reduce) {
            rememberInfiniteTransition(label = "flow").animateFloat(
                initialValue = 0f, targetValue = 1f,
                animationSpec = infiniteRepeatable(tween(FlowingTokens.FlowPeriodMs, easing = LinearEasing)),
                label = "phase",
            )
        } else {
            remember { mutableStateOf(0f) }
        }

    // 段階 1 は待機で見えない。段階 2 は 50%（tokens.md）
    val idleRing = if (FlowingTokens.stage == FlowingStage.Hero) 0.5f else 0f
    val ringAlpha by animateFloatAsState(
        targetValue = if (state == FlowingState.Idle) idleRing else 1f,
        animationSpec = tween(400, easing = FastOutSlowInEasing),
        label = "ringAlpha",
    )

    Box(
        modifier
            .drawBehind {                                  // 描画フェーズで読むので再コンポーズは起きない
                if (ringAlpha <= 0f) return@drawBehind
                val w = size.width
                val sw = FlowingTokens.RingWidthDp.dp.toPx()
                val brush = Brush.linearGradient(
                    colors = colors,
                    start = Offset(phase.value * w, 0f),
                    end = Offset(phase.value * w + w, 0f),
                    tileMode = TileMode.Repeated,          // Clamp だと位置をずらすと単色になる
                )
                drawRoundRect(
                    brush = brush,
                    topLeft = Offset(sw / 2, sw / 2),
                    size = Size(size.width - sw, size.height - sw),
                    cornerRadius = CornerRadius(size.height / 2),
                    alpha = ringAlpha,
                    style = Stroke(width = sw),
                )
            }
            .padding(FlowingTokens.RingWidthDp.dp),
    ) { content() }
}

/** 背後のグロー（装飾）。ぼかし API に依存せず、放射状グラデーションで描く */
@Composable
fun Modifier.flowingGlow(state: FlowingState): Modifier {
    val dark = isSystemInDarkTheme()
    val reduce = rememberFlowingReduceMotion()
    val idle = FlowingTokens.glowIdle(dark)
    val active = FlowingTokens.glowActive(dark)
    val shownIdle = if (FlowingTokens.stage == FlowingStage.OnDemand) 0f else idle

    // Ready は 1 回だけ：0.6 秒でピーク→ 1.2 秒で待機へ
    val ready = remember { Animatable(shownIdle) }
    LaunchedEffect(state) {
        if (state == FlowingState.Ready) {
            if (!reduce) ready.animateTo(active, tween(FlowingTokens.ReadyPeakMs, easing = FastOutSlowInEasing))
            ready.animateTo(shownIdle, tween(FlowingTokens.ReadySettleMs, easing = FastOutSlowInEasing))
        } else {
            ready.snapTo(shownIdle)
        }
    }

    val alpha: State<Float> = when {
        state == FlowingState.Listening && !reduce ->
            rememberInfiniteTransition(label = "listen").animateFloat(
                idle, active,
                infiniteRepeatable(tween(FlowingTokens.ListenPeriodMs / 2, easing = FastOutSlowInEasing), RepeatMode.Reverse),
                label = "listenAlpha",
            )
        state == FlowingState.Listening -> rememberUpdatedState(active)
        state == FlowingState.Thinking -> rememberUpdatedState((idle + active) / 2f)
        state == FlowingState.Ready -> ready
        FlowingTokens.stage == FlowingStage.Ambient && !reduce ->
            rememberInfiniteTransition(label = "ambient").animateFloat(
                idle, idle + 0.15f,
                infiniteRepeatable(tween(FlowingTokens.PulsePeriodMs / 2, easing = FastOutSlowInEasing), RepeatMode.Reverse),
                label = "ambientAlpha",
            )
        else -> rememberUpdatedState(shownIdle)
    }

    return this.drawBehind {
        val a = alpha.value
        if (a <= 0f) return@drawBehind
        val ramp = size.minDimension * FlowingTokens.GlowBlurRatio
        val radius = size.maxDimension / 2f + ramp
        val solid = (size.maxDimension / 2f) / radius
        drawRect(
            brush = Brush.radialGradient(
                0f to FlowingTokens.glowPrimary.copy(alpha = a),
                solid to FlowingTokens.glowPrimary.copy(alpha = a),
                1f to Color.Transparent,
                center = center, radius = radius,
            ),
            topLeft = Offset(-ramp, -ramp),
            size = Size(size.width + ramp * 2, size.height + ramp * 2),
        )
    }
}
```

- 状態の通知（光以外の手がかり）：可視の短い文言を併記し、状態が変わったら `Modifier.semantics { liveRegion = LiveRegionMode.Polite; contentDescription = "回答を考えています" }` をその文言に付ける。
- 「聞いている」の入力レベル追従は、`phase`／`alpha` に入力レベル（0〜1）を足す形で FlowingTokens 側に引数を追加する（±10%）。画面側で係数を持たない。
- アプリが非表示の間の停止：`rememberInfiniteTransition` は画面が前面にある間だけ進む（Compose の通常のライフサイクル）。`Lifecycle` が `STARTED` を割ったら `state` を `Idle` に落とす実装を、状態を持つ側（ViewModel）に 1 か所だけ置く。
- ぼかし（`Modifier.blur()`）は API 31+ で、対象と内容の両方をぼかす。背後だけぼかしたい場合は使わず、上記の放射状グラデーションにする。

## Flutter

### テーマ層（`flowing_tokens.dart`）

```dart
import 'package:flutter/material.dart';

enum FlowingState { idle, listening, thinking, ready }
enum FlowingStage { onDemand, hero, ambient } // 段階 1 / 2 / 3

class FlowingTokens {
  FlowingTokens._();
  static const stage = FlowingStage.onDemand; // アプリで 1 つ

  static List<Color> _loop(Color a, Color b, Color c) => [a, b, c, b, a];
  static List<Color> primary({required bool dark}) => dark
      ? _loop(const Color(0xFF4285F4), const Color(0xFF35A5F5), const Color(0xFF01C6E0))
      : _loop(const Color(0xFF3A7BE8), const Color(0xFF1F87D8), const Color(0xFF0089A3));
  static List<Color> accent({required bool dark}) => dark
      ? _loop(const Color(0xFFEA4335), const Color(0xFFF2604C), const Color(0xFFFF7A9E))
      : _loop(const Color(0xFFE53B2E), const Color(0xFFE0384F), const Color(0xFFD6336C));

  static const glowPrimary = Color(0xFF35A5F5);
  static const full = [ // ロゴ・アイコン・スプラッシュ専用
    Color(0xFF4285F4), Color(0xFF35A5F5), Color(0xFF01C6E0), Color(0xFF8F6BF0),
    Color(0xFFEA4335), Color(0xFFF2604C), Color(0xFFFF7A9E), Color(0xFFFF9A52),
    Color(0xFFFBBC05), Color(0xFFFFCE3D), Color(0xFF8FE388), Color(0xFF34A853),
  ];

  static double glowIdle({required bool dark}) => dark ? 0.35 : 0.25;
  static double glowActive({required bool dark}) => dark ? 0.70 : 0.55;

  static const pulsePeriod = Duration(milliseconds: 3200);
  static const listenPeriod = Duration(milliseconds: 1600);
  static const flowPeriod = Duration(milliseconds: 2400);
  static const ringWidth = 2.0;
}
```

### 共通部品（`flowing_ring.dart`）

```dart
import 'package:flutter/material.dart';
import 'flowing_tokens.dart';

class _Slide extends GradientTransform {
  const _Slide(this.dx);
  final double dx;
  @override
  Matrix4? transform(Rect bounds, {TextDirection? textDirection}) =>
      Matrix4.translationValues(dx * bounds.width, 0, 0);
}

class _RingPainter extends CustomPainter {
  _RingPainter({required this.colors, required this.phase, required this.alpha})
      : super(repaint: phase);
  final List<Color> colors;
  final Animation<double> phase;
  final double alpha;

  @override
  void paint(Canvas canvas, Size size) {
    if (alpha <= 0) return;
    const sw = FlowingTokens.ringWidth;
    final rect = Offset.zero & size;
    final a = (255 * alpha).round();
    final shader = LinearGradient(
      colors: [for (final c in colors) c.withAlpha(a)],
      tileMode: TileMode.repeated, // 折り返し済みの色列＋リピートで周回の継ぎ目を消す
      transform: _Slide(phase.value),
    ).createShader(rect);
    canvas.drawRRect(
      RRect.fromRectAndRadius(rect.deflate(sw / 2), Radius.circular(size.height / 2)),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = sw
        ..shader = shader,
    );
  }

  @override
  bool shouldRepaint(_RingPainter old) => old.colors != colors || old.alpha != alpha;
}

/// 光る縁。thinking の間だけ流れる。待機中は AnimationController を動かさない
class FlowingRing extends StatefulWidget {
  const FlowingRing({super.key, required this.state, required this.child});
  final FlowingState state;
  final Widget child;
  @override
  State<FlowingRing> createState() => _FlowingRingState();
}

class _FlowingRingState extends State<FlowingRing>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: FlowingTokens.flowPeriod);
  bool _foreground = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState s) {
    _foreground = s == AppLifecycleState.resumed; // 非表示の間は止める（バッテリー）
    _sync();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _sync();
  }

  @override
  void didUpdateWidget(FlowingRing old) {
    super.didUpdateWidget(old);
    _sync();
  }

  void _sync() {
    final reduce = MediaQuery.maybeOf(context)?.disableAnimations ?? false;
    final run = widget.state == FlowingState.thinking && !reduce && _foreground;
    if (run && !_c.isAnimating) {
      _c.repeat();
    } else if (!run && _c.isAnimating) {
      _c.stop();
      _c.value = 0;
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    final idle = FlowingTokens.stage == FlowingStage.hero ? 0.5 : 0.0;
    final alpha = widget.state == FlowingState.idle ? idle : 1.0;
    return CustomPaint(
      foregroundPainter: _RingPainter(
        colors: FlowingTokens.primary(dark: dark),
        phase: _c,
        alpha: alpha,
      ),
      child: Padding(padding: const EdgeInsets.all(FlowingTokens.ringWidth), child: widget.child),
    );
  }
}
```

- グローは背後に同形の `DecoratedBox`（`BoxShadow` を**使わず**、`ImageFilter.blur(sigmaX: s, sigmaY: s)` の `ImageFiltered`）で置く。`s` は対象の短辺 × 0.8 ÷ 2（σ は半径のおよそ半分）。不透明度は `FlowingTokens.glowIdle/glowActive`、脈動は `AnimationController` を状態に応じて Ring と同じ要領で起動／停止する。広い面積には使わない。
- 状態の通知：可視の短い文言を併記し、`Semantics(liveRegion: true, label: '回答を考えています', child: ...)` で読み上げる。
- 色リストは `flowing_tokens.dart` の 1 か所だけ。Widget に色値を書かない。

## 共通の注意

- 光るコンポーネントは共通部品として 1 実装だけ置き、画面側は「状態」を渡すだけにする。
- 段階はアプリ単位で 1 つ。段階 2 のアプリでは全画面で地をグレースケールに落とし、段階 1・3 では全画面でプロジェクトの紙色を保つ。
- 発光の見え方は実機パネルで変わる。実機確認が必要な項目は「未確認事項」として報告に残し、コードでは状態遷移と色値（トークン）のテストで担保する。
