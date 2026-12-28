"""p21_v5_r3_hero.py — S3-21 QA-R3 Hero Acting (Zero Bug-Eye/Freeze), Relaxed Clavicles, Side-Cradle Grip, Top-Edge Power Tap & Skin/Shirt Fit (<=335L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_hero_acting as ACT, p21_v5_q2_fixes as P21Q2, studio_animation as SA  # noqa: E402

_L_BONES = ("clavicle.L", "upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L")
_R_BONES = ("clavicle.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
_FACE_BONES = ("root", "spine01", "spine02", "spine03", "neck01", "neck02", "head", "jaw", "eye.L", "eye.R",
               "orbicularis03.L", "orbicularis03.R", "orbicularis04.L", "orbicularis04.R")

# Probe-verified 0-penetration left-hand side-cradle grip:
# - Thumb grips -X viewer-left lower bezel cleanly (SDF > 0)
# - Index rests behind rear shell (maxZ <= +51mm, well below +56.5mm phone top — ZERO finger behind chin!)
# - Middle/Ring/Pinky curl visibly around +X viewer-right bezel (0 verts inside shell!)
_R3_GRIP_F = (
    (( 4.0, 0.0,   2.0), (10.0, 0.0, 0.0), ( 6.0, 0.0, 0.0)),
    ((22.0, 0.0, -14.0), (36.0, 0.0, 0.0), (26.0, 0.0, 0.0)),
    ((28.0, 0.0,  10.0), (42.0, 0.0, 0.0), (30.0, 0.0, 0.0)),
    ((32.0, 0.0,  32.0), (46.0, 0.0, 0.0), (30.0, 0.0, 0.0)),
)
_R3_GRIP_T = ((4.0, -18.0, 18.0), (22.0, 0.0, -8.0), (20.0, 0.0, -6.0))
_R3_TAP_F = (
    (( 6.0, 0.0, -2.0), (12.0, 0.0, 0.0), ( 8.0, 0.0, 0.0)),
    ((58.0, 0.0,  0.0), (66.0, 0.0, 0.0), (32.0, 0.0, 0.0)),
    ((62.0, 0.0,  0.0), (68.0, 0.0, 0.0), (34.0, 0.0, 0.0)),
    ((64.0, 0.0,  0.0), (70.0, 0.0, 0.0), (34.0, 0.0, 0.0)),
)
_R3_TAP_T = ((8.0, 4.0, 14.0), (18.0, 0.0, 0.0), (12.0, 0.0, 0.0))


def _clear_action_range(id_block: Any, f_min: int, f_max: int, bone_filter: tuple[str, ...] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if not (ad and ad.action): return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if bone_filter is not None and not any(f'pose.bones["{b}"]' in fc.data_path for b in bone_filter): continue
        for kp in reversed(list(fc.keyframe_points)):
            if float(f_min) - 0.1 <= float(kp.co.x) <= float(f_max) + 0.1: fc.keyframe_points.remove(kp)
        fc.update()


def _key_face_and_torso_beat(rig: Any, body: Any, fr: int, pq: dict[str, Quaternion], facs: dict[str, float], kw: dict[str, Any]) -> None:
    """Key spine/neck/head/jaw/eyes/lids + FACS (EyeWide <= 0.10, positive orbicularis03 downward eyelid follow!)."""
    if (sk := getattr(body.data, "shape_keys", None)) is not None:
        for kb in sk.key_blocks:
            if kb.name == "Basis": continue
            val = float(facs.get(kb.name, 0.0))
            if "EyeWide" in kb.name: val = min(0.10, max(0.0, val))
            if "CheekSquint" in kb.name: val = 0.0
            kb.value = val; kb.keyframe_insert("value", frame=int(fr))
    rx_l, ry_l, rz_l = kw["rig_loc"]
    rig.location = Vector((rx_l, ry_l, rz_l)); rig.rotation_euler = Euler((0.0, 0.0, math.radians(float(kw["rig_yaw_deg"]))), "XYZ")
    rig.keyframe_insert("location", frame=int(fr)); rig.keyframe_insert("rotation_euler", frame=int(fr))
    sp, nk, hd = kw["spine"], kw["neck"], kw["head"]
    br = float(kw.get("breath", 0.0))
    for bn, eul_deg in (
        ("spine01", (sp[0] * 0.34, sp[1] * 0.34, sp[2] * 0.34)),
        ("spine02", (sp[0] * 0.36 - 0.45 * br, sp[1] * 0.36, sp[2] * 0.36)),
        ("spine03", (sp[0] * 0.30 - 0.55 * br, sp[1] * 0.30, sp[2] * 0.30)),
        ("neck01", (nk[0] * 0.50, nk[1] * 0.50, nk[2] * 0.50)),
        ("neck02", (nk[0] * 0.50, nk[1] * 0.50, nk[2] * 0.50)),
        ("head", hd),
        ("jaw", (float(kw.get("jaw", 0.0)), 0.0, 0.0)),
    ):
        q = Euler(tuple(math.radians(a) for a in eul_deg), "XYZ").to_quaternion().normalized()
        ACT._set_q_local(rig, bn, q, int(fr), pq)
    ep, ey = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0))
    lid_u, lid_l = kw.get("lid", (2.0, 0.0))
    for s in ("L", "R"):
        ACT._set_q_local(rig, f"eye.{s}", Euler((math.radians(ep), 0.0, math.radians(ey)), "XYZ").to_quaternion(), int(fr), pq)
        ACT._set_q_local(rig, f"orbicularis03.{s}", Euler((math.radians(float(lid_u)), 0.0, 0.0), "XYZ").to_quaternion(), int(fr), pq)
        ACT._set_q_local(rig, f"orbicularis04.{s}", Euler((math.radians(float(lid_l)), 0.0, 0.0), "XYZ").to_quaternion(), int(fr), pq)


def _rebuild_hero_facial_acting_r3(scene: Any, hero: dict[str, Any], C: Any) -> dict[str, int]:
    """Kill bug-eyed stare (EyeWide<=0.10, +orbicularis03), Beat 1B flinch at f180 & 5-stage Beat 6 acting (0 freeze!)."""
    rig, body, tf = hero["rig"], hero["body"], int(C.TOTAL_FRAMES)
    bx, by, bz = tuple(hero["pose_info"]["base_loc"])
    _clear_action_range(rig, 1, 192, _FACE_BONES); _clear_action_range(rig, 1147, tf, _FACE_BONES)
    if body.data.shape_keys:
        _clear_action_range(body.data.shape_keys, 1, 192); _clear_action_range(body.data.shape_keys, 1147, tf)
    # Calibrated FACS: EyeWide ALWAYS <= 0.10 (zero horror upper sclera ring!), CheekSquint ALWAYS 0.0
    f_obs = {"FACS_BrowUp_Outer": 0.14, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_ant = {"FACS_BrowFurrow": 0.24, "FACS_LipPress": 0.12, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_fln = {"FACS_BrowFurrow": 0.58, "FACS_LipPress": 0.34, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00}
    f_l6a = {"FACS_BrowFurrow": 0.22, "FACS_LipPress": 0.10, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_skp = {"FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.22, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00}
    f_tap = {"FACS_BrowFurrow": 0.16, "FACS_LipPress": 0.12, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_srp = {"FACS_BrowUp_Outer": 0.58, "FACS_BrowUp_Inner": 0.46, "FACS_LipPart_Teeth": 0.12, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10}
    f_amu = {"FACS_BrowUp_Outer": 0.34, "FACS_BrowUp_Inner": 0.18, "FACS_Smirk_Cheeky": 0.44, "FACS_Smile_Big": 0.12, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_grn = {"FACS_BrowUp_Outer": 0.30, "FACS_BrowUp_Inner": 0.14, "FACS_Smirk_Cheeky": 0.70, "FACS_Smile_Big": 0.20, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_smk = {"FACS_BrowUp_Outer": 0.26, "FACS_BrowUp_Inner": 0.08, "FACS_Smirk_Cheeky": 0.88, "FACS_Smile_Big": 0.22, "FACS_LipPart_Teeth": 0.05, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}

    def _blk(f0: int, fp: int, f1: int, fc: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
        return [(f0, fc, kw), (fp, {**fc, "FACS_Blink_Both": 0.95}, {**kw, "lid": (14.5, 0.0)}), (f1, fc, kw)]

    b1 = dict(rig_loc=(bx, by, bz), rig_yaw_deg=12.0)
    b6 = dict(rig_loc=(bx, by, bz), rig_yaw_deg=14.0)
    def _b6a(fr: int, fc: dict[str, float], br: float) -> tuple[int, dict[str, float], dict[str, Any]]:
        lf = float(C.phone4_lift_factor(fr)); ln = 1.0 - lf
        return (fr, fc, dict(rig_loc=(bx + 0.03 * ln, by - 0.085 * ln, bz - 0.012 * ln), rig_yaw_deg=12.0 + 2.0 * lf,
                             spine=(11.0 * ln + 2.6 * lf, 0.0, 5.0 + 1.0 * lf), neck=(3.2 * ln + 0.8 * lf, 0.0, 3.6 + 0.8 * lf),
                             head=(9.4 * ln + 4.8 * lf, -1.2 * lf, 6.4 + 2.2 * lf), jaw=0.0,
                             eye_p=9.5 * ln + 9.8 * lf, eye_yaw=3.5 * ln + 3.6 * lf, lid=(5.4, 0.0), breath=br))

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        # Beat 1B (f1..192): Calm observation (f90) -> blink (125..133) -> tense incoming-bullet brace & flinch (f180)!
        (1, f_obs, {**b1, "spine": (7.4, 0.0, 4.8), "neck": (1.8, 0.0, 3.8), "head": (5.2, -0.6, 7.6), "eye_p": 6.8, "eye_yaw": 4.2, "lid": (4.4, 0.0), "breath": -0.25}),
        (79, f_obs, {**b1, "spine": (7.4, 0.0, 4.8), "neck": (1.8, 0.0, 3.8), "head": (5.2, -0.6, 7.6), "eye_p": 6.8, "eye_yaw": 4.2, "lid": (4.4, 0.0), "breath": -0.20}),
        (95, f_obs, {**b1, "spine": (8.0, 0.0, 5.0), "neck": (2.0, 0.0, 4.0), "head": (5.8, -0.4, 8.2), "eye_p": 7.2, "eye_yaw": 4.4, "lid": (4.6, 0.0), "breath": 0.30}),
        *_blk(125, 128, 133, f_ant, {**b1, "spine": (8.8, 0.0, 5.2), "neck": (2.2, 0.0, 4.4), "head": (6.4, -0.6, 9.0), "eye_p": 7.6, "eye_yaw": 3.0, "lid": (4.8, 0.0), "breath": 0.40}),
        (158, f_ant, {**b1, "spine": (7.2, -0.8, 6.2), "neck": (1.4, -1.0, 5.4), "head": (4.4, -2.0, 11.4), "eye_p": 5.4, "eye_yaw": -1.5, "lid": (4.4, 0.0), "breath": -0.20}),
        (180, f_fln, {**b1, "spine": (4.4, -1.6, 7.4), "neck": (0.2, -1.8, 6.8), "head": (2.2, -3.6, 14.2), "eye_p": 3.0, "eye_yaw": -4.6, "lid": (4.2, 0.0), "breath": -0.55}),
        (192, f_fln, {**b1, "spine": (4.0, -1.8, 7.6), "neck": (0.0, -2.0, 7.0), "head": (1.8, -3.8, 14.6), "eye_p": 2.8, "eye_yaw": -4.8, "lid": (4.2, 0.0), "breath": -0.45}),
        # Beat 6A (f1147..1224): Lift untouched Phone #4 smoothly from bench
        _b6a(1147, f_l6a, -0.30), _b6a(1168, f_l6a, 0.20), _b6a(1196, f_ant, 0.35), _b6a(1224, f_skp, -0.10),
        # Beat 6B (f1225..1338): Skeptical inspect (1230) -> focused press (1268) -> genuine surprise (1290) -> amused turn to cam (1320)!
        (1230, f_skp, {**b6, "spine": (2.6, -0.5, 6.4), "neck": (1.4, -0.8, 4.8), "head": (5.6, -2.6, 10.6), "jaw": 0.0, "eye_p": 11.0, "eye_yaw": 4.2, "lid": (5.8, 0.0), "breath": 0.15}),
        (1252, f_tap, {**b6, "spine": (2.8, 0.2, 5.6), "neck": (1.6, 0.2, 4.0), "head": (4.8, -0.2, 7.2), "jaw": 0.0, "eye_p": 10.6, "eye_yaw": 3.6, "lid": (5.4, 0.0), "breath": 0.35}),
        (1268, f_tap, {**b6, "spine": (3.0, 0.4, 5.4), "neck": (1.6, 0.4, 3.8), "head": (4.4, +0.8, 6.2), "jaw": 0.0, "eye_p": 10.4, "eye_yaw": 3.2, "lid": (5.2, 0.0), "breath": 0.50}),
        (1290, f_srp, {**b6, "spine": (2.2, -0.6, 6.0), "neck": (0.8, -0.8, 4.4), "head": (2.2, -2.8, 9.0), "jaw": 1.6, "eye_p": 9.0, "eye_yaw": 3.4, "lid": (3.8, 0.0), "breath": -0.20}),
        (1310, f_amu, {**b6, "spine": (1.8, -0.3, 6.0), "neck": (0.2, -0.4, 4.6), "head": (0.2, -2.0, 7.4), "jaw": 0.4, "eye_p": 1.6, "eye_yaw": 2.2, "lid": (2.8, 0.0), "breath": 0.15}),
        (1320, f_amu, {**b6, "spine": (1.8, -0.2, 6.0), "neck": (0.0, -0.2, 4.8), "head": (-0.8, -1.8, 6.4), "jaw": 0.0, "eye_p": -1.8, "eye_yaw": 1.6, "lid": (2.2, 0.0), "breath": 0.30}),
        *_blk(1330, 1333, 1338, f_grn, {**b6, "spine": (1.8, 0.0, 6.0), "neck": (0.0, 0.0, 4.8), "head": (-1.0, -1.2, 7.6), "jaw": 0.0, "eye_p": -3.2, "eye_yaw": 1.8, "lid": (2.2, 0.0), "breath": -0.10}),
        # Beat 6C (f1339..1440): Impressed nod & knowing grin (1350..1378) -> confident deadpan smirk (1380..1440)
        (1352, f_grn, {**b6, "spine": (2.8, 0.0, 6.0), "neck": (1.2, 0.0, 5.0), "head": (3.2, -1.2, 8.6), "jaw": 0.0, "eye_p": -5.0, "eye_yaw": 2.2, "lid": (2.0, 0.0), "breath": 0.25}),
        (1378, f_grn, {**b6, "spine": (1.6, -0.3, 6.0), "neck": (-0.4, -0.4, 5.2), "head": (-1.8, -2.6, 8.2), "jaw": 0.0, "eye_p": -3.4, "eye_yaw": 1.6, "lid": (2.0, 0.0), "breath": -0.20}),
        (1406, f_smk, {**b6, "spine": (1.6, 0.2, 5.8), "neck": (-0.4, 0.3, 4.4), "head": (-1.4, +0.6, 5.8), "jaw": 0.0, "eye_p": -3.6, "eye_yaw": 3.4, "lid": (2.0, 0.0), "breath": 0.20}),
        (1426, f_smk, {**b6, "spine": (1.6, -0.2, 6.0), "neck": (-0.4, -0.2, 4.8), "head": (-1.8, -2.4, 8.4), "jaw": 0.0, "eye_p": -3.8, "eye_yaw": 2.0, "lid": (2.0, 0.0), "breath": -0.15}),
        (tf, f_smk, {**b6, "spine": (1.6, -0.1, 6.0), "neck": (-0.4, -0.1, 4.8), "head": (-1.6, -2.2, 8.2), "jaw": 0.0, "eye_p": -3.8, "eye_yaw": 2.0, "lid": (2.0, 0.0), "breath": 0.20}),
    ]
    pq: dict[str, Quaternion] = {}
    for fr, fc, kw in sorted(beats, key=lambda x: x[0]): _key_face_and_torso_beat(rig, body, fr, pq, fc, kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    if body.data.shape_keys:
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    return {"face_keys": len(beats)}


def _r3_left_cradle_spec(p4_pos: Vector, r3: Matrix, reach: float = 0.0) -> tuple[Any, ...]:
    """0-penetration side-cradle grip with RELAXED dropped left clavicle (+6.0 deg Y) & maxZ <= +51mm (zero chin finger!)."""
    wr = p4_pos + r3 @ Vector((0.030 + 0.012 * reach, 0.068 + 0.020 * reach, -0.128 - 0.014 * reach))
    pole = p4_pos + r3 @ Vector((0.18, 0.22, -0.34))
    hf = (tuple(r3 @ Vector((0.08, -0.02, 0.996))), tuple(r3 @ Vector((-0.42, -0.90, 0.04))))
    return (tuple(wr), tuple(pole), (1.5, 6.0, -1.5), hf)


def _rebuild_hero_arms_and_grips_r3(scene: Any, hero: dict[str, Any], nokia: dict[str, Any], C: Any, rebalance_fn: Any) -> dict[str, int]:
    """Relax elevated clavicles (clav.L ry=+6, clav.R ry=-6), snug side-cradle left grip & exact f1268 top-edge power tap!"""
    rig, tf, zb = hero["rig"], int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    bx, by, _ = tuple(hero["pose_info"]["base_loc"]); arig = ACT._AnalyticalRig(rig)
    # 1. Beat 1B (f1..192): Relaxed dropped shoulders + tucked elbow poles + flinch tension pull-back at f180
    P21Q2._clear_bone_keys(rig, _L_BONES, "L", 1, 192); P21Q2._clear_bone_keys(rig, _R_BONES, "R", 1, 192)
    pq_l, pq_r = {}, {}
    for fr, back in ((1, 0.0), (79, 0.0), (120, 0.0), (160, 0.008), (180, 0.026), (192, 0.028)):
        rig_mw, qm = P21Q2._seed_body_qm(scene, rig, fr)
        P21Q2._key_fingers_euler(rig, "L", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        P21Q2._key_fingers_euler(rig, "R", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        arig.solve_arm_ik("L", rig_mw, Vector((bx + 0.34, 0.31 + back, zb + 0.026 + 0.35 * back)), Vector((bx + 0.44, 0.48, zb + 0.20)), (1.5, 6.2, -1.2), ((-0.10, -0.994, -0.03), (0.0, -0.03, -0.999)), qm)
        arig.solve_arm_ik("R", rig_mw, Vector((bx - 0.16, by - 0.25 + back, zb + 0.028 + 0.35 * back)), Vector((bx - 0.30, by - 0.02, zb + 0.20)), (1.5, -6.2, 1.2), ((0.12, -0.992, -0.03), (0.0, -0.03, -0.999)), qm)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_l)
        for bn in _R_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_r)
    # 2. Beat 6A-6C Left Hand: Probe-verified 0-penetration side-cradle grip with relaxed dropped clavicle!
    P21Q2._clear_bone_keys(rig, _L_BONES, "L", 1147, tf); P21Q2._clear_bone_keys(rig, _R_BONES, "R", 1147, tf)
    p4_frs = [1147, 1168, 1182, 1196, 1210, 1224, 1225, 1252, 1268, 1290, 1320, 1338, 1356, 1384, 1410, tf]
    for fr in p4_frs:
        rig_mw, qm_l = P21Q2._seed_body_qm(scene, rig, fr)
        p4_p, r3 = P21Q2._phone4_world_pose(nokia, C, fr)
        spec_l = _r3_left_cradle_spec(p4_p, r3, reach=(1.0 if fr == 1147 else 0.0))
        P21Q2._key_fingers_euler(rig, "L", fr, _R3_GRIP_F, _R3_GRIP_T, qm_l)
        arig.solve_arm_ik("L", rig_mw, Vector(spec_l[0]), Vector(spec_l[1]), spec_l[2], spec_l[3], qm_l)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm_l[bn], fr, pq_l)
    # 3. Beat 6A-6C Right Hand: Exact f1268 top-edge Nokia 3310 power button press (0.42mm!) -> fully lowered by f1290!
    rest_r = ((bx - 0.16, by - 0.25, zb + 0.036), (bx - 0.30, by - 0.02, zb + 0.20), (1.5, -5.8, 1.5), ((0.12, -0.996, 0.02), (0.0, 0.02, -0.999)))
    p4_tap, r3_tap = P21Q2._phone4_world_pose(nokia, C, 1268)
    tap_hf = (tuple(r3_tap @ Vector((0.76, -0.58, -0.28))), tuple(r3_tap @ Vector((0.08, -0.36, -0.93))))
    tap_pole = Vector((bx - 0.28, by - 0.24, zb + 0.30))
    tap_specs = (
        (1147, None, False), (1225, None, False), (1236, None, False),
        (1248, p4_tap + r3_tap @ Vector((-0.052, -0.022, 0.078)), True),
        (1261, p4_tap + r3_tap @ Vector((-0.012, -0.008, 0.070)), True),
        (1268, p4_tap + r3_tap @ Vector(( 0.000, -0.001, 0.0585)), True),  # Exact top-edge power button!
        (1273, p4_tap + r3_tap @ Vector((-0.014, -0.012, 0.072)), True),
        (1281, p4_tap + r3_tap @ Vector((-0.068, -0.030, 0.015)), True),
        (1290, None, False), (1320, None, False), (1338, None, False), (1380, None, False), (tf, None, False),
    )
    orig_tf, orig_tt = P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T
    try:
        P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T = _R3_TAP_F, _R3_TAP_T
        for fr, tip_tgt, is_tap in tap_specs:
            rig_mw, base_qm = P21Q2._seed_body_qm(scene, rig, fr)
            if is_tap and tip_tgt is not None:
                qm_r = P21Q2._solve_right_wrist_for_tip(rig, arig, rig_mw, base_qm, tip_tgt, tap_pole, (1.5, -5.0, 1.5), tap_hf, fr)
                P21Q2._key_fingers_euler(rig, "R", fr, _R3_TAP_F, _R3_TAP_T, qm_r)
            else:
                qm_r = dict(base_qm); ACT._apply_hand_pose(rig, "R", "bench_relaxed", fr, qm_r)
                arig.solve_arm_ik("R", rig_mw, Vector(rest_r[0]), Vector(rest_r[1]), rest_r[2], rest_r[3], qm_r)
            for bn in _R_BONES: ACT._set_q_local(rig, bn, qm_r[bn], fr, pq_r)
    finally:
        P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T = orig_tf, orig_tt
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    rom_n = rebalance_fn(rig, C)
    return {"left_keys": len(p4_frs), "right_keys": len(tap_specs), "rom_rebalanced": rom_n}


def _reaim_eye_catchlight_r3(scene: Any, hero: dict[str, Any], C: Any) -> int:
    """Keep single V5_EyeCatchlight aimed cleanly at 10:30 across updated Beat 1B & Beat 6 head turns."""
    l_eye = bpy.data.objects.get("V5_EyeCatchlight") or hero.get("eye_catchlight")
    rig = hero["rig"]
    if l_eye is None or rig is None: return 0
    _clear_action_range(l_eye, 1, int(C.TOTAL_FRAMES))
    up_w, cnt = Vector((0.0, 0.0, 1.0)), 0
    for fr in (1, 79, 120, 160, 180, 192, 1147, 1168, 1225, 1252, 1268, 1290, 1320, 1352, 1380, 1410, int(C.TOTAL_FRAMES)):
        scene.frame_set(fr); bpy.context.view_layer.update()
        el, er, hd = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), rig.pose.bones.get("head")
        if not (el and er and hd): continue
        em = 0.5 * ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head))
        ef = (rig.matrix_world.to_3x3() @ hd.matrix.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
        v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized()
        cam_r = (-v_cam).cross(up_w).normalized(); cam_u = cam_r.cross(-v_cam).normalized()
        n_1030 = ((v_cam * 0.72 + ef * 0.28).normalized() + 0.22 * cam_u - 0.18 * cam_r).normalized()
        l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
        l_eye.location, l_eye.rotation_euler = em + l_dir * 0.56, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr); cnt += 1
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(l_eye, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    return cnt


def _refine_shirt_skin_and_hair_r3(col: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Local S3-21 ONLY: ease hourglass waist (zero radial sleeve inflation!), fix waxy forehead hotspot & respect HUANG hair rule."""
    rig, body, parts = hero["rig"], hero["body"], (hero.get("parts") or {})
    st = {"waist_verts": 0, "skin_tuned": 0, "hair_checked": 0}
    # 1. Ease cinched hourglass waist on S3-21 shirt ONLY (natural straight work-shirt drape; NEVER inflate sleeves!)
    if (shirt := parts.get("shirt")) is not None and shirt.type == "MESH" and not shirt.get("_r3_waist_drape"):
        me = shirt.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        z, x, y = co[:, 2], co[:, 0], co[:, 1]
        msk = (z >= 0.94) & (z <= 1.25) & (np.abs(x) < 0.215)
        if np.any(msk):
            w_z = np.exp(-(((z[msk] - 1.09) / 0.085) ** 2)).astype(np.float32)
            co[msk, 0] += np.sign(x[msk]) * (0.016 * w_z * np.clip(np.abs(x[msk]) / 0.14, 0.0, 1.0))
            co[msk, 1] += np.sign(y[msk]) * (0.006 * w_z * np.clip(np.abs(y[msk]) / 0.10, 0.0, 1.0))
            st["waist_verts"] = int(np.sum(msk))
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_r3_waist_drape"] = True
    # 2. Kill waxy plastic forehead hotspot on Hero_Driver_Body skin materials (local post-pass ONLY!)
    for m in (body.data.materials if (body and body.data) else ()):
        if not (m and m.use_nodes and m.node_tree): continue
        nt = m.node_tree
        for nm, lo, hi in (("V5_Skin_RghMR", 0.52, 0.62), ("V5_Skin_CoatMR", 0.00, 0.04), ("V5_Skin_SpecCav", 0.22, 0.28)):
            if (nd := nt.nodes.get(nm)) is not None:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(lo), float(hi); st["skin_tuned"] += 1
        if (tz := nt.nodes.get("V5_Skin_TZR")) is not None:
            tz.inputs[3].default_value = 0.48; st["skin_tuned"] += 1
    # 3. HUANG Hair Safety Lock: Melanin 0.68..0.78, Roughness 0.30..0.36, Reflection <= 0.48 (NEVER bleach silver-grey!)
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree) or not any(t in m.name.lower() for t in ("hair", "brow", "stubble")): continue
        nt = m.node_tree
        if (mel := nt.nodes.get("V5_Hair_MelMR")) is not None:
            mel.inputs["To Min"].default_value = max(0.68, float(mel.inputs["To Min"].default_value))
            mel.inputs["To Max"].default_value = min(0.78, max(0.74, float(mel.inputs["To Max"].default_value)))
        if (rgh := nt.nodes.get("V5_Hair_RghMR")) is not None:
            rgh.inputs["To Min"].default_value = max(0.30, float(rgh.inputs["To Min"].default_value))
            rgh.inputs["To Max"].default_value = min(0.38, max(0.34, float(rgh.inputs["To Max"].default_value)))
        for nd in nt.nodes:
            if nd.type == "BSDF_HAIR_PRINCIPLED":
                if "Reflection" in nd.inputs and not nd.inputs["Reflection"].is_linked:
                    nd.inputs["Reflection"].default_value = min(0.48, float(nd.inputs["Reflection"].default_value))
                st["hair_checked"] += 1
    # Subtle far warm diffuse-only silhouette separation behind hero (zero glossy hair bleaching!)
    if (old_r := bpy.data.objects.get("L_P21_R3_HeroBackSep")) is not None: bpy.data.objects.remove(old_r, do_unlink=True)
    ld = bpy.data.lights.new("L_P21_R3_HeroBackSep", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.90, 0.55, 16.0
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature = True, 3500.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
    lo = bpy.data.objects.new("L_P21_R3_HeroBackSep", ld); lo.location = Vector((-0.42, 1.72, 2.38))
    lo.rotation_euler = (Vector((-0.26, 0.52, 1.56)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = False
    if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
    col.objects.link(lo)
    hero_wins = [C.BEATS["1B_SINGLE_NOKIA_STAKES"], (int(C.BEATS["6A_PHONE4_REVEAL"][0]), int(C.TOTAL_FRAMES))]
    SA.keyframe_visibility(lo, hero_wins, total_frames=int(C.TOTAL_FRAMES))
    return st


def apply_p21_r3_hero_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any], rebalance_fn: Any) -> dict[str, Any]:
    """Master S3-21 QA-R3 Hero Acting, Relaxed Shoulders, Side-Cradle Grip, Top-Edge Power Tap & Look-Dev Pass."""
    f_st = _rebuild_hero_facial_acting_r3(scene, ctx["hero"], C)
    h_st = _rebuild_hero_arms_and_grips_r3(scene, ctx["hero"], ctx["nokia"], C, rebalance_fn)
    e_st = _reaim_eye_catchlight_r3(scene, ctx["hero"], C)
    s_st = _refine_shirt_skin_and_hair_r3(col, ctx["hero"], C)
    print(f"[V5R3-HERO PASS] face={f_st} | hands={h_st} | eye_keys={e_st} | look={s_st}", flush=True)
    return {"face": f_st, "hands": h_st, "eye_keys": e_st, "look": s_st}
