"""
hg_swallow_blast_vfx.py — V7.2 Beat 6C Cinema Internal Belly-Blast & Wispy Smoke VFX
(`how-bulletproof-vest-works`):
  1. Real Dynamic Point Light (`Belly_Blast_PointLight`, 0->95W->0, f=1434..1464) at lower-chest vest seam.
  2. Smooth Subdiv-4 Volumetric-Style Soft Radial Heat Halo (`Belly_Internal_HeatGlow`, r=0.055m, f=1434..1464).
  3. Subtle 36-seg Expanding Shockwave Air Ripple Ring (`Alpha <= 0.18`, f=1434..1456).
  4. 4 High-Subdiv (`subdivisions=4`) Feathered Wispy Mouth Smoke Puffs (`Alpha <= 0.42`, f=1444..1524).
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

BELLY_LIGHT_BASE: tuple[float, float, float] = (0.33, -0.16, 1.18)


def _math_node(nt: Any, op: str, a: Any, b: Any, *, clamp: bool = True) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    if isinstance(a, (int, float)):
        m.inputs[0].default_value = float(a)
    else:
        nt.links.new(a, m.inputs[0])
    if isinstance(b, (int, float)):
        m.inputs[1].default_value = float(b)
    else:
        nt.links.new(b, m.inputs[1])
    return m.outputs["Value"]


def _wire_soft_feathered_alpha(
    nt: Any,
    facing_power: float,
    fade_name: str,
    fade_keys: list[tuple[int, float]],
    *,
    noise_scale: float | None = None,
    noise_detail: float = 6.0,
    noise_range: tuple[float, float, float, float] = (0.24, 0.80, 0.18, 1.0),
) -> Any:
    """Silky zero-edge alpha: pow(1 - LayerWeight.Facing, p) * (1 - Backfacing) * [Noise] * Fade."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv_f = _math_node(nt, "SUBTRACT", 1.0, lw.outputs["Facing"])
    pow_f = _math_node(nt, "POWER", inv_f, facing_power)

    # Single-shell front-face mask prevents back-face overlap seams on displaced puffs
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_mask = _math_node(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"])
    out_sock = _math_node(nt, "MULTIPLY", pow_f, front_mask)

    if noise_scale is not None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = float(noise_scale)
        noise.inputs["Detail"].default_value = float(noise_detail)
        noise.inputs["Roughness"].default_value = 0.64
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        mr_n = nt.nodes.new("ShaderNodeMapRange")
        mr_n.interpolation_type, mr_n.clamp = "SMOOTHSTEP", True
        mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = noise_range[0], noise_range[1]
        mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = noise_range[2], noise_range[3]
        nt.links.new(noise.outputs["Fac"], mr_n.inputs["Value"])
        out_sock = _math_node(nt, "MULTIPLY", out_sock, mr_n.outputs["Result"])

    fade = nt.nodes.new("ShaderNodeValue")
    fade.name = fade_name
    for f, v in fade_keys:
        fade.outputs[0].default_value = float(C.clamp(v, 0.0, 1.0))
        fade.outputs[0].keyframe_insert("default_value", frame=int(f))
    _set_fcurve_interpolation(nt, (fade_name, "default_value"), "LINEAR")
    return _math_node(nt, "MULTIPLY", out_sock, fade.outputs[0])


def _build_feathered_emission_mat(
    name: str,
    color_rgba: tuple[float, float, float, float],
    strength: float,
    facing_power: float,
    fade_name: str,
    fade_keys: list[tuple[int, float]],
    *,
    noise_scale: float | None = None,
    noise_range: tuple[float, float, float, float] = (0.24, 0.80, 0.42, 1.0),
) -> bpy.types.Material:
    """Feathered Transparent-to-Emission shader with shadow bypass (heat halo & shockwave ripple)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = color_rgba, float(strength)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha = _wire_soft_feathered_alpha(
        nt, facing_power, fade_name, fade_keys,
        noise_scale=noise_scale, noise_detail=6.0, noise_range=noise_range,
    )
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(560, 0))
    return mat


def _build_mouth_smoke_mat(name: str, fade_keys: list[tuple[int, float]]) -> bpy.types.Material:
    """True feathered wispy smoke shader: (1-Facing)^2.6 * Noise(Detail=6) * Smoke_Alpha(<=0.42)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Base Color", (0.88, 0.90, 0.94, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.95)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.02)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    alpha = _wire_soft_feathered_alpha(
        nt, 2.6, "Smoke_Alpha", fade_keys,
        noise_scale=4.8, noise_detail=6.0, noise_range=(0.22, 0.82, 0.12, 1.0),
    )
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(560, 0))
    return mat


