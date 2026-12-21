package com.aashu.quantuminfinity

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.Locale

/**
 * Direct, unauthenticated Delta Exchange India market-data client.
 * Public read-only endpoints only. No account or order endpoints are implemented.
 */
internal object DeltaPublicClient {
    private const val BASE_URL = "https://api.india.delta.exchange"
    private const val USER_AGENT = "TRADER-AASHU-Android/1.0"

    private fun get(path: String): JSONObject {
        val connection = (URL(BASE_URL + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 8000
            readTimeout = 12000
            setRequestProperty("Accept", "application/json")
            setRequestProperty("User-Agent", USER_AGENT)
        }
        try {
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (status !in 200..299) throw IllegalStateException("Delta Exchange HTTP $status")
            val json = JSONObject(body)
            if (json.optBoolean("success", true).not()) {
                throw IllegalStateException("Delta Exchange returned unsuccessful response")
            }
            return json
        } finally {
            connection.disconnect()
        }
    }

    fun status(): String =
        "READY · Delta Exchange India · Direct public read-only connection\n" +
            "API server / Termux ki zaroorat nahi · Live orders disabled"

    fun ticker(symbol: String = "BTCUSD"): String {
        val clean = symbol.trim().uppercase(Locale.US)
        require(clean.matches(Regex("[A-Z0-9-]{2,40}"))) { "Invalid market symbol" }
        val result = get("/v2/tickers/$clean").optJSONObject("result")
            ?: throw IllegalStateException("Ticker data missing")
        val price = result.optDouble("close", Double.NaN)
            .takeIf { it.isFinite() && it > 0.0 }
            ?: result.optDouble("last_price", Double.NaN)
        require(price.isFinite() && price > 0.0) { "Ticker price invalid" }
        return "$clean · LIVE ${"%.2f".format(Locale.US, price)}\nDelta public ticker · Read-only · Orders disabled"
    }

    fun candles(symbol: String = "BTCUSD", resolution: String = "5m", limit: Int = 120): Pair<List<MarketCandle>, String> {
        val clean = symbol.trim().uppercase(Locale.US)
        require(clean.matches(Regex("[A-Z0-9-]{2,40}"))) { "Invalid market symbol" }
        require(resolution in setOf("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "1d", "1w", "2w")) {
            "Unsupported timeframe"
        }
        require(limit in 1..500) { "Invalid candle limit" }
        val end = System.currentTimeMillis() / 1000L
        val lookbackDays = when (resolution) {
            "1m" -> 3L
            "3m" -> 7L
            "5m" -> 14L
            "15m" -> 30L
            "30m" -> 45L
            "1h" -> 90L
            "2h" -> 180L
            "4h", "6h" -> 365L
            "1d" -> 400L
            "1w" -> 1_095L
            "2w" -> 1_825L
            else -> 14L
        }
        val start = end - lookbackDays * 24L * 60L * 60L
        val query = "resolution=${URLEncoder.encode(resolution, "UTF-8")}&symbol=${URLEncoder.encode(clean, "UTF-8")}&start=$start&end=$end"
        val rows = get("/v2/history/candles?$query").optJSONArray("result")
            ?: throw IllegalStateException("Historical candles missing")
        val orderedRows = (0 until rows.length()).mapNotNull { index ->
            val row = rows.optJSONObject(index) ?: return@mapNotNull null
            val timestamp = row.optLong("time", -1L)
            if (timestamp <= 0L) null else timestamp to row
        }.sortedBy { it.first }
        val candles = orderedRows.mapNotNull { (_, row) ->
            val open = row.optDouble("open", Double.NaN)
            val high = row.optDouble("high", Double.NaN)
            val low = row.optDouble("low", Double.NaN)
            val close = row.optDouble("close", Double.NaN)
            if (listOf(open, high, low, close).all { it.isFinite() && it > 0.0 } &&
                high >= maxOf(open, close, low) && low <= minOf(open, close, high)) {
                MarketCandle(open, high, low, close, row.optDouble("volume", 0.0).takeIf { it.isFinite() && it >= 0.0 } ?: 0.0)
            } else null
        }.takeLast(limit)
        if (candles.isEmpty()) return emptyList<MarketCandle>() to "Delta Exchange se valid candles nahi miliं · Research WAIT"
        return candles to "Delta Exchange verified historical OHLC · ${candles.size} candles · $resolution · Not real-time"
    }
}
