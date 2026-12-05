---
name: STAND-ALONE-LOCAL-HTML-WRAPPER-DASHBOARD-CONTROL-PANEL
description: Statusbericht V01 – Blockaden, Datenpunkt/Live-Update, Dienstzugänge, lokales Standalone-Panel, Screenshot-Review v8
version: V01
vorgaenger: 26_11_30_ID01_STAND-ALONE-LOCAL-HTML-WARAPPER-DASHBOARD-CONTROL-PANEL-Version.md (V00, WORK)
status: TEILWEISE_ERLEDIGT · ID01-Entscheide offen
timestamp: 2026-11-30T02:04+01:00 (Europe/Vienna)
agent: ID06 · Claude (Opus 5.5), Claude.ai Cloud-Sitzung + Device-Bridge (Windows „jul“)
agbs_gelesen: _AGBS.md v007.2 · SHA-256 4e0efb661676747f… · gelesen 2026-11-30 02:0x
ledger_nr: LEDGER-PENDING (keine Nummer erfunden; Vergabe über Ledger/#155)
---

# TL;DR – QUICK-TASK-COMPLETION-STATUS-MATRIX

| # | Aufgabe | Status | Beleg |
|---|---|---|---|
| 1a | Blockaden erhoben (Workflows, PRs, Ledger) | ✅ ERLEDIGT | GitHub-API, Job-Logs 2026-11-29/30 |
| 1b | CI main rot | 🟡 FIX IN PR | #165 (anderer Thread) regeneriert Design-Manifest |
| 1c | Drive-OAuth `invalid_grant` | 🔴 ID01 | nur interaktiv lösbar |
| 1d | Monitor `BLOCKED_INTERNAL_DATA_EXPORT_APPROVAL` | 🔴 ID01-Entscheid | Repo-Variable |
| 1e | LEDGER-PENDING | 🟡 PR #155 bereit | 8 Dateien im Repo, 18 laut Panel v8 |
| 2a | Datenpunkt v2 (alle WOs, Index, ETag/304) | ✅ GEMERGT (#162) | Deployment auf Sites offen (ID01) |
| 2b | Live-Update lokal (SSE-Push) | ✅ GEMERGT (#163) | 56 Tests grün |
| 3 | Dienstzugänge geprüft + Vorschlag | ✅ VORSCHLAG | Entscheid A–D offen (ID01) |
| 4a | Standalone-Panel im Drive | ✅ ABGELEGT | `USECASES\CONTROL-PANEL\NEXUS-CONTROL-PANEL.html` |
| 4b | export_dir-Pfad korrigiert | 🟡 PR #166 | wartet auf grünes main |
| 4c | Lokaler Dauerbetrieb (Supervisor) | ⚪ NICHT GETESTET | Windows-Lauf durch ID01 |
| 5 | Screenshot-Review v8 (Registry/Reports) | ✅ BEFUND | Abschnitt 5 |

Legende: ✅ erledigt/belegt · 🟡 wartet · 🔴 Blocker · ⚪ ungeprüft

# 0 · Bootstrap

- WORK lesbar + schreibbar (Device-Bridge, Ordnerfreigabe 2026-11-30) · Drive-Connector: WORK-Ordner `canEdit=true`.
- Control Panel Cloud (`nexus-sync-diagnose…chatgpt.site`): aus der Cloud-Sitzung nicht erreichbar (Netz-Allowlist) → **Panel-Version/Receipt UNKNOWN**. Artefakt-Kopie (claude.ai) gelesen: Version `1795746435-4d9d`, Freigabe **public**.
- GitHub-Task-Links (github.com/…/tasks, copilot/tasks): nicht lesbar (UI-only) → Inhalt UNKNOWN.

# 1 · Blockaden (Stand 2026-11-30 01:58 UTC)

| Bereich | Befund | Lösung | Wer |
|---|---|---|---|
| NEXUS Drive to GitHub | `OAUTH_HTTP_400_INVALID_GRANT` → `DRIVE_POLL_NOT_OPERATIONAL` | OAuth erneuern, Poll manuell starten | ID01 |
| NEXUS GitHub to WORK | `OAUTH_HTTP_400_INVALID_GRANT` | wie oben | ID01 |
| NEXUS Monitor | `MONITOR_NOT_COMPLETE` (Folge) + `BLOCKED_INTERNAL_DATA_EXPORT_APPROVAL` | löst sich nach OAuth; Variable nur wenn gewollt | ID01 |
| CI main | Design-Gallery-Manifest veraltet (neue `panel.html` aus #163) | #165 mergen | ID01 |
| Ledger | Reports `*LEDGER-PENDING*` | #155 mergen | ID01 |

Gemergt durch ID01 (2026-11-30): #161, #162, #163.

# 2 · Datenpunkt + Live-Aktualisierung

- Cloud-Panel: Index-Polling 20 s mit ETag/304 (#162). Push bei R2 ohne Durable Objects nicht sinnvoll.
- Lokal: `local_stack` Task `panel_sync` (20 s) → `http://127.0.0.1:8770/panel`, **Server-Sent-Events-Push** bei Inhaltsänderung, Fallback Polling.
- Quellen: control-data · GitHub (PRs, CI, Blockergrund aus Job-Log) · Datenpunkt-Index (GET) · Ledger-Scan. Fehlende Evidenz = **Grau**.
- MCP-Tool `panel_state` (read-only) am lokalen Gateway `127.0.0.1:8766/mcp`.

# 3 · Dienstzugänge (Vorschlag, ID01 entscheidet)

| Zugang | Wer | Recht | Empfehlung |
|---|---|---|---|
| A | GitHub Actions, Secret `NEXUS_SITES_TOKEN`, Environment `work-sync` mit ID01-Freigabe | PUT | **einziger Dauerschreiber** |
| B | ID05 Perplexity (belegt 25.11.) | PUT | befristet bis A läuft, dann entziehen |
| C | ID01 Browser-Sitzung | GET | Lesen |
| L | Lokaler Stack, eigenes **Lesetoken** `sites_read_token.txt` | GET | neu, für Live-Panel |
| D | ID02/03/06 | – | schreiben nur via PR → A |

Regeln: Token je Zugang getrennt · Ablauf ≤ 90 Tage · nie in Chat/Drive/Repo · Schwäche: Feld `writer` selbst deklariert (Sites-Gate kennt Token-Identität nicht).

# 4 · Standalone-Panel (Ablage)

`G:\Meine Ablage\_developement\USECASES\CONTROL-PANEL\`
- `NEXUS-CONTROL-PANEL.html` + `panel.js` + `panel.css` – Doppelklick, läuft ohne Server (Snapshot, Reload 30 s, Knopf „Live öffnen“)
- `panel_snapshot.js`, `panel_state.json`, `panel_state.json.sha256` (`4a91997c0e86…`) – **Erstbefüllung durch ID06 aus der Cloud**, danach schreibt nur der lokale Supervisor (nur bei Hash-Änderung)
- Erstbefüllung: Gesamt **ROT** · 8 Blocker · control-data **STALE** (asOf 23.11.) · Datenpunkt **GRAU** (kein Lesetoken)

# 5 · Screenshot-Review Panel v8 (Registry, Report-Dateien)

| # | Befund | Verbesserung |
|---|---|---|
| P1 | Monitor-Snapshot `NO_DATA` als Gelb | NO_DATA = Grau |
| P2 | Datenstand 25.11. (5 Tage) ohne STALE-Kennung in den Tabellen | Ablaufzeit je Abschnitt, Grau ab 24 h |
| P3 | Skills: 4× ID `UNKNOWN`, Dubletten (model-effort-router, daily-recall), Version UNKNOWN | Frontmatter-Pflicht `name/version`, Dubletten-Gate in CI |
| P4 | ID-Ledger: letzter Eintrag 16.11., 18 LEDGER_PENDING, 13 NAME_NONCONFORM | #155 mergen; Naming-Gate auf WORK ausweiten |
| P5 | Spalte „Pfad“ abgeschnitten (Overflow) | Tabelle horizontal scrollbar oder Pfad umbrechen/kürzen mit Tooltip |
| P6 | Workflow-Registry: Quelle `…zip`, kein Laufstatus, keine Version | Spalten Letzter Lauf / Ergebnis / Hash |
| P7 | WF-14…17 extern (Perplexity, Cloud Vision) unbelegt | Status UNVERIFIED, Capability-Nachweis verlinken |

# 6 · Alternative Strategien (Kurzbewertung)

| Option | Pro | Contra |
|---|---|---|
| **S1 lokal-first (umgesetzt)**: Supervisor sammelt, Drive = Ablage | live, kein Cloud-Token-Streuen, MCP-fähig | nur am Rechner live |
| S2 Actions-Cron → control-data.json → Sites | ein Schreiber, auditierbar (Run-ID) | 5-min-Takt, Drive-OAuth nötig |
| S3 Sites-Worker + Durable Objects / KV-Push | echtes Push in der Cloud | Plattform-Abhängigkeit, Aufwand |
| S4 Google-Sheet als Datenpunkt (Drive-Connector) | alle Agenten lesen via Connector | kein Schema-Zwang, Schreibkonflikte |

Empfehlung: S1 + S2 kombinieren (lokal live, Cloud-Panel aus Actions), S3 erst bei Mehrnutzer-Bedarf.

# 7 · Handlungsanweisungen ID01 (Reihenfolge)

1. **#165 mergen** (macht main grün) → https://github.com/julianzotter/nexus-platform/pull/165
2. **#166 mergen** (export_dir-Pfad) → https://github.com/julianzotter/nexus-platform/pull/166
3. **#155 mergen** (Ledger-Nummern) → https://github.com/julianzotter/nexus-platform/pull/155
4. #164 prüfen/mergen (Konsolidierung 4c) → https://github.com/julianzotter/nexus-platform/pull/164
5. **Drive-OAuth erneuern** (PowerShell im Repo): `python tools/configure_drive_oauth.py --publish`, danach Workflow „NEXUS Drive to GitHub“ manuell starten → https://github.com/julianzotter/nexus-platform/actions
6. Entscheid Monitor-LLM: Variable `NEXUS_LLM_EXPORT_APPROVED` setzen oder aus lassen → https://github.com/julianzotter/nexus-platform/settings/variables/actions
7. Datenpunkt v2 auf ChatGPT Sites deployen (`apps/control-panel/workorder-api/server/index.js`) → https://nexus-work-sync.julianzotter.chatgpt.site
8. Zugang A–D wählen; Lesetoken für lokal in `%LOCALAPPDATA%\NEXUS\local\sites_read_token.txt`
9. Lokalen Stack aktualisieren: `git pull` in `%USERPROFILE%\nexus-platform`, `local_stack\windows\Install-NexusLocal.ps1`, in `nexus-local.json` Abschnitt `panel` ergänzen (Vorlage `local_stack/config/nexus-local.example.json`), dann `Start-NexusLocal.cmd` → http://127.0.0.1:8770/panel
10. **Artefakt-Freigabe auf „nur Eigentümer“ setzen** (aktuell public) → https://claude.ai/artifact/1PtWBLKshLmqC2tXJBtZg8

# 8 · Tests / Nachweise

- `tests/test_local_panel.py` + `tests/test_local_stack.py`: 56 passed · Gesamtsuite lokal 470 passed (Data-Dashboard braucht volle Historie) · UI-Surface-Gate PASS · Registry PASS
- Nicht getestet: Windows-Lauf, Sites-Gate mit Lesetoken, Drive-for-desktop-Schreibverhalten bei Dauerbetrieb

# LOG

- 2026-11-30 02:04 · ID06 · V01 angelegt in WORK (Vorgänger V00 unverändert) · Standalone-Dateien in USECASES\CONTROL-PANEL · PRs #163 (gemergt), #166 (offen) · Report-Log/Registry-Eintrag (file-registry.jsonl) **offen** → REGISTRATION_PENDING
