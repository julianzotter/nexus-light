# Changelog

## Unveröffentlicht – Härtung 01 (ID06, 05.12.2026)

### Behoben
- `tools/work_ack_status.py`: eine leere Auftragsmenge ergab GREEN. Neu: `NO_ORDERS`.
  Unvollständige Eingaben ergeben `UNKNOWN_COVERAGE`, eine Quittung ohne wörtlichen Bezug
  `ACK_CANDIDATE`. Schema `nexus-ack-status/2`, Exit 3 für nicht beurteilbare Läufe.
- CI: fehlende Dateien ergänzt, unverändert aus `nexus-platform` @ `30ea139`
  (`cplm-implementation/`, `apps/control-panel/workorder-api/`, fünf Skripte in `tools/windows/`).
- `ec2_beam/bending.py`: negative Bewehrungsfläche ergab ein negatives MRd mit `ductile=True`.
  Neu: Eingabeprüfung, Ablehnung von x > d.

- `lite/tests/test_lite.py`: offene SQLite-Verbindung im Test sperrte unter Windows die Journaldatei
  (14 von 15 auf `windows-latest`). Verbindung wird jetzt geschlossen.

### Neu
- `lite/`: NEXUS Lite rc.1 (ID13), 12 Dateien unverändert, als UI-12 (PROTOTYPE) deklariert.
- `ec2_beam/`: EC2-Biegepilot aus AI-WORKBENCH @ `9b78583` über das Staging-Paket von ID03.
- `evaluation/golden_extraction/`: Bewertungsskript mit Tests, byte-gleich zur Quelle.
- `pyproject.toml`, `requirements.lock` (13 Pakete, Hashes, Linux und Windows, Python ≥ 3.12).
- CI-Job `windows-light-kernel`; CI-Schritte für Lite und das Bewertungsskript.
- `docs/RELEASE-GATES.md`, `docs/CONFIGURATION.md`.

### Geändert
- CI installiert aus dem Lockfile statt ungepinnt.
- `tools/check_ui_surfaces.py` prüft zusätzlich den Ordner `lite`.
- Monitor, Drive-Poll und Delivery laufen automatisch nur mit `NEXUS_OPERATIONS=enabled`.

## 0.1.0-Entwurf (ID06, 05.12.2026)
- Auszug aus `nexus-platform` @ `30ea139`: 369 Dateien, 572 Tests; Empfänger-ACK-Werkzeug.
