"""ak47_materials.py — V19 AgX Photoreal PBR, Sapphire X-Ray Glass & True Volumetric Gas/Plasma
for Episode #1 `ak47-mud-piston` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Exact Blender 5.3 `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
All volumetric shaders use 2-stage domain-warped 3D `Noise` (ZERO Voronoi) bound to `local_roots["hero"]`.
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

import ak47_contract as C  # noqa: E402
import ak47_mat_vfx as MV  # noqa: E402
import cc0_assets as cc0  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None)

def _new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break

def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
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
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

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
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _calibrate_socket(nt: Any, sock: Any, lo: float, hi: float, default: float) -> None:
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.remove(sock.links[0])
        nt.links.new(_map_range(nt, src, 0.0, 1.0, lo, hi), sock)
    else:
        sock.default_value = default

def _try_polyhaven_pbr(name: str, pbr_id: str, scale: float, normal_str: float, tint_rgba: RGBA, coord_obj: Any) -> tuple[Any, Any, Any] | None:
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        if maps:
            old = bpy.data.materials.get(name)
            if old is not None and old.users == 0:
                bpy.data.materials.remove(old)
            mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=normal_str, roughness_mult=1.0, tint_rgba=tint_rgba, coord_object=coord_obj)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                return mat, mat.node_tree, bsdf
    except Exception as exc:  # noqa: BLE001
        print(f"[ak47_materials] Poly Haven '{pbr_id}' offline fallback: {exc}", flush=True)
    return None


def _attach_gold_pulse(
    nt: Any, bsdf: Any, keyframes: tuple[tuple[int, float], ...],
    color: RGBA = (1.0, 0.56, 0.06, 1.0), fresnel_pow: float = 0.0,
) -> None:
    """Animate Zack D. Films diegetic warm-gold/amber highlight pulses on `Principled BSDF` emission."""
    val_node = nt.nodes.new("ShaderNodeValue")
    val_node.outputs[0].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = color
    elif "Emission" in bsdf.inputs:
        bsdf.inputs["Emission"].default_value = color
    if "Emission Strength" in bsdf.inputs:
        em_sock = val_node.outputs[0]
        if fresnel_pow > 0.0:
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.35
            em_sock = _math(nt, "MULTIPLY", em_sock, _math(nt, "POWER", lw.outputs["Facing"], v1=fresnel_pow, clamp=True), clamp=False)
        nt.links.new(em_sock, bsdf.inputs["Emission Strength"])
    for frame, strength in keyframes:
        val_node.outputs[0].default_value = float(strength)
        val_node.outputs[0].keyframe_insert("default_value", frame=int(frame))


# ── Hard-Surface, Wood, Mud & Stencil PBR Materials ──────────────────────────

def _build_receiver_steel(hero: Any, name: str = "Mat_AK47_Receiver_Steel", muddy_mag: bool = False) -> bpy.types.Material:
    """Dark Russian parkerized steel (`0.024..0.046`, Met 0.88, Rough 0.30..0.42) + cohesive wet espresso mud smears."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    vec = _obj_vec(nt, hero)
    grain = _noise(nt, vec, 260.0, detail=9.0, rough=0.68).outputs["Fac"]
    brush = _noise(nt, _obj_vec(nt, hero, (2.2, 56.0, 56.0)), 4.6, detail=6.0, rough=0.55).outputs["Fac"]
    oil = _noise(nt, _obj_vec(nt, hero, (5.5, 1.8, 16.0)), 3.2, detail=5.0, rough=0.62, dist=0.45).outputs["Fac"]
    surf = _mix(nt, "FLOAT", oil, 0.0, 1.0, a_sock=grain)
    base_col = _mix(nt, "RGBA", surf, (0.022, 0.025, 0.030, 1.0), (0.044, 0.048, 0.054, 1.0))
    base_r = _map_range(nt, _mix(nt, "FLOAT", brush, 0.0, 1.0, a_sock=oil), 0.14, 0.86, 0.30, 0.42)
    # Cohesive wet dark espresso mud smears/streaks (heavier organic streaks on magazine, subtle grime on receiver)
    streak_vec = _obj_vec(nt, hero, (1.8, 2.5, 0.62) if muddy_mag else (2.4, 2.0, 1.8))
    mud_smear = _noise(nt, streak_vec, 18.0 if muddy_mag else 30.0, detail=9.0, rough=0.70, dist=0.85 if muddy_mag else 0.45).outputs["Fac"]
    mud_grit = _noise(nt, vec, 210.0, detail=10.0, rough=0.74).outputs["Fac"]
    mud_pat = _map_range(nt, mud_smear, 0.46 if muddy_mag else 0.66, 0.68 if muddy_mag else 0.82, 0.0, 0.88 if muddy_mag else 0.42, "SMOOTHSTEP")
    mud_rgb = _mix(nt, "RGBA", mud_grit, (0.017, 0.011, 0.006, 1.0), (0.030, 0.019, 0.012, 1.0))
    steel_mud = _mix(nt, "RGBA", mud_pat, (0.030, 0.033, 0.038, 1.0), (0.025, 0.016, 0.010, 1.0), a_sock=base_col)
    if muddy_mag:
        mx_m = nt.nodes.new("ShaderNodeMix")
        mx_m.data_type = "RGBA"
        nt.links.new(mud_pat, mx_m.inputs[0]); nt.links.new(base_col, mx_m.inputs[6]); nt.links.new(mud_rgb, mx_m.inputs[7])
        steel_mud = mx_m.outputs[2]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, vec, 185.0, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.545, 0.592, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.36, 0.86, 0.06, 0.26), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.030, 0.033, 0.038, 1.0), (0.14, 0.16, 0.19, 1.0), a_sock=steel_mud), bsdf.inputs["Base Color"])
    r_mud = _mix(nt, "FLOAT", mud_pat, 0.36, 0.28, a_sock=base_r)
    nt.links.new(_mix(nt, "FLOAT", wear, 0.35, 0.22, a_sock=r_mud), bsdf.inputs["Roughness"])
    nt.links.new(_mix(nt, "FLOAT", mud_pat, 0.88, 0.04), bsdf.inputs["Metallic"])
    bump_h = _mix(nt, "FLOAT", mud_pat, 0.0, 1.0, a_sock=grain) if not muddy_mag else _mix(nt, "FLOAT", mud_pat, 0.0, 1.0, a_sock=_mix(nt, "FLOAT", _map_range(nt, mud_grit, 0.0, 1.0, 0.35, 0.85), 0.0, 1.0, a_sock=mud_smear))
    _add_bump(nt, bump_h, bsdf, 0.44 if muddy_mag else 0.18, 0.00065 if muddy_mag else 0.00024)
    coat_sock = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if coat_sock is not None:
        nt.links.new(_mix(nt, "FLOAT", mud_pat, 0.06, 0.85), coat_sock)
    _set_bsdf(bsdf, ((("Anisotropic",), 0.34), (("Coat Roughness", "Clearcoat Roughness"), 0.08 if muddy_mag else 0.14)))
    return mat


