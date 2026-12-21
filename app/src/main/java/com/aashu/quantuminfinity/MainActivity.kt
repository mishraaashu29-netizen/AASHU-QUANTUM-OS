package com.aashu.quantuminfinity

import android.os.Bundle
import android.Manifest
import android.content.pm.PackageManager
import android.provider.Settings
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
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
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.Modifier
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

private val Navy = Color(0xFFF4F7FB)
private val Panel = Color(0xFFFFFFFF)
private val Cyan = Color(0xFF1557B0)
private val Muted = Color(0xFF64748B)
private val Ink = Color(0xFF172033)
private val ProfessionalColors = lightColorScheme(
    primary = Color(0xFF1769D2),
    onPrimary = Color.White,
    secondary = Color(0xFF16865D),
    error = Color(0xFFD9485F),
    onSecondary = Color.White,
    background = Color.White,
    surface = Color.White,
    onBackground = Ink,
    onSurface = Ink
)

internal data class PaperPosition(val symbol: String, val quantity: Double, val averageCost: Double)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        LocalPaperLedger.initialize(applicationContext)
        if (android.os.Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 8103)
        }
        setContent { QuantumApp(openResearch = intent.getBooleanExtra(TradingAppWatchService.EXTRA_OPEN_RESEARCH, false)) }
    }

    override fun onNewIntent(intent: android.content.Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.getBooleanExtra(TradingAppWatchService.EXTRA_OPEN_RESEARCH, false)) {
            setContent { QuantumApp(openResearch = true) }
        }
    }
}

