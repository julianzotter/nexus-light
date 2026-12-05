---
tasks: erledigt = Chronologie 13 Einträge, 9 in Drive belegt (ID/Link) · offen = 4 Einträge ohne Drive-Beleg, Abgleich zweier Inventare
probleme: zwei parallele Inventare (Scan-Engine v2.4 vs. Repo-Scan), Datei „…ATLAS_FINAL_CHRONOLOGIE.pdf“ nicht auffindbar
offene_fragen: führende Inventarquelle (ID01) · Lage INDEX-MASTER 26_09_04, INVENTORY_20260918, AI-WSG-Briefing 26_05_02
ergebnis: Repository V01 · Prüfstatus = Drive-Metadaten belegt (9/13), Inhalte nur aus Scans/OCR
name: SOURCE-KNOWLEDGE-REPOSITORY_CHRONOLOGIE
description: Statusbericht + Repository der Quellen und Knowledge-Artefakte zum NEXUS-Quellen-Inventar, chronologisch 2026-03-01 bis 2026-11-30
version: V01
status: AKTIV · LEDGER-PENDING
timestamp: 2026-11-30T08:26+01:00 (Europe/Vienna)
agent: ID06 · Claude (Opus 5.5)
grundlage:
  - 26_11_30_0749_ID06_SOURCE-INVENTAR-ATLAS_CHRONOLOGIE_V03_LEDGER-PENDING.md (USECASES\CONTROL-PANEL)
  - 26_11_30_SOURCE-INVENTAR-ATLAS_SCANS_V2.pdf · 26_11_30_SOURCE SCAN ENGINE ZC_SOURCE_ATLAS_FINAL.pdf
  - Drive-Metadaten (Connector-Suche 2026-11-30 08:2x)
hinweis: Die angefragte Datei „26_11_30_SOURCE SCAN ENGINE ZC_SOURCE_ATLAS_FINAL_CHRONOLOGIE.pdf“ existiert weder in WORK noch in CONTROL-PANEL noch in Drive → Chronologie V03 als Basis verwendet.
---

# TL;DR

- 13 Einträge, 2026-03-01 → 2026-11-30; **9 mit Drive-Beleg** (Datei-ID), 4 nur aus Scan referenziert.
- Neu belegt: AEC-KG-SYSTEM v1.0 = **2026-04-02** (bisher undatiert); Scan-Engine v2.4 hat Code + DB in Drive (`NEXUS_SOURCE_ATLAS_CORE_v1.py`, `NEXUS_SOURCE_ATLAS_2024.sqlite`, 2026-08-18).
- Entwicklungslinie: KG-System (04/02) → Manifest (04/07) → Phase-1-Briefing (05/02) → Scan-Engine v2.4 (08/18) → Source-Atlas v2.4 QC (09/21) → Wissens-System-Planung (09/23) → Master-Source-Index (10/17) → Repo-Inventar (11/30).

# Repository – Chronologie

Status: **BELEGT** = Datei in Drive gefunden (ID) · **REFERENZIERT** = nur aus Scan/OCR, Datei nicht gefunden

