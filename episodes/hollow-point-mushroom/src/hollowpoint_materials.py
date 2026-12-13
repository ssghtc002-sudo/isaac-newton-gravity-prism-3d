"""hollowpoint_materials.py — V19 AgX Photoreal Bullet, Brass, Wet Asphalt & Tactical Warehouse Shaders (<= 240 lines).

Uses real cached 2K Poly Haven PBR maps (`asphalt_pit_lane`, `concrete_floor_worn_001`, `metal_plate`)
and delegates X-ray torso & organic AgX action VFX shaders to `hollowpoint_mat_vfx.py`.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import hollowpoint_mat_vfx as MV  # noqa: E402
import hp_r14_polish as PL  # noqa: E402


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def _build_copper_jacket(hero: Any) -> bpy.types.Material:
    """Burnished 9mm JHP copper jacket: micro lathe bands + `Pointiness` bright sheared-petal edges."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Copper_Jacket", principled=True)
    vec = MV.obj_vec(nt, hero)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 145.0, 0.35
    wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 4.0, 2.0
    nt.links.new(vec, wave.inputs["Vector"])
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (280.0, 22.0, 22.0)), 1.6, detail=7.0, rough=0.58).outputs["Fac"]
    lathe = MV.mix_n(nt, "FLOAT", MV.noise(nt, vec, 95.0, detail=5.0).outputs["Fac"], 0.0, 1.0, a_sock=wave.outputs["Fac"], b_sock=grain)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_n = MV.noise(nt, vec, 210.0, detail=6.0, rough=0.60).outputs["Fac"]
    shear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.514, 0.572, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, edge_n, 0.25, 0.85, 0.48, 1.0), clamp=True)
    base_col = MV.mix_n(nt, "RGBA", lathe, (0.88, 0.42, 0.16, 1.0), (0.96, 0.50, 0.21, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", shear, (0.92, 0.46, 0.19, 1.0), (1.0, 0.74, 0.42, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", shear, 0.15, 0.08, a_sock=MV.map_range(nt, lathe, 0.18, 0.82, 0.11, 0.17)), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    MV.add_bump(nt, lathe, bsdf, 0.045, 0.00008)
    return mat


def _build_lead_core(hero: Any) -> bpy.types.Material:
    """Dark hammered cast metallic lead (`linear (0.09,0.095,0.105)`, Metallic 0.88, Rough 0.36-0.44, Coat 0.0, dimple bump 0.0008m)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Lead_Core", principled=True)
    # Use the lead core's OWN local object space so hammered dimples never slide during bullet flight!
    vec = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    hammer = MV.domain_warped_noise(nt, vec, 260.0, 0.0018, 520.0, detail=9.0, rough=0.72, dist=1.25)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 420.0
    nt.links.new(vec, vor.inputs["Vector"])
    fine = MV.noise(nt, vec, 1150.0, detail=7.0, rough=0.68).outputs["Fac"]
    height = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", hammer, v1=0.48), MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], v1=0.36), MV.math_n(nt, "MULTIPLY", fine, v1=0.16)), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", height, (0.055, 0.058, 0.064, 1.0), (0.092, 0.097, 0.107, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, height, 0.16, 0.84, 0.36, 0.44), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.88), (("Anisotropic",), 0.22),
        (("Specular IOR Level",), 0.25), (("Specular Tint",), (0.25, 0.26, 0.28, 1.0)),
        (("Coat Weight", "Clearcoat"), 0.0), (("Coat Roughness", "Clearcoat Roughness"), 0.0),
    ))
    MV.add_bump(nt, height, bsdf, 0.90, 0.0008)
    return mat


def _build_brass_casing(hero: Any) -> bpy.types.Material:
    """Gleaming 9mm Luger brass casing ejecting hot from the Glock slide."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Brass_Casing", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (420.0, 18.0, 18.0)), 2.8, detail=7.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.98, 0.76, 0.24, 1.0)), (("Metallic",), 0.99), (("Anisotropic",), 0.24), (("Coat Weight", "Clearcoat"), 0.55), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.80, 0.08, 0.13), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.018, 0.00006)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp laser-etched titanium-white marking for `GOYAL S MO 9MM` on Glock slide & warehouse wall."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Brand_White", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, hero), 700.0, detail=5.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.96, 0.98, 1.0, 1.0)), (("Metallic",), 0.18), (("Roughness",), 0.24), (("Emission Color", "Emission"), (0.96, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.85)))
    MV.add_bump(nt, n, bsdf, 0.022, 0.00004)
    return mat


