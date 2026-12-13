"""pistol_mat_cloth.py — Real Poly Haven woven-fabric PBR cloth (linen / denim twill) + procedural hair/boot/cap cloth (<= 200 lines).

`build_fabric_pbr` loads real 2K CC0 albedo/roughness/displacement/AO maps (box-projected in local space, luminance-only so the
weave is tinted to any garment colour), layers fold-scale macro variation, Principled `Sheen` + local AO and a micro weave bump.
Helpers live in `pistol_materials` (lazy import: that module imports this one at load time).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def build_cloth_mat(
    name: str, root: Any, c_lo: RGBA, c_hi: RGBA, rough: float = 0.84, sheen: float = 0.42,
    w_scale: float = 420.0, vec_scale: VEC3 | None = None, bump_s: float = 0.34, bump_d: float = 0.0012, twill: bool = False,
    spec: float | None = None,
) -> bpy.types.Material:
    """Procedural multi-scale weave (hair / boots / cap / fallback when real fabric maps are unavailable)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    vec = PM._obj_vec(nt, root, vec_scale)
    wv = PM._mix(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=PM._noise(nt, vec, 28.0, 5.0, 0.58), b_sock=PM._mix(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=PM._noise(nt, vec, 160.0, 6.0, 0.62), b_sock=PM._noise(nt, vec, w_scale, 7.0, 0.66)))
    if twill:
        tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
        tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 240.0, 1.4
        nt.links.new(vec, tw.inputs["Vector"]); wv = PM._mix(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=wv, b_sock=tw.outputs["Fac"])
    nt.links.new(PM._mix(nt, "RGBA", wv, c_lo, c_hi), bsdf.inputs["Base Color"])
    sp_val = spec if spec is not None else (0.30 if sheen == 0.0 else 0.20)
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), rough), (("Specular IOR Level", "Specular"), sp_val), (("Coat Weight",), 0.0), (("Sheen Weight",), sheen)))
    PM._chain_bump(nt, wv, bsdf, bump_s, bump_d)
    PM._apply_local_ao(nt, bsdf, (c_lo[0] * 0.32, c_lo[1] * 0.32, c_lo[2] * 0.32, 1.0), dist=0.038)
    return mat


def build_fabric_pbr(
    name: str, root: Any, asset_id: str, c_lo: RGBA, c_hi: RGBA, uv_scale: float = 5.0,
    rough_mult: float = 1.0, sheen: float = 0.40, bump_s: float = 0.48, bump_d: float = 0.0018, fold_amp: float = 0.26,
    normal_s: float = 0.45, twill: bool = False, r_lo: float = 0.84, r_hi: float = 0.92,
) -> bpy.types.Material:
    """Real woven fabric: box-projected local-space Poly Haven weave + cotton/twill micro-weave bump & sheen."""
    import pistol_materials as PM
    _ = (rough_mult, normal_s)
    maps = PM._fetch_pbr_maps("polyhaven", asset_id, "2k")
    if "albedo" not in maps:
        return build_cloth_mat(name, root, c_lo, c_hi, 0.5 * (r_lo + r_hi), sheen, 460.0, None, bump_s, bump_d, twill=twill, spec=0.14)
    mat, nt, bsdf = PM._new_mat(name)
    box_vec = PM._obj_vec(nt, root, (uv_scale, uv_scale, uv_scale))

    def _tex(key: str) -> Any:
        ti = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(maps[key]), check_existing=True)
        img.colorspace_settings.name = "sRGB" if key == "albedo" else "Non-Color"
        ti.image, ti.projection, ti.projection_blend = img, "BOX", 0.25
        nt.links.new(box_vec, ti.inputs["Vector"])
        return ti.outputs["Color"]

    w_vec = PM._obj_vec(nt, root)
    if twill:
        tw1, tw2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        for w, sc, dst in ((tw1, 225.0, 0.85), (tw2, 115.0, 1.15)):
            w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", sc, dst
            nt.links.new(w_vec, w.inputs["Vector"])
        micro_w = PM._mix(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=PM._mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=tw1.outputs["Fac"], b_sock=tw2.outputs["Fac"]), b_sock=PM._noise(nt, w_vec, 320.0, 7.0, 0.68))
    else:
        wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        for w, d in ((wx, "X"), (wy, "Z")):
            w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, 180.0, 0.9
            nt.links.new(w_vec, w.inputs["Vector"])
        micro_w = PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=PM._mix(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"]), b_sock=PM._noise(nt, w_vec, 340.0, 7.0, 0.68))

    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(_tex("albedo"), bw.inputs["Color"])
    weave = PM._mix(nt, "FLOAT", 0.54 if twill else 0.35, 0.5, 0.5, a_sock=PM._map_range(nt, bw.outputs["Val"], 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), b_sock=micro_w)
    fold = PM._noise(nt, PM._obj_vec(nt, root, (22.0, 22.0, 22.0)), 1.0, detail=4.0, rough=0.55)
    tint = PM._mix(nt, "RGBA", weave, c_lo, c_hi)
    shade = PM._mix(nt, "FLOAT", fold_amp, 1.0, 0.0, b_sock=fold)
    col = nt.nodes.new("ShaderNodeMix"); col.data_type, col.blend_type = "RGBA", "MULTIPLY"
    col.inputs[0].default_value = 1.0
    nt.links.new(tint, col.inputs[6])
    mono = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"): nt.links.new(PM._map_range(nt, shade, 0.0, 1.0, 0.68, 1.0), mono.inputs[ch])
    nt.links.new(mono.outputs["Color"], col.inputs[7])
    nt.links.new(col.outputs[2], bsdf.inputs["Base Color"])

    r_src = _tex("roughness") if "roughness" in maps else micro_w
    nt.links.new(PM._map_range(nt, r_src, 0.0, 1.0, r_lo, r_hi), bsdf.inputs["Roughness"])
    # Tint grazing cotton sheen to match garment hue (prevents white/coral wash on crimson cap & pale glare on olive sleeves!)
    sh_tint = (min(1.0, c_hi[0] * 3.4 + 0.12), min(1.0, c_hi[1] * 3.4 + 0.08), min(1.0, c_hi[2] * 3.4 + 0.08), 1.0)
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12 if twill else 0.14), (("Coat Weight",), 0.0), (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.52), (("Sheen Tint",), sh_tint)))

    h_key = "displacement" if "displacement" in maps else ("roughness" if "roughness" in maps else None)
    h_sock = PM._mix(nt, "FLOAT", 0.62 if twill else 0.45, 0.5, 0.5, a_sock=_tex(h_key), b_sock=micro_w) if h_key else micro_w
    PM._chain_bump(nt, h_sock, bsdf, bump_s, bump_d)
    PM._apply_local_ao(nt, bsdf, (c_lo[0] * 0.28, c_lo[1] * 0.28, c_lo[2] * 0.28, 1.0), dist=0.038)
    return mat


