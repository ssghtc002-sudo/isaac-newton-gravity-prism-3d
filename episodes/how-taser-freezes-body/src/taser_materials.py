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
            elif any(k in low for k in ("_disp", "_displacement", "_height")): maps["displacement"] = fp
    if "albedo" in maps and ("roughness" in maps or "normal" in maps or "displacement" in maps): return maps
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


def _apply_woven_athletic_fabric(
    name: str, src_cat: str, aid: str, res: str, dummy: Any, scale: float,
    dark_c: RGBA, hi_c: RGBA, bump_s: float, r_rng: tuple[float, float], sh_w: float,
) -> bpy.types.Material:
    """True visible 2K woven navy jersey & denim PBR (`box_projection=True`, `scale=2.8-3.8`, strong disp thread relief, `Sheen<=0.12`)."""
    maps = _fetch_pbr_maps(src_cat, aid, res)
    mat, nt, bsdf = _pbr_base(name, src_cat, aid, res, dummy, scale, (1.0, 1.0, 1.0, 1.0), 0.0, r_range=r_rng)
    map_n = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    drape = _noise(nt, _obj_vec(nt, dummy, (2.2, 2.2, 2.6)), 3.2, 5.0, 0.54)
    disp_sock = None
    if "displacement" in maps and map_n is not None:
        td = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(maps["displacement"]), check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        td.image, td.projection, td.projection_blend = img, "BOX", 0.25
        nt.links.new(map_n.outputs["Vector"], td.inputs["Vector"])
        disp_sock = _map_range(nt, td.outputs["Color"], 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    if bsdf.inputs["Base Color"].is_linked:
        src = _unlink_src(nt, bsdf.inputs["Base Color"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs["Color"])
        tex_hi = _map_range(nt, bw.outputs["Val"], 0.14, 0.78, 0.0, 1.0, "SMOOTHSTEP")
        weave_c = _mix(nt, "FLOAT", 0.48, 0.0, 0.0, a_sock=tex_hi, b_sock=disp_sock) if disp_sock is not None else tex_hi
        tex_fac = _mix(nt, "FLOAT", 0.18, 0.0, 0.0, a_sock=weave_c, b_sock=drape)
        nt.links.new(_mix(nt, "RGBA", tex_fac, dark_c, hi_c), bsdf.inputs["Base Color"])
    else:
        nt.links.new(_mix(nt, "RGBA", drape, dark_c, hi_c), bsdf.inputs["Base Color"])
    if disp_sock is not None:
        _chain_bump(nt, disp_sock, bsdf, bump_s, 0.0022)
    _chain_bump(nt, drape, bsdf, 0.28, 0.0032)
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Specular Tint",), (0.010, 0.024, 0.062, 1.0)), (("Sheen Weight",), min(0.14, sh_w)), (("Sheen Tint",), (0.010, 0.025, 0.070, 1.0))))
    _apply_local_ao(nt, bsdf, (0.0012, 0.0035, 0.011, 1.0), 0.065)
    return mat


def _build_wardrobe(dummy: Any) -> dict[str, bpy.types.Material]:
    m_jkt = _apply_woven_athletic_fabric("Mat_Taser_Denim_Jacket", "polyhaven", "rough_linen", "2k", dummy, 3.2, (0.0055, 0.018, 0.056, 1.0), (0.028, 0.072, 0.175, 1.0), 1.30, (0.82, 0.94), 0.11)
    m_jns = _apply_woven_athletic_fabric("Mat_Taser_Denim_Jeans", "polyhaven", "denim_fabric", "2k", dummy, 3.6, (0.0044, 0.0110, 0.032, 1.0), (0.025, 0.054, 0.122, 1.0), 1.55, (0.76, 0.90), 0.14)
    nt_j = m_jns.node_tree; bsdf_j = next(n for n in nt_j.nodes if n.type == "BSDF_PRINCIPLED")
    for n in nt_j.nodes:
        if n.type == "TEX_IMAGE":
            n.projection, n.projection_blend = "BOX", 0.35
    tw_v = _obj_vec(nt_j, dummy, (1.0, 1.0, 1.0))
    tw = nt_j.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value, tw.inputs["Detail"].default_value = 185.0, 0.85, 5.0
    nt_j.links.new(tw_v, tw.inputs["Vector"])
    tw_w = nt_j.nodes.new("ShaderNodeTexWave"); tw_w.wave_type, tw_w.bands_direction = "BANDS", "Z"
    tw_w.inputs["Scale"].default_value, tw_w.inputs["Distortion"].default_value, tw_w.inputs["Detail"].default_value = 210.0, 0.60, 4.0
    nt_j.links.new(tw_v, tw_w.inputs["Vector"])
    tw_mix = _mix(nt_j, "FLOAT", 0.32, 0.0, 0.0, a_sock=tw.outputs["Fac"], b_sock=tw_w.outputs["Fac"])
    if (j_csrc := _unlink_src(nt_j, bsdf_j.inputs["Base Color"])) is not None:
        nt_j.links.new(_mix(nt_j, "RGBA", _map_range(nt_j, tw_mix, 0.18, 0.84, 0.0, 0.24, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), (0.042, 0.088, 0.185, 1.0), a_sock=j_csrc), bsdf_j.inputs["Base Color"])
    _chain_bump(nt_j, tw_mix, bsdf_j, 0.72, 0.0022)
    _set_bsdf(bsdf_j, ((("Sheen Weight",), 0.25), (("Sheen Tint",), (0.024, 0.052, 0.125, 1.0))))
    m_bt, nt_b, bsdf_b = _pbr_base("Mat_Taser_Boot_Leather", "ambientcg", "Leather034D", "2K-JPG", dummy, 10.0, (0.036, 0.024, 0.017, 1.0), 0.64, r_range=(0.46, 0.64))
    vor = nt_b.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 440.0
    nt_b.links.new(_obj_vec(nt_b, dummy), vor.inputs["Vector"])
    _set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.26), (("Specular Tint",), (0.08, 0.055, 0.042, 1.0)), (("Sheen Weight",), 0.10), (("Sheen Tint",), (0.035, 0.024, 0.018, 1.0))))
    _chain_bump(nt_b, vor.outputs["Distance"], bsdf_b, 0.26, 0.00042); _apply_local_ao(nt_b, bsdf_b, (0.008, 0.005, 0.003, 1.0), 0.026)
    return {"denim_jacket": m_jkt, "denim_jeans": m_jns, "boot_leather": m_bt}


