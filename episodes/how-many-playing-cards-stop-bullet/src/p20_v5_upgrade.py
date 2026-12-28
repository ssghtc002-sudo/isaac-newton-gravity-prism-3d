"""p20_v5_upgrade.py — S3-20 Playing Cards V5 Live-Action Cinema Master Orchestrator (Blender 5.3.0, <= 345L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p20_v4_upgrade as V4UP, p20_v5_fixes as V5FIX, p20_v5_props as P20P, studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402

_PERM_HIDE = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt", "undershirt", "shirtpockets")


def _rekey_const_energy(lo: Any, keys: tuple[tuple[int, float], ...]) -> None:
    if lo is None or lo.data is None: return
    V5KIT._clear_fc(lo.data, ("energy",), SA)
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))


def _rebalance_forearm_twist_and_quats(rig: Any, C: Any) -> dict[str, int]:
    """Exact 60% lowerarm02.L/R twist sharing, wrist |FE|<=42deg & |tw|<=19deg + global non-cut quat hemisphere lock."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"twist_keys": 0, "quat_flips_fixed": 0}
    fcs_by_bone: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
            fcs_by_bone.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    cuts, tw_fixed, flips = {int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())}, 0, 0
    for s in ("L", "R"):
        bl2, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl2 not in fcs_by_bone or bw not in fcs_by_bone or len(fcs_by_bone[bl2]) < 4 or len(fcs_by_bone[bw]) < 4: continue
        b_l2, b_w = rig.data.bones.get(bl2), rig.data.bones.get(bw)
        if b_l2 is None or b_w is None: continue
        r_rel = b_l2.matrix_local.to_3x3().inverted() @ b_w.matrix_local.to_3x3(); r_inv = r_rel.inverted()
        fcl2, fcw = [fcs_by_bone[bl2][i] for i in range(4)], [fcs_by_bone[bw][i] for i in range(4)]
        frs = sorted({int(round(kp.co.x)) for fc in (fcl2 + fcw) for kp in fc.keyframe_points})
        sampled = [(fr, Quaternion([float(f.evaluate(float(fr))) for f in fcl2]).normalized(), Quaternion([float(f.evaluate(float(fr))) for f in fcw]).normalized()) for fr in frs]
        for fc in (fcl2 + fcw):
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        pb_l2, pb_w, prev_l2, prev_w = rig.pose.bones[bl2], rig.pose.bones[bw], None, None
        pb_l2.rotation_mode = pb_w.rotation_mode = "QUATERNION"
        for fr, ql2, qw in sampled:
            el2, ew = ql2.to_euler("YXZ"), qw.to_euler("YXZ"); tw_tot = float(el2.y) + float(ew.y)
            d_tw = float(ew.y) - max(-math.radians(18.5), min(math.radians(18.5), tw_tot * 0.40))
            if abs(d_tw) > 1e-4:
                q_sh = Quaternion((0.0, 1.0, 0.0), d_tw); ql2 = (ql2 @ q_sh).normalized()
                qw = ((r_inv @ q_sh.inverted().to_matrix() @ r_rel).to_quaternion().normalized() @ qw).normalized(); tw_fixed += 1
            el2_c, ew_c = ql2.to_euler("YXZ"), qw.to_euler("YXZ"); tw_c = float(el2_c.y) + float(ew_c.y)
            if abs(ew_c.x) > math.radians(42.0) or abs(ew_c.y) > math.radians(19.5) or (abs(ew_c.y) >= math.radians(11.5) and (el2_c.y * ew_c.y <= 0.0 or el2_c.y / (tw_c if abs(tw_c) > 1e-4 else 1.0) < 0.50)):
                tw_wf = max(-math.radians(18.5), min(math.radians(18.5), tw_c * 0.40))
                ql2 = Euler((el2_c.x, max(-math.radians(82.0), min(math.radians(82.0), tw_c - tw_wf)), el2_c.z), "YXZ").to_quaternion().normalized()
                qw = Euler((max(-math.radians(42.0), min(math.radians(42.0), float(ew_c.x))), tw_wf, ew_c.z), "YXZ").to_quaternion().normalized()
            if prev_l2 is not None and (fr - 1) not in cuts and prev_l2.dot(ql2) < 0.0: ql2 = -ql2
            if prev_w is not None and (fr - 1) not in cuts and prev_w.dot(qw) < 0.0: qw = -qw
            prev_l2, prev_w = ql2.copy(), qw.copy()
            pb_l2.rotation_quaternion, pb_w.rotation_quaternion = ql2, qw
            pb_l2.keyframe_insert("rotation_quaternion", frame=fr); pb_w.keyframe_insert("rotation_quaternion", frame=fr)
    for d_fc in fcs_by_bone.values():
        if len(d_fc) < 4: continue
        fcs = [d_fc[i] for i in range(4)]
        if len({len(fc.keyframe_points) for fc in fcs}) != 1 or not len(fcs[0].keyframe_points): continue
        prev_q: Quaternion | None = None
        for idx in range(len(fcs[0].keyframe_points)):
            fr, q = int(round(fcs[0].keyframe_points[idx].co.x)), Quaternion([float(fcs[i].keyframe_points[idx].co.y) for i in range(4)])
            if prev_q is not None and (fr - 1) not in cuts and prev_q.dot(q) < 0.0:
                for i in range(4):
                    kp = fcs[i].keyframe_points[idx]; kp.co.y, kp.handle_left.y, kp.handle_right.y = -kp.co.y, -kp.handle_left.y, -kp.handle_right.y
                q = -q; flips += 1
            prev_q = q.copy()
        for fc in fcs: fc.update()
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=sorted(cuts))
    return {"twist_keys": tw_fixed, "quat_flips_fixed": flips}


