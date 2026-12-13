"""bullet_materials.py — Day-1 Cinema Gunmetal/Brass CNC Materials (ZERO diamond-plate, <= 340 lines).

Uses clean brushed/lathe-turned procedural CNC micro-streaks layered with clean AmbientCG `Metal009`/`Metal046A`/
`Metal048A`/`Metal047A` when cached (ZERO `metal_plate` diamond-plate fallback!), 100% local-space
`TexCoord(object=local_root).Object`, Blender 5.3 safe `ShaderNodeMix` indices, and dark `Specular/Sheen Tint`.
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

import bullet_mat_vfx as MVFX  # noqa: E402
import cc0_assets as cc0  # noqa: E402
import hero_bullet_pressure_vfx as PVFX  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]
_MAP_CACHE: dict[str, dict[str, Path]] = {}


def _pick(roots: dict[str, Any] | None, *keys: str) -> Any:
    if not roots:
        return None
    for k in keys:
        if roots.get(k) is not None:
            return roots[k]
    return next((v for v in roots.values() if v is not None), None)


def _fetch_clean_acg(asset_id: str) -> dict[str, Path]:
    """Fetch clean AmbientCG 2K metal/rubber map ONLY (NEVER fall back to PolyHaven diamond-plate `metal_plate`)."""
    if asset_id not in _MAP_CACHE:
        try:
            _MAP_CACHE[asset_id] = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG") or {}
        except Exception:  # noqa: BLE001
            _MAP_CACHE[asset_id] = {}
    return _MAP_CACHE[asset_id]


def _new_bsdf(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs:
                sock = bsdf.inputs[nm]
                sock.default_value = float(sum(val[:3]) / 3.0) if (isinstance(val, tuple) and not hasattr(sock.default_value, "__len__")) else val
                break


def _unlink(nt: Any, sock: Any) -> Any:
    if not sock.is_linked:
        return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src


def _mix_rgba(nt: Any, fac: Any, a: RGBA, b: RGBA, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", blend, a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[6])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[7])
    return mx.outputs[2]


def _tex_box(nt: Any, fp: Path, vec: Any, non_color: bool) -> Any:
    tx = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(fp), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tx.image, tx.projection, tx.projection_blend = img, "BOX", 0.30
    nt.links.new(vec, tx.inputs["Vector"])
    return tx


def _add_bump(nt: Any, height: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height, bp.inputs["Height"])
    if (prev := _unlink(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_ao_and_edge(nt: Any, bsdf: Any, root: Any, ao_dark: RGBA | None, edge_col: RGBA | None, edge_r: float) -> None:
    if ao_dark is not None:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.015
        src = _unlink(nt, bsdf.inputs["Base Color"])
        fac = MVFX._mr(nt, ao.outputs["AO"], 0.14, 0.92, 0.0, 1.0, "SMOOTHSTEP")
        nt.links.new(_mix_rgba(nt, fac, ao_dark, tuple(bsdf.inputs["Base Color"].default_value), b_sock=src), bsdf.inputs["Base Color"])
    if edge_col is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MVFX._noise(nt, MVFX._obj_vec(nt, root), 185.0, detail=6.0, rough=0.58).outputs["Fac"]
        edge = MVFX._math(nt, "MULTIPLY", MVFX._mr(nt, geom.outputs["Pointiness"], 0.518, 0.582, 0.0, 1.0, "SMOOTHSTEP"),
                          MVFX._mr(nt, chip, 0.25, 0.80, 0.20, 0.54), clamp=True)
        c_src = _unlink(nt, bsdf.inputs["Base Color"])
        nt.links.new(_mix_rgba(nt, edge, tuple(bsdf.inputs["Base Color"].default_value), edge_col, a_sock=c_src), bsdf.inputs["Base Color"])
        r_src = _unlink(nt, bsdf.inputs["Roughness"])
        nt.links.new(MVFX._mix(nt, "FLOAT", edge, float(bsdf.inputs["Roughness"].default_value), edge_r, a_sock=r_src), bsdf.inputs["Roughness"])


def _wire_pbr(
    name: str, root: Any, maps: dict[str, Path], tint: RGBA, scale: float,
    metallic: float, r_lo: float, r_hi: float, aniso: float = 0.45,
    coat: float = 0.0, coat_r: float = 0.14, norm_s: float = 0.14,
    brush: VEC3 | None = None, bump_s: float = 0.018, spec_lvl: float = 0.48,
    spec_tint: RGBA | None = None, sheen_tint: RGBA | None = None,
    ao_dark: RGBA | None = None, edge_col: RGBA | None = None,
) -> bpy.types.Material:
    """Clean lathe-brushed procedural CNC metal + optional verified AmbientCG 2K micro-grain (ZERO diamond plate)."""
    mat, nt, bsdf = _new_bsdf(name)
    vec = MVFX._obj_vec(nt, root, (scale, scale, scale))
    brush_vec = MVFX._obj_vec(nt, root, brush) if brush is not None else MVFX._obj_vec(nt, root, (80.0, 80.0, 80.0))
    n_brush = MVFX._noise(nt, brush_vec, 4.2, detail=8.0, rough=0.58).outputs["Fac"]
    n_grain = MVFX._noise(nt, MVFX._obj_vec(nt, root, (26.0, 26.0, 26.0)), 3.2, detail=6.0, rough=0.62).outputs["Fac"]

    tint_lo = (tint[0] * 0.84, tint[1] * 0.84, tint[2] * 0.84, 1.0)
    tint_hi = (min(1.0, tint[0] * 1.12), min(1.0, tint[1] * 1.12), min(1.0, tint[2] * 1.12), 1.0)
    col_sock = _mix_rgba(nt, MVFX._mr(nt, n_grain, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), tint_lo, tint_hi)
    if "albedo" in maps:
        t_alb = _tex_box(nt, maps["albedo"], vec, non_color=False)
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.18, 1.05
        nt.links.new(t_alb.outputs["Color"], hsv.inputs["Color"])
        col_sock = _mix_rgba(nt, 0.35, tint, tint, a_sock=col_sock, b_sock=hsv.outputs["Color"], blend="MULTIPLY")
    nt.links.new(col_sock, bsdf.inputs["Base Color"])

    proc_r = MVFX._mr(nt, MVFX._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n_brush, b_sock=n_grain), 0.22, 0.80, r_lo, r_hi, "SMOOTHSTEP")
    if "roughness" in maps:
        map_r = MVFX._mr(nt, _tex_box(nt, maps["roughness"], vec, True).outputs["Color"], 0.15, 0.85, r_lo, r_hi)
        nt.links.new(MVFX._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=proc_r, b_sock=map_r), bsdf.inputs["Roughness"])
    else:
        nt.links.new(proc_r, bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "normal" in maps and norm_s > 1e-4:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", float(norm_s)
        nt.links.new(_tex_box(nt, maps["normal"], vec, True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    specs: list[tuple[tuple[str, ...], Any]] = [
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl),
        (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r), (("Sheen Weight",), 0.0),
    ]
    if spec_tint is not None:
        specs.append((("Specular Tint",), spec_tint))
    if sheen_tint is not None:
        specs.append((("Sheen Tint",), sheen_tint))
    _set_bsdf(bsdf, tuple(specs))

    if brush is not None and bump_s > 1e-4:
        _add_bump(nt, n_brush, bsdf, bump_s, 0.00010)
    _apply_ao_and_edge(nt, bsdf, root, ao_dark, edge_col, max(0.08, r_lo - 0.05))
    return mat


def _attach_progressive_powder_burn(mat: Any, root: Any) -> Any:
    """Expanding spherical ignition temperature gradient from flash hole: fiery red-orange -> molten ember-gold."""
    nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pv, rad = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    pv.name, pv.label, pv.outputs[0].default_value = "PowderGlow", "PowderGlow", 0.0
    rad.name, rad.label, rad.outputs[0].default_value = "IgniteRadius", "IgniteRadius", 0.010
    obj_p = MVFX._obj_vec(nt, root)
    dist = MVFX._vmath(nt, "DISTANCE", obj_p, vec1=(0.0455, 0.0, 0.0))
    n_jit = MVFX._mr(nt, MVFX._noise(nt, MVFX._obj_vec(nt, root, (42.0, 42.0, 42.0)), 3.6, detail=4.5).outputs["Fac"], 0.0, 1.0, -0.011, 0.011)
    d_eff = MVFX._math(nt, "ADD", dist, n_jit)
    # 1.0 deep inside flame front -> 0.0 ahead of expanding spherical wave
    sphere_hot = MVFX._mr(nt, MVFX._math(nt, "SUBTRACT", rad.outputs[0], d_eff), -0.012, 0.036, 0.0, 1.0, "SMOOTHSTEP")
    n_emb = MVFX._mr(nt, MVFX._noise(nt, obj_p, 160.0, detail=6.0, rough=0.65).outputs["Fac"], 0.18, 0.82, 0.42, 1.0, "SMOOTHSTEP")
    hot = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "MULTIPLY", pv.outputs[0], sphere_hot, clamp=True), n_emb, clamp=True)
    # AgX molten amber-gold ignition gradient (1.0, 0.34, 0.006) -> (1.0, 0.64, 0.028) at 4.2 strength (zero peach)
    c_em = MVFX._mix(nt, "RGBA", MVFX._mr(nt, hot, 0.15, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.006, 1.0), (1.0, 0.64, 0.028, 1.0))
    nt.links.new(c_em, bsdf.inputs["Emission Color"])
    nt.links.new(MVFX._math(nt, "MULTIPLY", hot, v1=4.2), bsdf.inputs["Emission Strength"])
    return mat


def _attach_rifling_score_mask(mat: Any, root: Any) -> Any:
    """6 narrow helical rifling tracks on `Root_Bullet`: warm freshly-scratched copper (`Rough 0.13`) + burnished rims."""
    nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rv = nt.nodes.new("ShaderNodeValue")
    rv.name, rv.label, rv.outputs[0].default_value = "RiflingScore", "RiflingScore", 0.0
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MVFX._obj_vec(nt, root), sep.inputs["Vector"])
    phi = MVFX._math(nt, "ARCTAN2", sep.outputs["Y"], sep.outputs["Z"])
    helix = MVFX._math(nt, "COSINE", MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "ADD", phi, MVFX._math(nt, "MULTIPLY", sep.outputs["X"], v1=13.962634)), v1=6.0))
    ax = MVFX._math(nt, "MULTIPLY", MVFX._mr(nt, sep.outputs["X"], 0.006, 0.011, 0.0, 1.0, "SMOOTHSTEP"),
                    MVFX._mr(nt, sep.outputs["X"], 0.050, 0.066, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    act = MVFX._math(nt, "MULTIPLY", ax, rv.outputs[0], clamp=True)
    tr = MVFX._math(nt, "MULTIPLY", MVFX._mr(nt, helix, 0.76, 0.88, 0.0, 1.0, "SMOOTHSTEP"), act, clamp=True)
    ed = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "SUBTRACT", MVFX._mr(nt, helix, 0.62, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                    MVFX._mr(nt, helix, 0.76, 0.88, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), act, clamp=True)
    c0 = _unlink(nt, bsdf.inputs["Base Color"])
    c1 = _mix_rgba(nt, ed, (0.74, 0.28, 0.082, 1.0), (0.14, 0.038, 0.010, 1.0), a_sock=c0)
    nt.links.new(_mix_rgba(nt, tr, (0.74, 0.28, 0.082, 1.0), (0.96, 0.46, 0.15, 1.0), a_sock=c1), bsdf.inputs["Base Color"])
    r0 = _unlink(nt, bsdf.inputs["Roughness"])
    r1 = MVFX._mix(nt, "FLOAT", ed, 0.19, 0.32, a_sock=r0)
    nt.links.new(MVFX._mix(nt, "FLOAT", tr, 0.19, 0.11, a_sock=r1), bsdf.inputs["Roughness"])
    _add_bump(nt, tr, bsdf, 0.046, 0.00012)
    return mat


def _build_headstamp_dark(root: Any) -> bpy.types.Material:
    """Dark oxidized debossed CNC brass headstamp lettering (`Emission = 0.0`, ZERO raised white plastic)."""
    mat, nt, bsdf = _new_bsdf("Mat_Bullet_HeadstampDark")
    n = MVFX._noise(nt, MVFX._obj_vec(nt, root), 420.0, detail=6.0, rough=0.60).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, n, (0.038, 0.026, 0.012, 1.0), (0.072, 0.052, 0.024, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (
        (("Metallic",), 0.62), (("Roughness",), 0.56), (("Specular IOR Level", "Specular"), 0.26),
        (("Specular Tint",), (0.14, 0.10, 0.05, 1.0)), (("Emission Strength",), 0.0), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    _add_bump(nt, n, bsdf, 0.04, 0.00008)
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    """Razor-sharp neutral laser-etched machined steel collar engraving (`Emission = 0.0`, zero white glow)."""
    mat, nt, bsdf = _new_bsdf("Mat_Bullet_StencilBrand")
    n = MVFX._noise(nt, MVFX._obj_vec(nt, root), 520.0, detail=5.0, rough=0.50).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, n, (0.42, 0.45, 0.50, 1.0), (0.58, 0.62, 0.68, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (
        (("Metallic",), 0.92), (("Roughness",), 0.24), (("Specular IOR Level", "Specular"), 0.44),
        (("Specular Tint",), (0.42, 0.45, 0.50, 1.0)), (("Emission Strength",), 0.0), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    _add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat


def _build_primer_compound(root: Any) -> bpy.types.Material:
    """Dark matte granular lead-styphnate explosive priming cake (ochre-charcoal, zero pale washout)."""
    mat, nt, bsdf = _new_bsdf("Mat_Bullet_PrimerCompound")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 560.0
    nt.links.new(MVFX._obj_vec(nt, root), vor.inputs["Vector"])
    ns = MVFX._noise(nt, MVFX._obj_vec(nt, root, (180.0, 180.0, 180.0)), 4.2, detail=7.0, rough=0.74).outputs["Fac"]
    mix_g = MVFX._mix(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=ns)
    nt.links.new(_mix_rgba(nt, mix_g, (0.042, 0.034, 0.022, 1.0), (0.095, 0.076, 0.048, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Roughness",), 0.92), (("Specular IOR Level", "Specular"), 0.12),
        (("Specular Tint",), (0.10, 0.08, 0.05, 1.0)), (("Sheen Weight",), 0.0),
    ))
    _add_bump(nt, mix_g, bsdf, 0.42, 0.00042)
    return mat


def _build_bench_mat(env_root: Any, maps: dict[str, Path]) -> bpy.types.Material:
    """Seamless dark pebbled neoprene gunsmith workbench mat (ZERO tile seams, dark Specular & Sheen Tint)."""
    mat = _wire_pbr(
        "Mat_Bullet_BenchMat", env_root, maps, (0.036, 0.044, 0.052, 1.0), 1.65,
        0.0, 0.68, 0.86, 0.0, 0.0, 0.20, 0.24, None, 0.0, 0.18,
        spec_tint=(0.07, 0.09, 0.11, 1.0), sheen_tint=(0.03, 0.05, 0.07, 1.0),
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf, ((("Sheen Weight",), 0.14), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.03, 0.05, 0.07, 1.0))))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 340.0
    nt.links.new(MVFX._obj_vec(nt, env_root), vor.inputs["Vector"])
    _add_bump(nt, vor.outputs["Distance"], bsdf, 0.16, 0.00040)
    return mat


def _build_brass_inner_scorched(root: Any, maps: dict[str, Path]) -> bpy.types.Material:
    """Dedicated inner brass chamber cavity: machined brass -> dark scorched soot-bronze during combustion."""
    mat = _wire_pbr(
        "Mat_Brass_InnerScorched", root, maps, (0.74, 0.50, 0.14, 1.0), 5.0, 0.96, 0.18, 0.26, 0.48, 0.06, 0.12, 0.08,
        (360.0, 22.0, 22.0), 0.018, 0.48, ao_dark=(0.16, 0.09, 0.018, 1.0),
    )
    nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    sv = nt.nodes.new("ShaderNodeValue")
    sv.name, sv.label, sv.outputs[0].default_value = "ScorchMix", "ScorchMix", 0.0
    n_sc = MVFX._warped_noise(nt, MVFX._obj_vec(nt, root, (18.0, 42.0, 42.0)), 2.2, 0.45, 5.0, detail=6.0, rough=0.68)
    sc_col = _mix_rgba(nt, MVFX._mr(nt, n_sc, 0.20, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.022, 0.012, 0.007, 1.0), (0.044, 0.025, 0.015, 1.0))
    c0 = _unlink(nt, bsdf.inputs["Base Color"])
    nt.links.new(_mix_rgba(nt, sv.outputs[0], (0.74, 0.50, 0.14, 1.0), (0.032, 0.018, 0.011, 1.0), a_sock=c0, b_sock=sc_col), bsdf.inputs["Base Color"])
    r0 = _unlink(nt, bsdf.inputs["Roughness"])
    nt.links.new(MVFX._mix(nt, "FLOAT", sv.outputs[0], 0.22, 0.58, a_sock=r0, b_sock=MVFX._mr(nt, n_sc, 0.20, 0.82, 0.54, 0.64, "SMOOTHSTEP")), bsdf.inputs["Roughness"])
    nt.links.new(MVFX._mix(nt, "FLOAT", sv.outputs[0], 0.96, 0.42), bsdf.inputs["Metallic"])
    for sock_nm, v0, v1 in (("Specular IOR Level", 0.48, 0.22), ("Coat Weight", 0.06, 0.0), ("Anisotropic", 0.48, 0.12)):
        if sock_nm in bsdf.inputs:
            nt.links.new(MVFX._mix(nt, "FLOAT", sv.outputs[0], v0, v1), bsdf.inputs[sock_nm])
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build deep dark blued gunmetal, brass, copper rifling score & AgX ballistic VFX shaders."""
    r_cart, r_prim = _pick(local_roots, "cartridge", "hero", "stage1"), _pick(local_roots, "primer", "cartridge", "hero", "stage1")
    r_bul, r_bar, r_env = _pick(local_roots, "bullet", "hero", "stage1"), _pick(local_roots, "barrel", "chamber", "hero", "stage1"), _pick(local_roots, "env", "bench", "stage1", "hero")
    m_brass, m_copper = _fetch_clean_acg("Metal048A"), _fetch_clean_acg("Metal047A")
    m_steel, m_dark, m_rubber = _fetch_clean_acg("Metal009"), _fetch_clean_acg("Metal046A"), _fetch_clean_acg("Rubber004")

    powder = _wire_pbr(
        "Mat_Bullet_PowderGrain", r_cart, m_dark, (0.018, 0.020, 0.024, 1.0), 18.0, 0.30, 0.36, 0.52, 0.10, 0.0, 0.20, 0.10,
        (160.0, 160.0, 160.0), 0.075, 0.22, spec_tint=(0.10, 0.11, 0.13, 1.0), sheen_tint=(0.03, 0.04, 0.05, 1.0), ao_dark=(0.004, 0.005, 0.006, 1.0),
    )
    copper = _wire_pbr(
        "Mat_Bullet_CopperJacket", r_bul, m_copper, (0.74, 0.28, 0.082, 1.0), 5.6, 0.96, 0.18, 0.24, 0.46, 0.05, 0.12, 0.08,
        (18.0, 280.0, 280.0), 0.016, 0.48, ao_dark=(0.18, 0.055, 0.012, 1.0), edge_col=(0.90, 0.46, 0.18, 1.0),
    )
    mats: dict[str, Any] = {
        "brass_case": _wire_pbr("Mat_Bullet_BrassCase", r_cart, m_brass, (0.74, 0.50, 0.14, 1.0), 5.0, 0.96, 0.18, 0.26, 0.48, 0.06, 0.12, 0.08, (360.0, 22.0, 22.0), 0.018, 0.48, ao_dark=(0.16, 0.09, 0.018, 1.0), edge_col=(0.92, 0.70, 0.28, 1.0)),
        "brass_cut": _wire_pbr("Mat_Bullet_BrassCut", r_cart, m_brass, (0.76, 0.50, 0.13, 1.0), 6.2, 0.96, 0.18, 0.26, 0.0, 0.0, 0.14, 0.06, (28.0, 380.0, 380.0), 0.026, 0.48, ao_dark=(0.14, 0.08, 0.015, 1.0), edge_col=(0.94, 0.72, 0.30, 1.0)),
        "brass_inner_scorched": _build_brass_inner_scorched(r_cart, m_brass),
        "primer_cup": _wire_pbr("Mat_Bullet_PrimerCup", r_prim, m_steel, (0.66, 0.58, 0.44, 1.0), 6.5, 0.95, 0.20, 0.28, 0.36, 0.05, 0.12, 0.08, (280.0, 26.0, 26.0), 0.014, 0.46, ao_dark=(0.18, 0.15, 0.10, 1.0), edge_col=(0.82, 0.75, 0.60, 1.0)),
        "anvil_brass": _wire_pbr("Mat_Bullet_AnvilBrass", r_prim, m_brass, (0.68, 0.40, 0.10, 1.0), 7.5, 0.95, 0.22, 0.30, 0.40, 0.04, 0.12, 0.08, (180.0, 180.0, 180.0), 0.018, 0.46, ao_dark=(0.14, 0.07, 0.015, 1.0), edge_col=(0.86, 0.58, 0.20, 1.0)),
        "primer_compound": _build_primer_compound(r_prim),
        "powder_grain": _attach_progressive_powder_burn(powder, r_cart),
        "copper_jacket": _attach_rifling_score_mask(copper, r_bul),
        "copper_shaving": _wire_pbr("Mat_Bullet_CopperShaving", r_bul, m_copper, (0.94, 0.44, 0.15, 1.0), 12.0, 0.98, 0.10, 0.16, 0.56, 0.06, 0.10, 0.04, (24.0, 240.0, 240.0), 0.01, 0.62),
        "lead_core": _wire_pbr("Mat_Bullet_LeadCore", r_bul, m_dark, (0.12, 0.13, 0.15, 1.0), 8.0, 0.84, 0.44, 0.58, 0.14, 0.0, 0.25, 0.14, (140.0, 140.0, 140.0), 0.055, 0.34, spec_tint=(0.18, 0.20, 0.23, 1.0), sheen_tint=(0.06, 0.07, 0.08, 1.0)),
        "barrel_ext": _wire_pbr("Mat_Bullet_BarrelExt", r_bar, m_dark, (0.024, 0.029, 0.038, 1.0), 3.8, 0.88, 0.28, 0.38, 0.46, 0.04, 0.18, 0.14, (24.0, 280.0, 280.0), 0.026, 0.38, spec_tint=(0.16, 0.19, 0.24, 1.0), sheen_tint=(0.03, 0.04, 0.05, 1.0), ao_dark=(0.005, 0.006, 0.009, 1.0), edge_col=(0.16, 0.185, 0.220, 1.0)),
        "barrel_bore": _wire_pbr("Mat_Bullet_BarrelBore", r_bar, m_dark, (0.014, 0.017, 0.024, 1.0), 4.8, 0.88, 0.30, 0.38, 0.52, 0.0, 0.20, 0.10, (16.0, 340.0, 340.0), 0.034, 0.36, spec_tint=(0.13, 0.15, 0.20, 1.0), sheen_tint=(0.03, 0.04, 0.05, 1.0), ao_dark=(0.004, 0.005, 0.007, 1.0), edge_col=(0.11, 0.125, 0.150, 1.0)),
        "barrel_land": _wire_pbr("Mat_Bullet_BarrelLand", r_bar, m_steel, (0.36, 0.40, 0.46, 1.0), 5.4, 0.97, 0.11, 0.17, 0.60, 0.0, 0.12, 0.08, (18.0, 380.0, 380.0), 0.022, 0.56, spec_tint=(0.44, 0.48, 0.54, 1.0), sheen_tint=(0.08, 0.09, 0.10, 1.0), ao_dark=(0.05, 0.06, 0.07, 1.0), edge_col=(0.74, 0.78, 0.84, 1.0)),
        "barrel_cut": _wire_pbr("Mat_Bullet_BarrelCut", r_bar, m_dark, (0.040, 0.046, 0.058, 1.0), 5.2, 0.90, 0.22, 0.32, 0.0, 0.0, 0.16, 0.12, (28.0, 420.0, 420.0), 0.036, 0.44, spec_tint=(0.24, 0.27, 0.32, 1.0), sheen_tint=(0.03, 0.04, 0.05, 1.0), ao_dark=(0.006, 0.007, 0.010, 1.0), edge_col=(0.26, 0.29, 0.34, 1.0)),
        "firing_pin": _wire_pbr("Mat_Bullet_FiringPin", r_prim, m_steel, (0.10, 0.11, 0.13, 1.0), 6.0, 0.94, 0.18, 0.26, 0.54, 0.04, 0.14, 0.08, (22.0, 280.0, 280.0), 0.016, 0.44, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.05, 0.06, 0.07, 1.0), ao_dark=(0.020, 0.022, 0.026, 1.0), edge_col=(0.36, 0.39, 0.44, 1.0)),
        "headstamp_dark": _build_headstamp_dark(r_cart), "stencil_brand": _build_stencil_brand(r_cart),
        "bench_mat": _build_bench_mat(r_env, m_rubber),
    }
    mats.update(MVFX.build_vfx_materials(local_roots))
    mats.update(PVFX.build_pressure_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
