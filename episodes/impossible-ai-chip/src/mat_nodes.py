"""
mat_nodes.py — Shared Blender 5.3.0 Cycles Shader Helpers & Surface/Metal Shaders
for `impossible-ai-chip` (`ShaderNodeMix` strictly `[0],[2],[3]` FLOAT & `[0],[6],[7]` RGBA).
"""
from __future__ import annotations
from pathlib import Path
import sys
from typing import Any
import bpy  # type: ignore[import-not-found]

for _p in (str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[3] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chip_contract as C  # noqa: E402

try:
    import cc0_assets  # type: ignore[import-not-found]
except Exception:  # noqa: BLE001
    cc0_assets = None  # type: ignore[assignment]


def _srgb_c_to_lin(c: float) -> float:
    x = max(0.0, min(1.0, float(c)))
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

def _srgb_to_lin_rgba(r: float, g: float, b: float, a: float = 1.0) -> tuple[float, float, float, float]:
    return (_srgb_c_to_lin(r), _srgb_c_to_lin(g), _srgb_c_to_lin(b), float(a))

def _ensure_fallback_root() -> Any:
    obj = bpy.data.objects.get("Chip_ShaderOrigin_Fallback")
    if obj is None:
        obj = bpy.data.objects.new("Chip_ShaderOrigin_Fallback", None)
        obj.empty_display_type, obj.empty_display_size, obj.hide_render, obj.hide_viewport = "PLAIN_AXES", 0.02, True, True
        if bpy.context.scene is not None:
            bpy.context.scene.collection.objects.link(obj)
    return obj

def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if local_roots:
        for k in (*keys, "workbench", "stage1", "root"):
            if local_roots.get(k) is not None:
                return local_roots[k]
    return _ensure_fallback_root()

def _new_material(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def _set_bsdf(bsdf: Any, names: tuple[str, ...], value: Any) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return

def _key_val(sock: Any, frame: int, val: float) -> None:
    sock.default_value = float(val)
    sock.keyframe_insert("default_value", frame=int(frame))

def _make_texcoord(nt: Any, local_obj: Any = None, loc: tuple[float, float] = (-980, 0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location, tc.object = loc, (local_obj if local_obj is not None else _ensure_fallback_root())
    return tc

def _mix_rgba(nt: Any, blend_type: str = "MIX", fac: float = 0.5, color_a: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0), color_b: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0), clamp_result: bool = True, fac_s: Any = None, a_s: Any = None, b_s: Any = None) -> tuple[Any, Any, Any, Any, Any]:
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type, mix.clamp_factor, mix.clamp_result = "RGBA", blend_type, True, clamp_result
    mix.inputs[0].default_value, mix.inputs[6].default_value, mix.inputs[7].default_value = float(fac), color_a, color_b
    for src, idx in ((fac_s, 0), (a_s, 6), (b_s, 7)):
        if src is not None:
            nt.links.new(src, mix.inputs[idx])
    return mix, mix.inputs[0], mix.inputs[6], mix.inputs[7], mix.outputs[2]

def _mix_float(nt: Any, fac: float = 0.5, val_a: float = 0.0, val_b: float = 1.0, clamp_result: bool = False, fac_s: Any = None, a_s: Any = None, b_s: Any = None) -> tuple[Any, Any, Any, Any, Any]:
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.clamp_factor, mix.clamp_result = "FLOAT", True, clamp_result
    mix.inputs[0].default_value, mix.inputs[2].default_value, mix.inputs[3].default_value = float(fac), float(val_a), float(val_b)
    for src, idx in ((fac_s, 0), (a_s, 2), (b_s, 3)):
        if src is not None:
            nt.links.new(src, mix.inputs[idx])
    return mix, mix.inputs[0], mix.inputs[2], mix.inputs[3], mix.outputs[0]

def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, use_clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, use_clamp
    if v0 is not None:
        nd.inputs[0].default_value = float(v0)
    if v1 is not None and len(nd.inputs) > 1:
        nd.inputs[1].default_value = float(v1)
    if s0 is not None:
        nt.links.new(s0, nd.inputs[0])
    if s1 is not None and len(nd.inputs) > 1:
        nt.links.new(s1, nd.inputs[1])
    return nd.outputs["Value"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    if val_sock is not None:
        nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = float(scale), float(detail)
    n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, n.inputs["Vector"])
    return n

def _voronoi(nt: Any, vec_sock: Any, scale: float, feat: str = "F1", dist: str = "EUCLIDEAN") -> Any:
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.feature, v.distance, v.inputs["Scale"].default_value = feat, dist, float(scale)
    nt.links.new(vec_sock, v.inputs["Vector"])
    return v

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, dist: float = 0.0003, invert: bool = False) -> None:
    b = nt.nodes.new("ShaderNodeBump")
    b.invert, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = invert, float(strength), float(dist)
    nt.links.new(height_sock, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])

