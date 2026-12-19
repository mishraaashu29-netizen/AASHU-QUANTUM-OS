package com.aashu.quantuminfinity

import org.json.JSONObject
import kotlin.math.abs
import kotlin.math.max

internal data class ChartCandle(
    val open: Double,
    val high: Double,
    val low: Double,
    val close: Double
)

internal data class SmcPoint(
    val bosBullish: Boolean,
    val bosBearish: Boolean,
    val chochBullish: Boolean,
    val chochBearish: Boolean,
    val fvgBullish: Boolean,
    val fvgBearish: Boolean
)

internal data class SmcChartData(
    val candles: List<ChartCandle>,
    val structure: List<SmcPoint>,
    val ema20: List<Double?>,
    val ema50: List<Double?>,
    val rsi14: List<Double?>,
    val atr14: List<Double?>
) {
    companion object {
        fun fromResearch(candlePayload: String, responsePayload: String): SmcChartData? {
            return try {
                val input = JSONObject(candlePayload).getJSONArray("candles")
                val response = JSONObject(responsePayload)
                val research = response.optJSONObject("report")?.optJSONObject("research") ?: return null
                val history = research.optJSONArray("smc_history") ?: return null
                val candleStart = (input.length() - 120).coerceAtLeast(0)
                val candles = (candleStart until input.length()).map { index ->
                    val item = input.getJSONObject(index)
                    ChartCandle(
                        open = item.getDouble("open"),
                        high = item.getDouble("high"),
                        low = item.getDouble("low"),
                        close = item.getDouble("close")
                    )
                }
                val structure = (0 until history.length()).map { index ->
                    val item = history.getJSONObject(index)
                    SmcPoint(
                        bosBullish = item.optBoolean("bos_bullish"),
                        bosBearish = item.optBoolean("bos_bearish"),
                        chochBullish = item.optBoolean("choch_bullish"),
                        chochBearish = item.optBoolean("choch_bearish"),
                        fvgBullish = item.optBoolean("fvg_bullish"),
                        fvgBearish = item.optBoolean("fvg_bearish")
                    )
                }
                if (candles.isEmpty() || structure.isEmpty()) null
                else {
                    val closes = candles.map { it.close }
                    SmcChartData(
                        candles = candles,
                        structure = structure,
                        ema20 = ema(closes, 20),
                        ema50 = ema(closes, 50),
                        rsi14 = rsi(closes, 14),
                        atr14 = atr(candles, 14)
                    )
                }
            } catch (_: Exception) {
                null
            }
        }

        private fun ema(values: List<Double>, period: Int): List<Double?> {
            val result = MutableList<Double?>(values.size) { null }
            if (values.size < period) return result
            var current = values.take(period).average()
            result[period - 1] = current
            val alpha = 2.0 / (period + 1.0)
            for (index in period until values.size) {
                current = alpha * values[index] + (1.0 - alpha) * current
                result[index] = current
            }
            return result
        }

        private fun rsi(values: List<Double>, period: Int): List<Double?> {
            val result = MutableList<Double?>(values.size) { null }
            if (values.size <= period) return result
            val changes = (1 until values.size).map { values[it] - values[it - 1] }
            var gain = changes.take(period).sumOf { max(it, 0.0) } / period
            var loss = changes.take(period).sumOf { max(-it, 0.0) } / period
            fun reading(): Double = if (loss == 0.0) {
                if (gain > 0.0) 100.0 else 50.0
            } else 100.0 - 100.0 / (1.0 + gain / loss)
            result[period] = reading()
            for (index in period + 1 until values.size) {
                val change = changes[index - 1]
                gain = (gain * (period - 1) + max(change, 0.0)) / period
                loss = (loss * (period - 1) + max(-change, 0.0)) / period
                result[index] = reading()
            }
            return result
        }

        private fun atr(candles: List<ChartCandle>, period: Int): List<Double?> {
            val result = MutableList<Double?>(candles.size) { null }
            if (candles.isEmpty()) return result
            val ranges = candles.mapIndexed { index, candle ->
                if (index == 0) candle.high - candle.low
                else max(
                    candle.high - candle.low,
                    max(abs(candle.high - candles[index - 1].close), abs(candle.low - candles[index - 1].close))
                )
            }
            if (ranges.size < period) return result
            var current = ranges.take(period).average()
            result[period - 1] = current
            for (index in period until ranges.size) {
                current = (current * (period - 1) + ranges[index]) / period
                result[index] = current
            }
            return result
        }
    }
}