def _prep_hair_and_neutralize_eyelid_ao(hero_flat: dict[str, Any], phase: str) -> dict[str, int]:
    """Pre-V5CHAR: strip legacy P20_Hair* Aniso BSDFs. Post-V5CHAR: neutralize eyelid & sclera AO halos."""
    st = {"hair_stripped": 0, "sclera_ao_softened": 0, "skin_ao_softened": 0}
    if phase == "pre":
        for key in ("hair", "babyhair", "brows", "lashes", "stubble"):
            if (ob := hero_flat.get(key)) is None or getattr(ob, "data", None) is None: continue
            for m in (ob.data.materials or ()):
                if not (m and m.use_nodes and m.node_tree): continue
                nt = m.node_tree; hp = next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None); out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
                for nd in [x for x in nt.nodes if x.name.startswith("P20_Hair")]: nt.nodes.remove(nd); st["hair_stripped"] += 1
                if hp is not None and out is not None and not out.inputs["Surface"].is_linked: nt.links.new(hp.outputs[0], out.inputs["Surface"])
        return st
    if (eyes := hero_flat.get("eyes")) is not None and eyes.data:
        for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
            for nd in mat.node_tree.nodes:
                if nd.type == "GROUP" and getattr(nd, "node_tree", None) is not None:
                    gnt = nd.node_tree
                    if (sao := gnt.nodes.get("P20_ScleraAO")) is not None: sao.inputs["Distance"].default_value = 0.012
                    if (smr := gnt.nodes.get("P20_ScleraAO_MR")) is not None: smr.inputs["To Min"].default_value, smr.inputs["To Max"].default_value = 0.90, 1.0; st["sclera_ao_softened"] += 1
    if (body := hero_flat.get("body")) is not None and body.data:
        for mat in {m for m in body.data.materials if m and m.use_nodes and m.node_tree and any(t in m.name.lower() for t in (".body", "skin"))}:
            nt = mat.node_tree
            if (ao_m := nt.nodes.get("V5_Skin_HemoAO_MR")) is not None: ao_m.inputs["To Min"].default_value = 0.74; st["skin_ao_softened"] += 1
            if (ao_o := nt.nodes.get("Hero_Skin_CavityAO")) is not None: ao_o.inputs["Distance"].default_value = 0.022
            if (cm := nt.nodes.get("Hero_CavityAO_Mix")) is not None and (tc := nt.nodes.get("V5_Skin_TC")) is not None and nt.nodes.get("V5_P20_LidMask") is None:
                orb = V5CHAR._mm(nt, "MAXIMUM", V5CHAR._sphere(nt, tc.outputs["Object"], (0.032, -0.145, 1.642), 0.030, "V5_P20_OrbL"), V5CHAR._sphere(nt, tc.outputs["Object"], (-0.032, -0.145, 1.642), 0.030, "V5_P20_OrbR"), clamp=True, name="V5_P20_LidMask")
                if cm.inputs[0].is_linked:
                    orig_f = cm.inputs[0].links[0].from_socket; V5CHAR._clear_links(nt, cm.inputs[0])
                    nt.links.new(V5CHAR._mm(nt, "MAXIMUM", orig_f, orb, clamp=True, name="V5_P20_LidNeutral"), cm.inputs[0])
                st["skin_ao_softened"] += 1
    return st


