"""
hg_bullets.py — Round-nose 9mm FMJ bullet mesh, Beat 1-6 ballistic trajectories,
and mushrooming deformation for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_impact_vfx import _build_vest_impact_vfx
from hg_utils import _set_fcurve_interpolation, _set_vis_constant, _set_visibility_window


def _create_round_nose_9mm_bullet_mesh(
    name: str,
    mat: bpy.types.Material,
    scale_mult: float = 2.15,
    with_mushroom_keys: bool = False,
) -> bpy.types.Object:
    """
    Create an exact smooth round-curved 9x19mm FMJ copper bullet pointing +X:
      - Origin sits at the NOSE TIP (x=0.0) so impact X coordinates are 0.000mm exact!
      - Rear flat beveled base sits at x = -length.
      - Optional Shape Keys (`Mushroom_Mid`, `Mushroom_Flat`) morph the front half into
        an organic flattened copper flower-pancake matching @zackdfilms macro reference!
    """
    L = 0.0156 * scale_mult   # Real 9mm FMJ length 15.6mm * heroic macro scale
    R = 0.00451 * scale_mult  # Real 9mm FMJ radius 4.51mm * heroic macro scale

    n_theta = 48
    s_vals = [0.0, 0.015, 0.05] + [0.08 + 0.92 * (i / 28.0) for i in range(1, 29)]

    def _profile_radius(s: float) -> tuple[float, float]:
        if s <= 0.015:
            return (-L, R * 0.86)
        if s <= 0.05:
            u = (s - 0.015) / 0.035
            return (-L * (1.0 - s), R * (0.86 + 0.14 * u))
        if s <= 0.44:
            return (-L * (1.0 - s), R)
        u = (s - 0.44) / 0.56
        r = R * math.sqrt(max(0.0, 1.0 - u * u))
        return (-L * (1.0 - s), max(0.00018 * scale_mult, r))

    bm = bmesh.new()
    rings = []
    v_base_center = bm.verts.new((-L, 0.0, 0.0))
    for s in s_vals:
        x_p, r_p = _profile_radius(s)
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            ring.append(bm.verts.new((x_p, r_p * math.cos(th), r_p * math.sin(th))))
        rings.append(ring)
    v_tip_center = bm.verts.new((0.0, 0.0, 0.0))

    r_first = rings[0]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((v_base_center, r_first[nj], r_first[j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_theta):
            nj = (j + 1) % n_theta
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    r_last = rings[-1]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((r_last[j], r_last[nj], v_tip_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)

    if with_mushroom_keys:
        sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
        sk_mid = obj.shape_key_add(name="Mushroom_Mid", from_mix=False)
        sk_flat = obj.shape_key_add(name="Mushroom_Flat", from_mix=False)

        for idx, v in enumerate(mesh.vertices):
            co = v.co.copy()
            s = C.clamp(1.0 + co.x / L, 0.0, 1.0)
            rad = math.hypot(co.y, co.z)
            th = math.atan2(co.z, co.y)

            lobe = (
                1.0
                + 0.19 * math.sin(5.0 * th + 0.35)
                + 0.12 * math.cos(7.0 * th - 0.70)
                + 0.09 * math.sin(3.0 * th + 1.10)
            )
            ripple = 0.0005 * scale_mult * math.sin(9.0 * th + s * 10.0)

            # Mushroom_Mid (early flattening at Layer 3)
            if s > 0.45:
                u = (s - 0.45) / 0.55
                new_x = C.lerp(co.x, -0.20 * L, u * 0.65)
                flare = 1.0 + 0.52 * math.sin(u * math.pi * 0.85) * (0.85 + 0.15 * lobe)
                sk_mid.data[idx].co = Vector((new_x, co.y * flare, co.z * flare))
            else:
                sk_mid.data[idx].co = Vector((co.x * 0.90, co.y, co.z))

            # Mushroom_Flat (full iconic copper mushroom flower-pancake)
            if s <= 0.36:
                new_x = -L * (0.58 - 0.24 * (s / 0.36))
                sk_flat.data[idx].co = Vector((new_x, co.y * 1.03, co.z * 1.03))
            else:
                u = (s - 0.36) / 0.64
                curl_back = -0.14 * L * math.sin(u * math.pi) * (0.4 + 0.6 * u)
                new_x = C.lerp(-0.34 * L, -0.015 * L, math.pow(u, 0.45)) + curl_back + ripple
                bell = math.sin(min(1.0, u * 1.15) * math.pi * 0.78)
                target_r = R * (1.03 + 1.48 * bell * lobe)
                if rad > 1e-6:
                    scale_r = target_r / rad
                    sk_flat.data[idx].co = Vector((new_x, co.y * scale_r, co.z * scale_r))
                else:
                    sk_flat.data[idx].co = Vector((-0.012 * L, 0.0, 0.0))

        sk_basis.value = 1.0
        sk_mid.value = 0.0
        sk_flat.value = 0.0

    return obj




def build_bullets(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Build ALL V5 30.0s Cinema Master BIG heroic bullets + Beat 2B Vest-Impact VFX:
      1. `Bullet_9mm_Stage1` (`scale_mult=2.85`): P320 exit -> bullet-tail chase -> direct vest hit
         (`EV["gunshot"]..BEATS["beat2_bullet_hit"][1]`).
      2. `_build_vest_impact_vfx`: crisp radial copper/white sparks + expanding charcoal fabric puff
         (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`).
      3. `Bullet_9mm_Stage2_Hero` (`scale_mult=2.15`): VISIBLE & poised spinning right in front of Layer 1
         at `(layer1_x(f) - 0.048, oy, oz)` during Beat 3 (`s2_0..b3_1`), then driving seamlessly into L1
         (`b3_1+1..EV["hit_l1"]`) and progressively mushrooming across all 6 vest layers (`b3_1+1..s2_1`).
      4. `Bullet_9mm_Heroic_Beat6` (`scale_mult=2.20`, `Mushroom_Flat=1.0`): Beat 6 vest lodged -> pluck -> throw
         (`BEATS["beat6_hero_throw"][0]..EV["slug_throw_end"]`).
    """
    f_shot = int(C.EV["gunshot"])                               # 33
    f_1a_end = int(C.SUB_SHOTS["1A_gun_aim_fire"][1])           # 54
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])              # 144
    f_2a_end = int(C.SUB_SHOTS["2A_bullet_spin"][1])            # 238
    f_vest_hit = int(C.EV["vest_chest_hit"])                    # 255
    s1_1 = int(C.BEATS["beat2_bullet_hit"][1])                  # 294

    s2_0 = int(C.BEATS["beat3_layers_labels"][0])               # 295
    b3_1 = int(C.BEATS["beat3_layers_labels"][1])               # 582
    b4_0 = int(C.BEATS["beat4_tear_mushroom"][0])               # 583
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])                   # 854
    b4c_0, b4c_1 = C.SUB_SHOTS["4C_mushroom_cu"]                # 855, 954
    b5_0 = int(C.BEATS["beat5_net_stop"][0])                    # 955
    s2_1 = int(C.BEATS["beat5_net_stop"][1])                    # 1260

    b6_0 = int(C.BEATS["beat6_hero_throw"][0])                  # 1261
    f_throw_end = int(C.EV["slug_throw_end"])                   # 1655

    # 1. Stage 1 BIG 2.85x clean spinning copper 9mm bullet (Beat 1A..Beat 2B — Shots Q2, Q3, Q4, Q5!)
    b1 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Stage1",
        mats["copper_clean"],
        scale_mult=2.85,
        with_mushroom_keys=False,
    )
    col.objects.link(b1)
    b1.rotation_mode = "XYZ"
    s1_frames = sorted(
        set(range(f_shot, s1_1 + 1, 2))
        | set(range(f_shot, f_1a_end + 2))
        | set(range(max(f_shot, f_vest_hit - 7), s1_1 + 1))
        | {f_shot + 3, f_1a_end, f_b1_end, f_2a_end, f_vest_hit, f_vest_hit + 3, s1_1}
        | {qf for qf in C.QA_KEY_FRAMES if f_shot <= qf <= s1_1}
    )
    for f in s1_frames:
        x, y, z, spin = C.stage1_bullet_world_at(float(f))
        b1.location = Vector((x, y, z))
        b1.rotation_euler = Euler((math.radians(spin), 0.0, 0.0), "XYZ")
        b1.keyframe_insert("location", frame=f)
        b1.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(b1, f_shot, s1_1)

    # 1b. Beat 2B Direct Vest-Impact Sparks + Fabric Dust Ring (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`)
    impact_vfx = _build_vest_impact_vfx(col, mats)

    # 2. Stage 2 BIG 2.15x copper 9mm bullet — POISED in front of L1 during Beat 3 (`s2_0..b3_1`),
    #    driving seamlessly into L1 (`b4_0..EV["hit_l1"]`) & mushrooming through all 6 vest layers (`b4_0..s2_1`)!
    b2 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Stage2_Hero",
        mats["copper_mushroom"],
        scale_mult=2.15,
        with_mushroom_keys=True,
    )
    col.objects.link(b2)
    b2.rotation_mode = "XYZ"
    sks = b2.data.shape_keys.key_blocks
    oy_s2, oz_s2 = C.STAGE2_IMPACT_YZ
    f_hit_l1 = int(C.EV["hit_l1"])  # 628
    x_poised_b3_end = C.layer_world_x_at(0, float(b3_1)) - 0.048
    x_hit_l1 = float(C.stage2_bullet_state_at(float(f_hit_l1))["x"])

    s2_ev_frames = {
        int(v) for v in C.EV.values() if s2_0 <= int(v) <= s2_1
    } | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    s2_frames = sorted(
        set(range(s2_0, b4_0, 4))
        | set(range(b4_0, s2_1 + 1, 3))
        | {
            s2_0, b3_1, b4_0, int(C.SUB_SHOTS["3A_layers_open"][1]),
            int(C.SUB_SHOTS["4A_tear_l1_l2"][1]), b4b_1, b4c_0, b4c_1,
            b5_0, int(C.SUB_SHOTS["5A_net_stretch"][1]), s2_1,
        }
        | s2_ev_frames
    )
    for f in s2_frames:
        st = C.stage2_bullet_state_at(float(f))
        if f <= b3_1:
            # Hovering & spinning dramatically 4.8cm in front of Layer 1 while vest layers open behind it!
            bx = C.layer_world_x_at(0, float(f)) - 0.048
            by, bz = oy_s2, oz_s2
            # Smooth slow-mo forward spin arriving cleanly at 0.0 deg at b3_1 (0.000 deg jump into Beat 4!)
            spin_deg = (float(f) - float(b3_1)) * 10.0
            mush_mid_v = 0.0
            mush_flat_v = 0.0
        elif f < f_hit_l1:
            # Seamless ballistic surge from exact poised b3_1 X straight into Layer 1 nose strike at EV["hit_l1"]!
            u_in = (float(f) - float(b3_1)) / max(1.0, float(f_hit_l1 - b3_1))
            bx = C.lerp(x_poised_b3_end, x_hit_l1, u_in)
            by, bz = float(st["y"]), float(st["z"])
            spin_deg = float(st["spin_deg"])
            mush_mid_v = float(st["mush_mid"]) * (1.0 - float(st["mush_flat"]))
            mush_flat_v = float(st["mush_flat"])
        else:
            bx, by, bz = float(st["x"]), float(st["y"]), float(st["z"])
            spin_deg = float(st["spin_deg"])
            mush_mid_v = float(st["mush_mid"]) * (1.0 - float(st["mush_flat"]))
            mush_flat_v = float(st["mush_flat"])

        b2.location = Vector((bx, by, bz))
        b2.rotation_euler = Euler((math.radians(spin_deg), 0.0, 0.0), "XYZ")
        b2.keyframe_insert("location", frame=f)
        b2.keyframe_insert("rotation_euler", frame=f)

        sks["Mushroom_Mid"].value = mush_mid_v
        sks["Mushroom_Flat"].value = mush_flat_v
        sks["Mushroom_Mid"].keyframe_insert("value", frame=f)
        sks["Mushroom_Flat"].keyframe_insert("value", frame=f)
    _set_visibility_window(b2, s2_0, s2_1)

    # 3. Beat 6 BIG 2.20x Heroic Flattened Copper Slug (lodged -> plucked -> heroically flicked!)
    b6 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Heroic_Beat6",
        mats["copper_mushroom"],
        scale_mult=2.20,
        with_mushroom_keys=True,
    )
    col.objects.link(b6)
    b6.data.shape_keys.key_blocks["Mushroom_Flat"].value = 1.0
    b6.rotation_mode = "XYZ"
    b6.rotation_euler = Euler((0.0, 0.0, math.radians(26.0)), "XYZ")
    f_punch = int(C.EV["defender_punch"])
    f_pluck = int(C.EV["slug_pluck"])
    f_flick = int(C.EV["slug_flick"])
    # Default lodged animation (overridden with exact 0.000mm fingertip anchor by attach_beat6_heroic_slug_handoff)
    for f in sorted({b6_0, f_punch, f_punch + 15, f_punch + 35, int(C.SUB_SHOTS["6A_vest_punch"][1]), f_pluck - 1, f_flick, f_throw_end}):
        rec = C.target_body_recoil_at(float(f))
        b6.location = Vector((
            C.TARGET_CHEST_HIT[0] + rec[0],
            C.TARGET_CHEST_HIT[1] + rec[1],
            C.TARGET_CHEST_HIT[2] + rec[2],
        ))
        b6.keyframe_insert("location", frame=f)
    _set_visibility_window(b6, b6_0, f_throw_end)

    return {
        "stage1": b1,
        "stage2": b2,
        "beat6_lodged": b6,
        "beat6_heroic": b6,
        "impact_vfx": impact_vfx,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Beat 3 Crisp 3D Layer Labels (`_build_beat3_layer_labels`)
# ─────────────────────────────────────────────────────────────────────────────

