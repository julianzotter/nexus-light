# NEXUS Lite · 0.1.0rc1

Ein eigenständiger Release-Kandidat für einen **lokalen, lesenden Leitstand**. Keine Änderung an UI‑01, UI‑02, WORK, GitHub oder bestehenden Steuerdateien. Kein veröffentlichter Dienst. Kein Fach- oder Betriebsrelease. Keine Projektpayloads oder Schlüssel im Repo; Datenordner und privater Journalbetrieb bleiben lokal.

## Start in zwei Schritten

Voraussetzungen: Python ≥ 3.10 (Standardbibliothek); zusätzlich OpenSSL 3 mit Ed25519 **nur** für die Signaturprüfung. Für die Demo werden keine Dienste und keine Zugangsdaten benötigt.

```powershell
python nexus_lite.py --data data demo
python nexus_lite.py --data data serve
```

Dann im lokalen Browser `http://127.0.0.1:8799/` öffnen. Das Panel lädt nur vom eigenen Loopback-Server. Es aktualisiert die Statusansicht alle 15 Sekunden im sichtbaren Tab, **es lädt aber keinen neuen Quellsnapshot**. Ein HTTP-Healthcheck bescheinigt nur den Prozess. Abbruch mit Strg+C. Keine öffentliche Bindung, kein Reverse Proxy im Release-Kandidaten.

## Echter lesender Datenpfad

1. Einen commitgebundenen Originalexport auswählen und `control-data.json` aus dem Monitor-Paket lesen. Separat aus dem vertrauenswürdigen Manifest bzw. Readback den SHA-256 beziehen. Den erwarteten Hash nicht einfach aus der unbekannten Kopie selber erzeugen. Eine Paket-Sidecar allein ersetzt keine vertrauenswürdige Quelle.
2. `python nexus_lite.py --data data ingest control-data.json --sha256 <QUELL-SHA>`: Die Rohbytes werden zuerst verglichen; Version 4.2.0 ist der einzige Upstream-Vertrag. Lite übernimmt nur Work-Order-ID, Rollenlabel und Quellstatus, dazu Quellcommit, Quellzeit und Hash. Keine Projekte, Namen, Texte, Pfade, Schlüssel oder Live-Provider daraus importieren. Stale wird sichtbar und sperrt neue Writebacks. Die Zonenzeit des Quellwerts, Beobachtungszeit des Monitors und Prüfzeit des Panels sind separat.
3. `python nexus_lite.py --data data verify-delivery work.zip delivery.receipt.json --zip-sha256 <ZIP-SHA> --receipt-sha256 <RECEIPT-SHA>`: Nur Receipt mit Byte-Readback und passende Paketbytes gelten. Run, Attempt, Artefakt, Commit und im ZIP archivierte Projektion müssen zur aktiven Feed-Quelle passen. Kein ZIP wird extrahiert oder Code ausgeführt. Dieses Gate beweist **Transport**, nicht ACK.
4. Signierten Beleg des Empfängers nach `docs/ACK.md` importieren. Ohne belegte Empfängerinstanz bleibt `NOT_OBSERVED`, auch nach lokalem Test. Ein gültiges ACK bewirkt **keine Freigabe und keinen GitHub-Schreibzugriff**.

## Scheduler, Writeback und Abnahme

- Bestehende GitHub Monitor-/Delivery-Workflows bleiben unverändert. `ingest`/ `verify-delivery` lassen sich später über den bestehenden autorisierten Lauf aus einem privaten Readback-Kanal anstoßen. Keine automatische Cloud-Synchronisation in diesem RC.
- `record` protokolliert einen **lokalen**, auf Quelle und Artefakt-SHA gebundenen Work-Order-Test. Status: REPORTED, BLOCKED oder TESTED_LOCAL. Rollenlabel ist keine Login-Identität. Kein Drive/GitHub-Writeback aus dem Browser; kein lokal markierter Status verändert die Quelle. `ack` ist **nur lokale Testquittung**, nie operatives Empfänger-ACK.
- SQLite ist eine lokale manipulationsanzeigende Kette, **kein WORM**, kein Identitätsdienst. Ein lokaler Administrationsprozess könnte Datenbank und Kette ersetzen. Nicht in gemeinsam gemounteten WAL-Verzeichnissen betreiben. Ein persistent gebundener Archivanker und unabhängige Aufbewahrung sind separate Aufgaben.
- Steuerdateien: `control/policy.json` und Verträge unter `contracts/` gelten nur für diesen RC; keine Änderung an NEXUS-AGB, Manifest, Frontmatter, Registry oder Rechtevergabe.
- Tests: `python -m unittest discover -s tests -v`; Node optional: `node --check app.js`. Windows-Browser, Empfängeridentität im Zielsystem, Live-Scheduler und öffentliche Cloud-Freigabe wurden nicht abgenommen.

Siehe [ACK-Protokoll](docs/ACK.md) und [Quellen-/Releaseplan](docs/SOURCES.md).