def _finish_smooth_mesh(bm: bmesh.types.BMesh, name: str, mat: bpy.types.Material) -> bpy.types.Mesh:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_smooth_puff_mesh(
    name: str,
    radius: float,
    seed: int,
    stretch: tuple[float, float, float],
    mat: bpy.types.Material,
    disp_amp: float = 0.12,
) -> bpy.types.Mesh:
    """High-subdivision (`subdivisions=4`, smooth shaded) softly displaced organic cloud/halo sphere."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=radius)
    for v in bm.verts:
        n = v.co.normalized()
        lobe = 1.0 + disp_amp * (
            0.55 * math.sin(2.4 * n.x + 1.9 * n.y + seed * 0.7)
            + 0.32 * math.cos(3.1 * n.y - 2.5 * n.z + seed * 1.3)
            + 0.18 * math.sin(3.8 * n.z + 2.1 * n.x - seed * 0.9)
        )
        v.co = Vector((v.co.x * lobe * stretch[0], v.co.y * lobe * stretch[1], v.co.z * lobe * stretch[2]))
    return _finish_smooth_mesh(bm, name, mat)


def _build_shockwave_ring_mesh(mat: bpy.types.Material) -> bpy.types.Mesh:
    """Smooth 36-segment thin translucent shockwave air ripple ring."""
    bm, n_maj, n_min = bmesh.new(), 36, 16
    r_maj, r_min = 0.068, 0.0048
    rings = [
        [
            bm.verts.new((
                (r_maj + r_min * math.cos(2.0 * math.pi * j / n_min)) * math.cos(2.0 * math.pi * i / n_maj),
                (r_maj * 0.94 + r_min * math.cos(2.0 * math.pi * j / n_min)) * math.sin(2.0 * math.pi * i / n_maj),
                r_min * math.sin(2.0 * math.pi * j / n_min) + 0.012,
            ))
            for j in range(n_min)
        ]
        for i in range(n_maj)
    ]
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    return _finish_smooth_mesh(bm, "Swallow_Belly_Shockwave_Ring", mat)


def _build_blast_point_light(
    col: bpy.types.Collection,
    blast_root: bpy.types.Object,
    f_blast: int,
    f_glow_end: int,
) -> bpy.types.Object:
    """Real dynamic warm orange-amber POINT light (0->95W->0) illuminating vest pouches, chin & crater."""
    light_data = bpy.data.lights.new(name="Belly_Blast_PointLight", type="POINT")
    light_data.color, light_data.shadow_soft_size, light_data.energy = (1.0, 0.34, 0.05), 0.06, 0.0
    light_obj = bpy.data.objects.new(name="Belly_Blast_PointLight", object_data=light_data)
    col.objects.link(light_obj)
    light_obj.parent, light_obj.location = blast_root, Vector((0.0, 0.0, 0.0))

    for f, watts in (
        (1, 0.0), (f_blast - 1, 0.0), (f_blast, 18.0), (f_blast + 6, 95.0),
        (f_blast + 14, 95.0), (1450, 82.0), (f_blast + 22, 36.0), (f_glow_end, 0.0),
    ):
        light_data.energy = float(watts)
        light_data.keyframe_insert("energy", frame=int(f))
    _set_fcurve_interpolation(light_data, ("energy",), "LINEAR")
    _set_visibility_window(light_obj, f_blast, f_glow_end)
    return light_obj


def build_swallow_blast_vfx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> dict[str, Any]:
    """Build & animate V7.2 cinema internal belly blast (point light + soft halo + ripple) & 4 smoke wisps."""
    _ = mats
    f_blast = int(C.EV["belly_blast"])          # 1434
    f_glow_end = f_blast + 30                   # 1464
    f_ring_end = f_blast + 22                   # 1456
    f_smoke, f_smoke_end = int(C.EV["smoke_puff"]), 1524

    fwd = Vector((C.TARGET_FWD_XY[0], C.TARGET_FWD_XY[1], 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    left = up.cross(fwd).normalized()

    blast_root = bpy.data.objects.new("Swallow_Belly_Blast_Root", None)
    blast_root.empty_display_type, blast_root.empty_display_size = "PLAIN_AXES", 0.05
    blast_root.rotation_mode = "XYZ"
    blast_root.rotation_euler = Matrix((left, up, fwd)).transposed().to_euler("XYZ")
    col.objects.link(blast_root)
    for f in sorted(set(range(f_blast - 1, f_glow_end + 2, 2)) | {f_blast, 1440, 1448, 1450, f_ring_end, f_glow_end}):
        rec = C.target_body_recoil_at(float(f))
        blast_root.location = Vector((BELLY_LIGHT_BASE[0] + rec[0], BELLY_LIGHT_BASE[1] + rec[1], BELLY_LIGHT_BASE[2] + rec[2]))
        blast_root.keyframe_insert("location", frame=f)
    _set_fcurve_interpolation(blast_root, ("location",), "LINEAR")

    light_obj = _build_blast_point_light(col, blast_root, f_blast, f_glow_end)

    # Tight, smooth subdiv-4 volumetric-style radial heat halo (r=0.055m) tucked at lower-chest vest seam
    halo_mat = _build_feathered_emission_mat(
        "Mat_Belly_Internal_HeatGlow", (1.0, 0.40, 0.06, 1.0), 3.8, 3.2, "HeatHalo_Fade",
        [(f_blast - 1, 0.0), (f_blast + 4, 0.68), (f_blast + 12, 0.74), (1450, 0.56), (f_blast + 22, 0.22), (f_glow_end, 0.0)],
        noise_scale=6.8, noise_range=(0.24, 0.80, 0.42, 1.0),
    )
    halo_mesh = _build_smooth_puff_mesh("Belly_Internal_HeatGlow", 0.055, 17, (1.06, 0.94, 0.92), halo_mat, disp_amp=0.05)
    glow_obj = bpy.data.objects.new("Belly_Internal_HeatGlow", halo_mesh)
    col.objects.link(glow_obj)
    glow_obj.parent, glow_obj.visible_shadow = blast_root, False
    glow_obj.location = Vector((0.0, 0.024, 0.004))
    for f, sc in ((f_blast, 0.48), (f_blast + 6, 1.00), (f_blast + 14, 0.98), (1450, 0.90), (f_glow_end, 0.62)):
        glow_obj.scale = Vector((sc, sc, sc))
        glow_obj.keyframe_insert("scale", frame=f)
    _set_fcurve_interpolation(glow_obj, ("scale",), "LINEAR")
    _set_visibility_window(glow_obj, f_blast, f_glow_end)

    # Subtle 36-seg warm-white expanding shockwave air ripple ring (Alpha <= 0.18, 1434..1456)
    ring_mat = _build_feathered_emission_mat(
        "Mat_Belly_Shockwave_Ring", (1.0, 0.93, 0.82, 1.0), 1.65, 2.4, "ShockRing_Alpha",
        [(f_blast - 1, 0.0), (f_blast + 3, 0.18), (f_blast + 10, 0.16), (1450, 0.11), (f_ring_end, 0.0)],
        noise_scale=None,
    )
    ring_obj = bpy.data.objects.new("Swallow_Belly_Shockwave_Ring", _build_shockwave_ring_mesh(ring_mat))
    col.objects.link(ring_obj)
    ring_obj.parent, ring_obj.visible_shadow = blast_root, False
    ring_obj.location = Vector((0.0, 0.045, 0.0))
    for f, sc in ((f_blast, 0.48), (f_blast + 8, 1.12), (1450, 1.46), (f_ring_end, 1.72)):
        ring_obj.scale = Vector((sc, sc, 1.0))
        ring_obj.keyframe_insert("scale", frame=f)
    _set_fcurve_interpolation(ring_obj, ("scale",), "LINEAR")
    _set_visibility_window(ring_obj, f_blast, f_ring_end)

    # 4 high-subdiv (subdivisions=4) softly displaced feathered wispy mouth smoke puffs (1444..1524)
    rec_sm = C.target_body_recoil_at(float(f_smoke))
    mx, my, mz = C.TARGET_MOUTH_REST[0] + rec_sm[0], C.TARGET_MOUTH_REST[1] + rec_sm[1], C.TARGET_MOUTH_REST[2] + rec_sm[2]
    smoke_specs = (
        ("Swallow_Mouth_Smoke_1", 19, f_smoke, f_smoke_end - 8, 0.021, (mx - 0.015, my - 0.006, mz + 0.002), (mx - 0.155, my - 0.044, mz + 0.132), 0.34, 1.92, (28.0, -22.0, 44.0), 0.40),
        ("Swallow_Mouth_Smoke_2", 31, f_smoke + 2, f_smoke_end, 0.019, (mx - 0.010, my - 0.009, mz + 0.005), (mx - 0.118, my - 0.056, mz + 0.166), 0.28, 1.78, (-24.0, 34.0, -32.0), 0.38),
        ("Swallow_Mouth_Smoke_3", 47, f_smoke + 5, f_smoke_end, 0.017, (mx - 0.007, my - 0.003, mz + 0.001), (mx - 0.092, my - 0.028, mz + 0.120), 0.24, 1.56, (20.0, 26.0, 42.0), 0.34),
        ("Swallow_Mouth_Smoke_4", 61, f_smoke + 9, f_smoke_end, 0.014, (mx - 0.004, my - 0.005, mz - 0.001), (mx - 0.064, my - 0.022, mz + 0.088), 0.22, 1.34, (-18.0, -20.0, 30.0), 0.30),
    )
    wisps: list[bpy.types.Object] = []
    for idx, (name, seed, f0, f1, rad, p0, p1, sc0, sc1, rot1, peak_a) in enumerate(smoke_specs):
        span = max(12, f1 - f0)
        fade_k = [(f0 - 1, 0.0), (f0 + 4, peak_a), (f0 + int(0.35 * span), peak_a * 0.88), (f0 + int(0.70 * span), peak_a * 0.42), (f1, 0.0)]
        smat = _build_mouth_smoke_mat(f"Mat_{name}", fade_k)
        sobj = bpy.data.objects.new(name, _build_smooth_puff_mesh(name, rad, seed, (1.12, 0.96, 1.04), smat, disp_amp=0.14))
        col.objects.link(sobj)
        sobj.rotation_mode, sobj.visible_shadow = "XYZ", False
        curl_sign = 1.0 if idx % 2 == 0 else -1.0
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 1450, 1468, 1490, 1520, f1}):
            if f0 <= f <= f1:
                u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
                upos, usc = math.pow(u, 0.68), math.pow(u, 0.56)
                curl_y = curl_sign * 0.009 * math.sin(math.pi * u)
                curl_z = 0.012 * math.sin(math.pi * u)
                sobj.location = Vector((C.lerp(p0[0], p1[0], upos), C.lerp(p0[1], p1[1], upos) + curl_y, C.lerp(p0[2], p1[2], upos) + curl_z))
                sc = C.lerp(sc0, sc1, usc)
                sobj.scale = Vector((sc * 1.05, sc, sc * 0.98))
                sobj.rotation_euler = Euler((math.radians(rot1[0] * u), math.radians(rot1[1] * u), math.radians(rot1[2] * u)), "XYZ")
                sobj.keyframe_insert("location", frame=f)
                sobj.keyframe_insert("scale", frame=f)
                sobj.keyframe_insert("rotation_euler", frame=f)
        _set_fcurve_interpolation(sobj, ("location", "scale", "rotation_euler"), "LINEAR")
        _set_visibility_window(sobj, f0, f1)
        wisps.append(sobj)

    return {"blast_root": blast_root, "blast_light": light_obj, "belly_glow": glow_obj, "puff_ring": ring_obj, "mouth_smoke": wisps}
