"""
hg_gun_vfx.py — Explosive multi-layer muzzle flame, fiery point flash, billowing gunsmoke
plume, and ejecting 9x19mm brass shell casing for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Euler, Vector

import vest_contract as C
from hg_fallbacks import (
    _fallback_gunsmoke_puff,
    _fallback_muzzle_flame,
    _make_fading_gunsmoke_material,
)
from hg_utils import _set_fcurve_interpolation, _set_visibility_window


def _build_brass_casing(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Clean rimmed 9x19mm brass shell casing (1.65x heroic scale for crisp readability in 9:16)."""
    bm = bmesh.new()
    scale_f = 1.65
    L = 0.019 * scale_f
    R = 0.00495 * scale_f
    profile = [
        (0.0, 0.0005),
        (0.0, R),
        (0.0014 * scale_f, R),
        (0.0017 * scale_f, R * 0.86),
        (0.0029 * scale_f, R * 0.86),
        (0.0033 * scale_f, R * 0.99),
        (L, R * 0.96),
        (L, R * 0.84),
        (L * 0.25, R * 0.82),
        (L * 0.25, 0.0004),
    ]
    n_seg = 28
    rings = []
    for x_p, r_p in profile:
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            v = bm.verts.new((x_p - 0.5 * L, r_p * math.cos(ang), r_p * math.sin(ang)))
            ring.append(v)
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Brass_9mm_Casing")
    mesh.materials.append(mats["brass_casing"])
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Brass_9mm_Casing", mesh)
    col.objects.link(obj)
    return obj


