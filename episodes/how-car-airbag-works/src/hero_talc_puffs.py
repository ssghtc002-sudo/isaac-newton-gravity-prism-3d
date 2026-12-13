"""hero_talc_puffs.py — 2 ultra-soft feathered vent-port mist cones anchored to airbag side vents (<= 350 lines).

Replaces stray floating rice-grain ovals with 2 wide, feathered low-opacity mist cones (`alpha <= 0.10`, shadow-bypass)
anchored directly at the two circular side vent ports (`B.vent_frame(fi, idx)["world"]`, <1mm offset) puffing gently
outward along `-Y`/`+X` while the bag bleeds.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import airbag_bag_shapes as B
import airbag_contract as C
import studio_animation as SA


def _vent_mist_cone_mesh(name: str, length: float, r0: float, r1: float, wave_amp: float = 0.14) -> Any:
    """Open-ended organic feathered nitrogen vent mist plume along +Z (origin = stitched vent port)."""
    bm, rings = bmesh.new(), []
    n_rings, segs = 16, 24
    for i in range(n_rings):
        u = i / float(n_rings - 1)
        z = u * length
        rad = r0 + (r1 - r0) * (u ** 0.72)
        rings.append([
            bm.verts.new((
                rad * (1.0 + wave_amp * u * math.sin(3.0 * a + u * 5.2)) * math.cos(a),
                rad * (1.0 + wave_amp * u * math.cos(2.0 * a - u * 4.4)) * math.sin(a),
                z,
            ))
            for a in (2.0 * math.pi * k / segs for k in range(segs))
        ])
    for i in range(n_rings - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_talc_puffs(col: Any, mats: dict[str, Any], sled_root: Any) -> list[Any]:
    """Anchor 2-layer crisp translucent rearward nitrogen vent mist plumes strictly at the side vent holes."""
    me_core = _vent_mist_cone_mesh("Talc_Vent_Mist_Core_Mesh", 0.22, 0.012, 0.048, wave_amp=0.12)
    me_outer = _vent_mist_cone_mesh("Talc_Vent_Mist_Outer_Mesh", 0.27, 0.014, 0.072, wave_amp=0.15)
    me_core.materials.append(mats["talc_puff"])
    me_outer.materials.append(mats["talc_puff"])
    root = bpy.data.objects.new("VFX_Talc_Root", None)
    col.objects.link(root)
    root.parent = sled_root

    f_vent = int(C.EV["rear_vents_bleed"])
    frames = sorted({f_vent - 2, f_vent, *range(f_vent, 1568, 8), *range(1568, C.TOTAL_FRAMES, 16), C.TOTAL_FRAMES})
    cones: list[Any] = []
    for idx, tag, z_bias in ((0, "Upper", 0.03), (1, "Lower", -0.02)):
        for layer, me, scl_mul in (("Core", me_core, 1.0), ("Sheath", me_outer, 1.06)):
            obj = bpy.data.objects.new(f"Hero_Talc_Vent_Mist_{tag}_{layer}", me)
            col.objects.link(obj)
            obj.parent = root
            obj.rotation_mode = "QUATERNION"
            for fi in frames:
                vf = B.vent_frame(float(fi), idx)
                flow = C.airbag_and_dummy_state(float(fi))["vent_flow"]
                # Stream strictly rearward along -X & slightly outward -Y (zero elbow blob, zero roof hit!)
                out_dir = Vector((-0.88, -0.46, z_bias)).normalized()
                obj.location = Vector(vf["world"]) + Vector(vf["normal"]) * 0.002
                obj.rotation_quaternion = out_dir.to_track_quat("Z", "Y")
                s_xy = max(0.05, (0.48 + 0.52 * flow) * scl_mul)
                obj.scale = (s_xy, s_xy, max(0.05, flow * scl_mul))
                obj.keyframe_insert("location", frame=fi)
                obj.keyframe_insert("rotation_quaternion", frame=fi)
                obj.keyframe_insert("scale", frame=fi)
            SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(obj, ((f_vent, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
            cones.append(obj)
    return cones
