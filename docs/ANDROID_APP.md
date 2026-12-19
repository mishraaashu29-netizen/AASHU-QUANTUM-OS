# Android App Foundation

## Implemented scope

The native Android client is a Kotlin + Jetpack Compose foundation. It currently provides:
- Hindi-first mobile dashboard shell.
- Explicit PAPER ONLY status.
- Manual health check against the local Python API.
- Read-only paper portfolio snapshot.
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

The app currently targets `http://127.0.0.1:8000`. Start the Python API on the same Android device before using the connection buttons. Android cleartext HTTP is enabled only because this is a local development scaffold; it must be replaced with authenticated TLS before remote deployment.

## Known limitations

- The app does not start Termux or the Python API.
- The app does not yet render research reports, SMC charts, valuation, kill-switch controls, or trade history.
- The local API address is currently fixed in `QuantumApi.kt`.
- This foundation is not a production trading app.
- A successful GitHub build is required before an APK can be called build-verified.
