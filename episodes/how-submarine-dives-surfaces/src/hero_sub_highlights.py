"""hero_sub_highlights.py — Crystal-Clear @zackdfilms Glowing Mechanism Highlights & 3D Directional Flow Arrows (<= 280 lines)."""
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


def _add_3d_arrow(
    bm: Any, base: tuple[float, float, float], direction: tuple[float, float, float],
    length: float, shaft_r: float = 0.14, head_r: float = 0.36, head_len: float = 0.68, segs: int = 18, mat_idx: int = 0,
) -> None:
    """Append a crisp sculpted 3D directional arrow (cylinder shaft + flared cone head) with material index."""
    d = Vector(direction)
    if d.length < 1e-6: return
    d.normalize()
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(d).to_matrix().to_4x4()
    p0 = Vector(base)
    s_len = max(0.15, length - head_len)
    m_shaft = Matrix.Translation(p0 + d * (0.5 * s_len)) @ q
    m_head = Matrix.Translation(p0 + d * (s_len + 0.5 * head_len)) @ q
    for m_op, r1, r2, dp in ((m_shaft, shaft_r * 0.85, shaft_r, s_len), (m_head, head_r, 0.01, head_len)):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=dp, matrix=m_op)
        if mat_idx != 0:
            for v in res["verts"]:
                for lf in v.link_faces: lf.material_index = mat_idx


def _eval_cubic_bezier(
    p0: tuple[float, float, float], p1: tuple[float, float, float],
    p2: tuple[float, float, float], p3: tuple[float, float, float], steps: int = 36,
) -> list[Vector]:
    """Sample a silky-smooth cubic Bezier spline at `steps + 1` points (`resolution_u >= 36`, ZERO angular kinks!)."""
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    out: list[Vector] = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        out.append((mt ** 3) * v0 + 3.0 * (mt * mt * t) * v1 + 3.0 * (mt * t * t) * v2 + (t ** 3) * v3)
    return out


def _add_curved_flow_arrow(
    bm: Any, ctrl: tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]],
    shaft_r: float = 0.16, head_r: float = 0.46, head_len: float = 1.10, steps: int = 36, segs: int = 20,
) -> None:
    """Append a high-res smooth 36-step Bezier swept 3D hydrodynamic flow arrow with parallel-transport framing."""
    vecs = _eval_cubic_bezier(ctrl[0], ctrl[1], ctrl[2], ctrl[3], steps=steps)
    rings: list[list[Any]] = []
    tan0 = (vecs[1] - vecs[0]).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(tan0.y) < 0.9 else Vector((0.0, 0.0, 1.0))
    u_ax = tan0.cross(ref).normalized()
    prev_tan = tan0
    for i, p in enumerate(vecs):
        tan = (vecs[min(i + 1, len(vecs) - 1)] - vecs[max(i - 1, 0)]).normalized()
        if i > 0:
            u_ax = (prev_tan.rotation_difference(tan) @ u_ax).normalized()
            u_ax = (u_ax - tan * u_ax.dot(tan)).normalized()
            prev_tan = tan
        v_ax = tan.cross(u_ax).normalized()
        t_frac = i / float(len(vecs) - 1)
        r = shaft_r * (0.72 + 0.34 * math.sin(math.pi * min(1.0, t_frac * 1.08)))
        rings.append([bm.verts.new(p + (u_ax * math.cos(a) + v_ax * math.sin(a)) * r) for a in (2.0 * math.pi * k / segs for k in range(segs))])
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    end_dir = (vecs[-1] - vecs[-2]).normalized()
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(end_dir).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=head_r, radius2=0.012, depth=head_len, matrix=Matrix.Translation(vecs[-1] + end_dir * (0.45 * head_len)) @ q)


