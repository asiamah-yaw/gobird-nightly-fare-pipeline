"""Copy consolidator files into the raw layer, unchanged.

Safe to repeat: the same content is loaded once. If a file changes, the new
version is added beside the old one, so nothing we were sent is ever lost.
dbt then decides which version counts (dbt/models/staging/files_left_out.sql).
Every file in every run leaves one row in raw.landing_log.

By hand, in the dags folder of the scheduler container:
    python -m gobird.landing --date 2026-09-05
    python -m gobird.landing --take-out fares_consolidator_b_2026-09-05.csv --reason "fares in paisa"
"""
import argparse
import csv
import datetime as dt
import io
import logging
import sys
from contextlib import closing

from . import settings
from .consolidators import ALL, identify
from .file_checks import BadFile, check_file

log = logging.getLogger(__name__)
UNKNOWN = "unknown"
OWN_COLUMNS = ("_landing_id", "_source_file", "_file_date", "_line_number", "_loaded_at")


def files_for(consolidator, run_date):
    """The files named with the run date, in name order, and the undated file if there is one."""
    found = []
    for path in sorted(settings.DATA_DIR.iterdir()):
        known = identify(path.name)
        if known and known[0] is consolidator and known[1] in (run_date, None):
            found.append(path)
    return found


def unknown_files():
    return sorted(p for p in settings.DATA_DIR.iterdir()
                  if p.is_file() and not p.name.startswith(".") and identify(p.name) is None)


def create_raw_tables():
    template = (settings.SQL_DIR / "create_consolidator_table.sql").read_text()
    with closing(settings.connect()) as connection, connection, connection.cursor() as cursor:
        # Two tasks may start together. The lock lets one of them create the tables.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('gobird raw tables'))")
        cursor.execute((settings.SQL_DIR / "create_raw_tables.sql").read_text())
        for c in ALL:
            columns = ",\n    ".join(f'"{name}" text' for name in c.columns)
            cursor.execute(template.format(
                table=c.raw_table, columns=columns, index=f"{c.source_system}_loaded_at"))
            # A column that was added to consolidators.py later. Old rows stay empty there.
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema || '.' || table_name = %s", (c.raw_table,))
            for name in set(c.columns) - {row[0] for row in cursor.fetchall()}:
                cursor.execute(f'ALTER TABLE {c.raw_table} ADD COLUMN "{name}" text')


def land_file(path, consolidator, run_id):
    """Check one file and load it in one transaction. Returns its row in the landing log."""
    file_date = identify(path.name)[1]
    entry = {"source_system": consolidator.source_system, "source_file": path.name,
             "file_date": file_date, "run_id": run_id}
    try:
        checked = check_file(path, consolidator)
    except BadFile as problem:
        return _log_refusal({**entry, "reason": str(problem)})
    entry.update(content_sha256=checked.sha256, byte_count=checked.byte_count,
                 row_count=checked.row_count)

    # Leaving this block commits everything. An error anywhere in it rolls everything back.
    with closing(settings.connect()) as connection, connection, connection.cursor() as cursor:
        # Two runs with the same file wait for each other here.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (checked.sha256,))
        cursor.execute(
            "SELECT landing_id, withdrawn_files.reason, source_file FROM raw.landing_log LEFT JOIN raw.withdrawn_files USING (landing_id) "
            "WHERE status = 'loaded' AND source_system = %s AND content_sha256 = %s",
            (consolidator.source_system, checked.sha256))
        earlier = cursor.fetchone()
        if earlier and earlier[1]:
            reason = f"{path.name}: this content was taken out: {earlier[1]}. It needs a corrected file."
            return _write_log(cursor, {**entry, "status": "refused", "reason": reason})
        if earlier and earlier[2] != path.name:
            reason = (f"{path.name}: this is the same file as {earlier[2]}, which we already have. "
                      "It brought nothing new, so the bookings of this file are missing.")
            return _write_log(cursor, {**entry, "status": "refused", "reason": reason})
        if earlier:
            reason = f"Same content as landing {earlier[0]}, so nothing was loaded."
            return _write_log(cursor, {**entry, "status": "skipped", "reason": reason})
        entry = _write_log(cursor, {**entry, "status": "loaded"})
        _copy_rows(cursor, path, consolidator, entry)
        return entry


def _copy_rows(cursor, path, consolidator, entry):
    sent = [f'"{name}"' for name in consolidator.columns]
    cursor.copy_expert(
        f"COPY {consolidator.raw_table} ({', '.join([*sent, *OWN_COLUMNS])}) "
        f"FROM STDIN WITH (FORMAT csv, FORCE_NOT_NULL ({', '.join(sent)}))",
        _RowStream(path, entry))
    if cursor.rowcount != entry["row_count"]:
        raise RuntimeError(f"{path.name}: the file has {entry['row_count']} rows but "
                           f"{cursor.rowcount} were copied. Nothing was saved.")


def _write_log(cursor, entry):
    names = list(entry)
    cursor.execute(
        f"INSERT INTO raw.landing_log ({', '.join(names)}) "
        f"VALUES ({', '.join(['%s'] * len(names))}) RETURNING landing_id, logged_at",
        list(entry.values()))
    landing_id, logged_at = cursor.fetchone()
    return {**entry, "landing_id": landing_id, "logged_at": logged_at}


