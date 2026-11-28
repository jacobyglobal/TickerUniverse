import sys
from collections.abc import Iterable

from src.config import VERIFIED_UNIVERSES
from src.scrapers import _clean_ticker, scrape_chartmill_members


def _normalize(symbols: Iterable[str]) -> set[str]:
    return {
        normalized
        for value in symbols
        if (normalized := _clean_ticker(value).upper())
    }


def compare_membership(source_symbols: Iterable[str], verifier_symbols: Iterable[str]) -> dict:
    source = _normalize(source_symbols)
    verifier = _normalize(verifier_symbols)
    only_source = sorted(source - verifier)
    only_verifier = sorted(verifier - source)
    return {
        "status": "pass" if source and not only_source and not only_verifier else "warn",
        "source_count": len(source),
        "verifier_count": len(verifier),
        "only_source": only_source,
        "only_verifier": only_verifier,
    }


def verify_all(frames: dict, universes: Iterable[str] = VERIFIED_UNIVERSES) -> dict[str, dict]:
    results = {}
    for universe in universes:
        if universe not in frames:
            continue
        try:
            verifier_frame = scrape_chartmill_members(universe)
        except Exception as error:
            print(
                f"WARNING: {universe}: ChartMill verification unavailable ({error})",
                file=sys.stderr,
            )
            results[universe] = {
                "status": "unavailable",
                "wikipedia_count": len(frames[universe]),
                "chartmill_count": None,
                "only_wikipedia": [],
                "only_chartmill": [],
                "error": str(error),
            }
            continue

        comparison = compare_membership(frames[universe]["symbol"], verifier_frame["symbol"])
        result = {
            "status": comparison["status"],
            "wikipedia_count": comparison["source_count"],
            "chartmill_count": comparison["verifier_count"],
            "only_wikipedia": comparison["only_source"],
            "only_chartmill": comparison["only_verifier"],
        }
        results[universe] = result

        if result["status"] == "warn":
            print(f"WARNING: {universe}: ChartMill verification mismatch", file=sys.stderr)
            if result["only_wikipedia"]:
                print(
                    "  only in Wikipedia: " + ", ".join(result["only_wikipedia"]),
                    file=sys.stderr,
                )
            if result["only_chartmill"]:
                print(
                    "  only in ChartMill: " + ", ".join(result["only_chartmill"]),
                    file=sys.stderr,
                )
        else:
            print(f"{universe}: verified against ChartMill ({result['wikipedia_count']} tickers)")
    return results
