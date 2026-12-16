"""arrestor_materials.py — Real 2K PBR Naval Aviation & Mk 7 Machinery Materials for Ep #17 (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import arrestor_mat_vfx as MV
import cc0_assets as cc0

RGBA, VEC3 = MV.RGBA, MV.VEC3
DARK_SHEEN: RGBA = (0.04, 0.045, 0.05, 1.0)
DARK_SPEC: RGBA = (0.18, 0.20, 0.23, 1.0)
_PBR_CACHE: dict[tuple[str, str], dict[str, Path]] = {}
_PH_KEYS = (("_diff_", "albedo"), ("_col", "albedo"), ("_rough_", "roughness"), ("_nor_gl_", "normal"), ("_arm_", "arm"), ("_ao_", "ao"), ("_metal_", "metallic"), ("_disp_", "displacement"))


def _scan_local_ph(asset_id: str) -> dict[str, Path]:
    """Fast zero-network lookup of already-cached Poly Haven 2K maps before hitting HTTP API."""
    pdir = cc0.DEFAULT_CACHE_DIR / "textures_ph" / f"{asset_id}_2k"
    if not pdir.is_dir(): return {}
    maps: dict[str, Path] = {}
    for fp in sorted(pdir.iterdir()):
        if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
        low = fp.name.lower()
        for tok, key in _PH_KEYS:
            if tok in low:
                maps[key] = fp; break
    return maps


def _fetch_pbr(primary: tuple[str, str], fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch warm-cached 2K CC0 PBR maps with in-memory memoization (zero repeat HTTP calls)."""
    for pair in (primary, fallback) if fallback else (primary,):
        if pair in _PBR_CACHE: return _PBR_CACHE[pair]
        src, aid = pair
        try:
            maps = (_scan_local_ph(aid) or cc0.fetch_polyhaven_pbr(aid, res="2k")) if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
            if maps:
                _PBR_CACHE[pair] = maps; return maps
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image = img
    if box: tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex


def _wire_pbr_core(nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *, box: bool, tint: RGBA, fallback_rgba: RGBA, rough_rng: tuple[float, float], metallic_val: float, bump_str: float, bump_dist: float = 0.0016, ao_mix: float = 0.55) -> tuple[Any, Any]:
    """Wire canonical 2K PBR channels; box-projected uses displacement/roughness Bump (ZERO OBJECT NormalMap)."""
    base_s = None
    if "albedo" in maps:
        base_s = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=_img_tex(nt, maps["albedo"], vec_sock, False, box).outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_s is not None:
        base_s = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=_img_tex(nt, maps["ao"], vec_sock, True, box).outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"
    r_src = _img_tex(nt, maps["roughness"], vec_sock, True, box).outputs["Color"] if "roughness" in maps else MV.noise(nt, vec_sock, 90.0, detail=6.0).outputs["Fac"]
    nt.links.new(MV.map_range(nt, r_src, 0.10 if "roughness" in maps else 0.2, 0.90 if "roughness" in maps else 0.8, rough_rng[0], rough_rng[1]), bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, True, box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.12), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    norm_s = None
    if not box and "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", bump_str
        nt.links.new(_img_tex(nt, maps["normal"], vec_sock, True, False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); norm_s = nm.outputs["Normal"]
    elif bump_str > 1e-4 and (h_path := maps.get("displacement") or maps.get("roughness")) is not None:
        norm_s = MV.add_bump(nt, _img_tex(nt, h_path, vec_sock, True, box).outputs["Color"], bsdf, min(0.75, bump_str), bump_dist)
    return base_s, norm_s


def _build_solid_pbr(name: str, scale: VEC3, primary: tuple[str, str], fallback: tuple[str, str] | None, *, tint: RGBA, fallback_rgba: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float], metallic: float, bump_str: float = 0.28, bump_dist: float = 0.0014, aniso: float = 0.32, coat_w: float = 0.0, coat_r: float = 0.14, ao_dist: float = 0.16, wear_max: float = 0.32, spec_tint: RGBA = DARK_SPEC, coord_obj: Any = None) -> bpy.types.Material:
    """Box-projected 2K PBR hard-surface material with cavity AO + Pointiness edge wear."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, coord_obj, scale)
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr(primary, fallback), vec, box=True, tint=tint, fallback_rgba=fallback_rgba, rough_rng=rough_rng, metallic_val=metallic, bump_str=bump_str, bump_dist=bump_dist)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    dark_c = (fallback_rgba[0] * 0.42, fallback_rgba[1] * 0.42, fallback_rgba[2] * 0.42, 1.0)
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark_c, fallback_rgba, b_sock=base_s)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.615, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, vec, 95.0, detail=6.0, rough=0.60).outputs["Fac"], 0.28, 0.84, 0.06, wear_max), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.44), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.78), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), coat_w), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    return mat


def _build_flight_deck_nonskid(env_root: Any) -> bpy.types.Material:
    """Gritty matte US Navy nonskid deck with dark rubber touchdown skids & oil patina extending past X=165m."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_FlightDeck_NonSkid")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(("polyhaven", "asphalt_pit_lane"), ("polyhaven", "asphalt_02")), mp.outputs["Vector"], box=False, tint=(0.36, 0.40, 0.45, 1.0), fallback_rgba=(0.072, 0.080, 0.090, 1.0), rough_rng=(0.70, 0.90), metallic_val=0.04, bump_str=1.0)
    o_vec = MV.obj_vec(nt, env_root)
    MV.add_bump(nt, MV.noise(nt, o_vec, 28.0, detail=8.0, rough=0.78).outputs["Fac"], bsdf, 0.42, 0.0028, normal_in=norm_s)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    abs_y = MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"])
    # Heavy rubber touchdown & arresting runout tire/oil skid patina extending cleanly from stern to X=165m
    td_x = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], -24.0, -6.0, 0.25, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["X"], 42.0, 165.0, 1.0, 0.36, "SMOOTHSTEP"), clamp=True)
    skid_main = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", abs_y, v1=1.62)), 0.0, 2.4, 1.0, 0.0, "SMOOTHSTEP")
    skid_ctr = MV.map_range(nt, abs_y, 0.15, 5.2, 0.88, 0.0, "SMOOTHSTEP")
    skid_band = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", skid_main, skid_ctr, clamp=True), td_x, clamp=True)
    streak = MV.noise(nt, MV.obj_vec(nt, env_root, (0.026, 2.05, 0.5)), 2.8, detail=7.5, rough=0.70).outputs["Fac"]
    skid_fac = MV.math_n(nt, "MULTIPLY", skid_band, MV.map_range(nt, streak, 0.18, 0.68, 0.22, 0.96, "SMOOTHSTEP"), clamp=True)
    macro = MV.map_range(nt, MV.noise(nt, o_vec, 0.08, detail=5.5, rough=0.64).outputs["Fac"], 0.20, 0.82, 0.78, 1.20)
    col_var = MV.mix_n(nt, "RGBA", 1.0, (0.072, 0.080, 0.090, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
    col_var.node.blend_type = "MULTIPLY"
    nt.links.new(MV.mix_n(nt, "RGBA", skid_fac, (0.072, 0.080, 0.090, 1.0), (0.006, 0.007, 0.0085, 1.0), a_sock=col_var), bsdf.inputs["Base Color"])
    # Burnished dark rubber tracks reflect glancing sun slightly sharper (Rough=0.38) than gritty matte epoxy (0.82)
    nt.links.new(MV.mix_n(nt, "FLOAT", skid_fac, 0.82, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.32), (("Specular Tint",), (0.24, 0.26, 0.30, 1.0)), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))
    MV.inject_deck_xray_glass(nt, bsdf.outputs["BSDF"], out, env_root, alpha_xray=0.03, grid_strength=0.0)
    return mat


def _build_deck_paint(name: str, rgba: RGBA, env_root: Any, scuff_max: float = 0.28, chipped: bool = False) -> bpy.types.Material:
    """Crisp weathered naval flight-deck striping paint (`asphalt_02` grit + crystal-clear synchronized X-ray)."""
    mat, nt, out = MV.new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MV.obj_vec(nt, None, (0.65, 0.65, 0.65))
    _, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(("polyhaven", "asphalt_02"), ("ambientcg", "Asphalt031")), vec, box=True, tint=rgba, fallback_rgba=rgba, rough_rng=(0.64, 0.88), metallic_val=0.0, bump_str=0.46, bump_dist=0.0022)
    scuff = MV.map_range(nt, MV.domain_warped_noise(nt, vec, 2.4, 0.25, 5.2, detail=6.0, rough=0.68), 0.34, 0.82, 0.12 * scuff_max, scuff_max, "SMOOTHSTEP")
    if chipped:
        chip = MV.map_range(nt, MV.noise(nt, vec, 18.0, detail=7.0, rough=0.72, dist=0.4).outputs["Fac"], 0.54, 0.72, 0.0, 0.78, "SMOOTHSTEP")
        scuff = MV.math_n(nt, "MAXIMUM", scuff, chip, clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", scuff, rgba, (0.048, 0.052, 0.060, 1.0)), bsdf.inputs["Base Color"])
    if norm_s is not None:
        nt.links.new(norm_s, bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))
    MV.inject_deck_xray_glass(nt, bsdf.outputs["BSDF"], out, env_root, alpha_xray=0.04, grid_strength=-1.0)
    return mat