def _build_glock_gunmetal(hero: Any) -> bpy.types.Material:
    """Dark parkerized nDLC gunmetal steel for Glock 19 slide & barrel (ZERO beige-taupe!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Glock_Gunmetal", principled=True)
    vec = MV.obj_vec(nt, hero)
    bead = MV.noise(nt, vec, 420.0, detail=8.0, rough=0.64).outputs["Fac"]
    brush = MV.noise(nt, MV.obj_vec(nt, hero, (12.0, 180.0, 180.0)), 2.4, detail=6.0, rough=0.58).outputs["Fac"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge = MV.map_range(nt, geom.outputs["Pointiness"], 0.515, 0.575, 0.0, 1.0, "SMOOTHSTEP")
    base = MV.mix_n(nt, "RGBA", bead, (0.018, 0.021, 0.026, 1.0), (0.026, 0.029, 0.035, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", edge, (0.022, 0.025, 0.030, 1.0), (0.050, 0.058, 0.068, 1.0), a_sock=base), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, brush, 0.20, 0.80, 0.30, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.44), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", brush, 0.0, 1.0, a_sock=bead, b_sock=brush), bsdf, 0.09, 0.00018)
    return mat


def _build_glock_polymer(hero: Any) -> bpy.types.Material:
    """True matte charcoal-black VDI-30 pebbled polymer frame & stippled grip (`linear (0.010,0.010,0.012)`, Rough 0.62, Spec 0.18)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Glock_Polymer", principled=True)
    vec = MV.obj_vec(nt, hero)
    pebble = MV.noise(nt, vec, 600.0, detail=8.0, rough=0.68).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = 1100.0
    nt.links.new(vec, vor.inputs["Vector"])
    tex = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", pebble, v1=0.55), MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], v1=0.45), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", tex, (0.008, 0.008, 0.010, 1.0), (0.012, 0.012, 0.014, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, tex, 0.18, 0.82, 0.58, 0.66), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.18),
        (("Specular Tint",), (0.18, 0.18, 0.22, 1.0)), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    MV.add_bump(nt, tex, bsdf, 0.42, 0.00055)
    return mat


