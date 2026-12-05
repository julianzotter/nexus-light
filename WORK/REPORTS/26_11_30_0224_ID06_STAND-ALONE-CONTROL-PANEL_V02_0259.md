---
name: STAND-ALONE-LOCAL-HTML-WRAPPER-DASHBOARD-CONTROL-PANEL
description: Statusbericht V02 – OAuth-Folgefehler (Drive-Poll-Timeout, CAS-Probe HTTP_500), PR-/Konfliktlage, lokales Panel getestet + gesichert
version: V02
vorgaenger: 26_11_30_0204_ID06_STAND-ALONE-CONTROL-PANEL_V01_LEDGER-PENDING.md (WORK; Verschieben nach WORK\_ALT über Connector verweigert → bitte manuell, Move-only)
status: TEILWEISE_ERLEDIGT · Drive→WORK-Zustellung weiter BLOCKED (CAS-Probe)
timestamp: 2026-11-30T02:24+01:00 (Europe/Vienna)
agent: ID06 · Claude (Opus 5.5), Claude.ai Cloud + Device-Bridge (Windows „jul“)
agbs_gelesen: _AGBS.md v007.2 (SHA-256 4e0efb661676747f…)
ledger_nr: LEDGER-PENDING
---

# TL;DR – QUICK-TASK-COMPLETION-STATUS-MATRIX (02:24)

