---
tasks: erledigt = Abgleich Roadmap v3.2.0 + Knowledge-Chronologie v1.6.0 (ID03) mit ID06-Repository; Ledger-Konflikt #180 behoben (0258–0269); 4 Befunde geklärt · offen = ID01-Entscheide Ledger 0211–0254, MasterIndex-Duplikate, AGB-Fassung
probleme: zwei Ledger mit 44 Doppelbelegungen (0211–0254); AGB-Link in ID03-Dokumenten mit falscher Drive-ID; AGB-Beschreibung „Inhalt = v006“
offene_fragen: führendes Ledger (Repo-JSONL oder Drive-CSV)? · gültige AGB-Fassung v006/v007.x? · ACK auf ID06-WORK-Order Roadmap v3.0?
ergebnis: Abgleich V01 · 9 Deltas, 4 sofort geklärt, 5 an ID01/ID03 · Prüfstatus: Drive-Metadaten + SHA-256 (MasterIndex, Registry)
name: ABGLEICH_ROADMAP-v3.2_QUELLEN
description: Abgleich ID06-Quellen-Repository (0269) mit ID03 Roadmap v3.2.0 und Knowledge-Chronologie v1.6.0 (CONTROL-PANEL, Stand 30.11. 10:46)
version: V01
status: REVIEW_PENDING
timestamp: 2026-11-30T11:20+01:00 (Europe/Vienna)
agent: ID06 · Claude (Opus 5.5)
ledger_nr: "0270"
quellen:
  - CONTROL-PANEL/26_11_30_103411_ID03_NEXUS-CONTROL-PANEL_ROADMAP_v3.2.0_LEDGER-PENDING.md (24.982 B)
  - CONTROL-PANEL/26_11_30_0837_ID03_NEXUS_CONTROL_PANEL_KNOWLEDGE_CHRONOLOGIE_v1.6.0_LEDGER-PENDING.json (27.712 B)
  - CONTROL-PANEL/26_11_30_CONTROL-PANEL-Implementation-Roadmap.docx (ID03 Maintenance Loop v3.0)
  - WORK/26_11_30_0826_ID06_SOURCE-KNOWLEDGE-REPOSITORY_CHRONOLOGIE (Ledger 0269)
---

# TL;DR

- Grundbestand stimmt überein: ID03-Chronologie E01–E11 = ID06-Repository SRC-01–SRC-12 (ID03 nutzt ID06-Chronologie V03 als Quelle S07).
- **4 Deltas sofort geklärt:** AGB-404 = Tippfehler in Drive-ID · AEC-KG-SYSTEM datiert (2026-04-02) · 6 Einträge jetzt mit Drive-Beleg · #180-Ledgerkonflikt behoben (0258–0269).
- **5 Deltas offen (ID01/ID03):** Doppel-Ledger 0211–0254, MasterIndex-Duplikate, AGB-Fassung, Zählerdefinition Atlas-Gate, ID06-ACK zur WORK-Order Roadmap v3.0.

# 1 · Abgleichmatrix

