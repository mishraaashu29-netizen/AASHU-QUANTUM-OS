package com.aashu.quantuminfinity

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

private val Navy = Color(0xFF071426)
private val Panel = Color(0xFF10243D)
private val Cyan = Color(0xFF59D6E8)
private val Muted = Color(0xFF9DB0C7)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { QuantumApp() }
    }
}

@Composable
private fun QuantumApp() {
    val scope = rememberCoroutineScope()
    var apiStatus by remember { mutableStateOf("जाँच बाकी है") }
    var portfolio by remember { mutableStateOf("API connect होने पर virtual portfolio दिखेगा।") }
    var markets by remember { mutableStateOf("Market coverage अभी जाँची नहीं गई।") }
    var candleJson by remember { mutableStateOf("") }
    var selectedIntervalSeconds by remember { mutableStateOf(300) }
    var researchResult by remember { mutableStateOf("OHLC candles का JSON डालकर research चलाएँ।") }
    var smcChartData by remember { mutableStateOf<SmcChartData?>(null) }
    var killSwitchEnabled by remember { mutableStateOf(false) }
    var killSwitchStatus by remember { mutableStateOf("Portfolio refresh करके current state जाँचें।") }
    var tradeHistory by remember { mutableStateOf("Trade history अभी load नहीं हुई।") }
    var sizingEquity by remember { mutableStateOf("100000") }
    var sizingEntry by remember { mutableStateOf("") }
    var sizingStop by remember { mutableStateOf("") }
    var sizingRiskPercent by remember { mutableStateOf("1") }
    var sizingMaxNotional by remember { mutableStateOf("10000") }
    var sizingQuantityStep by remember { mutableStateOf("1") }
    var sizingSide by remember { mutableStateOf("BUY") }
    var sizingResult by remember { mutableStateOf("Entry और stop price डालकर paper quantity calculate करें।") }
    var portfolioRiskEquity by remember { mutableStateOf("100000") }
    var portfolioPositionsJson by remember { mutableStateOf("""[{"symbol":"NIFTY","quantity":1,"mark_price":22000,"stop_price":21800}]""") }
    var portfolioRiskResult by remember { mutableStateOf("Open positions का JSON डालकर portfolio risk जाँचें।") }
    var multiTimeframeJson by remember { mutableStateOf("") }
    var multiTimeframeResult by remember { mutableStateOf("कम-से-कम दो timeframe candle arrays देकर alignment जाँचें।") }
    var walkTrainSize by remember { mutableStateOf("60") }
    var walkTestSize by remember { mutableStateOf("20") }
    var walkFastPeriod by remember { mutableStateOf("10") }
    var walkSlowPeriod by remember { mutableStateOf("30") }
    var walkForwardResult by remember { mutableStateOf("OHLC JSON डालकर out-of-sample folds चलाएँ।") }
    var busy by remember { mutableStateOf(false) }

    MaterialTheme {
        Surface(modifier = Modifier.fillMaxSize(), color = Navy) {
            Column(
                modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Text("AASHU QUANTUM", color = Color.White, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                Text("INFINITY · ANDROID RESEARCH OS", color = Cyan, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                Text("Research first. Risk always.", color = Muted, fontSize = 14.sp)

                InfoCard("SYSTEM MODE", "PAPER ONLY", "Real-money orders बंद हैं।")
                InfoCard("API CONNECTION", apiStatus, "Local Python dashboard API · 127.0.0.1:8000")

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    Button(
                        enabled = !busy,
                        onClick = {
                            busy = true
                            scope.launch {
                                apiStatus = withContext(Dispatchers.IO) { QuantumApi.health() }
                                busy = false
                            }
                        },
                        modifier = Modifier.weight(1f)
                    ) { Text(if (busy) "जाँच..." else "API जाँचें") }
                    OutlinedButton(
                        enabled = !busy,
                        onClick = {
                            busy = true
                            scope.launch {
                                portfolio = withContext(Dispatchers.IO) { QuantumApi.portfolio() }
                                val state = withContext(Dispatchers.IO) { QuantumApi.killSwitchEnabled() }
                                if (state == "ON" || state == "OFF") {
                                    killSwitchEnabled = state == "ON"
                                    killSwitchStatus = if (state == "ON") "Kill switch अभी ON है।" else "Kill switch अभी OFF है।"
                                } else {
                                    killSwitchStatus = state
                                }
                                busy = false
                            }
                        },
                        modifier = Modifier.weight(1f)
                    ) { Text("Portfolio") }
                }

                InfoCard("MARKET COVERAGE", "Supported categories", markets)
                OutlinedButton(
                    enabled = !busy,
                    onClick = {
                        busy = true
                        scope.launch {
                            markets = withContext(Dispatchers.IO) { QuantumApi.markets() }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Market coverage जाँचें") }

                InfoCard("VIRTUAL PORTFOLIO", "Paper account", portfolio)
                InfoCard("PAPER RISK CONTROL", if (killSwitchEnabled) "KILL SWITCH · ON" else "KILL SWITCH · OFF", killSwitchStatus)
                Button(
                    enabled = !busy,
                    onClick = {
                        busy = true
                        scope.launch {
                            val next = !killSwitchEnabled
                            val result = withContext(Dispatchers.IO) { QuantumApi.setKillSwitch(next) }
                            if (result.startsWith("KILL SWITCH ENABLED")) {
                                killSwitchEnabled = true
                            } else if (result.startsWith("KILL SWITCH DISABLED")) {
                                killSwitchEnabled = false
                            }
                            killSwitchStatus = result
                            portfolio = withContext(Dispatchers.IO) { QuantumApi.portfolio() }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text(if (killSwitchEnabled) "Kill switch OFF करें" else "Kill switch ON करें") }

                InfoCard("PAPER TRADE HISTORY", "Recent CSV journal", tradeHistory)
                OutlinedButton(
                    enabled = !busy,
                    onClick = {
                        busy = true
                        scope.launch {
                            tradeHistory = withContext(Dispatchers.IO) { QuantumApi.tradeHistory() }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Trade history refresh करें") }

                Text("RISK-BUDGET POSITION SIZING · PAPER ONLY", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                OutlinedTextField(value = sizingEquity, onValueChange = { sizingEquity = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Account equity (₹)") }, singleLine = true)
                OutlinedTextField(value = sizingEntry, onValueChange = { sizingEntry = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Entry price") }, singleLine = true)
                OutlinedTextField(value = sizingStop, onValueChange = { sizingStop = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Stop-loss price") }, singleLine = true)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(onClick = { sizingSide = "BUY" }, modifier = Modifier.weight(1f), enabled = sizingSide != "BUY") { Text("BUY") }
                    OutlinedButton(onClick = { sizingSide = "SELL" }, modifier = Modifier.weight(1f), enabled = sizingSide != "SELL") { Text("SELL") }
                }
                OutlinedTextField(value = sizingRiskPercent, onValueChange = { sizingRiskPercent = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Risk per trade (%) · max 2") }, singleLine = true)
                OutlinedTextField(value = sizingMaxNotional, onValueChange = { sizingMaxNotional = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Maximum notional (₹)") }, singleLine = true)
                OutlinedTextField(value = sizingQuantityStep, onValueChange = { sizingQuantityStep = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Quantity step (e.g. 1 or 0.001)") }, singleLine = true)
                Button(
                    enabled = !busy && sizingEntry.isNotBlank() && sizingStop.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            sizingResult = withContext(Dispatchers.IO) {
                                QuantumApi.positionSize(sizingEquity, sizingEntry, sizingStop, sizingSide,
                                    sizingRiskPercent, sizingMaxNotional, sizingQuantityStep)
                            }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Calculate Safe Paper Quantity") }
                InfoCard("POSITION SIZING RESULT", "Risk and notional caps", sizingResult)


                Text("PORTFOLIO RISK INTELLIGENCE · PAPER ONLY", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                OutlinedTextField(
                    value = portfolioRiskEquity,
                    onValueChange = { portfolioRiskEquity = it },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Portfolio equity (₹)") },
                    singleLine = true
                )
                OutlinedTextField(
                    value = portfolioPositionsJson,
                    onValueChange = { portfolioPositionsJson = it },
                    modifier = Modifier.fillMaxWidth(),
                    minLines = 5,
                    maxLines = 9,
                    label = { Text("Open positions JSON") },
                    placeholder = { Text("""[{"symbol":"NIFTY","quantity":1,"mark_price":22000,"stop_price":21800}]""") }
                )
                Button(
                    enabled = !busy && portfolioPositionsJson.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            portfolioRiskResult = withContext(Dispatchers.IO) {
                                QuantumApi.assessPortfolio(portfolioRiskEquity, portfolioPositionsJson)
                            }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Assess Portfolio Risk") }
                InfoCard("PORTFOLIO RISK RESULT", "Exposure · concentration · stop risk", portfolioRiskResult)


                Text("WALK-FORWARD VALIDATION · BACKTEST ONLY", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text("Existing OHLC candles पर EMA crossover के अलग training/testing windows जाँचें।", color = Muted, fontSize = 12.sp)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedTextField(value = walkTrainSize, onValueChange = { walkTrainSize = it }, modifier = Modifier.weight(1f), label = { Text("Train bars") }, singleLine = true)
                    OutlinedTextField(value = walkTestSize, onValueChange = { walkTestSize = it }, modifier = Modifier.weight(1f), label = { Text("Test bars") }, singleLine = true)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedTextField(value = walkFastPeriod, onValueChange = { walkFastPeriod = it }, modifier = Modifier.weight(1f), label = { Text("Fast EMA") }, singleLine = true)
                    OutlinedTextField(value = walkSlowPeriod, onValueChange = { walkSlowPeriod = it }, modifier = Modifier.weight(1f), label = { Text("Slow EMA") }, singleLine = true)
                }
                Button(
                    enabled = !busy && candleJson.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            walkForwardResult = withContext(Dispatchers.IO) {
                                QuantumApi.walkForward(candleJson, walkTrainSize, walkTestSize, walkFastPeriod, walkSlowPeriod)
                            }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Run Walk-Forward Backtest") }
                InfoCard("OUT-OF-SAMPLE RESULTS", "Historical simulation · not a prediction", walkForwardResult)

                Text("MULTI-TIMEFRAME AI COUNCIL · PAPER RESEARCH", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                OutlinedTextField(
                    value = multiTimeframeJson,
                    onValueChange = { multiTimeframeJson = it },
                    modifier = Modifier.fillMaxWidth(),
                    minLines = 6,
                    maxLines = 12,
                    label = { Text("2–6 timeframe candles JSON") },
                    placeholder = { Text("""{"frames":{"1m":[...],"5m":[...]}}""") }
                )
                Button(
                    enabled = !busy && multiTimeframeJson.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            multiTimeframeResult = withContext(Dispatchers.IO) {
                                QuantumApi.multiTimeframe(multiTimeframeJson)
                            }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Run Multi-Timeframe Council") }
                InfoCard("TIMEFRAME ALIGNMENT", "ALIGNED · CONFLICTED · PARTIAL · WAIT", multiTimeframeResult)

                InfoCard("RESEARCH MODULES", "Indicators · SMC · Agent Council",
                    "Uploaded OHLC data पर deterministic research report। Data live-verified नहीं माना जाएगा।")
                Text("RESEARCH INPUT · OHLC JSON", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                OutlinedTextField(
                    value = candleJson,
                    onValueChange = { candleJson = it },
                    modifier = Modifier.fillMaxWidth(),
                    minLines = 5,
                    maxLines = 10,
                    placeholder = { Text("""{"candles":[...]}""", color = Muted) },
                    label = { Text("JSON candles") }
                )
                Button(
                    enabled = !busy && candleJson.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            val response = withContext(Dispatchers.IO) { QuantumApi.research(candleJson) }
                            researchResult = response
                            smcChartData = SmcChartData.fromResearch(candleJson, response)
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Run Research") }

                Text("TIMEFRAME AGGREGATION · UTC ALIGNED", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                    listOf(60 to "1m", 300 to "5m", 900 to "15m", 3600 to "1h").forEach { (seconds, label) ->
                        OutlinedButton(
                            enabled = !busy && selectedIntervalSeconds != seconds,
                            onClick = { selectedIntervalSeconds = seconds },
                            modifier = Modifier.weight(1f)
                        ) { Text(label, fontSize = 11.sp) }
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                    listOf(14400 to "4h", 86400 to "1d").forEach { (seconds, label) ->
                        OutlinedButton(
                            enabled = !busy && selectedIntervalSeconds != seconds,
                            onClick = { selectedIntervalSeconds = seconds },
                            modifier = Modifier.weight(1f)
                        ) { Text(label, fontSize = 11.sp) }
                    }
                }
                OutlinedButton(
                    enabled = !busy && candleJson.isNotBlank(),
                    onClick = {
                        busy = true
                        scope.launch {
                            val aggregateResponse = withContext(Dispatchers.IO) {
                                QuantumApi.aggregate(candleJson, selectedIntervalSeconds)
                            }
                            if (aggregateResponse.startsWith("API error") ||
                                aggregateResponse.startsWith("Request failed") ||
                                aggregateResponse.startsWith("Aggregation request failed") ||
                                aggregateResponse.startsWith("Request 1 MB") ||
                                aggregateResponse.startsWith("JSON में")) {
                                researchResult = aggregateResponse
                            } else {
                                try {
                                    val aggregate = JSONObject(aggregateResponse)
                                    val aggregateCandles = aggregate.getJSONArray("candles")
                                    if (aggregateCandles.length() < 2) {
                                        researchResult = "इस timeframe में पर्याप्त complete candles नहीं मिलीं। Incomplete buckets हटाए गए: ${aggregate.optInt("dropped_incomplete_buckets")}."
                                        smcChartData = null
                                    } else {
                                        val aggregatedInput = JSONObject().put("candles", aggregateCandles).toString()
                                        val response = withContext(Dispatchers.IO) { QuantumApi.research(aggregatedInput) }
                                        researchResult = "TIMEFRAME ${selectedIntervalSeconds}s · COMPLETE BARS ${aggregate.optInt("output_count")} · DROPPED PARTIAL ${aggregate.optInt("dropped_incomplete_buckets")}\n$response"
                                        smcChartData = SmcChartData.fromResearch(aggregatedInput, response)
                                    }
                                } catch (e: Exception) {
                                    researchResult = "Aggregation response पढ़ने में समस्या: ${e.message ?: "invalid response"}"
                                    smcChartData = null
                                }
                            }
                            busy = false
                        }
                    },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("Aggregate + Research") }
                InfoCard("RESEARCH REPORT", "API response", researchResult)
                smcChartData?.let { chartData ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(18.dp),
                        colors = CardDefaults.cardColors(containerColor = Panel)
                    ) {
                        Column(modifier = Modifier.padding(16.dp)) {
                            SmcChart(chartData)
                        }
                    }
                }
                InfoCard("DATA SAFETY", "No live feed connected",
                    "कोई live price या verified signal fabricate नहीं किया जाता।")
                Spacer(Modifier.height(8.dp))
                Text("Educational research only · Profit guarantee नहीं · Live trading disabled",
                    color = Muted, fontSize = 11.sp)
            }
        }
    }
}

@Composable
private fun InfoCard(title: String, value: String, detail: String) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(containerColor = Panel)
    ) {
        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text(title, color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Text(value, color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
            Text(detail, color = Muted, fontSize = 12.sp)
        }
    }
}
