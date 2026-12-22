const byId = (id) => document.getElementById(id);
const healthDot = byId("health-dot");
const healthLabel = byId("health-label");
const fileInput = byId("csv-file");
const analyzeButton = byId("analyze-btn");
let selectedCandles = null;

async function api(path, options = {}) {
  const response = await fetch(path, { cache: "no-store", ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || body.error || `HTTP ${response.status}`);
  return body;
}

async function loadOverview() {
  try {
    const health = await api("/api/v1/health");
    healthDot.classList.add("online");
    healthLabel.textContent = health.status === "ok" ? "API ONLINE · PAPER ONLY" : "API STATUS UNKNOWN";
    byId("engine-status").textContent = health.status === "ok" ? "AVAILABLE" : "UNKNOWN";
  } catch (error) {
    healthLabel.textContent = "API OFFLINE";
    byId("engine-status").textContent = "OFFLINE";
  }
  try {
    const catalog = await api("/api/v1/markets");
    byId("feed-status").textContent = catalog.live_data_available ? "CONNECTED" : "NOT CONNECTED";
    byId("feed-note").textContent = catalog.coverage_status || "Status unavailable";
    const list = byId("market-list");
    list.replaceChildren();
    for (const market of catalog.markets || []) {
      const chip = document.createElement("span");
      chip.className = "market-chip";
      chip.textContent = market;
      list.append(chip);
    }
  } catch (error) {
    byId("feed-note").textContent = "API unavailable";
  }
}

function parseCsv(text) {
  const rows = text.replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  if (rows.length < 2) throw new Error("CSV में header और candle rows जरूरी हैं।");
  const headers = rows[0].split(",").map((x) => x.trim().toLowerCase());
  const required = ["timestamp", "open", "high", "low", "close"];
  for (const name of required) if (!headers.includes(name)) throw new Error(`CSV में '${name}' column नहीं मिला।`);
  const index = Object.fromEntries(headers.map((name, i) => [name, i]));
  const candles = rows.slice(1).filter((line) => line.trim()).map((line, rowIndex) => {
    const cells = line.split(",").map((x) => x.trim());
    const candle = { timestamp: cells[index.timestamp] };
    for (const key of ["open", "high", "low", "close", "volume"]) {
      if (index[key] !== undefined && cells[index[key]] !== "") candle[key] = Number(cells[index[key]]);
    }
    if (!candle.timestamp || ["open", "high", "low", "close"].some((key) => !Number.isFinite(candle[key]))) {
      throw new Error(`CSV row ${rowIndex + 2} में timestamp या numeric OHLC value गलत है।`);
    }
    return candle;
  });
  if (candles.length < 55) throw new Error(`कम-से-कम 55 candles चाहिए; मिलीं ${candles.length}।`);
  return candles;
}

fileInput.addEventListener("change", async () => {
  selectedCandles = null;
  analyzeButton.disabled = true;
  const file = fileInput.files && fileInput.files[0];
  if (!file) return;
  if (file.size > 1000000) {
    byId("action-status").textContent = "CSV file 1 MB से छोटी होनी चाहिए।";
    return;
  }
  try {
    selectedCandles = parseCsv(await file.text());
    byId("file-meta").textContent = `${file.name} · ${selectedCandles.length} candles · Unverified upload`;
    byId("action-status").textContent = "File तैयार है। Research चलाया जा सकता है।";
    analyzeButton.disabled = false;
  } catch (error) {
    byId("file-meta").textContent = "CSV पढ़ने में समस्या";
    byId("action-status").textContent = error.message;
  }
});

analyzeButton.addEventListener("click", async () => {
  if (!selectedCandles) return;
  analyzeButton.disabled = true;
  byId("action-status").textContent = "Research council analysis कर रही है…";
  byId("report-tag").textContent = "RUNNING";
  try {
    const result = await api("/api/v1/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: "dashboard-csv-upload", candles: selectedCandles })
    });
    byId("report-empty").hidden = true;
    const output = byId("report-output");
    output.hidden = false;
    output.textContent = JSON.stringify(result.report, null, 2);
    byId("report-tag").textContent = result.report.pipeline_status || "COMPLETE";
    byId("action-status").textContent = "Research report तैयार है। यह live-verified data नहीं है।";
  } catch (error) {
    byId("report-tag").textContent = "ERROR";
    byId("action-status").textContent = `Analysis failed: ${error.message}`;
  } finally {
    analyzeButton.disabled = false;
  }
});

loadOverview();

const money = (value) => new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 2
}).format(Number(value) || 0);

