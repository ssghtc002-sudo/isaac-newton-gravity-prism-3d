"""
hg_swallow_blast_vfx.py — V7 Beat 6C Comedy VFX (`how-bulletproof-vest-works`):
  1. Internal Belly Blast Glow (`f=1434..1464`) + Comic Vest Puff Ring (`1434..1458`).
  2. Comical Mouth Smoke Puff (`f=1444..1524`): 3 organic translucent grey-white smoke wisps.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_utils import _set_fcurve_interpolation, _set_visibility_window
from mat_helpers import _set_bsdf, _wrap_shadow_bypass


def _wire_fading_alpha(
    nt: Any,
    lw_blend: float,
    f_range: tuple[float, float, float, float],
    n_scale: float,
    n_range: tuple[float, float, float, float],
    fade_name: str,
    fade_keys: list[tuple[int, float]],
) -> Any:
    """Build local-space `LayerWeight.Facing * TexNoise(Object) * AnimatedValue` alpha socket."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = lw_blend
    mr_f = nt.nodes.new("ShaderNodeMapRange")
    mr_f.interpolation_type, mr_f.clamp = "SMOOTHSTEP", True
    mr_f.inputs["From Min"].default_value, mr_f.inputs["From Max"].default_value = f_range[0], f_range[1]
    mr_f.inputs["To Min"].default_value, mr_f.inputs["To Max"].default_value = f_range[2], f_range[3]
    nt.links.new(lw.outputs["Facing"], mr_f.inputs["Value"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = n_scale, 5.5
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr_n = nt.nodes.new("ShaderNodeMapRange")
    mr_n.interpolation_type, mr_n.clamp = "SMOOTHSTEP", True
    mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = n_range[0], n_range[1]
    mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = n_range[2], n_range[3]
    nt.links.new(noise.outputs["Fac"], mr_n.inputs["Value"])

    fade = nt.nodes.new("ShaderNodeValue")
    fade.name = fade_name
    for f, v in fade_keys:
        fade.outputs[0].default_value = float(C.clamp(v, 0.0, 1.0))
        fade.outputs[0].keyframe_insert("default_value", frame=int(f))
    _set_fcurve_interpolation(nt, (fade_name, "default_value"), "LINEAR")

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation, m1.use_clamp = "MULTIPLY", True
    nt.links.new(mr_f.outputs["Result"], m1.inputs[0])
    nt.links.new(mr_n.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation, m2.use_clamp = "MULTIPLY", True
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(fade.outputs[0], m2.inputs[1])
    return m2.outputs["Value"]


def _build_belly_glow_mat(
    name: str, color_rgba: tuple[float, float, float, float], strength: float,
    fade_keys: list[tuple[int, float]], blend: float = 0.45,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = color_rgba, float(strength)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha = _wire_fading_alpha(nt, blend, (0.04, 0.86, 0.88, 0.0), 7.5, (0.22, 0.82, 0.62, 1.0), "Blast_Fade", fade_keys)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(520, 0))
    return mat


def _build_mouth_smoke_mat(name: str, fade_keys: list[tuple[int, float]]) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Base Color", (0.82, 0.84, 0.88, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.94)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.04)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha = _wire_fading_alpha(nt, 0.52, (0.05, 0.88, 0.82, 0.0), 5.6, (0.26, 0.78, 0.06, 0.70), "Smoke_Fade", fade_keys)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(520, 0))
    return mat


def _build_lobe_mesh(
    name: str, radius: float, seed: int, stretch: tuple[float, float, float], mat: bpy.types.Material,
) -> bpy.types.Mesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius)
    for v in bm.verts:
        n = v.co.normalized()
        lobe = (
            1.0 + 0.24 * math.sin(3.2 * n.x + 2.6 * n.y + seed * 0.7)
            + 0.18 * math.cos(4.1 * n.y - 3.3 * n.z + seed * 1.3)
            + 0.13 * math.sin(5.2 * n.z + 2.9 * n.x - seed * 0.9)
        )
        v.co = Vector((v.co.x * lobe * stretch[0], v.co.y * lobe * stretch[1], v.co.z * lobe * stretch[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_puff_ring_mesh(mat: bpy.types.Material) -> bpy.types.Mesh:
    bm, n_maj, n_min = bmesh.new(), 28, 12
    rings = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        lr = 1.0 + 0.14 * math.sin(6.0 * th + 0.5)
        rings.append([
            bm.verts.new((
                (0.088 * lr + 0.018 * math.cos(2.0 * math.pi * j / n_min)) * math.cos(th),
                (0.072 * lr + 0.018 * math.cos(2.0 * math.pi * j / n_min)) * math.sin(th),
                0.015 * math.sin(2.0 * math.pi * j / n_min) + 0.014,
            ))
            for j in range(n_min)
        ])
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Swallow_Belly_Puff_Ring")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def build_swallow_blast_vfx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> dict[str, Any]:
    """Build & animate V7 internal belly blast glow + comic vest puff ring + 3 mouth smoke wisps."""
    _ = mats
    f_blast, f_glow_end, f_ring_end = int(C.EV["belly_blast"]), int(C.EV["belly_blast"]) + 30, int(C.EV["belly_blast"]) + 24
    f_smoke, f_smoke_end = int(C.EV["smoke_puff"]), 1524

    fwd = Vector((C.TARGET_FWD_XY[0], C.TARGET_FWD_XY[1], 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    left = up.cross(fwd).normalized()

    belly_base = (C.TARGET_CHEST_HIT[0] + 0.012, C.TARGET_CHEST_HIT[1], C.TARGET_CHEST_HIT[2] - 0.16)
    blast_root = bpy.data.objects.new("Swallow_Belly_Blast_Root", None)
    blast_root.empty_display_type, blast_root.empty_display_size = "PLAIN_AXES", 0.05
    blast_root.rotation_mode = "XYZ"
    blast_root.rotation_euler = Matrix((left, up, fwd)).transposed().to_euler("XYZ")
    col.objects.link(blast_root)
    for f in sorted(set(range(f_blast - 1, f_glow_end + 2, 2)) | {f_blast, 1450, f_ring_end, f_glow_end}):
        rec = C.target_body_recoil_at(float(f))
        blast_root.location = Vector((belly_base[0] + rec[0], belly_base[1] + rec[1], belly_base[2] + rec[2]))
        blast_root.keyframe_insert("location", frame=f)

    glow_mat = _build_belly_glow_mat(
        "Mat_Swallow_Belly_Glow", (1.0, 0.42, 0.08, 1.0), 5.4,
        [(f_blast - 1, 0.0), (f_blast + 2, 0.96), (f_blast + 8, 0.88), (1450, 0.68), (f_blast + 24, 0.24), (f_glow_end, 0.0)],
    )
    glow_obj = bpy.data.objects.new("Swallow_Belly_Blast_Glow", _build_lobe_mesh("Swallow_Belly_Blast_Glow", 0.095, 17, (1.28, 0.92, 0.88), glow_mat))
    col.objects.link(glow_obj)
    glow_obj.parent, glow_obj.visible_shadow = blast_root, False
    for f, sc in ((f_blast, 0.52), (f_blast + 4, 1.18), (f_blast + 10, 1.24), (1450, 1.12), (f_glow_end, 0.86)):
        glow_obj.scale = Vector((sc, sc, sc))
        glow_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(glow_obj, f_blast, f_glow_end)
    ring_mat = _build_belly_glow_mat(
        "Mat_Swallow_Belly_Ring", (1.0, 0.52, 0.14, 1.0), 2.8,
        [(f_blast - 1, 0.0), (f_blast + 3, 0.78), (1450, 0.46), (f_ring_end, 0.0)], blend=0.38,
    )
    ring_obj = bpy.data.objects.new("Swallow_Belly_Puff_Ring", _build_puff_ring_mesh(ring_mat))
    col.objects.link(ring_obj)
    ring_obj.parent, ring_obj.visible_shadow = blast_root, False
    for f, sc in ((f_blast, 0.55), (f_blast + 6, 1.15), (1450, 1.32), (f_ring_end, 1.52)):
        ring_obj.scale = Vector((sc, sc, sc * 0.90))
        ring_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(ring_obj, f_blast, f_ring_end)
    rec_sm = C.target_body_recoil_at(float(f_smoke))
    mx, my, mz = C.TARGET_MOUTH_REST[0] + rec_sm[0], C.TARGET_MOUTH_REST[1] + rec_sm[1], C.TARGET_MOUTH_REST[2] + rec_sm[2]
    smoke_specs = (
        ("Swallow_Mouth_Smoke_1", 19, f_smoke, f_smoke_end - 6, 0.022, (mx - 0.014, my - 0.005, mz + 0.002), (mx - 0.145, my - 0.036, mz + 0.118), 0.30, 1.85, (32.0, -24.0, 45.0)),
        ("Swallow_Mouth_Smoke_2", 31, f_smoke + 3, f_smoke_end, 0.019, (mx - 0.008, my - 0.010, mz + 0.006), (mx - 0.105, my - 0.048, mz + 0.155), 0.26, 1.72, (-28.0, 38.0, -34.0)),
        ("Swallow_Mouth_Smoke_3", 47, f_smoke + 6, f_smoke_end, 0.016, (mx - 0.005, my + 0.004, mz + 0.000), (mx - 0.078, my - 0.016, mz + 0.102), 0.22, 1.48, (24.0, 28.0, 52.0)),
    )
    wisps: list[bpy.types.Object] = []
    for name, seed, f0, f1, rad, p0, p1, sc0, sc1, rot1 in smoke_specs:
        span = max(12, f1 - f0)
        smat = _build_mouth_smoke_mat(f"Mat_{name}", [(f0 - 1, 0.0), (f0 + 3, 0.88), (f0 + int(0.32 * span), 0.78), (f0 + int(0.68 * span), 0.36), (f1, 0.0)])
        sobj = bpy.data.objects.new(name, _build_lobe_mesh(name, rad, seed, (1.16, 0.94, 1.04), smat))
        col.objects.link(sobj)
        sobj.rotation_mode, sobj.visible_shadow = "XYZ", False
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 1450, 1468, 1490, 1520, f1}):
            if f0 <= f <= f1:
                u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
                upos, usc = math.pow(u, 0.68), math.pow(u, 0.56)
                sobj.location = Vector((C.lerp(p0[0], p1[0], upos), C.lerp(p0[1], p1[1], upos), C.lerp(p0[2], p1[2], upos)))
                sc = C.lerp(sc0, sc1, usc)
                sobj.scale = Vector((sc * 1.06, sc, sc * 0.98))
                sobj.rotation_euler = Euler((math.radians(rot1[0] * u), math.radians(rot1[1] * u), math.radians(rot1[2] * u)), "XYZ")
                sobj.keyframe_insert("location", frame=f)
                sobj.keyframe_insert("scale", frame=f)
                sobj.keyframe_insert("rotation_euler", frame=f)
        _set_visibility_window(sobj, f0, f1)
        wisps.append(sobj)
    return {"blast_root": blast_root, "belly_glow": glow_obj, "puff_ring": ring_obj, "mouth_smoke": wisps}
