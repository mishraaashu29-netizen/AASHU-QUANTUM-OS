package com.aashu.quantuminfinity

import java.util.Locale
import kotlin.math.abs
import kotlin.math.sqrt

/**
 * Deterministic on-device technical research. Descriptive analytics only;
 * never places orders or promises a profitable setup.
 */
internal object LocalMarketResearch {
    fun aggregateCandles(source: List<MarketCandle>, groupSize: Int): List<MarketCandle> {
        require(groupSize >= 1) { "Group size must be positive" }
        return source.chunked(groupSize).filter { it.size == groupSize }.map { group ->
            MarketCandle(
                open = group.first().open,
                high = group.maxOf { it.high },
                low = group.minOf { it.low },
                close = group.last().close,
                volume = group.sumOf { it.volume }
            )
        }
    }

    fun analyze(symbol: String, timeframe: String, candles: List<MarketCandle>): String {
        if (candles.size < 30) return "WAIT · INSUFFICIENT DATA\nNeed at least 30 valid OHLC candles; received ${candles.size}. No bias calculated."
        if (candles.any { c ->
                listOf(c.open, c.high, c.low, c.close, c.volume).any { !it.isFinite() } ||
                    minOf(c.open, c.high, c.low, c.close) <= 0.0 || c.volume < 0.0 ||
                    c.high < maxOf(c.open, c.close, c.low) || c.low > minOf(c.open, c.close, c.high)
            }) return "WAIT · INVALID OHLCV\nInvalid candle or volume detected. Research blocked."

        val closes = candles.map { it.close }
        val ema20 = ema(closes, 20)
        val ema50 = ema(closes, 50)
        val ema200 = if (closes.size >= 200) ema(closes, 200) else null
        val rsi = rsiWilder(closes, 14)
        val macdFast = emaSeries(closes, 12)
        val macdSlow = emaSeries(closes, 26)
        val macdLine = closes.indices.map { macdFast[it] - macdSlow[it] }
        val signal = ema(macdLine, 9)
        val macdHistogram = macdLine.last() - signal
        val trueRanges = candles.mapIndexed { i, c ->
            if (i == 0) c.high - c.low else maxOf(c.high - c.low,
                abs(c.high - candles[i - 1].close), abs(c.low - candles[i - 1].close))
        }
        val atr = trueRanges.takeLast(14).average()
        val recent = candles.takeLast(20)
        val support = recent.minOf { it.low }
        val resistance = recent.maxOf { it.high }
        val last = candles.last().close
        val mean = closes.takeLast(20).average()
        val deviation = sqrt(closes.takeLast(20).map { (it - mean) * (it - mean) }.average())
        val upperBand = mean + 2.0 * deviation
        val lowerBand = mean - 2.0 * deviation
        val volumeCandles = candles.filter { it.volume > 0.0 }
        val vwap = if (volumeCandles.isNotEmpty()) {
            val volume = volumeCandles.sumOf { it.volume }
            if (volume > 0.0) volumeCandles.sumOf { ((it.high + it.low + it.close) / 3.0) * it.volume } / volume else null
        } else null

        val structure = structure(candles)
        val trendBull = ema20 > ema50 && last > ema20
        val trendBear = ema20 < ema50 && last < ema20
        val momentumBull = rsi in 50.0..70.0 && macdHistogram > 0.0
        val momentumBear = rsi in 30.0..50.0 && macdHistogram < 0.0
        val vwapBull = vwap == null || last > vwap
        val vwapBear = vwap == null || last < vwap
        val bullScore = listOf(trendBull, momentumBull, vwapBull, structure.first).count { it }
        val bearScore = listOf(trendBear, momentumBear, vwapBear, structure.second).count { it }
        val bias = when {
            bullScore >= 3 && bullScore > bearScore -> "BULLISH BIAS · ${bullScore}/4 confluence"
            bearScore >= 3 && bearScore > bullScore -> "BEARISH BIAS · ${bearScore}/4 confluence"
            else -> "WAIT · confluence incomplete (bull ${bullScore}/4, bear ${bearScore}/4)"
        }
        val volumeText = vwap?.let { "VWAP: ${fmt(it)} · Price ${if (last >= it) "above" else "below"} VWAP" }
            ?: "VWAP: unavailable · exchange feed volume missing"
        val longTrend = ema200?.let { "EMA200: ${fmt(it)} · Price ${if (last >= it) "above" else "below"} EMA200" }
            ?: "EMA200: unavailable · need 200 candles"
        return "LOCAL QUANT RESEARCH · $symbol · $timeframe\n" +
            "Decision: $bias\nCandles: ${candles.size} · Last close: ${fmt(last)}\n" +
            "TREND · EMA20: ${fmt(ema20)} · EMA50: ${fmt(ema50)}\n$longTrend\n" +
            "MOMENTUM · RSI14: ${fmt(rsi)} · MACD: ${fmt(macdLine.last())} · Signal: ${fmt(signal)} · Histogram: ${fmt(macdHistogram)}\n" +
            "VOLATILITY · ATR14: ${fmt(atr)} · Bollinger(20,2): ${fmt(lowerBand)} – ${fmt(upperBand)}\n" +
            "VOLUME · $volumeText\n" +
            "STRUCTURE · BOS: ${structure.third} · CHOCH: ${structure.fourth} · FVG: ${structure.fifth}\n" +
            "LEVELS · 20-candle support: ${fmt(support)} · resistance: ${fmt(resistance)}\n" +
            "Risk note: levels are historical reference zones, not guaranteed support/resistance. No entry/SL/target is issued."
    }