def _build_pbr_or_fallback(
    name: str, asset_id: str, coord_obj: Any, scale: float, tint_rgba: tuple[float, float, float, float],
    rough_mult: float, coat: float = 0.0, metallic: float = 0.0, fallback_rgba: tuple[float, float, float, float] = (0.06, 0.07, 0.08, 1.0),
    force_rough: float | None = None, force_spec: float | None = None,
) -> bpy.types.Material:
    """Load real 2K Poly Haven PBR maps from cache (with optional matte override to kill backdrop light glare)."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0_assets.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=0.90, roughness_mult=rough_mult, tint_rgba=tint_rgba, coord_object=coord_obj,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if coat > 0.0:
                MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.09)))
            if metallic > 0.0 and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = metallic
            if force_rough is not None:
                for lk in list(bsdf.inputs["Roughness"].links):
                    mat.node_tree.links.remove(lk)
                bsdf.inputs["Roughness"].default_value = float(force_rough)
            if force_spec is not None and "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = float(force_spec)
        return mat
    except Exception:
        mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
        n = MV.noise(nt, MV.obj_vec(nt, coord_obj), 8.0 * scale, detail=7.0, rough=0.62).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", n, fallback_rgba, (fallback_rgba[0] * 1.4, fallback_rgba[1] * 1.4, fallback_rgba[2] * 1.4, 1.0)), bsdf.inputs["Base Color"])
        r_val = float(force_rough) if force_rough is not None else 0.36 * rough_mult
        sp_val = float(force_spec) if force_spec is not None else 0.35
        MV.set_bsdf(bsdf, ((("Metallic",), metallic), (("Roughness",), r_val), (("Specular IOR Level",), sp_val), (("Coat Weight", "Clearcoat"), coat)))
        MV.add_bump(nt, n, bsdf, 0.14, 0.002)
        return mat


def _build_emissive_lamp(name: str, rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (*rgb, 1.0)), (("Roughness",), 0.18), (("Emission Color", "Emission"), (*rgb, 1.0)), (("Emission Strength",), strength)))
    return mat


def _build_warehouse_steel(coord_obj: Any, name: str = "Mat_HP_Warehouse_Steel", matte_backdrop: bool = False) -> bpy.types.Material:
    """Brushed architectural gunmetal steel for range I-beams & dark slate corrugated bay doors (ZERO pitch-black void)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    brush = MV.noise(nt, MV.obj_vec(nt, coord_obj, (1.5, 45.0, 45.0)), 3.2, detail=7.0, rough=0.60).outputs["Fac"]
    macro = MV.noise(nt, MV.obj_vec(nt, coord_obj), 2.2, detail=4.0, rough=0.50).outputs["Fac"]
    tone = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", brush, v1=0.65), MV.math_n(nt, "MULTIPLY", macro, v1=0.35), clamp=True)
    if matte_backdrop:
        nt.links.new(MV.mix_n(nt, "RGBA", tone, (0.042, 0.052, 0.068, 1.0), (0.072, 0.086, 0.108, 1.0)), bsdf.inputs["Base Color"])
        MV.set_bsdf(bsdf, ((("Metallic",), 0.36), (("Roughness",), 0.66), (("Specular IOR Level",), 0.22), (("Coat Weight", "Clearcoat"), 0.0)))
    else:
        nt.links.new(MV.mix_n(nt, "RGBA", tone, (0.038, 0.048, 0.064, 1.0), (0.072, 0.088, 0.112, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.map_range(nt, tone, 0.20, 0.80, 0.40, 0.56), bsdf.inputs["Roughness"])
        MV.set_bsdf(bsdf, ((("Metallic",), 0.72), (("Specular IOR Level",), 0.28), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, brush, bsdf, 0.065, 0.0005)
    return mat


def _build_muzzle_flash_mat(hero: Any) -> bpy.types.Material:
    """Saturated AgX fiery molten amber-gold muzzle blast (1.0,0.24,0.004 -> 1.0,0.52,0.018, soot_cut ~0.42)."""
    mat, nt, out = MV.new_mat("Mat_HP_Muzzle_Flash")
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.label, val.outputs[0].default_value = "MuzzleStrength", "MuzzleStrength", 0.0
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, hero), 44.0, 0.024, 112.0, detail=8.0, rough=0.70, dist=1.85)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
    heat = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.22, 0.86, 0.05, 1.0, "SMOOTHSTEP"), clamp=True)
    c_fire = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.42, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), (1.0, 0.52, 0.018, 1.0))
    c_fin = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.18, 0.46, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.004, 0.001, 1.0), (1.0, 0.24, 0.004, 1.0), b_sock=c_fire)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_fin, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], MV.map_range(nt, heat, 0.20, 0.92, 0.02, 1.15, "SMOOTHSTEP")), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    vis = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, val.outputs[0], 0.0, 0.45, 0.0, 0.94, "SMOOTHSTEP"), MV.map_range(nt, heat, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_mach_wake_mat(hero: Any) -> bpy.types.Material:
    """Delicate translucent Schlieren Mach air-wake: pure Transparent/Emission, narrow Fresnel^4.5 & longitudinal fade."""
    mat, nt, out = MV.new_mat("Mat_HP_Mach_Wake")
    tc_loc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_loc.outputs["Object"], sep.inputs["Vector"])
    # Local cone spans x in [+0.010 (nose) .. -0.095 (tail)]: smooth 0 -> 1 -> 0 longitudinal fade
    fade_nose = MV.map_range(nt, sep.outputs["X"], 0.009, -0.006, 0.0, 1.0, "SMOOTHSTEP")
    fade_tail = MV.map_range(nt, sep.outputs["X"], -0.020, -0.092, 1.0, 0.0, "SMOOTHSTEP")
    lon_fade = MV.math_n(nt, "MULTIPLY", fade_nose, fade_tail, clamp=True)
    wav = nt.nodes.new("ShaderNodeTexWave")
    wav.wave_type, wav.bands_direction = "BANDS", "X"
    wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value = 48.0, 1.1
    nt.links.new(tc_loc.outputs["Object"], wav.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.50
    fres = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=4.5, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.85, 0.90, 1.0, 1.0), 1.2
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    shimmer = MV.map_range(nt, wav.outputs["Fac"], 0.15, 0.85, 0.55, 1.0, "SMOOTHSTEP")
    vis = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", fres, lon_fade, clamp=True), MV.math_n(nt, "MULTIPLY", shimmer, v1=0.19), clamp=True)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _patch_beat4_floor_glare(mat: bpy.types.Material, env_root: Any) -> None:
    """Keep f<=790 wet asphalt bit-for-bit locked; fade Beat-4 (f>=815) to matte concrete/asphalt (Rough 0.46-0.58, Coat 0.0, Spec 0.16)."""
    import studio_animation as SA
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    v_b4 = nt.nodes.new("ShaderNodeValue"); v_b4.name = v_b4.label = "Beat4MatMix"; v_b4.outputs[0].default_value = 0.0
    for f, v in ((1, 0.0), (790, 0.0), (815, 1.0), (C.TOTAL_FRAMES, 1.0)):
        v_b4.outputs[0].default_value = v; v_b4.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="LINEAR")
    # Raise Beat-4 floor roughness strictly into [0.46, 0.58] using real PBR map (or local grime noise)
    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        orig_r = r_inp.links[0].from_socket; nt.links.remove(r_inp.links[0])
        b4_r = MV.map_range(nt, orig_r, 0.08, 0.55, 0.46, 0.58, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "FLOAT", v_b4.outputs[0], 0.0, 1.0, a_sock=orig_r, b_sock=b4_r), r_inp)
    else:
        orig_rv = float(r_inp.default_value)
        n_r = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 3.5, detail=6.0, rough=0.65).outputs["Fac"], 0.2, 0.8, 0.46, 0.58)
        nt.links.new(MV.mix_n(nt, "FLOAT", v_b4.outputs[0], orig_rv, 0.52, b_sock=n_r), r_inp)
    # Kill mirror clearcoat (0.68 -> 0.0) & high specular (0.50 -> 0.16) on f>=815 -> ZERO white rectangle behind subtitle!
    for nm, lo, hi in (("Coat Weight", 0.68, 0.0), ("Specular IOR Level", 0.45, 0.16)):
        if nm in bsdf.inputs:
            nt.links.new(MV.mix_n(nt, "FLOAT", v_b4.outputs[0], lo, hi), bsdf.inputs[nm])


