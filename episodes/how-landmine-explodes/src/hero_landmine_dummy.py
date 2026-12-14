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

    # 3D matte-black rubber edge rim trim bead hugging the full MICH lower perimeter
    bm_r = bmesh.new(); n_rim, n_tube, r_t = 40, 8, 0.0068
    rim_rings = []
    for i in range(n_rim):
        a = 2.0 * math.pi * i / float(n_rim)
        ca, sa = math.cos(a), math.sin(a)
        z_c = -0.015 if (abs(ca) > 0.72 and abs(sa) < 0.42) else -0.026
        r_x, r_y = 0.117 * 0.96 * 1.06, 0.117 * 1.08 * 1.06
        ctr = Vector((r_x * ca, r_y * sa, z_c))
        rad_dir = Vector((ca, sa, 0.0)).normalized()
        up_dir = Vector((0.0, 0.0, 1.0))
        rim_rings.append([bm_r.verts.new(ctr + rad_dir * (r_t * math.cos(2 * math.pi * j / n_tube)) + up_dir * (r_t * math.sin(2 * math.pi * j / n_tube))) for j in range(n_tube)])
    for i in range(n_rim):
        r0, r1 = rim_rings[i], rim_rings[(i + 1) % n_rim]
        for j in range(n_tube):
            jn = (j + 1) % n_tube; bm_r.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    # 4 ballistic side bolts + low-profile brow NVG shroud plate
    for bx, by, bz in ((-0.106, -0.042, 0.022), (0.106, -0.042, 0.022), (-0.100, 0.068, 0.018), (0.100, 0.068, 0.018)):
        bmesh.ops.create_icosphere(bm_r, subdivisions=1, radius=0.0065, matrix=Matrix.Translation((bx, by, bz)))
    bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((0.0, -0.124, 0.036)) @ Matrix.Diagonal((0.042, 0.014, 0.046, 1.0)))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    me_r = bpy.data.meshes.new("Dummy_HelmetRimTrim"); me_r.materials.append(mats["dummy_black"]); bm_r.to_mesh(me_r); bm_r.free()
    rim = bpy.data.objects.new("Dummy_HelmetRimTrim", me_r); rim.parent = helmet; col.objects.link(rim); _set_smooth(rim)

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

    # Clearly visible dangling ballistic chinstrap + side buckle draping onto foreground dirt @ f=1434 & trailing @ f=1215
    bm_s = bmesh.new()
    strap_paths = (
        [Vector((-0.108, 0.015, -0.022)), Vector((-0.118, 0.068, -0.044)), Vector((-0.098, 0.128, -0.062)), Vector((-0.042, 0.172, -0.072)), Vector((0.018, 0.178, -0.074))],
        [Vector((0.108, 0.015, -0.022)), Vector((0.112, 0.074, -0.042)), Vector((0.088, 0.134, -0.060)), Vector((0.036, 0.168, -0.070)), Vector((0.018, 0.178, -0.074))],
    )
    for pts in strap_paths:
        rows = [(bm_s.verts.new(pt + Vector((0.0, 0.0, -0.008))), bm_s.verts.new(pt + Vector((0.0, 0.0, 0.008)))) for pt in pts]
        for i in range(len(rows) - 1):
            bm_s.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.018, 0.178, -0.074)) @ Matrix.Diagonal((0.028, 0.018, 0.014, 1.0)))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    me_s = bpy.data.meshes.new("Dummy_HelmetChinstrap"); me_s.materials.append(mats["dummy_black"]); bm_s.to_mesh(me_s); bm_s.free()
    strap = bpy.data.objects.new("Dummy_HelmetChinstrap", me_s); strap.parent = helmet; col.objects.link(strap)
    strap.modifiers.new("Strap_Wall", type="SOLIDIFY").thickness = 0.0032; _set_smooth(strap)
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


