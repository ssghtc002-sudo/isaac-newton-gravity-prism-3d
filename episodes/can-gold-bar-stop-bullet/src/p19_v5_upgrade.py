"""p19_v5_upgrade.py — S3-19 Gold Bar V5 Live-Action Cinema Master Orchestrator (Blender 5.3.0; <= 340L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import cc0_assets, p19_r3_polish as R3P, p19_r4_polish as R4P, p19_v4_upgrade as V4UP, p19_v5_vault_set as V5SET  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT  # noqa: E402


def _rekey_energy(lo: Any, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT") -> None:
    if lo is None or lo.data is None: return
    V5KIT._clear_fc(lo.data, ("energy",), SA)
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, interp, data_paths=("energy",))


def _load_v4_vault_bk_props(col: Any, bar: dict[str, Any], env: dict[str, Any]) -> list[str]:
    """Hide legacy 3D stamps, load BlendKit vault safe/ingot & purge driver dependency cycles."""
    for k in ("stamps", "chest_stamps"):
        for so in (bar.get(k) or ()): V4UP._hide_perm(so)
    bk_added, env_root = [], (env.get("env_root") if isinstance(env, dict) else None)
    for key, rnm, dim, loc, yaw in (("safe", "V4_P19_BK_VaultSafe", 0.86, (1.78, 1.28, 0.0), -148.0), ("gold_bar", "V4_P19_BK_GoldIngot", 0.25, (1.72, 1.24, 0.86), 24.0)):
        try:
            ob = cc0_assets.load_blendkit_model(V4UP._load_manifest_id(key), root_name=rnm, collection=col, target_max_dim_m=dim, ground_z0=True)
            for c in [ob, *ob.children_recursive]:
                c.animation_data_clear()
                if getattr(c, "data", None) is not None and hasattr(c.data, "animation_data_clear"): c.data.animation_data_clear()
                for con in list(getattr(c, "constraints", ())): c.constraints.remove(con)
            ob.location, ob.rotation_euler, ob.parent = Vector(loc), Euler((0.0, 0.0, math.radians(yaw)), "XYZ"), env_root
            bk_added.append(ob.name)
        except Exception:
            pass
    for o in bpy.data.objects:
        if "door" in o.name.lower() and "rotation" in o.name.lower():
            o.animation_data_clear()
    return bk_added


def _sanitize_v4_smoke_plumes(tf: int) -> int:
    """Rename volumetric haze plumes to *Smoke and clear MuzzleSmoke by f18 so Bullet-Cam never enters it."""
    renamed = 0
    for old_nm, new_nm, vis in (
        ("V4_P19_MuzzleHaze", "V4_P19_MuzzleSmoke", [(3, 18)]),
        ("V4_P19_LiveImpactHaze", "V4_P19_LiveImpactSmoke", None),
        ("V4_P19_SlowCraterHaze", "V4_P19_SlowCraterSmoke", None),
        ("V4_P19_FloorSlamDust", "V4_P19_FloorSlamDustSmoke", None),
    ):
        if (ob := bpy.data.objects.get(old_nm)) is None: continue
        ob.name = new_nm
        if vis is not None: V5KIT._set_vis(ob, vis, tf, SA)
        renamed += 1
    return renamed


def _fix_forearm_twist_and_rom(rig: Any) -> dict[str, int]:
    """Redistribute forearm twist onto lowerarm02.L/R (>=58% share, |wrist twist|<=18deg, |FE|<=40deg, quat-safe)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"keys_fixed": 0}
    qmap: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
            qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed = 0
    for s in ("L", "R"):
        bl, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl not in qmap or bw not in qmap or len(qmap[bl]) < 4 or len(qmap[bw]) < 4: continue
        pbl, pbw = rig.pose.bones.get(bl), rig.pose.bones.get(bw)
        all_fs = sorted({int(round(kp.co.x)) for bn in (bl, bw) for fc in qmap[bn].values() for kp in fc.keyframe_points})
        if pbl is None or pbw is None or not all_fs: continue
        evals: list[tuple[int, Quaternion, Quaternion]] = []
        for fr in all_fs:
            ql = Quaternion([float(qmap[bl][i].evaluate(float(fr))) for i in range(4)]).normalized()
            qw = Quaternion([float(qmap[bw][i].evaluate(float(fr))) for i in range(4)]).normalized()
            el, ew = ql.to_euler("YXZ"), qw.to_euler("YXZ")
            tw_tot = math.degrees(el.y) + math.degrees(ew.y)
            tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.42), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
            tw_l = max(-85.0, min(85.0, tw_tot - tw_w))
            fe_n = max(-40.0, min(40.0, math.degrees(ew.x)))
            ql_n = Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized()
            qw_n = Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()
            evals.append((fr, ql_n, qw_n))
        for bn in (bl, bw):
            for fc in qmap[bn].values():
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        prev_l = prev_w = None
        for fr, ql_n, qw_n in evals:
            if prev_l is not None and prev_l.dot(ql_n) < 0.0: ql_n = -ql_n
            if prev_w is not None and prev_w.dot(qw_n) < 0.0: qw_n = -qw_n
            prev_l, prev_w = ql_n.copy(), qw_n.copy()
            pbl.rotation_mode = pbw.rotation_mode = "QUATERNION"
            pbl.rotation_quaternion, pbw.rotation_quaternion = ql_n, qw_n
            pbl.keyframe_insert("rotation_quaternion", frame=fr); pbw.keyframe_insert("rotation_quaternion", frame=fr)
            fixed += 1
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(624,))
    return {"keys_fixed": fixed}


