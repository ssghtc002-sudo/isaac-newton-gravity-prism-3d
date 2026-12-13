"""airbag_mat_pbr.py — shared real-PBR builder for `how-car-airbag-works` (S2-27): `cc0_assets.build_pbr_material` + AO + edge wear (<= 350 lines).

`use_albedo=False` keeps the real Roughness/Normal/Displacement maps but replaces the (often garish) albedo with the
constant `tint` colour — used for car paint, nylon and dummy vinyl so no source-texture colour ever leaks through.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import airbag_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
SPEC_STEEL: RGBA = (0.86, 0.89, 0.94, 1.0)
SPEC_NEUTRAL: RGBA = (0.50, 0.50, 0.50, 1.0)


def _fetch_pbr(src: str, aid: str, *, drop_opacity: bool = True) -> dict[str, Path]:
    try:
        maps = cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
    except Exception:  # noqa: BLE001
        return {}
    return {k: v for k, v in maps.items() if not (drop_opacity and k == "opacity")}


def _pbr_base(
    name: str, src: str, aid: str, *, scale: float = 1.0, tint: RGBA, rough_mult: float = 1.0,
    rough_fb: float = 0.40, metallic: float = 0.0, norm_str: float = 0.55, aniso: float = 0.0,
    coat: float = 0.0, coat_rough: float = 0.08, ior: float = 1.46, sheen: float = 0.0, use_albedo: bool = False, box: bool = True, rough_range: tuple[float, float] | None = None,
    edge: RGBA | None = None, wear_max: float = 0.0, oil_grime: float = 0.0, ao_dist: float = 0.12, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    """Build 2K box-projected PBR via `cc0_assets.build_pbr_material` + AO, oil grime & edge wear."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name=name, maps=_fetch_pbr(src, aid), scale=scale, box_projection=box, box_blend=0.25,
        normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None:
        return mat, nt, bsdf, out
    base_inp = bsdf.inputs["Base Color"]
    base_sock = base_inp.links[0].from_socket if (base_inp.is_linked and use_albedo) else None
    for lk in list(base_inp.links):
        nt.links.remove(lk)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(ao_dist)
    dark_fb: RGBA = (tint[0] * 0.42, tint[1] * 0.42, tint[2] * 0.42, 1.0)
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark_fb, tint, b_sock=base_sock)
    if oil_grime > 1e-4:
        g_vec = MV.obj_vec(nt, coord_obj, (scale * 3.0, scale * 3.0, scale * 0.55))
        grime = MV.map_range(nt, MV.noise(nt, g_vec, 12.0, detail=6.0, rough=0.68).outputs["Fac"], 0.42, 0.78, 0.0, oil_grime, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", grime, tint, (0.015, 0.014, 0.012, 1.0), a_sock=col)
    if edge is not None and wear_max > 1e-4:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, MV.obj_vec(nt, coord_obj, (scale * 2.2,) * 3), 42.0, detail=5.5, rough=0.60).outputs["Fac"]
        wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.535, 0.615, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.30, 0.82, 0.0, wear_max, "SMOOTHSTEP"), clamp=True)
        col = MV.mix_n(nt, "RGBA", wear, tint, edge, a_sock=col)
    nt.links.new(col, base_inp)
    if not bsdf.inputs["Roughness"].is_linked:
        bsdf.inputs["Roughness"].default_value = float(rough_fb)
    elif rough_range is not None:  # clamp the real roughness map into a physically believable window
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.new(MV.map_range(nt, r_src, 0.0, 1.0, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    if (not use_albedo) or metallic <= 0.05 or metallic >= 0.80 or not bsdf.inputs["Metallic"].is_linked:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = float(metallic)
    sheen_tint: RGBA = (tint[0] * 0.25, tint[1] * 0.25, tint[2] * 0.25, 1.0)
    MV.set_bsdf(bsdf, (
        (("IOR",), float(ior)), (("Anisotropic",), float(aniso)),
        (("Coat Weight", "Clearcoat"), float(coat)), (("Coat Roughness", "Clearcoat Roughness"), float(coat_rough)),
        (("Sheen Weight",), float(sheen)), (("Sheen Roughness",), 0.55), (("Sheen Tint",), sheen_tint),
        (("Specular Tint",), SPEC_STEEL if metallic > 0.5 else SPEC_NEUTRAL),
    ))
    return mat, nt, bsdf, out
