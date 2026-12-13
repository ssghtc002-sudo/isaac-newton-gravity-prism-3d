"""hp_r14_polish.py — Round-14 look-dev: wool suit fold creases, skin pore micro-bump & floor contact-AO shadow (<= 120 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import hollowpoint_mat_vfx as MV


def _principled(nt: Any) -> Any:
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def add_fold_creases(mat: Any, scale: float = 7.0, strength: float = 0.55, dist: float = 0.0045, darken: float = 0.30) -> None:
    """Procedural limb-axis fold/crease relief chained AFTER the weave bump (`Normal` in <- weave normal) + crease cavity darkening.

    Noise is stretched along object Z (limb axis for trousers/torso) and ridged with `1-|2n-1|` so folds read as sharp wool creases.
    """
    nt = mat.node_tree
    bsdf = _principled(nt)
    if bsdf is None:
        return
    vec = MV.obj_vec(nt, None, scale=(1.0, 1.0, 0.38))
    low = MV.noise(nt, vec, scale, detail=4.0, rough=0.55, dist=0.35).outputs["Fac"]
    mid = MV.noise(nt, vec, scale * 3.1, detail=3.0, rough=0.50).outputs["Fac"]
    ridge_lo = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", low, v1=2.0), v1=1.0)), clamp=True)
    ridge_md = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", mid, v1=2.0), v1=1.0)), clamp=True)
    height = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", ridge_lo, v1=0.68), MV.math_n(nt, "MULTIPLY", ridge_md, v1=0.32), clamp=True)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"])
    nin = bsdf.inputs["Normal"]
    if nin.is_linked:
        src = nin.links[0].from_socket
        nt.links.remove(nin.links[0])
        nt.links.new(src, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], nin)
    # Crease cavities read darker / fold crests catch the sheen
    bc = bsdf.inputs["Base Color"]
    cav = MV.map_range(nt, height, 0.10, 0.95, 1.0 - float(darken), 1.0, "SMOOTHSTEP")
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        nt.links.new(src, mx.inputs[6])
        nt.links.new(cav, mx.inputs[7])
        nt.links.new(mx.outputs[2], bc)
    if "Sheen Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
        bsdf.inputs["Roughness"].default_value = min(0.92, max(0.78, float(bsdf.inputs["Roughness"].default_value)))


def build_skin_pore_height(nt: Any, tc_out: Any) -> Any:
    """Return pore micro-relief height: `Voronoi F1 (450)` cell pits blended with `Noise (450)` (feed Bump distance 0.0003)."""
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 450.0
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc_out, vor.inputs["Vector"])
    ns = MV.noise(nt, tc_out, 450.0, detail=6.0, rough=0.62).outputs["Fac"]
    pits = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, vor.outputs["Distance"], 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    return MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", pits, v1=0.55), MV.math_n(nt, "MULTIPLY", ns, v1=0.45), clamp=True)


def add_floor_contact_ao(mat: Any, distance: float = 0.15, floor_min: float = 0.16) -> None:
    """True ray-traced contact shadow: multiply floor albedo by a world-space AO term (non-local, outside-facing) so heels, hips,
    hands and head visibly SEAT onto the asphalt instead of hovering over a detached key-light shadow (Beat-4 only via `Beat4MatMix`)."""
    nt = mat.node_tree
    bsdf = _principled(nt)
    if bsdf is None:
        return
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inside, ao.only_local = 12, False, False
    ao.inputs["Distance"].default_value = float(distance)
    occ = MV.map_range(nt, ao.outputs["AO"], 0.0, 1.0, float(floor_min), 1.0, "SMOOTHSTEP")
    b4 = nt.nodes.get("Beat4MatMix")
    fac = b4.outputs[0] if b4 is not None else None
    bc = bsdf.inputs["Base Color"]
    src = bc.links[0].from_socket if bc.is_linked else None
    if src is not None:
        nt.links.remove(bc.links[0])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    if fac is not None:
        nt.links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = 1.0
    if src is not None:
        nt.links.new(src, mx.inputs[6])
    else:
        mx.inputs[6].default_value = bc.default_value
    nt.links.new(occ, mx.inputs[7])
    nt.links.new(mx.outputs[2], bc)