def _pose_natural_fingers(arm: Any, recoil: float, gnd: float, fi: int) -> None:
    """Natural asymmetrical finger curl across all 5 digits (eliminates stiff splayed mannequin hands!)."""
    mul = 1.0 + 0.25 * recoil * (1.0 - gnd)
    specs = (("f_index", 22.0, 28.0, 18.0), ("f_middle", 28.0, 34.0, 22.0), ("f_ring", 34.0, 40.0, 26.0), ("f_pinky", 38.0, 44.0, 28.0))
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        asym = 1.0 if side == "L" else 0.88
        for fbase, c1, c2, c3 in specs:
            _set_rot(arm, f"{fbase}.01.{side}", c1 * mul * asym, 0.0, -3.0 * sgn, fi)
            _set_rot(arm, f"{fbase}.02.{side}", c2 * mul * asym, 0.0, 0.0, fi)
            _set_rot(arm, f"{fbase}.03.{side}", c3 * mul * asym, 0.0, 0.0, fi)
        _set_rot(arm, f"thumb.01.{side}", 16.0 * mul, 8.0 * sgn, -14.0 * sgn, fi)
        _set_rot(arm, f"thumb.02.{side}", 20.0 * mul, 0.0, 0.0, fi)
        _set_rot(arm, f"thumb.03.{side}", 18.0 * mul, 0.0, 0.0, fi)


def _ground_profile_z(x: float, y: float = 0.0) -> float:
    dx, dy = abs(x - (C.SANDBAG_BERM_X + 0.04)), abs(y - 2.38)
    if dx < 0.42 and dy < 0.80:
        ux, uy = math.cos(0.5 * math.pi * dx / 0.42), math.cos(0.5 * math.pi * dy / 0.80)
        return 0.36 * (ux * ux) * (uy * uy)
    return 0.0


def _clamp_arm_reach(sh_w: Vector, tgt_w: Vector, max_r: float = 0.50) -> Vector:
    d = tgt_w - sh_w
    return sh_w + d.normalized() * max_r if d.length > max_r else tgt_w


