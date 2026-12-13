"""torpedo_cam_contract.py — Pure-Python 9:16 camera knots & hero AABBs (zero bpy; split from torpedo_contract <=350 lines).

V2.2: B1 stays deep subsea macro (f=1..660); B2-B4 sit at true split-level waterline (Z=+0.72..+1.85m, Y=-62..-86m)
so the destroyer floats accurately at Z=0 under open 4K HDRI sky while subsea cross-section shows blast/bubble/jet/snap.
"""
from __future__ import annotations

from typing import Any

import torpedo_contract as C

# B1 knots: (frame, offset loc-tgt, tgt_dz relative to torpedo Z, lens_mm, fstop, roll_deg)
_B1_KNOTS: tuple[tuple[float, tuple[float, float, float], float, float, float, float], ...] = (
    (1.0,   (11.5, -17.5, -0.85), -0.45, 48.0, 4.8,   0.8),
    (270.0, (11.8, -17.0, -0.95), -0.45, 48.0, 4.8,   1.2),
    (396.0, ( 1.3,  -5.8, -0.80),  0.86, 28.5, 4.8, -10.0),
    (495.0, ( 1.1,  -5.8, -0.82),  0.88, 28.5, 4.8, -11.5),
    (660.0, ( 1.1,  -5.8, -0.80),  0.86, 28.5, 4.8, -10.5),
)

# B2-B3 knots (f=661..1554): TRUE SPLIT-LEVEL WATERLINE (Z=+0.72..+0.92m, Y=-62..-70m, 24mm)
_B23_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (661.0,  (-2.5, -62.0, 0.72), (0.0, 0.0, -4.4), 24.5, 5.6,  0.0),
    (785.0,  (-1.8, -62.0, 0.74), (0.0, 0.0, -4.6), 24.0, 5.6, -0.4),
    (975.0,  ( 0.0, -68.0, 0.86), (0.0, 0.0, -4.2), 24.0, 5.6, -0.6),
    (1290.0, ( 1.4, -64.0, 0.78), (0.0, 0.0, -5.0), 24.0, 5.6,  0.5),
    (1440.0, ( 1.0, -70.0, 0.82), (0.0, 0.0, -5.2), 24.0, 5.6,  0.8),
    (1554.0, (-0.8, -70.0, 0.80), (0.0, 0.0, -5.0), 24.0, 5.6,  0.5),
)

# B4 knots (f=1555..1920): TIGHT KEEL-FRACTURE CUTAWAY PUSH-IN (f=1700) -> RISING CRANE SPLIT-HULL SINK (Z=+0.42..+1.75m)
_B4_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1555.0, (-1.4, -48.0, 0.56), (0.0, 0.0, -6.2), 26.8, 5.6,  0.4),
    (1660.0, (-0.3, -39.5, 0.46), (0.0, 0.0, -7.2), 28.2, 5.6,  0.1),
    (1700.0, ( 0.0, -37.5, 0.42), (0.0, 0.0, -7.4), 28.5, 5.6,  0.0),
    (1740.0, ( 1.0, -68.0, 1.05), (0.0, 0.0, -5.8), 24.4, 5.6, -0.6),
    (1840.0, ( 2.2, -76.0, 1.45), (0.0, 0.0, -6.2), 23.8, 5.6, -0.8),
    (1920.0, ( 3.8, -82.0, 1.75), (0.0, 0.0, -6.6), 23.2, 5.6, -0.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _spline(knots: tuple[Any, ...], f: float, getter: Any) -> Any:
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    a0, a1, a2, a3 = getter(k0), getter(k1), getter(k2), getter(k3)
    if isinstance(a1, tuple):
        return tuple(_catmull(a0[j], a1[j], a2[j], a3[j], t) for j in range(len(a1)))
    return _catmull(a0, a1, a2, a3, t)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 cinema camera pose (Catmull-Rom per beat; hard cuts at f=660|661 and f=1554|1555)."""
    f = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= f <= f1), C.SUBSHOTS[0][0])
    if f <= 660.0:
        tx, ty, tz = C.torpedo_pose(f)["loc"]
        u_nose = C.smoothstep(340.0, 415.0, f)
        off = _spline(_B1_KNOTS, f, lambda k: k[1])
        dz = _spline(_B1_KNOTS, f, lambda k: k[2])
        tgt = (tx + C.lerp(-0.85, 1.35, u_nose), ty, tz + dz)
        loc = (tgt[0] + off[0], tgt[1] + off[1], tgt[2] + off[2])
        lens = _spline(_B1_KNOTS, f, lambda k: k[3])
        fstop = _spline(_B1_KNOTS, f, lambda k: k[4])
        roll = _spline(_B1_KNOTS, f, lambda k: k[5])
    else:
        knots = _B23_KNOTS if f <= 1554.0 else _B4_KNOTS
        loc = _spline(knots, f, lambda k: k[1])
        tgt = _spline(knots, f, lambda k: k[2])
        lens = _spline(knots, f, lambda k: k[3])
        fstop = _spline(knots, f, lambda k: k[4])
        roll = _spline(knots, f, lambda k: k[5])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": C.clamp(fstop, 3.4, 6.4), "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 395.0:
        tx, _, tz = C.torpedo_pose(f)["loc"]
        return ((tx - 2.84, -0.48, tz - 0.50), (tx + 2.90, 0.48, tz + 0.56))
    if f <= 660.0:
        tx, _, tz = C.torpedo_pose(f)["loc"]  # cutaway nose + magnetic flux column up to overhead keel
        return ((tx + 0.90, -0.45, tz - 0.30), (tx + 2.30, 0.45, tz + 2.10))
    if f <= 1554.0:
        return ((-18.0, -8.5, -16.0), (18.0, 8.5, 6.0))
    if f <= 1703.0:
        return ((-8.5, -7.0, -14.5), (8.5, 7.0, -2.5))
    return ((-24.0, -8.5, -18.0), (24.0, 8.5, 8.0))