def _wrap_shadow_bypass(nt: Any, shader_sock: Any, out_node: Any) -> Any:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mix.name = "Chip_ShadowBypass"
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mix

def _grid_axis_mask(nt: Any, coord_sock: Any, period_m: float, half_w: float, feather_m: float) -> Any:
    sh = _math(nt, "ADD", s0=_math(nt, "MULTIPLY", s0=coord_sock, v1=1.0 / max(1e-6, period_m)), v1=0.5)
    dm = _math(nt, "MULTIPLY", s0=_math(nt, "ABSOLUTE", s0=_math(nt, "SUBTRACT", s0=_math(nt, "FRACT", s0=sh), v1=0.5)), v1=period_m)
    return _map_range(nt, dm, max(0.0, half_w - feather_m), half_w + feather_m, 1.0, 0.0, "SMOOTHSTEP", True)

def _build_brushed_metal(name: str, local_root: Any, col_lo: tuple[float, float, float, float], col_hi: tuple[float, float, float, float], metallic: float = 0.98, r_min: float = 0.14, r_max: float = 0.24, aniso: float = 0.52, coat: float = 0.18, b_scale: tuple[float, float, float] = (1.0, 42.0, 42.0), bump_s: float = 0.06) -> Any:
    mat, nt, bsdf, _ = _new_material(name)
    tc, mp = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = b_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    fac = _noise(nt, mp.outputs["Vector"], 165.0, 6.0, 0.58).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, color_a=col_lo, color_b=col_hi, fac_s=fac)[4], bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, fac, 0.0, 1.0, r_min, r_max), bsdf.inputs["Roughness"])
    _add_bump(nt, fac, bsdf, bump_s, 0.00012)
    for k, v in ((("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.08)):
        _set_bsdf(bsdf, k, v)
    return mat

def _build_pebbled(name: str, root: Any, ca: tuple[float, float, float, float], cb: tuple[float, float, float, float], r0: float, r1: float, sc: float, bs: float, coat: float = 0.0, vor_sc: float = 0.0) -> Any:
    mat, nt, bsdf, _ = _new_material(name)
    tc = _make_texcoord(nt, root)
    h = _noise(nt, tc.outputs["Object"], sc, 8.0, 0.60).outputs["Fac"]
    if vor_sc > 0.0:
        h = _mix_float(nt, fac=0.40, a_s=h, b_s=_voronoi(nt, tc.outputs["Object"], vor_sc, "SMOOTH_F1").outputs["Distance"])[4]
        _set_bsdf(bsdf, ("IOR",), 1.49)
    nt.links.new(_mix_rgba(nt, color_a=ca, color_b=cb, fac_s=h)[4], bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, h, 0.0, 1.0, r0, r1), bsdf.inputs["Roughness"])
    _add_bump(nt, h, bsdf, bs, 0.00038)
    if coat > 0.0:
        _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), coat)
        _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.22)
    return mat

