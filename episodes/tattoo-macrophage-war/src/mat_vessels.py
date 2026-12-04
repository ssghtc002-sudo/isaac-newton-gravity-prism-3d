"""
mat_vessels.py — V3 Dermal Microcirculation Materials for `tattoo-macrophage-war`.
Wet translucent vessel walls (5-tier hierarchy), lumen blood, intima lining, biconcave RBCs
and ivory crimped collagen bundles. Natural documentary palette: scarlet → crimson → maroon → plum
(ZERO neon blue). All procedural textures bound to `TexCoord.Object` of the Stage-1 root (<= 300 lines).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

# ── Single-source V3 vessel palette (linear RGB) ────────────────────────────
PALETTE: dict[str, tuple[float, float, float]] = {
    "blood_small_artery": (0.62, 0.020, 0.030),
    "blood_arteriole": (0.58, 0.030, 0.040),
    "blood_capillary_art": (0.50, 0.040, 0.060),
    "blood_capillary_ven": (0.38, 0.030, 0.065),
    "blood_venule": (0.30, 0.020, 0.060),
    "blood_small_vein": (0.22, 0.015, 0.060),
    "wall_pink": (0.80, 0.30, 0.30),
    "wall_pink_vein": (0.56, 0.22, 0.28),
    "muscle_ring": (0.78, 0.30, 0.30),
    "intima": (0.93, 0.72, 0.68),
    "adventitia": (0.90, 0.80, 0.74),
    "rbc": (0.86, 0.060, 0.055),
    "rbc_dimple": (0.55, 0.030, 0.035),
    "collagen_ivory": (0.74, 0.60, 0.52),
    "collagen_pink": (0.80, 0.56, 0.52),
}
SSS_RADIUS_BLOOD = (1.0, 0.24, 0.14)


def _rgba(key: str) -> tuple[float, float, float, float]:
    r, g, b = PALETTE[key]
    return (r, g, b, 1.0)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _set(bsdf: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _sss(bsdf: Any, weight: float, scale: float, radius: tuple[float, float, float] = SSS_RADIUS_BLOOD) -> None:
    if hasattr(bsdf, "subsurface_method"):
        try:
            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception:
            pass
    _set(bsdf, **{"Subsurface Weight": weight, "Subsurface Scale": scale, "Subsurface Radius": radius})


def _mix_rgba(nt: Any, fac: Any, c_a: Any, c_b: Any) -> Any:
    """Blender 5.3 `ShaderNodeMix` RGBA: inputs[6]/[7] → outputs[2]."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type, m.clamp_factor = "RGBA", True
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, m.inputs[0])
    for idx, col in ((6, c_a), (7, c_b)):
        if isinstance(col, tuple):
            m.inputs[idx].default_value = col
        else:
            nt.links.new(col, m.inputs[idx])
    return m.outputs[2]


