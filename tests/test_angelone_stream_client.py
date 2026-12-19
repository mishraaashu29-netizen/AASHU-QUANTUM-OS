import pytest

from aashu_quantum.data.angelone_stream_client import (
    AngelOneLTPStream,
    AngelOneStreamError,
)


def test_stream_validates_supported_numeric_subscriptions():
    clean = AngelOneLTPStream.validate_subscriptions({"NSE": ["26000"], "NFO": ["99926009"]})
    assert clean == {"NSE": ["26000"], "NFO": ["99926009"]}


@pytest.mark.parametrize("subscriptions", [
    None, {}, {"UNKNOWN": ["1"]}, {"NSE": []}, {"NSE": ["SBIN-EQ"]},
    {"NSE": ["1"] * 1001},
])
def test_stream_rejects_invalid_subscriptions(subscriptions):
    with pytest.raises(AngelOneStreamError):
        AngelOneLTPStream.validate_subscriptions(subscriptions)


def test_stream_latest_marks_missing_ticks_stale():
    stream = AngelOneLTPStream(lambda: {})
    result = stream.latest()
    assert result["live_verified"] is False
    assert result["stale"] is True
    assert result["ticks"] == []


def test_stream_latest_filters_old_ticks():
    stream = AngelOneLTPStream(lambda: {}, clock=lambda: 1000.0)
    stream._latest["NSE:26000"] = {
        "exchange": "NSE", "token": "26000", "ltp": 25000.0,
        "received_at_epoch": 970.0,
    }
    result = stream.latest(max_age_seconds=10)
    assert result["live_verified"] is False
    assert result["ticks"] == []
