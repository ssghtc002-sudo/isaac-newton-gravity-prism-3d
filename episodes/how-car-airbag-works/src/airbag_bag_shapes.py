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
    "BURST": (-0.004, 0.112, 0.134, 0.146, 0.0160, 8, 0.0),
    "FULL": (-0.104, 0.184, 0.278, 0.252, 0.0110, 10, 0.052),
    "DEFL": (0.042, 0.032, 0.155, 0.118, 0.0220, 6, 0.032),
}
# Realistic forward-flank circular stitched exhaust ports (strictly forward of driver face -> jets shoot +X/-Y!)
VENT_DIRS: tuple[tuple[float, float, float], ...] = ((0.34, -0.91, 0.18), (0.34, -0.91, -0.15))
VENT_HOLE_RAD = 0.012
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
    """Full round pillowy cushion anchored continuously to hub throat, with true gravity-collapsed limp DEFL drape."""
    xc, a, ry, rz, wr, nw, pinch = SHAPES[name]
    ct, st = math.cos(theta), math.sin(theta)
    ct_p = math.copysign(abs(ct) ** 0.72, ct)
    st_p = st ** 0.86
    crease = 1.0 + wr * (0.68 * math.cos(nw * phi + 2.2 * theta) + 0.32 * math.sin(7.0 * phi - 3.6 * theta)) * st
    if pinch > 0.0:                                          # soft sewn perimeter seam between front/back panels
        crease *= 1.0 - pinch * math.exp(-((ct - 0.02) / 0.11) ** 2)
    y = ry * st_p * math.cos(phi) * crease
    z = rz * st_p * math.sin(phi) * crease
    if name == "DEFL":
        # True gravity-draped limp empty nylon pouch arching smoothly OVER the open lower horn-pad flap before dropping straight down (-Z)!
        drape_w = 1.0 - C.smoothstep(0.72, 0.98, ct)
        u_v = C.clamp(0.5 * (1.0 - ct), 0.0, 1.0)
        sag_w = u_v ** 0.78
        neck_arch = math.exp(-((u_v - 0.13) / 0.14) ** 2)
        hem_ripple = 0.014 * math.sin(5.0 * phi + 0.9) + 0.008 * math.cos(8.0 * phi - 1.4)
        z_drop = 0.026 + 0.022 * neck_arch - 0.260 * sag_w + 0.020 * st_p * math.sin(phi) * (1.0 - 0.65 * sag_w) + hem_ripple * sag_w
        z = C.lerp(z, min(0.038, z_drop), drape_w)
        pleat_y = 0.014 * math.sin(6.0 * phi + 2.2 * u_v) * (0.35 + 0.65 * sag_w)
        y_drape = (0.048 + 0.092 * math.sin(min(1.0, u_v * 1.15) * math.pi * 0.72)) * math.cos(phi) + pleat_y
        y = C.lerp(y, y_drape, drape_w)
        wrinkle_x = (0.014 * math.sin(5.0 * phi + 3.4 * u_v) + 0.007 * math.cos(9.0 * phi - 4.2 * u_v)) * (0.25 + 0.75 * sag_w)
        pouch_thick = 0.016 * math.sin(u_v * math.pi) * (0.5 + 0.5 * math.sin(phi))
        # Arch exit neck -3.2cm toward driver (-X) so draped nylon clears the lowered flap (X>=0.050) by >=15mm everywhere!
        x_drape = 0.066 - 0.016 * sag_w - 0.014 * neck_arch - pouch_thick + wrinkle_x
        x = C.lerp(xc + a * ct_p, x_drape, drape_w)
        low_mask = C.smoothstep(0.008, -0.040, z)
        x = min(x, C.lerp(0.088, 0.072, low_mask))
    else:
        x = xc + a * ct_p + (0.12 * z if name == "FULL" else 0.06 * z)
    # Stout continuous sewn throat anchored right into the steering hub mouth (ZERO detachment gap!)
    t = C.smoothstep(0.76, 1.0, ct) ** 1.30
    th_r = 0.038 * (st / max(0.25, math.sin(math.acos(0.76)))) if ct > 0.76 else 0.0
    x_out = C.lerp(x, H_LOCAL[0], t)
    y_out = C.lerp(y, H_LOCAL[1] + th_r * math.cos(phi), t)
    z_out = C.lerp(z, H_LOCAL[2] + th_r * math.sin(phi), t)
    return (x_out, y_out, _soft_cap_z(x_out, z_out))


def head_center_local(f: float) -> tuple[float, float, float]:
    pose = C.dummy_pose_state(f)
    h = pose["head_c"]
    return (h[0] - C.BAG_CENTER_POS[0], h[1] - C.BAG_CENTER_POS[1], h[2] - C.BAG_CENTER_POS[2])


def dimple_pos(p: tuple[float, float, float], hc: tuple[float, float, float], depth_gain: float = 1.0) -> tuple[float, float, float]:
    """Smooth pillowy concave head cradle ahead of nose/forehead — ZERO sharp vertical top-rim horn/pinch spike!"""
    r = C.HEAD_R + 0.028                                     # 28mm clearance envelope around real MPFB2 nose/brow
    dy, dz = p[1] - hc[1], p[2] - hc[2]
    rho = math.hypot(dy, dz)
    x_mask = 1.0 - C.smoothstep(-0.06, 0.06, p[0])           # smooth transition across equator (ZERO hard cliff!)
    if x_mask <= 1e-5:
        return p
    sigma_y, sigma_z = 0.215, 0.145
    gauss = math.exp(-0.5 * ((dy / sigma_y) ** 2 + (dz / sigma_z) ** 2))
    x_target_ctr = hc[0] + r + 0.032
    x_t = p[0] + max(0.0, x_target_ctr - p[0]) * gauss
    if rho < r:
        x_t = max(x_t, hc[0] + math.sqrt(r * r - rho * rho) + 0.028)
    push = max(0.0, x_t - p[0]) * x_mask
    # Soft pillowy crease modulation ONLY (ZERO negative backward spike-lip pulling top crown into a horn!)
    ang = math.atan2(dz, dy)
    rim_env = math.exp(-0.5 * ((rho - 0.19) / 0.085) ** 2) * x_mask
    soft_roll = (0.0040 * math.cos(7.0 * ang) + 0.0025 * math.sin(11.0 * ang)) * rim_env
    nx = p[0] + (push + soft_roll) * depth_gain
    return (nx, p[1], _soft_cap_z(nx, p[2]))


def shape_pos(theta: float, phi: float, key: str) -> tuple[float, float, float]:
    """Position for any chain key (DIMP_A at f=bag_full, DIMP_B at peak head cradle f=1356, DEFL = gravity-draped limp)."""
    if key in SHAPES:
        return base_pos(theta, phi, key)
    f = float(C.EV["bag_full_30ms"]) if key == "DIMP_A" else 1356.0
    return dimple_pos(base_pos(theta, phi, "FULL"), head_center_local(f))


def shape_weights(f: float) -> dict[str, float]:
    """Convex weights over CHAIN for frame f (sum == 1; folded pack before seam pops -> full -> 1344 cradle -> 1548 50% defl)."""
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
