"""goyal_hero_skin_eyes.py — Photoreal AgX Skin, Lips, Wet Eyes & Tear Meniscus for Goyal S Mo Hero Rig (Blender 5.3)."""
from __future__ import annotations

import math
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]


def _set_in(node: Any, name: str, val: Any, unlink: bool = False) -> None:
    if (s := node.inputs.get(name)) is None: return
    if unlink:
        for lk in list(s.links): node.id_data.links.remove(lk)
    if not s.is_linked: s.default_value = val

def _mr(nt: Any, val_s: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    m = nt.nodes.new("ShaderNodeMapRange"); m.interpolation_type, m.clamp = "SMOOTHSTEP", True
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = float(f0), float(f1)
    m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val_s, m.inputs["Value"]); return m.outputs["Result"]

def _mm(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, val in ((0, a), (1, b)):
        if val is not None:
            nt.links.new(val, m.inputs[idx]) if hasattr(val, "node") else setattr(m.inputs[idx], "default_value", float(val))
    return m.outputs["Value"]

def _mix_float(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = "FLOAT", True
    nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac))
    for idx, val in ((2, a), (3, b)):
        nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", float(val))
    return nd.outputs[0]

def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX", name: str = "") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    if name: nd.name = name
    nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac))
    for idx, val in ((6, a), (7, b)):
        nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", val)
    return nd.outputs[2]

def _noise(nt: Any, vec_s: Any, scale: float, detail: float = 6.0, rough: float = 0.6, name: str = "") -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise")
    if name: nd.name = name
    nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = float(scale), float(detail), float(rough)
    nt.links.new(vec_s, nd.inputs["Vector"]); return nd.outputs["Fac"]

def _bump(nt: Any, h_s: Any, strength: float, dist: float, name: str, prev_n: Any = None) -> Any:
    b = nt.nodes.new("ShaderNodeBump"); b.name, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = name, float(strength), float(dist)
    nt.links.new(h_s, b.inputs["Height"])
    if prev_n is not None: nt.links.new(prev_n, b.inputs["Normal"])
    return b.outputs["Normal"]

def _find_packed_image(mat: Any, tokens: tuple[str, ...]) -> Any:
    seen: set[int] = set()
    def _walk(nt: Any) -> Any:
        if nt is None: return None
        pid = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if pid in seen: return None
        seen.add(pid)
        for nd in nt.nodes:
            if nd.type == "TEX_IMAGE" and getattr(nd, "image", None) is not None:
                if any(t in f"{nd.name} {nd.image.name}".lower() for t in tokens): return nd.image
            elif nd.type == "GROUP" and getattr(nd, "node_tree", None) is not None:
                if (hit := _walk(nd.node_tree)) is not None: return hit
        return None
    if (found := _walk(mat.node_tree if mat and mat.use_nodes else None)) is not None: return found
    return next((im for im in bpy.data.images if any(t in im.name.lower() for t in tokens)), None)