def _build_walnut_wood(hero: Any, name: str = "Mat_AK47_Walnut_Wood") -> bpy.types.Material:
    """Rich dark Russian lacquered birch wood with cohesive wet espresso mud streaks along lower crevices."""
    res = _try_polyhaven_pbr(name, C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), 5.4, 0.34, (0.44, 0.140, 0.046, 1.0), hero)
    if res is not None:
        mat, nt, bsdf = res
        _calibrate_socket(nt, bsdf.inputs["Roughness"], 0.28, 0.42, 0.34)
        _set_bsdf(bsdf, ((("Metallic",), 0.0),))
    else:
        mat, nt, bsdf, _ = _new_mat(name, principled=True)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type, w.bands_direction, w.inputs["Scale"].default_value = "BANDS", "Z", 22.0
        w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = 5.5, 6.0
        nt.links.new(_obj_vec(nt, hero, (1.1, 5.5, 5.5)), w.inputs["Vector"])
        nt.links.new(_mix(nt, "RGBA", w.outputs["Fac"], (0.11, 0.032, 0.010, 1.0), (0.24, 0.078, 0.024, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, w.outputs["Fac"], 0.15, 0.85, 0.28, 0.42), bsdf.inputs["Roughness"])
        _add_bump(nt, w.outputs["Fac"], bsdf, 0.12, 0.00035)
    # Cohesive dark wet espresso mud smears along lower handguard crevices (ZERO pebbles!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_vec(nt, hero), sep.inputs["Vector"])
    low_z = _map_range(nt, sep.outputs["Z"], -0.026, -0.011, 1.0, 0.0, "SMOOTHSTEP")
    smear_n = _noise(nt, _obj_vec(nt, hero, (1.6, 3.0, 3.0)), 22.0, detail=8.0, rough=0.70, dist=0.75).outputs["Fac"]
    mud_m = _math(nt, "MULTIPLY", low_z, _map_range(nt, smear_n, 0.44, 0.68, 0.0, 0.85, "SMOOTHSTEP"), clamp=True)
    if bsdf.inputs["Base Color"].is_linked:
        src_col = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        nt.links.new(_mix(nt, "RGBA", mud_m, (0.18, 0.06, 0.02, 1.0), (0.024, 0.015, 0.009, 1.0), a_sock=src_col), bsdf.inputs["Base Color"])
    coat_sock = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if coat_sock is not None:
        nt.links.new(_mix(nt, "FLOAT", mud_m, 0.20, 0.85), coat_sock)
    _set_bsdf(bsdf, ((("Coat Roughness", "Clearcoat Roughness"), 0.09), (("Specular IOR Level", "Specular"), 0.48)))
    return mat


def _build_wet_mud(hero: Any) -> bpy.types.Material:
    """Cohesive dark wet espresso mud sludge: Base~(0.025,0.016,0.010), Rough 0.28, Coat 0.85/0.08, strong organic 3D Noise bump."""
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Wet_Mud", principled=True)
    vec = _obj_vec(nt, hero)
    n_clump = _noise(nt, vec, 42.0, detail=9.0, rough=0.68, dist=0.62).outputs["Fac"]
    n_grit = _noise(nt, vec, 185.0, detail=10.0, rough=0.74, dist=0.22).outputs["Fac"]
    n_sand = _noise(nt, vec, 520.0, detail=12.0, rough=0.78).outputs["Fac"]

    wet_mask = _map_range(nt, n_clump, 0.26, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    soil_a = _mix(nt, "RGBA", n_grit, (0.015, 0.010, 0.006, 1.0), (0.029, 0.019, 0.012, 1.0))
    mud_col = _mix(nt, "RGBA", wet_mask, (0.025, 0.016, 0.010, 1.0), (0.016, 0.010, 0.006, 1.0), a_sock=soil_a)
    nt.links.new(mud_col, bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wet_mask, 0.30, 0.25), bsdf.inputs["Roughness"])

    # Strong organic multi-scale displaced silt/clod bump (kills smooth plastic/coffee-bean speculars!)
    h_mid = _mix(nt, "FLOAT", _map_range(nt, n_grit, 0.0, 1.0, 0.25, 0.75), 0.0, 1.0, a_sock=n_clump)
    h_all = _mix(nt, "FLOAT", _map_range(nt, n_sand, 0.0, 1.0, 0.20, 0.55), 0.0, 1.0, a_sock=h_mid)
    _add_bump(nt, h_all, bsdf, 0.68, 0.00115)

    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.52), (("Coat IOR",), 1.333)))
    coat_sock = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    coat_r_sock = bsdf.inputs.get("Coat Roughness") or bsdf.inputs.get("Clearcoat Roughness")
    if coat_sock is not None:
        nt.links.new(_mix(nt, "FLOAT", wet_mask, 0.80, 0.88), coat_sock)
    if coat_r_sock is not None:
        nt.links.new(_mix(nt, "FLOAT", wet_mask, 0.10, 0.07), coat_r_sock)
    return mat


