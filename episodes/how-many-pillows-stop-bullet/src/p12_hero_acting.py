"""p12_hero_acting.py — S3-12 V5 Hero Acting: Swing-Twist YXZ 60% Pronation, ROM Clamps & Staggered Cascades (<= 348L)."""
from __future__ import annotations
import math, sys; from pathlib import Path; from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs, mpfb_characters as mc, p12_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
_Q_ID, _DEFAULT_RIG_POS = Quaternion((1.0, 0.0, 0.0, 0.0)), (0.0, 1.310, -0.392)
_CASC_LR = {"eye": 0, "head": 5, "clav_l": 7, "clav_r": 9, "spine": 9, "arm_l": 12, "arm_r": 16}
_CASC_RL = {"eye": 0, "head": 5, "clav_l": 9, "clav_r": 7, "spine": 9, "arm_l": 16, "arm_r": 12}
_clamp = lambda x, lo, hi: lo if x < lo else (hi if x > hi else x)

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/how-many-pillows-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
        if p.is_file(): return p
    return _EP_SRC.parent / "assets" / "goyal_hero_master.blend"

def _configure_cycles_curves(scene: Any) -> None:
    if scene is None: return
    if (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "THICK"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"

def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn; pb.keyframe_insert("rotation_quaternion", frame=int(f))

def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    _set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq)

def _pose_bed_legs(rig: Any, f: int, pq: dict[str, Quaternion], tense: float = 0.0) -> None:
    th_rx, sh_rx, ft_rx = -92.0 - 1.5 * float(tense), 6.5 + 1.5 * float(tense), 32.0
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        _set_q(rig, f"upperleg01.{side}", th_rx, -sgn * 2.5, sgn * 4.5, f, pq); _set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
        _set_q(rig, f"lowerleg01.{side}", sh_rx, 0.0, 0.0, f, pq); _set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq); _set_q(rig, f"foot.{side}", ft_rx, 0.0, 0.0, f, pq)

def _orient_wrist_frame(rig: Any, s: str, des_fwd: Vector, des_palm: Vector) -> None:
    """Swing-twist YXZ: bleed 60% local-Y pronation into lowerarm02 (+15% lowerarm01 if >90deg) + hard ROM clamp."""
    pb_w, pb_f3, pb_th = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"finger3-1.{s}"), rig.pose.bones.get(f"finger1-1.{s}")
    if pb_w is None or pb_f3 is None or pb_th is None: return
    mw, d1 = rig.matrix_world, des_fwd.normalized(); dp = des_palm - d1 * des_palm.dot(d1)
    if dp.length < 1e-5: return
    dp.normalize(); d3 = dp if s == "L" else -dp; d2 = d3.cross(d1).normalized(); b_des = Matrix((d1, d2, d3)).transposed()
    def _delta() -> Quaternion:
        w0 = mw @ pb_w.head; c1 = ((mw @ pb_f3.head) - w0).normalized(); vt = (mw @ pb_th.head) - w0
        c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); c2 = c3.cross(c1).normalized(); m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
        return (m_cur.inverted() @ (b_des @ Matrix((c1, c2, c3))) @ m_cur).to_quaternion().normalized()
    tw_y = (pb_w.rotation_quaternion @ _delta()).normalized().to_euler("YXZ").y
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"; lo2_tw = _clamp(tw_y * 0.60, math.radians(-38.0), math.radians(38.0)) if abs(tw_y) <= math.radians(90.0) else tw_y * 0.60
        pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, lo2_tw, 0.0), "YXZ").to_quaternion()).normalized()
    if abs(tw_y) > math.radians(90.0) and (pb_lo := rig.pose.bones.get(f"lowerarm01.{s}")) is not None:
        pb_lo.rotation_mode = "QUATERNION"; pb_lo.rotation_quaternion = (pb_lo.rotation_quaternion @ Euler((0.0, tw_y * 0.15, 0.0), "YXZ").to_quaternion()).normalized()
    bpy.context.view_layer.update(); e = (pb_w.rotation_quaternion @ _delta()).normalized().to_euler("YXZ")
    rx_c, ry_c, rz_c = _clamp(e.x, math.radians(-28.5), math.radians(19.0)), _clamp(e.y, math.radians(-19.0), math.radians(19.0)), _clamp(e.z, math.radians(-43.5), math.radians(43.5))
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", Euler((rx_c, ry_c, rz_c), "YXZ").to_quaternion().normalized(); bpy.context.view_layer.update()

def _solve_arm_ik_world(
    rig: Any, side: str, target_world: tuple[float, float, float], pole_world: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float] = (2.0, 0.0, 0.0),
    hand_frame: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None, palm_offset_fwd: float = 0.0, clav_f: int | None = None,
) -> float:
    """Closed-loop 2-bone arm IK (reach <= 0.995*(L1+L2)) + 60% forearm pronation sharing & ROM-clamped wrist."""
    s = "L" if str(side).upper().startswith("L") else "R"; up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, int(clav_f if clav_f is not None else f), pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update(); tgt, pole = Vector(target_world), Vector(pole_world)
    wrist_tgt = tgt - Vector(hand_frame[0]).normalized() * float(palm_offset_fwd) if (hand_frame and abs(palm_offset_fwd) > 1e-4) else tgt
    b_up, b_lo, b_wr = rig.data.bones[up], rig.data.bones[lo], rig.data.bones[wr]; l1, l2 = (b_lo.head_local - b_up.head_local).length, (b_wr.head_local - b_lo.head_local).length
    sh_w = rig.matrix_world @ rig.pose.bones[up].head; d_v = wrist_tgt - sh_w; d_max, d_min = 0.995 * (l1 + l2), abs(l1 - l2) + 0.015
    if d_v.length > d_max: wrist_tgt = sh_w + d_v.normalized() * d_max
    elif 1e-6 < d_v.length < d_min: wrist_tgt = sh_w + d_v.normalized() * d_min
    rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, wrist_tgt, pole, twist_names=(up_tw, lo_tw), prev_quats=None, frame=None); bpy.context.view_layer.update()
    if hand_frame is not None: _orient_wrist_frame(rig, s, Vector(hand_frame[0]), Vector(hand_frame[1]))
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)
    return float(((rig.matrix_world @ rig.pose.bones[wr].head) - wrist_tgt).length)