def _build_beat4_concrete_grime(env_root: Any) -> bpy.types.Material:
    """Real 2K `concrete_wall_006` PBR with un-overridden roughness map [0.66..0.88], vertical grime & cavity AO."""
    mat = _build_pbr_or_fallback(
        "Mat_HP_Beat4_Concrete_Grime", "concrete_wall_006", env_root,
        scale=0.38, tint_rgba=(0.46, 0.50, 0.56, 1.0), rough_mult=1.0, coat=0.0,
        fallback_rgba=(0.085, 0.092, 0.104, 1.0), force_rough=None, force_spec=0.18,
    )
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat
    # Layer vertical concrete water/grime streaks + preserve real 2K roughness remapped to [0.66, 0.88]
    streak = MV.noise(nt, MV.obj_vec(nt, env_root, (3.2, 3.2, 0.45)), 1.8, detail=7.0, rough=0.68).outputs["Fac"]
    grime = MV.map_range(nt, streak, 0.28, 0.78, 0.68, 1.0, "SMOOTHSTEP")
    if bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", grime, (0.040, 0.044, 0.050, 1.0), (0.5, 0.5, 0.5, 1.0), b_sock=src), bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket; nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.map_range(nt, r_src, 0.18, 0.88, 0.66, 0.88, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    return mat


