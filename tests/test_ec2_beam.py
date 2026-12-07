"""Tests fuer ec2_beam (EC2-Biegepilot, PILOT / NOT_FOR_CONSTRUCTION)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ec2_beam.bending import mrd_rect, required_As  # noqa: E402
from ec2_beam.nad_at import B550B, C40_50, ETA, LAMBDA, Concrete, fcd, fyd  # noqa: E402

B, D = 300.0, 500.0  # [mm]


def test_mrd_rect_hand_calc() -> None:
    """Handrechnung der Quelle: b=300, d=500, As=1000 mm2, C40/50, B550B.

    fcd = 40/1,5 = 26,667; fyd = 550/1,15 = 478,261 N/mm2
    x = 1000*478,261/(1,0*26,667*300*0,8) = 74,73 mm
    z = 500 - 0,4*74,73 = 470,11 mm; MRd = 1000*478,261*470,11/1e6 = 224,84 kNm
    """
    r = mrd_rect(As=1000.0, b=B, d=D, concrete=C40_50, steel=B550B)
    assert abs(r.x - 74.73) < 0.2
    assert abs(r.z - 470.11) < 0.3
    assert abs(r.mrd - 224.85) < 0.5
    assert r.ductile is True
    assert abs(fcd(C40_50) - 26.6667) < 0.01
    assert abs(fyd(B550B) - 478.2609) < 0.01


def test_equilibrium_of_internal_forces() -> None:
    """Summe H = 0: Fc = Fs; Summe M: MRd = Fc*z."""
    as_ = 1000.0
    r = mrd_rect(As=as_, b=B, d=D, concrete=C40_50, steel=B550B)
    fs = as_ * fyd(B550B)                       # [N]
    fc = ETA * fcd(C40_50) * B * LAMBDA * r.x   # [N]
    assert math.isclose(fc, fs, rel_tol=1e-12)
    assert math.isclose(r.mrd, fc * r.z / 1e6, rel_tol=1e-12)


@pytest.mark.parametrize("as_", [-1000.0, 0.0, float("nan"), float("inf"), True, "1000"])
def test_invalid_reinforcement_area_is_rejected(as_: object) -> None:
    with pytest.raises(ValueError):
        mrd_rect(As=as_, b=B, d=D, concrete=C40_50, steel=B550B)  # type: ignore[arg-type]


@pytest.mark.parametrize("b, d", [(-300.0, D), (0.0, D), (B, -500.0), (B, 0.0)])
def test_invalid_section_is_rejected(b: float, d: float) -> None:
    with pytest.raises(ValueError):
        mrd_rect(As=1000.0, b=b, d=d, concrete=C40_50, steel=B550B)


def test_non_ductile_section_is_flagged_not_hidden() -> None:
    """xi = 0,6 > 0,45: As = 0,6*d*eta*fcd*b*lam/fyd = 4014,5 mm2."""
    as_ = 0.6 * D * ETA * fcd(C40_50) * B * LAMBDA / fyd(B550B)
    r = mrd_rect(As=as_, b=B, d=D, concrete=C40_50, steel=B550B)
    assert math.isclose(r.xi, 0.6, rel_tol=1e-12)
    assert r.ductile is False and r.mrd > 0


def test_compression_zone_beyond_effective_depth_is_rejected() -> None:
    """Zweiter Weg zu negativem MRd in der Quelle: x > 2,5 d ergab z < 0."""
    with pytest.raises(ValueError):
        mrd_rect(As=20000.0, b=B, d=D, concrete=C40_50, steel=B550B)


def test_concrete_above_c50_is_outside_the_pilot_domain() -> None:
    c60 = Concrete(fck=60.0, fcm=68.0, fctm=4.4, Ecm=39000.0, eps_cu3=2.9e-3)
    for kw in ({}, {"eta": 0.95, "lam": 0.775}):  # auch die Normwerte nach §3.1.7(3) fuer C60
        with pytest.raises(ValueError):
            mrd_rect(As=1000.0, b=B, d=D, concrete=c60, steel=B550B, **kw)


@pytest.mark.parametrize("kw", [{"lam": 10.0}, {"lam": 0.7}, {"eta": 0.5}, {"eta": 1.2}, {"lam": 0.8 + 1e-9}])
def test_free_stress_block_factors_are_rejected(kw: dict) -> None:
    """F-PR2-02 (ID03): lam=10, As=20000 ergab x=119,6 mm, z=-97,8 mm, MRd=-935,7 kNm, ductile=True."""
    with pytest.raises(ValueError):
        mrd_rect(As=20000.0 if kw.get("lam") == 10.0 else 1000.0, b=B, d=D, concrete=C40_50, steel=B550B, **kw)


def test_explicit_normative_factors_give_the_same_result() -> None:
    r0 = mrd_rect(As=1000.0, b=B, d=D, concrete=C40_50, steel=B550B)
    r1 = mrd_rect(As=1000.0, b=B, d=D, concrete=C40_50, steel=B550B, eta=1.0, lam=0.8)
    assert r0 == r1


@pytest.mark.parametrize("as_", [100.0, 1000.0, 4014.0, 6000.0, 6690.0])  # x = d bei As = 6690,9 mm2
def test_lever_arm_and_moment_stay_in_range(as_: float) -> None:
    """Invarianten: 0 < x <= d, 0,6 d <= z < d, MRd > 0, endlich."""
    r = mrd_rect(As=as_, b=B, d=D, concrete=C40_50, steel=B550B)
    assert 0 < r.x <= D and 0.6 * D <= r.z < D and r.mrd > 0 and math.isfinite(r.mrd)
    assert r.ductile is (r.xi <= 0.45)


def test_required_as_plausibility_and_domain() -> None:
    """As,erf(224,85 kNm) = 224,85e6/(478,261*0,9*500) = 1044,8 mm2 (+4,5 % zu 1000)."""
    assert abs(required_As(224.85, D, C40_50, B550B) - 1044.8) < 0.5
    assert required_As(0.0, D, C40_50, B550B) == 0.0
    for med, d, z0 in [(-10.0, D, 0.9), (10.0, 0.0, 0.9), (10.0, D, 1.2), (float("nan"), D, 0.9)]:
        with pytest.raises(ValueError):
            required_As(med, d, C40_50, B550B, z0=z0)