def _apply_finger_preset(rig: Any, side: str, mode: str, f: int) -> None:
    """Organic 42..68 deg curled fingers + opposed curved thumbs clasping pillow rims & wide duvet hem (ZERO starfish!)."""
    s, sgn = ("L", 1.0) if str(side).upper().startswith("L") else ("R", -1.0)
    if mode in ("present", "point", "shock"): mc.apply_hand_gesture(rig, s.lower(), mode, frame=int(f)); return
    presets = {
        "pillow_grip":  ((44.0, 48.0, 54.0, 60.0), (0.76, 0.94, 0.78), (2.0, 0.4, -0.8, -2.0), (22.0, -14.0, 32.0, -8.0, 26.0)),
        "pillow_brace": ((18.0, 20.0, 22.0, 20.0), (0.45, 0.52, 0.42), (1.8, 0.4, -0.8, -1.8), (12.0, -10.0, 14.0, -6.0, 10.0)),
        "duvet_pull":   ((50.0, 56.0, 62.0, 68.0), (0.82, 0.98, 0.80), (1.5, 0.3, -0.6, -1.6), (28.0, -16.0, 38.0, -10.0, 32.0)),
        "duvet_grab":   ((50.0, 56.0, 62.0, 68.0), (0.82, 0.98, 0.80), (1.5, 0.3, -0.6, -1.6), (28.0, -16.0, 38.0, -10.0, 32.0)),
        "duvet_tuck":   ((44.0, 48.0, 54.0, 60.0), (0.78, 0.92, 0.76), (1.8, 0.4, -0.6, -1.8), (24.0, -14.0, 32.0, -8.0, 26.0)),
        "duvet_rest":   ((6.8, 8.2, 8.8, 6.4), (0.42, 0.48, 0.38), (-0.5, -0.1, 0.2, 0.5), (-7.5, -2.5, -5.5, -1.5, -2.0)),
        "duvet_sleep":  ((46.0, 52.0, 54.0, 50.0), (0.30, 0.40, 0.30), (-7.0, -1.6, 3.4, 7.8), (-3.5, -18.5, 4.0, -8.5, 5.0)),
        "relaxed":      ((32.0, 38.0, 44.0, 50.0), (0.76, 0.90, 0.74), (2.0, 0.5, -0.6, -2.0), (18.0, -10.0, 24.0, -6.0, 20.0)),
    }
    curls, mults, fans, th = presets.get(mode, presets["relaxed"])
    for d_slot, fi in enumerate((2, 3, 4, 5)):
        for seg, mult in enumerate(mults, start=1):
            if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curls[d_slot] * mult), 0.0, math.radians(fans[d_slot] * sgn) if seg == 1 else 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, (rx, rz) in ((1, (th[0], sgn * th[1])), (2, (th[2], sgn * th[3])), (3, (th[4], 0.0))):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))

def _key_beat(
    rig: Any, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float] | None = None, *,
    spine: tuple[float, float, float] = (0.0, 0.0, 0.0), breath: float = 0.0, neck: tuple[float, float, float] = (0.0, 0.0, 0.0),
    head: tuple[float, float, float] = (0.0, 0.0, 0.0), jaw: float = 0.0, eye_p: float = 0.0, eye_yaw: float = 0.0, eye_conv: float = 0.8,
    lid: tuple[float, float] = (-3.5, 0.0), arm_l: tuple[Any, ...], arm_r: tuple[Any, ...], hand_l: str = "relaxed", hand_r: str = "relaxed",
    leg_tense: float = 0.0, root_off: tuple[float, float, float] = (0.0, 0.0, 0.0), base_pos: tuple[float, float, float] = _DEFAULT_RIG_POS,
    cascade: dict[str, int] | None = None, max_f: int = 1440,
) -> None:
    """Keyframe hero with optional staggered cascades (eyes +0f -> head +5f -> clav +7f -> spine +9f -> arms +12f, L/R ±4f)."""
    c = cascade or {}; _cf = lambda k: max(1, min(int(max_f), int(f) + int(c.get(k, 0))))
    f_ey, f_hd, f_sp, f_cl, f_cr, f_al, f_ar = (_cf(k) for k in ("eye", "head", "spine", "clav_l", "clav_r", "arm_l", "arm_r"))
    rig.location = Vector(base_pos) + Vector(root_off); rig.keyframe_insert("location", frame=f_sp); _pose_bed_legs(rig, f_sp, pq, tense=leg_tense); sx, sy, sz = spine
    for bn, rx, ry, rz, fr_k in (
        ("spine05", sx * 0.30, 0.0, sz * 0.25, f_sp), ("spine04", sx * 0.28 + breath * 0.25, 0.0, sz * 0.25, f_sp),
        ("spine03", sx * 0.24 + breath * 0.90, sy * 0.5, sz * 0.30, f_sp), ("spine02", sx * 0.18 + breath * 0.45, sy * 0.5, sz * 0.20, f_sp),
        ("spine01", 0.0, 0.0, 0.0, f_sp), ("neck01", *neck, f_hd), ("head", *head, f_hd), ("jaw", max(0.0, min(14.0, float(jaw))), 0.0, 0.0, f_hd),
        ("eye.L", max(-14.0, min(14.0, float(eye_p))), 0.0, max(-18.0, min(18.0, float(eye_yaw) - float(eye_conv))), f_ey),
        ("eye.R", max(-14.0, min(14.0, float(eye_p))), 0.0, max(-18.0, min(18.0, float(eye_yaw) + float(eye_conv))), f_ey),
        ("orbicularis03.L", lid[0], 0.0, 0.0, f_ey), ("orbicularis04.L", lid[1], 0.0, 0.0, f_ey), ("orbicularis03.R", lid[0], 0.0, 0.0, f_ey), ("orbicularis04.R", lid[1], 0.0, 0.0, f_ey),
    ): _set_q(rig, bn, rx, ry, rz, fr_k, pq)
    _apply_finger_preset(rig, "L", hand_l, f_al); _apply_finger_preset(rig, "R", hand_r, f_ar); bpy.context.view_layer.update()
    for side, (tgt, pole, clav, hframe, poff), fr_a, fr_c in (("L", arm_l, f_al, f_cl), ("R", arm_r, f_ar, f_cr)):
        _solve_arm_ik_world(rig, side, tgt, pole, fr_a, pq, clav_deg=clav, hand_frame=hframe, palm_offset_fwd=poff, clav_f=fr_c)
    src = facs or {}; hero_facs.keyframe_facs_values(body, {k: float(src.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f_ey)

def _arm_pair(x: float, y: float, z: float, px: float = 0.40, py: float = 1.18, pz: float = 0.86, clav: tuple[float, float, float] = (3.0, 3.5, 4.0), fwd_l: tuple[float, float, float] | None = None, palm_l: tuple[float, float, float] | None = None, poff: float = 0.0) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav; hf_l = (fwd_l, palm_l) if (fwd_l and palm_l) else None; hf_r = ((-fwd_l[0], fwd_l[1], fwd_l[2]), (-palm_l[0], palm_l[1], palm_l[2])) if (fwd_l and palm_l) else None
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), hf_l, poff), ((-x, y, z), (-px, py, pz), (cx, cy, cz), hf_r, poff))

