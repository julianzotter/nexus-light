---
status: NICHT PRODUCTION_READY – 5 von 12 Gates belegt, 3 teilweise, 4 offen
tasks: G-01 bis G-05 belegt; G-06, G-07, G-08 teilweise; G-09 bis G-12 offen
probleme: kein Lauf auf dem Windows-Zielhost; kein realer Empfänger für die signierte Quittung; kein unabhängiger Review
offene_fragen: E5 Umfang je Version (ID01); E6 Empfänger und Rückkanal (ID01)
ergebnis: Linux-CI lokal 16 von 16 Schritten bestanden (05.12.2026, Python 3.13); GitHub- und Windows-Ergebnis stehen im Pull Request
---

# NEXUS Light – Freigabe-Gates

Freigabe ist binär: Ein Gate gilt nur mit Messwert und Beleg als erfüllt.
`PRODUCTION_READY` setzt alle zwölf Gates und die Freigabe durch ID01 voraus.

| Gate | Messgröße | Stand 05.12.2026 | Beleg |
|---|---|---|---|
| G-01 Regression Linux | alle Schritte in `ci.yml`, Job `test`, Exit 0 | belegt (lokal) | 594 bestanden, 2 übersprungen; 16 von 16 Schritten |
| G-02 Reproduzierbare Installation | `pip install --require-hashes -r requirements.lock` in leerer Umgebung | belegt (lokal) | 13 Pakete, 225 Hashes |
| G-03 Keine Geheimnisse | Musterprüfung über alle Blobs der Git-Historie, 0 Treffer | belegt | 384 Blobs, 8 Muster, 0 Treffer; keine `.env` |
| G-04 Bekannte Defekte | je Defekt ein Negativtest, der vorher fehlschlug | belegt | ACK-Finder (leere Menge, abgeschnittener Text), EC2 (As ≤ 0, x > d) |
| G-05 Oberflächen deklariert | `tools/check_ui_surfaces.py` Exit 0; Gegenprobe ohne Eintrag Exit 1 | belegt | 12 Oberflächen, `lite` als UI-12 |
| G-06 CI auf GitHub | Jobs `test`, `windows-offline-diagnostic`, `windows-light-kernel` grün | teilweise | Ergebnis im Pull Request; vor diesem Stand rot |
| G-07 Windows | Kern auf Windows-Runner und voller Lauf auf dem Zielhost | teilweise | Runner-Lauf im Pull Request; Zielhost offen |
| G-08 Ein Panel, ein Feed | genau ein freigegebenes Panel mit aktuellem Feed | teilweise | UI-01 ohne Live-Feed; UI-12 Prototyp mit eigenem Feed-Vertrag |
| G-09 Empfangsnachweis | signierte Quittung eines realen Empfängers in drei Zyklen | offen | Empfänger und Rückkanal nicht benannt (E6) |
| G-10 Unabhängiger Review | Review durch eine andere Rolle, drei Perspektiven nach `AGENTS.md` Nr. 8 | offen | 0 Reviews |
| G-11 Register | Artefakte im Report-Ledger, Report-Log fortgeschrieben | offen | Berichte tragen `LEDGER-PENDING` |
| G-12 Fachliche Freigabe | Normwerte und Rechenkerne im 4-Augen-Prinzip durch ZT geprüft | offen | `ec5_core`, `ec2_beam` sind PILOT |

## Nachmessen

```
python -m pip install --require-hashes -r requirements.lock
python -m pytest -q tests
python tools/check_ui_surfaces.py
cd lite && python -m unittest discover -s tests -v
```

Die Geheimnis-Prüfung (G-03) und die Gegenprobe zu G-05 sind im Protokoll des Laufs beschrieben
(`26_12_06_NEXUS-LIGHT-Release_V01_PROTOKOLL+ENTWURF_NEU.md`, Drive-Ordner NEXUS-LIGHT-DRAFT).
