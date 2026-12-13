"""hero_eod_suit_parts.py — Sculpted EOD-9 Suit Primitives: Zero-Clip Aligned Gloves, Flush Pauldrons, Collar & Boots (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_eod_blast_vfx as BV

VEC3 = tuple[float, float, float]


def add_subsurf(obj: Any, levels: int = 1) -> Any:
    """Apply clean Catmull-Clark SUBSURF smoothing to ballistic textile garment shells (zero blocky cylinders!)."""
    mod = obj.modifiers.new(name="Subsurf_Cloth", type="SUBSURF")
    mod.levels, mod.render_levels = levels, levels
    return obj


def add_tapered_seg(
    bm: Any, p0: VEC3, p1: VEC3, r0_xy: tuple[float, float], r1_xy: tuple[float, float],
    segs: int = 24, rings: int = 6, bulge: float = 0.05, flat_fac: float = 0.0,
    corrugated: bool = False, cap0: bool = True, cap1: bool = True, baffle_grooves: int = 0,
) -> None:
    """Sculpted tactical armor segment with optional quilted ballistic baffle grooves or flex ribs."""
    v0, v1 = Vector(p0), Vector(p1)
    axis = v1 - v0
    if axis.length < 1e-5:
        return
    rot_m = axis.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    ring_verts: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)
        mid_b = 1.0 + bulge * math.sin(math.pi * u)
        if corrugated:
            mid_b *= 0.94 + 0.070 * math.sin(u * math.pi * (rings - 1))
        elif baffle_grooves > 0 and 0.08 < u < 0.92:
            mid_b *= 1.0 - 0.046 * (abs(math.sin(u * math.pi * baffle_grooves)) ** 3.6)
        rx = (r0_xy[0] + (r1_xy[0] - r0_xy[0]) * u) * mid_b
        ry = (r0_xy[1] + (r1_xy[1] - r0_xy[1]) * u) * mid_b
        ctr = v0.lerp(v1, u)
        rv = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            sq = 1.0 - flat_fac * (abs(math.sin(2.0 * a)) ** 1.4)
            rv.append(bm.verts.new(ctr + (rot_m @ Vector((rx * ca * sq, ry * sa * sq, 0.0)))))
        ring_verts.append(rv)
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((ring_verts[k][s], ring_verts[k][ns], ring_verts[k + 1][ns], ring_verts[k + 1][s]))
    if cap0:
        bm.faces.new(list(reversed(ring_verts[0])))
    if cap1:
        bm.faces.new(ring_verts[-1])


def add_outward_armor_shell(
    bm: Any, center: VEC3, axis_vec: VEC3, r_in_x: float, r_in_y: float, height: float,
    ang0_deg: float, ang1_deg: float, thick: float = 0.011, u_segs: int = 16, v_segs: int = 6,
    taper_bot: float = 0.94, dome_top: float = 0.0,
) -> None:
    """Strict-clearance outward-extruded contoured ballistic pad (inner face at r_in, outer at r_in + thick)."""
    c, ax = Vector(center), Vector(axis_vec).normalized()
    rot_m = ax.to_track_quat("Z", "X").to_matrix().to_4x4()
    in_g: list[list[Any]] = []
    out_g: list[list[Any]] = []
    for iv in range(v_segs + 1):
        v = iv / float(v_segs)
        z = (v - 0.5) * height
        prof = taper_bot + (1.0 - taper_bot) * v + 0.045 * math.sin(v * math.pi)
        if dome_top > 0.0 and v > 0.55:
            prof *= 1.0 - dome_top * ((v - 0.55) / 0.45) ** 2.0
        t_loc = thick * (0.45 + 0.55 * math.sin(v * math.pi))
        ri_row, ro_row = [], []
        for iu in range(u_segs + 1):
            u = iu / float(u_segs)
            a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * u)
            ca, sa = math.cos(a), math.sin(a)
            t_u = t_loc * (0.45 + 0.55 * math.sin(u * math.pi))
            ri_row.append(bm.verts.new(c + (rot_m @ Vector((r_in_x * prof * ca, r_in_y * prof * sa, z)))))
            ro_row.append(bm.verts.new(c + (rot_m @ Vector(((r_in_x * prof + t_u) * ca, (r_in_y * prof + t_u) * sa, z)))))
        in_g.append(ri_row); out_g.append(ro_row)
    for iv in range(v_segs):
        for iu in range(u_segs):
            bm.faces.new((out_g[iv][iu], out_g[iv][iu + 1], out_g[iv + 1][iu + 1], out_g[iv + 1][iu]))
            bm.faces.new((in_g[iv][iu], in_g[iv + 1][iu], in_g[iv + 1][iu + 1], in_g[iv][iu + 1]))
    for iu in range(u_segs):
        bm.faces.new((in_g[0][iu], in_g[0][iu + 1], out_g[0][iu + 1], out_g[0][iu]))
        bm.faces.new((out_g[v_segs][iu], out_g[v_segs][iu + 1], in_g[v_segs][iu + 1], in_g[v_segs][iu]))
    for iv in range(v_segs):
        bm.faces.new((in_g[iv][0], out_g[iv][0], out_g[iv + 1][0], in_g[iv + 1][0]))
        bm.faces.new((out_g[iv][u_segs], in_g[iv][u_segs], in_g[iv + 1][u_segs], out_g[iv + 1][u_segs]))


def add_sculpted_pauldron(bm: Any, sy: float, r_in: float = 0.098, z_top: float = 0.078, z_bot: float = -0.145, thick: float = 0.014, u_el: VEC3 = (0.055, 0.0, -0.275)) -> None:
    """Explicit local-space overlapping deltoid/shoulder pauldron hugging upper arm flush (ZERO floating wing!)."""
    u_segs, v_segs = 18, 8
    in_g, out_g = [], []
    a_mid = -0.5 * math.pi if sy < 0.0 else 0.5 * math.pi
    a_span = math.radians(108.0)
    el_z = min(-0.05, float(u_el[2]))
    for iv in range(v_segs + 1):
        v = iv / float(v_segs)
        z = z_bot + (z_top - z_bot) * v
        t_ax = max(0.0, min(1.0, z / el_z)) if z < 0.0 else 0.0
        cx_ax, cy_ax = u_el[0] * t_ax, u_el[1] * t_ax
        dome = math.sqrt(max(0.18, 1.0 - max(0.0, (v - 0.52) / 0.48) ** 2.0))
        rad = r_in * (0.94 + 0.08 * math.sin(v * math.pi)) * dome
        y_pull = -sy * 0.026 * max(0.0, (v - 0.45) / 0.55) ** 1.4
        t_v = thick * (0.42 + 0.58 * math.sin(v * math.pi))
        ri_row, ro_row = [], []
        for iu in range(u_segs + 1):
            u = iu / float(u_segs)
            ang = a_mid + (2.0 * u - 1.0) * a_span
            ca, sa = math.cos(ang), math.sin(ang)
            t_u = t_v * (0.45 + 0.55 * math.sin(u * math.pi))
            ri_row.append(bm.verts.new((cx_ax + rad * ca, cy_ax + y_pull + rad * sa, z)))
            ro_row.append(bm.verts.new((cx_ax + (rad + t_u) * ca, cy_ax + y_pull + (rad + t_u) * sa, z + 0.004 * t_u * v)))
        in_g.append(ri_row); out_g.append(ro_row)
    for iv in range(v_segs):
        for iu in range(u_segs):
            bm.faces.new((out_g[iv][iu], out_g[iv][iu + 1], out_g[iv + 1][iu + 1], out_g[iv + 1][iu]))
            bm.faces.new((in_g[iv][iu], in_g[iv + 1][iu], in_g[iv + 1][iu + 1], in_g[iv][iu + 1]))
    for iu in range(u_segs):
        bm.faces.new((in_g[0][iu], in_g[0][iu + 1], out_g[0][iu + 1], out_g[0][iu]))
        bm.faces.new((out_g[v_segs][iu], out_g[v_segs][iu + 1], in_g[v_segs][iu + 1], in_g[v_segs][iu]))
    for iv in range(v_segs):
        bm.faces.new((in_g[iv][0], out_g[iv][0], out_g[iv + 1][0], in_g[iv + 1][0]))
        bm.faces.new((out_g[iv][u_segs], in_g[iv][u_segs], in_g[iv + 1][u_segs], out_g[iv + 1][u_segs]))


def add_strap_and_dring(
    bm_web: Any, bm_hw: Any, center: VEC3, axis_vec: VEC3, rx: float, ry: float, width: float, sy: float,
    pad_arc_deg: tuple[float, float] | None = None, pad_bump: float = 0.011, buckle_ang_deg: float | None = None,
) -> None:
    """Wrap flush contoured nylon webbing strictly hugging sleeve & armor pad arc + beveled buckle."""
    c, ax = Vector(center), Vector(axis_vec).normalized()
    rot_m = ax.to_track_quat("Z", "X").to_matrix().to_4x4()
    u_segs, thick = 32, 0.0038

    def _pad_extra(ang_deg: float) -> float:
        if pad_arc_deg is None:
            return 0.0
        a0, a1 = pad_arc_deg
        d = (ang_deg - 0.5 * (a0 + a1) + 180.0) % 360.0 - 180.0
        half = 0.5 * abs(a1 - a0)
        if abs(d) >= half + 18.0:
            return 0.0
        t = max(0.0, min(1.0, (half + 18.0 - abs(d)) / 24.0))
        return pad_bump * t * t * (3.0 - 2.0 * t)

    in_r, out_r = [[], []], [[], []]
    for iz, z in enumerate((-0.5 * width, 0.5 * width)):
        for iu in range(u_segs):
            ang_deg = -180.0 + 360.0 * iu / float(u_segs)
            a = math.radians(ang_deg)
            ca, sa = math.cos(a), math.sin(a)
            ex = _pad_extra(ang_deg)
            ri_x, ri_y = rx + ex, ry + ex
            in_r[iz].append(bm_web.verts.new(c + (rot_m @ Vector((ri_x * ca, ri_y * sa, z)))))
            out_r[iz].append(bm_web.verts.new(c + (rot_m @ Vector(((ri_x + thick) * ca, (ri_y + thick) * sa, z)))))
    for iu in range(u_segs):
        ni = (iu + 1) % u_segs
        bm_web.faces.new((out_r[0][iu], out_r[0][ni], out_r[1][ni], out_r[1][iu]))
        bm_web.faces.new((in_r[0][iu], in_r[1][iu], in_r[1][ni], in_r[0][ni]))
        bm_web.faces.new((in_r[0][iu], in_r[0][ni], out_r[0][ni], out_r[0][iu]))
        bm_web.faces.new((out_r[1][iu], out_r[1][ni], in_r[1][ni], in_r[1][iu]))

    ang_b = (26.0 if sy > 0 else -26.0) if buckle_ang_deg is None else float(buckle_ang_deg)
    ex_b = _pad_extra(ang_b)
    ab = math.radians(ang_b)
    p_hw = c + (rot_m @ Vector(((rx + ex_b + thick + 0.002) * math.cos(ab), (ry + ex_b + thick + 0.002) * math.sin(ab), 0.0)))
    rot_b = rot_m @ Matrix.Rotation(ab, 4, "Z")
    ret = bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation(p_hw) @ rot_b @ Matrix.Diagonal((0.0075, 0.024, width * 1.14, 1.0)))
    hw_edges = list({e for v in ret["verts"] for e in v.link_edges})
    bmesh.ops.bevel(bm_hw, geom=hw_edges, offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)


def _add_continuous_finger(bm: Any, pts: list[Vector], radii: list[float], segs: int = 12) -> None:
    """Single watertight continuous curved multi-ring finger/thumb tube rooted deep in palm (ZERO floating beads!)."""
    rings: list[list[Any]] = []
    n = len(pts)
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        t_vec = (pts[min(n - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        rot_m = t_vec.to_track_quat("Z", "X").to_matrix().to_4x4()
        rv = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            rv.append(bm.verts.new(pt + (rot_m @ Vector((rad * math.cos(a), rad * 0.94 * math.sin(a), 0.0)))))
        rings.append(rv)
    for k in range(n - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[k][s], rings[k][ns], rings[k + 1][ns], rings[k + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    tip_dir = (pts[-1] - pts[-2]).normalized()
    tip_v = bm.verts.new(pts[-1] + tip_dir * (radii[-1] * 0.65))
    for s in range(segs):
        bm.faces.new((rings[-1][s], rings[-1][(s + 1) % segs], tip_v))


def add_aligned_glove(bm: Any, f_wr: VEC3, sy: float) -> None:
    """Watertight continuous articulated tactical combat glove: cuff, metacarpals, knuckle guard & welded curled fingers."""
    wr = Vector(f_wr)
    f_dir = wr.normalized()
    palm_in = Vector((0.0, -sy, 0.0))
    palm_in = (palm_in - f_dir * palm_in.dot(f_dir)).normalized()
    dorsal = f_dir.cross(palm_in).normalized()
    if dorsal.x < 0.0:
        dorsal = -dorsal

    def _v(along: float, palm_off: float, back_off: float) -> Vector:
        return wr + f_dir * along + palm_in * palm_off + dorsal * back_off

    def _pt(along: float, palm_off: float, back_off: float) -> VEC3:
        p = _v(along, palm_off, back_off)
        return (p.x, p.y, p.z)

    # 1. Fitted tapered tactical gauntlet cuff + Velcro wrist cinch collar
    add_tapered_seg(bm, _pt(-0.048, 0.0, 0.0), _pt(0.012, 0.0, 0.0), (0.060, 0.056), (0.048, 0.042), segs=22, rings=5, bulge=0.02)
    add_tapered_seg(bm, _pt(-0.014, 0.0, 0.0), _pt(0.014, 0.0, 0.0), (0.053, 0.047), (0.051, 0.045), segs=22, rings=3, bulge=0.03)
    # 2. Full continuous metacarpal palm overlapping cleanly into knuckle roots + dorsal carbon knuckle armor
    add_tapered_seg(bm, _pt(0.004, 0.0, 0.0), _pt(0.094, 0.008, 0.0), (0.046, 0.029), (0.044, 0.023), segs=22, rings=6, bulge=0.06, flat_fac=0.14)
    add_tapered_seg(bm, _pt(0.076, -0.017, -0.036), _pt(0.078, -0.017, 0.036), (0.012, 0.013), (0.012, 0.013), segs=12, rings=5, bulge=0.10)
    # 3. Single continuous opposable thumb curved naturally inward toward index fingertip (ZERO air gap!)
    th_pts = [
        _v(0.014, 0.010, 0.012), _v(0.032, 0.022, 0.027), _v(0.054, 0.036, 0.033),
        _v(0.072, 0.043, 0.025), _v(0.086, 0.046, 0.013),
    ]
    _add_continuous_finger(bm, th_pts, [0.0165, 0.0132, 0.0112, 0.0098, 0.0080], segs=12)
    # 4. Four continuous progressively curled tactical fingers (15-35 deg per phalanx -> natural relaxed ready grip!)
    for fi, (f_back, f_len, f_rad) in enumerate(((0.029, 0.062, 0.0102), (0.010, 0.068, 0.0104), (-0.009, 0.062, 0.0096), (-0.027, 0.050, 0.0088))):
        a1 = math.radians(24.0 + 5.0 * fi)
        a2 = a1 + math.radians(28.0 + 4.0 * fi)
        a3 = a2 + math.radians(24.0 + 3.0 * fi)
        l1, l2, l3 = f_len * 0.42, f_len * 0.33, f_len * 0.25
        p0 = _v(0.066, 0.000, f_back)
        p1 = _v(0.086, 0.004, f_back)
        p2 = p1 + f_dir * (l1 * math.cos(a1)) + palm_in * (l1 * math.sin(a1)) - dorsal * (0.001 * fi)
        p3 = p2 + f_dir * (l2 * math.cos(a2)) + palm_in * (l2 * math.sin(a2)) - dorsal * (0.0015 * fi)
        p4 = p3 + f_dir * (l3 * math.cos(a3)) + palm_in * (l3 * math.sin(a3)) - dorsal * (0.0015 * fi)
        _add_continuous_finger(bm, [p0, p1, p2, p3, p4], [f_rad * 1.18, f_rad * 1.04, f_rad * 0.94, f_rad * 0.84, f_rad * 0.68], segs=12)


def add_sculpted_boot(bm_boot: Any, bm_sole: Any, sy: float) -> None:
    """Grounded tactical combat boot with deep vulcanized lug outsole bolted flat at Z=0.000 & dark matte leather upper."""
    yb, segs = sy * 0.130, 32
    profiles = (
        (bm_sole, True, (0.000, 0.018, -0.074, 0.198, 0.054, 0.065)),
        (bm_sole, True, (0.015, 0.032, -0.070, 0.192, 0.052, 0.062)),
        (bm_boot, False, (0.028, 0.072, -0.064, 0.184, 0.049, 0.058)),
        (bm_boot, False, (0.068, 0.118, -0.054, 0.128, 0.046, 0.052)),
    )
    for bm_t, is_sole, (z0, z1, xb, xf, wh, wb) in profiles:
        cx, rx, rings_v = 0.5 * (xb + xf), 0.5 * (xf - xb), []
        for z in (z0, 0.5 * (z0 + z1), z1):
            rv = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ca, sa = math.cos(a), math.sin(a)
                t_front = 0.5 * (ca + 1.0)
                ry = (wh + (wb - wh) * (t_front ** 0.75)) * (1.0 - 0.16 * (t_front ** 3.0))
                waist = 1.0 - (0.14 if is_sole else 0.10) * math.exp(-((ca + 0.16) * 3.0) ** 2)
                lug = 1.0 + (0.036 * math.sin(a * 18.0) if (is_sole and z < 0.020) else 0.0)
                rv.append(bm_t.verts.new((cx + rx * ca * lug, yb + ry * waist * sa * lug, z)))
            rings_v.append(rv)
        for k in range(2):
            for s in range(segs):
                ns = (s + 1) % segs
                bm_t.faces.new((rings_v[k][s], rings_v[k][ns], rings_v[k + 1][ns], rings_v[k + 1][s]))
        bm_t.faces.new(list(reversed(rings_v[0])))
        bm_t.faces.new(rings_v[-1])
    # Sculpted reinforced rubber toe bumper + heel counter + lace guard tongue + ankle collar
    bmesh.ops.create_uvsphere(bm_sole, u_segments=20, v_segments=12, radius=1.0, matrix=Matrix.Translation((0.150, yb, 0.048)) @ Matrix.Diagonal((0.044, 0.052, 0.028, 1.0)))
    add_tapered_seg(bm_boot, (0.002, yb, 0.082), (0.006, yb, 0.215), (0.064, 0.058), (0.076, 0.070), segs=24, rings=6, bulge=0.04, corrugated=True)
    add_tapered_seg(bm_sole, (0.004, yb, 0.154), (0.005, yb, 0.178), (0.071, 0.065), (0.073, 0.067), segs=24, rings=3, bulge=0.04)


def build_scooped_blast_collar(col: Any, up: Any, dz: float, mat: Any) -> Any:
    """Thick padded integrated Med-Eng EOD-9 ballistic blast collar seated flush onto shoulders (ZERO floating back fin!)."""
    bm, segs, rings = bmesh.new(), 44, 8
    grid: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)  # 0=bottom flush on shoulder yoke, 1=padded top rim under helmet chin
        # Rounded thick bolster profile (fat cushioned roll, compact footprint, NO tall backward scoop!)
        pillow = 1.0 + 0.10 * math.sin(math.pi * u)
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            # Subtle +14mm front chin-guard contour (+X), flush compact rear (-X) hugging neck cleanly
            h_top = 0.076 + 0.016 * max(0.0, ca)
            rx = (0.148 - 0.012 * u) * pillow
            ry = (0.158 - 0.012 * u) * pillow
            row.append(bm.verts.new((0.014 + rx * ca, ry * sa, 1.428 + h_top * u)))
        grid.append(row)
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((grid[k][s], grid[k][ns], grid[k + 1][ns], grid[k + 1][s]))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.042)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = BV.mesh_from_bm(col, "EOD_Blast_Collar", bm, [mat], up, (0.0, 0.0, dz))
    return add_subsurf(obj, 1)
