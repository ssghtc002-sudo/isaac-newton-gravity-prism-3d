"""p15_v5_upgrade.py — S3-15 Bowling Ball V5 Live-Action Cinema Upgrade Orchestrator (Blender 5.3; <= 260L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p15_r3_polish as R3POL, p15_v4_shaders as V4SH, p15_v4_upgrade as V4UP, p15_v5_shaders as V5SH  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH, studio_v4_character as V4CHAR  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v5_character as V5CHAR  # noqa: E402
import studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402


def _fix_forearm_twist_and_rom(rig: Any, C: Any) -> dict[str, int]:
    """Redistribute forearm pronation onto lowerarm02.L/R (>=65% share, |wrist twist|<=18.5deg, |FE|<=40deg, quat-safe)."""
    _ = C
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"keys_fixed": 0}
    fcs = list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)))
    qmap: dict[str, dict[int, Any]] = {}
    for fc in fcs:
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
            qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed = 0
    for s in ("L", "R"):
        bl, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl not in qmap or bw not in qmap or len(qmap[bl]) < 4 or len(qmap[bw]) < 4: continue
        all_fs = sorted({int(round(kp.co.x)) for bn in (bl, bw) for fc in qmap[bn].values() for kp in fc.keyframe_points})
        pbl, pbw = rig.pose.bones.get(bl), rig.pose.bones.get(bw)
        if pbl is None or pbw is None or not all_fs: continue
        evals: list[tuple[int, Quaternion, Quaternion]] = []
        for fr in all_fs:
            ql = Quaternion([float(qmap[bl][i].evaluate(float(fr))) for i in range(4)]).normalized()
            qw = Quaternion([float(qmap[bw][i].evaluate(float(fr))) for i in range(4)]).normalized()
            el, ew = ql.to_euler("YXZ"), qw.to_euler("YXZ")
            tw_tot = math.degrees(el.y) + math.degrees(ew.y)
            tw_w = math.copysign(min(18.5, abs(tw_tot) * 0.32), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
            tw_l = max(-84.0, min(84.0, tw_tot - tw_w))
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
            pbl.rotation_mode, pbl.rotation_quaternion = "QUATERNION", ql_n; pbl.keyframe_insert("rotation_quaternion", frame=fr)
            pbw.rotation_mode, pbw.rotation_quaternion = "QUATERNION", qw_n; pbw.keyframe_insert("rotation_quaternion", frame=fr)
            fixed += 1
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(174, 702, 1188))
    return {"keys_fixed": fixed}


def _feather_muzzle_fire_mats() -> int:
    """Post-patch V5 Glock/M4 muzzle fire mats: steeper Fresnel ^2.3/^2.6 + smooth radial/axial tip fade (zero stiff cone/almond edge!)."""
    cnt = 0
    for mnm, is_out, r0, r1 in (
        ("Mat_P15_GlockMuzzleCore", False, 0.055, 0.165), ("Mat_P15_GlockMuzzleOuter", True, 0.065, 0.195),
        ("Mat_P15_RifleMuzzleCore", False, 0.075, 0.215), ("Mat_P15_RifleMuzzleOuter", True, 0.085, 0.245),
    ):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes: continue
        nt = mat.node_tree; sc_cut, max_a, pwr = (0.50, 0.56, 2.6) if is_out else (0.45, 0.78, 2.3)
        tc = next((x for x in nt.nodes if x.type == "TEX_COORD"), None)
        for nd in nt.nodes:
            if nd.type == "MATH" and nd.operation == "POWER" and not nd.inputs[1].is_linked: nd.inputs[1].default_value = pwr
            elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 1.0) < 1e-4: nd.inputs["From Min"].default_value = sc_cut
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and 0.5 <= float(nd.inputs[1].default_value) <= 0.95: nd.inputs[1].default_value = max_a
        mx_s = next((x for x in nt.nodes if x.type == "MIX_SHADER" and x.inputs[2].is_linked and x.inputs[2].links[0].from_node.type == "EMISSION"), None)
        if tc is not None and mx_s is not None and mx_s.inputs["Fac"].is_linked and nt.nodes.get("P15_FlashRadFade") is None:
            src_f = mx_s.inputs["Fac"].links[0].from_socket; vl = nt.nodes.new("ShaderNodeVectorMath"); vl.name, vl.operation = "P15_FlashRadFade", "LENGTH"
            mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.interpolation_type, mr_r.clamp = "SMOOTHSTEP", True
            mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = r0, r1, 1.0, 0.0
            ml_f = nt.nodes.new("ShaderNodeMath"); ml_f.operation, ml_f.use_clamp = "MULTIPLY", True
            nt.links.new(tc.outputs["Object"], vl.inputs[0]); nt.links.new(vl.outputs["Value"], mr_r.inputs["Value"])
            V5SH.cl(nt, mx_s.inputs["Fac"]); nt.links.new(src_f, ml_f.inputs[0]); nt.links.new(mr_r.outputs["Result"], ml_f.inputs[1]); nt.links.new(ml_f.outputs["Value"], mx_s.inputs["Fac"])
        cnt += 1
    return cnt


def _upgrade_weapons_and_metals_v5(scene: Any, v5_col: Any, weapons: dict[str, Any], C: Any) -> dict[str, Any]:
    """V5 Glock/M4/9mm/5.56mm F0/F82+Gabor+Tangent PBR, feathered muzzle fire, MachCone lock & 0.16W satin-brass BulletRearBase."""
    tf, f_rf = int(C.TOTAL_FRAMES), int(C.EV["rifle_fire"])
    gun_info = {"gun_meshes": weapons.get("glock_meshes"), "root": weapons.get("glock_root"), "casing": weapons.get("brass9"), "bullet": weapons.get("bullet9"), "bullet_tracker": weapons.get("bullet9_tracker")}
    kit_res = V5KIT.apply_v5_glock_and_bullet_kit(scene, v5_col, gun_info, bullet_cam_windows=[(20, 76)], muzzle_flash_frames=[(2, 6), (f_rf, f_rf + 5)], total_frames=tf, prefix="P15")
    ff_cnt = _feather_muzzle_fire_mats()
    if (mc := bpy.data.objects.get("VFX_P15_MachCone")) is not None:
        V5KIT._set_vis(mc, [(730, 912)], tf, SA)
        if mc.data and mc.data.materials and mc.data.materials[0].node_tree and (mp := mc.data.materials[0].node_tree.nodes.get("V5_MachScroll")) is not None:
            V5KIT._clear_fc(mc.data.materials[0].node_tree, (f'nodes["{mp.name}"].inputs[1].default_value',), SA)
            for fr, ly in ((730, 0.0), (912, -5.6)): mp.inputs["Location"].default_value = (0.0, ly, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(mc.data.materials[0].node_tree, "LINEAR")
    if (b5r := bpy.data.objects.get("L_P15_B556RearBase")) is not None and b5r.data:
        V5KIT._set_attrs(b5r.data, shape="SQUARE", size=0.22, energy=0.16, use_temperature=True, temperature=3400.0, color=(1.0, 0.62, 0.30), spread=math.radians(80.0), diffuse_factor=0.20)
        V5KIT._set_vis(b5r, [(730, 912)], tf, SA)
    if (m_mp := bpy.data.materials.get("Mat_P15_M4Polymer")) is not None: V5HS._upgrade_glock_polymer_v5(m_mp)
    metal_specs = (
        ("Mat_P15_M4Gunmetal", "dlc_gunmetal", "UV_MAP", "Y", 0.0009, 0.14, (0.24, 0.38), 0.48, None, None),
        ("Mat_P15_M4Barrel", "dlc_gunmetal", "RADIAL", "Y", 0.0007, 0.10, (0.20, 0.34), 0.55, (0.036, 0.040, 0.048), None),
        ("Mat_P15_Brass556", "brass", "RADIAL", "Y", 0.0005, 0.05, (0.15, 0.27), 0.50, None, None),
        ("Mat_P15_BulletCopper", "copper", "RADIAL", "Y", 0.0004, 0.08, (0.10, 0.22), 0.54, None, None),
        ("Mat_P15_556_BulletCopper", "copper", "RADIAL", "Y", 0.0004, 0.08, (0.10, 0.22), 0.54, None, None),
        ("Mat_P15_XRay_9mmMushroom", "copper", "RADIAL", "Y", 0.0004, 0.08, (0.12, 0.24), 0.50, None, None),
        ("Mat_P15_BulletGroove", "brass", "RADIAL", "Y", 0.0003, 0.0, (0.26, 0.40), 0.44, (0.32, 0.17, 0.05), (0.68, 0.52, 0.28)),
        ("Mat_P15_556_BulletGroove", "brass", "RADIAL", "Y", 0.0003, 0.0, (0.26, 0.40), 0.44, (0.32, 0.17, 0.05), (0.68, 0.52, 0.28)),
        ("Mat_P15_BulletLeadBase", "steel", "RADIAL", "Y", 0.0004, 0.0, (0.34, 0.48), 0.35, (0.14, 0.145, 0.155), (0.48, 0.50, 0.54)),
        ("Mat_P15_556_BulletLeadBase", "steel", "RADIAL", "Y", 0.0004, 0.0, (0.34, 0.48), 0.35, (0.14, 0.145, 0.155), (0.48, 0.50, 0.54)),
        ("Mat_P15_CradleSteel", "dlc_gunmetal", "RADIAL", "Z", 0.0010, 0.10, (0.24, 0.36), 0.46, None, None),
        ("Mat_P15_RifleRest_AnodBlk", "dlc_gunmetal", "RADIAL", "Z", 0.0010, 0.08, (0.26, 0.38), 0.44, None, None),
        ("Mat_P15_RifleRest_DarkShaft", "dlc_gunmetal", "RADIAL", "Z", 0.0008, 0.08, (0.24, 0.36), 0.48, None, None),
        ("Mat_P15_GlockRest_BlkSteel", "dlc_gunmetal", "RADIAL", "Z", 0.0010, 0.08, (0.24, 0.36), 0.44, None, None),
        ("Mat_P15_GlockRest_Stainless", "steel", "RADIAL", "Z", 0.0008, 0.04, (0.14, 0.26), 0.50, None, None),
        ("Mat_P15_XRay_TitaniumBezel", "steel", "RADIAL", "X", 0.0006, 0.06, (0.16, 0.28), 0.55, (0.24, 0.26, 0.29), None),
        ("Mat_P15_BrushedChrome", "chrome", "RADIAL", "Z", 0.0010, 0.04, (0.08, 0.18), 0.54, None, None),
        ("Mat_P15_RetroBrass", "brass", "RADIAL", "Z", 0.0010, 0.04, (0.16, 0.28), 0.46, None, None),
        ("Mat_Goyal_Antique_Brass", "brass", "RADIAL", "Z", 0.0006, 0.04, (0.16, 0.28), 0.44, None, None),
        ("Mat_P15_AlleySteel", "steel", "UV_MAP", "Z", 0.0014, 0.0, (0.24, 0.38), 0.44, (0.18, 0.20, 0.24), None),
        ("Mat_P15_PendantShade", "dlc_gunmetal", "RADIAL", "Z", 0.0012, 0.22, (0.18, 0.30), 0.48, (0.040, 0.045, 0.058), None),
    )
    up_n = 0
    for mnm, pr, tm, ax, br, oil, rng, an, f0, f82 in metal_specs:
        if (m := bpy.data.materials.get(mnm)) is not None:
            V5HS.upgrade_metal_pbr_v5(m, pr, tm, ax, bevel_r=br, oil_coat=oil, r_range=rng, aniso=an, f0_override=f0, f82_override=f82); up_n += 1
    if (m_br := bpy.data.materials.get("Mat_P15_BallReturnNavy")) is not None and m_br.use_nodes and (bs := next((x for x in m_br.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        V5SH.set_in(bs, Metallic=0.0, Roughness=0.16, **{"Base Color": (0.018, 0.044, 0.125, 1.0), "Coat Weight": 1.0, "Coat Roughness": 0.04, "Coat IOR": 1.54, "Thin Film Thickness": 340.0, "Thin Film IOR": 1.52})
    return {**kit_res, "v5_metals": up_n, "flash_feathered": ff_cnt}


def _upgrade_character_v5(scene: Any, hero: dict[str, Any], vis_wins: list[tuple[int, int]], C: Any) -> dict[str, Any]:
    """V5 character master (rugged_chestnut_3day + flush collar bowling_shirt UV burgundy-charcoal, zero ao.Color, synced vis)."""
    rig, parts = hero.get("rig"), dict(hero.get("parts") or {})
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree and any(t in m.name.lower() for t in ("hair", "brow", "lash", "stubble")):
            [m.node_tree.nodes.remove(x) for x in list(m.node_tree.nodes) if x.name.startswith(("P15_Hair", "P15_Strand"))]
    objs = [o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"]
    hero_flat = {k: v for k, v in {**parts, **hero}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys(objs))
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="alley_bowling", wet_tzone=0.10, eye_target_obj=scene.camera)
    if (shirt := parts.get("shirt")) is not None and shirt.type == "MESH" and shirt.data and len(shirt.data.materials):
        me = shirt.data; att = me.attributes.get("v4_collar_mask") or me.attributes.new("v4_collar_mask", "FLOAT", "POINT")
        co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if not shirt.get("_v5_p15_clear"):
            w_nk = V5CHAR._ss_np(1.425, 1.465, co[:, 2]) * (1.0 - V5CHAR._ss_np(0.095, 0.130, np.abs(co[:, 0]))) * V5CHAR._ss_np(-0.025, 0.012, co[:, 1])
            dx_n, dy_n = co[:, 0], co[:, 1] + 0.008; rn = np.maximum(np.hypot(dx_n, dy_n), np.float32(1e-5))
            co[:, 0] += (dx_n / rn) * (np.float32(0.0030) * w_nk); co[:, 1] += (dy_n / rn) * (np.float32(0.0030) * w_nk)
            for s_c, sgn_c in (("L", 1.0), ("R", -1.0)):
                b_lo, b_wr = (rig.data.bones.get(f"lowerarm02.{s_c}"), rig.data.bones.get(f"wrist.{s_c}")) if rig else (None, None)
                if b_lo and b_wr:
                    p0, p1 = np.array(b_lo.head_local, np.float32), np.array(b_wr.head_local, np.float32)
                    ax_v = (p1 - p0) / max(1e-6, float(np.linalg.norm(p1 - p0))); d_a = co - p0; t_a = d_a @ ax_v
                    mc_m = ((co[:, 0] * sgn_c) > 0.405) & (t_a > 0.065)
                    if np.any(mc_m):
                        rv = d_a[mc_m] - t_a[mc_m, None] * ax_v; rr = np.maximum(np.linalg.norm(rv, axis=1, keepdims=True), np.float32(1e-5))
                        co[mc_m] += (rv / rr) * (np.float32(0.0028) * V5CHAR._ss_np(0.065, 0.110, t_a[mc_m]))[:, None]
            me.vertices.foreach_set("co", co.reshape(-1)); shirt["_v5_p15_clear"] = True
        for smod in shirt.modifiers:
            if smod.type == "SOLIDIFY": smod.offset, smod.thickness = 0.0, 0.0014
        tz, tx = np.clip((co[:, 2] - 1.428) / 0.022, 0.0, 1.0), np.clip((np.abs(co[:, 0]) - 0.105) / 0.027, 0.0, 1.0)
        att.data.foreach_set("value", ((tz * tz * (3.0 - 2.0 * tz)) * (1.0 - tx * tx * (3.0 - 2.0 * tx))).astype(np.float32)); me.update()
        nt = me.materials[0].node_tree
        for nd in list(nt.nodes):
            if nd.name in ("V3_CreviceAO", "V3_CreviceAOMix") and nd.type == "MIX" and nd.inputs[6].is_linked:
                src = nd.inputs[6].links[0].from_socket
                for lk in list(nd.outputs[2].links): dst = lk.to_socket; nt.links.remove(lk); nt.links.new(src, dst)
                nt.nodes.remove(nd)
            elif nd.name == "V3_CreviceAO": nt.nodes.remove(nd)
        for nd in nt.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                if (es := nd.inputs.get("Emission Strength")) is not None: V5SH.cl(nt, es); es.default_value = 0.0
                if nd.inputs["Base Color"].is_linked and nt.nodes.get("V5_BowlCollarMix") is None:
                    at = nt.nodes.new("ShaderNodeAttribute"); at.name, at.attribute_name = "V5_BowlCollarAttr", "v4_collar_mask"
                    src = nd.inputs["Base Color"].links[0].from_socket; V5SH.cl(nt, nd.inputs["Base Color"])
                    burg = V5SH.mc(nt, 0.65, src, (0.048, 0.012, 0.018, 1.0), "MIX")
                    mx = nt.nodes.new("ShaderNodeMix"); mx.name, mx.data_type, mx.clamp_factor = "V5_BowlCollarMix", "RGBA", True
                    nt.links.new(at.outputs["Fac"], mx.inputs[0]); nt.links.new(burg, mx.inputs[6]); mx.inputs[7].default_value = (0.010, 0.011, 0.015, 1.0)
                    nt.links.new(mx.outputs[2], nd.inputs["Base Color"])
    if (rm := bpy.data.materials.get("Mat_P15_CollarRim_Dark")) is not None and rm.use_nodes and (rb := next((x for x in rm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        V5SH.set_in(rb, **{"Base Color": (0.008, 0.009, 0.012, 1.0), "Roughness": 0.96, "Specular IOR Level": 0.02, "Sheen Weight": 0.0, "Coat Weight": 0.0, "Emission Strength": 0.0})
    V4UP._hide_perm(parts.get("pockets"))
    tf = int(C.TOTAL_FRAMES)
    for ob in [parts.get("undershirt"), parts.get("babyhair"), parts.get("stubble"), *(o for o in (rig.children_recursive if rig else ()) if "tearmeniscus" in o.name.lower() or "tear_meniscus" in o.name.lower())]:
        if ob is not None: SA.keyframe_visibility(ob, vis_wins, total_frames=tf)
    return char_st


def _add_alley_arch_and_bokeh(scene: Any, v5_col: Any, camera: Any, C: Any) -> dict[str, Any]:
    """Add beveled grounded approach seating bench (matte vinyl), side-wall EMT conduit & architectural shell bevels."""
    _ = (scene, camera, C)
    m_st = bpy.data.materials.get("Mat_P15_AlleySteel") or ARCH._new_pbr("Mat_V5_AlleyConduit", (0.28, 0.30, 0.34, 1.0), 0.30, 1.0)
    m_up = ARCH._new_pbr("Mat_V5_BenchVinyl", (0.14, 0.022, 0.032, 1.0), rough=0.68, coat=0.04, diff_r=0.72)
    m_wd = bpy.data.materials.get("Mat_P15_DarkDeckWood") or ARCH._new_pbr("Mat_V5_BenchWood", (0.18, 0.11, 0.06, 1.0), 0.45, 0.0, 0.25, 0.55)
    bm_b = bmesh.new()
    ARCH._add_box(bm_b, (-2.04, 0.85, 0.415), (0.46, 1.32, 0.055)); ARCH._add_box(bm_b, (-2.24, 0.85, 0.64), (0.055, 1.32, 0.44))
    for ly in (0.32, 1.38):
        for lx in (-2.20, -1.88): ARCH._add_box(bm_b, (lx, ly, 0.195), (0.042, 0.042, 0.39))
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.005, segments=2, affect="EDGES", clamp_overlap=True)
    for f in list(bm_b.faces): f.material_index, f.smooth = (1 if f.calc_center_median().z > 0.38 else 0), True
    me_b = bpy.data.meshes.new("Mesh_V5_AlleyBench"); me_b.materials.append(m_wd); me_b.materials.append(m_up)
    bm_b.normal_update(); bm_b.to_mesh(me_b); bm_b.free()
    bench = bpy.data.objects.new("Env_V5_AlleyBench_L", me_b); v5_col.objects.link(bench)
    bm_c = bmesh.new()
    for sx in (-2.365, 2.365):
        ARCH._add_box(bm_c, (sx, 2.80, 1.54), (0.022, 11.4, 0.022))
        for yp in (-0.8, 1.8, 4.4, 7.0): ARCH._add_box(bm_c, (sx, yp, 1.54), (0.030, 0.042, 0.036))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    conduit = ARCH._bm_obj("Env_V5_AlleyEMTConduit", bm_c, m_st, v5_col)
    bevel_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Env_P15_Gutter", "Env_P15_Wall", "Env_P15_Pilaster", "Env_P15_CeilBaffle", "Env_P15_Deck", "Env_P15_Kickback", "Env_P15_MaskingUnit", "Env_V5_")) or "ballreturn" in o.name.lower() or "machine" in o.name.lower())]
    bev_n = ARCH.apply_shell_bevel_normal(bevel_objs, radius=0.003, samples=4)
    return {"bench": bench.name, "conduit": conduit.name, "shell_bevels": bev_n, "fg_bokeh": None}


def apply_p15_v5_upgrade(
    scene: Any, env: dict[str, Any], weapons: dict[str, Any], props: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, samples: int = 36, bokeh_points: Any = None,
) -> dict[str, Any]:
    """Master S3-15 V5 Live-Action Cinema Upgrade: Scoreboards, Pearl Urethane, Oiled Lane, Character, Metals, Gobo & AgX Lock."""
    tf = int(C.TOTAL_FRAMES)
    v4_col = bpy.data.collections.get("P15_V4_Upgrade") or bpy.data.collections.new("P15_V4_Upgrade")
    v5_col = bpy.data.collections.get("P15_V5_Upgrade") or bpy.data.collections.new("P15_V5_Upgrade")
    for c in (v4_col, v5_col):
        if c.name not in scene.collection.children: scene.collection.children.link(c)

    w_res = V4UP._ground_weapons(scene, weapons, C, v4_col)
    p_res = V4UP._upgrade_scoreboard_and_alley_props(env, props, C, v4_col)
    ph_res = V4UP._setup_v4_physics_and_vfx(scene, props, p_res["pin_mesh"], C, v4_col)
    rig, body, parts = hero.get("rig"), hero.get("body"), dict(hero.get("parts") or {})
    base_pos = tuple((hero.get("pose_info") or {}).get("base_pos") or (0.0, 1.19, -0.08))
    vis_wins = list((hero.get("pose_info") or {}).get("visible_windows") or [(77, 174), (649, 702), (1045, 1188), (int(C.BEATS.get("6C_DEADPAN_PAYOFF", C.BEATS["6B_SHOCK_HEADSHOT"])[0]), tf)])
    V4UP._retract_tongue(parts.get("tongue"))
    celeb_keys = V4UP._upgrade_beat6c_celebration(rig, body, base_pos, C) if (rig and body and "6C_DEADPAN_PAYOFF" in C.BEATS) else 0
    if rig is not None:
        for idx, (w0, w1) in enumerate(vis_wins): V4CHAR.add_v4_living_micro_motion(rig, w0, w1, breath_amp=0.80, intensity=0.85, seed=15 + idx * 7)
        SA.set_fcurve_interp(rig, "CONSTANT", frames=(174, 702, 1188))
    if body is not None and "6C_DEADPAN_PAYOFF" in C.BEATS: V4UP._lock_finale_blink_zero(body, tf)
    rom_res = _fix_forearm_twist_and_rom(rig, C)

    scene["_v5_comp_locked"] = True
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="neon_alley", samples=max(1, int(samples)), hero_pos=(0.0, 1.08, 1.42), rim_offset=(-1.32, 1.15, 0.86), acc_offset=(1.32, 1.08, 0.72), rim_scale=0.72, acc_scale=0.82, bokeh_points=bokeh_points)
    for lk in ("rim", "accent"):
        if (cin.get("v3") or {}).get(lk) is not None: cin["v3"][lk].visible_camera = False

    char_res = _upgrade_character_v5(scene, hero, vis_wins, C)
    sb_res = V5SH.upgrade_scoreboards_v5(C)
    prop_res = V5SH.upgrade_ball_lane_pins_and_core(env, xray, C)
    wep_res = _upgrade_weapons_and_metals_v5(scene, v5_col, weapons, C)
    arch_res = _add_alley_arch_and_bokeh(scene, v5_col, camera, C)
    V4SH.disable_overhead_glare_lights()
    non_xray, mote_wins = [(1, 401), (557, 913), (1045, tf)], [(77, 401), (1045, 1368)]
    gobo = ARCH.add_spot_gobo_light(v5_col, "L_P15_AlleyLouverGobo", loc=(-2.22, 1.85, 2.75), target=(0.85, 4.65, 0.35), energy=95.0, kelvin=6800.0, pattern="blinds", soft_size=0.04, spot_size_deg=78.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False; SA.keyframe_visibility(gobo, non_xray, total_frames=tf)
    ld_bm = bpy.data.lights.new("L_P15_AlleyDustBeam_Data", type="SPOT")
    V5KIT._set_attrs(ld_bm, energy=145.0, spot_size=math.radians(56.0), spot_blend=0.85, shadow_soft_size=0.14, use_temperature=True, temperature=3100.0, color=(1.0, 1.0, 1.0))
    bm_l = bpy.data.objects.new("L_P15_AlleyDustBeam", ld_bm); bm_l.location = Vector((0.0, 5.10, 3.18))
    bm_l.rotation_euler = (Vector((0.0, 6.20, 0.15)) - bm_l.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    bm_l.visible_camera = bm_l.visible_glossy = False; v5_col.objects.link(bm_l); SA.keyframe_visibility(bm_l, non_xray, total_frames=tf)
    beam_names = ("L_P15_AlleyLouverGobo", "L_P15_AlleyDustBeam")
    for snm, sloc, ssc, srot, sden, scol in (("V5_AlleyDustShaft_Lane", (0.0, 3.25, 2.15), (2.2, 2.2, 1.8), (0.0, 0.14, 0.0), 0.0042, (0.58, 0.86, 1.0)), ("V5_AlleyDustShaft_PinDeck", (0.0, 7.55, 1.45), (2.2, 2.0, 2.1), (0.0, -0.10, 0.0), 0.0048, (1.0, 0.72, 0.56))):
        sh = V4CIN.add_bounded_light_shaft_volume(scene, snm, location=sloc, scale=ssc, rotation=srot, density=sden, color=scol, anisotropy=0.68, col=v5_col, beam_light_names=beam_names)
        SA.keyframe_visibility(sh, non_xray, total_frames=tf)
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 4.60, 1.85), bounds=(2.0, 4.0, 1.1), count=65, seed=15, color=(1.0, 0.90, 0.82), emission=0.22, col=v5_col, total_frames=tf)
    for mo in list(motes.get("layers", ())): SA.keyframe_visibility(mo, mote_wins, total_frames=tf)
    kmap = {
        "L_P15_PinDeckSpot": 3100.0, "L_P15_LaneChase1": 3000.0, "L_P15_LaneChase2": 3100.0, "L_P15_LaneChase3": 3200.0,
        "L_P15_MaskingWash": 3000.0, "L_P15_WallWashFront": 2900.0, "L_P15_WallWashMid": 2900.0, "L_P15_WallWashRight": 2900.0,
        "L_P15_CeilTrackFill": 3000.0, "L_P15_HeroKey3800K": 3200.0, "L_P15_BallKey": 3100.0, "L_P15_WeaponKey3800K": 3000.0,
        "Light_P15_WeaponKey": 3000.0, "L_P15_M4Key": 3200.0, "Light_P15_M4KeySpot": 3200.0, "L_P15_XRayKey": 3400.0,
        "L_P15_AlleyDustBeam": 3100.0, "Light_P15_GlockMuzzleFlash": 2400.0, "Light_P15_RifleMuzzleFlash": 2400.0,
        "L_P15_HeroWrapFill": 3000.0, "L_P15_BulletGoldKey": 3200.0, "L_P15_B556GoldKey": 3200.0, "L_P15_B556UnderWarm": 3000.0,
        "V3_CinemaWarmAccent": 2900.0, "L_P15_HeroRim": 6800.0, "L_P15_HeroLeftShoulderRim": 6800.0, "L_P15_WeaponRim": 6800.0,
        "Light_P15_WeaponRim": 6800.0, "L_P15_M4TopBevelRim": 6800.0, "Light_P15_M4CoolRimSpot": 6800.0, "L_P15_PinDeckRim": 6800.0,
        "L_P15_MacroFill": 6800.0, "L_P15_XRayRim": 6800.0, "L_P15_BulletCoolRim": 6800.0, "L_P15_B556CoolRim": 6800.0,
        "L_P15_AlleyLouverGobo": 6800.0, "V3_CinemaCoolRim": 6800.0, "V5_EyeCatchlight": 5800.0,
    }
    for ng in [g for g in list(bpy.data.node_groups) if g.bl_idname == "CompositorNodeTree" and g != getattr(scene, "compositing_node_group", None)]:
        bpy.data.node_groups.remove(ng)
    opt_res = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, v5_col, hero_head_xyz=C.HERO_HEAD_CENTER, cool_rim_pos=(1.18, 1.88, 1.92),
        beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P15_AlleyLouverGobo",),
        xray_window=(402, 556), total_frames=tf, mode="cinema", look="AgX - Punchy", samples=samples,
        cool_rim_energy=16.0, cool_rim_kelvin=7400.0,
    )
    # Fix root cause of white glossy box on bowling ball: populate LL_V5_HeroCoolRim (empty at f=1!) & kill glossy on frontal/cool AREA lights!
    hero_rim_objs = [o for o in [body, parts.get("hair"), parts.get("babyhair"), parts.get("brows"), parts.get("stubble"), parts.get("shirt"), parts.get("scalp_cap")] if o is not None]
    ll_hero = V5KIT._reset_ll_col(bpy, "LL_V5_HeroCoolRim", hero_rim_objs)
    for lnm in ("L_V5_HeroCoolRim", "L_P15_HeroRim", "L_P15_HeroMagentaRim", "L_P15_HeroLeftShoulderRim"):
        if (lo := bpy.data.objects.get(lnm)) is not None and hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_hero
    for lnm in ("L_V5_HeroCoolRim", "L_P15_BallKey", "L_P15_MacroFill", "L_P15_HeroKey3800K", "L_P15_HeroWrapFill", "V3_CinemaCoolRim", "V3_CinemaWarmAccent"):
        if (lo := bpy.data.objects.get(lnm)) is not None: lo.visible_glossy = False
    r3_res = R3POL.apply_p15_r3_hero_polish(scene, hero, v5_col, vis_wins, C)
    hyg_res = V5KIT.sanitize_v5_pbr_hygiene(scene)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"weapons_v4": w_res, "physics": ph_res, "celeb_keys": celeb_keys, "rom": rom_res, "character_v5": char_res, "r3_polish": r3_res, "scoreboards": sb_res, "props_v5": prop_res, "weapons_v5": wep_res, "arch_v5": arch_res, "optics_v5": opt_res, "hygiene_v5": hyg_res}
