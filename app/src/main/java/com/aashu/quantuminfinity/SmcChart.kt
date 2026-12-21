package com.aashu.quantuminfinity

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.max
import kotlin.math.roundToInt

private val ChartGrid = Color(0xFF29415B)
private val Bull = Color(0xFF36D399)
private val Bear = Color(0xFFFF6B78)
private val Choch = Color(0xFF65C8FF)
private val Fvg = Color(0xFFFFC857)
private val EmaFast = Color(0xFFFFC857)
private val EmaSlow = Color(0xFFB69CFF)

@Composable
internal fun SmcChart(data: SmcChartData) {
    var visibleCount by remember(data.candles.size) { mutableIntStateOf(minOf(60, data.candles.size)) }
    var windowStart by remember(data.candles.size) { mutableIntStateOf((data.candles.size - minOf(60, data.candles.size)).coerceAtLeast(0)) }
    val windowEnd = (windowStart + visibleCount).coerceAtMost(data.candles.size)
    val visible = data.copy(
        candles = data.candles.subList(windowStart.coerceAtMost(windowEnd), windowEnd),
        structure = data.structure.subList(windowStart.coerceAtMost(windowEnd), windowEnd),
        ema20 = data.ema20.subList(windowStart.coerceAtMost(windowEnd), windowEnd),
        ema50 = data.ema50.subList(windowStart.coerceAtMost(windowEnd), windowEnd),
        rsi14 = data.rsi14.subList(windowStart.coerceAtMost(windowEnd), windowEnd),
        atr14 = data.atr14.subList(windowStart.coerceAtMost(windowEnd), windowEnd)
    )
    val bosCount = visible.structure.count { it.bosBullish || it.bosBearish }
    val chochCount = visible.structure.count { it.chochBullish || it.chochBearish }
    val fvgCount = visible.structure.count { it.fvgBullish || it.fvgBearish }
    val latestRsi = visible.rsi14.lastOrNull()?.let { "%.1f".format(it) } ?: "—"
    val latestAtr = visible.atr14.lastOrNull()?.let { "%.4f".format(it) } ?: "—"
    val latestEma20 = visible.ema20.lastOrNull()?.let { "%.4f".format(it) } ?: "—"
    val latestEma50 = visible.ema50.lastOrNull()?.let { "%.4f".format(it) } ?: "—"

    Column(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
        Text("CHART WINDOW · LAST CANDLES", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            listOf(30, 60, 120, data.candles.size).distinct().filter { it <= data.candles.size }.forEach { count ->
                OutlinedButton(
                    onClick = { visibleCount = count; windowStart = (data.candles.size - count).coerceAtLeast(0) },
                    enabled = visibleCount != count
                ) { Text("$count", fontSize = 11.sp) }
            }
        }
        Text("PRICE · SMC · EMA  ·  PINCH TO ZOOM · DRAG TO PAN", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        Canvas(modifier = Modifier.fillMaxWidth().height(220.dp).pointerInput(data.candles.size, visibleCount) {
            detectTransformGestures { _, pan, zoom, _ ->
                val previousCount = visibleCount
                val minimumWindow = minOf(10, data.candles.size)
                val nextCount = (previousCount / zoom).roundToInt()
                    .coerceIn(minimumWindow, data.candles.size.coerceAtLeast(1))
                if (nextCount != previousCount) {
                    val anchor = windowStart + previousCount / 2
                    visibleCount = nextCount
                    windowStart = (anchor - nextCount / 2)
                        .coerceIn(0, (data.candles.size - nextCount).coerceAtLeast(0))
                }
                val candleStep = size.width / visibleCount.coerceAtLeast(1)
                val shift = (-pan.x / candleStep).roundToInt()
                windowStart = (windowStart + shift)
                    .coerceIn(0, (data.candles.size - visibleCount).coerceAtLeast(0))
            }
        }) {
            val minPrice = visible.candles.minOf { it.low }
            val maxPrice = visible.candles.maxOf { it.high }
            val range = (maxPrice - minPrice).takeIf { it > 0.0 } ?: max(maxPrice * 0.001, 0.000001)
            val top = 10f
            val bottom = size.height - 12f
            val plotHeight = bottom - top
            fun y(price: Double): Float = bottom - (((price - minPrice) / range).toFloat() * plotHeight)
            repeat(4) { index ->
                val lineY = top + plotHeight * index / 3f
                drawLine(ChartGrid, Offset(0f, lineY), Offset(size.width, lineY), strokeWidth = 1f)
            }
            // Recent 20-candle range levels are context markers, not guaranteed reversal zones.
            val srWindow = visible.candles.takeLast(20)
            if (srWindow.isNotEmpty()) {
                val resistance = srWindow.maxOf { it.high }
                val support = srWindow.minOf { it.low }
                drawLine(Color(0xFFDC8B32), Offset(0f, y(resistance)), Offset(size.width, y(resistance)), strokeWidth = 1.5f)
                drawLine(Color(0xFF16865D), Offset(0f, y(support)), Offset(size.width, y(support)), strokeWidth = 1.5f)
            }
            val step = size.width / visible.candles.size.coerceAtLeast(1)
            val bodyWidth = (step * 0.58f).coerceAtLeast(2f)
            visible.candles.forEachIndexed { index, candle ->
                val centerX = step * (index + 0.5f)
                val candleColor = if (candle.close >= candle.open) Bull else Bear
                drawLine(candleColor, Offset(centerX, y(candle.high)), Offset(centerX, y(candle.low)), strokeWidth = 1.4f, cap = StrokeCap.Round)
                val openY = y(candle.open)
                val closeY = y(candle.close)
                drawRect(candleColor, Offset(centerX - bodyWidth / 2f, minOf(openY, closeY)), Size(bodyWidth, max(kotlin.math.abs(closeY - openY), 2f)))
            }
            fun drawEma(values: List<Double?>, color: Color) {
                var previous: Offset? = null
                values.forEachIndexed { index, value ->
                    if (value == null) previous = null
                    else {
                        val point = Offset(step * (index + 0.5f), y(value))
                        previous?.let { drawLine(color, it, point, strokeWidth = 2f, cap = StrokeCap.Round) }
                        previous = point
                    }
                }
            }
            drawEma(visible.ema20, EmaFast)
            drawEma(visible.ema50, EmaSlow)
            visible.structure.forEachIndexed { index, flags ->
                val centerX = step * (index + 0.5f)
                if (flags.fvgBullish || flags.fvgBearish) drawCircle(Fvg, 3.5f, Offset(centerX, top + 14f))
                if (flags.bosBullish || flags.bosBearish) drawCircle(if (flags.bosBullish) Bull else Bear, 3.5f, Offset(centerX, bottom - 4f))
                if (flags.chochBullish || flags.chochBearish) drawCircle(Choch, 4.5f, Offset(centerX, top + 5f))
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(5.dp), modifier = Modifier.fillMaxWidth()) {
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp), modifier = Modifier.fillMaxWidth()) {
                LegendDot(Bull, "BOS")
                LegendDot(Choch, "CHOCH")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp), modifier = Modifier.fillMaxWidth()) {
                LegendDot(Fvg, "FVG")
                LegendDot(EmaFast, "EMA20")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp), modifier = Modifier.fillMaxWidth()) {
                LegendDot(EmaSlow, "EMA50")
                LegendDot(Color(0xFFDC8B32), "Resistance")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp), modifier = Modifier.fillMaxWidth()) {
                LegendDot(Color(0xFF16865D), "Support")
            }
        }
        Text("S/R · recent 20-candle high/low · context levels only", color = Color(0xFF9DB0C7), fontSize = 10.sp)
        Text("EMA20 $latestEma20  ·  EMA50 $latestEma50", color = Color(0xFFCAD7E5), fontSize = 11.sp)
        Text("RSI 14 · $latestRsi", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        IndicatorPanel(visible.rsi14, fixedMin = 0.0, fixedMax = 100.0, reference = listOf(30.0, 50.0, 70.0), color = Choch)
        Text("ATR 14 · $latestAtr price units", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        IndicatorPanel(visible.atr14, fixedMin = null, fixedMax = null, reference = emptyList(), color = Fvg)
        Text("Candles ${windowStart + 1}–$windowEnd of ${data.candles.size} · BOS $bosCount · CHOCH $chochCount · FVG $fvgCount", color = Color(0xFF9DB0C7), fontSize = 11.sp)
        Text("Indicators are calculated from supplied candles; historical markers are not entry signals.", color = Color(0xFF9DB0C7), fontSize = 10.sp)
    }
}

