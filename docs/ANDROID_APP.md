# Android App Foundation

## Implemented scope

The native Android client is a Kotlin + Jetpack Compose foundation. It currently provides:
- Hindi-first mobile dashboard shell.
- Explicit PAPER ONLY status.
- Manual health check against the local Python API.
- Read-only paper portfolio snapshot with kill-switch state.
- Persistent paper kill-switch ON/OFF control through the local API.
- Recent paper trade journal display from the CSV export endpoint.
- Market coverage panel that clearly reports pending provider integration and no live data.
- JSON OHLC candle submission to the existing research API and display of its research report.
- Native candlestick chart with bounded historical BOS, CHOCH and FVG event markers returned by the causal SMC research engine.
- EMA20/EMA50 overlays and separate RSI14/ATR14 panels calculated from the submitted OHLC candles using the same SMA-seeded EMA and Wilder smoothing conventions as the Python indicators.
- Clear disconnected state when the API is not running.
- No broker credentials, live order endpoint, or real-money execution.

## Build

Requirements: JDK 17, Android SDK platform 35, build-tools 35.0.0, and Gradle 8.9.

From the repository root:

```sh
gradle testDebugUnitTest
gradle assembleDebug
```

GitHub Actions runs these commands and uploads a debug APK artifact when successful.

## Local API

Research requests must contain a `candles` array matching the Python API OHLC schema; the research council requires sufficient candle history (55 or more candles). Client-provided candles remain unverified.

The app currently targets `http://127.0.0.1:8000`. Start the Python API on the same Android device before using the connection buttons. Android cleartext HTTP is enabled only because this is a local development scaffold; it must be replaced with authenticated TLS before remote deployment.

## Known limitations

- The app does not start Termux or the Python API.
- Research currently accepts pasted JSON candles only; a native CSV importer is not yet implemented. The chart includes 30/60/120-candle view selectors and horizontal drag-to-pan, and pinch-to-zoom; it does not yet support timeframe aggregation.
- The chart displays up to 120 submitted candles with selectable 30/60/120-candle windows, horizontal drag navigation, and pinch-to-zoom within the supplied history. It does not resample candles into 1m/5m/15m or other timeframes. FVG dots indicate event occurrence, not measured gap zones.
- Paper kill-switch and trade-history views are integrated; order entry remains intentionally out of scope for this Android foundation.
- The local API address is currently fixed in `QuantumApi.kt`.
- This foundation is not a production trading app.
- A successful GitHub build verifies compilation and unit tests, not installation or runtime behavior on a physical device.

## Opt-in trading app foreground reminder

The Android client includes an optional `TradingAppWatchService` accessibility service.
When the user explicitly enables it in Android Accessibility Settings and saves one
target app package name in the Setup tab, it observes only
`TYPE_WINDOW_STATE_CHANGED` events and compares the foreground package name.
It does not retrieve window content, read chart text, capture screenshots, tap controls,
or place orders. A matching app launch posts a notification that opens the AASHU
Research tab. Notification permission is requested on Android 13 and newer.

This is intentionally a reminder-only first milestone. Automatic screen understanding
is not implemented: Android requires a separate user-approved screen-capture session
(MediaProjection), and the user must explicitly share/capture chart data before AI
analysis. The target package name is currently entered manually; an installed-app
picker is a future improvement. Accessibility access is optional and can be disabled
at any time in Android Settings.
