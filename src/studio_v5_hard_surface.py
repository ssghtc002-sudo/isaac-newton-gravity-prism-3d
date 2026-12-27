"""studio_v5_hard_surface.py — V5 Physically-Based Hard-Surface Metals (F0/F82/Gabor/Tangent), Glock & Mach Refraction (Blender 5.3; <= 310L).

Zero-bpy importable for `CONDUCTOR_F0_F82`; Blender builders lazy-import `bpy`.
"""
from __future__ import annotations

from typing import Any, Iterable

# Verified linear F0 (Base Color) / F82 (Specular Tint) conductor table (Blender 5.3 Cycles AgX).
CONDUCTOR_F0_F82: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "24k_gold": ((1.000, 0.735, 0.353), (0.993, 1.000, 1.000)),
    "copper": ((0.972, 0.694, 0.486), (0.961, 0.969, 0.942)),
    "brass": ((0.910, 0.778, 0.423), (0.980, 0.970, 0.920)),
    "aluminum_6061": ((0.911, 0.912, 0.917), (0.848, 0.877, 0.916)),
    "steel": ((0.560, 0.570, 0.580), (0.900, 0.910, 0.920)),
    "chrome": ((0.654, 0.685, 0.701), (0.940, 0.950, 0.960)),
    "dlc_gunmetal": ((0.045, 0.050, 0.060), (0.360, 0.390, 0.430)),
}

# Preset finish defaults: (r_lo, r_hi, aniso, gabor_scale, bump_strength, ao_lo, edge_wear_f0)
_METAL_SPEC: dict[str, tuple[float, float, float, float, float, float, tuple[float, float, float]]] = {
    "24k_gold": (0.14, 0.28, 0.42, 110.0, 0.045, 0.58, (1.000, 0.785, 0.420)),
    "copper": (0.11, 0.24, 0.52, 135.0, 0.055, 0.52, (0.990, 0.745, 0.550)),
    "brass": (0.16, 0.28, 0.48, 125.0, 0.055, 0.54, (0.950, 0.825, 0.480)),
    "aluminum_6061": (0.14, 0.26, 0.56, 150.0, 0.045, 0.58, (0.955, 0.958, 0.962)),
    "steel": (0.20, 0.34, 0.50, 140.0, 0.060, 0.52, (0.720, 0.735, 0.750)),
    "chrome": (0.08, 0.18, 0.55, 130.0, 0.030, 0.62, (0.780, 0.805, 0.820)),
    "dlc_gunmetal": (0.22, 0.36, 0.48, 165.0, 0.055, 0.46, (0.480, 0.500, 0.530)),
}


def _rgba(rgb: tuple[float, ...], s: float = 1.0) -> tuple[float, float, float, float]:
    return (min(1.0, max(0.0, float(rgb[0]) * s)), min(1.0, max(0.0, float(rgb[1]) * s)), min(1.0, max(0.0, float(rgb[2]) * s)), 1.0)


def _unlink(nt: Any, node: Any, names: Iterable[str]) -> None:
    for nm in names:
        sock = node.inputs.get(nm)
        if sock is not None:
            for lk in list(sock.links): nt.links.remove(lk)


def _math(nt: Any, op: str, a: Any, b: Any | None = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    if hasattr(a, "node"): nt.links.new(a, nd.inputs[0])
    else: nd.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "node"): nt.links.new(b, nd.inputs[1])
        else: nd.inputs[1].default_value = float(b)
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 5.0, rough: float = 0.55) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = float(scale), float(detail), float(rough)
    nt.links.new(vec, n.inputs["Vector"]); return n.outputs["Fac"]


def _ensure_principled(mat: Any, clear_if_direct: bool = True) -> tuple[Any, Any]:
    """Return `(node_tree, bsdf)`, preserving downstream cutout MixShaders (e.g. fluted barrel)."""
    mat.use_nodes = True; nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    links = list(out.inputs["Surface"].links) if out is not None else []
    if clear_if_direct and (bsdf is None or out is None or (len(links) == 1 and links[0].from_node == bsdf)):
        nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf


