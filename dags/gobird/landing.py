"""Copy consolidator files into the raw layer, unchanged.

Safe to repeat: the same content is loaded once. If a file changes, the new
version is added beside the old one, so nothing we were sent is ever lost.
Every file in every run leaves one row in raw.landing_log.

By hand:  python -m gobird.landing --date 2026-09-05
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
            "SELECT landing_id FROM raw.landing_log "
            "WHERE status = 'loaded' AND source_system = %s AND content_sha256 = %s",
            (consolidator.source_system, checked.sha256))
        earlier = cursor.fetchone()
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


def land(consolidator, run_date, run_id):
    """Land every file one consolidator sent for a date. Good files land even if another is refused."""
    create_raw_tables()
    paths = files_for(consolidator, run_date)
    if not paths:
        name = f"{consolidator.file_stem}_{run_date}.csv"
        entries = [_log_refusal({"source_system": consolidator.source_system, "source_file": name,
                                 "run_id": run_id, "reason": f"{name}: the file did not arrive."})]
    else:
        entries = [land_file(path, consolidator, run_id) for path in paths]
    return _report(entries)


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
    parser.add_argument("--date", type=dt.date.fromisoformat, required=True)
    run_date = parser.parse_args().date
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
