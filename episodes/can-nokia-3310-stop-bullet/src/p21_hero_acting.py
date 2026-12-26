"""p21_hero_acting.py — S3-21 Fast Analytical FK Hero Rig: Beat 1B Bench Rest & Beat 6A-6C Phone #4 Reveal/Boot/Smirk (<= 345L)."""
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
import p21_contract as C_DEFAULT, p21_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID, _M4_ID = Quaternion((1.0, 0.0, 0.0, 0.0)), Matrix.Identity(4)

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/can-nokia-3310-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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
    """Zero-view_layer.update() analytical FK, 2-bone arm IK & wrist-frame orientation engine."""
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
        wr, lo1, lo2, f3, th = f"wrist.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"finger3-1.{s}", f"finger1-1.{s}"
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
        # Distribute forearm roll across lowerarm01 (40%) + lowerarm02 (50%) via exact Y swing-twist so cuff never pinches!
        for _ in range(3):
            q_d = _delta(); tw = 2.0 * math.atan2(q_d.y, q_d.w)
            tw = tw - 2.0 * math.pi if tw > math.pi else (tw + 2.0 * math.pi if tw < -math.pi else tw)
            if abs(tw) < 1e-4: break
            if lo1 in self.rest_m: q_map[lo1] = (q_map.get(lo1, _Q_ID) @ Euler((0.0, tw * 0.40, 0.0), "XYZ").to_quaternion()).normalized()
            if lo2 in self.rest_m: q_map[lo2] = (q_map.get(lo2, _Q_ID) @ Euler((0.0, tw * 0.50, 0.0), "XYZ").to_quaternion()).normalized()
        q_map[wr] = (q_map.get(wr, _Q_ID) @ _delta()).normalized()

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

_PINCH_SEGS: dict[str, tuple[tuple[tuple[tuple[float, float, float], ...], ...], tuple[tuple[float, float, float], ...]]] = {
    "nokia_grip": (
        (((42.0, 0.0, -2.0), (50.0, 0.0, 0.0), (22.0, 0.0, 0.0)), ((44.0, 0.0, -1.0), (52.0, 0.0, 0.0), (24.0, 0.0, 0.0)),
         ((46.0, 0.0, 0.0), (52.0, 0.0, 0.0), (24.0, 0.0, 0.0)), ((50.0, 0.0, 0.0), (56.0, 0.0, 0.0), (26.0, 0.0, 0.0))),
        ((-16.0, -5.0, 39.0), (18.0, 0.0, -6.0), (14.0, 0.0, -4.0)),
    ),
    "nokia_reach": (
        (((20.0, 0.0, 3.0), (26.0, 0.0, 0.0), (16.0, 0.0, 0.0)), ((22.0, 0.0, 1.0), (28.0, 0.0, 0.0), (18.0, 0.0, 0.0)),
         ((22.0, 0.0, -1.0), (28.0, 0.0, 0.0), (18.0, 0.0, 0.0)), ((24.0, 0.0, -3.0), (28.0, 0.0, 0.0), (18.0, 0.0, 0.0))),
        ((-18.0, -4.0, 42.0), (22.0, 0.0, -12.0), (26.0, 0.0, -8.0)),
    ),
}