def _build_canopy_glass() -> bpy.types.Material:
    """F/A-18E smoked clear aerospace polycarbonate canopy (Transmission=0.88, Rough=0.02, reveals pilot helmet & HUD)."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_Canopy_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.34, 0.32, 0.27, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.020), (("IOR",), 1.50), (("Transmission Weight", "Transmission"), 0.88), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), (0.95, 0.88, 0.70, 1.0)), (("Coat Weight", "Clearcoat"), 0.62), (("Coat Roughness", "Clearcoat Roughness"), 0.015)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.86, 0.84, 0.78, 1.0))
    return mat


def _build_bridge_glass() -> bpy.types.Material:
    """Recessed dark tinted reflective naval bridge glass (Base 0.015/0.025/0.035, Rough 0.06, IOR 1.52, Trans 0.15)."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_Bridge_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.015, 0.025, 0.035, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.06), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.15), (("Specular IOR Level", "Specular"), 0.74), (("Coat Weight", "Clearcoat"), 0.86), (("Coat Roughness", "Clearcoat Roughness"), 0.035)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.25, 0.32, 0.38, 1.0))
    return mat


def _build_padeye_steel(env_root: Any) -> bpy.types.Material:
    """Dark recessed circular deck tie-down padeye steel (fades cleanly with deck X-ray)."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_Padeye_Steel")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.022, 0.025, 0.030, 1.0)), (("Metallic",), 0.78), (("Roughness",), 0.54), (("Specular IOR Level", "Specular"), 0.32)))
    MV.inject_deck_xray_glass(nt, bsdf.outputs["BSDF"], out, env_root, alpha_xray=0.02, grid_strength=-1.0)
    return mat


def _build_tailhook_stripe() -> bpy.types.Material:
    """US Navy diagonal black-and-white tailhook visibility striping over forged steel (`Metal048A`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Arrestor_Tailhook_Stripe", principled=True)
    vec = MV.obj_vec(nt, None, (2.2, 2.2, 2.2))
    _wire_pbr_core(nt, bsdf, _fetch_pbr(("ambientcg", "Metal048A"), ("ambientcg", "Metal027")), vec, box=True, tint=(1.0, 1.0, 1.0, 1.0), fallback_rgba=(0.75, 0.75, 0.75, 1.0), rough_rng=(0.24, 0.44), metallic_val=0.26, bump_str=0.26, bump_dist=0.0012)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile, wv.inputs["Scale"].default_value = "BANDS", "DIAGONAL", "SAW", 3.2
    nt.links.new(vec, wv.inputs["Vector"])
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wv.outputs["Fac"], 0.46, 0.54, 0.0, 1.0, "SMOOTHSTEP"), (0.026, 0.028, 0.032, 1.0), (0.84, 0.85, 0.83, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.44), (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.14), (("Sheen Weight",), 0.02)))
    return mat


