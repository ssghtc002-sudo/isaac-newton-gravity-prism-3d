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
    """Load `girl_caucasian.blend`, fit cozy ribbed knit sweater + jeans + AAA strand ponytail haircut!"""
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

    SM.grade_photoreal_skin(body_obj, is_male=False)
    SM.mask_and_shrink_covered_body(body_obj, (p_top, p_jns, p_bts), keep_hands=True)
    for o in kept:
        low = o.name.lower()
        if "eyebrow" in low or "eyelash" in low: HV.polish_soft_brows_lashes(o, is_girl=True)
        elif "high-poly" in low or "eye" in low: HV.polish_makehuman_eyes(o, sat=0.98, val=0.66, emit=0.0)  # V40: zero glowing-orange iris

    # Mount silky AAA HairTool multi-strand chestnut ponytail with color-matched base scalp under-layer (zero hairline gap!)
    aaa_hair = HV.mount_aaa_hair(
        GIRL_HAIR_BLEND, col, arm, body_obj, old_hair, ("DEF-spine.006", "ORG-spine.006", "head"),
        style="girl_ponytail", width_mult=1.14, top_loft_m=0.008, y_nudge_m=-0.010, keep_base_scalp=True,
    )
    kept.extend(aaa_hair)

    # Cozy textured autumn burgundy ribbed wool knit sweater (visible weave + smooth drape) + dark indigo jeans + boots
    gmats = SM.build_garment_mats()
    girl_top_mat = SM._build_real_fabric_pbr(
        "Mat_Girl_AutumnSweater", (("polyhaven", "rough_linen"), ("ambientcg", "Fabric031"), ("polyhaven", "hessian_230")),
        scale=11.0, tint=(0.24, 0.045, 0.052, 1.0), r_lo=0.86, r_hi=0.96, sheen=0.32, norm_s=2.10, spec=0.08, ao_dark=0.45, box_proj=True,
    )
    nt_s = girl_top_mat.node_tree
    bsdf_s = next(n for n in nt_s.nodes if n.type == "BSDF_PRINCIPLED")
    import crossbow_mat_vfx as MV
    wv = nt_s.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "X", 34.0, 0.45
    nt_s.links.new(MV.obj_vec(nt_s, None), wv.inputs["Vector"])
    prev_ns = bsdf_s.inputs["Normal"].links[0].from_socket if bsdf_s.inputs["Normal"].is_linked else None
    MV.add_bump(nt_s, wv.outputs["Fac"], bsdf_s, 0.42, 0.0014, normal_in=prev_ns)

    girl_boots_mat = SM._build_real_fabric_pbr(
        "Mat_Girl_BrownAnkleBoots", (("ambientcg", "Leather027"), ("ambientcg", "Leather034D"), ("ambientcg", "Fabric031")),
        scale=7.0, tint=(0.18, 0.085, 0.040, 1.0), r_lo=0.50, r_hi=0.68, sheen=0.04, norm_s=1.25, spec=0.22, ao_dark=0.42, box_proj=True,
    )
    top = CS._load_mhclo_garment(p_top, body_obj, arm, col, "Girl_AutumnSweater", girl_top_mat, normal_inflate_m=0.0092)
    _drape_bridge_sweater(top)
    sm_f = top.modifiers.new("KnitFrontDrape", "SMOOTH"); sm_f.factor, sm_f.iterations = 0.72, 16
    top.modifiers.move(len(top.modifiers) - 1, 0)
    cs_m = top.modifiers.new("SmoothDrape", "CORRECTIVE_SMOOTH"); cs_m.factor, cs_m.iterations = 0.65, 8
    sub_t = top.modifiers.new("SweaterSubsurf", "SUBSURF"); sub_t.levels = sub_t.render_levels = 1
    jeans = CS._load_mhclo_garment(p_jns, body_obj, arm, col, "Girl_IndigoJeans", gmats["jeans"], normal_inflate_m=0.0022, largest_component_only=True)
    SM.enforce_jacket_over_jeans_clearance(top, jeans, offset_m=0.010)
    top_min_z = min(v.co.z for v in top.data.vertices)
    hi_j = [v.index for v in jeans.data.vertices if v.co.z >= top_min_z + 0.025]
    if hi_j:
        jvg = jeans.vertex_groups.new(name="HideGirlWaist"); jvg.add(hi_j, 1.0, "REPLACE")
        jm = jeans.modifiers.new("MaskGirlWaist", "MASK"); jm.vertex_group, jm.invert_vertex_group = jvg.name, True
    sub_j = jeans.modifiers.new("JeansSubsurf", "SUBSURF"); sub_j.levels = sub_j.render_levels = 1
    boots = CS._load_mhclo_garment(p_bts, body_obj, arm, col, "Girl_AnkleBoots", girl_boots_mat, normal_inflate_m=0.0020)
    kept.extend([top, jeans, boots])
    return root, arm, body_obj, (aaa_hair[0] if aaa_hair else old_hair), kept