@Composable
private fun IndicatorPanel(values: List<Double?>, fixedMin: Double?, fixedMax: Double?, reference: List<Double>, color: Color) {
    Canvas(modifier = Modifier.fillMaxWidth().height(76.dp)) {
        val available = values.filterNotNull()
        if (available.isEmpty()) return@Canvas
        val low = fixedMin ?: available.minOrNull() ?: 0.0
        val high = fixedMax ?: available.maxOrNull() ?: 1.0
        val range = (high - low).takeIf { it > 0.0 } ?: 1.0
        fun y(value: Double) = size.height - (((value - low) / range).toFloat().coerceIn(0f, 1f) * size.height)
        reference.forEach { level ->
            val lineY = y(level)
            drawLine(ChartGrid, Offset(0f, lineY), Offset(size.width, lineY), strokeWidth = 1f)
        }
        val step = size.width / values.size.coerceAtLeast(1)
        var previous: Offset? = null
        values.forEachIndexed { index, value ->
            if (value == null) previous = null
            else {
                val point = Offset(step * (index + 0.5f), y(value))
                previous?.let { drawLine(color, it, point, strokeWidth = 2f, cap = StrokeCap.Round) }
                previous = point
            }
        }
    }
}

@Composable
private fun LegendDot(color: Color, label: String) {
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        Canvas(modifier = Modifier.padding(top = 3.dp).size(8.dp)) { drawCircle(color, radius = 4f) }
        Text(label, color = Color(0xFFCAD7E5), fontSize = 10.sp, fontWeight = FontWeight.SemiBold)
    }
}