| ID | Datum | Titel | Typ | Status | Drive / Ort | Knowledge-Kern |
|---|---|---|---|---|---|---|
| SRC-01 | 2026-03-01 | GPT-MEMORY-LAYER-DASHBOARD-SYSTEM | Konzept-PDF | BELEGT | [1w85taG3…](https://drive.google.com/file/d/1w85taG3kiHgqXiMtSlB_qndIBMCsjGOG/view) | Memory-Layer für GPT-Dashboards |
| SRC-02 | 2026-04-02 | Deliverable AEC-KG-SYSTEM v1.0 (`kg_pipeline.py`) | Code + Doku | BELEGT | [PDF 1OBCtUFV…](https://drive.google.com/file/d/1OBCtUFV_pcaH0agC677n198MX32HKB6i/view) · [Tech-Doku 1WZj7A5P…](https://drive.google.com/file/d/1WZj7A5PUXkr22spEIw7ABBU-vvowbKsT/view) · Ordner 34-AEC-AI-KG-MASTER-INDEX-ENGINE | 18.816 Artefakte, 2.934 Duplikate, 28.721 Kanten; 9 Knoten-/6 Kantentypen; nur Drive |
| SRC-03 | 2026-04-07 | Manifest deterministisches AI-Engineering-Framework | Governance | BELEGT | [PDF 1pLH6PS5…](https://drive.google.com/file/d/1pLH6PS5cWBuOcmdDj31TAtiO5BFB0ZcY/view) · [AI_ENGINEERING_MANIFEST 18_-VvO6…](https://drive.google.com/file/d/18_-VvO63hpmHOpppr3HJsy_e2gcxOt94/view) · Brainstorming-TXT + Video | LLM plant, Python rechnet; Physik > Norm > LLM; MoE-Peer-Review |
| SRC-04 | 2026-05-02 | Executive Status Briefing AI-WSG Phase 1 · L1 Eibengasse | Statusbericht | REFERENZIERT | Scan V2 S1–S3 | 9 Artefakte, 6/9 Solver, 68 %, 3 Lücken |
| SRC-05 | 2026-08-14 | Quellenliste SOURCES/MD/JSON/PY/JS | Liste | REFERENZIERT | Scan V2 S12 | RAG, EC2-KI-Pipeline, Bemessungs-Scripts |
| SRC-06 | 2026-08-18 | SOURCE SCAN ENGINE v2.4 (ZC_SOURCE_ATLAS_FINAL) | Tool + DB | BELEGT | [Scan 1c2bl7v_…](https://drive.google.com/file/d/1c2bl7v_AkExt5KKwzX2QEwmXU6J4IdUc/view) · [CORE_v1.py 1X5NaM1S…](https://drive.google.com/file/d/1X5NaM1SqpBxlPlzOyigPFevJeWpAf6ml/view) · [ATLAS_2024.sqlite 1zyxMgM7…](https://drive.google.com/file/d/1zyxMgM7n1Pg4TEIpaF7K1c_D0YSs9LE8/view) (15,8 MB) | SHA-256-Dedup GDrive+Dropbox+OneDrive, lokal, Quality Gate (SHA > 80 %, ERROR = 0) |
| SRC-07 | 2026-08-22 | Eingabedefinitionen ChatGPT-Builder / Perplexity | Prompt | REFERENZIERT | Scan V2 S12 | KI-Datenanalyse-Chatbot |
| SRC-08 | 2026-09-04 | INDEX-MASTER (Drive-Ordnerliste) | Index | REFERENZIERT | Scan V2 S4/S13 · ähnlich: [_INDEX.MASTER.txt in WORK](https://drive.google.com/file/d/1PHXgCb-SzU1WmmW7_401xTKxpma5lgLT/view) (ab 2026-09-25) | Signal-Landkarte, SWOT-Auftrag |
| SRC-09 | 09/2026 | c't KI-Praxis „Sprach-KI im Reality-Check“ | Fachartikel | REFERENZIERT (extern) | Scan V2 S5, S10, S11 | 5 Voice-LLMs, nativ < 500 ms |
| SRC-10 | 2026-09-18 | INVENTORY_20260918_221343.jsonl | Inventar | REFERENZIERT | Scan V2 S12 | Multi-Cloud-Snapshot |
| SRC-11 | 2026-09-21 | nexus-source-atlas v2.4 qualitycheck-batch | QC-Bericht | BELEGT | [Verknüpfung 1S5GnpTh…](https://drive.google.com/file/d/1S5GnpThqzV31CjbnRRZZLdHsVyJ1JAP2/view) (Ziel 17BC_5Hv…) | QC des Source-Atlas v2.4 |
| SRC-12 | 2026-09-23 | AEC-AI-WISSENS-SYSTEM Planung + Peer-Review | Planung | BELEGT | [PDF 1QDDrEjN…](https://drive.google.com/file/d/1QDDrEjNw_L-qJ5-Wp6nTMcvn_IVs9nRs/view) | Quellen → Knowledge Objects → Graph |
| SRC-13 | 2026-10-17 | NEXUS_MASTER_SOURCE_INDEX | Index | BELEGT | [WORK 1tFVq-3G…](https://drive.google.com/file/d/1tFVq-3GmLu4FldDgr-E3U6lhwZFP_f69/view) | Master-Quellenindex (11 KB) |
| SRC-14 | 2026-11-30 | Repo-Inventar `registry/file-registry.jsonl` (#173/#176) | Inventar | BELEGT | GitHub `julianzotter/nexus-platform` | 11.746 Einträge, ERROR 0, 95,08 %, nur `_developement` |

# Maschinenlesbar (JSONL)

```jsonl
{"id":"SRC-01","date":"2026-03-01","title":"GPT-MEMORY-LAYER-DASHBOARD-SYSTEM","status":"BELEGT","drive_id":"1w85taG3kiHgqXiMtSlB_qndIBMCsjGOG"}
{"id":"SRC-02","date":"2026-04-02","title":"Deliverable AEC-KG-SYSTEM v1.0","status":"BELEGT","drive_id":"1OBCtUFV_pcaH0agC677n198MX32HKB6i","metrics":{"artifacts":18816,"duplicates":2934,"edges":28721}}
{"id":"SRC-03","date":"2026-04-07","title":"Manifest deterministisches AI-Engineering-Framework","status":"BELEGT","drive_id":"1pLH6PS5cWBuOcmdDj31TAtiO5BFB0ZcY"}
{"id":"SRC-04","date":"2026-05-02","title":"Executive Status Briefing AI-WSG Phase 1","status":"REFERENZIERT","scan":"SCANS_V2 S1-S3","metrics":{"artifacts":9,"solvers_verified":"6/9","completion_pct":68}}
{"id":"SRC-05","date":"2026-08-14","title":"Quellenliste SOURCES/MD/JSON/PY/JS","status":"REFERENZIERT","scan":"SCANS_V2 S12"}
{"id":"SRC-06","date":"2026-08-18","title":"SOURCE SCAN ENGINE v2.4","status":"BELEGT","drive_id":"1c2bl7v_AkExt5KKwzX2QEwmXU6J4IdUc","related":["1X5NaM1SqpBxlPlzOyigPFevJeWpAf6ml","1zyxMgM7n1Pg4TEIpaF7K1c_D0YSs9LE8"]}
{"id":"SRC-07","date":"2026-08-22","title":"Eingabedefinitionen ChatGPT-Builder/Perplexity","status":"REFERENZIERT","scan":"SCANS_V2 S12"}
{"id":"SRC-08","date":"2026-09-04","title":"INDEX-MASTER","status":"REFERENZIERT","scan":"SCANS_V2 S4/S13","related":["1PHXgCb-SzU1WmmW7_401xTKxpma5lgLT"]}
{"id":"SRC-09","date":"2026-09","title":"c't Sprach-KI im Reality-Check","status":"REFERENZIERT_EXTERN","scan":"SCANS_V2 S5/S10/S11"}
{"id":"SRC-10","date":"2026-09-18","title":"INVENTORY_20260918_221343.jsonl","status":"REFERENZIERT","scan":"SCANS_V2 S12"}
{"id":"SRC-11","date":"2026-09-21","title":"nexus-source-atlas v2.4 qualitycheck-batch","status":"BELEGT","drive_id":"1S5GnpThqzV31CjbnRRZZLdHsVyJ1JAP2","target_id":"17BC_5HvOzcrN72B9yD4WbPAxEV5CuJMn"}
{"id":"SRC-12","date":"2026-09-23","title":"AEC-AI-WISSENS-SYSTEM Planung+Peerreview","status":"BELEGT","drive_id":"1QDDrEjNw_L-qJ5-Wp6nTMcvn_IVs9nRs"}
{"id":"SRC-13","date":"2026-10-17","title":"NEXUS_MASTER_SOURCE_INDEX","status":"BELEGT","drive_id":"1tFVq-3GmLu4FldDgr-E3U6lhwZFP_f69"}
{"id":"SRC-14","date":"2026-11-30","title":"Repo-Inventar file-registry.jsonl","status":"BELEGT","location":"github:julianzotter/nexus-platform/registry/file-registry.jsonl","metrics":{"entries":11746,"error":0,"coverage_pct":95.08}}
```

# Weitere Funde (Knowledge-Gap, nicht in den Scans)

| Datum | Datei | Drive | Bezug |
|---|---|---|---|
| 2026-04-02 | `MASTER INDEX WISSENSDATEN SAMMLUNG UND AI-KB-OPERATION-SYSTEM.txt` (460 KB, 3 Kopien) | [1XrvVNmj…](https://drive.google.com/file/d/1XrvVNmj50snc6BTuo2a-eUqcQruYoE1D/view) | Vorläufer KG-System |
| 2026-04-13 | `MASTER_INDEX_LISTE.txt` (379 KB, 2 Kopien) | [1-M0-UdZ…](https://drive.google.com/file/d/1-M0-UdZ_pgPz6ASMlt9EVGI3zqvI4gTW/view) | Drive-Listing |
| 2026-07-21 | `Build-MasterIndex.ps1` + `master-index.schema.json` | [1eaukzyr…](https://drive.google.com/file/d/1eaukzyrjecWM__jtPqcewNJlV4aDbsDk/view) | Index-Builder |
| 2026-08-10 | `MASTER_SOURCE_INDEX.jsonl` | [1Ug6AMId…](https://drive.google.com/file/d/1Ug6AMIdRQlcTSMmC5wgrSKOiSBKsxkBl/view) | Quellenindex |
| 2026-10-21 | `Nexus-AI-AEC WissensSystem_SYNC_DRIVE_GITHUB.md` (2 Versionen) | [1mrIASnB…](https://drive.google.com/file/d/1mrIASnBKvgidTnSLA2XVQV7ClmNVkly-/view) | Sync-Konzept Drive↔GitHub |
| 2026-11-19 | `_MasterIndex.csv` (4 identische Kopien, je 14.722 B) | [1_9rMowJ…](https://drive.google.com/file/d/1_9rMowJRYNAOPQOKpg4uUOU713rAj-u_/view) | Duplikate |

# Befunde

- #P1 --> 3+ Inventare --> führende Quelle festlegen
- #P2 --> Duplikate --> MasterIndex.csv ×4 prüfen
- #P3 --> 4 REFERENZIERT --> Dateien suchen/scannen
- #P4 --> CHRONOLOGIE.pdf --> Datei fehlt, Name prüfen
- #P5 --> SRC-14 öffentlich --> Repo public (ID01-Entscheid)

# LOG

- 2026-11-30 08:26 · ID06 · Repository V01 angelegt (WORK); Basis Chronologie V03 + Drive-Suche (2 Abfragen); Readback ausstehend bis Commit
