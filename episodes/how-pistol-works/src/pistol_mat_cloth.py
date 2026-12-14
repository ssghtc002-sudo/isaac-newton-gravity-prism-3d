"""pistol_mat_cloth.py — Photoreal Beat-4 Dummy Skin, Anisotropic Hair, Optical Lenses, 2K Cloth, Twill Cap & Range Berm (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def build_cloth_mat(
    name: str, root: Any, c_lo: RGBA, c_hi: RGBA, rough: float = 0.84, sheen: float = 0.42,
    w_scale: float = 420.0, vec_scale: VEC3 | None = None, bump_s: float = 0.34, bump_d: float = 0.0012, twill: bool = False,
    spec: float | None = None,
) -> bpy.types.Material:
    """Procedural multi-scale weave (boots / strap / stitch / fallback when real fabric maps are unavailable)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    vec = PM._obj_vec(nt, root, vec_scale)
    wv = PM._mix(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=PM._noise(nt, vec, 28.0, 5.0, 0.58), b_sock=PM._mix(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=PM._noise(nt, vec, 160.0, 6.0, 0.62), b_sock=PM._noise(nt, vec, w_scale, 7.0, 0.66)))
    if twill:
        tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "X"
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0.0, math.radians(45.0), 0.0)
        nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tw.inputs["Vector"])
        tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 680.0, 0.35
        wv = PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=wv, b_sock=tw.outputs["Fac"])
    nt.links.new(PM._mix(nt, "RGBA", wv, c_lo, c_hi), bsdf.inputs["Base Color"])
    sp_val = spec if spec is not None else (0.30 if sheen == 0.0 else 0.16)
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), rough), (("Specular IOR Level", "Specular"), sp_val), (("Coat Weight",), 0.0), (("Sheen Weight",), sheen)))
    PM._chain_bump(nt, wv, bsdf, bump_s, bump_d)
    PM._apply_local_ao(nt, bsdf, (c_lo[0] * 0.32, c_lo[1] * 0.32, c_lo[2] * 0.32, 1.0), dist=0.038)
    return mat


