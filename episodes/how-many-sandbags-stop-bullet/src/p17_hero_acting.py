"""p17_hero_acting.py — S3-17 Standing-Crouch Hero Rig, Grounded Bench/Sack IK, 10:30 Catchlight & Living Acting (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs, mpfb_characters as mc  # noqa: E402
import p17_contract as C, p17_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_HERO_EYE_LIFT_Z = 0.130  # QA2 C3: raise eyes 1.345 -> 1.475m so chin (~1.365m) clears Z_BAG_TOP=1.300m by +65mm!
_CROUCH_LEG_L, _CROUCH_LEG_R = (-16.0, 0.0, 4.0, 28.0, -12.0), (-16.0, 0.0, -4.0, 28.0, -12.0)
_BRACE_LEG_L, _BRACE_LEG_R = (-20.0, 0.0, 5.0, 36.0, -16.0), (-20.0, 0.0, -5.0, 36.0, -16.0)
_NEUTRAL_SPINE, _NEUTRAL_NECK, _NEUTRAL_HEAD = (4.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (-1.5, 0.0, 0.0)
def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend", Path("/opt/newton_repo/episodes/how-many-sandbags-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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


def _pose_q(rig: Any, bn: str, rx: float, ry: float, rz: float) -> Quaternion:
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    return (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()


def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))


def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn in rig.pose.bones: _set_q_local(rig, bn, _pose_q(rig, bn, rx, ry, rz), f, pq)


def _calibrate_crouch_base_pos(rig: Any, tgt_eyes: tuple[float, float, float]) -> tuple[float, float, float]:
    """Solve rig base_pos in raised standing-crouch spine pose so eyes lock cleanly to tgt_eyes (Z=1.475m)."""
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector((0.0, 0.0, 0.0)), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    sx, sy, sz = _NEUTRAL_SPINE
    for bn, rx, ry, rz in (("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28, sy * 0.25, sz * 0.25), ("spine03", sx * 0.26, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18, sy * 0.20, sz * 0.20), ("neck01", *_NEUTRAL_NECK), ("head", *_NEUTRAL_HEAD)):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _pose_q(rig, bn, rx, ry, rz)
    bpy.context.view_layer.update()
    el_p, er_p = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_loc = ((el_p.head + er_p.head) * 0.5) if (el_p and er_p) else Vector((0.0, -0.150, 1.638))
    return (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))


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
    q_d = _delta()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"; pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.35, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update(); q_d = _delta()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized()
    bpy.context.view_layer.update()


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


def _apply_hand_pose(rig: Any, side: str, mode: str, f: int) -> None:
    """Flat grounded bench-rest / bench-brace / relaxed deflated-sack palm poses (flush on bench & collapsed sack)."""
    presets = {
        "bench_rest": ((-11.0, -13.5, -15.0, -15.0), (2.4, 0.5, -0.7, -2.2), (-22.0, -20.0, -10.0)),
        "bench_relax": ((-11.5, -14.0, -15.5, -15.5), (0.8, 0.2, -0.2, -0.8), (-20.0, -11.0, -9.0)),
        "bench_brace": ((-9.0, -11.5, -13.0, -13.0), (3.0, 0.7, -0.9, -2.6), (-20.0, -22.0, -8.0)),
        "recoil_lift": ((4.0, 6.0, 8.0, 10.0), (4.2, 1.1, -1.1, -3.5), (-6.0, -14.0, 4.0)),
        "sack_edge": ((-7.0, -9.0, -10.5, -11.0), (2.2, 0.5, -0.6, -2.0), (-18.0, -18.0, -6.0)),
        "sack_rest": ((-5.0, -6.0, -7.0, -7.5), (0.7, 0.2, -0.2, -0.7), (-14.0, -10.0, -5.0)),
    }
    if mode not in presets: mc.apply_hand_gesture(rig, side, mode, frame=int(f)); return
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    curls, splays, (t1_x, t_yaw, t23_x) = presets[mode]
    for idx, (bc, sp) in enumerate(zip(curls, splays), start=2):
        for seg, mul in ((1, 0.50), (2, 0.70), (3, 0.50)):
            if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(bc * mul), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=int(f))
    for bnm, rx, rz in ((f"finger1-1.{s}", t1_x, t_yaw * sgn), (f"finger1-2.{s}", t23_x, 0.0), (f"finger1-3.{s}", t23_x * 0.8, 0.0)):
        if (pb := rig.pose.bones.get(bnm)) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=int(f))


def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> None:
    rig.location = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0))); rig.keyframe_insert("location", frame=int(f))
    for side, leg in (("L", kw.get("leg_l", _CROUCH_LEG_L)), ("R", kw.get("leg_r", _CROUCH_LEG_R))):
        _set_q(rig, f"upperleg01.{side}", leg[0], leg[1], leg[2], f, pq); _set_q(rig, f"lowerleg01.{side}", leg[3], 0.0, 0.0, f, pq); _set_q(rig, f"foot.{side}", leg[4], 0.0, 0.0, f, pq)
    sx, sy, sz = kw.get("spine", _NEUTRAL_SPINE)
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(10.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8))
    lid = kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", _NEUTRAL_NECK)), ("head", *kw.get("head", _NEUTRAL_HEAD)), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))), ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): _set_q(rig, bn, rx, ry, rz, f, pq)
    _apply_hand_pose(rig, "l", kw.get("hand_l", "bench_rest"), f); _apply_hand_pose(rig, "r", kw.get("hand_r", "bench_rest"), f)
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3])
    clean_facs = {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}
    clean_facs["FACS_CheekSquint_L"] = clean_facs["FACS_CheekSquint_R"] = 0.0
    hero_facs.keyframe_facs_values(body, clean_facs, f)


def _arm(tgt: tuple[float, float, float], pole: tuple[float, float, float], clav: tuple[float, float, float], fwd: tuple[float, float, float], palm: tuple[float, float, float]) -> tuple[Any, ...]:
    return (tgt, pole, clav, (fwd, palm))


def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float], pl: tuple[float, float, float]) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav
    return (_arm((x, y, z), (px, py, pz), (cx, -cy, -cz), fl, pl), _arm((-x, y, z), (-px, py, pz), (cx, cy, cz), (-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])))


def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]


def _configure_eye_catchlight(scene: Any, col: Any, rig: Any, tgt_eyes: tuple[float, float, float], eyes: Any, tear_m: list[Any], eye_catchlight: Any, eyes_only_col: Any, tf: int) -> tuple[Vector, list[str], Any]:
    """Link ONLY eyes mesh to LL_P17_EyesOnly & keyframe unoccluded off-axis 10:30 pinpoint catchlight across all hero beats."""
    ll_col = (bpy.data.collections.get(eyes_only_col) or bpy.data.collections.new(eyes_only_col)) if isinstance(eyes_only_col, str) else (eyes_only_col or bpy.data.collections.get("LL_P17_EyesOnly") or bpy.data.collections.new("LL_P17_EyesOnly"))
    for old in list(ll_col.objects):
        if old != eyes: ll_col.objects.unlink(old)
    linked: list[str] = []
    if eyes is not None:
        if ll_col not in eyes.users_collection: ll_col.objects.link(eyes)
        linked.append(eyes.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P17_EyeCatchlight") or bpy.data.objects.get("Light_P17_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P17_EyeCatchlight", bpy.data.lights.new("L_P17_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 190.0, (0.98, 0.99, 1.00), "SQUARE", 0.036
    if hasattr(ld, "spread"): ld.spread = math.radians(52.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    b7a_start, b7b_start = int(C.BEATS["7A_EMPTY_SACK"][0]), int(C.BEATS["7B_BRICK_GLANCE"][0])
    track_fs = (1, 72, 73, 96, 126, 156, 172, 190, 216, 864, 865, 918, 950, 976, 1006, 1038, 1039, 1082, 1124, 1176, 1177, 1204, 1244, 1260, 1296, 1297, 1320, 1360, 1410, tf)
    eye_mid_ref = Vector(tgt_eyes)
    for fr in track_fs:
        if scene is not None: scene.frame_set(int(fr))
        bpy.context.view_layer.update()
        em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(tgt_eyes)
        if fr == 73: eye_mid_ref = em.copy()
        cloc, ctgt = Vector(C.camera_pose_tuple(fr)[0]), Vector(C.camera_pose_tuple(fr)[1])
        v_cam, cf = (cloc - em).normalized(), (ctgt - cloc).normalized()
        cr = cf.cross(Vector((0.0, 0.0, 1.0))).normalized(); cu = cr.cross(cf).normalized()
        if fr >= b7b_start:
            # Beat 7B (1297..1440): true unoccluded upper-left 10:30 cornea specular normal & crisp dual pinpoint catchlight
            n10 = (v_cam - 0.130 * cr + 0.145 * cu).normalized()
            ld.energy, ld.size, d_l = 480.0, 0.038, 0.52
        elif fr >= b7a_start:
            n10 = (v_cam - 0.60 * cr - 0.05 * cu).normalized()
            ld.energy, ld.size, d_l = 700.0, 0.055, 0.54
        else:
            n10 = (v_cam - 0.125 * cr + 0.125 * cu).normalized()
            ld.energy, ld.size, d_l = 190.0, 0.036, 0.68
        ldir = (2.0 * n10.dot(v_cam) * n10 - v_cam).normalized()
        l_eye.location = em + ldir * d_l; l_eye.rotation_euler = (em - l_eye.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
        ld.keyframe_insert("energy", frame=int(fr)); ld.keyframe_insert("size", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(72, 216, 864, 1038, 1176, 1296))
    SA.set_fcurve_interp(ld, "CONSTANT")
    return eye_mid_ref, linked, l_eye


def _build_timeline_beats() -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf, zb = int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    # QA2 F10/C4: Flat grounded palms & fingers flush on bench (skin Z=0.860..0.861m vs Z_BENCH=0.860m; Y<=0.88m)
    _fl_flat, _pl_flat = (-0.08, -0.996, 0.03), (-0.04, 0.03, -0.999)
    a_rest = _ap(0.240, 0.832, zb + 0.032, 0.255, 1.15, 1.08, (-1.5, 1.2, 1.0), _fl_flat, _pl_flat)
    a_brace = _ap(0.232, 0.835, zb + 0.033, 0.245, 1.16, 1.09, (1.5, 1.5, 1.2), _fl_flat, _pl_flat)
    # Beat 5 tucked symmetric arms (|X|=0.215, pole |X|=0.235 -> left wrist & elbow cleanly <= 0.60 NDC X!)
    a_b5_l = _arm((0.215, 0.832, zb + 0.033), (0.235, 1.20, 1.08), (1.5, -1.2, -1.0), (-0.10, -0.994, 0.03), (-0.04, 0.03, -0.999))
    a_b5_r = _arm((-0.215, 0.832, zb + 0.033), (-0.235, 1.20, 1.08), (1.5, 1.2, 1.0), (0.10, -0.994, 0.03), (0.04, 0.03, -0.999))
    a_b5_rec_l = _arm((0.220, 0.855, zb + 0.052), (0.245, 1.24, 1.10), (5.0, -1.8, -1.4), (-0.10, -0.985, 0.14), (-0.06, 0.14, -0.988))
    a_b5_rec_r = _arm((-0.220, 0.855, zb + 0.052), (-0.245, 1.24, 1.10), (5.0, 1.8, 1.4), (0.10, -0.985, 0.14), (0.06, 0.14, -0.988))
    # Beat 7A/7B: Left elbow tucked inside |NDC X|<=0.85; right hand lifted naturally on TOP of plush collapsed sack!
    a_7l_bench = _arm((0.238, 0.832, zb + 0.032), (0.250, 1.15, 1.07), (-3.0, -1.2, -1.0), _fl_flat, _pl_flat)
    a_7l_slump = _arm((0.155, 0.805, zb + 0.036), (0.184, 1.15, 1.05), (-4.0, -0.8, -0.7), (-0.22, -0.975, 0.03), (-0.04, 0.03, -0.999))
    a_7r_bench = _arm((-0.235, 0.830, zb + 0.032), (-0.250, 1.15, 1.07), (-3.0, 1.2, 1.0), (0.08, -0.996, 0.03), (0.04, 0.03, -0.999))
    a_7r_mid = _arm((-0.205, 0.770, zb + 0.094), (-0.240, 1.11, 1.05), (-4.5, 1.5, 1.3), (0.14, -0.986, 0.05), (0.06, -0.05, -0.996))
    a_7r_sack = _arm((-0.155, 0.685, zb + 0.104), (-0.226, 1.07, 1.03), (-5.2, 1.6, 1.4), (0.16, -0.984, 0.07), (0.06, -0.07, -0.995))
    a_7r_settle = _arm((-0.146, 0.674, zb + 0.088), (-0.208, 1.05, 0.99), (2.2, -9.5, 4.5), (0.17, -0.982, 0.08), (0.06, -0.08, -0.994))
    a_7b_l = _arm((0.155, 0.805, zb + 0.036), (0.176, 1.14, 1.00), (2.2, 9.5, -3.8), (-0.22, -0.975, 0.03), (-0.04, 0.03, -0.999))

    # V22 FACS: CheekSquint=0 ALWAYS, relaxed EyeWide<=0.12 on Beats 5-7B (zero bug-eye sclera ring!), jaw<=10 deg!
    f_alert = {"FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10, "FACS_BrowFurrow": 0.26, "FACS_LipPress": 0.20, "FACS_NeckTension": 0.22}
    f_startle = {"FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_BrowUp_Inner": 0.72, "FACS_BrowUp_Outer": 0.52, "FACS_JawOpen_Gasp": 0.40, "FACS_NostrilFlare": 0.34, "FACS_NeckTension": 0.48}
    f_brace = {"FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10, "FACS_BrowFurrow": 0.44, "FACS_LipPress": 0.36, "FACS_NeckTension": 0.40}
    f_relief = {"FACS_Smile_Big": 0.45, "FACS_Smirk_Cheeky": 0.28, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10, "FACS_BrowUp_Outer": 0.22, "FACS_BrowUp_Inner": 0.12, "FACS_LipPart_Teeth": 0.12}
    f_dread1 = {"FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_Blink_Both": 0.12, "FACS_BrowUp_Inner": 0.64, "FACS_BrowUp_Outer": 0.46, "FACS_JawOpen_Gasp": 0.32, "FACS_NostrilFlare": 0.34, "FACS_NeckTension": 0.46}
    f_dread2 = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_Blink_Both": 0.12, "FACS_BrowUp_Inner": 0.76, "FACS_BrowUp_Outer": 0.56, "FACS_JawOpen_Gasp": 0.46, "FACS_NostrilFlare": 0.44, "FACS_NeckTension": 0.60}
    f_wince = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_Blink_Both": 0.14, "FACS_BrowFurrow": 0.78, "FACS_NoseScrunch": 0.36, "FACS_JawOpen_Gasp": 0.54, "FACS_NostrilFlare": 0.52, "FACS_NeckTension": 0.74}
    f_drain = {"FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_Blink_Both": 0.15, "FACS_BrowUp_Inner": 0.72, "FACS_BrowUp_Outer": 0.48, "FACS_LipCornerDown": 0.46, "FACS_JawOpen_Gasp": 0.34, "FACS_NeckTension": 0.42}
    f_shock_dp = {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_Blink_Both": 0.12, "FACS_BrowUp_Inner": 0.64, "FACS_LipCornerDown": 0.80, "FACS_LipPress": 0.16, "FACS_JawOpen_Gasp": 0.16}
    f_deadpan = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Inner": 0.54, "FACS_BrowFurrow": 0.24, "FACS_LipCornerDown": 0.88, "FACS_LipPress": 0.38}
    f_glance = {"FACS_Smile_Big": 0.36, "FACS_Smirk_Cheeky": 0.34, "FACS_BrowFurrow": 0.0, "FACS_LipCornerDown": 0.0, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Outer": 0.20, "FACS_BrowUp_Inner": 0.10}

    p0 = dict(spine=_NEUTRAL_SPINE, neck=_NEUTRAL_NECK, head=_NEUTRAL_HEAD, jaw=0.0, eye_p=1.5, eye_yaw=0.5, lid=(-1.5, 0.0), arm_l=a_rest[0], arm_r=a_rest[1], hand_l="bench_rest", hand_r="bench_rest", leg_l=_CROUCH_LEG_L, leg_r=_CROUCH_LEG_R)
    p_b5 = dict(spine=(3.0, 0.0, 0.5), neck=_NEUTRAL_NECK, head=(-0.8, 0.2, 0.8), jaw=1.2, eye_p=3.5, eye_yaw=0.5, lid=(1.6, 0.0), arm_l=a_b5_l, arm_r=a_b5_r, hand_l="bench_brace", hand_r="bench_brace", leg_l=_BRACE_LEG_L, leg_r=_BRACE_LEG_R, root_off=(0.0, 0.004, 0.0))
    p_dp = dict(spine=(5.2, 0.0, 0.5), neck=(-0.5, 0.0, 0.4), head=(10.2, 0.4, 1.2), jaw=1.4, eye_p=9.2, eye_yaw=0.0, lid=(-1.4, 0.0), arm_l=a_7l_bench, arm_r=a_7r_bench, hand_l="bench_rest", hand_r="bench_rest", leg_l=_CROUCH_LEG_L, leg_r=_CROUCH_LEG_R)
    p_side = dict(spine=(3.8, -0.4, -4.0), neck=(-1.6, 0.0, -6.6), head=(-7.2, -1.0, -17.2), jaw=0.0, eye_p=-5.0, eye_yaw=0.0, eye_conv=0.5, lid=(-1.4, 0.0), arm_l=a_7b_l, arm_r=a_7r_settle, hand_l="bench_relax", hand_r="sack_rest", leg_l=_CROUCH_LEG_L, leg_r=_CROUCH_LEG_R, root_off=(0.0, -0.018, -0.014))

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_alert, {**p0, "breath": -0.40}),
        # Beat 1B (73..216): Full face above sandbag -> f96 startled brick glance -> f172 genuine relieved smile + approving nod!
        (73, f_alert, {**p0, "breath": -0.45}),
        (90, f_alert, {**p0, "spine": (4.4, 0.0, -0.8), "head": (-0.6, 0.0, -2.2), "eye_yaw": -4.0, "breath": -0.70}),
        (96, f_startle, {**p0, "spine": (0.8, -0.8, -2.0), "neck": (-1.2, 0.0, -3.0), "head": (-2.4, 1.2, -10.2), "jaw": 4.8, "eye_p": 3.5, "eye_yaw": -12.5, "lid": (-1.8, 0.0), "arm_l": a_brace[0], "arm_r": a_brace[1], "hand_l": "bench_brace", "hand_r": "bench_brace", "root_off": (0.0, 0.012, -0.004), "breath": -0.90}),
        *_blink(126, f_brace, {**p0, "spine": (3.4, 0.0, -0.4), "neck": (-1.0, 0.0, -0.6), "head": (-0.6, 0.4, -1.8), "jaw": 1.0, "eye_p": 2.6, "eye_yaw": -1.0, "arm_l": a_brace[0], "arm_r": a_brace[1], "hand_l": "bench_brace", "hand_r": "bench_brace", "breath": 0.45}),
        (154, f_brace, {**p0, "spine": (4.8, 0.0, 0.4), "head": (0.4, 0.0, 0.6), "eye_p": 3.2, "eye_yaw": 0.5, "arm_l": a_brace[0], "arm_r": a_brace[1], "hand_l": "bench_brace", "hand_r": "bench_brace", "leg_l": _BRACE_LEG_L, "leg_r": _BRACE_LEG_R, "breath": -0.65}),
        (163, f_brace, {**p0, "spine": (2.2, 0.0, 0.6), "head": (-1.8, 0.5, 1.0), "jaw": 1.6, "eye_p": 3.4, "eye_yaw": 0.5, "arm_l": a_brace[0], "arm_r": a_brace[1], "hand_l": "bench_brace", "hand_r": "bench_brace", "root_off": (0.0, 0.008, -0.002), "breath": -0.75}),
        (172, f_relief, {**p0, "spine": (4.6, 0.0, 1.0), "neck": (0.6, 0.0, 0.6), "head": (7.4, -1.2, 2.2), "jaw": 0.8, "eye_p": 1.5, "eye_yaw": 1.0, "lid": (-1.4, 0.0), "breath": 0.55}),
        (190, f_relief, {**p0, "spine": (3.6, 0.0, 0.8), "neck": (-1.0, 0.0, 0.4), "head": (-1.2, -0.6, 1.8), "jaw": 0.4, "eye_p": 2.0, "eye_yaw": 1.4, "lid": (-1.4, 0.0), "breath": -0.30}),
        (204, f_relief, {**p0, "spine": (4.2, 0.0, 0.6), "neck": (0.2, 0.0, 0.4), "head": (4.8, -0.8, 1.6), "jaw": 0.5, "eye_p": 1.8, "eye_yaw": 1.2, "breath": 0.40}),
        (216, f_relief, {**p0, "spine": (3.8, 0.0, 0.5), "head": (1.2, -0.4, 1.2), "jaw": 0.2, "eye_p": 1.8, "eye_yaw": 1.0, "breath": 0.20}),
        # Beat 5 (865..1038): Tucked bench hands + crisp backward recoil flinch & brow wince on 3rd round (f1006 vs f0950)!
        (865, f_alert, {**p_b5, "breath": -0.40}),
        *_blink(906, f_dread1, {**p_b5, "spine": (2.6, 0.0, 0.6), "head": (-0.4, 0.4, 1.2), "jaw": 2.4, "breath": 0.45}),
        (934, f_dread1, {**p_b5, "spine": (2.2, -0.2, 0.6), "head": (-0.6, 0.4, 1.4), "jaw": 3.4, "lid": (1.8, 0.0), "root_off": (0.0, 0.004, 0.0), "breath": -0.75}),
        (950, f_dread1, {**p_b5, "spine": (2.4, -0.3, 0.8), "head": (-1.0, 0.4, 1.5), "eye_p": 3.8, "jaw": 4.2, "lid": (2.0, 0.0), "root_off": (0.0, 0.005, 0.0), "breath": -0.85}),
        (976, f_dread2, {**p_b5, "spine": (-0.6, -1.0, 2.0), "neck": (-1.4, 0.6, 0.8), "head": (-3.2, 1.8, 3.6), "eye_p": 4.2, "jaw": 5.6, "lid": (2.0, 0.0), "root_off": (0.0, 0.022, -0.006), "breath": 0.60}),
        (1004, f_wince, {**p_b5, "spine": (-3.2, -1.8, 3.8), "neck": (-2.0, 1.0, 1.4), "head": (-5.4, 3.2, 6.2), "eye_p": 4.8, "jaw": 6.4, "lid": (-1.2, 1.4), "arm_l": a_b5_rec_l, "arm_r": a_b5_rec_r, "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.0, 0.042, -0.014), "breath": -0.95}),
        (1008, f_wince, {**p_b5, "spine": (-3.5, -1.9, 4.0), "neck": (-2.1, 1.1, 1.6), "head": (-5.8, 3.4, 6.4), "eye_p": 5.0, "jaw": 6.2, "lid": (-1.2, 1.5), "arm_l": a_b5_rec_l, "arm_r": a_b5_rec_r, "hand_l": "recoil_lift", "hand_r": "recoil_lift", "root_off": (0.0, 0.043, -0.014), "breath": -0.90}),
        (1030, f_dread2, {**p_b5, "spine": (0.8, -0.6, 1.2), "head": (1.6, 0.8, 2.0), "eye_p": 6.2, "jaw": 5.2, "lid": (-1.6, 0.0), "root_off": (0.0, 0.016, -0.005), "breath": 0.45}),
        # Beat 6 (1039..1176): Sand drains out beneath his chin -> hands grounded on bench as torso leans forward
        (1046, f_dread2, {**p0, "spine": (1.8, -0.3, 0.6), "head": (3.4, 0.4, 1.2), "eye_p": 7.2, "jaw": 5.6, "lid": (-1.6, 0.0), "arm_l": a_brace[0], "arm_r": a_brace[1], "hand_l": "bench_brace", "hand_r": "bench_brace", "root_off": (-0.015, 0.012, -0.003), "breath": -0.70}),
        *_blink(1082, f_drain, {**p0, "spine": (3.2, 0.0, 0.4), "head": (6.0, -0.3, 0.8), "eye_p": 8.4, "jaw": 4.6, "lid": (-1.5, 0.0), "root_off": (0.0, 0.006, 0.0), "breath": 0.50}),
        (1124, f_drain, {**p0, "spine": (4.4, 0.0, 0.4), "head": (8.2, -0.5, 0.6), "eye_p": 9.4, "jaw": 3.4, "lid": (-1.4, 0.0), "breath": -0.45}),
        (1170, f_shock_dp, {**p_dp, "head": (9.4, -0.1, 0.8), "eye_p": 9.6, "jaw": 2.2, "breath": 0.35}),
        # Beat 7A (1177..1296): Continuous lean-in, shoulder droop & right hand sliding forward onto deflated sack!
        (1182, f_shock_dp, {**p_dp, "spine": (4.2, 0.0, 0.6), "head": (9.2, 0.2, 1.0), "eye_p": 9.2, "jaw": 2.0, "root_off": (0.0, 0.002, 0.0), "breath": -0.40}),
        (1204, f_shock_dp, {**p_dp, "spine": (5.4, 0.0, 0.8), "head": (10.6, 0.6, 1.5), "eye_p": 9.4, "jaw": 1.6, "lid": (-2.0, 0.0), "root_off": (0.0, -0.008, -0.005), "breath": 0.45}),
        *_blink(1240, f_deadpan, {**p_dp, "spine": (7.2, -0.4, -0.4), "head": (11.6, -0.3, -0.8), "eye_p": 9.6, "eye_yaw": -1.2, "jaw": 0.0, "arm_l": a_7l_slump, "arm_r": a_7r_mid, "hand_r": "sack_edge", "root_off": (0.0, -0.017, -0.012), "breath": -0.45}),
        (1260, f_deadpan, {**p_dp, "spine": (8.4, -0.7, -1.2), "neck": (-0.6, 0.0, -1.2), "head": (12.2, -0.8, -2.6), "eye_p": 9.2, "eye_yaw": -2.8, "jaw": 0.0, "arm_l": a_7l_slump, "arm_r": a_7r_mid, "hand_r": "sack_edge", "root_off": (0.0, -0.022, -0.016), "breath": 0.40}),
        (1288, f_deadpan, {**p_dp, "spine": (7.4, -0.8, -1.8), "neck": (-0.6, 0.0, -2.0), "head": (10.0, -1.2, -4.5), "eye_p": 7.8, "eye_yaw": -4.0, "jaw": 0.0, "arm_l": a_7l_slump, "arm_r": a_7r_sack, "hand_r": "sack_rest", "root_off": (0.0, -0.020, -0.015), "breath": -0.35}),
        # Beat 7B (1297..1440): Direct eye contact (eye_yaw=0.0!), relaxed shoulders, warm smirk, flat right hand on burlap
        (1297, f_glance, {**p_side, "spine": (4.0, -0.4, -3.8), "neck": (-1.5, 0.0, -6.4), "head": (-6.8, -0.9, -16.8), "eye_p": -4.8, "eye_yaw": 0.0, "breath": -0.30}),
        *_blink(1328, f_glance, {**p_side, "eye_yaw": 0.0, "breath": 0.45}),
        (1360, f_glance, {**p_side, "spine": (3.8, -0.4, -4.0), "neck": (-1.6, 0.0, -6.6), "head": (-7.2, -1.0, -17.2), "eye_p": -5.0, "eye_yaw": 0.0, "lid": (-1.6, 0.0), "breath": -0.40}),
        (1410, f_glance, {**p_side, "spine": (3.7, -0.4, -4.1), "neck": (-1.6, 0.0, -6.6), "head": (-7.0, -1.0, -17.0), "eye_p": -5.0, "eye_yaw": 0.0, "lid": (-1.6, 0.0), "breath": 0.50}),
        (tf, f_glance, {**p_side, "spine": (3.6, -0.4, -4.0), "neck": (-1.6, 0.0, -6.6), "head": (-7.0, -1.0, -17.0), "eye_p": -5.0, "eye_yaw": 0.0, "lid": (-1.6, 0.0), "breath": -0.30}),
    ]
    return sorted(beats, key=lambda x: x[0])


def build_hero_acting(scene: Any, col: Any, eye_catchlight: Any = None, eyes_only_col: Any = None) -> dict[str, Any]:
    """Load Goyal Hero Master raised +13cm behind sandbag, grounded bench/sack IK, 10:30 catchlight & strict beat hide."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    _ensure_bones_disconnected(rig)
    rig_ik.force_rigify_fk_arms(rig)

    tgt_eyes = (float(C.HERO_EYES_WORLD[0]), float(C.HERO_EYES_WORLD[1]), float(C.HERO_EYES_WORLD[2]) + _HERO_EYE_LIFT_Z)
    base_pos = _calibrate_crouch_base_pos(rig, tgt_eyes)
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update()
    pq, beats = {}, _build_timeline_beats()
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv

    tf = int(C.TOTAL_FRAMES)
    vis_wins = [(int(C.BEATS["1B_BRICK_VS_BAG"][0]), int(C.BEATS["1B_BRICK_VS_BAG"][1])), (int(C.BEATS["5_REPEAT_HOLE"][0]), tf)]
    undershirt = hero.get("undershirt")
    all_hero = {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True

    eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(scene, col, rig, tgt_eyes, eyes, list(hero.get("tear_meniscus") or ()), eye_catchlight, eyes_only_col, tf)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "eye_mid": eye_mid,
        "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
