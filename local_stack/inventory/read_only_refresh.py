"""NEXUS independent read-only workstation inventory agent (stdlib only).

Sources: local mounted directories. No cloud credentials, writes to source,
MCP commands or shared SQLite files. Each host owns its own SQLite snapshot.

v0.2 (ID06 review #183): per-source commits, visible RUNNING/FAILED runs,
single-instance lock, crash-safe loop, max-files off-by-one, lstat inside
error handling, schema version 2 (runs.error).
Exit codes: 0 OK, 2 PARTIAL/UNAVAILABLE, 3 FAILED, 4 ALREADY_RUNNING.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import stat as stat_mod
import sys
import time
from datetime import datetime, timezone
from typing import IO

SCHEMA = 2
EXIT_OK, EXIT_PARTIAL, EXIT_FAILED, EXIT_LOCKED = 0, 2, 3, 4


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def hostname() -> str:
    return socket.gethostname()


def open_db(path: pathlib.Path) -> sqlite3.Connection:
    """Open (and migrate) the per-host DB. Caller commits explicitly."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=15)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=15000")
    con.executescript("""
      CREATE TABLE IF NOT EXISTS sources (
        source_id TEXT PRIMARY KEY, path TEXT NOT NULL, kind TEXT NOT NULL,
        status TEXT NOT NULL, checked_at TEXT NOT NULL, error TEXT);
      CREATE TABLE IF NOT EXISTS items (
        source_id TEXT NOT NULL, relative_path TEXT NOT NULL,
        size_bytes INTEGER NOT NULL, mtime_ns INTEGER NOT NULL,
        observed_at TEXT NOT NULL,
        PRIMARY KEY (source_id, relative_path));
      CREATE TABLE IF NOT EXISTS runs (
        run_id TEXT PRIMARY KEY, host TEXT NOT NULL, started_at TEXT NOT NULL,
        finished_at TEXT, status TEXT NOT NULL, sources INTEGER DEFAULT 0,
        items INTEGER DEFAULT 0, errors INTEGER DEFAULT 0);
    """)
    cols = {r[1] for r in con.execute("PRAGMA table_info(runs)")}
    if "error" not in cols:  # schema 1 -> 2, additive only
        con.execute("ALTER TABLE runs ADD COLUMN error TEXT")
    con.execute(f"PRAGMA user_version={SCHEMA}")
    con.commit()
    return con


class _Lock:
    """Advisory lock file next to the DB; released by the OS on process exit."""

    def __init__(self, fh: IO[bytes]):
        self.fh = fh

    def close(self) -> None:
        self.fh.close()