def _prep_character_before_v5(hero_flat: dict[str, Any]) -> None:
    """Strip P19_Hair* bloat, neutralize eyelid/sclera AO & tune charcoal-navy 2K UV shirt + rolled cuffs."""
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree): continue
        ml, nt = m.name.lower(), m.node_tree
        if any(t in ml for t in ("hair", "brow", "lash", "stubble")):
            hp = next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None)
            out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
            for nd in [x for x in nt.nodes if x.name.startswith(("P19_Hair", "P19_Strand_"))]: nt.nodes.remove(nd)
            if hp is not None and out is not None and not out.inputs["Surface"].is_linked:
                nt.links.new(hp.outputs[0], out.inputs["Surface"])
    if (eyes := hero_flat.get("eyes")) is not None and getattr(eyes, "data", None):
        for mat in (m for m in eyes.data.materials if m and m.node_tree):
            for nd in (x for x in mat.node_tree.nodes if x.type == "GROUP" and x.node_tree):
                gnt = nd.node_tree
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None:
                    for lk in list(c2.links): gnt.links.remove(lk)
                    gnt.links.new(sc.outputs[2], c2)
                for gn in [x for x in gnt.nodes if x.name.startswith(("P19_ScleraAO", "P19_JetBlackPupil_", "P19_CorneaClamp"))]:
                    gnt.nodes.remove(gn)
    # Tailored charcoal-navy shirt & deep charcoal trouser tint (preserves 2K Fabric030 + denim_fabric UV maps!)
    for obj, tint in ((hero_flat.get("shirt"), (0.024, 0.036, 0.058, 1.0)), (hero_flat.get("jeans"), (0.022, 0.025, 0.032, 1.0))):
        if obj is None or not getattr(obj, "data", None) or not obj.data.materials: continue
        mat = obj.data.materials[0]
        if mat and mat.use_nodes and mat.node_tree:
            for nd in mat.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MULTIPLY" and nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = tint
    # Sculpt turned-back rolled cuff bands on button-down sleeves (outward radial fold -> preserves P3 cloth clearance!)
    shirt, rig = hero_flat.get("shirt"), hero_flat.get("rig")
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_v5_rolled_cuffs"):
        me = shirt.data; n = len(me.vertices)
        co = np.empty(n * 3, np.float32); vn = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", vn)
        co, vn = co.reshape(n, 3), vn.reshape(n, 3)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_lo = rig.data.bones.get(f"lowerarm01.{s}") if (rig and rig.type == "ARMATURE") else None
            b_wr = rig.data.bones.get(f"wrist.{s}") if (rig and rig.type == "ARMATURE") else None
            p0 = np.array(b_lo.head_local if b_lo else (0.355 * sgn, -0.020, 1.213), np.float32)
            p1 = np.array(b_wr.head_local if b_wr else (0.486 * sgn, -0.205, 1.088), np.float32)
            ax = p1 - p0; alen = max(1e-5, float(np.linalg.norm(ax))); u_ax = ax / alen
            t_arm = ((co - p0) @ u_ax) / alen
            side_m = (co[:, 0] * sgn) > 0.34
            # Crisp 4.2mm double-rolled cuff ridge at t=0.68..0.82 + subtle cuff hem cinch beyond 0.85
            roll_w = np.exp(-(((t_arm - 0.75) / 0.065) ** 2)).astype(np.float32) * side_m.astype(np.float32)
            co += vn * (0.0042 * roll_w)[:, None]
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_v5_rolled_cuffs"] = True


