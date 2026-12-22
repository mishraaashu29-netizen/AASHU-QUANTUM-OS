from aashu_quantum.research.crypto_strategy import analyze_crypto_symbol


def candles(count=100):
    rows = []
    price = 100.0
    for index in range(count):
        price *= 1.001
        rows.append({
            "timestamp": f"2026-01-01T00:{index % 60:02d}:00Z",
            "open": price * 0.999, "high": price * 1.002,
            "low": price * 0.998, "close": price,
            "volume": 100.0 + index,
        })
    return rows


def test_btc_and_eth_research_are_independently_parameterized():
    btc = analyze_crypto_symbol("BTCUSD", candles(), timeframe="5m")
    eth = analyze_crypto_symbol("ETHUSD", candles(), timeframe="5m")
    assert btc["symbol"] == "BTCUSD"
    assert eth["symbol"] == "ETHUSD"
    assert btc["ema_fast"] != eth["ema_fast"]
    assert btc["ema_slow"] != eth["ema_slow"]
    assert btc["paper_order_created"] is False
    assert eth["paper_order_created"] is False


def test_insufficient_history_fails_closed_to_wait():
    report = analyze_crypto_symbol("BTCUSD", candles(20), timeframe="1m")
    assert report["decision"] == "WAIT"
    assert report["data_quality"] == "INSUFFICIENT_HISTORY"
    assert report["paper_order_created"] is False


def test_invalid_ohlc_is_rejected():
    rows = candles()
    rows[-1]["high"] = rows[-1]["low"] - 1
    try:
        analyze_crypto_symbol("ETHUSD", rows, timeframe="15m")
    except ValueError as exc:
        assert "invalid OHLC" in str(exc)
    else:
        raise AssertionError("invalid OHLC must be rejected")


def test_unknown_symbol_and_timeframe_fail_closed():
    for symbol, timeframe in (("DOGEUSD", "1m"), ("BTCUSD", "7m")):
        try:
            analyze_crypto_symbol(symbol, candles(), timeframe=timeframe)
        except ValueError:
            pass
        else:
            raise AssertionError("unsupported symbol/timeframe must be rejected")
