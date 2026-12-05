# NEXUS Light v0.1.0 (ENTWURF)

Auszug aus `julianzotter/nexus-platform` @ `30ea139` (05.12.2026), reduziert auf die Dateien,
die die CI-Testsuite nachweislich benutzt, plus Empfaenger-ACK.

- Erstellt: ID06 (Claude), 2026-12-05. Status: ENTWURF, kein Peer-Review, keine Freigabe ID01.
- Test: `python -m pip install jsonschema pytest pyyaml && python -m pytest -q tests`
- Gates: `python tools/report_ledger.py check`, `python tools/render_role_matrix.py --check`,
  `python tools/validate_registry.py`, `python tools/check_ui_surfaces.py`
- Empfaenger-ACK: `python tools/work_ack_status.py --dir <WORK-Ordner> --out ack-status.json`
  (Exit 0 = alles quittiert, 1 = Quittung fehlt, 2 = Eingabefehler)

## Nicht enthalten / offen
- `tests/test_data_dashboard.py`: braucht die volle Git-Historie der Quelle, im Auszug nicht pruefbar.
- Nicht von Tests benutzte Ordner der Quelle (contracts, knowledge, plugins, evaluation, docs u. a.).
- Vor oeffentlicher Freigabe pruefen: Projektdaten (USECASES/P205_EISTEICHE, WORK/, registry/file-registry.jsonl).
- Control Panel hat noch keinen Live-Feed; `work_ack_status.py` liefert den ersten Feed-Baustein.
