from aashu_quantum.research.crypto_multi_timeframe import SOURCE_BY_TARGET
from aashu_quantum.research.crypto_profiles import CRYPTO_TIMEFRAMES
from aashu_quantum.data.resample import SUPPORTED_INTERVALS


def test_every_requested_crypto_timeframe_has_a_supported_source():
    assert tuple(SOURCE_BY_TARGET) == CRYPTO_TIMEFRAMES
    for target, (source, aggregate_seconds) in SOURCE_BY_TARGET.items():
        assert source in {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h"}
        if aggregate_seconds is not None:
            assert aggregate_seconds in SUPPORTED_INTERVALS


def test_non_native_intervals_are_aggregated_from_divisible_source():
    assert SOURCE_BY_TARGET["2m"] == ("1m", 120)
    assert SOURCE_BY_TARGET["4m"] == ("1m", 240)
    assert SOURCE_BY_TARGET["3h"] == ("1h", 10800)
