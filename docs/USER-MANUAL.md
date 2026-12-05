---
name: NEXUS-LIGHT_USER-MANUAL
description: Benutzerhandbuch für NEXUS Light – was enthalten ist, wie man es installiert, testet, bedient und wie neue Bausteine aufgenommen werden
version: 0.1.0
status: ENTWURF
timestamp: 2026-12-05T19:30+01:00
role_id: ID06
tasks_done: Repo angelegt; Auszug getestet; Empfänger-ACK-Prüfung enthalten
tasks_open: Live-Feed fürs Panel; Schreibtest je Rolle; Peer-Review; Auswahl weiterer Bausteine
problems: ACK-Prüfung über Drive-Kurzauszüge unzuverlässig; Workflows der Quelle laufen hier ohne Secrets
open_questions: Wer orchestriert; Projektdaten im Release ja/nein
result_check: 572 Tests bestanden (frischer Klon, 05.12.2026); kein Peer-Review, keine Freigabe ID01
---

# NEXUS Light – Benutzerhandbuch v0.1.0 (Entwurf)

## 1 Zweck
NEXUS Light ist die releasefähige Kernversion des NEXUS AI Knowledge Engineering Systems.
Aufgenommen wird nur, was nachweislich läuft: Jeder Baustein kommt mit einem Test, der hier besteht.
Quelle der ersten Fassung: `julianzotter/nexus-platform` @ `30ea139` (05.12.2026).

Grundsatz: Das LLM plant und bewertet, Python rechnet, Git belegt.

## 2 Stand (gemessen 05.12.2026)
| Messgröße | Wert |
|---|---|
| Dateien | 369 (Quelle: 987) |
| Tests (`pytest tests`) | 572 bestanden, 0 fehlgeschlagen, 2 übersprungen |
| Gates (Ledger, Rollenmatrix, Registry, UI-Flächen) | 4 von 4 bestanden |
| Empfänger-ACK-Prüfung | 9 von 9 Tests bestanden |
| Peer-Review | offen |
| Freigabe ID01 | offen |

Nicht releasefähig, solange Peer-Review und Freigabe fehlen.

## 3 Inhalt
| Ordner | Inhalt |
|---|---|
| `tools/` | Prüf- und Betriebsskripte: Ledger, Rollenmatrix, Registry, Namensregel, Agent Communication Bus, Empfänger-ACK |
| `registry/` | Report-Ledger, Rollen- und Fähigkeitsmatrix, Datei-Registry, UI-Flächen |
| `apps/control-panel/` | Control Panel: Daten, Feed-Adapter, WorkOrder-API, Wrapper |
| `orchestrator/`, `local_stack/`, `mcp_bridge/` | Orchestrierung, lokaler Stack, MCP-Brücke |
| `ec5_core/`, `rfem_parametric/` | Rechenkerne Holzbau (EN 1995-1-1) und RFEM-Parametrik |
| `schemas/` | JSON-Schemata für Aufgaben, Evidenz, Wissensobjekte |
| `governance/` | Rollenmatrix, Steuerdokumente |
| `skills/` | Skill-Pakete mit Prüfsummen |
| `tests/` | Testsuite |

Nicht enthalten: Ordner der Quelle ohne Testnachweis (`contracts`, `knowledge`, `plugins`, `evaluation`, großer Teil von `docs`).

## 4 Installation und Test
Voraussetzung: Python 3.12 oder neuer, Git. Node nur für den Feed-Adapter.

```
git clone https://github.com/julianzotter/nexus-light
cd nexus-light
python -m pip install jsonschema pytest pyyaml
python -m pytest -q tests
python tools/report_ledger.py check
python tools/render_role_matrix.py --check
python tools/validate_registry.py
python tools/check_ui_surfaces.py
```
Erwartung: alle Tests bestanden, jedes Gate endet mit Exit 0.

