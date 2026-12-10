"""revolver_materials.py — V19 AgX Photoreal PBR, Sapphire Sideplate & True Volumetric Flash/Smoke
for Episode #5 `revolver-cylinder-timing` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Exact Blender 5.3 `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
100% local-space coordinates bound to `local_roots["hero"]`; 2-stage domain-warped 3D `Noise`
volumes (ZERO cellular/tile webs). Exposes `build_all_materials(local_roots)`.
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
import revolver_contract as C  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots: return None
    return local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None)

def _new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break

def _unlink_src(nt: Any, sock: Any) -> Any:
    if not sock.is_linked: return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src

def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None, rot: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None and rot is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None: mp.inputs["Scale"].default_value = scale
    if rot is not None: mp.inputs["Rotation"].default_value = rot
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]

def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns

def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None: nt.links.new(a_sock, mx.inputs[ia])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _calibrate_socket(nt: Any, sock: Any, lo: float, hi: float, default: float) -> None:
    if (src := _unlink_src(nt, sock)) is not None:
        nt.links.new(_map_range(nt, src, 0.0, 1.0, lo, hi), sock)
    else:
        sock.default_value = default

def _remap_albedo_luma(nt: Any, bsdf: Any, lo_in: float, hi_in: float, col_lo: RGBA, col_hi: RGBA) -> None:
    """Preserve real 2K PBR albedo/AO micro-variation while hitting exact AgX linear reflectance."""
    if (src := _unlink_src(nt, bsdf.inputs["Base Color"])) is None:
        bsdf.inputs["Base Color"].default_value = col_hi
        return
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(src, bw.inputs["Color"])
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, bw.outputs["Val"], lo_in, hi_in, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi), bsdf.inputs["Base Color"])

def _apply_pointiness_edge(nt: Any, bsdf: Any, hero: Any, edge_col: RGBA, edge_rough: float, p_lo: float, p_hi: float, w_lo: float, w_hi: float) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, hero), 185.0, detail=6.0, rough=0.60).outputs["Fac"]
    edge = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.25, 0.82, w_lo, w_hi), clamp=True)
    for sock, dtype, tgt_v in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_rough)):
        src = _unlink_src(nt, sock)
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, edge, base_v, tgt_v, a_sock=src), sock)

def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (zero geometric tile webs)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))

def _try_polyhaven_pbr(name: str, pbr_id: str, scale: float, normal_str: float, coord_obj: Any) -> tuple[Any, Any, Any] | None:
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        if maps:
            if (old := bpy.data.materials.get(name)) is not None and old.users == 0: bpy.data.materials.remove(old)
            mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=normal_str, roughness_mult=1.0, tint_rgba=None, coord_object=coord_obj)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None: return mat, mat.node_tree, bsdf
    except Exception as exc:  # noqa: BLE001
        print(f"[revolver_materials] Poly Haven '{pbr_id}' offline fallback: {exc}", flush=True)
    return None

# ── Revolver Frame, Cylinder, Walnut Grip, Clockwork & Cartridge PBR ─────────

def _build_cnc_steel(name: str, hero: Any, col_lo: RGBA, col_hi: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, brush: VEC3, bump_s: float, edge_col: RGBA, edge_r: float, coat: float, coat_r: float) -> bpy.types.Material:
    """Smooth CNC-machined gunsmith steel with fine brushed micro-grain & subtle Pointiness sheen (ZERO diamond tread)."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.6, detail=8.0, rough=0.56).outputs["Fac"]
    macro = _noise(nt, _obj_vec(nt, hero, (9.0, 9.0, 9.0)), 2.2, detail=5.0, rough=0.52).outputs["Fac"]
    blend = _math(nt, "MULTIPLY", _map_range(nt, grain, 0.20, 0.80, 0.35, 1.0), _map_range(nt, macro, 0.25, 0.78, 0.72, 1.0), clamp=True)
    nt.links.new(_mix(nt, "RGBA", blend, col_lo, col_hi), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, blend, 0.18, 0.88, r_hi, r_lo), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.56), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    _add_bump(nt, grain, bsdf, bump_s, 0.00010); _apply_pointiness_edge(nt, bsdf, hero, edge_col, edge_r, 0.518, 0.578, 0.10, 0.30)
    return mat