def _apply_hand_pose(rig: Any, side: str, mode: str, f: int, q_map: dict[str, Quaternion]) -> None:
    """Analytical finger poses: `bench_rest`, `bench_relaxed` (soft Beat-6 curl), `nokia_grip` (cradle bezel) & `relaxed`."""
    s, sgn = ("L", 1.0) if side.upper().startswith("L") else ("R", -1.0)
    if mode in _PINCH_SEGS:
        f_segs, th_segs = _PINCH_SEGS[mode]
        for idx, segs in enumerate(f_segs, start=2):
            for seg, (rx, ry, rz) in enumerate(segs, start=1):
                if (pb := rig.pose.bones.get(bn := f"finger{idx}-{seg}.{s}")) is not None:
                    eul = Euler((math.radians(rx), math.radians(ry * sgn), math.radians(rz * sgn)), "XYZ")
                    pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()
        for seg, (rx, ry, rz) in enumerate(th_segs, start=1):
            if (pb := rig.pose.bones.get(bn := f"finger1-{seg}.{s}")) is not None:
                eul = Euler((math.radians(rx), math.radians(ry * sgn), math.radians(rz * sgn)), "XYZ")
                pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()
        return
    presets = {"bench_rest": ((6.0, 8.0, 10.0, 12.0), (4.0, 1.0, -2.0, -5.0), (4.0, -12.0, 4.0, 4.0)),
               "bench_relaxed": ((28.0, 26.0, 28.0, 32.0), (-10.5, -3.5, 6.5, 13.0), (-4.0, -4.0, 4.0, 4.0)),
               "relaxed": ((16.0, 20.0, 24.0, 28.0), (3.0, 0.5, -1.5, -3.5), (10.0, -10.0, 8.0, 6.0))}
    if mode not in presets: mc.apply_hand_gesture(rig, side, mode, frame=int(f)); return
    curls, splays, (t1x, t1z, t2x, t3x) = presets[mode]
    for idx, (bc, sp) in enumerate(zip(curls, splays), start=2):
        for seg, mul in ((1, 0.16), (2, 0.50), (3, 0.34)):
            if (pb := rig.pose.bones.get(bn := f"finger{idx}-{seg}.{s}")) is not None:
                eul = Euler((math.radians(bc * mul), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ")
                pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()
    for bn, rx, rz in ((f"finger1-1.{s}", t1x, t1z * sgn), (f"finger1-2.{s}", t2x, 0.0), (f"finger1-3.{s}", t3x, 0.0)):
        if (pb := rig.pose.bones.get(bn)) is not None:
            eul = Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ")
            pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(f)); q_map[bn] = eul.to_quaternion()

def _leg_stance(dz: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """Cosine-law knee bend keeping boots grounded at floor Z=0 while aligning eyes to HERO_EYES_WORLD."""
    kx = math.degrees(math.acos(max(0.48, min(0.992, 1.0 - (0.008 - dz) / 0.862))))
    return ((-kx, 0.0, 3.0, kx * 1.96, -kx * 0.96), (-kx, 0.0, -3.0, kx * 1.96, -kx * 0.96))

def _key_beat(arig: _AnalyticalRig, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float], kw: dict[str, Any]) -> tuple[Vector, Vector]:
    """Keyframe 1 beat via pure analytical FK/IK (ZERO view_layer.update calls!) & return `(eye_mid_w, eye_fwd_w)`."""
    rig, loc, yaw = arig.rig, Vector(kw["rig_loc"]), math.radians(float(kw.get("rig_yaw_deg", 12.0)))
    rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", Euler((0.0, 0.0, yaw), "XYZ")
    rig.keyframe_insert("location", frame=int(f)); rig.keyframe_insert("rotation_euler", frame=int(f))
    rig_mw = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
    q_map: dict[str, Quaternion] = {}
    leg_l, leg_r = _leg_stance(float(kw.get("leg_dz", -0.155)))
    for side, leg in (("L", leg_l), ("R", leg_r)):
        q_map[f"upperleg01.{side}"] = arig.char_q(f"upperleg01.{side}", leg[0], leg[1], leg[2])
        q_map[f"lowerleg01.{side}"] = arig.char_q(f"lowerleg01.{side}", leg[3], 0.0, 0.0)
        q_map[f"foot.{side}"] = arig.char_q(f"foot.{side}", leg[4], 0.0, 0.0)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0)); br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.7)), kw.get("lid", (-1.4, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))), ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ):
        if bn in arig.rest_m: q_map[bn] = arig.char_q(bn, rx, ry, rz)
    _apply_hand_pose(rig, "L", kw.get("hand_l", "bench_rest"), f, q_map); _apply_hand_pose(rig, "R", kw.get("hand_r", "bench_rest"), f, q_map)
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])):
        arig.solve_arm_ik(side, rig_mw, Vector(a_spec[0]), Vector(a_spec[1]), a_spec[2], a_spec[3], q_map)
    for bn, q in q_map.items():
        if not bn.startswith("finger"): _set_q_local(rig, bn, q, f, pq)
    clean_facs = {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}; clean_facs["FACS_CheekSquint_L"] = clean_facs["FACS_CheekSquint_R"] = 0.0
    hero_facs.keyframe_facs_values(body, clean_facs, f)
    ec_c: dict[str, Matrix] = {}; ml, mr = arig.fk_mat("eye.L", q_map, ec_c), arig.fk_mat("eye.R", q_map, ec_c)
    el_h, er_h = rig_mw @ ml.translation, rig_mw @ mr.translation
    return (el_h + er_h) * 0.5, (((rig_mw @ (ml @ Vector((0.0, arig.length["eye.L"], 0.0)))) - el_h).normalized() + ((rig_mw @ (mr @ Vector((0.0, arig.length["eye.R"], 0.0)))) - er_h).normalized()).normalized()

