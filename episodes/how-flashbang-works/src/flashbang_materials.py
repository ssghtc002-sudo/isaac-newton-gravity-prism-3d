"""flashbang_materials.py — Episode #12 Real 2K PBR Tactical Metals, Concrete, Anatomy & Wardrobe Shaders (<= 340 lines).

Exports `build_materials(local_roots)` returning:
  "m84_steel", "m84_cut", "alu_core", "brass_fuze", "concrete_floor", "concrete_wall",
  "cornea_glass", "sclera_tissue", "iris_macro", "retina_tissue", "ear_bone",
  "eardrum_membrane", "balance_fluid", "bdu_fabric", "boot_leather", "crash_mat",
  "stencil_brand", plus merged VFX keys from `flashbang_mat_vfx`.
"""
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
import flashbang_mat_vfx as MVFX  # noqa: E402

RGBA = tuple[float, float, float, float]


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs:
                sock = bsdf.inputs[nm]
                if sock.type == "RGBA" and isinstance(val, (int, float)):
                    sock.default_value = (float(val), float(val), float(val), 1.0)
                elif sock.type not in ("RGBA", "VECTOR") and isinstance(val, (tuple, list)):
                    sock.default_value = float(val[0])
                else:
                    sock.default_value = val
                break


def _unlink_src(nt: Any, sock: Any) -> Any:
    if not sock.is_linked:
        return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src


_obj_vec = MVFX._obj_vec
_math = MVFX._math
_map_range = MVFX._map_range
_mix = MVFX._mix
_shadow_bypass = MVFX._shadow_bypass


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58) -> Any:
    return MVFX._noise(nt, vec_sock, scale, detail=detail, rough=rough).outputs["Fac"]


def _chain_bump(nt: Any, h_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.014) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src = _unlink_src(nt, bsdf.inputs["Base Color"])
    base_v = tuple(bsdf.inputs["Base Color"].default_value)
    fac = _map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", fac, dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _apply_edge_wear(nt: Any, bsdf: Any, root: Any, edge_col: RGBA, edge_r: float, p_lo: float = 0.520, p_hi: float = 0.580) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, root), 180.0, detail=6.0, rough=0.60)
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.22, 0.80, 0.20, 0.48), clamp=True)
    for sock, dtype, tgt_v in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_r)):
        src = _unlink_src(nt, sock)
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, wear, base_v, tgt_v, a_sock=src), sock)


def _fetch_pbr_maps(source: str, asset_id: str, res: str) -> dict[str, Path]:
    """Offline-resilient 2K PBR loader returning canonical keys."""
    local_dir = cc0.DEFAULT_CACHE_DIR / ("textures_ph" if source == "polyhaven" else "textures_acg") / f"{asset_id}_{res}"
    maps: dict[str, Path] = {}
    if local_dir.is_dir():
        for fp in sorted(local_dir.iterdir()):
            low = fp.name.lower()
            if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"):
                continue
            if any(k in low for k in ("_diff", "_color", "_albedo", "_col_")): maps["albedo"] = fp
            elif any(k in low for k in ("_nor_gl", "_normalgl")): maps["normal"] = fp
            elif "_normaldx" in low and "normal" not in maps: maps["normal"] = fp
            elif any(k in low for k in ("_disp", "_displacement", "_height")): maps["displacement"] = fp
            elif any(k in low for k in ("_rough", "_roughness")): maps["roughness"] = fp
            elif any(k in low for k in ("_metal", "_metallic", "_metalness")): maps["metallic"] = fp
            elif any(k in low for k in ("_ao_", "_ao.", "_ambientocclusion")): maps["ao"] = fp
    if "albedo" in maps and ("roughness" in maps or "normal" in maps):
        return maps
    try:
        return cc0.fetch_polyhaven_pbr(asset_id, res=res) if source == "polyhaven" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception:  # noqa: BLE001
        return maps