def _animate_ragdoll_limbs(arm: Any, actor_root: Any, fi: int, prev_q: dict[str, Any]) -> None:
    """Visceral waist-height blast slam recoil @ f=1215 -> blazing real-time dirt impact @ f=1414..1434."""
    ff = float(fi)
    recoil = C.smoothstep(1196.0, 1222.0, ff)
    blast_air = C.smoothstep(1228.0, 1385.0, ff)
    tumble = C.smoothstep(1340.0, 1404.0, ff) * (1.0 - C.smoothstep(1408.0, 1420.0, ff))
    gnd = C.smoothstep(1396.0, 1418.0, ff)
    flop = C.smoothstep(1422.0, 1444.0, ff)
    breath = math.sin(ff * 0.07) * (1.0 - recoil)
    recoil_only = recoil * (1.0 - C.smoothstep(1340.0, 1404.0, ff))

    _set_rot(arm, "torso", 5.0 * recoil_only + 10.0 * tumble + 2.5 * gnd, 0.0, 10.0 * recoil_only - 8.0 * tumble - 4.0 * gnd, fi)
    _set_rot(arm, "chest", -10.0 * recoil_only + 12.0 * tumble + 3.0 * gnd + 1.5 * breath, 0.0, 7.0 * recoil_only + 6.0 * tumble + 3.0 * gnd, fi)
    _set_rot(arm, "spine_fk.003", -5.0 * recoil_only + 6.0 * tumble + 2.0 * gnd, 0.0, 0.0, fi)
    _set_rot(arm, "neck", -14.0 * recoil_only + 8.0 * tumble + 5.0 * gnd, 6.0 * recoil_only - 8.0 * gnd, 0.0, fi)
    _set_rot(arm, "head", -16.0 * recoil_only + 10.0 * tumble + 7.0 * gnd, 8.0 * recoil_only - 14.0 * gnd, 5.0 * recoil_only, fi)

    jaw = C.clamp(10.5 * recoil - 5.5 * gnd - 2.0 * flop, 0.0, 11.0)
    _set_rot(arm, "jaw_master", jaw, 0.0, 0.0, fi)
    for s in ("L", "R"):
        _set_loc(arm, f"lid.T.{s}.002", 0.0, 0.0, 0.0040 * recoil * (1.0 - 0.5 * gnd), fi)
        for bi in ("001", "002", "003"):
            _set_loc(arm, f"brow.T.{s}.{bi}", 0.0, 0.0, 0.0068 * recoil * (1.0 - 0.5 * gnd), fi)

    _set_rot(arm, "shoulder.L", 2.0 - 4.0 * recoil_only - 1.5 * gnd, 0.0, -4.0 * recoil_only + 2.0 * gnd, fi)
    _set_rot(arm, "shoulder.R", 2.0 - 4.0 * recoil_only - 1.5 * gnd, 0.0, 4.0 * recoil_only - 2.0 * gnd, fi)
    bpy.context.view_layer.update()
    mw = actor_root.matrix_world
    sh_l = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head
    sh_r = arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head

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
        u = C.smoothstep(1340.0, 1416.0, ff)
        lh_air, rh_air = mw @ Vector((0.54, 0.10, 1.24)), mw @ Vector((-0.52, 0.14, 1.30))
        # Supine yaw=-68deg puts L shoulder on near (-Y) side & R shoulder on far (+Y) side -> splay naturally outward!
        lh_gnd = Vector((sh_l.x - 0.26, sh_l.y - 0.22, 0.095))
        rh_gnd = Vector((sh_r.x - 0.22, sh_r.y + 0.26, 0.115))
        lh_w = _clamp_arm_reach(sh_l, lh_air.lerp(lh_gnd, u), 0.46)
        rh_w = _clamp_arm_reach(sh_r, rh_air.lerp(rh_gnd, u), 0.46)
        lh_w.z = max(lh_w.z, _ground_profile_z(lh_w.x, lh_w.y) + 0.092)
        rh_w.z = max(rh_w.z, _ground_profile_z(rh_w.x, rh_w.y) + 0.112)
        lp_w = 0.5 * (sh_l + lh_w) + Vector((-0.06, -0.22, 0.03))
        rp_w = 0.5 * (sh_r + rh_w) + Vector((-0.06, +0.24, 0.02))
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", lh_w, lp_w, prev_quats=prev_q, frame=fi)
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", rh_w, rp_w, prev_quats=prev_q, frame=fi)
    _pose_natural_fingers(arm, recoil, gnd, fi)

    # Grounded asymmetric supine sprawl @ f>=1418 (gnd=0 @ f<=1396): right leg flat on dirt, left knee splayed outward & boot planted
    _set_rot(arm, "thigh_fk.R", -44.0 * recoil_only - 22.0 * tumble - 6.0 * gnd, -14.0 * gnd, -7.0 * recoil_only - 18.0 * gnd, fi)
    _set_rot(arm, "thigh_fk.L", -16.0 * recoil_only - 42.0 * tumble - 37.0 * gnd,   3.0 * gnd,  9.0 * recoil_only +  4.0 * gnd, fi)
    _set_rot(arm, "shin_fk.R",  56.0 * recoil_only + 34.0 * tumble + 10.0 * gnd, 0.0,  4.0 * gnd, fi)
    _set_rot(arm, "shin_fk.L",  44.0 * recoil_only + 54.0 * tumble + 58.0 * gnd, 0.0, -6.0 * gnd, fi)
    _set_rot(arm, "foot_fk.R", -12.0 * recoil_only + 18.0 * gnd, 0.0, -16.0 * gnd, fi)
    _set_rot(arm, "foot_fk.L",  14.0 * recoil_only + 10.0 * gnd, 0.0,  10.0 * gnd, fi)