def _build_ocean_water(env_root: Any) -> bpy.types.Material:
    """Deep blue-teal Atlantic chop with crisp golden-hour sun sparkle & Fresnel reflection capped at 0.48."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_Ocean_Water")
    vec = MV.obj_vec(nt, env_root, (0.045, 0.045, 0.045))
    swell = MV.domain_warped_noise(nt, vec, 0.72, 0.58, 2.45, detail=6.5, rough=0.60, dist=1.35)
    chop = MV.noise(nt, vec, 11.5, detail=8.0, rough=0.66, dist=0.55).outputs["Fac"]
    wave_h = MV.mix_n(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=swell, b_sock=chop)
    bump_n = MV.add_bump(nt, wave_h, None, 0.62, 0.24)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wave_h, 0.70, 0.89, 0.0, 0.36, "SMOOTHSTEP"), (0.005, 0.024, 0.052, 1.0), (0.48, 0.58, 0.66, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(bump_n, bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.11), (("Metallic",), 0.0), (("IOR",), 1.333), (("Specular IOR Level", "Specular"), 0.54), (("Specular Tint",), (0.64, 0.74, 0.84, 1.0)), (("Coat Weight", "Clearcoat"), 0.48), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    lw, gl, mix_sh = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    lw.inputs["Blend"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = 0.22, (0.68, 0.78, 0.90, 1.0), 0.07
    nt.links.new(bump_n, lw.inputs["Normal"]); nt.links.new(bump_n, gl.inputs["Normal"])
    nt.links.new(MV.map_range(nt, lw.outputs["Fresnel"], 0.04, 0.88, 0.08, 0.48, "SMOOTHSTEP"), mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1]); nt.links.new(gl.outputs["BSDF"], mix_sh.inputs[2]); nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_ocean_wake_foam() -> bpy.types.Material:
    """Feathered carrier stern propeller wake foam (`Is Shadow Ray` bypass, own object space)."""
    mat, nt, out = MV.new_mat("Mat_Arrestor_Ocean_WakeFoam")
    foam = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (0.05, 0.28, 0.10)), 1.8, 0.28, 5.2, detail=7.0, rough=0.64, dist=1.10)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, None), sep.inputs["Vector"])
    edge = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"]), 0.15, 0.96, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), 0.50, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", foam, (0.08, 0.26, 0.34, 1.0), (0.76, 0.84, 0.88, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.72), (("Specular IOR Level", "Specular"), 0.24)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", edge, MV.map_range(nt, foam, 0.36, 0.78, 0.0, 0.62, "SMOOTHSTEP"), clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_carrier_island_mat() -> bpy.types.Material:
    """Authentic sunlit US Navy matte Haze Grey paint (`linear ~(0.24,0.27,0.31)`, weathered marine PBR, zero dark slab look)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Arrestor_CarrierIsland_HazeGrey", principled=True)
    vec = MV.obj_vec(nt, None, (0.32, 0.32, 0.32))
    haze: RGBA = (0.245, 0.275, 0.315, 1.0)
    _, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(("polyhaven", "metal_plate_02"), ("ambientcg", "Metal049A")), vec, box=True, tint=(1.0, 1.0, 1.0, 1.0), fallback_rgba=haze, rough_rng=(0.68, 0.82), metallic_val=0.08, bump_str=0.22, bump_dist=0.0020)
    drip = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, None, (0.65, 0.65, 0.14)), 2.0, detail=6.0, rough=0.62, dist=0.20).outputs["Fac"], 0.22, 0.82, 0.88, 1.12, "SMOOTHSTEP")
    weathered = MV.mix_n(nt, "RGBA", 1.0, haze, (1.0, 1.0, 1.0, 1.0), b_sock=drip); weathered.node.blend_type = "MULTIPLY"
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.90
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.105, 0.120, 0.142, 1.0), haze, b_sock=weathered), bsdf.inputs["Base Color"])
    if norm_s is not None: nt.links.new(norm_s, bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.34), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))
    return mat


