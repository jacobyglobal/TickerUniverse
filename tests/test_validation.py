import pandas as pd
import pytest

from src.config import COUNT_BOUNDS, HEADERS
from src.update import validate


def _frame(universe: str, count: int) -> pd.DataFrame:
    columns = list(HEADERS[universe])
    rows = []
    for index in range(count):
        row = {column: "" for column in columns}
        row["symbol"] = f"T{index}"
        if "cik" in columns:
            row["cik"] = "12345"
        if "market_cap" in columns:
            row["market_cap"] = "1000000"
        rows.append(row)
    return pd.DataFrame(rows, columns=columns)


@pytest.mark.parametrize("universe", sorted(HEADERS))
def test_valid_frame_is_accepted(universe: str) -> None:
    validate(universe, _frame(universe, COUNT_BOUNDS[universe][0]))


def test_wrong_headers_are_rejected() -> None:
    frame = _frame("sp500", 460).rename(columns={"cik": "identifier"})
    with pytest.raises(ValueError, match="expected columns"):
        validate("sp500", frame)


def test_out_of_range_count_is_rejected() -> None:
    with pytest.raises(ValueError, match="outside expected range"):
        validate("sp500", _frame("sp500", 10))


def test_duplicate_symbols_are_rejected() -> None:
    frame = _frame("sp500", 460)
    frame.loc[1, "symbol"] = frame.loc[0, "symbol"]
    with pytest.raises(ValueError, match="duplicate symbols"):
        validate("sp500", frame)


def test_blank_symbol_is_rejected() -> None:
    frame = _frame("sp500", 460)
    frame.loc[0, "symbol"] = " "
    with pytest.raises(ValueError, match="blank symbol"):
        validate("sp500", frame)


def test_non_numeric_cik_is_rejected() -> None:
    frame = _frame("sp500", 460)
    frame.loc[0, "cik"] = "abc"
    with pytest.raises(ValueError, match="non-numeric CIK"):
        validate("sp500", frame)


def test_non_numeric_market_cap_is_rejected() -> None:
    frame = _frame("russell2000", 1800)
    frame.loc[0, "market_cap"] = "n/a"
    with pytest.raises(ValueError, match="non-numeric market cap"):
        validate("russell2000", frame)