def _build_desk_wood(local_root: Any) -> Any:
    mat_name, pbr_id = "Mat_Chip_Desk_Wood", C.ASSET_IDS.get("desk_wood_pbr", "wood_table_001")
    if cc0_assets is not None:
        try:
            if bpy.data.materials.get(mat_name) is not None:
                bpy.data.materials.remove(bpy.data.materials[mat_name], do_unlink=True)
            mat = cc0_assets.build_pbr_material(name=mat_name, maps=cc0_assets.fetch_polyhaven_pbr(asset_id=pbr_id, res="2k"), scale=1.15, box_projection=True, box_blend=0.25, normal_strength=0.75, tint_rgba=(1.02, 0.94, 0.86, 1.0), coord_object=local_root)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                rs = bsdf.inputs.get("Roughness")
                if rs is not None and rs.is_linked:
                    prev = rs.links[0].from_socket
                    mat.node_tree.links.remove(rs.links[0])
                    mat.node_tree.links.new(_mix_float(mat.node_tree, fac=0.55, val_b=0.38, clamp_result=True, a_s=prev)[4], rs)
                _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
                _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
            return mat
        except Exception as exc:  # noqa: BLE001
            print(f"[chip_materials] Procedural oak fallback for {pbr_id!r}: {exc}")
    mat, nt, bsdf, _ = _new_material(mat_name)
    tc, mp, wg = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexWave")
    mp.inputs["Scale"].default_value = (1.6, 9.5, 4.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wg.bands_direction, wg.inputs["Scale"].default_value, wg.inputs["Distortion"].default_value, wg.inputs["Detail"].default_value = "Y", 6.5, 5.2, 6.0
    nt.links.new(mp.outputs["Vector"], wg.inputs["Vector"])
    gh = _mix_float(nt, fac=0.28, a_s=wg.outputs["Fac"], b_s=_noise(nt, mp.outputs["Vector"], 85.0, 8.0, 0.68).outputs["Fac"])[4]
    nt.links.new(_mix_rgba(nt, color_a=(0.20, 0.115, 0.056, 1.0), color_b=(0.36, 0.215, 0.112, 1.0), fac_s=gh)[4], bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, gh, 0.0, 1.0, 0.35, 0.43), bsdf.inputs["Roughness"])
    _add_bump(nt, gh, bsdf, 0.14, 0.0004)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    return mat

