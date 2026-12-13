"""hero_eod_robot_payoff.py — Beat 4 Clearing Battle Smoke, Heroic Rim Light & Precision-Machined EOD UGV (<= 195 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA

OPERATOR_SAFE_POS: tuple[float, float, float] = (0.0, 0.0, 0.0)


def _build_precision_ugv(col: Any, robot_root: Any, mats: dict[str, Any]) -> tuple[list[Any], Any, Any]:
    """Crisp precision-machined CNC tracked EOD UGV (ZERO melted toy-clay blob!) advancing toward scorched pedestal."""
    bm_hull, bm_trk, bm_chr, bm_arm, bm_lens = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    # 1. Beveled gunmetal armored UGV chassis deck & rear battery module
    bmesh.ops.create_cube(bm_hull, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.22)) @ Matrix.Diagonal((0.76, 0.44, 0.16, 1.0)))
    bmesh.ops.create_cube(bm_hull, size=1.0, matrix=Matrix.Translation((-0.20, 0.0, 0.34)) @ Matrix.Diagonal((0.30, 0.38, 0.10, 1.0)))
    bmesh.ops.bevel(bm_hull, geom=list(bm_hull.edges), offset=0.014, segments=2, affect="EDGES", clamp_overlap=True)

    # 2. Bilateral heavy rubber track pods + chrome roadwheels & drive sprockets (bolted cleanly to Z=0.000)
    for sy in (-1.0, 1.0):
        ty = sy * 0.275
        bmesh.ops.create_cube(bm_trk, size=1.0, matrix=Matrix.Translation((0.0, ty, 0.13)) @ Matrix.Diagonal((0.84, 0.11, 0.25, 1.0)))
        for wx in (-0.34, 0.34):
            bmesh.ops.create_cone(bm_trk, cap_ends=True, segments=22, radius1=0.125, radius2=0.125, depth=0.115, matrix=Matrix.Translation((wx, ty, 0.125)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
        for wx in (-0.34, -0.11, 0.11, 0.34):
            bmesh.ops.create_cone(bm_chr, cap_ends=True, segments=18, radius1=0.068, radius2=0.068, depth=0.126, matrix=Matrix.Translation((wx, ty, 0.125)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    bmesh.ops.bevel(bm_trk, geom=list(bm_trk.edges), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)

    # 3. Articulated parkerized steel manipulator boom + chrome hydraulic cylinders + dual gripper jaws
    bmesh.ops.create_cone(bm_arm, cap_ends=True, segments=20, radius1=0.095, radius2=0.085, depth=0.10, matrix=Matrix.Translation((0.06, 0.0, 0.34)))
    bmesh.ops.create_cube(bm_arm, size=1.0, matrix=Matrix.Translation((0.24, 0.0, 0.50)) @ Matrix.Rotation(math.radians(42.0), 4, "Y") @ Matrix.Diagonal((0.46, 0.085, 0.075, 1.0)))
    bmesh.ops.create_cube(bm_arm, size=1.0, matrix=Matrix.Translation((0.52, 0.0, 0.58)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.34, 0.068, 0.060, 1.0)))
    for sy in (-0.036, 0.036):
        bmesh.ops.create_cube(bm_arm, size=1.0, matrix=Matrix.Translation((0.72, sy, 0.53)) @ Matrix.Diagonal((0.11, 0.018, 0.036, 1.0)))
    for sy in (-0.065, 0.065):
        bmesh.ops.create_cone(bm_chr, cap_ends=True, segments=14, radius1=0.014, radius2=0.014, depth=0.22, matrix=Matrix.Translation((0.20, sy, 0.42)) @ Matrix.Rotation(math.radians(52.0), 4, "Y"))
    bmesh.ops.bevel(bm_arm, geom=list(bm_arm.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)

    # 4. Telescoping pan-tilt optical sensor mast + twin glossy optics + whip antenna
    bmesh.ops.create_cone(bm_arm, cap_ends=True, segments=16, radius1=0.022, radius2=0.018, depth=0.38, matrix=Matrix.Translation((-0.24, 0.0, 0.56)))
    bmesh.ops.create_cube(bm_hull, size=1.0, matrix=Matrix.Translation((-0.22, 0.0, 0.78)) @ Matrix.Diagonal((0.14, 0.16, 0.095, 1.0)))
    bmesh.ops.create_cone(bm_chr, cap_ends=True, segments=10, radius1=0.004, radius2=0.0025, depth=0.42, matrix=Matrix.Translation((-0.32, 0.14, 0.58)))
    for sy, rad in ((-0.036, 0.024), (0.036, 0.018)):
        bmesh.ops.create_uvsphere(bm_lens, u_segments=14, v_segments=10, radius=rad, matrix=Matrix.Translation((-0.148, sy, 0.78)) @ Matrix.Diagonal((0.45, 1.0, 1.0, 1.0)))

    for b in (bm_hull, bm_trk, bm_chr, bm_arm, bm_lens):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    o_hull = BV.mesh_from_bm(col, "Hero_EOD_UGV_Chassis", bm_hull, [mats["robot_chassis"]], robot_root)
    o_trk = BV.mesh_from_bm(col, "Hero_EOD_UGV_Tracks", bm_trk, [mats["rubber_track"]], robot_root)
    o_chr = BV.mesh_from_bm(col, "Hero_EOD_UGV_Hydraulics", bm_chr, [mats["chrome_piston"]], robot_root)
    o_arm = BV.mesh_from_bm(col, "Hero_EOD_UGV_Manipulator", bm_arm, [mats["parkerized_steel"]], robot_root)
    o_lens = BV.mesh_from_bm(col, "Hero_EOD_UGV_Optics", bm_lens, [mats["robot_lens"]], robot_root)

    # Low-profile amber warning strobe above sensor head
    bm_base = bmesh.new()
    bmesh.ops.create_cone(bm_base, cap_ends=True, segments=18, radius1=0.028, radius2=0.024, depth=0.014, matrix=Matrix.Translation((0.0, 0.0, 0.007)))
    beacon_base = BV.mesh_from_bm(col, "Hero_Robot_Beacon_Base", bm_base, [mats["parkerized_steel"]], robot_root, (-0.22, 0.0, 0.832))
    bm_st = bmesh.new()
    bmesh.ops.create_uvsphere(bm_st, u_segments=14, v_segments=10, radius=0.016)
    bmesh.ops.delete(bm_st, geom=[v for v in bm_st.verts if v.co.z < -0.001], context="VERTS")
    strobe = BV.mesh_from_bm(col, "Hero_Robot_Strobe_LED", bm_st, [mats["spark_amber"]], robot_root, (-0.22, 0.0, 0.848), shadow=False)
    return [o_hull, o_trk, o_chr, o_arm, o_lens, beacon_base, strobe], beacon_base, strobe


def _build_clearing_battle_smoke(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Drifting sunlit feathered smoke wisps & subtle rising aftermath embers curling behind Beat 4 EOD specialist."""
    smoke_objs: list[Any] = []
    specs = (
        ("VFX_Beat4_ClearingSmoke_0", (-0.65, 1.55, 0.72), (1.45, 1.05, 1.02), 0.55, 0.28),
        ("VFX_Beat4_ClearingSmoke_1", ( 0.85, 2.05, 1.12), (1.75, 1.25, 1.32), 0.72, 0.36),
        ("VFX_Beat4_ClearingSmoke_2", ( 2.55, 0.95, 0.88), (1.85, 1.30, 1.22), 0.65, 0.32),
        ("VFX_Beat4_ClearingSmoke_3", (-0.15, 2.75, 1.62), (2.10, 1.40, 1.38), 0.82, 0.42),
        ("VFX_Beat4_ClearingSmoke_4", (-1.45, 1.20, 1.18), (1.15, 0.88, 0.95), 0.48, 0.34),
        ("VFX_Beat4_ClearingSmoke_5", ( 1.45, 1.35, 1.78), (1.25, 0.92, 1.10), 0.62, 0.44),
    )
    lobes = ((0.0, 0.0, 0.0, 0.72), (-0.44, 0.16, 0.14, 0.54), (0.42, -0.14, 0.10, 0.52), (0.04, 0.08, 0.44, 0.58))
    for nm, (x0, y0, z0), sc, drift_x, drift_z in specs:
        bm = BV._build_billowing_cloud_bm(lobes, subdiv=3, sink_floor_z=-0.10)
        obj = BV.mesh_from_bm(col, nm, bm, [mats["clearing_smoke"]], loc=(x0, y0, z0), shadow=False)
        for f, u in ((1681, 0.0), (1812, 0.55), (C.TOTAL_FRAMES, 1.0)):
            obj.location = Vector((x0 + drift_x * u, y0 + 0.18 * u, z0 + drift_z * u))
            obj.scale = (sc[0] * (1.0 + 0.14 * u), sc[1] * (1.0 + 0.12 * u), sc[2] * (1.0 + 0.16 * u))
            obj.rotation_euler = Euler((0.0, 0.0, 0.28 * u), "XYZ")
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(obj, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        smoke_objs.append(obj)
    # Subtle drifting golden dying ember motes floating slowly through the sunlit aftermath smoke
    for i in range(14):
        bm_e = bmesh.new()
        bmesh.ops.create_icosphere(bm_e, subdivisions=1, radius=0.0048 + (i % 3) * 0.0018)
        em = BV.mesh_from_bm(col, f"VFX_Beat4_Ember_{i:02d}", bm_e, [mats["spark_amber"]], shadow=False)
        x0 = -0.70 + (i * 0.22) % 2.10
        y0 = 0.70 + (i * 0.37) % 1.85
        z0 = 0.65 + (i * 0.29) % 1.15
        for f, u in ((1681, 0.0), (1812, 0.55), (C.TOTAL_FRAMES, 1.0)):
            em.location = Vector((x0 + 0.24 * u, y0 + 0.10 * math.sin(u * 4.0 + i), z0 + 0.36 * u))
            em.keyframe_insert("location", frame=f)
        SA.keyframe_visibility(em, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        smoke_objs.append(em)
    # ONE continuous sinuous organic lofted tube plume (44 rings x 20 radial segs) anchored inside shattered hex crater,
    # curling immediately forward-right (viewer-right) 100% clear of `EOD // GOYAL S MO` into open sky!
    bm_p, n_rings, n_segs = bmesh.new(), 44, 20
    # Camera-right at f=1812 is (0.883, 0.469, 0.004); forward-right drift clears brand right edge (px 632.7) before rising!
    c_right, c_fwd = Vector((0.883, 0.469, 0.0)), Vector((-0.469, 0.883, 0.0))
    spine_pts: list[Vector] = []
    for k in range(n_rings):
        u = k / float(n_rings - 1)
        # Immediate forward-right vent from crater -> smooth gentle S-curve rising into open sky (px ~750, 420)
        d_right = 0.168 * (u ** 0.50) + 0.020 * math.sin(2.0 * math.pi * u)
        d_fwd = -0.028 * math.sin(math.pi * u) + 0.042 * u
        spine_pts.append(c_right * d_right + c_fwd * d_fwd + Vector((0.0, 0.0, 0.405 * u)))
    rings_p: list[list[Any]] = []
    for k in range(n_rings):
        u = k / float(n_rings - 1)
        t_dir = (spine_pts[min(n_rings - 1, k + 1)] - spine_pts[max(0, k - 1)]).normalized()
        rot_m = t_dir.to_track_quat("Z", "X").to_matrix().to_4x4()
        base_r = 0.024 + (0.106 - 0.024) * (u ** 0.92)
        if u > 0.86:
            base_r *= 1.0 - 0.30 * ((u - 0.86) / 0.14) ** 1.6
        rv = []
        for s in range(n_segs):
            a = 2.0 * math.pi * s / n_segs
            org = 1.0 + 0.085 * math.sin(3.0 * a + 5.2 * u) + 0.055 * math.cos(2.0 * a - 6.8 * u)
            r_s = base_r * org
            rv.append(bm_p.verts.new(spine_pts[k] + (rot_m @ Vector((r_s * math.cos(a), r_s * 0.90 * math.sin(a), 0.0)))))
        rings_p.append(rv)
    for k in range(n_rings - 1):
        for s in range(n_segs):
            ns = (s + 1) % n_segs
            bm_p.faces.new((rings_p[k][s], rings_p[k][ns], rings_p[k + 1][ns], rings_p[k + 1][s]))
    bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))
    plume = BV.mesh_from_bm(col, "VFX_Beat4_ChestSmokePlume", bm_p, [mats["chest_smoke_wisp"]], loc=(0.200, -0.068, 1.266), shadow=False)
    for f, sc_z, rz in ((1681, 0.94, -0.04), (1812, 1.00, 0.0), (C.TOTAL_FRAMES, 1.06, 0.04)):
        plume.location = Vector((0.200, -0.068, 1.266))
        plume.scale = (1.0, 1.0, sc_z)
        plume.rotation_euler = Euler((0.0, 0.0, rz), "XYZ")
        plume.keyframe_insert("location", frame=f); plume.keyframe_insert("scale", frame=f); plume.keyframe_insert("rotation_euler", frame=f)
    SA.keyframe_visibility(plume, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    smoke_objs.append(plume)
    return smoke_objs


def build_robot_and_safe_operator(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Beat 4 Heroic Payoff: drifting clearing smoke + chest smoke wisps + CNC UGV + warm hero rim + clean pad stripe."""
    robot_root = local_roots.get("robot") or bpy.data.objects.new("Hero_EOD_Robot_Root", None)
    if robot_root.name not in col.objects:
        col.objects.link(robot_root)
    robot_root.hide_render = robot_root.hide_viewport = False

    robot_objs, beacon_base, strobe = _build_precision_ugv(col, robot_root, mats)
    for f in sorted(set([1, 1680, 1681, 1812, C.TOTAL_FRAMES] + list(range(1681, C.TOTAL_FRAMES + 1, 4)))):
        rp = C.robot_pose_at(float(f))
        bounce_z = 0.004 * abs(math.sin(rp["wheel_rad"] * 1.4)) if f >= 1681 else 0.0
        pitch_deg = 0.6 * math.sin(rp["wheel_rad"] * 1.1) if f >= 1681 else 0.0
        robot_root.location = Vector((rp["x"], rp["y"], rp["z"] + bounce_z))
        robot_root.rotation_euler = Euler((0.0, math.radians(pitch_deg), math.radians(-16.0)), "XYZ")
        robot_root.keyframe_insert("location", frame=f)
        robot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(robot_root, interp="CONSTANT", frames=(1680,))

    clearing_smoke = _build_clearing_battle_smoke(col, mats)

    # Warm golden heroic back-rim light sculpting the soot-dusted standing EOD specialist & clearing smoke in Beat 4!
    ld_h = bpy.data.lights.new("Light_EOD_Beat4_HeroRim", type="AREA")
    ld_h.shape, ld_h.size, ld_h.color, ld_h.energy = "DISK", 2.4, (1.0, 0.84, 0.62), 0.0
    hero_rim = bpy.data.objects.new("Light_EOD_Beat4_HeroRim", ld_h)
    hero_rim.location = Vector((-1.65, 2.25, 2.45))
    hero_rim.rotation_euler = (Vector((0.0, 0.0, 1.25)) - hero_rim.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(hero_rim, "visible_camera"):
        hero_rim.visible_camera = False
    col.objects.link(hero_rim)
    for f, e in ((1, 0.0), (1680, 0.0), (1681, 165.0), (C.TOTAL_FRAMES, 165.0)):
        ld_h.energy = e
        ld_h.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld_h, interp="CONSTANT", frames=(1680,))

    # Continuous finished yellow proving-pad safety stripe running cleanly across concrete pad (ZERO abrupt mid-frame end!)
    bm_ln = bmesh.new()
    bmesh.ops.create_cube(bm_ln, size=1.0, matrix=Matrix.Diagonal((0.15, 18.0, 0.003, 1.0)))
    safe_line = BV.mesh_from_bm(col, "Env_Safe_Standoff_Line", bm_ln, [mats["hazard_yellow"]], loc=(1.15, 2.38, 0.0015), rot_deg=(0.0, 0.0, 62.0), shadow=False)

    for o in robot_objs:
        SA.keyframe_visibility(o, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    return {
        "robot_root": robot_root, "robot_objs": robot_objs, "rob_meshes": [robot_objs[0]],
        "beacon_base": beacon_base, "strobe": strobe, "operator_root": None,
        "operator_objs": [], "clearing_smoke": clearing_smoke, "hero_rim": hero_rim, "safe_line": safe_line,
    }