def _add_gabor_micro(nt: Any, vec_sock: Any, scale: float = 120.0, freq: float = 2.2, aniso: float = 0.92) -> Any:
    """Blender 5.3 ShaderNodeTexGabor micro-machining grain with graceful stretched-Noise fallback."""
    try:
        gb = nt.nodes.new("ShaderNodeTexGabor")
        if hasattr(gb, "gabor_type"): gb.gabor_type = "3D"
        nt.links.new(vec_sock, gb.inputs["Vector"])
        for k, v in (("Scale", float(scale)), ("Frequency", float(freq)), ("Anisotropy", float(aniso))):
            if k in gb.inputs: gb.inputs[k].default_value = v
        orient = next((s for s in gb.inputs if s.name == "Orientation" and s.type == "VECTOR" and s.enabled), None)
        if orient is not None: orient.default_value = (1.0, 0.0, 0.0)
        return gb.outputs["Value"] if "Value" in gb.outputs else gb.outputs[0]
    except Exception:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.5, 24.0, 24.0)
        nt.links.new(vec_sock, mp.inputs["Vector"]); return _noise(nt, mp.outputs["Vector"], scale, 7.0, 0.58)


def _add_bevel_edge_mask(nt: Any, vec_sock: Any, bevel_r: float = 0.0012) -> tuple[Any, Any]:
    """Return `(bevel.Normal, edge_wear_0_1)` using Bevel(4) vs Geometry.Normal modulated by wear Noise."""
    bev, geom, vdot = (nt.nodes.new(t) for t in ("ShaderNodeBevel", "ShaderNodeNewGeometry", "ShaderNodeVectorMath"))
    bev.samples, bev.inputs["Radius"].default_value, vdot.operation = 4, max(0.0002, float(bevel_r)), "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], vdot.inputs[0]); nt.links.new(geom.outputs["Normal"], vdot.inputs[1])
    curv = _mr(nt, _math(nt, "SUBTRACT", 1.0, vdot.outputs["Value"], clamp=True), 0.015, 0.18, 0.0, 1.0)
    wear = _math(nt, "MULTIPLY", curv, _mr(nt, _noise(nt, vec_sock, 28.0, 6.0, 0.62), 0.30, 0.78, 0.0, 1.0), clamp=True)
    return bev.outputs["Normal"], wear


def _add_direct_ao_multiply(nt: Any, col_sock: Any, dist: float = 0.015, ao_lo: float = 0.52) -> tuple[Any, Any]:
    """Multiply albedo directly by local crevice AO (NEVER routes albedo through `ao.Color`)."""
    ao, mx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.clamp_factor, mx.clamp_result, mx.inputs[0].default_value = True, True, 1.0
    nt.links.new(col_sock, mx.inputs[6]); nt.links.new(_mr(nt, ao.outputs["AO"], 0.0, 1.0, float(ao_lo), 1.0), mx.inputs[7])
    return mx.outputs[2], ao.outputs["AO"]


def _add_3layer_roughness(
    nt: Any, vec_sock: Any, gabor_sock: Any, edge_mask: Any, r_lo: float, r_hi: float, ao_sock: Any | None = None,
) -> tuple[Any, Any]:
    """3-stage roughness: base finish + Noise(12) oil smudges + Gabor scratches + edge-wear polish."""
    r_base = _mr(nt, _noise(nt, vec_sock, 58.0, 6.0, 0.58), 0.20, 0.80, float(r_lo), float(r_hi))
    smudge = _noise(nt, vec_sock, 12.0, 4.0, 0.55)
    r_sum = _math(nt, "ADD", _math(nt, "ADD", r_base, _mr(nt, smudge, 0.28, 0.72, -0.065, 0.085)), _mr(nt, gabor_sock, 0.0, 1.0, -0.030, 0.030))
    if ao_sock is not None:
        r_sum = _math(nt, "ADD", r_sum, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao_sock, clamp=True), 0.06))
    r_edge = _math(nt, "SUBTRACT", r_sum, _math(nt, "MULTIPLY", edge_mask, 0.10))
    return _mr(nt, r_edge, 0.04, 0.95, 0.04, 0.95), smudge


def _prune_unused(nt: Any) -> None:
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None: return
    keep, stack = {out}, [out]
    while stack:
        for inp in stack.pop().inputs:
            for lk in inp.links:
                if lk.from_node not in keep: keep.add(lk.from_node); stack.append(lk.from_node)
    for n in [n for n in nt.nodes if n not in keep]: nt.nodes.remove(n)


