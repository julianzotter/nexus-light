#!/usr/bin/env python3
"""NEXUS Empfaenger-ACK: macht fehlende Quittungen im WORK-Ordner sichtbar.

Regel (ID01-Vorgabe 2026-12-05): Ein Auftrag gilt erst als uebergeben, wenn der
Empfaenger nachweislich quittiert hat. Dieses Skript liest nur und schreibt
ausschliesslich die Ergebnisdatei (--out).

Eingabe (eine von beiden):
  --dir PFAD      lokaler WORK-Ordner (z. B. Drive-Spiegel); Schluessel = Dateiname
  --listing JSON  Liste von Objekten {id, title, createdTime, text?} (z. B. aus Drive)

Algorithmus:
  1. AUFTRAG  = Datei, deren Titel einen Empfaenger nennt (TO-ID##, AN-ID##,
                FUER-ID##) oder ein Auftragswort traegt (WO, WORKORDER, AUFTRAG,
                DISPATCH, HANDOFF, REVIEW-REQUEST) und im Text "ID##" als
                Empfaenger nennt ("an: ID06", "to: ID06", "empfaenger: ID06").
  2. QUITTUNG = Datei mit ACK, RECEIPT, QUITTUNG oder RESULT im Titel, deren
                Text die ID oder den Titel des Auftrags woertlich enthaelt und
                deren Absender-Rolle (ID## nach dem Zeitstempel) ein Empfaenger ist.
  3. Status je Auftrag und Empfaenger: ACKED | MISSING | OVERDUE (aelter als --max-age-min).
Exit: 0 = alles quittiert, 1 = mindestens eine Quittung fehlt, 2 = Eingabefehler.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "nexus-ack-status/1"
ADDRESSED_RE = re.compile(r"(?:TO|AN|FUER|FÜR)[-_ ]?(ID\d{2})", re.I)
ORDER_RE = re.compile(r"(?<![A-Z0-9])(WO|WORKORDER|WORK-ORDER|AUFTRAG|DISPATCH|HANDOFF|REVIEW-REQUEST)(?![A-Z0-9])", re.I)
ACK_RE = re.compile(r"(?<![A-Z0-9])(ACK|RECEIPT|QUITTUNG|RESULT)(?![A-Z0-9])", re.I)
SENDER_RE = re.compile(r"^\d{2}_\d{2}_\d{2}(?:_\d{4,6})?_(ID\d{2})_")
BODY_RECIPIENT_RE = re.compile(
    r"^\s*(?:an|to|empf(?:ae|ä)nger|recipient|executor|ausf(?:ue|ü)hrend(?:er)?)\s*[:=]\s*(.+)$", re.I | re.M)
ROLE_RE = re.compile(r"ID\d{2}")
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml"}
MAX_TEXT_BYTES = 200_000


def parse_time(value: str) -> datetime:
    """ISO-8601 -> aware UTC datetime."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def load_dir(path: Path) -> list[dict]:
    """Direkte Kinder eines lokalen Ordners als Listing (kein rekursiver Lauf)."""
    items = []
    for p in sorted(path.iterdir()):
        if not p.is_file():
            continue
        text = ""
        if p.suffix.lower() in TEXT_SUFFIXES:
            text = p.read_bytes()[:MAX_TEXT_BYTES].decode("utf-8", errors="replace")
        created = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
        items.append({"id": p.name, "title": p.name, "createdTime": created, "text": text})
    return items


def sender_of(title: str) -> str | None:
    m = SENDER_RE.match(title)
    return m.group(1).upper() if m else None


def recipients_of(item: dict) -> list[str]:
    """Empfaenger-Rollen eines Auftrags; leer = kein Auftrag."""
    title, text = item["title"], item.get("text") or ""
    if ACK_RE.search(title):
        return []
    found = {m.upper() for m in ADDRESSED_RE.findall(title)}
    if not found and ORDER_RE.search(title):
        for line in BODY_RECIPIENT_RE.findall(text):
            found |= {r.upper() for r in ROLE_RE.findall(line)}
    found.discard(sender_of(title) or "")
    return sorted(found)


def find_ack(order: dict, recipient: str, items: list[dict]) -> dict | None:
    """Aelteste Quittung des Empfaengers, die den Auftrag woertlich nennt."""
    hits = []
    for it in items:
        if it["id"] == order["id"] or not ACK_RE.search(it["title"]):
            continue
        if sender_of(it["title"]) != recipient:
            continue
        text = it.get("text") or ""
        if order["id"] in text or order["title"] in text:
            hits.append(it)
    return min(hits, key=lambda i: parse_time(i["createdTime"])) if hits else None


def evaluate(items: list[dict], now: datetime, max_age_min: int) -> dict:
    rows = []
    for order in items:
        for recipient in recipients_of(order):
            created = parse_time(order["createdTime"])
            ack = find_ack(order, recipient, items)
            if ack:
                delay = (parse_time(ack["createdTime"]) - created).total_seconds() / 60
                status, age = "ACKED", round(delay, 1)
            else:
                age = round((now - created).total_seconds() / 60, 1)
                status = "OVERDUE" if age > max_age_min else "MISSING"
            rows.append({"order_id": order["id"], "order_title": order["title"],
                         "sender": sender_of(order["title"]), "recipient": recipient,
                         "status": status, "minutes": age,
                         "ack_id": ack["id"] if ack else None,
                         "ack_title": ack["title"] if ack else None})
    counts = {s: sum(r["status"] == s for r in rows) for s in ("ACKED", "MISSING", "OVERDUE")}
    overall = "GREEN" if not counts["MISSING"] and not counts["OVERDUE"] else (
        "RED" if counts["OVERDUE"] else "YELLOW")
    return {"schema": SCHEMA, "generated_at": now.isoformat(timespec="seconds"),
            "max_age_min": max_age_min, "files_checked": len(items),
            "overall": overall, "counts": counts, "orders": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--dir")
    src.add_argument("--listing")
    ap.add_argument("--max-age-min", type=int, default=60)
    ap.add_argument("--now", help="ISO-Zeit fuer reproduzierbare Laeufe")
    ap.add_argument("--out", help="Ergebnisdatei (JSON); ohne Angabe nur stdout")
    a = ap.parse_args(argv)
    try:
        items = load_dir(Path(a.dir)) if a.dir else json.loads(Path(a.listing).read_text(encoding="utf-8"))
        now = parse_time(a.now) if a.now else datetime.now(timezone.utc)
        result = evaluate(items, now, a.max_age_min)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"work_ack_status: input error: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result["overall"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
