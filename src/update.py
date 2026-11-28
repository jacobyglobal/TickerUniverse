import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.config import COUNT_BOUNDS, DEFAULT_VALUATION_DIR, FILENAMES, HEADERS, TICKER_DIR, VERIFIED_UNIVERSES
from src.scrapers import SCRAPERS
from src.storage import symbol_changes, sync_file, write_csv, write_text
from src.verify import verify_all


def validate(universe: str, dataframe) -> None:
    expected_headers = tuple(HEADERS[universe])
    actual_headers = tuple(dataframe.columns)
    if actual_headers != expected_headers:
        raise ValueError(f"{universe}: expected columns {expected_headers}, got {actual_headers}")

    low, high = COUNT_BOUNDS[universe]
    if not low <= len(dataframe) <= high:
        raise ValueError(f"{universe}: {len(dataframe)} tickers outside expected range {low}-{high}")

    symbols = [str(value).strip() for value in dataframe["symbol"]]
    if any(not symbol for symbol in symbols):
        raise ValueError(f"{universe}: blank symbol found")
    if len(set(symbols)) != len(symbols):
        raise ValueError(f"{universe}: duplicate symbols found")

    if universe == "sp500" and not all(str(value).strip().isdigit() for value in dataframe["cik"]):
        raise ValueError("sp500: non-numeric CIK found")
    if universe == "russell2000":
        for value in dataframe["market_cap"]:
            text = str(value).strip()
            if text and not text.replace(".", "", 1).isdigit():
                raise ValueError("russell2000: non-numeric market cap found")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh index membership ticker lists")
    parser.add_argument("--only", nargs="+", choices=sorted(FILENAMES), help="universes to refresh")
    parser.add_argument("--dry-run", action="store_true", help="scrape and validate without writing files")
    parser.add_argument("--no-sync", action="store_true", help="skip copying updates into Valuation")
    parser.add_argument("--no-verify", action="store_true", help="skip ChartMill verification of Wikipedia-sourced lists")
    parser.add_argument("--ticker-dir", type=Path, default=TICKER_DIR, help="canonical CSV directory")
    parser.add_argument("--valuation-dir", type=Path, default=DEFAULT_VALUATION_DIR, help="Valuation project root")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    universes = args.only or sorted(FILENAMES)

    frames = {}
    changes = {}
    for universe in universes:
        dataframe = SCRAPERS[universe]()
        validate(universe, dataframe)
        frames[universe] = dataframe
        changes[universe] = symbol_changes(args.ticker_dir / FILENAMES[universe], dataframe["symbol"])

    verification = {}
    if not args.no_verify:
        verification = verify_all(
            frames,
            [universe for universe in VERIFIED_UNIVERSES if universe in frames],
        )

    for universe, dataframe in frames.items():
        added = changes[universe]["added"]
        removed = changes[universe]["removed"]
        print(f"{universe}: {len(dataframe)} tickers, {len(added)} added, {len(removed)} removed")
        if added:
            print("  added: " + ", ".join(added))
        if removed:
            print("  removed: " + ", ".join(removed))

    if args.dry_run:
        print("Dry run: no files written")
        return 0

    for universe, dataframe in frames.items():
        filename = FILENAMES[universe]
        canonical = args.ticker_dir / filename
        write_csv(dataframe, canonical)
        if not args.no_sync:
            sync_file(canonical, args.valuation_dir / "data" / "tickers" / filename)

    valuation_ticker_dir = None if args.no_sync else str(args.valuation_dir / "data" / "tickers")
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {universe: len(dataframe) for universe, dataframe in frames.items()},
        "changes": changes,
        "verification": verification,
        "synced_to": valuation_ticker_dir,
    }
    write_text(json.dumps(manifest, indent=2) + "\n", args.ticker_dir / "update_manifest.json")
    print(f"Updated {len(frames)} ticker lists in {args.ticker_dir}")
    if valuation_ticker_dir:
        print(f"Synced to {valuation_ticker_dir}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Ticker update failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
