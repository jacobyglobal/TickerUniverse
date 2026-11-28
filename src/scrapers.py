import io
import re
import time
from typing import Any

import pandas as pd
import requests

from src.config import CHARTMILL_HEADERS, CHARTMILL_INDEX_IDS, CHARTMILL_PAGE_SLUGS, WIKIPEDIA_HEADERS


def _clean_ticker(value: Any) -> str:
    return re.sub(r"[⁑†]", "", str(value)).strip()


def _clean_int(value: Any) -> str:
    text = str(value).strip()
    return text[:-2] if text.endswith(".0") else text


def _get_with_retries(session: requests.Session, url: str, headers: dict[str, str], retries: int = 3) -> requests.Response:
    for attempt in range(retries):
        try:
            response = session.get(url, headers=headers, timeout=60)
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def _wikipedia_table(session: requests.Session, url: str, index: int = 0) -> pd.DataFrame:
    response = _get_with_retries(session, url, WIKIPEDIA_HEADERS)
    return pd.read_html(io.StringIO(response.text), flavor="html5lib")[index]


def _column(table: pd.DataFrame, *names: str) -> Any:
    normalized = {
        str(column).split("[")[0].strip().lower().replace(" ", "_"): column
        for column in table.columns
    }
    for name in names:
        key = name.lower().replace(" ", "_")
        if key in normalized:
            return normalized[key]
    raise RuntimeError(f"table is missing expected column: {names}")


def scrape_sp500() -> pd.DataFrame:
    with requests.Session() as session:
        table = _wikipedia_table(session, "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")
    symbol = _column(table, "Symbol")
    sector = _column(table, "GICS Sector")
    location = _column(table, "Headquarters Location")
    cik = _column(table, "CIK")
    rows = [
        (
            _clean_ticker(row[symbol]),
            str(row[sector]).strip(),
            str(row[location]).strip(),
            _clean_int(row[cik]),
        )
        for _, row in table.iterrows()
    ]
    return pd.DataFrame(rows, columns=["symbol", "sector", "hq_location", "cik"])


def scrape_nasdaq100() -> pd.DataFrame:
    with requests.Session() as session:
        table = _wikipedia_table(session, "https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies")
    ticker = _column(table, "Ticker", "Symbol")
    industry = _column(table, "ICB Industry")
    rows = [
        (_clean_ticker(row[ticker]), str(row[industry]).strip(), "", "")
        for _, row in table.iterrows()
    ]
    return pd.DataFrame(rows, columns=["symbol", "sector", "hq_location", "cik"])


def scrape_chartmill_members(universe: str) -> pd.DataFrame:
    index_id = CHARTMILL_INDEX_IDS[universe]
    page_slug = CHARTMILL_PAGE_SLUGS[universe]
    page_url = f"https://www.chartmill.com/stock/markets/usa/index/{page_slug}"
    headers = {**CHARTMILL_HEADERS, "Referer": page_url}
    rows: list[tuple[str, str, str, str]] = []
    expected_total: int | None = None
    page = 0

    with requests.Session() as session:
        _get_with_retries(session, page_url, headers)
        while page < 100:
            url = f"https://www.chartmill.com/chartmill-rest/security/members/index/{index_id}?page={page}&regionId=1"
            data = _get_with_retries(session, url, headers).json()
            if expected_total is None:
                expected_total = data.get("totalElements")
            for item in data.get("content", []):
                technicals = item.get("technicals") or {}
                market_cap = technicals.get("marketCap")
                if market_cap is None:
                    market_cap_value = ""
                elif float(market_cap).is_integer():
                    market_cap_value = str(int(market_cap))
                else:
                    market_cap_value = str(market_cap)
                subsector = item.get("gicsSubIndustry") or {}
                sector = (subsector.get("sector") or {}).get("name") or ""
                rows.append(
                    (
                        str(item.get("ticker") or "").strip(),
                        str(item.get("name") or "").strip(),
                        market_cap_value,
                        str(sector).strip(),
                    )
                )
            if data.get("last"):
                break
            page += 1
            time.sleep(0.3)
        else:
            raise RuntimeError(f"ChartMill pagination did not finish for {universe}")

    dataframe = pd.DataFrame(rows, columns=["symbol", "name", "market_cap", "sector"])
    if expected_total is not None and len(dataframe) != expected_total:
        raise RuntimeError(f"ChartMill returned {len(dataframe)} rows for {expected_total} tickers")
    return dataframe


def scrape_russell2000() -> pd.DataFrame:
    return scrape_chartmill_members("russell2000")


SCRAPERS = {
    "sp500": scrape_sp500,
    "nasdaq100": scrape_nasdaq100,
    "russell2000": scrape_russell2000,
}