def _log_refusal(entry):
    with closing(settings.connect()) as connection, connection, connection.cursor() as cursor:
        return _write_log(cursor, {**entry, "status": "refused"})


class _RowStream(io.TextIOBase):
    """Feeds COPY a few thousand rows at a time, so a 10x file does not fill the memory."""

    def __init__(self, path, entry, chunk_rows=5000):
        self._chunks = self._read(path, entry, chunk_rows)
        self._buffer = ""

    @staticmethod
    def _read(path, entry, chunk_rows):
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            next(reader)
            out = io.StringIO()
            writer = csv.writer(out)
            for count, row in enumerate(reader, start=1):
                writer.writerow([*row, entry["landing_id"], path.name, entry["file_date"],
                                 reader.line_num, entry["logged_at"].isoformat()])
                if count % chunk_rows == 0:
                    yield out.getvalue()
                    out.seek(0)
                    out.truncate()
            yield out.getvalue()

    def read(self, size=-1):
        while size < 0 or len(self._buffer) < size:
            chunk = next(self._chunks, None)
            if chunk is None:
                break
            self._buffer += chunk
        end = len(self._buffer) if size < 0 else size
        piece, self._buffer = self._buffer[:end], self._buffer[end:]
        return piece


def land(consolidator, run_date, run_id, hours_due=24):
    """Land every file one consolidator sent for a date. Good files land even if another is refused."""
    create_raw_tables()
    paths = files_for(consolidator, run_date)
    entries = [land_file(path, consolidator, run_id) for path in paths]
    problem = _what_is_missing(consolidator, run_date, hours_due)
    if problem:
        entries.append(_log_refusal({"source_system": consolidator.source_system, "run_id": run_id,
                                     "source_file": f"{consolidator.file_stem}_{run_date}",     # the day, not a file
                                     "reason": problem}))
    return _report(entries)


def _what_is_missing(consolidator, run_date, hours_due):
    """None if the day is complete. Once files come with a date in their name, every day must have one."""
    known = [found for found in (identify(path.name) for path in settings.DATA_DIR.iterdir()) if found]
    files = [(date, hour) for owner, date, hour in known if owner is consolidator]
    hours = {hour for date, hour in files if date == run_date}
    name = f"{consolidator.file_stem}_{run_date}"
    if not hours and (not files or any(date for date, _ in files)):
        return f"{name}.csv: the file did not arrive."
    gaps = [f"{hour:02}" for hour in range(hours_due) if hour not in hours]
    if hours and None not in hours and gaps:        # None is a file for the whole day
        return f"{name}: no file for hour {', '.join(gaps)}."
    return None


def withdraw(source_file, reason):
    """Take the version of a file that counts now out of every table dbt builds. Returns its number of rows."""
    with closing(settings.connect()) as connection, connection, connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO raw.withdrawn_files (landing_id, reason) "
            "SELECT landing_id, %s FROM raw.landing_log WHERE status = 'loaded' AND source_file = %s AND content_sha256 = "
            "(SELECT content_sha256 FROM raw.landing_log WHERE status IN ('loaded', 'skipped') AND source_file = %s "
            "ORDER BY landing_id DESC LIMIT 1) ON CONFLICT DO NOTHING RETURNING landing_id", (reason, source_file, source_file))
        taken_out = cursor.fetchone()
        if not taken_out:
            raise LookupError(f"{source_file} is not loaded, or it was taken out before.")
        cursor.execute("SELECT row_count FROM raw.landing_log WHERE landing_id = %s", taken_out)
        return cursor.fetchone()[0]


def refuse_unknown_files(run_id):
    """A file with a name we do not know is never skipped in silence."""
    create_raw_tables()
    return _report([
        _log_refusal({"source_system": UNKNOWN, "source_file": path.name, "run_id": run_id,
                      "reason": f"{path.name}: the file name is not one we know, so it was not loaded."})
        for path in unknown_files()])


def _report(entries):
    """Write the outcome to the task log, then fail if any file was refused."""
    for e in entries:
        log.info("%s %s: %s rows. %s", e["status"], e["source_file"], e.get("row_count", 0), e.get("reason", ""))
    refused = [e["reason"] for e in entries if e["status"] == "refused"]
    if refused:
        raise BadFile(" | ".join(refused))
    return entries


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--date", type=dt.date.fromisoformat, help="load the files of this day")
    what.add_argument("--take-out", metavar="FILE", help="leave a loaded file out of the figures")
    parser.add_argument("--reason", help="why the file is taken out")
    args = parser.parse_args()
    if args.take_out:
        if not args.reason:
            parser.error("--take-out needs a --reason")
        log.info("%s is taken out: %s rows. Now run that night again.",
                 args.take_out, withdraw(args.take_out, args.reason))
        return 0
    run_date = args.date
    run_id = f"by hand for {run_date}"
    refused = False
    for step in [*(lambda c=c: land(c, run_date, run_id) for c in ALL), lambda: refuse_unknown_files(run_id)]:
        try:
            step()
        except BadFile as problem:
            refused = True
            log.error("REFUSED %s", problem)
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
