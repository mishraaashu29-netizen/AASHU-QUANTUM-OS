package com.aashu.quantuminfinity

import java.util.Locale
import kotlin.math.sqrt

/** Pearson correlation of aligned close-to-close returns; no inference for insufficient data. */
internal object CorrelationResearch {
    fun report(series: Map<String, List<MarketCandle>>): String {
        if (series.size < 2) return "WAIT · At least two valid markets are required."
        if (series.values.any { it.size < 30 }) return "WAIT · Each market needs at least 30 valid candles."
        val returns = series.mapValues { (_, candles) ->
            candles.zipWithNext { a, b -> if (a.close > 0.0) (b.close / a.close) - 1.0 else Double.NaN }
        }
        val lengths = returns.values.map { it.size }.minOrNull() ?: return "WAIT"
        if (lengths < 29 || returns.values.any { values -> values.takeLast(lengths).any { !it.isFinite() } })
            return "WAIT · Invalid return series."
        val names = returns.keys.toList()
        val aligned = names.associateWith { returns.getValue(it).takeLast(lengths) }
        val out = StringBuilder("CROSS-ASSET DAILY CORRELATION · Pearson\n")
        out.append("Aligned observations: $lengths · Same timeframe required\n")
        for (i in names.indices) for (j in i + 1 until names.size) {
            val a = aligned.getValue(names[i]); val b = aligned.getValue(names[j])
            val ma = a.average(); val mb = b.average()
            val numerator = a.indices.sumOf { (a[it] - ma) * (b[it] - mb) }
            val da = a.sumOf { (it - ma) * (it - ma) }
            val db = b.sumOf { (it - mb) * (it - mb) }
            val denominator = sqrt(da * db)
            if (denominator <= 0.0) out.append("${names[i]} / ${names[j]} · unavailable (zero variance)\n")
            else {
                val corr = (numerator / denominator).coerceIn(-1.0, 1.0)
                val label = when { corr >= 0.7 -> "strong positive"; corr >= 0.3 -> "moderate positive"; corr <= -0.7 -> "strong negative"; corr <= -0.3 -> "moderate negative"; else -> "weak" }
                out.append("${names[i]} / ${names[j]} · ${String.format(Locale.US, "%.3f", corr)} · $label\n")
            }
        }
        out.append("Correlation is historical co-movement, not causation or a trade signal.")
        return out.toString()
    }
}