def _build_machined_metal(
    name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float,
    coat: float, coat_r: float, brush: VEC3, bump_s: float,
    pulse_keys: tuple[tuple[int, float], ...] | None = None, pulse_col: RGBA = (1.0, 0.48, 0.04, 1.0), fresnel_pow: float = 0.0,
    spec_tint: RGBA | None = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.6, detail=7.0, rough=0.58).outputs["Fac"]
    specs: list[tuple[tuple[str, ...], Any]] = [(("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)]
    if spec_tint is not None: specs.append((("Specular Tint",), spec_tint))
    _set_bsdf(bsdf, tuple(specs))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00012)
    if pulse_keys:
        _attach_gold_pulse(nt, bsdf, pulse_keys, color=pulse_col, fresnel_pow=fresnel_pow)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.98, 1.0)), (("Metallic",), 0.10), (("Roughness",), 0.26), (("Emission Color", "Emission"), (0.94, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.42)))
    _add_bump(nt, n, bsdf, 0.02, 0.00005)
    return mat

def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build dark parkerized Russian steel, CNC cutaways, muddy magazine/wood, dark wet espresso mud & internals."""
    hero = _pick_hero_root(local_roots)
    recv_cut = MV.apply_cnc_cutaway(
        _build_receiver_steel(hero, "Mat_AK47_Receiver_Cutaway"), hero,
        boxes=((-0.188, 0.064, -0.040, -0.003, -0.0075, 0.042), (-0.144, -0.056, -0.040, -0.003, -0.036, -0.007)),
        edge_w=0.0012, rim_rgba=(0.11, 0.12, 0.14, 1.0), rim_metal=0.90,
    )
    dust_cut = MV.apply_cnc_cutaway(
        _build_receiver_steel(hero, "Mat_AK47_DustCover_Cutaway"), hero,
        boxes=((-0.194, 0.044, -0.035, 0.002, 0.002, 0.042),),
        edge_w=0.0011, rim_rgba=(0.09, 0.10, 0.12, 1.0), rim_metal=0.90,
    )
    barrel_cut = MV.apply_cnc_cutaway(
        _build_receiver_steel(hero, "Mat_AK47_Barrel_Cutaway"), hero,
        boxes=((0.214, 0.258, -0.025, 0.025, -0.022, 0.048), (0.258, 0.278, -0.025, 0.001, -0.012, 0.044)),
        edge_w=0.0010, rim_rgba=(0.09, 0.10, 0.12, 1.0), rim_metal=0.90,
    )
    mats = {
        "receiver_steel": _build_receiver_steel(hero),
        "magazine_steel": _build_receiver_steel(hero, "Mat_AK47_Magazine_Muddy", muddy_mag=True),
        "receiver_cutaway": recv_cut,
        "dust_cover_cutaway": dust_cut,
        "barrel_cutaway": barrel_cut,
        "bolt_carrier_steel": _build_machined_metal(
            "Mat_AK47_BoltCarrier_Steel", (0.048, 0.053, 0.060, 1.0), 0.90, 0.28, 0.38, 0.45, 0.08, 0.18, (10.0, 220.0, 220.0), 0.04,
        ),
        "walnut_wood": _build_walnut_wood(hero),
        "trigger_hammer_steel": _build_machined_metal(
            "Mat_AK47_Trigger_Hammer", (0.16, 0.18, 0.21, 1.0), 0.94, 0.20, 0.30, 0.36, 0.14, 0.12, (16.0, 180.0, 180.0), 0.035,
            pulse_keys=((1, 0.0), (14, 0.0), (26, 0.92), (34, 0.68), (52, 0.0), (C.TOTAL_FRAMES, 0.0)),
            pulse_col=(1.0, 0.46, 0.03, 1.0),
        ),
        "gas_block_steel": _build_machined_metal("Mat_AK47_GasBlock_Steel", (0.021, 0.024, 0.028, 1.0), 0.84, 0.50, 0.56, 0.28, 0.0, 0.24, (14.0, 190.0, 190.0), 0.06, spec_tint=(0.18, 0.20, 0.22, 1.0)),
        "bore_rifled": _build_machined_metal("Mat_AK47_Bore_Rifled", (0.015, 0.017, 0.021, 1.0), 0.80, 0.46, 0.54, 0.34, 0.0, 0.24, (24.0, 240.0, 240.0), 0.06, spec_tint=(0.18, 0.20, 0.22, 1.0)),
        "cut_edge_steel": _build_machined_metal("Mat_AK47_Cut_Edge", (0.023, 0.026, 0.030, 1.0), 0.84, 0.50, 0.56, 0.28, 0.0, 0.22, (18.0, 220.0, 220.0), 0.045, spec_tint=(0.18, 0.20, 0.22, 1.0)),
        "piston_chrome": _build_machined_metal("Mat_AK47_Piston_Chrome", (0.60, 0.63, 0.68, 1.0), 0.96, 0.16, 0.23, 0.54, 0.16, 0.08, (10.0, 260.0, 260.0), 0.035),
        "bolt_chrome": _build_machined_metal("Mat_AK47_Bolt_Chrome", (0.58, 0.61, 0.66, 1.0), 0.96, 0.16, 0.24, 0.50, 0.16, 0.08, (12.0, 240.0, 240.0), 0.035),
        "rail_steel": _build_machined_metal(
            "Mat_AK47_Oversized_Rail", (0.065, 0.072, 0.084, 1.0), 0.94, 0.22, 0.32, 0.48, 0.10, 0.14, (8.0, 240.0, 240.0), 0.035,
            pulse_keys=((1, 0.0), (488, 0.0), (532, 0.42), (620, 0.30), (690, 0.0), (C.TOTAL_FRAMES, 0.0)),
            pulse_col=(1.0, 0.46, 0.04, 1.0), fresnel_pow=2.4,
        ),
        "brass_casing": _build_machined_metal(
            "Mat_AK47_Brass_Casing", (0.88, 0.64, 0.16, 1.0), 0.98, 0.12, 0.18, 0.22, 0.32, 0.06, (420.0, 18.0, 18.0), 0.018,
            pulse_keys=((1, 0.0), (470, 0.0), (520, 0.42), (595, 0.0), (C.TOTAL_FRAMES, 0.0)),
        ),
        "copper_bullet": _build_machined_metal("Mat_AK47_Copper_Bullet", (0.84, 0.36, 0.12, 1.0), 0.98, 0.14, 0.20, 0.28, 0.26, 0.06, (14.0, 220.0, 220.0), 0.020),
        "wet_mud": _build_wet_mud(hero),
        "spring_steel": _build_machined_metal(
            "Mat_AK47_Spring_Steel", (0.38, 0.42, 0.48, 1.0), 0.95, 0.18, 0.26, 0.36, 0.14, 0.10, (16.0, 200.0, 200.0), 0.035,
            pulse_keys=((1, 0.0), (745, 0.0), (785, 0.72), (860, 0.45), (900, 0.0), (C.TOTAL_FRAMES, 0.0)),
        ),
        "brand_white": _build_brand_white(hero),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