def build_cap_burn_mat(name: str, root: Any) -> bpy.types.Material:
    """Radial UV alpha-feathered charred bullet-puncture core + crisp 3-4mm dark radial soot scorch halo (shadow bypassed)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    soot = PM._noise(nt, PM._obj_vec(nt, root, (260.0, 260.0, 260.0)), 6.0, detail=8.0, rough=0.75)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep.inputs["Vector"])
    u_rad = sep.outputs["X"]
    u_jit = PM._math(nt, "ADD", u_rad, PM._map_range(nt, soot, 0.0, 1.0, -0.075, 0.075))
    # Solid pitch-black core (u <= 0.48) + distinct 3-4mm dark charred radial scorch ring (u = 0.48..0.95 -> Alpha 0.0)
    halo_fade = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, u_jit, 0.48, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    edge_kill = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, u_rad, 0.88, 0.99, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = PM._math(nt, "MULTIPLY", halo_fade, edge_kill, clamp=True)
    core_to_soot = PM._map_range(nt, u_rad, 0.46, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    soot_col = PM._mix(nt, "RGBA", soot, (0.004, 0.002, 0.002, 1.0), (0.016, 0.005, 0.004, 1.0))
    nt.links.new(PM._mix(nt, "RGBA", core_to_soot, (0.001, 0.001, 0.0012, 1.0), (0.010, 0.004, 0.003, 1.0), b_sock=soot_col), bsdf.inputs["Base Color"])
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.97), (("Specular IOR Level", "Specular"), 0.01), (("Coat Weight",), 0.0)))
    PM._chain_bump(nt, soot, bsdf, 0.42, 0.0009)
    tr, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_a.inputs[2])
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(mx_a.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_brow_hair_mat(name: str, root: Any) -> bpy.types.Material:
    """Soft natural dark-espresso eyebrow/lash hair shader (fine strand breakup + soft sheen, never solid black tape)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    vec = PM._obj_vec(nt, root, (42.0, 8.0, 14.0))
    strands = PM._mix(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=PM._noise(nt, vec, 24.0, 7.0, 0.68), b_sock=PM._noise(nt, PM._obj_vec(nt, root), 520.0, 6.0, 0.62))
    nt.links.new(PM._mix(nt, "RGBA", strands, (0.048, 0.030, 0.018, 1.0), (0.105, 0.068, 0.042, 1.0)), bsdf.inputs["Base Color"])
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.92), (("Specular IOR Level", "Specular"), 0.08), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.34), (("Sheen Roughness",), 0.55), (("Sheen Tint",), (0.38, 0.26, 0.18, 1.0))))
    PM._chain_bump(nt, strands, bsdf, 0.52, 0.0012)
    return mat



