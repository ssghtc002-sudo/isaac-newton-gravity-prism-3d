"""p20_hero_acting.py — S3-20 Fast Analytical-FK Seated Hero Rig, 10:30 Catchlight & Poker-Table Acting (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs, mpfb_characters as mc  # noqa: E402
import p20_contract as _C_DEFAULT, p20_hero_shaders as hero_shaders, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_SEAT_LEG_L, _SEAT_LEG_R = (-80.0, 0.0, 6.0, 82.0, -4.0), (-80.0, 0.0, -6.0, 82.0, -4.0)
_FLINCH_LEG_L, _FLINCH_LEG_R = (-76.0, 0.0, 7.5, 78.0, -4.0), (-76.0, 0.0, -7.5, 78.0, -4.0)

def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/how-many-playing-cards-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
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

class _RigFK:
    """Pure-mathutils analytical FK evaluator (sub-micron accurate, ZERO `view_layer.update()` loops)."""
    def __init__(self, rig: Any) -> None:
        self.rest: dict[str, Matrix] = {b.name: b.matrix_local.copy() for b in rig.data.bones}
        self.rest_inv: dict[str, Matrix] = {n: m.inverted() for n, m in self.rest.items()}
        self.par: dict[str, str | None] = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
        self.rel: dict[str, Matrix] = {n: (self.rest_inv[p] @ m if (p := self.par[n]) is not None else m.copy()) for n, m in self.rest.items()}
        self.tail_loc: dict[str, Vector] = {b.name: self.rest_inv[b.name] @ b.tail_local.copy() for b in rig.data.bones}
        self._cache: dict[str, Matrix] = {}
    def clear(self) -> None: self._cache.clear()
    def eval_m(self, bn: str, qmap: dict[str, Quaternion]) -> Matrix:
        if (m := self._cache.get(bn)) is not None: return m
        p = self.par.get(bn)
        base = self.eval_m(p, qmap) @ self.rel[bn] if p is not None else self.rel[bn]
        m = base @ qmap.get(bn, _Q_ID).to_matrix().to_4x4(); self._cache[bn] = m; return m

def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion], qmap: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], qmap[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), qn.copy(), "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))

def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion], qmap: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    _set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq, qmap)

def _solve_arm_ik_analytical(
    rig: Any, fk: _RigFK, side: str, rig_loc: Vector, tgt_w: tuple[float, float, float], pole_w: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], qmap: dict[str, Quaternion], clav_deg: tuple[float, float, float],
    hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
) -> None:
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, f, pq, qmap)
    for bn in (up, up_tw, lo, lo_tw, wr): qmap[bn] = _Q_ID.copy()
    fk.clear(); m_up0, m_lo0, m_wr0 = fk.eval_m(up, qmap), fk.eval_m(lo, qmap), fk.eval_m(wr, qmap)
    l1, l2 = max(1e-4, (fk.rest[lo].translation - fk.rest[up].translation).length), max(1e-4, (fk.rest[wr].translation - fk.rest[lo].translation).length)
    s_pt, tgt_r, pole_r = m_up0.translation.copy(), Vector(tgt_w) - rig_loc, Vector(pole_w) - rig_loc
    d_vec = tgt_r - s_pt; d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, d_vec.length))
    u_dir = d_vec.normalized() if d_vec.length > 1e-6 else Vector((0.0, -1.0, 0.0))
    p_vec = pole_r - s_pt; p_perp = p_vec - u_dir * p_vec.dot(u_dir)
    if p_perp.length < 1e-6: p_perp = u_dir.cross(Vector((0.0, 0.0, 1.0)) if abs(u_dir.z) < 0.9 else Vector((1.0, 0.0, 0.0)))
    p_perp.normalize(); cos_a = max(-0.9999, min(0.9999, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
    e_pt, w_pt = s_pt + u_dir * (l1 * cos_a) + p_perp * (l1 * math.sqrt(max(0.0, 1.0 - cos_a * cos_a))), s_pt + u_dir * d
    m3_u = m_up0.to_3x3(); qmap[up] = (m3_u.inverted() @ (m_lo0.translation - s_pt).normalized().rotation_difference((e_pt - s_pt).normalized()).to_matrix() @ m3_u).to_quaternion().normalized(); fk.clear()
    m_lo1, m_wr1 = fk.eval_m(lo, qmap), fk.eval_m(wr, qmap); m3_l = m_lo1.to_3x3()
    qmap[lo] = (m3_l.inverted() @ (m_wr1.translation - m_lo1.translation).normalized().rotation_difference((w_pt - m_lo1.translation).normalized()).to_matrix() @ m3_l).to_quaternion().normalized(); fk.clear()
    if hframe is not None and f"finger3-1.{s}" in fk.rest and f"finger1-1.{s}" in fk.rest:
        d1 = Vector(hframe[0]).normalized(); dp = Vector(hframe[1]) - d1 * Vector(hframe[1]).dot(d1)
        if dp.length > 1e-5:
            dp.normalize(); d3 = dp if s == "L" else -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
            def _w_delta() -> Quaternion:
                mw_b = fk.eval_m(wr, qmap); w0 = mw_b.translation
                c1 = (fk.eval_m(f"finger3-1.{s}", qmap).translation - w0).normalized(); vt = fk.eval_m(f"finger1-1.{s}", qmap).translation - w0
                c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m3_w = mw_b.to_3x3()
                return (m3_w.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m3_w).to_quaternion().normalized()
            q_d = _w_delta()
            if lo_tw in rig.pose.bones:
                qmap[lo_tw] = Euler((0.0, q_d.to_euler("XYZ").y * 0.30, 0.0), "XYZ").to_quaternion().normalized(); fk.clear(); q_d = _w_delta()
            qmap[wr] = (qmap[wr] @ q_d).normalized(); fk.clear()
    for bn in (up, up_tw, lo, lo_tw, wr):
        if bn in rig.pose.bones: _set_q_local(rig, bn, qmap[bn], f, pq, qmap)

def _apply_hand_pose(rig: Any, side: str, pose: str, f: int) -> None:
    s = "L" if side.upper().startswith("L") else "R"; sgn = 1.0 if s == "L" else -1.0
    if pose == "table_rest": spec = ((1, -11.5, (-7.0, -2.0, 4.0)), (2, -11.5, (22.0, 26.0, 15.0)), (3, -2.5, (24.0, 28.0, 15.0)), (4, 6.0, (21.0, 25.0, 14.0)), (5, 11.5, (14.0, 18.0, 11.0)))
    elif pose == "card_pinch": spec = ((1, -22.0, (14.0, 24.0, 20.0)), (2, 4.0, (22.0, 32.0, 22.0)), (3, 0.5, (26.0, 34.0, 22.0)), (4, -3.0, (44.0, 48.0, 32.0)), (5, -6.0, (52.0, 56.0, 36.0)))
    elif pose == "card_release": spec = ((1, -18.0, (4.0, 6.0, 4.0)), (2, 6.0, (6.0, 8.0, 5.0)), (3, 1.5, (8.0, 10.0, 6.0)), (4, -2.5, (10.0, 12.0, 8.0)), (5, -6.0, (12.0, 14.0, 8.0)))
    elif pose == "shock": spec = ((1, -24.0, (4.0, 5.0, 4.0)), (2, 8.0, (8.0, 10.0, 6.0)), (3, 2.0, (10.0, 12.0, 8.0)), (4, -3.5, (12.0, 14.0, 8.0)), (5, -8.0, (14.0, 16.0, 10.0)))
    else: mc.apply_hand_gesture(rig, s.lower(), pose, frame=int(f)); return
    for idx, sp, degs in spec:
        for seg, deg in enumerate(degs, start=1):
            if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg), 0.0, math.radians(sp * sgn if seg == 1 else 0.0)), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=int(f))

def _key_beat(rig: Any, body: Any, fk: _RigFK, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> tuple[Vector, Vector]:
    rig_loc = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0)))
    rig.location = rig_loc; rig.keyframe_insert("location", frame=int(f)); qmap: dict[str, Quaternion] = {}
    for side, leg in (("L", kw.get("leg_l", _SEAT_LEG_L)), ("R", kw.get("leg_r", _SEAT_LEG_R))):
        _set_q(rig, f"upperleg01.{side}", leg[0], leg[1], leg[2], f, pq, qmap); _set_q(rig, f"lowerleg01.{side}", leg[3], 0.0, 0.0, f, pq, qmap); _set_q(rig, f"foot.{side}", leg[4], 0.0, 0.0, f, pq, qmap)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0)); br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.7)), kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))), ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0), ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): _set_q(rig, bn, rx, ry, rz, f, pq, qmap)
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): _solve_arm_ik_analytical(rig, fk, side, rig_loc, a_spec[0], a_spec[1], f, pq, qmap, a_spec[2], a_spec[3])
    _apply_hand_pose(rig, "L", kw.get("hand_l", "table_rest"), f); _apply_hand_pose(rig, "R", kw.get("hand_r", "table_rest"), f)
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)
    fk.clear()
    if "eye.L" in fk.rest and "eye.R" in fk.rest:
        ml, mr = fk.eval_m("eye.L", qmap), fk.eval_m("eye.R", qmap); hl, hr = rig_loc + ml.translation, rig_loc + mr.translation
        return (hl + hr) * 0.5, ((rig_loc + (ml @ fk.tail_loc["eye.L"]) - hl).normalized() + (rig_loc + (mr @ fk.tail_loc["eye.R"]) - hr).normalized()).normalized()
    return Vector((0.0, 1.120, 1.375)), Vector((0.0, -1.0, 0.0))

def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float], pl: tuple[float, float, float]) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), (fl, pl)), ((-x, y, z), (-px, py, pz), (cx, cy, cz), ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2]))))

def _blink(f0: int, f_pk: int, f1: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f0, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f1, facs, kw)]

def _configure_eye_catchlight(col: Any, C: Any, eye_tracks: list[tuple[int, Vector, Vector]], eyes: Any, tear_m: list[Any], eye_catchlight: Any, eye_ll_col: Any) -> tuple[Vector, list[str], Any]:
    if isinstance(eye_ll_col, str): ll_col = bpy.data.collections.get(eye_ll_col) or bpy.data.collections.new(eye_ll_col)
    elif eye_ll_col is not None: ll_col = eye_ll_col
    else: ll_col = bpy.data.collections.get("LL_P20_EyesOnly") or bpy.data.collections.new("LL_P20_EyesOnly")
    linked: list[str] = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P20_EyeCatchlight") or bpy.data.objects.get("Light_P20_EyeCatchlight")
    if l_eye is None: l_eye = bpy.data.objects.new("L_P20_EyeCatchlight", bpy.data.lights.new("L_P20_EyeCatchlight", type="AREA")); col.objects.link(l_eye)
    elif col is not None and col not in l_eye.users_collection: col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 90.0, (0.99, 0.99, 1.00), "SQUARE", 0.028
    if hasattr(ld, "spread"): ld.spread = math.radians(42.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"
    up_w, eye_mid_ref = Vector((0.0, 0.0, 1.0)), Vector(C.HERO_EYES_WORLD)
    for fr, em, e_fwd in eye_tracks:
        if fr == 1152: eye_mid_ref = em.copy()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_fwd = -v_cam
        cam_r = cam_fwd.cross(up_w); cam_r = cam_r.normalized() if cam_r.length > 1e-5 else Vector((1.0, 0.0, 0.0)); cam_u = cam_r.cross(cam_fwd).normalized()
        n_1030 = (v_cam + 0.24 * cam_u - 0.20 * cam_r).normalized(); l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        if l_dir.dot(v_cam) < 0.25: l_dir = (v_cam + 0.34 * cam_u - 0.28 * cam_r).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * 0.56, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=(166, 1146, 1222, 1332))
    return eye_mid_ref, linked, l_eye

def _build_timeline_beats(C: Any) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf, z_tbl = int(getattr(C, "TOTAL_FRAMES", 1440)), float(getattr(C, "Z_TABLE", 0.780))
    z_rail = z_tbl + 0.042  # Exact top of padded leather poker rail (0.822m at Y=0.934)
    rev = Vector(getattr(C, "CARD_REVEAL_WORLD", (0.0, 0.860, 1.245)))
    # Casual seated rest SOLIDLY PLANTED atop padded leather poker rail (+6mm lift, 0 clip, relaxed shoulders & inward elbows!)
    a_rail = _ap(0.214, 1.008, z_rail + 0.037, 0.242, 1.320, z_rail + 0.072, (0.8, -9.5, 2.5), (-0.12, -0.992, 0.01), (0.0, 0.01, -0.9999))
    a_rail_in = _ap(0.210, 1.006, z_rail + 0.037, 0.238, 1.316, z_rail + 0.070, (1.0, -9.8, 2.6), (-0.12, -0.992, 0.01), (0.0, 0.01, -0.9999))
    a_flnc = (
        ((0.258, 0.994, z_rail + 0.195), (0.290, 1.180, z_rail + 0.14), (7.0, -3.0, -2.5), ((0.16, -0.93, -0.32), (-0.95, 0.12, -0.26))),
        ((-0.230, 1.018, z_rail + 0.235), (-0.30, 1.18, z_rail + 0.15), (8.0, 3.6, 3.6), ((0.22, -0.76, 0.61), (0.86, 0.26, 0.44))),
    )
    # Right hand pinching bottom-right edge of crumpled 2S/7D cleanly at CARD_REVEAL_WORLD (pips & slug unobstructed!)
    _r_rev = lambda dx=0.0, dy=0.0, dz=0.0: ((rev.x - 0.115 + dx, rev.y + 0.068 + dy, rev.z - 0.045 + dz), (-0.31, 1.11, 1.01), (3.5, 3.8, 3.5), ((0.42, -0.82, 0.38), (0.86, 0.44, -0.26)))
    a_r_lift = ((rev.x - 0.155, rev.y + 0.095, z_rail + 0.185), (-0.31, 1.12, z_rail + 0.15), (2.2, 1.5, 2.5), ((0.30, -0.88, 0.34), (0.88, 0.36, -0.30)))
    # Synced card-drop arc (cards fall f1356..1380 -> felt; right hand releases 1356, descends 1368, PLANTS solidly on rail 1380!)
    a_r_rel = ((rev.x - 0.122, rev.y + 0.058, rev.z - 0.052), (-0.31, 1.11, 1.00), (3.0, 3.0, 3.0), ((0.36, -0.88, 0.28), (0.68, 0.24, -0.69)))
    a_r_mid = ((-0.172, 0.946, z_rail + 0.145), (-0.26, 1.24, 0.92), (1.8, -5.5, 2.2), ((0.22, -0.94, -0.24), (0.24, -0.22, -0.95)))
    a_r_low = ((-0.210, 1.008, z_rail + 0.037), (-0.240, 1.318, z_rail + 0.072), (0.8, -9.5, 2.5), ((0.12, -0.992, 0.01), (0.0, 0.01, -0.9999)))

    f_cool = {"FACS_Smirk_Cheeky": 0.34, "FACS_BrowUp_Outer": 0.18, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk1 = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.60, "FACS_JawOpen_Gasp": 0.46, "FACS_NostrilFlare": 0.48, "FACS_NeckTension": 0.62, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk2 = {"FACS_EyeWide_L": 0.68, "FACS_EyeWide_R": 0.68, "FACS_BrowUp_Inner": 0.88, "FACS_BrowUp_Outer": 0.72, "FACS_JawOpen_Gasp": 0.58, "FACS_NostrilFlare": 0.62, "FACS_NeckTension": 0.76, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_stun = {"FACS_EyeWide_L": 0.56, "FACS_EyeWide_R": 0.56, "FACS_BrowUp_Inner": 0.66, "FACS_BrowUp_Outer": 0.42, "FACS_JawOpen_Gasp": 0.24, "FACS_NostrilFlare": 0.26, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_rel = {"FACS_Smirk_Cheeky": 0.30, "FACS_BrowUp_Inner": 0.22, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_LipPart_Teeth": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_knit = {"FACS_BrowFurrow": 0.52, "FACS_LipPress": 0.34, "FACS_LipCornerDown": 0.36, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_disb = {"FACS_BrowFurrow": 0.78, "FACS_LipPress": 0.46, "FACS_LipCornerDown": 0.56, "FACS_NostrilFlare": 0.22, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_dead = {"FACS_LipCornerDown": 0.54, "FACS_LipPress": 0.38, "FACS_BrowFurrow": 0.22, "FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_1b = dict(spine=(2.2, 0.0, 1.0), neck=(-0.5, 0.0, 0.5), head=(1.2, -0.5, 3.2), jaw=0.0, eye_p=2.2, eye_yaw=1.5, lid=(-1.2, 0.0), arm_l=a_rail[0], arm_r=a_rail[1], hand_l="table_rest", hand_r="table_rest")
    p_fl = dict(spine=(-9.0, -2.2, -3.5), neck=(-2.2, 0.0, 2.2), head=(-5.0, 2.2, 6.8), jaw=6.2, eye_p=3.8, eye_yaw=-1.5, lid=(-5.8, 0.5), arm_l=a_flnc[0], arm_r=a_flnc[1], hand_l="shock", hand_r="shock", leg_l=_FLINCH_LEG_L, leg_r=_FLINCH_LEG_R, root_off=(0.0, 0.040, -0.010))
    p_6a = dict(spine=(3.2, 0.0, 1.2), neck=(0.8, 0.0, 1.0), head=(6.4, 0.4, 3.6), jaw=2.6, eye_p=8.2, eye_yaw=1.5, lid=(-3.6, 0.2), arm_l=a_rail[0], arm_r=a_rail[1], hand_l="table_rest", hand_r="table_rest")
    p_6b = dict(spine=(2.6, -0.4, 1.8), neck=(0.6, -0.4, 1.4), head=(3.8, -2.2, 4.6), jaw=0.0, eye_p=5.6, eye_yaw=1.8, lid=(-1.2, 0.0), arm_l=a_rail[0], arm_r=_r_rev(), hand_l="table_rest", hand_r="card_pinch")
    p_6c_bl = dict(spine=(2.2, 0.0, 2.2), neck=(0.4, 0.0, 1.8), head=(2.8, -1.6, 5.2), jaw=0.0, eye_p=4.6, eye_yaw=2.4, lid=(-1.0, 0.0), arm_l=a_rail[0], arm_r=_r_rev(0.0, -0.006, -0.008), hand_l="table_rest", hand_r="card_pinch", breath=-0.25)

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_cool, {**p_1b, "breath": -0.35}), (75, f_cool, {**p_1b, "breath": -0.35}),
        *_blink(97, 100, 105, f_cool, {**p_1b, "spine": (2.8, 0.2, 0.6), "head": (1.8, 0.4, 2.6), "arm_l": a_rail_in[0], "arm_r": a_rail_in[1], "breath": 0.45}),
        (126, f_cool, {**p_1b, "spine": (3.0, 0.0, 0.8), "head": (2.0, 0.0, 2.8), "eye_p": 3.0, "arm_l": a_rail_in[0], "arm_r": a_rail_in[1], "breath": -0.45}),
        (132, f_shk1, {**p_fl, "spine": (-6.5, -1.6, -2.5), "head": (-3.5, 1.6, 5.0), "jaw": 4.8, "breath": -0.85}),
        (140, f_shk2, {**p_fl, "breath": 0.45}), (154, f_shk1, {**p_fl, "spine": (-6.0, -1.2, -2.0), "head": (-2.6, 1.2, 4.6), "jaw": 4.0, "breath": 0.60}),
        (166, f_shk1, {**p_fl, "spine": (-5.0, -1.0, -1.5), "head": (-1.8, 0.8, 4.2), "jaw": 3.0, "breath": 0.35}),
        # Beat 6A (1147..1222): Stunned relief exhale behind intact clamped card brick, hands resting cleanly atop leather rail
        (1147, f_stun, {**p_6a, "breath": 0.72}), (1152, f_stun, {**p_6a, "breath": 0.80}),
        *_blink(1176, 1179, 1184, f_rel, {**p_6a, "spine": (1.8, 0.0, 1.6), "head": (4.2, 0.8, 4.8), "jaw": 0.0, "eye_p": 6.0, "lid": (-1.6, 0.0), "breath": -0.85}),
        (1206, f_rel, {**p_6a, "spine": (2.2, 0.2, 2.0), "head": (4.8, 0.6, 4.2), "jaw": 0.0, "eye_p": 7.6, "lid": (-1.4, 0.0), "breath": 0.35}),
        (1222, f_rel, {**p_6a, "spine": (2.6, 0.0, 1.8), "head": (5.4, 0.0, 3.8), "jaw": 0.0, "eye_p": 8.4, "arm_r": a_r_lift, "hand_r": "card_pinch", "breath": -0.25}),
        # Beat 6B (1223..1332): Lifts crumpled 2S/7D cleanly at CARD_REVEAL_WORLD (f1236), brows knitting in disbelief
        (1223, f_rel, {**p_6b, "arm_r": a_r_lift, "head": (4.6, -0.6, 4.0), "eye_p": 7.2, "breath": -0.20}),
        (1236, f_knit, {**p_6b, "breath": 0.38}),
        *_blink(1269, 1272, 1277, f_knit, {**p_6b, "head": (4.2, -2.8, 4.8), "arm_r": _r_rev(0.004, -0.006, 0.006), "breath": -0.30}),
        (1298, f_disb, {**p_6b, "spine": (2.8, -0.8, 1.4), "head": (4.6, -4.2, 5.4), "eye_p": 6.2, "eye_yaw": 1.2, "arm_r": _r_rev(0.008, -0.010, 0.010), "breath": 0.45}),
        (1328, f_disb, {**p_6b, "spine": (2.4, -0.6, 1.8), "head": (4.0, -3.4, 5.0), "arm_r": _r_rev(0.004, -0.006, 0.004), "breath": -0.15}),
        # Beat 6C (1333..1440): Blink (1338..1346), release 2S/7D at 1356, BOTH hands solidly planted on leather rail by 1380!
        (1333, f_disb, {**p_6c_bl, "lid": (-1.0, 0.0), "breath": -0.10}), *_blink(1338, 1341, 1346, f_dead, p_6c_bl),
        (1352, f_dead, {**p_6c_bl, "spine": (2.8, 0.0, 2.0), "head": (4.2, -1.0, 4.8), "eye_p": 4.8, "lid": (-1.0, 0.0), "arm_r": _r_rev(0.003, -0.008, -0.012), "hand_r": "card_pinch", "breath": -0.55}),
        (1356, f_dead, {**p_6c_bl, "spine": (3.4, 0.2, 1.8), "head": (5.4, -0.6, 4.4), "eye_p": 5.0, "lid": (-1.0, 0.0), "arm_r": a_r_rel, "hand_r": "card_release", "breath": -0.78}),
        (1368, f_dead, {**p_6c_bl, "spine": (3.8, 0.3, 1.8), "head": (6.4, -0.2, 4.2), "eye_p": 5.2, "lid": (-1.0, 0.0), "arm_r": a_r_mid, "hand_r": "card_release", "breath": -0.88}),
        (1380, f_dead, {**p_6c_bl, "spine": (3.0, 0.2, 2.0), "head": (3.2, 0.2, 4.8), "eye_p": 4.8, "lid": (-1.0, 0.0), "arm_l": a_rail[0], "arm_r": a_r_low, "hand_l": "table_rest", "hand_r": "table_rest", "breath": -0.35}),
        (1392, f_dead, {**p_6a, "spine": (1.8, 0.0, 2.6), "head": (0.4, 1.2, 7.6), "jaw": 0.0, "eye_p": 1.6, "eye_yaw": 4.2, "lid": (-1.0, 0.0), "breath": -0.45}),
        (1420, f_dead, {**p_6a, "spine": (1.0, -0.2, 3.0), "head": (-1.2, 2.2, 8.8), "jaw": 0.0, "eye_p": 0.4, "eye_yaw": 4.8, "lid": (-1.0, 0.0), "breath": 0.35}),
        (tf, f_dead, {**p_6a, "spine": (1.2, 0.0, 2.8), "head": (-1.0, 2.0, 8.5), "jaw": 0.0, "eye_p": 0.5, "eye_yaw": 4.6, "lid": (-1.0, 0.0), "breath": -0.25}),
    ]
    return sorted(beats, key=lambda x: x[0])

def _tuck_pocket_deck_into_shirt(scene: Any, col: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Present upright vertical 2S card deck on Beat 1A bokeh (f22..74), then tuck into stitched navy pocket on Beat 1B."""
    for nm in ("P20_PocketDeck_Welt", "P20_PocketNavyPouch", "L_P20_Beat1A_DeckSpot"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    p_root, shirt, pockets = bpy.data.objects.get("P20_PocketDeck_Root"), hero.get("shirt"), hero.get("pockets")
    if p_root is None: return {"welt_removed": True, "tucked": False}
    tf, hw, hh, th, z1 = int(getattr(C, "TOTAL_FRAMES", 1440)), float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.DECK_THICK_LOOSE), 0.0215
    deck_aim = Vector((-0.074, 1.05, 1.15))
    if scene is not None and pockets is not None and getattr(pockets, "data", None) is not None:
        rp_idx = sorted({vi for poly in pockets.data.polygons if poly.material_index == 0 for vi in poly.vertices if pockets.data.vertices[vi].co.x < -0.028 and pockets.data.vertices[vi].co.z > 1.24})
        if rp_idx:
            deps = bpy.context.evaluated_depsgraph_get(); p_root.animation_data_clear()
            rot_map = {22: (-3.0, 0.0, 6.0), 74: (-3.0, 0.0, 6.0), 75: (-19.0, 2.0, 12.0), 97: (-19.0, 2.0, 12.0), 126: (-19.5, 2.0, 12.0), 132: (-22.5, 2.5, 13.0), 140: (-24.0, 2.5, 13.5), 154: (-22.0, 2.5, 13.0), 166: (-21.5, 2.5, 12.5)}
            for fr, rdeg in rot_map.items():
                scene.frame_set(fr); deps.update(); pe = pockets.evaluated_get(deps); pme = pe.to_mesh(); pmw = pe.matrix_world
                pts = [pmw @ pme.vertices[i].co for i in rp_idx if i < len(pme.vertices)]; pe.to_mesh_clear()
                if pts:
                    cx, y_fr, z_top = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts)), min(p.y for p in pts), max(p.z for p in pts)
                    is_1a = fr <= 74
                    p_root.location = Vector((cx, y_fr - (0.012 if is_1a else (0.0022 if fr < 132 else 0.0005)), z_top + (0.014 if is_1a else -0.0025)))
                    p_root.rotation_euler = Euler(tuple(math.radians(a) for a in rdeg), "XYZ")
                    p_root.scale = Vector((1.40, 1.15, 1.50)) if is_1a else Vector((1.0, 1.0, 1.0))
                    if fr == 22: deck_aim = p_root.location.copy()
                    for prop in ("location", "rotation_euler", "scale"): p_root.keyframe_insert(prop, frame=fr)
            SA.set_fcurve_interp(p_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(p_root, "CONSTANT", frames=(74,))
            SA.keyframe_visibility(p_root, [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]))], total_frames=tf)
    if (p_deck := bpy.data.objects.get("P20_PocketDeck")) is not None and p_deck.data.shape_keys and "Shred" in p_deck.data.shape_keys.key_blocks:
        sk, bs = p_deck.data.shape_keys.key_blocks["Shred"], p_deck.data.shape_keys.key_blocks["Basis"]
        for i, bv in enumerate(bs.data):
            b = bv.co; mt = SA.smoothstep(z1 - 0.0015, z1 + 0.0060, b.z); dz = b.z - 0.032; rr, ang = math.hypot(b.x, dz), math.atan2(dz, b.x)
            jag = 0.65 + 0.45 * math.cos(5.0 * ang + 1.3) * math.sin(3.0 * ang - 1.3); fan = (0.0055 + 0.004 * math.sin(b.y * 340.0 + 1.3)) * mt
            cy = (-0.0065 * math.exp(-((rr / 0.008) ** 2)) - 0.009 * jag * math.exp(-(((rr - 0.012) / 0.007) ** 2))) if b.y < -0.002 else (0.008 * jag * math.exp(-((rr / 0.018) ** 2)) if b.y > 0.002 else 0.004 * jag * math.sin(b.y * 280.0 + 1.3))
            sk.data[i].co = Vector((b.x + math.copysign(fan, b.x) * (abs(b.x) / 0.032), b.y + (cy + 0.0025) * mt, b.z + fan * 0.55 * (1.0 if dz >= 0 else -0.2)))
    if (p_cr := bpy.data.objects.get("P20_PocketDeck_Crater")) is not None: p_cr.location, p_cr.scale = Vector((0.0, 0.0, 0.032)), Vector((0.76, 0.82, 0.76))
    shirt_mat = (shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"))
    me = bpy.data.meshes.new("P20_PocketNavyPouch_Mesh"); bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap")
    if shirt_mat is not None: me.materials.append(shirt_mat)
    x_side, x_w, z_bot, z0, y_back = hw + 0.0052, hw + 0.0135, -hh - 0.0052, -hh - 0.0125, 0.0175
    xs = (-x_w, -x_w + 0.003, -x_side - 0.002, -x_side, -0.022, -0.011, 0.0, 0.011, 0.022, x_side, x_side + 0.002, x_w - 0.003, x_w)
    zs = (z0, z0 + 0.003, z_bot - 0.002, z_bot, -0.036, -0.020, -0.004, 0.009, z1 - 0.0025, z1)
    grid = [[bm.verts.new((x, (-0.5 * th - 0.0045 - 0.0012 * (1.0 - (x / x_w) ** 2) * math.sin(((z - z0) / (z1 - z0)) * math.pi)) * (1.0 - max(SA.smoothstep(x_side, x_w, abs(x)), 1.0 - SA.smoothstep(z0, z_bot, z))) + y_back * max(SA.smoothstep(x_side, x_w, abs(x)), 1.0 - SA.smoothstep(z0, z_bot, z)), z)) for x in xs] for z in zs]
    grid.append([bm.verts.new((x, (-0.5 * th - 0.0034) * (1.0 - SA.smoothstep(x_side, x_w, abs(x))) + y_back * SA.smoothstep(x_side, x_w, abs(x)), z1 - 0.0020)) for x in xs])
    for iz in range(len(grid) - 1):
        for ix in range(len(xs) - 1):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])); f.smooth, f.material_index = True, 0
            for lp in f.loops: lp[uv_l].uv = (lp.vert.co.x * 0.675 + 0.5, lp.vert.co.z * 0.675 + 0.5)
    bm.normal_update(); bm.to_mesh(me); bm.free(); pouch = bpy.data.objects.new("P20_PocketNavyPouch", me); col.objects.link(pouch); pouch.parent = p_root
    sol = pouch.modifiers.new("PocketClothSolidify", "SOLIDIFY"); sol.thickness, sol.offset, sol.use_rim = 0.0015, 1.0, True
    SA.keyframe_visibility(pouch, [(75, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]))], total_frames=tf)
    ld_dk = bpy.data.lights.new("L_P20_Beat1A_DeckSpot", type="SPOT"); ld_dk.color, ld_dk.spot_size, ld_dk.spot_blend, ld_dk.shadow_soft_size = (1.00, 0.92, 0.80), math.radians(28.0), 0.55, 0.14
    if hasattr(ld_dk, "diffuse_factor"): ld_dk.diffuse_factor, ld_dk.specular_factor = 1.0, 0.35
    l_dk = bpy.data.objects.new("L_P20_Beat1A_DeckSpot", ld_dk); l_dk.location = Vector((-0.18, 0.32, 1.50)); l_dk.rotation_euler = (deck_aim - l_dk.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); l_dk.visible_camera, l_dk.visible_glossy = False, False; col.objects.link(l_dk)
    for fr, en in ((1, 0.0), (21, 0.0), (22, 42.0), (74, 42.0), (75, 0.0), (tf, 0.0)): ld_dk.energy = en; ld_dk.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld_dk, "CONSTANT"); SA.keyframe_visibility(l_dk, [(22, 74)], total_frames=tf)
    return {"welt_removed": True, "tucked": True, "mat": shirt_mat.name if shirt_mat else None}