def _upgrade_character_v5(scene: Any, col: Any, hero: dict[str, Any], bar: dict[str, Any], camera: Any, C: Any) -> dict[str, Any]:
    """Sharp Vault Specialist: V5 Random-Walk skin, HUANG espresso, 1.4mm stubble, slate-navy shirt, belt, cuff & catchlight."""
    rig, parts, tf = hero.get("rig"), dict(hero.get("parts") or {}), int(C.TOTAL_FRAMES)
    b6_0, f_snap = int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0]), int(getattr(C, "STRAP_SNAP_FRAME", 1284))
    hero_vis = [(int(C.BEATS["3_FINGERNAIL_SCRATCH"][0]), int(C.BEATS["3_FINGERNAIL_SCRATCH"][1])), (b6_0, tf)]
    objs = [o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"]
    hero_flat = {k: v for k, v in {**parts, **hero}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys(objs))
    _prep_character_before_v5(hero_flat)

    # Apply V5 Photoreal Character Master (rugged_espresso_3day = HUANG espresso + 1.4mm stubble + 10:30 DISK catchlight)
    char_st = V5CHAR.apply_v5_character_master(
        hero_flat, archetype="rugged_espresso_3day", wardrobe_style="vault_tactical_vest",
        wet_tzone=0.20, wet_cloth=0.0, eye_target_obj=camera,
    )
    if (rm := bpy.data.materials.get("Mat_P19_CollarRim_Dark")) is not None and rm.use_nodes and (rb := next((x for x in rm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        for k, v in (("Base Color", (0.016, 0.024, 0.038, 1.0)), ("Roughness", 0.90), ("Diffuse Roughness", 0.80), ("Specular IOR Level", 0.04), ("Emission Strength", 0.0)):
            if k in rb.inputs: rb.inputs[k].default_value = v
    if (tee := hero_flat.get("undershirt")) is not None and tee.data and tee.data.materials and (tm := tee.data.materials[0]) and tm.use_nodes:
        if (tb := next((x for x in tm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in (("Base Color", (0.80, 0.79, 0.76, 1.0)), ("Roughness", 0.88), ("Diffuse Roughness", 0.82), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.52), ("Emission Strength", 0.0)):
                if k in tb.inputs and not tb.inputs[k].is_linked: tb.inputs[k].default_value = v
    for ob in [hero_flat.get("undershirt"), hero_flat.get("babyhair"), hero_flat.get("stubble"), *(o for o in (rig.children_recursive if rig else ()) if "tearmeniscus" in o.name.lower() or "tear_meniscus" in o.name.lower())]:
        if ob is not None: V5KIT._set_vis(ob, hero_vis, tf, SA)
    if (pkts := hero_flat.get("pockets")) is not None:
        pkts.animation_data_clear(); pkts.hide_viewport = pkts.hide_render = True
    # Post-V5 slate-navy shirt vs charcoal trousers contrast, horizontal hem, deltoid relax, wrist-cuff taper & 3D leather belt
    char_st["r3_wardrobe"] = R3P.polish_beat6_wardrobe_and_cuff(scene, hero, col, C)
    # Re-conform torso-only chest harness straps cleanly onto final sculpted shirt drape
    V4UP._conform_chest_harness_to_shirt(scene, bar, hero, b6_0, f_snap, tf)
    return char_st


def _setup_v5_noir_lighting_and_optics(scene: Any, col: Any, gun: dict[str, Any], bar: dict[str, Any], C: Any, samples: int) -> dict[str, Any]:
    """Noir 5:1 3000K warm track spots vs 6600K security rim, grille SPOT Gobo, isolated dust beam, L_V5_HeroCoolRim & AgX."""
    tf, b4a0, b4a1 = int(C.TOTAL_FRAMES), int(C.BEATS["4A_CLAY_CRATER_PEEL"][0]), int(C.BEATS["4A_CLAY_CRATER_PEEL"][1])
    b4b0, b5_1, b6_0 = int(C.BEATS["4B_DENSITY_XRAY"][0]), int(C.BEATS["5_DEAD_STOP_XRAY"][1]), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0])
    non_xray = [(1, b4b0 - 1), (b5_1 + 1, tf)]

    # Noir 5:1 contrast + R4 X-ray BG bullion dim (zero white clip in 0798/0864) & Beat 4A frontal specular control
    _rekey_energy(bpy.data.objects.get("L_P19_VaultSoftFill"), ((1, 12.0), (b4b0 - 1, 12.0), (b4b0, 4.0), (b5_1, 4.0), (b6_0, 7.0), (tf, 7.0)))
    _rekey_energy(bpy.data.objects.get("L_P19_HeroSoftKey"), ((1, 14.0), (b6_0 - 1, 14.0), (b6_0, 22.0), (tf, 22.0)))
    _rekey_energy(bpy.data.objects.get("L_P19_HeroCoolRim"), ((1, 75.0), (b6_0 - 1, 75.0), (b6_0, 68.0), (tf, 68.0)))
    _rekey_energy(bpy.data.objects.get("L_P19_GoldBarTrackKey"), ((1, 175.0), (b4a0 - 1, 175.0), (b4a0, 108.0), (b4a1, 108.0), (b4b0, 175.0), (tf, 175.0)))
    for lnm, e0, ex in (("L_P19_CredenzaBullionWarm", 195.0, 26.0), ("L_P19_ShelfGoldBounce", 340.0, 42.0), ("L_P19_BullionRackWarmL", 240.0, 58.0)):
        _rekey_energy(bpy.data.objects.get(lnm), ((1, e0), (b4b0 - 1, e0), (b4b0, ex), (b5_1, ex), (b6_0, e0), (tf, e0)))
    if (cg := bpy.data.objects.get("L_P19_CraterGrazingFill")) is not None and cg.data:
        cg.location = Vector((-0.34, 0.34, 1.28))
        cg.rotation_euler = (Vector((0.0, float(C.Y_BAR_FRONT), float(C.Z_LINE))) - cg.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        cg.data.energy = 5.2
    for mnm, keys in (
        ("Mat_P19_ShelfWarmLED", ((1, 15.5), (b4b0 - 1, 15.5), (b4b0, 3.0), (b5_1, 3.0), (b6_0, 15.5), (tf, 15.5))),
        ("Mat_P19_GoldCard_NegY", ((1, 2.05), (366, 2.05), (367, 0.85), (450, 0.85), (451, 2.05), (b4a0 - 1, 2.05), (b4a0, 0.85), (b4a1, 0.85), (b4b0, 0.78), (b5_1, 0.78), (b6_0, 2.05))),
    ):
        if (mt := bpy.data.materials.get(mnm)) and mt.use_nodes:
            em = next((n for n in mt.node_tree.nodes if n.type == "EMISSION"), None)
            if em is not None:
                for fr, val in keys: em.inputs["Strength"].default_value = float(val); em.inputs["Strength"].keyframe_insert("default_value", frame=int(fr))
    for lnm, e_pk in (("L_P19_XRayMicroKey", 18.0), ("L_P19_XRayLatticeTop", 16.0), ("L_P19_XRayBulletRim", 14.0), ("L_P19_XRaySteelKey", 9.2)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data:
            V5KIT._cap_energy(lo, e_pk, SA)
            if float(lo.data.energy) < e_pk and not V5KIT._iter_fc(lo.data, SA): lo.data.energy = e_pk

    # Light-linked diffuse-only fill on left safe-deposit bank (softened during X-ray to kill white glare rectangles in f0996!)
    V5KIT._remove_light(bpy, "L_P19_DepositBankFill")
    ld_db = bpy.data.lights.new("L_P19_DepositBankFill_Data", type="AREA")
    V5KIT._set_attrs(ld_db, shape="RECTANGLE", size=1.60, size_y=1.20, energy=120.0, use_temperature=True, temperature=6000.0, color=(1.0, 1.0, 1.0), spread=math.radians(96.0), specular_factor=0.12)
    lo_db = bpy.data.objects.new("L_P19_DepositBankFill", ld_db); lo_db.location = Vector((-0.55, 0.35, 2.05))
    lo_db.rotation_euler = (Vector((-2.28, 0.42, 1.72)) - lo_db.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    V5KIT._set_attrs(lo_db, visible_camera=False, visible_glossy=False, visible_diffuse=True, visible_transmission=False, visible_volume_scatter=False)
    col.objects.link(lo_db)
    _rekey_energy(lo_db, ((1, 120.0), (b4b0 - 1, 120.0), (b4b0, 36.0), (b5_1, 36.0), (b6_0, 120.0), (tf, 120.0)))
    ll_db = V5KIT._reset_ll_col(bpy, "LL_P19_DepositBank", tuple(bpy.data.objects.get(n) for n in ("Env_V5_DepositDrawerWallPanel", "Env_V5_VaultWallPlates", "Env_P19_WallLeft_NegX")))
    if hasattr(lo_db, "light_linking"): lo_db.light_linking.receiver_collection = ll_db

    # Physical warm copper rim light inside X-ray cavity across BOTH Beat 4B & Beat 5 (f795..1134)
    V5KIT._remove_light(bpy, "L_P19_V5_ClimaxSlugRim")
    ld_s = bpy.data.lights.new("L_P19_V5_ClimaxSlugRim_Data", type="AREA")
    V5KIT._set_attrs(ld_s, shape="DISK", size=0.062, energy=7.8, use_temperature=True, temperature=3200.0, color=(1.0, 1.0, 1.0), spread=math.radians(82.0))
    lo_s = bpy.data.objects.new("L_P19_V5_ClimaxSlugRim", ld_s)
    lo_s.location = Vector((0.15, float(C.Y_BULLET_STOP) - 0.04, float(C.Z_LINE) + 0.06))
    lo_s.rotation_euler = (Vector((0.0, float(C.Y_BULLET_STOP), float(C.Z_LINE))) - lo_s.location).to_track_quat("-Z", "Y").to_euler("XYZ")
    V5KIT._set_attrs(lo_s, visible_camera=False, visible_transmission=False, visible_volume_scatter=False)
    col.objects.link(lo_s)
    ll_s = V5KIT._reset_ll_col(bpy, "LL_P19_V5_ClimaxSlug", (gun.get("bullet"), bar.get("petals")))
    if hasattr(lo_s, "light_linking"): lo_s.light_linking.receiver_collection = ll_s
    SA.keyframe_visibility(lo_s, [(795, b5_1)], total_frames=tf)

    # Vault security-grille SPOT Gobo (6600K, excluded from Hero_Driver_Body) + isolated 3000K vault dust beam
    gobo = ARCH.add_spot_gobo_light(col, "L_P19_VaultGrilleGobo", loc=(-2.26, 0.35, 2.58), target=(0.35, 1.48, 1.05), energy=115.0, kelvin=6600.0, pattern="grille", soft_size=0.032, spot_size_deg=74.0, spot_blend=0.82)
    gobo.visible_camera = gobo.visible_glossy = False
    _rekey_energy(gobo, ((1, 115.0), (b4b0 - 1, 115.0), (b4b0, 0.0), (b5_1, 0.0), (b5_1 + 1, 115.0), (tf, 115.0)))

    V5KIT._remove_light(bpy, "L_P19_VaultDustBeam")
    ld_b = bpy.data.lights.new("L_P19_VaultDustBeam_Data", type="SPOT")
    V5KIT._set_attrs(ld_b, energy=135.0, spot_size=math.radians(52.0), spot_blend=0.85, shadow_soft_size=0.14, use_temperature=True, temperature=3000.0, color=(1.0, 1.0, 1.0))
    bm_l = bpy.data.objects.new("L_P19_VaultDustBeam", ld_b); bm_l.location = Vector((0.48, -0.18, 2.74))
    bm_l.rotation_euler = (Vector((0.0, 0.42, 1.05)) - bm_l.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    bm_l.visible_camera = bm_l.visible_glossy = False; col.objects.link(bm_l)
    _rekey_energy(bm_l, ((1, 135.0), (b4b0 - 1, 135.0), (b4b0, 0.0), (b5_1, 0.0), (b5_1 + 1, 135.0), (tf, 135.0)))

    if (old_sh := bpy.data.objects.get("V4_P19_VaultSpotShaft")) is not None: bpy.data.objects.remove(old_sh, do_unlink=True)
    beam_names = ("L_P19_VaultDustBeam", "L_P19_VaultGrilleGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P19_VaultDustShaft", (0.18, 0.28, 1.72), (1.55, 1.85, 1.75), (0.0, math.radians(-12.0), 0.0), density=0.0048, color=(1.0, 0.88, 0.64), anisotropy=0.70, col=col, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, non_xray, total_frames=tf)
    motes = V4CIN.add_atmospheric_dust_motes(scene, (0.0, 0.25, 1.28), (2.2, 2.8, 1.4), count=88, seed=19, color=(1.0, 0.92, 0.74), emission=0.68, col=col, total_frames=tf)
    for mo in list(motes.get("layers") or ()): SA.keyframe_visibility(mo, non_xray, total_frames=tf)

    kmap = {
        "L_P19_GoldBarTrackKey": 3000.0, "L_P19_BenchTrackWarm": 3000.0, "L_P19_GlockHeroKey": 4200.0,
        "L_P19_HeroSoftKey": 3000.0, "L_P19_VaultDustBeam": 3000.0, "L_P19_BullionRackWarmL": 2900.0,
        "L_P19_BullionRackWarmR": 2900.0, "L_P19_CredenzaBullionWarm": 2900.0, "L_P19_ShelfGoldBounce": 2900.0,
        "L_P19_BulkheadGoldBounce": 3000.0, "L_P19_RackWallGoldBounce": 2900.0, "L_P19_HeroLegFloorFill": 3200.0,
        "L_P19_SecurityRimCool": 6600.0, "L_P19_GlockHeroRim": 6600.0, "L_P19_HeroCoolRim": 6600.0,
        "L_P19_SafeDoorCool": 6600.0, "L_P19_LeftWallSteelWash": 6400.0, "L_P19_VaultWallTealWash": 6400.0,
        "L_P19_DepositBankFill": 6000.0, "L_P19_VaultSoftFill": 6600.0, "L_P19_VaultGrilleGobo": 6600.0, "L_V5_HeroCoolRim": 6600.0,
        "L_P19_XRayGoldBarKey": 3000.0, "L_P19_XRayGoldBarLow": 3000.0, "L_P19_XRayMicroKey": 3200.0, "L_P19_XRayLatticeTop": 3200.0,
        "L_P19_XRayBulletRim": 3000.0, "L_P19_XRaySteelKey": 6400.0, "L_P19_XRaySteelRim": 6400.0,
        "L_P19_XRayViseRim": 6600.0, "L_P19_V5_ClimaxSlugRim": 3200.0, "Light_P19_MuzzleFlash": 2400.0,
        "Light_P19_RewindCyanRim": 3400.0, "L_P19_GlockSpecStrip": 5400.0, "L_P19_BulletGoldKey": 3200.0,
        "L_P19_BulletTopStrip": 5600.0, "L_P19_BulletCoolRim": 6600.0, "V5_EyeCatchlight": 5800.0, "L_P19_CraterGrazingFill": 3000.0,
    }
    for ng in [g for g in list(bpy.data.node_groups) if g.bl_idname == "CompositorNodeTree" and g != getattr(scene, "compositing_node_group", None)]:
        bpy.data.node_groups.remove(ng)
    opt_st = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, col, hero_head_xyz=(0.0, 0.98, 1.56), cool_rim_pos=(-1.05, 1.88, 2.08),
        beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P19_VaultGrilleGobo",),
        xray_window=(b4b0, b5_1), total_frames=tf, mode="cinema", look="AgX - Punchy",
        samples=int(samples), cool_rim_energy=22.0, cool_rim_kelvin=6600.0,
    )
    scene.view_settings.exposure = 0.0
    return {"gobo": gobo.name, "beam": bm_l.name, "shaft": shaft.name, "dust": motes["count"], "optics": opt_st}


def apply_p19_v5_upgrade(
    scene: Any, env: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, samples: int = 36,
) -> dict[str, Any]:
    """Master S3-19 V5 Live-Action Cinema Upgrade: Character, 24K Gold/Stamp/X-Ray, Vault Set, Glock, R3/R4 Polish & Hygiene."""
    tf, b6_0 = int(C.TOTAL_FRAMES), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0])
    col_v4, col_v5 = V4UP._ensure_col(scene, "P19_V4_Upgrade"), V4UP._ensure_col(scene, "P19_V5_Upgrade")
    env_root = env.get("env_root") if isinstance(env, dict) else None
    gun_mount = V4UP._ground_glock_ransom_rest(scene, gun, C)
    bk_props = _load_v4_vault_bk_props(col_v4, bar, env)
    act_st = V4UP._rechoreograph_beat6_hero_panic(scene, hero, C, tf)
    phys_st = V4UP._setup_v4_physics_and_vfx(scene, col_v4, bar, hero, C, tf)
    plumes_fixed = _sanitize_v4_smoke_plumes(tf)
    V4UP._upgrade_boots_steel_xray_and_shimmer((hero.get("parts") or {}).get("boots"), bar, xray)
    micro_st = V4CHAR.add_v4_living_micro_motion(hero["rig"], b6_0, tf, breath_amp=0.58, intensity=0.66, seed=19)
    rom_st = _fix_forearm_twist_and_rom(hero["rig"])
    char_st = _upgrade_character_v5(scene, col_v5, hero, bar, camera, C)
    gold_st = V5SET.upgrade_gold_xray_and_metals_v5(bar, xray, gun, env_root)
    vault_st = V5SET.build_vault_arch_and_props_v5(scene, col_v5, camera, env_root, C)
    gun_v5 = {**gun, "root": gun.get("glock_root"), "casing": gun.get("brass")}
    glock_st = V5KIT.apply_v5_glock_and_bullet_kit(
        scene, col_v5, gun_v5, bullet_cam_windows=[(22, int(C.BEATS["1B_BULLET_FLIGHT_BAR"][1]))],
        muzzle_flash_frames=[(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 5)], total_frames=tf, prefix="P19",
    )
    if (wake := gun.get("rifling_wake") or bpy.data.objects.get("VFX_P19_RiflingWake")) is not None:
        V5KIT._set_vis(wake, [(22, int(C.BEATS["1B_BULLET_FLIGHT_BAR"][1]))], tf, SA)
    shimmer_st = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene)
    vfx_patch = V5SET.patch_ransom_trigger_wire_and_vfx(scene)
    r3_st = R3P.polish_hair_kicker_crater_and_cradle_mats(scene, col_v5, hero, bar, C)
    r4_st = R4P.apply_p19_r4_polish(scene, col_v5, hero, bar, gun, xray, C)
    light_st = _setup_v5_noir_lighting_and_optics(scene, col_v5, gun, bar, C, samples=samples)
    hyg_st = V5KIT.sanitize_v5_pbr_hygiene(scene)
    active_comp = getattr(scene, "compositing_node_group", None)
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != active_comp and ng.users == 0: bpy.data.node_groups.remove(ng)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    scene.frame_set(1); bpy.context.view_layer.update()
    return {
        "gun_mount": gun_mount, "bk_props": bk_props, "acting": act_st, "physics": phys_st, "plumes_fixed": plumes_fixed,
        "micro": micro_st, "rom": rom_st, "character_v5": char_st, "gold_xray_v5": gold_st, "vault_set_v5": vault_st,
        "glock_kit_v5": glock_st, "shimmer": shimmer_st["count"], "vfx_patch": vfx_patch, "r3_polish": r3_st, "r4_polish": r4_st,
        "lighting_v5": light_st, "hygiene_v5": hyg_st,
    }