def _pbr_base(
    name: str, source: str, asset_id: str, res: str, root: Any, scale: float,
    tint: RGBA, bump_s: float = 0.55, rough_mult: float = 1.0, r_range: tuple[float, float] | None = None,
) -> tuple[Any, Any, Any]:
    maps = _fetch_pbr_maps(source, asset_id, res)
    if maps:
        if bpy.data.materials.get(name) is not None:
            bpy.data.materials.remove(bpy.data.materials[name])
        safe_maps = {k: v for k, v in maps.items() if k != "normal"}
        mat = cc0.build_pbr_material(
            name, safe_maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=0.0, roughness_mult=rough_mult, tint_rgba=tint, coord_object=root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bump_fp = safe_maps.get("displacement") or safe_maps.get("roughness")
        if bump_fp is not None and bump_s > 1e-4:
            mp = next((n for n in nt.nodes if n.type == "MAPPING"), None)
            t_bmp = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(str(bump_fp), check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            t_bmp.image, t_bmp.projection, t_bmp.projection_blend = img, "BOX", 0.25
            if mp is not None:
                nt.links.new(mp.outputs["Vector"], t_bmp.inputs["Vector"])
            _chain_bump(nt, t_bmp.outputs["Color"], bsdf, bump_s * 0.26, 0.0018)
    else:
        mat, nt, bsdf, _ = _new_mat(name)
        bsdf.inputs["Base Color"].default_value = tint
    if r_range is not None:
        r_in = bsdf.inputs["Roughness"]
        if (src := _unlink_src(nt, r_in)) is not None:
            nt.links.new(_map_range(nt, src, 0.10, 0.90, r_range[0], r_range[1]), r_in)
        else:
            r_in.default_value = 0.5 * (r_range[0] + r_range[1])
    return mat, nt, bsdf


def _build_m84_metals() -> dict[str, bpy.types.Material]:
    """Blued steel (metallic 1.0, crisp rough 0.22-0.33, anisotropic), CNC rim, alu, brass & matte stencil."""
    m_st, nt_s, b_s = _pbr_base("Mat_FB_M84_Steel", "ambientcg", "Metal009", "2K-JPG", None, 10.0, (0.17, 0.20, 0.25, 1.0), 0.28, r_range=(0.22, 0.33))
    _set_bsdf(b_s, ((("Metallic",), 1.0), (("Anisotropic",), 0.50), (("Specular IOR Level", "Specular"), 0.62), (("Coat Weight", "Clearcoat"), 0.04), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    _chain_bump(nt_s, _noise(nt_s, _obj_vec(nt_s, None, (28.0, 280.0, 280.0)), 3.4, 6.0, 0.58), b_s, 0.045, 0.00014)
    _apply_local_ao(nt_s, b_s, (0.04, 0.048, 0.062, 1.0), 0.014)
    _apply_edge_wear(nt_s, b_s, None, (0.42, 0.46, 0.52, 1.0), 0.18)

    m_cut, nt_c, b_c, _ = _new_mat("Mat_FB_M84_Cut")
    n_mill = _noise(nt_c, _obj_vec(nt_c, None, (10.0, 12.0, 420.0)), 3.8, 5.5, 0.52)
    nt_c.links.new(_mix(nt_c, "RGBA", n_mill, (0.64, 0.68, 0.74, 1.0), (0.78, 0.81, 0.86, 1.0)), b_c.inputs["Base Color"])
    nt_c.links.new(_map_range(nt_c, n_mill, 0.15, 0.85, 0.15, 0.25), b_c.inputs["Roughness"])
    _set_bsdf(b_c, ((("Metallic",), 0.96), (("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.68), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_c, n_mill, b_c, 0.055, 0.00009)

    m_alu, nt_a, b_a = _pbr_base("Mat_FB_Alu_Core", "ambientcg", "Metal051A", "2K-JPG", None, 12.0, (0.72, 0.76, 0.82, 1.0), 0.20, r_range=(0.16, 0.26))
    _set_bsdf(b_a, ((("Metallic",), 0.97), (("Anisotropic",), 0.56), (("Specular IOR Level", "Specular"), 0.66)))
    _chain_bump(nt_a, _noise(nt_a, _obj_vec(nt_a, None, (320.0, 320.0, 18.0)), 3.4, 5.5, 0.52), b_a, 0.03, 0.00009)
    _apply_local_ao(nt_a, b_a, (0.18, 0.20, 0.24, 1.0), 0.009)

    m_br, nt_b, b_b = _pbr_base("Mat_FB_Brass_Fuze", "ambientcg", "Metal032", "2K-JPG", None, 14.0, (0.84, 0.60, 0.18, 1.0), 0.22, r_range=(0.26, 0.38))
    _set_bsdf(b_b, ((("Metallic",), 0.96), (("Anisotropic",), 0.38), (("Specular IOR Level", "Specular"), 0.54), (("Coat Weight", "Clearcoat"), 0.0)))
    _apply_local_ao(nt_b, b_b, (0.20, 0.12, 0.030, 1.0), 0.008)
    _apply_edge_wear(nt_b, b_b, None, (0.94, 0.78, 0.38, 1.0), 0.24, 0.520, 0.580)

    m_mg, nt_mg, b_mg, _ = _new_mat("Mat_FB_MgAN_Powder")
    ov_mg = _obj_vec(nt_mg, None)
    n_mg = _noise(nt_mg, ov_mg, 720.0, detail=8.0, rough=0.76)
    vor_mg = nt_mg.nodes.new("ShaderNodeTexVoronoi"); vor_mg.feature, vor_mg.inputs["Scale"].default_value = "F1", 1150.0
    nt_mg.links.new(ov_mg, vor_mg.inputs["Vector"])
    fleck = _map_range(nt_mg, vor_mg.outputs["Color"], 0.72, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    col_mg = _mix(nt_mg, "RGBA", n_mg, (0.045, 0.048, 0.055, 1.0), (0.13, 0.14, 0.16, 1.0))
    nt_mg.links.new(_mix(nt_mg, "RGBA", fleck, (0.09, 0.10, 0.11, 1.0), (0.46, 0.48, 0.52, 1.0), a_sock=col_mg), b_mg.inputs["Base Color"])
    nt_mg.links.new(_map_range(nt_mg, n_mg, 0.15, 0.85, 0.62, 0.84), b_mg.inputs["Roughness"])
    _set_bsdf(b_mg, ((("Metallic",), 0.52), (("Specular IOR Level", "Specular"), 0.36), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_mg, _mix(nt_mg, "FLOAT", 0.55, 0.5, 0.5, a_sock=n_mg, b_sock=vor_mg.outputs["Distance"]), b_mg, 0.78, 0.00065)
    _apply_local_ao(nt_mg, b_mg, (0.010, 0.011, 0.014, 1.0), 0.010)

    m_stenc, nt_st, b_st, _ = _new_mat("Mat_FB_Stencil_Brand")
    n_st = _noise(nt_st, _obj_vec(nt_st, None), 680.0, 5.5, 0.58)
    nt_st.links.new(_mix(nt_st, "RGBA", n_st, (0.94, 0.94, 0.90, 1.0), (0.96, 0.96, 0.92, 1.0)), b_st.inputs["Base Color"])
    _set_bsdf(b_st, ((("Metallic",), 0.0), (("Roughness",), 0.64), (("Specular IOR Level", "Specular"), 0.14), (("Emission Strength",), 0.0)))
    _chain_bump(nt_st, n_st, b_st, 0.020, 0.00004)
    return {"m84_steel": m_st, "m84_cut": m_cut, "alu_core": m_alu, "brass_fuze": m_br, "mg_powder": m_mg, "stencil_brand": m_stenc}


def _build_concrete_and_gear(env_root: Any) -> dict[str, bpy.types.Material]:
    """Mode D dark concrete + tactical BDU (weave normal, sheen 0.45, rough 0.72-0.92) + boots + seamless quilted vinyl crash mat."""
    m_fl, nt_f, b_f = _pbr_base("Mat_FB_Concrete_Floor", "polyhaven", "concrete_floor_worn_001", "2k", env_root, 0.58, (0.30, 0.33, 0.39, 1.0), 0.95, r_range=(0.68, 0.88))
    _set_bsdf(b_f, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.30), (("Specular Tint",), (0.18, 0.22, 0.26, 1.0))))
    _chain_bump(nt_f, _noise(nt_f, _obj_vec(nt_f, env_root), 34.0, 8.0, 0.70), b_f, 0.20, 0.003)
    _apply_local_ao(nt_f, b_f, (0.015, 0.018, 0.024, 1.0), 0.18)

    m_wl, nt_w, b_w = _pbr_base("Mat_FB_Concrete_Wall", "polyhaven", "cracked_concrete_wall", "2k", env_root, 0.48, (0.24, 0.28, 0.34, 1.0), 1.05, r_range=(0.76, 0.94))
    _set_bsdf(b_w, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24)))
    _apply_local_ao(nt_w, b_w, (0.012, 0.015, 0.022, 1.0), 0.24)

    m_bdu, nt_u, b_u = _pbr_base("Mat_FB_BDU_Fabric", "polyhaven", "denim_fabric", "2k", None, 9.5, (0.026, 0.032, 0.028, 1.0), 0.70, r_range=(0.72, 0.92))
    ov_u = _obj_vec(nt_u, None, (240.0, 240.0, 240.0))
    wx, wy = nt_u.nodes.new("ShaderNodeTexWave"), nt_u.nodes.new("ShaderNodeTexWave")
    wx.bands_direction, wy.bands_direction = "X", "Z"
    wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value = 3.6, 3.6
    nt_u.links.new(ov_u, wx.inputs["Vector"]); nt_u.links.new(ov_u, wy.inputs["Vector"])
    _chain_bump(nt_u, _math(nt_u, "MAXIMUM", wx.outputs["Fac"], wy.outputs["Fac"], clamp=True), b_u, 0.24, 0.00045)
    _set_bsdf(b_u, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08), (("Sheen Weight",), 0.45), (("Sheen Tint",), (0.04, 0.048, 0.042, 1.0))))
    _apply_local_ao(nt_u, b_u, (0.005, 0.006, 0.006, 1.0), 0.030)

    m_bt, nt_l, b_l = _pbr_base("Mat_FB_Boot_Leather", "ambientcg", "Leather034D", "2K-JPG", None, 4.8, (0.016, 0.016, 0.018, 1.0), 0.45, r_range=(0.68, 0.84))
    vor = nt_l.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 380.0
    nt_l.links.new(_obj_vec(nt_l, None), vor.inputs["Vector"]); _chain_bump(nt_l, vor.outputs["Distance"], b_l, 0.10, 0.00030)
    _set_bsdf(b_l, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.04)))
    _apply_local_ao(nt_l, b_l, (0.004, 0.004, 0.006, 1.0), 0.035)

    m_cm, nt_cm, b_cm = _pbr_base("Mat_FB_CrashMat_Vinyl", "ambientcg", "Leather034D", "2K-JPG", env_root, 2.4, (0.016, 0.019, 0.016, 1.0), 0.45, r_range=(0.74, 0.90))
    ov_cm = _obj_vec(nt_cm, env_root, (4.2, 4.2, 4.2))
    qw1, qw2 = nt_cm.nodes.new("ShaderNodeTexWave"), nt_cm.nodes.new("ShaderNodeTexWave")
    qw1.bands_direction, qw2.bands_direction, qw1.wave_profile, qw2.wave_profile = "X", "Y", "TRI", "TRI"
    qw1.inputs["Scale"].default_value, qw2.inputs["Scale"].default_value = 3.2, 3.2
    nt_cm.links.new(ov_cm, qw1.inputs["Vector"]); nt_cm.links.new(ov_cm, qw2.inputs["Vector"])
    _chain_bump(nt_cm, _math(nt_cm, "POWER", _math(nt_cm, "MINIMUM", qw1.outputs["Fac"], qw2.outputs["Fac"], clamp=True), v1=0.45, clamp=True), b_cm, 0.62, 0.0050)
    _set_bsdf(b_cm, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.04)))
    _apply_local_ao(nt_cm, b_cm, (0.004, 0.005, 0.004, 1.0), 0.14)
    return {"concrete_floor": m_fl, "concrete_wall": m_wl, "bdu_fabric": m_bdu, "boot_leather": m_bt, "crash_mat": m_cm}