def build_hero_acting(scene: Any, col: Any, C: Any = None, env_root: Any = None, eye_catchlight: Any = None, eye_ll_col: Any = None, eyes_only_col: Any = None, **extra: Any) -> dict[str, Any]:
    """Load Goyal Hero Master seated at poker table, apply Day-1 shaders, analytical FK acting & 10:30 catchlight."""
    C, ll_target = (_C_DEFAULT if C is None else C), (eye_ll_col if eye_ll_col is not None else eyes_only_col)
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

    tgt_eyes = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.120, 1.375)))
    el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    rig.location, rig.rotation_mode, rig.rotation_euler = Vector(base_pos), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    shader_info = hero_shaders.apply_all_p20_hero_shaders(hero, col)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    fk, pq, eye_tracks, beats = _RigFK(rig), {}, [], _build_timeline_beats(C)
    for fr, facs, kw in beats:
        em, ef = _key_beat(rig, body, fk, fr, pq, base_pos, facs, **kw); eye_tracks.append((fr, em, ef))
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(166, 1146, 1222))
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"

    # Visible on Shot-1 Bullet-Cam/Beat 1B (22..166) and Hero Beats 6A..6C (1147..1440); hidden on Glock fire/rack/X-ray!
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    vis_wins = [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1])), (int(C.BEATS["6A_HERO_RELIEF"][0]), tf)]
    undershirt, all_hero = hero.get("undershirt"), {rig, *rig.children_recursive} | set(hero.get("objects") or ())
    perm_hide = {o for o in all_hero if o is not None and o.type != "CURVES" and (o == undershirt or any(t in o.name.lower() for t in hero_shaders.PERM_HIDE_TOKENS))}
    vis_objs = [o for o in all_hero if o is not None and o not in perm_hide]
    for o in vis_objs: SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    for o in perm_hide:
        if o.animation_data is not None: o.animation_data_clear()
        o.hide_render = o.hide_viewport = True

    pocket_info = _tuck_pocket_deck_into_shirt(scene, col, hero, C)
    eye_mid, eye_ll_linked, l_eye = _configure_eye_catchlight(col, C, eye_tracks, eyes, list(hero.get("tear_meniscus") or ()), eye_catchlight, ll_target)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid, "eye_catchlight": l_eye,
        "eye_ll_linked": eye_ll_linked, "shader_info": shader_info, "pocket_info": pocket_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos, "visible_windows": vis_wins, "vis_objs": len(vis_objs), "perm_hidden": len(perm_hide)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
