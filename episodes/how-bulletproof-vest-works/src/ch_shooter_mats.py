"""
ch_shooter_mats.py — Tactical glove & sleeve PBR shaders and P320/Glock grip &
trigger world-space resolver for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import vest_contract as C  # noqa: E402
from ch_rig_utils import _collect_descendants, _world_bounds_of_meshes  # noqa: E402


def _resolve_glock_grip_and_trigger(gun_info: dict[str, Any] | None) -> tuple[Vector, Vector, str]:
    """
    Resolve the tactical P320 / Glock 9mm's REAL world-space `grip_center_world` and
    `trigger_world` at frame 1:
      1. Prefer explicit `grip_center_world` from `gun_info` (auto-unwrapping `gun_info["glock"]`),
         falling back to lower-grip vertex bbox measurement or `C.GUN_REST_POS`.
      2. For `trigger_world`, locate the TRUE trigger blade inside the trigger guard:
         - First inspect any dedicated `"trigger"` mesh (excluding `"guard"`) under `anchor`.
         - Otherwise compute aspect-ratio-compensated trigger blade coordinates from `bmin_world`
           & `bmax_world` (handling extended-magazine P320 `H/L > 0.75` where the trigger blade
           sits at `x_frac=0.442, z_frac=0.670` instead of below the trigger guard at `0.55*H`).
         - Fallback cleanly to `gun_info["trigger_world"]` or contract fallback.
    """
    info = gun_info or {}
    if "glock" in info and isinstance(info["glock"], dict):
        info = info["glock"]

    grip_val = info.get("grip_center_world") or info.get("grip_world") or info.get("grip_center")
    trig_val = info.get("trigger_world") or info.get("trigger_pos_world") or info.get("trigger_pos")
    bmin_val = info.get("bmin_world")
    bmax_val = info.get("bmax_world")

    anchor = info.get("anchor") or bpy.data.objects.get("Hero_Glock_Anchor")
    measured_grip: Vector | None = None
    measured_trig: Vector | None = None
    trig_src = ""
    bmin_w: Vector | None = Vector(bmin_val) if bmin_val is not None else None
    bmax_w: Vector | None = Vector(bmax_val) if bmax_val is not None else None

    if anchor is not None:
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        meshes = [
            o
            for o in _collect_descendants(anchor)
            if o.type == "MESH" and o.data and len(o.data.vertices) > 0 and not o.hide_render
        ]
        if meshes:
            if bmin_w is None or bmax_w is None:
                bmin_w, bmax_w = _world_bounds_of_meshes(meshes)

            # Priority 1 for trigger: dedicated trigger blade mesh under Hero_Glock_Anchor
            trig_meshes = [
                m for m in meshes if "trigger" in m.name.lower() and "guard" not in m.name.lower()
            ]
            if trig_meshes:
                tmin, tmax = _world_bounds_of_meshes(trig_meshes)
                if (tmax - tmin).length > 0.004:
                    measured_trig = 0.5 * (tmin + tmax)
                    trig_src = "trigger_mesh_exact"

            if grip_val is None:
                h = max(1e-4, bmax_w.z - bmin_w.z)
                mid_x = 0.5 * (bmin_w.x + bmax_w.x)
                z_grip_max = bmin_w.z + 0.42 * h
                gxs: list[float] = []
                gys: list[float] = []
                gzs: list[float] = []
                for m in meshes:
                    mw = m.matrix_world
                    n_v = len(m.data.vertices)
                    step = max(1, n_v // 5000)
                    for iv in range(0, n_v, step):
                        p = mw @ m.data.vertices[iv].co
                        if p.z < z_grip_max and p.x < mid_x + 0.015:
                            gxs.append(p.x)
                            gys.append(p.y)
                            gzs.append(p.z)
                if gxs:
                    measured_grip = Vector((
                        0.5 * (min(gxs) + max(gxs)),
                        0.5 * (min(gys) + max(gys)),
                        0.5 * (min(gzs) + max(gzs)),
                    ))

    # Priority 2 for trigger: aspect-ratio-aware P320/Glock trigger blade center inside trigger guard
    if measured_trig is None and bmin_w is not None and bmax_w is not None:
        len_x = max(1e-4, bmax_w.x - bmin_w.x)
        h_z = max(1e-4, bmax_w.z - bmin_w.z)
        mid_y = 0.5 * (bmin_w.y + bmax_w.y)
        if (h_z / len_x) > 0.75:
            # Extended-mag tactical P320 (verified exact on QA render: x_frac=0.442, z_frac=0.670)
            measured_trig = Vector((bmin_w.x + 0.442 * len_x, mid_y, bmin_w.z + 0.670 * h_z))
            trig_src = "p320_bbox_calibrated"
        else:
            measured_trig = Vector((bmin_w.x + 0.455 * len_x, mid_y, bmin_w.z + 0.615 * h_z))
            trig_src = "compact_bbox_calibrated"

    fallback_grip = Vector((C.GUN_REST_POS[0] - 0.056, C.GUN_REST_POS[1], C.GUN_REST_POS[2] - 0.044))
    fallback_trig = Vector((C.GUN_REST_POS[0] - 0.012, C.GUN_REST_POS[1], C.GUN_REST_POS[2] + 0.025))

    grip_world = Vector(grip_val) if grip_val is not None else (measured_grip or fallback_grip)
    trig_world = measured_trig if measured_trig is not None else (Vector(trig_val) if trig_val is not None else fallback_trig)
    source = (
        f"gun_info+{trig_src}"
        if (grip_val is not None and trig_src)
        else (
            "gun_info_exact"
            if (grip_val is not None and trig_val is not None)
            else ("glock_mesh_bbox" if (measured_grip is not None or measured_trig is not None) else "contract_fallback")
        )
    )
    return grip_world, trig_world, source


def _assign_material_to_all_slots(obj: bpy.types.Object | None, mat: bpy.types.Material) -> None:
    """Replace all material slots on `obj` cleanly with `mat` while preserving polygon material indices."""
    if obj is None or getattr(obj, "data", None) is None or not hasattr(obj.data, "materials"):
        return
    mats = obj.data.materials
    if len(mats) == 0:
        mats.append(mat)
    else:
        for idx in range(len(mats)):
            mats[idx] = mat
    for slot in getattr(obj, "material_slots", ()):
        slot.material = mat


def _build_tactical_glove_material(name: str = "Mat_Shooter_TacticalGlove") -> bpy.types.Material:
    """
    Real micro-surface matte-black tactical combat glove shader (replaces clay-grey `MAKESKIN` on glove):
      - `TexCoord(Object)` -> `Voronoi F1(Scale=145.0)` pebbled goat-leather grain mixed `0.48` with
        `Wave(Scale=95.0, Distortion=2.4)` 1000D ballistic Cordura backhand weave -> `Bump(0.48, 0.0024)`.
      - `AmbientOcclusion(Samples=16, Distance=0.055)` -> `MapRange(0..1 -> 0.16..1.0)` multiplied into
        deep matte tactical carbon-black `(0.006, 0.007, 0.009, 1.0)` (`Roughness=0.72`, `Specular=0.14`,
        `Sheen=0.04`) for crisp dark finger crevices.
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, -120)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-600, -40)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 145.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-600, -260)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 95.0
    wave.inputs["Distortion"].default_value = 2.4
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    # Blender 5.3 safe FLOAT ShaderNodeMix: inputs[0]=Factor, inputs[2]=A, inputs[3]=B, outputs[0]=Result
    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.clamp_factor = True
    mix_h.location = (-320, -140)
    mix_h.inputs[0].default_value = 0.48
    nt.links.new(vor.outputs["Distance"], mix_h.inputs[2])
    nt.links.new(wave.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -140)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.0024
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.location = (-560, 220)
    ao.inputs["Distance"].default_value = 0.055

    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.location = (-300, 220)
    mr_ao.inputs["From Min"].default_value = 0.0
    mr_ao.inputs["From Max"].default_value = 1.0
    mr_ao.inputs["To Min"].default_value = 0.16
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    # Blender 5.3 safe RGBA ShaderNodeMix: inputs[0]=Factor, inputs[6]=A, inputs[7]=B, outputs[2]=Result
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_factor = True
    mix_ao.clamp_result = True
    mix_ao.location = (-40, 200)
    mix_ao.inputs[0].default_value = 1.0
    mix_ao.inputs[6].default_value = (0.006, 0.007, 0.009, 1.0)
    nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    for spec_name in ("Specular IOR Level", "Specular"):
        if spec_name in bsdf.inputs:
            bsdf.inputs[spec_name].default_value = 0.14
            break
    for sheen_name in ("Sheen Weight", "Sheen"):
        if sheen_name in bsdf.inputs:
            bsdf.inputs[sheen_name].default_value = 0.04
            break
    for coat_name in ("Coat Weight", "Clearcoat"):
        if coat_name in bsdf.inputs:
            bsdf.inputs[coat_name].default_value = 0.0
            break
    return mat


