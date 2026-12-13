"""pistol_materials.py — R2 Pure CNC Billet Steel, Nitride Gunmetal, Igniting Powder, Dummy & Highlight Shaders (<= 345 lines)."""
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
import pistol_mat_cloth as CL  # noqa: E402
import pistol_mat_vfx as MVFX  # noqa: E402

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


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.56) -> Any:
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
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(fmin), float(fmax), float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _chain_bump(nt: Any, h_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None: nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.012) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src = _unlink_src(nt, bsdf.inputs["Base Color"])
    base_v = tuple(bsdf.inputs["Base Color"].default_value)
    fac = _map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", fac, dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _apply_edge_wear(nt: Any, bsdf: Any, root: Any, edge_col: RGBA, edge_r: float, p_lo: float = 0.535, p_hi: float = 0.595, w_max: float = 0.34) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, root), 260.0, detail=6.0, rough=0.58)
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.26, 0.80, 0.12, w_max), clamp=True)
    for sock, dtype, tgt_v in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_r)):
        src = _unlink_src(nt, sock)
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, wear, base_v, tgt_v, a_sock=src), sock)


def _add_pulse_rim(nt: Any, bsdf: Any, base_emit: float = 0.0, col: RGBA = (1.0, 0.62, 0.08, 1.0)) -> None:
    """Wire keyframeable `Pulse_Emit` into warm amber-gold Fresnel rim emission."""
    pv = nt.nodes.new("ShaderNodeValue")
    pv.name, pv.label, pv.outputs[0].default_value = "Pulse_Emit", "Pulse_Emit", float(base_emit)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.8, clamp=True), 0.0, 1.0, 0.30, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", pv.outputs[0], rim), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, ((("Emission Color", "Emission"), col),))


def _build_metal_proc(
    name: str, hero: Any, c_lo: RGBA, c_hi: RGBA, r_lo: float, r_hi: float,
    met: float, aniso: float, brush: VEC3, n_scale: float, bump_s: float, bump_d: float,
    ao_col: RGBA | None = None, edge_col: RGBA | None = None, pulse: bool = False,
) -> bpy.types.Material:
    mat, nt, bsdf = _new_mat(name)
    n_mill = _noise(nt, _obj_vec(nt, hero, brush), n_scale, detail=7.0, rough=0.54)
    n_fine = _noise(nt, _obj_vec(nt, hero), 880.0, detail=6.0, rough=0.60)
    blend = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=n_mill, b_sock=n_fine)
    nt.links.new(_mix(nt, "RGBA", blend, c_lo, c_hi), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, blend, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), met), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.54), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _chain_bump(nt, blend, bsdf, bump_s, bump_d)
    if ao_col is not None:
        _apply_local_ao(nt, bsdf, ao_col, 0.010)
    if edge_col is not None:
        _apply_edge_wear(nt, bsdf, hero, edge_col, max(0.10, r_lo - 0.04))
    if pulse:
        _add_pulse_rim(nt, bsdf, base_emit=0.0)
    return mat


def _build_polymer_frame(hero: Any, name: str = "Mat_Pistol_Polymer_Frame", pulse: bool = False) -> bpy.types.Material:
    """Lifted Gen-4 matte VDI-30 pebbled polymer `(0.048,0.052,0.058)` (zero black crush on trigger/guard)."""
    mat, nt, bsdf = _new_mat(name)
    vec = _obj_vec(nt, hero)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1120.0
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = 0.26
    nt.links.new(vec, vor.inputs["Vector"])
    stipple = _mix(nt, "FLOAT", 0.50, 0.0, 0.0, a_sock=_noise(nt, vec, 540.0, 8.0, 0.65), b_sock=vor.outputs["Distance"])
    nt.links.new(_mix(nt, "RGBA", stipple, (0.016, 0.018, 0.021, 1.0), (0.025, 0.027, 0.032, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, stipple, 0.15, 0.85, 0.52, 0.64), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.34), (("Sheen Weight",), 0.05), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt, stipple, bsdf, 0.38, 0.00048)
    _apply_local_ao(nt, bsdf, (0.007, 0.008, 0.010, 1.0), 0.014)
    if pulse:
        _add_pulse_rim(nt, bsdf, base_emit=0.0)
    return mat


