from aashu_quantum.research.crypto_profiles import (
    CRYPTO_RESEARCH_PROFILES, CRYPTO_TIMEFRAMES, get_crypto_profile,
)


def test_btc_and_eth_have_independent_profiles():
    btc = get_crypto_profile("BTCUSD")
    eth = get_crypto_profile("ETHUSD")
    assert btc.symbol == "BTCUSD"
    assert eth.symbol == "ETHUSD"
    assert btc.market_family == "BITCOIN"
    assert eth.market_family == "ETHEREUM"
    assert btc is not eth
    assert btc.trend_fast_ema != eth.trend_fast_ema
    assert btc.trend_slow_ema != eth.trend_slow_ema
    assert btc.volume_baseline_period != eth.volume_baseline_period


def test_crypto_timeframe_registry_contains_requested_intervals():
    assert CRYPTO_TIMEFRAMES == (
        "1m", "2m", "3m", "4m", "5m",
        "15m", "30m", "1h", "2h", "3h", "4h",
    )


def test_unknown_crypto_symbol_fails_closed():
    try:
        get_crypto_profile("DOGEUSD")
    except ValueError as exc:
        assert "Unsupported crypto research symbol" in str(exc)
    else:
        raise AssertionError("unknown symbols must not inherit another profile")