@Composable
private fun QuantumApp(openResearch: Boolean = false) {
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    var tab by remember { mutableStateOf(if (openResearch) "RESEARCH" else "HOME") }
    var targetPackage by remember { mutableStateOf(context.getSharedPreferences(TradingAppWatchService.PREFS, android.content.Context.MODE_PRIVATE).getString(TradingAppWatchService.KEY_TARGET_PACKAGE, "") ?: "") }
    var setupStatus by remember { mutableStateOf("Selected trading app ka package name save karein.") }
    var angelApiKey by remember { mutableStateOf("") }
    var angelClientCode by remember { mutableStateOf("") }
    var angelPin by remember { mutableStateOf("") }
    var angelTotp by remember { mutableStateOf("") }
    var angelLocalIp by remember { mutableStateOf("") }
    var angelPublicIp by remember { mutableStateOf("") }
    var angelMac by remember { mutableStateOf("") }
    var angelStatus by remember { mutableStateOf("Status check karne ke liye Refresh dabayein.") }
    var deltaSymbol by remember { mutableStateOf("BTCUSD") }
    var deltaStatus by remember { mutableStateOf("Status check karne ke liye button dabayein.") }
    var deltaTickerReport by remember { mutableStateOf("Price load karne ke liye Refresh Price dabayein.") }
    var correlationSymbols by remember { mutableStateOf("BTCUSD,ETHUSD,SOLUSD") }
    var deltaCorrelationReport by remember { mutableStateOf("Daily correlation calculate karne ke liye Analyze dabayein.") }
    var covarianceWeights by remember { mutableStateOf("0.50,0.30,0.20") }
    var covarianceReport by remember { mutableStateOf("Portfolio risk estimate ke liye Analyze dabayein.") }
    var streamExchange by remember { mutableStateOf("NSE") }
    var streamToken by remember { mutableStateOf("") }
    var chartCandles by remember { mutableStateOf<List<MarketCandle>>(emptyList()) }
    val smcChartData = remember(chartCandles) { SmcChartData.fromCandles(chartCandles) }
    var chartStatus by remember { mutableStateOf("5-minute historical candles load karein.") }
    var researchReport by remember { mutableStateOf("5-minute historical candles se research report banayein.") }
    var localResearchReport by remember { mutableStateOf("Delta OHLC candles load karke on-device analysis run karein.") }
    var multiTimeframeReport by remember { mutableStateOf("5m + 15m + 1h aur SMC confluence check karein.") }
    var apiStatus by remember { mutableStateOf("Abhi check nahi hua") }
    var engineEnabled by remember { mutableStateOf(false) }
    val tradingPrefs = remember { context.getSharedPreferences("trader_aashu_modes", android.content.Context.MODE_PRIVATE) }
    var tradingMode by remember { mutableStateOf(tradingPrefs.getString("mode", "MANUAL") ?: "MANUAL") }
    var portfolio by remember { mutableStateOf("Portfolio dekhne ke liye Refresh dabayein.") }
    var virtualFunds by remember { mutableStateOf(QuantumApi.paperCashBalance()) }
    var customFunds by remember { mutableStateOf("") }
    var fundsMessage by remember { mutableStateOf("Phone-local ₹10,000 paper account · Real deposit nahi.") }
    var paperSymbol by remember { mutableStateOf("BTCUSD") }
    var paperSide by remember { mutableStateOf("BUY") }
    var paperQuantity by remember { mutableStateOf("0.001") }
    var paperPrice by remember { mutableStateOf("") }
    var orderReport by remember { mutableStateOf("Paper order execute karne se pehle current price enter karein.") }
    var killSwitchOn by remember { mutableStateOf(QuantumApi.killSwitchEnabled() == "ON") }
    var tradeHistoryReport by remember { mutableStateOf("Trade history load karne ke liye Refresh Account dabayein.") }
    var positions by remember { mutableStateOf<List<PaperPosition>>(emptyList()) }
    var positionsLoaded by remember { mutableStateOf(false) }
    var positionsLoadFailed by remember { mutableStateOf(false) }
    val priceInputs = remember { mutableStateMapOf<String, String>() }
    var pnlReport by remember { mutableStateOf("Open positions ka current price enter karke total P&L dekhein.") }
    var candleJson by remember { mutableStateOf("") }
    var researchResult by remember { mutableStateOf("Candle data enter karke analysis start karein.") }
    var chartData by remember { mutableStateOf<SmcChartData?>(null) }
    var busy by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        val result = withContext(Dispatchers.IO) { QuantumApi.deltaCandles(deltaSymbol, "5m") }
        chartCandles = result.first
        chartStatus = result.second
        deltaTickerReport = withContext(Dispatchers.IO) { QuantumApi.deltaTicker(deltaSymbol) }
    }

    LaunchedEffect(tab) {
        if (tab == "PORTFOLIO") {
            busy = true
            try {
                val account = withContext(Dispatchers.IO) {
                    val loadedPositions = QuantumApi.openPositions()
                    listOf(
                        QuantumApi.portfolio(),
                        QuantumApi.paperCashBalance().toString(),
                        QuantumApi.tradeHistory(),
                        QuantumApi.killSwitchEnabled(),
                        loadedPositions?.let { "OK" } ?: "FAILED"
                    ) to loadedPositions
                }
                portfolio = account.first[0]
                virtualFunds = account.first[1].toDoubleOrNull() ?: virtualFunds
                tradeHistoryReport = account.first[2]
                killSwitchOn = account.first[3] == "ON"
                positionsLoadFailed = account.first[4] == "FAILED"
                positionsLoaded = !positionsLoadFailed
                positions = account.second ?: emptyList()
                priceInputs.clear()
                pnlReport = if (positionsLoadFailed) {
                    "Account data load nahi hua. Dobara Refresh karein; total P&L available nahi hai."
                } else {
                    "Har open position ka current price enter karke total P&L dekhein."
                }
            } finally {
                busy = false
            }
        }
    }

    MaterialTheme(colorScheme = ProfessionalColors) {
        Surface(modifier = Modifier.fillMaxSize(), color = Navy) {
            Column(
                modifier = Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing).verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 18.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Image(
                        painter = painterResource(id = R.drawable.trader_aashu_logo),
                        contentDescription = "TRADER AASHU personal logo",
                        modifier = Modifier.size(54.dp)
                    )
                    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text("TRADER AASHU", color = Ink, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                        Text("AASHU QUANTUM OS", color = Cyan, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                        Text("PROFESSIONAL MARKET INTELLIGENCE", color = Muted, fontSize = 10.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(5.dp), modifier = Modifier.fillMaxWidth()) {
                    listOf("HOME" to "Home", "RESEARCH" to "Research", "PORTFOLIO" to "Account", "SETUP" to "Setup").forEach { (key, label) ->
                        if (tab == key) {
                            Button(onClick = { tab = key }, modifier = Modifier.weight(1f), enabled = !busy, contentPadding = PaddingValues(horizontal = 3.dp, vertical = 9.dp)) { Text(label, fontSize = 11.sp, maxLines = 1, softWrap = false) }
                        } else {
                            OutlinedButton(onClick = { tab = key }, modifier = Modifier.weight(1f), enabled = !busy, contentPadding = PaddingValues(horizontal = 3.dp, vertical = 9.dp)) { Text(label, fontSize = 11.sp, maxLines = 1, softWrap = false) }
                        }
                    }
                }

                when (tab) {
                    "SETUP" -> {
                        Text("Delta Exchange Connection", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Public market data ke liye API key, PIN, TOTP ya Static IP ki zaroorat nahi.", color = Muted, fontSize = 12.sp)
                        Button(enabled = !busy, onClick = {
                            busy = true
                            scope.launch {
                                deltaStatus = withContext(Dispatchers.IO) { QuantumApi.deltaStatus() }
                                deltaTickerReport = withContext(Dispatchers.IO) { QuantumApi.deltaTicker(deltaSymbol) }
                                busy = false
                            }
                        }, modifier = Modifier.fillMaxWidth()) { Text(if (busy) "Checking..." else "Check Delta Exchange") }
                        InfoCard("DELTA EXCHANGE INDIA", deltaStatus, "Public read-only market data. API credentials save nahi hote aur koi live order place nahi hoga.")
                        Text("Market: Delta Exchange India · Product: $deltaSymbol", color = Ink, fontSize = 13.sp)
                        Text("Safety: shuruat mein sirf verified public data aur Paper Trading use karein.", color = Muted, fontSize = 11.sp)
                        androidx.compose.material3.HorizontalDivider()
                        Text("Trading App Watch", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Selected trading app open hone par AASHU ek research reminder bhejega.", color = Muted, fontSize = 13.sp)
                        OutlinedTextField(
                            value = targetPackage,
                            onValueChange = { targetPackage = it },
                            modifier = Modifier.fillMaxWidth(),
                            singleLine = true,
                            label = { Text("Trading app package name") },
                            placeholder = { Text("Example: com.example.trading") }
                        )
                        Button(onClick = {
                            context.getSharedPreferences(TradingAppWatchService.PREFS, android.content.Context.MODE_PRIVATE)
                                .edit().putString(TradingAppWatchService.KEY_TARGET_PACKAGE, targetPackage.trim()).apply()
                            setupStatus = if (targetPackage.isBlank()) "Watch OFF hai. Package name blank hai." else "Package save ho gaya. Ab neeche Accessibility Service ON karein."
                        }, modifier = Modifier.fillMaxWidth()) { Text("Save Trading App") }
                        OutlinedButton(onClick = { context.startActivity(android.content.Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }, modifier = Modifier.fillMaxWidth()) {
                            Text("Open Android Accessibility Settings")
                        }
                        InfoCard("Status", "Opt-in Watch", setupStatus + " Ye service sirf foreground app ka package name dekhti hai; screen text ya screenshot read nahi karti.")
                        Text("Note: Android mein is feature ko aapko khud ON karna hoga. Ye sirf reminder deta hai; screenshot capture ya trade automatically nahi karta.", color = Muted, fontSize = 12.sp)
                    }
                    "HOME" -> {
                        Text("Welcome, Trader 👋", color = Ink, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                        Text("Aaj ka market research aur aapka paper account", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                                Text("TRADING MODE", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    if (tradingMode == "MANUAL") {
                                        Button(onClick = { tradingMode = "MANUAL"; tradingPrefs.edit().putString("mode", "MANUAL").apply() }, modifier = Modifier.weight(1f)) { Text("Manual") }
                                    } else {
                                        OutlinedButton(onClick = { tradingMode = "MANUAL"; tradingPrefs.edit().putString("mode", "MANUAL").apply() }, modifier = Modifier.weight(1f)) { Text("Manual") }
                                    }
                                    if (tradingMode == "AUTO") {
                                        Button(onClick = { tradingMode = "AUTO"; tradingPrefs.edit().putString("mode", "AUTO").apply() }, modifier = Modifier.weight(1f)) { Text("Auto") }
                                    } else {
                                        OutlinedButton(onClick = { tradingMode = "AUTO"; tradingPrefs.edit().putString("mode", "AUTO").apply() }, modifier = Modifier.weight(1f)) { Text("Auto") }
                                    }
                                }
                                Text(
                                    if (tradingMode == "MANUAL") "MANUAL · Local technical report dekhein; BUY/SELL ka decision aap khud confirm karein."
                                    else "AUTO · Mode selection save hai, lekin automatic execution abhi LOCKED hai. Pehle paper engine, risk checks aur account connection validate honge.",
                                    color = Ink, fontSize = 12.sp
                                )
                                Text(
                                    if (tradingMode == "MANUAL") "Live order automatically place nahi hoga."
                                    else "Auto Trading default OFF · Daily loss limit · Per-trade risk cap · Stop-Loss · Emergency Stop required.",
                                    color = Muted, fontSize = 11.sp
                                )
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(20.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("MARKET CHART · $deltaSymbol", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text(deltaTickerReport, color = Ink, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                Text(chartStatus, color = Muted, fontSize = 11.sp)
                                if (smcChartData != null) SmcChart(smcChartData) else CandlestickChart(chartCandles)
                                OutlinedButton(
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            val result = withContext(Dispatchers.IO) { QuantumApi.deltaCandles(deltaSymbol, "5m") }
                                            chartCandles = result.first
                                            chartStatus = result.second
                                            deltaTickerReport = withContext(Dispatchers.IO) { QuantumApi.deltaTicker(deltaSymbol) }
                                            busy = false
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text(if (busy) "Refreshing..." else "Refresh 5m Chart") }
                                Text("Historical public candles · chart is not a tick-by-tick live feed.", color = Muted, fontSize = 10.sp)
                                OutlinedButton(
                                    onClick = { tab = "RESEARCH" },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("Open Market Research") }
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(20.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("LOCAL TECHNICAL RESEARCH", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text(if (engineEnabled) "Research mode ON" else "Research mode OFF", color = Ink, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                                Text(
                                    if (engineEnabled) "Ye sirf mode preference hai; automatic live scanning abhi active nahi hai."
                                    else "Local technical report run karne ke liye Research screen open karein.",
                                    color = Muted, fontSize = 12.sp
                                )
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    Button(
                                        onClick = { engineEnabled = true },
                                        enabled = !busy && !engineEnabled,
                                        modifier = Modifier.weight(1f).height(42.dp),
                                        shape = RoundedCornerShape(12.dp)
                                    ) { Text("Start") }
                                    OutlinedButton(
                                        onClick = { engineEnabled = false },
                                        enabled = !busy && engineEnabled,
                                        modifier = Modifier.weight(1f).height(42.dp),
                                        shape = RoundedCornerShape(12.dp)
                                    ) { Text("Stop") }
                                }
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(20.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("PAPER ACCOUNT", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("₹" + "%,.2f".format(virtualFunds), color = Ink, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                                Text("Phone mein saved virtual funds · Real deposit nahi", color = Muted, fontSize = 12.sp)
                                OutlinedButton(
                                    onClick = { tab = "PORTFOLIO" },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("View Portfolio & P&L") }
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            OutlinedButton(onClick = { tab = "SETUP" }, modifier = Modifier.weight(1f), enabled = !busy) {
                                Text("Delta Exchange")
                            }
                            OutlinedButton(
                                onClick = {
                                    busy = true
                                    scope.launch {
                                        apiStatus = withContext(Dispatchers.IO) { QuantumApi.health() }
                                        busy = false
                                    }
                                },
                                modifier = Modifier.weight(1f),
                                enabled = !busy
                            ) { Text("Check App Status") }
                        }
                        Text("DELTA EXCHANGE · PUBLIC CRYPTO MARKET DATA · PAPER ONLY", color = Muted, fontSize = 11.sp)
                    }
                    "RESEARCH" -> {
                        Text("Market Research", color = Ink, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("Delta Exchange public historical OHLC data · On-device analysis.", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("MARKET", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                OutlinedTextField(
                                    value = deltaSymbol,
                                    onValueChange = { deltaSymbol = it.uppercase().filter { ch -> ch.isLetterOrDigit() || ch == '-' }.take(40) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Delta product symbol") },
                                    placeholder = { Text("BTCUSD") }
                                )
                                Text("LIVE MARKET PRICE", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    Button(enabled = !busy && deltaSymbol.isNotBlank(), onClick = {
                                        busy = true
                                        scope.launch {
                                            deltaTickerReport = withContext(Dispatchers.IO) { QuantumApi.deltaTicker(deltaSymbol) }
                                            busy = false
                                        }
                                    }, modifier = Modifier.weight(1f)) { Text("Refresh Price") }
                                    OutlinedButton(enabled = !busy, onClick = {
                                        busy = true
                                        scope.launch {
                                            deltaStatus = withContext(Dispatchers.IO) { QuantumApi.deltaStatus() }
                                            busy = false
                                        }
                                    }, modifier = Modifier.weight(1f)) { Text("Status") }
                                }
                                Text(deltaTickerReport, color = Ink, fontSize = 13.sp)
                                OutlinedButton(enabled = !busy && deltaSymbol.isNotBlank(), onClick = {
                                    busy = true
                                    scope.launch {
                                        val result = withContext(Dispatchers.IO) { QuantumApi.deltaCandles(deltaSymbol, "5m") }
                                        chartCandles = result.first
                                        chartStatus = result.second
                                        busy = false
                                    }
                                }, modifier = Modifier.fillMaxWidth()) { Text("Load 5m Candlestick Chart") }
                                Text(chartStatus, color = Muted, fontSize = 12.sp)
                                CandlestickChart(chartCandles)
                                Text("Delta Exchange public historical OHLC candles · Live orders disabled", color = Muted, fontSize = 11.sp)
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("ON-DEVICE TECHNICAL RESEARCH", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("EMA20 / EMA50 · RSI14 · ATR14 · Support / Resistance", color = Ink, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
                                Button(
                                    enabled = !busy && chartCandles.size >= 60,
                                    onClick = {
                                        localResearchReport = LocalMarketResearch.analyze(deltaSymbol, "5m", chartCandles)
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text("Run Local Research") }
                                Text(localResearchReport, color = Ink, fontSize = 12.sp)
                                Text("On-device indicators: EMA20/50/200, RSI, MACD, ATR, Bollinger, VWAP (jab volume mile), BOS/CHOCH/FVG aur historical levels. Research is descriptive; no guaranteed trade.", color = Muted, fontSize = 11.sp)
                                OutlinedButton(
                                    enabled = !busy && chartCandles.size >= 60,
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            try {
                                                val higher = withContext(Dispatchers.IO) {
                                                    val mid = QuantumApi.deltaCandles(deltaSymbol, "15m")
                                                    val high = QuantumApi.deltaCandles(deltaSymbol, "1h")
                                                    mid to high
                                                }
                                                val reports = listOf(
                                                    "5m" to LocalMarketResearch.analyze(deltaSymbol, "5m", chartCandles),
                                                    "15m" to LocalMarketResearch.analyze(deltaSymbol, "15m", higher.first.first),
                                                    "1h" to LocalMarketResearch.analyze(deltaSymbol, "1h", higher.second.first)
                                                )
                                                val decisions = reports.map { (tf, report) ->
                                                    val decision = report.lineSequence().firstOrNull { it.startsWith("Decision:") } ?: "Decision: WAIT"
                                                    "$tf · ${decision.removePrefix("Decision: ")}"
                                                }
                                                val valid = reports.all { it.second.startsWith("LOCAL QUANT RESEARCH") }
                                                multiTimeframeReport = if (!valid) "WAIT · Multi-timeframe data incomplete.\n" + reports.map { it.first + ": " + it.second.lineSequence().first() }.joinToString("\n")
                                                    else "MULTI-TIMEFRAME CONFLUENCE\n" + decisions.joinToString("\n") + "\n\nAgreement is context only; a mismatch means WAIT. No automatic order."
                                            } finally { busy = false }
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "Checking timeframes..." else "Run 5m / 15m / 1h Confluence") }
                                Text(multiTimeframeReport, color = Ink, fontSize = 12.sp)
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("CROSS-ASSET CORRELATION", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("Phone-local Pearson correlation · 1D candles", color = Ink, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                OutlinedTextField(
                                    value = correlationSymbols,
                                    onValueChange = { correlationSymbols = it.uppercase().filter { ch -> ch.isLetterOrDigit() || ch == ',' || ch == '-' }.take(120) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Symbols (comma separated)") },
                                    placeholder = { Text("BTCUSD,ETHUSD,SOLUSD") }
                                )
                                Button(
                                    enabled = !busy && correlationSymbols.split(",").map { it.trim() }.filter { it.isNotBlank() }.distinct().size in 2..5,
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            try {
                                                val symbols = correlationSymbols.split(",").map { it.trim().uppercase() }.filter { it.isNotBlank() }.distinct().take(5)
                                                val series = withContext(Dispatchers.IO) {
                                                    symbols.associateWith { symbol -> QuantumApi.deltaCandles(symbol, "1d").first }
                                                }
                                                deltaCorrelationReport = CorrelationResearch.report(series)
                                            } finally { busy = false }
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "Analyzing..." else "Analyze Correlation") }
                                Text(deltaCorrelationReport, color = Ink, fontSize = 12.sp)
                                Text("Historical correlation only; minimum 30 daily candles per market. Not a prediction.", color = Muted, fontSize = 11.sp)
                            }
                        }
Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("PORTFOLIO COVARIANCE & EXPOSURE", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("Phone-local daily covariance and weighted portfolio volatility", color = Ink, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                OutlinedTextField(
                                    value = covarianceWeights,
                                    onValueChange = { covarianceWeights = it.filter { ch -> ch.isDigit() || ch == ',' || ch == '.' || ch == '-' }.take(100) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Weights for symbols above; total 1.00") },
                                    placeholder = { Text("0.50,0.30,0.20") }
                                )
                                Button(
                                    enabled = !busy && correlationSymbols.split(",").map { it.trim() }.filter { it.isNotBlank() }.distinct().size in 2..5,
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            try {
                                                val symbols = correlationSymbols.split(",").map { it.trim().uppercase() }.filter { it.isNotBlank() }.distinct().take(5)
                                                val weights = covarianceWeights.split(",").mapNotNull { it.trim().toDoubleOrNull() }
                                                val series = withContext(Dispatchers.IO) {
                                                    symbols.associateWith { symbol -> QuantumApi.deltaCandles(symbol, "1d").first }
                                                }
                                                covarianceReport = PortfolioRiskResearch.report(series, weights)
                                            } finally { busy = false }
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "Calculating..." else "Analyze Portfolio Risk") }
                                Text(covarianceReport, color = Ink, fontSize = 12.sp)
                                Text("Historical volatility estimate, not a forecast. Uses symbols and order entered above.", color = Muted, fontSize = 11.sp)
                            }
                        }
                        Text(
                            "Data unavailable hone, timeframe mismatch ya incomplete SMC structure par WAIT show hoga. Ye research hai, guaranteed signal nahi.",
                            color = Muted, fontSize = 12.sp
                        )
                    }
                    else -> {
                        Text("My Paper Account", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("Yahan sirf virtual balance aur paper trades dikhte hain.", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("VIRTUAL FUNDS", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("₹" + "%.2f".format(virtualFunds), color = Ink, fontSize = 28.sp, fontWeight = FontWeight.Bold)
                                Text("Paper Trading ke liye virtual balance", color = Muted, fontSize = 12.sp)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    listOf(500, 1000, 5000).forEach { amount ->
                                        OutlinedButton(
                                            onClick = {
                                                fundsMessage = QuantumApi.addPaperFunds(amount.toDouble())
                                                virtualFunds = QuantumApi.paperCashBalance()
                                            },
                                            modifier = Modifier.weight(1f),
                                            enabled = !busy
                                        ) { Text("+₹$amount") }
                                    }
                                }
                                OutlinedTextField(
                                    value = customFunds,
                                    onValueChange = { customFunds = it.filter { ch -> ch.isDigit() || ch == '.' }.take(10) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Custom amount (₹)") },
                                    placeholder = { Text("Example: 2500") }
                                )
                                Button(
                                    onClick = {
                                        val amount = customFunds.toDoubleOrNull()
                                        if (amount != null && amount.isFinite() && amount > 0.0 && amount <= 10000000.0) {
                                            fundsMessage = QuantumApi.addPaperFunds(amount)
                                            virtualFunds = QuantumApi.paperCashBalance()
                                            customFunds = ""
                                        } else {
                                            fundsMessage = "Valid amount ₹1 se ₹1,00,00,000 ke beech enter karein."
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("Add Virtual Funds") }
                                Text(fundsMessage, color = Muted, fontSize = 11.sp)
                                Text("Phone-local ledger · ₹10,000 initial cash · 0.05% simulated fee per side · broker/server se alag.", color = Muted, fontSize = 11.sp)
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                                Text("LOCAL PAPER ORDER", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                OutlinedTextField(
                                    value = paperSymbol,
                                    onValueChange = { paperSymbol = it.uppercase().filter { ch -> ch.isLetterOrDigit() || ch == '-' }.take(40) },
                                    modifier = Modifier.fillMaxWidth(), singleLine = true,
                                    label = { Text("Symbol") }
                                )
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    if (paperSide == "BUY") Button(onClick = { paperSide = "BUY" }, modifier = Modifier.weight(1f)) { Text("BUY") }
                                    else OutlinedButton(onClick = { paperSide = "BUY" }, modifier = Modifier.weight(1f)) { Text("BUY") }
                                    if (paperSide == "SELL") Button(onClick = { paperSide = "SELL" }, modifier = Modifier.weight(1f)) { Text("SELL") }
                                    else OutlinedButton(onClick = { paperSide = "SELL" }, modifier = Modifier.weight(1f)) { Text("SELL") }
                                }
                                OutlinedTextField(
                                    value = paperQuantity,
                                    onValueChange = { paperQuantity = it.filter { ch -> ch.isDigit() || ch == '.' }.take(20) },
                                    modifier = Modifier.fillMaxWidth(), singleLine = true,
                                    label = { Text("Quantity") }
                                )
                                OutlinedTextField(
                                    value = paperPrice,
                                    onValueChange = { paperPrice = it.filter { ch -> ch.isDigit() || ch == '.' }.take(20) },
                                    modifier = Modifier.fillMaxWidth(), singleLine = true,
                                    label = { Text("Execution price (₹, converted manually)") }
                                )
                                Button(
                                    enabled = !busy && paperSymbol.length >= 2 && paperQuantity.toDoubleOrNull()?.let { it > 0.0 } == true && paperPrice.toDoubleOrNull()?.let { it > 0.0 } == true,
                                    onClick = {
                                        busy = true
                                        val qty = paperQuantity.toDoubleOrNull() ?: 0.0
                                        val price = paperPrice.toDoubleOrNull() ?: 0.0
                                        scope.launch {
                                            orderReport = withContext(Dispatchers.IO) { QuantumApi.paperOrder(paperSymbol, paperSide, qty, price) }
                                            portfolio = withContext(Dispatchers.IO) { QuantumApi.portfolio() }
                                            positions = withContext(Dispatchers.IO) { QuantumApi.openPositions() } ?: emptyList()
                                            positionsLoaded = true
                                            positionsLoadFailed = false
                                            virtualFunds = QuantumApi.paperCashBalance()
                                            tradeHistoryReport = withContext(Dispatchers.IO) { QuantumApi.tradeHistory() }
                                            busy = false
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "Processing..." else "Execute Paper $paperSide") }
                                Text(orderReport, color = Ink, fontSize = 12.sp)
                                OutlinedButton(
                                    onClick = {
                                        val requestedState = !killSwitchOn
                                        orderReport = QuantumApi.setKillSwitch(requestedState)
                                        killSwitchOn = QuantumApi.killSwitchEnabled() == "ON"
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (killSwitchOn) "Resume Paper Trading" else "Emergency Stop · Pause Paper Trading") }
                                Text("Kill switch: ${if (killSwitchOn) "ON · Orders blocked" else "OFF"}", color = if (killSwitchOn) Color(0xFFD9485F) else Muted, fontSize = 11.sp)
                                Text("Simulation only: INR notional, 0.05% assumed fee per side. Delta quote currency is NOT auto-converted; enter an INR-converted reference price. No leverage, contract multiplier, funding or slippage model. No live order.", color = Muted, fontSize = 10.sp)
                            }
                        }
                        InfoCard("PAPER ACCOUNT", "Phone-local Portfolio", portfolio)
                        Button(
                            enabled = !busy,
                            onClick = {
                                busy = true
                                scope.launch {
                                    val refreshedPortfolio = withContext(Dispatchers.IO) { QuantumApi.portfolio() }
                                    val refreshedPositions = withContext(Dispatchers.IO) { QuantumApi.openPositions() }
                                    portfolio = refreshedPortfolio
                                    virtualFunds = QuantumApi.paperCashBalance()
                                    tradeHistoryReport = withContext(Dispatchers.IO) { QuantumApi.tradeHistory() }
                                    killSwitchOn = QuantumApi.killSwitchEnabled() == "ON"
                                    positionsLoadFailed = refreshedPositions == null
                                    positionsLoaded = refreshedPositions != null
                                    positions = refreshedPositions ?: emptyList()
                                    priceInputs.clear()
                                    pnlReport = if (refreshedPositions == null) {
                                        "Account data load nahi hua. Dobara Refresh karein; total P&L available nahi hai."
                                    } else {
                                        "Har open position ka current price enter karke total P&L dekhein."
                                    }
                                    busy = false
                                }
                            },
                            modifier = Modifier.fillMaxWidth()
                        ) { Text(if (busy) "Loading..." else "Refresh Account") }
                        Text("Total P&L dekhne ke liye har open position ka current price enter karein.", color = Muted, fontSize = 13.sp)
                        if (!positionsLoaded) {
                            Text(
                                if (positionsLoadFailed) "Account load nahi hua. Ise empty account na samjhein; connection check karke Refresh karein."
                                else "Open positions load karne ke liye Account Refresh dabayein.",
                                color = if (positionsLoadFailed) Color(0xFFFFB86B) else Muted,
                                fontSize = 12.sp
                            )
                        } else if (positions.isEmpty()) {
                            Text("Abhi koi open paper position nahi hai. Closed trades ka P&L upar dikh raha hai.", color = Muted, fontSize = 12.sp)
                        } else {
                            positions.forEach { position ->
                                OutlinedTextField(
                                    value = priceInputs[position.symbol] ?: "",
                                    onValueChange = { priceInputs[position.symbol] = it },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("${position.symbol} · Qty ${position.quantity} · Avg ₹%.2f".format(position.averageCost)) },
                                    placeholder = { Text("Current price ₹ mein enter karein") }
                                )
                            }
                        }
                        Button(
                            enabled = !busy && positions.isNotEmpty() && positions.all { position ->
                                priceInputs[position.symbol]?.toDoubleOrNull()?.let { it.isFinite() && it > 0.0 } == true
                            },
                            onClick = {
                                busy = true
                                scope.launch {
                                    val marks = positions.associate { it.symbol to (priceInputs[it.symbol]?.toDoubleOrNull() ?: 0.0) }
                                    pnlReport = withContext(Dispatchers.IO) { QuantumApi.valuation(marks) }
                                    busy = false
                                }
                            },
                            modifier = Modifier.fillMaxWidth()
                        ) { Text(if (busy) "Calculating P&L..." else "View Total P&L") }
                        PnlSummaryCard(pnlReport)
                        InfoCard("TRADE HISTORY", "Recent Paper Trades", tradeHistoryReport)
                    }
                }
                Spacer(Modifier.height(8.dp))
                Text("For education only · No profit guarantee · Live orders are disabled",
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
            Text(value, color = Ink, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
            Text(detail, color = Muted, fontSize = 12.sp)
        }
    }
}

@Composable
private fun PnlSummaryCard(report: String) {
    fun amount(label: String): Double? = Regex(Regex.escape(label) + ": ₹(-?[0-9]+(?:\\.[0-9]+)?)").find(report)?.groupValues?.getOrNull(1)?.toDoubleOrNull()
    val total = amount("कुल P&L")
    val open = amount("खुले ट्रेड का P&L")
    val closed = amount("बंद ट्रेड का P&L")
    val green = Color(0xFF16865D)
    val red = Color(0xFFD9485F)
    val color = when { total == null -> Ink; total > 0.0 -> green; total < 0.0 -> red; else -> Ink }
    Card(modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(20.dp), colors = CardDefaults.cardColors(containerColor = Panel)) {
        Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Text("Total Profit / Loss", color = Cyan, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Text(total?.let { (if (it > 0) "+" else "") + "₹" + "%.2f".format(it) } ?: "—", color = color, fontSize = 32.sp, fontWeight = FontWeight.Bold)
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                PnlValue("Open P&L", open, Modifier.weight(1f), green, red)
                PnlValue("Closed P&L", closed, Modifier.weight(1f), green, red)
            }
            Text(report.ifBlank { "Current prices enter karke total P&L dekhein." }, color = Muted, fontSize = 11.sp)
        }
    }
}

@Composable
private fun PnlValue(label: String, value: Double?, modifier: Modifier, green: Color, red: Color) {
    val color = when { value == null -> Muted; value > 0.0 -> green; value < 0.0 -> red; else -> Ink }
    Column(modifier = modifier) {
        Text(label, color = Muted, fontSize = 11.sp)
        Text(value?.let { (if (it > 0) "+" else "") + "₹" + "%.2f".format(it) } ?: "—", color = color, fontSize = 17.sp, fontWeight = FontWeight.Bold)
    }
}


@Composable
private fun CandlestickChart(candles: List<MarketCandle>) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = Color.White)
    ) {
        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("MARKET CHART · 5 MIN", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Canvas(modifier = Modifier.fillMaxWidth().height(220.dp)) {
                val leftPad = 8.dp.toPx()
                val rightPad = 8.dp.toPx()
                val topPad = 10.dp.toPx()
                val bottomPad = 10.dp.toPx()
                val plotWidth = size.width - leftPad - rightPad
                val plotHeight = size.height - topPad - bottomPad
                val gridColor = Color(0xFFE8EEF5)
                for (i in 0..4) {
                    val y = topPad + plotHeight * i / 4f
                    drawLine(gridColor, Offset(leftPad, y), Offset(size.width - rightPad, y), strokeWidth = 1.dp.toPx())
                }
                for (i in 0..6) {
                    val x = leftPad + plotWidth * i / 6f
                    drawLine(gridColor, Offset(x, topPad), Offset(x, size.height - bottomPad), strokeWidth = 1.dp.toPx())
                }
                if (candles.isNotEmpty()) {
                    val highest = candles.maxOf { it.high }
                    val lowest = candles.minOf { it.low }
                    val spread = (highest - lowest).takeIf { it > 0.0 } ?: (highest * 0.01).coerceAtLeast(1.0)
                    fun y(price: Double): Float = topPad + ((highest - price) / spread).toFloat() * plotHeight
                    val slot = plotWidth / candles.size
                    val bodyWidth = (slot * 0.62f).coerceAtMost(12.dp.toPx()).coerceAtLeast(2.dp.toPx())
                    candles.forEachIndexed { index, candle ->
                        val x = leftPad + slot * index + slot / 2f
                        val rising = candle.close >= candle.open
                        val candleColor = if (rising) Color(0xFF15966B) else Color(0xFFD9485F)
                        drawLine(candleColor, Offset(x, y(candle.high)), Offset(x, y(candle.low)), strokeWidth = 1.5.dp.toPx())
                        val bodyTop = minOf(y(candle.open), y(candle.close))
                        val bodyBottom = maxOf(y(candle.open), y(candle.close))
                        val bodyHeight = (bodyBottom - bodyTop).coerceAtLeast(2.dp.toPx())
                        drawRect(
                            color = candleColor,
                            topLeft = Offset(x - bodyWidth / 2f, bodyTop),
                            size = androidx.compose.ui.geometry.Size(bodyWidth, bodyHeight)
                        )
                    }
                }
            }
            if (candles.isEmpty()) {
                Text("Internet connection check karein aur Refresh dabayein. Market data phone se direct Delta Exchange se aata hai; Termux server required nahi.", color = Muted, fontSize = 11.sp)
            } else {
                Text("Delta Exchange historical OHLC · ${candles.size} candles · Not real-time", color = Muted, fontSize = 10.sp)
            }
        }
    }
}