def _build_anatomy_materials() -> dict[str, bpy.types.Material]:
    """Cornea glass, fibrous sclera, choroid, radial iris, capillary retina, ochre ear bone & translucent liquid endolymph."""
    m_co, nt_co, b_co, out_co = _new_mat("Mat_FB_Cornea_Glass")
    _set_bsdf(b_co, ((("Base Color",), (0.96, 0.98, 1.0, 1.0)), (("Roughness",), 0.014), (("IOR",), 1.376), (("Transmission Weight", "Transmission"), 0.96), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.010)))
    _shadow_bypass(nt_co, b_co.outputs["BSDF"], out_co)

    m_sc, nt_sc, b_sc, _ = _new_mat("Mat_FB_Sclera_Tissue")
    ov_sc = _obj_vec(nt_sc, None, (85.0, 85.0, 85.0))
    n_sc = _noise(nt_sc, ov_sc, 2.6, 6.0, 0.60)
    v_sc = _map_range(nt_sc, _math(nt_sc, "ABSOLUTE", _math(nt_sc, "SUBTRACT", MVFX._domain_warped_noise(nt_sc, ov_sc, 2.2, 0.35, 5.8, detail=5.0, rough=0.60, dist=0.75), v1=0.50)), 0.0, 0.032, 0.35, 0.0, "SMOOTHSTEP")
    col_sc = _mix(nt_sc, "RGBA", n_sc, (0.80, 0.74, 0.70, 1.0), (0.93, 0.89, 0.85, 1.0))
    nt_sc.links.new(_mix(nt_sc, "RGBA", v_sc, (0.88, 0.84, 0.80, 1.0), (0.68, 0.24, 0.22, 1.0), a_sock=col_sc), b_sc.inputs["Base Color"])
    _set_bsdf(b_sc, ((("Roughness",), 0.26), (("Subsurface Weight",), 0.28), (("Subsurface Radius",), (1.0, 0.45, 0.32)), (("Subsurface Scale",), 0.002), (("Coat Weight", "Clearcoat"), 0.58), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    _chain_bump(nt_sc, n_sc, b_sc, 0.05, 0.00010)

    m_ch, nt_ch, b_ch, _ = _new_mat("Mat_FB_Choroid_Layer")
    n_ch = _noise(nt_ch, _obj_vec(nt_ch, None), 260.0, 6.0, 0.62)
    nt_ch.links.new(_mix(nt_ch, "RGBA", n_ch, (0.075, 0.012, 0.012, 1.0), (0.17, 0.028, 0.022, 1.0)), b_ch.inputs["Base Color"])
    _set_bsdf(b_ch, ((("Roughness",), 0.26), (("Subsurface Weight",), 0.18), (("Coat Weight", "Clearcoat"), 0.52), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
    _chain_bump(nt_ch, n_ch, b_ch, 0.08, 0.00012)

    m_ir, nt_ir, b_ir, _ = _new_mat("Mat_FB_Iris_Macro")
    sep_i = nt_ir.nodes.new("ShaderNodeSeparateXYZ"); nt_ir.links.new(_obj_vec(nt_ir, None), sep_i.inputs["Vector"])
    ang_i = _math(nt_ir, "ARCTAN2", sep_i.outputs["Z"], sep_i.outputs["X"])
    comb_i = nt_ir.nodes.new("ShaderNodeCombineXYZ")
    nt_ir.links.new(_math(nt_ir, "MULTIPLY", ang_i, v1=9.0), comb_i.inputs["X"])
    nt_ir.links.new(_math(nt_ir, "MULTIPLY", sep_i.outputs["Y"], v1=40.0), comb_i.inputs["Y"])
    nt_ir.links.new(_math(nt_ir, "SQRT", _math(nt_ir, "ADD", _math(nt_ir, "MULTIPLY", sep_i.outputs["X"], sep_i.outputs["X"]), _math(nt_ir, "MULTIPLY", sep_i.outputs["Z"], sep_i.outputs["Z"]))), comb_i.inputs["Z"])
    n_ir = _noise(nt_ir, comb_i.outputs["Vector"], 3.6, 7.0, 0.66)
    nt_ir.links.new(_mix(nt_ir, "RGBA", _map_range(nt_ir, n_ir, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.06, 0.18, 0.26, 1.0), (0.48, 0.30, 0.12, 1.0)), b_ir.inputs["Base Color"])
    _set_bsdf(b_ir, ((("Roughness",), 0.24), (("Subsurface Weight",), 0.20), (("Coat Weight", "Clearcoat"), 0.48), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
    _chain_bump(nt_ir, n_ir, b_ir, 0.14, 0.00018)

    m_ret, nt_r, b_r, _ = _new_mat("Mat_FB_Retina_Tissue")
    ov_r = _obj_vec(nt_r, None, (62.0, 62.0, 62.0))
    w1 = MVFX._domain_warped_noise(nt_r, ov_r, 2.2, 0.42, 4.6, detail=6.0, rough=0.60, dist=0.85)
    w2 = MVFX._domain_warped_noise(nt_r, ov_r, 4.8, 0.28, 10.5, detail=6.0, rough=0.62, dist=0.70)
    v1 = _map_range(nt_r, _math(nt_r, "ABSOLUTE", _math(nt_r, "SUBTRACT", w1, v1=0.50)), 0.0, 0.048, 1.0, 0.0, "SMOOTHSTEP")
    v2 = _map_range(nt_r, _math(nt_r, "ABSOLUTE", _math(nt_r, "SUBTRACT", w2, v1=0.50)), 0.0, 0.036, 0.65, 0.0, "SMOOTHSTEP")
    cap = _math(nt_r, "MAXIMUM", v1, v2, clamp=True)
    ret_gold = _mix(nt_r, "RGBA", w1, (0.74, 0.30, 0.055, 1.0), (0.94, 0.54, 0.14, 1.0))
    nt_r.links.new(_mix(nt_r, "RGBA", cap, (0.78, 0.34, 0.06, 1.0), (0.16, 0.010, 0.008, 1.0), a_sock=ret_gold), b_r.inputs["Base Color"])
    _set_bsdf(b_r, ((("Roughness",), 0.20), (("Subsurface Weight",), 0.46), (("Subsurface Radius",), (1.0, 0.32, 0.12)), (("Subsurface Scale",), 0.0025), (("Coat Weight", "Clearcoat"), 0.82), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    _chain_bump(nt_r, cap, b_r, 0.12, 0.00016)

    m_bn, nt_bn, b_bn, _ = _new_mat("Mat_FB_Ear_Bone")
    n_bn = _noise(nt_bn, _obj_vec(nt_bn, None), 185.0, 7.5, 0.66)
    nt_bn.links.new(_mix(nt_bn, "RGBA", n_bn, (0.42, 0.30, 0.18, 1.0), (0.68, 0.54, 0.38, 1.0)), b_bn.inputs["Base Color"])
    nt_bn.links.new(_map_range(nt_bn, n_bn, 0.15, 0.85, 0.40, 0.56), b_bn.inputs["Roughness"])
    _set_bsdf(b_bn, ((("Specular IOR Level", "Specular"), 0.42), (("Subsurface Weight",), 0.26), (("Subsurface Radius",), (1.0, 0.48, 0.22)), (("Subsurface Scale",), 0.0022), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _chain_bump(nt_bn, n_bn, b_bn, 0.22, 0.00030)
    _apply_local_ao(nt_bn, b_bn, (0.08, 0.050, 0.028, 1.0), 0.0055)

    # Deeper rosy-pink translucent tympanic eardrum membrane (Coat Weight 0.22, zero harsh plastic glare)
    m_ed, nt_ed, b_ed, out_ed = _new_mat("Mat_FB_Eardrum_Membrane")
    ov_ed = _obj_vec(nt_ed, None, (65.0, 65.0, 65.0))
    wv_ed = nt_ed.nodes.new("ShaderNodeTexWave"); wv_ed.wave_type, wv_ed.rings_direction = "RINGS", "SPHERICAL"
    wv_ed.inputs["Scale"].default_value, wv_ed.inputs["Distortion"].default_value = 9.0, 2.0
    nt_ed.links.new(ov_ed, wv_ed.inputs["Vector"])
    nt_ed.links.new(_mix(nt_ed, "RGBA", wv_ed.outputs["Fac"], (0.56, 0.28, 0.24, 1.0), (0.74, 0.44, 0.38, 1.0)), b_ed.inputs["Base Color"])
    _set_bsdf(b_ed, ((("Roughness",), 0.24), (("Transmission Weight", "Transmission"), 0.46), (("Subsurface Weight",), 0.56), (("Subsurface Radius",), (1.0, 0.38, 0.28)), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_ed, wv_ed.outputs["Fac"], b_ed, 0.045, 0.00010)
    _shadow_bypass(nt_ed, b_ed.outputs["BSDF"], out_ed)

    # Vivid saturated electric-cyan sloshing liquid endolymph (refraction Transmission=0.62, ZERO white clipping!)
    m_fl, nt_fl, b_fl, out_fl = _new_mat("Mat_FB_Balance_Fluid")
    ov_fl = _obj_vec(nt_fl, None, (135.0, 135.0, 135.0))
    ph_v, fg_v = MVFX._value_node(nt_fl, "SloshPhase", 0.0), MVFX._value_node(nt_fl, "FluidGlow", 1.6)
    wv_fl = nt_fl.nodes.new("ShaderNodeTexWave"); wv_fl.wave_type, wv_fl.bands_direction = "BANDS", "DIAGONAL"
    wv_fl.inputs["Scale"].default_value, wv_fl.inputs["Distortion"].default_value = 5.4, 4.8
    nt_fl.links.new(ov_fl, wv_fl.inputs["Vector"]); nt_fl.links.new(ph_v, wv_fl.inputs["Phase Offset"])
    n_fl = MVFX._domain_warped_noise(nt_fl, ov_fl, 3.4, 0.36, 8.6, detail=6.0, rough=0.62, dist=1.05)
    crest = _map_range(nt_fl, _math(nt_fl, "MULTIPLY", wv_fl.outputs["Fac"], _map_range(nt_fl, n_fl, 0.18, 0.82, 0.35, 1.0), clamp=True), 0.16, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    menis = _math(nt_fl, "MAXIMUM", MVFX._soft_fresnel(nt_fl, blend=0.42, power=2.2, invert=False), _math(nt_fl, "MULTIPLY", crest, v1=0.95), clamp=True)
    nt_fl.links.new(_mix(nt_fl, "RGBA", menis, (0.0, 0.34, 0.92, 1.0), (0.04, 0.86, 1.0, 1.0)), b_fl.inputs["Base Color"])
    nt_fl.links.new(_mix(nt_fl, "RGBA", menis, (0.0, 0.42, 1.0, 1.0), (0.04, 0.88, 1.0, 1.0)), b_fl.inputs["Emission Color"])
    nt_fl.links.new(_math(nt_fl, "MULTIPLY", fg_v, _map_range(nt_fl, menis, 0.0, 1.0, 0.30, 1.15)), b_fl.inputs["Emission Strength"])
    _set_bsdf(b_fl, ((("Roughness",), 0.03), (("IOR",), 1.335), (("Transmission Weight", "Transmission"), 0.62), (("Coat Weight", "Clearcoat"), 0.90), (("Coat Roughness", "Clearcoat Roughness"), 0.02)))
    _chain_bump(nt_fl, crest, b_fl, 0.22, 0.00024)
    _shadow_bypass(nt_fl, b_fl.outputs["BSDF"], out_fl)
    return {
        "cornea_glass": m_co, "sclera_tissue": m_sc, "choroid_tissue": m_ch, "iris_macro": m_ir,
        "retina_tissue": m_ret, "ear_bone": m_bn, "eardrum_membrane": m_ed, "balance_fluid": m_fl,
    }


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 18 PBR & anatomical shaders + merge 9 AgX VFX shaders from `flashbang_mat_vfx`."""
    env_root = _pick_root(local_roots, "env", "stage1", "hero")
    mats: dict[str, Any] = {**_build_m84_metals(), **_build_concrete_and_gear(env_root), **_build_anatomy_materials(), **MVFX.build_vfx_materials(local_roots)}
    return mats


build_all_materials = build_materials
