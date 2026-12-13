"""hero_landmine_dummy.py — Articulated MPFB2 Rigify Crash-Test Dummy & Detachable Test Helmet (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_landmine_dummy_rig as DRIG
import landmine_contract as C
import studio_animation as SA
import studio_rig_ik as RIK

_COM_Z = 0.88


def _set_smooth(obj: Any) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def _build_test_helmet(col: Any, mats: dict[str, Any]) -> Any:
    """Matte dark olive-charcoal ballistic MICH shell + small side fiducial tag + dangling dark chinstrap."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.118)
    for v in bm.verts:
        # Ballistic MICH profile: subtle front-back elongation + flared lower skirt
        flare = 1.0 + 0.065 * C.clamp((-0.005 - v.co.z) / 0.035, 0.0, 1.0)
        v.co = Vector((v.co.x * 0.96 * flare, v.co.y * 1.08 * flare, v.co.z))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < (-0.014 if abs(v.co.x) > 0.088 and abs(v.co.y) < 0.045 else -0.026)], context="VERTS")
    for f in bm.faces:
        c = f.calc_center_median()
        f.material_index = 1 if c.z < -0.020 else 0

    me = bpy.data.meshes.new("Dummy_TestHelmet")
    for m in (mats["helmet_ballistic"], mats["dummy_black"]):
        me.materials.append(m)
    bm.to_mesh(me); bm.free()
    helmet = bpy.data.objects.new("Dummy_TestHelmet", me); col.objects.link(helmet); _set_smooth(helmet)
    sol = helmet.modifiers.new("Helmet_Wall", type="SOLIDIFY"); sol.thickness, sol.offset = 0.009, -1.0
    bev = helmet.modifiers.new("Helmet_Bevel", type="BEVEL"); bev.width, bev.segments = 0.002, 2

    # Low-profile matte brow lip
    bm_v = bmesh.new(); segs = 16
    for i in range(segs + 1):
        a = math.radians(-42.0 + 84.0 * i / segs)
        ca, sa = math.cos(a), math.sin(a)
        bm_v.verts.new((0.114 * ca, 0.114 * sa, -0.018))
        bm_v.verts.new((0.132 * ca, 0.132 * sa, -0.023))
    bm_v.verts.ensure_lookup_table()
    for i in range(segs):
        k = i * 2; bm_v.faces.new((bm_v.verts[k], bm_v.verts[k + 1], bm_v.verts[k + 3], bm_v.verts[k + 2]))
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    me_v = bpy.data.meshes.new("Dummy_HelmetBrim"); me_v.materials.append(mats["helmet_ballistic"]); bm_v.to_mesh(me_v); bm_v.free()
    brim = bpy.data.objects.new("Dummy_HelmetBrim", me_v); brim.parent = helmet
    brim.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ"); col.objects.link(brim)
    brim.modifiers.new("Brim_Wall", type="SOLIDIFY").thickness = 0.004; _set_smooth(brim)

    # Dangling dark ballistic chinstrap webbing (left & right unbuckled straps)
    bm_s = bmesh.new()
    for side in (-1.0, 1.0):
        pts = [
            Vector((side * 0.102, -0.010, -0.014)),
            Vector((side * 0.098, -0.020, -0.044)),
            Vector((side * 0.078, -0.032, -0.076)),
            Vector((side * 0.048, -0.042, -0.102)),
        ]
        rows = []
        for pt in pts:
            rows.append((bm_s.verts.new(pt + Vector((0.0, -0.008, 0.0))), bm_s.verts.new(pt + Vector((0.0, 0.008, 0.0)))))
        for i in range(len(rows) - 1):
            bm_s.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    me_s = bpy.data.meshes.new("Dummy_HelmetChinstrap"); me_s.materials.append(mats["dummy_black"]); bm_s.to_mesh(me_s); bm_s.free()
    strap = bpy.data.objects.new("Dummy_HelmetChinstrap", me_s); strap.parent = helmet; col.objects.link(strap)
    strap.modifiers.new("Strap_Wall", type="SOLIDIFY").thickness = 0.0028; _set_smooth(strap)
    return helmet


def _set_rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul
        pb.keyframe_insert("rotation_euler", frame=f)