def build_fabric_pbr(
    name: str, root: Any, asset_id: str, c_lo: RGBA, c_hi: RGBA, uv_scale: float = 24.0,
    rough_mult: float = 1.0, sheen: float = 0.45, bump_s: float = 0.62, bump_d: float = 0.0013, fold_amp: float = 0.36,
    normal_s: float = 0.45, twill: bool = False, r_lo: float = 0.84, r_hi: float = 0.92, chest_decal: bool = False,
) -> bpy.types.Material:
    """Real 2K woven cotton-jersey (`twill=False`) or 45-deg diagonal cotton-twill (`twill=True`) with crisp HD weave & optional chest decal."""
    import pistol_materials as PM
    _ = (rough_mult, normal_s)
    maps = PM._fetch_pbr_maps("polyhaven", asset_id, "2k")
    if "albedo" not in maps:
        return build_cloth_mat(name, root, c_lo, c_hi, 0.5 * (r_lo + r_hi), sheen, 140.0, None, bump_s, bump_d, twill=twill, spec=0.12)
    mat, nt, bsdf = PM._new_mat(name)
    tc_b = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc_b.object = root
    mp_b = nt.nodes.new("ShaderNodeMapping")
    mp_b.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    if twill: mp_b.inputs["Rotation"].default_value = (0.0, math.radians(45.0), math.radians(18.0))
    nt.links.new(tc_b.outputs["Object"], mp_b.inputs["Vector"])

    def _tex(key: str) -> Any:
        ti = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(maps[key]), check_existing=True)
        img.colorspace_settings.name = "sRGB" if key == "albedo" else "Non-Color"
        ti.image, ti.projection, ti.projection_blend = img, "BOX", 0.25
        nt.links.new(mp_b.outputs["Vector"], ti.inputs["Vector"])
        return ti.outputs["Color"]

    w_vec = PM._obj_vec(nt, root)
    if twill:  # Crisp 45-deg diagonal cotton-twill wale (~2.1mm visible pitch at 1080x1920, zero Nyquist washout!)
        mp_tw = nt.nodes.new("ShaderNodeMapping")
        mp_tw.inputs["Rotation"].default_value = (0.0, math.radians(45.0), math.radians(14.0))
        nt.links.new(w_vec, mp_tw.inputs["Vector"])
        tw_w, tw_f = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        for w, d, sc, dst in ((tw_w, "X", 148.0, 0.28), (tw_f, "Z", 186.0, 0.22)):
            w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, sc, dst
            nt.links.new(mp_tw.outputs["Vector"], w.inputs["Vector"])
        tw_grid = PM._mix(nt, "FLOAT", 0.24, 0.5, 0.5, a_sock=tw_w.outputs["Fac"], b_sock=tw_f.outputs["Fac"])
        micro_w = PM._mix(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=tw_grid, b_sock=PM._noise(nt, w_vec, 320.0, 8.0, 0.72))
    else:  # Crisp woven cotton-jersey knit (~2.5mm visible rib + fine cotton slub fibers)
        wx, wz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        for w, d, sc in ((wx, "X", 116.0), (wz, "Z", 146.0)):
            w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, sc, 0.42
            nt.links.new(w_vec, w.inputs["Vector"])
        knit = PM._mix(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wz.outputs["Fac"])
        micro_w = PM._mix(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=knit, b_sock=PM._noise(nt, w_vec, 240.0, 9.0, 0.72))

    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(_tex("albedo"), bw.inputs["Color"])
    weave = PM._mix(nt, "FLOAT", 0.54 if twill else 0.52, 0.5, 0.5, a_sock=PM._map_range(nt, bw.outputs["Val"], 0.16, 0.86, 0.0, 1.0, "SMOOTHSTEP"), b_sock=micro_w)
    fold = PM._noise(nt, PM._obj_vec(nt, root, (16.0, 16.0, 16.0)), 1.0, detail=5.0, rough=0.58)
    tint = PM._mix(nt, "RGBA", weave, c_lo, c_hi)
    if chest_decal:  # Shader-projected 4-quadrant crash-test symbol (100% inherits cotton weave/bump/roughness, ZERO mesh clip!)
        tc_d = nt.nodes.new("ShaderNodeTexCoord"); tc_d.name = "ChestDecalCoord"
        if root is not None: tc_d.object = root
        sep_d = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_d.outputs["Object"], sep_d.inputs["Vector"])
        dx, dy, dz = sep_d.outputs["X"], sep_d.outputs["Y"], sep_d.outputs["Z"]
        r2 = PM._math(nt, "ADD", PM._math(nt, "MULTIPLY", dx, dx), PM._math(nt, "MULTIPLY", dz, dz))
        front_g = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, dy, 0.03, 0.07, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        disc_m = PM._math(nt, "MULTIPLY", PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, r2, 0.00134, 0.00145, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), front_g, clamp=True)
        quad = PM._map_range(nt, PM._math(nt, "MULTIPLY", dx, dz), -0.000018, 0.000018, 0.0, 1.0, "SMOOTHSTEP")
        c_blk = PM._mix(nt, "RGBA", weave, (0.012, 0.013, 0.015, 1.0), (0.025, 0.027, 0.031, 1.0))
        c_yel = PM._mix(nt, "RGBA", weave, (0.50, 0.36, 0.020, 1.0), (0.68, 0.50, 0.036, 1.0))
        dec_c = PM._mix(nt, "RGBA", quad, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=c_blk, b_sock=c_yel)
        tint = PM._mix(nt, "RGBA", disc_m, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=tint, b_sock=dec_c)

    shade = PM._mix(nt, "FLOAT", fold_amp, 1.0, 0.0, b_sock=fold)
    col = nt.nodes.new("ShaderNodeMix"); col.data_type, col.blend_type = "RGBA", "MULTIPLY"
    col.inputs[0].default_value = 1.0
    nt.links.new(tint, col.inputs[6])
    mono = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"): nt.links.new(PM._map_range(nt, shade, 0.0, 1.0, 0.66, 1.0), mono.inputs[ch])
    nt.links.new(mono.outputs["Color"], col.inputs[7])
    nt.links.new(col.outputs[2], bsdf.inputs["Base Color"])

    r_src = _tex("roughness") if "roughness" in maps else micro_w
    nt.links.new(PM._map_range(nt, r_src, 0.0, 1.0, r_lo, r_hi), bsdf.inputs["Roughness"])
    sh_tint = (min(1.0, c_hi[0] * 3.0 + 0.10), min(1.0, c_hi[1] * 3.0 + 0.08), min(1.0, c_hi[2] * 3.0 + 0.07), 1.0)
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.11 if twill else 0.12), (("Coat Weight",), 0.0), (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.50), (("Sheen Tint",), sh_tint)))

    h_key = "displacement" if "displacement" in maps else ("roughness" if "roughness" in maps else None)
    h_sock = PM._mix(nt, "FLOAT", 0.58 if twill else 0.56, 0.5, 0.5, a_sock=_tex(h_key), b_sock=micro_w) if h_key else micro_w
    PM._chain_bump(nt, h_sock, bsdf, bump_s, bump_d)
    PM._apply_local_ao(nt, bsdf, (c_lo[0] * 0.22, c_lo[1] * 0.22, c_lo[2] * 0.22, 1.0), dist=0.044)
    return mat


