import pytest
from aashu_quantum.risk.correlation import analyze_correlation


def test_pearson_positive_and_negative():
    result = analyze_correlation({"BTC":[100,101,102,103,104,105],
                                  "ETH":[50,50.5,51,51.5,52,52.5],
                                  "GOLD":[100,95,91.2,88.464,86.69472,85.8277728]}, windows=(5,))
    m = result["windows"]["5"]["pearson"]
    assert m["BTC"]["ETH"] == pytest.approx(1.0)
    assert m["BTC"]["GOLD"] == pytest.approx(-1.0, abs=1e-3)
    assert result["live_orders_enabled"] is False


def test_spearman_rank_correlation():
    result = analyze_correlation({"A":[1,2,3,4,5,6], "B":[1,4,9,16,25,36]}, windows=(5,))
    assert result["windows"]["5"]["spearman"]["A"]["B"] == pytest.approx(1.0)


def test_insufficient_history_is_not_fabricated():
    result = analyze_correlation({"A":[1,2,3], "B":[3,2,1]}, windows=(7,))
    assert result["windows"]["7"]["status"] == "INSUFFICIENT_HISTORY"
    assert result["windows"]["7"]["pearson"] is None


def test_rejects_unaligned_or_invalid_prices():
    with pytest.raises(ValueError):
        analyze_correlation({"A":[1,2,3], "B":[1,2]})
    with pytest.raises(ValueError):
        analyze_correlation({"A":[1,2,3], "B":[1,0,3]})


def test_hourly_windows_require_24_returns_per_day():
    result = analyze_correlation({"A":list(range(1,49)), "B":list(range(2,50))},
                                 windows=(2,), periods_per_day=24)
    assert result["windows"]["2"]["required_returns"] == 48
    assert result["windows"]["2"]["status"] == "INSUFFICIENT_HISTORY"
