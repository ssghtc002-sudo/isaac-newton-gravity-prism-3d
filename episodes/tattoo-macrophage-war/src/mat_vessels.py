"""
mat_vessels.py — V4 "Anatomical Atlas" Dermal Microcirculation Materials for `tattoo-macrophage-war`.
Wet glossy translucent vessel walls (5-tier hierarchy), lumen blood, intima lining, biconcave RBCs
(scarlet arterial / dark deoxygenated venous) and pale rose-ivory crimped collagen bundles.
Atlas palette: arterial side saturated healthy red `#D8343F` → red-pink capillaries; venous side muted
atlas blue `#5570B0` with lavender-blue wall rim → purple-blue capillaries. All procedural textures bound
to `TexCoord.Object` of the Stage-1 root (<= 300 lines).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]


def _hex(h: str) -> tuple[float, float, float]:
    """sRGB hex → linear RGB."""
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = h.lstrip("#")
    return tuple(round(lin(int(h[i:i + 2], 16) / 255.0), 4) for i in (0, 2, 4))  # type: ignore[return-value]


# ── Single-source V4 atlas vessel palette (linear RGB) ──────────────────────
PALETTE: dict[str, tuple[float, float, float]] = {
    "blood_small_artery": _hex("#D8343F"),
    "blood_arteriole": _hex("#DC3B46"),
    "blood_capillary_art": _hex("#E2596C"),
    "blood_capillary_ven": _hex("#7C62AE"),
    "blood_venule": _hex("#5D6CB2"),
    "blood_small_vein": _hex("#5570B0"),
    "wall_pink": _hex("#EC8088"),
    "wall_pink_vein": _hex("#A4A6DC"),
    "muscle_ring": _hex("#E2828A"),
    "intima": (0.93, 0.72, 0.68),
    "adventitia": (0.90, 0.80, 0.74),
    "rbc": _hex("#E3323C"),
    "rbc_dimple": _hex("#A01C26"),
    "rbc_venous": _hex("#7E1C34"),
    "rbc_venous_dimple": _hex("#4C1024"),
    "collagen_ivory": _hex("#E0A69C"),
    "collagen_pink": _hex("#D48C86"),
}
SSS_RADIUS_BLOOD = (1.0, 0.24, 0.14)
SSS_RADIUS_VEIN = (0.55, 0.45, 0.80)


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
    sss_radius: tuple[float, float, float] = SSS_RADIUS_BLOOD,
) -> Any:
    """Wet translucent vessel wall: blood-filled core (camera-facing) → red-pink / lavender-blue wall rim (Fresnel)."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = _obj_coord(nt, root)
    nz = _noise(nt, vec, 260.0, 7.0)
    core = _mix_rgba(nt, nz.outputs["Fac"], _rgba(blood_key), tuple(0.82 * c for c in PALETTE[blood_key]) + (1.0,))
    nt.links.new(_mix_rgba(nt, _facing(nt, facing_blend), core, _rgba(wall_key)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, nz.outputs["Fac"], 0.10, 0.00025), bsdf.inputs["Normal"])
    _sss(bsdf, sss, 0.0035, sss_radius)
    _set(bsdf, Roughness=rough, IOR=1.40, **{
        "Coat Weight": coat, "Coat Roughness": 0.08, "Coat IOR": 1.38, "Transmission Weight": transmission,
        "Specular IOR Level": 0.50, "Sheen Weight": 0.10,
    })
    _output(nt, bsdf.outputs["BSDF"], out, shadow_bypass)
    return mat