def _build_cutting_mat(local_root: Any) -> Any:
    """Rich sky-blue (`sRGB #3d75a4` / linear `(0.048, 0.175, 0.375)`) VDI-30 mat with crisp 1 cm & 5 cm grid."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Cutting_Mat")
    tc, sep, sep_n = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(tc.outputs["Normal"], sep_n.inputs["Vector"])
    top = _map_range(nt, _math(nt, "ABSOLUTE", s0=sep_n.outputs["Z"]), 0.70, 0.88, 0.0, 1.0, "SMOOTHSTEP", True)
    m1 = _math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=_math(nt, "MAXIMUM", s0=_grid_axis_mask(nt, sep.outputs["X"], 0.01, 0.00012, 0.00005), s1=_grid_axis_mask(nt, sep.outputs["Y"], 0.01, 0.00012, 0.00005), use_clamp=True), s1=top, use_clamp=True), v1=0.52, use_clamp=True)
    m5 = _math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=_math(nt, "MAXIMUM", s0=_grid_axis_mask(nt, sep.outputs["X"], 0.05, 0.00026, 0.00006), s1=_grid_axis_mask(nt, sep.outputs["Y"], 0.05, 0.00026, 0.00006), use_clamp=True), s1=top, use_clamp=True), v1=0.86, use_clamp=True)
    peb = _mix_float(nt, fac=0.42, a_s=_noise(nt, tc.outputs["Object"], 620.0, 9.0, 0.62).outputs["Fac"], b_s=_voronoi(nt, tc.outputs["Object"], 1100.0, "SMOOTH_F1").outputs["Distance"])[4]
    c_base = _mix_rgba(nt, color_a=(0.043, 0.162, 0.352, 1.0), color_b=(0.053, 0.188, 0.398, 1.0), fac_s=peb)[4]
    c_1cm = _mix_rgba(nt, color_b=(0.24, 0.44, 0.62, 1.0), fac_s=m1, a_s=c_base)[4]
    nt.links.new(_mix_rgba(nt, color_b=(0.68, 0.74, 0.80, 1.0), fac_s=m5, a_s=c_1cm)[4], bsdf.inputs["Base Color"])
    nt.links.new(_mix_float(nt, val_b=0.45, clamp_result=True, fac_s=m5, a_s=_map_range(nt, peb, 0.0, 1.0, 0.56, 0.62))[4], bsdf.inputs["Roughness"])
    _add_bump(nt, peb, bsdf, 0.16, 0.00045)
    _set_bsdf(bsdf, ("IOR",), 1.49); _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.04)
    return mat

def _build_pcb_green(local_root: Any) -> Any:
    mat, nt, bsdf, _ = _new_material("Mat_Chip_PCB_Green")
    tc, wx, wy, sc = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeSeparateColor")
    wx.bands_direction, wy.bands_direction, wx.wave_profile, wy.wave_profile = "X", "Y", "SAW", "SAW"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = 185.0
    for nd in (wx, wy):
        nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    nt.links.new(_voronoi(nt, tc.outputs["Object"], 58.0, "F1", "MANHATTAN").outputs["Color"], sc.inputs["Color"])
    tr_raw = _mix_float(nt, fac_s=_map_range(nt, sc.outputs["Red"], 0.45, 0.55, 0.0, 1.0, "STEPPED"), a_s=wx.outputs["Fac"], b_s=wy.outputs["Fac"])[4]
    tm = _math(nt, "MULTIPLY", s0=_map_range(nt, tr_raw, 0.76, 0.86, 0.0, 1.0, "SMOOTHSTEP"), s1=_map_range(nt, sc.outputs["Green"], 0.25, 0.42, 0.0, 1.0, "SMOOTHSTEP"), use_clamp=True)
    nt.links.new(_mix_rgba(nt, color_a=(0.014, 0.115, 0.052, 1.0), color_b=(0.14, 0.28, 0.095, 1.0), fac_s=tm)[4], bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, tm, 0.0, 1.0, 0.04, 0.52), bsdf.inputs["Metallic"])
    nt.links.new(_map_range(nt, tm, 0.0, 1.0, 0.29, 0.22), bsdf.inputs["Roughness"])
    _add_bump(nt, tm, bsdf, 0.11, 0.00018); _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.45)
    return mat

def _build_quartz_sand(local_root: Any) -> Any:
    """Sparkling silica sand with calibrated natural warm tan linear `(0.36, 0.28, 0.16)`."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Quartz_Sand")
    tc, sc = _make_texcoord(nt, local_root), nt.nodes.new("ShaderNodeSeparateColor")
    vg, vgl = _voronoi(nt, tc.outputs["Object"], 680.0), _voronoi(nt, tc.outputs["Object"], 1650.0)
    nt.links.new(vgl.outputs["Color"], sc.inputs["Color"])
    nt.links.new(_mix_rgba(nt, color_a=(0.30, 0.23, 0.13, 1.0), color_b=(0.42, 0.33, 0.19, 1.0), fac_s=vg.outputs["Distance"])[4], bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, _map_range(nt, sc.outputs["Red"], 0.86, 0.96, 0.0, 1.0, "SMOOTHSTEP"), 0.0, 1.0, 0.64, 0.16), bsdf.inputs["Roughness"])
    _add_bump(nt, vg.outputs["Distance"], bsdf, 0.42, 0.00065, invert=True)
    _set_bsdf(bsdf, ("IOR",), 1.544); _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.18)
    return mat

def _build_label(name: str, root: Any, col: tuple[float, float, float, float], met: float, rough: float, coat: float) -> Any:
    mat, nt, bsdf, _ = _new_material(name)
    _make_texcoord(nt, root)
    for k, v in ((("Base Color",), col), (("Metallic",), met), (("Roughness",), rough), (("Coat Weight", "Clearcoat"), coat)):
        _set_bsdf(bsdf, k, v)
    return mat

def make_ai_block_material(slug: str, srgb: tuple[float, float, float], root_empty: Any = None) -> Any:
    safe = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(slug))
    lin = _srgb_to_lin_rgba(srgb[0], srgb[1], srgb[2], 1.0)
    ca, cb = (lin[0] * 0.90, lin[1] * 0.90, lin[2] * 0.90, 1.0), (min(1.0, lin[0] * 1.10), min(1.0, lin[1] * 1.10), min(1.0, lin[2] * 1.10), 1.0)
    mat = _build_pebbled(f"Mat_Chip_AI_Block_{safe}", root_empty, ca, cb, 0.25, 0.31, 680.0, 0.06, coat=0.65)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        _set_bsdf(bsdf, ("Metallic",), 0.35); _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    return mat

