"""p18_hero_acting.py — S3-18 Hero Rig, Table-Rest 1B, Flinch 1C, Deadpan Can #12 Grip 6B & 160W Catchlight (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc, p18_contract as C, p18_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_STAND_LEG_L, _STAND_LEG_R = (-4.0, 0.0, 2.5, 8.0, -4.0), (-4.0, 0.0, -2.5, 8.0, -4.0)
_LEAN_LEG_L, _LEAN_LEG_R = (-6.5, 0.0, 3.0, 12.5, -6.0), (-6.5, 0.0, -3.0, 12.5, -6.0)
_FLINCH_LEG_L, _FLINCH_LEG_R = (-11.5, 0.0, 4.5, 21.0, -9.5), (-10.5, 0.0, -4.5, 19.5, -9.0)
_CAN_BASE_6B = Vector((-0.044, 1.052, 1.355))

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/how-many-soda-cans-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
        if p.is_file(): return p
    return _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend"

def _ensure_bones_disconnected(rig: Any) -> int:
    if not any(b.use_connect for b in rig.data.bones): return 0
    vl = bpy.context.view_layer; prev = vl.objects.active
    if prev and getattr(prev, "mode", "OBJECT") != "OBJECT": bpy.ops.object.mode_set(mode="OBJECT")
    rig.hide_viewport = False; rig.hide_set(False)
    for o in vl.objects: o.select_set(False)
    rig.select_set(True); vl.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    cnt = sum(1 for eb in rig.data.edit_bones if eb.use_connect and not setattr(eb, "use_connect", False))
    bpy.ops.object.mode_set(mode="OBJECT")
    if prev is not None: vl.objects.active = prev
    return cnt

def _configure_eye_catchlight(scene: Any, col: Any, rig: Any, tgt_eyes: tuple[float, float, float], eyes: Any, tear_m: list[Any], eye_catchlight: Any, eyes_only_col: Any, tf: int) -> tuple[Vector, list[str], Any]:
    """Link eyes + tear menisci to LL_P18_EyesOnly & track 95W 10:30 off-axis pinpoint catchlight across 1B, 1C, 6B."""
    if isinstance(eyes_only_col, str): ll_col = bpy.data.collections.get(eyes_only_col) or bpy.data.collections.new(eyes_only_col)
    elif eyes_only_col is not None: ll_col = eyes_only_col
    else: ll_col = bpy.data.collections.get("LL_P18_EyesOnly") or bpy.data.collections.new("LL_P18_EyesOnly")
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P18_EyeCatchlight") or bpy.data.objects.get("Light_P18_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P18_EyeCatchlight", bpy.data.lights.new("L_P18_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 95.0, (0.99, 0.99, 1.00), "SQUARE", 0.032
    if hasattr(ld, "spread"): ld.spread = math.radians(48.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    track_fs = (1, 85, 130, 168, 204, 248, 288, 1255, 1262, 1299, 1322, 1350, 1368, 1410, tf)
    eye_mid_ref, up_w = Vector(tgt_eyes), Vector((0.0, 0.0, 1.0))
    for fr in track_fs:
        if scene is not None: scene.frame_set(int(fr))
        bpy.context.view_layer.update()
        if el and er:
            el_h, er_h = rig.matrix_world @ el.head, rig.matrix_world @ er.head; em = (el_h + er_h) * 0.5
            e_fwd = (((rig.matrix_world @ el.tail) - el_h).normalized() + ((rig.matrix_world @ er.tail) - er_h).normalized()).normalized()
        else: em, e_fwd = Vector(tgt_eyes), Vector((0.0, -1.0, 0.0))
        if fr == 1255: eye_mid_ref = em.copy()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_fwd = -v_cam
        cam_r = cam_fwd.cross(up_w); cam_r = cam_r.normalized() if cam_r.length > 1e-5 else Vector((1.0, 0.0, 0.0))
        cam_u = cam_r.cross(cam_fwd).normalized()
        # Camera-referenced 10:30 cornea dome normal guarantees crisp matching upper-left iris catchlights on BOTH eyes
        u_off, r_off, l_dist = (0.175, 0.125, 0.64) if fr >= 1255 else (0.16, 0.14, 0.56)
        n_1030 = (v_cam + u_off * cam_u - r_off * cam_r).normalized(); l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        if fr < 1255 and (l_dir.dot(e_fwd) < 0.25 or l_dir.z < 0.12): l_dir = (v_cam * 0.65 + e_fwd * 0.35 + 0.34 * cam_u - 0.26 * cam_r).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * l_dist, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(288, 432, 1254))
    return eye_mid_ref, linked, l_eye

def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn; pb.keyframe_insert("rotation_quaternion", frame=int(f))

def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    _set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq)

def _orient_wrist_frame(rig: Any, s: str, des_fwd: Vector, des_palm: Vector) -> None:
    pb_w, pb_f3, pb_th = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"finger3-1.{s}"), rig.pose.bones.get(f"finger1-1.{s}")
    if pb_w is None or pb_f3 is None or pb_th is None: return
    mw, d1 = rig.matrix_world, des_fwd.normalized(); dp = des_palm - d1 * des_palm.dot(d1)
    if dp.length < 1e-5: return
    dp.normalize(); d3 = dp if s == "L" else -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
    def _delta() -> Quaternion:
        w0 = mw @ pb_w.head; c1 = ((mw @ pb_f3.head) - w0).normalized(); vt = (mw @ pb_th.head) - w0
        c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
        return (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
    q_d = _delta()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"; pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.55, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update(); q_d = _delta()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized(); bpy.context.view_layer.update()

def _solve_arm_ik_world(rig: Any, side: str, tgt_w: tuple[float, float, float], pole_w: tuple[float, float, float], f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float], hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None) -> None:
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, f, pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, Vector(tgt_w), Vector(pole_w), twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    if hframe is not None: _orient_wrist_frame(rig, s, Vector(hframe[0]), Vector(hframe[1]))
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)

def _apply_table_rest_fingers(rig: Any, side: str, f: int) -> None:
    """Rest all 5 digits naturally flat onto wooden tabletop Z_TABLE_TOP=0.900 (zero hovering claws or wood clip)."""
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    z_tgt = float(C.Z_TABLE_TOP) + 0.0175
    for idx, sp, rat in ((1, -14.0, (0.30, 0.35, 0.35)), (2, 5.0, (0.35, 0.40, 0.25)), (3, 1.5, (0.35, 0.40, 0.25)), (4, -2.5, (0.35, 0.40, 0.25)), (5, -6.0, (0.35, 0.40, 0.25))):
        pbs = [rig.pose.bones.get(f"finger{idx}-{seg}.{s}") for seg in (1, 2, 3)]
        if any(pb is None for pb in pbs): continue
        def _eval_z(tot_deg: float) -> float:
            for seg, (pb, r) in enumerate(zip(pbs, rat), start=1):
                pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(tot_deg * r), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ")
            bpy.context.view_layer.update(); return float((rig.matrix_world @ pbs[2].tail).z) - z_tgt
        lo, hi = -38.0, 48.0; d_lo, d_hi = _eval_z(lo), _eval_z(hi); best = lo if abs(d_lo) < abs(d_hi) else hi
        if d_lo * d_hi <= 0.0:
            for _ in range(9):
                mid = 0.5 * (lo + hi); d_mid = _eval_z(mid); best = mid
                if (d_lo > 0.0 and d_mid > 0.0) or (d_lo < 0.0 and d_mid < 0.0): lo, d_lo = mid, d_mid
                else: hi, d_hi = mid, d_mid
        _eval_z(best)
        for pb in pbs: pb.keyframe_insert("rotation_euler", frame=int(f))

def _apply_can_grip_fingers(rig: Any, can_center: Vector, f: int) -> None:
    """Wrap all 5 right-hand digits FLUSH around sealed Can #12 cylinder (R=33.0mm -> target R+2.2mm, 0mm visual gap)."""
    r_tgt = float(C.CAN_RAD) + 0.0022
    for idx, sp_deg, ratios in ((1, -16.0, (0.34, 0.36, 0.30)), (2, 4.5, (0.36, 0.38, 0.26)), (3, 1.0, (0.38, 0.38, 0.24)), (4, -2.5, (0.38, 0.38, 0.24)), (5, -6.0, (0.36, 0.36, 0.28))):
        pbs = [rig.pose.bones.get(f"finger{idx}-{seg}.R") for seg in (1, 2, 3)]
        if any(pb is None for pb in pbs): continue
        def _set_curl(tot_deg: float) -> float:
            for seg, (pb, rat) in enumerate(zip(pbs, ratios), start=1):
                pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(tot_deg * rat), 0.0, math.radians(-sp_deg if seg == 1 else 0.0)), "XYZ")
            bpy.context.view_layer.update(); tip = rig.matrix_world @ pbs[2].tail
            return math.hypot(tip.x - can_center.x, tip.y - can_center.y) - r_tgt
        lo, hi = 15.0, 175.0; d_lo, d_hi = _set_curl(lo), _set_curl(hi); best = lo if abs(d_lo) < abs(d_hi) else hi
        if d_lo * d_hi <= 0.0:
            for _ in range(11):
                mid = 0.5 * (lo + hi); d_mid = _set_curl(mid); best = mid
                if (d_lo > 0.0 and d_mid > 0.0) or (d_lo < 0.0 and d_mid < 0.0): lo, d_lo = mid, d_mid
                else: hi, d_hi = mid, d_mid
        _set_curl(best)
        for pb in pbs: pb.keyframe_insert("rotation_euler", frame=int(f))