def _build_island_stencil_68() -> bpy.types.Material:
    """Flush weathered off-white US Navy island hull-number '68' stencil paint (chipped grit, zero glossy plastic)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Arrestor_IslandStencil_68", principled=True)
    vec = MV.obj_vec(nt, None, (0.85, 0.85, 0.85))
    grit = MV.noise(nt, vec, 9.5, detail=6.5, rough=0.66).outputs["Fac"]
    chip = MV.map_range(nt, MV.noise(nt, vec, 3.2, detail=6.0, rough=0.68).outputs["Fac"], 0.62, 0.78, 0.0, 0.35, "SMOOTHSTEP")
    c_off = MV.mix_n(nt, "RGBA", grit, (0.80, 0.82, 0.84, 1.0), (0.92, 0.93, 0.94, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", chip, (0.86, 0.88, 0.90, 1.0), (0.28, 0.31, 0.36, 1.0), a_sock=c_off), bsdf.inputs["Base Color"])
    MV.add_bump(nt, grit, bsdf, 0.16, 0.0010)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.06), (("Roughness",), 0.60), (("Specular IOR Level", "Specular"), 0.30), (("Sheen Weight",), 0.0)))
    return mat


def _build_jet_airframe_grey(jet_root: Any) -> bpy.types.Material:
    """Modern US Navy matte tactical Ghost Grey (FS 36320/36375), clean aluminum PBR, crisp panel seams & golden sky rim."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Arrestor_JetAirframe_Grey", principled=True)
    vec = MV.obj_vec(nt, jet_root, (0.85, 0.85, 0.85))
    _, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(("ambientcg", "Metal049A"), ("ambientcg", "Metal032")), vec, box=True, tint=(1.0, 1.0, 1.0, 1.0), fallback_rgba=(0.35, 0.38, 0.43, 1.0), rough_rng=(0.30, 0.48), metallic_val=0.22, bump_str=0.14, bump_dist=0.0009)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Normal"], n_sep.inputs["Vector"])
    l_vec = MV.obj_vec(nt, jet_root)
    l_sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(l_vec, l_sep.inputs["Vector"])
    top_mask = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, n_sep.outputs["Z"], 0.08, 0.48, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, l_sep.outputs["Z"], 0.76, 1.12, 0.0, 0.80, "SMOOTHSTEP"), clamp=True)
    camo = MV.mix_n(nt, "RGBA", top_mask, (0.440, 0.475, 0.525, 1.0), (0.290, 0.325, 0.375, 1.0))
    # Crisp aerospace fuselage/wing panel seams via orthogonal Wave bands (ZERO masonry TexBrick!)
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile, wx.inputs["Scale"].default_value = "BANDS", "X", "TRI", 1.35
    wy.wave_type, wy.bands_direction, wy.wave_profile, wy.inputs["Scale"].default_value = "BANDS", "Y", "TRI", 1.65
    nt.links.new(l_vec, wx.inputs["Vector"]); nt.links.new(l_vec, wy.inputs["Vector"])
    seam = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, wx.outputs["Fac"], 0.945, 0.995, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, wy.outputs["Fac"], 0.945, 0.995, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=seam, clamp=True), bsdf, 0.16, 0.0014, normal_in=norm_s)
    salt = MV.map_range(nt, MV.domain_warped_noise(nt, MV.obj_vec(nt, jet_root, (0.45, 0.45, 0.45)), 1.1, 0.14, 2.8, detail=5.0, rough=0.58, dist=0.25), 0.22, 0.82, 0.91, 1.07, "SMOOTHSTEP")
    salted = MV.mix_n(nt, "RGBA", 1.0, (0.35, 0.38, 0.43, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=camo, b_sock=salt); salted.node.blend_type = "MULTIPLY"
    seamed = MV.mix_n(nt, "RGBA", seam, (0.35, 0.38, 0.43, 1.0), (0.14, 0.16, 0.19, 1.0), a_sock=salted)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.48
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.125, 0.142, 0.168, 1.0), (0.35, 0.38, 0.43, 1.0), b_sock=seamed)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    rim = MV.mix_n(nt, "RGBA", MV.map_range(nt, lw.outputs["Facing"], 0.55, 0.96, 0.0, 0.22, "SMOOTHSTEP"), (0.35, 0.38, 0.43, 1.0), (0.68, 0.72, 0.78, 1.0), a_sock=ao_col)
    nt.links.new(rim, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.22), (("Specular IOR Level", "Specular"), 0.52), (("Specular Tint",), (0.58, 0.62, 0.68, 1.0)), (("Sheen Weight",), 0.01), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    return mat


