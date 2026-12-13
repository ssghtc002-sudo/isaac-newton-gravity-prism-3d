"""hero_sub_blow_vfx.py — Varied Turbulent Bottom Blow Plumes, High-Velocity Air Jets & Ballast Water Churn (<= 215 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hero_sub_breach as BR
import sub_contract as C

VENT_POS_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)

# Strongly varied per-port bottom blow profiles: (height_m, width_scale, lean_x, lean_y, curl, phase, twist)
_BLOW_PROFILES: tuple[tuple[float, float, float, float, float, float, float], ...] = (
    (6.2, 0.84, -1.55, -0.24, 0.56, 0.7,  2.2),
    (9.4, 1.32,  0.42, -0.58, 0.74, 2.3, -2.6),
    (5.1, 0.76, -0.88, -0.18, 0.48, 4.1,  1.9),
    (8.8, 1.24,  1.15, -0.52, 0.68, 5.8, -2.3),
    (6.9, 0.96, -1.18, -0.36, 0.62, 7.4,  2.5),
    (9.9, 1.38,  1.42, -0.68, 0.80, 9.2, -2.8),
)


def _add_turbulent_billow_lobe(
    bm: Any, uv_l: Any, r_noz: float, r_mid: float, height: float,
    lean: tuple[float, float], curl: float, phase: float, twist: float,
    z_off: float = 0.0, segs: int = 30, rings: int = 24, amp: float = 0.44, mat_idx: int = 0,
) -> None:
    """Build an asymmetric, cauliflower-lobed turbulent underwater discharge billow (ZERO symmetrical cotton cones!)."""
    grid: list[list[Any]] = []
    for ir in range(rings + 1):
        v = ir / float(rings)
        z = z_off - height * v
        # Rapid nozzle jet -> pinched waist -> asymmetric rolling cauliflower billow -> jagged buoyant curl
        jet_w = C.lerp(r_noz, r_mid, C.smoothstep(0.0, 0.52, v)) * (0.84 + 0.24 * math.sin(v * 7.8 + phase))
        tip_taper = math.sqrt(max(0.012, 1.0 - max(0.0, (v - 0.60) / 0.40) ** 2.1))
        r_base = jet_w * tip_taper
        ox = lean[0] * (v ** 1.32) + curl * math.sin(v * 4.6 + phase) * (0.20 + 0.80 * v)
        oy = lean[1] * (v ** 1.25) + 0.68 * curl * math.cos(v * 3.9 + phase) * (0.20 + 0.80 * v)
        row: list[Any] = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * (iseg / float(segs)) + twist * (v ** 1.15)
            lobe = (
                0.42 * math.sin(2.0 * ang + 5.2 * v + phase)
                + 0.30 * math.cos(4.0 * ang - 7.8 * v + 1.4 * phase)
                + 0.18 * math.sin(7.0 * ang + 10.6 * v - 0.8 * phase)
                + 0.10 * math.cos(11.0 * ang - 13.0 * v + phase)
            )
            r = max(0.04, r_base * (1.0 + amp * lobe))
            dz = 0.26 * r_mid * math.sin(3.0 * ang + phase) * (v ** 1.2)
            row.append(bm.verts.new(Vector((ox + r * math.cos(ang), oy + r * math.sin(ang), z + dz))))
        grid.append(row)
    for ir in range(rings):
        v0, v1 = ir / float(rings), (ir + 1) / float(rings)
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            u0, u1 = iseg / float(segs), (iseg + 1) / float(segs)
            f = bm.faces.new((grid[ir][iseg], grid[ir + 1][iseg], grid[ir + 1][jn], grid[ir][jn]))
            f.material_index = mat_idx
            for loop, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                loop[uv_l].uv = uv


def _add_curling_bubble_clusters(
    bm: Any, uv_l: Any, height: float, r_mid: float, lean: tuple[float, float],
    phase: float, n_streams: int = 10, per_stream: int = 28, mat_idx: int = 1,
) -> None:
    """Scatter crisp distinct micro-bubble clusters/streams detaching and curling UPWARD off outer blast flanks."""
    for ks in range(n_streams):
        h_s = BR._hash01(ks * 17.3 + phase * 4.1)
        az0 = phase * 2.1 + (2.0 * math.pi * ks / float(n_streams)) + 0.55 * (h_s - 0.5)
        start_v = 0.18 + 0.56 * BR._hash01(ks * 23.7 + phase * 2.7)
        swirl_dir = 1.0 if (ks % 2 == 0) else -1.0
        curl_h = height * (0.34 + 0.36 * BR._hash01(ks * 31.1 + phase))
        for kb in range(per_stream):
            u = kb / float(max(1, per_stream - 1))
            hk1 = BR._hash01((ks * 41 + kb) * 13.7 + phase * 3.3)
            hk2 = BR._hash01((ks * 53 + kb) * 29.1 + phase * 5.1)
            hk3 = BR._hash01((ks * 67 + kb) * 19.9 + phase * 1.9)
            # Detach outward from plume flank at depth z0 then curl buoyantly UPWARD around hull flanks
            rad = r_mid * (0.76 + 0.72 * (u ** 0.75)) + (hk1 - 0.5) * 0.42
            ang = az0 + swirl_dir * 1.35 * (u ** 1.15) + 0.35 * (hk2 - 0.5)
            ox = lean[0] * (start_v ** 1.25) + rad * math.cos(ang) + 0.28 * math.sin(u * 6.0 + phase)
            oy = lean[1] * (start_v ** 1.25) + rad * math.sin(ang) - 0.22 * u
            oz = -height * start_v + curl_h * (u ** 1.28) + (hk2 - 0.5) * 0.38
            r_b = C.lerp(0.016, 0.086, hk3 ** 1.85) * (1.12 - 0.32 * u)
            st = (0.92 + 0.24 * hk1, 0.92 + 0.24 * hk2, 1.18 + 0.36 * hk3)
            BR.add_micro_bubble(bm, uv_l, (ox, oy, oz), r_b, stretch=st, az_rad=ang, mat_idx=mat_idx)


def _add_pressurized_air_jet(
    bm: Any, uv_l: Any, height: float, r_top: float, r_bot: float,
    lean: tuple[float, float], phase: float, mat_core: int = 0, mat_bub: int = 1,
) -> None:
    """Build crisp high-velocity pressurized aerated white mist jet + foaming waterline impact crater crown."""
    # Inner tight supersonic core + ragged outer aerated shear mist sheath
    for r0, r1, amp, ph_off in ((r_top * 0.55, r_bot * 0.46, 0.18, 0.0), (r_top * 1.05, r_bot * 1.08, 0.36, 2.7)):
        segs, rings = 26, 18
        grid: list[list[Any]] = []
        for ir in range(rings + 1):
            v = ir / float(rings)
            z = -height * v
            r_b = C.lerp(r0, r1, v ** 0.82) * (1.0 + 0.45 * C.smoothstep(0.76, 1.0, v))
            ox = lean[0] * v + 0.12 * math.sin(v * 5.0 + phase + ph_off)
            oy = lean[1] * v + 0.08 * math.cos(v * 4.5 + phase + ph_off)
            row = []
            for iseg in range(segs):
                a = 2.0 * math.pi * (iseg / float(segs))
                w = 1.0 + amp * (0.55 * math.sin(3.0 * a + 8.0 * v + phase + ph_off) + 0.35 * math.cos(6.0 * a - 11.0 * v + phase))
                row.append(bm.verts.new(Vector((ox + max(0.03, r_b * w) * math.cos(a), oy + max(0.03, r_b * w) * math.sin(a), z))))
            grid.append(row)
        for ir in range(rings):
            v0, v1 = ir / float(rings), (ir + 1) / float(rings)
            for iseg in range(segs):
                jn = (iseg + 1) % segs
                u0, u1 = iseg / float(segs), (iseg + 1) / float(segs)
                f = bm.faces.new((grid[ir][iseg], grid[ir + 1][iseg], grid[ir + 1][jn], grid[ir][jn]))
                f.material_index = mat_core
                for loop, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                    loop[uv_l].uv = uv

    # Explosive radial foaming impact crater crown right at the waterline (z = -height * 0.90)
    z_imp = -height * 0.90
    segs_c, rings_c = 28, 10
    cgrid: list[list[Any]] = []
    for ir in range(rings_c + 1):
        v = ir / float(rings_c)
        rad = C.lerp(r_bot * 0.42, r_bot * 2.15, v ** 0.78)
        z_crest = z_imp + 0.82 * math.sin(math.pi * (v ** 0.72)) * (1.0 - 0.25 * v)
        row = []
        for iseg in range(segs_c):
            a = 2.0 * math.pi * (iseg / float(segs_c))
            jag = 1.0 + 0.34 * math.sin(5.0 * a + phase) + 0.22 * math.cos(9.0 * a - 3.0 * v + phase)
            dz = 0.28 * math.sin(7.0 * a + phase) * math.sin(math.pi * v)
            row.append(bm.verts.new(Vector((lean[0] + rad * jag * math.cos(a), lean[1] + rad * 0.62 * jag * math.sin(a), z_crest + dz))))
        cgrid.append(row)
    for ir in range(rings_c):
        v0, v1 = ir / float(rings_c), (ir + 1) / float(rings_c)
        for iseg in range(segs_c):
            jn = (iseg + 1) % segs_c
            u0, u1 = iseg / float(segs_c), (iseg + 1) / float(segs_c)
            f = bm.faces.new((cgrid[ir][iseg], cgrid[ir][jn], cgrid[ir + 1][jn], cgrid[ir + 1][iseg]))
            f.material_index = mat_core
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_l].uv = uv

    # Dense fine aerated spray & bubble cloud exploding out of crater + driven downward into dark seawater
    for k in range(115):
        h1, h2, h3 = BR._hash01(k * 13.1 + phase), BR._hash01(k * 27.7 + phase), BR._hash01(k * 43.3 + phase)
        a = k * 2.39996 + phase
        if k < 65:
            # Aerated impact splash spray erupting radially from waterline crater
            rad = r_bot * (0.45 + 1.85 * (h1 ** 0.75))
            oz = z_imp + 0.95 * math.sin(math.pi * h2) + 0.30 * (h3 - 0.5)
        else:
            # Entrained air-bubble clouds driven down into the dark ballast water below impact
            rad = r_bot * (0.22 + 1.15 * (h1 ** 0.85))
            oz = z_imp - 0.15 - 1.65 * (h2 ** 0.80)
        ox = lean[0] + rad * math.cos(a)
        oy = lean[1] + rad * 0.52 * math.sin(a)
        BR.add_micro_bubble(bm, uv_l, (ox, oy, oz), C.lerp(0.014, 0.058, h3 ** 2.1), stretch=(0.82, 0.82, 1.45), az_rad=a, mat_idx=mat_bub)


def build_air_blow_jets_and_churn(
    mats: dict[str, Any], col: Any, sub_root: Any,
) -> tuple[list[Any], list[Any], Any]:
    """Build 6 varied turbulent bottom blow plumes, 6 pressurized internal air jets + foaming waterline churn cap."""
    expel_mats = [mats.get("expel_bubble_plume", mats["air_bubble_foam"]), mats.get("expel_micro_bubble", mats["spray_bubble"])]
    hp_mats = [mats.get("hp_air_blast", mats["air_bubble_foam"]), mats.get("expel_micro_bubble", mats["spray_bubble"])]
    churn_mat = mats.get("blow_water_churn", mats["air_bubble_foam"])

    hp_blasts: list[Any] = []
    bot_expels: list[Any] = []
    for i, (vx, (h_plume, w_sc, lx, ly, curl, ph, tw)) in enumerate(zip(VENT_POS_XS, _BLOW_PROFILES)):
        # 1. Pressurized aerated internal air-mist jet + foaming impact crater at waterline
        bm_hb = bmesh.new()
        uv_hb = bm_hb.loops.layers.uv.new("UVMap")
        h_jet = 3.25 + 0.22 * math.sin(ph)
        _add_pressurized_air_jet(bm_hb, uv_hb, h_jet, 0.14 * max(0.85, w_sc), 0.52 * max(0.85, w_sc), (0.08 * math.sin(ph), -0.14), ph)
        hb = BR.make_vfx_obj(f"VFX_HPAirBlast_{i}", bm_hb, hp_mats, col, sub_root)
        hb.location = Vector((vx + 0.18, -3.22, 2.98))
        hp_blasts.append(hb)

        # 2. Asymmetric multi-pod turbulent bottom blow plume + detaching upward-curling micro-bubble clusters
        bm_be = bmesh.new()
        uv_be = bm_be.loops.layers.uv.new("UVMap")
        _add_turbulent_billow_lobe(bm_be, uv_be, 0.20 * w_sc, 0.72 * w_sc, h_plume * 1.00, (lx, ly), curl, ph, tw, z_off=0.0, amp=0.40)
        _add_turbulent_billow_lobe(bm_be, uv_be, 0.30 * w_sc, 1.18 * w_sc, h_plume * 0.84, (lx * 1.18 + 0.34 * math.cos(ph), ly * 0.85), curl * 1.25, ph + 3.1, -tw * 0.9, z_off=-0.32, amp=0.48)
        _add_turbulent_billow_lobe(bm_be, uv_be, 0.36 * w_sc, 1.48 * w_sc, h_plume * 0.66, (lx * 0.76 - 0.36 * math.sin(ph), ly * 1.12), curl * 1.35, ph + 6.7, tw * 1.1, z_off=-0.62, amp=0.52)
        _add_curling_bubble_clusters(bm_be, uv_be, h_plume * 0.92, 1.32 * w_sc, (lx, ly), ph + 1.4, n_streams=10, per_stream=28)
        be = BR.make_vfx_obj(f"VFX_BottomExpel_{i}", bm_be, expel_mats, col, sub_root)
        be.location = Vector((vx, -3.18, -3.86))
        bot_expels.append(be)

    # 3. Violent frothy whitewater churn crest layer across the top waterline of the ballast tank (f=1648..1752)
    bm_ch = bmesh.new()
    uv_ch = bm_ch.loops.layers.uv.new("UVMap")
    nx, ny = 64, 10
    grid: list[list[Any]] = []
    for iy in range(ny + 1):
        v = iy / float(ny)
        y = C.lerp(-4.06, -2.76, v)
        row = []
        for ix in range(nx + 1):
            u = ix / float(nx)
            x = C.lerp(-15.45, 14.15, u)
            # Violent standing crests peaking between jets + jagged high-freq froth waves right under each impact
            crater_ring = sum(0.36 * math.exp(-((abs(x - vx) - 0.75) / 0.55) ** 2) - 0.24 * math.exp(-((x - vx) / 0.45) ** 2) for vx in VENT_POS_XS)
            chop = 0.22 * math.sin(x * 1.85 + y * 2.4) + 0.14 * math.cos(x * 4.3 - y * 3.8) + 0.09 * math.sin(x * 8.6 + y * 5.2)
            z = 0.12 + (crater_ring + chop) * (0.45 + 0.55 * math.sin(math.pi * v))
            row.append(bm_ch.verts.new(Vector((x, y, z))))
        grid.append(row)
    for iy in range(ny):
        v0, v1 = iy / float(ny), (iy + 1) / float(ny)
        for ix in range(nx):
            u0, u1 = ix / float(nx), (ix + 1) / float(nx)
            f = bm_ch.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_ch].uv = uv
    water_churn = BR.make_vfx_obj("VFX_Blow_WaterChurn", bm_ch, churn_mat, col, sub_root)
    water_churn.location = Vector((0.0, 0.0, -3.05))
    return hp_blasts, bot_expels, water_churn
