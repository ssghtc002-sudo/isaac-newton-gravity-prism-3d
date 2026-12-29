"""p19_hero_acting.py — S3-19 Fast Analytical FK Hero Rig: Beat 3 Fingernail Scratch & Beat 6A/6B 27-lb Armor Slump (<= 345L)."""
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
import p19_contract as C_DEFAULT, p19_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID, _M4_ID = Quaternion((1.0, 0.0, 0.0, 0.0)), Matrix.Identity(4)
_STAND_LEG_L, _STAND_LEG_R = (-8.0, 0.0, 2.5, 16.0, -8.0), (-8.0, 0.0, -2.5, 16.0, -8.0)

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/can-gold-bar-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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

class _AnalyticalRig:
    """Zero-view_layer.update() analytical FK, 2-bone arm IK, wrist-frame & thumb-tip homing engine."""
    def __init__(self, rig: Any) -> None:
        self.rig = rig
        self.rest_m: dict[str, Matrix] = {b.name: b.matrix_local.copy() for b in rig.data.bones}
        self.rest_3: dict[str, Matrix] = {k: m.to_3x3() for k, m in self.rest_m.items()}
        self.rest_3_inv: dict[str, Matrix] = {k: m.inverted() for k, m in self.rest_3.items()}
        self.parent: dict[str, str | None] = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
        self.length: dict[str, float] = {b.name: float(b.length) for b in rig.data.bones}
        self.rel_m: dict[str, Matrix] = {bn: (self.rest_m[p].inverted() @ self.rest_m[bn]) if p is not None else self.rest_m[bn].copy() for bn, p in self.parent.items()}

    def char_q(self, bn: str, rx: float, ry: float, rz: float) -> Quaternion:
        r_ch = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix()
        return (self.rest_3_inv[bn] @ r_ch @ self.rest_3[bn]).to_quaternion().normalized()

    def fk_mat(self, bn: str, q_map: dict[str, Quaternion], cache: dict[str, Matrix]) -> Matrix:
        if bn in cache: return cache[bn]
        p = self.parent.get(bn)
        mp = self.fk_mat(p, q_map, cache) if p is not None else _M4_ID
        q = q_map.get(bn)
        m = (mp @ self.rel_m[bn] @ q.to_matrix().to_4x4()) if q is not None else (mp @ self.rel_m[bn])
        cache[bn] = m; return m

    def _orient_wrist(self, s: str, rig_mw: Matrix, des_fwd: Vector, des_palm: Vector, q_map: dict[str, Quaternion]) -> None:
        wr, lo_tw, f3, th = f"wrist.{s}", f"lowerarm02.{s}", f"finger3-1.{s}", f"finger1-1.{s}"
        if any(k not in self.rest_m for k in (wr, f3, th)): return
        d1 = des_fwd.normalized(); dp = des_palm - d1 * des_palm.dot(d1)
        if dp.length < 1e-5: return
        dp.normalize(); d3 = dp if s == "L" else -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed(); mw3 = rig_mw.to_3x3()
        def _delta() -> Quaternion:
            cc: dict[str, Matrix] = {}
            mw_wr, mw_f3, mw_th = self.fk_mat(wr, q_map, cc), self.fk_mat(f3, q_map, cc), self.fk_mat(th, q_map, cc)
            w0 = rig_mw @ mw_wr.translation; c1 = ((rig_mw @ mw_f3.translation) - w0).normalized(); vt = (rig_mw @ mw_th.translation) - w0
            c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m_cur = mw3 @ mw_wr.to_3x3()
            return (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
        q_d = _delta()
        if lo_tw in self.rest_m:
            tw_tot = math.degrees(q_d.to_euler("YXZ").y)
            tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.42), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
            tw_l = max(-85.0, min(85.0, tw_tot - tw_w))
            q_map[lo_tw] = Euler((0.0, math.radians(tw_l), 0.0), "YXZ").to_quaternion().normalized(); q_d = _delta()
        ew = (q_map.get(wr, _Q_ID) @ q_d).normalized().to_euler("YXZ")
        tw_wc = max(-18.0, min(18.0, math.degrees(ew.y))); fe_c = max(-40.0, min(40.0, math.degrees(ew.x)))
        q_map[wr] = Euler((math.radians(fe_c), math.radians(tw_wc), ew.z), "YXZ").to_quaternion().normalized()

    def solve_arm_ik(self, side: str, rig_mw: Matrix, tgt_w: Vector, pole_w: Vector, clav_deg: tuple[float, float, float], hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None, q_map: dict[str, Quaternion]) -> None:
        s = "L" if side.upper().startswith("L") else "R"
        cl, up, up_tw, lo, lo_tw, wr = f"clavicle.{s}", f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
        q_map[cl] = self.char_q(cl, *clav_deg)
        for bn in (up, up_tw, lo, lo_tw, wr): q_map[bn] = _Q_ID.copy()
        inv_mw = rig_mw.inverted(); tgt_r, pole_r = inv_mw @ tgt_w, inv_mw @ pole_w
        l1 = max(1e-4, (self.rest_m[lo].translation - self.rest_m[up].translation).length)
        l2 = max(1e-4, (self.rest_m[wr].translation - self.rest_m[lo].translation).length)
        c0: dict[str, Matrix] = {}; m_up0, m_lo0 = self.fk_mat(up, q_map, c0), self.fk_mat(lo, q_map, c0)
        s_pt = m_up0.translation.copy(); d_vec = tgt_r - s_pt
        d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, d_vec.length))
        u_dir = d_vec.normalized() if d_vec.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        p_vec = pole_r - s_pt; p_perp = p_vec - u_dir * p_vec.dot(u_dir)
        if p_perp.length < 1e-6: p_perp = u_dir.cross(Vector((0.0, 0.0, 1.0)) if abs(u_dir.z) < 0.9 else Vector((1.0, 0.0, 0.0)))
        p_perp.normalize(); cos_a = max(-0.9999, min(0.9999, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
        e_pt = s_pt + u_dir * (l1 * cos_a) + p_perp * (l1 * math.sqrt(max(0.0, 1.0 - cos_a * cos_a))); w_pt = s_pt + u_dir * d
        r_du = (m_lo0.translation - s_pt).normalized().rotation_difference((e_pt - s_pt).normalized()).to_matrix(); m3_u = m_up0.to_3x3()
        q_map[up] = (m3_u.inverted() @ r_du @ m3_u).to_quaternion().normalized()
        c1: dict[str, Matrix] = {}; m_lo1, m_wr1 = self.fk_mat(lo, q_map, c1), self.fk_mat(wr, q_map, c1)
        r_dl = (m_wr1.translation - m_lo1.translation).normalized().rotation_difference((w_pt - m_lo1.translation).normalized()).to_matrix(); m3_l = m_lo1.to_3x3()
        q_map[lo] = (m3_l.inverted() @ r_dl @ m3_l).to_quaternion().normalized()
        if hframe is not None: self._orient_wrist(s, rig_mw, Vector(hframe[0]), Vector(hframe[1]), q_map)

def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn; pb.keyframe_insert("rotation_quaternion", frame=int(f))

def _apply_hand_pose(rig: Any, side: str, mode: str, f: int, q_map: dict[str, Quaternion]) -> None:
    """Analytical finger poses: index_scratch (Beat 3), bar_cradle/bar_brace (Beat 6A/6B), hip_rest, shrug_open & relaxed."""
    presets = {
        "index_scratch": ((20.0, 34.0, 40.0, 46.0), (4.0, -1.0, -2.5, -4.5), (14.0, -8.0, 14.0, 10.0)),
        "thumb_scratch": ((78.0, 88.0, 92.0, 94.0), (2.0, 0.0, -1.5, -3.5), (-8.0, -14.0, -4.0, -6.0)),
        "bar_cradle": ((84.0, 90.0, 92.0, 88.0), (1.0, 0.0, -1.0, -2.0), (10.0, -8.0, 10.0, 8.0)),
        "bar_brace": ((86.0, 92.0, 94.0, 90.0), (1.0, 0.0, -1.0, -2.0), (10.0, -8.0, 10.0, 8.0)),
        "hip_rest": ((44.0, 50.0, 56.0, 60.0), (3.0, 0.5, -1.0, -2.5), (16.0, -6.0, 14.0, 10.0)),
        "shrug_open": ((10.0, 13.0, 16.0, 20.0), (6.0, 2.0, -2.0, -5.5), (4.0, -14.0, 4.0, 3.0)),
        "relaxed": ((16.0, 19.0, 22.0, 25.0), (3.0, 0.5, -1.0, -2.5), (10.0, -8.0, 8.0, 6.0)),
    }
    if mode not in presets: mc.apply_hand_gesture(rig, side, mode, frame=int(f)); return
    s, sgn = ("L", 1.0) if side.upper().startswith("L") else ("R", -1.0)
    curls, splays, (t1x, t1z, t2x, t3x) = presets[mode]
    seg_w = ((1, 0.42), (2, 0.38), (3, 0.20)) if mode.startswith("bar_") else ((1, 0.36), (2, 0.40), (3, 0.24))
    for idx, (bc, sp) in enumerate(zip(curls, splays), start=2):
        for seg, mul in seg_w:
            bn = f"finger{idx}-{seg}.{s}"
            if (pb := rig.pose.bones.get(bn)) is not None:
                eul = Euler((math.radians(bc * mul), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ")
                pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()
    for bn, rx, rz in ((f"finger1-1.{s}", t1x, t1z * sgn), (f"finger1-2.{s}", t2x, 0.0), (f"finger1-3.{s}", t3x, 0.0)):
        if (pb := rig.pose.bones.get(bn)) is not None:
            eul = Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ")
            pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()

def _key_beat(arig: _AnalyticalRig, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float], kw: dict[str, Any]) -> tuple[Vector, Vector]:
    """Keyframe 1 beat via pure analytical FK/IK (ZERO view_layer.update calls!) & return `(eye_mid_w, eye_fwd_w)`."""
    rig, loc, yaw = arig.rig, Vector(kw["rig_loc"]), math.radians(float(kw.get("rig_yaw_deg", 0.0)))
    rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", Euler((0.0, 0.0, yaw), "XYZ")
    rig.keyframe_insert("location", frame=int(f)); rig.keyframe_insert("rotation_euler", frame=int(f))
    rig_mw = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
    q_map: dict[str, Quaternion] = {}
    for side, leg in (("L", kw.get("leg_l", _STAND_LEG_L)), ("R", kw.get("leg_r", _STAND_LEG_R))):
        q_map[f"upperleg01.{side}"] = arig.char_q(f"upperleg01.{side}", leg[0], leg[1], leg[2])
        q_map[f"lowerleg01.{side}"] = arig.char_q(f"lowerleg01.{side}", leg[3], 0.0, 0.0)
        q_map[f"foot.{side}"] = arig.char_q(f"foot.{side}", leg[4], 0.0, 0.0)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0)); br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), max(-0.25, min(0.15, float(kw.get("eye_conv", 0.0)))), kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))), ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ):
        if bn in arig.rest_m: q_map[bn] = arig.char_q(bn, rx, ry, rz)
    _apply_hand_pose(rig, "L", kw.get("hand_l", "relaxed"), f, q_map); _apply_hand_pose(rig, "R", kw.get("hand_r", "relaxed"), f, q_map)
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])):
        tgt_v, pole_v, clav_d, hf = Vector(a_spec[0]), Vector(a_spec[1]), a_spec[2], a_spec[3]
        p_key, tip_bn = f"palm_tgt_{side.lower()}", ("finger2-3.R" if "index_tgt" in kw else ("finger1-3.R" if "thumb_tgt" in kw else ""))
        if side == "R" and tip_bn:
            t_des = Vector(kw["index_tgt"] if "index_tgt" in kw else kw["thumb_tgt"])
            for _ in range(4):
                arig.solve_arm_ik("R", rig_mw, tgt_v, pole_v, clav_d, hf, q_map)
                mt = arig.fk_mat(tip_bn, q_map, {}); tip_w = rig_mw @ (mt @ Vector((0.0, arig.length[tip_bn], 0.0)))
                err = t_des - tip_w
                if err.length < 0.0003: break
                tgt_v = tgt_v + err
        elif p_key in kw:
            p_des = Vector(kw[p_key])
            for _ in range(4):
                arig.solve_arm_ik(side, rig_mw, tgt_v, pole_v, clav_d, hf, q_map)
                cc: dict[str, Matrix] = {}
                w0 = rig_mw @ arig.fk_mat(f"wrist.{side}", q_map, cc).translation
                f3 = rig_mw @ arig.fk_mat(f"finger3-1.{side}", q_map, cc).translation
                th = rig_mw @ arig.fk_mat(f"finger1-1.{side}", q_map, cc).translation
                c1 = (f3 - w0).normalized(); vt = th - w0
                n_p = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized()
                if side == "R": n_p = -n_p
                err = p_des - ((w0 * 0.45 + f3 * 0.55) + n_p * 0.013)
                if err.length < 0.0003: break
                tgt_v = tgt_v + err
        else: arig.solve_arm_ik(side, rig_mw, tgt_v, pole_v, clav_d, hf, q_map)
    for bn, q in q_map.items():
        if not bn.startswith("finger"): _set_q_local(rig, bn, q, f, pq)
    clean_facs = {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}; clean_facs["FACS_CheekSquint_L"] = clean_facs["FACS_CheekSquint_R"] = 0.0
    hero_facs.keyframe_facs_values(body, clean_facs, f)
    ec_c: dict[str, Matrix] = {}; ml, mr = arig.fk_mat("eye.L", q_map, ec_c), arig.fk_mat("eye.R", q_map, ec_c)
    el_h, er_h = rig_mw @ ml.translation, rig_mw @ mr.translation
    return (el_h + er_h) * 0.5, (((rig_mw @ (ml @ Vector((0.0, arig.length["eye.L"], 0.0)))) - el_h).normalized() + ((rig_mw @ (mr @ Vector((0.0, arig.length["eye.R"], 0.0)))) - er_h).normalized()).normalized()

