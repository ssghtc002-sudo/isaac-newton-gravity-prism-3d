"""p13_hero_acting.py — S3-13 QA7 Standing Hero Rig, Live 10:30 Eye Catchlight, Warm 6B Key & 11-Beat Acting (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs, mpfb_characters as mc, p13_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_PERM_HIDE_TOKS = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt")
def _is_perm_hidden(ob: Any) -> bool:
    return ob is not None and any(t in ob.name.lower() for t in _PERM_HIDE_TOKS)
def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend", Path("/opt/newton_repo/episodes/how-many-laptops-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
        if p.is_file(): return p
    return _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend"
def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))
def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    _set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq)
def _orient_wrist_frame(rig: Any, s: str, des_fwd: Vector, des_palm: Vector) -> None:
    pb_w, pb_f3, pb_th = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"finger3-1.{s}"), rig.pose.bones.get(f"finger1-1.{s}")
    if pb_w is None or pb_f3 is None or pb_th is None: return
    mw, d1 = rig.matrix_world, des_fwd.normalized()
    dp = des_palm - d1 * des_palm.dot(d1)
    if dp.length < 1e-5: return
    dp.normalize(); d3 = dp if s == "L" else -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
    def _delta() -> Quaternion:
        w0 = mw @ pb_w.head; c1 = ((mw @ pb_f3.head) - w0).normalized(); vt = (mw @ pb_th.head) - w0
        c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
        return (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        for _ in range(2):
            tw_tot = pb_lt.rotation_quaternion.to_euler("YXZ").y + (pb_w.rotation_quaternion @ _delta()).normalized().to_euler("YXZ").y
            lt_y = tw_tot * 0.68
            if abs(tw_tot - lt_y) > math.radians(20.0): lt_y = tw_tot - math.copysign(math.radians(20.0), tw_tot)
            pb_lt.rotation_mode, pb_lt.rotation_quaternion = "QUATERNION", Euler((0.0, max(-math.radians(82.0), min(math.radians(82.0), lt_y)), 0.0), "YXZ").to_quaternion().normalized()
            bpy.context.view_layer.update()
    ew_f = (pb_w.rotation_quaternion @ _delta()).normalized().to_euler("YXZ")
    ew_f.x, ew_f.y = max(-math.radians(40.0), min(math.radians(40.0), ew_f.x)), max(-math.radians(21.0), min(math.radians(21.0), ew_f.y))
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", ew_f.to_quaternion().normalized(); bpy.context.view_layer.update()
def _fist_grip_center(rig: Any, s: str) -> Vector:
    mw, pb = rig.matrix_world, rig.pose.bones; return (mw @ pb[f"finger3-1.{s}"].head) * 0.36 + (mw @ pb[f"finger3-2.{s}"].head) * 0.40 + (mw @ pb[f"finger3-3.{s}"].head) * 0.24
def _strap_grip_world(s: str, r_idx: int) -> Vector | None:
    st = bpy.data.objects.get(f"P13_ShoulderStrap_{s}")
    if st is None or st.type != "MESH" or len(st.data.vertices) < 32: return None
    ev = st.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); mw, vs, n_r = ev.matrix_world, me.vertices, len(me.vertices) // 16
    ctrs = [sum((mw @ vs[ri * 16 + k].co for k in range(16)), Vector((0.0, 0.0, 0.0))) / 16.0 for ri in range(n_r)]
    ev.to_mesh_clear(); return ctrs[min(max(0, r_idx), n_r - 1)]
def _solve_arm_ik_world(rig: Any, side: str, tgt_w: tuple[float, float, float], pole_w: tuple[float, float, float], f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float], hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None, strap_ring: int | None = None) -> None:
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, f, pq)
    s_ctr = _strap_grip_world(s, strap_ring) if strap_ring is not None else None
    g_tgt = (s_ctr + Vector((-sgn * 0.008, -0.015, 0.000))) if s_ctr is not None else None
    wr_tgt = (g_tgt + Vector((sgn * 0.072, -0.010, -0.018))) if g_tgt is not None else Vector(tgt_w)
    pole_v = Vector(pole_w)
    if g_tgt is not None: pole_v.y = min(pole_v.y, g_tgt.y + 0.22)
    for _ in range(8 if g_tgt is not None else 1):
        for bn in (up, up_tw, lo, lo_tw, wr):
            if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
        bpy.context.view_layer.update()
        rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, wr_tgt, pole_v, twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
        bpy.context.view_layer.update()
        if hframe is not None: _orient_wrist_frame(rig, s, Vector(hframe[0]), Vector(hframe[1]))
        if g_tgt is None: break
        err = g_tgt - _fist_grip_center(rig, s)
        if err.length < 0.0005: break
        wr_tgt = wr_tgt + err
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)

def _apply_hand(rig: Any, side: str, pose: str, f: int) -> None:
    """Apply crisp strap-wrap 'grip' (4 fingers front/medial + thumb behind), laptop 'clamp', or 'soft' gestures."""
    custom = {"grip": (22.0, 24.0, 26.0, 28.0, 22.0, (-2.0, -0.5, 0.8, 2.0), -9.0), "clamp": (46.0, 38.0, 42.0, 46.0, 42.0, (0.4, 0.0, -0.4, -0.8), -14.0), "soft": (14.0, 18.0, 22.0, 26.0, 10.0, (1.0, 0.2, -0.3, -1.0), -4.0)}
    if pose not in custom: mc.apply_hand_gesture(rig, side, pose, frame=int(f)); return
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    i_c, m_c, r_c, p_c, t_c, spl, t_yaw = custom[pose]; d_idx = (2, 3, 4, 5) if f"finger5-1.{s}" in rig.pose.bones else (1, 2, 3, 4)
    for slot, fi in enumerate(d_idx):
        bc, sp = (i_c, m_c, r_c, p_c)[slot], spl[slot] * sgn
        segs = ((1, bc), (2, 80.0 + 1.5 * slot), (3, 68.0 + 1.5 * slot)) if pose == "grip" else ((1, bc * 0.86), (2, bc * 1.08), (3, bc * 0.82))
        for seg, ang in segs:
            if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(ang), 0.0, math.radians(sp) if seg == 1 else 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
    t_spec = ((f"finger1-1.{s}", 5.0, t_yaw * sgn), (f"finger1-2.{s}", t_c, 0.0), (f"finger1-3.{s}", 18.0, 0.0), (f"thumb02.{s}", t_c, 0.0), (f"thumb03.{s}", 18.0, 0.0)) if pose == "grip" else ((f"finger1-1.{s}", t_c * 0.55, t_yaw * sgn), (f"finger1-2.{s}", t_c * 0.95, 0.0), (f"finger1-3.{s}", t_c * 0.85, 0.0), (f"thumb02.{s}", t_c * 0.90, 0.0), (f"thumb03.{s}", t_c * 1.05, 0.0))
    for bnm, rx, rz in t_spec:
        if (pb := rig.pose.bones.get(bnm)) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))


def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> None:
    rig.location = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0)))
    rig.keyframe_insert("location", frame=int(f))
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        _set_q(rig, f"upperleg01.{side}", -4.0, 0.0, sgn * 3.0, f, pq)
        _set_q(rig, f"lowerleg01.{side}", 7.5, 0.0, 0.0, f, pq); _set_q(rig, f"foot.{side}", -3.5, 0.0, 0.0, f, pq)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8))
    lid_r = kw.get("lid", (2.2, 0.0))
    lid_u = float(lid_r[0]) if float(lid_r[0]) >= 9.0 else max(1.6 + 0.24 * max(0.0, ep), float(lid_r[0]) + 3.0)
    lid_d = max(-0.4, float(lid_r[1]))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))),
        ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid_u, 0.0, 0.0), ("orbicularis04.L", lid_d, 0.0, 0.0),
        ("orbicularis03.R", lid_u, 0.0, 0.0), ("orbicularis04.R", lid_d, 0.0, 0.0),
    ):
        _set_q(rig, bn, rx, ry, rz, f, pq)
    _apply_hand(rig, "l", kw.get("hand_l", "soft"), f)
    _apply_hand(rig, "r", kw.get("hand_r", "soft"), f)
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])):
        _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3], a_spec[4] if len(a_spec) > 4 else None)
    hero_facs.keyframe_facs_values(body, {k: (min(0.10, float(facs.get(k, 0.0))) if "EyeWide" in k else float(facs.get(k, 0.0))) for k in hero_facs.FACS_KEY_NAMES}, f)

def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float] | None = None, pl: tuple[float, float, float] | None = None) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav; hl = (fl, pl) if (fl and pl) else None
    hr = ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])) if (fl and pl) else None
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), hl), ((-x, y, z), (-px, py, pz), (cx, cy, cz), hr))

def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]

def _key_light_6b(name: str, tf: int, e_pre: float, e_6b: float, c_pre: tuple[float, float, float] | None = None, c_6b: tuple[float, float, float] | None = None) -> None:
    if (lo := bpy.data.objects.get(name)) is None or getattr(lo, "data", None) is None: return
    ld = lo.data; ld.animation_data_clear()
    for fr, en, cl in ((1, e_pre, c_pre), (1236, e_pre, c_pre), (1237, e_6b, c_6b), (tf, e_6b, c_6b)):
        ld.energy = float(en); ld.keyframe_insert("energy", frame=fr)
        if cl is not None: ld.color = cl; ld.keyframe_insert("color", frame=fr)
    SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(ld, "CONSTANT", frames=(1236,))

def _configure_eye_catchlight(col: Any, eye_mid: Vector, eyes: Any, tear_m: list[Any], eye_ll_col: Any, scene: Any = None, rig: Any = None, C: Any = None) -> list[str]:
    """Keep f1..1236 catchlight & balanced non-waxy key/fill; track 10:30 catchlight & warm 6B separation."""
    ll_col = bpy.data.collections.get(eye_ll_col) if isinstance(eye_ll_col, str) else (eye_ll_col or bpy.data.collections.get("LL_P13_EyesOnly"))
    if ll_col is None: ll_col = bpy.data.collections.new("LL_P13_EyesOnly")
    linked = [ob.name for ob in ([eyes] + list(tear_m or ())) if ob is not None and (ll_col.objects.link(ob) if ll_col not in ob.users_collection else True)]
    l_eye = bpy.data.objects.get("L_P13_EyeCatchlight") or bpy.data.objects.get("Light_P13_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P13_EyeCatchlight", bpy.data.lights.new("L_P13_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    ld, tf = l_eye.data, int(getattr(C, "TOTAL_FRAMES", 1440)); l_eye.animation_data_clear(); ld.animation_data_clear()
    ld.energy, ld.color, ld.shape, ld.size = 95.0, (0.98, 0.99, 1.00), "SQUARE", 0.032
    for k, v in (("spread", math.radians(52.0)), ("diffuse_factor", 0.0), ("specular_factor", 1.0)):
        if hasattr(ld, k): setattr(ld, k, v)
    loc0 = Vector((float(eye_mid.x) - 0.48, float(eye_mid.y) - 0.50, float(eye_mid.z) + 0.24))
    rot0 = (eye_mid - loc0).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_eye.location, l_eye.rotation_euler, l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = loc0, rot0, False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    for fr, en, sz in ((1, 95.0, 0.032), (1236, 95.0, 0.032), (1237, 135.0, 0.040), (tf, 135.0, 0.040)):
        ld.energy, ld.size = en, sz; ld.keyframe_insert("energy", frame=fr); ld.keyframe_insert("size", frame=fr)
    for fr in (1, 1236):
        l_eye.location, l_eye.rotation_euler = loc0, rot0; l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr)
    if scene is not None and rig is not None and C is not None and hasattr(C, "camera_pose_tuple"):
        el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
        for fr in (1237, 1264, 1290, 1326, 1356, 1386, 1416, tf):
            scene.frame_set(fr); bpy.context.view_layer.update()
            em = ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5 if (el and er) else eye_mid
            cloc, ctgt = Vector(C.camera_pose_tuple(fr)[0]), Vector(C.camera_pose_tuple(fr)[1])
            v_cam, cf = (cloc - em).normalized(), (ctgt - cloc).normalized(); cr = cf.cross(Vector((0.0, 0.0, 1.0))).normalized(); cu = cr.cross(cf).normalized()
            n10 = (v_cam - 0.22 * cr + 0.26 * cu).normalized(); ldir = (2.0 * n10.dot(v_cam) * n10 - v_cam).normalized()
            l_eye.location = em + ldir * 0.65; l_eye.rotation_euler = (em - l_eye.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp((l_eye, ld), "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp((l_eye, ld), "CONSTANT", frames=(1236,))
    _key_light_6b("L_P13_HeroKey", tf, 16.0, 6.2, (1.00, 0.94, 0.87), (1.00, 0.89, 0.74))
    _key_light_6b("L_P13_StudioFill", tf, 7.0, 2.4, (0.94, 0.96, 1.00), (0.98, 0.90, 0.78))
    _key_light_6b("L_P13_WindowDayFill", tf, 26.0, 6.4, (0.82, 0.91, 1.00), (0.90, 0.92, 0.96))
    _key_light_6b("L_P13_AfternoonSun", tf, 0.95, 0.24, (1.00, 0.91, 0.78), (1.00, 0.90, 0.76))
    _key_light_6b("L_P13_HeroRim", tf, 34.0, 15.0, (0.90, 0.95, 1.00), (0.76, 0.86, 0.96))
    l_rim = bpy.data.objects.get("L_P13_Beat6BPackRim") or bpy.data.objects.new("L_P13_Beat6BPackRim", bpy.data.lights.new("L_P13_Beat6BPackRim", type="AREA"))
    if l_rim.name not in col.objects: col.objects.link(l_rim)
    l_rim.animation_data_clear(); l_rim.data.animation_data_clear()
    l_rim.data.shape, l_rim.data.size, l_rim.data.color = "SQUARE", 0.56, (0.46, 0.80, 1.00)
    for k, v in (("spread", math.radians(54.0)), ("diffuse_factor", 0.36), ("specular_factor", 0.42)):
        if hasattr(l_rim.data, k): setattr(l_rim.data, k, v)
    l_rim.location = Vector((0.92, 2.02, 1.40)); l_rim.rotation_euler = (Vector((0.0, 1.50, 1.24)) - l_rim.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_rim.visible_camera, l_rim.visible_glossy, l_rim.visible_diffuse = False, True, True
    for fr, en in ((1, 0.0), (1236, 0.0), (1237, 26.0), (tf, 26.0)): l_rim.data.energy = en; l_rim.data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(l_rim.data, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_rim.data, "CONSTANT", frames=(1236,))
    SA.keyframe_visibility(l_rim, [(1237, tf)], total_frames=tf)
    return linked
def _build_timeline_beats(C: Any) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    # Beat 1B: Naturally sloped clavicles (-15mm), palms flush on oak desk (f090) -> crisp asymmetric flinch pull-back (f156)
    a_desk = _ap(0.282, 0.968, 0.986, 0.38, 1.24, 1.02, (0.0, -5.2, 0.4), (-0.14, -0.98, -0.04), (0.0, 0.04, -0.999))
    a_flch = (((0.312, 1.080, 1.062), (0.40, 1.28, 0.99), (1.2, 4.6, -1.0), ((-0.08, -0.92, 0.38), (0.0, -0.38, -0.92))),
              ((-0.365, 1.155, 1.052), (-0.46, 1.32, 0.98), (1.0, -4.6, 1.0), ((0.18, -0.88, 0.42), (0.0, -0.42, -0.90))))
    # Beat 2A: Deep backward torso recoil + left defensive hand lower/wider completely clear of left eye
    a_rec0 = (((0.310, 1.135, 1.070), (0.41, 1.32, 0.97), (0.8, 4.4, -0.8), ((0.18, -0.18, 0.96), (-0.12, -0.98, -0.14))),
              ((-0.320, 1.250, 0.840), (-0.35, 1.38, 0.92), (0.0, -4.8, 0.0), ((-0.12, -0.35, -0.93), (0.94, -0.25, -0.02))))
    a_rec1 = (((0.348, 1.152, 1.090), (0.45, 1.34, 0.98), (1.4, 4.0, -1.0), ((0.22, -0.14, 0.96), (-0.12, -0.98, -0.14))),
              ((-0.338, 1.298, 0.825), (-0.37, 1.42, 0.91), (0.0, -4.8, 0.0), ((-0.12, -0.32, -0.94), (0.94, -0.25, -0.02))))
    a_rec2 = (((0.398, 1.162, 1.112), (0.50, 1.37, 0.99), (2.0, 3.6, -1.2), ((0.26, -0.10, 0.96), (-0.14, -0.98, -0.10))),
              ((-0.362, 1.372, 0.805), (-0.39, 1.51, 0.89), (0.0, -4.8, 0.0), ((-0.12, -0.28, -0.95), (0.94, -0.25, -0.02))))
    a_rec3 = (((0.428, 1.202, 1.142), (0.53, 1.42, 1.01), (2.4, 3.2, -1.4), ((0.30, -0.06, 0.95), (-0.16, -0.98, -0.06))),
              ((-0.382, 1.448, 0.790), (-0.42, 1.60, 0.88), (0.0, -4.8, 0.0), ((-0.12, -0.24, -0.96), (0.94, -0.25, -0.02))))
    # Beat 3: Exact contract-driven palm/finger lock onto Laptop #3 (+X) & Laptop #2 (-X) edges (relaxed clavicles)
    hx = float(getattr(C, "LAPTOP_HALF_X", 0.156))
    def _s3_arms(fr: int) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
        p2, p1 = C.stack_laptop_pos_at(2, fr), C.stack_laptop_pos_at(1, fr)
        wxl, wyl = float(p2[0]) + hx + 0.044, float(p2[1]) + 0.118
        wxr, wyr = float(p1[0]) - hx - 0.044, float(p1[1]) + 0.118
        return (((wxl, wyl, 1.068), (wxl + 0.09, 1.16, 1.00), (1.8, -2.0, -2.0), ((-0.08, -0.99, 0.08), (-0.99, 0.08, 0.0))),
                ((wxr, wyr, 1.068), (wxr - 0.09, 1.16, 1.00), (1.8, 2.0, 2.0), ((0.08, -0.99, 0.08), (0.99, 0.08, 0.0))))
    a_s3_0, a_s3_720, a_s3_1, a_s3_2, a_s3_3 = (_s3_arms(fr) for fr in (712, 720, 736, 752, 768))
    a_grab = _ap(0.185, 0.965, 1.075, 0.30, 1.16, 0.98, (1.5, 1.5, 1.5), (-0.15, -0.96, 0.22), (-0.95, 0.16, -0.26))
    a_hoist = (((0.220, 1.020, 1.080), (0.34, 1.28, 0.95), (1.8, -1.5, -1.5), ((-0.94, -0.10, 0.32), (-0.22, 0.96, 0.14))),
               ((-0.265, 1.020, 1.060), (-0.34, 1.28, 0.92), (1.8, 1.5, 1.5), ((0.94, -0.10, 0.32), (0.22, 0.96, 0.14))))
    _strp = lambda dz=0.0, cx=2.0: (
        ((0.210, 1.030, 1.053 + dz), (0.35, 1.25, 0.91 + dz), (cx, -1.5, -1.5), ((-0.94, -0.10, 0.32), (-0.22, 0.96, 0.14)), 16),
        ((-0.275, 1.030, 1.038 + dz), (-0.36, 1.25, 0.89 + dz), (cx, 1.5, 1.5), ((0.94, -0.10, 0.32), (0.22, 0.96, 0.14)), 16),
    )
    a_safe = (((0.82, 1.46, 0.82), (0.86, 1.56, 1.00), (0.0, 0.0, 0.0), None), ((0.36, 1.46, 0.82), (0.30, 1.56, 1.00), (0.0, 0.0, 0.0), None))
    a_h1290, a_s1305, a_s1326 = _strp(0.0, 1.8), _strp(-0.008, 2.0), _strp(-0.022, 2.4)
    a_s1356, a_s1386, a_s1416, a_s1440 = _strp(-0.038, 2.8), _strp(-0.032, 2.6), _strp(-0.050, 3.0), _strp(-0.056, 3.0)

    f_alrt = {"FACS_EyeWide_L": 0.01, "FACS_EyeWide_R": 0.01, "FACS_BrowUp_Inner": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_flch = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.64, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.46, "FACS_NeckTension": 0.58}
    f_shk1 = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.48, "FACS_BrowUp_Outer": 0.34, "FACS_JawOpen_Gasp": 0.34, "FACS_NeckTension": 0.42}
    f_fr1 = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.62, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.46, "FACS_NeckTension": 0.58}
    f_fr2 = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.64, "FACS_JawOpen_Gasp": 0.68, "FACS_NostrilFlare": 0.66, "FACS_NeckTension": 0.78}
    f_fc1 = {"FACS_BrowFurrow": 0.48, "FACS_LipPress": 0.36, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_NeckTension": 0.35}
    f_fc2 = {"FACS_BrowFurrow": 0.76, "FACS_LipPress": 0.54, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00, "FACS_NeckTension": 0.52}
    f_fc3 = {"FACS_BrowUp_Inner": 0.42, "FACS_BrowUp_Outer": 0.30, "FACS_BrowFurrow": 0.10, "FACS_Smirk_Cheeky": 0.28, "FACS_LipPress": 0.18, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_stun = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.38, "FACS_JawOpen_Gasp": 0.28}
    f_relf = {"FACS_Smile_Big": 0.36, "FACS_Smirk_Cheeky": 0.30, "FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.16}
    f_smrk = {"FACS_Smile_Big": 0.32, "FACS_Smirk_Cheeky": 0.28, "FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_BrowUp_Inner": 0.18, "FACS_BrowUp_Outer": 0.12, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_NeckTension": 0.20}
    f_heav = {"FACS_BrowFurrow": 0.48, "FACS_LipPress": 0.46, "FACS_NeckTension": 0.62, "FACS_NostrilFlare": 0.38, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_crk1 = {"FACS_BrowFurrow": 0.52, "FACS_BrowUp_Inner": 0.64, "FACS_NoseScrunch": 0.22, "FACS_LipCornerDown": 0.58, "FACS_JawOpen_Gasp": 0.32, "FACS_NeckTension": 0.68, "FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_crk2 = {"FACS_BrowFurrow": 0.62, "FACS_BrowUp_Inner": 0.62, "FACS_NoseScrunch": 0.28, "FACS_LipCornerDown": 0.68, "FACS_JawOpen_Gasp": 0.24, "FACS_NeckTension": 0.74, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_crk3 = {"FACS_BrowFurrow": 0.68, "FACS_BrowUp_Inner": 0.58, "FACS_NoseScrunch": 0.32, "FACS_LipCornerDown": 0.76, "FACS_JawOpen_Gasp": 0.18, "FACS_NeckTension": 0.78, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_base = dict(spine=(1.8, 0.0, 0.0), neck=(2.5, 0.0, 0.0), head=(10.5, 0.0, 2.0), jaw=0.0, eye_p=11.0, eye_yaw=-2.0, lid=(0.8, 0.0), arm_l=a_desk[0], arm_r=a_desk[1], hand_l="soft", hand_r="soft")
    p_relf = dict(spine=(2.5, 0.0, 0.0), neck=(1.5, 0.0, 1.5), head=(7.5, 0.5, 4.5), jaw=0.8, eye_p=10.5, eye_yaw=-3.0, lid=(0.6, 0.0), arm_l=a_desk[0], arm_r=a_desk[1], hand_l="soft", hand_r="soft")
    p_slmp = dict(spine=(9.2, -1.8, 2.0), neck=(3.0, 1.0, 1.5), head=(3.8, -1.5, 4.5), jaw=3.4, eye_p=2.8, eye_yaw=-3.2, lid=(0.6, 0.0), arm_l=a_s1326[0], arm_r=a_s1326[1], hand_l="grip", hand_r="grip", root_off=(0.004, 0.012, -0.032))
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_alrt, {**p_base, "breath": -0.45}), (45, f_alrt, {**p_base, "breath": 0.55}),
        (73, f_alrt, {**p_base, "breath": -0.50, "head": (9.8, 0.0, 1.8), "eye_p": 10.5}),
        (90, f_alrt, {**p_base, "breath": 0.15, "head": (10.5, 0.0, 2.0), "eye_p": 11.0}),
        *_blink(116, f_alrt, {**p_base, "breath": 0.65, "head": (11.0, 0.0, 2.2), "eye_p": 11.5}),
        (149, f_alrt, {**p_base, "breath": -0.45, "head": (11.2, 0.0, 2.2), "eye_p": 11.6}),
        (156, f_flch, {**p_base, "spine": (-5.5, -1.5, -2.5), "neck": (1.2, 0.0, 1.2), "head": (4.5, 1.5, 4.8), "jaw": 4.8, "eye_p": 12.6, "eye_yaw": -3.5, "lid": (2.2, 0.2), "arm_l": a_flch[0], "arm_r": a_flch[1], "root_off": (0.0, 0.036, -0.010), "breath": -0.95}),
        (174, f_shk1, {**p_base, "spine": (-2.0, -0.4, -1.0), "head": (7.8, 0.8, 3.4), "jaw": 3.0, "eye_p": 12.0, "eye_yaw": -2.8, "lid": (1.8, 0.2), "root_off": (0.0, 0.012, -0.003), "breath": 0.40}),
        (194, f_shk1, {**p_base, "spine": (-0.8, 0.0, -0.6), "head": (9.8, 0.4, 2.8), "jaw": 2.2, "eye_p": 11.8, "eye_yaw": -2.5, "breath": 0.65}),
        (330, f_shk1, {**p_base, "breath": 0.55, "jaw": 2.6, "eye_p": 11.8}),
        # 2A (469..642): Deep escalating torso lean-back recoil + wide shielding left hand clear of eye
        (472, f_shk1, {**p_base, "spine": (-2.5, -0.6, -1.2), "head": (9.5, 0.2, 2.5), "jaw": 2.4, "eye_p": 11.5, "eye_yaw": -2.5, "lid": (2.0, 0.2), "arm_l": a_rec0[0], "arm_r": a_rec0[1], "hand_l": "shock", "hand_r": "soft", "breath": 0.45}),
        (486, f_fr1, {**p_base, "spine": (-7.5, -2.0, -2.8), "neck": (2.5, 0.0, 1.2), "head": (10.2, 1.2, 4.2), "jaw": 4.6, "eye_p": 12.2, "eye_yaw": -3.4, "lid": (2.0, 0.2), "arm_l": a_rec1[0], "arm_r": a_rec1[1], "hand_l": "shock", "hand_r": "soft", "root_off": (0.020, 0.068, -0.014), "breath": -0.90}),
        (528, f_fr2, {**p_base, "spine": (-16.5, -4.0, -6.0), "neck": (3.2, 0.0, 1.8), "head": (11.5, 2.4, 6.4), "jaw": 7.0, "eye_p": 13.0, "eye_yaw": -4.2, "lid": (1.6, 0.3), "arm_l": a_rec2[0], "arm_r": a_rec2[1], "hand_l": "shock", "hand_r": "soft", "root_off": (0.048, 0.148, -0.028), "breath": 0.85}),
        *_blink(554, f_fr2, {**p_base, "spine": (-20.0, -5.0, -8.0), "neck": (3.8, 0.0, 2.2), "head": (11.0, 3.2, 8.0), "jaw": 7.8, "eye_p": 13.2, "eye_yaw": -4.6, "lid": (1.6, 0.3), "arm_l": a_rec3[0], "arm_r": a_rec3[1], "hand_l": "shock", "hand_r": "soft", "root_off": (0.072, 0.188, -0.038), "breath": -0.80}),
        (578, f_fr2, {**p_base, "spine": (-24.0, -6.0, -9.8), "neck": (4.2, 0.0, 2.6), "head": (10.5, 3.8, 9.5), "jaw": 8.8, "eye_p": 13.6, "eye_yaw": -5.0, "lid": (1.4, 0.4), "arm_l": a_rec3[0], "arm_r": a_rec3[1], "hand_l": "shock", "hand_r": "soft", "root_off": (0.092, 0.220, -0.048), "breath": 0.90}),
        (638, f_fr2, {**p_base, "spine": (-16.0, -4.0, -6.0), "neck": (3.5, 0.0, 1.8), "head": (12.2, 2.2, 5.6), "jaw": 6.6, "eye_p": 13.0, "eye_yaw": -4.2, "lid": (1.8, 0.2), "arm_l": a_rec2[0], "arm_r": a_rec2[1], "hand_l": "shock", "hand_r": "soft", "root_off": (0.048, 0.145, -0.028), "breath": -0.60}),
        (674, f_shk1, {**p_base, "spine": (-3.0, -0.8, -1.5), "jaw": 2.8, "breath": 0.45}), (704, f_alrt, {**p_base, "breath": -0.35}),
        (712, f_fc1, {**p_base, "spine": (4.0, 0.0, 0.0), "head": (9.0, 0.0, 3.0), "eye_p": 11.2, "eye_yaw": -2.5, "lid": (1.0, 0.0), "arm_l": a_s3_0[0], "arm_r": a_s3_0[1], "hand_l": "clamp", "hand_r": "clamp", "breath": 0.55}),
        (720, f_fc1, {**p_base, "spine": (4.6, 0.2, 0.8), "head": (9.6, -0.4, 3.8), "eye_p": 11.3, "eye_yaw": -3.2, "lid": (1.1, 0.0), "arm_l": a_s3_720[0], "arm_r": a_s3_720[1], "hand_l": "clamp", "hand_r": "clamp", "breath": 0.20}),
        (736, f_fc1, {**p_base, "spine": (5.6, 0.5, 1.8), "head": (10.5, -1.2, 5.5), "eye_p": 11.5, "eye_yaw": -4.5, "lid": (1.2, 0.0), "arm_l": a_s3_1[0], "arm_r": a_s3_1[1], "hand_l": "clamp", "hand_r": "clamp", "breath": -0.55}),
        (752, f_fc2, {**p_base, "spine": (7.6, 0.0, 0.5), "head": (15.5, 0.4, 2.5), "eye_p": 10.5, "eye_yaw": -2.0, "lid": (1.8, 0.4), "arm_l": a_s3_2[0], "arm_r": a_s3_2[1], "hand_l": "clamp", "hand_r": "clamp", "breath": -0.75}),
        (768, f_fc3, {**p_base, "spine": (6.2, 0.0, 0.0), "head": (13.8, 0.8, 1.5), "eye_p": 11.0, "eye_yaw": -1.5, "lid": (0.4, 0.0), "arm_l": a_s3_3[0], "arm_r": a_s3_3[1], "hand_l": "clamp", "hand_r": "clamp", "breath": 0.60}),
        (774, f_fc3, {**p_base, "spine": (6.2, 0.0, 0.0), "head": (13.8, 0.8, 1.5), "eye_p": 11.0, "eye_yaw": -1.5, "lid": (0.4, 0.0), "arm_l": a_s3_3[0], "arm_r": a_s3_3[1], "hand_l": "clamp", "hand_r": "clamp", "breath": 0.55}),
        (775, f_fc1, {**p_base, "spine": (1.2, 0.0, 0.0), "arm_l": a_safe[0], "arm_r": a_safe[1], "root_off": (0.58, 0.26, 0.0), "breath": -0.45, "eye_p": 10.5}),
        (832, f_fc1, {**p_base, "spine": (1.2, 0.0, 0.0), "arm_l": a_safe[0], "arm_r": a_safe[1], "root_off": (0.58, 0.26, 0.0), "breath": -0.50, "eye_p": 10.5}),
        (940, f_fc1, {**p_base, "spine": (0.8, 0.0, 0.0), "breath": 0.60, "eye_p": 10.8}),
        *_blink(1020, f_fc1, {**p_base, "spine": (1.0, 0.0, 0.0), "breath": -0.55, "eye_p": 11.0}),
        (1098, f_shk1, {**p_base, "spine": (-3.0, 0.0, 0.0), "head": (5.5, 0.6, 4.0), "jaw": 4.2, "lid": (-0.6, 0.4), "breath": -0.90}),
        (1134, f_stun, {**p_relf, "head": (9.5, 0.0, 4.5), "jaw": 3.0, "eye_p": 11.5, "lid": (-0.4, 0.2), "breath": 0.45}),
        (1156, f_stun, {**p_relf, "spine": (3.2, 0.0, 0.0), "head": (9.8, 0.0, 4.8), "jaw": 2.8, "eye_p": 11.8, "lid": (-0.4, 0.2), "breath": -0.55}),
        *_blink(1176, f_stun, {**p_relf, "spine": (2.8, 0.0, 0.0), "head": (8.5, 0.4, 5.2), "jaw": 1.4, "eye_p": 11.0, "breath": 0.65}),
        (1204, f_relf, {**p_relf, "spine": (1.8, 0.0, 0.0), "head": (6.8, 1.0, 5.8), "jaw": 0.6, "eye_p": 10.2, "breath": -0.50}),
        (1234, f_relf, {**p_relf, "spine": (2.2, 0.0, 0.0), "head": (7.0, 0.6, 5.0), "jaw": 0.5, "eye_p": 9.8, "breath": 0.50}),
        (1248, f_heav, {**p_base, "spine": (8.0, 0.0, 0.0), "head": (9.0, 0.0, 3.0), "eye_p": 9.5, "lid": (0.8, 0.0), "breath": -0.65, "arm_l": a_grab[0], "arm_r": a_grab[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, 0.010, -0.024)}),
        (1264, f_smrk, {**p_base, "spine": (3.5, 0.0, 1.8), "head": (3.2, -0.8, 4.8), "jaw": 0.6, "eye_p": 3.0, "lid": (0.6, 0.0), "breath": 0.75, "arm_l": a_hoist[0], "arm_r": a_hoist[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, -0.012, -0.014)}),
        (1290, f_smrk, {**p_base, "spine": (4.5, 0.0, 2.5), "head": (2.0, -1.2, 6.2), "jaw": 0.6, "eye_p": 2.0, "eye_yaw": -1.5, "lid": (0.4, 0.0), "breath": 0.90, "arm_l": a_h1290[0], "arm_r": a_h1290[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, -0.018, -0.012)}),
        (1305, f_heav, {**p_base, "spine": (6.2, -0.8, 2.2), "head": (3.0, -1.0, 4.5), "jaw": 1.6, "eye_p": 2.6, "lid": (0.6, 0.0), "breath": -0.50, "arm_l": a_s1305[0], "arm_r": a_s1305[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.002, 0.004, -0.020)}),
        (1326, f_crk1, {**p_slmp, "breath": -0.85}),
        (1356, f_crk2, {**p_slmp, "spine": (12.2, -2.5, 2.5), "neck": (2.2, 1.2, 1.6), "head": (1.8, -1.8, 4.6), "jaw": 4.2, "lid": (0.8, 0.2), "arm_l": a_s1356[0], "arm_r": a_s1356[1], "root_off": (0.006, 0.018, -0.046), "breath": 0.70}),
        *_blink(1386, f_crk2, {**p_slmp, "spine": (11.0, -2.0, 2.2), "neck": (2.0, 1.1, 1.5), "head": (1.6, -1.6, 4.5), "jaw": 3.4, "lid": (0.8, 0.2), "arm_l": a_s1386[0], "arm_r": a_s1386[1], "root_off": (0.005, 0.015, -0.040), "breath": -0.60}),
        (1416, f_crk3, {**p_slmp, "spine": (14.0, -2.8, 2.6), "neck": (1.6, 1.4, 1.8), "head": (0.6, -2.0, 4.8), "jaw": 3.8, "lid": (0.8, 0.2), "arm_l": a_s1416[0], "arm_r": a_s1416[1], "root_off": (0.008, 0.022, -0.056), "breath": 0.72}),
        (tf, f_crk3, {**p_slmp, "spine": (15.0, -3.0, 2.8), "neck": (1.2, 1.5, 1.8), "head": (-0.4, -2.2, 4.8), "jaw": 3.2, "lid": (0.8, 0.2), "arm_l": a_s1440[0], "arm_r": a_s1440[1], "root_off": (0.008, 0.024, -0.062), "breath": -0.45}),
    ]
    return sorted(beats, key=lambda x: x[0])

def build_hero_acting(scene: Any, col: Any, C: Any, env_root: Any = None, eye_ll_col: Any = None) -> dict[str, Any]:
    """Load pre-baked Goyal Hero Master standing behind workbench, apply QA6 shaders & bake 11-beat acting."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    rig_ik.force_rigify_fk_arms(rig)
    tgt_eyes = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.150, 1.420)))
    el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    shader_info = hero_shaders.apply_all_p13_hero_shaders(hero)
    for o in list(bpy.data.objects):
        if _is_perm_hidden(o): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig and not _is_perm_hidden(o)]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update()
    pq, beats = {}, _build_timeline_beats(C)
    for fr, facs, kw in beats:
        if scene is not None and (len(kw["arm_l"]) > 4 or len(kw["arm_r"]) > 4): scene.frame_set(int(fr))
        _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774,))
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv
    # Beat 1C (199..468) & Beat 2B rewind (643..706): hide visible hero rig & meshes via CONSTANT hide_render=True; exclude permanently hidden meshes!
    tf, beats_d = int(getattr(C, "TOTAL_FRAMES", 1440)), getattr(C, "BEATS", {})
    b1c, b2b = beats_d.get("1C_LAPTOP2_BATTERY_SLICE", (199, 468)), beats_d.get("2B_REWIND_TRACK", (643, 706))
    hero_vis_objs = {o for o in ([rig, body, eyes] + list(hero.get("objects") or ()) + list(rig.children_recursive)) if o is not None and not o.hide_render and not _is_perm_hidden(o)}
    for o in hero_vis_objs: SA.keyframe_visibility(o, [(1, int(b1c[0]) - 1), (int(b1c[1]) + 1, int(b2b[0]) - 1), (int(b2b[1]) + 1, tf)], total_frames=tf)
    for o in list(bpy.data.objects):
        if _is_perm_hidden(o): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
    if scene is not None: scene.frame_set(96)
    bpy.context.view_layer.update()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(tgt_eyes)
    eye_ll_linked = _configure_eye_catchlight(col, eye_mid, eyes, list(hero.get("tear_meniscus") or ()), eye_ll_col, scene=scene, rig=rig, C=C)
    if scene is not None: scene.frame_set(1)
    return {"rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info, "pose_info": {"keyframes": len(beats), "base_pos": base_pos}, "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}}