def acquire_lock(db: pathlib.Path) -> _Lock | None:
    db.parent.mkdir(parents=True, exist_ok=True)
    fh = open(db.with_suffix(db.suffix + ".lock"), "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return _Lock(fh)


def source_id(path: pathlib.Path) -> str:
    return hashlib.sha256(str(path).casefold().encode("utf-8")).hexdigest()[:20]


def _set_source(con: sqlite3.Connection, sid: str, root: pathlib.Path, status: str,
                run_time: str, error: str | None) -> None:
    con.execute("INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?,?)",
                (sid, str(root), "directory", status, run_time, error))


def _walk(con: sqlite3.Connection, root: pathlib.Path, sid: str, run_time: str,
          max_files: int) -> tuple[int, int]:
    """Upsert regular files; raise OverflowError above max_files."""
    count = errors = 0

    def walk_error(_exc: OSError) -> None:
        nonlocal errors
        errors += 1

    for base, dirs, files in os.walk(root, onerror=walk_error, followlinks=False):
        dirs[:] = [d for d in dirs if not pathlib.Path(base, d).is_symlink()]
        for name in files:
            file = pathlib.Path(base, name)
            try:
                st = file.lstat()
                if not stat_mod.S_ISREG(st.st_mode):
                    continue  # symlinks, devices, sockets
                if count >= max_files:
                    raise OverflowError(f"max-files {max_files} exceeded; refusing partial prune")
                con.execute("INSERT INTO items VALUES (?,?,?,?,?) ON CONFLICT(source_id,relative_path) "
                            "DO UPDATE SET size_bytes=excluded.size_bytes, mtime_ns=excluded.mtime_ns, "
                            "observed_at=excluded.observed_at",
                            (sid, file.relative_to(root).as_posix(), st.st_size, st.st_mtime_ns, run_time))
                count += 1
            except (OSError, ValueError):
                errors += 1
    return count, errors


def scan(con: sqlite3.Connection, root: pathlib.Path, run_time: str, max_files: int) -> tuple[int, int]:
    """Scan one source and commit. Prune deletions only after a clean, complete scan."""
    sid = source_id(root)
    if not root.is_dir():
        _set_source(con, sid, root, "UNAVAILABLE", run_time, "not mounted or inaccessible")
        con.commit()
        return 0, 1
    try:
        count, errors = _walk(con, root, sid, run_time, max_files)
        if errors == 0:
            con.execute("DELETE FROM items WHERE source_id=? AND observed_at<>?", (sid, run_time))
        status = "OK" if errors == 0 else "PARTIAL"
        error = None if errors == 0 else f"{errors} filesystem errors; stale items retained"
    except OverflowError as exc:
        count, status, error, errors = max_files, "PARTIAL", str(exc), 1
    _set_source(con, sid, root, status, run_time, error)
    con.commit()
    return count, errors


def load_config(p: argparse.ArgumentParser, args: argparse.Namespace) -> tuple[pathlib.Path, list[pathlib.Path], int]:
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    if cfg.get("mode") != "read_only":
        p.error("config mode must be read_only")
    db = pathlib.Path(os.path.expandvars(cfg["database"])).expanduser().resolve()
    sources = [pathlib.Path(os.path.expandvars(x)).expanduser() for x in cfg["sources"]]
    max_files = int(cfg.get("max_files_per_source", 100000))
    if not 1 <= max_files <= 1000000 or args.interval < 30:
        p.error("invalid limits")
    for root in sources:
        if root.resolve() == db or db.is_relative_to(root.resolve()):
            p.error("database must not reside in a scanned source tree")
    return db, sources, max_files


def run_cycle(db: pathlib.Path, sources: list[pathlib.Path], max_files: int) -> int:
    """One refresh. RUNNING row is committed first; failures end as FAILED, never vanish."""
    start, host = utc(), hostname()
    run_id = f"{host}-{time.time_ns()}"
    con = open_db(db)
    total = errors = 0
    try:
        con.execute("INSERT INTO runs(run_id,host,started_at,status) VALUES(?,?,?,?)",
                    (run_id, host, start, "RUNNING"))
        con.commit()
        try:
            for root in sources:
                n, e = scan(con, root, start, max_files)
                total, errors = total + n, errors + e
            status, err, rc = ("OK", None, EXIT_OK) if not errors else ("PARTIAL", None, EXIT_PARTIAL)
        except Exception as exc:  # noqa: BLE001 - record, never lose the run
            con.rollback()
            status, err, rc = "FAILED", f"{type(exc).__name__}: {exc}", EXIT_FAILED
        con.execute("UPDATE runs SET finished_at=?, status=?, sources=?, items=?, errors=?, error=? WHERE run_id=?",
                    (utc(), status, len(sources), total, errors, err, run_id))
        con.commit()
    finally:
        con.close()
    print(json.dumps({"run_id": run_id, "host": host, "status": status, "items": total,
                      "errors": errors, "error": err, "db": str(db)}, ensure_ascii=False), flush=True)
    return rc


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, type=pathlib.Path)
    p.add_argument("--once", action="store_true")
    p.add_argument("--interval", type=int, default=900)
    args = p.parse_args()
    db, sources, max_files = load_config(p, args)
    lock = acquire_lock(db)
    if lock is None:
        print(json.dumps({"status": "ALREADY_RUNNING", "db": str(db)}), flush=True)
        return EXIT_LOCKED
    try:
        while True:
            try:
                rc = run_cycle(db, sources, max_files)
            except sqlite3.Error as exc:  # DB unusable for this cycle; loop survives
                print(json.dumps({"status": "FAILED", "error": f"sqlite: {exc}"}), flush=True)
                rc = EXIT_FAILED
            if args.once:
                return rc
            time.sleep(args.interval)
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