def upgrade_metal_pbr_v5(
    mat: Any, preset: str = "steel", tangent_mode: str = "UV_MAP", radial_axis: str = "Z",
    bevel_r: float = 0.0012, oil_coat: float = 0.0, **opts: Any,
) -> Any:
    """Upgrade any Cycles material to V5 physically-based binary Metallic=1.0 F0/F82/Gabor/Tangent/Bevel PBR."""
    key = preset if preset in CONDUCTOR_F0_F82 else "steel"
    f0, f82 = CONDUCTOR_F0_F82[key]
    r_lo, r_hi, aniso_d, g_sc_d, bmp_d, ao_lo_d, edge_d = _METAL_SPEC[key]
    f0, f82 = opts.get("f0_override") or f0, opts.get("f82_override") or f82
    r_lo, r_hi = opts.get("r_range") or (r_lo, r_hi)
    aniso = float(opts["aniso"]) if opts.get("aniso") is not None else aniso_d
    g_sc, bmp_s, ao_lo = float(opts.get("gabor_scale") or g_sc_d), float(opts.get("bump_strength") or bmp_d), float(opts.get("ao_lo") or ao_lo_d)

    nt, bsdf = _ensure_principled(mat, clear_if_direct=True)
    _unlink(nt, bsdf, ("Base Color", "Metallic", "Roughness", "Specular Tint", "Anisotropic", "Tangent", "Normal", "Coat Weight", "Coat Roughness", "Thin Film Thickness", "Thin Film IOR"))
    _prune_unused(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if opts.get("ref_obj") is not None: tc.object = opts["ref_obj"]
    vec = tc.outputs["Object"]
    gabor = _add_gabor_micro(nt, vec, scale=g_sc, freq=2.2, aniso=0.92)
    bev_n, edge_wear = _add_bevel_edge_mask(nt, vec, bevel_r=bevel_r)

    # F0 micro-variation -> convex edge-wear bare metal -> direct local crevice AO multiply
    mx_b, mx_e = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
    for mx in (mx_b, mx_e): mx.data_type, mx.clamp_factor, mx.clamp_result = "RGBA", True, True
    mx_b.inputs[6].default_value, mx_b.inputs[7].default_value = _rgba(f0, 0.90), _rgba(f0, 1.06)
    mx_e.inputs[7].default_value = _rgba(opts.get("edge_rgb") or edge_d)
    nt.links.new(gabor, mx_b.inputs[0]); nt.links.new(edge_wear, mx_e.inputs[0]); nt.links.new(mx_b.outputs[2], mx_e.inputs[6])
    col_ao, ao_val = _add_direct_ao_multiply(nt, mx_e.outputs[2], dist=float(opts.get("ao_dist", 0.015)), ao_lo=ao_lo)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    r_sock, smudge = _add_3layer_roughness(nt, vec, gabor, edge_wear, r_lo, r_hi, ao_sock=ao_val)
    nt.links.new(r_sock, bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.00015
    nt.links.new(gabor, bmp.inputs["Height"]); nt.links.new(bev_n, bmp.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type = "RADIAL" if str(tangent_mode).upper() == "RADIAL" else "UV_MAP"
    if tan.direction_type == "RADIAL": tan.axis = str(radial_axis).upper() if str(radial_axis).upper() in ("X", "Y", "Z") else "Z"
    if "Tangent" in bsdf.inputs: nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])

    bsdf.inputs["Metallic"].default_value = 1.0
    for k, v in (("Specular Tint", _rgba(f82)), ("Specular IOR Level", 0.50), ("Anisotropic", aniso)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if "Emission Strength" in bsdf.inputs and not bsdf.inputs["Emission Strength"].is_linked: bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        if float(oil_coat) > 0.0:
            nt.links.new(_mr(nt, smudge, 0.25, 0.78, float(oil_coat) * 0.45, min(1.0, float(oil_coat) * 1.35)), bsdf.inputs["Coat Weight"])
            if "Coat Roughness" in bsdf.inputs: nt.links.new(_mr(nt, smudge, 0.22, 0.78, 0.08, 0.20), bsdf.inputs["Coat Roughness"])
            if "Coat IOR" in bsdf.inputs: bsdf.inputs["Coat IOR"].default_value = 1.48
        else:
            bsdf.inputs["Coat Weight"].default_value = 0.0
    tf_nm = float(opts.get("thin_film_nm", 0.0))
    if tf_nm > 0.0 and "Thin Film Thickness" in bsdf.inputs:
        bsdf.inputs["Thin Film Thickness"].default_value = tf_nm
        if "Thin Film IOR" in bsdf.inputs: bsdf.inputs["Thin Film IOR"].default_value = float(opts.get("thin_film_ior", 1.55))
    return mat


def _upgrade_glock_polymer_v5(mat: Any) -> Any:
    """Matte tactical charcoal-black VDI-30 Glock polymer: M=0.0, IOR=1.49, DiffRough=0.55, R=0.56..0.68 + palm wear."""
    nt, bsdf = _ensure_principled(mat, clear_if_direct=True)
    tc, nv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi")
    vec = tc.outputs["Object"]; nv.inputs["Scale"].default_value = 780.0; nt.links.new(vec, nv.inputs["Vector"])
    ng, npalm = _noise(nt, vec, 260.0, 6.0, 0.62), _noise(nt, vec, 10.0, 4.0, 0.52)

    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type, mx_c.clamp_factor, mx_c.clamp_result = "RGBA", True, True
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (0.006, 0.0065, 0.0075, 1.0), (0.0095, 0.010, 0.0115, 1.0)
    nt.links.new(ng, mx_c.inputs[0])
    col_ao, _ = _add_direct_ao_multiply(nt, mx_c.outputs[2], dist=0.014, ao_lo=0.40)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); bsdf.inputs["Base Color"].default_value = (0.0075, 0.008, 0.0095, 1.0)

    mx_h, bmp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    mx_h.data_type, mx_h.clamp_factor, mx_h.clamp_result, mx_h.inputs[0].default_value = "FLOAT", True, True, 0.45
    nt.links.new(ng, mx_h.inputs[2]); nt.links.new(nv.outputs["Distance"], mx_h.inputs[3])
    bev_n, _ = _add_bevel_edge_mask(nt, vec, bevel_r=0.0009)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.32, 0.00055
    nt.links.new(mx_h.outputs[0], bmp.inputs["Height"]); nt.links.new(bev_n, bmp.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    mx_r = nt.nodes.new("ShaderNodeMix"); mx_r.data_type, mx_r.clamp_factor, mx_r.clamp_result = "FLOAT", True, True
    nt.links.new(_mr(nt, npalm, 0.46, 0.78, 0.0, 0.60), mx_r.inputs[0])
    nt.links.new(_mr(nt, ng, 0.18, 0.82, 0.56, 0.68), mx_r.inputs[2]); mx_r.inputs[3].default_value = 0.42
    nt.links.new(mx_r.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    for k, v in (("IOR", 1.49), ("Specular IOR Level", 0.22), ("Diffuse Roughness", 0.55), ("Coat Weight", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    return mat


def _upgrade_glock_nylon_v5(mat: Any, rgb: tuple[float, float, float] = (0.54, 0.016, 0.012)) -> Any:
    """Binary M=0.0 molded crimson nylon trigger safety (R=0.30..0.44, direct AO, Bevel micro-bump)."""
    nt, bsdf = _ensure_principled(mat, clear_if_direct=True)
    vec = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    ns, oil = _noise(nt, vec, 280.0, 6.0, 0.55), _noise(nt, vec, 14.0, 4.0, 0.55)
    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type, mx_c.clamp_factor, mx_c.clamp_result = "RGBA", True, True
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = _rgba(rgb, 0.88), _rgba(rgb, 1.08)
    nt.links.new(ns, mx_c.inputs[0])
    col_ao, _ = _add_direct_ao_multiply(nt, mx_c.outputs[2], dist=0.010, ao_lo=0.45)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    r_sum = _math(nt, "ADD", _mr(nt, ns, 0.18, 0.82, 0.32, 0.42), _mr(nt, oil, 0.28, 0.72, -0.02, 0.02))
    nt.links.new(_mr(nt, r_sum, 0.30, 0.44, 0.30, 0.44), bsdf.inputs["Roughness"])
    bev_n, _ = _add_bevel_edge_mask(nt, vec, bevel_r=0.0006)
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.045, 0.00018
    nt.links.new(ns, bmp.inputs["Height"]); nt.links.new(bev_n, bmp.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    for k, v in (("IOR", 1.52), ("Specular IOR Level", 0.45), ("Diffuse Roughness", 0.25), ("Coat Weight", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    return mat


def upgrade_glock_v5_materials(glock_objs: Iterable[Any] | None = None) -> dict[str, str]:
    """Scan Glock materials by name and fix every non-PBR mid-metal/polymer shader to V5 studio standard."""
    import bpy  # type: ignore[import-not-found]
    mats: dict[str, Any] = {} if glock_objs is not None else {m.name: m for m in bpy.data.materials}
    if glock_objs is not None:
        stack, seen = [o for o in glock_objs if o is not None], set()
        while stack:
            ob = stack.pop()
            if id(ob) in seen: continue
            seen.add(id(ob)); stack.extend(getattr(ob, "children", ()))
            for sl in getattr(ob, "material_slots", ()):
                if sl.material is not None: mats[sl.material.name] = sl.material
    upgraded: dict[str, str] = {}
    for name, mat in mats.items():
        k = name.lower()
        if "blackhardware" in k: upgrade_metal_pbr_v5(mat, "steel", "RADIAL", "X", 0.0008, 0.10, f0_override=(0.055, 0.060, 0.070), f82_override=(0.420, 0.450, 0.490), r_range=(0.26, 0.38), aniso=0.38); upgraded[name] = "blackhardware_steel"
        elif "sliderecess" in k: upgrade_metal_pbr_v5(mat, "dlc_gunmetal", "UV_MAP", "X", 0.0006, 0.0, f0_override=(0.022, 0.025, 0.030), f82_override=(0.260, 0.280, 0.320), r_range=(0.42, 0.58), aniso=0.30); upgraded[name] = "sliderecess_dark"
        elif "triggersafety" in k: _upgrade_glock_nylon_v5(mat); upgraded[name] = "triggersafety_crimson_nylon"
        elif "satingold" in k: upgrade_metal_pbr_v5(mat, "24k_gold", "UV_MAP", "X", 0.0005, 0.0, r_range=(0.16, 0.28), aniso=0.48); upgraded[name] = "brand_satingold_24k"
        elif "slide_dlc" in k or "glockslide" in k: upgrade_metal_pbr_v5(mat, "dlc_gunmetal", "UV_MAP", "X", 0.0010, 0.14, r_range=(0.22, 0.36), aniso=0.48); upgraded[name] = "glockslide_dlc"
        elif "goldtin_spiralvalley" in k: upgrade_metal_pbr_v5(mat, "24k_gold", "RADIAL", "X", 0.0006, 0.0, f0_override=(0.140, 0.080, 0.022), f82_override=(0.480, 0.360, 0.160), r_range=(0.38, 0.52), aniso=0.52, thin_film_nm=140.0, thin_film_ior=1.55); upgraded[name] = "goldtin_spiralvalley"
        elif "goldtin" in k: upgrade_metal_pbr_v5(mat, "24k_gold", "RADIAL", "X", 0.0008, 0.06, r_range=(0.13, 0.22), aniso=0.55, thin_film_nm=140.0, thin_film_ior=1.55); upgraded[name] = "goldtin_barrel_thinfilm"
        elif "glockframe" in k or "pistol_frame" in k or ("glock" in k and ("polymer" in k or "grip" in k or "fde" in k)): _upgrade_glock_polymer_v5(mat); upgraded[name] = "glockframe_vdi30_charcoal"
        elif "brasscasing" in k: upgrade_metal_pbr_v5(mat, "brass", "RADIAL", "X", 0.0006, 0.04, r_range=(0.16, 0.28), aniso=0.50); upgraded[name] = "brasscasing"
    return upgraded


def make_camera_ray_mach_cone_mat(name: str = "Mat_V5_MachCone_Refract", ior: float = 1.03, roughness: float = 0.015) -> Any:
    """TIR-proof Camera-Ray Mach shock rim: Transparent + whisper-thin warm-white Emission(0.85), Fac<=0.085 (ZERO refraction)."""
    import bpy  # type: ignore[import-not-found]
    _ = (ior, roughness)
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, mx_sh, tr, em = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission"))
    tr.inputs["Color"].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 1.0, 1.0, 1.0), (1.0, 0.96, 0.90, 1.0), 0.85

    # Local-space scrolled TexNoise(Scale=18) shock shimmer (preserves `V5_MachScroll.Location` animation hook)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.name, mp.inputs["Scale"].default_value = "V5_MachScroll", (2.4, 1.0, 2.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns = _noise(nt, mp.outputs["Vector"], 18.0, 5.0, 0.55)

    # Gate strictly by `Is Camera Ray * (1 - Backfacing) * clamp((1 - |dot(N, I)|)^3.8 * Noise(18) * 0.08, 0.0, 0.085)`
    geom, lp, vdot = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeVectorMath"))
    vdot.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], vdot.inputs[0]); nt.links.new(geom.outputs["Incoming"], vdot.inputs[1])
    rim = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", vdot.outputs["Value"]), clamp=True), 3.8, clamp=True)
    raw = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rim, ns, clamp=True), 0.08, clamp=False)
    vis = _math(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], _math(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", vis, _mr(nt, raw, 0.0, 0.085, 0.0, 0.085), clamp=True), mx_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[1]); nt.links.new(em.outputs["Emission"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"]); return mat
