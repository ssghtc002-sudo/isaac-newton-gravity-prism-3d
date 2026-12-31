"""studio_wave4_hero.py — V7 Photoreal Hero Actor, Clearance/Cloth/Hair-Rim, Eye-Led Acting & Straight-Back Headshot (<= 340L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if str(_SRC := Path(__file__).resolve().parent) not in sys.path: sys.path.insert(0, str(_SRC))

_ARCH_MAP: dict[str, tuple[str, float, float, float]] = {
    "clean_espresso": ("clean_shaven_espresso", 0.0, 18.0, 1.00), "clean_shaven_espresso": ("clean_shaven_espresso", 0.0, 18.0, 1.00),
    "rugged_chestnut": ("rugged_chestnut_3day", 0.0025, 22.0, 1.00), "rugged_chestnut_3day": ("rugged_chestnut_3day", 0.0025, 22.0, 1.00),
    "veteran_salt_pepper": ("veteran_salt_pepper", 0.0, 18.0, 0.54),
    "tousled_blonde": ("sun_bleached_blonde", 0.0040, 16.0, 1.04), "sun_bleached_blonde": ("sun_bleached_blonde", 0.0040, 16.0, 1.04),
}
_MOODS: dict[str, dict[str, Any]] = {
    "curious": {"head": (1.5, -1.0, 2.5), "neck": (0.5, 0.0, 1.0), "spine": (1.5, 0.0, 0.8), "jaw": 0.0, "lid": -1.2, "facs": {"FACS_BrowUp_Outer": 0.24, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_Smirk_Cheeky": 0.18}},
    "tense": {"head": (1.0, 0.0, 1.5), "neck": (1.0, 0.0, 0.5), "spine": (2.0, 0.0, 0.5), "jaw": 0.0, "lid": 2.4, "facs": {"FACS_BrowFurrow": 0.46, "FACS_LipPress": 0.34, "FACS_NeckTension": 0.32, "FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06}},
    "flinch": {"head": (-4.5, 0.0, 1.5), "neck": (-2.5, 0.0, 0.0), "spine": (-5.5, 0.0, 0.0), "jaw": 4.8, "lid": 5.5, "facs": {"FACS_BrowFurrow": 0.72, "FACS_LipPress": 0.38, "FACS_NeckTension": 0.56, "FACS_NostrilFlare": 0.32, "FACS_JawOpen_Gasp": 0.28}},
    "relief": {"head": (2.0, 0.8, 3.0), "neck": (0.6, 0.0, 1.0), "spine": (1.8, 0.0, 1.0), "jaw": 0.0, "lid": -1.6, "facs": {"FACS_Smirk_Cheeky": 0.48, "FACS_BrowUp_Outer": 0.22, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
    "smirk": {"head": (-0.8, 1.6, 4.2), "neck": (0.2, 0.0, 1.5), "spine": (1.2, 0.0, 1.5), "jaw": 0.0, "lid": -1.4, "facs": {"FACS_Smirk_Cheeky": 0.82, "FACS_Smile_Big": 0.22, "FACS_BrowUp_Outer": 0.28, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
    "relief_smirk": {"head": (-0.6, 1.4, 3.8), "neck": (0.2, 0.0, 1.2), "spine": (1.4, 0.0, 1.2), "jaw": 0.0, "lid": -1.5, "facs": {"FACS_Smirk_Cheeky": 0.80, "FACS_Smile_Big": 0.20, "FACS_BrowUp_Outer": 0.26, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
    "shock": {"head": (-10.0, 0.0, 0.0), "neck": (-4.0, 0.0, 0.0), "spine": (-3.0, 0.0, 0.0), "jaw": 10.5, "lid": -3.2, "facs": {"FACS_EyeWide_L": 0.45, "FACS_EyeWide_R": 0.45, "FACS_BrowUp_Inner": 0.74, "FACS_BrowUp_Outer": 0.60, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.42, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
    "deadpan": {"head": (0.0, 0.4, 2.0), "neck": (0.0, 0.0, 0.8), "spine": (0.8, 0.0, 0.6), "jaw": 0.0, "lid": -1.0, "facs": {"FACS_LipCornerDown": 0.55, "FACS_BrowUp_Inner": 0.30, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}},
}


def _disconnect_edit_bones(rig: Any) -> int:
    import bpy  # type: ignore[import-not-found]
    if not any(b.use_connect for b in rig.data.bones): return 0
    vl = bpy.context.view_layer; prev = vl.objects.active
    if prev and getattr(prev, "mode", "OBJECT") != "OBJECT": bpy.ops.object.mode_set(mode="OBJECT")
    rig.hide_viewport = False; rig.hide_set(False); [o.select_set(False) for o in vl.objects]
    rig.select_set(True); vl.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    cnt = sum(1 for eb in rig.data.edit_bones if eb.use_connect and not setattr(eb, "use_connect", False))
    bpy.ops.object.mode_set(mode="OBJECT")
    if prev is not None: vl.objects.active = prev
    return cnt

def _apply_hair_archetype_shape(hair_obj: Any, wave_amp: float, wave_sc: float, len_sc: float) -> None:
    import numpy as np  # type: ignore[import-not-found]
    if hair_obj is None or hair_obj.type != "CURVES" or "loc_tbn" not in hair_obj.data.attributes or (abs(wave_amp) < 1e-6 and abs(len_sc - 1.0) < 1e-3): return
    n_c, n_p = max(1, len(hair_obj.data.curves)), len(hair_obj.data.points); k = n_p // n_c
    if k * n_c != n_p or k < 2: return
    lt = np.empty(n_p * 3, np.float32); hair_obj.data.attributes["loc_tbn"].data.foreach_get("vector", lt); lt = lt.reshape(n_c, k, 3)
    if abs(len_sc - 1.0) >= 1e-3: lt[:, 1:, :] *= np.float32(len_sc)
    if abs(wave_amp) >= 1e-6:
        t, ph = np.linspace(0.0, 1.0, k, dtype=np.float32)[None, :], (np.arange(n_c, dtype=np.float32) * 1.618034)[:, None]
        lt[:, 1:, 0] += (wave_amp * t[:, 1:] * np.sin(t[:, 1:] * wave_sc + ph)).astype(np.float32)
        lt[:, 1:, 1] += (0.65 * wave_amp * t[:, 1:] * np.cos(t[:, 1:] * (wave_sc * 0.85) + 1.3 * ph)).astype(np.float32)
    hair_obj.data.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1)); hair_obj.data.update_tag()

def _clamp_shirt_rgb(shirt_rgb: Sequence[float], max_lin: float = 0.24) -> tuple[float, float, float]:
    rgb = tuple(max(0.0, float(c)) for c in shirt_rgb[:3])
    if len(rgb) < 3: rgb = (0.12, 0.16, 0.22)
    mx = max(rgb); sc = (max_lin / mx) if (mx > max_lin and mx > 1e-6) else 1.0
    return (rgb[0] * sc, rgb[1] * sc, rgb[2] * sc)

def _scale_light_energy(lo: Any, mult: float) -> None:
    import studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    if lo is None or lo.type != "LIGHT" or lo.data is None: return
    lo.data.energy = float(lo.data.energy) * float(mult); ad = getattr(lo.data, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points: kp.co.y *= float(mult); kp.handle_left.y *= float(mult); kp.handle_right.y *= float(mult)
                fc.update()


def _fix_wardrobe_and_body_clearance(hero: dict[str, Any]) -> None:
    """Kill chest-pocket tan tear, wrist-cuff pinch & body poke-through via +2.2mm shirt ease, SOLIDIFY(2.8mm) & -3.4mm body shrink."""
    import numpy as np  # type: ignore[import-not-found]
    body, shirt, rig, pkt = hero.get("body"), hero.get("shirt"), hero.get("rig"), hero.get("pockets")
    if pkt is not None: pkt.hide_viewport = pkt.hide_render = True
    _ss = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
    axes = []
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        b0, b1 = (rig.data.bones.get(f"lowerarm02.{s}"), rig.data.bones.get(f"wrist.{s}")) if (rig and rig.type == "ARMATURE") else (None, None)
        p0, p1 = np.array(b0.head_local if b0 else (0.4219 * sgn, -0.1143, 1.1536), np.float32), np.array(b1.head_local if b1 else (0.4859 * sgn, -0.2049, 1.0884), np.float32)
        axes.append((sgn, p0, (p1 - p0) / max(1e-4, float(np.linalg.norm(p1 - p0)))))
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_w4_clearance_fixed"):
        me = shirt.data; n = len(me.vertices); co, vn = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", vn); co, vn = co.reshape(n, 3), vn.reshape(n, 3)
        main_m = np.zeros(n, dtype=bool); [main_m.__setitem__(list(p.vertices), True) for p in me.polygons if p.material_index == 0]
        co += vn * (0.0022 * main_m.astype(np.float32) * (1.0 - _ss(1.385, 1.430, co[:, 2]) * (1.0 - _ss(0.110, 0.160, np.abs(co[:, 0])))))[:, None]
        for sgn, p0, ax_v in axes:
            d_all = co - p0; t_all = d_all @ ax_v; rv = d_all - t_all[:, None] * ax_v; rr = np.linalg.norm(rv, axis=1)
            cm = ((co[:, 0] * sgn) > 0.36) & (t_all > 0.055) & (rr < 0.085)
            if np.any(cm):
                tm, rm, rvm = t_all[cm], rr[cm], rv[cm]; wc = _ss(0.060, 0.105, tm)
                r_tgt = np.maximum(rm + 0.0024 * wc, 0.0335 * wc + rm * (1.0 - wc))
                tm_n = np.where(tm > 0.116, 0.116 + (tm - 0.116) * 0.25, tm)
                co[cm] = p0 + tm_n[:, None] * ax_v + rvm * (r_tgt / np.maximum(rm, np.float32(1e-6)))[:, None]
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_w4_clearance_fixed"] = True
        sol = next((m for m in shirt.modifiers if m.type == "SOLIDIFY"), None) or shirt.modifiers.new("W4_ShirtSolidify", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim, sol.use_rim_only, sol.use_even_offset, sol.thickness_clamp, sol.vertex_group = 0.0028, 1.0, True, False, False, 1.0, ""
        mods = [next((m for m in shirt.modifiers if m.type == t), None) for t in ("ARMATURE", "CORRECTIVE_SMOOTH")] + [sol, next((m for m in shirt.modifiers if m.type == "SUBSURF"), None)]
        [shirt.modifiers.move(next(i for i, m in enumerate(shirt.modifiers) if m == mod), ti) for ti, mod in enumerate(m for m in mods if m is not None)]
    if body is not None and body.type == "MESH" and not body.get("_w4_body_shrink"):
        me = body.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        w_sh = ((co[:, 2] >= 0.88) & (co[:, 2] <= 1.438) & (np.abs(co[:, 0]) < 0.24)).astype(np.float32) * (1.0 - _ss(1.415, 1.438, co[:, 2]))
        for sgn, p0, ax_v in axes:
            d_all = co - p0; t_all = d_all @ ax_v; rr = np.linalg.norm(d_all - t_all[:, None] * ax_v, axis=1)
            w_sh = np.maximum(w_sh, (((co[:, 0] * sgn) > 0.34) & (t_all >= -0.10) & (t_all <= 0.125) & (rr < 0.085)).astype(np.float32) * (1.0 - _ss(0.114, 0.125, t_all)))
        vg = body.vertex_groups.get("W4_BodyShrink") or body.vertex_groups.new(name="W4_BodyShrink")
        [vg.add([int(vi)], float(w_sh[vi]), "REPLACE") for vi in np.flatnonzero(w_sh > 0.02)]
        dm = body.modifiers.get("W4_BodyShrink") or body.modifiers.new("W4_BodyShrink", "DISPLACE"); dm.strength, dm.mid_level, dm.vertex_group = -0.0034, 0.0, vg.name
        body.modifiers.move(next(i for i, m in enumerate(body.modifiers) if m == dm), min(next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), 1), len(body.modifiers) - 1)); body["_w4_body_shrink"] = True


def _setup_hero_lighting_and_hair_rim(col: Any, rig: Any) -> Any:
    """Add 5400K 36W L_W4_HeroHairRim behind-above crown + dial back frontal blowout lights -35% & angle ~38deg high-side."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    mw = rig.matrix_world
    if (old := bpy.data.objects.get("L_W4_HeroHairRim")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new("L_W4_HeroHairRim_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.68, 0.34, 36.0
    [setattr(ld, k, v) for k, v in (("use_temperature", True), ("temperature", 5400.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(58.0)), ("diffuse_factor", 0.55), ("specular_factor", 1.35)) if hasattr(ld, k)]
    rim = bpy.data.objects.new("L_W4_HeroHairRim", ld); col.objects.link(rim)
    rim.location = mw @ Vector((0.18, 0.58, 2.24)); rim.rotation_euler = ((mw @ Vector((0.0, -0.02, 1.66))) - rim.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    rim.visible_camera = rim.visible_transmission = False; rim.visible_glossy = True; (setattr(rim, "visible_volume_scatter", False) if hasattr(rim, "visible_volume_scatter") else None)
    for lo in bpy.data.objects:
        if lo.type != "LIGHT" or lo.data is None: continue
        if lo.name == "L_W4_HeroBaseKey":
            _scale_light_energy(lo, 0.65); lo.location = mw @ Vector((-0.88, -1.12, 2.28))
            lo.rotation_euler = ((mw @ Vector((0.0, -0.08, 1.56))) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            [setattr(lo.data, k, v) for k, v in (("diffuse_factor", 0.85), ("specular_factor", 0.35)) if hasattr(lo.data, k)]
        elif lo.name == "L_W4_WideFill" or (any(t in lo.name.lower() for t in ("herokey", "herofill", "facekey")) and lo.name not in ("L_W4_HeroHairRim", "V5_EyeCatchlight")):
            _scale_light_energy(lo, 0.65)
    return rim


def _ensure_warm_skin_and_eyes(hero: dict[str, Any], shirt_rgb: tuple[float, float, float]) -> None:
    """Enforce anti-waxy SSS skin (Rough=0.44), jet-black pupil, crisp hair strand sheen & Backfacing-lifted matte cotton shirt."""
    import bpy, studio_v5_character as V5CHAR  # type: ignore[import-not-found]
    body, eyes, shirt, tee = hero.get("body"), hero.get("eyes"), hero.get("shirt"), hero.get("undershirt")
    for mat in ({m for m in body.data.materials if m and m.use_nodes and m.node_tree} if (body and body.data) else ()):
        low = mat.name.lower()
        if not any(t in low for t in (".body", ".ear", "skin")) or any(x in low for x in ("lip", "nail", "eye")): continue
        nt = mat.node_tree
        if (gm := nt.nodes.get("Hero_AgX_Gamma")) is not None: gm.inputs["Gamma"].default_value = 1.18
        if (hs := nt.nodes.get("Hero_AgX_HSV")) is not None: hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.495, 1.16, 0.80
        if (tzr := nt.nodes.get("V5_Skin_TZR")) is not None and not tzr.inputs[3].is_linked: tzr.inputs[3].default_value = 0.44
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None: rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.44, 0.52
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None: cmr.inputs["To Max"].default_value = min(float(cmr.inputs["To Max"].default_value), 0.10)
        if (smr := nt.nodes.get("V5_Skin_SpecCav")) is not None: smr.inputs["To Min"].default_value, smr.inputs["To Max"].default_value = 0.24, 0.30
    if eyes is not None and eyes.data:
        eyes.visible_shadow = False
        for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
            for nd in mat.node_tree.nodes:
                if nd.type == "GROUP" and nd.inputs.get("EyeWhiteColor") is not None:
                    nd.inputs["EyeWhiteColor"].default_value = (0.95, 0.92, 0.89, 1.0)
                    if nd.inputs.get("PupilColor") is not None: nd.inputs["PupilColor"].default_value = (0.0, 0.0, 0.0, 1.0)
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None and cl.data:
        cl.data.shape, cl.data.size, cl.data.energy = "DISK", 0.036, 115.0
        ll_old, ll_eye = bpy.data.collections.get("LL_V5_EyesOnly"), bpy.data.collections.get("LL_EyesOnly") or bpy.data.collections.new("LL_EyesOnly")
        [ll_eye.objects.link(ob) for ob in ([eyes] + list(hero.get("tear_meniscus") or ()) + (list(ll_old.objects) if ll_old else [])) if ob is not None and ob.name not in ll_eye.objects]
        if hasattr(cl, "light_linking"): cl.light_linking.receiver_collection = ll_eye
    for hk in ("hair", "babyhair"):
        if (hob := hero.get(hk)) is None or not getattr(hob, "data", None): continue
        for hmat in {m for m in (hob.data.materials or ()) if m and m.use_nodes and m.node_tree}:
            for nd in hmat.node_tree.nodes:
                if nd.type == "BSDF_HAIR_PRINCIPLED": [setattr(sk, "default_value", v) for k, v in (("Radial Roughness", 0.36), ("Reflection", 1.22), ("Secondary Reflection", 1.12), ("Random Roughness", 0.46), ("Random Color", 0.42)) if (sk := nd.inputs.get(k)) is not None and not sk.is_linked]
                elif nd.name == "V5_Hair_DiffMix": nd.inputs[0].default_value = 0.04
                elif nd.name == "V5_Hair_RghMR": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.30, 0.38
                elif nd.name == "V5_Hair_MelMR" and float(nd.inputs["To Max"].default_value) > 0.74: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.62, 0.74
                elif nd.type == "BSDF_PRINCIPLED": [setattr(sk, "default_value", v) for k, v in (("Roughness", 0.34), ("Coat Weight", 0.22), ("Coat Roughness", 0.18), ("Anisotropic", 0.45), ("Specular IOR Level", 0.55)) if (sk := nd.inputs.get(k)) is not None and not sk.is_linked]
    if shirt is not None and shirt.data and len(shirt.data.materials) and shirt.data.materials[0] is not None:
        smat, srgb = shirt.data.materials[0], _clamp_shirt_rgb(shirt_rgb, 0.24)
        V5CHAR._upgrade_uv_cloth_mat(smat, srgb, (0.84, 0.92), 0.45, 0.0)
        if smat.use_nodes and smat.node_tree:
            bf_col = (max(0.048, srgb[0] * 0.95), max(0.048, srgb[1] * 0.95), max(0.052, srgb[2] * 0.95), 1.0)
            for nd in smat.node_tree.nodes:
                if nd.type == "TEX_COORD": nd.object = shirt
                elif nd.type == "HUE_SAT" and nd.inputs["Color"].is_linked: nd.inputs["Value"].default_value = min(float(nd.inputs["Value"].default_value), 1.04)
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked and nd.inputs[0].links[0].from_socket.name == "Backfacing": nd.inputs[7].default_value = bf_col
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MULTIPLY" and not nd.inputs[7].is_linked and max(nd.inputs[7].default_value[:3]) <= 0.25: nd.inputs[7].default_value = (0.54, 0.54, 0.54, 1.0)
                elif nd.type == "TEX_WAVE" and float(nd.inputs["Scale"].default_value) < 8.0: nd.inputs["Scale"].default_value, nd.inputs["Distortion"].default_value = 4.8, 5.5
                elif nd.type == "TEX_NOISE" and 4.0 <= float(nd.inputs["Scale"].default_value) <= 10.0: nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value = 8.5, 5.0
                elif nd.type == "BUMP" and not nd.inputs["Strength"].is_linked and float(nd.inputs["Distance"].default_value) >= 0.0012: nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = 0.34, 0.0018
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "FLOAT" and not nd.inputs[2].is_linked and not nd.inputs[3].is_linked and 0.70 <= float(nd.inputs[2].default_value) <= 0.90: nd.inputs[2].default_value, nd.inputs[3].default_value = 0.84, 0.92
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "FLOAT" and not nd.inputs[3].is_linked and 0.80 <= float(nd.inputs[3].default_value) <= 0.92: nd.inputs[3].default_value = 0.92
                elif nd.type == "BSDF_PRINCIPLED": [setattr(sk, "default_value", v) for k, v in (("Diffuse Roughness", 0.84), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.45), ("Sheen Roughness", 0.58)) if (sk := nd.inputs.get(k)) is not None and not sk.is_linked]
    if tee is not None and tee.data and len(tee.data.materials) and (tmat := tee.data.materials[0]) is not None and tmat.use_nodes and tmat.node_tree:
        if (tbs := next((n for n in tmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            if not tbs.inputs["Base Color"].is_linked and max(tbs.inputs["Base Color"].default_value[:3]) > 0.30: tbs.inputs["Base Color"].default_value = (0.30, 0.295, 0.285, 1.0)
            [setattr(sk, "default_value", v) for k, v in (("Roughness", 0.88), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.42), ("Sheen Roughness", 0.58)) if (sk := tbs.inputs.get(k)) is not None and not sk.is_linked]


def _set_bone_q(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    from mathutils import Euler  # type: ignore[import-not-found]
    if bn not in rig.pose.bones or bn not in rig.data.bones: return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0: q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q; pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _default_arm_pose(br: float, ph: float, fl: float = 0.0, shk: float = 0.0) -> tuple[tuple[str, float, float, float], ...]:
    del fl; sh_c = max(0.0, min(1.0, float(shk)))
    br_r, dr, elb_l, elb_r = 0.55 * math.sin(ph + 0.45) - 0.14 * math.sin(2.0 * (ph + 0.45)), math.sin(ph * 0.52 + 0.6), math.sin(ph * 0.68 + 0.7) * 1.4, math.cos(ph * 0.62 + 1.4) * 1.5
    return (("upperarm01.L", 3.4 - 2.6 * sh_c + 0.80 * br, 30.2 - 1.5 * sh_c + 1.3 * br, 4.2 + 0.9 * dr - 1.8 * sh_c), ("lowerarm01.L", 34.2 - 3.5 * sh_c + elb_l, 1.0 * sh_c, 3.8 + 0.6 * dr), ("lowerarm02.L", 0.0, 2.5 + 1.0 * sh_c, 0.0), ("wrist.L", -1.5 * sh_c, 0.0, 0.0),
            ("upperarm01.R", 5.0 - 2.8 * sh_c + 0.72 * br_r, -32.0 + 1.5 * sh_c - 1.2 * br_r, -5.6 - 0.8 * dr + 1.8 * sh_c), ("lowerarm01.R", 31.5 - 3.8 * sh_c + elb_r, -1.0 * sh_c, -4.4 - 0.6 * dr), ("lowerarm02.R", 0.0, -2.5 - 1.0 * sh_c, 0.0), ("wrist.R", -1.5 * sh_c, 0.0, 0.0))


def _normalize_expr_beats(expr_beats: Sequence[Any] | None, C: Any, tf: int, hs_f: int | None) -> list[dict[str, Any]]:
    raw: list[dict[str, Any]] = []
    def _mk(fr: int, mood: str, kw: Mapping[str, Any] = ()) -> dict[str, Any]:  # type: ignore[assignment]
        b, d = _MOODS.get(mood, _MOODS["curious"]), dict(kw)
        return {"frame": max(1, min(tf, int(fr))), "mood": mood, "fl": 1.0 if mood == "flinch" else 0.0, "shk": 1.0 if mood == "shock" else 0.0, "head": tuple(d.get("head", b["head"])), "neck": tuple(d.get("neck", b["neck"])), "spine": tuple(d.get("spine", b["spine"])), "jaw": min(12.0, max(0.0, float(d.get("jaw", b["jaw"])))), "lid": float(d.get("lid", b["lid"])), "facs": {**b["facs"], **dict(d.get("facs") or {})}}
    for item in (expr_beats or ()):
        if isinstance(item, Mapping): raw.append(_mk(int(item["frame"]), str(item.get("mood", item.get("preset", "curious"))), item))
        elif isinstance(item, (tuple, list)) and len(item) >= 2: raw.append(_mk(int(item[0]), str(item[1]), item[2] if len(item) >= 3 and isinstance(item[2], Mapping) else {}))
    if not raw:
        ev = getattr(C, "EV", {}) or {}; f_fl = int(ev.get("shot1_hit", ev.get("deck1_hit", ev.get("single_nokia_hit", min(tf - 30, 140)))))
        f_rl, f_sm = int(ev.get("bullet_stop", ev.get("stare_beat", int(tf * 0.72)))), min(tf, (hs_f - 6) if hs_f is not None else int(tf * 0.86))
        raw = [_mk(fr, md) for fr, md in ((1, "curious"), (max(2, f_fl - 12), "tense"), (f_fl, "flinch"), (min(tf, f_fl + 28), "curious"), (f_rl, "relief"), (f_sm, "relief_smirk"), (tf, "relief_smirk" if hs_f else "deadpan"))]
    dedup = {b["frame"]: b for b in raw}; return [dedup[k] for k in sorted(dedup)]


def _interp_beats(beats: list[dict[str, Any]], f: float) -> dict[str, Any]:
    import studio_animation as SA  # type: ignore[import-not-found]
    if f <= beats[0]["frame"]: return beats[0]
    if f >= beats[-1]["frame"]: return beats[-1]
    for a, b in zip(beats, beats[1:]):
        if a["frame"] <= f <= b["frame"]:
            u = SA.smoothstep(float(a["frame"]), float(b["frame"]), float(f))
            facs = {k: SA.lerp(float(a["facs"].get(k, 0.0)), float(b["facs"].get(k, 0.0)), u) for k in set(a["facs"]) | set(b["facs"])}
            return {"head": SA.lerp3(a["head"], b["head"], u), "neck": SA.lerp3(a["neck"], b["neck"], u), "spine": SA.lerp3(a["spine"], b["spine"], u), "jaw": min(12.0, max(0.0, SA.lerp(a["jaw"], b["jaw"], u))), "lid": SA.lerp(a["lid"], b["lid"], u), "facs": facs, "fl": SA.lerp(float(a.get("fl", 0.0)), float(b.get("fl", 0.0)), u), "shk": SA.lerp(float(a.get("shk", 0.0)), float(b.get("shk", 0.0)), u), "mood": b["mood"] if u >= 0.5 else a["mood"]}
    return beats[-1]


def _animate_living_acting(rig: Any, body: Any, C: Any, beats: list[dict[str, Any]], tf: int, fps: int, gaze_fn: Callable[[float], Any] | None, arm_pose_fn: Callable[..., Any] | None, hs_f: int | None) -> dict[str, int]:
    from mathutils import Vector  # type: ignore[import-not-found]
    import goyal_hero_rig_facs as hero_facs, mpfb_characters as mc, studio_animation as SA, studio_rig_ik as rig_ik  # type: ignore[import-not-found]
    cuts, stop_f = [int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())], (min(tf, hs_f - 1) if hs_f is not None else tf)
    blink_starts = list(range(96, max(97, stop_f - 14), 180))
    kfs = SA.collect_adaptive_keyframes(tf, cuts, base_step=6, dense_windows=[(max(1, b["frame"] - 2), min(tf, b["frame"] + 12)) for b in beats] + [(bf - 1, min(tf, bf + 9)) for bf in blink_starts])
    el, er = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_local = 0.5 * (el.head_local + er.head_local) if (el and er) else Vector((0.0, -0.13, 1.64))
    head_fwd, pq, base_arm = (rig.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized(), {}, (arm_pose_fn(rig, 1, {}) if callable(arm_pose_fn) else None)
    for fr in kfs:
        t = (fr - 1) / float(max(1, fps)); ph = math.tau * 0.28 * t
        br, sway = 0.55 * math.sin(ph) - 0.14 * math.sin(2.0 * ph), math.sin(0.55 * t + 0.4) * 1.15
        st_eye, st_hd, st_sp = _interp_beats(beats, float(fr)), _interp_beats(beats, float(fr - 4)), _interp_beats(beats, float(fr - 8))
        fl_w, sh_w, blk = float(st_sp.get("fl", 0.0)), float(st_sp.get("shk", 0.0)), 0.0
        if hs_f is None or fr < hs_f - 2:
            for bf in blink_starts:
                if bf <= fr <= bf + 3: blk = max(blk, SA.smoothstep(float(bf), float(bf + 3), float(fr)))
                elif bf + 3 < fr <= bf + 8: blk = max(blk, 1.0 - SA.smoothstep(float(bf + 3), float(bf + 8), float(fr)))
        ey_y = ey_p = 0.0
        if callable(gaze_fn):
            gv = gaze_fn(float(fr))
            if isinstance(gv, (tuple, list)) and len(gv) >= 3: ang = rig_ik.solve_world_gaze_angles(rig.matrix_world @ eye_local, gv, (head_fwd.x, head_fwd.y)); ey_y, ey_p = ang["yaw_deg"], ang["pitch_deg"]
            elif isinstance(gv, (tuple, list)) and len(gv) == 2: ey_y, ey_p = SA.clamp(float(gv[0]), -18.0, 18.0), SA.clamp(float(gv[1]), -14.0, 14.0)
        sy_m, sp_m, lid_rx = 1.1 * math.sin(t * 1.45 + 0.3), 0.55 * math.cos(t * 1.15 + 0.9), SA.lerp(st_eye["lid"], 14.5, blk)
        hx, hy, hz = st_hd["head"]; nx, ny, nz = st_hd["neck"]; sx, sy, sz = st_sp["spine"]
        for bn, rx, ry, rz in (("eye.L", SA.clamp(ey_p + sp_m, -14.0, 14.0), 0.0, SA.clamp(ey_y + sy_m - 0.7, -18.0, 18.0)), ("eye.R", SA.clamp(ey_p + sp_m, -14.0, 14.0), 0.0, SA.clamp(ey_y + sy_m + 0.7, -18.0, 18.0)), ("orbicularis03.L", lid_rx, 0.0, 0.0), ("orbicularis03.R", lid_rx, 0.0, 0.0), ("spine05", sx * 0.25, sy * 0.25 + sway * 0.55, sz * 0.25), ("spine04", sx * 0.25 + 0.45 * br, sy * 0.25, sz * 0.25), ("spine03", sx * 0.28 - 1.25 * br, sy * 0.25 - sway * 0.45, sz * 0.25), ("spine02", sx * 0.22 - 0.95 * br, sy * 0.25, sz * 0.25), ("clavicle.L", 0.0, -1.15 * br - 0.5 - 1.6 * fl_w - 1.2 * sh_w, 0.40 * br + 0.4 * fl_w), ("clavicle.R", 0.0, 1.05 * (br + 0.08 * math.sin(ph + 0.35)) + 0.5 + 1.6 * fl_w + 1.2 * sh_w, -0.35 * br - 0.4 * fl_w), ("neck01", nx * 0.6 + 0.45 * br, ny * 0.6, nz * 0.6), ("neck02", nx * 0.4, ny * 0.4, nz * 0.4), ("head", hx + 0.65 * math.sin(0.95 * t + 0.6), hy + 0.55 * math.cos(0.75 * t + 1.1), hz + 0.85 * math.sin(0.62 * t)), ("jaw", min(12.0, max(0.0, float(st_hd["jaw"]))), 0.0, 0.0)): _set_bone_q(rig, bn, rx, ry, rz, fr, pq)
        use_def = not callable(arm_pose_fn)
        if not use_def and isinstance(res_arm := arm_pose_fn(rig, fr, pq), Mapping):
            if fr < 260 and isinstance(base_arm, Mapping) and all(k in res_arm and k in base_arm for k in ("upperarm01.L", "upperarm01.R")):
                dl, dr_a = float(res_arm["upperarm01.L"][0]) - float(base_arm["upperarm01.L"][0]), float(res_arm["upperarm01.R"][0]) - float(base_arm["upperarm01.R"][0])
                if (dl < -0.15 and dr_a < -0.15 and abs(dl - dr_a) < 4.5) or (abs(dl) < 0.25 and abs(dr_a) < 0.25): use_def = True
            if not use_def: [_set_bone_q(rig, str(bn), float(d[0]), float(d[1]), float(d[2]), fr, pq) for bn, d in res_arm.items()]
        if use_def: [_set_bone_q(rig, bn, rx, ry, rz, fr, pq) for bn, rx, ry, rz in _default_arm_pose(br, ph, 0.0, sh_w)]
        facs = dict(st_eye["facs"])
        if facs.get("FACS_Smirk_Cheeky", 0.0) > 0.15 or facs.get("FACS_Smile_Big", 0.0) > 0.15:
            facs["FACS_CheekSquint_L"] = facs["FACS_CheekSquint_R"] = 0.0
            facs["FACS_EyeWide_L"], facs["FACS_EyeWide_R"] = max(0.22, float(facs.get("FACS_EyeWide_L", 0.22))), max(0.22, float(facs.get("FACS_EyeWide_R", 0.22)))
        if blk > 0.01: facs["FACS_Blink_Both"] = max(float(facs.get("FACS_Blink_Both", 0.0)), blk * 0.96)
        hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, fr)
    mc.apply_hand_gesture(rig, "L", "relaxed", frame=1); mc.apply_hand_gesture(rig, "R", "relaxed", frame=1); SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if cuts:
        SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts)
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=cuts)
    return {"keyframes": len(kfs), "blinks": len(blink_starts)}


def _apply_straight_back_headshot(scene: Any, col: Any, rig: Any, body: Any, cam_obj: Any, hs_f: int, tf: int, keep_prop_objs: Sequence[Any] | None, *, has_custom_arms: bool = False) -> dict[str, Any]:
    """V7 3D forehead tunnel + anchored curling smoke ribbons + crisp centered straight-back whiplash & living settle tremor."""
    import bpy, studio_animation as SA, studio_v6_headshot as V6H, studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    f_shot, f_imp = max(2, min(tf - 6, int(hs_f))), min(tf, max(2, min(tf - 6, int(hs_f))) + 3)
    scene.frame_set(f_shot); bpy.context.view_layer.update(); hb = rig.pose.bones.get("head")
    head_fb = tuple(rig.matrix_world @ hb.head.lerp(hb.tail, 0.56)) if hb else tuple(rig.location + Vector((0.0, -0.05, 1.65)))
    zs = [float(o.matrix_world.translation.z) for o in (keep_prop_objs or ()) if o is not None and not getattr(o, "hide_render", False)]
    keep_below = SA.clamp(0.45 * (float(head_fb[2]) - min(zs)), 0.04, 0.14) if (zs and float(head_fb[2]) - min(zs) > 0.04) else 0.0
    hs = V6H.build_shocking_headshot_twist(scene, col, rig, head_fb, f_shot=f_shot, f_end=tf, cam=cam_obj or scene.camera, keep_prop_below_m=keep_below, force_closeup=True)
    V7HH.rebuild_anchored_hole_smoke(col, bpy.data.objects.get("V7_HeadHole_Axis"), f_imp, tf)
    scene.frame_set(max(1, f_imp - 1)); bpy.context.view_layer.update()
    arm_bns = () if has_custom_arms else ("clavicle.L", "clavicle.R", "upperarm01.L", "lowerarm01.L", "lowerarm02.L", "wrist.L", "upperarm01.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
    rec_bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04", "jaw", "eye.L", "eye.R", "orbicularis03.L", "orbicularis03.R") + arm_bns
    V7HH.clear_fcurves_from(rig, f_imp, ('pose.bones["head"].rotation_euler', 'pose.bones["jaw"].rotation_euler') + tuple(f'pose.bones["{b}"].rotation_quaternion' for b in rec_bns))
    pq: dict[str, Any] = {}
    for bn in rec_bns:
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode = "QUATERNION"; pq[bn] = pb.rotation_quaternion.copy().normalized(); pb.keyframe_insert("rotation_quaternion", frame=max(1, f_imp - 1))
    fps, f_set0 = float(max(1, scene.render.fps or 60)), min(tf, f_imp + 22); span_s = max(1, tf - f_set0)
    whip_pts = [(min(tf, f_imp + 2), -10.5, -4.0, -2.4, 8.2, 0.70, 0.0, 0.0, 0.0), (min(tf, f_imp + 5), -19.5, -7.5, -5.5, 11.5, 1.00, 0.0, 0.0, 0.0), (min(tf, f_imp + 11), -11.5, -4.4, -3.4, 9.4, 0.60, 0.0, 0.0, 0.0), (min(tf, f_imp + 18), -13.6, -5.2, -3.8, 10.2, 0.65, 0.0, 0.0, 0.0)]
    for fr in sorted(set(range(f_set0, tf + 1, 6)) | {tf}):
        u, dt = (fr - f_set0) / float(span_s), (fr - f_imp) / fps; env = math.exp(-1.15 * u)
        whip_pts.append((fr, -12.6 + 2.6 * u + (0.85 * math.sin(dt * 15.5) + 0.45 * math.cos(dt * 9.2)) * (0.45 + 0.55 * env), -4.8 + 1.2 * u + 0.35 * math.sin(dt * 12.0), -3.5 + 1.0 * u + 0.35 * math.sin(dt * 4.5), 9.4 - 1.0 * u + 0.65 * math.sin(dt * 13.5), 0.50 - 0.15 * u, 0.55 * math.sin(dt * 11.0 + 0.6) * (0.40 + 0.60 * env), 0.50 * math.cos(dt * 7.8 + 0.3) * (0.45 + 0.55 * env), 2.2 * math.sin(dt * 5.2)))
    seen_f: set[int] = set()
    for fr, h_rx, n_rx, s_rx, j_rx, arm_shk, h_ry, h_rz, ey_d in whip_pts:
        if fr in seen_f: continue
        seen_f.add(fr)
        for bn, rx, ry, rz in (("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.3, h_rz * 0.3), ("neck02", n_rx * 0.4, 0.0, 0.0), ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0), ("jaw", min(12.0, max(0.0, j_rx)), 0.0, 0.0), ("eye.L", -1.5 + 0.6 * math.sin(fr * 0.25), 0.0, ey_d - 0.5), ("eye.R", -1.5 + 0.6 * math.sin(fr * 0.25), 0.0, ey_d + 0.5), ("orbicularis03.L", -3.4 + 0.7 * math.sin(fr * 0.32), 0.0, 0.0), ("orbicularis03.R", -3.4 + 0.7 * math.sin(fr * 0.32), 0.0, 0.0)): _set_bone_q(rig, bn, rx, ry, rz, fr, pq)
        if not has_custom_arms:
            ph = math.tau * 0.28 * ((fr - 1) / fps)
            _set_bone_q(rig, "clavicle.L", 0.0, -0.5 - 2.2 * arm_shk, 0.0, fr, pq); _set_bone_q(rig, "clavicle.R", 0.0, 0.5 + 2.2 * arm_shk, 0.0, fr, pq)
            [_set_bone_q(rig, bn, rx, ry, rz, fr, pq) for bn, rx, ry, rz in _default_arm_pose(0.0, ph, 0.0, arm_shk)]
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    if body and body.data.shape_keys:
        V7HH.clear_fcurves_from(body.data.shape_keys, f_imp)
        shk_p = {"FACS_EyeWide_L": 0.52, "FACS_EyeWide_R": 0.52, "FACS_BrowUp_Inner": 0.82, "FACS_BrowUp_Outer": 0.66, "FACS_JawOpen_Gasp": 0.54, "FACS_NostrilFlare": 0.48, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
        shk_s = {"FACS_EyeWide_L": 0.44, "FACS_EyeWide_R": 0.44, "FACS_BrowUp_Inner": 0.70, "FACS_BrowUp_Outer": 0.56, "FACS_JawOpen_Gasp": 0.42, "FACS_NostrilFlare": 0.38, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
        for fr, mp in ((min(tf, f_imp + 4), shk_p), (min(tf, f_imp + 18), shk_s), (tf, shk_s)):
            for kb in body.data.shape_keys.key_blocks:
                if kb.name != "Basis": kb.value = float(mp.get(kb.name, 0.0)); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if (tb := bpy.data.objects.get("V7_HeadHole_Tube")) is not None: V7HH.clear_fcurves_from(tb, 1, ("hide_render", "hide_viewport")); V7HH.key_vis_const(tb, f_imp, tf + 5)
    scene.frame_set(1); bpy.context.view_layer.update(); return hs


def build_wave4_hero_with_headshot(
    scene: Any, col: Any, C: Any, *,
    hero_pos: Sequence[float], archetype: str = "clean_espresso", shirt_rgb: tuple[float, float, float] = (0.12, 0.16, 0.22),
    gaze_fn: Callable[[float], Any] | None = None, expr_beats: Sequence[Any] | None = None,
    arm_pose_fn: Callable[..., Any] | None = None, headshot_frame: int | None = None,
    cam_obj: Any = None, keep_prop_objs: Sequence[Any] | None = None, yaw_rad: float = 0.0,
) -> dict[str, Any]:
    """Append Goyal Hero Master (-Y), apply archetype/skin/eyes/wardrobe/clearance/hair-rim, acting & V7 headshot."""
    import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs, studio_rig_ik as rig_ik, studio_v5_character as V5CHAR  # type: ignore[import-not-found]
    tcol, tf, fps = col or scene.collection, int(getattr(C, "TOTAL_FRAMES", scene.frame_end)), int(getattr(C, "FPS", scene.render.fps or 60))
    if (cc := getattr(scene, "cycles_curves", None)) is not None: cc.shape, cc.subdivisions = "THICK", 2
    hero = hero_master.load_goyal_hero_master(tcol, pos=(float(hero_pos[0]), float(hero_pos[1]), float(hero_pos[2])), yaw_rad=float(yaw_rad))
    rig, body = hero["rig"], hero["body"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    _disconnect_edit_bones(rig); rig_ik.force_rigify_fk_arms(rig)
    for ob in hero["objects"]:
        [setattr(m, "use_deform_preserve_volume", True) for m in getattr(ob, "modifiers", ()) if m.type == "ARMATURE"]
        if (ob.type == "CURVES" or any(t in ob.name.lower() for t in ("eye", "lash", "brow", "tear", "scalp", "teeth"))) and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    v5_arch, w_amp, w_sc, l_sc = _ARCH_MAP.get(str(archetype), _ARCH_MAP["clean_espresso"])
    v5_info = V5CHAR.apply_v5_character_master(hero, archetype=v5_arch, wardrobe_style="sleep_henley", eye_target_obj=cam_obj or scene.camera)
    _fix_wardrobe_and_body_clearance(hero); _apply_hair_archetype_shape(hero.get("hair"), w_amp, w_sc, l_sc); _ensure_warm_skin_and_eyes(hero, shirt_rgb)
    hair_rim = _setup_hero_lighting_and_hair_rim(tcol, rig); hs_f = int(headshot_frame) if headshot_frame is not None else None
    act_info = _animate_living_acting(rig, body, C, _normalize_expr_beats(expr_beats, C, tf, hs_f), tf, fps, gaze_fn, arm_pose_fn, hs_f)
    hs_info = _apply_straight_back_headshot(scene, tcol, rig, body, cam_obj, hs_f, tf, keep_prop_objs, has_custom_arms=callable(arm_pose_fn)) if hs_f is not None else None
    return {**hero, "archetype": archetype, "v5_character": v5_info, "hair_rim": hair_rim, "acting": act_info, "headshot": hs_info}
