"""hero_sub_highlights.py — Sleek Translucent Flow Ribbons, Feathered Chevrons & Mechanism Highlights (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_sub_breach as BR
import studio_animation as SA
import sub_contract as C

VENT_POS_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)
OPEN_WINS = ((149, 1044), (1510, 1752))


def _make_clean_vfx(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    """Create shadow-bypassed AND glossy-bypassed VFX mesh (ZERO double reflections on hull/water!)."""
    obj = BR.make_vfx_obj(name, bm, mat, col, parent)
    obj.visible_glossy = False
    obj.visible_transmission = False
    return obj


def _eval_cubic_bezier(
    p0: tuple[float, float, float], p1: tuple[float, float, float],
    p2: tuple[float, float, float], p3: tuple[float, float, float], steps: int = 36,
) -> list[Vector]:
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    out: list[Vector] = []
    for i in range(steps + 1):
        t = i / float(steps); mt = 1.0 - t
        out.append((mt ** 3) * v0 + 3.0 * (mt * mt * t) * v1 + 3.0 * (mt * t * t) * v2 + (t ** 3) * v3)
    return out


def _add_uv_ribbon_strip(
    bm: Any, uv_l: Any, pts: list[Vector], side_dir: Vector, half_w_fn: Any,
    mat_idx: int = 0, v_start: float = 0.0, v_end: float = 0.86,
) -> None:
    """Sweep a sleek UV-mapped translucent ribbon strip along `pts` using a consistent `side_dir` vector."""
    n = len(pts)
    rows: list[tuple[Any, Any]] = []
    for i, p in enumerate(pts):
        t = i / float(max(1, n - 1))
        tan = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        s = side_dir - tan * side_dir.dot(tan)
        if s.length < 1e-4:
            s = tan.cross(Vector((0.0, 1.0, 0.0)))
            if s.length < 1e-4: s = tan.cross(Vector((1.0, 0.0, 0.0)))
        s.normalize()
        hw = float(half_w_fn(t))
        rows.append((bm.verts.new(p - s * hw), bm.verts.new(p + s * hw)))
    for i in range(n - 1):
        va = C.lerp(v_start, v_end, i / float(n - 1))
        vb = C.lerp(v_start, v_end, (i + 1) / float(n - 1))
        f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        f.material_index = mat_idx
        for loop, uv in zip(f.loops, ((0.0, va), (1.0, va), (1.0, vb), (0.0, vb))):
            loop[uv_l].uv = uv


def _add_chevron_head(
    bm: Any, uv_l: Any, tip: Vector, fwd: Vector, side_dir: Vector,
    span: float, length: float, thick: float, mat_idx: int = 0, v_base: float = 0.78,
) -> None:
    """Append a sleek swept-back translucent aerodynamic V-chevron arrowhead (ZERO blocky cones!)."""
    f_d = fwd.normalized()
    s = side_dir - f_d * side_dir.dot(f_d)
    if s.length < 1e-4: s = f_d.cross(Vector((0.0, 1.0, 0.0)))
    s.normalize()
    for sign in (-1.0, 1.0):
        wing = s * sign
        p_t0 = tip
        p_t1 = tip - f_d * thick
        p_w0 = tip - f_d * length + wing * span
        p_w1 = tip - f_d * (length + thick * 1.15) + wing * (span * 0.94)
        # 4-subdiv quad strip along each wing so UV edge feathering is silky smooth
        for k in range(3):
            a0, a1 = k / 3.0, (k + 1) / 3.0
            v00 = bm.verts.new(p_t0.lerp(p_w0, a0)); v01 = bm.verts.new(p_t1.lerp(p_w1, a0))
            v10 = bm.verts.new(p_t0.lerp(p_w0, a1)); v11 = bm.verts.new(p_t1.lerp(p_w1, a1))
            face = bm.faces.new((v00, v01, v11, v10))
            face.material_index = mat_idx
            u0, u1 = (0.50, 0.06) if k == 0 else (0.28, 0.06)
            vb0, vb1 = C.lerp(0.95, v_base, a0), C.lerp(0.95, v_base, a1)
            for loop, uv in zip(face.loops, ((0.50, vb0), (0.12, vb0), (0.12, vb1), (0.50, vb1))):
                loop[uv_l].uv = uv


def _add_flow_ribbon_chevron(
    bm: Any, uv_l: Any, base: tuple[float, float, float], direction: tuple[float, float, float],
    length: float, width: float = 0.24, chev_span: float = 0.46, chev_len: float = 0.56,
    curve_x: float = 0.16, mat_idx: int = 0, n_chevrons: int = 2, cross: bool = True,
) -> None:
    """Sleek translucent tapered flow ribbon + clean V-chevron tip (supports sleek single-tip & locked legacy modes)."""
    d = Vector(direction)
    if d.length < 1e-6: return
    d.normalize()
    p0 = Vector(base)
    side_xz = Vector((d.z, 0.0, -d.x))
    if side_xz.length < 1e-4: side_xz = Vector((1.0, 0.0, 0.0))
    side_xz.normalize()
    pts = [p0 + d * (length * (i / 24.0)) + side_xz * (curve_x * math.sin(math.pi * (i / 24.0))) for i in range(25)]
    side_cam = side_xz
    _add_uv_ribbon_strip(bm, uv_l, pts, side_cam, lambda t: width * (0.14 + 0.86 * (t ** 0.72)), mat_idx, 0.0, 0.88)
    if cross:
        side_cross = (side_xz * 0.42 + Vector((0.0, 0.90, 0.0))).normalized()
        _add_uv_ribbon_strip(bm, uv_l, pts, side_cross, lambda t: width * 0.52 * (0.14 + 0.86 * (t ** 0.72)), mat_idx, 0.0, 0.84)
    for k in range(n_chevrons):
        frac = 1.0 - 0.34 * k
        tip = p0 + d * (length * frac + 0.14) + side_xz * (curve_x * math.sin(math.pi * min(1.0, frac)))
        sc = 1.0 if k == 0 else 0.76
        _add_chevron_head(bm, uv_l, tip, d, side_cam, chev_span * sc, chev_len * sc, width * 0.62 * sc, mat_idx, 0.74 if k == 0 else 0.55)


def _add_curved_flow_ribbon(
    bm: Any, uv_l: Any, ctrl: tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]],
    width: float = 0.24, chev_span: float = 0.52, chev_len: float = 0.78, steps: int = 44, mat_idx: int = 0,
) -> None:
    """Twist-free high-res Bezier XZ-plane translucent ribbon streamline + single clean swept V-chevron tip."""
    pts = _eval_cubic_bezier(ctrl[0], ctrl[1], ctrl[2], ctrl[3], steps=steps)
    n = len(pts)
    rows: list[tuple[Any, Any]] = []
    for i, p in enumerate(pts):
        t = i / float(max(1, n - 1))
        tan = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        # Exact XZ in-plane normal (NEVER collapses/flips at vertical tangent unlike Vector((0,0,1))!)
        n_xz = Vector((-tan.z, 0.0, tan.x))
        if n_xz.length < 1e-4: n_xz = Vector((1.0, 0.0, 0.0))
        n_xz.normalize()
        hw = width * (0.18 + 0.82 * (t ** 0.58))
        rows.append((bm.verts.new(p - n_xz * hw), bm.verts.new(p + n_xz * hw)))
    for i in range(n - 1):
        va, vb = 0.88 * (i / float(n - 1)), 0.88 * ((i + 1) / float(n - 1))
        f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        f.material_index = mat_idx
        for loop, uv in zip(f.loops, ((0.0, va), (1.0, va), (1.0, vb), (0.0, vb))): loop[uv_l].uv = uv
    end_dir = (pts[-1] - pts[-2]).normalized()
    side_xz = Vector((-end_dir.z, 0.0, end_dir.x)).normalized()
    _add_chevron_head(bm, uv_l, pts[-1] + end_dir * 0.20, end_dir, side_xz, chev_span, chev_len, width * 0.66, mat_idx, 0.78)


def build_contoured_air_and_meniscus(mats: dict[str, Any], col: Any, sub_root: Any) -> tuple[Any, Any, Any]:
    """Build hidden air placeholder, crisp water meniscus & Beat-1 sleek warm-white buoyant lift ribbons."""
    air_obj = _make_clean_vfx("VFX_MBT_AirPocket", bmesh.new(), mats["air_pocket_glow"], col, sub_root)
    air_obj.hide_render = air_obj.hide_viewport = True

    bm_m, nx = bmesh.new(), 24
    m_top, m_bot = [], []
    for ix in range(nx + 1):
        u = ix / float(nx); x = C.lerp(-15.45, 14.15, u)
        w = 0.14 * math.sin(x * 0.65) + 0.08 * math.cos(x * 1.4)
        m_top.append((bm_m.verts.new(Vector((x, -4.08, 0.18 + w))), bm_m.verts.new(Vector((x, -2.82, 0.18 + w)))))
        m_bot.append((bm_m.verts.new(Vector((x, -4.08, -0.14 + w))), bm_m.verts.new(Vector((x, -2.82, -0.14 + w)))))
    for ix in range(nx):
        bm_m.faces.new((m_bot[ix][0], m_bot[ix + 1][0], m_top[ix + 1][0], m_top[ix][0]))
        bm_m.faces.new((m_top[ix][0], m_top[ix + 1][0], m_top[ix + 1][1], m_top[ix][1]))
        bm_m.faces.new((m_bot[ix][1], m_bot[ix + 1][1], m_bot[ix + 1][0], m_bot[ix][0]))
    meniscus = BR.make_vfx_obj("VFX_MBT_WaterMeniscus", bm_m, mats["water_meniscus"], col, sub_root)
    meniscus.location = Vector((0.0, 0.0, -3.05))

    # Centered cleanly inside open lower-mid bay cavities between structural ribs, well clear of brass air cylinders!
    bm_buoy = bmesh.new(); uv_b = bm_buoy.loops.layers.uv.new("UVMap")
    for idx, bx in enumerate((-9.2, -5.0, -0.8, 7.6)):
        _add_flow_ribbon_chevron(bm_buoy, uv_b, (bx, -3.76, -0.20), (0.0, 0.0, 1.0), length=2.05, width=0.17, chev_span=0.36, chev_len=0.46, curve_x=0.08 * (1 if idx % 2 == 0 else -1), n_chevrons=1, cross=False)
    buoy_arrows = _make_clean_vfx("VFX_Arrow_BuoyAir", bm_buoy, mats.get("hl_arrow_warm_white", mats["hl_arrow_orange"]), col, sub_root)
    return air_obj, meniscus, buoy_arrows


def _build_plane_highlight_and_arrows(mats: dict[str, Any], col: Any, sub_root: Any, bp_parent: Any) -> tuple[Any, Any, Any, Any]:
    """Thin NACA-0010 golden Fresnel rim + 3 curved upward-deflecting cyan streamlines + twist-free pitch ribbon."""
    bm_p = bmesh.new()
    ts = (0.0, 0.03, 0.08, 0.18, 0.32, 0.50, 0.70, 0.88, 1.0)
    prof = [(t, 0.5 * (0.2969 * math.sqrt(t) - 0.126 * t - 0.3516 * t * t + 0.2843 * t**3 - 0.1036 * t**4) / 0.06) for t in ts]
    ring_pts = [(t, z) for t, z in prof] + [(t, -z) for t, z in reversed(prof[1:-1])]
    n_p = len(ring_pts)
    stations = ((2.24, 4.40, 0.37, 2.27), (3.70, 3.82, 0.31, 1.70), (5.55, 3.09, 0.24, 1.00), (7.15, 2.42, 0.17, 0.46), (7.88, 1.94, 0.10, 0.18))
    for sy in (-1.0, 1.0):
        rings = [[bm_p.verts.new(Vector((lx - t * ch, sy * ya, z * th))) for t, z in ring_pts] for ya, ch, th, lx in stations]
        for ista in range(len(rings) - 1):
            for ip in range(n_p):
                jp = (ip + 1) % n_p
                v0, v1, v2, v3 = rings[ista][ip], rings[ista][jp], rings[ista + 1][jp], rings[ista + 1][ip]
                bm_p.faces.new((v0, v1, v2, v3) if sy > 0.0 else (v0, v3, v2, v1))
        bm_p.faces.new(rings[-1] if sy > 0.0 else list(reversed(rings[-1])))
    hl_planes = _make_clean_vfx("VFX_HL_Planes", bm_p, mats["hl_rim_amber"], col, bp_parent)

    # 3 gracefully curved aerodynamic flow ribbons approaching parallel to oncoming flow then bending smoothly UPWARD (+Z)
    # strictly ABOVE and AROUND the tilted gold hydroplane (min 3D clearance >= 1.5m >> 0.08m, ZERO blade intersection!)
    bm_ha = bmesh.new(); uv_ha = bm_ha.loops.layers.uv.new("UVMap")
    for ctrl in (
        ((43.0, -3.8, +2.45), (38.2, -3.8, +2.70), (33.4, -3.8, +5.15), (27.4, -3.8, +11.20)),
        ((42.6, -5.6, +2.20), (37.8, -5.6, +2.55), (32.8, -5.6, +4.75), (26.4, -5.6, +10.20)),
        ((41.4, -8.55, -2.55), (36.2, -8.55, -2.75), (30.2, -8.55, -0.85), (23.4, -8.55, +5.80)),
    ):
        _add_curved_flow_ribbon(bm_ha, uv_ha, ctrl, width=0.24, chev_span=0.56, chev_len=0.88, steps=44)
    hydro_arrows = _make_clean_vfx("VFX_Arrow_HydroPush", bm_ha, mats["hl_arrow_cyan"], col, sub_root)

    # Single continuous high-res twist-free amber-gold bow pitch-down Bezier ribbon (ZERO mid-curve barb/crease!)
    bm_bp_arr = bmesh.new(); uv_bp = bm_bp_arr.loops.layers.uv.new("UVMap")
    pitch_ctrl = (
        (44.8, -5.45, 3.60),
        (48.8, -5.35, 1.25),
        (48.6, -5.35, -2.45),
        (44.0, -5.45, -5.10),
    )
    _add_curved_flow_ribbon(bm_bp_arr, uv_bp, pitch_ctrl, width=0.32, chev_span=0.72, chev_len=1.10, steps=48)
    bow_pitch_arrow = _make_clean_vfx("VFX_Arrow_BowPitch", bm_bp_arr, mats["hl_arrow_orange"], col, sub_root)

    # Delicate upward-deflected hydrodynamic tip slipstream ribbon trailing cleanly aft of blade trailing edge
    bm_fl = bmesh.new(); uv_fl = bm_fl.loops.layers.uv.new("UVMap")
    tip_pts = _eval_cubic_bezier((32.0, -7.95, 1.35), (28.5, -8.05, 2.55), (24.5, -8.15, 4.65), (19.5, -8.25, 7.20), steps=36)
    _add_uv_ribbon_strip(bm_fl, uv_fl, tip_pts, Vector((0.0, 0.0, 1.0)), lambda t: 0.14 * (0.35 + 0.65 * math.sin(math.pi * t)), 0, 0.0, 1.0)
    hydro_flow = _make_clean_vfx("VFX_HydroFlow", bm_fl, mats["hydro_flow"], col, sub_root)
    return hl_planes, hydro_arrows, bow_pitch_arrow, hydro_flow


def build_mechanism_highlights(mats: dict[str, Any], col: Any, sub_root: Any, bow_planes: Any = None) -> dict[str, Any]:
    """Build sleek translucent mechanism highlights & unified 3D directional flow arrows."""
    import hero_sub_vents as HV

    # 1. Top Air Vents: razor-thin warm-gold Fresnel rim ring ONLY (lets metallic steel/brass valve shine through!)
    bm_v = bmesh.new()
    for vx in VENT_POS_XS:
        bmesh.ops.create_cone(bm_v, cap_ends=False, segments=32, radius1=0.86, radius2=0.85, depth=0.08, matrix=Matrix.Translation((vx, -2.45, 4.38)))
    hl_vents = _make_clean_vfx("VFX_HL_Vents", bm_v, mats.get("hl_vent_rim", mats["hl_rim_amber"]), col, sub_root)

    bm_ao = bmesh.new(); uv_ao = bm_ao.loops.layers.uv.new("UVMap")
    for idx, vx in enumerate(VENT_POS_XS):
        # Emerges cleanly out of the recessed dark slotted deck vent grates (z=5.08, smooth base fade) -> sleek 3D cone tip
        HV.add_sleek_3d_arrow(bm_ao, uv_ao, (vx, -2.35, 5.08), length=2.42, r_base=0.032, r_neck=0.086, r_cone=0.235, cone_len=0.58, curve_x=0.12 * (1 if idx % 2 == 0 else -1))
    arrow_air_out = _make_clean_vfx("VFX_Arrow_AirOut", bm_ao, mats.get("hl_arrow_air_out", mats["hl_arrow_orange"]), col, sub_root)

    # 2. Bottom Flood Grates: razor-thin subtle cyan perimeter rim ONLY (LOCKED for f=0940!)
    bm_g = bmesh.new()
    for px in VENT_POS_XS:
        for mx in (
            Matrix.Translation((px, -3.96, -3.96)) @ Matrix.Diagonal((2.24, 0.055, 0.065, 1.0)),
            Matrix.Translation((px, -2.50, -3.96)) @ Matrix.Diagonal((2.24, 0.055, 0.065, 1.0)),
            Matrix.Translation((px - 1.09, -3.23, -3.96)) @ Matrix.Diagonal((0.055, 1.52, 0.065, 1.0)),
            Matrix.Translation((px + 1.09, -3.23, -3.96)) @ Matrix.Diagonal((0.055, 1.52, 0.065, 1.0)),
        ):
            bmesh.ops.create_cube(bm_g, size=1.0, matrix=mx)
    hl_grates = _make_clean_vfx("VFX_HL_Grates", bm_g, mats["hl_grate_rim"], col, sub_root)

    bm_si = bmesh.new(); uv_si = bm_si.loops.layers.uv.new("UVMap")
    for idx, gx in enumerate(VENT_POS_XS):
        _add_flow_ribbon_chevron(bm_si, uv_si, (gx, -4.18, -6.95), (0.0, 0.0, 1.0), length=3.85, width=0.24, chev_span=0.50, chev_len=0.64, curve_x=0.15 * (1 if idx % 2 == 0 else -1), n_chevrons=2)
    arrow_sea_in = _make_clean_vfx("VFX_Arrow_SeaIn", bm_si, mats["hl_arrow_cyan"], col, sub_root)

    # 3. Refined NACA Bow Diving Planes + 3 upward-deflecting cyan streamlines + twist-free orange pitch ribbon
    bp_parent = bow_planes if bow_planes is not None else (bpy.data.objects.get("Sub_Bow_DivingPlanes") or sub_root)
    hl_planes, arrow_hydro, arrow_bow_pitch, hydro_flow = _build_plane_highlight_and_arrows(mats, col, sub_root, bp_parent)

    # 4. Pulsing cyan-white HP compressed-air manifold, downward feed pipes & flask rings (f=1545..1752)
    bm_f = bmesh.new()
    bmesh.ops.create_cone(bm_f, cap_ends=True, segments=20, radius1=0.19, radius2=0.19, depth=27.0, matrix=Matrix.Translation((-0.8, -3.05, 0.45)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for px in (-13.8, -7.2, -0.6, 6.0, 12.6):
        bmesh.ops.create_cone(bm_f, cap_ends=True, segments=16, radius1=0.145, radius2=0.145, depth=3.65, matrix=Matrix.Translation((px, -3.05, -1.35)))
    for fz, fy in ((2.38, -2.75), (3.24, -2.58)):
        for fx in (-13.0, -5.8, 1.4, 8.6):
            for dx in (-0.95, 0.0, 0.95):
                bmesh.ops.create_cone(bm_f, cap_ends=False, segments=20, radius1=0.40, radius2=0.40, depth=0.16, matrix=Matrix.Translation((fx + dx, fy, fz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    hl_flasks = _make_clean_vfx("VFX_HL_Flasks", bm_f, mats.get("hl_hp_pipe_cyan", mats["hl_cyan_gold"]), col, sub_root)

    # Sleek translucent cyan-white downward high-pressure air arrows pulsing water out bottom ports (f=1650..1750)
    bm_ab = bmesh.new(); uv_ab = bm_ab.loops.layers.uv.new("UVMap")
    for idx, px in enumerate((-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)):
        _add_flow_ribbon_chevron(bm_ab, uv_ab, (px, -4.08, 2.15), (0.0, 0.0, -1.0), length=4.65, width=0.18, chev_span=0.38, chev_len=0.52, curve_x=0.10 * (1 if idx % 2 == 0 else -1), n_chevrons=2, cross=False)
    arrow_air_blow = _make_clean_vfx("VFX_Arrow_AirBlow", bm_ab, mats.get("hl_arrow_hp_air", mats["hl_arrow_cyan"]), col, sub_root)

    return {
        "hl_vents": hl_vents, "arrow_air_out": arrow_air_out,
        "hl_grates": hl_grates, "arrow_sea_in": arrow_sea_in,
        "hl_planes": hl_planes, "arrow_hydro": arrow_hydro, "arrow_bow_pitch": arrow_bow_pitch, "hydro_flow": hydro_flow,
        "hl_flasks": hl_flasks, "arrow_air_blow": arrow_air_blow,
    }


def animate_mechanism_highlights(vfx: dict[str, Any], kfs: list[int]) -> None:
    """Keyframe visibility, water-level meniscus tracking & sleek directional flow ribbons synced to C.EV."""
    SA.keyframe_visibility(vfx["meniscus"], ((149, 1044), (1510, 1647)), C.TOTAL_FRAMES)
    if vfx.get("water_churn") is not None:
        SA.keyframe_visibility(vfx["water_churn"], ((1648, 1752),), C.TOTAL_FRAMES)
    for key, wins in (
        ("buoy_arrows", ((185, 480),)),
        ("hl_vents", ((476, 785), (1540, 1625))), ("arrow_air_out", ((492, 788),)),
        ("hl_grates", ((818, 1028),)), ("arrow_sea_in", ((820, 1028),)),
        ("hl_planes", ((1295, 1480),)), ("arrow_hydro", ((1308, 1478),)),
        ("arrow_bow_pitch", ((1308, 1478),)), ("hydro_flow", ((1308, 1478),)),
        ("hl_flasks", ((1545, 1752),)), ("arrow_air_blow", ((1650, 1750),)),
    ):
        SA.keyframe_visibility(vfx[key], wins, C.TOTAL_FRAMES)

    men, churn, b_arr = vfx["meniscus"], vfx.get("water_churn"), vfx["buoy_arrows"]
    a_out, a_in, a_hyd, a_bp, a_bl = vfx["arrow_air_out"], vfx["arrow_sea_in"], vfx["arrow_hydro"], vfx["arrow_bow_pitch"], vfx["arrow_air_blow"]
    for f in kfs:
        ff = float(f)
        fill = C.ballast_water_fill(ff)
        z_wl = -3.30 + 6.75 * max(0.03, fill)
        men.location = Vector((0.0, 0.0, z_wl))
        men.keyframe_insert("location", frame=f)
        if churn is not None:
            churn.location = Vector((0.0, 0.0, z_wl + 0.06 * math.sin(ff * 0.42)))
            churn.scale = Vector((1.0, 1.0, 0.85 + 0.35 * C.air_blow_intensity(ff)))
            churn.keyframe_insert("location", frame=f)
            churn.keyframe_insert("scale", frame=f)

        b_arr.location = Vector((0.0, 0.0, 0.28 * math.sin(ff * 0.10)))
        b_arr.keyframe_insert("location", frame=f)

        u_out = ((ff - 492.0) % 42.0) / 42.0
        a_out.location = Vector((-0.04 * u_out, 0.0, 0.42 * u_out))
        a_out.keyframe_insert("location", frame=f)

        u_in = ((ff - 820.0) % 44.0) / 44.0
        a_in.location = Vector((0.0, 0.0, 1.75 * u_in))
        a_in.keyframe_insert("location", frame=f)

        u_bl = ((ff - 1650.0) % 34.0) / 34.0
        a_bl.location = Vector((0.0, 0.0, -1.65 * u_bl))
        a_bl.keyframe_insert("location", frame=f)

        u_hy = ((ff - 1308.0) % 44.0) / 44.0
        a_hyd.location = Vector((-0.45 * u_hy, 0.0, +0.26 * u_hy))
        a_hyd.keyframe_insert("location", frame=f)

        a_bp.location = Vector((0.0, 0.0, -0.45 * math.sin(math.pi * u_hy)))
        a_bp.keyframe_insert("location", frame=f)
