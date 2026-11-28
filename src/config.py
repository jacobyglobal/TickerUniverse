from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TICKER_DIR = PROJECT_ROOT / "data" / "tickers"
MANIFEST_PATH = TICKER_DIR / "update_manifest.json"
DEFAULT_VALUATION_DIR = PROJECT_ROOT.parent / "Valuation"

FILENAMES = {
    "sp500": "sp500.csv",
    "nasdaq100": "nasdaq100.csv",
    "russell2000": "russell2000.csv",
}

HEADERS = {
    "sp500": ("symbol", "sector", "hq_location", "cik"),
    "nasdaq100": ("symbol", "sector", "hq_location", "cik"),
    "russell2000": ("symbol", "name", "market_cap", "sector"),
}

COUNT_BOUNDS = {
    "sp500": (450, 525),
    "nasdaq100": (90, 115),
    "russell2000": (1750, 2150),
}

WIKIPEDIA_HEADERS = {"User-Agent": "Mozilla/5.0 ticker-universe/1.0"}
CHARTMILL_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.chartmill.com",
    "X-Requested-With": "XMLHttpRequest",
}
CHARTMILL_INDEX_IDS = {
    "sp500": 22,
    "nasdaq100": 20,
    "russell2000": 18,
}
CHARTMILL_PAGE_SLUGS = {
    "sp500": "sp-500",
    "nasdaq100": "nasdaq-100",
    "russell2000": "russell-2000",
}
VERIFIED_UNIVERSES = ("sp500", "nasdaq100")
