"""Isolated tests for local_stack/inventory/read_only_refresh.py (ID06 review, #183).

Runs on Linux CI with temporary directories only. Proves logic, not live
Windows/G:-mount behaviour.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sqlite3
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "local_stack" / "inventory" / "read_only_refresh.py"


def load_module():
    spec = importlib.util.spec_from_file_location("read_only_refresh", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_tree(root: pathlib.Path, names: list[str]) -> None:
    for n in names:
        p = root / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(n, encoding="utf-8")


def write_cfg(tmp: pathlib.Path, sources: list[pathlib.Path], db: pathlib.Path, max_files: int = 1000) -> pathlib.Path:
    cfg = tmp / "cfg.json"
    cfg.write_text(json.dumps({"mode": "read_only", "database": str(db),
                               "max_files_per_source": max_files,
                               "sources": [str(s) for s in sources]}), encoding="utf-8")
    return cfg


def run_once(cfg: pathlib.Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--config", str(cfg), "--once"],
                          capture_output=True, text=True, timeout=60)


def q(db: pathlib.Path, sql: str, args: tuple = ()) -> list:
    con = sqlite3.connect(str(db))
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


@pytest.fixture()
def env(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    db = tmp_path / "state" / "inv.sqlite"
    return tmp_path, src, db


def test_first_scan_ok(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b/c.md", "b/d/e.md"])
    r = run_once(write_cfg(tmp, [src], db))
    assert r.returncode == 0, r.stderr
    assert q(db, "SELECT count(*) FROM items")[0][0] == 3
    assert q(db, "SELECT status FROM sources") == [("OK",)]
    assert q(db, "SELECT status, items, errors FROM runs") == [("OK", 3, 0)]


def test_delta_add_modify_delete(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b.md"])
    cfg = write_cfg(tmp, [src], db)
    assert run_once(cfg).returncode == 0
    (src / "a.md").write_text("changed-longer", encoding="utf-8")
    (src / "b.md").unlink()
    make_tree(src, ["c.md"])
    assert run_once(cfg).returncode == 0
    rows = dict(q(db, "SELECT relative_path, size_bytes FROM items"))
    assert rows == {"a.md": len("changed-longer"), "c.md": len("c.md")}


def test_idempotent_rerun(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b.md"])
    cfg = write_cfg(tmp, [src], db)
    run_once(cfg)
    before = q(db, "SELECT source_id, relative_path, size_bytes, mtime_ns FROM items ORDER BY 2")
    assert run_once(cfg).returncode == 0
    assert q(db, "SELECT source_id, relative_path, size_bytes, mtime_ns FROM items ORDER BY 2") == before
    assert q(db, "SELECT count(*) FROM runs")[0][0] == 2


def test_unavailable_mount_retains_rows(env):
    tmp, src, db = env
    make_tree(src, ["a.md"])
    cfg = write_cfg(tmp, [src], db)
    run_once(cfg)
    src.rename(tmp / "unmounted")
    r = run_once(cfg)
    assert r.returncode == 2
    assert q(db, "SELECT status FROM sources") == [("UNAVAILABLE",)]
    assert q(db, "SELECT count(*) FROM items")[0][0] == 1


def test_partial_scan_keeps_stale_rows(env, monkeypatch):
    tmp, src, db = env
    make_tree(src, ["a.md", "b.md"])
    mod = load_module()
    con = mod.open_db(db)
    mod.scan(con, src, "t1", 1000)
    con.commit()
    (src / "a.md").unlink()
    real_stat = pathlib.Path.stat

    def flaky(self, *a, **k):
        if self.name == "b.md":
            raise PermissionError("denied")
        return real_stat(self, *a, **k)

    monkeypatch.setattr(pathlib.Path, "stat", flaky)
    n, e = mod.scan(con, src, "t2", 1000)
    con.commit()
    con.close()
    assert e == 1
    assert q(db, "SELECT status FROM sources") == [("PARTIAL",)]
    assert q(db, "SELECT count(*) FROM items")[0][0] == 2  # no prune on error


def test_exactly_max_files_is_ok(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b.md", "c.md"])
    r = run_once(write_cfg(tmp, [src], db, max_files=3))
    assert r.returncode == 0, r.stdout + r.stderr
    assert q(db, "SELECT status FROM sources") == [("OK",)]


def test_overflow_is_partial_without_prune(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b.md", "c.md", "d.md"])
    r = run_once(write_cfg(tmp, [src], db, max_files=3))
    assert r.returncode == 2
    assert q(db, "SELECT status FROM sources") == [("PARTIAL",)]


def test_db_inside_source_rejected(env):
    tmp, src, db = env
    r = run_once(write_cfg(tmp, [src], src / "inv.sqlite"))
    assert r.returncode != 0 and "must not reside" in r.stderr


def test_mode_must_be_read_only(env):
    tmp, src, db = env
    cfg = tmp / "bad.json"
    cfg.write_text(json.dumps({"mode": "write", "database": str(db), "sources": [str(src)]}))
    r = run_once(cfg)
    assert r.returncode != 0 and "read_only" in r.stderr


def test_source_not_modified(env):
    tmp, src, db = env
    make_tree(src, ["a.md", "b/c.md"])
    snap = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in src.rglob("*")}
    run_once(write_cfg(tmp, [src], db))
    assert {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in src.rglob("*")} == snap


def test_crash_is_recorded_as_failed(env, monkeypatch):
    tmp, src, db = env
    make_tree(src, ["a.md"])
    mod = load_module()

    def boom(*a, **k):
        raise RuntimeError("disk gone")

    monkeypatch.setattr(mod, "scan", boom)
    monkeypatch.setattr(sys, "argv", ["x", "--config", str(write_cfg(tmp, [src], db)), "--once"])
    rc = mod.main()
    assert rc == 3
    assert q(db, "SELECT status FROM runs") == [("FAILED",)]


def test_single_instance_lock(env):
    tmp, src, db = env
    make_tree(src, ["a.md"])
    mod = load_module()
    lock = mod.acquire_lock(db)
    try:
        r = run_once(write_cfg(tmp, [src], db))
        assert r.returncode == 4 and "ALREADY_RUNNING" in r.stdout
    finally:
        lock.close()
    assert run_once(write_cfg(tmp, [src], db)).returncode == 0


def test_running_row_visible_during_run(env, monkeypatch):
    tmp, src, db = env
    make_tree(src, ["a.md"])
    mod = load_module()
    seen = []
    real = mod.scan

    def spy(con, root, run_time, max_files):
        seen.append(q(db, "SELECT status FROM runs"))
        return real(con, root, run_time, max_files)

    monkeypatch.setattr(mod, "scan", spy)
    monkeypatch.setattr(sys, "argv", ["x", "--config", str(write_cfg(tmp, [src], db)), "--once"])
    assert mod.main() == 0
    assert seen == [[("RUNNING",)]]