def _build_tactical_sleeve_material(name: str = "Mat_Shooter_TacticalSleeve") -> bpy.types.Material:
    """
    Dark ribbed matte-black tactical combat sleeve shader (`Mat_Shooter_TacticalSleeve`):
      - `TexCoord(Object)` -> `Wave(Scale=140.0, Distortion=2.4)` + `Noise(Scale=65.0)` ->
        `Bump(Strength=0.35, Distance=0.002)` -> `Principled BSDF.Normal`.
      - `AmbientOcclusion(Samples=16, Distance=0.06)` -> `MapRange(0..1 -> 0.18..1.0)` multiplied into
        `Base Color = (0.005, 0.006, 0.008, 1.0)`, `Roughness = 0.86`, `Specular = 0.12`.
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, -120)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-600, -40)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 140.0
    wave.inputs["Distortion"].default_value = 2.4
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, -260)
    noise.inputs["Scale"].default_value = 65.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Blender 5.3 safe FLOAT ShaderNodeMix: inputs[0]=Factor, inputs[2]=A, inputs[3]=B, outputs[0]=Result
    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.clamp_factor = True
    mix_h.location = (-320, -140)
    mix_h.inputs[0].default_value = 0.35
    nt.links.new(wave.outputs["Fac"], mix_h.inputs[2])
    nt.links.new(noise.outputs["Fac"], mix_h.inputs[3])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -140)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.location = (-560, 220)
    ao.inputs["Distance"].default_value = 0.06

    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.location = (-300, 220)
    mr_ao.inputs["From Min"].default_value = 0.0
    mr_ao.inputs["From Max"].default_value = 1.0
    mr_ao.inputs["To Min"].default_value = 0.18
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    # Blender 5.3 safe RGBA ShaderNodeMix: inputs[0]=Factor, inputs[6]=A, inputs[7]=B, outputs[2]=Result
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_factor = True
    mix_ao.clamp_result = True
    mix_ao.location = (-40, 200)
    mix_ao.inputs[0].default_value = 1.0
    mix_ao.inputs[6].default_value = (0.005, 0.006, 0.008, 1.0)
    nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.86
    for spec_name in ("Specular IOR Level", "Specular"):
        if spec_name in bsdf.inputs:
            bsdf.inputs[spec_name].default_value = 0.12
            break
    for sheen_name in ("Sheen Weight", "Sheen"):
        if sheen_name in bsdf.inputs:
            bsdf.inputs[sheen_name].default_value = 0.04
            break
    for coat_name in ("Coat Weight", "Clearcoat"):
        if coat_name in bsdf.inputs:
            bsdf.inputs[coat_name].default_value = 0.0
            break
    return mat
