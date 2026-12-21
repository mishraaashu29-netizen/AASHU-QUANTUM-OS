package com.aashu.quantuminfinity

import java.util.Locale
import kotlin.math.abs

/** Deterministic on-device OHLC research. It is not an execution signal. */
internal object LocalMarketResearch {
    fun analyze(symbol: String, timeframe: String, candles: List<MarketCandle>): String {
        if (candles.size < 60) {
            return "WAIT · INSUFFICIENT DATA\nNeed at least 60 valid OHLC candles; received ${candles.size}. No bias calculated."
        }
        if (candles.any { listOf(it.open, it.high, it.low, it.close).any { p -> !p.isFinite() || p <= 0.0 } ||
                it.high < maxOf(it.open, it.close, it.low) || it.low > minOf(it.open, it.close, it.high) }) {
            return "WAIT · INVALID OHLC\nInvalid candle detected. Research blocked."
        }
        val closes = candles.map { it.close }
        fun ema(period: Int): Double {
            val alpha = 2.0 / (period + 1.0)
            var value = closes.take(period).average()
            for (i in period until closes.size) value = alpha * closes[i] + (1.0 - alpha) * value
            return value
        }
        val ema20 = ema(20)
        val ema50 = ema(50)
        val changes = closes.zipWithNext { a, b -> b - a }
        val gains = changes.takeLast(14).map { it.coerceAtLeast(0.0) }
        val losses = changes.takeLast(14).map { (-it).coerceAtLeast(0.0) }
        val avgGain = gains.average()
        val avgLoss = losses.average()
        val rsi = when {
            avgGain == 0.0 && avgLoss == 0.0 -> 50.0
            avgLoss == 0.0 -> 100.0
            else -> 100.0 - 100.0 / (1.0 + avgGain / avgLoss)
        }
        val trueRanges = candles.zipWithNext().map { (previous, current) ->
            maxOf(current.high - current.low, abs(current.high - previous.close), abs(current.low - previous.close))
        }
        val atr = trueRanges.takeLast(14).average()
        val recent = candles.takeLast(20)
        val support = recent.minOf { it.low }
        val resistance = recent.maxOf { it.high }
        val last = candles.last().close
        val bullish = ema20 > ema50 && last > ema20 && rsi in 50.0..68.0
        val bearish = ema20 < ema50 && last < ema20 && rsi in 32.0..50.0
        val bias = when {
            bullish -> "BULLISH BIAS · confluence partial"
            bearish -> "BEARISH BIAS · confluence partial"
            else -> "WAIT · no clean EMA/RSI confluence"
        }
        return "LOCAL OHLC RESEARCH · $symbol · $timeframe\n" +
            "Decision: $bias\nCandles: ${candles.size} · Last close: ${fmt(last)}\n" +
            "EMA20: ${fmt(ema20)} · EMA50: ${fmt(ema50)}\nRSI14: ${fmt(rsi)} · ATR14: ${fmt(atr)}\n" +
            "20-candle support: ${fmt(support)} · resistance: ${fmt(resistance)}\n" +
            "Volume/VWAP unavailable in current feed; SMC confirmation not claimed.\n" +
            "No entry, stop or target generated. Historical OHLC research only · no guaranteed signal."
    }

    private fun fmt(value: Double): String = String.format(Locale.US, "%.4f", value)
}
