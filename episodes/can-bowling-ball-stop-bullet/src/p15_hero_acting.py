"""p15_hero_acting.py — S3-15 QA2 Hero Rig, Flush Ball Grip IK, Grounded Shoes, Clear-Lid Smirk & 10:30 Catchlight (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc, p15_contract as C, p15_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_STAND_LEG_L, _STAND_LEG_R = (-4.5, 0.0, 2.5, 8.5, -4.0), (-4.5, 0.0, -2.5, 8.5, -4.0)
_BRACE_LEG_L, _BRACE_LEG_R = (-8.5, 0.0, 3.5, 16.0, -7.5), (-8.5, 0.0, -3.5, 16.0, -7.5)
_FLINCH_LEG_L, _FLINCH_LEG_R = (-20.0, 0.0, 5.0, 38.0, -16.0), (-18.5, 0.0, -5.0, 35.0, -15.0)

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/can-bowling-ball-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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

def _configure_eye_catchlight(
    scene: Any, col: Any, rig: Any, tgt_eyes: tuple[float, float, float],
    eyes: Any, tear_m: list[Any], eye_catchlight: Any, eyes_only_col: Any, tf: int,
) -> tuple[Vector, list[str], Any]:
    """Link eyes to LL_P15_EyesOnly & dynamically track 135W off-axis 10:30 specular catchlight (<28 deg) on 1B/3B/5B/6C."""
    if isinstance(eyes_only_col, str): ll_col = bpy.data.collections.get(eyes_only_col) or bpy.data.collections.new(eyes_only_col)
    elif eyes_only_col is not None: ll_col = eyes_only_col
    else: ll_col = bpy.data.collections.get("LL_P15_EyesOnly") or bpy.data.collections.new("LL_P15_EyesOnly")
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P15_EyeCatchlight") or bpy.data.objects.get("Light_P15_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P15_EyeCatchlight", bpy.data.lights.new("L_P15_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 135.0, (0.99, 0.99, 1.00), "SQUARE", 0.030
    if hasattr(ld, "spread"): ld.spread = math.radians(48.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    track_fs = (1, 77, 84, 110, 118, 150, 174, 649, 660, 668, 678, 702, 1045, 1054, 1056, 1068, 1098, 1132, 1164, 1188, 1369, 1380, 1386, 1395, 1410, 1422, tf)
    eye_mid_ref, up_w = Vector(tgt_eyes), Vector((0.0, 0.0, 1.0))
    for fr in track_fs:
        if scene is not None: scene.frame_set(int(fr))
        bpy.context.view_layer.update()
        if el and er:
            el_h, er_h = rig.matrix_world @ el.head, rig.matrix_world @ er.head; em = (el_h + er_h) * 0.5
            e_fwd = (((rig.matrix_world @ el.tail) - el_h).normalized() + ((rig.matrix_world @ er.tail) - er_h).normalized()).normalized()
        else: em, e_fwd = Vector(tgt_eyes), Vector((0.0, -1.0, 0.0))
        if fr == 84: eye_mid_ref = em.copy()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_fwd = -v_cam
        cam_r = cam_fwd.cross(up_w); cam_r = cam_r.normalized() if cam_r.length > 1e-5 else Vector((1.0, 0.0, 0.0))
        cam_u = cam_r.cross(cam_fwd).normalized()
        n_1030 = (e_fwd + (0.17 if fr >= 1369 else 0.18) * cam_u - (0.11 if fr >= 1369 else 0.14) * cam_r).normalized()
        l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        if l_dir.dot(e_fwd) < 0.20: l_dir = (e_fwd + 0.25 * cam_u - 0.18 * cam_r).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * 0.62, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    for fr, en, sz in ((1, 135.0, 0.030), (77, 220.0, 0.036), (174, 220.0, 0.036), (175, 135.0, 0.030), (1369, 95.0, 0.028), (tf, 95.0, 0.028)):
        ld.energy, ld.size = en, sz; ld.keyframe_insert("energy", frame=fr); ld.keyframe_insert("size", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT")
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(174, 702, 1188))
    for fnm in ("L_P15_BallKey", "L_P15_MacroFill"):  # Gate frontal flat fill off on hero close-ups (3B & 6C) for Rembrandt side key/rim
        if (fo := bpy.data.objects.get(fnm)) is not None: SA.keyframe_visibility(fo, [(1, 648), (703, 1368)], total_frames=tf)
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
        pb_lt.rotation_mode = "QUATERNION"; pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.62, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update(); q_d = _delta()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized(); bpy.context.view_layer.update()

def _solve_arm_ik_world(
    rig: Any, side: str, tgt_w: tuple[float, float, float], pole_w: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float],
    hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
) -> None:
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

def _apply_ball_cup_fingers(rig: Any, side: str, f: int) -> None:
    """Wrap all 5 fingers naturally onto BALL_CENTER_WORLD checking all 3 phalanx joints + tip (zero clip / zero splay)."""
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    bc, r_tgt, mw = Vector(C.BALL_CENTER_WORLD), float(C.BALL_RAD) + 0.0110, rig.matrix_world.copy()
    specs = ((1, -16.0, (0.32, 0.38, 0.30)), (2, 2.5, (0.34, 0.38, 0.28)), (3, 0.5, (0.36, 0.38, 0.26)), (4, -1.5, (0.36, 0.38, 0.26)), (5, -4.0, (0.34, 0.38, 0.28)))
    for idx, sp_deg, ratios in specs:
        pbs = [rig.pose.bones.get(f"finger{idx}-{seg}.{s}") for seg in (1, 2, 3)]
        if any(pb is None for pb in pbs) or pbs[0].parent is None: continue
        m_p0 = pbs[0].parent.matrix.copy()
        rels = (pbs[0].parent.bone.matrix_local.inverted() @ pbs[0].bone.matrix_local, pbs[0].bone.matrix_local.inverted() @ pbs[1].bone.matrix_local, pbs[1].bone.matrix_local.inverted() @ pbs[2].bone.matrix_local)
        lens, sp_rad = tuple(pb.bone.length for pb in pbs), math.radians(sp_deg * sgn)
        def _eval_min_clear(tot_deg: float) -> float:
            m, d_min = m_p0, 9.0
            for seg, (rat, rel, ln) in enumerate(zip(ratios, rels, lens), start=1):
                m = m @ rel @ Euler((math.radians(tot_deg * rat), 0.0, sp_rad if seg == 1 else 0.0), "XYZ").to_matrix().to_4x4()
                for frac in ((0.55, 1.0) if seg == 3 else (1.0,)): d_min = min(d_min, ((mw @ (m @ Vector((0.0, ln * frac, 0.0)))) - bc).length - r_tgt)
            return d_min
        lo, hi = 4.0, 88.0; d_lo, d_hi = _eval_min_clear(lo), _eval_min_clear(hi); best = lo if d_lo <= 0.0 else (hi if d_hi >= 0.0 else lo)
        if d_lo > 0.0 and d_hi < 0.0:
            for _ in range(11):
                mid = 0.5 * (lo + hi); d_mid = _eval_min_clear(mid)
                if d_mid >= 0.0: lo, d_lo, best = mid, d_mid, mid
                else: hi, d_hi = mid, d_mid
        for seg, (pb, rat) in enumerate(zip(pbs, ratios), start=1):
            pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(best * rat), 0.0, sp_rad if seg == 1 else 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))

def _apply_guard_fingers(rig: Any, side: str, f: int) -> None:
    """Tense curled protective guard fingers (zero stiff splayed jazz-hands during blast recoil)."""
    s = "L" if side.upper().startswith("L") else "R"
    for idx, deg in ((2, 48.0), (3, 56.0), (4, 62.0), (5, 68.0)):
        for seg, mult in ((1, 0.72), (2, 1.05), (3, 0.78)):
            if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg * mult), 0.0, 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, deg in ((1, 24.0), (2, 36.0), (3, 30.0)):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg), 0.0, 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))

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
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))), ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): _set_q(rig, bn, rx, ry, rz, f, pq)
    for side, hkey in (("l", kw.get("hand_l", "relaxed")), ("r", kw.get("hand_r", "relaxed"))):
        if hkey not in ("ball_cup", "guard"): mc.apply_hand_gesture(rig, side, hkey, frame=int(f))
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3])
    for side, hkey in (("l", kw.get("hand_l", "relaxed")), ("r", kw.get("hand_r", "relaxed"))):
        if hkey == "ball_cup": _apply_ball_cup_fingers(rig, side, f)
        elif hkey == "guard": _apply_guard_fingers(rig, side, f)
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)

def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float] | None = None, pl: tuple[float, float, float] | None = None) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav; hl = (fl, pl) if (fl and pl) else None
    hr = ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])) if (fl and pl) else None
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), hl), ((-x, y, z), (-px, py, pz), (cx, cy, cz), hr))

def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]

def _build_timeline_beats() -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf = int(C.TOTAL_FRAMES)
    # Natural side-cup 15-lb ball grip IK: palms flush on lower-side cheeks (zero clipping even post-ROM twist clamping!)
    a_ball = _ap(0.128, 0.838, 1.186, 0.33, 1.11, 1.05, (5.5, 2.5, 4.0), (-0.040, -0.940, 0.340), (-0.880, -0.080, 0.460))
    a_ball_tight = _ap(0.126, 0.836, 1.184, 0.32, 1.10, 1.06, (6.5, 3.0, 4.5), (-0.040, -0.940, 0.340), (-0.880, -0.080, 0.460))
    # Clear blast recoil hands (pulled completely clear of exploding halves at f1056 & f1068!)
    a_snap = _ap(0.285, 0.985, 1.285, 0.40, 1.16, 1.10, (10.5, 5.5, 4.5), (-0.14, -0.78, 0.61), (-0.64, -0.42, 0.64))
    a_blast = (
        ((0.350, 1.060, 1.355), (0.44, 1.22, 1.10), (13.0, -7.5, -5.0), ((-0.16, -0.70, 0.70), (-0.52, -0.58, -0.62))),
        ((-0.335, 1.045, 1.305), (-0.42, 1.21, 1.08), (12.0, 7.0, 4.5), ((0.16, -0.72, 0.67), (0.54, -0.56, -0.62))),
    )
    a_stun = _ap(0.320, 1.085, 1.175, 0.43, 1.24, 1.10, (6.5, 2.5, 3.0), (0.06, -0.92, 0.38), (-0.88, 0.18, 0.44))
    a_after = (
        ((0.290, 1.095, 1.075), (0.42, 1.26, 1.12), (4.0, -2.0, -2.5), ((-0.08, -0.92, -0.38), (-0.90, 0.16, -0.40))),
        ((-0.275, 1.080, 1.035), (-0.41, 1.26, 1.12), (3.5, 2.0, 2.5), ((0.08, -0.92, -0.38), (0.90, 0.16, -0.40))),
    )
    a_hips = _ap(0.265, 1.145, 0.960, 0.40, 1.29, 1.14, (2.0, 2.0, 2.5), (-0.12, -0.88, -0.45), (-0.92, 0.15, -0.35))
    a_payoff = _ap(0.205, 1.155, 0.805, 0.225, 1.240, 1.080, (0.0, -7.5, -2.0), (0.0, -0.15, -0.99), (-0.98, 0.12, -0.10))

    f_brace1 = {"FACS_BrowFurrow": 0.56, "FACS_LipPress": 0.48, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10, "FACS_NeckTension": 0.52, "FACS_NostrilFlare": 0.26, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_brace2 = {"FACS_BrowFurrow": 0.72, "FACS_LipPress": 0.62, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08, "FACS_NeckTension": 0.68, "FACS_NostrilFlare": 0.36, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_dread1 = {"FACS_EyeWide_L": 0.62, "FACS_EyeWide_R": 0.62, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.60, "FACS_JawOpen_Gasp": 0.46, "FACS_NostrilFlare": 0.48, "FACS_NeckTension": 0.64, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_dread2 = {"FACS_EyeWide_L": 0.74, "FACS_EyeWide_R": 0.74, "FACS_BrowUp_Inner": 0.90, "FACS_BrowUp_Outer": 0.74, "FACS_JawOpen_Gasp": 0.58, "FACS_NostrilFlare": 0.58, "FACS_NeckTension": 0.78, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_blast = {"FACS_EyeWide_L": 0.88, "FACS_EyeWide_R": 0.88, "FACS_BrowUp_Inner": 0.96, "FACS_BrowUp_Outer": 0.84, "FACS_JawOpen_Gasp": 0.76, "FACS_NostrilFlare": 0.72, "FACS_NeckTension": 0.88, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_stun = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.68, "FACS_BrowUp_Outer": 0.46, "FACS_JawOpen_Gasp": 0.40, "FACS_NostrilFlare": 0.36, "FACS_NeckTension": 0.42, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_smirk1 = {"FACS_Smirk_Cheeky": 0.46, "FACS_Smile_Big": 0.0, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_BrowFurrow": 0.16, "FACS_BrowUp_Outer": 0.20, "FACS_BrowUp_Inner": 0.06, "FACS_LipPress": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_CrossEyed_Squint": 0.0}
    f_smirk2 = {"FACS_Smirk_Cheeky": 0.62, "FACS_Smile_Big": 0.0, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_BrowFurrow": 0.14, "FACS_BrowUp_Outer": 0.24, "FACS_BrowUp_Inner": 0.08, "FACS_LipPress": 0.12, "FACS_LipPart_Teeth": 0.0, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_CrossEyed_Squint": 0.0}

    p_brace = dict(spine=(3.2, 0.0, 0.0), neck=(1.0, 0.0, 0.0), head=(3.8, 0.0, 1.5), jaw=0.0, eye_p=4.5, eye_yaw=-1.5, lid=(-1.6, 1.2), arm_l=a_ball[0], arm_r=a_ball[1], hand_l="ball_cup", hand_r="ball_cup", leg_l=_BRACE_LEG_L, leg_r=_BRACE_LEG_R)
    p_dread = dict(spine=(-3.8, -0.8, 1.5), neck=(-1.5, 0.0, 1.0), head=(-2.8, 1.0, 3.5), jaw=6.0, eye_p=3.5, eye_yaw=-2.5, lid=(-5.2, 1.8), arm_l=a_ball_tight[0], arm_r=a_ball_tight[1], hand_l="ball_cup", hand_r="ball_cup", leg_l=_BRACE_LEG_L, leg_r=_BRACE_LEG_R, root_off=(0.0, 0.024, -0.008))
    p_flinch = dict(spine=(-12.5, -3.5, -7.5), neck=(-4.5, 1.4, 3.5), head=(-8.2, 3.2, 8.0), jaw=7.2, eye_p=-3.2, eye_yaw=-2.5, lid=(-6.0, 1.8), arm_l=a_blast[0], arm_r=a_blast[1], hand_l="guard", hand_r="guard", leg_l=_FLINCH_LEG_L, leg_r=_FLINCH_LEG_R, root_off=(-0.042, 0.135, 0.026))
    p_smirk = dict(spine=(0.6, 0.0, 2.5), neck=(-0.4, 0.0, 3.0), head=(-0.8, -1.2, 8.2), jaw=0.0, eye_p=-1.8, eye_yaw=6.6, lid=(-1.8, 0.8), arm_l=a_payoff[0], arm_r=a_payoff[1], hand_l="relaxed", hand_r="relaxed", leg_l=_STAND_LEG_L, leg_r=_STAND_LEG_R, root_off=(0.0, 0.026, 0.0))

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_brace1, {**p_brace, "breath": -0.45}),
        (77, f_brace1, {**p_brace, "spine": (2.6, 0.0, -0.8), "head": (3.2, 0.4, 2.2), "breath": -0.50}),
        (84, f_brace2, {**p_brace, "spine": (4.2, 0.0, 0.4), "head": (4.6, -0.4, 1.0), "arm_l": a_ball_tight[0], "arm_r": a_ball_tight[1], "breath": -0.80}),
        *_blink(118, f_brace2, {**p_brace, "spine": (4.8, 0.3, 0.8), "head": (5.4, -0.6, 0.5), "eye_p": 5.2, "arm_l": a_ball_tight[0], "arm_r": a_ball_tight[1], "breath": 0.55}),
        (150, f_brace2, {**p_brace, "spine": (5.4, -0.2, 0.0), "head": (6.0, 0.2, 1.4), "eye_p": 5.6, "lid": (-1.2, 1.2), "arm_l": a_ball_tight[0], "arm_r": a_ball_tight[1], "breath": -0.65}),
        (174, f_brace2, {**p_brace, "spine": (4.8, 0.0, 0.4), "head": (5.2, 0.0, 1.2), "eye_p": 5.0, "arm_l": a_ball_tight[0], "arm_r": a_ball_tight[1], "breath": 0.40}),
        (649, f_dread1, {**p_dread, "spine": (-1.5, -0.4, 0.8), "head": (-1.2, 0.5, 2.5), "jaw": 4.2, "breath": -0.65, "root_off": (0.0, 0.012, -0.004)}),
        (660, f_dread2, {**p_dread, "spine": (-4.6, -1.0, 1.8), "head": (-3.6, 1.4, 4.2), "jaw": 6.0, "breath": -0.95, "root_off": (0.0, 0.028, -0.010)}),
        *_blink(678, f_dread2, {**p_dread, "spine": (-5.2, -1.2, 2.2), "head": (-4.0, 1.6, 5.2), "jaw": 5.2, "eye_yaw": -3.2, "breath": 0.50, "root_off": (0.0, 0.032, -0.012)}),
        (692, f_dread2, {**p_dread, "spine": (-6.0, -1.4, 2.6), "head": (-4.6, 1.8, 5.8), "jaw": 6.4, "eye_yaw": -3.6, "breath": -0.70, "root_off": (0.0, 0.036, -0.014)}),
        (702, f_dread2, {**p_dread, "spine": (-5.6, -1.2, 2.4), "head": (-4.2, 1.6, 5.4), "jaw": 6.0, "eye_yaw": -3.0, "breath": 0.45, "root_off": (0.0, 0.034, -0.012)}),
        (1045, f_dread2, {**p_dread, "spine": (-3.5, -0.8, 1.2), "head": (-2.4, 1.0, 3.2), "jaw": 5.6, "breath": -0.75, "root_off": (-0.006, 0.020, 0.086)}),
        (1054, f_dread2, {**p_dread, "spine": (-4.5, -1.0, 1.5), "head": (-3.0, 1.2, 3.8), "jaw": 6.2, "breath": -0.90, "root_off": (-0.012, 0.026, 0.086)}),
        (1056, f_blast, {**p_flinch, "spine": (-7.5, -2.5, -4.5), "neck": (-2.5, 0.8, 2.0), "head": (-5.0, 2.2, 5.5), "jaw": 6.5, "arm_l": a_snap[0], "arm_r": a_snap[1], "breath": -1.00, "root_off": (-0.022, 0.075, 0.048)}),
        (1068, f_blast, {**p_flinch, "breath": 0.40}),
        (1096, f_blast, {**p_flinch, "spine": (-6.5, -1.8, -4.0), "neck": (-1.2, 0.5, 1.5), "head": (-1.5, 1.2, 3.8), "jaw": 5.6, "eye_p": 4.8, "eye_yaw": -1.5, "arm_l": a_stun[0], "arm_r": a_stun[1], "breath": 0.75, "root_off": (-0.032, 0.115, 0.040)}),
        *_blink(1125, f_stun, {**p_flinch, "spine": (-1.0, -0.5, -1.0), "neck": (0.5, 0.2, 0.8), "head": (2.4, -0.6, 2.4), "jaw": 4.4, "eye_p": 7.0, "eye_yaw": -0.5, "arm_l": a_stun[0], "arm_r": a_stun[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_l": _BRACE_LEG_L, "leg_r": _BRACE_LEG_R, "breath": -0.55, "root_off": (-0.018, 0.075, 0.068)}),
        (1140, f_stun, {**p_flinch, "spine": (4.2, 0.8, 2.2), "neck": (2.0, -0.4, 1.2), "head": (5.2, -1.6, 3.8), "jaw": 3.6, "eye_p": 8.2, "eye_yaw": 0.5, "lid": (-3.2, 1.4), "arm_l": a_after[0], "arm_r": a_after[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_l": _STAND_LEG_L, "leg_r": _STAND_LEG_R, "breath": 0.55, "root_off": (-0.006, 0.045, 0.084)}),
        (1164, f_stun, {**p_flinch, "spine": (6.2, 1.2, 3.2), "neck": (2.5, -0.6, 1.6), "head": (6.5, -2.0, 4.4), "jaw": 2.4, "eye_p": 9.0, "eye_yaw": 1.2, "lid": (-2.8, 1.4), "arm_l": a_hips[0], "arm_r": a_hips[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_l": _STAND_LEG_L, "leg_r": _STAND_LEG_R, "breath": -0.45, "root_off": (0.0, 0.036, 0.092)}),
        (1188, f_stun, {**p_flinch, "spine": (5.2, 0.8, 2.6), "neck": (2.0, -0.4, 1.4), "head": (5.8, -1.5, 3.6), "jaw": 1.6, "eye_p": 8.6, "eye_yaw": 1.5, "lid": (-2.4, 1.4), "arm_l": a_hips[0], "arm_r": a_hips[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_l": _STAND_LEG_L, "leg_r": _STAND_LEG_R, "breath": 0.40, "root_off": (0.0, 0.032, 0.094)}),
        (1369, f_smirk1, {**p_smirk, "head": (-0.6, -1.0, 7.8), "eye_p": -1.8, "eye_yaw": 6.4, "breath": -0.45}),
        *_blink(1386, f_smirk2, {**p_smirk, "head": (-0.4, -1.2, 8.2), "eye_p": -2.0, "eye_yaw": 6.8, "jaw": 0.0, "breath": 0.45}),
        (1410, f_smirk2, {**p_smirk, "spine": (0.9, 0.0, 2.8), "head": (1.4, -1.4, 8.6), "eye_p": -2.6, "eye_yaw": 7.0, "jaw": 0.0, "breath": -0.40}),
        (1426, f_smirk2, {**p_smirk, "spine": (0.5, 0.0, 2.5), "head": (-1.0, -1.5, 9.0), "eye_p": -1.6, "eye_yaw": 7.2, "jaw": 0.0, "breath": 0.45}),
        (tf, f_smirk2, {**p_smirk, "spine": (0.6, 0.0, 2.5), "head": (-0.6, -1.3, 8.8), "eye_p": -1.8, "eye_yaw": 6.8, "jaw": 0.0, "breath": 0.30}),
    ]
    return sorted(beats, key=lambda x: x[0])

def build_hero_acting(scene: Any, col: Any, eye_catchlight: Any = None, eyes_only_col: Any = None) -> dict[str, Any]:
    """Load Goyal Hero Master behind bowling ball, apply QA2 shaders, flush ball-grip IK, grounded boots & catchlight."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    _ensure_bones_disconnected(rig); rig_ik.force_rigify_fk_arms(rig)

    tgt_eyes = tuple(C.HERO_EYES_WORLD); el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ"); bpy.context.view_layer.update()

    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    lc_excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection != col]
    try:
        for lc, _ in lc_excl: lc.exclude = True
        for o, _ in saved_vis: o.hide_viewport = True
        bpy.context.view_layer.update()
        pq: dict[str, Quaternion] = {}; beats = _build_timeline_beats()
        for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(174, 702, 1188))
        sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
        if ad is not None and ad.action is not None:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
        eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(scene, col, rig, tgt_eyes, eyes, list(hero.get("tear_meniscus") or ()), eye_catchlight, eyes_only_col, int(C.TOTAL_FRAMES))
    finally:
        for o, hv in saved_vis: o.hide_viewport = hv
        for lc, ex in lc_excl: lc.exclude = ex

    tf = int(C.TOTAL_FRAMES)
    vis_wins = [
        (int(C.BEATS["1B_HERO_SHIELD"][0]), int(C.BEATS["1B_HERO_SHIELD"][1])),
        (649, int(C.BEATS["3_SWAP_RIFLE"][1])),
        (int(C.BEATS["5B_BALL_CLEAVE_EXPLODE"][0]), int(C.BEATS["5B_BALL_CLEAVE_EXPLODE"][1])),
        (int(C.BEATS["6C_DEADPAN_PAYOFF"][0]), tf),
    ]
    undershirt = hero.get("undershirt"); all_hero = {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True

    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "eye_mid": eye_mid,
        "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