def build_surface_materials(roots: dict[str, Any]) -> dict[str, Any]:
    r_desk, r_mat, r_peg = _pick_root(roots, "desk", "desk_wood", "workbench"), _pick_root(roots, "mat", "cutting_mat", "workbench"), _pick_root(roots, "pegboard", "wall", "workbench")
    r_bin, r_gpu, r_euv = _pick_root(roots, "screw_bin", "bin", "mat"), _pick_root(roots, "gpu", "gpu_pcb", "cooler"), _pick_root(roots, "euv", "euv_mini", "mat")
    r_wt, r_sand, r_cuda = _pick_root(roots, "weight", "brass_weight", "euv", "mat"), _pick_root(roots, "sand", "quartz_sand", "mat"), _pick_root(roots, "cuda", "cuda_rail", "rails", "mat")
    return {
        "desk_wood": _build_desk_wood(r_desk), "cutting_mat": _build_cutting_mat(r_mat), "pcb_green": _build_pcb_green(r_gpu), "quartz_sand": _build_quartz_sand(r_sand),
        "pegboard": _build_pebbled("Mat_Chip_Pegboard", r_peg, (0.64, 0.56, 0.43, 1.0), (0.74, 0.65, 0.50, 1.0), 0.52, 0.58, 140.0, 0.08, 0.10),
        "mint_wall": _build_pebbled("Mat_Chip_Mint_Wall", r_peg, (0.50, 0.64, 0.59, 1.0), (0.58, 0.71, 0.66, 1.0), 0.69, 0.75, 95.0, 0.06),
        "screw_bin_yellow": _build_pebbled("Mat_Chip_Screw_Bin_Yellow", r_bin, (0.80, 0.54, 0.06, 1.0), (0.88, 0.62, 0.09, 1.0), 0.33, 0.39, 540.0, 0.15, 0.15, 980.0),
        "vram_package": _build_pebbled("Mat_Chip_VRAM_Package", r_gpu, (0.030, 0.033, 0.039, 1.0), (0.040, 0.043, 0.050, 1.0), 0.39, 0.45, 920.0, 0.08, 0.12),
        "anodized_silver": _build_brushed_metal("Mat_Chip_Anodized_Silver", r_gpu, (0.74, 0.77, 0.81, 1.0), (0.84, 0.87, 0.91, 1.0), 0.98, 0.14, 0.22, 0.55, 0.20),
        "anodized_gunmetal": _build_brushed_metal("Mat_Chip_Anodized_Gunmetal", r_euv, (0.13, 0.145, 0.17, 1.0), (0.20, 0.22, 0.255, 1.0), 0.96, 0.19, 0.27, 0.48, 0.22),
        "copper_heatpipe": _build_brushed_metal("Mat_Chip_Copper_Heatpipe", r_gpu, (0.84, 0.41, 0.20, 1.0), (0.95, 0.52, 0.28, 1.0), 1.0, 0.10, 0.17, 0.45, 0.16),
        "gold_contacts": _build_brushed_metal("Mat_Chip_Gold_Contacts", r_gpu, (0.90, 0.70, 0.32, 1.0), (0.98, 0.80, 0.44, 1.0), 1.0, 0.09, 0.16, 0.35, 0.15),
        "brass_weight": _build_brushed_metal("Mat_Chip_Brass_Weight", r_wt, (0.78, 0.60, 0.26, 1.0), (0.90, 0.72, 0.36, 1.0), 0.98, 0.16, 0.25, 0.50, 0.20, (24.0, 24.0, 1.5)),
        "cuda_green": _build_brushed_metal("Mat_Chip_CUDA_Green", r_cuda, (0.19, 0.56, 0.065, 1.0), (0.25, 0.68, 0.095, 1.0), 0.72, 0.23, 0.29, 0.38, 0.60, (28.0, 1.0, 28.0), 0.05),
        "label_ink_dark": _build_label("Mat_Chip_Label_Ink_Dark", r_mat, (0.015, 0.018, 0.024, 1.0), 0.12, 0.31, 0.25), "label_metal_bright": _build_label("Mat_Chip_Label_Metal_Bright", r_mat, (0.78, 0.80, 0.84, 1.0), 0.65, 0.18, 0.38),
    }
