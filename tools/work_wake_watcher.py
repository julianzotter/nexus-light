#!/usr/bin/env python3
"""NEXUS Weck-Waechter: findet unquittierte Auftraege im WORK-Ordner und weckt den Empfaenger.

Version 0.2.0 (ID06, 2026-12-07). Ersetzt den Entwurf nexus_work_watcher.py v0.1.0 (2026-12-01),
der eine eigene Konvention (Frontmatter `to:`) nutzte und selbst "ACK" protokollierte.

Regeln:
- Auftrag/Quittung erkennt ausschliesslich tools/work_ack_status.py (TO-ID## im Titel,
  ACK-Datei des Empfaengers, die den Auftrag woertlich nennt). Keine zweite Konvention.
- Das Skript schreibt NIE eine ACK-Datei (_AGBS v007.3 §10: kein ACK ohne echte Antwort).
  Es schreibt nur sein Weck-Protokoll (--wake-log, append-only) und seinen Zustand (--state).
- Nichts loeschen, nichts in WORK schreiben, keine E-Mails.
- Leerlauf: unveraenderter Ordner -> nur Verzeichnis-Metadaten, kein Dateiinhalt, kein LLM.

Betrieb (Windows-Aufgabe, 1x pro Minute, ausserhalb jeder Agent-Sandbox):
  schtasks /create /tn NEXUS-WAKE-WATCHER /sc minute /mo 1 /tr ^
    "py C:\\NEXUS\\nexus-light\\tools\\work_wake_watcher.py --dir \"G:\\Meine Ablage\\_developement\\LLM-LOCAL-SSOT\\WORK\" --state C:\\NEXUS\\wake_state.json --wake-log C:\\NEXUS\\wake_log.jsonl"
Exit: 0 = Lauf ok (IDLE/BASELINE/SCAN), 2 = Eingabefehler.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import work_ack_status as was  # noqa: E402  (einzige Quelle fuer Auftrag/Quittung)

SCHEMA = "nexus-wake-log/1"
MAX_WAKE_ATTEMPTS = 3  # ein Versuch pro Lauf, danach manuelle Prüfung im Weckprotokoll
OPEN = {"MISSING", "OVERDUE"}


def fingerprint(work: Path) -> dict[str, str]:
    """Direkte Kinder (wie work_ack_status.load_dir): Name -> mtime_ns:size. Liest keinen Inhalt."""
    out: dict[str, str] = {}
    with os.scandir(work) as it:
        for e in it:
            if e.is_file():
                st = e.stat()
                out[e.name] = f"{st.st_mtime_ns}:{st.st_size}"
    return out


def load_state(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)  # Zustand liegt lokal (nicht auf dem Drive-Stream-Laufwerk)


def open_orders(work: Path, now: datetime, max_age: int, recipients: set[str]) -> list[dict]:
    """Unquittierte Auftraege laut work_ack_status, optional auf Empfaenger gefiltert."""
    rows = was.evaluate(was.load_dir(work), now, max_age)["orders"]
    return [r for r in rows if r["status"] in OPEN and (not recipients or r["recipient"] in recipients)]


def wake(row: dict, work: Path, log: Path, on_wake: str | None, now: datetime) -> str:
    """Ein Weck-Ereignis: Protokollzeile + optional Befehl (ohne Shell) mit Auftragspfad."""
    result = "LOGGED"
    if on_wake:
        cmd = shlex.split(on_wake, posix=os.name != "nt") + [str(work / row["order_id"])]
        env = dict(os.environ, NEXUS_RECIPIENT=row["recipient"], NEXUS_ORDER=row["order_title"])
        try:
            rc = subprocess.run(cmd, env=env, timeout=120, check=False).returncode
            result = f"ON_WAKE_RC={rc}"
        except (OSError, subprocess.TimeoutExpired) as exc:
            result = f"ON_WAKE_ERROR={type(exc).__name__}"
    rec = {"schema": SCHEMA, "ts_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "event": "WAKE",
           "recipient": row["recipient"], "order_id": row["order_id"], "sender": row["sender"],
           "ack_status": row["status"], "age_min": row["minutes"], "result": result}
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return result


def run(a: argparse.Namespace, now: datetime) -> str:
    work, state_path = Path(a.dir), Path(a.state)
    current = fingerprint(work)
    recipients = {r.upper() for r in a.recipient}
    state = load_state(state_path)
    if state is None:  # Erstlauf: Bestand nur merken, Rueckstau nicht wecken
        known = [f"{r['order_id']}|{r['recipient']}" for r in open_orders(work, now, a.max_age_min, recipients)]
        save_state(state_path, {"fingerprint": current, "woken": known, "last_run": now.isoformat()})
        return f"BASELINE files={len(current)} open_known={len(known)}"
    failures = state.get("failed_attempts", {})
    retry_due = any(count < MAX_WAKE_ATTEMPTS for count in failures.values())
    if current == state["fingerprint"] and not retry_due:
        state["last_run"] = now.isoformat()
        save_state(state_path, state)
        return "IDLE"
    woken, events = set(state["woken"]), 0
    still_failed = {}
    for row in open_orders(work, now, a.max_age_min, recipients):
        key = f"{row['order_id']}|{row['recipient']}"
        if key in woken:
            continue
        attempts = failures.get(key, 0)
        if attempts >= MAX_WAKE_ATTEMPTS:
            still_failed[key] = attempts
            continue
        result = wake(row, work, Path(a.wake_log), a.on_wake, now)
        events += 1
        if result in {"LOGGED", "ON_WAKE_RC=0"}:
            woken.add(key)
        else:
            still_failed[key] = attempts + 1
    save_state(state_path, {"fingerprint": current, "woken": sorted(woken), "failed_attempts": still_failed, "last_run": now.isoformat()})
    return f"SCAN files={len(current)} wake_events={events}"


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", required=True, help="WORK-Ordner (lokaler Pfad, z. B. G:)")
    ap.add_argument("--state", required=True, help="Zustandsdatei, lokal (z. B. C:\\NEXUS)")
    ap.add_argument("--wake-log", required=True, help="Weck-Protokoll JSONL (append-only)")
    ap.add_argument("--recipient", action="append", default=[], help="nur diese Rolle(n), z. B. ID07")
    ap.add_argument("--max-age-min", type=int, default=60)
    ap.add_argument("--on-wake", help="Befehl je Weck-Ereignis; Auftragspfad wird angehaengt")
    ap.add_argument("--now", help="ISO-Zeit fuer reproduzierbare Laeufe")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        now = was.parse_time(a.now) if a.now else datetime.now(timezone.utc)
        print(now.strftime("%Y-%m-%dT%H:%M:%SZ"), run(a, now))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"work_wake_watcher: error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
