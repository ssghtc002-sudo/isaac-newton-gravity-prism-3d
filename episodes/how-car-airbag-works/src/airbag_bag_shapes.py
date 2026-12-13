"""airbag_bag_shapes.py — zero-bpy parametric Nylon 6,6 cushion shapes shared by the 3D build, QA and framing (<= 350 lines).

The bag is a (theta, phi) sphere grid whose poles sit on the bag X axis (theta = 0 -> steering-hub throat, theta = pi ->
driver-side face).  Every shape key is a pure function of (theta, phi), so the same maths gives shape-key vertex positions,
vent-collar tracking and ray-verified dimple contact with the Hybrid-III head sphere.  Chain of keys (convex mix on Basis):
FOLD (Basis, accordion pack) -> BURST (cover-tear plume) -> FULL (sewn 2-panel cushion) -> DIMP_A / DIMP_B (head contact
at 30 ms / at soft stop) -> DEFL (vent-bled, head pocket).
"""
from __future__ import annotations

import math
from typing import Any

import airbag_contract as C

# Bag-local frame: origin = BAG_CENTER_POS (-0.040, 0.0, 0.962), +X toward steering hub (0.140, 0.0, 0.980).
H_LOCAL: tuple[float, float, float] = (0.130, 0.0, 0.012)  # meets Hero_Hub_Bag_Mount_Collar at world X=0.090 (0 wheel BVH overlap!)
# name: (xc, a, ry, rz, wrinkle amp, wrinkle count, seam pinch)
SHAPES: dict[str, tuple[float, float, float, float, float, int, float]] = {
    "FOLD": (0.102, 0.024, 0.042, 0.040, 0.0055, 14, 0.0),
    "BURST": (-0.016, 0.122, 0.156, 0.160, 0.0155, 8, 0.0),
    "FULL": (-0.108, 0.184, 0.295, 0.258, 0.0105, 10, 0.052),
    "DEFL": (-0.100, 0.174, 0.286, 0.248, 0.0180, 9, 0.046),
}
# Mid-flank circular side vents (-Y camera side) strictly clear of windshield/roof above and elbow below!
VENT_DIRS: tuple[tuple[float, float, float], ...] = ((-0.16, -0.96, 0.18), (-0.16, -0.96, -0.14))
VENT_HOLE_RAD = 0.050
CHAIN: tuple[str, ...] = ("FOLD", "BURST", "FULL", "DIMP_A", "DIMP_B", "DEFL")


def _unit(v: tuple[float, float, float]) -> tuple[float, float, float]:
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)


def vent_angles() -> list[tuple[float, float]]:
    """(theta, phi) of the two subtle stitched rear-side vent ports."""
    out = []
    for d in VENT_DIRS:
        u = _unit(d)
        out.append((math.acos(max(-1.0, min(1.0, u[0]))), math.atan2(u[2], u[1])))
    return out


def _soft_cap_z(x_loc: float, z_loc: float) -> float:
    """Smoothly constrain upper bag crown >= 5.2cm below windshield glass & roof header at every X."""
    z_lim = C.windshield_roof_z_at(x_loc + C.BAG_CENTER_POS[0]) - 0.054 - C.BAG_CENTER_POS[2]
    margin = 0.055
    if z_loc <= z_lim - margin:
        return z_loc
    over = (z_loc - (z_lim - margin)) / margin
    return (z_lim - margin) + margin * (over / (1.0 + over))


def base_pos(theta: float, phi: float, name: str) -> tuple[float, float, float]:
    """Full round pillowy cushion anchored continuously to hub throat & strictly >= 4.5cm below windshield."""
    xc, a, ry, rz, wr, nw, pinch = SHAPES[name]
    ct, st = math.cos(theta), math.sin(theta)
    ct_p = math.copysign(abs(ct) ** 0.72, ct)
    st_p = st ** 0.86
    crease = 1.0 + wr * (0.7 * math.cos(nw * phi + 1.8 * theta) + 0.3 * math.sin(6.0 * phi - 3.0 * theta)) * st
    if pinch > 0.0:                                          # soft sewn perimeter seam between front/back panels
        crease *= 1.0 - pinch * math.exp(-((ct - 0.02) / 0.11) ** 2)
    y = ry * st_p * math.cos(phi) * crease
    z = rz * st_p * math.sin(phi) * crease
    x = xc + a * ct_p + (0.14 * z if name in ("FULL", "DEFL") else 0.06 * z)
    # Stout continuous sewn throat anchored right into the steering hub mouth (ZERO detachment gap!)
    t = C.smoothstep(0.74, 1.0, ct) ** 1.25
    th_r = 0.040 * (st / max(0.25, math.sin(math.acos(0.74)))) if ct > 0.74 else 0.0
    x_out = C.lerp(x, H_LOCAL[0], t)
    y_out = C.lerp(y, H_LOCAL[1] + th_r * math.cos(phi), t)
    z_out = C.lerp(z, H_LOCAL[2] + th_r * math.sin(phi), t)
    return (x_out, y_out, _soft_cap_z(x_out, z_out))


def head_center_local(f: float) -> tuple[float, float, float]:
    pose = C.dummy_pose_state(f)
    h = pose["head_c"]
    return (h[0] - C.BAG_CENTER_POS[0], h[1] - C.BAG_CENTER_POS[1], h[2] - C.BAG_CENTER_POS[2])


