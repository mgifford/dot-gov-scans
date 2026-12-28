"""Check, repair and locate the shared scan database (``data/metadata.db``).

Every scan workflow restores this SQLite file from the ``validation-metadata``
artifact, adds results and uploads it again.  This script holds the safety
checks used around that hand-over.  It uses only the standard library so that it
can run before the project dependencies are installed.

Usage::

    gh api "repos/OWNER/REPO/actions/artifacts?name=validation-metadata&per_page=100" \\
        | python3 scripts/metadata_db.py latest --branch main
    python3 scripts/metadata_db.py check data/metadata.db
    python3 scripts/metadata_db.py snapshot data/metadata.db copy/metadata.db
    python3 scripts/metadata_db.py repair damaged.db data/metadata.db
    python3 scripts/metadata_db.py merge older.db data/metadata.db
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

# Number of rows ``repair`` reads and writes at a time.
CHUNK = 20_000

# When the size of a damaged table is unknown, ``repair`` stops after this many
# chunks in a row without a readable row.
MAX_EMPTY_CHUNKS = 3

# Tables that ``merge`` fills in from an older copy.  ``url_validation_results``
# is left out on purpose: a URL is removed after two failures in a row, so an old
# failure followed by one new failure would remove it too early.
MERGE_TABLES = (
    "url_accessibility_results",
    "url_lighthouse_results",
    "url_overlay_results",
    "url_social_media_results",
    "url_tech_results",
    "url_third_party_js_results",
)


def latest_run_id(payload: dict[str, Any], branch: str) -> int | None:
    """Return the run ID of the newest usable artifact, or None if there is none.

    Artifacts from other branches and from forks are ignored, so that a test run
    or a pull request cannot replace the published scan history.
    """
    usable = [
        artifact
        for artifact in payload["artifacts"]
        if not artifact["expired"]
        and artifact["workflow_run"]["head_branch"] == branch
        and artifact["workflow_run"]["head_repository_id"]
        == artifact["workflow_run"]["repository_id"]
    ]
    if not usable:
        return None
    newest = max(usable, key=lambda artifact: artifact["created_at"])
    return newest["workflow_run"]["id"]


def find_problems(db_path: Path) -> list[str]:
    """Return the problems SQLite reports for a database; empty means healthy.

    The file is opened read-write on purpose.  If a scan was stopped partway
    through a write, SQLite then finishes rolling that write back before the
    file is uploaded without its journal.
    """
    if not db_path.is_file() or db_path.stat().st_size == 0:
        return [f"{db_path} is missing or empty"]
    try:
        conn = sqlite3.connect(db_path)
        try:
            rows = conn.execute("PRAGMA quick_check(10)").fetchall()
            tables = conn.execute(
                "SELECT count(*) FROM sqlite_master WHERE type = 'table'"
            ).fetchone()[0]
        finally:
            conn.close()
    except sqlite3.DatabaseError as exc:
        return [str(exc)]
    problems = [row[0] for row in rows if row[0] != "ok"]
    if not tables:
        problems.append(f"{db_path} contains no tables")
    return problems


def snapshot(source_path: Path, target_path: Path) -> None:
    """Copy a database that another process may still be writing to.

    A cancelled scan can keep running for a while.  SQLite's backup copies the
    database as it was at one moment, which a plain file copy or upload does not.
    """
    if not source_path.is_file():
        raise FileNotFoundError(f"{source_path} does not exist")
    if target_path.exists():
        raise FileExistsError(f"{target_path} already exists")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(source_path)
    target = sqlite3.connect(target_path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


class _TableCopy:
    """Copies the readable rows of one table into a new database."""

    def __init__(
        self, source: sqlite3.Connection, target: sqlite3.Connection, table: str
    ) -> None:
        self.source = source
        self.target = target
        self.table = table
        info = source.execute(f'PRAGMA table_info("{table}")').fetchall()
        self.columns = [row[1] for row in info]
        self.types = [row[2].upper() for row in info]
        self.required = [bool(row[3]) for row in info]
        self.copied = 0
        self.highest = 0

    def _is_intact(self, values: tuple[Any, ...]) -> bool:
        """Return False for rows that a damaged page has filled with other data."""
        for value, kind, required in zip(values, self.types, self.required):
            if value is None:
                if required:
                    return False
            elif kind == "TEXT" and not isinstance(value, str):
                return False
            elif kind == "INTEGER" and not isinstance(value, int):
                return False
        return True

    def _save(self, rows: list[tuple[Any, ...]]) -> None:
        """Insert rows of (rowid, column values...), ignoring ones already copied."""
        if not rows:
            return
        self.highest = max(self.highest, max(row[0] for row in rows))
        names = ", ".join(f'"{column}"' for column in self.columns)
        marks = ", ".join("?" for _ in self.columns)
        before = self.target.total_changes
        self.target.executemany(
            f'INSERT OR IGNORE INTO "{self.table}" ({names}) VALUES ({marks})',
            [row[1:] for row in rows if self._is_intact(row[1:])],
        )
        self.copied += self.target.total_changes - before

    def _select(self, where: str = "", values: tuple[int, ...] = ()) -> sqlite3.Cursor:
        names = ", ".join(f'"{column}"' for column in self.columns)
        return self.source.execute(
            f'SELECT rowid, {names} FROM "{self.table}" NOT INDEXED {where}', values
        )

    def read_in_order(self) -> bool:
        """Read the table from start to end; return False if damage stops it."""
        try:
            cursor = self._select()
            while rows := cursor.fetchmany(CHUNK):
                self._save(rows)
        except sqlite3.DatabaseError:
            return False
        return True

    def read_range(self, low: int, high: int) -> None:
        """Read a rowid range, splitting it to step around damaged rows."""
        try:
            rows = self._select("WHERE rowid BETWEEN ? AND ?", (low, high)).fetchall()
        except sqlite3.DatabaseError:
            if low < high:
                middle = (low + high) // 2
                self.read_range(low, middle)
                self.read_range(middle + 1, high)
            return
        self._save(rows)

    def expected_rows(self) -> int | None:
        """Return the row count according to an index, or None if unreadable."""
        try:
            return self.source.execute(
                f'SELECT count(*) FROM "{self.table}"'
            ).fetchone()[0]
        except sqlite3.DatabaseError:
            return None

    def run(self) -> dict[str, int | None]:
        """Copy the table and return the copied and expected row counts."""
        expected = self.expected_rows()
        complete = self.read_in_order()
        if not complete or expected is None or self.copied < expected:
            low, empty = 1, 0
            while low <= self.highest or empty < MAX_EMPTY_CHUNKS:
                before = self.highest
                self.read_range(low, low + CHUNK - 1)
                found_more = low <= before or self.highest > before
                empty = 0 if found_more else empty + 1
                low += CHUNK
        return {"copied": self.copied, "expected": expected}


def repair(source_path: Path, target_path: Path) -> dict[str, dict[str, int | None]]:
    """Copy every readable row into a new database and rebuild its indexes.

    The damaged file is never modified.

    Returns:
        ``{table: {"copied": rows, "expected": rows or None}}``
    """
    if target_path.exists():
        raise FileExistsError(f"{target_path} already exists")
    source = sqlite3.connect(source_path)
    target = sqlite3.connect(target_path)
    try:
        schema = source.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        report = {}
        for kind, name, sql in schema:
            if kind == "table":
                target.execute(sql)
                report[name] = _TableCopy(source, target, name).run()
                target.commit()
        for kind, _, sql in schema:
            if kind != "table":
                target.execute(sql)
        target.commit()
    finally:
        source.close()
        target.close()
    return report


def merge(older_path: Path, current_path: Path) -> dict[str, dict[str, int]]:
    """Add the newest older result for each URL that has no current result.

    Results already in the current database are never changed, and the older file
    is not modified.  Repeat scans of the same URL are not copied, which keeps the
    database small.

    Returns:
        ``{table: {"added": rows added, "urls": URLs that now have a result}}``
    """
    for path in (older_path, current_path):
        if problems := find_problems(path):
            raise ValueError(f"{path}: {problems[0]}")
    older = sqlite3.connect(f"{older_path.resolve().as_uri()}?mode=ro", uri=True)
    current = sqlite3.connect(current_path)
    try:
        report = {}
        with current:
            for table in MERGE_TABLES:
                report[table] = _merge_table(older, current, table)
    finally:
        older.close()
        current.close()
    return report


def _merge_table(
    older: sqlite3.Connection, current: sqlite3.Connection, table: str
) -> dict[str, int]:
    """Merge one table; see ``merge``."""
    info = f'PRAGMA table_info("{table}")'
    older_columns = {row[1] for row in older.execute(info)}
    columns = [row[1] for row in current.execute(info) if row[1] in older_columns]
    if not columns:
        return {"added": 0, "urls": 0}

    keys = f'SELECT url, country_code FROM "{table}"'
    present = set(current.execute(keys))
    newest: dict[tuple[str, str], tuple[str, int]] = {}
    for rowid, url, country_code, scanned_at in older.execute(
        f'SELECT rowid, url, country_code, scanned_at FROM "{table}" NOT INDEXED'
    ):
        key = (url, country_code)
        found = (scanned_at or "", rowid)
        if key not in present and found > newest.get(key, ("", 0)):
            newest[key] = found

    names = ", ".join(f'"{column}"' for column in columns)
    marks = ", ".join("?" for _ in columns)
    before = current.total_changes
    for _, rowid in sorted(newest.values(), key=lambda found: found[1]):
        row = older.execute(
            f'SELECT {names} FROM "{table}" WHERE rowid = ?', (rowid,)
        ).fetchone()
        current.execute(f'INSERT INTO "{table}" ({names}) VALUES ({marks})', row)
    return {
        "added": current.total_changes - before,
        "urls": len(present) + len(newest),
    }


def main(argv: list[str] | None = None) -> int:
    """Run the requested command and return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    latest = commands.add_parser("latest", help="print the newest usable run ID")
    latest.add_argument("--branch", required=True)
    check = commands.add_parser("check", help="fail if the database is damaged")
    check.add_argument("database", type=Path)
    copy = commands.add_parser("snapshot", help="copy a database that may be in use")
    copy.add_argument("source", type=Path)
    copy.add_argument("target", type=Path)
    fix = commands.add_parser("repair", help="rebuild a damaged database")
    fix.add_argument("source", type=Path)
    fix.add_argument("target", type=Path)
    add = commands.add_parser("merge", help="fill gaps from an older database")
    add.add_argument("older", type=Path)
    add.add_argument("current", type=Path)
    args = parser.parse_args(argv)

    if args.command == "latest":
        run_id = latest_run_id(json.load(sys.stdin), args.branch)
        if run_id is not None:
            print(run_id)
        return 0

    if args.command == "snapshot":
        try:
            snapshot(args.source, args.target)
        except (OSError, sqlite3.DatabaseError) as exc:
            print(f"Database problem: {exc}", file=sys.stderr)
            return 1
        return 0

    if args.command == "check":
        problems = find_problems(args.database)
        for problem in problems:
            print(f"Database problem: {problem}", file=sys.stderr)
        return 1 if problems else 0

    if args.command == "merge":
        for table, result in merge(args.older, args.current).items():
            print(
                f"{table}: added {result['added']:,} older results, "
                f"{result['urls']:,} URLs now have a result"
            )
        return 0

    for table, result in repair(args.source, args.target).items():
        expected = result["expected"]
        listed = "unreadable" if expected is None else f"{expected:,}"
        print(f"{table}: copied {result['copied']:,} rows (index lists {listed})")
    problems = find_problems(args.target)
    for problem in problems:
        print(f"Database problem: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