def _build_nozzle_inconel(name: str, base_rgba: RGBA, rim_rgba: RGBA, rough_rng: tuple[float, float]) -> bpy.types.Material:
    """Smooth weathered F414 titanium/Inconel nozzle PBR (`Metal048A` + subtle straw/violet-blue axial heat-bluing)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (2.4, 2.4, 2.4))
    pbr_col, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(("ambientcg", "Metal048A"), ("ambientcg", "Metal027")), vec, box=True, tint=(1.0, 1.0, 1.0, 1.0), fallback_rgba=base_rgba, rough_rng=rough_rng, metallic_val=0.93, bump_str=0.14, bump_dist=0.0008)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, None), sep.inputs["Vector"])
    straw_t = MV.map_range(nt, sep.outputs["X"], -8.68, -8.32, 1.0, 0.0, "SMOOTHSTEP")
    blue_t = MV.map_range(nt, sep.outputs["X"], -8.88, -8.56, 1.0, 0.0, "SMOOTHSTEP")
    tinted = MV.mix_n(nt, "RGBA", blue_t, base_rgba, rim_rgba, a_sock=MV.mix_n(nt, "RGBA", straw_t, base_rgba, (0.24, 0.195, 0.155, 1.0)))
    if pbr_col is not None: tinted = MV.mix_n(nt, "RGBA", 0.28, base_rgba, rim_rgba, a_sock=tinted, b_sock=pbr_col)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.14
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.06, 0.065, 0.075, 1.0), base_rgba, b_sock=tinted), bsdf.inputs["Base Color"])
    if norm_s is not None: nt.links.new(norm_s, bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.93), (("Anisotropic",), 0.42), (("Specular IOR Level", "Specular"), 0.54), (("Specular Tint",), (0.48, 0.52, 0.62, 1.0)), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.16)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all real 2K PBR naval/aviation/Mk 7 materials and merge all AgX VFX shaders."""
    env_root, jet_root = MV.pick_root(local_roots, "env", "deck", "stage"), MV.pick_root(local_roots, "jet", "hero")
    solid_specs: tuple[tuple[str, str, VEC3, tuple[str, str], tuple[str, str] | None, dict[str, Any]], ...] = (
        ("jet_airframe_dark", "Mat_Arrestor_JetAirframe_Dark", (0.65, 0.65, 0.65), ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), {"tint": (0.40, 0.44, 0.50, 1.0), "fallback_rgba": (0.20, 0.22, 0.26, 1.0), "edge_rgba": (0.50, 0.54, 0.58, 1.0), "rough_rng": (0.26, 0.42), "metallic": 0.34, "bump_str": 0.14, "aniso": 0.26, "coat_w": 0.12, "coat_r": 0.16, "ao_dist": 0.28}),
        ("jet_lowvis_marking", "Mat_Arrestor_JetLowVis_Marking", (1.2, 1.2, 1.2), ("ambientcg", "Metal049A"), None, {"tint": (0.18, 0.20, 0.23, 1.0), "fallback_rgba": (0.12, 0.135, 0.16, 1.0), "edge_rgba": (0.24, 0.26, 0.30, 1.0), "rough_rng": (0.46, 0.62), "metallic": 0.10, "bump_str": 0.06, "aniso": 0.05, "wear_max": 0.06}),
        ("jet_nozzle_soot", "Mat_Arrestor_JetNozzle_Soot", (2.5, 2.5, 2.5), ("ambientcg", "Rubber004"), None, {"tint": (0.014, 0.014, 0.016, 1.0), "fallback_rgba": (0.010, 0.010, 0.012, 1.0), "edge_rgba": (0.025, 0.025, 0.03, 1.0), "rough_rng": (0.88, 0.96), "metallic": 0.04, "bump_str": 0.26, "aniso": 0.0, "wear_max": 0.02}),
        ("jet_tire_rubber", "Mat_Arrestor_JetTire_Rubber", (3.2, 3.2, 3.2), ("ambientcg", "Rubber004"), None, {"tint": (0.070, 0.074, 0.078, 1.0), "fallback_rgba": (0.028, 0.030, 0.034, 1.0), "edge_rgba": (0.09, 0.095, 0.10, 1.0), "rough_rng": (0.58, 0.80), "metallic": 0.0, "bump_str": 0.38, "bump_dist": 0.0020, "aniso": 0.06, "wear_max": 0.14}),
        ("jet_wheel_hub", "Mat_Arrestor_JetWheel_Hub", (2.6, 2.6, 2.6), ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), {"tint": (0.84, 0.86, 0.89, 1.0), "fallback_rgba": (0.70, 0.74, 0.78, 1.0), "edge_rgba": (0.94, 0.95, 0.98, 1.0), "rough_rng": (0.12, 0.24), "metallic": 0.94, "bump_str": 0.18, "aniso": 0.48, "spec_tint": (0.84, 0.87, 0.90, 1.0)}),
        ("oleo_chrome", "Mat_Arrestor_Oleo_Chrome", (1.8, 1.8, 1.8), ("ambientcg", "Metal009"), None, {"tint": (0.94, 0.96, 0.99, 1.0), "fallback_rgba": (0.88, 0.91, 0.95, 1.0), "edge_rgba": (0.98, 0.99, 1.0, 1.0), "rough_rng": (0.04, 0.09), "metallic": 0.99, "bump_str": 0.05, "bump_dist": 0.0005, "aniso": 0.56, "spec_tint": (0.94, 0.96, 1.0, 1.0)}),
        ("tailhook_forged_steel", "Mat_Arrestor_Tailhook_ForgedSteel", (1.8, 1.8, 1.8), ("ambientcg", "Metal049A"), ("ambientcg", "Metal027"), {"tint": (0.44, 0.48, 0.54, 1.0), "fallback_rgba": (0.28, 0.31, 0.36, 1.0), "edge_rgba": (0.88, 0.91, 0.96, 1.0), "rough_rng": (0.14, 0.28), "metallic": 0.94, "bump_str": 0.26, "aniso": 0.54, "coat_w": 0.20, "coat_r": 0.10, "ao_dist": 0.14, "wear_max": 0.52}),
        ("arresting_wire_steel", "Mat_Arrestor_Wire_Steel", (4.5, 4.5, 4.5), ("ambientcg", "Rope001"), ("ambientcg", "Metal048A"), {"tint": (0.48, 0.52, 0.58, 1.0), "fallback_rgba": (0.30, 0.33, 0.38, 1.0), "edge_rgba": (0.90, 0.94, 0.98, 1.0), "rough_rng": (0.14, 0.26), "metallic": 0.96, "bump_str": 0.54, "bump_dist": 0.0028, "aniso": 0.64, "coat_w": 0.24, "coat_r": 0.10, "ao_dist": 0.08}),
        ("mk7_navy_machinery", "Mat_Arrestor_Mk7_Machinery", (0.75, 0.75, 0.75), ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), {"tint": (0.26, 0.48, 0.64, 1.0), "fallback_rgba": (0.16, 0.34, 0.48, 1.0), "edge_rgba": (0.68, 0.78, 0.86, 1.0), "rough_rng": (0.20, 0.34), "metallic": 0.62, "bump_str": 0.16, "aniso": 0.36, "coat_w": 0.24, "coat_r": 0.10, "ao_dist": 0.28}),
        ("mk7_inner_bore", "Mat_Arrestor_Mk7_InnerBore", (1.6, 1.6, 1.6), ("ambientcg", "Metal049A"), ("ambientcg", "Metal027"), {"tint": (0.24, 0.27, 0.32, 1.0), "fallback_rgba": (0.16, 0.19, 0.23, 1.0), "edge_rgba": (0.48, 0.54, 0.60, 1.0), "rough_rng": (0.09, 0.18), "metallic": 0.95, "bump_str": 0.08, "bump_dist": 0.0006, "aniso": 0.58, "ao_dist": 0.20, "wear_max": 0.20}),
        ("mk7_cutaway_bevel", "Mat_Arrestor_Mk7_CutawayBevel", (1.6, 1.6, 1.6), ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), {"tint": (0.88, 0.91, 0.95, 1.0), "fallback_rgba": (0.78, 0.82, 0.86, 1.0), "edge_rgba": (0.98, 0.99, 1.0, 1.0), "rough_rng": (0.08, 0.16), "metallic": 0.97, "bump_str": 0.08, "bump_dist": 0.0006, "aniso": 0.60, "spec_tint": (0.86, 0.90, 0.96, 1.0)}),
        ("mk7_sheave_castiron", "Mat_Arrestor_Mk7_Sheave_CastIron", (1.4, 1.4, 1.4), ("ambientcg", "Metal049A"), ("ambientcg", "Metal027"), {"tint": (0.50, 0.54, 0.60, 1.0), "fallback_rgba": (0.36, 0.40, 0.46, 1.0), "edge_rgba": (0.90, 0.94, 0.98, 1.0), "rough_rng": (0.15, 0.28), "metallic": 0.92, "bump_str": 0.26, "aniso": 0.54, "coat_w": 0.18, "coat_r": 0.10, "ao_dist": 0.20, "wear_max": 0.52}),
        ("mk7_brass_valve", "Mat_Arrestor_Mk7_BrassValve", (2.0, 2.0, 2.0), ("ambientcg", "Metal027"), ("ambientcg", "Metal049A"), {"tint": (0.95, 0.72, 0.26, 1.0), "fallback_rgba": (0.82, 0.58, 0.20, 1.0), "edge_rgba": (1.0, 0.88, 0.48, 1.0), "rough_rng": (0.11, 0.22), "metallic": 0.96, "bump_str": 0.16, "aniso": 0.54, "spec_tint": (0.96, 0.78, 0.40, 1.0)}),
        ("valve_safety_red", "Mat_Arrestor_Valve_SafetyRed", (1.6, 1.6, 1.6), ("ambientcg", "Metal049A"), ("ambientcg", "Metal027"), {"tint": (0.82, 0.075, 0.040, 1.0), "fallback_rgba": (0.66, 0.055, 0.032, 1.0), "edge_rgba": (0.84, 0.68, 0.64, 1.0), "rough_rng": (0.18, 0.34), "metallic": 0.28, "bump_str": 0.16, "coat_w": 0.28}),
        ("carrier_hull_grey", "Mat_Arrestor_CarrierHull_Grey", (0.22, 0.22, 0.22), ("polyhaven", "metal_plate_02"), ("polyhaven", "blue_metal_plate"), {"tint": (0.36, 0.40, 0.46, 1.0), "fallback_rgba": (0.22, 0.25, 0.30, 1.0), "edge_rgba": (0.48, 0.52, 0.58, 1.0), "rough_rng": (0.44, 0.64), "metallic": 0.36, "bump_str": 0.22, "ao_dist": 0.85, "wear_max": 0.18, "coord_obj": env_root}),
        ("bulkhead_steel", "Mat_Arrestor_Bulkhead_Steel", (0.42, 0.42, 0.42), ("polyhaven", "metal_plate_02"), ("ambientcg", "Metal049A"), {"tint": (0.34, 0.38, 0.44, 1.0), "fallback_rgba": (0.24, 0.28, 0.33, 1.0), "edge_rgba": (0.56, 0.60, 0.66, 1.0), "rough_rng": (0.36, 0.52), "metallic": 0.48, "bump_str": 0.22, "aniso": 0.28, "ao_dist": 0.40, "coord_obj": env_root}),
        ("catwalk_treadplate", "Mat_Arrestor_Catwalk_Treadplate", (0.68, 0.68, 0.68), ("polyhaven", "metal_plate_02"), ("ambientcg", "Metal049A"), {"tint": (0.30, 0.34, 0.39, 1.0), "fallback_rgba": (0.22, 0.25, 0.29, 1.0), "edge_rgba": (0.54, 0.58, 0.64, 1.0), "rough_rng": (0.34, 0.50), "metallic": 0.72, "bump_str": 0.30, "bump_dist": 0.0020, "aniso": 0.36, "wear_max": 0.22, "coord_obj": env_root}),
        ("wheel_chock_yellow", "Mat_Arrestor_WheelChock_Yellow", (2.4, 2.4, 2.4), ("ambientcg", "Metal049A"), None, {"tint": (0.96, 0.68, 0.03, 1.0), "fallback_rgba": (0.84, 0.56, 0.025, 1.0), "edge_rgba": (0.62, 0.54, 0.40, 1.0), "rough_rng": (0.34, 0.54), "metallic": 0.14, "bump_str": 0.16}),
    )
    mats: dict[str, bpy.types.Material] = {
        "jet_airframe_grey": _build_jet_airframe_grey(jet_root),
        "jet_nozzle_titanium": _build_nozzle_inconel("Mat_Arrestor_JetNozzle_Titanium", (0.205, 0.212, 0.228, 1.0), (0.120, 0.145, 0.215, 1.0), (0.20, 0.30)),
        "jet_nozzle_gunmetal": _build_nozzle_inconel("Mat_Arrestor_JetNozzle_Gunmetal", (0.165, 0.172, 0.188, 1.0), (0.105, 0.130, 0.200, 1.0), (0.22, 0.32)),
        "flight_deck_nonskid": _build_flight_deck_nonskid(env_root),
        "deck_paint_white": _build_deck_paint("Mat_Arrestor_DeckPaint_White", (0.90, 0.91, 0.88, 1.0), env_root),
        "deck_paint_yellow": _build_deck_paint("Mat_Arrestor_DeckPaint_Yellow", (0.96, 0.68, 0.04, 1.0), env_root),
        "deck_paint_red": _build_deck_paint("Mat_Arrestor_DeckPaint_Red", (0.62, 0.075, 0.042, 1.0), env_root, scuff_max=0.42, chipped=True),
        "carrier_island_grey": _build_carrier_island_mat(),
        "island_stencil_68": _build_island_stencil_68(),
        "jet_canopy_glass": _build_canopy_glass(),
        "carrier_bridge_glass": _build_bridge_glass(),
        "padeye_steel": _build_padeye_steel(env_root),
        "tailhook_hazard_stripe": _build_tailhook_stripe(),
        "ocean_water": _build_ocean_water(env_root),
        "ocean_wake_foam": _build_ocean_wake_foam(),
    }
    for key, mat_name, sc, pri, fb, kw in solid_specs:
        mats[key] = _build_solid_pbr(mat_name, sc, pri, fb, **kw)
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