def _blink_triplet(f_pk: int, base_facs: dict[str, float], base_kw: dict[str, Any], lid_pk: float = 14.0, bl_pk: float = 0.96) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    """Crisp 3f-close / 5f-reopen somatic blink triplet (zero Bezier bleed onto adjacent QA frames!)."""
    return [(f_pk - 3, base_facs, base_kw), (f_pk, {**base_facs, "FACS_Blink_Both": bl_pk}, {**base_kw, "lid": (lid_pk, 0.0)}), (f_pk + 5, base_facs, base_kw)]

def _build_timeline_beats(C: Any) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    """V5 11-Beat acting with eye-led staggered cascades on 1B snatch, 1C/5 recoil, 6A->6B 3:14 AM turn & 6C duvet tuck."""
    tf, px_h = int(getattr(C, "TOTAL_FRAMES", 1440)), float(getattr(C, "PILLOW_HALF_X", 0.255))
    z_sc, y_sp, y_p7_f, y_p7_b = float(getattr(C, "Z_STACK_CENTER", 0.945)), float(getattr(C, "Y_SINGLE_PILLOW", 0.780)), float(getattr(C, "Y_PILLOW7_FRONT", 0.945)), float(getattr(C, "Y_STACK_BACK", 1.060))
    pull_fn, x_sp = getattr(C, "blanket_pull_at", None), px_h + 0.032
    a_sleep  = _arm_pair(0.22, 0.96, 0.77, 0.29, 1.24, 0.62, (0.0, -5.0, 2.0), (-0.18, -0.94, -0.26), (0.0, 0.26, -0.96), 0.008)
    a_snatch = _arm_pair(x_sp + 0.012, y_sp + 0.044, 1.035, 0.42, 1.15, 0.87, (5.5, 5.0, 5.5), (0.06, -0.99, 0.06), (-0.99, 0.06, 0.0), 0.052)
    a_sp     = _arm_pair(x_sp, y_sp + 0.006, 1.078, 0.42, 1.08, 0.90, (5.8, 5.4, 6.2), (0.05, -0.995, 0.04), (-0.995, 0.05, 0.0), 0.052)
    a_sp_t   = _arm_pair(x_sp, y_sp + 0.002, 1.096, 0.43, 1.09, 0.92, (8.0, 7.0, 7.4), (0.05, -0.995, 0.06), (-0.995, 0.05, 0.0), 0.052)
    a_sp_lo  = _arm_pair(x_sp + 0.001, y_sp + 0.010, 1.072, 0.42, 1.10, 0.89, (4.8, 4.6, 5.4), (0.05, -0.995, 0.03), (-0.995, 0.05, 0.0), 0.052)
    a_sp_rec = _arm_pair(x_sp + 0.004, y_sp + 0.042, 1.092, 0.45, 1.15, 0.93, (13.5, 9.5, 7.5), (0.06, -0.995, 0.06), (-0.995, 0.06, 0.0), 0.052)
    a_sp_dk  = _arm_pair(px_h + 0.031, y_sp + 0.006, 1.046, 0.56, 1.06, 1.40, (14.5, 9.5, 8.5), (0.05, -0.992, 0.11), (-0.985, 0.05, -0.16), 0.052)
    a_ready  = _arm_pair(px_h + 0.024, y_p7_f + 0.052, z_sc + 0.010, 0.45, 1.20, 0.84, (3.8, 3.8, 4.2), (0.06, -0.99, 0.04), (-0.99, 0.06, 0.0), 0.054)
    a_stk_34 = _arm_pair(0.295, 0.620, 0.960, 0.48, 1.12, 0.86, (9.0, 10.2, 11.4), (0.04, -0.995, 0.04), (-0.995, 0.04, 0.0), 0.052)
    a_stk_4  = _arm_pair(0.288, 0.685, 0.982, 0.48, 1.14, 0.89, (8.6, 8.6, 9.4), (0.04, -0.995, 0.05), (-0.995, 0.04, 0.0), 0.052)
    a_stk_5  = _arm_pair(0.282, 0.785, 0.946, 0.46, 1.16, 0.81, (6.4, 6.8, 7.2), (0.04, -0.995, 0.03), (-0.995, 0.04, 0.0), 0.052)
    a_stk_6  = _arm_pair(0.282, 0.885, 0.960, 0.44, 1.17, 0.84, (6.4, 6.2, 6.6), (0.04, -0.995, 0.04), (-0.995, 0.04, 0.0), 0.054)
    a_stk_67 = _arm_pair(0.284, 0.985, 0.960, 0.46, 1.20, 0.83, (6.0, 5.6, 5.6), (0.04, -0.995, 0.04), (-0.995, 0.04, 0.0), 0.054)
    a_p7     = _arm_pair(px_h + 0.048, y_p7_f + 0.095, z_sc, 0.51, 1.24, 0.82, (5.2, 4.8, 4.6), (0.04, -0.996, 0.03), (-0.996, 0.04, 0.0), 0.052)
    a_p7_t   = _arm_pair(px_h + 0.048, y_p7_f + 0.098, z_sc + 0.008, 0.51, 1.24, 0.83, (6.8, 5.8, 5.4), (0.04, -0.996, 0.04), (-0.996, 0.04, 0.0), 0.052)
    a_p7_fln = _arm_pair(px_h + 0.050, y_p7_f + 0.105, z_sc + 0.018, 0.52, 1.26, 0.86, (10.8, 8.2, 7.0), (0.05, -0.996, 0.06), (-0.996, 0.05, 0.0), 0.052)
    a_p7_xr  = _arm_pair(px_h + 0.034, y_p7_b + 0.042, z_sc - 0.018, 0.48, 1.26, 0.82, (5.2, 4.8, 4.6), (0.08, -0.58, -0.80), (-0.98, 0.14, 0.0), 0.048)
    a_rel    = _arm_pair(px_h + 0.052, y_p7_f + 0.102, z_sc - 0.022, 0.49, 1.26, 0.78, (1.2, 1.8, 1.8), (0.04, -0.996, 0.02), (-0.996, 0.04, 0.0), 0.052)
    def _duv_arm(f_cur: float) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
        u = max(0.0, min(1.0, float(pull_fn(f_cur)) if callable(pull_fn) else SA.smoothstep(1296.0, 1362.0, f_cur)))
        return (((0.184 - 0.006 * u, 1.076 + 0.008 * u, 0.769 + 0.214 * u), (0.26 + 0.04 * u, 1.38 - 0.04 * u, 0.65 + 0.17 * u), (-3.0 + 2.5 * u, -3.0, 2.0), ((-0.36, -0.90, 0.225), (0.04, 0.215, -0.976)), 0.0),
                ((-0.146 + 0.006 * u, 1.084 + 0.008 * u, 0.771 + 0.216 * u), (-0.25 - 0.04 * u, 1.38 - 0.04 * u, 0.65 + 0.17 * u), (-3.0 + 2.5 * u, 3.0, -2.0), ((0.36, -0.905, 0.230), (-0.07, 0.220, -0.973)), 0.0))
    a_duv_slp = _duv_arm(1362.0)
    f_slp = {"FACS_Blink_Both": 0.94, "FACS_BrowUp_Inner": 0.06, "FACS_Smile_Big": 0.18}
    f_slp_e = {"FACS_Blink_Both": 0.94, "FACS_BrowUp_Inner": 0.05, "FACS_BrowUp_Outer": 0.08, "FACS_BrowFurrow": 0.0, "FACS_CrossEyed_Squint": 0.0, "FACS_NoseScrunch": 0.0, "FACS_CheekSquint_L": 0.06, "FACS_CheekSquint_R": 0.04, "FACS_LipPress": 0.0, "FACS_LipCornerDown": 0.0, "FACS_NostrilFlare": 0.0, "FACS_NeckTension": 0.0, "FACS_Smile_Big": 0.28, "FACS_Smirk_Cheeky": 0.44}
    f_alrt = {"FACS_EyeWide_L": 0.72, "FACS_EyeWide_R": 0.72, "FACS_BrowUp_Inner": 0.86, "FACS_BrowUp_Outer": 0.82, "FACS_JawOpen_Gasp": 0.30, "FACS_NostrilFlare": 0.42, "FACS_NeckTension": 0.48}
    f_pan = {"FACS_EyeWide_L": 0.64, "FACS_EyeWide_R": 0.64, "FACS_BrowUp_Inner": 0.56, "FACS_BrowFurrow": 0.36, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.62, "FACS_NeckTension": 0.72}
    f_trr = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowFurrow": 0.65, "FACS_BrowUp_Inner": 0.28, "FACS_NoseScrunch": 0.42, "FACS_CheekSquint_L": 0.26, "FACS_CheekSquint_R": 0.26, "FACS_JawOpen_Gasp": 0.58, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 0.94}
    f_shk = {"FACS_EyeWide_L": 1.12, "FACS_EyeWide_R": 1.12, "FACS_BrowUp_Inner": 1.04, "FACS_BrowUp_Outer": 0.92, "FACS_JawOpen_Gasp": 0.94, "FACS_NostrilFlare": 0.86, "FACS_NeckTension": 0.96}
    f_wnc = {"FACS_Blink_Both": 0.94, "FACS_BrowFurrow": 0.84, "FACS_NoseScrunch": 0.56, "FACS_JawOpen_Gasp": 0.68, "FACS_NeckTension": 0.96}
    f_stk = {"FACS_BrowFurrow": 0.84, "FACS_LipPress": 0.68, "FACS_NostrilFlare": 0.65, "FACS_NeckTension": 0.82, "FACS_EyeWide_L": 0.30, "FACS_EyeWide_R": 0.30}
    f_b3w = {"FACS_EyeWide_L": 0.84, "FACS_EyeWide_R": 0.84, "FACS_BrowUp_Inner": 0.64, "FACS_BrowFurrow": 0.56, "FACS_LipPress": 0.56, "FACS_NostrilFlare": 0.72, "FACS_NeckTension": 0.90}
    f_brc = {"FACS_EyeWide_L": 0.46, "FACS_EyeWide_R": 0.46, "FACS_BrowFurrow": 0.60, "FACS_LipPress": 0.50, "FACS_NeckTension": 0.70, "FACS_NostrilFlare": 0.48}
    f_fln = {"FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_BrowFurrow": 0.82, "FACS_LipPress": 0.58, "FACS_NeckTension": 0.90}
    f_b5w = {"FACS_EyeWide_L": 0.84, "FACS_EyeWide_R": 0.84, "FACS_BrowUp_Inner": 0.84, "FACS_BrowUp_Outer": 0.68, "FACS_JawOpen_Gasp": 0.54, "FACS_NostrilFlare": 0.68, "FACS_NeckTension": 0.82}
    f_b5p = {"FACS_EyeWide_L": 1.10, "FACS_EyeWide_R": 1.10, "FACS_BrowUp_Inner": 1.10, "FACS_BrowUp_Outer": 0.90, "FACS_JawOpen_Gasp": 0.78, "FACS_NostrilFlare": 0.86, "FACS_NeckTension": 0.96}
    f_str = {"FACS_EyeWide_L": 0.48, "FACS_EyeWide_R": 0.48, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.36, "FACS_JawOpen_Gasp": 0.22, "FACS_NostrilFlare": 0.28, "FACS_NeckTension": 0.26}
    f_rel = {"FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.32, "FACS_BrowUp_Outer": 0.14, "FACS_JawOpen_Gasp": 0.08, "FACS_LipPart_Teeth": 0.16, "FACS_Smirk_Cheeky": 0.16, "FACS_NostrilFlare": 0.08, "FACS_NeckTension": 0.06}
    f_clk = {"FACS_BrowUp_Inner": 0.26, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_LipPress": 0.22}
    f_sm  = {"FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_Smile_Big": 0.34, "FACS_Smirk_Cheeky": 0.28, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    p_slp = dict(spine=(-10.5, 0.0, 0.0), neck=(-2.0, 1.5, 0.0), head=(3.5, 9.5, -5.0), jaw=0.0, eye_p=2.0, lid=(5.5, 0.0), arm_l=a_sleep[0], arm_r=a_sleep[1], hand_l="duvet_rest", hand_r="duvet_rest")
    p_sp  = dict(spine=(0.4, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.2, 0.0, 0.0), jaw=7.6, eye_p=-0.6, eye_conv=1.2, lid=(-8.5, 2.0), arm_l=a_sp[0], arm_r=a_sp[1], hand_l="pillow_grip", hand_r="pillow_grip", leg_tense=0.6)
    p_p7  = dict(spine=(-2.0, 0.0, 0.0), neck=(1.4, 0.0, 0.0), head=(2.6, 0.8, -1.0), jaw=0.6, eye_p=1.8, eye_conv=1.6, lid=(-1.5, 0.8), arm_l=a_p7[0], arm_r=a_p7[1], hand_l="pillow_brace", hand_r="pillow_brace", leg_tense=0.8)
    p_b5  = {**p_p7, "neck": (1.0, 0.0, 1.5), "head": (1.8, 0.2, 7.0), "eye_yaw": -3.0}
    p_xr  = {**p_p7, "arm_l": a_p7_xr[0], "arm_r": a_p7_xr[1], "hand_l": "pillow_grip", "hand_r": "pillow_grip"}
    p_str = dict(spine=(-2.4, -0.4, 0.4), neck=(1.0, 0.6, -0.6), head=(2.2, 2.4, -1.5), jaw=2.6, eye_p=2.6, eye_conv=2.2, lid=(-3.6, 0.7), arm_l=a_rel[0], arm_r=a_rel[1], hand_l="pillow_grip", hand_r="pillow_grip", leg_tense=0.25)
    p_rel = dict(spine=(-3.4, -0.8, 0.8), neck=(1.4, 1.2, -1.0), head=(3.2, 4.2, -2.5), jaw=1.8, eye_p=2.2, eye_conv=1.8, lid=(-1.5, 0.5), arm_l=a_rel[0], arm_r=a_rel[1], hand_l="relaxed", hand_r="relaxed", leg_tense=0.15)
    p_clk = dict(spine=(-3.0, 0.0, -4.2), neck=(1.4, 0.0, -8.2), head=(5.2, -1.2, -13.5), jaw=0.0, eye_yaw=-13.0, eye_p=6.4, eye_conv=1.0, lid=(-2.2, 0.0), arm_l=_duv_arm(1296)[0], arm_r=_duv_arm(1296)[1], hand_l="duvet_pull", hand_r="duvet_pull")
    p_ddg = dict(spine=(29.5, -3.5, 0.0), neck=(15.5, 0.0, 0.0), head=(-15.0, 0.0, 4.0), eye_p=-10.0, eye_conv=1.4, arm_l=a_sp_dk[0], arm_r=a_sp_dk[1], leg_tense=1.0, root_off=(0.0, 0.122, -0.172))
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        # Beat 1A -> Beat 1B eye-led alert snatch (f120: jaw=4.5, head angled to window/gun) -> clenched terrified brace (f200: Furrow=0.65, jaw=9.5)
        (1, f_slp, {**p_slp, "breath": -0.55}), (26, f_slp, {**p_slp, "breath": 0.75, "head": (3.2, 9.2, -4.8)}),
        (52, f_slp, {**p_slp, "breath": -0.50, "head": (3.7, 9.7, -5.2)}), (72, f_slp, {**p_slp, "breath": 0.40}),
        (77, f_alrt, {**p_sp, "spine": (-1.6, -0.6, 2.5), "neck": (0.4, 0.0, 2.2), "head": (-2.4, -2.0, 5.2), "eye_yaw": 5.0, "eye_p": -1.2, "jaw": 4.2, "lid": (-6.0, 0.8), "breath": 1.05, "arm_l": a_snatch[0], "arm_r": a_snatch[1], "cascade": _CASC_LR}),
        (96, f_alrt, {**p_sp, "spine": (1.6, -0.8, 3.6), "neck": (0.6, 0.4, 3.2), "head": (-2.2, -2.6, 6.6), "eye_yaw": 6.2, "eye_p": -1.4, "jaw": 4.6, "lid": (-6.4, 0.8), "breath": 1.15, "arm_l": a_sp_t[0], "arm_r": a_sp_t[1]}),
        (120, f_alrt, {**p_sp, "spine": (2.4, -1.0, 3.6), "neck": (0.8, 0.5, 3.6), "head": (-2.6, -3.0, 7.2), "eye_yaw": 6.5, "eye_p": -1.4, "eye_conv": 1.4, "jaw": 4.5, "lid": (-6.2, 0.8), "breath": -0.95, "arm_l": a_sp_lo[0], "arm_r": a_sp_lo[1]}),
        *_blink_triplet(134, f_alrt, {**p_sp, "spine": (0.8, -0.6, 2.8), "neck": (0.4, 0.2, 2.4), "head": (-1.6, -1.8, 4.8), "eye_yaw": 4.2, "eye_p": -0.6, "eye_conv": 1.5, "jaw": 5.2, "lid": (-6.0, 1.0), "breath": 0.90}),
        (160, f_pan, {**p_sp, "spine": (-1.4, 0.8, -1.2), "neck": (-0.6, 0.0, -0.8), "head": (1.4, 1.2, -1.8), "eye_yaw": -1.0, "eye_p": 0.6, "eye_conv": 1.8, "jaw": 7.2, "lid": (-3.0, 2.2), "breath": -1.00, "arm_l": a_sp_t[0], "arm_r": a_sp_t[1]}),
        (186, f_trr, {**p_sp, "spine": (-2.6, 1.2, -2.8), "neck": (-1.4, 0.0, -1.8), "head": (3.2, 2.0, -3.8), "eye_yaw": -2.2, "eye_p": 1.0, "eye_conv": 2.2, "jaw": 9.2, "lid": (2.8, 3.8), "breath": 0.95, "arm_l": a_sp_lo[0], "arm_r": a_sp_lo[1], "leg_tense": 0.85}),
        (200, f_trr, {**p_sp, "spine": (-3.2, 1.4, -3.4), "neck": (-1.6, 0.0, -2.2), "head": (3.8, 2.4, -4.4), "eye_yaw": -2.6, "eye_p": 1.2, "eye_conv": 2.4, "jaw": 9.5, "lid": (3.4, 4.2), "breath": -0.95, "arm_l": a_sp_t[0], "arm_r": a_sp_t[1], "leg_tense": 0.92}),
        # Beat 1C: Staggered pillow1_hit recoil cascade (f296: eye+0, head+5, clav+7, spine+9, L+12, R+16) -> overhead duck!
        *_blink_triplet(222, f_shk, {**p_sp, "spine": (-1.2, -0.6, 1.2), "head": (1.6, -1.2, 1.8), "eye_p": 1.0, "eye_conv": 2.2, "jaw": 10.4, "breath": -0.85, "arm_l": a_sp_t[0], "arm_r": a_sp_t[1]}),
        (256, f_shk, {**p_sp, "spine": (0.6, 0.8, -1.2), "head": (-0.8, 1.4, -2.0), "eye_p": 1.1, "eye_conv": 2.4, "jaw": 10.8, "breath": 0.85, "arm_l": a_sp_lo[0], "arm_r": a_sp_lo[1]}),
        (292, f_shk, {**p_sp, "spine": (0.4, 0.0, 0.0), "head": (1.2, -0.6, 0.8), "eye_p": 1.2, "eye_conv": 2.6, "jaw": 11.2, "lid": (-9.8, 2.8), "breath": 0.65}),
        (296, f_wnc, {**p_sp, "spine": (-5.5, 0.0, 0.0), "neck": (-2.4, 0.0, 0.0), "head": (-6.2, 1.8, -2.2), "eye_conv": 2.8, "jaw": 10.8, "lid": (16.0, 2.2), "breath": -1.05, "arm_l": a_sp_rec[0], "arm_r": a_sp_rec[1], "leg_tense": 1.0, "cascade": _CASC_LR}),
        (316, f_wnc, {**p_sp, "spine": (-5.2, -0.4, -0.4), "neck": (-2.0, 0.0, 0.0), "head": (-5.0, 1.2, -1.6), "eye_conv": 3.0, "jaw": 11.0, "lid": (14.0, 2.0), "breath": -0.85, "arm_l": a_sp_rec[0], "arm_r": a_sp_rec[1], "leg_tense": 1.0}),
        (326, f_shk, {**p_sp, "spine": (-4.4, 0.0, 0.0), "neck": (-1.4, 0.0, 0.0), "head": (-3.0, 0.8, -0.8), "eye_conv": 3.0, "jaw": 11.6, "lid": (-10.2, 3.0), "breath": -0.60, "arm_l": a_sp_rec[0], "arm_r": a_sp_rec[1], "leg_tense": 1.0}),
        (334, f_shk, {**p_sp, "spine": (18.0, -2.2, 0.0), "neck": (10.0, 0.0, 0.0), "head": (-10.0, 0.0, 2.5), "eye_p": -7.0, "jaw": 12.0, "lid": (-10.6, 3.2), "arm_l": a_sp_dk[0], "arm_r": a_sp_dk[1], "leg_tense": 1.0, "root_off": (0.0, 0.078, -0.105)}),
        (342, f_shk, {**p_sp, **p_ddg, "jaw": 11.2, "lid": (-10.4, 3.0), "breath": -1.0}), (358, f_shk, {**p_sp, **p_ddg, "jaw": 11.6, "lid": (-10.6, 3.0), "breath": -0.85}), (378, f_shk, {**p_sp, **p_ddg, "jaw": 11.6, "lid": (-10.2, 3.0), "breath": -0.60}),
        # Beat 2: Rewind crown duck -> unwind upright by f424
        (382, f_shk, {**p_sp, **p_ddg, "jaw": 11.6, "lid": (-10.2, 3.0), "breath": -0.60}), (394, f_shk, {**p_sp, **p_ddg, "jaw": 11.0, "lid": (-10.0, 2.8), "breath": -0.50}),
        (404, f_shk, {**p_sp, **p_ddg, "spine": (27.5, -3.2, 0.0), "neck": (14.0, 0.0, 0.0), "head": (-14.5, 0.0, 3.6), "eye_p": -9.0, "jaw": 9.4, "root_off": (0.0, 0.112, -0.162)}),
        (414, f_pan, {**p_sp, "spine": (9.0, -1.2, 0.0), "neck": (4.5, 0.0, 0.0), "head": (-5.5, 0.0, 1.2), "eye_p": -3.5, "jaw": 7.4, "breath": 0.25, "root_off": (0.0, 0.036, -0.048)}),
        (424, f_pan, {**p_sp, "spine": (-1.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "head": (-0.6, 0.0, 0.0), "jaw": 6.0, "breath": 0.45}),
        (444, {"FACS_EyeWide_L": 0.42, "FACS_EyeWide_R": 0.42, "FACS_BrowUp_Inner": 0.36}, {**p_sp, "spine": (-1.2, 0.0, 0.0), "jaw": 2.0, "lid": (-4.5, 0.0), "arm_l": a_ready[0], "arm_r": a_ready[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_tense": 0.2}),
        *_blink_triplet(455, {"FACS_EyeWide_L": 0.32, "FACS_EyeWide_R": 0.32}, {**p_sp, "spine": (-1.4, 0.0, 0.0), "jaw": 0.4, "lid": (-4.0, 0.0), "arm_l": a_ready[0], "arm_r": a_ready[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_tense": 0.1}, 14.5, 0.96),
        (468, f_stk, {**p_p7, "spine": (0.8, 0.0, 0.0), "head": (4.0, 0.0, 2.0), "jaw": 0.0, "lid": (-3.0, 0.0), "arm_l": a_stk_34[0], "arm_r": a_stk_34[1], "hand_l": "pillow_grip", "hand_r": "pillow_grip", "leg_tense": 0.4}),
        # Beat 3: Urgent 7-pillow stack sweep -> wide-eyed brace
        (480, f_stk, {**p_p7, "spine": (1.5, -1.2, 3.0), "neck": (1.4, 0.0, 4.8), "head": (5.0, -1.8, 8.5), "eye_yaw": 8.0, "eye_p": 3.6, "breath": 0.80, "arm_l": a_stk_34[0], "arm_r": a_stk_34[1], "hand_l": "pillow_grip", "hand_r": "pillow_grip"}),
        *_blink_triplet(502, f_stk, {**p_p7, "spine": (1.0, 0.9, -1.8), "neck": (1.2, 0.0, -1.8), "head": (4.8, 1.0, -3.5), "eye_yaw": -3.0, "eye_p": 3.4, "breath": -0.95, "arm_l": a_stk_4[0], "arm_r": a_stk_4[1], "hand_l": "pillow_grip", "hand_r": "pillow_grip"}, 14.0, 0.95),
        (510, f_stk, {**p_p7, "spine": (1.8, 0.6, 1.6), "neck": (1.3, 0.0, 2.4), "head": (4.6, -0.8, 4.5), "eye_yaw": 4.5, "eye_p": 3.2, "breath": 0.90, "arm_l": a_stk_4[0], "arm_r": a_stk_4[1], "hand_l": "pillow_grip", "hand_r": "pillow_grip"}),
        (536, f_stk, {**p_p7, "spine": (0.4, 0.9, -1.6), "neck": (1.0, 0.0, -1.0), "head": (3.2, 0.6, -2.0), "eye_yaw": -2.0, "eye_p": 2.4, "breath": -0.85, "arm_l": a_stk_5[0], "arm_r": a_stk_5[1], "hand_l": "pillow_brace", "hand_r": "pillow_brace"}),
        *_blink_triplet(554, f_stk, {**p_p7, "spine": (0.4, 0.8, -1.4), "neck": (0.8, 0.0, -1.2), "head": (1.5, 0.8, -2.4), "eye_yaw": -2.0, "eye_p": 1.6, "breath": -0.70, "arm_l": a_stk_6[0], "arm_r": a_stk_6[1], "hand_l": "pillow_brace", "hand_r": "pillow_brace"}, 14.0, 0.95),
        (572, f_b3w, {**p_p7, "spine": (-0.2, -0.6, 1.0), "neck": (0.4, 0.0, 1.0), "head": (-1.2, -0.6, 2.0), "eye_p": 0.6, "lid": (-6.8, 1.4), "breath": 0.75, "arm_l": a_stk_67[0], "arm_r": a_stk_67[1], "hand_l": "pillow_brace", "hand_r": "pillow_brace"}),
        (594, {**f_b3w, "FACS_EyeWide_L": 0.90, "FACS_EyeWide_R": 0.90}, {**p_p7, "spine": (-1.2, 0.0, 0.0), "neck": (0.2, 0.0, 0.0), "head": (-2.0, 0.0, 0.0), "eye_p": 0.4, "jaw": 1.8, "lid": (-7.6, 1.6), "breath": -0.55, "arm_l": a_stk_67[0], "arm_r": a_stk_67[1]}),
        (618, f_brc, {**p_p7, "spine": (-1.8, 0.0, 0.0), "head": (-1.0, 0.0, 0.0), "lid": (-5.5, 1.2), "breath": -0.45}),
        # Beat 4A-4B: Shot 2 flinch + X-ray hands tucked behind Pillow #7 front
        (629, f_fln, {**p_p7, "spine": (-3.8, 0.0, 0.0), "head": (1.6, 1.6, -2.0), "lid": (2.5, 2.5), "breath": -0.95, "arm_l": a_p7_t[0], "arm_r": a_p7_t[1]}),
        *_blink_triplet(636, f_brc, {**p_p7, "spine": (-2.6, 0.0, 0.0), "breath": 0.45}, 14.0, 0.94),
        (672, f_brc, {**p_p7, "spine": (-2.0, 0.4, 0.0), "head": (2.4, 0.6, -0.8), "breath": -0.60}),
        (700, f_brc, {**p_xr, "breath": 0.55}), (728, f_brc, {**p_xr, "spine": (-2.8, 0.3, 0.0), "head": (3.2, 1.0, -1.2), "breath": -0.65}),
        *_blink_triplet(745, f_brc, {**p_xr, "spine": (-2.2, 0.0, 0.0), "breath": 0.50}, 14.0, 0.94),
        (782, f_brc, {**p_xr, "spine": (-2.8, -0.3, 0.0), "head": (2.5, 0.6, -0.8), "breath": -0.65}), (818, f_brc, {**p_xr, "spine": (-1.9, 0.3, 0.0), "head": (3.1, 0.9, -1.1), "breath": 0.65}),
        *_blink_triplet(845, f_brc, {**p_xr, "spine": (-2.6, 0.0, 0.0), "head": (2.4, 0.6, -0.8), "breath": -0.70}, 14.0, 0.94),
        (894, {**f_brc, "FACS_EyeWide_L": 0.52, "FACS_EyeWide_R": 0.52}, {**p_xr, "spine": (-2.0, 0.2, 0.0), "breath": 0.60}), (932, {**f_brc, "FACS_EyeWide_L": 0.58, "FACS_EyeWide_R": 0.58}, {**p_xr, "spine": (-2.4, 0.0, 0.0), "lid": (-3.8, 0.8), "breath": -0.55}),
        # Beat 5: Staggered bullet-stop recoil cascade (f1098: eye+0, head+5, clav+7, spine+9, R+12, L+16)
        *_blink_triplet(945, {**f_brc, "FACS_EyeWide_L": 0.62, "FACS_EyeWide_R": 0.62}, {**p_b5, "spine": (-1.6, 0.0, 0.0), "head": (1.8, 0.2, 7.0), "eye_p": 2.2, "eye_conv": 1.9, "lid": (-4.4, 0.8), "breath": 0.55}, 14.0, 0.95),
        (974, {**f_b5w, "FACS_EyeWide_L": 0.72, "FACS_EyeWide_R": 0.72, "FACS_JawOpen_Gasp": 0.34}, {**p_b5, "spine": (-1.6, 0.0, 0.0), "head": (1.4, 0.1, 7.0), "jaw": 2.6, "eye_p": 2.8, "eye_conv": 2.3, "lid": (-6.0, 1.0), "breath": -0.55}),
        (1008, f_b5w, {**p_b5, "spine": (-1.8, 0.2, 0.0), "head": (1.0, 0.3, 7.0), "jaw": 4.0, "eye_p": 3.4, "eye_conv": 2.7, "lid": (-7.4, 1.2), "breath": 0.65, "arm_l": a_p7_t[0], "arm_r": a_p7_t[1]}),
        *_blink_triplet(1035, f_b5w, {**p_b5, "spine": (-1.9, -0.2, 0.0), "head": (0.7, 0.2, 7.0), "jaw": 4.6, "eye_p": 3.8, "eye_conv": 3.0, "lid": (-8.2, 1.4), "breath": -0.60, "arm_l": a_p7_t[0], "arm_r": a_p7_t[1]}, 13.5, 0.94),
        (1068, {**f_b5w, "FACS_EyeWide_L": 0.96, "FACS_EyeWide_R": 0.96, "FACS_BrowUp_Inner": 0.96}, {**p_b5, "spine": (-2.0, 0.0, 0.0), "head": (0.4, 0.2, 7.0), "jaw": 5.2, "eye_p": 4.1, "eye_conv": 3.3, "lid": (-9.0, 1.6), "breath": 0.45, "arm_l": a_p7_t[0], "arm_r": a_p7_t[1]}),
        (1088, {**f_b5p, "FACS_EyeWide_L": 1.02, "FACS_EyeWide_R": 1.02, "FACS_BrowUp_Inner": 1.00}, {**p_b5, "spine": (-2.0, 0.0, 0.0), "neck": (0.6, 0.0, 1.5), "head": (0.2, 0.2, 7.0), "jaw": 5.6, "eye_p": 4.2, "eye_conv": 3.5, "lid": (-9.5, 1.8), "breath": 0.25, "arm_l": a_p7_t[0], "arm_r": a_p7_t[1]}),
        (1098, {**f_b5p, "FACS_EyeWide_L": 1.14, "FACS_EyeWide_R": 1.14, "FACS_BrowUp_Inner": 1.12, "FACS_JawOpen_Gasp": 0.84}, {**p_b5, "spine": (-5.0, 0.0, 0.0), "neck": (-2.0, 0.0, 1.1), "head": (-6.0, 1.0, 6.2), "jaw": 8.4, "eye_p": 4.5, "eye_conv": 3.6, "lid": (-10.8, 2.2), "breath": -1.05, "arm_l": a_p7_fln[0], "arm_r": a_p7_fln[1], "leg_tense": 1.0, "cascade": _CASC_RL}),
        (1120, f_b5p, {**p_b5, "spine": (-3.6, 0.0, 0.0), "neck": (-0.6, 0.0, 1.2), "head": (-2.8, 0.6, 6.6), "jaw": 6.4, "eye_p": 4.3, "eye_conv": 3.5, "lid": (-9.4, 1.6), "breath": 0.40, "arm_l": a_p7[0], "arm_r": a_p7[1]}),
        (1134, f_str, {**p_str, "spine": (-2.2, 0.0, 0.0), "neck": (0.4, 0.0, 1.0), "head": (0.6, 0.3, 5.5), "eye_yaw": -2.0, "jaw": 4.2, "eye_p": 3.8, "eye_conv": 3.0, "lid": (-6.4, 1.0), "breath": 0.50}),
        # Beat 6A->6B: Stunned-relief exhale (f1150..1185, peak f1165) -> eye-led 3:14 AM clock turn cascade (f1198)
        (1150, f_str, {**p_str, "breath": 0.70}),
        (1165, f_rel, {**p_rel, "breath": -0.95}),
        *_blink_triplet(1182, {**f_rel, "FACS_BrowUp_Inner": 0.26, "FACS_JawOpen_Gasp": 0.04, "FACS_Smirk_Cheeky": 0.20}, {**p_rel, "spine": (-3.6, -0.6, 0.4), "head": (3.6, 4.8, -3.0), "jaw": 1.2, "lid": (-1.2, 0.3), "breath": -0.65}, 14.0, 0.98),
        (1198, f_clk, {**p_clk, "breath": -0.45, "arm_l": a_rel[0], "arm_r": a_rel[1], "hand_l": "relaxed", "hand_r": "relaxed", "cascade": _CASC_RL}),
        (1234, f_clk, {**p_clk, "head": (5.4, -1.4, -14.0), "breath": 0.35, "arm_l": _duv_arm(1296)[0], "arm_r": _duv_arm(1296)[1], "hand_l": "duvet_pull", "hand_r": "duvet_pull"}),
        (1262, f_clk, {**p_clk, "head": (5.4, -1.4, -14.2), "breath": 0.45, "arm_l": _duv_arm(1296)[0], "arm_r": _duv_arm(1296)[1]}),
        # Beat 6C: Blink -> eye-led duvet tuck cascade (f1314: eye+0, head+5, clav+7, spine+9, L+12, R+16) -> peaceful sleep!
        (1288, f_clk, {**p_clk, "head": (5.0, -1.2, -13.0), "eye_yaw": -12.5, "eye_p": 6.0, "breath": -0.35, "arm_l": _duv_arm(1296)[0], "arm_r": _duv_arm(1296)[1]}),
        *_blink_triplet(1306, f_clk, {**p_clk, "spine": (-3.8, 0.0, -1.8), "neck": (0.4, 0.0, -3.2), "head": (2.2, 0.4, -5.0), "eye_yaw": -3.0, "eye_p": 1.0, "breath": -0.45, "arm_l": _duv_arm(1306)[0], "arm_r": _duv_arm(1306)[1]}, 13.5, 0.96),
        (1314, f_sm, dict(spine=(-6.8, 0.0, 0.0), breath=0.55, neck=(-1.0, 1.0, 0.0), head=(2.0, 4.8, -2.0), jaw=0.0, eye_yaw=0.0, eye_p=0.8, eye_conv=1.0, lid=(0.4, 0.0), arm_l=_duv_arm(1326)[0], arm_r=_duv_arm(1330)[1], hand_l="duvet_tuck", hand_r="duvet_tuck", cascade=_CASC_LR)),
        (1338, {**f_slp_e, "FACS_Blink_Both": 0.58, "FACS_Smile_Big": 0.24, "FACS_Smirk_Cheeky": 0.36}, dict(spine=(-8.6, 0.0, 0.0), breath=0.35, neck=(-1.5, 1.3, 0.0), head=(2.8, 7.2, -3.6), jaw=0.0, eye_p=1.5, lid=(3.5, 0.0), arm_l=_duv_arm(1338)[0], arm_r=_duv_arm(1338)[1], hand_l="duvet_sleep", hand_r="duvet_sleep")),
        (1352, f_slp_e, {**p_slp, "breath": -0.45, "arm_l": _duv_arm(1352)[0], "arm_r": _duv_arm(1352)[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep"}),
        (1362, f_slp_e, {**p_slp, "breath": 0.50, "arm_l": a_duv_slp[0], "arm_r": a_duv_slp[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep"}),
        (1392, f_slp_e, {**p_slp, "breath": -0.55, "head": (3.3, 9.2, -4.8), "arm_l": a_duv_slp[0], "arm_r": a_duv_slp[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep"}),
        (1418, f_slp_e, {**p_slp, "breath": 0.65, "head": (3.7, 9.7, -5.2), "arm_l": a_duv_slp[0], "arm_r": a_duv_slp[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep"}),
        (tf,   f_slp_e, {**p_slp, "breath": -0.40, "head": (3.5, 9.5, -5.0), "arm_l": a_duv_slp[0], "arm_r": a_duv_slp[1], "hand_l": "duvet_sleep", "hand_r": "duvet_sleep"}),
    ]
    return sorted(beats, key=lambda x: x[0])

def build_hero_character(scene: Any, col: Any, C: Any, eye_ll_col: Any = None) -> dict[str, Any]:
    """Load pre-baked Goyal Hero Master in bed, link eye/hair light collections, apply V5 shaders & bake staggered 11-beat acting."""
    _configure_cycles_curves(scene); total_f, rig_pos = int(getattr(C, "TOTAL_FRAMES", 1440)), getattr(C, "CHAR_POS", None)
    if rig_pos is None or float(rig_pos[2]) >= 0.0: rig_pos = _DEFAULT_RIG_POS
    hero = hero_master.load_goyal_hero_master(col, pos=rig_pos, yaw_rad=float(getattr(C, "CHAR_YAW_RAD", 0.0)), blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    rig_ik.force_rigify_fk_arms(rig)
    if (boots := hero.get("boots")) is not None: boots.hide_render = boots.hide_viewport = True
    ll_col = bpy.data.collections.get(eye_ll_col) if isinstance(eye_ll_col, str) else eye_ll_col; eye_ll_linked: list[str] = []
    if ll_col is not None:
        for ob in [eyes] + list(hero.get("tear_meniscus") or ()):
            if ob is not None:
                if ll_col not in ob.users_collection: ll_col.objects.link(ob)
                eye_ll_linked.append(ob.name)
    if (hl_col := bpy.data.collections.get("LL_P12_HairOnly")) is not None:
        [hl_col.objects.link(ob) for ob in (hero.get("hair"), hero.get("babyhair"), hero.get("scalp_cap")) if ob is not None and hl_col not in ob.users_collection]
    shader_info = hero_shaders.apply_all_p12_hero_shaders(hero)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}; beats = _build_timeline_beats(C)
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, facs, base_pos=tuple(rig_pos), max_f=total_f, **kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv
    if scene is not None: scene.frame_set(96)
    bpy.context.view_layer.update(); el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((0.0, 1.18, 1.25))
    if scene is not None: scene.frame_set(1)
    parts = {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}
    return {"rig": rig, "body": body, "eyes": eyes, "parts": parts, "eye_mid": eye_mid, "eye_ll_linked": eye_ll_linked,
            "shader_info": shader_info, "pose_info": {"keyframes": len(beats), "rig_pos": tuple(rig_pos)}, "is_goyal_master": True}
