import csv
import os
import shutil
import tempfile
from pathlib import Path


def _temporary_path(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    os.close(handle)
    return Path(name)


def _commit(temporary: Path, destination: Path) -> None:
    try:
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def write_csv(dataframe, destination: Path) -> None:
    temporary = _temporary_path(destination)
    try:
        dataframe.to_csv(temporary, index=False, lineterminator="\n")
        _commit(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def write_text(text: str, destination: Path) -> None:
    temporary = _temporary_path(destination)
    try:
        temporary.write_text(text, encoding="utf-8")
        _commit(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def sync_file(source: Path, destination: Path) -> None:
    temporary = _temporary_path(destination)
    try:
        shutil.copyfile(source, temporary)
        _commit(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def read_symbols(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        column = next(
            (name for name in ("symbol", "ticker") if name in fieldnames),
            fieldnames[0] if fieldnames else None,
        )
        if column is None:
            return set()
        return {
            value
            for row in reader
            if (value := str(row.get(column) or "").strip().upper())
        }


def symbol_changes(path: Path, symbols) -> dict[str, list[str]]:
    previous = read_symbols(path)
    current = {str(symbol).strip() for symbol in symbols}
    return {
        "added": sorted(current - previous),
        "removed": sorted(previous - current),
    }
