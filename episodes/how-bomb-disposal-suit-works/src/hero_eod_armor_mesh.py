"""hero_eod_armor_mesh.py — Tactical Armored EOD-9 Silhouette, Pauldrons, Corrugated Joints, Boots & Gloves (<= 348 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_eod_blast_vfx as BV

VEC3 = tuple[float, float, float]


def _add_tapered_seg(
    bm: Any, p0: VEC3, p1: VEC3, r0_xy: tuple[float, float], r1_xy: tuple[float, float],
    segs: int = 24, rings: int = 6, bulge: float = 0.06, flat_fac: float = 0.0,
    corrugated: bool = False, cap0: bool = True, cap1: bool = True,
) -> None:
    """Sculpted tactical armor segment with optional quilted facet flats or corrugated accordion flex ribs."""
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
            mid_b *= 0.94 + 0.085 * math.sin(u * math.pi * (rings - 1))
        rx = (r0_xy[0] + (r1_xy[0] - r0_xy[0]) * u) * mid_b
        ry = (r0_xy[1] + (r1_xy[1] - r0_xy[1]) * u) * mid_b
        ctr = v0.lerp(v1, u)
        rv = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            # Subtle tactical octagonal panel flattening removes sausage-tube silhouette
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


def _add_armor_panel_shell(
    bm: Any, center: VEC3, axis_vec: VEC3, rad_x: float, rad_y: float, height: float,
    ang0_deg: float, ang1_deg: float, thick: float = 0.014, u_segs: int = 12, v_segs: int = 4,
) -> None:
    """Create a beveled curved tactical ballistic armor plate wrapping a limb or shoulder."""
    c, ax = Vector(center), Vector(axis_vec).normalized()
    rot_m = ax.to_track_quat("Z", "X").to_matrix().to_4x4()
    grid: list[list[Any]] = []
    for iv in range(v_segs + 1):
        v = iv / float(v_segs)
        z = (v - 0.5) * height
        flare = 1.0 + 0.05 * math.sin(v * math.pi)
        row = []
        for iu in range(u_segs + 1):
            a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * (iu / float(u_segs)))
            row.append(bm.verts.new(c + (rot_m @ Vector((rad_x * flare * math.cos(a), rad_y * flare * math.sin(a), z)))))
        grid.append(row)
    faces = [bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])) for iv in range(v_segs) for iu in range(u_segs)]
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=faces, thickness=thick)


def _add_strap_and_dring(bm_web: Any, bm_hw: Any, center: VEC3, axis_vec: VEC3, rx: float, ry: float, width: float, sy: float) -> None:
    """Wrap heavy nylon retention webbing strap + parkerized steel D-ring around arm or thigh."""
    c, ax = Vector(center), Vector(axis_vec).normalized()
    rot_m = ax.to_track_quat("Z", "X").to_matrix().to_4x4()
    _add_tapered_seg(bm_web, tuple(c - ax * (width * 0.5)), tuple(c + ax * (width * 0.5)), (rx, ry), (rx, ry), segs=24, rings=3, bulge=0.03, flat_fac=0.06, cap0=False, cap1=False)
    # Parkerized steel D-ring & buckle clasp mounted on outer-front side of strap
    ang = math.radians(28.0 if sy > 0 else -28.0)
    p_hw = c + (rot_m @ Vector(((rx + 0.008) * math.cos(ang), (ry + 0.008) * math.sin(ang), 0.0)))
    bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation(p_hw) @ rot_m @ Matrix.Diagonal((0.014, 0.034, width * 1.15, 1.0)))


def _add_sculpted_boot(bm_boot: Any, bm_sole: Any, sy: float) -> None:
    """Grounded tactical combat boot with flush molded vulcanized lug outsole (ZERO protruding lateral cube teeth!)."""
    yb, segs = sy * 0.140, 28
    # 1. Flush molded stepped vulcanized rubber outsole (Z=0.000..0.030) + Cordura upper & instep taper
    profiles = (
        (bm_sole, True, (0.000, 0.014, -0.072, 0.196, 0.056, 0.067)),
        (bm_sole, True, (0.012, 0.030, -0.068, 0.191, 0.054, 0.064)),
        (bm_boot, False, (0.026, 0.070, -0.062, 0.184, 0.051, 0.060)),
        (bm_boot, False, (0.066, 0.114, -0.054, 0.130, 0.047, 0.053)),
    )
    for bm_t, is_sole, (z0, z1, xb, xf, wh, wb) in profiles:
        cx, rx, rings_v = 0.5 * (xb + xf), 0.5 * (xf - xb), []
        for z in (z0, 0.5 * (z0 + z1), z1):
            rv = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ca, sa = math.cos(a), math.sin(a)
                t_front = 0.5 * (ca + 1.0)
                ry = (wh + (wb - wh) * (t_front ** 0.75)) * (1.0 - 0.15 * (t_front ** 3.0))
                waist = 1.0 - (0.11 if is_sole else 0.09) * math.exp(-((ca + 0.15) * 2.8) ** 2)
                lug = 1.0 + (0.018 * math.sin(a * 16.0) if (is_sole and z < 0.016 and abs(sa) > 0.35) else 0.0)
                rv.append(bm_t.verts.new((cx + rx * ca * lug, yb + ry * waist * sa * lug, z)))
            rings_v.append(rv)
        for k in range(2):
            for s in range(segs):
                ns = (s + 1) % segs
                bm_t.faces.new((rings_v[k][s], rings_v[k][ns], rings_v[k + 1][ns], rings_v[k + 1][s]))
        bm_t.faces.new(list(reversed(rings_v[0])))
        bm_t.faces.new(rings_v[-1])
    bmesh.ops.create_uvsphere(bm_sole, u_segments=18, v_segments=12, radius=1.0, matrix=Matrix.Translation((0.146, yb, 0.052)) @ Matrix.Diagonal((0.046, 0.054, 0.032, 1.0)))
    _add_tapered_seg(bm_boot, (0.002, yb, 0.082), (0.006, yb, 0.215), (0.068, 0.062), (0.082, 0.076), segs=22, rings=6, bulge=0.05, corrugated=True)
    _add_tapered_seg(bm_sole, (0.004, yb, 0.152), (0.005, yb, 0.178), (0.076, 0.070), (0.078, 0.072), segs=22, rings=3, bulge=0.04)


def _add_articulated_glove(bm: Any, wrist: VEC3, sy: float) -> None:
    """Sculpted tactical combat glove: gauntlet cuff, reinforced palm, carbon knuckle shield, thumb & 4 articulated fingers."""
    wx, wy, wz = wrist
    in_y = -sy
    palm_top = (wx + 0.012, wy + in_y * 0.008, wz - 0.022)
    palm_bot = (wx + 0.046, wy + in_y * 0.024, wz - 0.094)
    _add_tapered_seg(bm, (wx - 0.014, wy - in_y * 0.010, wz + 0.036), palm_top, (0.064, 0.058), (0.050, 0.044), segs=20, rings=5, bulge=0.05, flat_fac=0.08)
    _add_tapered_seg(bm, palm_top, palm_bot, (0.046, 0.028), (0.044, 0.024), segs=20, rings=4, bulge=0.06, flat_fac=0.14)
    # Beveled carbon-fiber knuckle guard bar across outer metacarpals
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((wx + 0.046, wy - in_y * 0.016, wz - 0.076)) @ Matrix.Diagonal((0.068, 0.018, 0.022, 1.0)))
    th0, th1, th2 = (wx + 0.036, wy + in_y * 0.026, wz - 0.044), (wx + 0.066, wy + in_y * 0.048, wz - 0.068), (wx + 0.078, wy + in_y * 0.042, wz - 0.096)
    _add_tapered_seg(bm, th0, th1, (0.0125, 0.0115), (0.0108, 0.010), segs=10, rings=3, bulge=0.04)
    _add_tapered_seg(bm, th1, th2, (0.0105, 0.0098), (0.0082, 0.0078), segs=10, rings=3, bulge=0.04)
    for fx_off, f_len, f_rad in ((0.028, 0.044, 0.0104), (0.010, 0.047, 0.0104), (-0.008, 0.044, 0.0096), (-0.024, 0.036, 0.0086)):
        k0 = (palm_bot[0] + fx_off, palm_bot[1] - in_y * 0.006, palm_bot[2] + 0.008)
        k1 = (k0[0] + 0.010, k0[1] + in_y * 0.022, k0[2] - f_len * 0.72)
        k2 = (k1[0] - 0.006, k1[1] + in_y * 0.028, k1[2] - f_len * 0.42)
        _add_tapered_seg(bm, k0, k1, (f_rad, f_rad), (f_rad * 0.88, f_rad * 0.88), segs=10, rings=3, bulge=0.04)
        _add_tapered_seg(bm, k1, k2, (f_rad * 0.86, f_rad * 0.86), (f_rad * 0.70, f_rad * 0.70), segs=10, rings=3, bulge=0.04)


def _build_arm_assembly(col: Any, up: Any, pivot_z: float, mats: dict[str, Any], sy: float) -> tuple[Any, list[Any]]:
    """Build articulated tactical arm on shoulder pivot: 3-plate pauldron, quilted Nomex panels, corrugated flex joints, webbing & glove."""
    tag = "R" if sy < 0 else "L"
    sh_w = Vector((0.022, sy * 0.242, 1.402))
    arm_piv = bpy.data.objects.new(f"EOD_Arm_Pivot_{tag}", None)
    arm_piv.parent, arm_piv.location = up, Vector((sh_w.x, sh_w.y, sh_w.z - pivot_z))
    col.objects.link(arm_piv)

    def loc(p: VEC3) -> VEC3:
        return (p[0] - sh_w.x, p[1] - sh_w.y, p[2] - sh_w.z)

    bm_nom, bm_plt, bm_web, bm_hw, bm_glv = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 1. Segmented 3-plate ballistic shoulder pauldron (overlapping curved armor laminations — ZERO smooth spheres!)
    a0, a1 = (-155.0, 25.0) if sy < 0 else (-25.0, 155.0)
    for dz_p, rx_p, ry_p, h_p in ((0.036, 0.132, 0.118, 0.088), (-0.026, 0.124, 0.112, 0.086), (-0.088, 0.114, 0.104, 0.082)):
        _add_armor_panel_shell(bm_plt, (0.0, sy * 0.008, dz_p), (0.08, sy * 0.14, -1.0), rx_p, ry_p, h_p, a0, a1, thick=0.015, u_segs=14, v_segs=4)

    # 2. Quilted Nomex upper arm + corrugated elbow flex bellows + faceted forearm + wrist flex cuff
    p_sh, p_el, p_wr = loc((0.022, sy * 0.246, 1.385)), loc((0.072, sy * 0.272, 1.120)), loc((0.218, sy * 0.204, 0.985))
    _add_tapered_seg(bm_nom, p_sh, p_el, (0.098, 0.092), (0.086, 0.082), segs=24, rings=7, bulge=0.06, flat_fac=0.11)
    _add_tapered_seg(bm_nom, loc((0.062, sy * 0.268, 1.168)), loc((0.088, sy * 0.264, 1.088)), (0.088, 0.086), (0.086, 0.084), segs=22, rings=9, bulge=0.04, corrugated=True)
    _add_tapered_seg(bm_nom, p_el, p_wr, (0.086, 0.082), (0.068, 0.065), segs=24, rings=7, bulge=0.05, flat_fac=0.12)
    _add_tapered_seg(bm_nom, loc((0.188, sy * 0.218, 1.012)), loc((0.222, sy * 0.202, 0.982)), (0.072, 0.070), (0.066, 0.064), segs=20, rings=7, bulge=0.03, corrugated=True)
    # Hard forearm ballistic vambrace plate
    _add_armor_panel_shell(bm_plt, loc((0.142, sy * 0.240, 1.052)), (0.146, -sy * 0.068, -0.135), 0.084, 0.078, 0.148, a0, a1, thick=0.013, u_segs=12, v_segs=4)

    # 3. Heavy nylon webbing retention straps + steel D-rings on bicep & forearm
    _add_strap_and_dring(bm_web, bm_hw, loc((0.048, sy * 0.260, 1.245)), (0.050, sy * 0.026, -0.265), 0.096, 0.092, 0.032, sy)
    _add_strap_and_dring(bm_web, bm_hw, loc((0.155, sy * 0.232, 1.042)), (0.146, -sy * 0.068, -0.135), 0.082, 0.078, 0.028, sy)

    # 4. Sculpted tactical glove + molded elbow cap
    _add_articulated_glove(bm_glv, p_wr, sy)
    _add_armor_panel_shell(bm_glv, loc((0.056, sy * 0.282, 1.124)), (0.0, 0.0, 1.0), 0.068, 0.072, 0.092, -160.0 if sy < 0 else 20.0, -20.0 if sy < 0 else 160.0, thick=0.016, u_segs=10, v_segs=4)

    for b in (bm_nom, bm_plt, bm_web, bm_hw, bm_glv):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    o_nom = BV.mesh_from_bm(col, f"EOD_Arm_Nomex_{tag}", bm_nom, [mats["nomex_olive"]], arm_piv)
    o_plt = BV.mesh_from_bm(col, f"EOD_Arm_Pauldron_{tag}", bm_plt, [mats["ceramic_chest_plate"]], arm_piv)
    o_web = BV.mesh_from_bm(col, f"EOD_Arm_Webbing_{tag}", bm_web, [mats["nomex_webbing"]], arm_piv)
    o_hw = BV.mesh_from_bm(col, f"EOD_Arm_DRings_{tag}", bm_hw, [mats["parkerized_steel"]], arm_piv, smooth=False)
    o_glv = BV.mesh_from_bm(col, f"EOD_Arm_Glove_{tag}", bm_glv, [mats["mannequin_body"]], arm_piv)
    return arm_piv, [o_nom, o_plt, o_web, o_hw, o_glv]


def _build_scooped_blast_collar(col: Any, up: Any, dz: float, mat: Any) -> Any:
    """High curved EOD-9 blast collar with anterior chin-scoop (front top Z=1.516m -> >= 35mm clearance below helmet chin-vent!)."""
    bm, segs, rings = bmesh.new(), 40, 5
    grid: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            # Front (+X, ca=+1) dips cleanly to h=0.068m (Z=1.516m); sides/rear rise to 0.124m (Z=1.572m)
            h_top = 0.068 + 0.056 * (0.5 * (1.0 - ca)) ** 1.15
            rad = (0.194 - 0.012 * u) * (1.0 + 0.04 * math.sin(math.pi * u))
            row.append(bm.verts.new((0.014 + rad * ca, rad * sa, 1.448 + h_top * u)))
        grid.append(row)
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((grid[k][s], grid[k][ns], grid[k + 1][ns], grid[k + 1][s]))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.022)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return BV.mesh_from_bm(col, "EOD_Blast_Collar", bm, [mat], up, (0.0, 0.0, dz))


def build_sculpted_eod9_armor(
    col: Any, suit_root: Any, mats: dict[str, Any], upper_pivot: Any = None, pivot_z: float = 0.86,
) -> tuple[list[Any], list[Any], list[Any], list[Any], list[Any]]:
    """Build tactical armored 80-lb EOD-9 suit: scooped collar, recessed torso cavity, articulated arms, corrugated legs & flush boots."""
    objs, crouch_objs = [], []
    up = upper_pivot if upper_pivot is not None else suit_root
    dz = -pivot_z if upper_pivot is not None else 0.0

    # 1. Chin-scooped blast collar (ZERO helmet chin-vent intersection!)
    objs.append(_build_scooped_blast_collar(col, up, dz, mats["nomex_olive"]))

    # 2. Recessed ballistic torso shell + backpack (chest cavity carved strictly <= 0.072m -> >= 60mm behind Kevlar bulge!)
    bm_t = bmesh.new()
    _add_tapered_seg(bm_t, (-0.020, 0.0, 0.79), (0.020, 0.0, 1.45), (0.168, 0.222), (0.158, 0.236), segs=36, rings=12, bulge=0.08, flat_fac=0.06)
    _add_tapered_seg(bm_t, (-0.015, 0.0, 0.76), (-0.005, 0.0, 0.94), (0.172, 0.228), (0.174, 0.232), segs=28, rings=5, bulge=0.09, flat_fac=0.06)
    for v in bm_t.verts:
        if v.co.x > 0.068 and abs(v.co.y) < 0.132 and 1.11 < v.co.z < 1.44:
            v.co.x = 0.068
    bm_bp = bmesh.new()
    bmesh.ops.create_cube(bm_bp, size=1.0, matrix=Matrix.Translation((-0.180, 0.0, 1.22)) @ Matrix.Diagonal((0.155, 0.30, 0.38, 1.0)))
    bmesh.ops.bevel(bm_bp, geom=list(bm_bp.edges), offset=0.024, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm_bp.faces:
        bm_t.faces.new([bm_t.verts.new(v.co) for v in f.verts])
    bm_bp.free()
    bmesh.ops.recalc_face_normals(bm_t, faces=list(bm_t.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Torso_Backpack", bm_t, [mats["nomex_olive"]], up, (0.0, 0.0, dz)))

    bm_bp_hw = bmesh.new()
    bmesh.ops.create_cube(bm_bp_hw, size=1.0, matrix=Matrix.Translation((-0.260, 0.0, 1.30)) @ Matrix.Diagonal((0.024, 0.21, 0.12, 1.0)))
    bmesh.ops.bevel(bm_bp_hw, geom=list(bm_bp_hw.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    objs.append(BV.mesh_from_bm(col, "EOD_Backpack_Hardware", bm_bp_hw, [mats["parkerized_steel"]], up, (0.0, 0.0, dz)))

    # 3A. Left & right articulated tactical arm assemblies on shoulder pivots (reflexively raise during blast!)
    arm_pivots: list[Any] = []
    for sy in (-1.0, 1.0):
        apiv, aobjs = _build_arm_assembly(col, up, pivot_z, mats, sy)
        arm_pivots.append(apiv)
        objs.extend(aobjs)

    # 3B. Planted tactical blast trousers (quilted thigh/shin plates + corrugated knee bellows + thigh webbing straps)
    bm_legs, bm_leg_plt, bm_leg_web, bm_leg_hw = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    bm_boot, bm_sole = bmesh.new(), bmesh.new()
    for sy in (-1.0, 1.0):
        st = 0.042 if sy < 0.0 else -0.042
        p_hip, p_kn, p_ank = (-0.022, sy * 0.132, 0.870), (0.064 + st * 0.6, sy * 0.142, 0.495), (st, sy * 0.140, 0.168)
        _add_tapered_seg(bm_legs, p_hip, p_kn, (0.134, 0.136), (0.114, 0.118), segs=26, rings=7, bulge=0.06, flat_fac=0.11)
        _add_tapered_seg(bm_legs, (0.056 + st * 0.6, sy * 0.142, 0.548), (0.058 + st * 0.6, sy * 0.142, 0.442), (0.116, 0.118), (0.112, 0.116), segs=24, rings=9, bulge=0.05, corrugated=True)
        _add_tapered_seg(bm_legs, p_kn, p_ank, (0.114, 0.116), (0.094, 0.096), segs=26, rings=7, bulge=0.05, flat_fac=0.11)
        # Beveled ballistic thigh & shin armor panels + knee cap shield + retention webbing straps
        _add_armor_panel_shell(bm_leg_plt, (0.028 + st * 0.3, sy * 0.140, 0.695), (0.086, 0.010, -0.375), 0.128, 0.126, 0.245, -75.0, 75.0, thick=0.014, u_segs=12, v_segs=4)
        _add_armor_panel_shell(bm_leg_plt, (0.044 + st * 0.7, sy * 0.142, 0.335), (-0.064, 0.0, -0.327), 0.108, 0.106, 0.220, -70.0, 70.0, thick=0.014, u_segs=12, v_segs=4)
        _add_armor_panel_shell(bm_boot, (0.072 + st * 0.6, sy * 0.142, 0.498), (0.0, 0.0, 1.0), 0.126, 0.112, 0.132, -62.0, 62.0, thick=0.018, u_segs=12, v_segs=4)
        _add_strap_and_dring(bm_leg_web, bm_leg_hw, (0.025 + st * 0.3, sy * 0.138, 0.720), (0.086, 0.010, -0.375), 0.138, 0.136, 0.036, sy)
        _add_strap_and_dring(bm_leg_web, bm_leg_hw, (0.044 + st * 0.7, sy * 0.142, 0.355), (-0.064, 0.0, -0.327), 0.118, 0.116, 0.032, sy)
        _add_sculpted_boot(bm_boot, bm_sole, sy)

    for b in (bm_legs, bm_leg_plt, bm_leg_web, bm_leg_hw, bm_boot, bm_sole):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    leg_group = [
        BV.mesh_from_bm(col, "EOD_Padded_Limbs", bm_legs, [mats["nomex_olive"]], suit_root),
        BV.mesh_from_bm(col, "EOD_Leg_Armor_Panels", bm_leg_plt, [mats["ceramic_chest_plate"]], suit_root),
        BV.mesh_from_bm(col, "EOD_Leg_Webbing", bm_leg_web, [mats["nomex_webbing"]], suit_root),
        BV.mesh_from_bm(col, "EOD_Leg_DRings", bm_leg_hw, [mats["parkerized_steel"]], suit_root, smooth=False),
        BV.mesh_from_bm(col, "EOD_Tactical_Boots_Gloves", bm_boot, [mats["mannequin_body"]], suit_root),
        BV.mesh_from_bm(col, "EOD_Boot_Lug_Soles", bm_sole, [mats["rubber_track"]], suit_root),
    ]
    # Planted knee-crouch impact absorption morph (Z=0..0.14 boots stay 100% locked flat on pad!)
    for obj in leg_group:
        obj.shape_key_add(name="Basis")
        sk = obj.shape_key_add(name="Impact_Crouch")
        for i, v in enumerate(obj.data.vertices):
            z = v.co.z
            if z > 0.14:
                u_z = min(1.0, (z - 0.14) / 0.72)
                knee_fwd = 0.072 * math.sin(math.pi * u_z)
                hip_drop = -0.072 * (u_z ** 1.15)
                sk.data[i].co = Vector((v.co.x + knee_fwd, v.co.y, v.co.z + hip_drop))
        crouch_objs.append(obj)
    objs.extend(leg_group)

    # 4. Beveled ballistic groin guard + inner balaclava/eyes + heavy torso webbing straps + Beat 1A buckles
    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((0.162, 0.0, 0.80)) @ Matrix.Diagonal((0.072, 0.28, 0.25, 1.0)))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.014, segments=3, affect="EDGES", clamp_overlap=True)
    objs.append(BV.mesh_from_bm(col, "EOD_Groin_Blast_Guard", bm_g, [mats["nomex_olive"]], suit_root))

    bm_bal = bmesh.new()
    _add_tapered_seg(bm_bal, (0.008, 0.0, 1.47), (0.012, 0.0, 1.60), (0.068, 0.066), (0.064, 0.062), segs=20, rings=4, bulge=0.02)
    bmesh.ops.create_uvsphere(bm_bal, u_segments=24, v_segments=16, radius=1.0, matrix=Matrix.Translation((0.008, 0.0, 1.656)) @ Matrix.Diagonal((0.088, 0.078, 0.102, 1.0)))
    bmesh.ops.create_uvsphere(bm_bal, u_segments=18, v_segments=10, radius=1.0, matrix=Matrix.Translation((0.056, 0.0, 1.686)) @ Matrix.Diagonal((0.044, 0.068, 0.020, 1.0)))
    bmesh.ops.recalc_face_normals(bm_bal, faces=list(bm_bal.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Balaclava_Head", bm_bal, [mats["mannequin_body"]], up, (0.0, 0.0, dz)))

    bm_face = bmesh.new()
    bmesh.ops.create_uvsphere(bm_face, u_segments=20, v_segments=12, radius=1.0, matrix=Matrix.Translation((0.066, 0.0, 1.664)) @ Matrix.Diagonal((0.024, 0.052, 0.015, 1.0)))
    objs.append(BV.mesh_from_bm(col, "EOD_Tech_EyeSlit_Skin", bm_face, [mats["tech_eye_skin"]], up, (0.0, 0.0, dz)))
    bm_eyes = bmesh.new()
    for sy in (-1.0, 1.0):
        bmesh.ops.create_uvsphere(bm_eyes, u_segments=14, v_segments=10, radius=0.009, matrix=Matrix.Translation((0.086, sy * 0.026, 1.664)))
    objs.append(BV.mesh_from_bm(col, "EOD_Tech_Eyes_Silhouette", bm_eyes, [mats["mannequin_body"]], up, (0.0, 0.0, dz)))

    bm_w = bmesh.new()
    for sy in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.16, sy * 0.145, 1.375)) @ Matrix.Diagonal((0.08, 0.038, 0.095, 1.0)))
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.12, sy * 0.20, 1.17)) @ Matrix.Diagonal((0.24, 0.036, 0.042, 1.0)))
    bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    objs.append(BV.mesh_from_bm(col, "EOD_Webbing_Straps", bm_w, [mats["nomex_webbing"]], up, (0.0, 0.0, dz)))

    buckles: list[Any] = []
    for idx, sy in enumerate((-1.0, 1.0)):
        bm_b = bmesh.new()
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Diagonal((0.018, 0.048, 0.038, 1.0)))
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
        bk = BV.mesh_from_bm(col, f"EOD_Chest_Buckle_{idx}", bm_b, [mats["parkerized_steel"]], up, (0.215, sy * 0.158, 1.402 + dz), (0.0, -20.0, 0.0))
        buckles.append(bk)
        objs.append(bk)
    return objs, arm_pivots, buckles, crouch_objs, []
