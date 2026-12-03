"""
hg_impact_vfx.py — Beat 2B ballistic vest impact VFX for `how-bulletproof-vest-works`:
  1. Tight hot copper/white flash core at the impact crater seam (`f=255..272`).
  2. 22 crisp radial copper/white ballistic spark needles bursting outside the bullet.
  3. 24 radial nylon/Kevlar debris micro-shreds (black Cordura + golden aramid fibers).
  4. Ultra-wispy translucent expanding shockwave smoke halo (`Alpha <= 0.25`, expanding
     cleanly outside the bullet silhouette with zero shadow casting).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_fallbacks import _fallback_emissive_mat
from hg_utils import _set_fcurve_interpolation, _set_visibility_window


def _finalize_vfx_mesh(
    bm: bmesh.types.BMesh,
    name: str,
    mat_list: tuple[bpy.types.Material, ...],
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    smooth: bool = False,
) -> tuple[bpy.types.Object, bpy.types.Mesh]:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = parent
    obj.visible_shadow = False
    return obj, mesh


def _build_debris_mat(
    name: str, rgba: tuple[float, float, float, float], roughness: float
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_wispy_shockwave_halo_mat(f_start: int, f_end: int) -> bpy.types.Material:
    """Ultra-wispy shockwave smoke halo (`Alpha <= 0.25`, Fresnel*Noise + shadow bypass)."""
    name = "Mat_Impact_Shockwave_Halo"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.44, 0.47, 0.52, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.02
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    mr_fres = nt.nodes.new("ShaderNodeMapRange")
    mr_fres.interpolation_type = "SMOOTHSTEP"
    mr_fres.clamp = True
    mr_fres.inputs["From Min"].default_value = 0.0
    mr_fres.inputs["From Max"].default_value = 0.72
    mr_fres.inputs["To Min"].default_value = 0.25
    mr_fres.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Fresnel"], mr_fres.inputs["Value"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr_noise = nt.nodes.new("ShaderNodeMapRange")
    mr_noise.interpolation_type = "SMOOTHSTEP"
    mr_noise.clamp = True
    mr_noise.inputs["From Min"].default_value = 0.28
    mr_noise.inputs["From Max"].default_value = 0.78
    mr_noise.inputs["To Min"].default_value = 0.12
    mr_noise.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], mr_noise.inputs["Value"])

    m_wisp = nt.nodes.new("ShaderNodeMath")
    m_wisp.operation = "MULTIPLY"
    m_wisp.use_clamp = True
    nt.links.new(mr_fres.outputs["Result"], m_wisp.inputs[0])
    nt.links.new(mr_noise.outputs["Result"], m_wisp.inputs[1])

    fade_val = nt.nodes.new("ShaderNodeValue")
    fade_val.name = "Halo_Fade"
    for f, av in (
        (f_start, 0.75), (f_start + 3, 1.00), (f_start + 12, 0.72),
        (max(f_start + 18, f_end - 8), 0.28), (f_end, 0.0),
    ):
        fade_val.outputs[0].default_value = float(av)
        fade_val.outputs[0].keyframe_insert("default_value", frame=int(f))
    _set_fcurve_interpolation(nt, ("Halo_Fade", "default_value"), "LINEAR")

    m_alpha = nt.nodes.new("ShaderNodeMath")
    m_alpha.operation = "MULTIPLY"
    m_alpha.use_clamp = True
    nt.links.new(m_wisp.outputs["Value"], m_alpha.inputs[0])
    nt.links.new(fade_val.outputs[0], m_alpha.inputs[1])

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_alpha.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_debris_shreds(
    col: bpy.types.Collection,
    vfx_root: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    f_start: int,
    f_end: int,
    qa_imp: set[int],
) -> bpy.types.Object:
    """24 crisp radial Cordura nylon & golden Kevlar micro-shreds bursting outside crater rim."""
    nylon_mat = mats.get("nylon") or _build_debris_mat("Mat_Debris_Cordura", (0.016, 0.018, 0.022, 1.0), 0.82)
    kevlar_mat = (
        mats.get("kevlar_strand")
        or mats.get("kevlar_1")
        or _build_debris_mat("Mat_Debris_Aramid", (0.64, 0.40, 0.04, 1.0), 0.56)
    )

    bm = bmesh.new()
    shred_meta: list[tuple[Vector, float, Vector]] = []
    vert_sid: list[int] = []
    vert_end: list[float] = []
    n_shreds = 24
    for i in range(n_shreds):
        ang = 2.0 * math.pi * (i / n_shreds) + 0.14 * math.sin(i * 4.3 + 0.5)
        is_kev = (i % 2 == 1)
        dir_v = Vector((-(0.18 + 0.30 * (0.5 + 0.5 * math.cos(i * 2.9 + 0.8))), math.cos(ang), math.sin(ang))).normalized()
        s1 = dir_v.cross(Vector((1.0, 0.0, 0.0)))
        s1 = Vector((0.0, 1.0, 0.0)) if s1.length < 1e-4 else s1.normalized()
        s2 = dir_v.cross(s1).normalized()

        r0 = 0.0158 + 0.0052 * (0.5 + 0.5 * math.sin(i * 3.1))
        sh_len = (0.0060 + 0.0050 * (0.5 + 0.5 * math.cos(i * 2.3))) if is_kev else (0.0042 + 0.0038 * (0.5 + 0.5 * math.sin(i * 5.1)))
        sh_w = 0.00085 if is_kev else (0.0014 + 0.0007 * (i % 2))
        travel = 0.058 + 0.074 * (0.5 + 0.5 * math.sin(i * 1.7 + 1.1))

        p0 = Vector((0.001 - 0.003 * (i % 2), r0 * math.cos(ang), r0 * math.sin(ang)))
        p1 = p0 + dir_v * (0.52 * sh_len) + s2 * (0.0012 * math.sin(i * 2.1))
        p2 = p0 + dir_v * sh_len + s1 * (0.0014 * math.cos(i * 3.3))
        v0, v5 = bm.verts.new(p0), bm.verts.new(p2)
        mids = (
            bm.verts.new(p1 + s1 * sh_w + s2 * 0.00045), bm.verts.new(p1 - s1 * sh_w + s2 * 0.00045),
            bm.verts.new(p1 - s1 * sh_w - s2 * 0.00045), bm.verts.new(p1 + s1 * sh_w - s2 * 0.00045),
        )
        m_idx = 1 if is_kev else 0
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((v0, mids[nk], mids[k])).material_index = m_idx
            bm.faces.new((mids[k], mids[nk], v5)).material_index = m_idx
        shred_meta.append((dir_v, travel, (s1 * math.sin(i * 2.7) + s2 * math.cos(i * 1.9)) * 0.0045))
        vert_sid.extend([i] * 6)
        vert_end.extend([-1.0, 0.0, 0.0, 0.0, 0.0, 1.0])

    obj, mesh = _finalize_vfx_mesh(bm, "Vest_Impact_Debris_Shreds", (nylon_mat, kevlar_mat), col, vfx_root)
    sk_b = obj.shape_key_add(name="Basis", from_mix=False)
    sk_e = obj.shape_key_add(name="Burst", from_mix=False)
    for v_idx, v in enumerate(mesh.vertices):
        dir_v, travel, tumble = shred_meta[vert_sid[v_idx]]
        sk_e.data[v_idx].co = v.co + dir_v * travel + Vector((0.0, 0.0, -0.028 * (travel / 0.13))) + tumble * vert_end[v_idx]
    sk_b.value, sk_e.value = 1.0, 0.0

    for f in sorted(set(range(f_start, f_end + 1, 2)) | {f_start, f_start + 3, f_end} | qa_imp):
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        sk_e.value = math.pow(u, 0.48)
        sk_e.keyframe_insert("value", frame=f)
    _set_visibility_window(obj, f_start, f_end)
    return obj


def _build_shockwave_halo(
    col: bpy.types.Collection,
    vfx_root: bpy.types.Object,
    f_start: int,
    f_end: int,
    qa_imp: set[int],
) -> bpy.types.Object:
    """Thin expanding gossamer shockwave smoke halo staying strictly OUTSIDE bullet silhouette."""
    halo_mat = _build_wispy_shockwave_halo_mat(f_start, f_end)
    bm = bmesh.new()
    n_seg = 36
    rings = []
    for r_base, x_off in ((0.0250, 0.0028), (0.0315, 0.0008), (0.0385, 0.0014), (0.0445, 0.0032)):
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            rr = r_base * (1.0 + 0.07 * math.sin(6.0 * th + 0.5) + 0.04 * math.cos(11.0 * th - 0.8))
            ring.append(bm.verts.new((x_off + 0.0012 * math.sin(5.0 * th), rr * math.cos(th), rr * math.sin(th))))
        rings.append(ring)
    for rk in range(len(rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((rings[rk][i], rings[rk + 1][i], rings[rk + 1][ni], rings[rk][ni]))

    obj, _ = _finalize_vfx_mesh(bm, "Vest_Impact_Shockwave_Halo", (halo_mat,), col, vfx_root, smooth=True)
    for f in sorted(set(range(f_start, f_end + 1, 3)) | {f_start, f_start + 3, f_start + 10, f_end} | qa_imp):
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        eased = math.pow(u, 0.50)
        sc_yz = C.lerp(0.88, 2.60, eased)
        obj.scale = Vector((1.0, sc_yz, sc_yz))
        obj.location = Vector((0.003 - 0.008 * eased, 0.0, 0.0))
        obj.keyframe_insert("scale", frame=f)
        obj.keyframe_insert("location", frame=f)
    _set_visibility_window(obj, f_start, f_end)
    return obj


def _build_vest_impact_vfx(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """Build crisp Beat 2B impact VFX at `C.TARGET_CHEST_HIT` with zero bullet occlusion."""
    f_start = int(C.EV["vest_chest_hit"])        # 255
    f_end = int(C.EV["vest_hit_spark_end"])      # 292
    f_flash_end = min(f_end, f_start + 17)       # 272
    qa_imp = {qf for qf in C.QA_KEY_FRAMES if f_start <= qf <= f_end}
    spark_mat = mats.get("impact_spark") or _fallback_emissive_mat("Mat_Impact_Spark_Fallback", (1.0, 0.76, 0.30, 1.0), 16.0)

    vfx_root = bpy.data.objects.new("Vest_Impact_VFX_Root", None)
    vfx_root.empty_display_type = "PLAIN_AXES"
    vfx_root.empty_display_size = 0.05
    col.objects.link(vfx_root)
    for f in sorted(set(range(f_start - 1, f_end + 2, 2)) | {f_start, f_start + 3, f_flash_end, f_end} | qa_imp):
        rec = C.target_body_recoil_at(float(f))
        vfx_root.location = Vector((C.TARGET_CHEST_HIT[0] + rec[0], C.TARGET_CHEST_HIT[1] + rec[1], C.TARGET_CHEST_HIT[2] + rec[2]))
        vfx_root.keyframe_insert("location", frame=f)

    # 1. Brief Hot Flash Core right at crater impact seam (`f=255..272`)
    bm_core = bmesh.new()
    v_ctr = bm_core.verts.new((0.002, 0.0, 0.0))
    ring_v = [
        bm_core.verts.new((0.001, (0.022 if i % 2 == 0 else 0.009) * math.cos(2.0 * math.pi * i / 20),
                           (0.022 if i % 2 == 0 else 0.009) * math.sin(2.0 * math.pi * i / 20)))
        for i in range(20)
    ]
    for i in range(20):
        bm_core.faces.new((v_ctr, ring_v[i], ring_v[(i + 1) % 20]))
    core_obj, _ = _finalize_vfx_mesh(bm_core, "Vest_Impact_Spark_Core", (spark_mat,), col, vfx_root)
    for f, sc in ((f_start, 0.90), (f_start + 2, 1.30), (f_start + 4, 1.05), (f_start + 8, 0.58), (f_start + 13, 0.22), (f_flash_end, 0.01)):
        core_obj.scale = Vector((sc, sc, sc))
        core_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(core_obj, f_start, f_flash_end)

    # 2. 22 Sharp Radial Copper/White Ballistic Spark Needles
    bm_sp = bmesh.new()
    spark_meta: list[tuple[Vector, float]] = []
    vert_sid: list[int] = []
    for i in range(22):
        ang = 2.0 * math.pi * (i / 22.0) + 0.17 * math.sin(i * 3.7)
        dir_v = Vector((-(0.22 + 0.32 * (0.5 + 0.5 * math.sin(i * 2.3 + 0.6))), math.cos(ang), math.sin(ang))).normalized()
        s1 = dir_v.cross(Vector((1.0, 0.0, 0.0)))
        s1 = Vector((0.0, 1.0, 0.0)) if s1.length < 1e-4 else s1.normalized()
        s2 = dir_v.cross(s1).normalized()
        r0 = 0.0145 + 0.0045 * (i % 3)
        slen = 0.015 + 0.017 * (0.5 + 0.5 * math.cos(i * 4.1))
        thick = 0.00085 + 0.00045 * (i % 2)
        travel = 0.068 + 0.078 * (0.5 + 0.5 * math.sin(i * 1.9 + 0.4))
        p_t = Vector((-0.001, r0 * math.cos(ang), r0 * math.sin(ang)))
        p_m, p_h = p_t + dir_v * (0.42 * slen), p_t + dir_v * slen
        vt, vh = bm_sp.verts.new(p_t), bm_sp.verts.new(p_h)
        mids = (bm_sp.verts.new(p_m + s1 * thick), bm_sp.verts.new(p_m + s2 * thick),
                bm_sp.verts.new(p_m - s1 * thick), bm_sp.verts.new(p_m - s2 * thick))
        for k in range(4):
            nk = (k + 1) % 4
            bm_sp.faces.new((vt, mids[nk], mids[k]))
            bm_sp.faces.new((mids[k], mids[nk], vh))
        spark_meta.append((dir_v, travel))
        vert_sid.extend([i] * 6)

    sp_obj, sp_mesh = _finalize_vfx_mesh(bm_sp, "Vest_Impact_Sparks_Streaks", (spark_mat,), col, vfx_root)
    sk_b = sp_obj.shape_key_add(name="Basis", from_mix=False)
    sk_e = sp_obj.shape_key_add(name="Burst", from_mix=False)
    for v_idx, v in enumerate(sp_mesh.vertices):
        dir_v, travel = spark_meta[vert_sid[v_idx]]
        sk_e.data[v_idx].co = v.co + dir_v * travel + Vector((0.0, 0.0, -0.024 * (travel / 0.14)))
    sk_b.value, sk_e.value = 1.0, 0.0
    for f in sorted(set(range(f_start, f_end + 1, 2)) | {f_start, f_start + 3, f_end} | qa_imp):
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        sk_e.value = math.pow(u, 0.42)
        sk_e.keyframe_insert("value", frame=f)
        sc = max(0.05, 0.45 + 0.55 * (1.0 - C.smoothstep(float(f_end - 18), float(f_end), float(f))))
        sp_obj.scale = Vector((sc, sc, sc))
        sp_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(sp_obj, f_start, f_end)

    shreds_obj = _build_debris_shreds(col, vfx_root, mats, f_start, f_end, qa_imp)
    halo_obj = _build_shockwave_halo(col, vfx_root, f_start, f_end, qa_imp)
    return {"root": vfx_root, "core": core_obj, "sparks": sp_obj, "debris_shreds": shreds_obj, "shockwave_halo": halo_obj}
