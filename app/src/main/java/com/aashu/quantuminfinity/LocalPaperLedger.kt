package com.aashu.quantuminfinity

import android.content.Context
import android.content.SharedPreferences
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/**
 * Phone-local paper ledger. It never calls a broker or network endpoint.
 * Amounts are stored as integer paise; order prices/quantities are validated.
 */
internal object LocalPaperLedger {
    private const val PREFS = "trader_aashu_local_paper_ledger_v1"
    private const val KEY_STATE = "ledger_json"
    private const val STARTING_CASH = 10_000.00
    private const val FEE_RATE = 0.0005 // transparent simulation assumption: 0.05% per side
    private var prefs: SharedPreferences? = null

    @Synchronized fun initialize(context: Context) {
        if (prefs != null) return
        prefs = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        if (prefs?.getString(KEY_STATE, null) == null) {
            val initial = JSONObject()
                .put("starting_cash_paise", toPaise(STARTING_CASH))
                .put("cash_paise", toPaise(STARTING_CASH))
                .put("realized_pnl_paise", 0L)
                .put("fees_paise", 0L)
                .put("kill_switch", false)
                .put("positions", JSONObject())
                .put("trades", JSONArray())
            check(prefs!!.edit().putString(KEY_STATE, initial.toString()).commit()) {
                "Local paper account could not be initialized"
            }
        }
    }

    private fun store(): SharedPreferences = checkNotNull(prefs) {
        "Local paper account not initialized"
    }

    private fun read(): JSONObject = JSONObject(store().getString(KEY_STATE, null)
        ?: error("Local paper account data missing"))

    private fun write(state: JSONObject) {
        check(store().edit().putString(KEY_STATE, state.toString()).commit()) {
            "Could not save local paper ledger"
        }
    }

    private fun toPaise(amount: Double): Long = kotlin.math.round(amount * 100.0).toLong()
    private fun rupees(paise: Long): Double = paise / 100.0
    private fun money(paise: Long): String = "₹" + String.format(Locale.US, "%,.2f", rupees(paise))

    @Synchronized fun addFunds(amount: Double): String = try {
        require(amount.isFinite() && amount in 1.0..10_000_000.0) { "Amount ₹1 se ₹1,00,00,000 ke beech hona chahiye." }
        val state = read()
        val add = toPaise(amount)
        state.put("cash_paise", state.getLong("cash_paise") + add)
        state.put("starting_cash_paise", state.getLong("starting_cash_paise") + add)
        write(state)
        "LOCAL PAPER FUNDS ADDED · " + money(add) + "\nAvailable cash: " + money(state.getLong("cash_paise"))
    } catch (e: Exception) { "Funds add nahi hue: ${e.message ?: "save error"}" }

    @Synchronized fun setKillSwitch(enabled: Boolean): String = try {
        val state = read().put("kill_switch", enabled)
        write(state)
        if (enabled) "PAPER TRADING PAUSED · Kill switch ON" else "PAPER TRADING ENABLED · Kill switch OFF"
    } catch (e: Exception) { "Kill switch save nahi hua: ${e.message}" }

    @Synchronized fun killSwitchEnabled(): String = if (read().optBoolean("kill_switch")) "ON" else "OFF"