def _obj_coord(nt: Any, root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    return tc.outputs["Object"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    nt.links.new(vec, n.inputs["Vector"])
    return n


def _bump(nt: Any, height: Any, strength: float, distance: float) -> Any:
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, distance
    nt.links.new(height, b.inputs["Height"])
    return b.outputs["Normal"]


def _facing(nt: Any, blend: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = blend
    return lw.outputs["Facing"]


def _output(nt: Any, surface: Any, out: Any, shadow_bypass: bool) -> None:
    """Optionally route `LightPath.Is Shadow Ray -> Transparent BSDF` (glassy thin walls)."""
    if not shadow_bypass:
        nt.links.new(surface, out.inputs["Surface"])
        return
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_vessel_wall_mat(
    name: str, blood_key: str, wall_key: str, *, sss: float, coat: float, rough: float,
    transmission: float = 0.0, facing_blend: float = 0.42, shadow_bypass: bool = False, root: Any = None,
) -> Any:
    """Wet translucent vessel wall: blood-filled core (camera-facing) → pink translucent wall rim (Fresnel)."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = _obj_coord(nt, root)
    nz = _noise(nt, vec, 260.0, 7.0)
    core = _mix_rgba(nt, nz.outputs["Fac"], _rgba(blood_key), tuple(0.82 * c for c in PALETTE[blood_key]) + (1.0,))
    nt.links.new(_mix_rgba(nt, _facing(nt, facing_blend), core, _rgba(wall_key)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, nz.outputs["Fac"], 0.10, 0.00025), bsdf.inputs["Normal"])
    _sss(bsdf, sss, 0.0035)
    _set(bsdf, Roughness=rough, IOR=1.40, **{
        "Coat Weight": coat, "Coat Roughness": 0.08, "Coat IOR": 1.38, "Transmission Weight": transmission,
        "Specular IOR Level": 0.50, "Sheen Weight": 0.10,
    })
    _output(nt, bsdf.outputs["BSDF"], out, shadow_bypass)
    return mat


def build_blood_mat(name: str, blood_key: str, root: Any = None) -> Any:
    """Wet glossy lumen blood (cut cross-section core): deep colour + meniscus coat."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nz = _noise(nt, _obj_coord(nt, root), 520.0, 5.0)
    nt.links.new(_mix_rgba(nt, nz.outputs["Fac"], _rgba(blood_key), tuple(0.70 * c for c in PALETTE[blood_key]) + (1.0,)), bsdf.inputs["Base Color"])
    _sss(bsdf, 0.30, 0.002)
    _set(bsdf, Roughness=0.10, **{"Coat Weight": 0.90, "Coat Roughness": 0.04, "Coat IOR": 1.36, "Specular IOR Level": 0.55})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_intima_mat(root: Any = None) -> Any:
    """Glossy pale-pink tunica intima lining / pale adventitia (cut-end ring layers)."""
    mat, nt, out = _new_mat("TMW_VesselIntima")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nz = _noise(nt, _obj_coord(nt, root), 900.0, 4.0)
    nt.links.new(_mix_rgba(nt, nz.outputs["Fac"], _rgba("intima"), _rgba("adventitia")), bsdf.inputs["Base Color"])
    _sss(bsdf, 0.35, 0.002, (1.0, 0.45, 0.35))
    _set(bsdf, Roughness=0.14, **{"Coat Weight": 0.80, "Coat Roughness": 0.06, "Specular IOR Level": 0.55})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_muscle_ring_mat(root: Any = None) -> Any:
    """Tunica media smooth-muscle ring (thick on arteries), faint circumferential banding."""
    mat, nt, out = _new_mat("TMW_VesselMedia")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.rings_direction = "RINGS", "Y"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 1400.0, 2.0
    nt.links.new(_obj_coord(nt, root), wv.inputs["Vector"])
    nt.links.new(_mix_rgba(nt, wv.outputs["Fac"], _rgba("muscle_ring"), tuple(0.85 * c for c in PALETTE["muscle_ring"]) + (1.0,)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, wv.outputs["Fac"], 0.12, 0.0002), bsdf.inputs["Normal"])
    _sss(bsdf, 0.45, 0.003)
    _set(bsdf, Roughness=0.36, **{"Coat Weight": 0.50, "Coat Roughness": 0.10})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_rbc_mat(root: Any = None) -> Any:
    """Biconcave red blood cell: rim scarlet, pale-dark central dimple via Fresnel facing."""
    mat, nt, out = _new_mat("TMW_RedBloodCell")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, _facing(nt, 0.55), _rgba("rbc_dimple"), _rgba("rbc")), bsdf.inputs["Base Color"])
    _sss(bsdf, 0.60, 0.0006, (1.0, 0.20, 0.10))
    _set(bsdf, Roughness=0.34, **{"Coat Weight": 0.55, "Coat Roughness": 0.10, "Specular IOR Level": 0.45})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_collagen_bundle_mat(root: Any = None) -> Any:
    """Ivory/pale-pink crimped collagen bundle with anisotropic sheen & fibril wave bump."""
    mat, nt, out = _new_mat("TMW_CollagenBundle")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = _obj_coord(nt, root)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 1600.0, 3.0
    nt.links.new(vec, wv.inputs["Vector"])
    nz = _noise(nt, vec, 120.0, 4.0)
    nt.links.new(_mix_rgba(nt, nz.outputs["Fac"], _rgba("collagen_ivory"), _rgba("collagen_pink")), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, wv.outputs["Fac"], 0.22, 0.0002), bsdf.inputs["Normal"])
    _sss(bsdf, 0.15, 0.0015, (1.0, 0.55, 0.40))
    _set(bsdf, Roughness=0.45, Anisotropic=0.50, **{"Sheen Weight": 0.30, "Coat Weight": 0.25, "Coat Roughness": 0.18})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_vessel_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble the 12 V3 vessel/blood/RBC/collagen materials (keys consumed by `hero_dermal_vessels`)."""
    roots = local_roots or {}
    r = next((roots[k] for k in ("skin", "skin_root", "stage1_root", "stage1") if roots.get(k) is not None), None)
    W = build_vessel_wall_mat
    return {
        "vessel_small_artery": W("TMW_Vessel_SmallArtery", "blood_small_artery", "wall_pink", sss=0.35, coat=0.55, rough=0.28,
                                 transmission=0.30, facing_blend=0.18, shadow_bypass=True, root=r),
        "vessel_arteriole": W("TMW_Vessel_Arteriole", "blood_arteriole", "wall_pink", sss=0.30, coat=0.65, rough=0.18,
                              transmission=0.45, facing_blend=0.18, shadow_bypass=True, root=r),
        "vessel_capillary_art": W("TMW_Vessel_CapillaryArt", "blood_capillary_art", "wall_pink", sss=0.25, coat=0.75, rough=0.12,
                                  transmission=0.50, facing_blend=0.15, shadow_bypass=True, root=r),
        "vessel_capillary_ven": W("TMW_Vessel_CapillaryVen", "blood_capillary_ven", "wall_pink_vein", sss=0.25, coat=0.75, rough=0.12,
                                  transmission=0.50, facing_blend=0.15, shadow_bypass=True, root=r),
        "vessel_venule": W("TMW_Vessel_Venule", "blood_venule", "wall_pink_vein", sss=0.30, coat=0.55, rough=0.22,
                           transmission=0.42, facing_blend=0.18, shadow_bypass=True, root=r),
        "vessel_small_vein": W("TMW_Vessel_SmallVein", "blood_small_vein", "wall_pink_vein", sss=0.35, coat=0.45, rough=0.32,
                               transmission=0.28, facing_blend=0.22, shadow_bypass=True, root=r),
        "blood_arterial": build_blood_mat("TMW_Blood_Arterial", "blood_small_artery", r),
        "blood_venous": build_blood_mat("TMW_Blood_Venous", "blood_small_vein", r),
        "vessel_intima": build_intima_mat(r),
        "vessel_media": build_muscle_ring_mat(r),
        "rbc": build_rbc_mat(r),
        "collagen_bundle": build_collagen_bundle_mat(r),
    }


__all__ = [
    "PALETTE", "build_vessel_materials", "build_vessel_wall_mat", "build_blood_mat", "build_intima_mat",
    "build_muscle_ring_mat", "build_rbc_mat", "build_collagen_bundle_mat",
]