def _measure_face_landmarks(body: Any, eye_obj: Any) -> dict[str, Any]:
    """Measure evaluated nose tip, cheek apples, forehead, chin & eye bounds in body/rig local space."""
    lm: dict[str, Any] = {
        "nose_tip": (0.0, -0.1755, 1.6004), "cheek_l": (0.0390, -0.1430, 1.6100), "cheek_r": (-0.0390, -0.1430, 1.6100),
        "forehead": (0.0, -0.1570, 1.6601), "chin": (0.0, -0.1537, 1.5472),
        "eye_l": {"xmin": 0.0137, "xmax": 0.0452, "ymin": -0.1469, "ymax": -0.1214, "zmin": 1.6275, "zmax": 1.6576},
        "eye_r": {"xmin": -0.0452, "xmax": -0.0137, "ymin": -0.1469, "ymax": -0.1214, "zmin": 1.6275, "zmax": 1.6576},
    }
    try:
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        if body is not None and body.type == "MESH":
            ev = body.evaluated_get(deps); me = ev.to_mesh()
            try:
                hvs = [v.co for v in me.vertices if v.co.z > 1.50 and v.co.y < -0.05]
                if (nc := [v for v in hvs if abs(v.x) < 0.015 and 1.58 < v.z < 1.63]):
                    nv = min(nc, key=lambda v: v.y); lm["nose_tip"] = (0.0, float(nv.y), float(nv.z))
                if (cc := [v for v in hvs if 0.032 < v.x < 0.055 and 1.595 < v.z < 1.628]):
                    cv = min(cc, key=lambda v: v.y); lm["cheek_l"] = (float(cv.x), float(cv.y), float(cv.z)); lm["cheek_r"] = (-float(cv.x), float(cv.y), float(cv.z))
                if (fc := [v for v in hvs if abs(v.x) < 0.022 and 1.652 < v.z < 1.698]):
                    fv = min(fc, key=lambda v: v.y); lm["forehead"] = (0.0, float(fv.y), float(fv.z))
                if (ch := [v for v in hvs if abs(v.x) < 0.018 and 1.525 < v.z < 1.560]):
                    qv = min(ch, key=lambda v: v.y); lm["chin"] = (0.0, float(qv.y), float(qv.z))
            finally: ev.to_mesh_clear()
        if eye_obj is not None and eye_obj.type == "MESH":
            ev_e = eye_obj.evaluated_get(deps); me_e = ev_e.to_mesh()
            try:
                for key, pred in (("eye_l", lambda v: v.co.x > 0.0), ("eye_r", lambda v: v.co.x < 0.0)):
                    if (vs := [v.co for v in me_e.vertices if pred(v)]):
                        lm[key] = {"xmin": float(min(v.x for v in vs)), "xmax": float(max(v.x for v in vs)), "ymin": float(min(v.y for v in vs)), "ymax": float(max(v.y for v in vs)), "zmin": float(min(v.z for v in vs)), "zmax": float(max(v.z for v in vs))}
            finally: ev_e.to_mesh_clear()
    except Exception:
        pass
    return lm


def _sphere_falloff(nt: Any, obj_vec: Any, center: tuple[float, float, float], radius: float = 0.045) -> Any:
    """Pure Euclidean 3D spherical distance falloff (ZERO Cartesian box/axis planes)."""
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation, vm.inputs[1].default_value = "DISTANCE", center
    nt.links.new(obj_vec, vm.inputs[0])
    return _mr(nt, vm.outputs["Value"], 0.0, radius, 1.0, 0.0)