| # | Bereich | Punkt | Status | Beleg / Nächster Schritt |
|---|---|---|---|---|
| 1 | GitHub | CI `main` | ✅ GRÜN | seit #155/#165 (b96b612) |
| 2 | GitHub | PRs #155 #161–#170 | ✅ GEMERGT | durch ID01 |
| 3 | GitHub | #171 CAS-Probe-Diagnose | 🟡 OFFEN | mergen → nächster Lauf zeigt Fehlerstufe |
| 4 | Drive | OAuth-Erneuerung | ✅ WIRKT | `READ_ACCESS_VERIFIED`, kein `invalid_grant` mehr |
| 5 | Drive | Drive→GitHub-Poll | 🟡 FIX GEMERGT | 10-min-Timeout behoben (#169: Memo + Zeitbudget); Beleg ab Cron :37 |
| 6 | Drive | GitHub→WORK-Zustellung | 🔴 BLOCKED | CAS-Probe `HTTP_500` nach `create` (Lauf 46334403411) |
| 7 | Monitor | NEXUS Monitor | 🔴 FOLGE | `MONITOR_NOT_COMPLETE` bis Zustellung läuft; LLM-Export = ID01-Entscheid |
| 8 | Panel lokal | Standalone V02 | ✅ GETESTET | Chrome file://, 5 Ansichten, 0 JS-Fehler |
| 9 | Panel lokal | Drive-Sicherung | ✅ READBACK MATCH | 8/8 Dateien; V01 in `CONTROL-PANEL\_ALT` |
| 10 | Panel lokal | GitHub-Sicherung | ✅ GEMERGT | `backups/control-panel/26_11_30_0215_ID06_PANEL_LOCAL_STANDALONE_V02.tar.gz` (#166) |
| 11 | Panel lokal | Windows-Dauerbetrieb | ⚪ UNGEPRÜFT | Installation durch ID01 |
| 12 | Connectoren | Drive / GitHub / Device | ✅ AKTIV | Drive: WORK `canEdit`; GitHub REST + Actions-Logs; G: über Bridge |
| 13 | Connectoren | Cloud-Panel-Site | ⚪ NICHT ERREICHBAR | Netz-Allowlist dieser Sitzung |
| 14 | Sicherheit | Artefakt-Freigabe | 🔴 ID01 | aktuell public |

# 1 · Befunde nach OAuth-Erneuerung (ID01, 01:08 UTC)

| Workflow | Vorher | Jetzt | Ursache | Maßnahme |
|---|---|---|---|---|
| Drive → GitHub (Poll) | `invalid_grant` nach 3 s | Abbruch nach 10 min | alter Page-Token (Tage Rückstand) + `in_scope()` cachte nie → bis 8 `files.get` je Änderung | #169 gemergt: Memo je Lauf, Budget 7 min, Checkpoint mit `backlog:true`, Folgelauf setzt fort |
| GitHub → WORK | `invalid_grant` | `HTTP_500` | CAS-Probe: Datei `NEXUS_CAS_PROBE_1KqUpx….bin` angelegt (7 B, unverändert) → Fehler bei Snapshot oder `If-Match`-PUT | #168 gemergt (Diagnose DriveClient), **#171** offen (Diagnose CAS-Stufe) |
| Monitor | Folge | Folge | Zustellung fehlt | löst sich nach GitHub→WORK |

Hypothese (ungeprüft): Drive v2 beantwortet syntaktisch fremdes `If-Match` mit 500 statt 412 → Probe sollte echtes, veraltetes ETag nutzen. Entscheidung nach Diagnoselauf.

# 2 · Konflikte (gelöst)

- Konfliktquelle war immer `prototypes/design-gallery/designs.manifest.js` (generiert, committed), dazu `extension.css` zwischen #164 und #165.
- Mein Merge für #165 wurde verworfen, weil der andere Thread zeitgleich gepusht hatte (keine Doppelschreibung).
- Struktur-Empfehlung: Manifest nicht mehr committen, in CI erzeugen → beseitigt die Konfliktquelle dauerhaft.

# 3 · Lokales Panel – Verbesserungen V02 (#166)

- Blockergrund ohne Token = Name des fehlgeschlagenen Schritts (vorher `LOG_UNAVAILABLE`)
- PR mit rotem CI erscheint als Blocker
- Pillen/IDs ohne Umbruch
- Test (Chrome, file://, Kopie von G:): Übersicht 12 Zeilen, Work Orders 16, Filter P205 = 5 / rot = 2, 0 Fehler

Ablage `G:\Meine Ablage\_developement\USECASES\CONTROL-PANEL\`: `NEXUS-CONTROL-PANEL.html`, `panel.js`, `panel.css`, `panel_snapshot.js`, `panel_state.json` (+`.sha256`), `SHA256SUMS`, `26_11_30_0215_ID06_PANEL_LOCAL_STANDALONE_V02.tar.gz` (SHA-256 d1393a02fec9…), `_ALT\…V01.tar.gz` (4404efbb5ec8…).

# 4 · Handlungsanweisungen ID01

1. **#171 mergen** → https://github.com/julianzotter/nexus-platform/pull/171
2. Danach in PowerShell (Repo-Ordner `C:\Users\julia\nexus-platform\nexus-platform`), **nur die Befehlszeile kopieren**:
   `gh workflow run nexus-monitor.yml --repo julianzotter/nexus-platform --ref main`
   (GitHub→WORK startet automatisch danach; Diagnosezeile `drive_v2_call_failed` im Log zeigt die Stufe)
3. Drive-Poll prüfen ab 02:37 / 03:07: https://github.com/julianzotter/nexus-platform/actions/workflows/nexus-drive-poll.yml – Erwartung `status: OK`, ggf. `backlog: true` über mehrere Läufe
4. Monitor-LLM: Variable `NEXUS_LLM_EXPORT_APPROVED` setzen oder aus lassen → https://github.com/julianzotter/nexus-platform/settings/variables/actions
5. Artefakt auf „nur Eigentümer“ → https://claude.ai/artifact/1PtWBLKshLmqC2tXJBtZg8
6. V01-Bericht und Probe-Datei `NEXUS_CAS_PROBE_1KqUpx….bin` in WORK nach `WORK\_ALT` verschieben (Connector darf nicht)
7. Lokaler Stack: `git pull`, `local_stack\windows\Install-NexusLocal.ps1`, Abschnitt `panel` in `nexus-local.json`, `Start-NexusLocal.cmd` → http://127.0.0.1:8770/panel

# LOG

- 2026-11-30 02:24 · ID06 · V02 angelegt; PRs #166 #168 #169 (gemergt), #171 (offen); Drive-Sicherung V02 + `_ALT` V01 (MATCH); GitHub-Backup V02; file-registry.jsonl-Eintrag offen (REGISTRATION_PENDING)