def _configure_eye_catchlight(col: Any, C: Any, eyes: Any, tear_m: list[Any], eye_tracks: list[tuple[int, Vector, Vector]], eye_catchlight: Any, eyes_only_col: Any) -> tuple[Vector, list[str], Any]:
    """Configure off-axis 10:30 Eyes-Only catchlight analytically across Beat 1B (79..192) & Beat 6 (1147..1440)."""
    ll_col = (bpy.data.collections.get(eyes_only_col) or bpy.data.collections.new(eyes_only_col)) if isinstance(eyes_only_col, str) else (eyes_only_col or bpy.data.collections.get("LL_P21_EyesOnly") or bpy.data.collections.new("LL_P21_EyesOnly"))
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P21_EyeCatchlight") or bpy.data.objects.get("Light_P21_EyeCatchlight")
    if l_eye is None: l_eye = bpy.data.objects.new("L_P21_EyeCatchlight", bpy.data.lights.new("L_P21_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 90.0, (0.98, 0.99, 1.00), "SQUARE", 0.028
    if hasattr(ld, "spread"): ld.spread = math.radians(44.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.hide_render = l_eye.hide_viewport = False
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"
    up_w, eye_mid_ref = Vector((0.0, 0.0, 1.0)), Vector(C.HERO_EYES_WORLD)
    for fr, em, e_fwd in eye_tracks:
        if fr == 1356: eye_mid_ref = em.copy()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_fwd = -v_cam
        cam_r = cam_fwd.cross(up_w); cam_r = cam_r.normalized() if cam_r.length > 1e-5 else Vector((1.0, 0.0, 0.0)); cam_u = cam_r.cross(cam_fwd).normalized()
        # Strictly off-axis 10:30 cornea normal (~20deg off cam / ~23deg off pupil -> upper-left iris, 0 center glare!)
        n_1030 = (v_cam + 0.27 * cam_u - 0.22 * cam_r).normalized()
        l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        if l_dir.dot(v_cam) < 0.20: l_dir = (v_cam + 0.36 * cam_u - 0.28 * cam_r).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * 0.62, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    for fr, en, sz in ((1, 130.0, 0.032), (192, 130.0, 0.032), (1147, 90.0, 0.028), (int(C.TOTAL_FRAMES), 90.0, 0.028)):
        ld.energy, ld.size = en, sz; ld.keyframe_insert("energy", frame=fr); ld.keyframe_insert("size", frame=fr)
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(192, 1146))
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy", "size"))
    return eye_mid_ref, linked, l_eye

def _blink(f0: int, f_pk: int, f1: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f0, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.95}, {**kw, "lid": (14.0, 0.0)}), (f1, facs, kw)]

def _nokia_left_arm(p4: tuple[float, float, float], lf: float = 1.0, reach_w: float = 0.0) -> tuple[Any, ...]:
    """Left hand cradle grip in Phone #4 frame: palm cleanly behind lower shell, thumb & 4 fingers outside polycarbonate rails."""
    p4_v = Vector(p4); r3 = Euler((math.radians(4.0 * lf), 0.0, math.radians(26.0 * lf)), "XYZ").to_matrix()
    wr = tuple(p4_v + (r3 @ Vector((-0.036 - 0.012 * reach_w, 0.088 + 0.018 * reach_w, -0.046 - 0.008 * reach_w))))
    pole = (p4_v.x + 0.14, p4_v.y + 0.22, p4_v.z - 0.34)
    hf = (tuple(r3 @ Vector((0.86, -0.18, 0.48))), tuple(r3 @ Vector((-0.10, -0.97, -0.20))))
    return (wr, pole, (2.5 - 1.0 * reach_w, -2.0, -2.0), hf)

