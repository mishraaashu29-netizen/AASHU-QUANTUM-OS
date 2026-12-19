package com.aashu.quantuminfinity

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

internal object QuantumApi {
    private const val BASE_URL = "http://127.0.0.1:8000"

    fun health(): String = get("/api/v1/health") { json ->
        if (json.optBoolean("live_orders_enabled", true) || json.optString("mode") != RuntimePolicy.MODE) "UNSAFE API STATE"
        else "CONNECTED · PAPER ONLY"
    }

    fun markets(): String = get("/api/v1/markets") { json ->
        val names = json.optJSONArray("markets")
        val coverage = json.optString("coverage_status", "UNKNOWN")
        val live = json.optBoolean("live_data_available", false)
        val list = if (names == null) "No market categories returned" else
            (0 until names.length()).joinToString(" · ") { names.optString(it) }
        "$list\\nCoverage: $coverage\\nLive data: ${if (live) "reported available" else "not connected"}"
    }

    fun portfolio(): String = get("/api/v1/paper/portfolio") { json ->
        val cash = json.optDouble("cash", Double.NaN)
        val pnl = json.optDouble("realized_pnl_after_fees", Double.NaN)
        if (!cash.isFinite() || !pnl.isFinite()) {
            "Portfolio response अधूरा या invalid है।"
        } else {
            "Virtual cash: ₹%.2f\nRealized P&L after fees: ₹%.2f".format(cash, pnl)
        }
    }

    private inline fun get(path: String, render: (JSONObject) -> String): String {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(BASE_URL + path).openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 2500
                readTimeout = 2500
                setRequestProperty("Accept", "application/json")
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) "API error: HTTP $status" else render(JSONObject(body))
        } catch (_: Exception) {
            "DISCONNECTED · पहले इसी device पर local API चलाएँ (port 8000)।"
        } finally {
            connection?.disconnect()
        }
    }
}
