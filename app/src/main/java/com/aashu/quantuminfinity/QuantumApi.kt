package com.aashu.quantuminfinity

import java.util.Locale

internal data class MarketCandle(
    val open: Double,
    val high: Double,
    val low: Double,
    val close: Double,
    val volume: Double = 0.0
)

/**
 * Standalone Android facade.
 * Paper account is stored locally on the phone; Delta endpoints are public/read-only.
 * No localhost server, broker login, or live-order endpoint is used.
 */
internal object QuantumApi {
    fun health(): String =
        "APP READY · Phone-local paper ledger\nDelta public market data uses direct HTTPS · Live orders disabled"

    fun portfolio(): String = LocalPaperLedger.portfolio()

    fun openPositions(): List<PaperPosition>? = try {
        LocalPaperLedger.openPositions()
    } catch (_: Exception) {
        null
    }

    fun valuation(prices: Map<String, Double>): String = LocalPaperLedger.valuation(prices)

    fun killSwitchEnabled(): String = LocalPaperLedger.killSwitchEnabled()

    fun setKillSwitch(enabled: Boolean): String = LocalPaperLedger.setKillSwitch(enabled)

    fun tradeHistory(): String = LocalPaperLedger.tradeHistory()

    fun paperOrder(symbol: String, side: String, quantity: Double, price: Double): String =
        LocalPaperLedger.order(symbol, side, quantity, price)

    fun addPaperFunds(amount: Double): String = LocalPaperLedger.addFunds(amount)

    fun paperCashBalance(): Double = LocalPaperLedger.cashBalance()

    fun deltaStatus(): String = try {
        DeltaPublicClient.status()
    } catch (e: Exception) {
        "DELTA UNAVAILABLE · ${e.message ?: "network error"}"
    }

    fun deltaTicker(symbol: String = "BTCUSD"): String = try {
        DeltaPublicClient.ticker(symbol)
    } catch (e: Exception) {
        "Ticker unavailable · ${e.message ?: "network error"}"
    }

    fun deltaCandles(
        symbol: String = "BTCUSD",
        resolution: String = "5m"
    ): Pair<List<MarketCandle>, String> = try {
        DeltaPublicClient.candles(symbol, resolution, 300)
    } catch (e: Exception) {
        emptyList<MarketCandle>() to "Delta candles unavailable · ${e.message ?: "network error"}"
    }
}