def build_blood_mat(name: str, blood_key: str, root: Any = None, sss_radius: tuple[float, float, float] = SSS_RADIUS_BLOOD) -> Any:
    """Wet glossy lumen blood (cut cross-section core): deep colour + meniscus coat."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nz = _noise(nt, _obj_coord(nt, root), 520.0, 5.0)
    nt.links.new(_mix_rgba(nt, nz.outputs["Fac"], _rgba(blood_key), tuple(0.70 * c for c in PALETTE[blood_key]) + (1.0,)), bsdf.inputs["Base Color"])
    _sss(bsdf, 0.30, 0.002, sss_radius)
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


def build_rbc_mat(root: Any = None, name: str = "TMW_RedBloodCell", rim_key: str = "rbc", dimple_key: str = "rbc_dimple") -> Any:
    """Biconcave red blood cell: rim scarlet (venous: dark deoxygenated maroon), darker central dimple via Fresnel facing."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, _facing(nt, 0.55), _rgba(dimple_key), _rgba(rim_key)), bsdf.inputs["Base Color"])
    _sss(bsdf, 0.60, 0.0006, (1.0, 0.20, 0.10))
    _set(bsdf, Roughness=0.34, **{"Coat Weight": 0.55, "Coat Roughness": 0.10, "Specular IOR Level": 0.45})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_collagen_bundle_mat(root: Any = None) -> Any:
    """Pale rose-ivory `#EBC3B8` crimped collagen bundle (low specular, sheen 0.3, slight SSS) — never bright white lines."""
    mat, nt, out = _new_mat("TMW_CollagenBundle")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = _obj_coord(nt, root)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 1600.0, 3.0
    nt.links.new(vec, wv.inputs["Vector"])
    nz = _noise(nt, vec, 120.0, 4.0)
    nt.links.new(_mix_rgba(nt, nz.outputs["Fac"], _rgba("collagen_ivory"), _rgba("collagen_pink")), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, wv.outputs["Fac"], 0.16, 0.0002), bsdf.inputs["Normal"])
    _sss(bsdf, 0.22, 0.0015, (1.0, 0.50, 0.38))
    _set(bsdf, Roughness=0.58, Anisotropic=0.30, **{"Specular IOR Level": 0.22, "Sheen Weight": 0.15, "Sheen Tint": (0.92, 0.62, 0.58, 1.0),
                                                     "Coat Weight": 0.06, "Coat Roughness": 0.30})
    _output(nt, bsdf.outputs["BSDF"], out, False)
    return mat


def build_vessel_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble the 13 V4 atlas vessel/blood/RBC/collagen materials (keys consumed by `hero_dermal_vessels`)."""
    roots = local_roots or {}
    r = next((roots[k] for k in ("skin", "skin_root", "stage1_root", "stage1") if roots.get(k) is not None), None)
    W, VR = build_vessel_wall_mat, SSS_RADIUS_VEIN
    return {
        "vessel_small_artery": W("TMW_Vessel_SmallArtery", "blood_small_artery", "wall_pink", sss=0.35, coat=0.55, rough=0.28,
                                 transmission=0.30, facing_blend=0.18, shadow_bypass=True, root=r),
        "vessel_arteriole": W("TMW_Vessel_Arteriole", "blood_arteriole", "wall_pink", sss=0.30, coat=0.65, rough=0.18,
                              transmission=0.45, facing_blend=0.18, shadow_bypass=True, root=r),
        "vessel_capillary_art": W("TMW_Vessel_CapillaryArt", "blood_capillary_art", "wall_pink", sss=0.25, coat=0.75, rough=0.12,
                                  transmission=0.50, facing_blend=0.15, shadow_bypass=True, root=r),
        "vessel_capillary_ven": W("TMW_Vessel_CapillaryVen", "blood_capillary_ven", "wall_pink_vein", sss=0.25, coat=0.75, rough=0.12,
                                  transmission=0.50, facing_blend=0.15, shadow_bypass=True, root=r, sss_radius=VR),
        "vessel_venule": W("TMW_Vessel_Venule", "blood_venule", "wall_pink_vein", sss=0.30, coat=0.55, rough=0.22,
                           transmission=0.42, facing_blend=0.18, shadow_bypass=True, root=r, sss_radius=VR),
        "vessel_small_vein": W("TMW_Vessel_SmallVein", "blood_small_vein", "wall_pink_vein", sss=0.35, coat=0.45, rough=0.32,
                               transmission=0.28, facing_blend=0.22, shadow_bypass=True, root=r, sss_radius=VR),
        "blood_arterial": build_blood_mat("TMW_Blood_Arterial", "blood_small_artery", r),
        "blood_venous": build_blood_mat("TMW_Blood_Venous", "blood_small_vein", r, VR),
        "vessel_intima": build_intima_mat(r),
        "vessel_media": build_muscle_ring_mat(r),
        "rbc": build_rbc_mat(r),
        "rbc_venous": build_rbc_mat(r, "TMW_RedBloodCell_Venous", "rbc_venous", "rbc_venous_dimple"),
        "collagen_bundle": build_collagen_bundle_mat(r),
    }


__all__ = [
    "PALETTE", "build_vessel_materials", "build_vessel_wall_mat", "build_blood_mat", "build_intima_mat",
    "build_muscle_ring_mat", "build_rbc_mat", "build_collagen_bundle_mat",
]