function renderPaperPortfolio(portfolio) {
  paperKillSwitchEnabled = Boolean(portfolio.kill_switch);
  killSwitchButton.textContent = paperKillSwitchEnabled ? "Disable paper kill switch" : "Enable paper kill switch";
  killSwitchButton.setAttribute("aria-pressed", String(paperKillSwitchEnabled));
  byId("paper-cash").textContent = money(portfolio.cash);
  byId("paper-pnl").textContent = money(portfolio.realized_pnl_after_fees);
  byId("paper-fees").textContent = money(portfolio.fees_paid);
  const complete = portfolio.complete === true;
  byId("paper-unrealized").textContent = complete ? money(portfolio.unrealized_pnl) : "—";
  byId("paper-total-pnl").textContent = complete ? money(portfolio.total_pnl_after_fees) : "—";
  const positions = byId("paper-positions");
  positions.replaceChildren();
  if (!portfolio.positions.length) {
    positions.textContent = "अभी कोई open position नहीं है।";
  } else {
    for (const position of portfolio.positions) {
      const item = document.createElement("p");
      item.textContent = `${position.symbol} · Qty ${position.quantity} · Avg cost ${money(position.average_cost)}`;
      positions.append(item);
    }
  }
  const trades = byId("paper-trades");
  trades.replaceChildren();
  if (!portfolio.trades.length) {
    trades.textContent = "अभी कोई simulated trade नहीं है।";
  } else {
    for (const trade of portfolio.trades) {
      const item = document.createElement("p");
      item.textContent = `${trade.created_at} · ${trade.side} ${trade.quantity} ${trade.symbol} @ ${money(trade.fill_price)} · Fee ${money(trade.fee)} · ${trade.mode}`;
      trades.append(item);
    }
  }
}

async function refreshPaperPortfolio() {
  try {
    const portfolio = await api("/api/v1/paper/portfolio/live-valuation");
    renderPaperPortfolio(portfolio);
    if (portfolio.complete !== true && portfolio.positions.length) {
      byId("paper-status").textContent = `Live valuation incomplete: ${portfolio.missing_symbols.join(", ")} — P&L hidden until verified marks arrive.`;
    }
  } catch (error) {
    byId("paper-status").textContent = `Portfolio load failed: ${error.message}`;
  }
}

byId("paper-order-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("button[type=submit]");
  button.disabled = true;
  byId("paper-status").textContent = "Paper risk checks चल रहे हैं…";
  const payload = {
    request_id: (globalThis.crypto && crypto.randomUUID) ? crypto.randomUUID() : `paper-${Date.now()}-${Math.random().toString(16).slice(2)}`,
    symbol: byId("paper-symbol").value.trim(),
    side: byId("paper-side").value,
    quantity: Number(byId("paper-quantity").value),
    reference_price: Number(byId("paper-price").value),
    stop_price: Number(byId("paper-stop").value)
  };
  try {
    const result = await api("/api/v1/paper/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    byId("paper-status").textContent = result.executed
      ? "Paper order simulated. कोई live order नहीं भेजा गया।"
      : `Order rejected: ${result.reason || "risk check"}`;
    await refreshPaperPortfolio();
  } catch (error) {
    byId("paper-status").textContent = `Paper order failed: ${error.message}`;
  } finally {
    button.disabled = false;
  }
});

refreshPaperPortfolio();


const killSwitchButton = byId("kill-switch-btn");
let paperKillSwitchEnabled = false;
killSwitchButton.addEventListener("click", async () => {
  const next = !paperKillSwitchEnabled;
  killSwitchButton.disabled = true;
  byId("paper-status").textContent = next ? "Kill switch enable हो रहा है…" : "Kill switch disable हो रहा है…";
  try {
    const result = await api("/api/v1/paper/kill-switch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: next })
    });
    paperKillSwitchEnabled = result.kill_switch;
    killSwitchButton.textContent = paperKillSwitchEnabled ? "Disable paper kill switch" : "Enable paper kill switch";
    killSwitchButton.setAttribute("aria-pressed", String(paperKillSwitchEnabled));
    byId("paper-status").textContent = paperKillSwitchEnabled
      ? "KILL SWITCH ON: सभी नए paper orders block हैं।"
      : "Kill switch OFF: paper risk checks के बाद orders allow होंगे।";
  } catch (error) {
    byId("paper-status").textContent = `Kill switch update failed: ${error.message}`;
  } finally {
    killSwitchButton.disabled = false;
  }
});


byId("valuation-btn").addEventListener("click", async () => {
  const button = byId("valuation-btn");
  button.disabled = true;
  const output = byId("valuation-output");
  try {
    const prices = JSON.parse(byId("valuation-prices").value);
    if (!prices || Array.isArray(prices) || typeof prices !== "object") {
      throw new Error("Prices को JSON object में लिखें, जैसे {\"DEMO\": 110}");
    }
    const report = await api("/api/v1/paper/valuation", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prices })
    });
    output.textContent = JSON.stringify(report, null, 2);
  } catch (error) {
    output.textContent = `Valuation failed: ${error.message}`;
  } finally {
    button.disabled = false;
  }
});
