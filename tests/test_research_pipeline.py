from aashu_quantum.orchestration.pipeline import run_research_pipeline
from aashu_quantum.risk.gate import PaperOrderRequest, RiskLimits

def candles(n=60):
    rows = []
    for i in range(n):
        close = 100 + i * 0.2
        rows.append({"timestamp": f"2026-01-{1 + i // 24:02d}T{i % 24:02d}:00:00+00:00",
                     "open": close - 0.1, "high": close + 0.3,
                     "low": close - 0.3, "close": close})
    return rows

def test_pipeline_runs_council_without_creating_orders():
    report = run_research_pipeline(candles(), source_status={
        "status": "FRESH_UNVERIFIED", "source": "local-csv",
        "data_kind": "UNVERIFIED_PROVIDER_SNAPSHOT", "live_verified": False})
    assert report["pipeline_status"] == "COMPLETED"
    assert report["research"]["mode"] == "RESEARCH_ONLY"
    assert report["risk"]["status"] == "NOT_RUN"
    assert report["backtest"]["status"] == "NOT_RUN"
    assert report["live_orders_enabled"] is False
    assert report["paper_order_created"] is False

def test_live_required_fails_closed_for_unverified_snapshot():
    report = run_research_pipeline(candles(), source_status={
        "status": "FRESH_UNVERIFIED", "live_verified": False}, require_live_verified=True)
    assert report["pipeline_status"] == "BLOCKED"
    assert report["blocked_reason"] == "LIVE_VERIFICATION_REQUIRED"
    assert report["research"] is None

def test_stale_data_blocks_research():
    report = run_research_pipeline(candles(), source_status={"status": "STALE"})
    assert report["pipeline_status"] == "BLOCKED"
    assert report["blocked_reason"] == "DATA_STALE"

def test_risk_check_is_advisory_and_does_not_create_order():
    request = PaperOrderRequest("TEST", "BUY", 1, 100, 99)
    account = {"equity": 1000, "day_start_equity": 1000, "peak_equity": 1000, "gross_exposure": 0}
    report = run_research_pipeline(candles(), risk_request=request, account=account)
    assert report["risk"]["status"] == "APPROVED"
    assert report["risk"]["details"]["live_order_created"] is False
    assert report["paper_order_created"] is False

def test_risk_veto_is_reported():
    request = PaperOrderRequest("TEST", "BUY", 20, 100, 99)
    account = {"equity": 1000, "day_start_equity": 1000, "peak_equity": 1000, "gross_exposure": 0}
    report = run_research_pipeline(candles(), risk_request=request, account=account,
                                  risk_limits=RiskLimits(max_order_notional=1000))
    assert report["risk"]["status"] == "REJECTED"
    assert report["risk"]["details"]["reason"] == "MAX_ORDER_NOTIONAL_EXCEEDED"

def test_backtest_requires_explicit_strategy():
    try:
        run_research_pipeline(candles(), include_backtest=True)
    except ValueError as exc:
        assert "explicit strategy" in str(exc)
    else:
        raise AssertionError("missing strategy should fail")

def test_backtest_runs_only_when_explicitly_requested():
    report = run_research_pipeline(candles(), include_backtest=True, strategy=lambda history: 0)
    assert report["backtest"]["status"] == "COMPLETED"
    assert report["backtest"]["results"]["mode"] == "BACKTEST_ONLY"
    assert report["paper_order_created"] is False
