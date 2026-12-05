# -*- coding: utf-8 -*-
"""
Biegung MRd - EN 1992-1-1:2015 §6.1 (Rechteckquerschnitt, einfach bewehrt).
Grundlage NAD-AT: OENORM B 1992-1-1:2018.

Status: PILOT / NOT_FOR_CONSTRUCTION. Eingaben in N, mm, mm2; Ergebnis MRd in kNm.
Aenderung gegenueber der Quelle (AI-WORKBENCH @ 9b78583, EC2_BEAM/ec2_beam/bending.py):
Eingabepruefung. Die Quelle lieferte fuer As < 0 ein negatives MRd mit ductile=True.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .nad_at import ETA, LAMBDA, XI_LIM, Concrete, Steel, fcd, fyd

FCK_MAX_RECT_BLOCK = 50.0  # [MPa] lambda = 0,8 und eta = 1,0 nur bis C50/60 (EN 1992-1-1:2015 §3.1.7(3))


@dataclass
class BendingResult:
    x: float        # Druckzonenhoehe [mm]
    z: float        # innerer Hebelarm [mm]
    mrd: float      # aufnehmbares Moment [kNm]
    xi: float       # x/d
    ductile: bool
    note: str = ""


def _require_positive(**values: float) -> None:
    """Jede Groesse muss eine endliche Zahl > 0 sein, sonst ValueError."""
    for name, value in values.items():
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        if not ok or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} muss eine endliche Zahl > 0 sein, erhalten: {value!r}")


def mrd_rect(As: float, b: float, d: float, concrete: Concrete, steel: Steel,
             eta: float = ETA, lam: float = LAMBDA) -> BendingResult:
    """MRd eines einfach bewehrten Rechteckquerschnitts.

    EN 1992-1-1:2015 §6.1 mit Spannungsblock §3.1.7(3):
      x   = As*fyd / (eta*fcd*b*lam)      [N / (N/mm2 * mm) = mm]
      z   = d - lam*x/2                   [mm]
      MRd = As*fyd*z / 1e6                [Nmm -> kNm]
    As [mm2], b [mm], d [mm].

    ValueError bei Eingaben <= 0 oder nicht endlich, bei fck > 50 MPa mit den
    Standardbeiwerten und bei x > d (Druckzone ausserhalb der Nutzhoehe).
    xi > XI_LIM bleibt ein Ergebnis mit ductile=False (§5.5(4) / NAD-AT).
    """
    _require_positive(As=As, b=b, d=d, eta=eta, lam=lam, fck=concrete.fck, fyk=steel.fyk)
    if concrete.fck > FCK_MAX_RECT_BLOCK and (eta, lam) == (ETA, LAMBDA):
        raise ValueError(f"fck = {concrete.fck} MPa > 50 MPa: lambda/eta nach §3.1.7(3) angeben")
    _fcd = fcd(concrete)
    _fyd = fyd(steel)
    x = As * _fyd / (eta * _fcd * b * lam)
    if x > d:
        raise ValueError(f"x = {x:.1f} mm > d = {d:.1f} mm: Querschnitt mit diesem Modell nicht nachweisbar")
    z = d - lam * x / 2.0
    xi = x / d
    ductile = xi <= XI_LIM
    return BendingResult(x=x, z=z, mrd=As * _fyd * z / 1e6, xi=xi, ductile=ductile,
                         note="ductile" if ductile else "xi > xi_lim (nicht duktil)")


def required_As(med: float, d: float, concrete: Concrete, steel: Steel, z0: float = 0.9) -> float:
    """Naeherung As,erf = MEd / (fyd * z) mit z ~ 0.9 d (Iteration in Pipeline).

    med [kNm] als Betrag >= 0, d [mm], Ergebnis [mm2]. `concrete` bleibt aus
    Gruenden der Signaturgleichheit mit der Quelle erhalten.
    """
    _require_positive(d=d, z0=z0, fyk=steel.fyk)
    ok = isinstance(med, (int, float)) and not isinstance(med, bool)
    if not ok or not math.isfinite(med) or med < 0 or z0 > 1:
        raise ValueError(f"med muss endlich und >= 0 sein, z0 in (0, 1]; erhalten: med={med!r}, z0={z0!r}")
    return med * 1e6 / (fyd(steel) * z0 * d)
