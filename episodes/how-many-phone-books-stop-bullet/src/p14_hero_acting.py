"""p14_hero_acting.py — S3-14 QA3 Standing Hero Rig, Tracked 10:30 Eye Catchlight, Beat 1C/2/4B/5 Hide & Acting (<= 350L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master  # noqa: E402
import goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc  # noqa: E402
import p14_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_STAND_LEG_L, _STAND_LEG_R = (-4.0, 0.0, 2.5, 7.5, -3.5), (-4.0, 0.0, -2.5, 7.5, -3.5)


def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend", Path("/opt/newton_repo/episodes/how-many-phone-books-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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
    eyes: Any, tear_m: list[Any], eye_ll_col: Any, tf: int,
) -> tuple[Vector, list[str]]:
    """Keyframe off-axis 10:30 95W 0.032m Eyes-Only catchlight tracking live eye_mid across 1B, 3, 6A & hunched 6B."""
    ll_col = bpy.data.collections.get(eye_ll_col) if isinstance(eye_ll_col, str) else (eye_ll_col or bpy.data.collections.get("LL_P14_EyesOnly"))
    if ll_col is None: ll_col = bpy.data.collections.new("LL_P14_EyesOnly")
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = bpy.data.objects.get("L_P14_EyeCatchlight") or bpy.data.objects.get("Light_P14_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P14_EyeCatchlight", bpy.data.lights.new("L_P14_EyeCatchlight", type="AREA"))
        col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 185.0, (0.98, 0.99, 1.00), "SQUARE", 0.042
    if hasattr(ld, "spread"): ld.spread = math.radians(44.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    off_1030 = Vector((-0.56, -0.44, 0.24))
    b3_offs = {
        439: Vector((-0.50, -0.46, -0.14)), 444: Vector((-0.50, -0.46, -0.14)),
        476: Vector((-0.50, -0.44, -0.24)), 504: Vector((-0.48, -0.40, -0.34)),
        534: Vector((-0.48, -0.40, -0.34)), 556: Vector((-0.50, -0.46, 0.02)),
        564: Vector((-0.50, -0.46, 0.02)),
    }
    l_eye.rotation_mode = "XYZ"
    track_fs = tuple(sorted({fr for fr in (1, 90, 166, 172, 182, 192, 439, 444, 476, 504, 534, 556, 564, 565, 650, 1195, 1204, 1234, 1268, 1280, 1296, 1312, 1326, tf) if fr <= tf}))
    eye_mid_90 = Vector(tgt_eyes)
    for fr in track_fs:
        if scene is not None: scene.frame_set(int(fr))
        bpy.context.view_layer.update()
        em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(tgt_eyes)
        if fr == 90: eye_mid_90 = em.copy()
        off = b3_offs.get(int(fr), off_1030)
        l_eye.location, l_eye.rotation_euler = em + off, (-off).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr))
        l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(192, 564))
    return eye_mid_90, linked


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
    q_d = _delta()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"
        pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.30, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update(); q_d = _delta()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized()
    bpy.context.view_layer.update()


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


def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> None:
    rig.location = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0)))
    rig.keyframe_insert("location", frame=int(f))
    for side, leg in (("L", kw.get("leg_l", _STAND_LEG_L)), ("R", kw.get("leg_r", _STAND_LEG_R))):
        _set_q(rig, f"upperleg01.{side}", leg[0], leg[1], leg[2], f, pq)
        _set_q(rig, f"lowerleg01.{side}", leg[3], 0.0, 0.0, f, pq); _set_q(rig, f"foot.{side}", leg[4], 0.0, 0.0, f, pq)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8))
    lid = kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))),
        ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
        ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ):
        _set_q(rig, bn, rx, ry, rz, f, pq)
    mc.apply_hand_gesture(rig, "l", kw.get("hand_l", "relaxed"), frame=int(f))
    mc.apply_hand_gesture(rig, "r", kw.get("hand_r", "relaxed"), frame=int(f))
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])):
        _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3])
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float] | None = None, pl: tuple[float, float, float] | None = None, dx: float = 0.0, dz: float = 0.0) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav; hl = (fl, pl) if (fl and pl) else None
    hr = ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])) if (fl and pl) else None
    return (((x + dx, y, z + dz), (px + dx, py, pz + dz), (cx, -cy, -cz), hl), ((-x + dx, y, z + dz), (-px + dx, py, pz + dz), (cx, cy, cz), hr))


def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]


def _build_timeline_beats(C: Any) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    # Beat 1B/1C: Arms clear of books/tape (|X|>0.22); Beat 3: Flush side-press Z=1.238 (between straps 1.164 & 1.316)
    a_hips = _ap(0.285, 1.255, 1.015, 0.44, 1.39, 1.16, (2.0, 2.0, 2.5), (-0.12, -0.88, -0.45), (-0.92, 0.15, -0.35))
    a_flnc = (
        ((0.365, 1.220, 1.165), (0.50, 1.38, 1.15), (9.0, -5.5, -5.0), ((0.18, -0.92, -0.34), (-0.95, 0.12, -0.26))),
        ((-0.355, 1.170, 1.275), (-0.50, 1.34, 1.17), (12.0, 6.5, 6.0), ((-0.22, -0.78, 0.58), (0.94, 0.14, 0.28))),
    )
    a_1c1 = _ap(0.310, 1.225, 1.075, 0.46, 1.36, 1.15, (4.5, 3.0, 3.0), (-0.10, -0.92, -0.35), (-0.94, 0.14, -0.28))
    a_1c2 = (
        ((0.345, 1.225, 1.145), (0.49, 1.37, 1.16), (8.0, -5.0, -4.5), ((0.14, -0.92, -0.35), (-0.95, 0.12, -0.26))),
        ((-0.340, 1.185, 1.235), (-0.49, 1.34, 1.17), (10.5, 5.5, 5.5), ((-0.20, -0.82, 0.52), (0.94, 0.14, 0.26))),
    )
    _side = lambda wx, wy=0.976, wz=1.256: _ap(wx, wy, wz, wx + 0.22, 1.24, 1.18, (6.0, 4.0, 4.0), (0.00, -0.998, 0.04), (-0.998, 0.00, 0.04))
    a_b3_0, a_b3_1 = _side(0.194, 0.980, 1.258), _side(0.188, 0.976, 1.256)
    a_b3_2, a_b3_3 = _side(0.187, 0.974, 1.255), _side(0.189, 0.974, 1.255)
    a_prod = _side(0.195, 1.040, 1.228)

    f_conf = {"FACS_Smirk_Cheeky": 0.34, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk1 = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.62, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.50, "FACS_NeckTension": 0.66, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk2 = {"FACS_EyeWide_L": 0.68, "FACS_EyeWide_R": 0.68, "FACS_BrowUp_Inner": 0.90, "FACS_BrowUp_Outer": 0.76, "FACS_JawOpen_Gasp": 0.62, "FACS_NostrilFlare": 0.64, "FACS_NeckTension": 0.80, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_br1 = {"FACS_BrowFurrow": 0.46, "FACS_LipPress": 0.40, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_NeckTension": 0.44, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_br2 = {"FACS_BrowFurrow": 0.86, "FACS_LipPress": 0.66, "FACS_NoseScrunch": 0.28, "FACS_EyeWide_L": 0.0, "FACS_EyeWide_R": 0.0, "FACS_NeckTension": 0.76, "FACS_NostrilFlare": 0.42, "FACS_CheekSquint_L": 0.16, "FACS_CheekSquint_R": 0.16}
    f_br3 = {"FACS_BrowFurrow": 0.28, "FACS_Smirk_Cheeky": 0.34, "FACS_LipPress": 0.22, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_grin = {"FACS_Smile_Big": 0.50, "FACS_Smirk_Cheeky": 0.38, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.22, "FACS_LipPart_Teeth": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_strn = {"FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_BrowFurrow": 0.30, "FACS_BrowUp_Inner": 0.22, "FACS_Smirk_Cheeky": 0.28, "FACS_Smile_Big": 0.16, "FACS_NoseScrunch": 0.10, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_LipPress": 0.22, "FACS_LipPart_Teeth": 0.10, "FACS_NeckTension": 0.54, "FACS_NostrilFlare": 0.28}

    p_base = dict(spine=(1.0, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.2, 0.0, 3.0), jaw=0.0, eye_p=2.0, eye_yaw=-1.5, lid=(-1.5, 0.0), arm_l=a_hips[0], arm_r=a_hips[1], hand_l="relaxed", hand_r="relaxed")
    p_flnc = dict(spine=(-8.5, -2.5, -4.0), neck=(-2.5, 0.0, 2.5), head=(-5.0, 2.0, 6.5), jaw=6.5, eye_p=4.5, eye_yaw=-2.5, lid=(-6.0, 0.6), arm_l=a_flnc[0], arm_r=a_flnc[1], hand_l="relaxed", hand_r="shock", root_off=(0.0, 0.045, -0.015))
    p_brce = dict(spine=(4.0, 0.0, 0.0), neck=(1.0, 0.0, 0.0), head=(6.0, 0.0, 4.0), jaw=0.0, eye_p=7.5, eye_yaw=-4.0, lid=(0.4, 0.0), arm_l=a_b3_0[0], arm_r=a_b3_0[1], hand_l="present", hand_r="present", leg_l=(-7.5, 0.0, 3.5, 14.5, -7.0), leg_r=(-7.5, 0.0, -3.5, 14.5, -7.0))
    p_grin = dict(spine=(1.8, 0.0, 0.0), neck=(1.0, 0.0, 1.5), head=(7.2, 0.5, 4.8), jaw=1.0, eye_p=9.2, eye_yaw=-2.5, lid=(-2.2, 0.0), arm_l=a_prod[0], arm_r=a_prod[1], hand_l="present", hand_r="present", root_off=(0.0, 0.055, 0.0))

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_conf, {**p_base, "breath": -0.45}), (45, f_conf, {**p_base, "breath": 0.55}),
        # 1B (79..192): Confident stance -> unmistakable impact recoil & flinch at two_books_hit=172
        (80, f_conf, {**p_base, "spine": (0.6, 0.0, -1.0), "head": (1.0, 0.5, 4.0), "breath": -0.50}),
        *_blink(124, f_conf, {**p_base, "spine": (1.4, 0.0, 0.6), "head": (2.0, -0.5, 3.0), "breath": 0.65, "eye_p": 3.0}),
        (166, f_conf, {**p_base, "spine": (1.2, 0.0, 0.0), "head": (2.2, 0.0, 2.5), "breath": -0.55, "eye_p": 3.8}),
        (172, f_shk1, {**p_flnc, "breath": -0.95}),
        (182, f_shk2, {**p_flnc, "spine": (-9.5, -2.8, -4.5), "head": (-5.8, 2.4, 7.5), "jaw": 7.0, "breath": 0.45}),
        (190, f_shk1, {**p_flnc, "spine": (-6.0, -1.6, -2.8), "head": (-3.0, 1.4, 5.2), "jaw": 5.2, "breath": 0.70}),
        # 1C (193..342): Dynamic head turn, eye track & escalating startled recoil across f224..316 (ZERO statue freeze!)
        (196, f_br1, {**p_base, "spine": (2.0, 0.0, -2.0), "head": (5.5, 0.0, -4.5), "eye_p": 6.5, "eye_yaw": -4.5, "arm_l": a_1c1[0], "arm_r": a_1c1[1], "breath": -0.45}),
        (224, f_shk1, {**p_base, "spine": (-3.5, -1.2, -2.8), "head": (3.0, 1.5, 1.5), "jaw": 4.2, "eye_p": 8.0, "eye_yaw": -5.5, "lid": (-4.5, 0.4), "arm_l": a_1c1[0], "arm_r": a_1c1[1], "root_off": (0.0, 0.018, -0.006), "breath": -0.80}),
        *_blink(256, f_shk1, {**p_base, "spine": (-5.5, -1.8, -4.2), "head": (1.8, 2.0, 6.2), "jaw": 5.0, "eye_p": 7.4, "eye_yaw": 2.5, "arm_l": a_1c2[0], "arm_r": a_1c2[1], "root_off": (0.0, 0.028, -0.009), "breath": 0.55}),
        (276, f_shk1, {**p_base, "spine": (-6.5, -2.2, -5.2), "head": (0.8, 2.4, 8.8), "jaw": 5.6, "eye_p": 7.0, "eye_yaw": 5.2, "lid": (-5.2, 0.5), "arm_l": a_1c2[0], "arm_r": a_1c2[1], "root_off": (0.0, 0.032, -0.011), "breath": -0.65}),
        (316, f_shk2, {**p_flnc, "spine": (-9.8, -3.0, -6.5), "head": (-4.2, 3.0, 11.8), "jaw": 6.8, "eye_p": 5.0, "eye_yaw": 7.5, "root_off": (0.0, 0.044, -0.014), "breath": -0.90}),
        (340, f_shk1, {**p_flnc, "spine": (-7.2, -2.0, -4.8), "head": (-2.0, 2.0, 9.2), "jaw": 5.0, "eye_p": 5.4, "eye_yaw": 5.5, "root_off": (0.0, 0.032, -0.010), "breath": 0.60}),
        # 2 (343..438): Smooth rewind recovery
        (388, f_shk1, {**p_base, "spine": (-2.5, -0.8, -1.5), "head": (0.5, 0.8, 4.5), "jaw": 2.6, "eye_p": 4.0, "breath": 0.45}),
        *_blink(412, f_conf, {**p_base, "spine": (0.6, 0.0, 0.0), "jaw": 0.6, "eye_p": 2.5, "breath": -0.45}),
        # 3 (439..564): Left palm/fingers flush on outer book side (Z=1.238, zero air gap / strap clip) + clear f504->f556 effort shift!
        (444, f_br1, {**p_brce, "spine": (3.2, 0.0, 0.0), "head": (5.5, 0.0, 4.5), "eye_p": 7.0, "eye_yaw": -4.0, "arm_l": a_b3_0[0], "arm_r": a_b3_0[1], "root_off": (0.0, 0.018, -0.012), "breath": 0.55}),
        *_blink(476, f_br1, {**p_brce, "spine": (5.0, 0.5, 1.5), "head": (8.5, -1.0, 6.0), "eye_p": 9.5, "eye_yaw": -5.5, "arm_l": a_b3_1[0], "arm_r": a_b3_1[1], "root_off": (0.0, 0.020, -0.014), "breath": -0.60}),
        (504, f_br2, {**p_brce, "spine": (7.2, 0.8, 2.2), "head": (11.5, -1.8, 6.8), "eye_p": 11.0, "eye_yaw": -6.2, "lid": (1.5, 0.4), "arm_l": a_b3_1[0], "arm_r": a_b3_1[1], "root_off": (0.0, 0.022, -0.016), "breath": -0.75}),
        (534, f_br2, {**p_brce, "spine": (8.2, 0.0, 0.5), "head": (13.0, 0.4, 2.5), "jaw": 1.5, "eye_p": 10.0, "eye_yaw": -2.5, "lid": (1.8, 0.5), "arm_l": a_b3_2[0], "arm_r": a_b3_2[1], "root_off": (0.0, 0.024, -0.018), "breath": 0.65}),
        (556, f_br3, {**p_brce, "spine": (3.2, 0.0, -1.2), "head": (2.5, 1.2, -1.5), "jaw": 0.0, "eye_p": 3.5, "eye_yaw": 1.5, "lid": (-1.8, 0.0), "arm_l": a_b3_3[0], "arm_r": a_b3_3[1], "root_off": (0.0, 0.026, -0.014), "breath": -0.45}),
        (564, f_br3, {**p_brce, "spine": (2.8, 0.0, -1.0), "head": (2.2, 1.0, -1.2), "eye_p": 3.2, "eye_yaw": 1.2, "lid": (-1.8, 0.0), "arm_l": a_b3_3[0], "arm_r": a_b3_3[1], "root_off": (0.0, 0.026, -0.014), "breath": 0.40}),
        # 4A (565..650) + hidden 4B..5 (651..1194): keep rig continuous while hidden, ready for Beat 6A reveal
        (650, f_br1, {**p_brce, "arm_l": a_b3_3[0], "arm_r": a_b3_3[1], "root_off": (0.0, 0.026, -0.014), "breath": 0.45}),
        (1194, f_grin, {**p_grin, "breath": 0.40}),
        # 6A (1195..1272): Relieved proud grin (EyeWide=0.22, CheekSquint=0), stepped back Y=+0.055m clear of bench!
        (1204, f_grin, {**p_grin, "spine": (2.4, 0.0, 0.0), "head": (7.5, 0.4, 4.5), "jaw": 1.2, "eye_p": 9.6, "breath": -0.55}),
        *_blink(1234, f_grin, {**p_grin, "spine": (1.6, 0.0, 0.6), "head": (5.0, 0.8, 5.4), "jaw": 0.8, "eye_p": 7.0, "breath": 0.65}),
        (1268, f_grin, {**p_grin, "spine": (1.2, 0.0, 0.8), "head": (2.6, 0.6, 5.8), "jaw": 0.6, "eye_p": 3.8, "breath": -0.45}),
    ]
    # 6B (1273..1440): Both hands wrap cleanly around OUTSIDE of 38-lb 8-book stack (0 book clip) + open-eyed wry effort!
    for fr in sorted({f for f in (1280, 1296, 1312, 1326, tf) if f <= tf}):
        dz, dx = C.hero_heavy_walk_offset(fr)
        hw = C.smoothstep(1280.0, 1336.0, float(fr))
        wob = math.sin(max(0.0, (fr - 1280.0) / 140.0) * math.pi * 4.0) * hw
        step_l = math.sin(C.clamp01((fr - 1284.0) / 42.0) * math.pi) if 1284 <= fr <= 1332 else 0.0
        kb = min(34.0, 11.5 + max(0.0, -dz) * 245.0)
        ll_x, lr_x = min(35.0, kb + 11.0 * step_l + 3.5 * wob), min(35.0, kb - 3.5 * wob)
        z_bot = float(C.Z_STACK_BASE) + dz
        slump, uw = C.smoothstep(1284.0, 1364.0, float(fr)), C.clamp01((float(fr) - 1284.0) / 140.0)
        dx_s = dx - 0.096 * math.sin(math.radians(-2.2 * math.sin(uw * math.pi * 1.5) * slump)) - 0.052 * math.sin(math.radians(3.2 * math.sin(uw * math.pi * 2.0) * slump))
        # Fingers wrap cleanly outside ±X book walls (ZERO hand clipping into books or harness straps across all frames!)
        a_out = _ap(0.180, 1.060, z_bot + 0.088, 0.40, 1.28, z_bot + 0.04, (9.5 + 5.5 * hw, 5.0, 4.5), (0.15, -0.978, -0.14), (-0.985, -0.15, 0.08), dx=dx_s, dz=0.0)
        kw_h = dict(
            spine=(4.0 + 13.5 * hw, -6.5 * wob, 4.2 * wob), neck=(2.0 + 3.5 * hw, 3.0 * wob, 1.5),
            head=(-1.0 - 4.0 * hw, -4.0 * wob, 5.5 + 4.0 * wob), jaw=0.8 + 1.4 * hw,
            eye_p=2.2 - 0.6 * hw, eye_yaw=-2.0 + 2.2 * wob, lid=(-2.5, 0.0),
            breath=0.80 * math.sin((fr - 1280.0) * 0.14),
            arm_l=a_out[0], arm_r=a_out[1], hand_l="present", hand_r="present",
            leg_l=(-ll_x, 5.0 * wob, 4.0 - 6.5 * hw, ll_x * 1.95, -ll_x * 0.95),
            leg_r=(-lr_x, 5.0 * wob, -4.0 + 6.5 * hw, lr_x * 1.95, -lr_x * 0.95),
            root_off=(dx, 0.055 + 0.025 * hw, dz),
        )
        facs_h = f_grin if fr == 1280 else f_strn
        if fr == 1380: beats.extend(_blink(1386, f_strn, kw_h))
        beats.append((fr, facs_h, kw_h))
    return sorted(beats, key=lambda x: x[0])


def build_hero_acting(scene: Any, col: Any, C: Any, env_root: Any = None, eye_ll_col: Any = None) -> dict[str, Any]:
    """Load pre-baked Goyal Hero Master, apply QA2 shaders, 10:30 catchlight, Beat 4B/5 hide & 10-beat acting."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES):
        hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    _ensure_bones_disconnected(rig)
    rig_ik.force_rigify_fk_arms(rig)

    tgt_eyes = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.245, 1.630)))
    el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    shader_info = hero_shaders.apply_all_p14_hero_shaders(hero)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update()
    pq: dict[str, Quaternion] = {}
    beats = _build_timeline_beats(C)
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv

    # Strictly hide entire hero rig & all meshes/curves across Beat 1C/2 (193..438) and Beat 4A/4B/5 (565..1194)!
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    b1c_0, b3_0 = int(C.BEATS["1C_SIX_BOOKS_RIP"][0]), int(C.BEATS["3_EIGHT_BOOK_STACK"][0])
    f_hide0, f_hide1 = int(C.BEATS["4A_SHOT2_BULLET_CAM"][0]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1])
    vis_wins = [(1, b1c_0 - 1), (b3_0, f_hide0 - 1), (f_hide1 + 1, tf)]
    _PERM_HIDE = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt")
    undershirt = hero.get("undershirt")
    all_hero = {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and (o == undershirt or any(t in o.name.lower() for t in _PERM_HIDE))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        o.animation_data_clear()
        o.hide_render = o.hide_viewport = True

    eye_mid, eye_ll_linked = _configure_eye_catchlight(scene, col, rig, tgt_eyes, eyes, list(hero.get("tear_meniscus") or ()), eye_ll_col, tf)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid,
        "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos, "hidden_window": (f_hide0, f_hide1), "hidden_windows": ((b1c_0, b3_0 - 1), (f_hide0, f_hide1)), "hidden_objs": len(vis_objs)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