def _prepare_beat6b_can12(col: Any, can12_hero: Any, tf: int) -> tuple[Any, Vector]:
    """Hide table Can #12 at f1255 and create dedicated Beat 6B held copy (or fallback 12oz aluminum can)."""
    f_on = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0])
    src = can12_hero or next((o for o in bpy.data.objects if any(k in o.name.lower() for k in ("can_12", "can12", "soda_can_12")) and "held" not in o.name.lower()), None)
    if src is not None:
        for ob in [src, *list(src.children_recursive)]:
            for attr in ("hide_viewport", "hide_render"):
                setattr(ob, attr, False); ob.keyframe_insert(attr, frame=f_on - 1); setattr(ob, attr, True); ob.keyframe_insert(attr, frame=f_on); ob.keyframe_insert(attr, frame=tf)
            SA.set_fcurve_interp(ob, "CONSTANT")
        pts = [o.matrix_world @ Vector(c) for o in [src, *list(src.children_recursive)] if o.type == "MESH" for c in o.bound_box]
        loc_off = ((sum(pts, Vector()) / len(pts)) - src.matrix_world.translation) if pts else Vector((0.0, 0.0, C.CAN_HEIGHT * 0.5))
        rc = src.copy(); rc.name = "P18_Can12_Held_6B"; rc.animation_data_clear(); rc.parent = None
        if getattr(rc, "rigid_body", None): rc.rigid_body.enabled = False
        if rc.type == "MESH" and rc.data and len(rc.data.materials):
            rc.data = rc.data.copy(); lm = rc.data.materials[0].copy(); lm.name = "P18_Can12_Held_Lacquer_6B"; rc.data.materials[0] = lm
            if lm.use_nodes and lm.node_tree and (bs := next((n for n in lm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
                for sn, v0, v1 in (("Coat Weight", 0.95, 1.0), ("Coat Roughness", 0.04, 0.015)):
                    if (s := bs.inputs.get(sn)) is not None: (setattr(s.links[0].from_node.inputs["To Min"], "default_value", v0), setattr(s.links[0].from_node.inputs["To Max"], "default_value", v1)) if (s.is_linked and s.links[0].from_node.type == "MAP_RANGE") else setattr(s, "default_value", v0)
                if (ni := bs.inputs.get("Normal")) and ni.is_linked and ni.links[0].from_node.type == "BUMP": ni.links[0].from_node.inputs["Strength"].default_value, ni.links[0].from_node.inputs["Distance"].default_value = 0.35, 0.00095
        col.objects.link(rc); copies = [rc]
        for ch in src.children_recursive:
            cc = ch.copy(); cc.name = f"P18_Can12_Held_{ch.name}"; cc.animation_data_clear(); cc.parent = rc; cc.matrix_parent_inverse = Matrix.Identity(4); col.objects.link(cc); copies.append(cc)
            if cc.type == "MESH" and cc.data and len(cc.data.materials) and "condens" in cc.name.lower():
                cc.data = cc.data.copy(); dm = cc.data.materials[0].copy(); dm.name = "P18_Condensation_Water_6B"; cc.data.materials[0] = dm
                if dm.use_nodes and dm.node_tree and (dbs := next((n for n in dm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
                    for k, v in (("Coat Weight", 0.95), ("Coat Roughness", 0.04), ("Specular IOR Level", 0.85), ("Roughness", 0.015)):
                        if k in dbs.inputs: dbs.inputs[k].default_value = v
        for ob in copies: SA.keyframe_visibility(ob, [(f_on, tf)], total_frames=tf)
        return rc, loc_off
    mesh = bpy.data.meshes.new("P18_Can12_Held_6B"); m_red = bpy.data.materials.get("Mat_P18_Can12_Fallback") or bpy.data.materials.new("Mat_P18_Can12_Fallback")
    m_red.use_nodes = True; bsdf = m_red.node_tree.nodes.get("Principled BSDF")
    if bsdf: bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.48, 0.025, 0.022, 1.0), 0.90, 0.22
    mesh.materials.append(m_red); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=C.CAN_RAD, radius2=C.CAN_RAD, depth=C.CAN_HEIGHT)
    for f in bm.faces: f.smooth = True
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); ob = bpy.data.objects.new("P18_Can12_Held_6B", mesh); col.objects.link(ob)
    SA.keyframe_visibility(ob, [(f_on, tf)], total_frames=tf); return ob, Vector((0.0, 0.0, 0.0))

def _apply_side_hang_fingers(rig: Any, side: str, f: int) -> None:
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    for idx, tot, sp in ((1, 8.0, -8.0), (2, 11.0, 2.0), (3, 14.0, 0.5), (4, 17.0, -1.0), (5, 20.0, -2.5)):
        for seg, rat in ((1, 0.32), (2, 0.40), (3, 0.28)):
            if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.{s}")) is not None: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(tot * rat), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))

def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> None:
    rig.location = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0))); rig.keyframe_insert("location", frame=int(f))
    for side, leg in (("L", kw.get("leg_l", _STAND_LEG_L)), ("R", kw.get("leg_r", _STAND_LEG_R))):
        _set_q(rig, f"upperleg01.{side}", leg[0], leg[1], leg[2], f, pq); _set_q(rig, f"lowerleg01.{side}", leg[3], 0.0, 0.0, f, pq); _set_q(rig, f"foot.{side}", leg[4], 0.0, 0.0, f, pq)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0)); br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(10.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8)), kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): _set_q(rig, bn, rx, ry, rz, f, pq)
    for bn, ez in (("eye.L", ey - ec), ("eye.R", ey + ec)): _set_q(rig, bn, max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ez)), f, pq)
    for side, hkey in (("l", kw.get("hand_l", "relaxed")), ("r", kw.get("hand_r", "relaxed"))):
        if hkey not in ("table_rest", "can_grip", "side_hang"): mc.apply_hand_gesture(rig, side, hkey, frame=int(f))
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3])
    for side, hkey in (("L", kw.get("hand_l", "relaxed")), ("R", kw.get("hand_r", "relaxed"))):
        if hkey == "table_rest": _apply_table_rest_fingers(rig, side, f)
        elif hkey == "can_grip": _apply_can_grip_fingers(rig, Vector(kw["can_center"]), f)
        elif hkey == "side_hang": _apply_side_hang_fingers(rig, side, f)
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)