def _build_timeline_beats(C: Any, base_loc: tuple[float, float, float], dz_stand: float) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf, zb, (bx, by, bz) = int(C.TOTAL_FRAMES), float(C.Z_BENCH), base_loc
    # Beat 1B left hand resting flush on front-left overshirt (>=30cm clear of vice anvil, 5/5 fingers visible, elbow <=0.82 NDC X)
    a_l_bench = ((bx + 0.25, by - 0.11, zb + 0.255), (bx + 0.26, by + 0.14, zb + 0.11), (1.0, -1.5, -1.5), ((-0.78, -0.58, -0.20), (-0.52, 0.84, -0.14)))
    a_r_bench = ((bx - 0.18, by - 0.28, zb + 0.054), (bx - 0.38, by - 0.08, zb + 0.23), (2.0, 4.0, 2.5), ((0.12, -0.99, 0.08), (0.0, -0.08, -0.997)))
    a_r_rest6 = ((bx - 0.16, by - 0.26, zb + 0.0575), (bx - 0.36, by - 0.06, zb + 0.23), (1.5, 3.5, 2.0), ((0.12, -0.998, 0.04), (0.0, -0.04, -0.999)))

    # Calibrated FACS (CheekSquint ALWAYS 0.0, EyeWide >= 0.18 so lower lids never hide irises!)
    f_obs = {"FACS_BrowFurrow": 0.16, "FACS_BrowUp_Outer": 0.14, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20}
    f_cur = {"FACS_BrowFurrow": 0.30, "FACS_LipPress": 0.16, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20}
    f_lift = {"FACS_BrowUp_Outer": 0.24, "FACS_BrowUp_Inner": 0.18, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22}
    f_surp = {"FACS_BrowUp_Outer": 0.55, "FACS_BrowUp_Inner": 0.45, "FACS_EyeWide_L": 0.35, "FACS_EyeWide_R": 0.35, "FACS_LipPart_Teeth": 0.14}
    f_nod = {"FACS_BrowUp_Inner": 0.40, "FACS_BrowUp_Outer": 0.34, "FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_Smirk_Cheeky": 0.08}
    f_rise = {"FACS_BrowUp_Inner": 0.34, "FACS_BrowUp_Outer": 0.32, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_Smirk_Cheeky": 0.52, "FACS_Smile_Big": 0.08}
    f_smk = {"FACS_Smirk_Cheeky": 0.96, "FACS_Smile_Big": 0.18, "FACS_BrowUp_Outer": 0.24, "FACS_BrowUp_Inner": 0.05, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_LipPart_Teeth": 0.06}

    # Beat 1B (79..192): Right hand grounded on oak bench Z=0.880, left hand cleanly on front-left waist (zero vice clip)
    p_1b = dict(rig_loc=(bx, by, bz), rig_yaw_deg=12.0, leg_dz=dz_stand, spine=(8.0, 0.0, 5.0), neck=(2.0, 0.0, 4.0), head=(6.0, -0.8, 8.0), jaw=0.0, eye_p=7.5, eye_yaw=4.5, lid=(-1.4, 0.0), arm_l=a_l_bench, arm_r=a_r_bench, hand_l="relaxed", hand_r="bench_rest")

    def _b6_lift(fr: int, facs: dict[str, float], **ov: Any) -> tuple[int, dict[str, float], dict[str, Any]]:
        lf = float(C.phone4_lift_factor(fr)); lean = 1.0 - lf
        p4_raw = C.stack_nokia_pos_at(3, fr); p4 = (p4_raw[0], p4_raw[1] + 0.0232 * lean, p4_raw[2])
        d = dict(rig_loc=(bx + 0.03 * lean, by - 0.085 * lean, bz - 0.012 * lean), rig_yaw_deg=12.0 + 2.0 * lf, leg_dz=dz_stand - 0.012 * lean,
                 spine=(11.5 * lean + 2.5 * lf, 0.0, 5.0 + 1.0 * lf), neck=(3.5 * lean + 0.5 * lf, 0.0, 3.5 + 1.0 * lf),
                 head=(10.5 * lean + 2.5 * lf, -1.0 * lf, 6.5 + 1.5 * lf), jaw=0.0, eye_p=10.0 * lean + 5.5 * lf, eye_yaw=3.5 * lean + 2.5 * lf,
                 lid=(-1.4, 0.0), breath=0.0, arm_l=_nokia_left_arm(p4, lf, 0.0), arm_r=a_r_rest6, hand_l="nokia_grip", hand_r="bench_relaxed")
        d.update(ov); return (fr, facs, d)

    p4_hi = C.PHONE4_HERO_POS
    a_l_hold = _nokia_left_arm(p4_hi, 1.0, 0.0)
    p_6b = dict(rig_loc=(bx, by, bz), rig_yaw_deg=14.0, leg_dz=dz_stand, spine=(2.6, 0.0, 5.8), neck=(1.4, 0.0, 4.2), head=(4.8, -1.4, 8.0), jaw=0.0, eye_p=11.0, eye_yaw=3.8, lid=(-1.6, 0.0), arm_l=a_l_hold, arm_r=a_r_rest6, hand_l="nokia_grip", hand_r="bench_relaxed")
    # Beat 6C (1339..1440): Turn to camera, impressed nod -9 deg -> +3 deg, then confident deadpan asymmetric smirk!
    p_6c = dict(rig_loc=(bx, by, bz), rig_yaw_deg=14.0, leg_dz=dz_stand, spine=(1.8, 0.0, 6.0), neck=(-0.4, 0.0, 5.0), head=(-2.4, -2.6, 8.8), jaw=0.0, eye_p=-4.5, eye_yaw=2.2, lid=(-1.6, 0.0), arm_l=a_l_hold, arm_r=a_r_rest6, hand_l="nokia_grip", hand_r="bench_relaxed")

    p4_0 = C.stack_nokia_pos_at(3, 1147)
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        # Beat 1B (79..192): Observing single Nokia behind bench (explicit f120 catchlight track!)
        (1, f_obs, {**p_1b, "breath": -0.30}), (79, f_obs, {**p_1b, "breath": -0.30}),
        (120, f_obs, {**p_1b, "spine": (9.0, 0.0, 5.2), "head": (6.6, -0.5, 8.4), "breath": 0.35}),
        *_blink(125, 128, 133, f_obs, {**p_1b, "spine": (9.2, 0.0, 5.2), "head": (6.8, -0.4, 8.6), "breath": 0.45}),
        (164, f_cur, {**p_1b, "spine": (10.0, 0.0, 5.5), "head": (7.4, -0.6, 9.0), "eye_p": 8.4, "breath": -0.40}),
        (192, f_cur, {**p_1b, "spine": (10.4, 0.0, 5.6), "head": (7.8, -0.8, 9.2), "eye_p": 8.8, "breath": 0.25}),
        # Beat 6A (1147..1224): Reach down & lift untouched Phone #4 smoothly to PHONE4_HERO_POS
        _b6_lift(1147, f_cur, arm_l=_nokia_left_arm((p4_0[0] - 0.02, p4_0[1] + 0.06, p4_0[2] + 0.06), 0.0, 1.0), hand_l="nokia_reach", breath=-0.35),
        _b6_lift(1168, f_cur, hand_l="nokia_grip", breath=0.25),
        _b6_lift(1182, f_lift, breath=0.40), _b6_lift(1196, f_lift, breath=0.10),
        _b6_lift(1210, f_lift, breath=-0.25), _b6_lift(1224, f_lift, breath=-0.10),
        # Beat 6B (1225..1338): Surprised brows (0.55/0.45) + gaze angled down at Phone #4 green LCD; blink 1330..1338
        (1225, f_lift, {**p_6b, "breath": -0.10}),
        (1254, f_lift, {**p_6b, "head": (5.4, -1.2, 8.0), "eye_p": 11.2, "breath": 0.35}),
        (1268, f_surp, {**p_6b, "spine": (2.8, 0.0, 5.8), "neck": (1.6, 0.0, 4.2), "head": (5.2, -1.8, 8.2), "jaw": 1.6, "eye_p": 11.8, "eye_yaw": 4.0, "lid": (-2.6, 0.0), "breath": 0.65}),
        (1296, f_surp, {**p_6b, "spine": (2.4, 0.0, 5.8), "neck": (1.2, 0.0, 4.4), "head": (4.4, -2.0, 8.2), "jaw": 0.8, "eye_p": 10.6, "eye_yaw": 3.6, "lid": (-2.2, 0.0), "breath": -0.25}),
        (1322, f_nod, {**p_6b, "head": (2.2, -1.4, 8.4), "eye_p": 5.5, "breath": 0.25}),
        *_blink(1330, 1333, 1338, f_nod, {**p_6c, "head": (-1.2, -0.8, 8.4), "neck": (-0.4, 0.0, 4.8), "eye_p": -4.0, "breath": -0.15}),
        # Beat 6C (1339..1440): Impressed nod with open upper lids so full jet-black pupils stay centered -> asymmetric smirk!
        (1344, f_nod, {**p_6c, "spine": (2.0, 0.0, 5.8), "neck": (0.2, 0.0, 4.8), "head": (1.2, -0.6, 8.5), "eye_p": -4.5, "lid": (-3.0, 0.0), "breath": 0.30}),
        (1350, f_nod, {**p_6c, "spine": (3.2, 0.0, 6.0), "neck": (1.8, 0.0, 5.0), "head": (6.2, -0.6, 8.6), "eye_p": -6.5, "lid": (-4.4, 0.0), "breath": -0.25}),
        (1356, {**f_nod, "FACS_Smirk_Cheeky": 0.14}, {**p_6c, "spine": (3.6, 0.0, 6.2), "neck": (2.2, 0.0, 5.0), "head": (7.2, -0.5, 8.6), "eye_p": -7.5, "lid": (-4.4, 0.0), "breath": -0.45}),
        (1378, f_rise, {**p_6c, "spine": (1.4, 0.0, 5.8), "neck": (-1.0, 0.0, 5.0), "head": (-3.2, -2.2, 8.8), "eye_p": -3.2, "breath": 0.30}),
        (1410, f_smk, {**p_6c, "spine": (1.6, 0.2, 6.0), "neck": (-0.8, 0.0, 5.0), "head": (-2.8, -3.2, 9.0), "eye_p": -5.0, "lid": (-1.6, 0.0), "breath": -0.25}),
        (1425, f_smk, {**p_6c, "spine": (1.6, 0.2, 6.0), "neck": (-0.8, 0.0, 5.0), "head": (-2.8, -3.2, 9.0), "eye_p": -5.0, "lid": (-1.6, 0.0), "breath": 0.10}),
        (tf, f_smk, {**p_6c, "spine": (1.6, 0.1, 6.0), "neck": (-0.6, 0.0, 5.0), "head": (-2.4, -2.8, 8.8), "eye_p": -5.2, "lid": (-1.6, 0.0), "breath": 0.25}),
    ]
    return sorted(beats, key=lambda x: x[0])

def build_hero_acting(scene: Any, col: Any, C: Any = None, eye_ll_col: Any = None, env_root: Any = None, eye_catchlight: Any = None, **extra: Any) -> dict[str, Any]:
    """Load Goyal Hero Master, apply hero shaders, analytical FK Beat 1B & Beat 6A-6C Phone #4 acting + 10:30 catchlight."""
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
    el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    tgt_eyes = tuple(getattr(C, "HERO_EYES_WORLD", (-0.28, 0.48, 1.48))); dz_stand, yaw_r = float(tgt_eyes[2]) - float(eye_loc.z), math.radians(14.0)
    rx_off, ry_off = eye_loc.x * math.cos(yaw_r) - eye_loc.y * math.sin(yaw_r), eye_loc.x * math.sin(yaw_r) + eye_loc.y * math.cos(yaw_r)
    base_loc = (float(tgt_eyes[0]) - float(rx_off) - 0.038, float(tgt_eyes[1]) - float(ry_off) + 0.004, dz_stand + max(0.0, -boot_min_z))
    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    arig, pq, eye_tracks, beats = _AnalyticalRig(rig), {}, [], _build_timeline_beats(C, base_loc, dz_stand)
    for fr, facs, kw in beats: em, ef = _key_beat(arig, body, fr, pq, facs, kw); eye_tracks.append((fr, em, ef))
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(192, 1146))
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    tf = int(C.TOTAL_FRAMES); vis_wins = [(int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][0]), int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][1])), (int(C.BEATS["6A_PHONE4_REVEAL"][0]), tf)]
    undershirt, all_hero = hero.get("undershirt"), ({rig, *rig.children_recursive} | set(hero.get("objects") or ()))
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True
    eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(col, C, eyes, list(hero.get("tear_meniscus") or ()), eye_tracks, eye_catchlight, eyes_only_col)
    if scene is not None: scene.frame_set(1)
    return {"rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid, "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
            "pose_info": {"keyframes": len(beats), "base_loc": base_loc, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
            "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}}
