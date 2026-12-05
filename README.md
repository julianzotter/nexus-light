# NEXUS Light v0.1.0 (ENTWURF – nicht PRODUCTION_READY)

Lauffähiger, getesteter Auszug des NEXUS AI Knowledge Engineering Systems.
Basis: `julianzotter/nexus-platform` @ `30ea139` (05.12.2026), zusammengeführt mit
NEXUS Lite rc.1 (ID13) und den Staging-Kandidaten von ID03 (ID01-Entscheid 05.12.2026).

Stand und offene Gates: [`docs/RELEASE-GATES.md`](docs/RELEASE-GATES.md) · Änderungen: [`CHANGELOG.md`](CHANGELOG.md)

## Installation und Test

Voraussetzung: Python ≥ 3.12, für alle CI-Schritte zusätzlich Node 22 und OpenSSL 3.

```
python -m pip install --require-hashes -r requirements.lock
python -m pytest -q tests
cd lite && python -m unittest discover -s tests -v
```

Das Repository wird aus dem Arbeitsverzeichnis betrieben. `pip install .` installiert nur die
Abhängigkeiten aus `pyproject.toml`. Alle CI-Schritte stehen in `.github/workflows/ci.yml`.

## Bausteine

| Pfad | Inhalt | Status |
|---|---|---|
| `governance/`, `AGENTS.md`, `registry/` | Regeln, Rollenmatrix v1.2, Register, Report-Ledger | aus Quelle, CI-geprüft |
| `tools/` | Gates, Validatoren, `work_ack_status.py`, `signal_rank.py` | CI-geprüft |
| `orchestrator/`, `mcp_bridge/`, `local_stack/` | Ablaufsteuerung, MCP-Brücke, lokales Backend | CI-geprüft, kein Live-Lauf |
| `apps/control-panel/` | Panel `site/` (UI-01), `workorder-api/` | Anzeige ohne Live-Feed |
| `lite/` | NEXUS Lite rc.1: Loopback-Panel, Feed-Vertrag, signierte Quittung | PROTOTYPE (UI-12), Herkunft `lite/PROVENANCE.md` |
| `ec5_core/` | EC5-Nachweise mit JSON-Vertrag | PILOT, Normbelege offen |
| `ec2_beam/` | EC2-Biegung Rechteckquerschnitt | PILOT / NOT_FOR_CONSTRUCTION |
| `cplm-implementation/` | CPLM-Invarianten | aus Quelle, CI-geprüft |
| `evaluation/golden_extraction/` | Bewertungsskript für Extraktion | Skript geprüft, Datensatz fehlt |
| `skills/`, `schemas/`, `knowledge/`, `docs/` | Skills, JSON-Schemas, Wissensobjekte, Handbücher | aus Quelle |
| `WORK/`, `USECASES/`, `usecases/`, `reports/` | Projekt- und Berichtsdaten (ID01: bleiben im öffentlichen Repo) | Daten, keine Programme |

## Empfänger-ACK

```
python tools/work_ack_status.py --dir <WORK-Ordner> --out ack-status.json
```

Exit 0 = GREEN, 1 = YELLOW/RED, 2 = Eingabefehler, 3 = NO_ORDERS/UNKNOWN_COVERAGE.
Das Werkzeug ist eine Triage über Dateinamen und Text. Den signierten Empfangsnachweis
liefert `lite/` (siehe `lite/docs/ACK.md`); ein realer Empfänger ist noch nicht benannt.

## Nicht enthalten

- `tests/test_data_dashboard.py`: braucht die volle Git-Historie der Quelle.
- `contracts/`, `plugins/`, `evaluation/harness/` und weitere Ordner der Quelle ohne Testbezug.
- Datensatz zu `evaluation/golden_extraction/` (`inputs.jsonl`, `gold.jsonl` u. a.) liegt auch in der Quelle nicht im Git-Baum.
- Betriebs-Workflows (Monitor, Drive-Poll, Delivery) laufen automatisch erst mit der
  Repository-Variable `NEXUS_OPERATIONS=enabled` und den Secrets aus `docs/CONFIGURATION.md`.