def _build_anatomy(dummy: Any) -> dict[str, bpy.types.Material]:
    return MANAT.build_anatomy_materials(dummy)


def _build_lab_and_brand(hero: Any, env_root: Any) -> dict[str, bpy.types.Material]:
    m_mat, nt_m, bsdf_m = _pbr_base("Mat_Taser_CrashMat_Blue", "ambientcg", "Leather034D", "2K-JPG", env_root, 2.2, (1.0, 1.0, 1.0, 1.0), 1.15, r_range=(0.38, 0.62))
    mvec = _obj_vec(nt_m, env_root)
    pebble = _noise(nt_m, mvec, 92.0, 8.0, 0.68)
    crease = _noise(nt_m, _obj_vec(nt_m, env_root, (1.8, 1.3, 2.0)), 3.6, 5.0, 0.58)
    vin_h = _mix(nt_m, "FLOAT", 0.50, 0.0, 0.0, a_sock=pebble, b_sock=crease)
    if (src_c := _unlink_src(nt_m, bsdf_m.inputs["Base Color"])) is not None:
        bw = nt_m.nodes.new("ShaderNodeRGBToBW"); nt_m.links.new(src_c, bw.inputs["Color"])
        fac_v = _mix(nt_m, "FLOAT", 0.36, 0.0, 0.0, a_sock=_map_range(nt_m, bw.outputs["Val"], 0.06, 0.36, 0.0, 1.0, "SMOOTHSTEP"), b_sock=vin_h)
        nt_m.links.new(_mix(nt_m, "RGBA", fac_v, (0.008, 0.030, 0.145, 1.0), (0.032, 0.105, 0.385, 1.0)), bsdf_m.inputs["Base Color"])
    else:
        nt_m.links.new(_mix(nt_m, "RGBA", vin_h, (0.008, 0.030, 0.145, 1.0), (0.032, 0.105, 0.385, 1.0)), bsdf_m.inputs["Base Color"])
    _set_bsdf(bsdf_m, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.32), (("Specular Tint",), (0.10, 0.22, 0.52, 1.0)), (("Sheen Weight",), 0.10), (("Sheen Tint",), (0.025, 0.07, 0.22, 1.0)), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.28)))
    _chain_bump(nt_m, vin_h, bsdf_m, 0.48, 0.0036)
    _apply_local_ao(nt_m, bsdf_m, (0.003, 0.012, 0.062, 1.0), 0.085)

    m_fl, nt_f, bsdf_f = _pbr_base("Mat_Taser_Lab_Floor", "ambientcg", "Tiles107", "2K-JPG", env_root, 0.65, (0.78, 0.83, 0.88, 1.0), 0.46, r_range=(0.20, 0.38))
    _set_bsdf(bsdf_f, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.46), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.15)))
    _apply_local_ao(nt_f, bsdf_f, (0.34, 0.40, 0.46, 1.0), 0.06)
    if (fl_src := _unlink_src(nt_f, bsdf_f.inputs["Base Color"])) is not None:
        ft_v = nt_f.nodes.new("ShaderNodeValue"); ft_v.name, ft_v.label, ft_v.outputs[0].default_value = "FloorTone", "FloorTone", 1.0
        hsv_f = nt_f.nodes.new("ShaderNodeHueSaturation"); hsv_f.inputs["Saturation"].default_value = 1.04
        nt_f.links.new(ft_v.outputs[0], hsv_f.inputs["Value"]); nt_f.links.new(fl_src, hsv_f.inputs["Color"]); nt_f.links.new(hsv_f.outputs["Color"], bsdf_f.inputs["Base Color"])

    m_wl, nt_w, bsdf_w = _new_mat("Mat_Taser_Lab_Wall")
    n_wl = _noise(nt_w, _obj_vec(nt_w, env_root), 36.0, 5.0, 0.54)
    nt_w.links.new(_mix(nt_w, "RGBA", n_wl, (0.70, 0.74, 0.78, 1.0), (0.76, 0.80, 0.84, 1.0)), bsdf_w.inputs["Base Color"])
    _set_bsdf(bsdf_w, ((("Metallic",), 0.0), (("Roughness",), 0.55), (("Specular IOR Level", "Specular"), 0.22)))
    _chain_bump(nt_w, n_wl, bsdf_w, 0.04, 0.0003); _apply_local_ao(nt_w, bsdf_w, (0.48, 0.52, 0.56, 1.0), 0.18)

    m_wr, nt_wr, bsdf_wr = _pbr_base("Mat_Taser_Lab_WallRear", "ambientcg", "Concrete031", "2K-JPG", env_root, 0.55, (0.44, 0.49, 0.56, 1.0), 0.42, r_range=(0.50, 0.68))
    _set_bsdf(bsdf_wr, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24)))
    _apply_local_ao(nt_wr, bsdf_wr, (0.20, 0.24, 0.29, 1.0), 0.24)

    m_br, nt_br, bsdf_br = _new_mat("Mat_Taser_Stencil_Brand")
    n_ink = _noise(nt_br, _obj_vec(nt_br, hero), 680.0, 5.0, 0.56)
    nt_br.links.new(_mix(nt_br, "RGBA", n_ink, (0.008, 0.010, 0.012, 1.0), (0.018, 0.020, 0.024, 1.0)), bsdf_br.inputs["Base Color"])
    _set_bsdf(bsdf_br, ((("Metallic",), 0.06), (("Roughness",), 0.42), (("Specular IOR Level", "Specular"), 0.18)))
    _chain_bump(nt_br, n_ink, bsdf_br, 0.03, 0.00006)

    m_af, _, bsdf_af = _new_mat("Mat_Taser_AFID_Confetti")
    _set_bsdf(bsdf_af, ((("Base Color",), (0.96, 0.72, 0.04, 1.0)), (("Roughness",), 0.40), (("Specular IOR Level", "Specular"), 0.36)))
    return {"mat_blue": m_mat, "lab_floor": m_fl, "lab_wall": m_wl, "lab_wall_rear": m_wr, "stencil_brand": m_br, "afid_confetti": m_af}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all clean brushed/PBR surface shaders + merge AgX VFX shaders from `taser_mat_vfx`."""
    hero, dummy, env_root = _pick_root(local_roots, "hero", "taser", "stage1"), _pick_root(local_roots, "dummy", "heart", "hero", "stage1"), _pick_root(local_roots, "env", "stage1", "hero")
    mats: dict[str, Any] = {
        "taser_yellow": _build_vdi30_polymer("Mat_Taser_SafetyYellow", "Plastic013A", hero, (0.66, 0.31, 0.0015, 1.0), (0.36, 0.42), 0.24, (0.78, 0.50, 0.06, 1.0), 0.02, (0.24, 0.12, 0.006, 1.0), 1150.0, 0.92, 0.0012, (0.055, 0.020, 0.0002, 1.0), coat=0.0),
        "taser_black": _build_vdi30_polymer("Mat_Taser_BlackGrip", "Plastic012A", hero, (0.012, 0.014, 0.018, 1.0), (0.64, 0.80), 0.18, (0.08, 0.09, 0.11, 1.0), 0.05, (0.025, 0.028, 0.034, 1.0), 1180.0, 0.50, 0.00055, (0.003, 0.004, 0.005, 1.0), coat=0.0),
        "taser_trigger": _build_vdi30_polymer("Mat_Taser_TriggerGlow", "Plastic012A", hero, (0.018, 0.020, 0.024, 1.0), (0.48, 0.64), 0.24, (0.14, 0.12, 0.10, 1.0), 0.04, (0.03, 0.03, 0.03, 1.0), 1100.0, 0.36, 0.00040, (0.005, 0.005, 0.006, 1.0), em_hook=("TriggerGlow", (1.0, 0.54, 0.04, 1.0))),
        "taser_clamp": _build_machined_metal("Mat_Taser_AnodizedClamp", "ambientcg", "Metal047A", "2K-JPG", hero, 24.0, (0.072, 0.078, 0.088, 1.0), (0.22, 0.30), 0.94, 0.58, 0.08, (24.0, 380.0, 380.0), (0.26, 0.29, 0.34, 1.0), (0.016, 0.018, 0.022, 1.0), (0.22, 0.25, 0.30, 1.0)),
        "taser_cut": _build_machined_metal("Mat_Taser_CutawayRim", "ambientcg", "Metal047A", "2K-JPG", hero, 20.0, (0.58, 0.63, 0.70, 1.0), (0.16, 0.26), 0.92, 0.50, 0.06, (16.0, 320.0, 320.0), (0.48, 0.52, 0.58, 1.0), (0.14, 0.16, 0.19, 1.0)),
        "nitrogen_steel": _build_machined_metal("Mat_Taser_NitrogenSteel", "ambientcg", "Metal032", "2K-JPG", hero, 14.0, (0.76, 0.80, 0.86, 1.0), (0.12, 0.22), 0.98, 0.56, 0.14, (360.0, 18.0, 18.0), (0.65, 0.69, 0.75, 1.0), (0.16, 0.18, 0.22, 1.0), (0.94, 0.96, 1.0, 1.0), em_hook=("N2Glow", (0.20, 0.84, 1.0, 1.0))),
        "copper_wire": _build_machined_metal("Mat_Taser_CopperWire", "ambientcg", "Metal057A", "2K-JPG", hero, 14.0, (0.92, 0.37, 0.12, 1.0), (0.12, 0.22), 0.99, 0.42, 0.18, (24.0, 280.0, 280.0), (0.85, 0.46, 0.24, 1.0), (0.24, 0.08, 0.02, 1.0), (1.0, 0.66, 0.30, 1.0), em_hook=("WireCharge", (0.12, 0.86, 1.0, 1.0))),
        "dart_steel": _build_machined_metal("Mat_Taser_DartSteel", "ambientcg", "Metal047A", "2K-JPG", hero, 12.0, (0.68, 0.72, 0.78, 1.0), (0.10, 0.18), 0.98, 0.54, 0.16, (18.0, 300.0, 300.0), (0.55, 0.58, 0.64, 1.0), (0.12, 0.14, 0.17, 1.0), (0.92, 0.95, 1.0, 1.0)),
    }
    mats.update(_build_wardrobe(dummy)); mats.update(_build_anatomy(dummy)); mats.update(_build_lab_and_brand(hero, env_root)); mats.update(MVFX.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