| ID06 | ID03 | Thema | Abgleich |
|---|---|---|---|
| SRC-01 | E01 | GPT-Memory-Layer 2026-03-01 | ✅ gleich · ID06 mit Drive-ID 1w85taG3… → ID03 kann `REPORTED_HISTORICAL` → belegt setzen |
| SRC-02 | E12 | AEC-KG-SYSTEM v1.0 | 🟡 **ID03 `DATE_UNKNOWN`** → Drive belegt **2026-04-02** (PDF 1OBCtUFV…, Tech-Doku 1WZj7A5P…) |
| SRC-03 | E02 | Manifest 2026-04-07 | ✅ gleich · Drive 1pLH6PS5… |
| SRC-04 | E03 | AI-WSG Phase 1 2026-05-02 | ✅ gleich · beidseitig nur Scan |
| SRC-05 | E04 | Quellenliste 2026-08-14 | ✅ gleich · nur Scan |
| SRC-06 | E05 | ZC Scan Engine v2.4 2026-08-18 | ✅ gleich · ID06 zusätzlich Code + DB in Drive (1X5NaM1S…, 1zyxMgM7…) |
| SRC-07 | E06 | Builder/Perplexity 2026-08-22 | ✅ gleich |
| SRC-08 | E07 | INDEX-MASTER 2026-09-04 | ✅ gleich · beidseitig nicht als Datei gefunden |
| SRC-09 | E08 | c't Sprach-KI 09/2026 | ✅ gleich (extern) |
| SRC-10 | E09 | INVENTORY 2026-09-18 | ✅ gleich · Datei nicht gefunden |
| SRC-11 | E10 | Source Atlas QC v2.4 2026-09-21 | ✅ gleich · Drive-Verknüpfung 1S5GnpTh… |
| SRC-12 | E11 | Wissens-System Planung 2026-09-23 | ✅ gleich · Drive 1QDDrEjN… |
| SRC-13 | – | NEXUS_MASTER_SOURCE_INDEX 2026-10-17 | ➕ fehlt bei ID03 (WORK 1tFVq-3G…) |
| SRC-14 | (F01, F10) | Repo-Inventar 2026-11-30 | 🟡 Zählerdefinition, s. Delta D6 |
| – | E13–E24 | Control-Panel-Ereignisse 30.11. (v2.0–v2.2, PR #176–#179, Monitoring) | ➕ fehlen im ID06-Repository → als Ereignislinie übernommen (Abschnitt 3) |

# 2 · Deltas

| # | Delta | Befund | Status |
|---|---|---|---|
| D1 | AGB „404“ (ID03 F08, WP-A1, S20) | ID03 verlinkt `10TzHQJzmqhCjfi1CL**I**QyW4J2kyryFqg`; echte Datei `_AGBS.md` = `10TzHQJzmqhCjfi1CL**YI**QyW4J2kyryFqg` (WORK, 13.851 B, geändert 2026-11-24) | ✅ geklärt – Link korrigieren |
| D2 | AGB-Fassung | Drive-Beschreibung der Datei: „Inhalt = v006, Entwurf v007 separat (1p6MQz_a…)“; Dateitext enthält Änderungsvermerke bis v007.2 | 🟡 ID01: gültige Fassung bestätigen, Beschreibung aktualisieren |
| D3 | E12 undatiert | AEC-KG-SYSTEM v1.0 = 2026-04-02 | ✅ geklärt |
| D4 | #180 HOLD (R03) | 0255–0257 im Drive-Ledger belegt → ID06 renummeriert auf **0258–0269** (frei in beiden); Registry-Folgeeinträge version 2, Snapshot + Readback | ✅ geklärt |
| D5 | Doppel-Ledger | Repo-Nummern 0211–0254 (aus #155) sind im Drive-CSV `00_ID_LEDGER.csv` (Stand 23.11., max 0257) **alle** anders belegt (44/44) | 🔴 ID01: führendes Ledger + Reconcile |
| D6 | Atlas-Gate vs. Repo-Scan (ID03 F01) | Berechtigt. Getrennte Zähler: discovered 11.745 · hash-eligible 11.167 · hashed 11.167 (100 % der Berechtigten) · skipped 578 (570 Verknüpfungen, 8 Credentials) · error 0 · **95,08 % = hashed / discovered**. ID06-V03-Formulierung „erfüllt Gate“ war zu grob. | 🟡 Zähler in `coverage_stats` trennen (WP-A2) |
| D7 | MasterIndex ×4 (R05) | 4 Kopien `_MasterIndex.csv` byte-identisch, SHA-256 `91cd709821a05702…` (1_9rMowJ…, 1vLWzOjy…, 1TkLu8AT…, 1dF2ykGr…) | 🟡 ID01: 3 Kopien nach `_ALT` (Move-only) |
| D8 | SRC-13 + 6 Zusatzfunde | fehlen in ID03-Chronologie | 🟡 ID03: in v1.7 übernehmen |
| D9 | WORK-Order ID06 (Roadmap v3.0, „Implementierung, E2E-Tests, Regression, Sync“) | ACK 🟡 Pending; WO-Datei in WORK nicht eindeutig gefunden | 🟡 ID01: WO-Link nennen → ID06-ACK |

# 3 · Zusammengeführte Ereignislinie 30.11. (aus ID03 E13–E24 + ID06)

| Zeit | Ereignis | Quelle |
|---|---|---|
| 01:08 UTC | Drive-OAuth erneuert (ID01) | ID06 V02 |
| 03:07 | P0 Inventory (ID03) | E13 |
| 03:51 | Panel v2.0.0 Review, 12 WP | E14 |
| 06:14 | PR #176 / #177 gemergt | E15/E16 |
| 06:18–06:19 UTC | Monitor + GitHub→WORK grün | ID06 PDF 0264 |
| 07:18 | PR #178 gemergt | E20 |
| 07:20 | Chatprotokoll ID06 | 0264 |
| 07:49 | Source-Atlas-Chronologie V03 | E21 / 0268 |
| 07:58–08:08 | Panel v2.1.0 / v2.2.0 + Bridge | E22/E23 |
| 08:26 | Source-Knowledge-Repository | 0269 |
| 08:30 | PR #179 gemergt | E24 |
| 10:34 | Roadmap v3.2.0 (ID03) | – |
| 10:46 | Wrapper A/B/C v2.3.0 | – |
| 11:18 | Ledger-Fix #180 → 0258–0269, Registry version 2 | ID06 |

# 4 · Roadmap v3.2.0 – Stand je Run (Sicht ID06)

| Run | ID03-Stand | ID06-Beitrag / Delta |
|---|---|---|
| R01 CI/Delivery | PARTIAL | Delivery-Fixes #168/#171/#172/#174/#176 gemergt; GitHub→WORK grün 06:19 UTC; 3 E2E-Zyklen offen |
| R02 Windows/Sites | NOT_TESTED | UI-02 (`panel_sync`, 8770) aus #163 – Windows-Lauf offen |
| R03 Ledger | HOLD | #180 renummeriert (D4); D5 offen |
| R05 Source Atlas | PARTIAL | D6, D7; Scan-Tool nicht-destruktiv (#176) |
| R13 Wrapper v2.3 | nächste Slice | Datenvertrag UI-02 `nexus-local-panel/1`, `/api/panel` ETag + SSE als Referenz |

# 5 · Handlungsanweisungen

1. **#180 mergen** (0258–0269) → https://github.com/julianzotter/nexus-platform/pull/180
2. **Umbenennen** (PowerShell): `& "G:\Meine Ablage\_developement\LLM-LOCAL-SSOT\WORK\26_11_30_ID06_RENAME_LEDGER_0258-0269.ps1" -WhatIf`, dann ohne `-WhatIf` (das alte Skript 0255–0266 bricht absichtlich ab)
3. **Entscheid D5** führendes Ledger
4. **ID03:** AGB-Link korrigieren (D1), E12 datieren (D3), SRC-13 + Zusatzfunde aufnehmen (D8)
5. **D7:** 3 MasterIndex-Kopien nach `_ALT`

# LOG

- 2026-11-30 11:20 · ID06 · Abgleich V01; Ledger 0270; Repo-Spiegel in #180; Registry-Eintrag folgt
