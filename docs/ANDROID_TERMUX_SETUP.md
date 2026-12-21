# Android + Termux backend setup

TRADER AASHU's Android client calls `http://localhost:8000`. The Python API must therefore run on the **same Android device** (for example, in Termux). A GitHub Actions build does not start this local API.

## One-time Termux setup

Open Termux and run:

```sh
pkg update -y
pkg install -y python git curl
cd ~/storage/downloads/AASHU-QUANTUM-OS
git fetch origin
git checkout feature/trader-aashu-manual-auto-modes
git pull --ff-only origin feature/trader-aashu-manual-auto-modes
python -m pip install --upgrade pip
python -m pip install -e .
```

If the repository is in a different folder, change the `cd` path to that folder.

## Start the local API

From the repository root:

```sh
python -m aashu_quantum.api.server
```

Keep this Termux session running. The API binds to loopback only (127.0.0.1:8000); it is not exposed to the local network.

## Verify the API

Open a second Termux session and run:

```sh
curl -sS http://127.0.0.1:8000/api/v1/health
```

Expected response includes `"status":"ok"`, `"mode":"PAPER_ONLY"` and `"live_orders_enabled":false`.

Then open TRADER AASHU on the same device and use **Check API Status**. If the API is stopped, the app cannot load market data or portfolio API results.

## Important limitations

- Delta integration currently reads public market data only; no authenticated Delta orders are sent.
- Android chart candles are historical 5-minute OHLC data, not a tick-by-tick streaming chart.
- Paper account and virtual funds are not a real broker balance.
- Do not paste broker passwords, PINs, TOTP seeds, API secrets or recovery codes into chat or source files.
- Keep live order execution disabled. A passing CI build is not proof of safe live trading or profitable signals.