def _recolor_uv_cloth_inplace(mat: Any, tint_rgba: tuple[float, ...], bf_rgba: tuple[float, ...], sheen_rgba: tuple[float, ...], r_rng: tuple[float, float], sheen_w: float) -> None:
    """Re-tint 2K UV Fabric030/weave cloth IN-PLACE (ZERO nt.nodes.clear() — keeps all 2K UV PBR image maps!)."""
    if mat is None or not mat.use_nodes or not mat.node_tree: return
    for nd in mat.node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MULTIPLY" and nd.inputs[6].is_linked and not nd.inputs[7].is_linked and nd.inputs[6].links[0].from_node.type in ("HUE_SAT", "TEX_IMAGE"):
            nd.inputs[7].default_value = tint_rgba
        elif nd.type == "MIX" and nd.name == "V5_Cloth_SheenTint" and not nd.inputs[6].is_linked: nd.inputs[6].default_value = sheen_rgba
        elif nd.type == "MAP_RANGE" and (nd.name.endswith("RoughMR") or (nd.inputs["Value"].is_linked and nd.inputs["Value"].links[0].from_node.type == "TEX_IMAGE" and (im := nd.inputs["Value"].links[0].from_node.image) is not None and "rough" in im.name.lower())):
            nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = r_rng[0], r_rng[1]
        elif nd.type == "BSDF_PRINCIPLED":
            if not nd.inputs["Base Color"].is_linked:
                nd.inputs["Base Color"].default_value = bf_rgba
                P20P._set_in(nd, Roughness=0.88, **{"Diffuse Roughness": 0.82, "Specular IOR Level": 0.04, "Sheen Weight": 0.0, "Emission Strength": 0.0})
            else:
                P20P._set_in(nd, Roughness=r_rng[0], **{"Diffuse Roughness": 0.82, "Specular IOR Level": 0.06, "Sheen Weight": sheen_w, "Sheen Roughness": 0.64, "Emission Strength": 0.0})


