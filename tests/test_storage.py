import csv

import pandas as pd

from src.config import COUNT_BOUNDS, FILENAMES, HEADERS, TICKER_DIR
from src.storage import read_symbols, symbol_changes, sync_file, write_csv, write_text


def test_write_csv_is_atomic_and_uses_lf(tmp_path) -> None:
    destination = tmp_path / "nested" / "sp500.csv"
    frame = pd.DataFrame([["MMM", "Industrials", "Saint Paul, Minnesota", "66740"]], columns=HEADERS["sp500"])

    write_csv(frame, destination)

    assert destination.read_text() == "symbol,sector,hq_location,cik\nMMM,Industrials,\"Saint Paul, Minnesota\",66740\n"
    assert not list(tmp_path.rglob("*.tmp"))


def test_write_text_and_sync_file(tmp_path) -> None:
    source = tmp_path / "canonical.csv"
    write_text("symbol\nAAPL\n", source)
    destination = tmp_path / "valuation" / "tickers" / "canonical.csv"

    sync_file(source, destination)

    assert destination.read_text() == "symbol\nAAPL\n"
    assert not list(tmp_path.rglob("*.tmp"))


def test_read_symbols_prefers_symbol_then_ticker(tmp_path) -> None:
    symbol_file = tmp_path / "symbol.csv"
    symbol_file.write_text("symbol\n aapl \nMSFT\nAAPL\n\n", encoding="utf-8")
    ticker_file = tmp_path / "ticker.csv"
    ticker_file.write_text("ticker\nNVDA\n", encoding="utf-8")

    assert read_symbols(symbol_file) == {"AAPL", "MSFT"}
    assert read_symbols(ticker_file) == {"NVDA"}
    assert read_symbols(tmp_path / "missing.csv") == set()


def test_symbol_changes(tmp_path) -> None:
    path = tmp_path / "sp500.csv"
    path.write_text("symbol\nAAPL\nMSFT\nDELISTED\n", encoding="utf-8")

    changes = symbol_changes(path, ["AAPL", "NVDA"])

    assert changes == {"added": ["NVDA"], "removed": ["DELISTED", "MSFT"]}


def test_canonical_lists_are_well_formed() -> None:
    for universe, filename in FILENAMES.items():
        with (TICKER_DIR / filename).open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            assert tuple(reader.fieldnames or []) == HEADERS[universe]
        low, high = COUNT_BOUNDS[universe]
        assert low <= len(rows) <= high
        symbols = [row["symbol"] for row in rows]
        assert all(symbols)
        assert len(set(symbols)) == len(symbols)