def build_hero_dummy(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble MPFB2 Rigify soldier + 2K olive/coyote fatigues & chest rig + grounded ballistic helmet."""
    pivot = local_roots.get("dummy") or bpy.data.objects.new("CrashDummy_Pivot", None)
    if pivot.name not in col.objects:
        col.objects.link(pivot)
    pivot.rotation_mode = "XYZ"

    rig = DRIG.assemble_rigify_dummy(col, mats, pivot)
    arm, actor_root, body_obj, meshes = rig["armature"], rig["actor_root"], rig["body"], rig["meshes"]
    helmet = _build_test_helmet(col, mats)

    kfs = sorted(set(
        [1, 1180, 1190, 1196, 1200, 1204, 1210, 1215, 1222, 1230, 1245, 1270, 1300, 1335, 1370, 1392]
        + list(range(1393, C.TOTAL_FRAMES + 1, 2))
        + [1414, 1418, 1426, 1428, 1434, C.TOTAL_FRAMES]
    ))
    prev_q: dict[str, Any] = {}
    for fi in kfs:
        ff = float(fi)
        pose = C.dummy_tumble_pose(ff)
        lx, ly, lz = pose["loc"]
        pitch_r, roll_r = math.radians(float(pose["pitch_deg"])), math.radians(float(pose["roll_deg"]))
        euler = Euler((roll_r * 0.56, -pitch_r, 0.0), "XYZ")

        if ff < 1196.0:
            piv_z = _COM_Z
        else:
            u_gnd = C.smoothstep(1385.0, 1418.0, ff)
            gnd_off = C.lerp(0.252, 0.218, C.smoothstep(1393.0, 1418.0, ff))
            air_z = _COM_Z + float(lz)
            gnd_z = _ground_profile_z(float(lx), float(ly)) + gnd_off + float(lz)
            piv_z = C.lerp(air_z, gnd_z, u_gnd)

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
        h_ground = _ground_profile_z(float(hx), float(hy)) + 0.056
        if ff < 1198.0:
            h_loc, h_rot = crown_w, Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
        elif ff <= 1236.0:
            # Pop helmet cleanly upward & inward (center NDC X ~ +0.62, outer right rim <= +0.72 << 0.78!)
            up = C.smoothstep(1198.0, 1215.0, ff)
            u2 = C.smoothstep(1215.0, 1236.0, ff)
            h_loc = crown_w + Vector((-0.20 * up + 0.42 * u2, -0.06 * up - 0.08 * u2, 0.24 * up + 0.14 * u2))
            h_rot = Euler((math.radians(32.0 * up + 38.0 * u2), math.radians(-58.0 * up - 56.0 * u2), math.radians(-68.0 + 36.0 * up + 42.0 * u2)), "XYZ")
        else:
            u_sep = C.smoothstep(1236.0, 1275.0, ff)
            pop_end = crown_w + Vector((0.22, -0.14, 0.38))
            fly_loc = Vector((float(hx), float(hy), max(h_ground, float(hz))))
            h_loc = pop_end.lerp(fly_loc, u_sep)
            rx, ry, rz = pose["helmet_rot_deg"]
            h_rot = Euler((math.radians(C.lerp(70.0, float(rx), u_sep)), math.radians(C.lerp(-114.0, float(ry), u_sep)), math.radians(C.lerp(10.0, float(rz), u_sep))), "XYZ")
        helmet.location, helmet.rotation_euler = h_loc, h_rot
        helmet.keyframe_insert("location", frame=fi); helmet.keyframe_insert("rotation_euler", frame=fi)

    SA.set_fcurve_interp((pivot, helmet), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(arm, interp="LINEAR")
    for obj in [*meshes, helmet, *helmet.children]:
        SA.keyframe_visibility(obj, [(1180, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"pivot": pivot, "dummy": body_obj, "armature": arm, "meshes": meshes, "helmet": helmet}
