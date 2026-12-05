# Quellenwahl und Releasepfad

**Kernquelle:** NEXUS-Plattform, Vertrags- und UI-Vorbild bei `30ea13983d5bc4bb2cff2bee3e9e804d2744381a`. Relevante Pfade: `schemas/control-data.schema.json`, `tools/build_control_data.py`, `apps/control-panel/site/freshness.js`, Monitor- und Delivery-Workflows. Übernommen wurden Vertragslogik, Quellzeit-Regel, SHA-Bindung und Status-Trennung; Lite ist eine eigene kleine Implementierung, kein Kopieren unbekannter Deployments. Die Studio/Workbench-Anlagen liefern anzeigebezogene Muster, nicht Produktionsstatus.

**Ausgeschlossen:** dynamische Website- und Provideranbindungen, R2-/GitHub-/Drive-Mutationen, integrierte Secrets, Schreib-APIs, LLM-Advice, WebGL, Voice, Pyodide, Fachsolver und separate Knowledge-Graph-/Migrationsstapel. Kleinere Angriffsfläche; nur überprüfbare Kernstrecke. Die aktiven Regeln und bestehenden Ablagen sind nicht ersetzt.

**Privater Auswahlcheck:** GitHub-Repositories und Drive-Bereiche wurden nach Zweck bewertet, nicht komplett gespiegelt. Engineering- und Facharchive bleiben Referenz. Die Workspace-Windows-Ordner sind in dieser Ausführung nicht direkt zugänglich; aus ihrem Inventar wurde kein Produktionsstatus übernommen.

## Reihenfolge
1. RC commit- und hashgebunden prüfen. Reale Quelle read-only importieren, Testpayloads privat halten.
2. Windows-Python/Browser und autorisierte Empfänger-Runtime testen; Schlüsselbindung und tatsächliche Rollenfähigkeit schriftlich belegen.
3. Drei planmäßige zustellende Läufe mit Empfänger-ACK und unabhängiger Prüfung. Fehlendes ACK bleibt eigener Status; kein Bestandteil einer synthetischen Erfüllung.
4. Dann entscheidet ID01 über Name, Owner/Sichtbarkeit und einmaligen eng begrenzten Remote-Write für **ein separates Repo**. Erst nach akzeptiertem Review ein technischer Release; unabhängige fachliche Freigaben bleiben außerhalb des Lite-Kerns.
