"""p12_v6_upgrade.py — S3-12 V6R2 Cinema Polish: Low-Opacity Linen X-Ray, Matte Tufts, Dark-Edged Feathers, f/22 Bullet-Cam & Shock Headshot (<= 340L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, studio_animation as SA  # noqa: E402
from studio_v6_cinema import (_hide_permanently, audit_v6_scene, build_shocking_headshot_twist, enforce_bulletcam_target_visibility, kill_circular_xray_lens, make_full_shell_xray_material, purge_all_blue_effects)  # noqa: E402

_EXTRA_LENS_KEYS = ("xray_backdrop", "xray_cottonfacade", "xray_battingclouds", "xray_fiberweb", "xray_cottonlayers", "xrayfacadekey", "xraychamberfill")
_HIDE_EXACT = ("V4_P12_SpentBullet_000", "L_P12_SpentBulletRim", "V4_P12_MoonlightShaft", "Light_P12_RewindShimmerFill")
_HIDE_PREFIXES = ("VFX_P12_RewindShimmer_", "VFX_P12_RewindRibbon_", "Prop_P12_SettledFeather_")

def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0

def _clear_fcurves(id_data: Any, paths: tuple[str, ...] | None = None, f_min: float | None = None, f_max: float | None = None) -> None:
    ad = getattr(id_data, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
        if paths is not None and fc.data_path not in paths: continue
        for kp in reversed(list(fc.keyframe_points)):
            if (f_min is None or kp.co.x >= float(f_min) - 0.1) and (f_max is None or kp.co.x <= float(f_max) + 0.1): fc.keyframe_points.remove(kp)
        fc.update()

def _rekey_vis(ob: Any, wins: list[tuple[int, int]], tf: int) -> None:
    _clear_fcurves(ob, ("hide_render", "hide_viewport"))
    if wins: SA.keyframe_visibility(ob, wins, total_frames=tf)
    else: ob.hide_render = ob.hide_viewport = True

def _rekey_energy(name: str, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT", const_frames: tuple[int, ...] = ()) -> bool:
    if (lo := bpy.data.objects.get(name)) is None or lo.type != "LIGHT" or not lo.data: return False
    ld = lo.data; _clear_fcurves(ld, ("energy",))
    for fr, en in keys: ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, interp, data_paths=("energy",))
    if const_frames: SA.set_fcurve_interp(ld, "CONSTANT", frames=const_frames, data_paths=("energy",))
    ld.energy = float(keys[0][1]); return True

def _kill_lens_and_blue_vfx(scene: Any, C: Any) -> dict[str, Any]:
    """Kill circular X-ray lens, purge ALL blue VFX & dim bedroom key/fill lights 0.35x on f702..928 ONLY."""
    tf, (b4b0, b4b1), x0, x1 = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_SNOWBALL"], int(C.EV.get("xray_start", 702)), int(C.EV.get("xray_end", 928))
    killed_lens, blue_st, extra_hidden, warmed_lights = kill_circular_xray_lens(scene, extra_keys=_EXTRA_LENS_KEYS), purge_all_blue_effects(scene), 0, 0
    for ob in list(bpy.data.objects):
        if ob.name in _HIDE_EXACT or ob.name.startswith(_HIDE_PREFIXES): _hide_permanently(ob); extra_hidden += 1
    for ob in bpy.data.objects:
        if ob.type != "LIGHT" or not ob.data or "eyecatchlight" in ob.name.lower(): continue
        ld, nm = ob.data, ob.name.lower()
        if getattr(ld, "use_temperature", False) and float(ld.temperature) > 4600.0:
            ld.temperature, ld.color = (3400.0 if "bullet" in nm else 4300.0), (1.0, 1.0, 1.0); warmed_lights += 1
        elif not getattr(ld, "use_temperature", False) and ld.color[2] > ld.color[0] * 1.08:
            ld.color = (1.0, 0.94, 0.86); warmed_lights += 1
    # Dim bedroom key/fill lights to 0.35x during f702..928 ONLY (keyframed back to normal at f700 & f930!)
    cf = (78, 618, b4b0 - 1, b4b1)
    _rekey_energy("L_P12_LampPractical", ((1, 10.5), (78, 10.5), (79, 5.8), (618, 5.8), (619, 10.5), (b4b0 - 1, 10.5), (b4b0, 3.2), (x0 - 2, 3.2), (x0, 1.12), (x1, 1.12), (x1 + 2, 3.2), (b4b1, 3.2), (b4b1 + 1, 10.5), (1115, 10.5), (1140, 7.2), (tf, 7.2)), "LINEAR", cf)
    _rekey_energy("L_P12_WarmKey", ((1, 8.5), (78, 8.5), (79, 3.8), (618, 3.8), (619, 8.5), (b4b0 - 1, 8.5), (b4b0, 2.4), (x0 - 2, 2.4), (x0, 0.84), (x1, 0.84), (x1 + 2, 2.4), (b4b1, 2.4), (b4b1 + 1, 8.5), (1115, 8.5), (1140, 5.4), (tf, 5.4)), "LINEAR", cf)
    for lnm, e0, e4b in (("L_P12_MoonRim", 18.0, 3.0), ("L_P12_WarmFill", 5.5, 0.66), ("L_P12_HairRim", 7.5, 0.90), ("L_P12_ShooterMoonRim", 8.0, 0.96), ("L_P12_HallDim", 6.0, 0.72)):
        _rekey_energy(lnm, ((1, e0), (b4b0 - 1, e0), (b4b0, e4b), (x0 - 2, e4b), (x0, round(e4b * 0.35, 3)), (x1, round(e4b * 0.35, 3)), (x1 + 2, e4b), (b4b1, e4b), (b4b1 + 1, e0), (tf, e0)), "LINEAR", (b4b0 - 1, b4b1))
    for lnm, e0 in (("L_P12_VenetianGobo", 38.0), ("L_P12_HeroCoolRim", 16.0), ("L_P12_CoolBedBounce", 11.0)):
        _rekey_energy(lnm, ((1, e0), (b4b0 - 1, e0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, e0), (tf, e0)))
    for mnm, c6, c7 in (("Mat_P12_GunsmokeRibbon", (0.24, 0.23, 0.22, 1.0), (0.42, 0.40, 0.38, 1.0)), ("Mat_P12_MoonIndigoSky", None, (0.048, 0.045, 0.040, 1.0))):
        if (m := bpy.data.materials.get(mnm)) and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "VALTORGB":
                    for el in nd.color_ramp.elements: el.color = (0.012, 0.012, 0.013, 1.0)
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                    if c6 is not None and not nd.inputs[6].is_linked: nd.inputs[6].default_value = c6
                    if c7 is not None and not nd.inputs[7].is_linked: nd.inputs[7].default_value = c7
    for mnm, rgba in (("Mat_V4_DustMotes_12", (1.0, 0.92, 0.80, 1.0)), ("Mat_P12_SheerCurtain", (0.36, 0.34, 0.31, 1.0))):
        if (m := bpy.data.materials.get(mnm)) and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type in ("BSDF_PRINCIPLED", "EMISSION", "BSDF_TRANSLUCENT") and (sk := nd.inputs.get("Base Color") or nd.inputs.get("Color")) and not sk.is_linked: sk.default_value = rgba
    if scene.world and scene.world.use_nodes and scene.world.node_tree:
        for nd in scene.world.node_tree.nodes:
            if nd.type == "BACKGROUND" and not nd.inputs["Color"].is_linked and nd.inputs["Color"].default_value[2] > nd.inputs["Color"].default_value[0] * 1.2:
                nd.inputs["Color"].default_value = (0.014, 0.013, 0.012, 1.0)
    return {"killed_lens": len(killed_lens), "blue_purge": blue_st, "extra_hidden": extra_hidden, "warmed_lights": warmed_lights}

def _splice_full_shell_xray(mat: Any, tint_rgb: tuple[float, float, float], edge_a: float, core_a: float) -> bool:
    """Switch material cleanly between opaque solid (XRayCut=0) & low-opacity warm-linen X-ray outline (XRayCut=1)."""
    if not mat or not mat.use_nodes or not mat.node_tree: return False
    nt = mat.node_tree; bsdf, out, v_x = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None), next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"), None), nt.nodes.get("XRayCut")
    if bsdf is None or out is None or v_x is None: return False
    n = nt.nodes.new; lw, mp, geo, lp = (n(t) for t in ("ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeNewGeometry", "ShaderNodeLightPath"))
    lw.inputs["Blend"].default_value, mp.clamp, mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = 0.22, True, float(core_a), float(edge_a)
    m_bf, m_inv, m_mul = (n("ShaderNodeMath") for _ in range(3))
    m_bf.operation, m_bf.inputs[1].default_value = "MULTIPLY", 0.85; m_inv.operation, m_inv.inputs[0].default_value, m_inv.use_clamp = "SUBTRACT", 1.0, True; m_mul.operation, m_mul.use_clamp = "MULTIPLY", True
    bs_x, tr = n("ShaderNodeBsdfPrincipled"), n("ShaderNodeBsdfTransparent")
    bs_x.inputs["Base Color"].default_value, bs_x.inputs["Roughness"].default_value = (*tint_rgb, 1.0), 0.62
    for k, v in (("Specular IOR Level", 0.14), ("Sheen Weight", 0.20), ("Emission Strength", 0.0)):
        if k in bs_x.inputs: bs_x.inputs[k].default_value = v
    mx_vis, mx_shd, mx_fin = (n("ShaderNodeMixShader") for _ in range(3))
    for a, b in ((lw.outputs["Facing"], mp.inputs["Value"]), (geo.outputs["Backfacing"], m_bf.inputs[0]), (m_bf.outputs["Value"], m_inv.inputs[1]), (mp.outputs["Result"], m_mul.inputs[0]), (m_inv.outputs["Value"], m_mul.inputs[1]), (m_mul.outputs["Value"], mx_vis.inputs["Fac"]), (tr.outputs["BSDF"], mx_vis.inputs[1]), (bs_x.outputs["BSDF"], mx_vis.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_shd.inputs["Fac"]), (mx_vis.outputs["Shader"], mx_shd.inputs[1]), (tr.outputs["BSDF"], mx_shd.inputs[2]), (v_x.outputs[0], mx_fin.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_fin.inputs[1]), (mx_shd.outputs["Shader"], mx_fin.inputs[2])): nt.links.new(a, b)
    for lk in list(out.inputs["Surface"].links): nt.links.remove(lk)
    nt.links.new(mx_fin.outputs["Shader"], out.inputs["Surface"]); return True

def _make_teardown_cloud_mat() -> Any:
    """Matte warm-sand/cream torn cotton tufts (ZERO emission, Rough=0.92, BaseColor=(0.62,0.56,0.48), fiber bump)."""
    mat = bpy.data.materials.get("Mat_V6_TeardownCottonCloud") or bpy.data.materials.new("Mat_V6_TeardownCottonCloud")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tr, lp, geo = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry"))
    tc, ns, bmp, lw, mc = n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeBump"), n("ShaderNodeLayerWeight"), n("ShaderNodeMix")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value, lw.inputs["Blend"].default_value = 34.0, 8.0, 0.60, 0.45
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.0012
    mc.data_type, mc.clamp_factor, mc.inputs[6].default_value, mc.inputs[7].default_value = "RGBA", True, (0.46, 0.40, 0.33, 1.0), (0.62, 0.56, 0.48, 1.0)
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.62, 0.56, 0.48, 1.0), 0.92
    for k, v in (("Sheen Weight", 0.24), ("Subsurface Weight", 0.04), ("Subsurface Scale", 0.003), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    m_inv, m_pow, m_mul, mr = n("ShaderNodeMath"), n("ShaderNodeMath"), n("ShaderNodeMath"), n("ShaderNodeMapRange")
    m_inv.operation, m_inv.inputs[0].default_value, m_inv.use_clamp = "SUBTRACT", 1.0, True; m_pow.operation, m_pow.inputs[1].default_value, m_pow.use_clamp = "POWER", 1.85, True
    m_mul.operation, m_mul.use_clamp, mr.clamp, mr.interpolation_type = "MULTIPLY", True, True, "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Max"].default_value = 0.30, 0.74, 0.58
    mx_a, mx_bf, mx_sh = (n("ShaderNodeMixShader") for _ in range(3))
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mc.inputs[0]), (mc.outputs[2], bs.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (lw.outputs["Facing"], m_inv.inputs[1]), (m_inv.outputs["Value"], m_pow.inputs[0]), (ns.outputs["Fac"], mr.inputs["Value"]), (m_pow.outputs["Value"], m_mul.inputs[0]), (mr.outputs["Result"], m_mul.inputs[1]), (m_mul.outputs["Value"], mx_a.inputs["Fac"]), (tr.outputs["BSDF"], mx_a.inputs[1]), (bs.outputs["BSDF"], mx_a.inputs[2]), (geo.outputs["Backfacing"], mx_bf.inputs["Fac"]), (mx_a.outputs["Shader"], mx_bf.inputs[1]), (tr.outputs["BSDF"], mx_bf.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_bf.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat

def _make_teardown_feather_mat() -> Any:
    """Clone barbed-vane down feather shader with ZERO emission, matte warm-sand core & crisp dark-umber outer edges."""
    if (old := bpy.data.materials.get("Mat_V6_TeardownFeather")) is not None: bpy.data.materials.remove(old)
    src = bpy.data.materials.get("Mat_P12_DownFeather")
    if src is None or not src.use_nodes or not src.node_tree: return _make_teardown_cloud_mat()
    mat = src.copy(); mat.name = "Mat_V6_TeardownFeather"
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            nd.inputs["Roughness"].default_value = 0.92
            for k, v in (("Subsurface Weight", 0.0), ("Sheen Weight", 0.18), ("Specular IOR Level", 0.04), ("Anisotropic", 0.0), ("Emission Strength", 0.0)):
                if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v
            if nd.inputs["Base Color"].is_linked and (mc := nd.inputs["Base Color"].links[0].from_node).type == "MIX":
                mc.inputs[6].default_value, mc.inputs[7].default_value = (0.62, 0.56, 0.48, 1.0), (0.12, 0.095, 0.075, 1.0)
                if mc.inputs[0].is_linked and (mr := mc.inputs[0].links[0].from_node).type == "MAP_RANGE":
                    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.20, 0.72
        elif nd.type == "BSDF_TRANSLUCENT": nd.inputs["Color"].default_value = (0.58, 0.52, 0.44, 1.0)
        elif nd.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSLUCENT" for lk in nd.inputs[2].links): nd.inputs["Fac"].default_value = 0.04
    return mat

def _scale_action_paths(ob: Any, paths: tuple[str, ...], mul: float, dy: float = 0.0) -> None:
    if ob is None or not ob.animation_data or not ob.animation_data.action or ob.get("_v6_sc"): return
    for fc in SA.iter_action_fcurves(ob.animation_data.action, getattr(ob.animation_data, "action_slot", None)):
        if fc.data_path in paths:
            for kp in fc.keyframe_points: kp.co.y *= mul; kp.handle_left.y *= mul; kp.handle_right.y *= mul
            fc.update()
    ob.location.y += dy; ob["_v6_sc"] = True

def _build_full_frame_teardown(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Low-opacity warm-linen X-ray shells, matte sand tufts <=0.035m, dark-edged feathers & 1.80x burnished copper bullet."""
    tf, (b4b0, b4b1), x0, x1 = int(C.TOTAL_FRAMES), C.BEATS["4B_XRAY_SNOWBALL"], int(C.EV.get("xray_start", 702)), int(C.EV.get("xray_end", 928))
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(scene.cycles.transparent_max_bounces), 32)
    make_full_shell_xray_material("Mat_V6_P12_PillowFullXRay", tint_rgb=(0.42, 0.36, 0.28), edge_alpha=0.14, core_alpha=0.015)
    make_full_shell_xray_material("Mat_V6_P12_PipingFullXRay", tint_rgb=(0.36, 0.30, 0.23), edge_alpha=0.20, core_alpha=0.025)
    spliced = sum(int(_splice_full_shell_xray(bpy.data.materials.get(f"Mat_P12_StackCotton_{i:02d}"), (0.42, 0.36, 0.28), 0.14, 0.015)) + int(_splice_full_shell_xray(bpy.data.materials.get(f"Mat_P12_StackPiping_{i:02d}"), (0.36, 0.30, 0.23), 0.20, 0.025)) for i in range(1, 8))
    for mnm in ("Mat_P12_SnowballCore", "Mat_P12_SnowballFibers", "Mat_P12_TornCottonWisp"):
        if (mat := bpy.data.materials.get(mnm)) and mat.node_tree:
            for nd in mat.node_tree.nodes:
                if nd.type == "MAP_RANGE" and 0.025 <= float(nd.inputs["From Max"].default_value) <= 0.045 and float(nd.inputs["To Min"].default_value) > 0.5:
                    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.45, 0.55
                elif nd.type == "BSDF_PRINCIPLED":
                    if not nd.inputs["Base Color"].is_linked: nd.inputs["Base Color"].default_value = (0.62, 0.56, 0.48, 1.0)
                    for k, v in (("Roughness", 0.92), ("Sheen Weight", 0.24), ("Subsurface Weight", 0.05), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)):
                        if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX":
                    if not nd.inputs[6].is_linked: nd.inputs[6].default_value = (0.48, 0.42, 0.35, 1.0)
                    if not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.62, 0.56, 0.48, 1.0)
                elif nd.type == "BSDF_TRANSLUCENT": nd.inputs["Color"].default_value = (0.62, 0.56, 0.48, 1.0)
                elif nd.type == "MIX_SHADER" and any(lk.from_node.type == "BSDF_TRANSLUCENT" for lk in nd.inputs[2].links): nd.inputs["Fac"].default_value = 0.05
    for onm in ("Hero_P12_XRay_Snowball", "Hero_P12_SnowballFibers"): _scale_action_paths(bpy.data.objects.get(onm), ("scale",), 1.15, 0.0110)
    for ob in bpy.data.objects:
        if ob.name.startswith("Hero_P12_CottonWisp_"): _scale_action_paths(ob, ("scale", "location"), 1.35)
    # Burnished metallic Copper Hero Bullet (Base=(0.95,0.42,0.12), Met=0.98, Rgh=0.14, scale=1.80x across Beat 4B)
    if (bul := bpy.data.objects.get("Hero_V27_Bullet")) is not None:
        _clear_fcurves(bul, ("scale",), b4b0, b4b1)
        for fr, sc in ((b4b0 - 1, 1.38), (b4b0, 1.80), (b4b1, 1.80), (b4b1 + 1, 1.00)): bul.scale = Vector((sc, sc, sc)); bul.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(bul, "CONSTANT", frames=(b4b0 - 1, b4b1), data_paths=("scale",))
    if (m_cu := bpy.data.materials.get("Mat_P12_BulletCopperHero")) and m_cu.node_tree and (bs_cu := next((nd for nd in m_cu.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)):
        for sk_nm in ("Base Color", "Roughness"):
            for lk in list(bs_cu.inputs[sk_nm].links): m_cu.node_tree.links.remove(lk)
        bs_cu.inputs["Base Color"].default_value, bs_cu.inputs["Metallic"].default_value, bs_cu.inputs["Roughness"].default_value = (0.95, 0.42, 0.12, 1.0), 0.98, 0.14
        for k, v in (("Specular Tint", (1.0, 0.68, 0.42, 1.0)), ("Anisotropic", 0.50), ("Coat Weight", 0.08), ("Coat Roughness", 0.08)):
            if k in bs_cu.inputs and not bs_cu.inputs[k].is_linked: bs_cu.inputs[k].default_value = v
    # Bullet-only light-linked warm copper rim (12W <= 18W on f702..928 ONLY, ZERO pillow blast!) + gentle 0.55W/0.12W sculpting
    for lnm, e_full, e_4b in (("L_P12_BulletGoldKey", 1.80, 2.80), ("L_P12_BulletTopStrip", 1.35, 2.20), ("L_P12_BulletCoolRim", 1.05, 1.60), ("L_P12_BulletRearGraze", 0.30, 0.90)):
        _rekey_energy(lnm, ((1, e_full), (x0 - 2, e_full), (x0, e_4b), (x1, e_4b), (x1 + 2, e_full), (tf, e_full)), "LINEAR")
    for old_l in ("L_V6_TeardownKey", "L_V6_TeardownBackRim", "L_V6_TeardownBulletRim"):
        if (old := bpy.data.objects.get(old_l)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    if (lroot := bpy.data.objects.get("Hero_P12_XRayLensRoot")) is not None:
        ll_b = bpy.data.collections.get("LL_P12_BulletOnly") or bpy.data.collections.new("LL_P12_BulletOnly")
        if (bul := bpy.data.objects.get("Hero_V27_Bullet")) is not None and bul.name not in ll_b.objects: ll_b.objects.link(bul)
        ld = bpy.data.lights.new("L_V6_TeardownBulletRim_D", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.24, 0.36, 0.0
        if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, 3000.0, (1.0, 1.0, 1.0)
        if hasattr(ld, "spread"): ld.spread = math.radians(72.0)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
        lo = bpy.data.objects.new("L_V6_TeardownBulletRim", ld); lo.parent, lo.location = lroot, Vector((0.34, -0.05, -0.05))
        lo.rotation_euler = (-lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = False, False, True
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_b
        col.objects.link(lo); _rekey_vis(lo, [(x0, x1)], tf)
        _rekey_energy("L_V6_TeardownBulletRim", ((1, 0.0), (x0 - 2, 0.0), (x0, 12.0), (x1, 12.0), (x1 + 2, 0.0), (tf, 0.0)), "LINEAR")
        for lnm, lloc, en, temp_k, sz in (("L_P12_XRayChamberKey", (0.42, -0.24, 0.32), 0.55, 3600.0, 0.24), ("L_P12_XRayBacklight", (-0.34, 0.14, 0.24), 0.12, 3200.0, 0.22)):
            if (xl := bpy.data.objects.get(lnm)) is not None and xl.data:
                xl.location, xl.rotation_euler, xl.data.size = Vector(lloc), (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"), sz
                if hasattr(xl.data, "use_temperature"): xl.data.use_temperature, xl.data.temperature, xl.data.color = True, temp_k, (1.0, 1.0, 1.0)
                if hasattr(xl.data, "spread"): xl.data.spread = math.radians(78.0)
                _rekey_energy(lnm, ((1, 0.0), (b4b0 - 1, 0.0), (b4b0, en), (b4b1, en), (b4b1 + 1, 0.0), (tf, 0.0)))
    # Small distinct torn cotton tufts around the bore (radius <= 0.035m, clear of bullet!) & dark-edged spiraling feathers
    m_cl, m_tf, puff_meshes = _make_teardown_cloud_mat(), _make_teardown_feather_mat(), []
    for vi in range(3):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.013)
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z; ang = math.atan2(uz, ux); d = 1.0 + 0.20 * math.sin(3.0 * ang + 85.0 * uy + vi * 2.1) + 0.14 * math.cos(5.0 * ang - 65.0 * uz + vi)
            v.co = Vector((ux * d * 0.85, uy * d * 1.18, uz * d))
        for f in bm.faces: f.smooth = True
        me = bpy.data.meshes.new(f"V6_TeardownPuffVar_{vi}_M"); me.materials.append(m_cl)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); puff_meshes.append(me)
    fth_meshes, n_puffs, n_fths = [], 0, 0
    for i in range(4):
        if (src_m := bpy.data.meshes.get(f"P12_FeatherVar_{i}")) is not None:
            mc = src_m.copy(); mc.name = f"V6_TearFeatherVar_{i}"; mc.materials.clear(); mc.materials.append(m_tf); fth_meshes.append(mc)
    for pi in range(6):
        yc = float(C.pillow_stack_y(pi))
        f_hit = next((fr for fr in range(b4b0, b4b1 + 1) if float(C.bullet_pos_at(float(fr))[1]) >= yc - 0.025), b4b0 + pi * 34)
        f_start = max(b4b0, f_hit - 1)
        for ci in range(4):
            ang = 2.0 * math.pi * (ci + 0.35 * _h01(pi * 10 + ci, 1)) / 4.0
            ob = bpy.data.objects.new(f"V6_P12_TearCloud_{pi + 1}_{ci}", puff_meshes[(pi + ci) % 3]); ob.visible_shadow = False; col.objects.link(ob)
            dx, dz, dy = -0.020 - 0.024 * _h01(pi * 10 + ci, 3) + 0.012 * math.cos(ang), max(-0.062, min(0.022, 0.044 * math.sin(ang) - 0.012)), 0.018 + 0.028 * _h01(pi * 10 + ci, 2)
            for fr, u, sc in ((f_start, 0.0, 0.18), (min(b4b1, f_hit + 14), 0.38, 0.72), (min(b4b1, f_hit + 48), 0.78, 1.05), (b4b1, 1.0, 1.22)):
                ob.location, ob.rotation_euler, ob.scale = Vector((dx * (0.35 + 0.65 * u), yc + dy * u, float(C.Z_LINE) + dz * (0.30 + 0.70 * u))), Euler((0.6 * u + ci, 1.1 * u + pi, 0.8 * u), "XYZ"), Vector((sc, sc * 1.08, sc))
                for dp in ("location", "rotation_euler", "scale"): ob.keyframe_insert(dp, frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); _rekey_vis(ob, [(f_start, b4b1)], tf); n_puffs += 1
        for fi in range(6):
            if not fth_meshes: break
            seed = pi * 31 + fi; ang0, r_end, vy, sw_dir = 2.0 * math.pi * (fi + 0.40 * _h01(seed, 1)) / 6.0, 0.070 + 0.055 * _h01(seed, 2), 0.045 + 0.095 * _h01(seed, 3), (1.0 if fi % 2 == 0 else -1.0)
            s0, rx0, ry0, rz0 = 0.72 + 0.34 * _h01(seed, 5), 3.1 * _h01(seed, 6), 3.1 * _h01(seed, 7), 3.1 * _h01(seed, 8)
            ob = bpy.data.objects.new(f"V6_P12_TearFeather_{pi + 1}_{fi}", fth_meshes[seed % len(fth_meshes)]); ob.visible_shadow = False; col.objects.link(ob)
            for fr in sorted(set(range(f_hit, b4b1 + 1, 14)) | {f_hit, min(b4b1, f_hit + 6), b4b1}):
                u = (fr - f_hit) / float(max(1, b4b1 - f_hit)); sc, rad, th = s0 * SA.smoothstep(0.0, 0.06, u + 0.01), 0.024 + r_end * (u ** 0.82), ang0 + sw_dir * 2.1 * u
                ob.location, ob.rotation_euler, ob.scale = Vector((max(-0.095, min(0.045, rad * math.cos(th) - 0.020)), yc + vy * u, float(C.Z_LINE) + max(-0.095, min(0.055, rad * math.sin(th))) + 0.010 * math.sin(5.0 * u + seed))), Euler((rx0 + 3.0 * u, ry0 + 2.4 * u, rz0 + 3.6 * u), "XYZ"), Vector((sc, sc, sc))
                for dp in ("location", "rotation_euler", "scale"): ob.keyframe_insert(dp, frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); _rekey_vis(ob, [(max(b4b0, f_hit), b4b1)], tf); n_fths += 1
    return {"spliced_xray_mats": spliced, "teardown_clouds": n_puffs, "teardown_feathers": n_fths}

def _fix_stack_and_duvet_through_1260(C: Any) -> dict[str, int]:
    """Keep all 7 pillows, bulge & tags grounded cleanly through f=1260."""
    tf, b3_0, (_, b4b1), fixed = int(C.TOTAL_FRAMES), int(C.BEATS["3_SEVEN_PILLOW_STACK"][0]), C.BEATS["4B_XRAY_SNOWBALL"], 0
    for i in range(1, 8):
        if (ob := bpy.data.objects.get(f"Hero_P12_StackPillow_{i:02d}")) is not None:
            _clear_fcurves(ob, ("location", "rotation_euler", "scale"), f_min=tf - 1); _rekey_vis(ob, [(b3_0, tf)], tf); fixed += 1
        for pfx in ("Hero_P12_CornerTag_", "Hero_P12_TagNum_"):
            if (tg := bpy.data.objects.get(f"{pfx}{i}_R")) is not None: _rekey_vis(tg, [(b3_0, 618), (b4b1 + 1, tf)], tf)
    for nm, f0 in (("Hero_P12_Pillow6Tuft", b4b1 + 1), ("Hero_P12_StopSmokeCurl", 1135)):
        if (ob := bpy.data.objects.get(nm)) is not None: _rekey_vis(ob, [(f0, tf)], tf)
    for ob in bpy.data.objects:
        if ob.name.startswith("Hero_P12_FinaleFeather_"): _rekey_vis(ob, [(1141, tf)], tf)
    if (p7 := bpy.data.objects.get("Hero_P12_StackPillow_07")) and p7.data.shape_keys and (kb := p7.data.shape_keys.key_blocks.get("V5_P7_ClimaxBulge")):
        _clear_fcurves(p7.data.shape_keys, ('key_blocks["V5_P7_ClimaxBulge"].value',), f_min=1140)
        for fr, val in ((1140, 0.96), (1192, 0.95), (tf, 0.95)): kb.value = val; kb.keyframe_insert("value", frame=fr)
    if (duv := bpy.data.objects.get("Prop_P12_Duvet")) and duv.data.shape_keys and (kb := duv.data.shape_keys.key_blocks.get("PulledUp")):
        _clear_fcurves(duv.data.shape_keys, ('key_blocks["PulledUp"].value',)); kb.value = 0.0; kb.keyframe_insert("value", frame=1); kb.keyframe_insert("value", frame=tf)
    return {"pillows_locked_1260": fixed}

def _apply_v6_camera_and_bulletcam(scene: Any, cam: Any, C: Any) -> dict[str, Any]:
    """Re-bake tight 3/4 MCU Beat 6A/6B (f1141..1260) cleanly & lock Bullet-Cam f/22.0 + 0.25m Shot 1 hyperfocal split."""
    if cam is None or cam.data is None: return {"ok": False}
    tf = int(C.TOTAL_FRAMES); cam.data.sensor_fit, cam.rotation_mode = "VERTICAL", "QUATERNION"
    _clear_fcurves(cam, f_min=1141); _clear_fcurves(cam.data, f_min=1141); prev_q = None
    for fr in range(1141, tf + 1):
        cp = C.camera_pose_at(float(fr)); loc, tgt = Vector(cp["loc"]), Vector(cp["tgt"])
        fwd = (tgt - loc).normalized(); q = fwd.to_track_quat("-Z", "Y")
        if abs(roll := float(cp.get("roll_deg", 0.0))) > 1e-4: q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ q
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q, cam.location, cam.rotation_quaternion = q.copy(), loc, q
        cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = float(cp["lens"]), float(cp["fstop"]), max(0.03, float(cp["focus_dist"]))
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
    b1a_1, b4a_1 = int(C.BEATS["1A_GLOCK_MACRO"][1]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1])
    bc_wins = [(22, b1a_1), (643, b4a_1)]
    bc_n = enforce_bulletcam_target_visibility(cam, bc_wins, fstop=22.0, restore_fstop=3.2)
    for f0, f1 in bc_wins:
        for fr in range(f0, f1 + 1): cam.data.dof.aperture_fstop = 22.0; cam.data.keyframe_insert("dof.aperture_fstop", frame=fr)
    cam.data.dof.focus_distance = 0.20; cam.data.keyframe_insert("dof.focus_distance", frame=21)
    for fr in range(22, b1a_1 + 1): cam.data.dof.focus_distance = 0.25; cam.data.keyframe_insert("dof.focus_distance", frame=fr)
    for fr in (20, 79, 80, 641, 697, 698):
        cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = float(C.dof_fstop_at(float(fr))), max(0.03, float(C.dof_dist_at(float(fr))))
        cam.data.keyframe_insert("dof.aperture_fstop", frame=fr); cam.data.keyframe_insert("dof.focus_distance", frame=fr)
    SA.set_fcurve_interp([cam, cam.data], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    return {"ok": True, "bulletcam_windows": bc_n, "mcu_frames": (1141, tf)}

def _apply_shocking_headshot_finale(scene: Any, col: Any, C: Any, ctx: dict[str, Any], cam: Any) -> dict[str, Any]:
    """Smiling 'Still alive.' relief (f1141..1191) -> shocking aar-paar non-gore headshot twist + quat snap recoil (f1192..1260)."""
    hero = ctx.get("hero") or {}; rig, body, f_shot, f_end = hero.get("rig"), hero.get("body"), int(C.EV["headshot_fire"]), int(C.TOTAL_FRAMES)
    if rig is not None: _clear_fcurves(rig, f_min=1170)
    if body is not None and body.data.shape_keys: _clear_fcurves(body.data.shape_keys, f_min=1170)
    smile_f = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.18, "FACS_Smile_Big": 0.42, "FACS_Smirk_Cheeky": 0.28, "FACS_LipPart_Teeth": 0.18}
    shock_f = {"FACS_EyeWide_L": 1.15, "FACS_EyeWide_R": 1.15, "FACS_BrowUp_Inner": 1.05, "FACS_BrowUp_Outer": 0.92, "FACS_JawOpen_Gasp": 0.96, "FACS_NostrilFlare": 0.85, "FACS_NeckTension": 0.95}
    if body is not None and body.data.shape_keys:
        for fr, mp in ((1174, smile_f), (1178, {**smile_f, "FACS_Blink_Both": 0.96}), (1183, smile_f), (f_shot + 2, smile_f), (f_shot + 7, shock_f), (f_end, shock_f)):
            hero_facs.keyframe_facs_values(body, {k: float(mp.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, fr)
    q_base = q_neck = q_jaw = None
    if rig is not None:
        scene.frame_set(1165); bpy.context.view_layer.update()
        for pb in rig.pose.bones: pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler", frame=f_shot + 2)
        q_base, q_neck, q_jaw = (rig.pose.bones[b].rotation_quaternion.copy() if b in rig.pose.bones else None for b in ("head", "neck01", "jaw"))
    hs_info = build_shocking_headshot_twist(scene, col, rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=f_end, cam=cam)
    if rig is not None and "head" in rig.pose.bones and q_base is not None:
        _clear_fcurves(rig, ('pose.bones["head"].rotation_euler',))
        def _kf_rel(bn: str, qb: Quaternion, seq: tuple[tuple[int, tuple[float, float, float]], ...]) -> None:
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            for fr, eu in seq:
                q = (qb @ Euler(eu, "XYZ").to_quaternion()).normalized()
                pb.rotation_quaternion = (-q if q.dot(qb) < 0.0 else q); pb.keyframe_insert("rotation_quaternion", frame=fr)
        _kf_rel("head", q_base, ((f_shot + 2, (0.0, 0.0, 0.0)), (f_shot + 4, (-0.12, 0.08, -0.06)), (f_shot + 9, (-0.34, 0.24, -0.18)), (min(f_end, f_shot + 24), (-0.22, 0.18, -0.12)), (f_end, (-0.20, 0.16, -0.11))))
        if q_neck is not None: _kf_rel("neck01", q_neck, ((f_shot + 3, (0.0, 0.0, 0.0)), (f_shot + 11, (-0.14, 0.10, -0.08)), (min(f_end, f_shot + 26), (-0.09, 0.07, -0.05)), (f_end, (-0.08, 0.06, -0.05))))
        if q_jaw is not None:
            pb_j = rig.pose.bones["jaw"]; pb_j.rotation_mode = "QUATERNION"; mr = rig.data.bones["jaw"].matrix_local.to_3x3()
            q_open = (mr.inverted() @ Euler((math.radians(12.5), 0.0, 0.0), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
            if q_open.dot(q_jaw) < 0.0: q_open = -q_open
            for fr, qv in ((f_shot + 2, q_jaw), (f_shot + 8, q_open), (f_end, q_open)): pb_j.rotation_quaternion = qv; pb_j.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        hb.visible_shadow = False
        if (ll_b := bpy.data.collections.get("LL_P12_BulletOnly")) is not None and hb.name not in ll_b.objects: ll_b.objects.link(hb)
    for nm in ("V6_HeadEntryMark", "V6_HeadExitMark", "V6_HeadVaporTunnel"):
        if (ob := bpy.data.objects.get(nm)) is not None: ob.visible_shadow = False
    return hs_info

def apply_p12_v6_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Master S3-12 V6R2 pass: kill circular lens & blue VFX, clean warm-linen X-ray teardown, f/22 Bullet-Cam & shock headshot."""
    scene.frame_start, scene.frame_end, cam = 1, int(C.TOTAL_FRAMES), (ctx.get("camera") or scene.camera)
    lens_blue, teardown, stack_st = _kill_lens_and_blue_vfx(scene, C), _build_full_frame_teardown(scene, col, C), _fix_stack_and_duvet_through_1260(C)
    cam_st, hs_st = _apply_v6_camera_and_bulletcam(scene, cam, C), _apply_shocking_headshot_finale(scene, col, C, ctx, cam)
    audit = audit_v6_scene(scene, f_bulletcam=664, f_xray=796, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[P12 V6] passed={audit['passed']} fstop_bc={audit['bulletcam_fstop']} hs_ok={audit['headshot_bullet_ok']} lens_killed={lens_blue['killed_lens']} xray_mats={teardown['spliced_xray_mats']}", flush=True)
    return {"lens_blue": lens_blue, "teardown": teardown, "stack": stack_st, "camera": cam_st, "headshot": hs_st, "audit": audit}
