"""mat_surfaces.py — V8 Photoreal Metal, Checkered Grip, Etch & Ballistic PBR for `how-silencer-works`.

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]` FLOAT, `[6]/[7]` RGBA),
local-space `TexCoord.Object` bound to `local_roots["hero"]`, and Poly Haven 2K `metal_plate` PBR.
"""
from __future__ import annotations

import math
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
import silencer_contract as C  # noqa: E402


# ── Shared Blender 5.3 Safe Shader-Node Helpers (reused by `mat_optics.py`) ──

def pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None)


def new_shader_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def new_principled_mat(name: str) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat, nt, out = new_shader_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, names: tuple[str, ...], value: Any) -> None:
    for nm in names:
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = value
            return


def make_texcoord(nt: Any, local_root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    return tc


def make_mapping(
    nt: Any, vec_sock: Any,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = scale, rot
    nt.links.new(vec_sock, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def make_noise(
    nt: Any, vec_sock: Any, scale: float,
    detail: float = 5.0, roughness: float = 0.55, distortion: float = 0.0,
) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(roughness), float(distortion)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def make_math(
    nt: Any, op: str, s0: Any = None, s1: Any = None,
    v0: float | None = None, v1: float | None = None, use_clamp: bool = False,
) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, use_clamp
    if s0 is not None:
        nt.links.new(s0, m.inputs[0])
    elif v0 is not None:
        m.inputs[0].default_value = float(v0)
    if s1 is not None:
        nt.links.new(s1, m.inputs[1])
    elif v1 is not None:
        m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]


def make_map_range(
    nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float,
    interp: str = "LINEAR", clamp: bool = True,
) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_float(nt: Any, fac: float = 0.5, a: float = 0.0, b: float = 1.0) -> tuple[Any, Any, Any, Any, Any]:
    """Blender 5.3 safe FLOAT `ShaderNodeMix` (`inputs[0], [2], [3] -> outputs[0]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs[0].default_value, mx.inputs[2].default_value, mx.inputs[3].default_value = float(fac), float(a), float(b)
    return mx, mx.inputs[0], mx.inputs[2], mx.inputs[3], mx.outputs[0]


def mix_rgba(
    nt: Any, fac: float = 0.5,
    a: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0),
    b: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    blend: str = "MIX",
) -> tuple[Any, Any, Any, Any, Any]:
    """Blender 5.3 safe RGBA `ShaderNodeMix` (`inputs[0], [6], [7] -> outputs[2]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", blend
    mx.inputs[0].default_value, mx.inputs[6].default_value, mx.inputs[7].default_value = float(fac), a, b
    return mx, mx.inputs[0], mx.inputs[6], mx.inputs[7], mx.outputs[2]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, invert: bool = False) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.invert = invert
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp


def wrap_shadow_bypass(nt: Any, shader_sock: Any, out_node: Any) -> Any:
    """Route `LightPath.Is Shadow Ray` to pure white `Transparent BSDF`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mix


# ── Surface Materials (11 Required Keys) ─────────────────────────────────────

def _calibrate_socket(nt: Any, sock: Any, lo: float, hi: float, default: float) -> None:
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.remove(sock.links[0])
        nt.links.new(make_map_range(nt, src, 0.0, 1.0, lo, hi), sock)
    else:
        sock.default_value = default


def _build_gunmetal(hero_root: Any) -> bpy.types.Material:
    """Dark anodized gunmetal steel via Poly Haven 2K `metal_plate` PBR (+ offline procedural fallback)."""
    pbr_id = C.ASSET_IDS.get("pbr_metal", "metal_plate")
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        if maps:
            mat = cc0.build_pbr_material(
                name="Mat_Silencer_Gunmetal", maps=maps, scale=8.5,
                box_projection=True, box_blend=0.25, normal_strength=0.35,
                roughness_mult=0.58, tint_rgba=(0.17, 0.185, 0.21, 1.0), coord_object=hero_root,
            )
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                _calibrate_socket(nt, bsdf.inputs["Roughness"], 0.20, 0.32, 0.26)
                _calibrate_socket(nt, bsdf.inputs["Metallic"], 0.84, 0.92, 0.88)
                set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.15)
                set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
                set_bsdf(bsdf, ("Anisotropic",), 0.25)
            return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[mat_surfaces] Poly Haven '{pbr_id}' offline fallback: {exc}", flush=True)

    mat, nt, bsdf, _ = new_principled_mat("Mat_Silencer_Gunmetal")
    fine = make_noise(nt, make_texcoord(nt, hero_root).outputs["Object"], 340.0, detail=8.0, roughness=0.60).outputs["Fac"]
    _, fac_c, _, _, col_out = mix_rgba(nt, a=(0.060, 0.066, 0.078, 1.0), b=(0.105, 0.115, 0.132, 1.0))
    nt.links.new(fine, fac_c)
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    nt.links.new(make_map_range(nt, fine, 0.2, 0.8, 0.22, 0.30), bsdf.inputs["Roughness"])
    add_bump(nt, fine, bsdf, strength=0.06, distance=0.00025)
    for names, val in ((("Metallic",), 0.88), (("Coat Weight", "Clearcoat"), 0.15), (("Coat Roughness", "Clearcoat Roughness"), 0.16), (("Anisotropic",), 0.25)):
        set_bsdf(bsdf, names, val)
    return mat


def _make_wave_band(nt: Any, vec_sock: Any, angle_deg: float, scale: float) -> Any:
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "X", "TRI"
    w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = float(scale), 0.0
    nt.links.new(make_mapping(nt, vec_sock, rot=(0.0, math.radians(angle_deg), 0.0)), w.inputs["Vector"])
    return w.outputs["Fac"]


def _build_polymer_grip(hero_root: Any) -> bpy.types.Material:
    """Warm-anodized dark satin gunmetal frame (golden-silver AO bevels) + strict diamond-checkered grip."""
    mat, nt, bsdf, _ = new_principled_mat("Mat_Silencer_Polymer_Grip")
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec, sep.inputs["Vector"])
    # Strict grip mask: Z < -0.050 AND X < -0.138 (upper frame & trigger guard stay 100% smooth satin gunmetal)
    z_grip = make_map_range(nt, sep.outputs["Z"], -0.055, -0.050, 1.0, 0.0, interp="SMOOTHSTEP")
    x_grip = make_map_range(nt, sep.outputs["X"], -0.152, -0.138, 1.0, 0.0, interp="SMOOTHSTEP")
    grip_mask = make_math(nt, "MULTIPLY", s0=z_grip, s1=x_grip, use_clamp=True)
    frame_mask = make_math(nt, "SUBTRACT", v0=1.0, s1=grip_mask, use_clamp=True)

    ns = make_noise(nt, obj_vec, 550.0, detail=9.0, roughness=0.62).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = "SMOOTH_F1", 1100.0, 0.35
    nt.links.new(obj_vec, vor.inputs["Vector"])
    _, _, pa_in, pb_in, pebble = mix_float(nt, fac=0.52)
    nt.links.new(ns, pa_in); nt.links.new(vor.outputs["Distance"], pb_in)

    dia_raw = make_math(nt, "MINIMUM", s0=_make_wave_band(nt, obj_vec, 45.0, 150.0), s1=_make_wave_band(nt, obj_vec, -45.0, 150.0), use_clamp=True)
    diamond = make_map_range(nt, dia_raw, 0.08, 0.90, 0.0, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, True, 0.010
    ao_crev = make_map_range(nt, ao.outputs["AO"], 0.22, 0.94, 0.28, 1.12, interp="SMOOTHSTEP")
    bevel_fac = make_math(nt, "MULTIPLY", s0=frame_mask, s1=make_map_range(nt, ao.outputs["AO"], 0.90, 0.995, 0.0, 0.36, interp="SMOOTHSTEP"), use_clamp=True)

    _, f_base, _, _, base_col = mix_rgba(nt, a=(0.015, 0.016, 0.019, 1.0), b=(0.032, 0.034, 0.040, 1.0))
    nt.links.new(ns, f_base)
    _, _, ao_a, ao_b, col_ao = mix_rgba(nt, fac=1.0, blend="MULTIPLY")
    nt.links.new(base_col, ao_a); nt.links.new(ao_crev, ao_b)
    _, f_bev, bev_a, _, col_final = mix_rgba(nt, b=(0.11, 0.115, 0.125, 1.0))
    nt.links.new(bevel_fac, f_bev); nt.links.new(col_ao, bev_a); nt.links.new(col_final, bsdf.inputs["Base Color"])

    _, f_r, ra_in, rb_in, rough_out = mix_float(nt)
    nt.links.new(grip_mask, f_r); nt.links.new(rough_out, bsdf.inputs["Roughness"])
    nt.links.new(make_map_range(nt, pebble, 0.15, 0.85, 0.24, 0.32), ra_in)
    nt.links.new(make_map_range(nt, diamond, 0.0, 1.0, 0.50, 0.30), rb_in)

    _, f_met, _, _, met_out = mix_float(nt, a=0.84, b=0.42)
    nt.links.new(grip_mask, f_met); nt.links.new(met_out, bsdf.inputs["Metallic"])

    bp_base = nt.nodes.new("ShaderNodeBump")
    bp_base.inputs["Distance"].default_value = 0.00020
    _, f_bs, _, _, base_bstr = mix_float(nt, a=0.03, b=0.14)
    nt.links.new(grip_mask, f_bs); nt.links.new(base_bstr, bp_base.inputs["Strength"]); nt.links.new(pebble, bp_base.inputs["Height"])
    bp_grip = nt.nodes.new("ShaderNodeBump")
    bp_grip.inputs["Distance"].default_value = 0.00045
    nt.links.new(make_math(nt, "MULTIPLY", s0=grip_mask, v1=0.38, use_clamp=True), bp_grip.inputs["Strength"])
    nt.links.new(diamond, bp_grip.inputs["Height"])
    nt.links.new(bp_base.outputs["Normal"], bp_grip.inputs["Normal"]); nt.links.new(bp_grip.outputs["Normal"], bsdf.inputs["Normal"])

    for names, val in ((("Anisotropic",), 0.25), (("Specular IOR Level",), 0.50), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.16)):
        set_bsdf(bsdf, names, val)
    return mat


def _build_frosted_glass_etch(hero_root: Any) -> bpy.types.Material:
    """Subtle 38% translucent sandblasted pale silver-blue laser etching (backfacing-damped + shadow bypass)."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Frosted_Glass_Etch")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    frost = make_noise(nt, make_texcoord(nt, hero_root).outputs["Object"], 1200.0, detail=6.0, roughness=0.65).outputs["Fac"]
    for names, val in (
        (("Base Color",), (0.88, 0.93, 1.0, 1.0)), (("Roughness",), 0.42), (("Specular IOR Level", "Specular"), 0.50),
        (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.28),
        (("Emission Color", "Emission"), (0.88, 0.93, 1.0, 1.0)), (("Emission Strength",), 0.05),
    ):
        set_bsdf(bsdf, names, val)
    add_bump(nt, frost, bsdf, strength=0.05, distance=0.00008)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_fac = make_math(nt, "MULTIPLY", s0=make_math(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], use_clamp=True), v1=0.38, use_clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(front_fac, mix_sh.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    wrap_shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat


def _build_machined_metal(
    name: str, hero_root: Any, base_rgba: tuple[float, float, float, float],
    metallic: float, rough_lo: float, rough_hi: float, aniso: float = 0.0,
    coat: float = 0.10, coat_rough: float = 0.12,
    brush_scale: tuple[float, float, float] = (10.0, 220.0, 220.0),
    noise_scale: float = 3.5, bump_str: float = 0.05, bump_dist: float = 0.00015, emission_str: float = 0.0,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = new_principled_mat(name)
    grain = make_noise(nt, make_mapping(nt, make_texcoord(nt, hero_root).outputs["Object"], scale=brush_scale), noise_scale, detail=7.0, roughness=0.55).outputs["Fac"]
    set_bsdf(bsdf, ("Base Color",), base_rgba)
    set_bsdf(bsdf, ("Metallic",), metallic)
    nt.links.new(make_map_range(nt, grain, 0.2, 0.8, rough_lo, rough_hi), bsdf.inputs["Roughness"])
    if aniso > 0.0:
        set_bsdf(bsdf, ("Anisotropic",), aniso)
    if coat > 0.0:
        set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), coat)
        set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_rough)
    if emission_str > 0.0:
        set_bsdf(bsdf, ("Emission Color", "Emission"), base_rgba)
        set_bsdf(bsdf, ("Emission Strength",), emission_str)
    if bump_str > 0.0:
        add_bump(nt, grain, bsdf, strength=bump_str, distance=bump_dist)
    return mat


def build_surface_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all 11 hard-surface metal, checkered grip, frosted etch & ballistic Cycles materials."""
    hero = pick_hero_root(local_roots)
    specs: dict[str, tuple[Any, ...]] = {
        "barrel_steel": ("Mat_Silencer_Barrel_Steel", (0.12, 0.13, 0.15, 1.0), 0.96, 0.15, 0.20, 0.45, 0.12, 0.12, (8.0, 220.0, 220.0), 3.5, 0.05, 0.00015, 0.0),
        "engraving_ink": ("Mat_Silencer_Engraving_Ink", (0.86, 0.90, 0.96, 1.0), 0.25, 0.34, 0.36, 0.0, 0.0, 0.12, (1.0, 1.0, 1.0), 850.0, 0.03, 0.00008, 0.14),
        "titanium_baffle": ("Mat_Silencer_Titanium_Baffle", (0.36, 0.38, 0.42, 1.0), 0.96, 0.18, 0.24, 0.55, 0.12, 0.14, (14.0, 320.0, 320.0), 4.0, 0.07, 0.00018, 0.0),
        "titanium_collar": ("Mat_Silencer_Titanium_Collar", (0.045, 0.048, 0.055, 1.0), 0.92, 0.24, 0.32, 0.25, 0.12, 0.18, (1.0, 1.0, 1.0), 680.0, 0.08, 0.0002, 0.0),
        "brass_casing": ("Mat_Silencer_Brass_Casing", (0.98, 0.78, 0.28, 1.0), 1.0, 0.040, 0.050, 0.10, 0.85, 0.018, (900.0, 14.0, 14.0), 2.8, 0.015, 0.00005, 0.0),
        "silver_primer": ("Mat_Silencer_Silver_Primer", (0.78, 0.80, 0.82, 1.0), 1.0, 0.155, 0.205, 0.35, 0.10, 0.08, (1.0, 1.0, 1.0), 420.0, 0.035, 0.0001, 0.0),
        "copper_bullet": ("Mat_Silencer_Copper_Bullet", (0.94, 0.44, 0.22, 1.0), 1.0, 0.058, 0.072, 0.14, 0.55, 0.025, (16.0, 240.0, 240.0), 3.2, 0.010, 0.00005, 0.0),
        "lead_subsonic": ("Mat_Silencer_Lead_Subsonic", (0.28, 0.22, 0.19, 1.0), 0.92, 0.20, 0.26, 0.25, 0.08, 0.16, (1.0, 1.0, 1.0), 380.0, 0.06, 0.00018, 0.0),
    }
    ammo_keys = {"brass_casing", "silver_primer", "copper_bullet", "lead_subsonic"}
    mats: dict[str, bpy.types.Material] = {"gunmetal": _build_gunmetal(hero), "polymer_grip": _build_polymer_grip(hero), "frosted_glass_etch": _build_frosted_glass_etch(hero)}
    for key, s in specs.items():
        mats[key] = _build_machined_metal(s[0], None if key in ammo_keys else hero, *s[1:])
    return mats
