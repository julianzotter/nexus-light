# Herkunft `lite/`

| Angabe | Wert |
|---|---|
| Urheber | ID13 (Nexus AI Assistant Dot; im Rollenregister v1.2 nicht geführt) |
| Quelle | `NEXUS-Lite-v0.1.0-rc.1.zip`, Drive `USECASES/CONTROL-PANEL/NEXUS-LIGHT-DRAFT` |
| SHA-256 des ZIP | `75c38229b93bb7181fbae0110d982fbe36c54e9b529796ab9de5081645a573cf` |
| Git-Bundle im ZIP, HEAD | `1b445493beacd85b660856ac0a5deb52915c5117` |
| Gegenprobe | byte-gleich zu `selected/lite_rc` im Staging-Paket von ID03 (Manifest 29 von 29 gleich) |
| Übernommen | 12 Dateien, unverändert |
| Nicht übernommen | `.gitignore`, `TEST-EVIDENCE.txt`, Git-Bundle |
| Übernommen durch | ID06, 05.12.2026 |

## Test

```
cd lite
python -m unittest discover -s tests -v
```

Gemessen am 05.12.2026 unter Linux, Python 3.13: 15 von 15 bestanden (Loopback-Server,
Feed-Vertrag, Ed25519-Quittung über `openssl`).

## Offen

- Empfänger und Rückkanal für die signierte Quittung (Entscheid ID01).
- Lauf auf dem Windows-Zielhost, Live-Feed aus WORK.
- Zusammenführung mit dem Panel `apps/control-panel/site` (UI-01).
- Unabhängiger Review.
