"""
hg_impact_vfx.py — Beat 1C ballistic vest impact sparks, smoke puff, and debris VFX
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_fallbacks import _fallback_emissive_mat, _fallback_impact_dust
from hg_utils import _set_vis_constant, _set_visibility_window


def _build_vest_impact_vfx(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Beat 2B Vest-Impact VFX at `C.TARGET_CHEST_HIT` (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`):
      1. Hot copper/white micro-flash core right at bullet nose impact (`f_start..f_start+18`).
      2. 20 crisp radial copper/white ballistic spark needles bursting outward across YZ & rebounding -X.
      3. Subtle expanding charcoal fabric dust puff ring billowing off the Cordura vest chest.
    """
    f_start = int(C.EV["vest_chest_hit"])        # 255
    f_end = int(C.EV["vest_hit_spark_end"])      # 290
    qa_imp = {qf for qf in C.QA_KEY_FRAMES if f_start <= qf <= f_end}

    spark_mat = mats.get("impact_spark") or _fallback_emissive_mat(
        "Mat_Impact_Spark_Fallback", (1.0, 0.76, 0.30, 1.0), 16.0
    )
    dust_mat = mats.get("impact_dust") or _fallback_impact_dust()

    # Anchor moves synchronously with Officer chest recoil on Beat 2B
    vfx_root = bpy.data.objects.new("Vest_Impact_VFX_Root", None)
    vfx_root.empty_display_type = "PLAIN_AXES"
    vfx_root.empty_display_size = 0.05
    col.objects.link(vfx_root)
    root_frames = sorted(
        set(range(f_start - 1, f_end + 2, 2))
        | {f_start, f_start + 3, f_start + 9, f_start + 20, f_end}
        | qa_imp
    )
    for f in root_frames:
        rec = C.target_body_recoil_at(float(f))
        vfx_root.location = Vector((
            C.TARGET_CHEST_HIT[0] + rec[0],
            C.TARGET_CHEST_HIT[1] + rec[1],
            C.TARGET_CHEST_HIT[2] + rec[2],
        ))
        vfx_root.keyframe_insert("location", frame=f)

    # ── 1. Crisp Radial Impact Flash Core (peaks sharply on f_start..f_start+5, fades by f_start+18) ──
    bm_core = bmesh.new()
    n_rays = 10
    n_ring = n_rays * 2
    v_ctr = bm_core.verts.new((-0.008, 0.0, 0.0))
    ring_v = []
    for i in range(n_ring):
        ang = 2.0 * math.pi * i / n_ring
        rad = 0.026 if (i % 2 == 0) else 0.009
        ring_v.append(bm_core.verts.new((-0.005, rad * math.cos(ang), rad * math.sin(ang))))
    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm_core.faces.new((v_ctr, ring_v[i], ring_v[ni]))
    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
    core_mesh = bpy.data.meshes.new("Vest_Impact_Spark_Core")
    core_mesh.materials.append(spark_mat)
    bm_core.to_mesh(core_mesh)
    bm_core.free()
    core_obj = bpy.data.objects.new("Vest_Impact_Spark_Core", core_mesh)
    col.objects.link(core_obj)
    core_obj.parent = vfx_root
    core_obj.visible_shadow = False

    core_scales = [
        (f_start, 0.85),
        (f_start + 2, 1.35),
        (f_start + 3, 1.20),
        (f_start + 7, 0.72),
        (f_start + 13, 0.25),
        (min(f_end, f_start + 18), 0.01),
    ]
    for f, sc in core_scales:
        core_obj.scale = Vector((sc, sc, sc))
        core_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(core_obj, f_start, min(f_end, f_start + 18))

    # ── 2. 20 Crisp Radial Copper/White Spark Streaks (fast ballistic burst via Shape Key!) ──
    bm_sp = bmesh.new()
    spark_meta: list[tuple[Vector, Vector, float, float]] = []  # (dir_vec, start_pos, travel_dist, streak_len)
    vert_spark_id: list[int] = []

    n_sparks = 20
    for i in range(n_sparks):
        ang = 2.0 * math.pi * (i / n_sparks) + 0.19 * math.sin(i * 3.7)
        # Rebound slightly backward (-X) and radially outward in YZ plane across the vest
        rebound_x = -(0.22 + 0.34 * (0.5 + 0.5 * math.sin(i * 2.3 + 0.6)))
        dir_v = Vector((rebound_x, math.cos(ang), math.sin(ang))).normalized()
        up_ref = Vector((1.0, 0.0, 0.0))
        side1 = dir_v.cross(up_ref)
        if side1.length < 1e-4:
            side1 = Vector((0.0, 1.0, 0.0))
        side1.normalize()
        side2 = dir_v.cross(side1).normalized()

        r0 = 0.008 + 0.004 * (i % 3)
        streak_len = 0.016 + 0.018 * (0.5 + 0.5 * math.cos(i * 4.1))
        thick = 0.00095 + 0.00055 * (i % 2)
        travel = 0.065 + 0.075 * (0.5 + 0.5 * math.sin(i * 1.9 + 0.4))

        p_tail = Vector((-0.004, r0 * math.cos(ang), r0 * math.sin(ang)))
        p_mid = p_tail + dir_v * (0.42 * streak_len)
        p_head = p_tail + dir_v * streak_len

        vt = bm_sp.verts.new(p_tail)
        vm0 = bm_sp.verts.new(p_mid + side1 * thick)
        vm1 = bm_sp.verts.new(p_mid + side2 * thick)
        vm2 = bm_sp.verts.new(p_mid - side1 * thick)
        vm3 = bm_sp.verts.new(p_mid - side2 * thick)
        vh = bm_sp.verts.new(p_head)

        mids = (vm0, vm1, vm2, vm3)
        for k in range(4):
            nk = (k + 1) % 4
            bm_sp.faces.new((vt, mids[nk], mids[k]))
            bm_sp.faces.new((mids[k], mids[nk], vh))

        spark_meta.append((dir_v, p_tail, travel, streak_len))
        vert_spark_id.extend([i] * 6)

    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sp_mesh = bpy.data.meshes.new("Vest_Impact_Sparks_Streaks")
    sp_mesh.materials.append(spark_mat)
    bm_sp.to_mesh(sp_mesh)
    bm_sp.free()

    sp_obj = bpy.data.objects.new("Vest_Impact_Sparks_Streaks", sp_mesh)
    col.objects.link(sp_obj)
    sp_obj.parent = vfx_root
    sp_obj.visible_shadow = False

    sk_sp_b = sp_obj.shape_key_add(name="Basis", from_mix=False)
    sk_sp_burst = sp_obj.shape_key_add(name="Burst", from_mix=False)
    for v_idx, v in enumerate(sp_mesh.vertices):
        sid = vert_spark_id[v_idx]
        dir_v, _, travel, _ = spark_meta[sid]
        # Slight downward gravity arc as sparks fly out
        grav_z = -0.024 * (travel / 0.14)
        sk_sp_burst.data[v_idx].co = v.co + dir_v * travel + Vector((0.0, 0.0, grav_z))
    sk_sp_b.value = 1.0
    sk_sp_burst.value = 0.0

    for f in range(f_start, f_end + 1, 2):
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        # Snappy ballistic ease-out so Q5 (f_start+3) already shows dramatic 3-6cm spark spray!
        burst_val = math.pow(u, 0.42)
        sk_sp_burst.value = burst_val
        sk_sp_burst.keyframe_insert("value", frame=f)
        # Gently taper spark thickness/scale down during burn-out
        fade = 1.0 - C.smoothstep(float(f_end - 18), float(f_end), float(f))
        sc = max(0.05, 0.45 + 0.55 * fade)
        sp_obj.scale = Vector((sc, sc, sc))
        sp_obj.keyframe_insert("scale", frame=f)
    # Explicitly guarantee exact Q5 (f_start+3) & end keyframes
    for f_exact in sorted({f_start, f_start + 3, f_end} | qa_imp):
        u = C.clamp((f_exact - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        sk_sp_burst.value = math.pow(u, 0.42)
        sk_sp_burst.keyframe_insert("value", frame=f_exact)
    _set_visibility_window(sp_obj, f_start, f_end)

    # ── 3. Subtle Expanding Charcoal Fabric Dust Puff Ring (Organic Multi-Lobe Billow) ──
    bm_puff = bmesh.new()
    n_maj = 28
    n_min = 12
    r_maj = 0.022
    r_min = 0.0085
    rings_p = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        # Organic cloud puff billows around circumference
        lobe_r = 1.0 + 0.24 * math.sin(5.0 * th + 0.4) + 0.14 * math.cos(8.0 * th - 0.9)
        lobe_t = 1.0 + 0.28 * math.sin(7.0 * th + 1.2)
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rad_loc = r_min * lobe_t
            px = -0.006 + rad_loc * 0.72 * math.sin(ph)
            dr = rad_loc * math.cos(ph)
            py = (r_maj * lobe_r + dr) * math.cos(th)
            pz = (r_maj * lobe_r + dr) * math.sin(th)
            ring.append(bm_puff.verts.new((px, py, pz)))
        rings_p.append(ring)

    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            bm_puff.faces.new((rings_p[i][j], rings_p[ni][j], rings_p[ni][nj], rings_p[i][nj]))
    bmesh.ops.recalc_face_normals(bm_puff, faces=bm_puff.faces)
    puff_mesh = bpy.data.meshes.new("Vest_Impact_Fabric_Puff")
    puff_mesh.materials.append(dust_mat)
    bm_puff.to_mesh(puff_mesh)
    bm_puff.free()
    for p in puff_mesh.polygons:
        p.use_smooth = True

    puff_obj = bpy.data.objects.new("Vest_Impact_Fabric_Puff", puff_mesh)
    col.objects.link(puff_obj)
    puff_obj.parent = vfx_root
    puff_obj.visible_shadow = False

    puff_frames = sorted(
        set(range(f_start, f_end + 1, 3))
        | {f_start, f_start + 3, f_start + 10, max(f_start, f_end - 12), f_end}
        | qa_imp
    )
    for f in puff_frames:
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        eased = math.pow(u, 0.45)
        sc_yz = C.lerp(0.45, 2.25, eased)
        # Puff flattens slightly along X as it expands and dissipates at end
        dissipate = 1.0 - 0.65 * C.smoothstep(0.68, 1.0, u)
        sc_x = C.lerp(0.55, 1.35, eased) * dissipate
        puff_obj.scale = Vector((sc_x, sc_yz, sc_yz))
        puff_obj.location = Vector((-0.004 - 0.022 * eased, 0.0, 0.0))
        puff_obj.keyframe_insert("scale", frame=f)
        puff_obj.keyframe_insert("location", frame=f)
    _set_visibility_window(puff_obj, f_start, f_end)

    return {
        "root": vfx_root,
        "core": core_obj,
        "sparks": sp_obj,
        "fabric_puff": puff_obj,
    }


