"""hero_eod_robot_payoff.py — Beat 4 Multi-Material Tracked EOD Robot + Unclipped Safe Operator Behind Standoff Shield (<= 195 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA

# Cleanly seated behind Env_Barrier_Beat4_Standoff (0.72, 2.95, 0.0) with >= 0.50m clearance & upper-left rule-of-thirds!
OPERATOR_SAFE_POS: tuple[float, float, float] = (0.14, 4.18, 0.0)


def _assign_robot_multi_materials(rob_meshes: list[Any], mats: dict[str, Any]) -> None:
    """Map 5 distinct real materials on tracked robot: rubber treads, gunmetal hull/arm, silver chrome joints, glossy lenses."""
    mat_list = [mats["robot_chassis"], mats["rubber_track"], mats["chrome_piston"], mats["robot_lens"], mats["parkerized_steel"]]
    for o in rob_meshes:
        if o.type != "MESH" or o.data is None:
            continue
        me = o.data
        while len(me.materials) < len(mat_list):
            me.materials.append(mat_list[len(me.materials)])
        for idx, m in enumerate(mat_list):
            me.materials[idx] = m
        for poly in me.polygons:
            c = poly.center
            # 1. Left & right matte black rubber tracks
            if (abs(c.x) > 0.195 and c.z < 0.31 and c.y > -0.28) or (abs(c.x) > 0.160 and c.z < 0.095 and c.y > -0.26):
                poly.material_index = 1
            # 2. Glossy optical camera face on upper sensor mast (front faces -Y in unrotated GLB space)
            elif c.z > 0.56 and c.y < 0.04 and abs(c.x) < 0.09:
                poly.material_index = 3
            # 3. Bright brushed chrome hydraulic actuator rods & arm joint pins
            elif (0.37 < c.z < 0.54 and abs(c.x) < 0.065 and -0.14 < c.y < 0.12) or (abs(c.x) > 0.15 and 0.06 < c.z < 0.21 and abs(c.y) < 0.34):
                poly.material_index = 2
            # 4. Dark parkerized steel manipulator arm & claw
            elif c.z > 0.42:
                poly.material_index = 4
            # 5. Gunmetal armored hull chassis
            else:
                poly.material_index = 0


def _build_robot_hardware_details(col: Any, robot_root: Any, mats: dict[str, Any], top_pt: tuple[float, float, float]) -> list[Any]:
    """Mount real machined chrome hydraulic pistons, twin glossy optical camera lens barrels & low-profile amber beacon."""
    bx, by, bz = top_pt
    extras: list[Any] = []

    # 1. Twin machined silver chrome hydraulic piston cylinders flanking manipulator arm (facing +X)
    bm_pist = bmesh.new()
    for sy in (-1.0, 1.0):
        # Outer hydraulic barrel + gleaming chrome piston rod angled upward along boom
        m_rot = Matrix.Translation((0.14, sy * 0.095, 0.43)) @ Matrix.Rotation(math.radians(52.0), 4, "Y")
        bmesh.ops.create_cone(bm_pist, cap_ends=True, segments=16, radius1=0.015, radius2=0.015, depth=0.14, matrix=m_rot)
        m_rod = Matrix.Translation((0.23, sy * 0.095, 0.50)) @ Matrix.Rotation(math.radians(52.0), 4, "Y")
        bmesh.ops.create_cone(bm_pist, cap_ends=True, segments=16, radius1=0.0085, radius2=0.0085, depth=0.18, matrix=m_rod)
    bmesh.ops.recalc_face_normals(bm_pist, faces=list(bm_pist.faces))
    extras.append(BV.mesh_from_bm(col, "Hero_Robot_Chrome_Pistons", bm_pist, [mats["chrome_piston"]], robot_root))

    # 2. Machined optical pan-tilt camera housing + twin glossy optical glass lenses facing +X toward scorched pedestal
    bm_cam, bm_lens = bmesh.new(), bmesh.new()
    for sy, rad in ((-0.032, 0.022), (0.032, 0.017)):
        m_bar = Matrix.Translation((bx + 0.075, by + sy, bz - 0.048)) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
        bmesh.ops.create_cone(bm_cam, cap_ends=True, segments=20, radius1=rad + 0.005, radius2=rad + 0.003, depth=0.046, matrix=m_bar)
        bmesh.ops.create_uvsphere(bm_lens, u_segments=16, v_segments=12, radius=rad * 0.88, matrix=Matrix.Translation((bx + 0.096, by + sy, bz - 0.048)) @ Matrix.Diagonal((0.45, 1.0, 1.0, 1.0)))
    bmesh.ops.recalc_face_normals(bm_cam, faces=list(bm_cam.faces))
    bmesh.ops.recalc_face_normals(bm_lens, faces=list(bm_lens.faces))
    extras.append(BV.mesh_from_bm(col, "Hero_Robot_Optics_Housing", bm_cam, [mats["parkerized_steel"]], robot_root))
    extras.append(BV.mesh_from_bm(col, "Hero_Robot_Optics_Lenses", bm_lens, [mats["robot_lens"]], robot_root))

    # 3. Low-profile amber warning beacon with protective 4-post parkerized cage snugly above sensor mast
    bm_base = bmesh.new()
    bmesh.ops.create_cone(bm_base, cap_ends=True, segments=20, radius1=0.032, radius2=0.028, depth=0.016, matrix=Matrix.Translation((0.0, 0.0, 0.008)))
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        bmesh.ops.create_cone(bm_base, cap_ends=True, segments=8, radius1=0.0024, radius2=0.0024, depth=0.034, matrix=Matrix.Translation((0.024 * math.cos(ang), 0.024 * math.sin(ang), 0.029)))
    bmesh.ops.create_cone(bm_base, cap_ends=False, segments=20, radius1=0.025, radius2=0.025, depth=0.004, matrix=Matrix.Translation((0.0, 0.0, 0.046)))
    bmesh.ops.solidify(bm_base, geom=list(bm_base.faces[-20:]), thickness=0.0022)
    bmesh.ops.recalc_face_normals(bm_base, faces=list(bm_base.faces))
    beacon_base = BV.mesh_from_bm(col, "Hero_Robot_Beacon_Base", bm_base, [mats["parkerized_steel"]], robot_root, (bx, by, bz + 0.004), shadow=True)

    bm_st = bmesh.new()
    bmesh.ops.create_uvsphere(bm_st, u_segments=16, v_segments=12, radius=0.016)
    bmesh.ops.delete(bm_st, geom=[v for v in bm_st.verts if v.co.z < -0.001], context="VERTS")
    strobe = BV.mesh_from_bm(col, "Hero_Robot_Strobe_LED", bm_st, [mats["spark_amber"]], robot_root, (bx, by, bz + 0.024), shadow=False)
    extras.extend([beacon_base, strobe])
    return extras


def _assign_operator_multi_materials(op_meshes: list[Any], mats: dict[str, Any]) -> None:
    """Differentiate kneeling safe operator's olive Nomex suit vs dark helmet/gloves/boots & tactical console."""
    mat_list = [mats["nomex_olive"], mats["mannequin_body"], mats["helmet_shell"]]
    for o in op_meshes:
        if o.type != "MESH" or o.data is None:
            continue
        me = o.data
        while len(me.materials) < len(mat_list):
            me.materials.append(mat_list[len(me.materials)])
        for idx, m in enumerate(mat_list):
            me.materials[idx] = m
        for poly in me.polygons:
            z = poly.center.z
            if z > 1.00:
                poly.material_index = 2
            elif z < 0.16:
                poly.material_index = 1
            else:
                poly.material_index = 0


