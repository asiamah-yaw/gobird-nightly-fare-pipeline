"""Decide whether a file can be trusted before any row reaches the warehouse.

These checks look at the shape of the file, not at the quality of each booking.
A file with messy values still lands, because raw keeps what we were sent.
"""
import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .consolidators import Consolidator

# A real file has a valid reference on every row. A few bad ones could be a
# typing slip, but more than 1 in 100 means this is not a booking file.
MAX_BAD_KEY_SHARE = 0.01


class BadFile(Exception):
    """The file must not be loaded. The message is written for the alert."""


@dataclass(frozen=True)
class CheckedFile:
    path: Path
    sha256: str
    byte_count: int
    row_count: int


def check_file(path: Path, consolidator: Consolidator) -> CheckedFile:
    if not path.exists():
        raise BadFile(f"{path.name}: the file did not arrive.")
    size = path.stat().st_size
    if size == 0:
        raise BadFile(f"{path.name}: the file is empty (0 bytes).")

    key_position = consolidator.columns.index(consolidator.key_column)
    key_pattern = re.compile(consolidator.key_pattern)
    rows = bad_keys = 0
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            _check_header(path, next(reader, []), consolidator)
            for row in reader:
                rows += 1
                if len(row) != len(consolidator.columns):
                    raise BadFile(
                        f"{path.name}: line {reader.line_num} has {len(row)} columns, "
                        f"expected {len(consolidator.columns)}. The file may be cut off."
                    )
                bad_keys += not key_pattern.fullmatch(row[key_position].strip())
    except UnicodeDecodeError as error:
        raise BadFile(f"{path.name}: this is not a readable text file.") from error
    except csv.Error as error:
        raise BadFile(f"{path.name}: this is not a valid CSV file ({error}).") from error

    if rows == 0:
        raise BadFile(f"{path.name}: the file has a header but no bookings.")
    if bad_keys / rows > MAX_BAD_KEY_SHARE:
        raise BadFile(
            f"{path.name}: {bad_keys} of {rows} rows have no valid "
            f"{consolidator.key_column}. This does not look like a booking file."
        )
    return CheckedFile(path, _sha256(path), size, rows)


def _check_header(path, header, consolidator):
    expected = list(consolidator.columns)
    if header == expected:
        return
    missing = [c for c in expected if c not in header]
    extra = [c for c in header if c not in expected]
    if len(missing) == len(expected):
        start = " ".join(",".join(header).split())[:60]
        raise BadFile(f"{path.name}: this is not a booking file. It starts with: {start}")
    if missing or extra:
        detail = f"Missing: {missing or 'none'}. Unexpected: {extra[:20] or 'none'}."
    else:
        detail = "The columns are the same but in a different order."
    raise BadFile(f"{path.name}: the column layout changed. {detail}")


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