def _drape_bridge_sweater(top: Any) -> None:
    """V40 knit drape: fabric hangs straight from the chest apex to the waist (kills the painted-on, cling-wrap bust)."""
    vs = top.data.vertices
    if not vs: return
    zs = [v.co.z for v in vs]
    z0, z1 = min(zs), max(zs)
    h = z1 - z0
    chest = [v for v in vs if z0 + 0.55 * h <= v.co.z <= z0 + 0.86 * h and abs(v.co.x) < 0.14]
    if not chest: return
    apex = min(chest, key=lambda v: v.co.y)  # MakeHuman front = -Y
    za, zw = apex.co.z, apex.co.z - 0.17
    def _front_profile(zc: float, half: float) -> dict[int, float]:
        prof: dict[int, float] = {}
        for v in vs:
            if abs(v.co.z - zc) <= half and v.co.y < 0.0:
                k = int(round(v.co.x / 0.012)); prof[k] = min(prof.get(k, 1e9), v.co.y)
        return prof
    p_apex, p_waist = _front_profile(za, 0.025), _front_profile(zw, 0.015)
    moved = 0
    for v in vs:
        if not (zw <= v.co.z <= za) or v.co.y >= 0.0 or abs(v.co.x) > 0.15: continue
        k = int(round(v.co.x / 0.012))
        if k not in p_apex or k not in p_waist: continue
        t = ((v.co.z - zw) / max(1e-4, za - zw)) ** 0.55
        wx = 1.0 - C.smoothstep(0.085, 0.148, abs(v.co.x))
        y_t = C.lerp(v.co.y, p_waist[k] + (p_apex[k] + 0.004 - p_waist[k]) * t, wx)
        if v.co.y > y_t:
            v.co.y = y_t; moved += 1
    top.data.update()
    print(f"[Girl Sweater] drape-bridged {moved} under-chest verts (apex z={za:.3f})", flush=True)


