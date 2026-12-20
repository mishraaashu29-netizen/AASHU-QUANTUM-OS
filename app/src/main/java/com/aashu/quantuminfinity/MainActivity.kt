package com.aashu.quantuminfinity

import android.os.Bundle
import android.Manifest
import android.content.pm.PackageManager
import android.provider.Settings
import androidx.compose.ui.platform.LocalContext
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.Canvas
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
    var setupStatus by remember { mutableStateOf("चुने हुए trading app का package name सेव करें।") }
    var angelApiKey by remember { mutableStateOf("") }
    var angelClientCode by remember { mutableStateOf("") }
    var angelPin by remember { mutableStateOf("") }
    var angelTotp by remember { mutableStateOf("") }
    var angelLocalIp by remember { mutableStateOf("") }
    var angelPublicIp by remember { mutableStateOf("") }
    var angelMac by remember { mutableStateOf("") }
    var angelStatus by remember { mutableStateOf("स्थिति जाँचने के लिए Refresh दबाएँ।") }
    var streamExchange by remember { mutableStateOf("NSE") }
    var streamToken by remember { mutableStateOf("") }
    var streamReport by remember { mutableStateOf("Angel One से Connect होने के बाद verified instrument token डालें।") }
    var chartCandles by remember { mutableStateOf<List<MarketCandle>>(emptyList()) }
    var chartStatus by remember { mutableStateOf("5-minute historical candles लोड करें।") }
    var streamActive by remember { mutableStateOf(false) }
    var researchReport by remember { mutableStateOf("5-minute historical candles से research report तैयार करें।") }
    var multiTimeframeReport by remember { mutableStateOf("5m + 15m + 1h और SMC confluence जाँचें।") }
    var apiStatus by remember { mutableStateOf("अभी जाँच नहीं हुई") }
    var engineEnabled by remember { mutableStateOf(false) }
    var portfolio by remember { mutableStateOf("Portfolio देखने के लिए Refresh दबाएँ।") }
    val fundsPrefs = remember { context.getSharedPreferences("aashu_virtual_funds", android.content.Context.MODE_PRIVATE) }
    var virtualFunds by remember { mutableStateOf(fundsPrefs.getLong("balance_paise", 100000L) / 100.0) }
    var customFunds by remember { mutableStateOf("") }
    var fundsMessage by remember { mutableStateOf("यह अलग local virtual balance है; broker या server balance नहीं।") }
    var positions by remember { mutableStateOf<List<PaperPosition>>(emptyList()) }
    var positionsLoaded by remember { mutableStateOf(false) }
    var positionsLoadFailed by remember { mutableStateOf(false) }
    val priceInputs = remember { mutableStateMapOf<String, String>() }
    var pnlReport by remember { mutableStateOf("खुली positions का current price डालकर कुल P&L देखें।") }
    var candleJson by remember { mutableStateOf("") }
    var researchResult by remember { mutableStateOf("कैंडल डेटा डालकर जाँच शुरू करें।") }
    var chartData by remember { mutableStateOf<SmcChartData?>(null) }
    var busy by remember { mutableStateOf(false) }

    LaunchedEffect(streamActive, tab) {
        while (streamActive && tab == "RESEARCH") {
            delay(2000)
            val latest = withContext(Dispatchers.IO) { QuantumApi.angelOneStreamLatest() }
            streamReport = latest
        }
    }

    MaterialTheme(colorScheme = ProfessionalColors) {
        Surface(modifier = Modifier.fillMaxSize(), color = Navy) {
            Column(
                modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Text("AASHU QUANTUM INFINITY", color = Ink, fontSize = 25.sp, fontWeight = FontWeight.Bold)
                Text("PROFESSIONAL MARKET INTELLIGENCE", color = Cyan, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    listOf("HOME" to "होम", "RESEARCH" to "जाँच", "PORTFOLIO" to "खाता", "SETUP" to "सेटअप").forEach { (key, label) ->
                        if (tab == key) {
                            Button(onClick = { tab = key }, modifier = Modifier.weight(1f), enabled = !busy) { Text(label) }
                        } else {
                            OutlinedButton(onClick = { tab = key }, modifier = Modifier.weight(1f), enabled = !busy) { Text(label) }
                        }
                    }
                }

                when (tab) {
                    "SETUP" -> {
                        Text("Angel One Connection", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("SmartAPI credentials केवल request के समय भेजे जाते हैं; ऐप उन्हें save नहीं करता।", color = Muted, fontSize = 12.sp)
                        OutlinedTextField(value = angelApiKey, onValueChange = { angelApiKey = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("SmartAPI API Key") })
                        OutlinedTextField(value = angelClientCode, onValueChange = { angelClientCode = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("Angel One Client Code") })
                        OutlinedTextField(value = angelPin, onValueChange = { angelPin = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, visualTransformation = PasswordVisualTransformation(), label = { Text("Angel One PIN") })
                        OutlinedTextField(value = angelTotp, onValueChange = { angelTotp = it.filter { ch -> ch.isDigit() }.take(6) }, modifier = Modifier.fillMaxWidth(), singleLine = true, visualTransformation = PasswordVisualTransformation(), label = { Text("Authenticator TOTP (6 digits)") })
                        OutlinedTextField(value = angelLocalIp, onValueChange = { angelLocalIp = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("API device local IP") })
                        OutlinedTextField(value = angelPublicIp, onValueChange = { angelPublicIp = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("API device public IP") })
                        OutlinedTextField(value = angelMac, onValueChange = { angelMac = it }, modifier = Modifier.fillMaxWidth(), singleLine = true, label = { Text("API device MAC address") })
                        Button(onClick = {
                            busy = true
                            scope.launch {
                                angelStatus = withContext(Dispatchers.IO) { QuantumApi.angelOneConnect(angelApiKey.trim(), angelClientCode.trim(), angelPin, angelTotp, angelLocalIp.trim(), angelPublicIp.trim(), angelMac.trim()) }
                                angelApiKey = ""; angelPin = ""; angelTotp = ""
                                busy = false
                            }
                        }, enabled = !busy && angelApiKey.isNotBlank() && angelClientCode.isNotBlank() && angelPin.isNotBlank() && angelTotp.length == 6 && angelLocalIp.isNotBlank() && angelPublicIp.isNotBlank() && angelMac.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text(if (busy) "Connecting..." else "Connect Angel One") }
                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedButton(onClick = { busy = true; scope.launch { angelStatus = withContext(Dispatchers.IO) { QuantumApi.angelOneStatus() }; busy = false } }, enabled = !busy, modifier = Modifier.weight(1f)) { Text("Status") }
                            OutlinedButton(onClick = { busy = true; scope.launch { angelStatus = withContext(Dispatchers.IO) { QuantumApi.angelOneDisconnect() }; busy = false } }, enabled = !busy, modifier = Modifier.weight(1f)) { Text("Disconnect") }
                        }
                        InfoCard("ANGEL ONE SMARTAPI", angelStatus, "पहले चरण में केवल read-only quotes. कोई broker order place नहीं होगा। Session Python API restart होने पर समाप्त हो जाएगा।")
                        Text("सुरक्षा: PIN, TOTP और API key GitHub या किसी chat में साझा न करें।", color = Muted, fontSize = 11.sp)
                        androidx.compose.material3.HorizontalDivider()
                        Text("Trading App Watch", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("जब चुना हुआ trading app खुलेगा, AASHU एक research reminder भेजेगा।", color = Muted, fontSize = 13.sp)
                        OutlinedTextField(
                            value = targetPackage,
                            onValueChange = { targetPackage = it },
                            modifier = Modifier.fillMaxWidth(),
                            singleLine = true,
                            label = { Text("Trading app package name") },
                            placeholder = { Text("उदाहरण: com.example.trading") }
                        )
                        Button(onClick = {
                            context.getSharedPreferences(TradingAppWatchService.PREFS, android.content.Context.MODE_PRIVATE)
                                .edit().putString(TradingAppWatchService.KEY_TARGET_PACKAGE, targetPackage.trim()).apply()
                            setupStatus = if (targetPackage.isBlank()) "Watch बंद है। Package name खाली है।" else "Package सेव हो गया। अब नीचे Accessibility Service चालू करें।"
                        }, modifier = Modifier.fillMaxWidth()) { Text("Trading App सेव करें") }
                        OutlinedButton(onClick = { context.startActivity(android.content.Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }, modifier = Modifier.fillMaxWidth()) {
                            Text("Android Accessibility Settings खोलें")
                        }
                        InfoCard("स्थिति", "Opt-in Watch", setupStatus + " यह सेवा केवल foreground app का package name देखती है; screen text या screenshot नहीं पढ़ती।")
                        Text("ध्यान दें: Android में इस सुविधा को स्वयं ON करना होगा। यह reminder देता है; अपने आप screenshot capture या trade नहीं करता।", color = Muted, fontSize = 12.sp)
                    }
                    "HOME" -> {
                        Text("नमस्ते, ट्रेडर 👋", color = Ink, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                        Text("आज का मार्केट रिसर्च और आपका पेपर अकाउंट", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(20.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("MARKET CHART", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("चार्ट डेटा की प्रतीक्षा है", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                                Text("Angel One का verified feed जुड़ने पर असली कीमत और candles दिखेंगी। अभी chart panel खाली नहीं रहेगा; live data आने तक सुरक्षित placeholder दिखेगा।", color = Muted, fontSize = 12.sp)
                                CandlestickChart(emptyList())
                                OutlinedButton(
                                    onClick = { tab = "RESEARCH" },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("मार्केट रिसर्च खोलें") }
                            }
                        }
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(20.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("AI MARKET ANALYSIS", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text(if (engineEnabled) "Research mode चालू" else "Research mode बंद", color = Ink, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                                Text(
                                    if (engineEnabled) "यह mode preference है; automatic live scanning अभी सक्रिय नहीं है।"
                                    else "AI रिपोर्ट चलाने के लिए Research स्क्रीन खोलें।",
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
                                Text("फोन में सेव virtual funds · वास्तविक जमा नहीं", color = Muted, fontSize = 12.sp)
                                OutlinedButton(
                                    onClick = { tab = "PORTFOLIO" },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("Portfolio और P&L देखें") }
                            }
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            OutlinedButton(onClick = { tab = "SETUP" }, modifier = Modifier.weight(1f), enabled = !busy) {
                                Text("Angel One Connect")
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
                            ) { Text("API स्थिति जाँचें") }
                        }
                        Text("NIFTY · BANK NIFTY · STOCKS · CRYPTO · GOLD · FOREX", color = Muted, fontSize = 11.sp)
                    }
                    "RESEARCH" -> {
                        Text("AI मार्केट रिसर्च", color = Ink, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("Angel One से verified market candles लेकर analysis करें।", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("MARKET", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                OutlinedTextField(
                                    value = streamExchange,
                                    onValueChange = { streamExchange = it.uppercase().filter { ch -> ch.isLetter() }.take(3) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Exchange (NSE / NFO / BSE / MCX)") }
                                )
                                OutlinedTextField(
                                    value = streamToken,
                                    onValueChange = { streamToken = it.filter { ch -> ch.isDigit() }.take(20) },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("Instrument Token") },
                                    placeholder = { Text("Angel One instrument master से verify करें") }
                                )
                                Text("LIVE MARKET PRICE", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    Button(
                                        enabled = !busy && streamToken.isNotBlank(),
                                        onClick = {
                                            busy = true
                                            scope.launch {
                                                streamReport = withContext(Dispatchers.IO) {
                                                    QuantumApi.angelOneStreamStart(streamExchange, streamToken)
                                                }
                                                streamActive = streamReport.startsWith("Stream:") && !streamReport.contains("UNKNOWN")
                                                busy = false
                                            }
                                        },
                                        modifier = Modifier.weight(1f)
                                    ) { Text("Start") }
                                    OutlinedButton(
                                        enabled = !busy,
                                        onClick = {
                                            busy = true
                                            scope.launch {
                                                streamReport = withContext(Dispatchers.IO) { QuantumApi.angelOneStreamLatest() }
                                                busy = false
                                            }
                                        },
                                        modifier = Modifier.weight(1f)
                                    ) { Text("Refresh") }
                                    OutlinedButton(
                                        enabled = !busy,
                                        onClick = {
                                            busy = true
                                            scope.launch {
                                                streamReport = withContext(Dispatchers.IO) { QuantumApi.angelOneStreamStop() }
                                                streamActive = false
                                                busy = false
                                            }
                                        },
                                        modifier = Modifier.weight(1f)
                                    ) { Text("Stop") }
                                }
                                Text(streamReport, color = Ink, fontSize = 13.sp)
                                OutlinedButton(
                                    enabled = !busy && streamToken.isNotBlank(),
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            val result = withContext(Dispatchers.IO) { QuantumApi.angelOneCandles(streamExchange, streamToken, "5m") }
                                            chartCandles = result.first
                                            chartStatus = result.second
                                            busy = false
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text("5m Candlestick Chart लोड करें") }
                                Text(chartStatus, color = Muted, fontSize = 12.sp)
                                CandlestickChart(chartCandles)
                                Button(
                                    enabled = !busy && streamToken.isNotBlank(),
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            researchReport = withContext(Dispatchers.IO) {
                                                QuantumApi.angelOneResearch(streamExchange, streamToken, "5m")
                                            }
                                            busy = false
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "Analysis चल रहा है..." else "5 मिनट का AI Analysis") }
                                Text(researchReport, color = Ink, fontSize = 13.sp)
                                OutlinedButton(
                                    enabled = !busy && streamToken.isNotBlank(),
                                    onClick = {
                                        busy = true
                                        scope.launch {
                                            multiTimeframeReport = withContext(Dispatchers.IO) {
                                                QuantumApi.angelOneMultiTimeframeResearch(streamExchange, streamToken)
                                            }
                                            busy = false
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text("Multi-Timeframe + SMC Analysis") }
                                Text(multiTimeframeReport, color = Ink, fontSize = 13.sp)
                            }
                        }
                        Text(
                            "डेटा उपलब्ध न होने, timeframe में मतभेद होने या SMC structure अधूरा होने पर WAIT दिखेगा। यह research है, guaranteed signal नहीं।",
                            color = Muted, fontSize = 12.sp
                        )
                    }
                    else -> {
                        Text("मेरा Paper Account", color = Ink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text("यह केवल virtual balance और paper trades दिखाता है।", color = Muted, fontSize = 13.sp)
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(18.dp),
                            colors = CardDefaults.cardColors(containerColor = Panel)
                        ) {
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                Text("VIRTUAL FUNDS", color = Cyan, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                                Text("₹" + "%.2f".format(virtualFunds), color = Ink, fontSize = 28.sp, fontWeight = FontWeight.Bold)
                                Text("Paper Trading के लिए virtual balance", color = Muted, fontSize = 12.sp)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    listOf(500, 1000, 5000).forEach { amount ->
                                        OutlinedButton(
                                            onClick = {
                                                virtualFunds += amount
                                                fundsPrefs.edit().putLong("balance_paise", (virtualFunds * 100).toLong()).apply()
                                                fundsMessage = "₹$amount virtual funds जोड़े गए।"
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
                                    placeholder = { Text("जैसे 2500") }
                                )
                                Button(
                                    onClick = {
                                        val amount = customFunds.toDoubleOrNull()
                                        if (amount != null && amount.isFinite() && amount > 0.0 && amount <= 10000000.0) {
                                            virtualFunds += amount
                                            fundsPrefs.edit().putLong("balance_paise", (virtualFunds * 100).toLong()).apply()
                                            fundsMessage = "₹" + "%.2f".format(amount) + " virtual funds जोड़े गए।"
                                            customFunds = ""
                                        } else {
                                            fundsMessage = "₹1 से ₹1,00,00,000 तक सही amount डालें।"
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth(),
                                    enabled = !busy
                                ) { Text("Add Virtual Funds") }
                                Text(fundsMessage, color = Muted, fontSize = 11.sp)
                                Text("नोट: यह केवल इस फोन में सेव होने वाला demo balance है। यह वास्तविक जमा नहीं है और backend Paper Account के balance को नहीं बदलता।", color = Muted, fontSize = 11.sp)
                            }
                        }
                        InfoCard("PAPER ACCOUNT", "Virtual Portfolio", portfolio)
                        Button(
                            enabled = !busy,
                            onClick = {
                                busy = true
                                scope.launch {
                                    val refreshedPortfolio = withContext(Dispatchers.IO) { QuantumApi.portfolio() }
                                    val refreshedPositions = withContext(Dispatchers.IO) { QuantumApi.openPositions() }
                                    portfolio = refreshedPortfolio
                                    positionsLoadFailed = refreshedPositions == null
                                    positionsLoaded = refreshedPositions != null
                                    positions = refreshedPositions ?: emptyList()
                                    priceInputs.clear()
                                    pnlReport = if (refreshedPositions == null) {
                                        "Account data load नहीं हुआ। दोबारा Refresh करें; total P&L उपलब्ध नहीं है।"
                                    } else {
                                        "हर खुली position का current price डालकर कुल P&L देखें।"
                                    }
                                    busy = false
                                }
                            },
                            modifier = Modifier.fillMaxWidth()
                        ) { Text(if (busy) "लोड हो रहा है..." else "Account Refresh करें") }
                        Text("कुल P&L देखने के लिए हर खुली position का current price डालें।", color = Muted, fontSize = 13.sp)
                        if (!positionsLoaded) {
                            Text(
                                if (positionsLoadFailed) "Account load नहीं हुआ। इसे खाली खाता न समझें; connection जाँचकर फिर Refresh करें।"
                                else "खुली positions लोड करने के लिए Account Refresh दबाएँ।",
                                color = if (positionsLoadFailed) Color(0xFFFFB86B) else Muted,
                                fontSize = 12.sp
                            )
                        } else if (positions.isEmpty()) {
                            Text("अभी कोई खुली paper position नहीं है। बंद ट्रेड का P&L ऊपर दिख रहा है।", color = Muted, fontSize = 12.sp)
                        } else {
                            positions.forEach { position ->
                                OutlinedTextField(
                                    value = priceInputs[position.symbol] ?: "",
                                    onValueChange = { priceInputs[position.symbol] = it },
                                    modifier = Modifier.fillMaxWidth(),
                                    singleLine = true,
                                    label = { Text("${position.symbol} · Qty ${position.quantity} · Avg ₹%.2f".format(position.averageCost)) },
                                    placeholder = { Text("Current price ₹ में डालें") }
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
                        ) { Text(if (busy) "P&L निकाल रहे हैं..." else "कुल P&L देखें") }
                        PnlSummaryCard(pnlReport)
                    }
                }
                Spacer(Modifier.height(8.dp))
                Text("शैक्षिक उपयोग · कोई मुनाफ़े की गारंटी नहीं · Live orders बंद हैं",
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
            Text("कुल मुनाफ़ा / नुकसान", color = Cyan, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Text(total?.let { (if (it > 0) "+" else "") + "₹" + "%.2f".format(it) } ?: "—", color = color, fontSize = 32.sp, fontWeight = FontWeight.Bold)
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                PnlValue("खुला P&L", open, Modifier.weight(1f), green, red)
                PnlValue("बंद P&L", closed, Modifier.weight(1f), green, red)
            }
            Text(report.ifBlank { "Current prices डालकर कुल P&L देखें।" }, color = Muted, fontSize = 11.sp)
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
                Text("अभी candles उपलब्ध नहीं हैं। Angel One connect करके Research में instrument token डालें और 5m Candlestick Chart लोड करें।", color = Muted, fontSize = 11.sp)
            } else {
                Text("Angel One historical OHLC · ${candles.size} candles · Real-time नहीं", color = Muted, fontSize = 10.sp)
            }
        }
    }
}
