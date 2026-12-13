"""hero_sub_breach_surf.py — Organic Hull Runoff Ribbons, Boiling Surf Billows & Waterline Impact Trough (f>=1848 ONLY, <= 170 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hero_sub_breach as BR
import sub_contract as C


def _add_surf_billow_shell(
    bm: Any, uv_l: Any, cx: float, cy: float, rx: float, ry: float, h: float,
    yaw: float, ph: float, shells: int = 2,
) -> None:
    """Append concentric multi-shell smooth feathered whitewater surf billows hugging Z=0..h."""
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    for sh in range(shells):
        sc = 1.0 - 0.24 * sh
        rxs, rys, hs = rx * sc, ry * sc, h * (0.94 + 0.14 * sh)
        nu, nv = 22, 10
        grid: list[list[Any]] = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            ring_r = math.sin(math.pi * 0.52 * (0.14 + 0.86 * v))
            z_dome = hs * math.sin(math.pi * (v ** 0.72))
            row: list[Any] = []
            for iu in range(nu):
                ang = 2.0 * math.pi * (iu / float(nu))
                wob = 1.0 + 0.22 * math.sin(3.0 * ang + 2.5 * v + ph) + 0.14 * math.cos(5.0 * ang - 3.2 * v + ph)
                lx = rxs * ring_r * wob * math.cos(ang)
                ly = rys * ring_r * wob * math.sin(ang)
                zz = -0.18 + z_dome * (0.78 + 0.22 * math.sin(4.0 * ang + ph + 1.1 * sh))
                wx = cx + lx * cyaw - ly * syaw
                wy = cy + lx * syaw + ly * cyaw
                row.append(bm.verts.new(Vector((wx, wy, zz))))
            grid.append(row)
        BR._quad_grid(bm, uv_l, grid, nu, nv, wrap_u=True)


def build_organic_breach_cascade_and_drips(mats: dict[str, Any], col: Any, sub_root: Any) -> tuple[Any, Any]:
    """Staggered irregular organic pouring water ribbons + detached keel droplets/mist streaks (ZERO shower curtain!)."""
    gx, gy, gz = -0.5462, 0.0549, -0.8359  # World -Z in sub-local space at f=1895 (pitch=33.1deg, roll=-3.76deg)
    bm_c = bmesh.new(); uv_c = bm_c.loops.layers.uv.new("UVMap")
    # 18 staggered irregular ribbons: (side_y, x0, x1, y_off, z_base, drop_mult, curl_y, phase)
    ribbon_specs = (
        (-1.0, -1.5,  5.5, 0.14, -4.60, 1.06, 0.48, 0.3), (-1.0,  3.2,  9.8, 0.42, -4.42, 0.76, 0.85, 1.4),
        (-1.0,  7.0, 14.2, 0.18, -4.68, 1.08, 0.56, 2.5), (-1.0, 11.4, 17.8, 0.52, -4.45, 0.64, 0.96, 3.7),
        (-1.0, 14.5, 22.4, 0.22, -4.64, 1.07, 0.62, 4.9), (-1.0, 19.2, 25.0, 0.58, -4.40, 0.58, 1.05, 6.1),
        (-1.0, 22.0, 29.8, 0.20, -4.58, 1.06, 0.68, 7.3), (-1.0, 26.8, 32.4, 0.48, -4.38, 0.72, 0.94, 8.5),
        (-1.0, 29.2, 36.2, 0.24, -4.48, 1.05, 0.72, 9.7), (-1.0, 33.4, 38.8, 0.38, -4.32, 0.84, 0.88, 10.9),
        (-1.0,  1.0,  7.4, 0.06, -4.88, 0.92, 0.34, 12.1), (-1.0, 10.0, 18.6, 0.08, -4.86, 1.04, 0.42, 13.3),
        (-1.0, 20.5, 28.6, 0.10, -4.82, 0.98, 0.46, 14.5), (-1.0, 30.8, 37.8, 0.14, -4.65, 0.90, 0.54, 15.7),
        ( 1.0,  2.0, 12.5, 0.28, -4.55, 1.06, 0.58, 16.9), ( 1.0, 11.2, 23.0, 0.36, -4.52, 1.04, 0.66, 18.1),
        ( 1.0, 21.5, 31.5, 0.32, -4.48, 1.05, 0.64, 19.3), ( 1.0, 29.8, 37.6, 0.28, -4.36, 0.88, 0.70, 20.5),
    )
    for sy, x0, x1, y_off, z_base, d_mult, cy_sw, ph in ribbon_specs:
        nu, nv = 18, 16
        grid: list[list[Any]] = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            row: list[Any] = []
            for iu in range(nu + 1):
                u = iu / float(nu)
                x_b = C.lerp(x0, x1, u)
                bow_t = math.sqrt(max(0.10, 1.0 - (max(0.0, x_b - 18.0) / 28.5) ** 2))
                y_att, z_att = sy * (2.55 * bow_t + y_off), z_base * bow_t
                h_sea = max(4.2, 7.47 + x_b * 0.5462 + z_att * 0.8359 + 1.6)
                edge_taper = 0.72 + 0.28 * math.sin(math.pi * u)
                wavy_len = 0.86 + 0.22 * math.sin(u * 7.5 + ph) + 0.12 * math.cos(u * 13.0 - ph)
                drop = h_sea * d_mult * edge_taper * wavy_len
                sway_x = (0.48 * math.sin(u * 6.5 + v * 3.8 + ph) + 0.24 * math.cos(u * 11.0 - v * 4.5)) * (v ** 1.15)
                sway_y = sy * (cy_sw * (v ** 1.25) + 0.42 * math.cos(u * 7.0 - v * 4.2 + ph) * v)
                row.append(bm_c.verts.new(Vector((x_b + gx * drop * v + sway_x, y_att + gy * drop * v + sway_y, z_att + gz * drop * v))))
            grid.append(row)
        BR._quad_grid(bm_c, uv_c, grid, nu, nv)
    cascade = BR.make_vfx_obj("VFX_Breach_Cascade", bm_c, mats.get("breach_runoff", mats["breach_spray"]), col, sub_root, subsurf_levels=1)

    # 1,250 multi-scale detached water streaks, keel tear-off globs & wind-blown mist droplets strictly under lower keel
    bm_d = bmesh.new()
    for k in range(1250):
        x_b = C.lerp(-1.5, 40.5, BR._hash01(k * 17.3 + 0.7))
        sy = -1.0 if (k % 5 != 0) else 1.0
        bow_t = math.sqrt(max(0.10, 1.0 - (max(0.0, x_b - 18.0) / 28.5) ** 2))
        y_att, z_att = sy * (2.15 * bow_t + 0.22 + 0.82 * BR._hash01(k * 11.7)), -4.50 * bow_t
        v = 0.04 + 0.94 * (BR._hash01(k * 23.1 + 0.4) ** 0.88)
        drop = max(4.0, 7.47 + x_b * 0.5462 + z_att * 0.8359 + 1.2) * v
        # Power-law droplet size: tiny mist specks + occasional chunky keel tear-off ribbons
        r_drip = 0.008 + 0.036 * (BR._hash01(k * 5.3 + 0.2) ** 2.4)
        st_z = 3.2 + 2.8 * BR._hash01(k * 31.7)
        BR.add_micro_bubble(
            bm_d, None,
            (
                x_b + gx * drop + (BR._hash01(k * 7.9) - 0.5) * (0.65 + 0.95 * v),
                y_att + gy * drop + sy * (0.72 * (v ** 1.15) + (BR._hash01(k * 29.3) - 0.5) * (0.65 + 0.85 * v)),
                z_att + gz * drop,
            ),
            r_drip, stretch=(0.38, 0.38, st_z), pitch_rad=math.radians(-33.1),
        )
    drop_mat = mats.get("breach_water_droplet", mats["spray_bubble"])
    return cascade, BR.make_vfx_obj("VFX_Breach_Drips", bm_d, drop_mat, col, sub_root)


def build_surf_billows_and_impact_trough(mats: dict[str, Any], col: Any, root: Any) -> dict[str, Any]:
    """Dense multi-shell stern-to-midship whitewater surf billows + boiling waterline waterfall impact trough (f>=1848 ONLY)."""
    foam_mat = mats.get("breach_foam_turbulent", mats["breach_spray"])
    drop_mat = mats.get("breach_water_droplet", mats["spray_bubble"])

    # 1. Dense multi-shell feathered white spray billows wrapping stern-to-midship breach collar (kills blue ice ridges!)
    bm_b = bmesh.new(); uv_b = bm_b.loops.layers.uv.new("UVMap")
    billow_specs = (
        # (cx, cy, rx, ry, h, yaw_deg, phase, shells) — strictly at/below waterline collar (z<=4.6m), clear of sail!
        (-10.5, -5.8, 6.4, 4.2, 3.6, -24.0, 0.4, 2), ( -4.2, -6.8, 6.8, 4.4, 3.4, -12.0, 1.7, 2),
        (  2.6, -7.2, 7.2, 4.6, 3.1,   4.0, 3.0, 2), (  9.2, -6.2, 6.8, 4.2, 2.8,  14.0, 4.3, 2),
        (-13.8,  1.2, 7.0, 4.8, 4.4,  18.0, 5.6, 2), ( -7.8,  5.6, 7.2, 4.6, 4.2,  26.0, 6.9, 2),
        (  0.5,  6.4, 7.4, 4.8, 3.8,   8.0, 8.2, 2), (  8.4,  5.4, 6.6, 4.4, 3.2, -10.0, 9.5, 2),
        ( -1.5, -3.2, 8.5, 5.2, 2.5,  -6.0, 10.8, 2), (  5.5, -2.6, 8.2, 4.8, 2.4,   6.0, 12.1, 2),
    )
    for cx, cy, rx, ry, h, yaw_d, ph, sh in billow_specs:
        _add_surf_billow_shell(bm_b, uv_b, cx, cy, rx, ry, h, math.radians(yaw_d), ph, shells=sh)
    surf_billows = BR.make_vfx_obj("VFX_Breach_SurfBillows", bm_b, foam_mat, col, root, subsurf_levels=2)

    # 2. Bright boiling aerated white splash/foam Impact Trough along Z=0 directly under cascading keel waterfall (x_rel=+6..+48m!)
    bm_t = bmesh.new(); uv_t = bm_t.loops.layers.uv.new("UVMap")
    # Continuous smooth undulating aerated impact foam strip bridging stern collar (+6m) out past bow runoff (+48m)
    for layer_idx, (y_half, z_crest, ph) in enumerate(((7.6, 1.45, 0.5), (5.2, 2.35, 2.4), (3.4, 3.15, 4.7))):
        nu, nv = 44, 12
        grid: list[list[Any]] = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            yn = (v - 0.5) * 2.0  # -1..+1 across trough width
            row: list[Any] = []
            for iu in range(nu + 1):
                u = iu / float(nu)
                xr = C.lerp(6.0, 48.0, u)
                env_x = math.sin(math.pi * (u ** 0.85))
                w_loc = y_half * (0.48 + 0.58 * env_x) * (1.0 + 0.22 * math.sin(u * 13.0 + ph) + 0.14 * math.cos(u * 23.0 - ph))
                yy = yn * w_loc + 0.65 * math.sin(u * 9.0 + ph)
                arch_y = max(0.0, math.sin(math.pi * v)) ** 0.72
                boil = 0.62 + 0.38 * math.sin(u * 17.0 + v * 6.0 + ph) + 0.24 * math.cos(u * 29.0 - v * 9.0 + ph)
                zz = -0.15 + z_crest * env_x * arch_y * boil
                row.append(bm_t.verts.new(Vector((xr, yy, zz))))
            grid.append(row)
        BR._quad_grid(bm_t, uv_t, grid, nu, nv)
    # Individual bursting rebound foam billows directly along waterfall slam line (x_rel = +12..+44m)
    for k, (xr, yr, rx, ry, hh, ph) in enumerate((
        (13.5, -2.6, 5.8, 3.4, 2.6, 0.9), (19.5, -1.8, 6.2, 3.6, 3.0, 2.2), (25.5, -2.2, 6.4, 3.8, 3.2, 3.5),
        (31.5, -1.6, 6.0, 3.5, 3.0, 4.8), (37.5, -1.9, 5.4, 3.2, 2.6, 6.1), (42.8, -1.2, 4.4, 2.6, 2.0, 7.4),
        (16.5,  2.2, 5.6, 3.4, 2.8, 8.7), (24.0,  2.4, 6.2, 3.6, 3.1, 10.0), (32.5,  2.0, 5.6, 3.2, 2.7, 11.3),
    )):
        _add_surf_billow_shell(bm_t, uv_t, xr, yr, rx, ry, hh, 0.18 * math.sin(k * 1.7), ph, shells=2)
    impact_trough = BR.make_vfx_obj("VFX_Breach_ImpactTrough", bm_t, foam_mat, col, root, subsurf_levels=2)

    # 3. 750 fine flying aerated foam droplets bursting off collar crest + waterfall impact trough (strictly z<=3.8m)
    bm_id = bmesh.new()
    for k in range(750):
        if k < 350:
            # Collar surf crest spray beads wrapping stern-to-midship (x=-15..+12, y=-11..+9, z=0.25..3.8m)
            ang = math.radians(-175.0 + 350.0 * BR._hash01(k * 13.1 + 0.4))
            rad = 5.5 + 14.0 * (BR._hash01(k * 7.3 + 0.9) ** 0.78)
            px, py = rad * 1.15 * math.cos(ang), rad * 0.82 * math.sin(ang)
            pz = 0.28 + 3.45 * (BR._hash01(k * 19.7) ** 1.35)
        else:
            # Waterfall impact trough rebound splash droplets (x=+8..+46m, y=-6..+6m, z=0.20..3.4m)
            u_x = BR._hash01(k * 11.3 + 0.2)
            px = C.lerp(8.0, 46.0, u_x)
            py = (BR._hash01(k * 23.7 + 0.5) - 0.5) * (10.5 * (0.5 + 0.5 * math.sin(math.pi * u_x)))
            pz = 0.20 + 3.15 * (BR._hash01(k * 29.1) ** 1.45) * (0.45 + 0.55 * math.sin(math.pi * u_x))
            ang = math.atan2(py, max(0.5, px - 12.0))
        r_d = 0.012 + 0.042 * (BR._hash01(k * 5.9) ** 2.1)
        BR.add_micro_bubble(bm_id, None, (px, py, pz), r_d, stretch=(1.6, 0.75, 1.35), az_rad=ang)
    impact_drops = BR.make_vfx_obj("VFX_Breach_ImpactDrops", bm_id, drop_mat, col, root)
    return {"surf_billows": surf_billows, "impact_trough": impact_trough, "impact_drops": impact_drops}
