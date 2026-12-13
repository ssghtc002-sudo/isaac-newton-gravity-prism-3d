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


def _vent_mist_cone_mesh(name: str, mat: Any, length: float, r0: float, r1: float, wave_amp: float = 0.15, bend_z: float = -0.024, phase: float = 0.0) -> Any:
    """Open-ended UV-mapped curving cool-white nitrogen plume along +Z (origin = stitched vent hole mouth)."""
    bm, rings = bmesh.new(), []
    n_rings, segs = 26, 32
    for i in range(n_rings):
        u = i / float(n_rings - 1)
        z = u * length
        rad = r0 + (r1 - r0) * (u ** 0.76) * (1.0 + 0.09 * math.sin(u * math.pi * 2.2 + phase) * u)
        cx = 0.006 * (u ** 1.6) * math.sin(u * 4.2 + phase)
        cy = bend_z * (u ** 1.8)
        rings.append([
            bm.verts.new((
                cx + rad * (1.0 + wave_amp * u * (0.65 * math.sin(2.0 * a + u * 3.8 + phase) + 0.35 * math.cos(4.0 * a - u * 4.8))) * math.cos(a),
                cy + rad * (1.0 + wave_amp * u * (0.65 * math.cos(2.0 * a - u * 3.4 + phase) + 0.35 * math.sin(3.0 * a + u * 4.2))) * math.sin(a),
                z,
            ))
            for a in (2.0 * math.pi * k / segs for k in range(segs))
        ])
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for i in range(n_rings - 1):
        v0, v1 = i / float(n_rings - 1), (i + 1) / float(n_rings - 1)
        for k in range(segs):
            kn = (k + 1) % segs
            u0, u1 = k / float(segs), (k + 1) / float(segs)
            face = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            for lp, uv in zip(face.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_talc_puffs(col: Any, mats: dict[str, Any], sled_root: Any) -> list[Any]:
    """Anchor 2 clearly readable cool-white nitrogen plumes directly at both side vent ports, curving outward/forward-downward clear of wheel & glass."""
    mat_n2 = mats["talc_puff"]
    root = bpy.data.objects.new("VFX_Talc_Root", None)
    col.objects.link(root)
    root.parent = sled_root

    f_start = int(C.EV["rear_vents_bleed"]) - 28  # starts cleanly at f=1276 (ZERO mist at f<=1250!)
    frames = sorted({f_start - 2, f_start, int(C.EV["rear_vents_bleed"]), *range(1304, 1568, 8), *range(1568, C.TOTAL_FRAMES, 16), C.TOTAL_FRAMES})
    cones: list[Any] = []
    # Sweep outward (-Y, >=8-19cm clear of wheel rim) & forward-downward (+X/-Z, >=22cm below windshield) for strong side-view readability!
    specs = (
        (0, "Upper", (0.68, -0.52, -0.51), 0.22, 0.25, -0.022, -0.028, 0.0),
        (1, "Lower", (0.66, -0.50, -0.56), 0.23, 0.26, -0.026, -0.034, 2.1),
    )
    for idx, tag, aim, len_c, len_s, bend_c, bend_s, ph in specs:
        out_dir = Vector(aim).normalized()
        me_core = _vent_mist_cone_mesh(f"Talc_Vent_Mist_{tag}_Core_Mesh", mat_n2, len_c, 0.0115, 0.044, wave_amp=0.14, bend_z=bend_c, phase=ph)
        me_outer = _vent_mist_cone_mesh(f"Talc_Vent_Mist_{tag}_Outer_Mesh", mat_n2, len_s, 0.0135, 0.064, wave_amp=0.18, bend_z=bend_s, phase=ph + 1.1)
        for layer, me, scl_mul in (("Core", me_core, 1.0), ("Sheath", me_outer, 1.03)):
            obj = bpy.data.objects.new(f"Hero_Talc_Vent_Mist_{tag}_{layer}", me)
            obj.visible_shadow = False
            col.objects.link(obj)
            obj.parent = root
            obj.rotation_mode = "QUATERNION"
            for fi in frames:
                vf = B.vent_frame(float(fi), idx)
                flow = C.airbag_and_dummy_state(float(fi))["vent_flow"]
                obj.location = Vector(vf["world"]) + Vector(vf["normal"]) * 0.0010
                obj.rotation_quaternion = out_dir.to_track_quat("Z", "Y")
                s_xy = max(0.05, (0.30 + 0.70 * flow) * scl_mul)
                s_z = max(0.05, (0.28 + 0.74 * flow) * scl_mul)
                obj.scale = (s_xy, s_xy, s_z)
                obj.keyframe_insert("location", frame=fi)
                obj.keyframe_insert("rotation_quaternion", frame=fi)
                obj.keyframe_insert("scale", frame=fi)
            SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(obj, ((f_start, 1485),), C.TOTAL_FRAMES)
            cones.append(obj)
    return cones
