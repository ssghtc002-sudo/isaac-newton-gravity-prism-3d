"""hero_sub_vfx.py — MBT Seawater Fill, Concentric Spray Cones, Micro-Bubbles, @zackdfilms Highlights & Breach (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_sub_breach as BR
import hero_sub_highlights as HL
import studio_animation as SA
import sub_contract as C

VENT_POS_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)
OPEN_WINS = ((149, 1044), (1510, 1752))


def _add_fluted_cone(
    bm: Any, uv_l: Any, r_bot: float, r_top: float, height: float,
    segs: int = 24, rings: int = 18, amp: float = 0.24, z_dir: float = 1.0,
    phase: float = 0.0, lean: tuple[float, float] = (0.0, 0.0), curl: float = 0.0, mat_idx: int = 0, z_off: float = 0.0,
) -> None:
    """Append an open-ended organic multi-ring UV-mapped turbulent spray cone into `bm`."""
    grid: list[list[Any]] = []
    for ir in range(rings + 1):
        v = ir / float(rings)
        z = z_off + z_dir * height * v
        r_base = C.lerp(r_bot, r_top, v ** 0.72) * (1.0 - 0.14 * max(0.0, v - 0.68) / 0.32)
        ox = lean[0] * (v ** 1.35) + curl * math.sin(v * 3.8 + phase)
        oy = lean[1] * (v ** 1.35) + 0.55 * curl * math.cos(v * 3.2 + phase)
        row: list[Any] = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * (iseg / float(segs))
            wob = 1.0 + amp * (0.50 * math.sin(3.0 * ang + 6.5 * v + phase) + 0.32 * math.cos(5.0 * ang - 9.0 * v + 1.7 * phase) + 0.18 * math.sin(7.0 * ang + 11.0 * v - phase))
            r = max(0.05, r_base * wob)
            row.append(bm.verts.new(Vector((ox + r * math.cos(ang), oy + r * math.sin(ang), z))))
        grid.append(row)
    for ir in range(rings):
        v0, v1 = ir / float(rings), (ir + 1) / float(rings)
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            u0, u1 = iseg / float(segs), (iseg + 1) / float(segs)
            v_a, v_b, v_c, v_d = grid[ir][iseg], grid[ir][jn], grid[ir + 1][jn], grid[ir + 1][iseg]
            f = bm.faces.new((v_a, v_b, v_c, v_d) if z_dir > 0.0 else (v_a, v_d, v_c, v_b))
            f.material_index = mat_idx
            uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1)) if z_dir > 0.0 else ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
            for loop, uv in zip(f.loops, uvs): loop[uv_l].uv = uv


def _add_wispy_ribbons(
    bm: Any, uv_l: Any, height: float, r_bot: float, r_top: float, z_dir: float,
    lean: tuple[float, float], curl: float, phase: float, n_ribbons: int = 4, mat_idx: int = 0, w_scale: float = 0.40,
) -> None:
    """Layer fine twisting translucent turbulent spray ribbons curling off a spray plume."""
    rings = 14
    for kr in range(n_ribbons):
        base_ang = phase + (2.0 * math.pi * kr / float(n_ribbons))
        twist = 1.65 * (1.0 if kr % 2 == 0 else -1.0)
        w_rib = C.lerp(r_bot, r_top, 0.45) * w_scale
        rows: list[tuple[Any, Any]] = []
        for ir in range(rings + 1):
            v = ir / float(rings)
            z = z_dir * height * (0.06 + 0.90 * v)
            ang = base_ang + twist * v + 0.45 * math.sin(v * 5.0 + phase + kr)
            rad = C.lerp(r_bot * 0.72, r_top * 1.18, v ** 0.78)
            ox = lean[0] * (v ** 1.35) + curl * math.sin(v * 3.8 + phase) + rad * math.cos(ang)
            oy = lean[1] * (v ** 1.35) + 0.55 * curl * math.cos(v * 3.2 + phase) + rad * math.sin(ang)
            tx, ty = -math.sin(ang) * w_rib * (0.55 + 0.45 * v), math.cos(ang) * w_rib * (0.55 + 0.45 * v)
            rows.append((bm.verts.new(Vector((ox - tx, oy - ty, z))), bm.verts.new(Vector((ox + tx, oy + ty, z)))))
        for ir in range(rings):
            v0, v1 = ir / float(rings), (ir + 1) / float(rings)
            f = bm.faces.new((rows[ir][0], rows[ir][1], rows[ir + 1][1], rows[ir + 1][0]))
            f.material_index = mat_idx
            for loop, uv in zip(f.loops, ((0.22, v0), (0.78, v0), (0.78, v1), (0.22, v1))): loop[uv_l].uv = uv


def _add_rising_micro_bubbles(
    bm: Any, uv_l: Any, count: int, height: float, r_bot: float, r_top: float, z_dir: float,
    lean: tuple[float, float], phase: float, r_min: float, r_max: float, buoyant_up: bool = False,
    mat_idx: int = 1, stretch: tuple[float, float, float] = (0.60, 0.60, 2.00), core_pow: float = 1.0,
) -> None:
    """Scatter velocity-stretched translucent multi-scale micro-bubbles (tunable jet-core concentration)."""
    for k in range(count):
        t = (k + 0.35) / float(count)
        v_t = 0.04 + 0.92 * t
        ang = phase * 3.1 + k * 2.39996
        rad_u = (((k * 37) % 19) / 18.0) ** core_pow
        spread = C.lerp(r_bot * 0.60, r_top * 1.12, t ** 0.85) * (0.22 + 0.88 * rad_u)
        ox = lean[0] * (v_t ** 1.35) + spread * math.cos(ang)
        oy = lean[1] * (v_t ** 1.35) + spread * math.sin(ang)
        oz = z_dir * height * v_t + (1.45 * (t ** 2.2) if buoyant_up else 0.0)
        r_b = C.lerp(r_min, r_max, (((k * 17 + 3) % 17) / 16.0) ** 1.25)
        BR.add_micro_bubble(bm, uv_l, (ox, oy, oz), r_b, stretch=stretch, az_rad=ang, mat_idx=mat_idx)


def _build_mbt_water_volume(mats: dict[str, Any], col: Any, sub_root: Any) -> Any:
    """Build annular rising/draining ballast seawater volume strictly inside CUT_X1=14.5."""
    bm_w = bmesh.new()
    nx, ny = 28, 6
    x0, x1, y_out, y_in, h = -15.5, 14.2, -3.96, -2.80, 6.75
    verts_top, verts_bot = [], []
    for ix in range(nx + 1):
        u = ix / float(nx)
        x = C.lerp(x0, x1, u)
        rt, rb = [], []
        for iy in range(ny + 1):
            v = iy / float(ny)
            y = C.lerp(y_out, y_in, v) - 0.06 * math.sin(math.pi * u) * (1.0 - v)
            wave = 0.14 * math.sin(x * 0.65 + y * 1.5) + 0.08 * math.cos(x * 1.35 - y * 2.2)
            rt.append(bm_w.verts.new(Vector((x, y, h + wave))))
            rb.append(bm_w.verts.new(Vector((x, y, 0.0))))
        verts_top.append(rt); verts_bot.append(rb)
    for ix in range(nx):
        for iy in range(ny):
            bm_w.faces.new((verts_top[ix][iy], verts_top[ix + 1][iy], verts_top[ix + 1][iy + 1], verts_top[ix][iy + 1]))
            bm_w.faces.new((verts_bot[ix][iy], verts_bot[ix][iy + 1], verts_bot[ix + 1][iy + 1], verts_bot[ix + 1][iy]))
    for ix in range(nx):
        bm_w.faces.new((verts_bot[ix][0], verts_bot[ix + 1][0], verts_top[ix + 1][0], verts_top[ix][0]))
        bm_w.faces.new((verts_bot[ix + 1][ny], verts_bot[ix][ny], verts_top[ix][ny], verts_top[ix + 1][ny]))
    for iy in range(ny):
        bm_w.faces.new((verts_bot[0][iy + 1], verts_bot[0][iy], verts_top[0][iy], verts_top[0][iy + 1]))
        bm_w.faces.new((verts_bot[nx][iy], verts_bot[nx][iy + 1], verts_top[nx][iy + 1], verts_top[nx][iy]))
    water_obj = BR.make_vfx_obj("VFX_MBT_SeawaterFill", bm_w, mats["seawater_fill"], col, sub_root)
    water_obj.location = Vector((0.0, 0.0, -3.30))
    return water_obj


def _add_vortex_funnel(
    bm: Any, uv_l: Any, r_bot: float, r_mid: float, r_top: float, height: float,
    segs: int = 28, rings: int = 20, twist: float = 3.2, z_dir: float = 1.0,
    phase: float = 0.0, lean: tuple[float, float] = (0.0, 0.0), curl: float = 0.24, mat_idx: int = 0,
) -> None:
    """Append an hourglass-tapered swirling helical vortex stream (breaks up straight inflow curtains!)."""
    grid: list[list[Any]] = []
    for ir in range(rings + 1):
        v = ir / float(rings)
        z = z_dir * height * v
        # Taper smoothly into narrow turbulent grate throat at v~0.42, then bloom into swirling eddies
        r_base = C.lerp(r_bot, r_mid, C.smoothstep(0.0, 0.42, v)) * (1.0 - C.smoothstep(0.42, 1.0, v)) + C.lerp(r_mid, r_top, C.smoothstep(0.42, 1.0, v)) * C.smoothstep(0.42, 1.0, v)
        ox = lean[0] * (v ** 1.25) + curl * math.sin(v * 5.2 + phase) * (0.25 + 0.75 * v)
        oy = lean[1] * (v ** 1.25) + 0.65 * curl * math.cos(v * 4.6 + phase) * (0.25 + 0.75 * v)
        row: list[Any] = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * (iseg / float(segs)) + twist * v
            wob = 1.0 + 0.28 * math.sin(3.0 * ang - 4.0 * v + phase) + 0.16 * math.cos(5.0 * ang + 6.0 * v + phase)
            r = max(0.06, r_base * wob)
            row.append(bm.verts.new(Vector((ox + r * math.cos(ang), oy + r * math.sin(ang), z))))
        grid.append(row)
    for ir in range(rings):
        v0, v1 = ir / float(rings), (ir + 1) / float(rings)
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            u0, u1 = iseg / float(segs), (iseg + 1) / float(segs)
            v_a, v_b, v_c, v_d = grid[ir][iseg], grid[ir][jn], grid[ir + 1][jn], grid[ir + 1][iseg]
            f = bm.faces.new((v_a, v_b, v_c, v_d) if z_dir > 0.0 else (v_a, v_d, v_c, v_b))
            f.material_index = mat_idx
            uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1)) if z_dir > 0.0 else ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
            for loop, uv in zip(f.loops, uvs): loop[uv_l].uv = uv


def _build_flow_jets(mats: dict[str, Any], col: Any, sub_root: Any) -> dict[str, list[Any]]:
    """Pressurized dorsal air plumes, 6 swirling tapered inflow bubble streams & 6 translucent bubbly exhaust plumes."""
    air_erupts, sea_inflows, hp_blasts, bot_expels = [], [], [], []
    vent_vars = (
        (0.78, 0.92, (-0.70, -0.18), 0.34, 0.4,  0.94, 1.06, -0.35),
        (1.36, 1.14, (-0.96, -0.22), 0.46, 1.9,  1.22, 1.24,  0.30),
        (0.86, 0.96, (-0.60, -0.14), 0.32, 3.3,  0.90, 0.98, -0.25),
        (1.42, 1.12, (-1.02, -0.20), 0.44, 4.7,  1.28, 1.28,  0.40),
        (0.98, 1.02, (-0.82, -0.16), 0.40, 6.1,  1.02, 1.12, -0.30),
        (1.18, 0.94, (-1.06, -0.22), 0.32, 7.5,  1.14, 1.18,  0.32),
    )
    foam_mats = [mats["air_bubble_foam"], mats["spray_bubble"]]
    expel_mats = [mats.get("expel_bubble_plume", mats["air_bubble_foam"]), mats["spray_bubble"]]
    sea_mats = [mats["seawater_jet"], mats["spray_bubble"]]
    hp_mats = [mats["hp_air_blast"], mats["spray_bubble"]]
    for i, (vx, (hs, rs, ln, crl, ph, bh_s, bw_s, bx_j)) in enumerate(zip(VENT_POS_XS, vent_vars)):
        # 1. Rising pressurized dorsal air plumes erupting upward from top vents
        bm_ae = bmesh.new(); uv_ae = bm_ae.loops.layers.uv.new("UVMap")
        _add_fluted_cone(bm_ae, uv_ae, 0.64 * rs, 1.75 * rs, 1.35, segs=32, rings=14, amp=0.30, z_dir=1.0, phase=ph + 0.5, lean=(ln[0] * 0.12, -0.08), curl=0.14, z_off=-0.10)
        _add_fluted_cone(bm_ae, uv_ae, 0.98 * rs, 2.30 * rs, 0.58, segs=32, rings=8, amp=0.22, z_dir=1.0, phase=ph + 2.2, lean=(0.0, 0.0), curl=0.06, z_off=-0.18)
        _add_fluted_cone(bm_ae, uv_ae, 0.38 * rs, 1.44 * rs, 8.6 * hs, segs=32, rings=24, amp=0.26, z_dir=1.0, phase=ph, lean=ln, curl=crl * 0.80)
        _add_wispy_ribbons(bm_ae, uv_ae, 8.8 * hs, 0.46 * rs, 2.05 * rs, 1.0, ln, crl, ph, n_ribbons=6, w_scale=0.32)
        _add_rising_micro_bubbles(bm_ae, uv_ae, 48, 9.0 * hs, 0.44 * rs, 2.15 * rs, 1.0, ln, ph, 0.028, 0.078, stretch=(0.60, 0.60, 2.05))
        ae = BR.make_vfx_obj(f"VFX_AirErupt_{i}", bm_ae, foam_mats, col, sub_root)
        ae.location = Vector((vx, -2.45, 5.10)); air_erupts.append(ae)

        # 2. Tapered swirling turbulent seawater inflow vortex streams + 160 clustered bubbles surging UP through each grate
        bm_si = bmesh.new(); uv_si = bm_si.loops.layers.uv.new("UVMap")
        h_in = 5.5 * max(0.88, hs)
        _add_vortex_funnel(bm_si, uv_si, 0.96 * rs, 0.34 * rs, 0.62 * rs, h_in, segs=28, rings=20, twist=3.4 * (1.0 if i % 2 == 0 else -1.0), z_dir=1.0, phase=ph + 2.1, lean=(ln[0] * 0.14, 0.14), curl=0.26)
        _add_wispy_ribbons(bm_si, uv_si, h_in * 0.96, 0.72 * rs, 0.56 * rs, 1.0, (ln[0] * 0.14, 0.12), 0.28, ph + 1.4, n_ribbons=5, w_scale=0.20)
        _add_rising_micro_bubbles(bm_si, uv_si, 160, h_in * 1.04, 0.88 * rs, 0.72 * rs, 1.0, (ln[0] * 0.16, 0.12), ph + 2.1, 0.022, 0.112, stretch=(0.86, 0.86, 1.38), core_pow=1.35)
        si = BR.make_vfx_obj(f"VFX_SeaInflow_{i}", bm_si, sea_mats, col, sub_root)
        si.location = Vector((vx, -3.25, -5.45)); sea_inflows.append(si)

        # 3. Pressurized 4,500 PSI warm compressed air-blast jets shooting downward inside ballast tank
        bm_hb = bmesh.new(); uv_hb = bm_hb.loops.layers.uv.new("UVMap")
        _add_fluted_cone(bm_hb, uv_hb, 0.22 * rs, 0.66 * rs, 5.8 * hs, segs=24, rings=16, amp=0.22, z_dir=-1.0, phase=ph + 4.3, lean=(ln[0] * 0.16, -0.10), curl=crl * 0.26)
        _add_rising_micro_bubbles(bm_hb, uv_hb, 84, 6.0 * hs, 0.24 * rs, 0.96 * rs, -1.0, (ln[0] * 0.16, -0.10), ph + 4.3, 0.028, 0.086, stretch=(0.75, 0.75, 1.65), core_pow=1.35)
        hb = BR.make_vfx_obj(f"VFX_HPAirBlast_{i}", bm_hb, hp_mats, col, sub_root)
        hb.location = Vector((vx + 0.4, -3.12, 2.96)); hp_blasts.append(hb)

        # 4. 6 translucent refractive bubbly exhaust plumes + 240 layered frothy micro-bubble clusters (ZERO cotton blobs!)
        bm_be = bmesh.new(); uv_be = bm_be.loops.layers.uv.new("UVMap")
        be_ln = (bx_j * 0.85, -0.45 - 0.20 * ((i % 3) / 2.0))
        h_plume = 7.2 * bh_s
        _add_fluted_cone(bm_be, uv_be, 0.42 * bw_s, 1.18 * bw_s, h_plume, segs=28, rings=20, amp=0.22, z_dir=-1.0, phase=ph + 6.1, lean=be_ln, curl=0.34, mat_idx=0)
        _add_wispy_ribbons(bm_be, uv_be, h_plume * 1.02, 0.48 * bw_s, 1.55 * bw_s, -1.0, be_ln, 0.42, ph + 6.5, n_ribbons=4, mat_idx=0, w_scale=0.24)
        _add_rising_micro_bubbles(bm_be, uv_be, 150, h_plume * 1.05, 0.46 * bw_s, 1.65 * bw_s, -1.0, be_ln, ph + 6.5, 0.022, 0.115, buoyant_up=True, mat_idx=1, stretch=(0.90, 0.90, 1.22), core_pow=1.25)
        _add_rising_micro_bubbles(bm_be, uv_be, 90, h_plume * 0.78, 0.75 * bw_s, 2.10 * bw_s, -1.0, (be_ln[0] * 1.2, be_ln[1] * 1.1), ph + 9.2, 0.032, 0.145, buoyant_up=True, mat_idx=1, stretch=(0.96, 0.96, 1.08), core_pow=0.80)
        be = BR.make_vfx_obj(f"VFX_BottomExpel_{i}", bm_be, expel_mats, col, sub_root)
        be.location = Vector((vx, -3.18, -3.86)); bot_expels.append(be)

    return {"air_erupts": air_erupts, "sea_inflows": sea_inflows, "hp_blasts": hp_blasts, "bot_expels": bot_expels}


def _build_prop_wake(mats: dict[str, Any], col: Any, sub_root: Any) -> Any:
    bm_w = bmesh.new()
    _add_fluted_cone(bm_w, bm_w.loops.layers.uv.new("UVMap"), 1.9, 4.2, 24.0, segs=24, rings=16, amp=0.18, z_dir=1.0, phase=0.9)
    bmesh.ops.transform(bm_w, matrix=Matrix.Rotation(-math.pi * 0.5, 4, "Y"), verts=bm_w.verts)
    prop_wake = BR.make_vfx_obj("VFX_PropWake", bm_w, mats.get("expel_bubble_plume", mats["air_bubble_foam"]), col, sub_root)
    prop_wake.location = Vector((-45.8, 0.0, 0.0))
    return prop_wake


def _animate_vfx(vfx: dict[str, Any]) -> None:
    """Keyframe MBT seawater fill, spray cones, @zackdfilms highlights, arrows, submerge wake & breach."""
    SA.keyframe_visibility(vfx["water"], OPEN_WINS, C.TOTAL_FRAMES)
    vfx["air_pocket"].hide_render = vfx["air_pocket"].hide_viewport = True
    for grp, win in ((vfx["air_erupts"], ((648, 948),)), (vfx["sea_inflows"], ((834, 1128),)), (vfx["hp_blasts"], ((1650, 1752),)), (vfx["bot_expels"], ((1650, 1808),))):
        for o in grp: SA.keyframe_visibility(o, win, C.TOTAL_FRAMES)

    dense = [(485, 535), (648, 705), (834, 920), (1140, 1250), (1315, 1370), (1650, 1765), (1850, 1978)]
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=5, dense_windows=dense)
    water, wake = vfx["water"], vfx["prop_wake"]

    for f in kfs:
        ff = float(f)
        fill = C.ballast_water_fill(ff)
        water.scale = Vector((1.0, 1.0, max(0.03, fill)))
        water.keyframe_insert("scale", frame=f)

        ae_i = C.air_eruption_intensity(ff)
        for i, o in enumerate(vfx["air_erupts"]):
            puls = 1.0 + 0.12 * math.sin(ff * 0.24 + i * 1.1)
            o.scale = Vector((max(0.01, ae_i * (0.88 + 0.14 * puls)), max(0.01, ae_i * puls), max(0.01, ae_i * (0.90 + 0.14 * puls))))
            o.rotation_euler.z = 0.06 * math.sin(ff * 0.11 + i * 1.3)
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("rotation_euler", index=2, frame=f)

        si_i = C.seawater_flood_intensity(ff)
        for i, o in enumerate(vfx["sea_inflows"]):
            puls = 1.0 + 0.12 * math.sin(ff * 0.28 + i * 0.9)
            o.scale = Vector((max(0.01, si_i), max(0.01, si_i), max(0.01, si_i * puls)))
            o.rotation_euler.z = 0.08 * math.sin(ff * 0.14 + i)
            o.keyframe_insert("scale", frame=f); o.keyframe_insert("rotation_euler", index=2, frame=f)

        bl_i = C.air_blow_intensity(ff)
        for i, (hb, be) in enumerate(zip(vfx["hp_blasts"], vfx["bot_expels"])):
            puls = 1.0 + 0.14 * math.sin(ff * 0.36 + i * 1.3)
            hb.scale = Vector((max(0.01, bl_i * 1.10), max(0.01, bl_i * 1.10), max(0.01, bl_i * puls)))
            hb.rotation_euler.z = 0.08 * math.cos(ff * 0.16 + i)
            hb.keyframe_insert("scale", frame=f); hb.keyframe_insert("rotation_euler", index=2, frame=f)
            be.scale = Vector((max(0.01, bl_i * 1.18), max(0.01, bl_i * 1.18), max(0.01, bl_i * puls)))
            be.rotation_euler.z = 0.10 * math.sin(ff * 0.14 + i)
            be.keyframe_insert("scale", frame=f); be.keyframe_insert("rotation_euler", index=2, frame=f)

        w_boost = 0.72 + 0.35 * C.smoothstep(1040.0, 1400.0, ff) + 0.45 * C.smoothstep(1750.0, 1860.0, ff)
        wake.scale, wake.rotation_euler.x = Vector((w_boost, 0.85 * w_boost, 0.85 * w_boost)), -ff * 0.18
        wake.keyframe_insert("scale", frame=f); wake.keyframe_insert("rotation_euler", index=0, frame=f)

    HL.animate_mechanism_highlights(vfx, kfs)
    BR.animate_breach_and_waterline(vfx["waterline_foam"], vfx["submerge_wake"], vfx["breach"], kfs)


def build_hero_sub_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], sub_root: Any, bow_planes: Any = None,
) -> dict[str, Any]:
    """Assemble and animate all internal ballast, spray cones, @zackdfilms highlights/arrows, submerge wake & breach."""
    _ = local_roots
    water = _build_mbt_water_volume(mats, col, sub_root)
    air_pocket, meniscus, buoy_arrows = HL.build_contoured_air_and_meniscus(mats, col, sub_root)
    jets = _build_flow_jets(mats, col, sub_root)
    hl_dict = HL.build_mechanism_highlights(mats, col, sub_root, bow_planes=bow_planes)
    prop_wake = _build_prop_wake(mats, col, sub_root)
    waterline_foam = BR.build_waterline_foam_collar(mats, col, sub_root)
    submerge_wake = BR.build_submerge_wake(mats, col)
    breach = BR.build_breach_plume(mats, col, sub_root=sub_root)
    vfx = {
        "water": water, "air_pocket": air_pocket, "meniscus": meniscus, "buoy_arrows": buoy_arrows,
        **jets, **hl_dict, "prop_wake": prop_wake,
        "waterline_foam": waterline_foam, "submerge_wake": submerge_wake, "breach": breach,
    }
    _animate_vfx(vfx)
    return vfx
