# NEXUS Work-Order-Datenpunkt (privat) · v2

Status: ENTWURF, nicht deployt. Deployment auf ChatGPT Sites (`nexus-work-sync.julianzotter.chatgpt.site`, R2-Binding `BUCKET`) bleibt bei ID01 bzw. dem Site-Eigentümer.

## Routen

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/` | Übersichtsseite; sendet Index und v1-Beleg per `postMessage` an das Panel (Popup-Fallback) |
| GET | `/api/v1/work-orders` | Index aller Aufträge `{version:2, updatedAt, orders:[…]}`, neueste zuerst, `ETag` / `304` |
| GET | `/api/v1/work-orders/{WO-JJJJMMTT-ID##-THEMA}` | Beleg eines Auftrags, `ETag` / `304` |
| PUT | `/api/v1/work-orders/{…}` | nur serverseitig: kein `Origin`, `X-Nexus-Sync: verified-v2` (v1 weiter gültig), JSON ≤ 8 kB, Schema v2, `checkedAt` monoton |

- v1 (`WO-20261124-ID05-SYSTEMEVAL`, Schema 1) bleibt unverändert les- und schreibbar, gleicher R2-Schlüssel.
- Schema v2: `version`, `order` (= Pfad), `writer` (ID01–ID08), `checkedAt`, `title?`, mindestens `git` oder `drive`, `process{pr,delivery,ack,review,approval,commit?}`.
- Index-Update mit ETag-Bedingung und 3 Wiederholungen; `indexed:false` in der Antwort meldet einen verlorenen Wettlauf.
- CORS nur für das Panel-Origin, mit `Access-Control-Expose-Headers: ETag`. GET-Antworten `private, no-cache` → der Browser revalidiert, statt neu zu laden.

## Live-Aktualisierung im Panel

`site/datapoint.js` fragt den Index alle 20 s ab, nur bei sichtbarem Tab (`visibilitychange` löst sofort aus). Unverändert ⇒ `304`, keine Daten. Server-Sent Events wären bei R2 ohne Durable Objects ein Polling im Worker und bringen keinen Vorteil.
Voraussetzung für den Direktabruf: Owner-Sitzung am Datenpunkt im selben Browser (Third-Party-Cookie). Ohne sie: „Privaten Datenpunkt öffnen“ → Popup liest und schickt den Index per `postMessage`.

## Schreiber-Werkzeug

`tools/workorder_push.py --order … --writer ID06 --pr 146` baut einen v2-Beleg aus GitHub (Dry-Run). `--send` braucht `NEXUS_SITES_TOKEN` und sendet `OAI-Sites-Authorization: Bearer …`. `approval` nie ohne ID01-Beleg auf `APPROVED` setzen.

## Tests

`node --test apps/control-panel/workorder-api/server/index.test.mjs` (gemocktes R2, ohne Netz; läuft in `ci.yml`). Nicht getestet: echtes Sites-Gate, R2-Konsistenz unter Last, Third-Party-Cookie-Verhalten in Chrome/Edge/Safari.

## Prüfung Authentifizierung (Stand 2026-11-30)

| Punkt | Befund | Quelle |
|---|---|---|
| Wer authentifiziert | Das owner-private Sites-Gate (`OAI-Sites-Authorization`), nicht der Worker-Code | `server/index.js`, Kommentar im Code |
| Belegter Schreiber | ID05 (Perplexity), PUT + GET-Readback HTTP 200 am 2026-11-25 | `reports/system-evaluation/26_11_25_0015_ID05_STATUS_WORKORDER_SYNC_DATENPUNKT_LEDGER-PENDING.md` |
| ID01-Browserpfad | Nicht geprüft (laut demselben Bericht) | ebd. |
| Schwäche | Das Feld `writer` wird vom Schreiber selbst gesetzt; der Worker kennt die Token-Identität nicht | Code |
| Schwäche | Ein Token ohne Ablauf und ohne Rotation ist ein Dauerschlüssel | Annahme, Token-Eigenschaften nicht einsehbar |
| Claude-Cloud | Kein Token, Domain im Netz-Allowlist nicht freigegeben | diese Sitzung |

## Vorschlag Dienstzugänge (ID01 entscheidet)

| Zugang | Wer | Rechte | Begründung |
|---|---|---|---|
| **A · GitHub-Actions-Schreiber** (empfohlen, einziger Dauer-Schreiber) | Repo-Secret `NEXUS_SITES_TOKEN` in einem geschützten Environment `work-sync` (Required reviewer ID01) | PUT über `tools/workorder_push.py` nach Merge/Monitor | Ein Pfad, jede Schreibung hat eine Run-ID; Agenten schreiben über PR → Actions statt direkt |
| B · ID05 Perplexity | bestehender Zugang | PUT | befristet behalten, bis A läuft; danach entziehen |
| C · ID01 Browser | Owner-Sitzung | GET (Panel-Index, Popup) | Lesen ohne Token; kein Schreibbedarf |
| D · Agenten ID02/ID03/ID06 | kein eigener Token | – | schreiben über A; vermeidet verteilte Schlüssel |
| Domainfreigabe Claude-Cloud | nur falls direktes Lesen nötig: `nexus-work-sync.julianzotter.chatgpt.site` im Netzwerk-Allowlist der Umgebung | GET | Optional; Schreiben bleibt bei A |

Betriebsregeln: Token je Zugang getrennt, Ablauf ≤ 90 Tage, Rotation im Kalender, Entzug sofort bei Rollenwechsel (Rollenmatrix `registry/roles/role_capability_matrix.json`). Tokens nie in Chat, Berichte oder Drive.