def _pose_girl_body_and_face(arm: Any, root: Any, base_pos: tuple[float, float, float], f: int) -> None:
    """Natural full waist-up acting: poised relaxed hands (845) -> tense wince-flinch (1442) -> amazed relief (1520)!"""
    f_hit, f_peak, f_rel = float(C.EV["target_bullseye_hit"]), float(C.EV["apple_aarpaar_peak"]), float(C.EV["volunteer_relief_gasp"])
    t = (f - 1) / float(C.FPS)
    flinch = C.smoothstep(f_hit - 4.0, f_hit + 14.0, float(f)) * (1.0 - C.smoothstep(f_peak + 14.0, f_rel + 10.0, float(f)))
    relief = C.smoothstep(f_rel - 8.0, f_rel + 28.0, float(f))
    nervous = C.smoothstep(790.0, 835.0, float(f)) * (1.0 - 0.85 * relief)

    bx, by, bz = base_pos
    root.location = Vector((bx + 0.008 * flinch, by + 0.0012 * math.sin(t * 16.0) * nervous, bz - 0.018 * flinch - 0.004 * relief))
    root.keyframe_insert("location", frame=f)

    breath = math.sin(t * (3.2 if nervous > 0.3 else 1.8))
    for bn, rx, ry, rz in (
        ("torso", 0.5 + 2.5 * flinch - 0.8 * relief + 0.35 * breath, 0.0, -1.0 * flinch),
        ("chest", 0.5 + 2.8 * flinch - 1.2 * relief + 0.50 * breath, 0.0, -1.5 * flinch),
        ("neck", 0.5 + 2.0 * flinch - 1.8 * relief, 0.0, -4.0 + 3.5 * relief),
        ("head", -0.5 + 1.8 * flinch - 4.0 * relief, 0.8 * math.sin(t * 6.5) * nervous, -7.0 + 5.0 * relief),
        ("shoulder.L", 0.0 + 2.2 * flinch, 0.0, 0.0), ("shoulder.R", 0.0 + 2.2 * flinch, 0.0, 0.0),
        ("upper_arm_fk.L", 8.0 + 6.0 * flinch, 0.0, -24.0 + 4.0 * flinch),
        ("forearm_fk.L", -24.0 - 12.0 * flinch + 6.0 * relief, 0.0, 10.0),
        ("hand_fk.L", -6.0 + 6.0 * flinch, 0.0, 6.0),
        ("upper_arm_fk.R", 8.0 + 6.0 * flinch, 0.0, 24.0 - 4.0 * flinch),
        ("forearm_fk.R", -24.0 - 12.0 * flinch + 6.0 * relief, 0.0, -10.0),
        ("hand_fk.R", -6.0 + 6.0 * flinch, 0.0, -6.0),
        ("thigh_fk.L", -2.5 - 4.0 * flinch, 0.0, -1.0), ("thigh_fk.R", -2.5 - 4.0 * flinch, 0.0, 1.0),
        ("shin_fk.L", 3.5 + 6.5 * flinch, 0.0, 0.0), ("shin_fk.R", 3.5 + 6.5 * flinch, 0.0, 0.0),
    ):
        _rot(arm, bn, rx, ry, rz, f)
    # Expressive natural curled human fingers (relaxed poise -> nervous fist clench at f=1442 -> relieved open at f=1520!)
    curl_b = 26.0 + 34.0 * flinch - 4.0 * relief
    for side in ("L", "R"):
        sgn = 1.0 if side == "L" else -1.0
        for fi, grp in enumerate(("index", "middle", "ring", "pinky")):
            _rot(arm, f"f_{grp}.01_master.{side}", curl_b + fi * 4.5, 0.0, 0.0, f)
        _rot(arm, f"thumb.01_master.{side}", 16.0 + 18.0 * flinch, sgn * 10.0, -sgn * 12.0, f)

    jaw_deg = 2.0 * nervous + 8.8 * flinch + 6.0 * relief * (1.0 - 0.45 * C.smoothstep(1515.0, 1560.0, float(f)))
    _rot(arm, "jaw_master", jaw_deg, 0.0, 0.0, f)

    lid_top_z = 0.0002 * nervous - 0.0098 * flinch + 0.0009 * relief
    lid_bot_z = -0.0005 * nervous + 0.0044 * flinch - 0.0007 * relief
    for side in ("L", "R"):
        for bn_t in (f"lid.T.{side}.001", f"lid.T.{side}.002", f"lid.T.{side}.003"): _loc_arm(arm, bn_t, 0.0, 0.0, lid_top_z, f)
        for bn_b in (f"lid.B.{side}.001", f"lid.B.{side}.002", f"lid.B.{side}.003"): _loc_arm(arm, bn_b, 0.0, 0.0, lid_bot_z, f)
        brow_in_z = 0.0052 * nervous - 0.0068 * flinch + 0.0065 * relief
        brow_mid_z = 0.0018 * nervous - 0.0048 * flinch + 0.0052 * relief
        _loc_arm(arm, f"brow.T.{side}.003", 0.0, 0.0, brow_in_z, f); _loc_arm(arm, f"brow.B.{side}.003", 0.0, 0.0, brow_in_z * 0.85, f)
        _loc_arm(arm, f"brow.T.{side}.002", 0.0, 0.0, brow_mid_z, f); _loc_arm(arm, f"brow.B.{side}.002", 0.0, 0.0, brow_mid_z * 0.85, f)
        sgn = 1.0 if side == "L" else -1.0
        _loc_arm(arm, f"lips.{side}", sgn * (-0.0028 * flinch + 0.0038 * relief), 0.0, -0.0016 * nervous - 0.0015 * flinch + 0.0044 * relief, f)

    _loc_arm(arm, "eyes", -0.036 * nervous + 0.006 * relief, 0.0, 0.012 * nervous + 0.032 * relief, f)