def build_contoured_air_and_meniscus(mats: dict[str, Any], col: Any, sub_root: Any) -> tuple[Any, Any, Any]:
    """Build hidden air placeholder (ZERO milky cutaway cover!), crisp water meniscus & Beat-1 buoyant chevrons."""
    air_obj = BR.make_vfx_obj("VFX_MBT_AirPocket", bmesh.new(), mats["air_pocket_glow"], col, sub_root)
    air_obj.hide_render = air_obj.hide_viewport = True

    bm_m, nx = bmesh.new(), 24
    m_top, m_bot = [], []
    for ix in range(nx + 1):
        u = ix / float(nx)
        x = C.lerp(-15.45, 14.15, u)
        w = 0.14 * math.sin(x * 0.65) + 0.08 * math.cos(x * 1.4)
        m_top.append((bm_m.verts.new(Vector((x, -4.08, 0.18 + w))), bm_m.verts.new(Vector((x, -2.82, 0.18 + w)))))
        m_bot.append((bm_m.verts.new(Vector((x, -4.08, -0.14 + w))), bm_m.verts.new(Vector((x, -2.82, -0.14 + w)))))
    for ix in range(nx):
        bm_m.faces.new((m_bot[ix][0], m_bot[ix + 1][0], m_top[ix + 1][0], m_top[ix][0]))
        bm_m.faces.new((m_top[ix][0], m_top[ix + 1][0], m_top[ix + 1][1], m_top[ix][1]))
        bm_m.faces.new((m_bot[ix][1], m_bot[ix + 1][1], m_bot[ix + 1][0], m_bot[ix][0]))
    meniscus = BR.make_vfx_obj("VFX_MBT_WaterMeniscus", bm_m, mats["water_meniscus"], col, sub_root)
    meniscus.location = Vector((0.0, 0.0, -3.05))

    bm_buoy = bmesh.new()
    for bx in (-11.2, -4.0, 3.2, 10.0):
        _add_3d_arrow(bm_buoy, (bx, -3.55, 0.55), (0.0, 0.0, 1.0), length=2.15, shaft_r=0.13, head_r=0.38, head_len=0.68)
    buoy_arrows = BR.make_vfx_obj("VFX_Arrow_BuoyAir", bm_buoy, mats["hl_arrow_orange"], col, sub_root)
    return air_obj, meniscus, buoy_arrows


