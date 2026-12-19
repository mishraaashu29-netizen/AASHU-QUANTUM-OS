package com.aashu.quantuminfinity

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.max

private val ChartGrid = Color(0xFF29415B)
private val Bull = Color(0xFF36D399)
private val Bear = Color(0xFFFF6B78)
private val Choch = Color(0xFF65C8FF)
private val Fvg = Color(0xFFFFC857)
private val EmaFast = Color(0xFFFFC857)
private val EmaSlow = Color(0xFFB69CFF)

@Composable
internal fun SmcChart(data: SmcChartData) {
    val bosCount = data.structure.count { it.bosBullish || it.bosBearish }
    val chochCount = data.structure.count { it.chochBullish || it.chochBearish }
    val fvgCount = data.structure.count { it.fvgBullish || it.fvgBearish }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
        Text("PRICE · SMC · EMA", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        Canvas(modifier = Modifier.fillMaxWidth().height(220.dp)) {
            val minPrice = data.candles.minOf { it.low }
            val maxPrice = data.candles.maxOf { it.high }
            val range = (maxPrice - minPrice).takeIf { it > 0.0 } ?: max(maxPrice * 0.001, 0.000001)
            val top = 10f
            val bottom = size.height - 12f
            val plotHeight = bottom - top
            fun y(price: Double): Float = bottom - (((price - minPrice) / range).toFloat() * plotHeight)
            repeat(4) { index ->
                val lineY = top + plotHeight * index / 3f
                drawLine(ChartGrid, Offset(0f, lineY), Offset(size.width, lineY), strokeWidth = 1f)
            }
            val step = size.width / data.candles.size.coerceAtLeast(1)
            val bodyWidth = (step * 0.58f).coerceAtLeast(2f)
            data.candles.forEachIndexed { index, candle ->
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
            drawEma(data.ema20, EmaFast)
            drawEma(data.ema50, EmaSlow)

            val count = minOf(data.candles.size, data.structure.size)
            val offset = data.candles.size - count
            for (index in 0 until count) {
                val candleIndex = index + offset
                val flags = data.structure[data.structure.size - count + index]
                val centerX = step * (candleIndex + 0.5f)
                if (flags.fvgBullish || flags.fvgBearish) drawCircle(Fvg, 3.5f, Offset(centerX, top + 14f))
                if (flags.bosBullish || flags.bosBearish) drawCircle(if (flags.bosBullish) Bull else Bear, 3.5f, Offset(centerX, bottom - 4f))
                if (flags.chochBullish || flags.chochBearish) drawCircle(Choch, 4.5f, Offset(centerX, top + 5f))
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            LegendDot(Bull, "BOS")
            LegendDot(Choch, "CHOCH")
            LegendDot(Fvg, "FVG")
            LegendDot(EmaFast, "EMA20")
            LegendDot(EmaSlow, "EMA50")
        }
        Text("RSI 14", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        IndicatorPanel(data.rsi14, fixedMin = 0.0, fixedMax = 100.0, reference = listOf(30.0, 50.0, 70.0), color = Choch)
        Text("ATR 14 · price units", color = Color(0xFF59D6E8), fontSize = 11.sp, fontWeight = FontWeight.Bold)
        IndicatorPanel(data.atr14, fixedMin = null, fixedMax = null, reference = emptyList(), color = Fvg)
        Text("${data.candles.size} candles · BOS $bosCount · CHOCH $chochCount · FVG $fvgCount", color = Color(0xFF9DB0C7), fontSize = 11.sp)
        Text("EMA/RSI/ATR are calculated from supplied candles; markers are historical flags, not entry signals.", color = Color(0xFF9DB0C7), fontSize = 10.sp)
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
