import pandas as pd

from src import verify
from src.verify import compare_membership, verify_all


def test_exact_match_passes() -> None:
    result = compare_membership(["aapl ", "BRK.B"], ["AAPL", "brk.b"])

    assert result == {
        "status": "pass",
        "source_count": 2,
        "verifier_count": 2,
        "only_source": [],
        "only_verifier": [],
    }


def test_mismatch_reports_both_sides() -> None:
    result = compare_membership(["AAPL", "OLD†"], ["AAPL", "NEW"])

    assert result["status"] == "warn"
    assert result["only_source"] == ["OLD"]
    assert result["only_verifier"] == ["NEW"]


def test_empty_sources_do_not_pass() -> None:
    assert compare_membership([], [])["status"] == "warn"


def test_verify_all_warns_and_continues(monkeypatch, capsys) -> None:
    frames = {
        "sp500": pd.DataFrame({"symbol": ["AAPL"]}),
        "nasdaq100": pd.DataFrame({"symbol": ["MSFT"]}),
    }

    def fake_scraper(universe: str) -> pd.DataFrame:
        symbols = ["AAPL"] if universe == "sp500" else ["NVDA"]
        return pd.DataFrame({"symbol": symbols})

    monkeypatch.setattr(verify, "scrape_chartmill_members", fake_scraper)
    results = verify_all(frames)

    assert results["sp500"]["status"] == "pass"
    assert results["nasdaq100"]["status"] == "warn"
    assert results["nasdaq100"]["only_wikipedia"] == ["MSFT"]
    assert results["nasdaq100"]["only_chartmill"] == ["NVDA"]
    captured = capsys.readouterr()
    assert "WARNING: nasdaq100: ChartMill verification mismatch" in captured.err
    assert "only in Wikipedia: MSFT" in captured.err
    assert "only in ChartMill: NVDA" in captured.err


def test_verify_all_handles_unavailable_verifier(monkeypatch, capsys) -> None:
    def fake_scraper(universe: str) -> pd.DataFrame:
        raise RuntimeError("API down")

    monkeypatch.setattr(verify, "scrape_chartmill_members", fake_scraper)
    results = verify_all({"sp500": pd.DataFrame({"symbol": ["AAPL"]})}, ("sp500",))

    assert results["sp500"]["status"] == "unavailable"
    assert results["sp500"]["chartmill_count"] is None
    assert results["sp500"]["error"] == "API down"
    assert "WARNING: sp500: ChartMill verification unavailable (API down)" in capsys.readouterr().err