def _build_plane_highlight_and_arrows(mats: dict[str, Any], col: Any, sub_root: Any, bp_parent: Any) -> tuple[Any, Any, Any, Any]:
    """Conformal warm amber-gold diving-plane rim + 3 smooth Bezier cyan streamlines + 1 smooth Bezier bow pitch arrow."""
    bm_p = bmesh.new()
    prof = [(t, 0.52 * (0.2969 * math.sqrt(t) - 0.126 * t - 0.3516 * t * t + 0.2843 * t**3 - 0.1015 * t**4) / 0.06) for t in (0.0, 0.06, 0.16, 0.34, 0.56, 0.78, 0.94, 1.0)]
    ring_pts = [(t, z) for t, z in prof] + [(t, -z) for t, z in reversed(prof[1:-1])]
    n_p = len(ring_pts)
    stations = ((2.22, 4.42, 0.74, 2.26), (3.70, 3.88, 0.64, 1.70), (5.55, 3.16, 0.50, 1.02), (7.15, 2.50, 0.36, 0.48), (7.86, 2.04, 0.22, 0.20))
    for sy in (-1.0, 1.0):
        rings = [[bm_p.verts.new(Vector((lx - t * ch, sy * ya, z * th))) for t, z in ring_pts] for ya, ch, th, lx in stations]
        for ista in range(len(rings) - 1):
            for ip in range(n_p):
                jp = (ip + 1) % n_p
                v0, v1, v2, v3 = rings[ista][ip], rings[ista][jp], rings[ista + 1][jp], rings[ista + 1][ip]
                bm_p.faces.new((v0, v1, v2, v3) if sy > 0.0 else (v0, v3, v2, v1))
        bm_p.faces.new(rings[-1] if sy > 0.0 else list(reversed(rings[-1])))
        bmesh.ops.create_cone(bm_p, cap_ends=False, segments=24, radius1=0.76, radius2=0.70, depth=0.22, matrix=Matrix.Translation((0.08, sy * 2.66, 0.0)) @ Matrix.Rotation(math.pi * 0.5 * sy, 4, "X"))
    hl_planes = BR.make_vfx_obj("VFX_HL_Planes", bm_p, mats["hl_rim_amber"], col, bp_parent)

    # ALL 3 smooth 36-step Bezier electric-cyan streamlines cleanly outside hull (min_y=-4.81) & deflecting off diving plane!
    bm_ha = bmesh.new()
    for y_off, z_off, x_sh in ((-5.40, 3.60, 0.6), (-6.95, 1.80, -0.2), (-8.50, 0.00, -1.0)):
        ctrl = (
            (40.6 + x_sh, y_off, z_off + 0.20),
            (37.2 + x_sh, y_off, z_off + 0.15),
            (32.8 + x_sh, y_off, z_off - 1.80),
            (27.4 + x_sh, y_off, z_off - 6.20),
        )
        _add_curved_flow_arrow(bm_ha, ctrl, shaft_r=0.17, head_r=0.48, head_len=1.12, steps=36, segs=20)
    hydro_arrows = BR.make_vfx_obj("VFX_Arrow_HydroPush", bm_ha, mats["hl_arrow_cyan"], col, sub_root)

    # 1 silky-smooth 40-step Bezier amber-orange bow pitch-down arrow cleanly outside bow nose & inside 9:16 safe frame!
    bm_bp_arr = bmesh.new()
    pitch_ctrl = (
        (44.4, -5.45, 3.55),
        (48.4, -5.10, 1.15),
        (48.1, -5.10, -2.55),
        (43.6, -5.45, -5.10),
    )
    _add_curved_flow_arrow(bm_bp_arr, pitch_ctrl, shaft_r=0.24, head_r=0.66, head_len=1.42, steps=40, segs=22)
    bow_pitch_arrow = BR.make_vfx_obj("VFX_Arrow_BowPitch", bm_bp_arr, mats["hl_arrow_orange"], col, sub_root)

    # Helical electric-cyan cavitation tip vortex ribbon
    bm_fl = bmesh.new(); uv_fl = bm_fl.loops.layers.uv.new("UVMap")
    for ph_v in (0.0, math.pi):
        vrows: list[tuple[Any, Any]] = []
        for k in range(33):
            t = k / 32.0
            x, zc = 33.4 - 16.5 * t, C.DIVING_PLANE_Z - 0.35 - 3.60 * (t ** 1.25)
            ang, rad = ph_v + 16.5 * t, 0.16 + 0.48 * t
            yc, z_pt = -7.70 + rad * math.cos(ang), zc + rad * math.sin(ang)
            hw = 0.075 * (0.45 + 0.55 * math.sin(math.pi * t))
            vrows.append((bm_fl.verts.new(Vector((x, yc - 0.3 * hw, z_pt - hw))), bm_fl.verts.new(Vector((x, yc + 0.3 * hw, z_pt + hw)))))
        for k in range(32):
            v0, v1 = k / 32.0, (k + 1) / 32.0
            f = bm_fl.faces.new((vrows[k][0], vrows[k][1], vrows[k + 1][1], vrows[k + 1][0]))
            for loop, uv in zip(f.loops, ((0.18, v0), (0.82, v0), (0.82, v1), (0.18, v1))): loop[uv_fl].uv = uv
    hydro_flow = BR.make_vfx_obj("VFX_HydroFlow", bm_fl, mats["hydro_flow"], col, sub_root)
    return hl_planes, hydro_arrows, bow_pitch_arrow, hydro_flow


