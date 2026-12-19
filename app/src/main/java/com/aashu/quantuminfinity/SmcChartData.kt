package com.aashu.quantuminfinity

import org.json.JSONObject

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
    val structure: List<SmcPoint>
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
                else SmcChartData(candles, structure)
            } catch (_: Exception) {
                null
            }
        }
    }
}
