"""taser_materials.py — V19 Round-2 AgX Real 2K PBR Taser, Deep Indigo Denim, Wet Heart & Striated Muscle Shaders (<= 340 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import taser_mat_anatomy as MANAT  # noqa: E402
import taser_mat_vfx as MVFX  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs:
                sock = bsdf.inputs[nm]
                if sock.type == "RGBA" and isinstance(val, (int, float)): sock.default_value = (float(val), float(val), float(val), 1.0)
                elif sock.type not in ("RGBA", "VECTOR") and isinstance(val, (tuple, list)): sock.default_value = float(val[0])
                else: sock.default_value = val
                break


def _unlink_src(nt: Any, sock: Any) -> Any:
    if not sock.is_linked: return None
    src = sock.links[0].from_socket; nt.links.remove(sock.links[0]); return src


def _obj_vec(nt: Any, root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = float(scale), float(detail), float(rough)
    nt.links.new(vec_sock, ns.inputs["Vector"]); return ns.outputs["Fac"]


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _chain_bump(nt: Any, h_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None: nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.015) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src, base_v = _unlink_src(nt, bsdf.inputs["Base Color"]), tuple(bsdf.inputs["Base Color"].default_value)
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _apply_edge_wear(nt: Any, bsdf: Any, root: Any, edge_col: RGBA, edge_r: float, p_lo: float = 0.520, p_hi: float = 0.580) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, _noise(nt, _obj_vec(nt, root), 220.0, 6.0, 0.58), 0.24, 0.80, 0.18, 0.48), clamp=True)
    for sock, dtype, tgt_v in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_r)):
        src = _unlink_src(nt, sock); base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, wear, base_v, tgt_v, a_sock=src), sock)


def _add_emission_hook(nt: Any, bsdf: Any, node_name: str, color: RGBA) -> None:
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.label, v.outputs[0].default_value = node_name, node_name, 0.0
    _set_bsdf(bsdf, ((("Emission Color", "Emission"), color),)); nt.links.new(v.outputs[0], bsdf.inputs["Emission Strength"])


def _fetch_pbr_maps(source: str, asset_id: str, res: str) -> dict[str, Path]:
    local_dir = cc0.DEFAULT_CACHE_DIR / ("textures_ph" if source == "polyhaven" else "textures_acg") / f"{asset_id}_{res}"
    maps: dict[str, Path] = {}
    if local_dir.is_dir():
        for fp in sorted(local_dir.iterdir()):
            low = fp.name.lower()
            if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
            if any(k in low for k in ("_diff", "_color", "_albedo", "_col_")): maps["albedo"] = fp
            elif any(k in low for k in ("_nor_gl", "_normalgl")): maps["normal"] = fp
            elif "_normaldx" in low and "normal" not in maps: maps["normal"] = fp
            elif any(k in low for k in ("_rough", "_roughness")): maps["roughness"] = fp
            elif any(k in low for k in ("_metal", "_metallic", "_metalness")): maps["metallic"] = fp
            elif any(k in low for k in ("_ao_", "_ao.", "_ambientocclusion")): maps["ao"] = fp
    if "albedo" in maps and ("roughness" in maps or "normal" in maps): return maps
    try: return cc0.fetch_polyhaven_pbr(asset_id, res=res) if source == "polyhaven" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception: return maps


def _pbr_base(
    name: str, source: str, asset_id: str, res: str, root: Any, scale: float,
    tint: RGBA, norm_s: float = 0.50, rough_mult: float = 1.0, r_range: tuple[float, float] | None = None,
) -> tuple[Any, Any, Any]:
    maps = _fetch_pbr_maps(source, asset_id, res)
    if maps:
        if bpy.data.materials.get(name) is not None: bpy.data.materials.remove(bpy.data.materials[name])
        mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=norm_s, roughness_mult=rough_mult, tint_rgba=tint, coord_object=root)
        nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        mat, nt, bsdf = _new_mat(name); bsdf.inputs["Base Color"].default_value = tint
    if r_range is not None:
        r_in = bsdf.inputs["Roughness"]
        if (src := _unlink_src(nt, r_in)) is not None: nt.links.new(_map_range(nt, src, 0.10, 0.90, r_range[0], r_range[1]), r_in)
        else: r_in.default_value = 0.5 * (r_range[0] + r_range[1])
    return mat, nt, bsdf


def _build_vdi30_polymer(
    name: str, aid: str, hero: Any, tint: RGBA, r_range: tuple[float, float],
    spec_lvl: float, spec_tint: RGBA, sheen_w: float, sheen_tint: RGBA,
    vor_scale: float, bump_s: float, bump_d: float, ao_dark: RGBA, coat: float = 0.0,
    em_hook: tuple[str, RGBA] | None = None,
) -> bpy.types.Material:
    mat, nt, bsdf = _pbr_base(name, "ambientcg", aid, "2K-JPG", hero, 14.0, tint, 0.22, r_range=r_range)
    vec = _obj_vec(nt, hero); vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", float(vor_scale)
    if "Smoothness" in vor.inputs: vor.inputs["Smoothness"].default_value = 0.26
    nt.links.new(vec, vor.inputs["Vector"])
    stipple = _mix(nt, "FLOAT", 0.50, 0.0, 0.0, a_sock=_noise(nt, vec, 560.0, 8.0, 0.65), b_sock=vor.outputs["Distance"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), spec_tint), (("Sheen Weight",), sheen_w), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    _chain_bump(nt, stipple, bsdf, bump_s, bump_d); _apply_local_ao(nt, bsdf, ao_dark, 0.012)
    if em_hook is not None: _add_emission_hook(nt, bsdf, em_hook[0], em_hook[1])
    return mat


def _build_machined_metal(
    name: str, src: str, aid: str, res: str, hero: Any, scale: float, tint: RGBA,
    r_range: tuple[float, float], met: float, aniso: float, coat: float, brush: VEC3,
    spec_tint: RGBA, ao_dark: RGBA, edge_col: RGBA | None = None, em_hook: tuple[str, RGBA] | None = None,
) -> bpy.types.Material:
    mat, nt, bsdf = _pbr_base(name, src, aid, res, hero, scale, tint, 0.16, r_range=r_range)
    _set_bsdf(bsdf, ((("Metallic",), met), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.58), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.03), (("Sheen Tint",), (0.04, 0.045, 0.055, 1.0)), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
    _chain_bump(nt, _noise(nt, _obj_vec(nt, hero, brush), 4.2, 6.0, 0.54), bsdf, 0.032, 0.00010)
    _apply_local_ao(nt, bsdf, ao_dark, 0.010)
    if edge_col is not None: _apply_edge_wear(nt, bsdf, hero, edge_col, max(0.08, r_range[0] - 0.03), 0.540, 0.602)
    if em_hook is not None: _add_emission_hook(nt, bsdf, em_hook[0], em_hook[1])
    return mat


def _apply_denim_fallback(nt: Any, bsdf: Any, dummy: Any, dark_c: RGBA, warp_c: RGBA) -> None:
    """Procedural dark raw-indigo diagonal twill fallback (NEVER flat baby-blue if PBR maps are unavailable)."""
    tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 72.0, 1.4
    nt.links.new(_obj_vec(nt, dummy, (3.2, 3.2, 3.2)), tw.inputs["Vector"])
    slub = _noise(nt, _obj_vec(nt, dummy, (16.0, 16.0, 16.0)), 14.0, 6.0, 0.62)
    pat = _mix(nt, "FLOAT", 0.35, 0.0, 0.0, a_sock=tw.outputs["Fac"], b_sock=slub)
    nt.links.new(_mix(nt, "RGBA", pat, dark_c, warp_c), bsdf.inputs["Base Color"])
    _chain_bump(nt, pat, bsdf, 0.42, 0.00065)


def _apply_raw_indigo_denim(
    name: str, aid: str, dummy: Any, scale: float, dark_c: RGBA, hi_c: RGBA, tw_s: float, r_rng: tuple[float, float], sh_w: float,
) -> bpy.types.Material:
    mat, nt, bsdf = _pbr_base(name, "polyhaven", aid, "2k", dummy, scale, (1.0, 1.0, 1.0, 1.0), 0.85, r_range=r_rng)
    # Two-scale readable diagonal woven twill + subtle cross-weft slub
    tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 62.0, 1.35
    nt.links.new(_obj_vec(nt, dummy, (3.0, 3.0, 3.0)), tw.inputs["Vector"])
    weft = nt.nodes.new("ShaderNodeTexWave"); weft.wave_type, weft.bands_direction = "BANDS", "X"
    weft.inputs["Scale"].default_value, weft.inputs["Distortion"].default_value = 165.0, 0.9
    nt.links.new(_obj_vec(nt, dummy, (3.0, 3.0, 3.0)), weft.inputs["Vector"])
    slub = _noise(nt, _obj_vec(nt, dummy, (14.0, 14.0, 14.0)), 18.0, 6.0, 0.66)
    tw_h = _mix(nt, "FLOAT", 0.30, 0.0, 0.0, a_sock=_mix(nt, "FLOAT", 0.28, 0.0, 0.0, a_sock=tw.outputs["Fac"], b_sock=weft.outputs["Fac"]), b_sock=slub)
    if bsdf.inputs["Base Color"].is_linked:
        src = _unlink_src(nt, bsdf.inputs["Base Color"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs["Color"])
        tex_fac = _mix(nt, "FLOAT", 0.24, 0.0, 0.0, a_sock=_map_range(nt, bw.outputs["Val"], 0.04, 0.38, 0.0, 1.0, "SMOOTHSTEP"), b_sock=tw_h)
        nt.links.new(_mix(nt, "RGBA", tex_fac, dark_c, hi_c), bsdf.inputs["Base Color"])
    else: _apply_denim_fallback(nt, bsdf, dummy, dark_c, hi_c)
    _chain_bump(nt, tw_h, bsdf, tw_s, 0.00105)
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Specular Tint",), (0.006, 0.012, 0.028, 1.0)), (("Sheen Weight",), sh_w), (("Sheen Tint",), (0.008, 0.015, 0.036, 1.0))))
    _apply_local_ao(nt, bsdf, (0.0008, 0.0016, 0.0045, 1.0), 0.042)
    return mat


def _build_wardrobe(dummy: Any) -> dict[str, bpy.types.Material]:
    m_jkt = _apply_raw_indigo_denim("Mat_Taser_Denim_Jacket", "denim_fabric", dummy, 9.5, (0.0020, 0.0042, 0.0115, 1.0), (0.0085, 0.0155, 0.036, 1.0), 0.68, (0.86, 0.94), 0.14)
    m_jns = _apply_raw_indigo_denim("Mat_Taser_Denim_Jeans", "denim_fabric_06", dummy, 11.0, (0.0020, 0.0042, 0.0115, 1.0), (0.0085, 0.0155, 0.036, 1.0), 0.72, (0.84, 0.92), 0.18)
    m_bt, nt_b, bsdf_b = _pbr_base("Mat_Taser_Boot_Leather", "ambientcg", "Leather034D", "2K-JPG", dummy, 10.0, (0.036, 0.024, 0.017, 1.0), 0.64, r_range=(0.46, 0.64))
    vor = nt_b.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 440.0
    nt_b.links.new(_obj_vec(nt_b, dummy), vor.inputs["Vector"])
    _set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.26), (("Specular Tint",), (0.08, 0.055, 0.042, 1.0)), (("Sheen Weight",), 0.10), (("Sheen Tint",), (0.035, 0.024, 0.018, 1.0))))
    _chain_bump(nt_b, vor.outputs["Distance"], bsdf_b, 0.26, 0.00042); _apply_local_ao(nt_b, bsdf_b, (0.008, 0.005, 0.003, 1.0), 0.026)
    return {"denim_jacket": m_jkt, "denim_jeans": m_jns, "boot_leather": m_bt}


def _build_anatomy(dummy: Any) -> dict[str, bpy.types.Material]:
    return MANAT.build_anatomy_materials(dummy)


def _build_lab_and_brand(hero: Any, env_root: Any) -> dict[str, bpy.types.Material]:
    m_mat, nt_m, bsdf_m = _pbr_base("Mat_Taser_CrashMat_Blue", "ambientcg", "Leather034D", "2K-JPG", env_root, 4.5, (1.0, 1.0, 1.0, 1.0), 0.85, r_range=(0.36, 0.50))
    # Heavy-duty pebbled royal-blue gym vinyl with leather grain + subtle broad crease bump
    if (src_c := _unlink_src(nt_m, bsdf_m.inputs["Base Color"])) is not None:
        bw = nt_m.nodes.new("ShaderNodeRGBToBW"); nt_m.links.new(src_c, bw.inputs["Color"])
        nt_m.links.new(_mix(nt_m, "RGBA", _map_range(nt_m, bw.outputs["Val"], 0.04, 0.36, 0.0, 1.0, "LINEAR"), (0.028, 0.115, 0.44, 1.0), (0.075, 0.30, 0.88, 1.0)), bsdf_m.inputs["Base Color"])
    else: bsdf_m.inputs["Base Color"].default_value = (0.05, 0.20, 0.66, 1.0)
    _set_bsdf(bsdf_m, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.34), (("Specular Tint",), (0.14, 0.26, 0.60, 1.0)), (("Sheen Weight",), 0.08), (("Sheen Tint",), (0.04, 0.10, 0.30, 1.0)), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.26)))
    _chain_bump(nt_m, _noise(nt_m, _obj_vec(nt_m, env_root), 3.4, 4.0, 0.50), bsdf_m, 0.18, 0.0038)
    _apply_local_ao(nt_m, bsdf_m, (0.010, 0.045, 0.18, 1.0), 0.045)

    m_fl, nt_f, bsdf_f = _pbr_base("Mat_Taser_Lab_Floor", "ambientcg", "Tiles107", "2K-JPG", env_root, 0.65, (0.78, 0.83, 0.88, 1.0), 0.42, r_range=(0.22, 0.38))
    _set_bsdf(bsdf_f, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.44), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.16)))
    _apply_local_ao(nt_f, bsdf_f, (0.42, 0.48, 0.54, 1.0), 0.05)

    # Clean matte clinical architectural wall panels `(0.74, 0.78, 0.82)`, Rough 0.55 (ZERO bathroom tiles!)
    m_wl, nt_w, bsdf_w = _new_mat("Mat_Taser_Lab_Wall")
    n_wl = _noise(nt_w, _obj_vec(nt_w, env_root), 36.0, 5.0, 0.54)
    nt_w.links.new(_mix(nt_w, "RGBA", n_wl, (0.70, 0.74, 0.78, 1.0), (0.76, 0.80, 0.84, 1.0)), bsdf_w.inputs["Base Color"])
    _set_bsdf(bsdf_w, ((("Metallic",), 0.0), (("Roughness",), 0.55), (("Specular IOR Level", "Specular"), 0.22)))
    _chain_bump(nt_w, n_wl, bsdf_w, 0.04, 0.0003); _apply_local_ao(nt_w, bsdf_w, (0.48, 0.52, 0.56, 1.0), 0.18)

    m_br, nt_br, bsdf_br = _new_mat("Mat_Taser_Stencil_Brand")
    n_ink = _noise(nt_br, _obj_vec(nt_br, hero), 680.0, 5.0, 0.56)
    nt_br.links.new(_mix(nt_br, "RGBA", n_ink, (0.008, 0.010, 0.012, 1.0), (0.018, 0.020, 0.024, 1.0)), bsdf_br.inputs["Base Color"])
    _set_bsdf(bsdf_br, ((("Metallic",), 0.06), (("Roughness",), 0.42), (("Specular IOR Level", "Specular"), 0.18)))
    _chain_bump(nt_br, n_ink, bsdf_br, 0.03, 0.00006)

    m_af, _, bsdf_af = _new_mat("Mat_Taser_AFID_Confetti")
    _set_bsdf(bsdf_af, ((("Base Color",), (0.96, 0.72, 0.04, 1.0)), (("Roughness",), 0.40), (("Specular IOR Level", "Specular"), 0.36)))
    return {"mat_blue": m_mat, "lab_floor": m_fl, "lab_wall": m_wl, "stencil_brand": m_br, "afid_confetti": m_af}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all clean brushed/PBR surface shaders + merge AgX VFX shaders from `taser_mat_vfx`."""
    hero, dummy, env_root = _pick_root(local_roots, "hero", "taser", "stage1"), _pick_root(local_roots, "dummy", "heart", "hero", "stage1"), _pick_root(local_roots, "env", "stage1", "hero")
    mats: dict[str, Any] = {
        "taser_yellow": _build_vdi30_polymer("Mat_Taser_SafetyYellow", "Plastic013A", hero, (0.66, 0.31, 0.0015, 1.0), (0.36, 0.42), 0.24, (0.78, 0.50, 0.06, 1.0), 0.02, (0.24, 0.12, 0.006, 1.0), 1150.0, 0.92, 0.0012, (0.055, 0.020, 0.0002, 1.0), coat=0.0),
        "taser_black": _build_vdi30_polymer("Mat_Taser_BlackGrip", "Plastic012A", hero, (0.012, 0.014, 0.018, 1.0), (0.64, 0.80), 0.18, (0.08, 0.09, 0.11, 1.0), 0.05, (0.025, 0.028, 0.034, 1.0), 1180.0, 0.50, 0.00055, (0.003, 0.004, 0.005, 1.0), coat=0.0),
        "taser_trigger": _build_vdi30_polymer("Mat_Taser_TriggerGlow", "Plastic012A", hero, (0.018, 0.020, 0.024, 1.0), (0.48, 0.64), 0.24, (0.14, 0.12, 0.10, 1.0), 0.04, (0.03, 0.03, 0.03, 1.0), 1100.0, 0.36, 0.00040, (0.005, 0.005, 0.006, 1.0), em_hook=("TriggerGlow", (1.0, 0.54, 0.04, 1.0))),
        "taser_clamp": _build_machined_metal("Mat_Taser_AnodizedClamp", "ambientcg", "Metal047A", "2K-JPG", hero, 24.0, (0.072, 0.078, 0.088, 1.0), (0.22, 0.30), 0.94, 0.58, 0.08, (24.0, 380.0, 380.0), (0.26, 0.29, 0.34, 1.0), (0.016, 0.018, 0.022, 1.0), (0.22, 0.25, 0.30, 1.0)),
        "taser_cut": _build_machined_metal("Mat_Taser_CutawayRim", "ambientcg", "Metal047A", "2K-JPG", hero, 20.0, (0.58, 0.63, 0.70, 1.0), (0.16, 0.26), 0.92, 0.50, 0.06, (16.0, 320.0, 320.0), (0.48, 0.52, 0.58, 1.0), (0.14, 0.16, 0.19, 1.0)),
        "nitrogen_steel": _build_machined_metal("Mat_Taser_NitrogenSteel", "ambientcg", "Metal032", "2K-JPG", hero, 14.0, (0.76, 0.80, 0.86, 1.0), (0.12, 0.22), 0.98, 0.56, 0.14, (360.0, 18.0, 18.0), (0.65, 0.69, 0.75, 1.0), (0.16, 0.18, 0.22, 1.0), (0.94, 0.96, 1.0, 1.0), em_hook=("N2Glow", (1.0, 0.58, 0.06, 1.0))),
        "copper_wire": _build_machined_metal("Mat_Taser_CopperWire", "ambientcg", "Metal057A", "2K-JPG", hero, 14.0, (0.92, 0.37, 0.12, 1.0), (0.12, 0.22), 0.99, 0.42, 0.18, (24.0, 280.0, 280.0), (0.85, 0.46, 0.24, 1.0), (0.24, 0.08, 0.02, 1.0), (1.0, 0.66, 0.30, 1.0), em_hook=("WireCharge", (0.12, 0.86, 1.0, 1.0))),
        "dart_steel": _build_machined_metal("Mat_Taser_DartSteel", "ambientcg", "Metal047A", "2K-JPG", hero, 12.0, (0.68, 0.72, 0.78, 1.0), (0.10, 0.18), 0.98, 0.54, 0.16, (18.0, 300.0, 300.0), (0.55, 0.58, 0.64, 1.0), (0.12, 0.14, 0.17, 1.0), (0.92, 0.95, 1.0, 1.0)),
    }
    mats.update(_build_wardrobe(dummy)); mats.update(_build_anatomy(dummy)); mats.update(_build_lab_and_brand(hero, env_root)); mats.update(MVFX.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
