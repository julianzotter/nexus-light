# -*- coding: utf-8 -*-
"""
NAD-AT Steckbrief - OENORM B 1992-1-1:2018 (Nationale Festlegungen zu EN 1992-1-1:2015)
Projekt P205 EISTEICHE | Stand 2026-11-19 | Normengrundlage ID01 (SHA-256-verifiziert).

Jede Konstante traegt ihre Normstelle. Werte gegen das amtliche OENORM-Dokument
gegenzeichnen (4-Augen-Prinzip). Keine Normengenerationen mischen (nicht 2026er EN verwenden).
"""
from dataclasses import dataclass

# Teilsicherheitsbeiwerte (EN 1992-1-1:2015 §2.4.2.4; NAD-AT)
GAMMA_C = 1.50          # Beton
GAMMA_S = 1.15          # Betonstahl
ALPHA_CC = 1.00         # Dauerstandsfestigkeit (NAD-AT, matrixkonsistent: fcd = fck/gc*acc)

# Spannungsblock Rechteck (EN 1992-1-1:2015 §3.1.7(3)) - gueltig fuer fck <= 50 MPa
LAMBDA = 0.80
ETA = 1.00

# Begrenzung Druckzonenhoehe (EN 1992-1-1:2015 §5.5(4) / NAD-AT)
XI_LIM = 0.45           # x/d <= 0.45 fuer C50/60 und darunter

# Querkraft-Druckstrebenwinkel (EN 1992-1-1:2015 §6.2.3(2) / NAD-AT)
COT_THETA_MIN = 1.0
COT_THETA_MAX = 2.5

@dataclass(frozen=True)
class Concrete:
    fck: float; fcm: float; fctm: float; Ecm: float; eps_cu3: float

@dataclass(frozen=True)
class Steel:
    fyk: float; Es: float; ductility: str

# EN 1992-1-1:2015 Tabelle 3.1 (C40/50) und 3.2 (B550B, Klasse B = hochduktil)
C40_50 = Concrete(fck=40.0, fcm=48.0, fctm=3.5, Ecm=35000.0, eps_cu3=3.5e-3)
B550B = Steel(fyk=550.0, Es=200000.0, ductility="B")

def fcd(conc): return conc.fck / GAMMA_C * ALPHA_CC
def fyd(steel): return steel.fyk / GAMMA_S