def _build_muzzle_flame_vfx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    glock_outer: bpy.types.Object,
    muzzle_local: Vector,
) -> dict[str, bpy.types.Object]:
    """
    6-Frame Multi-Lobe Volumetric Muzzle Flame (`f_shot..f_shot+5`, catches Q2 `f_shot+3` AND 24fps frames!):
      1. `Muzzle_Flame_Outer_Star` (`mats["muzzle_flash"]`):
         6-wing radial fiery star blast + 6-fluted organic volumetric forward fireball plume.
      2. `Muzzle_Flame_Inner_Jet` (`mats["muzzle_flame_core"]`):
         Blazing incandescent white-gold supersonic Mach-diamond core spear + 6 inner hot darts.
    """
    f_shot = int(C.EV["gunshot"])   # 33
    f_end = f_shot + 5              # 38

    outer_mat = mats.get("muzzle_flash") or _fallback_muzzle_flame(
        "Mat_MuzzleFlash_Fallback", (1.0, 0.44, 0.06, 1.0), 16.0, 0.48
    )
    core_mat = mats.get("muzzle_flame_core") or _fallback_muzzle_flame(
        "Mat_MuzzleFlameCore_Fallback", (1.0, 0.92, 0.62, 1.0), 28.0, 0.35
    )

    flame_root = bpy.data.objects.new("Muzzle_Flame_Root", None)
    flame_root.empty_display_type = "PLAIN_AXES"
    flame_root.empty_display_size = 0.03
    col.objects.link(flame_root)
    flame_root.parent = glock_outer
    flame_root.location = muzzle_local.copy()
    flame_root.rotation_mode = "XYZ"

    # ── 1. Outer 6-Wing Volumetric Fiery Star + Fluted Forward Fireball Plume ──
    bm_out = bmesh.new()

    # 1a. Forward volumetric 6-fluted blast plume (x = 0.000 .. 0.105 m)
    plume_stations = [
        (0.000, 0.0065, 0.10),
        (0.012, 0.0185, 0.32),
        (0.028, 0.0310, 0.46),
        (0.050, 0.0335, 0.42),
        (0.074, 0.0225, 0.38),
        (0.092, 0.0105, 0.30),
        (0.106, 0.0018, 0.15),
    ]
    n_seg = 36
    rings = []
    v_back = bm_out.verts.new((-0.002, 0.0, 0.0))
    for st_idx, (xp, rp, flute_amp) in enumerate(plume_stations):
        ring = []
        twist = 0.28 * st_idx
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            lobe = (
                1.0
                + flute_amp * math.cos(6.0 * ang + twist)
                + 0.12 * math.sin(3.0 * ang - 0.5 * st_idx)
            )
            r_cur = max(0.0012, rp * lobe)
            ring.append(bm_out.verts.new((xp, r_cur * math.cos(ang), r_cur * math.sin(ang))))
        rings.append(ring)
    v_front = bm_out.verts.new((0.112, 0.0, 0.0))

    for j in range(n_seg):
        nj = (j + 1) % n_seg
        bm_out.faces.new((v_back, rings[0][nj], rings[0][j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_seg):
            nj = (j + 1) % n_seg
            bm_out.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    for j in range(n_seg):
        nj = (j + 1) % n_seg
        bm_out.faces.new((rings[-1][j], rings[-1][nj], v_front))

    # 1b. 6 Sculpted Volumetric Radial Fiery Star Wings right outside muzzle crown
    n_wings = 6
    for w_idx in range(n_wings):
        ang = 2.0 * math.pi * (w_idx / n_wings) + 0.18 * math.sin(w_idx * 1.7)
        wing_len = 0.056 + 0.012 * (0.5 + 0.5 * math.cos(w_idx * 2.3 + 0.4))
        fwd_sweep = 0.022 + 0.008 * (w_idx % 2)
        dir_r = Vector((fwd_sweep, wing_len * math.cos(ang), wing_len * math.sin(ang)))
        axis_u = dir_r.normalized()
        side_t = Vector((0.0, -math.sin(ang), math.cos(ang))).normalized()
        side_n = axis_u.cross(side_t).normalized()

        base_pt = Vector((0.008, 0.005 * math.cos(ang), 0.005 * math.sin(ang)))
        w_stations = [
            (0.00, 0.0075, 0.0065),
            (0.32, 0.0145, 0.0095),
            (0.68, 0.0105, 0.0068),
            (0.92, 0.0040, 0.0028),
        ]
        n_wseg = 8
        w_rings = []
        v_wbase = bm_out.verts.new(base_pt - axis_u * 0.003)
        for u_s, rt, rn in w_stations:
            ctr = base_pt + dir_r * u_s
            wr = []
            for j in range(n_wseg):
                ph = 2.0 * math.pi * j / n_wseg
                pt = ctr + side_t * (rt * math.cos(ph)) + side_n * (rn * math.sin(ph))
                wr.append(bm_out.verts.new(pt))
            w_rings.append(wr)
        v_wtip = bm_out.verts.new(base_pt + dir_r * 1.04)

        for j in range(n_wseg):
            nj = (j + 1) % n_wseg
            bm_out.faces.new((v_wbase, w_rings[0][nj], w_rings[0][j]))
        for k in range(len(w_rings) - 1):
            r0, r1 = w_rings[k], w_rings[k + 1]
            for j in range(n_wseg):
                nj = (j + 1) % n_wseg
                bm_out.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
        for j in range(n_wseg):
            nj = (j + 1) % n_wseg
            bm_out.faces.new((w_rings[-1][j], w_rings[-1][nj], v_wtip))

    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    outer_mesh = bpy.data.meshes.new("Muzzle_Flame_Outer_Star")
    outer_mesh.materials.append(outer_mat)
    bm_out.to_mesh(outer_mesh)
    bm_out.free()
    for p in outer_mesh.polygons:
        p.use_smooth = True

    outer_obj = bpy.data.objects.new("Muzzle_Flame_Outer_Star", outer_mesh)
    col.objects.link(outer_obj)
    outer_obj.parent = flame_root
    outer_obj.rotation_mode = "XYZ"
    outer_obj.visible_shadow = False

    # ── 2. Blazing White-Gold Supersonic Inner Core Jet + 6 Hot Inner Star Darts ──
    bm_core = bmesh.new()
    core_stations = [
        (-0.002, 0.0045),
        (0.010, 0.0125),
        (0.024, 0.0175),
        (0.040, 0.0110),  # Mach shock pinch
        (0.054, 0.0145),  # Secondary bright Mach diamond
        (0.068, 0.0068),
        (0.078, 0.0012),
    ]
    n_cseg = 24
    c_rings = []
    v_cback = bm_core.verts.new((-0.004, 0.0, 0.0))
    for xp, rp in core_stations:
        cr = []
        for j in range(n_cseg):
            ang = 2.0 * math.pi * j / n_cseg
            lobe = 1.0 + 0.14 * math.cos(6.0 * ang)
            cr.append(bm_core.verts.new((xp, rp * lobe * math.cos(ang), rp * lobe * math.sin(ang))))
        c_rings.append(cr)
    v_ctip = bm_core.verts.new((0.084, 0.0, 0.0))

    for j in range(n_cseg):
        nj = (j + 1) % n_cseg
        bm_core.faces.new((v_cback, c_rings[0][nj], c_rings[0][j]))
    for k in range(len(c_rings) - 1):
        r0, r1 = c_rings[k], c_rings[k + 1]
        for j in range(n_cseg):
            nj = (j + 1) % n_cseg
            bm_core.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    for j in range(n_cseg):
        nj = (j + 1) % n_cseg
        bm_core.faces.new((c_rings[-1][j], c_rings[-1][nj], v_ctip))

    # 6 compact white-hot inner radial darts nestled inside the outer star wings
    for w_idx in range(n_wings):
        ang = 2.0 * math.pi * (w_idx / n_wings) + 0.18 * math.sin(w_idx * 1.7)
        dart_len = 0.026 + 0.005 * (w_idx % 2)
        dir_d = Vector((0.011, dart_len * math.cos(ang), dart_len * math.sin(ang)))
        axis_u = dir_d.normalized()
        side_t = Vector((0.0, -math.sin(ang), math.cos(ang))).normalized()
        side_n = axis_u.cross(side_t).normalized()
        base_pt = Vector((0.005, 0.003 * math.cos(ang), 0.003 * math.sin(ang)))
        mid_pt = base_pt + dir_d * 0.42
        v_db = bm_core.verts.new(base_pt)
        ring_d = [
            bm_core.verts.new(mid_pt + side_t * 0.0055),
            bm_core.verts.new(mid_pt + side_n * 0.0045),
            bm_core.verts.new(mid_pt - side_t * 0.0055),
            bm_core.verts.new(mid_pt - side_n * 0.0045),
        ]
        v_dt = bm_core.verts.new(base_pt + dir_d)
        for j in range(4):
            nj = (j + 1) % 4
            bm_core.faces.new((v_db, ring_d[nj], ring_d[j]))
            bm_core.faces.new((ring_d[j], ring_d[nj], v_dt))

    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
    core_mesh = bpy.data.meshes.new("Muzzle_Flame_Inner_Jet")
    core_mesh.materials.append(core_mat)
    bm_core.to_mesh(core_mesh)
    bm_core.free()
    for p in core_mesh.polygons:
        p.use_smooth = True

    core_obj = bpy.data.objects.new("Muzzle_Flame_Inner_Jet", core_mesh)
    col.objects.link(core_obj)
    core_obj.parent = flame_root
    core_obj.rotation_mode = "XYZ"
    core_obj.visible_shadow = False

    # Dynamic 6-frame scale & fiery roll pulse across f_shot..f_shot+5 (peaking on f_shot+1..f_shot+3 for Q2 & 24fps!)
    pulse_schedule = [
        # (frame, outer_sc_xyz, core_sc_xyz, roll_deg)
        (f_shot + 0, (0.96, 0.92, 0.92), (1.12, 1.08, 1.08), 0.0),
        (f_shot + 1, (1.26, 1.24, 1.24), (1.32, 1.26, 1.26), 18.0),
        (f_shot + 2, (1.34, 1.30, 1.30), (1.22, 1.18, 1.18), -14.0),
        (f_shot + 3, (1.24, 1.20, 1.20), (1.12, 1.08, 1.08), 24.0),  # Q2 HERO (f=36)!
        (f_shot + 4, (0.90, 0.86, 0.86), (0.74, 0.70, 0.70), -10.0),
        (f_shot + 5, (0.54, 0.50, 0.50), (0.38, 0.35, 0.35), 16.0),
    ]
    for f, osc, csc, rdeg in pulse_schedule:
        outer_obj.scale = Vector(osc)
        outer_obj.rotation_euler = Euler((math.radians(rdeg), 0.0, 0.0), "XYZ")
        outer_obj.keyframe_insert("scale", frame=f)
        outer_obj.keyframe_insert("rotation_euler", frame=f)

        core_obj.scale = Vector(csc)
        core_obj.rotation_euler = Euler((math.radians(-0.7 * rdeg), 0.0, 0.0), "XYZ")
        core_obj.keyframe_insert("scale", frame=f)
        core_obj.keyframe_insert("rotation_euler", frame=f)

    for obj in (flame_root, outer_obj, core_obj):
        _set_visibility_window(obj, f_shot, f_end)

    return {"root": flame_root, "outer": outer_obj, "core": core_obj}


def _build_muzzle_flash_light(col: bpy.types.Collection) -> bpy.types.Object:
    """
    Real fiery orange Cycles point light (`Muzzle_Flash_Light`) casting warm orange firelight
    onto the P320 slide, barrel, and shooter's fingers.
    """
    f_shot = int(C.EV["gunshot"])                   # 33
    f_end = f_shot + 5                              # 38
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])  # 144

    light_data = bpy.data.lights.new(name="Muzzle_Flash_Light", type="POINT")
    light_data.color = (1.0, 0.55, 0.14)
    light_data.energy = 0.0
    light_data.shadow_soft_size = 0.045

    light_obj = bpy.data.objects.new(name="Muzzle_Flash_Light", object_data=light_data)
    col.objects.link(light_obj)
    light_obj.location = Vector((
        C.GUN_MUZZLE_POS[0] + 0.045,
        C.GUN_MUZZLE_POS[1] - 0.020,
        C.GUN_MUZZLE_POS[2] + 0.005,
    ))

    energy_keys = [
        (1, 0.0),
        (f_shot - 1, 0.0),
        (f_shot + 0, 145.0),
        (f_shot + 1, 145.0),
        (f_shot + 2, 145.0),
        (f_shot + 3, 85.0),
        (f_shot + 4, 85.0),
        (f_shot + 5, 25.0),
        (f_shot + 6, 0.0),
        (f_b1_end, 0.0),
    ]
    for f, watts in energy_keys:
        light_data.energy = watts
        light_data.keyframe_insert("energy", frame=f)
    _set_fcurve_interpolation(light_data, ("energy",), "LINEAR")
    _set_visibility_window(light_obj, f_shot, f_end)
    return light_obj
