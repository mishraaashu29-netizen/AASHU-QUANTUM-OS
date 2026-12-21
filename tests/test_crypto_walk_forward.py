import pytest

from aashu_quantum.research.crypto_walk_forward import run_crypto_walk_forward


def rising_candles(count=100):
    rows = []
    price = 100.0
    for index in range(count):
        price += 0.12 + (index % 5) * 0.015
        rows.append({
            "timestamp": f"2026-01-{1 + index // 24:02d}T{index % 24:02d}:00:00+00:00",
            "open": price - 0.04,
            "high": price + 0.25,
            "low": price - 0.25,
            "close": price,
            "volume": 100.0 + (index % 9),
        })
    return rows


def test_crypto_walk_forward_is_out_of_sample_and_paper_safe():
    result = run_crypto_walk_forward(
        "BTCUSD", rising_candles(), timeframe="5m",
        train_size=60, test_size=20, fee_rate=0.001, slippage_rate=0.001,
    )
    assert result["symbol"] == "BTCUSD"
    assert result["timeframe"] == "5m"
    assert result["fold_count"] == 2
    assert result["total_fees"] >= 0
    assert result["live_verified"] is False
    assert result["live_orders_enabled"] is False
    assert result["paper_orders_created"] is False
    assert result["strategy_validation_status"] == "RESEARCH_ONLY_NOT_PROFITABILITY_VERIFIED"


def test_crypto_walk_forward_uses_distinct_btc_and_eth_profiles():
    btc = run_crypto_walk_forward(
        "BTCUSD", rising_candles(), timeframe="15m", train_size=60, test_size=20,
    )
    eth = run_crypto_walk_forward(
        "ETHUSD", rising_candles(), timeframe="15m", train_size=60, test_size=20,
    )
    assert btc["strategy_profile"] != eth["strategy_profile"]
    assert btc["market_family"] != eth["market_family"]


def test_crypto_walk_forward_rejects_short_training_and_unknown_timeframe():
    with pytest.raises(ValueError, match="at least"):
        run_crypto_walk_forward(
            "BTCUSD", rising_candles(), timeframe="1m",
            train_size=56, test_size=10,
        )
    with pytest.raises(ValueError, match="timeframe"):
        run_crypto_walk_forward(
            "ETHUSD", rising_candles(), timeframe="7m",
            train_size=60, test_size=10,
        )