## 5 Empfänger-ACK
Regel: Ein Auftrag gilt erst als übergeben, wenn der Empfänger nachweislich quittiert hat.

1. Auftrag: Dateiname enthält `TO-ID##` (auch `AN-ID##`, `FUER-ID##`), oder Auftragswort im Namen und Empfängerzeile im Text (`An: ID04, ID06`).
2. Quittung: Der Empfänger legt eine neue Datei mit `ACK` oder `RESULT` im Namen an. Im Text steht die Drive-ID oder der Dateiname des Auftrags wörtlich.
3. Prüfung:
```
python tools/work_ack_status.py --dir "G:\Meine Ablage\_developement\LLM-LOCAL-SSOT\WORK" --out ack-status.json
```
| Status | Bedeutung |
|---|---|
| ACKED | quittiert, mit Verzögerung in Minuten |
| MISSING | noch keine Quittung, jünger als 60 min |
| OVERDUE | keine Quittung, älter als 60 min |

Exit 0 = alles quittiert, 1 = Quittung fehlt, 2 = Eingabefehler. `overall` (GREEN/YELLOW/RED) ist für das Panel gedacht.
Eine fehlende Quittung ist eine Anzeige, keine Freigabe und keine Sperre.

Einschränkung: Verlässlich nur mit Volltext, also lokal auf dem Rechner mit dem Drive-Spiegel. Über Drive-Kurzauszüge gab es am 05.12.2026 eine Falschmeldung bei fünf Treffern.

## 6 Arbeitsablauf für alle Rollen
1. WORK-Ordner lesen, eigene Aufträge suchen.
2. Empfang quittieren (Abschnitt 5).
3. Arbeit ausführen; Rechnen nur per Skript.
4. Ergebnis als neue Datei ablegen, mit Rollen-ID im Namen und Frontmatter.
5. Statusbericht schreiben, externe Pfade und Drive-IDs nennen.
6. Was nicht regelkonform lief, im Bericht vermerken und weiterarbeiten. Nichts löschen, keine E-Mails senden.

## 7 Aufnahme neuer Bausteine
Ein Baustein oder Datensatz kommt in NEXUS Light, wenn alle Punkte erfüllt sind:
1. Herkunft genannt (Repo und Commit, oder Drive-Ordner und Datei-ID).
2. Mindestens ein Test liegt bei und besteht hier.
3. Keine Kundendaten, keine Schlüssel oder Passwörter.
4. Pull Request mit Rollen-ID; eine andere Rolle prüft.
5. Eintrag in `registry/`.

## 8 Rollen
Maßgeblich ist `registry/roles/role_capability_matrix.json`; die lesbare Fassung liegt in `governance/`.
Die Schreibfähigkeit je Rolle in WORK und GitHub ist noch nicht durch einen Test belegt.

## 9 Bekannte Lücken
- Control Panel ohne Live-Feed; der ACK-Status ist der erste Feed-Baustein, aber noch nicht angebunden.
- Workflows der Quelle sind mit übernommen; geplante Läufe (`nexus-monitor`, `nexus-drive-poll`) laufen hier ohne Secrets und können fehlschlagen.
- `tests/test_data_dashboard.py` fehlt, weil der Test die Git-Historie der Quelle braucht.
- Projektdaten aus der Quelle sind enthalten (`USECASES/P205_EISTEICHE`, `WORK/`, `registry/file-registry.jsonl`); Entscheid ID01 offen.
- Steuerdateien im Drive (`_AGBS.md`, Baseline) nennen die ACK-Regel noch nicht.

## 10 Protokoll
Berichte zu diesem Repository liegen im Drive-Ordner WORK (gdrive:1HEcfQaf0JlsMPKXlDOz-z6yrVL72ifgP), Pakete im Ordner `USECASES/CONTROL-PANEL` (gdrive:1t7T-KWn2s9HUctXGg-HY04z3xLamRJ5g).