    @Synchronized fun order(symbolInput: String, sideInput: String, quantity: Double, price: Double): String = try {
        val symbol = symbolInput.trim().uppercase(Locale.US)
        val side = sideInput.trim().uppercase(Locale.US)
        require(symbol.matches(Regex("[A-Z0-9-]{2,40}"))) { "Symbol valid nahi hai." }
        require(side == "BUY" || side == "SELL") { "Side BUY ya SELL hona chahiye." }
        require(quantity.isFinite() && quantity > 0.0 && quantity <= 1_000_000.0) { "Quantity positive aur valid honi chahiye." }
        require(price.isFinite() && price > 0.0 && price <= 1_000_000_000.0) { "Price positive aur valid honi chahiye." }
        val state = read()
        require(!state.optBoolean("kill_switch")) { "Kill switch ON hai; paper order blocked." }
        val positions = state.getJSONObject("positions")
        val old = positions.optJSONObject(symbol)
        val qty = quantity
        val notional = qty * price
        val fee = toPaise(notional * FEE_RATE)
        val cash = state.getLong("cash_paise")
        val feeTotal = state.getLong("fees_paise") + fee
        var receiptQty = qty
        var receiptFee = fee
        val trades = state.getJSONArray("trades")
        val time = System.currentTimeMillis()
        if (side == "BUY") {
            val totalDebit = toPaise(notional) + fee
            require(totalDebit > 0L && totalDebit <= cash) { "Insufficient cash. Order blocked." }
            val oldQty = old?.optDouble("quantity", 0.0) ?: 0.0
            val oldCostPaise = old?.optLong("cost_paise", 0L) ?: 0L
            val newQty = oldQty + qty
            val newCost = oldCostPaise + toPaise(notional) + fee
            positions.put(symbol, JSONObject().put("quantity", newQty).put("cost_paise", newCost))
            state.put("cash_paise", cash - totalDebit)
            state.put("fees_paise", feeTotal)
            trades.put(trade(time, symbol, side, qty, price, fee, 0.0))
        } else {
            require(old != null && old.optDouble("quantity", 0.0) + 1e-10 >= qty) { "Sell quantity open position se zyada hai." }
            val oldQty = old.getDouble("quantity")
            // If the requested quantity differs only by floating-point dust, close exactly
            // the held quantity so cost allocation and the trade record cannot overshoot.
            val executedQty = if (qty > oldQty) oldQty else qty
            val executedNotional = executedQty * price
            val executedFee = toPaise(executedNotional * FEE_RATE)
            receiptQty = executedQty
            receiptFee = executedFee
            val oldCostPaise = old.getLong("cost_paise")
            val averageCost = oldCostPaise.toDouble() / oldQty
            val allocatedCost = if (executedQty == oldQty) oldCostPaise
                else kotlin.math.round(averageCost * executedQty).toLong().coerceIn(0L, oldCostPaise)
            val proceeds = toPaise(executedNotional) - executedFee
            require(proceeds >= 0L) { "Invalid sell proceeds." }
            val realized = proceeds - allocatedCost
            val remainingQty = (oldQty - executedQty).coerceAtLeast(0.0)
            if (remainingQty <= 1e-9) positions.remove(symbol)
            else positions.put(symbol, JSONObject().put("quantity", remainingQty)
                .put("cost_paise", oldCostPaise - allocatedCost))
            state.put("cash_paise", cash + proceeds)
            state.put("fees_paise", state.getLong("fees_paise") + executedFee)
            state.put("realized_pnl_paise", state.getLong("realized_pnl_paise") + realized)
            trades.put(trade(time, symbol, side, executedQty, price, executedFee, rupees(realized)))
        }
        write(state)
        val avg = positions.optJSONObject(symbol)?.let {
            " · New avg cost " + money(kotlin.math.round(it.getLong("cost_paise").toDouble() / it.getDouble("quantity")).toLong())
        }.orEmpty()
        "PAPER $side FILLED · $symbol\nQty $receiptQty @ ${String.format(Locale.US, "%.4f", price)}\nFee " + money(receiptFee) +
            "\nCash " + money(state.getLong("cash_paise")) + avg + "\nNo broker order was sent."
    } catch (e: Exception) { "PAPER ORDER BLOCKED · ${e.message ?: "invalid order"}" }

    private fun trade(time: Long, symbol: String, side: String, qty: Double, price: Double, fee: Long, realized: Double) =
        JSONObject().put("time_ms", time).put("symbol", symbol).put("side", side)
            .put("quantity", qty).put("price", price).put("fee_paise", fee).put("realized_pnl", realized)

    @Synchronized fun cashBalance(): Double = rupees(read().getLong("cash_paise"))