def _build_cavity_obsidian(hero: Any) -> bpy.types.Material:
    """Ultra-matte dark recessed gunmetal clockwork bay liner so 24K gold hand, star gear & stop bolt pop."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Cavity_Obsidian", principled=True)
    n = _noise(nt, _obj_vec(nt, hero, (48.0, 48.0, 48.0)), 6.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", n, (0.010, 0.012, 0.015, 1.0), (0.015, 0.017, 0.022, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, n, 0.20, 0.80, 0.68, 0.76), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.22), (("Specular IOR Level", "Specular"), 0.24), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, n, bsdf, 0.04, 0.00012); return mat

def _build_walnut_grip(hero: Any) -> bpy.types.Material:
    """Rich oiled dark American espresso-walnut heartwood grip with fine diamond checkering (ZERO plank stripes)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Walnut_Grip", principled=True)
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction, w.inputs["Scale"].default_value = "BANDS", "Z", 18.0
    w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value, w.inputs["Detail Scale"].default_value = 7.5, 8.0, 2.2
    nt.links.new(_obj_vec(nt, hero, (2.6, 5.5, 4.2)), w.inputs["Vector"])
    pore = _noise(nt, _obj_vec(nt, hero, (14.0, 90.0, 90.0)), 4.5, detail=8.0, rough=0.62).outputs["Fac"]
    wood_f = _math(nt, "MULTIPLY", _map_range(nt, w.outputs["Fac"], 0.10, 0.90, 0.18, 1.0), _map_range(nt, pore, 0.20, 0.80, 0.65, 1.0), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wood_f, (0.028, 0.010, 0.003, 1.0), (0.095, 0.036, 0.013, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, wood_f, 0.15, 0.88, 0.35, 0.29), bsdf.inputs["Roughness"])
    _add_bump(nt, pore, bsdf, 0.06, 0.00018)
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for wn, rot_y in ((w1, 0.7854), (w2, -0.7854)):
        wn.wave_type, wn.bands_direction, wn.wave_profile, wn.inputs["Scale"].default_value = "BANDS", "X", "SAW", 95.0
        nt.links.new(_obj_vec(nt, hero, rot=(0.0, rot_y, 0.0)), wn.inputs["Vector"])
    _add_bump(nt, _math(nt, "MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"]), bsdf, 0.12, 0.00024)
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.35), (("Coat Roughness", "Clearcoat Roughness"), 0.11), (("Specular IOR Level", "Specular"), 0.44)))
    return mat

def _build_machined_metal(name: str, hero: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float, edge_col: RGBA | None = None) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.65), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00010)
    if edge_col is not None:
        _apply_pointiness_edge(nt, bsdf, hero, edge_col, max(0.08, r_lo - 0.03), 0.515, 0.575, 0.18, 0.45)
    return mat