def build_robot_and_safe_operator(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Beat 4 Safe Standoff Payoff: 5-material tracked EOD robot facing +X toward scorched pedestal + unclipped safe operator."""
    robot_root = local_roots.get("robot") or bpy.data.objects.new("Hero_EOD_Robot_Root", None)
    if robot_root.name not in col.objects:
        col.objects.link(robot_root)
    robot_root.hide_render = robot_root.hide_viewport = False

    _, rob_meshes = BV.import_glb_meshes(col, "eod_tracked_robot.glb", "Hero_Tracked_Robot_GLB", robot_root, (0.0, 0.0, 0.0), (0.0, 0.0, 90.0), 1.18, True)
    _assign_robot_multi_materials(rob_meshes, mats)

    bpy.context.view_layer.update()
    inv_rob = robot_root.matrix_world.inverted()
    rob_verts = [inv_rob @ (o.matrix_world @ v.co) for o in rob_meshes for v in o.data.vertices]
    rob_max_z = max((p.z for p in rob_verts), default=0.86)
    hi_pts = [p for p in rob_verts if p.z > rob_max_z - 0.04]
    top_x = sum(p.x for p in hi_pts) / max(1, len(hi_pts)) if hi_pts else -0.08
    top_y = sum(p.y for p in hi_pts) / max(1, len(hi_pts)) if hi_pts else 0.0
    extra_rob_objs = _build_robot_hardware_details(col, robot_root, mats, (top_x, top_y, rob_max_z))
    beacon_base, strobe = extra_rob_objs[-2], extra_rob_objs[-1]

    for f in sorted(set([1, 1680, 1681, 1812, C.TOTAL_FRAMES] + list(range(1681, C.TOTAL_FRAMES + 1, 4)))):
        rp = C.robot_pose_at(float(f))
        bounce_z = 0.005 * abs(math.sin(rp["wheel_rad"] * 1.4)) if f >= 1681 else 0.0
        pitch_deg = 0.8 * math.sin(rp["wheel_rad"] * 1.1) if f >= 1681 else 0.0
        robot_root.location = Vector((rp["x"], rp["y"], rp["z"] + bounce_z))
        robot_root.rotation_euler = Euler((0.0, math.radians(pitch_deg), 0.0), "XYZ")
        robot_root.keyframe_insert("location", frame=f)
        robot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(robot_root, interp="CONSTANT", frames=(1680,))

    # Unclipped kneeling operator cleanly behind concrete standoff barrier + glowing green control console
    op_root, op_meshes = BV.import_glb_meshes(col, "eod_operator_kneeling.glb", "Hero_Safe_EOD_Operator", None, OPERATOR_SAFE_POS, (0.0, 0.0, 52.0), 1.08, True)
    _assign_operator_multi_materials(op_meshes, mats)
    bm_scr = bmesh.new()
    bmesh.ops.create_cube(bm_scr, size=1.0, matrix=Matrix.Diagonal((0.28, 0.20, 0.025, 1.0)))
    console_obj = BV.mesh_from_bm(col, "Hero_Operator_Control_Screen", bm_scr, [mats["console_screen"]], op_root, loc=(0.0, -0.34, 0.72), rot_deg=(38.0, 0.0, 0.0), shadow=False)

    bm_ln = bmesh.new()
    bmesh.ops.create_cube(bm_ln, size=1.0, matrix=Matrix.Diagonal((0.16, 4.2, 0.004, 1.0)))
    safe_line = BV.mesh_from_bm(col, "Env_Safe_Standoff_Line", bm_ln, [mats["hazard_yellow"]], loc=(1.15, 2.38, 0.002), rot_deg=(0.0, 0.0, 62.0), shadow=False)

    robot_objs = rob_meshes + extra_rob_objs
    for o in robot_objs + op_meshes + [console_obj]:
        SA.keyframe_visibility(o, [(1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    return {
        "robot_root": robot_root, "robot_objs": robot_objs, "rob_meshes": rob_meshes,
        "beacon_base": beacon_base, "strobe": strobe, "operator_root": op_root,
        "operator_objs": op_meshes + [console_obj], "safe_line": safe_line,
    }