def _build_bay06_stencil_matte(env_root: Any) -> bpy.types.Material:
    """Physical matte chalk-painted concrete wall stencil (`GOYAL S MO // BAY 06`, Roughness 0.92, Emission 0.0)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HP_Bay06_Stencil_Matte", principled=True)
    wear = MV.noise(nt, MV.obj_vec(nt, env_root), 18.0, detail=7.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", wear, (0.42, 0.44, 0.46, 1.0), (0.68, 0.70, 0.72, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.92), (("Specular IOR Level",), 0.04), (("Coat Weight",), 0.0), (("Emission Strength",), 0.0)))
    MV.add_bump(nt, wear, bsdf, 0.22, 0.0006)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all photoreal PBR surface, warehouse environment, X-ray torso & AgX action VFX materials."""
    hero = _pick_hero_root(local_roots)
    env_root = local_roots.get("lab") or hero
    m_floor = _build_pbr_or_fallback(
        "Mat_HP_Wet_Asphalt", C.ASSET_IDS["pbr_floor"], env_root,
        scale=0.35, tint_rgba=(0.38, 0.42, 0.50, 1.0), rough_mult=0.44, coat=0.68,
        fallback_rgba=(0.055, 0.064, 0.078, 1.0),
    )
    _patch_beat4_floor_glare(m_floor, env_root)
    PL.add_floor_contact_ao(m_floor)  # R14: ray-traced contact shadow seats heels/hips/hands on asphalt
    mats: dict[str, Any] = {
        "copper_jacket": _build_copper_jacket(hero),
        "lead_core": _build_lead_core(hero),
        "brass_casing": _build_brass_casing(hero),
        "brand_white": _build_brand_white(hero),
        "glock_gunmetal": _build_glock_gunmetal(hero),
        "glock_polymer": _build_glock_polymer(hero),
        "muzzle_flash": _build_muzzle_flash_mat(hero),
        "mach_wake": _build_mach_wake_mat(hero),
        "asphalt_floor": m_floor,
        "concrete_wall": _build_pbr_or_fallback(
            "Mat_HP_Warehouse_Concrete", C.ASSET_IDS["pbr_wall"], env_root,
            scale=0.28, tint_rgba=(0.48, 0.54, 0.64, 1.0), rough_mult=0.92, coat=0.0,
            fallback_rgba=(0.068, 0.080, 0.098, 1.0), force_rough=0.80, force_spec=0.16,
        ),
        "beat4_concrete_panel": _build_beat4_concrete_grime(env_root),
        "bay06_stencil_matte": _build_bay06_stencil_matte(env_root),
        "warehouse_steel": _build_warehouse_steel(env_root),
        "bay_door_steel": _build_warehouse_steel(env_root, name="Mat_HP_BayDoor_Matte", matte_backdrop=True),
        "range_stripe": _build_pbr_or_fallback(
            "Mat_HP_Range_Stripe", C.ASSET_IDS["pbr_wall"], env_root,
            scale=0.45, tint_rgba=(0.34, 0.24, 0.08, 1.0), rough_mult=0.85, coat=0.0,
            fallback_rgba=(0.14, 0.095, 0.032, 1.0), force_rough=0.76, force_spec=0.14,
        ),
        "lamp_amber": _build_emissive_lamp("Mat_HP_Lamp_Amber", (1.0, 0.56, 0.16), 3.6),
        "lamp_teal": _build_emissive_lamp("Mat_HP_Lamp_Teal", (0.22, 0.78, 1.0), 3.2),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
