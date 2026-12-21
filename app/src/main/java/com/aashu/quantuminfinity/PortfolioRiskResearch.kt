package com.aashu.quantuminfinity

import java.util.Locale
import kotlin.math.sqrt

/** Historical equal-window portfolio volatility from daily close returns. */
internal object PortfolioRiskResearch {
    fun report(series: Map<String, List<MarketCandle>>, weightsInput: List<Double>): String {
        if (series.size < 2 || series.size != weightsInput.size)
            return "WAIT · Provide 2–5 symbols and one weight per symbol."
        if (series.values.any { it.size < 30 }) return "WAIT · Each market needs at least 30 daily candles."
        if (weightsInput.any { !it.isFinite() || it < 0.0 }) return "WAIT · Weights must be non-negative."
        val totalWeight = weightsInput.sum()
        if (totalWeight <= 0.0 || kotlin.math.abs(totalWeight - 1.0) > 0.02)
            return "WAIT · Portfolio weights must sum to 1.00 (±0.02)."
        val names = series.keys.toList()
        val count = series.values.minOf { it.size } - 1
        if (count < 29) return "WAIT · Not enough aligned returns."
        val returns = names.map { name ->
            series.getValue(name).takeLast(count + 1).zipWithNext { a, b -> b.close / a.close - 1.0 }
        }
        if (returns.flatten().any { !it.isFinite() }) return "WAIT · Invalid daily returns."
        val weights = weightsInput.map { it / totalWeight }
        val means = returns.map { it.average() }
        val covariance = returns.indices.map { i ->
            returns.indices.map { j ->
                (0 until count).sumOf { k -> (returns[i][k] - means[i]) * (returns[j][k] - means[j]) } / (count - 1)
            }
        }
        var variance = 0.0
        for (i in weights.indices) for (j in weights.indices)
            variance += weights[i] * weights[j] * covariance[i][j]
        if (!variance.isFinite() || variance < -1e-12) return "WAIT · Covariance calculation invalid."
        val dailyVol = sqrt(variance.coerceAtLeast(0.0))
        val annualVol = dailyVol * sqrt(365.0)
        val out = StringBuilder("PORTFOLIO RISK · HISTORICAL DAILY COVARIANCE\n")
        out.append("Aligned observations: $count\n")
        names.indices.forEach { out.append("${names[it]} · weight ${String.format(Locale.US, "%.1f%%", weights[it] * 100.0)}\n") }
        out.append("Estimated daily volatility: ${String.format(Locale.US, "%.3f%%", dailyVol * 100.0)}\n")
        out.append("Annualized volatility (365d): ${String.format(Locale.US, "%.2f%%", annualVol * 100.0)}\n")
        out.append("Historical covariance estimate only; assumes fixed weights and does not include fees, leverage, gaps or future regime changes.")
        return out.toString()
    }
}
