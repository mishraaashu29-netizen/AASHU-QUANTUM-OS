import pytest
from aashu_quantum.data.adapters import load_csv_candles


def test_csv_loader_reads_canonical_ohlcv(tmp_path):
    path = tmp_path / "candles.csv"
    path.write_text("timestamp,open,high,low,close,volume\n2026-12-19T09:15:00+00:00,100,105,98,103,12\n", encoding="utf-8")
    result = load_csv_candles(path)
    assert result["count"] == 1
    assert result["candles"][0]["close"] == 103.0
    assert result["live_verified"] is False


def test_csv_loader_rejects_missing_required_column(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("timestamp,open,close\n2026-12-19T09:15:00+00:00,100,103\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        load_csv_candles(path)