def _configure_eye_catchlight(col: Any, C: Any, eyes: Any, tear_m: list[Any], eye_tracks: list[tuple[int, Vector, Vector]], eye_catchlight: Any, eyes_only_col: Any) -> tuple[Vector, list[str], Any]:
    """Configure 95W 0.032m off-axis 10:30 Eyes-Only catchlight analytically (ZERO view_layer.update loops!)."""
    ll_col = (bpy.data.collections.get(eyes_only_col) or bpy.data.collections.new(eyes_only_col)) if isinstance(eyes_only_col, str) else (eyes_only_col or bpy.data.collections.get("LL_P19_EyesOnly") or bpy.data.collections.new("LL_P19_EyesOnly"))
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P19_EyeCatchlight") or bpy.data.objects.get("Light_P19_EyeCatchlight")
    if l_eye is None: l_eye = bpy.data.objects.new("L_P19_EyeCatchlight", bpy.data.lights.new("L_P19_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 90.0, (0.98, 0.99, 1.00), "SQUARE", 0.028
    if hasattr(ld, "spread"): ld.spread = math.radians(38.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"
    up_w, eye_mid_ref = Vector((0.0, 0.0, 1.0)), Vector(C.HERO_EYES_STAND)
    for fr, em, e_fwd in eye_tracks:
        if fr == 1135: eye_mid_ref = em.copy()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_fwd = -v_cam
        cam_r = cam_fwd.cross(up_w); cam_r = cam_r.normalized() if cam_r.length > 1e-5 else Vector((1.0, 0.0, 0.0)); cam_u = cam_r.cross(cam_fwd).normalized()
        n_1030 = (e_fwd + 0.46 * cam_u - 0.38 * cam_r).normalized(); l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        if l_dir.dot(e_fwd) < 0.12: l_dir = (e_fwd + 0.50 * cam_u - 0.42 * cam_r).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * 0.82, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(624,))
    return eye_mid_ref, linked, l_eye

def _chest_bar_mw(C: Any, fr: int) -> Matrix:
    s = float(C.hero_slump_at(fr))
    tug = -0.007 * math.sin(math.pi * C.clamp01((fr - 1200.0) / 32.0)) if 1200 <= fr <= 1232 else 0.0
    breath = 0.0014 * math.sin(2.0 * math.pi * (fr / 150.0)) * (1.0 - 0.7 * s)
    loc = Vector((0.0, 0.866 - 0.085 * s, float(C.HERO_CHEST_ARMOR_Z0) + float(C.HERO_SLUMP_DZ) * s + tug + breath))
    return Matrix.Translation(loc) @ Euler((0.14 * s, 0.0, 0.0), "XYZ").to_matrix().to_4x4()

def _build_timeline_beats(C: Any, z_ground: float) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf, sc = int(C.TOTAL_FRAMES), Vector(C.SCRATCH_CORNER_WORLD)
    # Beat 3 (f451..624): Natural 45-deg front-right corner grip (thumb+index on -Y front face, mid+ring+pinky flush on +X side face, forearm low!)
    b3_loc, b3_yaw = (0.480, 0.340, -0.340), 42.0
    a3_l = ((0.760, 0.440, 0.700), (0.860, 0.520, 0.860), (2.0, 3.0, -1.0), ((0.0, -0.40, -0.91), (-0.95, 0.25, -0.18)))
    a3_r_hf = ((-0.44, 0.36, 0.82), (-0.84, 0.54, -0.06))
    b3_base = dict(rig_loc=b3_loc, rig_yaw_deg=b3_yaw, spine=(2.0, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0), hand_l="relaxed", hand_r="index_scratch", arm_l=a3_l)
    f_neut = {"FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    def _b3(fr: int, dx: float, dy: float, dz: float) -> tuple[int, dict[str, float], dict[str, Any]]:
        w = float(C.fingernail_scratch_at(fr))
        t_w = (float(sc.x) + dx, float(sc.y) - 0.008 + dy, float(sc.z) + 0.018 - 0.036 * w + dz)
        return (fr, f_neut, {**b3_base, "index_tgt": t_w, "arm_r": ((t_w[0] + 0.088, t_w[1] - 0.034, t_w[2] - 0.128), (0.260, 0.240, 0.880), (1.0, -3.5, 2.0), a3_r_hf)})
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        _b3(451, 0.026, -0.026, 0.016), _b3(480, 0.010, -0.012, 0.006), _b3(492, 0.0, 0.0, 0.0),
        _b3(510, 0.0, 0.0, 0.0), _b3(528, 0.0, 0.0, 0.0), _b3(558, 0.0, 0.0, 0.0),
        _b3(588, 0.0, 0.0, 0.0), _b3(608, 0.014, -0.018, -0.004), _b3(624, 0.026, -0.028, -0.008),
    ]
    # Beat 6A/6B (1135..1440): Both palms firmly cradling/gripping lower sides & bottom corners of 27-lb chest gold bar!
    bx, by, bz = float(C.HERO_BASE_POS[0]), float(C.HERO_BASE_POS[1]), float(C.HERO_BASE_POS[2]) + z_ground
    f_brace = {"FACS_BrowFurrow": 0.46, "FACS_LipPress": 0.36, "FACS_NeckTension": 0.42, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    f_strain = {"FACS_BrowFurrow": 0.84, "FACS_LipPress": 0.58, "FACS_LipCornerDown": 0.52, "FACS_NoseScrunch": 0.24, "FACS_NeckTension": 0.82, "FACS_NostrilFlare": 0.48, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    f_sigh = {"FACS_BrowFurrow": 0.34, "FACS_BrowUp_Inner": 0.46, "FACS_LipCornerDown": 0.72, "FACS_LipPress": 0.26, "FACS_NeckTension": 0.38, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    f_dead1 = {"FACS_BrowFurrow": 0.16, "FACS_BrowUp_Inner": 0.60, "FACS_LipCornerDown": 0.84, "FACS_LipPress": 0.30, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    f_dead2 = {"FACS_BrowFurrow": 0.12, "FACS_BrowUp_Inner": 0.66, "FACS_LipCornerDown": 0.90, "FACS_LipPress": 0.34, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    def _b6(fr: int, facs: dict[str, float], strain: float = 0.0, **ov: Any) -> tuple[int, dict[str, float], dict[str, Any]]:
        s = float(C.hero_slump_at(fr)); tug = -0.007 * math.sin(math.pi * C.clamp01((fr - 1200.0) / 32.0)) if 1200 <= fr <= 1232 else 0.0
        dz = float(C.HERO_SLUMP_DZ) * s + tug * (1.0 - s)
        kx = math.degrees(math.acos(max(0.45, min(0.992, 1.0 - (0.008 - dz) / 0.862))))
        leg_l, leg_r = (-kx, 0.0, 2.5 + 2.5 * s, kx * 1.96, -kx * 0.96), (-kx, 0.0, -2.5 - 2.5 * s, kx * 1.96, -kx * 0.96)
        bmw = _chest_bar_mw(C, fr); br3 = bmw.to_3x3()
        pl_w, pr_w = bmw @ Vector((0.077, -0.013, -0.128)), bmw @ Vector((-0.077, -0.013, -0.128))
        wl_w, wr_w = bmw @ Vector((0.099, 0.026, -0.149)), bmw @ Vector((-0.099, 0.026, -0.149))
        fl_w, fr_w = tuple((br3 @ Vector((-0.06, -0.96, 0.27))).normalized()), tuple((br3 @ Vector((0.06, -0.96, 0.27))).normalized())
        nl_w, nr_w = tuple((br3 @ Vector((-0.91, 0.12, 0.39))).normalized()), tuple((br3 @ Vector((0.91, 0.12, 0.39))).normalized())
        cx, py_e, pz_e = -4.0 - 3.0 * s - 1.5 * strain, (by - 0.065 * s) - 0.24, bmw.translation.z - 0.30
        arm_l = (tuple(wl_w), (0.42 + 0.02 * s, py_e, pz_e), (cx, -2.0, -2.0), (fl_w, nl_w))
        arm_r = (tuple(wr_w), (-(0.42 + 0.02 * s), py_e, pz_e), (cx, 2.0, 2.0), (fr_w, nr_w))
        d = dict(rig_loc=(bx, by - 0.065 * s, bz + dz), rig_yaw_deg=0.0, leg_l=leg_l, leg_r=leg_r,
                 spine=(4.0 + 10.5 * s + 2.5 * strain, 0.0, 4.0 + 2.0 * s), neck=(1.0 - 2.0 * s, 0.0, 5.5 + 1.5 * s),
                 head=(2.0 - 4.5 * s, -0.6 * s, 11.5 + 3.0 * s), jaw=0.0, eye_p=2.0 - 7.6 * s, eye_yaw=7.5 - 13.3 * s, eye_conv=0.0, lid=(-1.4, 0.0), breath=0.0,
                 arm_l=arm_l, arm_r=arm_r, palm_tgt_l=tuple(pl_w), palm_tgt_r=tuple(pr_w),
                 hand_l="bar_cradle" if s < 0.6 else "bar_brace", hand_r="bar_cradle" if s < 0.6 else "bar_brace")
        d.update(ov); return (fr, facs, d)
    beats.extend([
        _b6(1135, f_brace, 0.15, breath=-0.35), _b6(1172, f_brace, 0.40, breath=0.45),
        _b6(1175, {**f_brace, "FACS_Blink_Both": 0.96}, 0.45, lid=(14.0, 0.0)), _b6(1180, f_brace, 0.50, breath=-0.30),
        _b6(1212, f_strain, 1.00, jaw=2.8, head=(5.5, -1.2, 10.0), eye_p=4.5, breath=-0.85),
        _b6(1245, f_strain, 0.95, jaw=2.4, head=(4.8, -0.8, 11.5), eye_p=4.0, breath=0.55),
        _b6(1266, f_strain, 0.90, jaw=2.0, head=(4.0, -0.5, 12.0), eye_p=3.2, breath=-0.45),
        _b6(1272, f_strain, 0.90, jaw=2.6, head=(4.0, -0.6, 12.0), eye_p=1.8, eye_yaw=0.0, breath=-0.70),
        _b6(1292, f_strain, 0.75, jaw=2.4, head=(3.2, -1.0, 12.8), eye_p=-0.4, eye_yaw=-1.8, breath=-0.50),
        _b6(1310, f_strain, 0.55, jaw=1.6, head=(1.2, -0.8, 13.5), eye_p=-2.6, eye_yaw=-3.6, breath=0.35),
        _b6(1313, {**f_sigh, "FACS_Blink_Both": 0.96}, 0.45, jaw=1.2, lid=(14.0, 0.0), head=(0.5, -0.8, 13.8), eye_p=-3.0, eye_yaw=-4.0),
        _b6(1318, f_sigh, 0.35, jaw=2.2, head=(-0.4, -0.6, 14.0), eye_p=-3.6, eye_yaw=-4.6, breath=-0.40),
        _b6(1332, f_sigh, 0.20, jaw=2.8, head=(-1.6, -0.6, 14.4), eye_p=-4.8, eye_yaw=-5.4, breath=-0.65),
        _b6(1356, f_dead1, 0.0, jaw=0.8, head=(-2.4, -0.6, 14.8), eye_p=-5.8, eye_yaw=-6.0, breath=0.40),
        _b6(1380, f_dead1, 0.0, jaw=0.0, head=(-2.6, -1.2, 15.2), eye_p=-5.8, eye_yaw=-6.4, breath=-0.45),
        _b6(1408, f_dead2, 0.0, jaw=0.0, head=(-2.0, -1.8, 15.8), eye_p=-5.6, eye_yaw=-7.0, breath=0.50),
        _b6(1430, f_dead2, 0.0, jaw=0.0, head=(-2.8, -1.0, 15.0), eye_p=-5.8, eye_yaw=-6.2, breath=-0.35),
        _b6(tf, f_dead2, 0.0, jaw=0.0, head=(-2.4, -1.2, 15.2), eye_p=-5.8, eye_yaw=-6.4, breath=0.25),
    ])
    return sorted(beats, key=lambda x: x[0])

def build_hero_acting(scene: Any, col: Any, C: Any = None, eye_ll_col: Any = None, env_root: Any = None, eye_catchlight: Any = None, **extra: Any) -> dict[str, Any]:
    """Load Goyal Hero Master, apply Day-1 shaders, analytical FK Beat 3 scratch & Beat 6A/6B slump + 95W catchlight."""
    C = C or C_DEFAULT; eyes_only_col = eye_ll_col or extra.get("eyes_only_col")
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
    boot_min_z = min((float(v.co.z) for v in boots.data.vertices), default=-0.0156) if (boots and boots.type == "MESH") else -0.0156
    z_ground = max(0.0, -boot_min_z)
    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    arig, pq, eye_tracks, beats = _AnalyticalRig(rig), {}, [], _build_timeline_beats(C, z_ground)
    for fr, facs, kw in beats:
        em, ef = _key_beat(arig, body, fr, pq, facs, kw); eye_tracks.append((fr, em, ef))
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(624,))
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    tf = int(C.TOTAL_FRAMES)
    b6_0 = int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS.get("6A_ARMOR_STRAP_HERO", (1134, tf)))[0])
    vis_wins = [(int(C.BEATS["3_FINGERNAIL_SCRATCH"][0]), int(C.BEATS["3_FINGERNAIL_SCRATCH"][1])), (b6_0, tf)]
    undershirt = hero.get("undershirt"); all_hero = {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True
    eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(col, C, eyes, list(hero.get("tear_meniscus") or ()), eye_tracks, eye_catchlight, eyes_only_col)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid,
        "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "z_ground": z_ground, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