def _build_lockup_steel(hero: Any) -> bpy.types.Material:
    """Hardened cylinder stop bolt steel with animated `LockupPulse` Value node driving 0.0 -> 4.2 golden glow."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Lockup_Steel", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (22.0, 240.0, 240.0)), 3.6, detail=7.0, rough=0.54).outputs["Fac"]
    pv = nt.nodes.new("ShaderNodeValue")
    pv.name, pv.label, pv.outputs[0].default_value = "LockupPulse", "LockupPulse", 0.0
    pulse = _map_range(nt, pv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    nt.links.new(_mix(nt, "RGBA", _math(nt, "MULTIPLY", pulse, v1=0.45, clamp=True), (0.34, 0.38, 0.44, 1.0), (1.0, 0.62, 0.10, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, 0.15, 0.21), bsdf.inputs["Roughness"])
    nt.links.new(_math(nt, "MULTIPLY", pulse, v1=4.2), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, ((("Metallic",), 0.95), (("Anisotropic",), 0.42), (("Emission Color", "Emission"), (1.0, 0.56, 0.04, 1.0)), (("Coat Weight", "Clearcoat"), 0.20), (("Coat Roughness", "Clearcoat Roughness"), 0.09)))
    _add_bump(nt, grain, bsdf, 0.025, 0.00010)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.99, 1.0)), (("Metallic",), 0.14), (("Roughness",), 0.28), (("Emission Color", "Emission"), (0.95, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.024, 0.00006)
    return mat


# ── Sapphire Cutaway Sideplate & True Cycles Volumetric Flash / Smoke ────────

def _build_sapphire_sideplate() -> bpy.types.Material:
    """Crystal-clear watch-crystal sapphire sideplate: pure Glossy Fresnel rim (ZERO milky diffuse haze) + Shadow bypass."""
    mat, nt, out = _new_mat("Mat_Revolver_Sapphire_Sideplate")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value, glossy.inputs["Roughness"].default_value = (0.58, 0.78, 1.0, 1.0), 0.018
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.20
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True), 0.0, 1.0, 0.012, 0.24)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.05), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (glossy.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def _build_blast_fire_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) AgX molten amber-gold flash + volcanic soot edge."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 44.0, 0.018, 92.0, detail=8.0, rough=0.66, dist=1.65)
    turb_s = _map_range(nt, turb, 0.34, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.72)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.05, 0.34, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.72), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_math(nt, "MULTIPLY", shape, _mix(nt, "FLOAT", turb_s, 4.0, 14.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.04, 0.025, 0.012, 1.0), 0.30
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MULTIPLY", shape, core), v1=1.15, clamp=True), _map_range(nt, turb, 0.28, 0.80, 0.35, 1.25, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=42.0), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.45, clamp=True), (1.0, 0.42, 0.004, 1.0), (1.0, 0.74, 0.045, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_blast_smoke_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) translucent wispy warm-grey gunsmoke (`tau ~ 0.4-0.8`)."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 30.0, 0.024, 72.0, detail=9.0, rough=0.68, dist=1.80)
    turb_s = _map_range(nt, turb, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.62)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.74), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.42, 0.24, 0.08, 1.0)
    el[1].position, el[1].color = 1.00, (0.16, 0.17, 0.19, 1.0)
    el.new(0.45).color = (0.24, 0.22, 0.20, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.30, 1.0)), _mix(nt, "FLOAT", cool_t, 11.5, 4.2)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.24, (1.0, 0.46, 0.015, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=0.18), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 12 AgX-calibrated CNC gunsmith metals, espresso walnut, cavity obsidian, sapphire & volumes."""
    hero = _pick_hero_root(local_roots)
    return {
        "stainless_frame": _build_cnc_steel("Mat_Revolver_Stainless_Frame", hero, (0.17, 0.19, 0.22, 1.0), (0.24, 0.26, 0.29, 1.0), 0.92, 0.26, 0.36, 0.50, (24.0, 260.0, 260.0), 0.026, (0.35, 0.38, 0.42, 1.0), 0.18, 0.06, 0.20),
        "dark_blued_steel": _build_cnc_steel("Mat_Revolver_Dark_Blued_Steel", hero, (0.022, 0.030, 0.044, 1.0), (0.034, 0.042, 0.060, 1.0), 0.96, 0.16, 0.24, 0.45, (28.0, 240.0, 240.0), 0.020, (0.16, 0.20, 0.26, 1.0), 0.12, 0.16, 0.12),
        "cavity_obsidian": _build_cavity_obsidian(hero),
        "walnut_grip": _build_walnut_grip(hero),
        "sapphire_sideplate": _build_sapphire_sideplate(),
        "clockwork_gold": _build_machined_metal("Mat_Revolver_Clockwork_Gold", hero, (0.85, 0.54, 0.08, 1.0), 0.99, 0.14, 0.20, 0.50, 0.26, 0.06, (18.0, 260.0, 260.0), 0.022, (1.0, 0.76, 0.28, 1.0)),
        "lockup_steel": _build_lockup_steel(hero),
        "brass_casing": _build_machined_metal("Mat_Revolver_Brass_Casing", hero, (0.90, 0.62, 0.12, 1.0), 0.99, 0.10, 0.15, 0.22, 0.50, 0.04, (460.0, 16.0, 16.0), 0.015),
        "copper_bullet": _build_machined_metal("Mat_Revolver_Copper_Bullet", hero, (0.86, 0.38, 0.12, 1.0), 0.99, 0.12, 0.18, 0.28, 0.35, 0.05, (18.0, 220.0, 220.0), 0.018),
        "brand_white": _build_brand_white(hero),
        "blast_fire_vol": _build_blast_fire_vol(hero),
        "blast_smoke_vol": _build_blast_smoke_vol(hero),
    }
