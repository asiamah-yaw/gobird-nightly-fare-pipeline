"""What each consolidator sends. This is the only place their layouts are written."""
import datetime as dt
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Consolidator:
    source_system: str      # the label used in every table
    file_stem: str          # file name without the date and .csv
    raw_table: str
    key_column: str
    key_pattern: str        # what a real booking reference looks like
    columns: tuple          # the header, in the order the file must have


CONSOLIDATOR_A = Consolidator(
    source_system="consolidator_a",
    file_stem="fares_consolidator_a",
    raw_table="raw.consolidator_a",
    key_column="booking_id",
    key_pattern=r"GB\d{6,12}",
    columns=(
        "booking_id", "booking_date", "airline_code", "airline_name",
        "origin_city", "destination_city", "depart_date", "return_date",
        "cabin_class", "base_fare", "taxes", "surcharges", "total_fare",
        "currency", "passengers", "channel",
    ),
)

CONSOLIDATOR_B = Consolidator(
    source_system="consolidator_b",
    file_stem="fares_consolidator_b",
    raw_table="raw.consolidator_b",
    key_column="ref",
    key_pattern=r"FA-\d{5,12}",
    columns=(
        "ref", "txn_dt", "carrier", "from", "to", "out_date", "in_date",
        "class_of_service", "fare_amount", "tax_amount", "fee_amount",
        "grand_total", "ccy", "pax", "source",
    ),
)

ALL = (CONSOLIDATOR_A, CONSOLIDATOR_B)

# The only file names we accept, for either consolidator:
#   fares_consolidator_a.csv                 no date in the name
#   fares_consolidator_a_2026-09-06.csv      one file for a day
#   fares_consolidator_a_2026-09-06T14.csv   one file for an hour of a day
FILE_NAME = re.compile(
    r"(?P<stem>" + "|".join(c.file_stem for c in ALL) + r")"
    r"(_(?P<date>\d{4}-\d{2}-\d{2})(T(?P<hour>[01]\d|2[0-3]))?)?\.csv"
)


def identify(file_name):
    """Return (consolidator, date, hour), or None for an unknown name. Date and hour are None if the name has none."""
    match = FILE_NAME.fullmatch(file_name)
    if match is None:
        return None
    try:
        date = dt.date.fromisoformat(match["date"]) if match["date"] else None
    except ValueError:      # a date that does not exist, such as 2026-02-31
        return None
    hour = int(match["hour"]) if match["hour"] else None
    return next(c for c in ALL if c.file_stem == match["stem"]), date, hour
