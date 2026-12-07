#!/usr/bin/env python3
"""NEXUS Empfaenger-ACK: macht fehlende Quittungen im WORK-Ordner sichtbar.

Regel (ID01-Vorgabe 2026-12-05): Ein Auftrag gilt erst als uebergeben, wenn der
Empfaenger nachweislich quittiert hat. Dieses Skript liest nur und schreibt
ausschliesslich die Ergebnisdatei (--out). Es ist eine Triage ueber Dateinamen
und Text, kein signierter Empfangsnachweis.

Eingabe (eine von beiden):
  --dir PFAD      lokaler WORK-Ordner (z. B. Drive-Spiegel); Schluessel = Dateiname;
                  geprueft werden die direkten Kinder, keine Unterordner
  --listing JSON  {"complete": true|false, "items": [{id, title, createdTime,
                  text?, text_complete?}]} oder (alt) nur die Liste. Fehlt
                  "complete" bzw. "text_complete", gilt der Wert als false.

Algorithmus:
  1. AUFTRAG  = Datei, deren Titel einen Empfaenger nennt (TO-ID##, AN-ID##,
                FUER-ID##) oder ein Auftragswort traegt (WO, WORKORDER, AUFTRAG,
                DISPATCH, HANDOFF, REVIEW-REQUEST) und im Text "ID##" als
                Empfaenger nennt ("an: ID06", "to: ID06", "empfaenger: ID06").
  2. QUITTUNG = Datei mit ACK, RECEIPT, QUITTUNG oder RESULT im Titel, deren
                Absender-Rolle (ID## nach dem Zeitstempel) ein Empfaenger ist und
                deren Zeit zwischen Auftrag und Pruefzeitpunkt liegt (aeltere oder
                zukuenftige Dateien zaehlen nicht). Bezug = ID oder Titel des
                Auftrags als ganzes Token im vollstaendig gelesenen Text
                ("D1" trifft nicht "D10").
  3. Status je Auftrag und Empfaenger:
       ACKED          Quittung mit woertlichem Bezug in vollstaendigem Text
       ACK_CANDIDATE  Quittungsdatei des Empfaengers im Zeitfenster vorhanden,
                      Bezug aber nicht belegt oder Text unvollstaendig
                      -> von Hand pruefen
       MISSING        keine Quittung, Auftrag juenger als --max-age-min
       OVERDUE        keine Quittung, Auftrag aelter als --max-age-min
  4. Abdeckung = PARTIAL, wenn das Listing nicht als vollstaendig erklaert ist
     oder der Text einer entscheidungsrelevanten Datei fehlt bzw. abgeschnitten
     ist (Quittungsdatei eines Empfaengers mit offenem Auftrag; Auftragswort im
     Titel ohne Empfaenger im Titel).
  5. Gesamt: UNKNOWN_COVERAGE (Abdeckung PARTIAL) | NO_ORDERS (kein Auftrag
     gefunden) | RED (OVERDUE) | YELLOW (MISSING oder ACK_CANDIDATE) | GREEN.
     GREEN gibt es nur bei mindestens einem Auftrag, voller Abdeckung und einer
     Quittung fuer jeden Empfaenger.
Exit: 0 = GREEN, 1 = YELLOW/RED, 2 = Eingabefehler, 3 = NO_ORDERS/UNKNOWN_COVERAGE.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "nexus-ack-status/2"
ADDRESSED_RE = re.compile(r"(?:TO|AN|FUER|FÜR)[-_ ]?(ID\d{2})", re.I)
ORDER_RE = re.compile(r"(?<![A-Z0-9])(WO|WORKORDER|WORK-ORDER|AUFTRAG|DISPATCH|HANDOFF|REVIEW-REQUEST)(?![A-Z0-9])", re.I)
ACK_RE = re.compile(r"(?<![A-Z0-9])(ACK|RECEIPT|QUITTUNG|RESULT)(?![A-Z0-9])", re.I)
SENDER_RE = re.compile(r"^\d{2}_\d{2}_\d{2}(?:_\d{4,6})?_(ID\d{2})_")
BODY_RECIPIENT_RE = re.compile(
    r"^\s*(?:an|to|empf(?:ae|ä)nger|recipient|executor|ausf(?:ue|ü)hrend(?:er)?)\s*[:=]\s*(.+)$", re.I | re.M)
ROLE_RE = re.compile(r"ID\d{2}")
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml"}
MAX_TEXT_BYTES = 200_000
STATUSES = ("ACKED", "ACK_CANDIDATE", "MISSING", "OVERDUE")
EXIT_CODES = {"GREEN": 0, "YELLOW": 1, "RED": 1, "NO_ORDERS": 3, "UNKNOWN_COVERAGE": 3}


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
        text, complete = "", False
        if p.suffix.lower() in TEXT_SUFFIXES:
            with p.open("rb") as fh:
                raw = fh.read(MAX_TEXT_BYTES + 1)
            complete = len(raw) <= MAX_TEXT_BYTES  # groessere Dateien sind abgeschnitten
            text = raw[:MAX_TEXT_BYTES].decode("utf-8", errors="replace")
        created = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
        items.append({"id": p.name, "title": p.name, "createdTime": created,
                      "text": text, "text_complete": complete})
    return items


def load_listing(path: Path) -> tuple[list[dict], bool]:
    """Listing-Datei lesen; Vollstaendigkeit muss ausdruecklich erklaert sein."""
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data["items"] if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise TypeError("listing: 'items' muss eine Liste sein")
    return items, isinstance(data, dict) and data.get("complete") is True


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


def _oldest(rows: list[dict]) -> dict | None:
    return min(rows, key=lambda i: parse_time(i["createdTime"])) if rows else None


def refers_to(text: str, ref: str) -> bool:
    """Woertlicher Bezug als ganzes Token: "D1" trifft "ACK D1." aber nicht "D10"."""
    if not ref:
        return False
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(ref) + r"(?![A-Za-z0-9_])", text) is not None


def find_ack(order: dict, recipient: str, items: list[dict], now: datetime) -> tuple[dict | None, dict | None]:
    """(Quittung mit belegtem Bezug, Kandidat ohne belegten Bezug) des Empfaengers.

    Nur Dateien im Zeitfenster [Auftrag, now] zaehlen; eine aeltere Datei kann keine
    Antwort sein, eine zukuenftige ist nicht plausibel. Ein Bezug im unvollstaendig
    gelesenen Text bleibt Kandidat (Befund F-PR2-01, ID03 06.12.2026).
    """
    created = parse_time(order["createdTime"])
    hits, candidates = [], []
    for it in items:
        if it["id"] == order["id"] or not ACK_RE.search(it["title"]):
            continue
        if sender_of(it["title"]) != recipient:
            continue
        if not created <= parse_time(it["createdTime"]) <= now:
            continue
        text = it.get("text") or ""
        complete = it.get("text_complete") is True
        if complete and (refers_to(text, order["id"]) or refers_to(text, order["title"])):
            hits.append(it)
        else:
            candidates.append(it)
    return _oldest(hits), _oldest(candidates)


def order_rows(items: list[dict], now: datetime, max_age_min: int) -> list[dict]:
    """Eine Zeile je Auftrag und Empfaenger."""
    rows = []
    for order in items:
        for recipient in recipients_of(order):
            created = parse_time(order["createdTime"])
            ack, candidate = find_ack(order, recipient, items, now)
            if ack:
                status = "ACKED"
                minutes = round((parse_time(ack["createdTime"]) - created).total_seconds() / 60, 1)
            else:
                minutes = round((now - created).total_seconds() / 60, 1)
                status = "ACK_CANDIDATE" if candidate else ("OVERDUE" if minutes > max_age_min else "MISSING")
            ref = ack or candidate
            rows.append({"order_id": order["id"], "order_title": order["title"],
                         "sender": sender_of(order["title"]), "recipient": recipient,
                         "status": status, "minutes": minutes,
                         "ack_id": ref["id"] if ref else None,
                         "ack_title": ref["title"] if ref else None})
    return rows


def unreadable_relevant(items: list[dict], rows: list[dict]) -> list[str]:
    """Dateien ohne vollstaendigen Text, die ein Ergebnis aendern koennten."""
    open_recipients = {r["recipient"] for r in rows if r["status"] != "ACKED"}
    found = []
    for it in items:
        if it.get("text_complete") is True:
            continue
        title = it["title"]
        if ACK_RE.search(title):
            relevant = sender_of(title) in open_recipients
        else:
            relevant = bool(ORDER_RE.search(title)) and not ADDRESSED_RE.search(title)
        if relevant:
            found.append(it["id"])
    return sorted(found)


def evaluate(items: list[dict], now: datetime, max_age_min: int, listing_complete: bool = False) -> dict:
    rows = order_rows(items, now, max_age_min)
    counts = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    unreadable = unreadable_relevant(items, rows)
    full = listing_complete and not unreadable
    if not full:
        overall = "UNKNOWN_COVERAGE"
    elif not rows:
        overall = "NO_ORDERS"
    elif counts["OVERDUE"]:
        overall = "RED"
    elif counts["MISSING"] or counts["ACK_CANDIDATE"]:
        overall = "YELLOW"
    else:
        overall = "GREEN"
    return {"schema": SCHEMA, "generated_at": now.isoformat(timespec="seconds"),
            "max_age_min": max_age_min, "files_checked": len(items),
            "coverage": {"status": "FULL" if full else "PARTIAL",
                         "listing_complete": listing_complete,
                         "unreadable_relevant": unreadable},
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
        if a.dir:
            items, complete = load_dir(Path(a.dir)), True
        else:
            items, complete = load_listing(Path(a.listing))
        now = parse_time(a.now) if a.now else datetime.now(timezone.utc)
        result = evaluate(items, now, a.max_age_min, listing_complete=complete)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"work_ack_status: input error: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return EXIT_CODES[result["overall"]]


if __name__ == "__main__":
    sys.exit(main())
