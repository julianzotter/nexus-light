# ec2_beam – EC2-Biegepilot

Status: **PILOT / NOT_FOR_CONSTRUCTION**. Keine freigegebene Bemessung; technische
Freigabe durch ZT im 4-Augen-Prinzip steht aus.

## Inhalt

| Datei | Zweck | Herkunft |
|---|---|---|
| `nad_at.py` | Konstanten mit Normstelle (ÖNORM B 1992-1-1:2018, EN 1992-1-1:2015) | unverändert, Git-Blob `0d986fcbeded` |
| `__init__.py` | Paket | unverändert, Git-Blob `d9002d37922e` |
| `bending.py` | MRd Rechteckquerschnitt, einfach bewehrt (§6.1, §3.1.7(3)) | **geändert**, Quelle Git-Blob `8f049ff316ec` |
| `../tests/test_ec2_beam.py` | Handrechnung, Gleichgewicht, Negativfälle | neu; Handrechnung aus `test_bending.py` der Quelle |

Quelle: `julianzotter/AI-WORKBENCH` @ `9b78583b56f88a269b961f3db41dce41ee459b8e`,
`CODESNIPPETS+SKILLS/EC2_BEAM/`. Bezogen über das Staging-Paket von ID03
(`26_12_05_2302_ID03_NEXUS-LIGHT_EXTRACTION-STAGING_001.zip`, SHA-256 `2ce32dfd…fd57`);
dessen Manifest wurde gegen die Dateien geprüft (29 von 29 gleich). Das Quell-Repo
selbst war in diesem Lauf nicht erreichbar.

## Änderung in `bending.py`

Befund ID03 (05.12.2026): `mrd_rect(As=-1000, …)` lieferte −253,4 kNm mit `ductile=True`.

- As, b, d, η, λ, fck, fyk müssen endliche Zahlen > 0 sein, sonst `ValueError`.
- x > d wird abgelehnt (in der Quelle ergab x > 2,5 d ebenfalls ein negatives MRd).
- `required_As`: MEd ≥ 0, d > 0, 0 < z0 ≤ 1.
- x/d > 0,45 bleibt ein Ergebnis mit `ductile=False` (§5.5(4) / NAD-AT), wie in der Quelle.
- Freigegebene Domäne: fck ≤ 50 MPa mit λ = 0,8 und η = 1,0; abweichende λ/η und fck > 50 MPa ergeben `ValueError`
  (Befund F-PR2-02, ID03 06.12.2026: λ = 10 ergab MRd = −935,7 kNm). Prüfung von z ∈ (0, d].

## Offen

- Normwerte in `nad_at.py` gegen das amtliche Dokument gegenzeichnen.
- `gold_compare.py` (Vergleich mit der FT-Träger-Matrix) ist in der Quelle genannt, liegt dort aber nicht vor.
- Kein Querkraft-, Mindestbewehrungs- oder Gebrauchstauglichkeitsnachweis.
