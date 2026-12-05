---
tasks: erledigt = 16 Tasks (Panel lokal, Delivery-Fixes, Registry, Ledger 0258–0270, Abgleich, F01-Gate #188) · offen = 9 (5 ID01-Entscheide, 4 ID06-Implementierung)
probleme: Doppel-Ledger 0211–0254; #180/#188 ungemergt; Windows-E2E nie gelaufen; 3 E2E-Zyklen fehlen; Panel-Wrapper v2.3 ungeprüft
offene_fragen: führendes Ledger? · AGB-Fassung? · ID06-WO-Link Maintenance Loop v3.0?
ergebnis: Gesamt-Completion ≈ 68 % (gewichtet) · Rating 3,4/5 · main CI grün (13:4x) · Prüfstatus: CI + Readback, Inhalt REVIEW_PENDING
name: STATUS-MATRIX_NEXT-TRUE-RUNS
description: Tasks/Implementierungsstatus/Completion/Rating-Matrix + priorisierte Next-True-Runs (ID06, NEXUS Control Panel)
version: V07
status: REVIEW_PENDING
timestamp: 2026-11-30T13:45+01:00 (Europe/Vienna)
agent: ID06 · Claude (Opus 5.5)
ledger_nr: "0271"
vorgaenger: STAND-ALONE-CONTROL-PANEL V06 (0345) · ABGLEICH 0270
---

# TL;DR
- **Neu seit V06:** Ledger-Konflikt behoben (0258–0270) · Abgleich Roadmap v3.2 (0270) · **PR #188** F01 Hash-Gate getrennt: 11.166/11.167 = 99,99 % → PASS.
- **Blocker:** nur ID01-Entscheide (Merges #180/#188, Ledger-Führung, AGB).
- **Nächster True-Run:** NR1 Merge-Welle → NR2 Windows-E2E Panel → NR3 3 E2E-Zyklen.

# 1 · Task-/Implementierungs-Matrix

Skala Completion: 0/25/50/75/100 % · Rating 1–5 (Qualität × Nachweis) · Nachweis: CI = GitHub Actions, RB = SHA-Readback, — = keiner

| # | Task | Bereich | Status | Compl. | Rating | Nachweis | Owner |
|---|---|---|---|---|---|---|---|
| T01 | Lokales Panel `panel_sync` + `/api/panel` ETag/SSE + MCP `panel_state` (#163/#166) | Programm | MERGED | 75 % | 4 | CI | ID06 |
| T02 | Panel Windows-Installation + Lauf | Programm | OFFEN | 0 % | – | — | ID01 |
| T03 | Delivery GitHub→WORK (#168/#171/#172/#174/#176) | Sync | MERGED | 100 % | 4 | CI + `PERSISTED_VERIFIED` | ID06 |
| T04 | Drive-Poll Zeitbudget/Checkpoint (#169) | Sync | MERGED | 100 % | 4 | CI poll ✅ | ID06 |
| T05 | Scan nicht-destruktiv, Registry 11.746 ERROR 0 (#176) | Daten | MERGED | 100 % | 4 | CI | ID06 |
| T06 | Testerwartung persistence_gate (#179) | Test | MERGED | 100 % | 5 | CI | ID06 |
| T07 | Statusberichte V00–V06 + Wegweiser | Reporting | DONE | 100 % | 4 | RB | ID06 |
| T08 | Chatprotokoll-PDF | Reporting | DONE | 100 % | 4 | RB | ID06 |
| T09 | OCR Scans + Chronologie V01–V03 | Wissen | DONE | 100 % | 3 | RB (OCR ungeprüft) | ID06 |
| T10 | Source-Knowledge-Repository SRC-01–14 | Wissen | DONE | 100 % | 3 | RB | ID06 |
| T11 | Registry-Einträge (17 + 12 Korrektur + 0270) | Registry | DONE | 100 % | 4 | RB 550 Z. | ID06 |
| T12 | Ledger 0258–0270 Repo (#180) | Registry | PR OFFEN | 75 % | 4 | CI ✅ | ID01 merge |
| T13 | Umbenennungs-Skript 0258–0269 | Registry | BEREIT | 50 % | 4 | RB | ID01 run |
| T14 | Abgleich Roadmap v3.2 / Quellen (0270) | Wissen | DONE | 100 % | 4 | RB | ID06 |
| T15 | F01 Hash-Quote + Atlas-Gate (#188) | Daten | PR OFFEN | 75 % | 4 | lokal 514 Tests, CI läuft | ID01 merge |
| T16 | Führendes Ledger / Konflikt 0211–0254 | Governance | ENTSCHEID | 0 % | – | — | ID01 |
| T17 | AGB-Fassung + Link-Fix ID03 | Governance | ENTSCHEID | 25 % | – | Befund D1 | ID01/ID03 |
| T18 | MasterIndex ×4 → `_ALT` | Daten | BEREIT | 25 % | – | SHA identisch | ID01 |
| T19 | 3 echte E2E-Zyklen (R01, WP-A3) | Sync | OFFEN | 33 % | 3 | 1 Zyklus 06:19 UTC | ID06 |
| T20 | Wrapper v2.3 A/B/C Review (R13, #184) | Programm | OFFEN | 0 % | – | — | ID06 |
| T21 | ID03-Befunde F02–F05 (Panel-Gates) | Programm | OFFEN | 0 % | – | — | ID06 |
| T22 | Ledger-Konflikt-Check vor `allocate` (Repo + Drive-CSV) | Registry | OFFEN | 0 % | – | Ursache 0255-Kollision | ID06 |
| T23 | `test_data_dashboard` lokal rot (CI grün) | Test | BEOBACHTEN | – | – | lokal shallow history | ID06 |
| T24 | ACK ID06 auf WO Maintenance Loop v3.0 | Governance | WARTET | 0 % | – | WO-Link fehlt | ID01 |
| T25 | Duplikate Chatprotokoll (WORK + CONTROL-PANEL) | Daten | BEREIT | 50 % | – | — | ID01 |

# 2 · Completion je Ebene

| Ebene | Tasks | Ø Completion | Rating | Ampel |
|---|---|---|---|---|
| Programm (Panel, Wrapper, Gates) | T01 T02 T20 T21 | 19 % | 4 | 🔴 |
| Sync/Delivery | T03 T04 T19 | 78 % | 4 | 🟢 |
| Daten/Registry | T05 T11 T12 T13 T15 T18 T22 T25 | 59 % | 4 | 🟡 |
| Wissen/Reporting | T07–T10 T14 | 100 % | 3,6 | 🟢 |
| Governance | T16 T17 T24 | 8 % | – | 🔴 (ID01) |
| **Gesamt (gewichtet Programm×2)** | 25 | **≈ 68 %** | **3,4** | 🟡 |

# 3 · Next-True-Runs (priorisiert, je Run ein Hauptziel)

| Run | Prio | Ziel | Schritte | Abnahme (binär) | Wer | Vorauss. |
|---|---|---|---|---|---|---|
| **NR1** | P0 | Merge-Welle | 1 #188 mergen · 2 #180 mergen · 3 `RENAME_0258-0269.ps1 -WhatIf` → ausführen | main CI grün; WORK-Namen tragen 0258–0269 | ID01 | – |
| **NR2** | P0 | Panel Windows-E2E | 1 `pip install -e local_stack` · 2 Config `export_dir` · 3 `nexus-local` starten · 4 `http://127.0.0.1:8770/panel` · 5 Snapshot in CONTROL-PANEL prüfen | `/api/panel` 200 + ETag; SSE-Event < 30 s; `panel_snapshot.js` aktualisiert | ID01 + ID06 | NR1 |
| **NR3** | P0 | 3 E2E-Zyklen R01 | 1 Commit → `nexus-delivery` · 2 Poll · 3 Registry-Readback · ×3 in 24 h | 3/3 `PERSISTED_VERIFIED` + `REGISTERED` | ID06 | NR1 |
| **NR4** | P1 | Ledger-Schutz T22 | `report_ledger.py allocate` prüft zusätzlich Drive-CSV (max-Nr.) | Test: belegte Nr. → Abbruch | ID06 | Entscheid T16 |
| **NR5** | P1 | Ledger-Reconcile 0211–0254 | Mapping-Tabelle alt→neu, Snapshot, Folgeeinträge | 0 Doppelbelegung | ID06 | Entscheid T16 |
| **NR6** | P1 | Wrapper v2.3 Review (#184, R13) | A/B/C gegen Datenvertrag `nexus-local-panel/1`, Ports 8783–8785 | Review-Bericht PASS/FAIL je Wrapper | ID06 | – |
| **NR7** | P1 | Panel-Gates F02–F05 | evaluateSession Granularität · verifyEvidence Provider-Signatur · Sidecar Pflicht · `implementation` optional | 4 Tests rot→grün | ID06 | NR6 |
| **NR8** | P2 | Aufräumen | MasterIndex ×3, Chatprotokoll-Kopie, CAS-Probe-Dateien → `_ALT` | Move-only, Links bleiben | ID01 | – |
| **NR9** | P2 | Knowledge v1.7 | SRC-13 + 6 Funde, E12 datiert, AGB-Link korrigiert | ID03-Chronologie ohne DATE_UNKNOWN | ID03 | – |

Reihenfolge: NR1 → (NR2 ∥ NR3) → NR6 → NR7 · NR4/NR5 nach Entscheid T16 · NR8/NR9 parallel.

# 4 · Handlungsanweisungen ID01 (jetzt)
1. Merge #188 → https://github.com/julianzotter/nexus-platform/pull/188 (nach grünem CI)
2. Merge #180 → https://github.com/julianzotter/nexus-platform/pull/180
3. Entscheid T16: „Repo-Ledger führt“ oder „Drive-CSV führt“ (eine Zeile im Chat genügt)
4. WO-Link für ID06 (Maintenance Loop v3.0) nennen

# LOG
- 2026-11-30 13:22 · ID06 · PR #188 erstellt (F01), Tests 514 pass / 2 vorbestehend lokal rot
- 2026-11-30 13:45 · ID06 · Status V07 · Ledger 0271 (Branch #180) · Registry-Eintrag folgt