def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float] | None = None, pl: tuple[float, float, float] | None = None) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav; hl = (fl, pl) if (fl and pl) else None
    hr = ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])) if (fl and pl) else None
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), hl), ((-x, y, z), (-px, py, pz), (cx, cy, cz), hr))

def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any], hold: int = 0) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    cl = ({**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)})
    res = [(f_pk - 3, facs, kw), (f_pk, cl[0], cl[1])]
    if hold > 0: res.append((f_pk + hold, cl[0], cl[1]))
    res.append((f_pk + hold + 5, facs, kw)); return res

def _can_arm_r(c_pos: Vector) -> tuple[Any, ...]:
    return ((c_pos.x - 0.066, c_pos.y + 0.032, c_pos.z - 0.010), (-0.285, 1.250, 1.015), (1.0, -6.5, 1.5), ((0.84, -0.44, 0.30), (0.48, 0.87, 0.04)))

def _build_timeline_beats(z_ground: float) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf = int(C.TOTAL_FRAMES)
    # Beat 1B: Wrists elevated cleanly above Z_TABLE_TOP=0.900 (0mm wood clip on palms/fingers/cuffs) + living lean/scan/recoil
    a_tbl_l0, a_tbl_r0 = ((0.264, 0.964, 0.976), (0.37, 1.18, 1.18), (1.4, -6.4, 3.0), ((-0.10, -0.992, -0.075), (0.0, 0.075, -0.997))), ((-0.272, 0.986, 0.982), (-0.37, 1.21, 1.20), (1.2, 6.0, -2.6), ((0.10, -0.992, -0.075), (0.0, 0.075, -0.997)))
    a_tbl_l1, a_tbl_r1 = ((0.218, 0.896, 0.973), (0.32, 1.11, 1.16), (3.6, -8.2, 5.4), ((-0.10, -0.992, -0.075), (0.0, 0.075, -0.997))), ((-0.232, 0.922, 0.973), (-0.33, 1.13, 1.16), (3.2, 7.8, -5.0), ((0.10, -0.992, -0.075), (0.0, 0.075, -0.997)))
    a_tbl = _ap(0.248, 0.948, 0.974, 0.35, 1.16, 1.16, (2.0, -7.2, 3.8), (-0.10, -0.992, -0.075), (0.0, 0.075, -0.997))
    a_tbl_rec = _ap(0.278, 0.990, 1.048, 0.37, 1.19, 1.20, (3.6, -4.8, 2.0), (-0.08, -0.994, 0.070), (0.0, -0.070, -0.9975))
    a_side_l = ((0.242, 1.285, 0.855), (0.255, 1.395, 1.065), (1.0, 7.2, -1.5), ((0.06, -0.15, -0.985), (-0.97, -0.20, -0.10)))
    f_curious = {"FACS_Smirk_Cheeky": 0.36, "FACS_BrowUp_Outer": 0.22, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_confid = {"FACS_Smirk_Cheeky": 0.52, "FACS_BrowUp_Outer": 0.34, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_alert = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_BrowUp_Inner": 0.44, "FACS_BrowUp_Outer": 0.34, "FACS_JawOpen_Gasp": 0.30, "FACS_NostrilFlare": 0.28, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shock6b = {"FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.40, "FACS_BrowUp_Outer": 0.26, "FACS_JawOpen_Gasp": 0.28, "FACS_NostrilFlare": 0.28, "FACS_NeckTension": 0.30, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_disb6b = {"FACS_Smile_Big": 0.14, "FACS_Smirk_Cheeky": 0.24, "FACS_BrowFurrow": 0.14, "FACS_Blink_Both": 0.0, "FACS_LipPress": 0.06, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_amused6b = {"FACS_Smile_Big": 0.34, "FACS_Smirk_Cheeky": 0.30, "FACS_BrowUp_Outer": 0.10, "FACS_BrowUp_Inner": 0.0, "FACS_Blink_Both": 0.0, "FACS_LipPress": 0.0, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_drip6b = {"FACS_NoseScrunch": 0.20, "FACS_Smile_Big": 0.22, "FACS_Smirk_Cheeky": 0.28, "FACS_BrowFurrow": 0.10, "FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_deadpan6b = {"FACS_Smile_Big": 0.30, "FACS_Smirk_Cheeky": 0.34, "FACS_BrowUp_Outer": 0.12, "FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    p_1b = dict(spine=(5.8, -1.8, 5.4), neck=(-1.4, 0.8, 2.4), head=(-2.8, -3.4, 8.2), jaw=0.0, eye_p=5.2, eye_yaw=4.8, lid=(-1.2, 0.0), arm_l=a_tbl_l0, arm_r=a_tbl_r0, hand_l="table_rest", hand_r="table_rest", leg_l=_STAND_LEG_L, leg_r=_STAND_LEG_R, root_off=(-0.022, -0.072, z_ground))
    p_1c_park = dict(spine=(0.0, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0), jaw=0.0, eye_p=0.0, eye_yaw=0.0, lid=(0.0, 0.0), arm_l=a_side_l, arm_r=a_tbl[1], hand_l="side_hang", hand_r="relaxed", leg_l=_STAND_LEG_L, leg_r=_STAND_LEG_R, root_off=(0.0, 2.40, z_ground))
    def _p6b(c_off: tuple[float, float, float], can_rot_deg: tuple[float, float, float] = (5.0, -6.0, 18.0), **ov: Any) -> dict[str, Any]:
        cp = _CAN_BASE_6B + Vector(c_off)
        d = dict(spine=(0.6, 0.2, 2.8), neck=(0.8, 0.4, 2.0), head=(2.4, 2.2, 4.0), jaw=0.0, eye_p=1.8, eye_yaw=-4.2, eye_conv=4.4, lid=(-1.0, 0.0), arm_l=a_side_l, arm_r=_can_arm_r(cp), hand_l="side_hang", hand_r="can_grip", can_center=tuple(cp), can_rot_deg=can_rot_deg, leg_l=_STAND_LEG_L, leg_r=_STAND_LEG_R, root_off=(0.0, 0.0, 0.0))
        d.update(ov); return d
    p_6b_blink_base = _p6b((-0.004, 0.006, -0.006), spine=(0.0, -0.1, 2.2), neck=(0.6, 0.3, 1.8), head=(2.0, 1.8, 3.2), jaw=0.6, eye_p=1.8, eye_yaw=-3.2, lid=(-1.0, 0.0), breath=-0.10)
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_curious, {**p_1b, "breath": -0.35}), (85, f_curious, {**p_1b, "breath": -0.55}),
        (148, f_confid, {**p_1b, "spine": (16.4, 2.6, -5.6), "neck": (-4.6, -1.2, -3.2), "head": (1.4, 4.6, -8.4), "eye_p": 7.6, "eye_yaw": -4.6, "arm_l": a_tbl_l1, "arm_r": a_tbl_r1, "leg_l": _LEAN_LEG_L, "leg_r": _LEAN_LEG_R, "root_off": (0.026, -0.128, z_ground), "breath": 0.95}),
        *_blink(174, f_confid, {**p_1b, "spine": (14.2, 1.4, -2.4), "neck": (-3.6, -0.4, -1.2), "head": (0.2, 2.8, -4.0), "eye_p": 6.6, "eye_yaw": -1.8, "arm_l": a_tbl_l1, "arm_r": a_tbl_r1, "leg_l": _LEAN_LEG_L, "leg_r": _LEAN_LEG_R, "root_off": (0.014, -0.118, z_ground), "breath": -0.55}),
        (204, f_alert, {**p_1b, "spine": (6.8, -1.4, 2.6), "neck": (-1.4, -0.8, 1.6), "head": (-3.8, -1.8, 3.8), "jaw": 3.2, "eye_p": 4.6, "eye_yaw": 2.6, "lid": (-2.0, 0.6), "arm_l": a_tbl_rec[0], "arm_r": a_tbl_rec[1], "hand_l": "relaxed", "hand_r": "relaxed", "root_off": (-0.014, -0.072, z_ground), "breath": -0.95}),
        (248, f_alert, {**p_1b, "spine": (4.4, -1.8, 3.4), "neck": (-0.8, -1.0, 2.0), "head": (-4.6, -1.2, 4.6), "jaw": 4.6, "eye_p": 3.8, "eye_yaw": 3.2, "lid": (-2.4, 0.8), "arm_l": a_tbl_rec[0], "arm_r": a_tbl_rec[1], "hand_l": "relaxed", "hand_r": "relaxed", "root_off": (-0.018, -0.058, z_ground), "breath": 0.80}),
        (288, f_alert, {**p_1b, "spine": (3.2, -1.4, 2.4), "neck": (-0.5, -0.8, 1.5), "head": (-5.0, -0.6, 3.6), "jaw": 5.2, "eye_p": 3.4, "eye_yaw": 2.4, "lid": (-2.5, 0.8), "arm_l": a_tbl_rec[0], "arm_r": a_tbl_rec[1], "hand_l": "relaxed", "hand_r": "relaxed", "root_off": (-0.014, -0.052, z_ground), "breath": -0.85}),
        # Beat 1C: hero parked cleanly clear of camera frustum & hidden via vis_wins
        (289, f_curious, {**p_1c_park, "breath": 0.0}), (432, f_curious, {**p_1c_park, "breath": 0.0}),
        # Beat 6B: unmistakable acting arc (1260 shocked wet flinch -> 1299 blink -> 1322 disbelief -> 1350 warm confident smirk direct to lens -> 1368 nose drip -> 1410 wry can-toast)
        (1255, f_shock6b, _p6b((-0.010, 0.012, -0.014), (2.0, -4.0, 14.0), spine=(-0.8, -0.5, 1.8), neck=(0.4, 0.5, 1.5), head=(1.4, 2.2, 2.5), jaw=3.2, eye_p=1.8, eye_yaw=-2.5, lid=(-1.2, 0.0), breath=0.75)),
        (1262, f_shock6b, _p6b((-0.008, 0.010, -0.012), (2.5, -4.5, 15.0), spine=(-0.5, -0.4, 2.0), neck=(0.5, 0.4, 1.6), head=(1.6, 2.0, 2.8), jaw=2.8, eye_p=1.8, eye_yaw=-2.8, lid=(-1.1, 0.0), breath=0.65)),
        *_blink(1299, f_disb6b, p_6b_blink_base, hold=1),
        (1322, f_disb6b, _p6b((0.002, -0.004, 0.004), (6.0, -7.0, 16.0), spine=(0.4, 0.0, 2.5), neck=(0.7, 0.3, 1.8), head=(2.2, 1.6, 3.6), jaw=0.0, eye_p=1.8, eye_yaw=-4.0, lid=(-1.0, 0.0), breath=-0.25)),
        (1350, f_amused6b, _p6b((0.004, -0.008, 0.010), (7.0, -6.0, 16.0), spine=(0.6, 0.2, 2.8), neck=(0.8, 0.4, 2.0), head=(2.4, 2.2, 4.0), jaw=0.0, eye_p=1.8, eye_yaw=-4.5, lid=(-1.0, 0.0), breath=0.35)),
        (int(C.EV["drip_nose"]), f_drip6b, _p6b((0.002, -0.006, 0.006), (6.0, -6.5, 16.0), spine=(0.6, 0.1, 2.6), neck=(0.9, 0.3, 1.9), head=(2.8, 1.8, 3.8), jaw=0.0, eye_p=1.8, eye_yaw=-4.0, lid=(-1.0, 0.0), breath=-0.45)),
        (1386, f_deadpan6b, _p6b((0.006, -0.012, 0.014), (8.0, -5.0, 19.0), spine=(0.8, 0.3, 3.0), neck=(0.8, 0.4, 2.2), head=(2.4, 2.6, 4.2), jaw=0.0, eye_p=1.8, eye_yaw=-4.5, lid=(-1.0, 0.0), breath=-0.75)),
        (1410, f_deadpan6b, _p6b((0.010, -0.018, 0.018), (10.0, -3.5, 21.0), spine=(1.0, 0.4, 3.2), neck=(0.8, 0.5, 2.4), head=(2.4, 3.0, 4.5), jaw=0.0, eye_p=1.8, eye_yaw=-5.0, lid=(-1.0, 0.0), breath=-0.95)),
        (tf, f_deadpan6b, _p6b((0.008, -0.016, 0.015), (9.5, -4.0, 20.0), spine=(0.9, 0.3, 3.0), neck=(0.8, 0.4, 2.2), head=(2.4, 2.8, 4.3), jaw=0.0, eye_p=1.8, eye_yaw=-4.8, lid=(-1.0, 0.0), breath=-0.60)),
    ]
    return sorted(beats, key=lambda x: x[0])

def build_hero_acting(scene: Any, col: Any, eye_catchlight: Any = None, eyes_only_col: Any = None, can12_hero: Any = None, **extra: Any) -> dict[str, Any]:
    """Load Goyal Hero Master behind Can #12, apply QA2 shaders + Beat 6B wet soda FX, acting & 160W catchlight."""
    if eyes_only_col is None: eyes_only_col = extra.get("eye_ll_col")
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes, boots = hero["rig"], hero["body"], hero["eyes"], hero.get("boots")
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    _ensure_bones_disconnected(rig); rig_ik.force_rigify_fk_arms(rig)
    tgt_eyes = tuple(C.HERO_EYES_WORLD); el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    boot_min_z = min((float(v.co.z) for v in boots.data.vertices), default=-0.0156) if (boots and boots.type == "MESH") else -0.0156
    z_ground = max(0.0, -boot_min_z - base_pos[2])
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ"); bpy.context.view_layer.update()
    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    tf = int(C.TOTAL_FRAMES); held_can, can_loc_off = _prepare_beat6b_can12(col, can12_hero, tf)
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    fx_set = set(hero.get("beat6b_soda_fx") or ())
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}; beats = _build_timeline_beats(z_ground)
    for fr, facs, kw in beats:
        _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
        if "can_center" in kw:
            rx, ry, rz = kw.get("can_rot_deg", (5.0, -6.0, 18.0))
            can_rmat = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ Matrix.Rotation(math.radians(-78.0), 3, "Z"); can_rot = can_rmat.to_euler("XYZ")
            held_can.rotation_mode, held_can.rotation_euler = "XYZ", can_rot
            held_can.location = Vector(kw["can_center"]) - (can_rmat @ can_loc_off)
            held_can.keyframe_insert("location", frame=int(fr)); held_can.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(288, 432, 1254))
    SA.set_fcurve_interp(held_can, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv
    # Visible ONLY in Beat 1B (85..288) and Beat 6B (1255..tf) -> ZERO arm/hand pixels enter Beat 1C (289..432)!
    vis_wins = [(int(C.BEATS["1B_TWELVE_CANS_LINEUP"][0]), int(C.BEATS["1B_TWELVE_CANS_LINEUP"][1])), (int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), tf)]
    undershirt = hero.get("undershirt"); all_hero = {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide and o not in fx_set and not any(t in o.name.lower() for t in hero_shaders.BEAT6B_FX_TOKENS)]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True
    eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(scene, col, rig, tgt_eyes, eyes, list(hero.get("tear_meniscus") or ()), eye_catchlight, eyes_only_col, tf)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "eye_mid": eye_mid, "held_can12": held_can,
        "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos, "z_ground": z_ground, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus", "beat6b_soda_fx")},
    }