    private fun ema(values: List<Double>, period: Int): Double = emaSeries(values, period).last()
    private fun emaSeries(values: List<Double>, period: Int): List<Double> {
        val alpha = 2.0 / (period + 1.0)
        var current = values.take(period).average()
        val result = MutableList(values.size) { current }
        for (i in period until values.size) { current = alpha * values[i] + (1.0 - alpha) * current; result[i] = current }
        return result
    }
    private fun rsiWilder(values: List<Double>, period: Int): Double {
        val changes = values.zipWithNext { a, b -> b - a }
        var gain = changes.take(period).sumOf { it.coerceAtLeast(0.0) } / period
        var loss = changes.take(period).sumOf { (-it).coerceAtLeast(0.0) } / period
        for (change in changes.drop(period)) {
            gain = (gain * (period - 1) + change.coerceAtLeast(0.0)) / period
            loss = (loss * (period - 1) + (-change).coerceAtLeast(0.0)) / period
        }
        return when { gain == 0.0 && loss == 0.0 -> 50.0; loss == 0.0 -> 100.0; else -> 100.0 - 100.0 / (1.0 + gain / loss) }
    }

    // Returns directional BOS/CHOCH and counts of detected BOS, CHOCH and three-candle FVGs.
    private fun structure(candles: List<MarketCandle>): Structure {
        var priorDirection = 0
        var bullish = false
        var bearish = false
        var bos = 0
        var choch = 0
        var fvg = 0
        for (i in 2 until candles.size) {
            val old = candles.subList((i - 22).coerceAtLeast(0), i - 1)
            val swingHigh = old.maxOf { it.high }
            val swingLow = old.minOf { it.low }
            val c = candles[i]
            val up = c.close > swingHigh
            val down = c.close < swingLow
            if (up || down) {
                val direction = if (up) 1 else -1
                if (priorDirection != 0 && direction != priorDirection) choch++ else bos++
                priorDirection = direction
                if (up) bullish = true else bearish = true
            }
            val first = candles[i - 2]
            if (c.low > first.high || c.high < first.low) fvg++
        }
        return Structure(bullish, bearish, bos, choch, fvg)
    }
    private data class Structure(val first:Boolean,val second:Boolean,val third:Int,val fourth:Int,val fifth:Int)
    private fun fmt(value: Double): String = String.format(Locale.US, "%.4f", value)
}
