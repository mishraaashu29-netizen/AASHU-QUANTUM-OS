package com.aashu.quantuminfinity

import org.json.JSONObject
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale


internal data class MarketCandle(val open: Double, val high: Double, val low: Double, val close: Double)

internal object QuantumApi {
    private const val BASE_URL = "http://localhost:8000"

    fun health(): String = get("/api/v1/health") { json ->
        if (json.optBoolean("live_orders_enabled", true) || json.optString("mode") != RuntimePolicy.MODE) {
            "UNSAFE API STATE"
        } else {
            "CONNECTED · PAPER ONLY"
        }
    }

    fun markets(): String = get("/api/v1/markets") { json ->
        val names = json.optJSONArray("markets")
        val coverage = json.optString("coverage_status", "UNKNOWN")
        val live = json.optBoolean("live_data_available", false)
        val list = if (names == null) "No market categories returned" else
            (0 until names.length()).joinToString(" · ") { names.optString(it) }
        "$list\nCoverage: $coverage\nLive data: ${if (live) "reported available" else "not connected"}"
    }

    fun research(payload: String): String {
        var connection: HttpURLConnection? = null
        return try {
            if (payload.toByteArray(Charsets.UTF_8).size > 1_000_000) {
                return "Request 1 MB limit से बड़ा है।"
            }
            val request = JSONObject(payload)
            if (request.optJSONArray("candles") == null) {
                return "JSON में candles array जरूरी है।"
            }
            connection = (URL("$BASE_URL/api/v1/research").openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 5000
                readTimeout = 10000
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "application/json")
            }
            OutputStreamWriter(connection.outputStream, Charsets.UTF_8).use { it.write(request.toString()) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) "Research API error: HTTP $status\n$body" else JSONObject(body).toString(2)
        } catch (e: Exception) {
            "Research request failed: ${e.message ?: "invalid JSON or connection error"}"
        } finally {
            connection?.disconnect()
        }
    }


    fun aggregate(payload: String, intervalSeconds: Int): String {
        return try {
            if (payload.toByteArray(Charsets.UTF_8).size > 1_000_000) {
                return "Request 1 MB limit से बड़ा है।"
            }
            val request = JSONObject(payload)
            val candles = request.optJSONArray("candles")
                ?: return "JSON में candles array जरूरी है।"
            post("/api/v1/data/aggregate", JSONObject()
                .put("candles", candles)
                .put("interval_seconds", intervalSeconds)
            ) { json -> json.toString(2) }
        } catch (e: Exception) {
            "Aggregation request failed: ${e.message ?: "invalid JSON"}"
        }
    }

    fun portfolio(): String = get("/api/v1/paper/portfolio") { json ->
        val cash = json.optDouble("cash", Double.NaN)
        val pnl = json.optDouble("realized_pnl_after_fees", Double.NaN)
        val fees = json.optDouble("fees_paid", Double.NaN)
        val positions = json.optJSONArray("positions")
        val holdings = if (positions == null || positions.length() == 0) "कोई खुली position नहीं" else
            (0 until positions.length()).joinToString("\n") { index ->
                val item = positions.optJSONObject(index)
                "${item?.optString("symbol")} · Qty ${item?.opt("quantity")} · Avg ₹${item?.opt("average_cost")}"
            }
        if (!cash.isFinite() || !pnl.isFinite() || !fees.isFinite()) {
            "Portfolio response अधूरा या invalid है।"
        } else {
            "Cash: ₹%.2f\nबंद ट्रेड का P&L: ₹%.2f\nकुल Fees: ₹%.2f\nखुली Positions:\n%s".format(cash, pnl, fees, holdings)
        }
    }

    fun openPositions(): List<PaperPosition>? {
        val raw = get("/api/v1/paper/portfolio") { json -> json.optJSONArray("positions")?.toString() ?: "[]" }
        return try {
            if (!raw.trimStart().startsWith("[")) return null
            val array = org.json.JSONArray(raw)
            (0 until array.length()).mapNotNull { index ->
                val item = array.optJSONObject(index) ?: return@mapNotNull null
                val symbol = item.optString("symbol")
                val quantity = item.optDouble("quantity", Double.NaN)
                val average = item.optDouble("average_cost", Double.NaN)
                if (symbol.isBlank() || !quantity.isFinite() || !average.isFinite()) null
                else PaperPosition(symbol, quantity, average)
            }
        } catch (_: Exception) { null }
    }

    fun valuation(prices: Map<String, Double>): String {
        return try {
            if (prices.isEmpty() || prices.values.any { !it.isFinite() || it <= 0.0 }) {
                return "हर खुली position का सही current price डालें।"
            }
            post("/api/v1/paper/valuation", JSONObject().put("prices", JSONObject().apply {
                prices.forEach { (symbol, price) -> put(symbol, price) }
            })) { json ->
                val complete = json.optBoolean("complete", false)
                val realized = json.optDouble("realized_pnl_after_fees", Double.NaN)
                val cash = json.optDouble("cash", Double.NaN)
                if (!complete) {
                    val missing = json.optJSONArray("missing_symbols")
                    val names = if (missing == null) "" else (0 until missing.length()).joinToString(", ") { missing.optString(it) }
                    "इन positions का price बाकी है: $names\nबंद ट्रेड का P&L: ₹%.2f\nआपके दिए हुए prices · Live verified नहीं".format(realized)
                } else {
                    val unrealized = json.optDouble("unrealized_pnl", Double.NaN)
                    val total = json.optDouble("total_pnl_after_fees", Double.NaN)
                    val equity = json.optDouble("equity", Double.NaN)
                    if (!unrealized.isFinite() || !total.isFinite() || !equity.isFinite() || !cash.isFinite()) {
                        "P&L response अधूरा है; गलत total नहीं दिखाया गया।"
                    } else {
                        "कुल P&L: ₹%.2f\nखुले ट्रेड का P&L: ₹%.2f\nबंद ट्रेड का P&L: ₹%.2f\nCash: ₹%.2f\nकुल Portfolio Value: ₹%.2f\nPrices: आपके दिए हुए · Live verified नहीं".format(total, unrealized, realized, cash, equity)
                    }
                }
            }
        } catch (e: Exception) { "P&L निकालने में समस्या: " + (e.message ?: "invalid price") }
    }

    fun killSwitchEnabled(): String = get("/api/v1/paper/portfolio") { json ->
        if (json.optBoolean("kill_switch", false)) "ON" else "OFF"
    }

    fun setKillSwitch(enabled: Boolean): String = post(
        "/api/v1/paper/kill-switch", JSONObject().put("enabled", enabled)
    ) { json ->
        if (json.optBoolean("live_orders_enabled", true) || json.optString("mode") != RuntimePolicy.MODE) {
            "UNSAFE API STATE"
        } else if (json.optBoolean("kill_switch") == enabled) {
            if (enabled) "KILL SWITCH ENABLED · PAPER ONLY" else "KILL SWITCH DISABLED · PAPER ONLY"
        } else {
            "Kill switch response सत्यापित नहीं हुआ।"
        }
    }

    fun tradeHistory(): String {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL("$BASE_URL/api/v1/paper/trades.csv").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 4000
                readTimeout = 6000
                setRequestProperty("Accept", "text/csv")
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) "Trade history API error: HTTP $status"
            else if (body.lineSequence().drop(1).none { it.isNotBlank() }) "अभी कोई paper trade दर्ज नहीं है।"
            else body.take(6000)
        } catch (e: Exception) {
            "Trade history उपलब्ध नहीं: ${e.message ?: "connection error"}"
        } finally {
            connection?.disconnect()
        }
    }


    fun deltaCovariance(symbolsCsv: String, weightsCsv: String): String {
        val symbols = symbolsCsv.split(",").map { it.trim().uppercase() }.filter { it.isNotBlank() }.distinct()
        val weights = weightsCsv.split(",").mapNotNull { it.trim().toDoubleOrNull() }
        if (symbols.size !in 2..10 || weights.size != symbols.size) {
            return "2-10 unique symbols aur har symbol ke liye ek numeric weight enter karein."
        }
        if (weights.any { !it.isFinite() }) return "Weights finite numeric values hone chahiye."
        val weightObject = JSONObject()
        symbols.forEachIndexed { index, symbol -> weightObject.put(symbol, weights[index]) }
        val payload = JSONObject()
            .put("symbols", org.json.JSONArray(symbols))
            .put("weights", weightObject)
            .put("limit", 100)
        return post("/api/v1/risk/delta-covariance", payload) { json ->
            if (json.optBoolean("live_orders_enabled", true)) return@post "UNSAFE API STATE · Covariance response rejected."
            if (json.optString("status") == "INSUFFICIENT_ALIGNED_HISTORY") {
                return@post "INSUFFICIENT ALIGNED HISTORY\nCommon daily candles: ${json.optInt("aligned_candles")}\nRisk estimate blocked."
            }
            if (json.optString("status") != "OK") return@post "Covariance response incomplete."
            val vol = json.optDouble("portfolio_volatility_per_period", Double.NaN)
            val variance = json.optDouble("portfolio_variance_per_period", Double.NaN)
            val gross = json.optDouble("gross_weight_fraction", Double.NaN)
            val net = json.optDouble("net_weight_fraction", Double.NaN)
            if (!vol.isFinite() || !variance.isFinite() || !gross.isFinite() || !net.isFinite()) {
                return@post "Invalid covariance metrics · result rejected."
            }
            val matrix = json.optJSONObject("correlation")
            val pairs = mutableListOf<String>()
            for (i in symbols.indices) for (j in i + 1 until symbols.size) {
                val corr = matrix?.optJSONObject(symbols[i])?.optDouble(symbols[j], Double.NaN) ?: Double.NaN
                pairs += "${symbols[i]}/${symbols[j]} ${if (corr.isFinite()) "%.2f".format(corr) else "N/A"}"
            }
            "DELTA PORTFOLIO RISK · ${json.optInt("aligned_candles")} aligned daily closes\n" +
                "Volatility per day: ${"%.4f".format(vol * 100)}% (not annualized)\n" +
                "Gross exposure weight: ${"%.2f".format(gross * 100)}% · Net: ${"%.2f".format(net * 100)}%\n" +
                "Pair correlation: " + pairs.joinToString(" | ") +
                "\n\nHistorical estimate only · fees, slippage and gaps excluded · no trade instruction."
        }
    }

    fun deltaCorrelation(symbolsCsv: String): String {
        val symbols = symbolsCsv.split(",").map { it.trim().uppercase() }.filter { it.isNotBlank() }.distinct()
        if (symbols.size !in 2..10) return "2 se 10 unique Delta symbols enter karein."
        val payload = JSONObject()
            .put("symbols", org.json.JSONArray(symbols))
            .put("resolution", "1d")
            .put("limit", 100)
            .put("windows", org.json.JSONArray(listOf(7, 14, 30, 60, 90)))
        return post("/api/v1/risk/delta-correlation", payload) { json ->
            if (json.optBoolean("live_orders_enabled", true)) return@post "UNSAFE API STATE · Correlation response rejected."
            if (json.optString("status") == "INSUFFICIENT_ALIGNED_HISTORY") {
                return@post "INSUFFICIENT ALIGNED HISTORY\nCommon daily candles: ${json.optInt("aligned_candles")}\nNo correlation calculate ki gayi."
            }
            val windows = json.optJSONObject("windows") ?: return@post "Correlation response incomplete."
            val lines = mutableListOf<String>()
            for (days in listOf(7, 14, 30, 60, 90)) {
                val item = windows.optJSONObject(days.toString()) ?: continue
                if (item.optString("status") != "OK") {
                    lines += "${days}D: INSUFFICIENT HISTORY (${item.optInt("available_returns")}/${item.optInt("required_returns")} returns)"
                    continue
                }
                val matrix = item.optJSONObject("pearson") ?: continue
                val pairs = mutableListOf<String>()
                for (i in symbols.indices) for (j in i + 1 until symbols.size) {
                    val value = matrix.optJSONObject(symbols[i])?.optDouble(symbols[j], Double.NaN) ?: Double.NaN
                    pairs += if (value.isFinite()) "${symbols[i]} / ${symbols[j]} ${"%.2f".format(value)}" else "${symbols[i]} / ${symbols[j]} N/A"
                }
                lines += "${days}D · ${item.optString("regime", "UNKNOWN")}\n" + pairs.joinToString("  |  ")
            }
            "DELTA DAILY CORRELATION · ${json.optInt("aligned_candles")} aligned candles\n" +
                lines.joinToString("\n\n") +
                "\n\nHistorical relationship only · live orders disabled."
        }
    }

    fun positionSize(
        equity: String,
        entryPrice: String,
        stopPrice: String,
        side: String,
        riskPercent: String,
        maxNotional: String,
        quantityStep: String
    ): String {
        return try {
            val equityValue = equity.toDoubleOrNull() ?: return "Equity सही numeric value होनी चाहिए।"
            val entryValue = entryPrice.toDoubleOrNull() ?: return "Entry price सही numeric value होनी चाहिए।"
            val stopValue = stopPrice.toDoubleOrNull() ?: return "Stop price सही numeric value होनी चाहिए।"
            val riskValue = riskPercent.toDoubleOrNull() ?: return "Risk percent सही numeric value होनी चाहिए।"
            val notionalValue = maxNotional.toDoubleOrNull() ?: return "Maximum notional सही numeric value होनी चाहिए।"
            val stepValue = quantityStep.toDoubleOrNull() ?: return "Quantity step सही numeric value होनी चाहिए।"
            if (riskValue <= 0.0 || riskValue > 2.0) return "Risk percent 0 से अधिक और अधिकतम 2% रखें।"
            post("/api/v1/risk/position-size", JSONObject()
                .put("equity", equityValue)
                .put("entry_price", entryValue)
                .put("stop_price", stopValue)
                .put("side", side)
                .put("risk_fraction", riskValue / 100.0)
                .put("max_notional", notionalValue)
                .put("quantity_step", stepValue)
            ) { json ->
                if (!json.optBoolean("approved", false)) {
                    "Sizing रोक दिया गया: ${json.optString("reason", "invalid inputs")}"
                } else {
                    "PAPER-ONLY ESTIMATE\nSide: ${json.optString("side")}\nQuantity: ${json.opt("quantity")}\nRisk budget: ₹${json.opt("risk_budget")}\nEstimated stop-distance risk: ₹${json.opt("estimated_risk")}\nNotional: ₹${json.opt("notional")}\nRisk used: ${json.opt("risk_fraction_used")}\nData: user-supplied · unverified\nकोई order submit नहीं हुआ।"
                }
            }
        } catch (e: Exception) {
            "Position sizing failed: ${e.message ?: "invalid input"}"
        }
    }


    fun assessPortfolio(equity: String, positionsJson: String): String {
        return try {
            val equityValue = equity.toDoubleOrNull()
                ?: return "Equity सही numeric value होनी चाहिए।"
            if (positionsJson.toByteArray(Charsets.UTF_8).size > 100_000) {
                return "Positions JSON 100 KB limit से बड़ा है।"
            }
            val positions = org.json.JSONArray(positionsJson)
            if (positions.length() == 0) return "कम-से-कम एक position जोड़ें।"
            val payload = JSONObject()
                .put("equity", equityValue)
                .put("positions", positions)
            post("/api/v1/risk/portfolio-assessment", payload) { json ->
                val status = json.optString("status", "UNKNOWN")
                val gross = json.opt("gross_exposure")?.toString() ?: "N/A"
                val grossFraction = json.opt("gross_exposure_fraction")?.toString() ?: "N/A"
                val stopRisk = json.opt("total_estimated_stop_risk")?.toString() ?: "WITHHELD"
                val positionDetails = json.optJSONArray("positions")
                var maxConcentration = 0.0
                if (positionDetails != null) {
                    for (index in 0 until positionDetails.length()) {
                        val fraction = positionDetails.optJSONObject(index)?.optDouble("equity_fraction", 0.0) ?: 0.0
                        if (fraction > maxConcentration) maxConcentration = fraction
                    }
                }
                val concentration = "%.1f%%".format(maxConcentration * 100.0)
                val breachesArray = json.optJSONArray("breaches")
                val breaches = if (breachesArray == null || breachesArray.length() == 0) {
                    "कोई limit breach नहीं"
                } else {
                    (0 until breachesArray.length()).joinToString(", ") { breachesArray.optString(it) }
                }
                val missingStops = json.optJSONArray("missing_stop_symbols")
                val missing = if (missingStops == null || missingStops.length() == 0) "नहीं" else {
                    (0 until missingStops.length()).joinToString(", ") { missingStops.optString(it) }
                }
                "PORTFOLIO RISK · $status\nGross exposure: ₹$gross\nGross / equity: $grossFraction\nMax position concentration: $concentration\nAggregate stop-distance risk: $stopRisk\nLimit breaches: $breaches\nMissing stops: $missing\nData: user supplied · unverified\nकोई order create नहीं हुआ।"
            }
        } catch (e: Exception) {
            "Portfolio assessment failed: ${e.message ?: "invalid JSON"}"
        }
    }


    fun multiTimeframe(framesJson: String): String {
        return try {
            if (framesJson.toByteArray(Charsets.UTF_8).size > 900_000) {
                return "Frames JSON 900 KB limit से बड़ा है।"
            }
            val frames = JSONObject(framesJson).optJSONObject("frames")
                ?: return "JSON में frames object जरूरी है।"
            if (frames.length() !in 2..6) return "कम-से-कम 2 और अधिकतम 6 timeframe दें।"
            post("/api/v1/research/multi-timeframe", JSONObject().put("frames", frames)) { json ->
                val reports = json.optJSONObject("timeframes")
                val summary = reports?.keys()?.asSequence()?.map { timeframe ->
                    val item = reports.optJSONObject(timeframe)
                    "$timeframe: ${item?.optString("decision", "UNKNOWN")} · ${item?.optInt("candle_count", 0)} candles"
                }?.joinToString("\n") ?: "कोई timeframe report नहीं मिला।"
                "MULTI-TIMEFRAME · ${json.optString("alignment", "UNKNOWN")}\nDecision: ${json.optString("decision", "WAIT")}\n$summary\nReason: ${json.optString("reason")}\nData: user supplied · unverified\nकोई order create नहीं हुआ।"
            }
        } catch (e: Exception) {
            "Multi-timeframe analysis failed: ${e.message ?: "invalid JSON"}"
        }
    }


    fun walkForward(payload: String, trainSize: String, testSize: String, fastPeriod: String, slowPeriod: String): String {
        return try {
            if (payload.toByteArray(Charsets.UTF_8).size > 900_000) {
                return "Candles JSON 900 KB limit से बड़ा है।"
            }
            val source = JSONObject(payload)
            val candles = source.optJSONArray("candles")
                ?: return "JSON में candles array जरूरी है।"
            val train = trainSize.toIntOrNull() ?: return "Training candles संख्या सही डालें।"
            val test = testSize.toIntOrNull() ?: return "Testing candles संख्या सही डालें।"
            val fast = fastPeriod.toIntOrNull() ?: return "Fast EMA period सही डालें।"
            val slow = slowPeriod.toIntOrNull() ?: return "Slow EMA period सही डालें।"
            post("/api/v1/backtest/walk-forward", JSONObject()
                .put("candles", candles)
                .put("strategy", "ema_crossover")
                .put("train_size", train)
                .put("test_size", test)
                .put("fast_period", fast)
                .put("slow_period", slow)
            ) { json ->
                val folds = json.optJSONArray("folds")
                val detail = if (folds == null) "No fold details" else
                    (0 until folds.length()).joinToString("\n") { index ->
                        val fold = folds.optJSONObject(index)
                        "Fold ${fold?.optInt("fold", index + 1)} · ${fold?.optString("test_start")} → ${fold?.optString("test_end")} · Return ${fold?.opt("return_pct")}% · Buy & Hold ${fold?.opt("buy_hold_return_pct")}% · Strategy DD ${fold?.opt("max_drawdown_pct")}% · Benchmark DD ${fold?.opt("buy_hold_max_drawdown_pct")}%"
                    }
                "WALK-FORWARD · ${json.optInt("fold_count")} folds\nStrategy average: ${json.opt("average_fold_return_pct")}%\nBuy & Hold average: ${json.opt("average_buy_hold_return_pct")}%\nAverage excess return: ${json.opt("average_excess_return_vs_buy_hold_pct")}%\nMedian excess return: ${json.opt("median_excess_return_vs_buy_hold_pct")}%\nWorst excess return: ${json.opt("worst_excess_return_vs_buy_hold_pct")}%\nExcess return dispersion (std dev): ${json.opt("excess_return_stddev_pct")}%\nFolds beating benchmark: ${json.optInt("positive_excess_fold_count")}/${json.optInt("fold_count")} · underperforming: ${json.optInt("negative_excess_fold_count")} · flat: ${json.optInt("flat_excess_fold_count")}\nLongest underperformance streak: ${json.optInt("longest_consecutive_underperforming_fold_count")} folds\nDownside excess deviation: ${json.opt("downside_excess_deviation_pct")}%\nAverage positive excess: ${json.opt("average_positive_excess_return_pct")}%\nAverage negative excess: ${json.opt("average_negative_excess_return_pct")}%\nWorst strategy fold: ${json.opt("worst_fold_return_pct")}%\nWorst strategy drawdown: ${json.opt("worst_fold_drawdown_pct")}%\nWorst Buy & Hold drawdown: ${json.opt("worst_buy_hold_drawdown_pct")}%\nAverage drawdown advantage vs benchmark: ${json.opt("average_drawdown_advantage_vs_buy_hold_pct")}%\nFolds with lower drawdown: ${json.optInt("folds_with_lower_drawdown_than_buy_hold_count")}/${json.optInt("fold_count")}\nTotal trades: ${json.optInt("total_trade_count")}\n$detail\nHistorical simulation only · unverified data · no orders created."
            }
        } catch (e: Exception) {
            "Walk-forward failed: ${e.message ?: "invalid input"}"
        }
    }


    fun angelOneResearch(exchange: String, token: String, timeframe: String = "5m"): String {
        val cleanExchange = exchange.trim().uppercase()
        val cleanToken = token.trim()
        if (cleanExchange !in setOf("NSE", "NFO", "BSE", "BFO", "MCX") ||
            cleanToken.isEmpty() || cleanToken.length > 20 || !cleanToken.all { it.isDigit() }) {
            return "Exchange या instrument token सही नहीं है।"
        }
        val supported = setOf("1m", "3m", "5m", "10m", "15m", "30m", "1h", "1d")
        if (timeframe !in supported) return "Timeframe सही नहीं है।"
        val formatter = SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US)
        val end = Calendar.getInstance()
        val start = end.clone() as Calendar
        start.add(Calendar.DAY_OF_YEAR, -5)
        val payload = JSONObject()
            .put("exchange", cleanExchange)
            .put("symboltoken", cleanToken)
            .put("timeframe", timeframe)
            .put("fromdate", formatter.format(Date(start.timeInMillis)))
            .put("todate", formatter.format(Date(end.timeInMillis)))
        return post("/api/v1/providers/angelone/research", payload) { json ->
            val reasons = json.optJSONArray("reasons")
            val reasonText = if (reasons == null) "डेटा पर्याप्त नहीं।" else
                (0 until reasons.length()).joinToString("\n") { "• " + reasons.optString(it) }
            val decision = json.optString("decision", "WAIT")
            val status = json.optString("status", "UNKNOWN")
            val data = json.optJSONObject("market_data")
            val price = json.opt("price")
            val ema20 = json.opt("ema20")
            val ema50 = json.opt("ema50")
            val vwap = json.opt("vwap")
            val support = json.opt("support_20_candles")
            val resistance = json.opt("resistance_20_candles")
            "AI RESEARCH · $decision\n" +
                json.optString("headline", "रिपोर्ट उपलब्ध नहीं") + "\n" +
                "Status: $status · Candles: ${data?.optInt("candle_count", json.optInt("candle_count")) ?: json.optInt("candle_count")}\n" +
                "Price: $price · EMA20: $ema20 · EMA50: $ema50\n" +
                "VWAP: $vwap\nSupport: $support · Resistance: $resistance\n" +
                "$reasonText\nHistorical data only · No orders · कोई guaranteed signal नहीं।"
        }
    }

    fun angelOneMultiTimeframeResearch(exchange: String, token: String): String {
        val cleanExchange = exchange.trim().uppercase()
        val cleanToken = token.trim()
        if (cleanExchange !in setOf("NSE", "NFO", "BSE", "BFO", "MCX") ||
            cleanToken.isEmpty() || cleanToken.length > 20 || !cleanToken.all { it.isDigit() }) {
            return "Exchange या instrument token सही नहीं है।"
        }
        return post("/api/v1/providers/angelone/multi-timeframe-research",
            JSONObject().put("exchange", cleanExchange).put("symboltoken", cleanToken)) { json ->
            val frames = json.optJSONObject("timeframes")
            val smc = json.optJSONObject("smc_15m")
            val frameText = listOf("5m", "15m", "1h").joinToString("\n") { frame ->
                val item = frames?.optJSONObject(frame)
                "$frame: ${item?.optString("decision", "NO DATA")} · candles ${item?.optInt("candle_count", 0) ?: 0}"
            }
            "AI MULTI-TIMEFRAME · ${json.optString("decision", "WAIT")}\n" +
                json.optString("headline", "रिपोर्ट उपलब्ध नहीं") + "\n" +
                "$frameText\n" +
                "SMC 15m: ${smc?.optString("structure", "UNKNOWN")} · BOS: ${smc?.optString("bos", "नहीं") ?: "नहीं"} · CHOCH: ${smc?.optString("choch", "नहीं") ?: "नहीं"}\n" +
                "FVG: ${smc?.optJSONObject("fvg")?.optString("type", "नहीं") ?: "नहीं"}\n" +
                "Entry/SL/Targets नहीं बनाए गए · Historical data · No orders."
        }
    }


    fun angelOneCandles(exchange: String, token: String, timeframe: String): Pair<List<MarketCandle>, String> {
        val cleanExchange = exchange.trim().uppercase()
        val cleanToken = token.trim()
        if (cleanExchange !in setOf("NSE", "NFO", "BSE", "BFO", "MCX") || cleanToken.isEmpty() || !cleanToken.all { it.isDigit() }) {
            return emptyList<MarketCandle>() to "Exchange या instrument token सही नहीं है।"
        }
        val formatter = SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US)
        val end = Calendar.getInstance()
        val start = end.clone() as Calendar
        start.add(Calendar.DAY_OF_YEAR, -5)
        val payload = JSONObject()
            .put("exchange", cleanExchange)
            .put("symboltoken", cleanToken)
            .put("timeframe", timeframe)
            .put("fromdate", formatter.format(Date(start.timeInMillis)))
            .put("todate", formatter.format(Date(end.timeInMillis)))
        return try {
            val raw = post("/api/v1/providers/angelone/candles", payload) { json ->
                val items = json.optJSONArray("candles") ?: return@post "NO_CANDLES"
                (0 until items.length()).mapNotNull { i ->
                    val item = items.optJSONObject(i) ?: return@mapNotNull null
                    val o = item.optDouble("open", Double.NaN)
                    val h = item.optDouble("high", Double.NaN)
                    val l = item.optDouble("low", Double.NaN)
                    val close = item.optDouble("close", Double.NaN)
                    if (listOf(o,h,l,close).all { it.isFinite() } && h >= maxOf(o,close,l) && l <= minOf(o,close,h))
                        MarketCandle(o,h,l,close) else null
                }.takeLast(80).joinToString(";") { "${it.open},${it.high},${it.low},${it.close}" }
            }
            if (raw == "NO_CANDLES" || raw.startsWith("API error") || raw.startsWith("Request failed")) return emptyList<MarketCandle>() to raw
            val candles = raw.split(";").filter { it.isNotBlank() }.mapNotNull { row ->
                val values = row.split(",").mapNotNull { it.toDoubleOrNull() }
                if (values.size == 4) MarketCandle(values[0],values[1],values[2],values[3]) else null
            }
            candles to if (candles.isEmpty()) "Historical candles उपलब्ध नहीं हैं।" else "Angel One verified historical OHLC · ${candles.size} candles · Live feed नहीं"
        } catch (e: Exception) {
            emptyList<MarketCandle>() to "Chart load नहीं हुआ: ${e.message ?: "API error"}"
        }
    }

    fun angelOneStreamStart(exchange: String, token: String): String {
        val cleanExchange = exchange.trim().uppercase()
        val cleanToken = token.trim()
        if (cleanExchange !in setOf("NSE", "NFO", "BSE", "BFO", "MCX")) {
            return "Exchange NSE, NFO, BSE, BFO या MCX होना चाहिए।"
        }
        if (cleanToken.isEmpty() || cleanToken.length > 20 || !cleanToken.all { it.isDigit() }) {
            return "Instrument token केवल numeric होना चाहिए।"
        }
        return post(
            "/api/v1/providers/angelone/stream/start",
            JSONObject().put("subscriptions", JSONObject().put(cleanExchange,
                org.json.JSONArray().put(cleanToken)))
        ) { json ->
            "Stream: ${json.optString("state", "UNKNOWN")}\nLive verified: ${json.optBoolean("live_verified", false)}\nOrders: disabled"
        }
    }

    fun angelOneStreamLatest(): String = get("/api/v1/providers/angelone/stream/latest") { json ->
        val ticks = json.optJSONArray("ticks")
        if (!json.optBoolean("live_verified", false) || json.optBoolean("stale", true) ||
            ticks == null || ticks.length() == 0) {
            "LIVE DATA नहीं मिला · Feed अभी verify नहीं है या data stale है।\nकोई price नहीं दिखाई गई।"
        } else {
            (0 until ticks.length()).mapNotNull { index ->
                val tick = ticks.optJSONObject(index) ?: return@mapNotNull null
                val price = tick.optDouble("ltp", Double.NaN)
                val token = tick.optString("token")
                val exchange = tick.optString("exchange")
                if (!price.isFinite() || price <= 0.0 || token.isBlank() || exchange.isBlank()) null
                else "$exchange · Token $token · LTP ₹%.2f".format(price)
            }.joinToString("\n").ifBlank { "Valid LTP tick उपलब्ध नहीं है।" } +
                "\nVerified binary tick · Freshness checked · Orders disabled"
        }
    }

    fun angelOneStreamStop(): String = post(
        "/api/v1/providers/angelone/stream/stop", JSONObject()
    ) { json ->
        if (json.optString("state") == "STOPPED") "STREAM STOPPED · कोई broker order नहीं भेजा गया।"
        else "Stream stop response verify नहीं हुआ।"
    }

    fun angelOneStatus(): String = get("/api/v1/providers/angelone/status") { json ->
        if (json.optBoolean("connected", false)) "CONNECTED · Angel One read-only"
        else "NOT CONNECTED · Angel One"
    }

    fun angelOneConnect(
        apiKey: String, clientCode: String, pin: String, totp: String,
        localIp: String, publicIp: String, macAddress: String
    ): String = post(
        "/api/v1/providers/angelone/connect",
        JSONObject()
            .put("api_key", apiKey)
            .put("client_code", clientCode)
            .put("pin", pin)
            .put("totp", totp)
            .put("client_local_ip", localIp)
            .put("client_public_ip", publicIp)
            .put("mac_address", macAddress)
    ) { json ->
        if (json.optBoolean("connected", false) && !json.optBoolean("live_orders_enabled", true)) {
            "CONNECTED · Angel One read-only market data session"
        } else "Connection response सत्यापित नहीं हुआ।"
    }

    fun angelOneDisconnect(): String = post(
        "/api/v1/providers/angelone/disconnect", JSONObject()
    ) { json ->
        if (!json.optBoolean("connected", true)) "DISCONNECTED · Angel One session cleared"
        else "Disconnect response सत्यापित नहीं हुआ।"
    }


    fun deltaStatus(): String = get("/api/v1/providers/delta/status") { json ->
        if (json.optBoolean("auth_required", true) || json.optBoolean("live_orders_enabled", true))
            "Delta public data status असुरक्षित है।"
        else "READY · Delta Exchange India · Public read-only data"
    }

    // Public Delta endpoints are called directly over HTTPS so the Android chart
    // does not depend on a Python server running on the same phone.
    fun deltaTicker(symbol: String = "BTCUSD"): String {
        val clean = symbol.trim().uppercase(Locale.US)
        if (!clean.matches(Regex("[A-Z0-9-]{2,40}"))) return "Invalid Delta symbol."
        return deltaGet("/v2/tickers/$clean") { json ->
            val item = json.optJSONObject("result") ?: return@deltaGet "Ticker data missing."
            val price = item.optDouble("close", Double.NaN).takeIf { it > 0 }
                ?: item.optDouble("last_price", Double.NaN).takeIf { it > 0 }
                ?: item.optDouble("mark_price", Double.NaN)
            if (!price.isFinite() || price <= 0) "Ticker price invalid hai."
            else "$clean · LIVE ${"%.2f".format(Locale.US, price)}\nDelta public ticker · Read-only · Orders disabled"
        }
    }

    fun deltaCandles(symbol: String = "BTCUSD", resolution: String = "5m"): Pair<List<MarketCandle>, String> {
        val clean = symbol.trim().uppercase(Locale.US)
        val allowed = setOf("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "1d", "1w", "2w")
        if (!clean.matches(Regex("[A-Z0-9-]{2,40}")) || resolution !in allowed)
            return emptyList<MarketCandle>() to "Invalid Delta symbol ya timeframe."
        val end = System.currentTimeMillis() / 1000L
        val start = end - 24L * 60L * 60L
        return try {
            val candles = deltaGet("/v2/history/candles?resolution=$resolution&symbol=$clean&start=$start&end=$end") { json ->
                val rows = json.optJSONArray("result") ?: return@deltaGet emptyList<MarketCandle>()
                (0 until rows.length()).mapNotNull { i ->
                    val item = rows.optJSONObject(i) ?: return@mapNotNull null
                    val o = item.optDouble("open", Double.NaN)
                    val h = item.optDouble("high", Double.NaN)
                    val l = item.optDouble("low", Double.NaN)
                    val close = item.optDouble("close", Double.NaN)
                    if (listOf(o, h, l, close).all { it.isFinite() && it > 0 } &&
                        h >= maxOf(o, close, l) && l <= minOf(o, close, h))
                        MarketCandle(o, h, l, close) else null
                }.takeLast(120)
            }
            candles to if (candles.isEmpty()) "Delta Exchange se valid candles nahi mili." else
                "DELTA PUBLIC DATA · $clean · $resolution · ${candles.size} historical candles · HTTPS verified response"
        } catch (e: Exception) {
            emptyList<MarketCandle>() to "Delta candles unavailable: ${e.message ?: "connection error"}"
        }
    }

    private inline fun <T> deltaGet(path: String, render: (JSONObject) -> T): T {
        var connection: HttpURLConnection? = null
        try {
            connection = (URL("https://api.india.delta.exchange$path").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 8000
                readTimeout = 12000
                setRequestProperty("Accept", "application/json")
                setRequestProperty("User-Agent", "TRADER-AASHU-ANDROID/1.0")
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) throw IllegalStateException("HTTP $status")
            val json = JSONObject(body)
            if (json.optBoolean("success", true).not()) throw IllegalStateException("Delta API unsuccessful response")
            return render(json)
        } finally {
            connection?.disconnect()
        }
    }

    private fun post(path: String, payload: JSONObject, render: (JSONObject) -> String): String {
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(BASE_URL + path).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 4000
                readTimeout = 5000
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "application/json")
            }
            OutputStreamWriter(connection.outputStream, Charsets.UTF_8).use { it.write(payload.toString()) }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val body = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) "API error: HTTP $status · $body" else render(JSONObject(body))
        } catch (e: Exception) {
            "Request failed: ${e.message ?: "connection error"}"
        } finally {
            connection?.disconnect()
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