def warm_grade_mpfb_skin(nt: Any, diff_socket: Any, role: str = "body") -> Any:
    """Apply calibrated AgX warm skin Gamma + Hue/Saturation grading on a diffuse socket."""
    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
    gam.name, hsv.name = "Hero_AgX_Gamma", "Hero_AgX_HSV"
    gam.inputs["Gamma"].default_value = 1.18
    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = (
        (0.494, 1.08, 0.45) if role == "lips" else ((0.495, 1.05, 0.60) if role == "nails" else (0.497, 1.07, 0.51))
    )
    nt.links.new(diff_socket, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
    return hsv.outputs["Color"]


def _build_skin_material(mat: Any, diff_img: Any, sss_img: Any, tex_ref: Any, role: str, lm: dict[str, Any]) -> None:
    """Build cinema multi-scale AgX skin/ears/lips/nails shader (local-space + UV, ZERO box seams)."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    tc.object = tex_ref; uv_s, ov_s = tc.outputs["UV"], tc.outputs["Object"]
    tex_d = nt.nodes.new("ShaderNodeTexImage"); tex_d.name = "Hero_Skin_Diffuse"
    if diff_img is not None: tex_d.image = diff_img
    nt.links.new(uv_s, tex_d.inputs["Vector"])
    col_s = warm_grade_mpfb_skin(nt, tex_d.outputs["Color"], role)

    if role in ("body", "ears"):
        n_mot, n_frk = _noise(nt, ov_s, 38.0, 6.0, 0.62, "Hero_Dermal_Mottle"), _noise(nt, ov_s, 145.0, 8.0, 0.68, "Hero_Dermal_Freckle")
        pig_fac = _mm(nt, "MULTIPLY", _mr(nt, _mix_float(nt, 0.45, n_mot, n_frk), 0.28, 0.76, 0.0, 1.0), 0.14, clamp=True)
        col_s = _mix_rgba(nt, pig_fac, col_s, _mix_rgba(nt, 1.0, col_s, (0.74, 0.58, 0.49, 1.0), "MULTIPLY"), "MIX", "Hero_Dermal_Pigment_Mix")
        col_s = _mix_rgba(nt, _mm(nt, "MULTIPLY", n_mot, 0.06), col_s, _mix_rgba(nt, 1.0, col_s, (1.03, 0.99, 0.94, 1.0), "MULTIPLY"), "MIX", "Hero_Olive_Var_Mix")
        if role == "body":
            vasc = _mm(nt, "MAXIMUM", _sphere_falloff(nt, ov_s, lm["nose_tip"], 0.045),
                       _mm(nt, "MAXIMUM", _sphere_falloff(nt, ov_s, lm["cheek_l"], 0.045), _sphere_falloff(nt, ov_s, lm["cheek_r"], 0.045)))
            col_s = _mix_rgba(nt, _mm(nt, "MULTIPLY", vasc, 0.07, clamp=True), col_s,
                              _mix_rgba(nt, 1.0, col_s, (1.18, 0.90, 0.85, 1.0), "MULTIPLY"), "MIX", "Hero_Spherical_Vascular_Mix")
        else:
            col_s = _mix_rgba(nt, 0.08, col_s, _mix_rgba(nt, 1.0, col_s, (1.15, 0.91, 0.86, 1.0), "MULTIPLY"), "MIX", "Hero_Ear_Vascular_Mix")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "Hero_Skin_CavityAO", 8, True, 0.042
        col_s = _mix_rgba(nt, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.48, 1.0), _mix_rgba(nt, 1.0, col_s, (0.42, 0.26, 0.21, 1.0), "MULTIPLY"), col_s, "MIX", "Hero_CavityAO_Mix")

        # Dual-Frequency Local-Space Micro-Detail: fine Voronoi F1 pores (0.00018m) + subtle organic skin grain (Detail 8, Rough 0.65)
        vor_p = nt.nodes.new("ShaderNodeTexVoronoi"); vor_p.name, vor_p.feature, vor_p.inputs["Scale"].default_value = "Hero_Skin_Pores", "F1", 680.0
        nt.links.new(ov_s, vor_p.inputs["Vector"])
        pore_pit = _mr(nt, vor_p.outputs["Distance"], 0.0, 0.52, 0.0, 1.0)
        pore_h = _mix_float(nt, 0.22, pore_pit, _noise(nt, ov_s, 44.0, 4.0, 0.55, "Hero_Pore_Breakup"))
        n_pores = _bump(nt, pore_h, 0.16, 0.00018, "Hero_Bump_Pores")
        mp_g = nt.nodes.new("ShaderNodeMapping"); mp_g.name, mp_g.inputs["Scale"].default_value = "Hero_Grain_Map", (0.75, 1.25, 1.25)
        nt.links.new(ov_s, mp_g.inputs["Vector"])
        grain_h = _noise(nt, mp_g.outputs["Vector"], 165.0, 8.0, 0.65, "Hero_Skin_Grain")
        nt.links.new(_bump(nt, grain_h, 0.12, 0.00036, "Hero_Bump_Grain", n_pores), bsdf.inputs["Normal"])

        # Regional Oiliness / Specular Roughness Breakup (0.42 T-zone .. 0.54 matte cheek) + Peach-Fuzz Rim Sheen
        oil_base = _mix_float(nt, 0.28, _noise(nt, ov_s, 24.0, 5.0, 0.58, "Hero_Skin_OilBreakup"), grain_h)
        if role == "body":
            tzone = _mm(nt, "MAXIMUM", _sphere_falloff(nt, ov_s, lm["nose_tip"], 0.042),
                        _mm(nt, "MAXIMUM", _sphere_falloff(nt, ov_s, lm.get("forehead", (0.0, -0.1570, 1.6601)), 0.055),
                            _sphere_falloff(nt, ov_s, lm.get("chin", (0.0, -0.1537, 1.5472)), 0.030)))
            r_drv = _mm(nt, "SUBTRACT", oil_base, _mm(nt, "MULTIPLY", tzone, 0.36, True), True)
            nt.links.new(_mr(nt, r_drv, 0.12, 0.85, 0.42, 0.54), bsdf.inputs["Roughness"])
        else:
            nt.links.new(_mr(nt, oil_base, 0.15, 0.85, 0.44, 0.54), bsdf.inputs["Roughness"])
        for k, v in (("Specular IOR Level", 0.34), ("Coat Weight", 0.0), ("Coat Roughness", 0.35),
                     ("Sheen Weight", 0.14), ("Sheen Roughness", 0.55), ("Sheen Tint", (1.0, 0.88, 0.78, 1.0)),
                     ("Subsurface Weight", 0.28 if role == "body" else 0.31), ("Subsurface Radius", (1.0, 0.35, 0.20))):
            _set_in(bsdf, k, v)
        if sss_img is not None:
            tex_s, bw = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeRGBToBW"); tex_s.name, tex_s.image = "Hero_Skin_SSS", sss_img
            nt.links.new(uv_s, tex_s.inputs["Vector"]); nt.links.new(tex_s.outputs["Color"], bw.inputs["Color"])
            nt.links.new(_mr(nt, bw.outputs["Val"], 0.25, 0.50, 0.0065, 0.0110), bsdf.inputs["Subsurface Scale"])
        else: _set_in(bsdf, "Subsurface Scale", 0.0085)

    elif role == "lips":
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "Hero_Lip_AO", 8, True, 0.032
        col_s = _mix_rgba(nt, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.54, 1.0), _mix_rgba(nt, 1.0, col_s, (0.38, 0.21, 0.18, 1.0), "MULTIPLY"), col_s, "MIX", "Hero_Lip_AO_Mix")
        mp_l = nt.nodes.new("ShaderNodeMapping"); mp_l.inputs["Scale"].default_value = (95.0, 9.0, 9.0); nt.links.new(ov_s, mp_l.inputs["Vector"])
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 1.6, 3.2, 4.5
        nt.links.new(mp_l.outputs["Vector"], wv.inputs["Vector"])
        lip_grain = _noise(nt, ov_s, 180.0, 8.0, 0.65, "Hero_Lip_Grain")
        lip_h = _mix_float(nt, 0.45, wv.outputs["Fac"], _noise(nt, mp_l.outputs["Vector"], 1.3, 6.0, 0.65))
        nl1 = _bump(nt, lip_h, 0.22, 0.00038, "Hero_Lip_Crease_Bump")
        nt.links.new(_bump(nt, lip_grain, 0.08, 0.00020, "Hero_Lip_Grain_Bump", nl1), bsdf.inputs["Normal"])
        nt.links.new(_mr(nt, lip_h, 0.18, 0.82, 0.36, 0.50), bsdf.inputs["Roughness"])
        lip_moist = _mix_float(nt, 0.45, lip_h, _noise(nt, ov_s, 42.0, 4.0, 0.55, "Hero_Lip_MoistNoise"))
        nt.links.new(_mr(nt, lip_moist, 0.25, 0.80, 0.08, 0.24), bsdf.inputs["Coat Weight"])
        for k, v in (("Specular IOR Level", 0.42), ("Coat Roughness", 0.24), ("Coat IOR", 1.38), ("Sheen Weight", 0.05),
                     ("Sheen Roughness", 0.55), ("Sheen Tint", (1.0, 0.86, 0.80, 1.0)),
                     ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.35, 0.20)), ("Subsurface Scale", 0.0078)):
            _set_in(bsdf, k, v)
    else:
        is_n = role == "nails"
        for k, v in (("Roughness", 0.30 if is_n else 0.48), ("Specular IOR Level", 0.40 if is_n else 0.34), ("Coat Weight", 0.14 if is_n else 0.0),
                     ("Coat Roughness", 0.18 if is_n else 0.35), ("Sheen Weight", 0.0 if is_n else 0.12), ("Sheen Roughness", 0.55),
                     ("Subsurface Weight", 0.12 if is_n else 0.26), ("Subsurface Radius", (1.0, 0.35, 0.20)), ("Subsurface Scale", 0.0080)):
            _set_in(bsdf, k, v)

    if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    nt.links.new(col_s, bsdf.inputs["Base Color"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _upgrade_eyes(eye_obj: Any) -> list[str]:
    """Upgrade EnhancedEye: golden-hazel collarette filaments, sharp dark limbal ring, 0.025 shadow-floor & IOR 1.376 cornea."""
    if eye_obj is None: return []
    eye_obj.visible_shadow = False; upgraded: list[str] = []
    for sl in eye_obj.material_slots:
        mat = sl.material
        if mat is None or not mat.use_nodes or mat.node_tree is None: continue
        if mat.users > 1: mat = mat.copy(); sl.material = mat
        upgraded.append(mat.name)
        for nd in mat.node_tree.nodes:
            if nd.type != "GROUP" or getattr(nd, "node_tree", None) is None or "enhancedeye" not in f"{nd.name} {nd.label} {nd.node_tree.name}".lower():
                continue
            if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
            gnt = nd.node_tree; gnt.name = f"{eye_obj.name}_GoyalEnhancedEye"
            for k, v in (("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0)), ("IrisMajorColor", (0.145, 0.082, 0.022, 1.0)),
                         ("IrisMinorColor", (0.046, 0.024, 0.008, 1.0)), ("IrisSection4Color", (0.004, 0.003, 0.003, 1.0)),
                         ("IrisSection1End", 0.14), ("IrisSection2End", 0.78), ("IrisSection3End", 0.84),
                         ("IrisFeatureScale", 24.0), ("IrisClockwiseMult", 5.4), ("IrisRadialMult", 0.45), ("IrisBumpStrength", 0.36),
                         ("IrisToEyeWhiteRelation", 0.36), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("PupilSize", 0.24),
                         ("InnerLayerRoughness", 0.22), ("OuterLayerIOR", 1.376), ("OuterLayerRoughness", 0.015),
                         ("OuterLayerTransmission", 0.0), ("Clearcoat", 0.0), ("Clearcoat Roughness", 0.015)):
                _set_in(nd, k, v)
            ib, einfo, gout = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("EyeCoordinateInfo"), gnt.nodes.get("Group Output")
            csw, imain, psw = gnt.nodes.get("InnerOuterLayerColorSwitch"), gnt.nodes.get("IrisMain"), gnt.nodes.get("PupilIrisColorSwitch")
            if ib is not None:
                if csw is not None and (em_c := ib.inputs.get("Emission Color")) is not None:
                    for lk in list(em_c.links): gnt.links.remove(lk)
                    gnt.links.new(csw.outputs["Color"], em_c)
                _set_in(ib, "Emission Strength", 0.025, unlink=True); _set_in(ib, "Specular IOR Level", 0.24); _set_in(ib, "IOR", 1.376)
            if (old_lw := gnt.nodes.get("Layer Weight")) is not None:
                _set_in(old_lw, "Blend", 0.34)
            # Multi-layered iris upgrade: warm golden-hazel inner collarette filaments + sharp dark outer limbal ring
            if einfo is not None and imain is not None and psw is not None and (c2_p := psw.inputs.get("Color2")) is not None:
                for old in [x for x in gnt.nodes if x.name.startswith("Hero_Iris_")]: gnt.nodes.remove(old)
                for lk in list(c2_p.links): gnt.links.remove(lk)
                mp_f = gnt.nodes.new("ShaderNodeMapping"); mp_f.name, mp_f.inputs["Scale"].default_value = "Hero_Iris_FilMap", (2.4, 18.0, 1.0)
                gnt.links.new(einfo.outputs["Vector"], mp_f.inputs["Vector"])
                fil_s = _mr(gnt, _noise(gnt, mp_f.outputs["Vector"], 4.5, 7.0, 0.62, "Hero_Iris_FilNoise"), 0.36, 0.72, 0.0, 1.0)
                p_ir = einfo.outputs["PositionWithinIris"]
                col_ring = _mm(gnt, "MULTIPLY", _mr(gnt, p_ir, 0.24, 0.33, 0.0, 1.0), _mr(gnt, p_ir, 0.40, 0.62, 1.0, 0.0), True)
                col_w = _mm(gnt, "MULTIPLY", col_ring, _mm(gnt, "MULTIPLY", 0.68, _mm(gnt, "ADD", 0.35, _mm(gnt, "MULTIPLY", 0.65, fil_s, True), True), True), True)
                iris_c = _mix_rgba(gnt, col_w, imain.outputs["Color"], (0.34, 0.18, 0.036, 1.0), "MIX", "Hero_Iris_Collarette_Mix")
                limb_edge = _mm(gnt, "ADD", p_ir, _mm(gnt, "MULTIPLY", _mm(gnt, "SUBTRACT", fil_s, 0.5), 0.045))
                limb_w = _mr(gnt, limb_edge, 0.78, 0.93, 0.0, 0.88)
                iris_c = _mix_rgba(gnt, limb_w, iris_c, (0.004, 0.003, 0.0035, 1.0), "MIX", "Hero_Iris_Limbal_Mix")
                gnt.links.new(iris_c, c2_p)
            sw = gnt.nodes.get("IrisEyeWhiteColorSwitch")
            if sw is not None and einfo is not None and not any(x.name == "Hero_ScleraCorner_Mix" for x in gnt.nodes):
                if (c2_in := sw.inputs.get("Color2")) is not None and c2_in.is_linked:
                    orig_s = c2_in.links[0].from_socket; gnt.links.remove(c2_in.links[0])
                    cfac = _mr(gnt, einfo.outputs["NormalizedDistance"], 0.62, 1.0, 0.0, 0.14)
                    gnt.links.new(_mix_rgba(gnt, cfac, orig_s, (0.91, 0.74, 0.70, 1.0), "MIX", "Hero_ScleraCorner_Mix"), c2_in)
            if einfo is not None and ib is not None and gout is not None:
                for old in [x for x in gnt.nodes if x.name.startswith("Hero_Cornea_")]: gnt.nodes.remove(old)
                tr, gl, fr, lw, lp, gm, mx_o, mx_l, mx_s = (gnt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel", "ShaderNodeLayerWeight", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader"))
                for o_nd, nm in ((tr, "Hero_Cornea_Tr"), (gl, "Hero_Cornea_Gl"), (fr, "Hero_Cornea_Fr"), (lw, "Hero_Cornea_LW"), (lp, "Hero_Cornea_LP"), (gm, "Hero_Cornea_Gm"), (mx_o, "Hero_Cornea_OMix"), (mx_l, "Hero_Cornea_LMix"), (mx_s, "Hero_Cornea_ShadowMix")): o_nd.name = nm
                gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value, lw.inputs["Blend"].default_value = 0.015, 1.376, 0.34
                fres_mix = _mm(gnt, "MAXIMUM", fr.outputs["Fac"], _mm(gnt, "MULTIPLY", lw.outputs["Fresnel"], 0.85, True), True)
                cfac = _mm(gnt, "MULTIPLY", fres_mix, _mm(gnt, "MULTIPLY", lp.outputs["Is Camera Ray"], _mm(gnt, "SUBTRACT", 1.0, gm.outputs["Backfacing"], True), True), True)
                for a, b in ((cfac, mx_o.inputs[0]), (tr.outputs["BSDF"], mx_o.inputs[1]), (gl.outputs["BSDF"], mx_o.inputs[2]), (einfo.outputs["IsInRange"], mx_l.inputs[0]), (mx_o.outputs["Shader"], mx_l.inputs[1]), (ib.outputs["BSDF"], mx_l.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_s.inputs[0]), (mx_l.outputs["Shader"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2])): gnt.links.new(a, b)
                if (out_in := gout.inputs.get("BSDF")) is not None:
                    for lk in list(out_in.links): gnt.links.remove(lk)
                    gnt.links.new(mx_s.outputs["Shader"], out_in)
    return upgraded

def _bone_parent_head(obj: Any, rig: Any, local_origin: Vector) -> None:
    bname = "head" if (rig and "head" in rig.data.bones) else ("DEF-spine.006" if (rig and "DEF-spine.006" in rig.data.bones) else None)
    if rig is None or bname is None: obj.location = local_origin; return
    target_w = rig.matrix_world @ Matrix.Translation(local_origin)
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bname
    obj.matrix_parent_inverse, obj.matrix_basis = Matrix.Identity(4), Matrix.Identity(4)
    bpy.context.view_layer.update(); obj.matrix_parent_inverse = obj.matrix_world.inverted() @ target_w; bpy.context.view_layer.update()

def _build_tear_meniscus(rig: Any, col: Any, lm: dict[str, Any]) -> list[Any]:
    """Build 0.8mm curved wet lower-lid tear meniscus meshes bone-parented to head (TIR & shadow-ray safe)."""
    for nm in ("GoyalHero_TearMeniscus_L", "GoyalHero_TearMeniscus_R"):
        if (old := bpy.data.objects.get(nm)) is not None:
            me_old = old.data; bpy.data.objects.remove(old, do_unlink=True)
            if me_old is not None and me_old.users == 0: bpy.data.meshes.remove(me_old)
    mat = bpy.data.materials.get("Mat_GoyalHero_TearMeniscus") or bpy.data.materials.new("Mat_GoyalHero_TearMeniscus")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tr, lp, gm, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMixShader"))
    for k, v in (("Base Color", (1.0, 1.0, 1.0, 1.0)), ("Roughness", 0.015), ("IOR", 1.333), ("Transmission Weight", 0.96), ("Specular IOR Level", 0.50), ("Coat Weight", 0.25), ("Coat Roughness", 0.01)): _set_in(bsdf, k, v)
    bypass = _mm(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], gm.outputs["Backfacing"], True)
    for a, b in ((bypass, mx.inputs[0]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    objs: list[Any] = []
    for side, sgn, ekey in (("L", 1.0, "eye_l"), ("R", -1.0, "eye_r")):
        eb = lm[ekey]; x_in, x_out = min(abs(eb["xmin"]), abs(eb["xmax"])) + 0.0038, max(abs(eb["xmin"]), abs(eb["xmax"])) - 0.0028
        y_front, z_low, n_steps, r_segs = eb["ymin"] + 0.0009, 0.5 * (eb["zmin"] + eb["zmax"]) - 0.0044, 28, 14
        pts = [Vector((sgn * (x_in + (x_out - x_in) * (t := i / n_steps)), y_front + 0.0072 * ((2.0 * t - 1.0) ** 2) - 0.0006 * (s := max(0.0, math.sin(math.pi * t))), z_low - 0.0018 * (s ** 0.85))) for i in range(n_steps + 1)]
        mid = sum(pts, Vector()) / len(pts); me = bpy.data.meshes.new(f"GoyalHero_TearMeniscus_{side}_Mesh"); me.materials.append(mat); bm, rings = bmesh.new(), []
        for i, pt in enumerate(pts):
            rad = 0.00040 * (0.35 + 0.65 * (max(0.0, math.sin(math.pi * i / n_steps)) ** 0.5))
            tan = (pts[min(n_steps, i + 1)] - pts[max(0, i - 1)]).normalized(); n1 = tan.cross(Vector((0.0, -1.0, 0.0))).normalized(); n2 = tan.cross(n1).normalized()
            rings.append([bm.verts.new((pt - mid) + (n1 * math.cos(2.0 * math.pi * k / r_segs) + n2 * math.sin(2.0 * math.pi * k / r_segs)) * rad) for k in range(r_segs)])
        for i in range(n_steps):
            for k in range(r_segs): bm.faces.new((rings[i][k], rings[i][(k + 1) % r_segs], rings[i + 1][(k + 1) % r_segs], rings[i + 1][k])).smooth = True
        bm.faces.new(list(reversed(rings[0]))).smooth = True; bm.faces.new(rings[-1]).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"GoyalHero_TearMeniscus_{side}", me); col.objects.link(ob); _bone_parent_head(ob, rig, mid); ob.visible_shadow = False
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
        objs.append(ob)
    return objs

def build_goyal_hero_skin_and_eyes(body: Any, rig: Any, col: Any, local_root: Any, eye_obj: Any = None) -> dict[str, Any]:
    """Build photoreal multi-scale AgX dermal skin, moist micro-creased lips, hazel-amber wet eyes & 0.8mm tear meniscus."""
    pool = list(col.objects) if col is not None else list(bpy.data.objects)
    if eye_obj is None:
        eye_obj = next((o for o in pool if o.type == "MESH" and "high-poly" in o.name.lower()), None) or next(
            (o for o in bpy.data.objects if o.type == "MESH" and "eye" in o.name.lower() and not any(x in o.name.lower() for x in ("brow", "lash"))), None)
    for o in set(pool) | set(bpy.data.objects):
        if "lash" in o.name.lower() and hasattr(o, "visible_shadow"): o.visible_shadow = False
    landmarks, tex_ref, skin_mats = _measure_face_landmarks(body, eye_obj), (body if body is not None else local_root), []
    if body is not None and hasattr(body, "material_slots"):
        for sl in body.material_slots:
            if (mat := sl.material) is None: continue
            if mat.users > 1: mat = mat.copy(); sl.material = mat
            diff_img, sss_img, low = _find_packed_image(mat, ("diffuse", "middleage")), _find_packed_image(mat, ("sss",)), mat.name.lower()
            role = "lips" if "lip" in low else ("ears" if "ear" in low else ("nails" if "nail" in low else ("other" if ("nipple" in low or "genital" in low) else "body")))
            _build_skin_material(mat, diff_img, sss_img, tex_ref, role, landmarks); skin_mats.append(mat.name)
    eye_mats, tear_objs = _upgrade_eyes(eye_obj), _build_tear_meniscus(rig, col, landmarks)
    return {"skin_mats": skin_mats, "eye_mats": eye_mats, "tear_objs": tear_objs, "eye_obj": eye_obj, "landmarks": landmarks}