def _grow_girl_strands(hair_obj: Any, arm: Any, crown: tuple[float, float, float]) -> Any:
    """V40: ~30k groomed chestnut Cycles strands pulled back into the ponytail (replaces the glossy helmet shell)."""
    import crossbow_strand_hair as SH
    if hair_obj is None: return None
    bpy.context.scene.frame_set(845); bpy.context.view_layer.update()
    yaw = math.radians(C.VOLUNTEER_YAW_DEG)
    back = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    center = Vector((crown[0], crown[1], crown[2] - 0.105))
    anchor = center + back * 0.090 + Vector((0.0, 0.0, -0.015))
    SH.configure_cycles_curves()
    mat = SH.hair_material("Mat_Girl_StrandHair", melanin=0.62, redness=0.48, rough=0.32)
    return SH.grow_strands([hair_obj], arm, "Girl_StrandHair", mat, SH.ponytail_flow(anchor, center),
                           n_strands=30000, len_range=(0.20, 0.30), k_pts=12, lift=(0.0006, 0.0030), seed=33, clump=0.0016)


def build_volunteer_and_apple(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble photoreal Caucasian girl volunteer (TRUE 1.63m human scale!) & deep-red apple at `C.TARGET_POS`."""
    root, arm, body_obj, hair_obj, kept = _load_caucasian_girl(col, mats)
    root.location, root.rotation_mode = Vector(C.VOLUNTEER_POS), "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(C.VOLUNTEER_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()

    # Measure TRUE full head-to-heel height from UNMASKED raw body_obj.data.vertices (UnderClothes_Mask hides legs in evaluated depsgraph!)
    raw_zs = [(body_obj.matrix_world @ v.co).z for v in body_obj.data.vertices]
    max_z, min_z = max(raw_zs) + 0.012, min(raw_zs)
    sc = (C.TARGET_POS[2] - 0.056) / max(1.20, max_z - min_z)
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
        root.location.z + ((C.TARGET_POS[2] - 0.062) - hz),
    )

    key_frames = sorted(set([1, 780, 796, 820, 845, 872, 890, 1303, 1360, 1405, 1412, 1426, 1442, 1460, 1474, 1485, 1502, 1520, 1542, C.TOTAL_FRAMES]))
    for f in key_frames:
        _pose_girl_body_and_face(arm, root, base_pos, f)
    _grow_girl_strands(hair_obj, arm, (hx, hy, hz))
    apple_info = crossbow_apple.build_apple_and_splash(col, mats)
    print(f"[Girl+Apple] Photoreal Caucasian girl ({len(kept)} meshes, AAA strand ponytail, natural Rigify emotions) under red apple at {C.TARGET_POS}", flush=True)
    return {"root": root, "rig": arm, "body": body_obj, "hair": hair_obj, "meshes": kept, "apple": apple_info}
