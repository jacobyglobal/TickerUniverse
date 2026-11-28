# TickerUniverse

Standalone updater for the S&P 500, Nasdaq 100, and Russell 2000 membership lists. It is the sole writer of these lists: it keeps canonical CSVs in its own `data/tickers/` directory and copies each refreshed file into `Valuation/data/tickers/` so downstream projects keep reading the same paths.

Sources:

- S&P 500 and Nasdaq 100: Wikipedia index constituent tables are canonical. ChartMill (indices 22 and 20) is fetched only to verify counts and membership. Disagreements are warnings; the Wikipedia lists are still written and synced.
- Russell 2000: ChartMill index membership API (index 18, paginated). Wikipedia has no full constituents table, so no cross-source verification is applied.

## Project Structure

```text
TickerUniverse/
├── src/
│   ├── config.py       # paths, headers, count bounds, source URLs and request headers
│   ├── scrapers.py     # Wikipedia and ChartMill scrapers with retries
│   ├── storage.py      # atomic writes and Valuation sync
│   ├── verify.py       # Wikipedia vs ChartMill count and membership comparison
│   └── update.py       # CLI entry point, validation, verification, manifest
├── data/tickers/
│   ├── sp500.csv
│   ├── nasdaq100.csv
│   ├── russell2000.csv
│   └── update_manifest.json   # generated after each successful run
├── tests/
└── README.md
```

## CSV Schemas

| List | Columns | Expected count range |
|---|---|---|
| `sp500.csv` | `symbol,sector,hq_location,cik` | 450-525 |
| `nasdaq100.csv` | `symbol,sector,hq_location,cik` | 90-115 |
| `russell2000.csv` | `symbol,name,market_cap,sector` | 1750-2150 |

Counts are bounded rather than fixed because index membership changes. A run fails if any list falls outside its range, has unexpected headers, contains a blank or duplicate symbol, has non-numeric S&P 500 CIKs, or has non-numeric Russell 2000 market caps.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

From the project root:

```bash
python -m src.update
python -m src.update --dry-run
python -m src.update --only sp500 nasdaq100
python -m src.update --no-sync
python -m src.update --no-verify
python -m src.update --valuation-dir /path/to/Valuation
```

Normal runs scrape all three lists from their canonical sources, validate them, verify the two Wikipedia lists against ChartMill, print added/removed symbols versus the canonical CSVs, write the canonical files atomically, copy them into `Valuation/data/tickers/`, and write `data/tickers/update_manifest.json`. Verification mismatches print warnings listing the differing symbols but never block the write. `--dry-run` scrapes, validates, and verifies without writing anything. `--no-sync` updates only the canonical files. `--no-verify` skips the ChartMill comparison entirely. Nothing is written until every selected list has been scraped and validated.

The manifest `verification` block records, for each Wikipedia-sourced list, `status` (`pass`, `warn`, or `unavailable`), `wikipedia_count`, `chartmill_count`, `only_wikipedia`, `only_chartmill`, and an `error` when verification could not run.

Tests:

```bash
python -m pytest tests -q
```

## Automation

A GitHub Actions workflow (`update-tickers.yml`) refreshes all three lists at **07:23 ET every weekday**. It runs the tests, executes `python -m src.update --no-sync`, and commits only when a CSV changes. The generated manifest is committed alongside those changes; unchanged runs produce no commit. CI does not sync `Valuation`.

Trigger a refresh manually:

```bash
gh workflow run update-tickers.yml --repo jacobyglobal/TickerUniverse
gh workflow run update-tickers.yml --repo jacobyglobal/TickerUniverse -f dry_run=true
```

GitHub automatically disables scheduled workflows in public repositories after 60 days without repository activity. Check the state and re-enable if needed:

```bash
gh workflow view "Update ticker lists" --repo jacobyglobal/TickerUniverse
gh workflow enable "Update ticker lists" --repo jacobyglobal/TickerUniverse
```

## Troubleshooting

- Wikipedia table layout changed: column lookup in `src/scrapers.py` normalizes header names; update the names in `_column()` calls if Wikipedia renames a column.
- ChartMill pagination changed: `CHARTMILL_INDEX_IDS` and `CHARTMILL_PAGE_SLUGS` hold the index ids (22 S&P 500, 20 Nasdaq 100, 18 Russell 2000) and page URLs; the scraper sends the matching page as `Referer` and stops when the API reports `last: true` or after 100 pages.
- Verification warnings: the two sources can legitimately lag each other after an index change. Inspect `only_wikipedia` / `only_chartmill` in the manifest; the Wikipedia list is still considered canonical.
- A membership change triggers a validation failure: confirm the new count is plausible, then widen the corresponding `COUNT_BOUNDS` entry in `src/config.py`.
- A failed run never partially writes files; check stderr for the specific validation error and rerun.