def _set_loc(arm: Any, bname: str, dx: float, dy: float, dz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is not None:
        pb.location = Vector((dx, dy, dz))
        pb.keyframe_insert("location", frame=f)


def _ground_profile_z(x: float, y: float = 0.0) -> float:
    dx, dy = abs(x - (C.SANDBAG_BERM_X + 0.04)), abs(y - 1.32)
    if dx < 0.42 and dy < 0.80:
        ux, uy = math.cos(0.5 * math.pi * dx / 0.42), math.cos(0.5 * math.pi * dy / 0.80)
        return 0.36 * (ux * ux) * (uy * uy)
    return 0.0


def _clamp_arm_reach(sh_w: Vector, tgt_w: Vector, max_r: float = 0.50) -> Vector:
    d = tgt_w - sh_w
    return sh_w + d.normalized() * max_r if d.length > max_r else tgt_w


def _animate_ragdoll_limbs(arm: Any, actor_root: Any, fi: int, prev_q: dict[str, Any]) -> None:
    """Visceral waist-height blast slam recoil @ f=1215 -> grounded dynamic dirt skid-roll @ f=1465."""
    ff = float(fi)
    recoil = C.smoothstep(1196.0, 1222.0, ff)
    blast_air = C.smoothstep(1228.0, 1385.0, ff)
    tumble = C.smoothstep(1340.0, 1415.0, ff) * (1.0 - 0.50 * C.smoothstep(1505.0, 1555.0, ff))
    flop = C.smoothstep(1500.0, 1550.0, ff)
    breath = math.sin(ff * 0.07) * (1.0 - recoil)
    recoil_only = recoil * (1.0 - tumble)

    _set_rot(arm, "torso", 5.0 * recoil_only + 12.0 * tumble + 6.0 * flop, 0.0, 10.0 * recoil_only - 14.0 * tumble, fi)
    _set_rot(arm, "chest", -10.0 * recoil_only + 16.0 * tumble + 10.0 * flop + 1.5 * breath, 0.0, 7.0 * recoil_only + 10.0 * tumble, fi)
    _set_rot(arm, "spine_fk.003", -5.0 * recoil_only + 10.0 * tumble + 6.0 * flop, 0.0, 0.0, fi)
    _set_rot(arm, "neck", -14.0 * recoil_only + 12.0 * tumble + 10.0 * flop, 6.0 * recoil_only, 0.0, fi)
    _set_rot(arm, "head", -16.0 * recoil_only + 14.0 * tumble + 12.0 * flop, 8.0 * recoil_only - 12.0 * tumble, 5.0 * recoil_only, fi)

    jaw = C.clamp(11.2 * recoil - 3.5 * flop, 0.0, 11.5)
    _set_rot(arm, "jaw_master", jaw, 0.0, 0.0, fi)
    for s in ("L", "R"):
        _set_loc(arm, f"lid.T.{s}.002", 0.0, 0.0, 0.0040 * recoil, fi)
        for bi in ("001", "002", "003"):
            _set_loc(arm, f"brow.T.{s}.{bi}", 0.0, 0.0, 0.0068 * recoil, fi)

    # Rounded natural shoulders (zero boxy/spiky upward clavicle hike)
    _set_rot(arm, "shoulder.L", 2.0 - 4.0 * recoil_only - 3.0 * tumble, 0.0, -4.0 * recoil_only - 4.0 * tumble, fi)
    _set_rot(arm, "shoulder.R", 2.0 - 4.0 * recoil_only - 3.0 * tumble, 0.0, 4.0 * recoil_only + 4.0 * tumble, fi)
    bpy.context.view_layer.update()
    mw = actor_root.matrix_world
    sh_l = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head
    sh_r = arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head

    w_l, w_r = math.sin((ff - 1340.0) * 0.22), math.cos((ff - 1340.0) * 0.20)
    if ff < 1196.0:
        lh_loc, rh_loc = Vector((0.28, -0.07, 0.92)), Vector((-0.28, -0.06, 0.92))
        lp_loc, rp_loc = Vector((0.44, 0.16, 1.18)), Vector((-0.44, 0.16, 1.18))
        lh_w, rh_w, lp_w, rp_w = mw @ lh_loc, mw @ rh_loc, mw @ lp_loc, mw @ rp_loc
    elif ff < 1340.0:
        u = C.smoothstep(1196.0, 1226.0, ff)
        lh_loc = Vector((0.28, -0.07, 0.92)).lerp(Vector((0.54, 0.10, 1.14 + 0.10 * blast_air)), u)
        rh_loc = Vector((-0.28, -0.06, 0.92)).lerp(Vector((-0.52, 0.14, 1.20 + 0.10 * blast_air)), u)
        lp_loc, rp_loc = Vector((0.48, 0.28, 0.94)), Vector((-0.48, 0.28, 0.98))
        lh_w, rh_w, lp_w, rp_w = mw @ lh_loc, mw @ rh_loc, mw @ lp_loc, mw @ rp_loc
    else:
        u = C.smoothstep(1340.0, 1425.0, ff)
        lh_air = mw @ Vector((0.54, 0.10, 1.24))
        rh_air = mw @ Vector((-0.52, 0.14, 1.30))
        lh_skid = sh_l + Vector((0.18 + 0.06 * w_l, 0.26 + 0.05 * w_r, -0.14 + 0.04 * w_l))
        rh_skid = sh_r + Vector((-0.14 - 0.06 * w_r, -0.28 - 0.05 * w_l, -0.16 + 0.04 * w_r))
        lh_w = _clamp_arm_reach(sh_l, lh_air.lerp(lh_skid, u).lerp(sh_l + Vector((0.22, 0.22, -0.16)), flop), 0.48)
        rh_w = _clamp_arm_reach(sh_r, rh_air.lerp(rh_skid, u).lerp(sh_r + Vector((-0.10, -0.24, -0.16)), flop), 0.48)
        lh_w.z = max(lh_w.z, _ground_profile_z(lh_w.x, lh_w.y) + 0.09)
        rh_w.z = max(rh_w.z, _ground_profile_z(rh_w.x, rh_w.y) + 0.09)
        # World-space downward/outward elbow poles (ZERO 90-deg skyward chicken-wing elbows!)
        lp_w = 0.5 * (sh_l + lh_w) + Vector((-0.14, 0.26, -0.28))
        rp_w = 0.5 * (sh_r + rh_w) + Vector((-0.14, -0.26, -0.28))
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", lh_w, lp_w, prev_quats=prev_q, frame=fi)
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", rh_w, rp_w, prev_quats=prev_q, frame=fi)

    kick_l, kick_r = math.sin((ff - 1340.0) * 0.24) * tumble, math.cos((ff - 1340.0) * 0.22) * tumble
    _set_rot(arm, "thigh_fk.R", -44.0 * recoil_only - (26.0 + 12.0 * kick_r) * tumble - 14.0 * flop, 0.0, -7.0 * recoil_only - 10.0 * tumble - 8.0 * flop, fi)
    _set_rot(arm, "thigh_fk.L", -16.0 * recoil_only - (64.0 + 14.0 * kick_l) * tumble - 22.0 * flop, 0.0, 9.0 * recoil_only + 14.0 * tumble + 12.0 * flop, fi)
    _set_rot(arm, "shin_fk.R", 56.0 * recoil_only + (38.0 + 14.0 * kick_r) * tumble + 18.0 * flop, 0.0, 0.0, fi)
    _set_rot(arm, "shin_fk.L", 44.0 * recoil_only + (74.0 - 12.0 * kick_l) * tumble + 28.0 * flop, 0.0, 0.0, fi)
    _set_rot(arm, "foot_fk.R", -12.0 * recoil_only - 12.0 * tumble + 16.0 * flop, 0.0, 0.0, fi)
    _set_rot(arm, "foot_fk.L", 14.0 * recoil_only + 14.0 * tumble + 14.0 * flop, 0.0, 0.0, fi)


def build_hero_dummy(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble MPFB2 Rigify figure + 2K olive tactical wardrobe + matte ballistic helmet for waist-height blast."""
    pivot = local_roots.get("dummy") or bpy.data.objects.new("CrashDummy_Pivot", None)
    if pivot.name not in col.objects:
        col.objects.link(pivot)
    pivot.rotation_mode = "XYZ"

    rig = DRIG.assemble_rigify_dummy(col, mats, pivot)
    arm, actor_root, body_obj, meshes = rig["armature"], rig["actor_root"], rig["body"], rig["meshes"]
    helmet = _build_test_helmet(col, mats)

    corners_local = [Vector((x, y, z)) for x in (-0.15, 0.15) for y in (-0.13, 0.13) for z in (-0.30, 0.44)]
    kfs = sorted(set(
        [1, 1180, 1190, 1196, 1200, 1204, 1210, 1215, 1222, 1230, 1245, 1270, 1300, 1335, 1370, 1395]
        + list(range(1400, C.TOTAL_FRAMES + 1, 6))
        + [1446, 1465, 1494, C.TOTAL_FRAMES]
    ))
    prev_q: dict[str, Any] = {}
    for fi in kfs:
        ff = float(fi)
        pose = C.dummy_tumble_pose(ff)
        lx, ly, lz = pose["loc"]
        pitch_r, roll_r = math.radians(float(pose["pitch_deg"])), math.radians(float(pose["roll_deg"]))
        euler = Euler((roll_r * 0.56, -pitch_r, 0.0), "XYZ")
        rot_m = euler.to_matrix()

        if ff < 1196.0:
            piv_z = _COM_Z
        else:
            u_gnd = C.smoothstep(1380.0, 1446.0, ff)
            air_z = _COM_Z + float(lz)
            min_piv_z = max(_ground_profile_z(float(lx) + (rot_m @ c).x, float(ly) + (rot_m @ c).y) + 0.03 - (rot_m @ c).z for c in corners_local)
            gnd_z = max(min_piv_z, 0.24 + float(lz))
            piv_z = C.lerp(max(min_piv_z, air_z), gnd_z, u_gnd)

        pivot.location, pivot.rotation_euler = Vector((float(lx), float(ly), piv_z)), euler
        pivot.keyframe_insert("location", frame=fi); pivot.keyframe_insert("rotation_euler", frame=fi)
        _animate_ragdoll_limbs(arm, actor_root, fi, prev_q)

        bpy.context.view_layer.update()
        head_b = arm.pose.bones.get("head")
        if head_b is not None:
            hb_h, hb_t = arm.matrix_world @ head_b.head, arm.matrix_world @ head_b.tail
            up_h = (hb_t - hb_h).normalized() if (hb_t - hb_h).length > 1e-5 else Vector((0.0, 0.0, 1.0))
            crown_w = hb_h + up_h * 0.118
        else:
            crown_w = Vector((float(lx), float(ly), 1.72))
        hx, hy, hz = pose["helmet_loc"]
        h_ground = _ground_profile_z(float(hx), float(hy)) + 0.095
        if ff < 1198.0:
            h_loc, h_rot = crown_w, Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
        elif ff <= 1236.0:
            up = C.smoothstep(1198.0, 1215.0, ff)
            u2 = C.smoothstep(1215.0, 1236.0, ff)
            h_loc = crown_w + Vector((0.26 * up + 0.22 * u2, -0.04 * up - 0.06 * u2, 0.22 * up + 0.14 * u2))
            h_rot = Euler((math.radians(34.0 * up + 38.0 * u2), math.radians(-64.0 * up - 56.0 * u2), math.radians(-68.0 + 38.0 * up + 42.0 * u2)), "XYZ")
        else:
            u_sep = C.smoothstep(1236.0, 1275.0, ff)
            pop_end = crown_w + Vector((0.48, -0.10, 0.36))
            fly_loc = Vector((float(hx), float(hy), max(h_ground, float(hz))))
            h_loc = pop_end.lerp(fly_loc, u_sep)
            rx, ry, rz = pose["helmet_rot_deg"]
            h_rot = Euler((math.radians(C.lerp(72.0, float(rx), u_sep)), math.radians(C.lerp(-120.0, float(ry), u_sep)), math.radians(C.lerp(12.0, float(rz), u_sep))), "XYZ")
        helmet.location, helmet.rotation_euler = h_loc, h_rot
        helmet.keyframe_insert("location", frame=fi); helmet.keyframe_insert("rotation_euler", frame=fi)

    SA.set_fcurve_interp((pivot, helmet), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(arm, interp="LINEAR")
    for obj in [*meshes, helmet, *helmet.children]:
        SA.keyframe_visibility(obj, [(1180, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"pivot": pivot, "dummy": body_obj, "armature": arm, "meshes": meshes, "helmet": helmet}