def _upgrade_metals_glock_and_bullet_v5(scene: Any, col: Any, C: Any, gun_info: dict[str, Any]) -> dict[str, Any]:
    """Ground Ransom-Rest flush at Z_TABLE, run V5 Glock/bullet kit (exact p20_contract Bullet-Cam) & F0/F82 metals."""
    tf = int(C.TOTAL_FRAMES)
    # Re-ground Ransom-Rest flush on poker table baize (Z=0.780m -> 0.0mm hover, fixing V4 floating column!)
    for o in [ob for ob in bpy.data.objects if ob.name.startswith(("V4_RansomRest", "V5_RansomRest"))]: bpy.data.objects.remove(o, do_unlink=True)
    gun_root = gun_info.get("glock_root") or gun_info.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    scene.frame_set(1); bpy.context.view_layer.update()
    rest = V4GUN.attach_ransom_rest_mount(gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], table_z=float(C.Z_TABLE), col=col, name_prefix="V5_RansomRest")
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in rest["meshes"]:
        for dp in ("hide_render", "hide_viewport"):
            try: m.driver_remove(dp)
            except Exception: pass
        m.animation_data_clear(); SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    mf_wins = [(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 4), (int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 4)]
    kit = V5KIT.apply_v5_glock_and_bullet_kit(scene, col, gun_info, bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P20")
    if (mm := bpy.data.materials.get("Mat_P20_MuzzleMid")) is not None: V5KIT._upgrade_muzzle_fire_mat(mm, gun_info.get("muzzle_root"), False, SA)
    if (old_rc := bpy.data.objects.get("L_P20_BulletRearCapFill")) is not None: V5KIT._disable_light(old_rc)
    metal_specs = (
        ("P20_Clamp_Steel", "steel", "RADIAL", "Y", 0.0008, 0.08, (0.20, 0.34), 0.52, None, None),
        ("P20_Clamp_DarkSteel", "dlc_gunmetal", "RADIAL", "Y", 0.0008, 0.06, (0.26, 0.40), 0.44, (0.09, 0.10, 0.115), (0.54, 0.57, 0.61)),
        ("P20_Clamp_Brass", "brass", "RADIAL", "Y", 0.0006, 0.05, (0.15, 0.26), 0.50, None, None),
        ("P20_Slug_Copper", "copper", "RADIAL", "Y", 0.0004, 0.08, (0.11, 0.22), 0.50, None, None),
        ("P20_Slug_Lead", "steel", "RADIAL", "Y", 0.0004, 0.0, (0.30, 0.42), 0.30, (0.20, 0.21, 0.23), (0.58, 0.60, 0.64)),
        ("Mat_P20_SatinBrass", "brass", "RADIAL", "Z", 0.0008, 0.05, (0.15, 0.26), 0.48, None, None),
        ("Mat_P20_AntiqueGoldFrame", "24k_gold", "RADIAL", "Z", 0.0008, 0.04, (0.18, 0.30), 0.44, (0.86, 0.62, 0.20), None),
        ("Mat_P20_XRay_SteelBezel", "steel", "RADIAL", "X", 0.0006, 0.0, (0.36, 0.44), 0.45, (0.24, 0.25, 0.27), (0.45, 0.47, 0.50)),
        ("Mat_Goyal_Antique_Brass", "brass", "RADIAL", "Z", 0.0006, 0.04, (0.16, 0.28), 0.44, None, None),
        ("Mat_P20_RestSteel", "dlc_gunmetal", "RADIAL", "Z", 0.0008, 0.06, (0.24, 0.38), 0.44, None, None),
        ("Mat_P20_RestSS", "steel", "RADIAL", "Z", 0.0006, 0.04, (0.14, 0.24), 0.50, None, None),
    )
    met_n = sum(1 for mnm, pr, tm, ax, br, oc, rng, an, f0, f82 in metal_specs if (m := bpy.data.materials.get(mnm)) is not None and V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=br, oil_coat=oc, r_range=rng, aniso=an, f0_override=f0, f82_override=f82))
    shimmer = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene); V4UP._upgrade_beat2_dof_and_gold_wake(scene, C)
    rw_tr = V5FIX.boost_coaxial_rewind_trails_v5(scene, col, C)
    if (rl := bpy.data.objects.get("Light_P20_RewindCyanRim")) is not None and rl.data: V5KIT._cap_energy(rl, 3.2, SA)
    return {**kit, "rest_base": rest["base"].name, "metals_v5": met_n, "shimmer": shimmer["count"], **rw_tr}


