import pytest

from aashu_quantum.risk.covariance import assess_portfolio_covariance


def test_covariance_identical_assets_and_weighted_volatility():
    prices = {"AAA": [100, 110, 99, 108.9], "BBB": [50, 55, 49.5, 54.45]}
    result = assess_portfolio_covariance(prices, {"AAA": 0.5, "BBB": 0.5})
    assert result["status"] == "OK"
    assert result["correlation"]["AAA"]["BBB"] == pytest.approx(1.0)
    assert result["portfolio_volatility_per_period"] > 0
    assert result["gross_weight_fraction"] == pytest.approx(1.0)
    assert result["live_verified"] is False
    assert result["live_orders_enabled"] is False


def test_negative_weights_are_supported_for_long_short_portfolio():
    prices = {"AAA": [100, 110, 99, 108.9], "BBB": [100, 90, 99, 89.1]}
    result = assess_portfolio_covariance(prices, {"AAA": 0.5, "BBB": 0.5})
    assert result["correlation"]["AAA"]["BBB"] == pytest.approx(-1.0)
    assert result["portfolio_volatility_per_period"] == pytest.approx(0.0, abs=1e-12)


def test_covariance_reports_gross_and_net_signed_exposure():
    prices = {"AAA": [100, 101, 102], "BBB": [100, 99, 98]}
    result = assess_portfolio_covariance(prices, {"AAA": 0.7, "BBB": -0.3})
    assert result["gross_weight_fraction"] == pytest.approx(1.0)
    assert result["net_weight_fraction"] == pytest.approx(0.4)


@pytest.mark.parametrize("prices,weights", [
    ({"AAA": [1, 2, 3]}, {"AAA": 1}),
    ({"AAA": [1, 2, 3], "BBB": [1, 2]}, {"AAA": 0.5, "BBB": 0.5}),
    ({"AAA": [1, 2, 3], "BBB": [1, 2, 3]}, {"AAA": 0.5}),
    ({"AAA": [1, 2, float("nan")], "BBB": [1, 2, 3]}, {"AAA": 0.5, "BBB": 0.5}),
    ({"AAA": [1, 2, 3], "BBB": [1, 2, 3]}, {"AAA": float("inf"), "BBB": 0.5}),
])
def test_covariance_rejects_invalid_or_misaligned_inputs(prices, weights):
    with pytest.raises(ValueError):
        assess_portfolio_covariance(prices, weights)