    @Synchronized fun openPositions(): List<PaperPosition> {
        val positions = read().getJSONObject("positions")
        return positions.keys().asSequence().mapNotNull { symbol ->
            val item = positions.optJSONObject(symbol) ?: return@mapNotNull null
            val qty = item.optDouble("quantity", Double.NaN)
            val cost = item.optLong("cost_paise", -1L)
            if (!qty.isFinite() || qty <= 0.0 || cost < 0L) null
            else PaperPosition(symbol, qty, rupees(kotlin.math.round(cost.toDouble() / qty).toLong()))
        }.toList()
    }

    @Synchronized fun portfolio(): String {
        val state = read()
        val positions = state.getJSONObject("positions")
        val holdings = positions.keys().asSequence().mapNotNull { symbol ->
            val item = positions.optJSONObject(symbol) ?: return@mapNotNull null
            val qty = item.optDouble("quantity", 0.0)
            val cost = item.optLong("cost_paise", 0L)
            if (qty <= 0.0) null else "$symbol · Qty ${String.format(Locale.US, "%.8f", qty)} · Avg cost ${money(kotlin.math.round(cost.toDouble() / qty).toLong())}"
        }.toList().ifEmpty { listOf("No open positions") }
        return "LOCAL PAPER ACCOUNT\nStarting capital: ${money(state.getLong("starting_cash_paise"))}\nCash: ${money(state.getLong("cash_paise"))}\nClosed P&L after fees: ${money(state.getLong("realized_pnl_paise"))}\nFees paid: ${money(state.getLong("fees_paise"))}\nKill switch: ${if (state.optBoolean("kill_switch")) "ON" else "OFF"}\nOpen positions:\n" + holdings.joinToString("\n") +
            "\n\nPhone-local storage · Delta public data only · Live orders disabled"
    }

    @Synchronized fun valuation(prices: Map<String, Double>): String = try {
        require(prices.values.all { it.isFinite() && it > 0.0 }) { "Current prices valid aur zero se zyada hone chahiye." }
        val state = read()
        val positions = state.getJSONObject("positions")
        val symbols = positions.keys().asSequence().toSet()
        require(symbols.isEmpty() || prices.isNotEmpty()) { "Har open position ka valid current price enter karein." }
        val missing = symbols - prices.keys
        require(missing.isEmpty()) { "Missing prices: ${missing.joinToString()}" }
        var unrealized = 0L
        positions.keys().forEach { symbol ->
            val item = positions.getJSONObject(symbol)
            val qty = item.getDouble("quantity")
            val cost = item.getLong("cost_paise")
            unrealized += toPaise(qty * prices.getValue(symbol)) - cost
        }
        val realized = state.getLong("realized_pnl_paise")
        val total = realized + unrealized
        val cash = state.getLong("cash_paise")
        "कुल P&L: ${money(total)}\nखुले ट्रेड का P&L: ${money(unrealized)}\nबंद ट्रेड का P&L: ${money(realized)}\nCash: ${money(cash)}\nकुल Portfolio Value: ${money(cash + positions.keys().asSequence().sumOf { symbol -> toPaise(positions.getJSONObject(symbol).getDouble("quantity") * prices.getValue(symbol)) })}\nPrices: user-entered · Live verified nahi · Entry fee included in cost basis; estimated exit fee excluded"
    } catch (e: Exception) { "P&L unavailable: ${e.message ?: "invalid price"}" }

    @Synchronized fun tradeHistory(): String {
        val trades = read().getJSONArray("trades")
        if (trades.length() == 0) return "Abhi koi local paper trade nahi hai."
        return (0 until trades.length()).reversed().take(100).joinToString("\n") { index ->
            val item = trades.getJSONObject(index)
            "${item.optString("side")} ${item.optString("symbol")} · Qty ${item.optDouble("quantity")} @ ${item.optDouble("price")} · Fee ${money(item.optLong("fee_paise"))} · P&L ${money(toPaise(item.optDouble("realized_pnl")))}"
        }
    }
}