def build_rib_knit_mat(name: str, root: Any, c_lo: RGBA, c_hi: RGBA) -> bpy.types.Material:
    """Crisp 1x1 vertical ribbed sage-green cotton knit matched seamlessly to sleeve jersey albedo & sheen."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    rib = nt.nodes.new("ShaderNodeTexWave"); rib.wave_type, rib.bands_direction = "BANDS", "X"
    rib.inputs["Scale"].default_value, rib.inputs["Distortion"].default_value = 44.0, 0.28
    nt.links.new(tc.outputs["UV"], rib.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    seam_ao = PM._map_range(nt, sep.outputs["Y"], 0.0, 0.08, 0.90, 1.0, "SMOOTHSTEP")
    slub = PM._noise(nt, tc.outputs["Object"], 260.0, 8.0, 0.72)
    h_rib = PM._mix(nt, "FLOAT", 0.30, 0.5, 0.5, a_sock=rib.outputs["Fac"], b_sock=slub)
    base_c = PM._mix(nt, "RGBA", h_rib, c_lo, c_hi)
    nt.links.new(PM._mix(nt, "RGBA", seam_ao, (c_lo[0] * 0.82, c_lo[1] * 0.82, c_lo[2] * 0.82, 1.0), (0.0, 0.0, 0.0, 1.0), b_sock=base_c), bsdf.inputs["Base Color"])
    nt.links.new(PM._map_range(nt, h_rib, 0.0, 1.0, 0.84, 0.92), bsdf.inputs["Roughness"])
    sh_tint = (min(1.0, c_hi[0] * 3.0 + 0.10), min(1.0, c_hi[1] * 3.0 + 0.08), min(1.0, c_hi[2] * 3.0 + 0.07), 1.0)
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.42), (("Sheen Roughness",), 0.50), (("Sheen Tint",), sh_tint)))
    PM._chain_bump(nt, h_rib, bsdf, 0.56, 0.0012)
    PM._apply_local_ao(nt, bsdf, (c_lo[0] * 0.32, c_lo[1] * 0.32, c_lo[2] * 0.32, 1.0), dist=0.030)
    return mat


def build_cap_burn_mat(name: str, root: Any) -> bpy.types.Material:
    """100% YouTube-safe synthetic ballistic-polymer cavity: charred bore (u<0.36) + scorched polymer lip + charcoal soot halo (ZERO red/blood)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    soot = PM._noise(nt, PM._obj_vec(nt, root, (320.0, 320.0, 320.0)), 6.0, detail=9.0, rough=0.78)
    fray = PM._noise(nt, PM._obj_vec(nt, root, (850.0, 850.0, 850.0)), 4.0, detail=7.0, rough=0.72)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep.inputs["Vector"])
    u_rad = sep.outputs["X"]
    u_jit = PM._math(nt, "ADD", u_rad, PM._map_range(nt, soot, 0.0, 1.0, -0.09, 0.09))
    halo_fade = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, u_jit, 0.56, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    edge_kill = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, u_rad, 0.88, 0.99, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = PM._math(nt, "MULTIPLY", halo_fade, edge_kill, clamp=True)
    lip_w = PM._math(nt, "MULTIPLY", PM._map_range(nt, u_rad, 0.34, 0.46, 0.0, 1.0, "SMOOTHSTEP"), PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, u_rad, 0.54, 0.68, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    lip_col = PM._mix(nt, "RGBA", fray, (0.016, 0.014, 0.013, 1.0), (0.058, 0.048, 0.038, 1.0))
    soot_col = PM._mix(nt, "RGBA", soot, (0.004, 0.004, 0.005, 1.0), (0.022, 0.020, 0.018, 1.0))
    outer_c = PM._mix(nt, "RGBA", PM._map_range(nt, u_rad, 0.38, 0.72, 0.0, 1.0, "SMOOTHSTEP"), (0.0008, 0.0008, 0.0010, 1.0), (0.0, 0.0, 0.0, 1.0), b_sock=soot_col)
    nt.links.new(PM._mix(nt, "RGBA", lip_w, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=outer_c, b_sock=lip_col), bsdf.inputs["Base Color"])
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.03), (("Coat Weight",), 0.0)))
    PM._chain_bump(nt, PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=soot, b_sock=fray), bsdf, 0.62, 0.0014)
    tr, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_a.inputs[2])
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(mx_a.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_brow_hair_mat(name: str, root: Any) -> bpy.types.Material:
    """Rich dark-brown synthetic eyebrow hair strands clearly readable above glasses frames + soft tips & shadow bypass."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_x, v_y = sep.outputs["X"], sep.outputs["Y"]
    mp_uv = nt.nodes.new("ShaderNodeMapping"); mp_uv.inputs["Scale"].default_value = (28.0, 1.8, 1.0)
    nt.links.new(tc.outputs["UV"], mp_uv.inputs["Vector"])
    n_st = PM._noise(nt, mp_uv.outputs["Vector"], 1.6, 7.0, 0.72)
    rnd_a = nt.nodes.new("ShaderNodeAttribute"); rnd_a.attribute_name = "StrandRand"
    feath_a = nt.nodes.new("ShaderNodeAttribute"); feath_a.attribute_name = "BrowFeather"
    strands = PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n_st, b_sock=rnd_a.outputs["Fac"])
    nt.links.new(PM._mix(nt, "RGBA", strands, (0.014, 0.008, 0.0045, 1.0), (0.044, 0.024, 0.012, 1.0)), bsdf.inputs["Base Color"])
    PM._set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.46), (("Specular IOR Level", "Specular"), 0.30), (("Anisotropic",), 0.60), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.22), (("Sheen Roughness",), 0.48), (("Sheen Tint",), (0.28, 0.17, 0.10, 1.0))))
    PM._chain_bump(nt, n_st, bsdf, 0.68, 0.0011)
    has_uv = PM._map_range(nt, PM._math(nt, "ADD", u_x, v_y), 0.001, 0.02, 0.0, 1.0)
    du = PM._math(nt, "ABSOLUTE", PM._math(nt, "SUBTRACT", u_x, v1=0.5))
    side_a = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, PM._math(nt, "ADD", du, PM._map_range(nt, n_st, 0.0, 1.0, -0.08, 0.08)), 0.22, 0.49, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    tip_a = PM._math(nt, "MULTIPLY", PM._map_range(nt, v_y, 0.0, 0.14, 0.25, 1.0, "SMOOTHSTEP"), PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, PM._math(nt, "ADD", v_y, PM._map_range(nt, n_st, 0.0, 1.0, -0.10, 0.10)), 0.64, 0.99, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    wisp_a = PM._map_range(nt, n_st, 0.12, 0.46, 0.42, 1.0, "SMOOTHSTEP")
    card_a = PM._math(nt, "MULTIPLY", PM._math(nt, "MULTIPLY", side_a, tip_a, clamp=True), PM._math(nt, "MULTIPLY", wisp_a, feath_a.outputs["Fac"], clamp=True), clamp=True)
    alpha = PM._mix(nt, "FLOAT", has_uv, 0.85, 1.0, b_sock=PM._math(nt, "MULTIPLY", card_a, v1=0.96, clamp=True))
    tr, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_a.inputs[2])
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(mx_a.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_hair_mat(name: str, root: Any) -> bpy.types.Material:
    """Dark-brown anisotropic hair: solid base scalp cap (UV.x>1.5) + feathered layered hair-strand cards (UV.x<=1)."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_x, v_y = sep.outputs["X"], sep.outputs["Y"]
    mp_s = nt.nodes.new("ShaderNodeMapping"); mp_s.inputs["Scale"].default_value = (36.0, 2.6, 1.0)
    nt.links.new(tc.outputs["UV"], mp_s.inputs["Vector"])
    mp_f = nt.nodes.new("ShaderNodeMapping"); mp_f.inputs["Scale"].default_value = (96.0, 5.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp_f.inputs["Vector"])
    n_st = PM._noise(nt, mp_s.outputs["Vector"], 1.4, 7.0, 0.68)
    n_fn = PM._noise(nt, mp_f.outputs["Vector"], 1.6, 6.0, 0.72)
    strands = PM._mix(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=n_st, b_sock=n_fn)
    c_root = PM._mix(nt, "RGBA", strands, (0.009, 0.005, 0.0028, 1.0), (0.024, 0.013, 0.0068, 1.0))
    c_tip = PM._mix(nt, "RGBA", strands, (0.014, 0.008, 0.0042, 1.0), (0.036, 0.020, 0.0105, 1.0))
    nt.links.new(PM._mix(nt, "RGBA", PM._map_range(nt, v_y, 0.08, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=c_root, b_sock=c_tip), bsdf.inputs["Base Color"])
    nt.links.new(PM._map_range(nt, strands, 0.15, 0.85, 0.44, 0.56), bsdf.inputs["Roughness"])
    PM._set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.22), (("Anisotropic",), 0.68),
        (("Anisotropic Rotation",), 0.25), (("Coat Weight", "Clearcoat"), 0.0), (("Coat Roughness", "Clearcoat Roughness"), 0.32),
        (("Sheen Weight",), 0.08), (("Sheen Roughness",), 0.50), (("Sheen Tint",), (0.14, 0.08, 0.05, 1.0)),
    ))
    PM._chain_bump(nt, strands, bsdf, 0.78, 0.0014)
    du = PM._math(nt, "ABSOLUTE", PM._math(nt, "SUBTRACT", u_x, v1=0.5))
    side_a = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, PM._math(nt, "ADD", du, PM._map_range(nt, n_st, 0.0, 1.0, -0.14, 0.14)), 0.26, 0.49, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    tip_a = PM._math(nt, "SUBTRACT", v0=1.0, s1=PM._map_range(nt, PM._math(nt, "ADD", v_y, PM._map_range(nt, n_st, 0.0, 1.0, -0.14, 0.14)), 0.68, 0.98, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisp_a = PM._map_range(nt, n_st, 0.18, 0.50, 0.38, 1.0, "SMOOTHSTEP")
    card_a = PM._math(nt, "MULTIPLY", PM._math(nt, "MULTIPLY", side_a, tip_a, clamp=True), wisp_a, clamp=True)
    alpha = PM._mix(nt, "FLOAT", PM._map_range(nt, u_x, 1.5, 1.8, 0.0, 1.0), 0.0, 1.0, a_sock=card_a)
    tr, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_a.inputs[2])
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(mx_a.outputs["Shader"], mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_skin_mat(name: str, root: Any) -> bpy.types.Material:
    """Photoreal AgX warm skin: Gamma(1.16)->HSV(0.495,1.16,0.80), Roughness 0.44, Spec 0.38, SSS 0.28 RANDOM_WALK_SKIN."""
    import pistol_materials as PM
    mat, nt, bsdf = PM._new_mat(name)
    vec = PM._obj_vec(nt, root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 195.0
    if "Smoothness" in vor.inputs: vor.inputs["Smoothness"].default_value = 0.18
    nt.links.new(vec, vor.inputs["Vector"])
    n_micro = PM._noise(nt, vec, 290.0, 9.0, 0.74)
    n_mottle = PM._noise(nt, vec, 36.0, 7.0, 0.66)
    n_macro = PM._noise(nt, vec, 10.0, 4.0, 0.56)
    pores = PM._mix(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=n_micro)
    tone = PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n_mottle, b_sock=n_macro)

    base_sk = PM._mix(nt, "RGBA", tone, (0.215, 0.104, 0.058, 1.0), (0.375, 0.198, 0.120, 1.0))
    blush_a = nt.nodes.new("ShaderNodeAttribute"); blush_a.attribute_name = "BlushMask"
    jaw_a = nt.nodes.new("ShaderNodeAttribute"); jaw_a.attribute_name = "JawMask"
    lip_a = nt.nodes.new("ShaderNodeAttribute"); lip_a.attribute_name = "LipMask"
    tz_a = nt.nodes.new("ShaderNodeAttribute"); tz_a.attribute_name = "TZoneMask"
    with_blush = PM._mix(nt, "RGBA", PM._math(nt, "MULTIPLY", blush_a.outputs["Fac"], v1=0.82, clamp=True), (0.0, 0.0, 0.0, 1.0), (0.400, 0.115, 0.072, 1.0), a_sock=base_sk)
    with_jaw = PM._mix(nt, "RGBA", PM._math(nt, "MULTIPLY", jaw_a.outputs["Fac"], v1=0.45, clamp=True), (0.0, 0.0, 0.0, 1.0), (0.185, 0.102, 0.066, 1.0), a_sock=with_blush)
    gm_sk = nt.nodes.new("ShaderNodeGamma"); gm_sk.inputs["Gamma"].default_value = 1.16
    hsv_sk = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_sk.inputs["Hue"].default_value, hsv_sk.inputs["Saturation"].default_value, hsv_sk.inputs["Value"].default_value = 0.495, 1.16, 0.80
    nt.links.new(with_jaw, gm_sk.inputs["Color"]); nt.links.new(gm_sk.outputs["Color"], hsv_sk.inputs["Color"])
    lip_col = PM._mix(nt, "RGBA", n_micro, (0.235, 0.058, 0.052, 1.0), (0.340, 0.096, 0.084, 1.0))
    nt.links.new(PM._mix(nt, "RGBA", lip_a.outputs["Fac"], (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=hsv_sk.outputs["Color"], b_sock=lip_col), bsdf.inputs["Base Color"])

    r_base = PM._map_range(nt, PM._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n_mottle, b_sock=pores), 0.18, 0.84, 0.42, 0.48)
    r_tz = PM._mix(nt, "FLOAT", tz_a.outputs["Fac"], 0.44, 0.40, a_sock=r_base)
    nt.links.new(PM._mix(nt, "FLOAT", lip_a.outputs["Fac"], 0.44, 0.29, a_sock=r_tz), bsdf.inputs["Roughness"])
    PM._set_bsdf(bsdf, (
        (("Specular IOR Level", "Specular"), 0.38), (("Coat Weight", "Clearcoat"), 0.0), (("Coat Roughness", "Clearcoat Roughness"), 0.28),
        (("Subsurface Weight",), 0.28), (("Subsurface Radius",), (1.0, 0.35, 0.20)), (("Subsurface Scale",), 0.0072),
        (("Subsurface Anisotropy",), 0.25),
    ))
    if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    lip_w = nt.nodes.new("ShaderNodeTexWave"); lip_w.wave_type, lip_w.bands_direction = "BANDS", "X"
    lip_w.inputs["Scale"].default_value, lip_w.inputs["Distortion"].default_value = 185.0, 1.6
    nt.links.new(vec, lip_w.inputs["Vector"])
    PM._chain_bump(nt, n_mottle, bsdf, 0.28, 0.00075)
    PM._chain_bump(nt, pores, bsdf, 0.58, 0.00072)
    PM._chain_bump(nt, PM._math(nt, "MULTIPLY", lip_w.outputs["Fac"], lip_a.outputs["Fac"], clamp=True), bsdf, 0.28, 0.00048)
    PM._apply_local_ao(nt, bsdf, (0.078, 0.032, 0.017, 1.0), dist=0.018)
    return mat


def build_glasses_mats(root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Crystal-clear anti-reflective lenses (`94-97% Transparent` facing camera, subtle grazing AR rim, ZERO white blotches!)."""
    import pistol_materials as PM
    m_gl, nt_g, bsdf_g = PM._new_mat("Mat_Pistol_Dummy_Glasses"); nt_g.nodes.remove(bsdf_g)
    out_g = next(n for n in nt_g.nodes if n.type == "OUTPUT_MATERIAL")
    tr_g, gl_g, lw_g = nt_g.nodes.new("ShaderNodeBsdfTransparent"), nt_g.nodes.new("ShaderNodeBsdfGlossy"), nt_g.nodes.new("ShaderNodeLayerWeight")
    tr_g.inputs["Color"].default_value = (0.985, 0.992, 0.996, 1.0)
    gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value = (0.76, 0.95, 0.92, 1.0), 0.012
    lw_g.inputs["Blend"].default_value = 0.25
    graz = PM._math(nt_g, "POWER", lw_g.outputs["Facing"], v1=3.2, clamp=True)
    refl_fac = PM._map_range(nt_g, graz, 0.0, 1.0, 0.025, 0.16)
    mx_ar, lp, tr_s, mx_s = nt_g.nodes.new("ShaderNodeMixShader"), nt_g.nodes.new("ShaderNodeLightPath"), nt_g.nodes.new("ShaderNodeBsdfTransparent"), nt_g.nodes.new("ShaderNodeMixShader")
    nt_g.links.new(refl_fac, mx_ar.inputs["Fac"]); nt_g.links.new(tr_g.outputs["BSDF"], mx_ar.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_ar.inputs[2])
    nt_g.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt_g.links.new(mx_ar.outputs["Shader"], mx_s.inputs[1]); nt_g.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2])
    nt_g.links.new(mx_s.outputs["Shader"], out_g.inputs["Surface"])

    m_fr, nt_f, bsdf_f = PM._new_mat("Mat_Pistol_Dummy_GlassesFrame")
    n_f = PM._noise(nt_f, PM._obj_vec(nt_f, root), 420.0, 5.0, 0.55)
    nt_f.links.new(PM._mix(nt_f, "RGBA", n_f, (0.014, 0.016, 0.020, 1.0), (0.024, 0.027, 0.033, 1.0)), bsdf_f.inputs["Base Color"])
    PM._set_bsdf(bsdf_f, ((("Metallic",), 0.0), (("Roughness",), 0.22), (("Specular IOR Level", "Specular"), 0.54), (("Coat Weight", "Clearcoat"), 0.48), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    PM._chain_bump(nt_f, n_f, bsdf_f, 0.04, 0.00012)
    return m_gl, m_fr


def build_berm_dirt_mat(name: str, env_root: Any) -> bpy.types.Material:
    """Multi-scale earthen range-berm shader: warped soil strata, gravel patches, rain rills & sunlit scrub-grass crest."""
    import pistol_materials as PM
    m_dirt = PM._pbr_env(name, "dirt_floor", env_root, 0.48, (0.82, 0.72, 0.60, 1.0), 1.0, 1.0)
    nt, bsdf = m_dirt.node_tree, next(n for n in m_dirt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    d_src = PM._unlink_src(nt, bsdf.inputs["Base Color"])
    vec = PM._obj_vec(nt, env_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    warp = PM._noise(nt, vec, 0.34, 6.0, 0.65)
    z_w = PM._math(nt, "ADD", sep.outputs["Z"], PM._map_range(nt, warp, 0.0, 1.0, -0.55, 0.55))
    strata_w = nt.nodes.new("ShaderNodeTexWave"); strata_w.wave_type, strata_w.bands_direction = "BANDS", "Z"
    strata_w.inputs["Scale"].default_value, strata_w.inputs["Distortion"].default_value = 0.72, 3.6
    nt.links.new(vec, strata_w.inputs["Vector"])
    gravel = PM._noise(nt, vec, 2.4, 8.0, 0.74)
    rills = PM._noise(nt, PM._obj_vec(nt, env_root, (2.2, 2.2, 0.36)), 1.6, 7.0, 0.68)
    soil_band = PM._mix(nt, "RGBA", strata_w.outputs["Fac"], (0.13, 0.088, 0.056, 1.0), (0.36, 0.24, 0.14, 1.0))
    gravel_col = PM._mix(nt, "RGBA", gravel, (0.16, 0.115, 0.075, 1.0), (0.44, 0.35, 0.24, 1.0))
    earth = PM._mix(nt, "RGBA", 0.48, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=soil_band, b_sock=gravel_col)
    earth_r = PM._mix(nt, "RGBA", PM._map_range(nt, rills, 0.36, 0.74, 0.0, 0.55, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), (0.095, 0.068, 0.044, 1.0), a_sock=earth)
    base_mix = PM._mix(nt, "RGBA", 0.62, tuple(bsdf.inputs["Base Color"].default_value), (0.0, 0.0, 0.0, 1.0), a_sock=d_src, b_sock=earth_r)
    # Organic range-berm scrub grass & dry straw crest across upper berm elevation (z_w > 0.35..1.25m)
    clump = PM._noise(nt, vec, 0.85, 7.0, 0.72)
    crest_m = PM._math(nt, "MULTIPLY", PM._map_range(nt, z_w, 0.28, 1.25, 0.0, 1.0, "SMOOTHSTEP"), PM._map_range(nt, clump, 0.34, 0.70, 0.22, 0.92, "SMOOTHSTEP"), clamp=True)
    grass_c = PM._mix(nt, "RGBA", gravel, (0.088, 0.115, 0.042, 1.0), (0.24, 0.20, 0.088, 1.0))
    nt.links.new(PM._mix(nt, "RGBA", crest_m, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=base_mix, b_sock=grass_c), bsdf.inputs["Base Color"])
    PM._chain_bump(nt, PM._mix(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=gravel, b_sock=rills), bsdf, 0.55, 0.045)
    return m_dirt