def _setup_noir_lighting_and_optics_v5(scene: Any, col: Any, C: Any, pic_lights: list[str], samples: int) -> dict[str, Any]:
    """Noir 5:1 2700K/2400K vs 6400K lighting, louver SPOT Gobo (excl hero), opposing HeroCoolRim, haze shaft & AgX lock."""
    tf, (b4b0, b4b1), f_6a0 = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_PANCAKE"], int(C.BEATS["6A_HERO_RELIEF"][0])
    for dead_l in ("V4_Rembrandt_Key", "V4_Rembrandt_Fill", "V4_Rembrandt_Rim", "V4_EyeCatchlight", "V4_P20_CasinoPendantShaft"):
        if (ob := bpy.data.objects.get(dead_l)) is not None: bpy.data.objects.remove(ob, do_unlink=True)
    for lnm, e_pre, e_b6 in (("L_P20_HeroSoftKey", 14.0, 3.0), ("L_P20_LoungeSoftFill", 4.5, 2.0), ("L_P20_HeroRim6500K", 120.0, 72.0), ("L_P20_HeroRimWarm3200K", 78.0, 48.0), ("L_P20_Beat6_RembrandtKey", 0.0, 42.0), ("L_P20_Beat6_TorsoKey", 0.0, 24.0), ("L_P20_Beat6_BackRimHair", 0.0, 30.0), ("L_P20_Beat6_LowerTorsoRim", 0.0, 38.0), ("L_P20_Beat6_LeftWaistRim", 0.0, 30.0)):
        if (lo := bpy.data.objects.get(lnm)) is not None: _rekey_const_energy(lo, ((1, e_pre), (f_6a0 - 1, e_pre), (f_6a0, e_b6), (tf, e_b6)))
    if (bk := bpy.data.objects.get("L_P20_Beat6_RembrandtKey")) is not None and bk.data: bk.data.spot_size = math.radians(34.0)
    if (bp := bpy.data.objects.get("L_P20_BankerPool2700K")) is not None and bp.data and hasattr(bp.data, "specular_factor"): bp.data.specular_factor = 0.70
    V5KIT._remove_light(bpy, "L_P20_V5_PendantBeam")
    ld_pb = bpy.data.lights.new("L_P20_V5_PendantBeam_Data", type="SPOT")
    V5KIT._set_attrs(ld_pb, energy=115.0, spot_size=math.radians(48.0), spot_blend=0.72, shadow_soft_size=0.14, use_temperature=True, temperature=2700.0, color=(1.0, 1.0, 1.0))
    pb_o = bpy.data.objects.new("L_P20_V5_PendantBeam", ld_pb); pb_o.location = Vector((0.0, 0.14, 2.12))
    pb_o.rotation_euler = (Vector((0.0, 0.48, 0.85)) - pb_o.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    pb_o.visible_camera = pb_o.visible_glossy = False; col.objects.link(pb_o)
    _rekey_const_energy(pb_o, ((1, 115.0), (b4b0 - 1, 115.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 115.0), (tf, 115.0)))
    gobo = ARCH.add_spot_gobo_light(col, "L_P20_V5_LouverGobo", loc=(-2.26, -0.35, 2.38), target=(0.35, 1.75, 1.18), energy=72.0, kelvin=6400.0, pattern="blinds", soft_size=0.032, spot_size_deg=72.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    _rekey_const_energy(gobo, ((1, 72.0), (b4b0 - 1, 72.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 72.0), (tf, 72.0)))
    beam_names = ("L_P20_V5_PendantBeam", "L_P20_V5_LouverGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P20_CasinoHazeShaft", location=(0.0, 0.34, 1.62), scale=(1.35, 1.45, 1.18), density=0.0052, color=(1.0, 0.86, 0.62), anisotropy=0.72, col=col, beam_light_names=beam_names)
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.55, 1.38), bounds=(1.8, 2.0, 1.0), count=90, seed=20, color=(1.0, 0.90, 0.70), emission=0.68, col=col, total_frames=tf)
    for ob in [shaft, *list(motes.get("layers", ()))]: SA.keyframe_visibility(ob, [(1, b4b0 - 1), (b4b1 + 1, tf)], total_frames=tf)
    kmap = {
        "L_P20_BankerPool2700K": 2700.0, "L_P20_BankerPoolFront": 2700.0, "L_P20_V5_PendantBeam": 2700.0,
        "L_P20_LoungeRim6500K": 6400.0, "L_P20_V5_LouverGobo": 6400.0, "L_P20_ClampLegRimWarm": 2700.0,
        "L_P20_GlockHeroKey": 3000.0, "L_P20_GlockRearRimCool": 6400.0, "L_P20_GlockFrontRimWarm": 2800.0,
        "L_P20_HeroSoftKey": 2800.0, "L_P20_HeroRim6500K": 6400.0, "L_P20_HeroRimWarm3200K": 2900.0,
        "L_P20_BackWallUplight2500K": 2400.0, "L_P20_LeftWallUplight2500K": 2400.0, "L_P20_LoungeSoftFill": 6200.0,
        "L_P20_Beat6_RembrandtKey": 2700.0, "L_P20_Beat6_BackRimHair": 6200.0, "L_P20_Beat6_TorsoKey": 2800.0,
        "L_P20_Beat6_LowerTorsoRim": 6400.0, "L_P20_Beat6_LeftWaistRim": 2800.0, "L_P20_Beat6_CredenzaWarmGraze": 2400.0,
        "L_P20_ClampWarmFill": 2800.0, "Light_P20_Shot2SlideRearRim": 6400.0,
        "Light_P20_MuzzleFlash": 2400.0, "Light_P20_RewindCyanRim": 3200.0, "L_P20_XRayMicroKey": 3800.0,
        "L_P20_XRayInteriorFill": 4200.0, "L_P20_XRayBulletRim": 3000.0, "L_P20_BulletGoldKey": 3200.0,
        "L_P20_BulletTopStrip": 5600.0, "L_P20_BulletCoolRim": 6400.0, "V5_EyeCatchlight": 5800.0,
        "Sconce": 2400.0, **{nm: 2400.0 for nm in pic_lights},
    }
    lock = V5KIT.apply_v5_lighting_and_optics_lock(scene, col, hero_head_xyz=C.HERO_HEAD_CENTER, cool_rim_pos=(1.18, 1.84, 1.94), beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P20_V5_LouverGobo",), xray_window=(b4b0, b4b1), total_frames=tf, mode="cinema", look="AgX - Punchy", samples=int(samples), cool_rim_energy=24.0, cool_rim_kelvin=6400.0)
    active_comp = getattr(scene, "compositing_node_group", None)
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != active_comp: bpy.data.node_groups.remove(ng)
    scene.view_settings.exposure = 0.0
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces)); scene.cycles.volume_bounces = 0
        if hasattr(scene.cycles, "volume_biased"): scene.cycles.volume_biased = True
    return {"pendant_beam": pb_o.name, "gobo": gobo.name, "shaft": shaft.name, "motes": motes["count"], "lock": lock}