def _build_powder_granules(hero: Any) -> bpy.types.Material:
    """Charcoal smokeless powder flakes + keyframeable `IgniteWave` AgX molten amber-gold sweep along +X."""
    mat, nt, bsdf = _new_mat("Mat_Pistol_Powder_Granules")
    vec = _obj_vec(nt, hero)
    grain = _noise(nt, vec, 680.0, detail=8.0, rough=0.72)
    nt.links.new(_mix(nt, "RGBA", grain, (0.020, 0.021, 0.025, 1.0), (0.044, 0.046, 0.052, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ((("Metallic",), 0.18), (("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.48)))
    _chain_bump(nt, grain, bsdf, 0.42, 0.00045)

    # Wavefront sweeps X=0.026..0.047 driven by `IgniteWave` in [0..1]; ONLY per-grain ember cells glow (deep red-orange -> amber), the rest stay black charcoal (no blanket beige wash!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    x_u = _map_range(nt, sep.outputs["X"], 0.0255, 0.0468, 0.0, 1.0)
    wv = nt.nodes.new("ShaderNodeValue")
    wv.name, wv.label, wv.outputs[0].default_value = "IgniteWave", "IgniteWave", 0.0
    front = _math(nt, "SUBTRACT", wv.outputs[0], x_u)
    lit = _map_range(nt, front, -0.18, 0.26, 0.0, 1.0, "SMOOTHSTEP")
    hot_gate = _map_range(nt, wv.outputs[0], 0.01, 0.08, 0.0, 1.0, "SMOOTHSTEP")
    cell = nt.nodes.new("ShaderNodeTexVoronoi"); cell.feature, cell.inputs["Scale"].default_value = "F1", 880.0
    nt.links.new(vec, cell.inputs["Vector"])
    cell_x = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(cell.outputs["Color"], cell_x.inputs["Vector"])
    ember = _map_range(nt, cell_x.outputs["X"], 0.34, 0.86, 0.0, 1.0, "SMOOTHSTEP")  # random per-grain ignition
    flake_m = _math(nt, "MULTIPLY", ember, _map_range(nt, grain, 0.28, 0.78, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    glow_m = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", lit, hot_gate, clamp=True), flake_m, clamp=True)
    col_lo = _mix(nt, "RGBA", _map_range(nt, glow_m, 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.075, 0.0, 1.0), (1.0, 0.20, 0.0, 1.0))
    col_hi = _mix(nt, "RGBA", _map_range(nt, glow_m, 0.58, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.20, 0.0, 1.0), (1.0, 0.36, 0.006, 1.0), a_sock=col_lo)
    nt.links.new(col_hi, bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", glow_m, v1=3.6), bsdf.inputs["Emission Strength"])
    return mat


def _build_stencil_brand(hero: Any) -> bpy.types.Material:
    """Non-emissive laser-etched satin titanium (`Emission=0.0`, `(0.68,0.71,0.76)`, `Metallic=0.75, Rough=0.36`)."""
    mat, nt, bsdf = _new_mat("Mat_Pistol_Stencil_Brand")
    n = _noise(nt, _obj_vec(nt, hero), 780.0, 5.0, 0.56)
    nt.links.new(_mix(nt, "RGBA", n, (0.64, 0.67, 0.72, 1.0), (0.72, 0.75, 0.80, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ((("Metallic",), 0.75), (("Roughness",), 0.36), (("Emission Strength",), 0.0)))
    _chain_bump(nt, n, bsdf, 0.025, 0.00004)
    return mat


def _fetch_pbr_maps(source: str, asset_id: str, res: str) -> dict[str, Path]:
    local_dir = cc0.DEFAULT_CACHE_DIR / ("textures_ph" if source == "polyhaven" else "textures_acg") / f"{asset_id}_{res}"
    maps: dict[str, Path] = {}
    if local_dir.is_dir():
        for fp in sorted(local_dir.iterdir()):
            if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
            low = fp.name.lower()
            for key, toks in (("albedo", ("_diff", "_color", "_albedo")), ("displacement", ("_disp", "_height")), ("roughness", ("_rough",)), ("ao", ("_ao_", "_ao."))):
                if any(t in low for t in toks): maps[key] = fp; break
    if "albedo" in maps: return maps
    try: return cc0.fetch_polyhaven_pbr(asset_id, res=res) if source == "polyhaven" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception: return maps  # noqa: BLE001


def _pbr_env(name: str, aid: str, root: Any, scale: float, tint: RGBA, bump_s: float, r_mult: float) -> bpy.types.Material:
    maps = _fetch_pbr_maps("polyhaven", aid, "2k")
    if maps:
        if bpy.data.materials.get(name) is not None:
            bpy.data.materials.remove(bpy.data.materials[name])
        safe = {k: v for k, v in maps.items() if k != "normal"}
        mat = cc0.build_pbr_material(name, safe, scale=scale, box_projection=True, box_blend=0.25, normal_strength=0.0, roughness_mult=r_mult, tint_rgba=tint, coord_object=root)
        nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if (bfp := safe.get("displacement") or safe.get("roughness")) is not None:
            ti = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(str(bfp), check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            ti.image, ti.projection, ti.projection_blend = img, "BOX", 0.25
            if (mp := next((n for n in nt.nodes if n.type == "MAPPING"), None)) is not None:
                nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
            _chain_bump(nt, ti.outputs["Color"], bsdf, bump_s * 0.25, 0.0018)
        return mat
    mat, nt, bsdf = _new_mat(name)
    is_wood = "wood" in name.lower() or "wood" in aid.lower()
    vec = _obj_vec(nt, root, (18.0, 2.8, 18.0) if is_wood else (4.0, 4.0, 4.0))
    g = _noise(nt, vec, 6.5 if is_wood else 14.0, detail=8.0, rough=0.62)
    c0, c1 = ((0.08, 0.04, 0.02, 1.0), (0.16, 0.09, 0.05, 1.0)) if is_wood else ((0.18, 0.14, 0.10, 1.0), (0.28, 0.22, 0.16, 1.0))
    nt.links.new(_mix(nt, "RGBA", g, c0, c1), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ((("Roughness",), 0.62 if is_wood else 0.86), (("Specular IOR Level", "Specular"), 0.32 if is_wood else 0.18)))
    _chain_bump(nt, g, bsdf, 0.24, 0.0014)
    return mat


def _build_dummy_and_env_mats(env_root: Any, dummy_root: Any) -> dict[str, bpy.types.Material]:
    m_wood = _pbr_env("Mat_Pistol_Bench_Wood", "wood_table_001", env_root, 1.15, (0.52, 0.39, 0.28, 1.0), 0.85, 0.92)
    m_dirt = _pbr_env("Mat_Pistol_Range_Dirt", "dirt_floor", env_root, 0.48, (0.84, 0.75, 0.64, 1.0), 1.0, 1.0)
    nt_d, bsdf_d = m_dirt.node_tree, next(n for n in m_dirt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    d_src, g_mask = _unlink_src(nt_d, bsdf_d.inputs["Base Color"]), _map_range(nt_d, _noise(nt_d, _obj_vec(nt_d, env_root), 0.65, 6.0, 0.68), 0.44, 0.72, 0.0, 0.52, "SMOOTHSTEP")
    nt_d.links.new(_mix(nt_d, "RGBA", g_mask, tuple(bsdf_d.inputs["Base Color"].default_value), (0.11, 0.13, 0.065, 1.0), a_sock=d_src), bsdf_d.inputs["Base Color"])
    m_skin, nt_s, bsdf_s = _new_mat("Mat_Pistol_Dummy_Skin")
    pore = _noise(nt_s, _obj_vec(nt_s, dummy_root), 360.0, 8.0, 0.64)
    lip_a = nt_s.nodes.new("ShaderNodeAttribute"); lip_a.attribute_name = "LipMask"
    sk_col = _mix(nt_s, "RGBA", pore, (0.24, 0.12, 0.07, 1.0), (0.34, 0.18, 0.11, 1.0))
    lip_col = _mix(nt_s, "RGBA", pore, (0.23, 0.085, 0.058, 1.0), (0.31, 0.122, 0.082, 1.0))
    nt_s.links.new(_mix(nt_s, "RGBA", lip_a.outputs["Fac"], (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=sk_col, b_sock=lip_col), bsdf_s.inputs["Base Color"])
    nt_s.links.new(_mix(nt_s, "FLOAT", lip_a.outputs["Fac"], 0.44, 0.48), bsdf_s.inputs["Roughness"])
    _set_bsdf(bsdf_s, ((("Specular IOR Level", "Specular"), 0.42), (("Subsurface Weight",), 0.26), (("Subsurface Radius",), (1.0, 0.35, 0.20)), (("Subsurface Scale",), 0.008)))
    if hasattr(bsdf_s, "subsurface_method"): bsdf_s.subsurface_method = "RANDOM_WALK_SKIN"
    _chain_bump(nt_s, pore, bsdf_s, 0.09, 0.0002)
    m_eye, nt_e, bsdf_e = _new_mat("Mat_Pistol_Dummy_Eye")
    gen_e = nt_e.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = nt_e.nodes.new("ShaderNodeSeparateXYZ"); nt_e.links.new(gen_e, sep.inputs["Vector"])
    dx, dz = _math(nt_e, "SUBTRACT", sep.outputs["X"], v1=0.50), _math(nt_e, "SUBTRACT", sep.outputs["Z"], v1=0.575)
    r2 = _math(nt_e, "ADD", _math(nt_e, "MULTIPLY", dx, dx), _math(nt_e, "MULTIPLY", dz, dz))
    front = _math(nt_e, "SUBTRACT", v0=1.0, s1=_map_range(nt_e, sep.outputs["Y"], 0.18, 0.42, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    iris_m = _math(nt_e, "MULTIPLY", _math(nt_e, "SUBTRACT", v0=1.0, s1=_map_range(nt_e, r2, 0.046, 0.056, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), front, clamp=True)
    limb_m = _math(nt_e, "MULTIPLY", _map_range(nt_e, r2, 0.030, 0.048, 0.0, 1.0, "SMOOTHSTEP"), iris_m, clamp=True)
    pupil_m = _math(nt_e, "MULTIPLY", _math(nt_e, "SUBTRACT", v0=1.0, s1=_map_range(nt_e, r2, 0.0085, 0.0115, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), front, clamp=True)
    i_base = _mix(nt_e, "RGBA", _noise(nt_e, gen_e, 48.0, 6.0, 0.65), (0.055, 0.026, 0.010, 1.0), (0.135, 0.068, 0.024, 1.0))
    i_ring = _mix(nt_e, "RGBA", limb_m, (0.0, 0.0, 0.0, 1.0), (0.018, 0.010, 0.005, 1.0), a_sock=i_base)
    col_i = _mix(nt_e, "RGBA", iris_m, (0.92, 0.89, 0.85, 1.0), (0.0, 0.0, 0.0, 1.0), b_sock=i_ring)
    nt_e.links.new(_mix(nt_e, "RGBA", pupil_m, (0.0, 0.0, 0.0, 1.0), (0.001, 0.001, 0.0015, 1.0), a_sock=col_i), bsdf_e.inputs["Base Color"])
    nt_e.links.new(_math(nt_e, "MULTIPLY", _math(nt_e, "SUBTRACT", v0=1.0, s1=iris_m, clamp=True), v1=0.020, clamp=True), bsdf_e.inputs["Emission Strength"])
    _set_bsdf(bsdf_e, ((("Roughness",), 0.06), (("Specular IOR Level", "Specular"), 0.55), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.015), (("Coat IOR",), 1.38), (("Emission Color", "Emission"), (0.92, 0.89, 0.85, 1.0))))
    m_teeth, _, bsdf_t = _new_mat("Mat_Pistol_Dummy_Teeth")
    _set_bsdf(bsdf_t, ((("Base Color",), (0.64, 0.59, 0.51, 1.0)), (("Roughness",), 0.46), (("Specular IOR Level", "Specular"), 0.34), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.30), (("Emission Strength",), 0.0)))
    # Crystal-clear thin anti-reflective safety glasses (`Fresnel(IOR=1.08)*0.22` + shadow bypass)
    m_gl, nt_g, bsdf_g = _new_mat("Mat_Pistol_Dummy_Glasses"); nt_g.nodes.remove(bsdf_g)
    out_g = next(n for n in nt_g.nodes if n.type == "OUTPUT_MATERIAL")
    tr_g, gl_g, fr_g = nt_g.nodes.new("ShaderNodeBsdfTransparent"), nt_g.nodes.new("ShaderNodeBsdfGlossy"), nt_g.nodes.new("ShaderNodeFresnel")
    tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, fr_g.inputs["IOR"].default_value = (0.96, 0.99, 1.0, 1.0), (0.96, 0.99, 1.0, 1.0), 0.02, 1.08
    mx_ar, lp, tr_s, mx_s = nt_g.nodes.new("ShaderNodeMixShader"), nt_g.nodes.new("ShaderNodeLightPath"), nt_g.nodes.new("ShaderNodeBsdfTransparent"), nt_g.nodes.new("ShaderNodeMixShader")
    nt_g.links.new(_math(nt_g, "MULTIPLY", fr_g.outputs["Fac"], v1=0.22, clamp=True), mx_ar.inputs["Fac"]); nt_g.links.new(tr_g.outputs["BSDF"], mx_ar.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_ar.inputs[2])
    nt_g.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt_g.links.new(mx_ar.outputs["Shader"], mx_s.inputs[1]); nt_g.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt_g.links.new(mx_s.outputs["Shader"], out_g.inputs["Surface"])
    m_dec, nt_q, bsdf_q = _new_mat("Mat_Pistol_Dummy_Decal")
    sep_q = nt_q.nodes.new("ShaderNodeSeparateXYZ")
    nt_q.links.new(nt_q.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep_q.inputs["Vector"])
    quad = _map_range(nt_q, _math(nt_q, "MULTIPLY", _math(nt_q, "SUBTRACT", sep_q.outputs["X"], v1=0.5), _math(nt_q, "SUBTRACT", sep_q.outputs["Z"], v1=0.5)), -0.0005, 0.0005, 0.0, 1.0)
    nt_q.links.new(_mix(nt_q, "RGBA", quad, (0.015, 0.015, 0.018, 1.0), (0.82, 0.58, 0.02, 1.0)), bsdf_q.inputs["Base Color"])
    _set_bsdf(bsdf_q, ((("Roughness",), 0.72), (("Specular IOR Level", "Specular"), 0.15), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_q, _noise(nt_q, _obj_vec(nt_q, dummy_root), 260.0, 6.0, 0.62), bsdf_q, 0.14, 0.0005)
    return {
        "bench_wood": m_wood, "range_dirt": m_dirt, "dummy_skin": m_skin, "dummy_eyes": m_eye, "dummy_teeth": m_teeth, "dummy_glasses": m_gl, "dummy_decal": m_dec,
        "dummy_hair": CL.build_cloth_mat("Mat_Pistol_Dummy_Hair", dummy_root, (0.022, 0.015, 0.010, 1.0), (0.042, 0.028, 0.018, 1.0), 0.91, 0.0, 18.0, (28.0, 28.0, 3.0), 0.42, 0.0014, False, 0.04),
        "dummy_brow_hair": CL.build_brow_hair_mat("Mat_Pistol_Dummy_BrowHair", dummy_root),
        "dummy_cloth": CL.build_fabric_pbr("Mat_Pistol_Dummy_Shirt", dummy_root, "rough_linen", (0.075, 0.105, 0.070, 1.0), (0.155, 0.195, 0.130, 1.0), 6.5, 1.0, 0.36, 0.48, 0.0018, 0.26, 0.45),
        "dummy_pants": CL.build_fabric_pbr("Mat_Pistol_Dummy_Pants", dummy_root, "denim_fabric", (0.125, 0.112, 0.082, 1.0), (0.240, 0.216, 0.162, 1.0), 5.5, 1.0, 0.38, 0.46, 0.0020, 0.26, 0.45),
        "dummy_boots": CL.build_cloth_mat("Mat_Pistol_Dummy_Boots", dummy_root, (0.042, 0.036, 0.032, 1.0), (0.068, 0.058, 0.052, 1.0), 0.50, 0.12, 520.0),
        "cap_red": CL.build_fabric_pbr("Mat_Pistol_Cap_Red", dummy_root, "denim_fabric", (0.072, 0.0032, 0.0038, 1.0), (0.142, 0.0072, 0.0068, 1.0), 13.0, 1.0, 0.40, 0.68, 0.0016, 0.22, 0.45, twill=True, r_lo=0.85, r_hi=0.92),
        "cap_stitch": CL.build_cloth_mat("Mat_Pistol_Cap_Stitch", dummy_root, (0.038, 0.0018, 0.0022, 1.0), (0.068, 0.0038, 0.0038, 1.0), 0.88, 0.26, 360.0, bump_s=0.45, bump_d=0.0010, spec=0.10),
        "cap_strap": CL.build_cloth_mat("Mat_Pistol_Cap_Strap", dummy_root, (0.045, 0.048, 0.054, 1.0), (0.068, 0.072, 0.080, 1.0), 0.72, 0.22, 500.0),
        "cap_burn_hole": CL.build_cap_burn_mat("Mat_Pistol_Cap_BurnHole", dummy_root),
        "cap_shred": CL.build_fabric_pbr("Mat_Pistol_Cap_Shred", dummy_root, "denim_fabric", (0.042, 0.0020, 0.0024, 1.0), (0.118, 0.0058, 0.0055, 1.0), 13.0, 1.0, 0.40, 0.62, 0.0015, 0.20, 0.45, twill=True, r_lo=0.86, r_hi=0.93),
    }


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build pure CNC metals, nitride gunmetal, VDI-30 polymer, igniting powder, sequential highlights, dummy & VFX."""
    hero = _pick_root(local_roots, "hero", "stage1")
    env_root = _pick_root(local_roots, "env", "stage1", "hero")
    dummy_root = _pick_root(local_roots, "dummy", "env", "hero")
    mats: dict[str, Any] = {
        "gunmetal_slide": _build_metal_proc("Mat_Pistol_Gunmetal_Slide", hero, (0.032, 0.036, 0.044, 1.0), (0.046, 0.051, 0.060, 1.0), 0.34, 0.42, 0.92, 0.36, (18.0, 360.0, 360.0), 3.0, 0.042, 0.00010, (0.012, 0.014, 0.018, 1.0), (0.30, 0.34, 0.40, 1.0)),
        "polymer_frame": _build_polymer_frame(hero),
        "steel_cutaway": _build_metal_proc("Mat_Pistol_Steel_Cutaway", hero, (0.45, 0.48, 0.53, 1.0), (0.52, 0.55, 0.60, 1.0), 0.22, 0.28, 0.96, 0.52, (14.0, 480.0, 480.0), 3.6, 0.045, 0.00008, (0.14, 0.16, 0.19, 1.0)),
        "steel_internal": _build_metal_proc("Mat_Pistol_Steel_Internal", hero, (0.64, 0.68, 0.74, 1.0), (0.74, 0.78, 0.84, 1.0), 0.15, 0.23, 0.97, 0.54, (18.0, 320.0, 320.0), 3.2, 0.028, 0.00008, (0.14, 0.16, 0.19, 1.0), (0.86, 0.90, 0.95, 1.0)),
        "spring_steel_dark": _build_metal_proc("Mat_Pistol_SpringSteel_Dark", hero, (0.095, 0.108, 0.128, 1.0), (0.135, 0.150, 0.175, 1.0), 0.24, 0.32, 0.94, 0.42, (22.0, 340.0, 340.0), 3.0, 0.032, 0.00008, (0.030, 0.034, 0.040, 1.0)),
        "brass_case": _build_metal_proc("Mat_Pistol_Brass_Case", hero, (0.86, 0.61, 0.14, 1.0), (0.98, 0.74, 0.20, 1.0), 0.12, 0.20, 0.99, 0.36, (480.0, 18.0, 18.0), 3.2, 0.018, 0.00006, (0.26, 0.16, 0.03, 1.0), (1.0, 0.86, 0.42, 1.0)),
        "copper_bullet": _build_metal_proc("Mat_Pistol_Copper_Bullet", hero, (0.88, 0.33, 0.09, 1.0), (0.98, 0.42, 0.13, 1.0), 0.12, 0.20, 0.99, 0.38, (18.0, 260.0, 260.0), 3.2, 0.018, 0.00006, (0.26, 0.08, 0.02, 1.0), (1.0, 0.65, 0.28, 1.0)),
        "powder_granules": _build_powder_granules(hero),
        "stencil_brand": _build_stencil_brand(hero),
        "hi_trigger_poly": _build_polymer_frame(hero, name="Mat_Hi_Trigger_Poly", pulse=True),
        "hi_trigger": _build_metal_proc("Mat_Hi_TriggerBar", hero, (0.58, 0.62, 0.68, 1.0), (0.68, 0.72, 0.78, 1.0), 0.18, 0.26, 0.96, 0.50, (18.0, 320.0, 320.0), 3.2, 0.026, 0.00008, (0.12, 0.14, 0.17, 1.0), pulse=True),
        "hi_sear": _build_metal_proc("Mat_Hi_Sear", hero, (0.58, 0.62, 0.68, 1.0), (0.68, 0.72, 0.78, 1.0), 0.16, 0.24, 0.97, 0.50, (18.0, 320.0, 320.0), 3.2, 0.024, 0.00008, (0.14, 0.16, 0.19, 1.0), pulse=True),
        "hi_striker": _build_metal_proc("Mat_Hi_Striker", hero, (0.62, 0.66, 0.72, 1.0), (0.74, 0.78, 0.84, 1.0), 0.14, 0.22, 0.97, 0.54, (18.0, 320.0, 320.0), 3.2, 0.026, 0.00008, (0.14, 0.16, 0.19, 1.0), pulse=True),
        "hi_extractor": _build_metal_proc("Mat_Hi_Extractor", hero, (0.22, 0.24, 0.28, 1.0), (0.30, 0.33, 0.38, 1.0), 0.22, 0.30, 0.95, 0.44, (18.0, 320.0, 320.0), 3.2, 0.030, 0.00008, (0.05, 0.06, 0.07, 1.0), pulse=True),
        "hi_mag_spring": _build_metal_proc("Mat_Hi_MagSpring", hero, (0.11, 0.125, 0.15, 1.0), (0.16, 0.178, 0.205, 1.0), 0.24, 0.32, 0.94, 0.42, (22.0, 340.0, 340.0), 3.0, 0.032, 0.00008, (0.03, 0.035, 0.042, 1.0), pulse=True),
        "hi_recoil_spring": _build_metal_proc("Mat_Hi_RecoilSpring", hero, (0.14, 0.155, 0.18, 1.0), (0.20, 0.22, 0.25, 1.0), 0.22, 0.30, 0.94, 0.44, (22.0, 340.0, 340.0), 3.0, 0.032, 0.00008, (0.04, 0.045, 0.055, 1.0), pulse=True),
    }
    mats["gold_highlight"] = mats["hi_sear"]
    mats.update(_build_dummy_and_env_mats(env_root, dummy_root))
    mats.update(MVFX.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