def build_mechanism_highlights(mats: dict[str, Any], col: Any, sub_root: Any, bow_planes: Any = None) -> dict[str, Any]:
    """Build all 4 @zackdfilms glowing mechanism highlight groups + color-coded 3D directional flow arrows."""
    # 1. Top Air Vents glowing amber collars/frames + 6 rich saturated amber-orange upward air-escape arrows
    bm_v = bmesh.new()
    for vx in VENT_POS_XS:
        bmesh.ops.create_cone(bm_v, cap_ends=False, segments=28, radius1=0.78, radius2=0.76, depth=0.42, matrix=Matrix.Translation((vx, -2.45, 4.38)))
        for mx in (
            Matrix.Translation((vx, -1.78, 4.54)) @ Matrix.Diagonal((1.62, 0.16, 0.18, 1.0)),
            Matrix.Translation((vx, -3.12, 4.54)) @ Matrix.Diagonal((1.62, 0.16, 0.18, 1.0)),
            Matrix.Translation((vx - 0.72, -2.45, 4.54)) @ Matrix.Diagonal((0.16, 1.48, 0.18, 1.0)),
            Matrix.Translation((vx + 0.72, -2.45, 4.54)) @ Matrix.Diagonal((0.16, 1.48, 0.18, 1.0)),
        ):
            bmesh.ops.create_cube(bm_v, size=1.0, matrix=mx)
    hl_vents = BR.make_vfx_obj("VFX_HL_Vents", bm_v, mats["hl_amber"], col, sub_root)

    bm_ao = bmesh.new()
    for vx in VENT_POS_XS:
        _add_3d_arrow(bm_ao, (vx, -3.32, 4.95), (-0.06, 0.0, 0.998), length=3.25, shaft_r=0.17, head_r=0.46, head_len=0.86)
    arrow_air_out = BR.make_vfx_obj("VFX_Arrow_AirOut", bm_ao, mats["hl_arrow_orange"], col, sub_root)

    # 2. All 6 Bottom Flood Grates conformal cyan-amber rim highlights + 6 upward electric-cyan flow arrows
    bm_g = bmesh.new()
    for px in VENT_POS_XS:
        for mx in (
            Matrix.Translation((px, -4.02, -3.96)) @ Matrix.Diagonal((2.32, 0.24, 0.28, 1.0)),
            Matrix.Translation((px, -2.48, -3.96)) @ Matrix.Diagonal((2.32, 0.24, 0.28, 1.0)),
            Matrix.Translation((px - 1.10, -3.25, -3.96)) @ Matrix.Diagonal((0.24, 1.72, 0.28, 1.0)),
            Matrix.Translation((px + 1.10, -3.25, -3.96)) @ Matrix.Diagonal((0.24, 1.72, 0.28, 1.0)),
            Matrix.Translation((px, -4.00, -3.44)) @ Matrix.Diagonal((2.24, 0.22, 0.24, 1.0)),
        ):
            bmesh.ops.create_cube(bm_g, size=1.0, matrix=mx)
        for bx_o in (-0.54, 0.0, 0.54):
            bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((px + bx_o, -3.25, -3.96)) @ Matrix.Diagonal((0.15, 1.56, 0.20, 1.0)))
    hl_grates = BR.make_vfx_obj("VFX_HL_Grates", bm_g, mats["hl_grate_rim"], col, sub_root)

    bm_si = bmesh.new()
    for gx in VENT_POS_XS:
        _add_3d_arrow(bm_si, (gx, -4.22, -6.95), (0.0, 0.0, 1.0), length=3.95, shaft_r=0.19, head_r=0.50, head_len=0.92)
    arrow_sea_in = BR.make_vfx_obj("VFX_Arrow_SeaIn", bm_si, mats["hl_arrow_cyan"], col, sub_root)

    # 3. Tilting Forward Diving Planes amber-gold rim + 3 smooth cyan streamlines + 1 smooth orange bow pitch arrow
    bp_parent = bow_planes if bow_planes is not None else (bpy.data.objects.get("Sub_Bow_DivingPlanes") or sub_root)
    hl_planes, arrow_hydro, arrow_bow_pitch, hydro_flow = _build_plane_highlight_and_arrows(mats, col, sub_root, bp_parent)

    # 4. HP Manifold slim rim pulse ONLY (ZERO boxy overlays over brass flasks — flasks use native Facing^3.5 rim glow!)
    bm_f = bmesh.new()
    bmesh.ops.create_cone(bm_f, cap_ends=True, segments=20, radius1=0.16, radius2=0.16, depth=26.9, matrix=Matrix.Translation((-0.8, -3.05, 0.45)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for px in (-13.8, -7.2, -0.6, 6.0, 12.6):
        bmesh.ops.create_cone(bm_f, cap_ends=True, segments=16, radius1=0.12, radius2=0.12, depth=3.54, matrix=Matrix.Translation((px, -3.05, -1.35)))
    hl_flasks = BR.make_vfx_obj("VFX_HL_Flasks", bm_f, mats["hl_rim_amber"], col, sub_root)

    # Color-coded air-blow arrows: upper tank downward arrows = AMBER-ORANGE (air); lower exit arrows = ELECTRIC-CYAN (water)!
    bm_ab = bmesh.new()
    for ax in VENT_POS_XS:
        _add_3d_arrow(bm_ab, (ax, -3.72, 1.65), (0.0, 0.0, -1.0), length=2.90, shaft_r=0.16, head_r=0.44, head_len=0.80, mat_idx=0)
        _add_3d_arrow(bm_ab, (ax, -3.95, -2.30), (0.0, 0.0, -1.0), length=3.10, shaft_r=0.17, head_r=0.46, head_len=0.84, mat_idx=1)
    arrow_air_blow = BR.make_vfx_obj("VFX_Arrow_AirBlow", bm_ab, [mats["hl_arrow_orange"], mats["hl_arrow_cyan"]], col, sub_root)

    return {
        "hl_vents": hl_vents, "arrow_air_out": arrow_air_out,
        "hl_grates": hl_grates, "arrow_sea_in": arrow_sea_in,
        "hl_planes": hl_planes, "arrow_hydro": arrow_hydro, "arrow_bow_pitch": arrow_bow_pitch, "hydro_flow": hydro_flow,
        "hl_flasks": hl_flasks, "arrow_air_blow": arrow_air_blow,
    }


def animate_mechanism_highlights(vfx: dict[str, Any], kfs: list[int]) -> None:
    """Keyframe visibility, water-level meniscus tracking & pure-translation directional flow arrows synced to C.EV."""
    SA.keyframe_visibility(vfx["meniscus"], OPEN_WINS, C.TOTAL_FRAMES)
    for key, wins in (
        ("buoy_arrows", ((185, 480),)),
        ("hl_vents", ((476, 785),)), ("arrow_air_out", ((492, 788),)),
        ("hl_grates", ((818, 1028),)), ("arrow_sea_in", ((820, 1028),)),
        ("hl_planes", ((1295, 1480),)), ("arrow_hydro", ((1308, 1478),)),
        ("arrow_bow_pitch", ((1308, 1478),)), ("hydro_flow", ((1308, 1478),)),
        ("hl_flasks", ((1545, 1752),)), ("arrow_air_blow", ((1648, 1752),)),
    ):
        SA.keyframe_visibility(vfx[key], wins, C.TOTAL_FRAMES)

    men, b_arr = vfx["meniscus"], vfx["buoy_arrows"]
    a_out, a_in, a_hyd, a_bp, a_blow = vfx["arrow_air_out"], vfx["arrow_sea_in"], vfx["arrow_hydro"], vfx["arrow_bow_pitch"], vfx["arrow_air_blow"]
    for f in kfs:
        ff = float(f)
        fill = C.ballast_water_fill(ff)
        men.location = Vector((0.0, 0.0, -3.30 + 6.75 * max(0.03, fill)))
        men.keyframe_insert("location", frame=f)

        b_arr.location = Vector((0.0, 0.0, 0.35 * math.sin(ff * 0.10)))
        b_arr.keyframe_insert("location", frame=f)

        # Pure cyclic translation (NO origin scaling -> arrows NEVER pull into hull!)
        u_out = ((ff - 492.0) % 42.0) / 42.0
        a_out.location = Vector((-0.14 * u_out, 0.0, 1.85 * u_out))
        a_out.keyframe_insert("location", frame=f)

        # Upward surge straight through 6 bottom flood grates into turbulent ballast water (sweet spot at f=940!)
        u_in = ((ff - 820.0) % 44.0) / 44.0
        a_in.location = Vector((0.0, 0.0, 1.75 * u_in))
        a_in.keyframe_insert("location", frame=f)

        u_hy = ((ff - 1308.0) % 44.0) / 44.0
        a_hyd.location = Vector((-1.40 * u_hy, 0.0, -0.65 * u_hy))
        a_hyd.keyframe_insert("location", frame=f)

        a_bp.location = Vector((0.0, 0.0, -0.55 * math.sin(math.pi * u_hy)))
        a_bp.keyframe_insert("location", frame=f)

        u_bl = ((ff - 1648.0) % 28.0) / 28.0
        a_blow.location = Vector((0.0, 0.0, -1.95 * u_bl))
        a_blow.keyframe_insert("location", frame=f)