def apply_p20_v5_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master S3-20 V5 Live-Action Cinema Pipeline: Card-Shark Character, Linen Cards, Barware, Noir Casino & AgX Lock."""
    import p20_r3_polish as R3POL, p20_r4_fixes as R4FIX
    v5_col = bpy.data.collections.get("P20_V5_Upgrade") or bpy.data.collections.new("P20_V5_Upgrade")
    if v5_col.name not in scene.collection.children: scene.collection.children.link(v5_col)
    tf, f_6a0 = int(C.TOTAL_FRAMES), int(C.BEATS["6A_HERO_RELIEF"][0])
    vis_wins = [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1])), (f_6a0, tf)]
    hero_info = ctx["hero"]; rig = hero_info["rig"]
    hero_flat = {k: v for k, v in {**(hero_info.get("parts") or {}), **hero_info}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys([o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"]))
    pre_h = _prep_hair_and_neutralize_eyelid_ao(hero_flat, "pre")
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="casino_vest", wet_tzone=0.20, eye_target_obj=scene.camera)
    ao_st = _prep_hair_and_neutralize_eyelid_ao(hero_flat, "post")
    ward_st = V5FIX.tailor_burgundy_casino_shirt_v5(v5_col, hero_flat, vis_wins, tf, _recolor_uv_cloth_inplace)
    for o in list(hero_flat["objects"]) + [hero_flat.get(k) for k in ("babyhair", "stubble", "undershirt")]:
        if o is None: continue
        if any(t in o.name.lower() for t in _PERM_HIDE): o.animation_data_clear(); o.hide_viewport = o.hide_render = True
        elif o.name in ("Hero_Goyal_BabyHair", "Hero_Goyal_Stubble") or "tearmeniscus" in o.name.lower() or "tear_meniscus" in o.name.lower(): SA.keyframe_visibility(o, vis_wins, total_frames=tf)
    mm1 = V4CHAR.add_v4_living_micro_motion(rig, 75, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]), breath_amp=0.68, intensity=0.58, seed=20)
    mm2 = V4CHAR.add_v4_living_micro_motion(rig, f_6a0, tf, breath_amp=0.56, intensity=0.46, seed=120)
    tw_st = _rebalance_forearm_twist_and_quats(rig, C)
    sh_xyz = V5FIX.resync_shoulder_card_post_v5(scene, C, rig, hero_flat.get("shirt"))
    cards_st = P20P.upgrade_cards_and_xray_v5(C)
    arch_st = P20P.build_noir_arch_and_casino_props(scene, v5_col, C, ctx.get("env_root"))
    glock_st = _upgrade_metals_glock_and_bullet_v5(scene, v5_col, C, ctx["gun"])
    light_st = _setup_noir_lighting_and_optics_v5(scene, v5_col, C, arch_st["pic_lights"], samples=int(samples))
    r3_st = R3POL.apply_p20_r3_polish(scene, v5_col, C, ctx)
    r4_st = R4FIX.apply_p20_r4_fixes(scene, v5_col, C, ctx)
    hyg_st = V5KIT.sanitize_v5_pbr_hygiene(scene)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V5 S3-20 PASS] cards={cards_st} | ward={ward_st} | sh={sh_xyz} | tw={tw_st} | glock_m={glock_st['metals_v5']} | r3={r3_st} | r4={r4_st} | hyg={hyg_st}", flush=True)
    return {"character": {**char_st, **pre_h, **ao_st}, "wardrobe_v5": ward_st, "shoulder_xyz": sh_xyz, "micro": (mm1, mm2), "twist": tw_st, "cards_v5": cards_st, "arch_v5": arch_st, "glock_v5": glock_st, "lighting_v5": light_st, "r3_polish": r3_st, "r4_fixes": r4_st, "hygiene": hyg_st}