def dimple_pos(p: tuple[float, float, float], hc: tuple[float, float, float], depth_gain: float = 1.0) -> tuple[float, float, float]:
    """Soft pillowy concave face dimple cradle: wraps around forehead/cheeks with displaced wrinkle lobes."""
    r = C.HEAD_R + 0.016
    dy, dz = p[1] - hc[1], p[2] - hc[2]
    rho = math.hypot(dy, dz)
    if p[0] > 0.02:                                          # only driver-facing pillow hemisphere craters
        return p
    sigma = 0.128                                            # soft forehead/cheek cradle pocket
    x_center = hc[0] + r + 0.008
    x_t = p[0] + max(0.0, x_center - p[0]) * math.exp(-0.5 * (rho / sigma) ** 2)
    if rho < r:
        x_t = max(x_t, hc[0] + math.sqrt(r * r - rho * rho) + 0.006)
    push = max(0.0, x_t - p[0])
    # Pillowy wrap-around cheek/forehead lobe bulge + soft radial compression folds around crater rim
    ang = math.atan2(dz, dy)
    rim_env = math.exp(-0.5 * ((rho - 0.175) / 0.072) ** 2) * (1.0 - C.smoothstep(-0.06, 0.04, p[0]))
    bulge = -(0.036 + 0.0055 * math.cos(7.0 * ang) + 0.0030 * math.sin(11.0 * ang)) * rim_env
    nx = p[0] + (push + bulge) * depth_gain
    return (nx, p[1], _soft_cap_z(nx, p[2]))


def shape_pos(theta: float, phi: float, key: str) -> tuple[float, float, float]:
    """Position for any chain key (DIMP_A at f=bag_full, DIMP_B at f=soft_sink_stop, DEFL carries the DIMP_B pocket)."""
    if key in SHAPES:
        p = base_pos(theta, phi, key)
        if key == "DEFL":
            p = dimple_pos(p, head_center_local(float(C.EV["soft_sink_stop"])))
        return p
    f = float(C.EV["bag_full_30ms"]) if key == "DIMP_A" else float(C.EV["soft_sink_stop"])
    return dimple_pos(base_pos(theta, phi, "FULL"), head_center_local(f))


def shape_weights(f: float) -> dict[str, float]:
    """Convex weights over CHAIN for frame f (sum == 1; folded pack before the seam pops)."""
    ab = C.airbag_and_dummy_state(f)
    m, de = ab["inflate"], ab["deflate"]
    wf = max(0.0, 1.0 - m / 0.4) if m < 0.4 else 0.0
    wb = (m / 0.4 if m < 0.4 else max(0.0, 1.0 - (m - 0.4) / 0.6))
    wfull = 0.0 if m < 0.4 else (m - 0.4) / 0.6
    # contact progress: DIMP_A at 30 ms, DIMP_B synced tightly to face arrival by f=1336
    pa = C.smoothstep(1100.0, float(C.EV["bag_full_30ms"]), f)
    pb = C.smoothstep(float(C.EV["bag_full_30ms"]), 1336.0, f)
    w_full = wfull * (1.0 - pa)
    w_a = wfull * pa * (1.0 - pb)
    w_b = wfull * pa * pb
    w = {"FOLD": wf, "BURST": wb, "FULL": w_full * (1.0 - de), "DIMP_A": w_a * (1.0 - de), "DIMP_B": w_b * (1.0 - de)}
    w["DEFL"] = wfull * de
    return w


def mix_pos(theta: float, phi: float, w: dict[str, float]) -> tuple[float, float, float]:
    x = y = z = 0.0
    for k, wk in w.items():
        if wk <= 1e-5:
            continue
        p = shape_pos(theta, phi, k)
        x, y, z = x + wk * p[0], y + wk * p[1], z + wk * p[2]
    return (x, y, z)


def vent_frame(f: float, idx: int) -> dict[str, Any]:
    """World-space vent-hole centre + outward normal at frame f (for collars, gas jets and talc puffs)."""
    th, ph = vent_angles()[idx]
    w = shape_weights(f)
    p0 = mix_pos(th, ph, w)
    e = 0.02
    pt = mix_pos(th + e, ph, w)
    pp = mix_pos(th, ph + e / max(0.2, math.sin(th)), w)
    t1 = (pt[0] - p0[0], pt[1] - p0[1], pt[2] - p0[2])
    t2 = (pp[0] - p0[0], pp[1] - p0[1], pp[2] - p0[2])
    n = _unit((t1[1] * t2[2] - t1[2] * t2[1], t1[2] * t2[0] - t1[0] * t2[2], t1[0] * t2[1] - t1[1] * t2[0]))
    if n[0] * p0[0] + n[1] * p0[1] + n[2] * p0[2] < 0.0:       # force outward
        n = (-n[0], -n[1], -n[2])
    b = C.BAG_CENTER_POS
    return {"local": p0, "normal": n, "world": (p0[0] + b[0], p0[1] + b[1], p0[2] + b[2])}


def bag_extent_world(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Coarse AABB (world) of the mixed cushion at frame f from a 16x24 sample grid."""
    w = shape_weights(f)
    lo, hi = [1e9] * 3, [-1e9] * 3
    for i in range(17):
        for j in range(24):
            p = mix_pos(math.pi * i / 16.0, 2.0 * math.pi * j / 24.0, w)
            for k in range(3):
                q = p[k] + C.BAG_CENTER_POS[k]
                lo[k], hi[k] = min(lo[k], q), max(hi[k], q)
    return (lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2])
