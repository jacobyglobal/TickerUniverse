import pytest

from src import scrapers


class FakeResponse:
    def __init__(self, payload=None):
        self.payload = payload
        self.text = "<html></html>"

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args) -> bool:
        return False

    def get(self, url, headers=None, timeout=None):
        self.calls.append((url, dict(headers or {})))
        if "chartmill-rest" in url:
            page = int(url.split("page=")[1].split("&")[0])
            return FakeResponse(self.pages[page])
        return FakeResponse()


PAGES = [
    {
        "totalElements": 2,
        "last": False,
        "content": [
            {
                "ticker": "AAPL",
                "name": "APPLE INC",
                "technicals": {"marketCap": 1000},
                "gicsSubIndustry": {"sector": {"name": "Technology"}},
            }
        ],
    },
    {
        "totalElements": 2,
        "last": True,
        "content": [
            {
                "ticker": "MSFT",
                "name": "MICROSOFT CORP",
                "technicals": {"marketCap": 2000.5},
            }
        ],
    },
]


@pytest.fixture
def fake_session(monkeypatch):
    session = FakeSession(PAGES)
    monkeypatch.setattr(scrapers.requests, "Session", lambda: session)
    monkeypatch.setattr(scrapers.time, "sleep", lambda seconds: None)
    return session


def test_scrape_chartmill_members_uses_index_id_and_page_referer(fake_session) -> None:
    frame = scrapers.scrape_chartmill_members("sp500")

    assert list(frame.columns) == ["symbol", "name", "market_cap", "sector"]
    assert frame["symbol"].tolist() == ["AAPL", "MSFT"]
    assert frame["market_cap"].tolist() == ["1000", "2000.5"]
    assert "index/22?page=0&regionId=1" in fake_session.calls[1][0]
    assert "index/22?page=1&regionId=1" in fake_session.calls[2][0]
    for _, headers in fake_session.calls:
        assert headers["Referer"] == "https://www.chartmill.com/stock/markets/usa/index/sp-500"


def test_scrape_russell2000_uses_its_own_index_id(fake_session) -> None:
    scrapers.scrape_russell2000()

    assert "index/18?page=0&regionId=1" in fake_session.calls[1][0]
    assert fake_session.calls[0][1]["Referer"] == "https://www.chartmill.com/stock/markets/usa/index/russell-2000"


def test_scrape_chartmill_members_rejects_wrong_total(monkeypatch) -> None:
    session = FakeSession([{"totalElements": 5, "last": True, "content": PAGES[0]["content"]}])
    monkeypatch.setattr(scrapers.requests, "Session", lambda: session)
    monkeypatch.setattr(scrapers.time, "sleep", lambda seconds: None)

    with pytest.raises(RuntimeError, match="1 rows for 5 tickers"):
        scrapers.scrape_chartmill_members("nasdaq100")
