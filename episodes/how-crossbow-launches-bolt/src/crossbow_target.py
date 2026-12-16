"""crossbow_target.py — Photoreal Caucasian Girl Volunteer, AAA Strand Hair, Natural Rigify Emotions & Apple (<= 220 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import crossbow_apple
import crossbow_contract as C
import crossbow_hair_vfx as HV
import crossbow_shooter as CS
import crossbow_shooter_mats as SM

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GIRL_BLEND = ASSETS_DIR / "girl_caucasian.blend"
GIRL_HAIR_BLEND = ASSETS_DIR / "hair_girl_ponytail.blend"
_MHCLO_DIR = ASSETS_DIR / "mhclo"


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _loc_arm(arm: Any, bname: str, dx: float, dy: float, dz: float, f: int) -> None:
    """Translate a Rigify face bone by an ARMATURE-SPACE vector `(dx=+X, dy=+Y back/-Y front, dz=+Z up)` safely."""
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))
    pb.keyframe_insert("location", frame=f)


def _load_caucasian_girl(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any, list[Any]]:
    """Load `girl_caucasian.blend`, strip bikini, fit sleek crew-neck forest-teal top + jeans + AAA strand ponytail hair!"""
    root, arm, meshes = CS._load_local_blend_rig(GIRL_BLEND, col, "Hero_Girl_Volunteer_Root")
    if arm is None:
        raise RuntimeError("girl_caucasian.blend produced no Rigify armature!")
    CS._purge_widgets_and_fk_all(arm)

    kept: list[Any] = []
    old_hair = None
    for o in list(meshes):
        low = o.name.lower()
        if any(k in low for k in ("bikini", "swim", "lingerie", "under")):
            md = o.data if o.type == "MESH" else None
            bpy.data.objects.remove(o, do_unlink=True)
            if md is not None and md.users == 0: bpy.data.meshes.remove(md)
            continue
        kept.append(o)
        if "ponytail" in low or "hair" in low:
            old_hair = o
    body_obj = CS._find_body_mesh(kept)
    if body_obj is None:
        raise RuntimeError("girl_caucasian.blend missing `Human` body mesh!")

    p_top = _MHCLO_DIR / "shirt_fitted" / "shirt_fitted.mhclo"
    p_jns = _MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo"
    p_bts = _MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo"

    SM.grade_photoreal_skin(body_obj)
    SM.mask_and_shrink_covered_body(body_obj, (p_top, p_jns, p_bts))
    for o in kept:
        low = o.name.lower()
        if "eyebrow" in low or "eyelash" in low: HV.polish_soft_brows_lashes(o, is_girl=True)
        elif "high-poly" in low or "eye" in low: HV.polish_makehuman_eyes(o, sat=1.18, val=0.88, emit=0.010)

    # Mount AAA HairTool multi-strand ponytail with face-framing bangs directly to Rigify head bone (`DEF-spine.006`)!
    aaa_hair = HV.mount_aaa_hair(
        GIRL_HAIR_BLEND, col, arm, body_obj, old_hair, ("DEF-spine.006", "ORG-spine.006", "head"),
        style="girl_ponytail", width_mult=1.15, top_loft_m=0.003, y_nudge_m=-0.018,
    )
    kept.extend(aaa_hair)

    # Sleek fitted autumn forest-teal crew-neck long-sleeve top (ZERO high collar clipping ears/cheeks!) + indigo jeans + boots
    gmats = SM.build_garment_mats()
    girl_top_mat = SM._build_real_fabric_pbr(
        "Mat_Girl_TealFittedTop", (("ambientcg", "Fabric031"), ("polyhaven", "rough_linen"), ("polyhaven", "hessian_230")),
        scale=9.0, tint=(0.062, 0.165, 0.205, 1.0), r_lo=0.82, r_hi=0.92, sheen=0.18, norm_s=1.20, spec=0.14, ao_dark=0.42, box_proj=True,
    )
    girl_boots_mat = SM._build_real_fabric_pbr(
        "Mat_Girl_BrownAnkleBoots", (("ambientcg", "Leather027"), ("ambientcg", "Leather034D"), ("ambientcg", "Fabric031")),
        scale=7.0, tint=(0.18, 0.085, 0.040, 1.0), r_lo=0.50, r_hi=0.68, sheen=0.04, norm_s=1.25, spec=0.22, ao_dark=0.42, box_proj=True,
    )
    top = CS._load_mhclo_garment(p_top, body_obj, arm, col, "Girl_TealFittedTop", girl_top_mat, normal_inflate_m=0.0020)
    jeans = CS._load_mhclo_garment(p_jns, body_obj, arm, col, "Girl_IndigoJeans", gmats["jeans"], normal_inflate_m=0.0022)
    SM.tailor_jeans_under_jacket(jeans); SM.enforce_jacket_over_jeans_clearance(top, jeans)
    boots = CS._load_mhclo_garment(p_bts, body_obj, arm, col, "Girl_AnkleBoots", girl_boots_mat, normal_inflate_m=0.0020)
    kept.extend([top, jeans, boots])
    return root, arm, body_obj, (aaa_hair[0] if aaa_hair else old_hair), kept


def _pose_girl_body_and_face(arm: Any, root: Any, base_pos: tuple[float, float, float], f: int) -> None:
    """Natural photoreal acting: tense anticipation (845) -> visible wince-flinch under cleaving apple (1442) -> stunned relief (1520)!"""
    f_hit, f_peak, f_rel = float(C.EV["target_bullseye_hit"]), float(C.EV["apple_aarpaar_peak"]), float(C.EV["volunteer_relief_gasp"])
    t = (f - 1) / float(C.FPS)
    flinch = C.smoothstep(f_hit - 4.0, f_hit + 14.0, float(f)) * (1.0 - C.smoothstep(f_peak + 14.0, f_rel + 10.0, float(f)))
    relief = C.smoothstep(f_rel - 8.0, f_rel + 28.0, float(f))
    nervous = C.smoothstep(790.0, 835.0, float(f)) * (1.0 - 0.85 * relief)

    # Compact -2.6cm reflex duck during bolt slice so her ENTIRE wincing face stays framed right under the cleaving apple at f=1442!
    bx, by, bz = base_pos
    root.location = Vector((bx + 0.010 * flinch, by + 0.0015 * math.sin(t * 18.0) * nervous, bz - 0.026 * flinch - 0.006 * relief))
    root.keyframe_insert("location", frame=f)

    # Expressive posture — arms naturally poised at chest/sides (ZERO sleeve lifting behind apple!)
    breath = math.sin(t * (3.4 if nervous > 0.3 else 1.8))
    for bn, rx, ry, rz in (
        ("torso", 1.5 + 3.5 * flinch - 1.0 * relief + 0.4 * breath, 0.0, -2.0 * flinch),
        ("chest", 1.0 + 4.0 * flinch - 1.5 * relief + 0.6 * breath, 0.0, -2.5 * flinch),
        ("neck", 1.5 + 3.2 * flinch - 2.5 * relief, 0.0, -8.0 + 5.0 * relief),
        ("head", -1.5 + 2.4 * flinch - 5.5 * relief, 1.2 * math.sin(t * 7.0) * nervous, -14.0 + 7.5 * relief),
        ("shoulder.L", 2.0 * nervous + 6.5 * flinch - 1.5 * relief, 0.0, 3.0 * nervous + 5.0 * flinch),
        ("shoulder.R", 2.0 * nervous + 6.5 * flinch - 1.5 * relief, 0.0, -3.0 * nervous - 5.0 * flinch),
        ("upper_arm_fk.L", -8.0 - 12.0 * flinch + 4.0 * relief, 8.0, 48.0 - 6.0 * flinch + 4.0 * relief),
        ("forearm_fk.L", -28.0 - 22.0 * flinch + 12.0 * relief, 0.0, 4.0 * flinch),
        ("hand_fk.L", -6.0 + 10.0 * flinch, 0.0, 0.0),
        ("upper_arm_fk.R", -8.0 - 12.0 * flinch + 4.0 * relief, -8.0, -48.0 + 6.0 * flinch - 4.0 * relief),
        ("forearm_fk.R", -28.0 - 22.0 * flinch + 12.0 * relief, 0.0, -4.0 * flinch),
        ("hand_fk.R", -6.0 + 10.0 * flinch, 0.0, 0.0),
        ("thigh_fk.L", -4.0 - 8.0 * flinch, 0.0, -1.5), ("thigh_fk.R", -3.5 - 8.0 * flinch, 0.0, 1.5),
        ("shin_fk.L", 6.0 + 14.0 * flinch, 0.0, 0.0), ("shin_fk.R", 5.5 + 14.0 * flinch, 0.0, 0.0),
    ):
        _rot(arm, bn, rx, ry, rz, f)

    # Natural Photoreal Facial Acting in ARMATURE SPACE (+Z=up, +X=her left, -Y=front) — ZERO bug eyes!
    jaw_deg = 2.0 * nervous + 9.2 * flinch + 6.2 * relief * (1.0 - 0.45 * C.smoothstep(1515.0, 1560.0, float(f)))
    _rot(arm, "jaw_master", jaw_deg, 0.0, 0.0, f)

    # Upper eyelid kisses top of iris naturally at f=845 & f=1520 (ZERO white sclera ring above iris!), shuts tightly at f=1442!
    lid_top_z = 0.0002 * nervous - 0.0098 * flinch + 0.0009 * relief
    lid_bot_z = -0.0005 * nervous + 0.0044 * flinch - 0.0007 * relief
    for side in ("L", "R"):
        for bn_t in (f"lid.T.{side}.001", f"lid.T.{side}.002", f"lid.T.{side}.003"):
            _loc_arm(arm, bn_t, 0.0, 0.0, lid_top_z, f)
        for bn_b in (f"lid.B.{side}.001", f"lid.B.{side}.002", f"lid.B.{side}.003"):
            _loc_arm(arm, bn_b, 0.0, 0.0, lid_bot_z, f)
        # Subtle expressive eyebrows: worried inner crease (845) -> tight wince (1442) -> astonished relief (1520)
        brow_in_z = 0.0052 * nervous - 0.0068 * flinch + 0.0065 * relief
        brow_mid_z = 0.0018 * nervous - 0.0048 * flinch + 0.0052 * relief
        _loc_arm(arm, f"brow.T.{side}.003", 0.0, 0.0, brow_in_z, f)
        _loc_arm(arm, f"brow.B.{side}.003", 0.0, 0.0, brow_in_z * 0.85, f)
        _loc_arm(arm, f"brow.T.{side}.002", 0.0, 0.0, brow_mid_z, f)
        _loc_arm(arm, f"brow.B.{side}.002", 0.0, 0.0, brow_mid_z * 0.85, f)
        # Lip corners: nervous tight breath -> startled gasp -> relieved half-smile
        sgn = 1.0 if side == "L" else -1.0
        _loc_arm(arm, f"lips.{side}", sgn * (-0.0028 * flinch + 0.0038 * relief), 0.0, -0.0016 * nervous - 0.0015 * flinch + 0.0044 * relief, f)

    # Eye gaze target: glances anxiously toward aimed crossbow (-X) at 845, glances UP in awe at 1520!
    _loc_arm(arm, "eyes", -0.036 * nervous + 0.006 * relief, 0.0, 0.012 * nervous + 0.032 * relief, f)


def build_volunteer_and_apple(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble photoreal Caucasian girl volunteer with AAA strand hair, natural emotions & deep-red apple at `C.TARGET_POS`."""
    root, arm, body_obj, hair_obj, kept = _load_caucasian_girl(col, mats)
    root.location, root.rotation_mode = Vector(C.VOLUNTEER_POS), "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(C.VOLUNTEER_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()

    # Scale girl proportionally so her head crown sits cleanly right beneath the glossy red apple at exact C.TARGET_POS!
    deps = bpy.context.evaluated_depsgraph_get()
    ev_b = body_obj.evaluated_get(deps)
    mb = ev_b.to_mesh()
    try:
        max_z = max((ev_b.matrix_world @ v.co).z for v in mb.vertices) + 0.012
        min_z = min((ev_b.matrix_world @ v.co).z for v in mb.vertices)
    finally:
        ev_b.to_mesh_clear()
    sc = (C.TARGET_POS[2] - 0.056) / max(0.5, max_z - min_z)
    root.scale = Vector((sc, sc, sc))
    bpy.context.view_layer.update()

    # Pre-pose f=845 once to measure exact posed scalp crown (hx, hy, hz) so apple rests DEAD-CENTER on her hair!
    _pose_girl_body_and_face(arm, root, C.VOLUNTEER_POS, 845)
    bpy.context.scene.frame_set(845); bpy.context.view_layer.update()
    ev_b2 = body_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mb2 = ev_b2.to_mesh()
    try:
        top_vs = sorted((ev_b2.matrix_world @ v.co for v in mb2.vertices), key=lambda p: p.z, reverse=True)[:18]
        hx, hy, hz = sum(p.x for p in top_vs) / len(top_vs), sum(p.y for p in top_vs) / len(top_vs), top_vs[0].z
    finally:
        ev_b2.to_mesh_clear()
    base_pos = (
        root.location.x + (C.TARGET_POS[0] - hx),
        root.location.y + (C.TARGET_POS[1] - hy),
        root.location.z + ((C.TARGET_POS[2] - 0.068) - hz),
    )

    key_frames = sorted(set([1, 780, 796, 820, 845, 872, 890, 1303, 1360, 1405, 1412, 1426, 1442, 1460, 1474, 1485, 1502, 1520, 1542, C.TOTAL_FRAMES]))
    for f in key_frames:
        _pose_girl_body_and_face(arm, root, base_pos, f)
    apple_info = crossbow_apple.build_apple_and_splash(col, mats)
    print(f"[Girl+Apple] Photoreal Caucasian girl ({len(kept)} meshes, AAA strand ponytail, natural Rigify emotions) under red apple at {C.TARGET_POS}", flush=True)
    return {"root": root, "rig": arm, "body": body_obj, "hair": hair_obj, "meshes": kept, "apple": apple_info}
