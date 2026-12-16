"""flashbang_materials.py — Episode #12 Real 2K PBR Tactical Metals, Concrete, Anatomy & Wardrobe Shaders (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any
import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parent.parent.parent / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path: sys.path.insert(0, _p)
import cc0_assets as cc0  # noqa: E402
import flashbang_mat_vfx as MVFX  # noqa: E402

RGBA = tuple[float, float, float, float]


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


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


_obj_vec, _math, _map_range, _mix, _shadow_bypass = MVFX._obj_vec, MVFX._math, MVFX._map_range, MVFX._mix, MVFX._shadow_bypass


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
    """Crisp blued steel (metallic 1.0, rough 0.20-0.31, brushed aniso + micro-knurl), CNC rim, alu, rich brass & metallic Mg-AN powder."""
    m_st, nt_s, b_s = _pbr_base("Mat_FB_M84_Steel", "ambientcg", "Metal009", "2K-JPG", None, 10.0, (0.14, 0.17, 0.22, 1.0), 0.32, r_range=(0.20, 0.31))
    _set_bsdf(b_s, ((("Metallic",), 1.0), (("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.66), (("Coat Weight", "Clearcoat"), 0.05), (("Coat Roughness", "Clearcoat Roughness"), 0.20)))
    _chain_bump(nt_s, _noise(nt_s, _obj_vec(nt_s, None, (28.0, 300.0, 300.0)), 3.6, 6.0, 0.58), b_s, 0.052, 0.00014)
    _apply_local_ao(nt_s, b_s, (0.032, 0.040, 0.052, 1.0), 0.015)
    _apply_edge_wear(nt_s, b_s, None, (0.52, 0.56, 0.62, 1.0), 0.15)

    m_cut, nt_c, b_c, _ = _new_mat("Mat_FB_M84_Cut")
    n_mill = _noise(nt_c, _obj_vec(nt_c, None, (10.0, 12.0, 440.0)), 4.0, 5.5, 0.52)
    nt_c.links.new(_mix(nt_c, "RGBA", n_mill, (0.68, 0.72, 0.78, 1.0), (0.84, 0.87, 0.92, 1.0)), b_c.inputs["Base Color"])
    nt_c.links.new(_map_range(nt_c, n_mill, 0.15, 0.85, 0.13, 0.22), b_c.inputs["Roughness"])
    _set_bsdf(b_c, ((("Metallic",), 0.98), (("Anisotropic",), 0.62), (("Specular IOR Level", "Specular"), 0.72), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    _chain_bump(nt_c, n_mill, b_c, 0.062, 0.00009)

    m_alu, nt_a, b_a = _pbr_base("Mat_FB_Alu_Core", "ambientcg", "Metal051A", "2K-JPG", None, 12.0, (0.74, 0.78, 0.84, 1.0), 0.22, r_range=(0.15, 0.25))
    _set_bsdf(b_a, ((("Metallic",), 0.98), (("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.68)))
    _chain_bump(nt_a, _noise(nt_a, _obj_vec(nt_a, None, (320.0, 320.0, 18.0)), 3.4, 5.5, 0.52), b_a, 0.035, 0.00009)
    _apply_local_ao(nt_a, b_a, (0.16, 0.18, 0.22, 1.0), 0.009)

    m_br, nt_b, b_b = _pbr_base("Mat_FB_Brass_Fuze", "ambientcg", "Metal032", "2K-JPG", None, 14.0, (0.80, 0.49, 0.10, 1.0), 0.22, r_range=(0.14, 0.26))
    _unlink_src(nt_b, b_b.inputs["Metallic"])
    _set_bsdf(b_b, ((("Metallic",), 0.97), (("Anisotropic",), 0.54), (("Specular IOR Level", "Specular"), 0.64), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_b, _noise(nt_b, _obj_vec(nt_b, None, (26.0, 280.0, 280.0)), 3.8, 6.0, 0.56), b_b, 0.046, 0.00012)
    _apply_local_ao(nt_b, b_b, (0.11, 0.060, 0.012, 1.0), 0.009)
    _apply_edge_wear(nt_b, b_b, None, (0.98, 0.78, 0.28, 1.0), 0.12, 0.518, 0.578)

    m_mg, nt_mg, b_mg, _ = _new_mat("Mat_FB_MgAN_Powder")
    ov_mg = _obj_vec(nt_mg, None, (4.4, 4.4, 4.4))
    n_mg = _noise(nt_mg, ov_mg, 195.0, detail=9.0, rough=0.78)
    vor1 = nt_mg.nodes.new("ShaderNodeTexVoronoi"); vor1.feature, vor1.inputs["Scale"].default_value = "F1", 260.0
    nt_mg.links.new(ov_mg, vor1.inputs["Vector"])
    fleck = _math(nt_mg, "MULTIPLY", _map_range(nt_mg, vor1.outputs["Distance"], 0.0, 0.26, 1.0, 0.0, "SMOOTHSTEP"), _map_range(nt_mg, n_mg, 0.44, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col_mg = _mix(nt_mg, "RGBA", n_mg, (0.16, 0.18, 0.21, 1.0), (0.34, 0.37, 0.42, 1.0))
    nt_mg.links.new(_mix(nt_mg, "RGBA", fleck, (0.24, 0.26, 0.30, 1.0), (0.68, 0.72, 0.78, 1.0), a_sock=col_mg), b_mg.inputs["Base Color"])
    nt_mg.links.new(_mix(nt_mg, "FLOAT", fleck, 0.62, 0.94), b_mg.inputs["Metallic"])
    nt_mg.links.new(_mix(nt_mg, "FLOAT", fleck, 0.64, 0.18, a_sock=_map_range(nt_mg, vor1.outputs["Distance"], 0.08, 0.74, 0.26, 0.64, "SMOOTHSTEP")), b_mg.inputs["Roughness"])
    _set_bsdf(b_mg, ((("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), (0.72, 0.76, 0.84, 1.0)), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_mg, _mix(nt_mg, "FLOAT", 0.40, 0.5, 0.5, a_sock=vor1.outputs["Distance"], b_sock=n_mg), b_mg, 0.72, 0.00065)
    _apply_local_ao(nt_mg, b_mg, (0.045, 0.050, 0.060, 1.0), 0.010)

    m_stenc, nt_st, b_st, _ = _new_mat("Mat_FB_Stencil_Brand")
    n_st = _noise(nt_st, _obj_vec(nt_st, None), 680.0, 5.5, 0.58)
    nt_st.links.new(_mix(nt_st, "RGBA", n_st, (0.94, 0.94, 0.90, 1.0), (0.96, 0.96, 0.92, 1.0)), b_st.inputs["Base Color"])
    _set_bsdf(b_st, ((("Metallic",), 0.0), (("Roughness",), 0.64), (("Specular IOR Level", "Specular"), 0.14), (("Emission Strength",), 0.0)))
    _chain_bump(nt_st, n_st, b_st, 0.020, 0.00004)
    return {"m84_steel": m_st, "m84_cut": m_cut, "alu_core": m_alu, "brass_fuze": m_br, "mg_powder": m_mg, "stencil_brand": m_stenc}


def _build_concrete_and_gear(env_root: Any) -> dict[str, bpy.types.Material]:
    """Mode D dark concrete + gritty dark olive-drab 2K ripstop BDU + boots + seamless quilted vinyl crash mat."""
    m_fl, nt_f, b_f = _pbr_base("Mat_FB_Concrete_Floor", "polyhaven", "concrete_floor_worn_001", "2k", env_root, 0.58, (0.30, 0.33, 0.39, 1.0), 0.95, r_range=(0.68, 0.88))
    _set_bsdf(b_f, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.30), (("Specular Tint",), (0.18, 0.22, 0.26, 1.0))))
    _chain_bump(nt_f, _noise(nt_f, _obj_vec(nt_f, env_root), 34.0, 8.0, 0.70), b_f, 0.20, 0.003)
    _apply_local_ao(nt_f, b_f, (0.015, 0.018, 0.024, 1.0), 0.18)

    m_wl, nt_w, b_w = _pbr_base("Mat_FB_Concrete_Wall", "polyhaven", "cracked_concrete_wall", "2k", env_root, 0.48, (0.24, 0.28, 0.34, 1.0), 1.05, r_range=(0.76, 0.94))
    _set_bsdf(b_w, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24)))
    _apply_local_ao(nt_w, b_w, (0.012, 0.015, 0.022, 1.0), 0.24)

    bdu_id = "rough_linen" if _fetch_pbr_maps("polyhaven", "rough_linen", "2k") else "denim_fabric"
    m_bdu, nt_u, b_u = _pbr_base("Mat_FB_BDU_Fabric", "polyhaven", bdu_id, "2k", None, 3.2, (0.046, 0.060, 0.030, 1.0), 0.72, r_range=(0.74, 0.94))
    bdu_maps = _fetch_pbr_maps("polyhaven", bdu_id, "2k")
    tc_u, mp_u = nt_u.nodes.new("ShaderNodeTexCoord"), nt_u.nodes.new("ShaderNodeMapping")
    mp_u.inputs["Scale"].default_value = (3.2, 3.2, 3.2); nt_u.links.new(tc_u.outputs["UV"], mp_u.inputs["Vector"])
    if (nor_fp := bdu_maps.get("normal")) is not None:
        tn_u = nt_u.nodes.new("ShaderNodeTexImage"); img_n = bpy.data.images.load(str(nor_fp), check_existing=True); img_n.colorspace_settings.name = "Non-Color"
        tn_u.image = img_n; nt_u.links.new(mp_u.outputs["Vector"], tn_u.inputs["Vector"])
        nm_u = nt_u.nodes.new("ShaderNodeNormalMap"); nm_u.inputs["Strength"].default_value = 1.25
        nt_u.links.new(tn_u.outputs["Color"], nm_u.inputs["Color"])
        _unlink_src(nt_u, b_u.inputs["Normal"]); nt_u.links.new(nm_u.outputs["Normal"], b_u.inputs["Normal"])
    wx, wy = nt_u.nodes.new("ShaderNodeTexWave"), nt_u.nodes.new("ShaderNodeTexWave")
    wx.bands_direction, wy.bands_direction, wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value = "X", "Y", 24.0, 24.0
    nt_u.links.new(mp_u.outputs["Vector"], wx.inputs["Vector"]); nt_u.links.new(mp_u.outputs["Vector"], wy.inputs["Vector"])
    rip = _math(nt_u, "MAXIMUM", wx.outputs["Fac"], wy.outputs["Fac"], clamp=True)
    twill = _noise(nt_u, mp_u.outputs["Vector"], 85.0, 6.0, 0.72)
    weave_h = _mix(nt_u, "FLOAT", 0.36, 0.5, 0.5, a_sock=rip, b_sock=twill)
    if (bc_src := _unlink_src(nt_u, b_u.inputs["Base Color"])) is not None:
        hsv_u = nt_u.nodes.new("ShaderNodeHueSaturation")
        hsv_u.inputs["Hue"].default_value, hsv_u.inputs["Saturation"].default_value, hsv_u.inputs["Value"].default_value = 0.42, 0.56, 0.92
        nt_u.links.new(bc_src, hsv_u.inputs["Color"])
        nt_u.links.new(_mix(nt_u, "RGBA", _map_range(nt_u, rip, 0.25, 0.88, 0.0, 0.34, "SMOOTHSTEP"), (0.04, 0.052, 0.026, 1.0), (0.072, 0.092, 0.048, 1.0), a_sock=hsv_u.outputs["Color"]), b_u.inputs["Base Color"])
    _chain_bump(nt_u, weave_h, b_u, 0.90, 0.0028)
    _set_bsdf(b_u, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.26), (("Sheen Tint",), (0.042, 0.054, 0.030, 1.0))))
    _apply_local_ao(nt_u, b_u, (0.004, 0.005, 0.003, 1.0), 0.055)

    m_bt, nt_l, b_l = _pbr_base("Mat_FB_Boot_Leather", "ambientcg", "Leather034D", "2K-JPG", None, 4.8, (0.024, 0.022, 0.020, 1.0), 0.50, r_range=(0.68, 0.84))
    vor = nt_l.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 380.0
    nt_l.links.new(_obj_vec(nt_l, None), vor.inputs["Vector"]); _chain_bump(nt_l, vor.outputs["Distance"], b_l, 0.12, 0.00032)
    _set_bsdf(b_l, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.04)))
    _apply_local_ao(nt_l, b_l, (0.005, 0.005, 0.006, 1.0), 0.035)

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
    """Cornea glass, wet fibrous SSS sclera, deep crimson choroid, radial iris, vascular retina, wet ear bone & luminous cyan endolymph."""
    m_co, nt_co, b_co, out_co = _new_mat("Mat_FB_Cornea_Glass")
    _set_bsdf(b_co, ((("Base Color",), (0.96, 0.98, 1.0, 1.0)), (("Roughness",), 0.014), (("IOR",), 1.376), (("Transmission Weight", "Transmission"), 0.96), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.010)))
    _shadow_bypass(nt_co, b_co.outputs["BSDF"], out_co)

    m_sc, nt_sc, b_sc, _ = _new_mat("Mat_FB_Sclera_Tissue")
    ov_sc = _obj_vec(nt_sc, None, (95.0, 95.0, 95.0))
    n_sc = _noise(nt_sc, ov_sc, 3.4, 7.0, 0.64)
    v_sc = _map_range(nt_sc, _math(nt_sc, "ABSOLUTE", _math(nt_sc, "SUBTRACT", MVFX._domain_warped_noise(nt_sc, ov_sc, 2.2, 0.35, 5.8, detail=5.0, rough=0.60, dist=0.75), v1=0.50)), 0.0, 0.032, 0.44, 0.0, "SMOOTHSTEP")
    col_sc = _mix(nt_sc, "RGBA", n_sc, (0.58, 0.50, 0.46, 1.0), (0.82, 0.76, 0.70, 1.0))
    nt_sc.links.new(_mix(nt_sc, "RGBA", v_sc, (0.76, 0.70, 0.64, 1.0), (0.54, 0.12, 0.10, 1.0), a_sock=col_sc), b_sc.inputs["Base Color"])
    _set_bsdf(b_sc, ((("Roughness",), 0.16), (("Subsurface Weight",), 0.38), (("Subsurface Radius",), (1.0, 0.40, 0.25)), (("Subsurface Scale",), 0.0022), (("Coat Weight", "Clearcoat"), 0.82), (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    _chain_bump(nt_sc, n_sc, b_sc, 0.14, 0.00018)
    _apply_local_ao(nt_sc, b_sc, (0.14, 0.08, 0.07, 1.0), 0.0045)

    m_ch, nt_ch, b_ch, _ = _new_mat("Mat_FB_Choroid_Layer")
    n_ch = _noise(nt_ch, _obj_vec(nt_ch, None), 260.0, 6.0, 0.62)
    nt_ch.links.new(_mix(nt_ch, "RGBA", n_ch, (0.048, 0.006, 0.006, 1.0), (0.16, 0.018, 0.014, 1.0)), b_ch.inputs["Base Color"])
    _set_bsdf(b_ch, ((("Roughness",), 0.18), (("Subsurface Weight",), 0.22), (("Coat Weight", "Clearcoat"), 0.78), (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    _chain_bump(nt_ch, n_ch, b_ch, 0.12, 0.00016)

    m_ir, nt_ir, b_ir, _ = _new_mat("Mat_FB_Iris_Macro")
    sep_i = nt_ir.nodes.new("ShaderNodeSeparateXYZ"); nt_ir.links.new(_obj_vec(nt_ir, None), sep_i.inputs["Vector"])
    ang_i = _math(nt_ir, "ARCTAN2", sep_i.outputs["Z"], sep_i.outputs["X"])
    comb_i = nt_ir.nodes.new("ShaderNodeCombineXYZ")
    nt_ir.links.new(_math(nt_ir, "MULTIPLY", ang_i, v1=9.0), comb_i.inputs["X"])
    nt_ir.links.new(_math(nt_ir, "MULTIPLY", sep_i.outputs["Y"], v1=40.0), comb_i.inputs["Y"])
    nt_ir.links.new(_math(nt_ir, "SQRT", _math(nt_ir, "ADD", _math(nt_ir, "MULTIPLY", sep_i.outputs["X"], sep_i.outputs["X"]), _math(nt_ir, "MULTIPLY", sep_i.outputs["Z"], sep_i.outputs["Z"]))), comb_i.inputs["Z"])
    n_ir = _noise(nt_ir, comb_i.outputs["Vector"], 3.6, 7.0, 0.66)
    nt_ir.links.new(_mix(nt_ir, "RGBA", _map_range(nt_ir, n_ir, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.05, 0.16, 0.24, 1.0), (0.44, 0.26, 0.10, 1.0)), b_ir.inputs["Base Color"])
    _set_bsdf(b_ir, ((("Roughness",), 0.22), (("Subsurface Weight",), 0.22), (("Coat Weight", "Clearcoat"), 0.55), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    _chain_bump(nt_ir, n_ir, b_ir, 0.14, 0.00018)

    m_ret, nt_r, b_r, _ = _new_mat("Mat_FB_Retina_Tissue")
    ov_r = _obj_vec(nt_r, None, (62.0, 62.0, 62.0))
    w1 = MVFX._domain_warped_noise(nt_r, ov_r, 2.2, 0.42, 4.6, detail=6.0, rough=0.60, dist=0.85)
    w2 = MVFX._domain_warped_noise(nt_r, ov_r, 4.8, 0.28, 10.5, detail=6.0, rough=0.62, dist=0.70)
    v1 = _map_range(nt_r, _math(nt_r, "ABSOLUTE", _math(nt_r, "SUBTRACT", w1, v1=0.50)), 0.0, 0.048, 1.0, 0.0, "SMOOTHSTEP")
    v2 = _map_range(nt_r, _math(nt_r, "ABSOLUTE", _math(nt_r, "SUBTRACT", w2, v1=0.50)), 0.0, 0.036, 0.65, 0.0, "SMOOTHSTEP")
    cap = _math(nt_r, "MAXIMUM", v1, v2, clamp=True)
    ret_gold = _mix(nt_r, "RGBA", w1, (0.36, 0.095, 0.022, 1.0), (0.64, 0.24, 0.048, 1.0))
    nt_r.links.new(_mix(nt_r, "RGBA", cap, (0.42, 0.12, 0.028, 1.0), (0.10, 0.006, 0.006, 1.0), a_sock=ret_gold), b_r.inputs["Base Color"])
    _set_bsdf(b_r, ((("Roughness",), 0.16), (("Subsurface Weight",), 0.42), (("Subsurface Radius",), (1.0, 0.30, 0.12)), (("Subsurface Scale",), 0.0024), (("Coat Weight", "Clearcoat"), 0.84), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    _chain_bump(nt_r, cap, b_r, 0.14, 0.00018)

    import flashbang_ear_mats as EMATS

    return {"cornea_glass": m_co, "sclera_tissue": m_sc, "choroid_tissue": m_ch, "iris_macro": m_ir, "retina_tissue": m_ret, **EMATS.build_ear_core_materials()}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 18 PBR & anatomical shaders + merge 12 AgX VFX shaders from `flashbang_mat_vfx`."""
    env_root = _pick_root(local_roots, "env", "stage1", "hero")
    return {**_build_m84_metals(), **_build_concrete_and_gear(env_root), **_build_anatomy_materials(), **MVFX.build_vfx_materials(local_roots)}

build_all_materials = build_materials
