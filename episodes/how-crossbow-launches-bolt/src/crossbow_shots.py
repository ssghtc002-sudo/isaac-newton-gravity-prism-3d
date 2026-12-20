"""crossbow_shots.py — V40 9:16 Cinema Camera Knots, `camera_pose_at` & Hero AABBs (ZERO `bpy`, <= 350 lines).

Split out of `crossbow_contract.py` (re-exported there). `crossbow_contract` is imported lazily inside the
functions so `from crossbow_shots import ...` at the bottom of the contract never forms a circular import.
"""
from __future__ import annotations

from typing import Any

Vec3 = tuple[float, float, float]

# (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — camera always on the -Y side looking +Y (180-degree axis)
_CAM_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Shot 1A (1..78): macro mute-test — overridden below (tracks the cocking hooks dragging the string down the rail)
    (1.0, (0.50, -0.46, 1.52), (0.29, -0.02, 1.384), 70.0, 2.2, 0.0),
    (78.0, (0.36, -0.44, 1.51), (0.16, -0.02, 1.384), 72.0, 2.2, 0.0),
    # Shot 1B (79..192): waist-up front-3/4 hero — marksman face, gloved hand cranking spool, GOYAL S MO & flexing limbs
    (79.0, (1.28, -1.28, 1.50), (-0.04, -0.02, 1.47), 30.5, 3.0, -0.5),
    (136.0, (1.24, -1.24, 1.51), (-0.05, -0.02, 1.47), 31.0, 3.0, -0.2),
    (192.0, (1.20, -1.20, 1.52), (-0.06, -0.02, 1.47), 31.5, 3.0, 0.0),
    # Shot 1C (193..300): high forward dive over the riser into the bending limbs as the strain glow ignites (f=225)
    (193.0, (1.46, -0.76, 2.06), (0.30, 0.00, 1.40), 23.0, 3.6, 0.8),
    (246.0, (1.40, -0.72, 2.00), (0.31, 0.00, 1.40), 23.0, 3.6, 0.4),
    (300.0, (1.34, -0.68, 1.94), (0.32, 0.00, 1.40), 23.0, 3.6, 0.0),
    # Shot 1D (301..444): heroic eye-level front-3/4 — glowing limbs span chest cleanly BELOW marksman's eyes/face
    (301.0, (1.76, -0.82, 1.46), (0.24, 0.02, 1.44), 25.0, 3.8, -0.4),
    (372.0, (1.72, -0.86, 1.47), (0.24, 0.02, 1.44), 25.5, 3.8, -0.2),
    (444.0, (1.68, -0.90, 1.48), (0.24, 0.02, 1.44), 26.0, 3.8, 0.0),
    # Shot 2A (445..682): tight CNC trigger-box cutaway — glowing steel latch holding taut string, bolt slides in & seats
    (445.0, (-0.068, -0.60, 1.392), (-0.072, 0.00, 1.330), 56.0, 4.8, 0.2),
    (530.0, (-0.068, -0.58, 1.392), (-0.072, 0.00, 1.330), 57.0, 4.8, 0.0),
    (682.0, (-0.068, -0.62, 1.394), (-0.072, 0.00, 1.332), 55.0, 5.0, -0.2),
    # Shot 2B (683..795): clean cinematic OTS past collared field-jacket shoulder down scope & rail
    (683.0, (-1.74, -1.12, 1.56), (0.12, 0.00, 1.40), 50.0, 3.4, 0.2),
    (740.0, (-1.68, -1.06, 1.55), (0.14, 0.00, 1.40), 51.5, 3.4, 0.0),
    (795.0, (-1.62, -1.02, 1.54), (0.16, 0.00, 1.40), 52.5, 3.4, -0.1),
    # Shot 2C (796..890): true-1.63 m girl volunteer waist-up portrait + life-size red apple in sunlit clearing
    (796.0, (7.08, -2.22, 1.38), (8.40, 0.00, 1.32), 45.0, 3.4, 0.1),
    (845.0, (7.12, -2.16, 1.38), (8.40, 0.00, 1.32), 46.0, 3.4, 0.0),
    (890.0, (7.16, -2.10, 1.38), (8.40, 0.00, 1.33), 47.0, 3.4, -0.1),
    # Shot 3A (891..1090): gloved trigger squeeze -> glowing sear drops + sparks
    (891.0, (-0.074, -0.61, 1.394), (-0.080, 0.00, 1.326), 55.5, 4.8, -0.2),
    (960.0, (-0.074, -0.60, 1.394), (-0.080, 0.00, 1.326), 56.5, 4.8, 0.0),
    (1090.0, (-0.074, -0.63, 1.396), (-0.080, 0.00, 1.328), 54.5, 5.0, 0.2),
    # Shot 3B-Launch (1091..1195): NEW rising crane over the marksman's shoulder — limbs whip straight across frame, bolt rips up-frame
    (1091.0, (-0.62, -0.36, 1.92), (0.40, 0.00, 1.38), 21.0, 4.0, 0.0),
    (1146.0, (-0.60, -0.34, 2.00), (0.41, 0.00, 1.38), 21.5, 4.0, 0.0),
    (1195.0, (-0.58, -0.32, 2.08), (0.42, 0.00, 1.38), 22.0, 4.0, 0.0),
    # Shot 3B-Chase (1196..1302): dynamic chase cam overridden below
    (1196.0, (-0.15, -0.50, 1.37), (1.10, -0.03, 1.37), 31.0, 3.2, 0.0),
    (1302.0, (2.65, -0.46, 1.46), (3.90, -0.02, 1.46), 32.0, 3.2, 0.0),
    # Shot 4 (1303..1560): true-1.63 m girl waist-up hero AAR-PAAR apple pierce & relieved reaction
    (1303.0, (7.04, -2.28, 1.39), (8.40, 0.00, 1.33), 44.0, 3.6, 0.2),
    (1442.0, (7.08, -2.22, 1.39), (8.40, 0.00, 1.33), 45.0, 3.6, 0.0),
    (1520.0, (7.14, -2.14, 1.38), (8.40, 0.00, 1.32), 46.0, 3.4, 0.0),
    (1560.0, (7.18, -2.10, 1.38), (8.40, 0.00, 1.32), 46.5, 3.4, 0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _macro_hook_track(C: Any, f: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Shot 1A: 70 mm macro riding beside the -Y cocking hook as it drags the string back (camera lags 35% -> drift)."""
    sx = float(C.limb_and_string_pose(f)["string_center"][0])
    s0 = float(C.limb_and_string_pose(1.0)["string_center"][0])
    lag = s0 + 0.65 * (sx - s0)
    u = C.smoothstep(1.0, 78.0, f)
    loc = (lag + 0.20, C.lerp(-0.47, -0.43, u), C.lerp(1.525, 1.505, u))
    tgt = (sx + 0.025, -0.022, 1.384)
    return loc, tgt, C.lerp(70.0, 74.0, u), 2.2, C.lerp(0.6, 0.0, u)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting HARD_CUT_PRE_FRAMES)."""
    import crossbow_contract as C
    f = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    cuts = (0.0,) + tuple(float(c) for c in C.HARD_CUT_PRE_FRAMES) + (float(C.TOTAL_FRAMES),)
    lo, hi = 0.0, float(C.TOTAL_FRAMES)
    for a, b in zip(cuts, cuts[1:]):
        if a < f <= b or (a == 0.0 and f <= b):
            lo, hi = a, b
            break
    knots = tuple(k for k in _CAM_KNOTS if lo < k[0] <= hi or (lo == 0.0 and k[0] <= hi))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    if f <= 78.0:
        loc, tgt, lens, fstop, roll = _macro_hook_track(C, f)
    if 1196.0 <= f <= 1302.0:
        bp = C.bolt_pose_at(f)
        cx, cz = float(bp["center"][0]), float(bp["center"][2])
        u_c = C.smoothstep(1196.0, 1302.0, f)
        loc = (cx - C.lerp(1.38, 1.32, u_c), C.lerp(-0.52, -0.48, u_c), cz - 0.006)
        tgt = (cx + 0.34, -0.04, cz - 0.008)
        lens, fstop, roll = C.lerp(30.5, 32.0, u_c), 3.2, 0.0
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= f <= f1), C.SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Active hero focus AABB per subshot for 8-corner 9:16 framing QA."""
    import crossbow_contract as C
    if f <= 78.0:
        sx = float(C.limb_and_string_pose(f)["string_center"][0])
        return ((sx - 0.006, -0.040, 1.374), (sx + 0.034, -0.022, 1.392))
    if f <= 192.0: return ((-0.44, -0.16, 1.24), (0.34, 0.16, 1.68))
    if f <= 300.0: return ((0.18, -0.40, 1.34), (0.56, 0.40, 1.43))
    if f <= 444.0: return ((0.18, -0.40, 1.34), (0.56, 0.40, 1.43))
    if f <= 682.0: return ((-0.15, -0.04, 1.26), (0.00, 0.04, 1.40))
    if f <= 795.0: return ((-0.18, -0.12, 1.30), (0.48, 0.12, 1.48))
    if f <= 890.0: return ((8.18, -0.18, 0.98), (8.62, 0.18, 1.74))
    if f <= 1090.0: return ((-0.16, -0.04, 1.25), (-0.01, 0.04, 1.40))
    if f <= 1195.0: return ((0.18, -0.40, 1.33), (0.66, 0.40, 1.43))
    if f <= 1302.0:
        bp = C.bolt_pose_at(f)
        cx, cz = float(bp["center"][0]), float(bp["center"][2])
        return ((cx - 0.24, -0.02, cz - 0.04), (cx + 0.24, 0.02, cz + 0.04))
    return ((8.14, -0.18, 0.98), (8.66, 0.18, 1.76))
