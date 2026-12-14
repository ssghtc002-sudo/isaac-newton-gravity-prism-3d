"""hero_landmine_vfx_climax.py — Crater-to-Airburst Smoke/Dirt/Ember Column & Aftermath FX (f>=1188, <= 165 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import landmine_contract as C
import studio_animation as SA


def _hash01(seed: float) -> float:
    return math.sin(seed * 12.9898 + 78.233) * 43758.5453 % 1.0


def build_crater_to_airburst_bridge(
    col: Any, mats: dict[str, Any], organic_puff_fn: Any, make_clod_fn: Any,
) -> list[Any]:
    """Dense dark smoke + kicked-up dirt clods + rising embers bridging ground crater (0,0,0) into waist airburst."""
    out: list[Any] = []
    f0, f_end, f_smk = C.EV["airburst_boom"], 1355, 1415

    # 1. 6 staggered billowing dark-smoke & kicked-up dirt column puffs linking ground crater -> airburst belly
    col_specs = (
        ( 0.00, -0.02, 0.09, 0.34, 0.72, 1.08),
        (-0.14,  0.05, 0.22, 0.33, 0.80, 1.02),
        ( 0.14, -0.04, 0.28, 0.32, 0.84, 1.04),
        (-0.04,  0.02, 0.44, 0.34, 0.90, 1.00),
        ( 0.08, -0.03, 0.60, 0.35, 0.92, 0.98),
        (-0.08,  0.04, 0.72, 0.34, 0.94, 0.96),
    )
    kfs_s = list(range(f0, f_smk + 1, 8)) + [f_smk]
    for k, (ox, oy, oz, rad, fz, smul) in enumerate(col_specs):
        mat = mats["airburst_smoke"] if (k >= 2) else (mats.get("crater_plume") or mats["airburst_smoke"])
        pf = organic_puff_fn(f"Airburst_BridgeColumn_{k}", rad, 4, 0.26, 41.0 + k * 6.7, col, mat, (ox, oy, oz), flatten_z=fz, freq_mul=0.92)
        for fi in kfs_s:
            u = C.clamp((fi - f0) / float(max(1, f_smk - f0)), 0.0, 1.0)
            sc = max(0.28, (0.66 + 1.42 * (u ** 0.42)) * smul)
            pf.location = Vector((ox * (1.0 + 0.35 * u), oy, oz + 0.14 * u))
            pf.scale = Vector((sc * 1.12, sc * 1.04, sc * 1.06))
            pf.rotation_euler = Euler((0.10 * u, 0.0, (0.48 if k % 2 == 0 else -0.44) * u), "XYZ")
            pf.keyframe_insert("location", frame=fi); pf.keyframe_insert("scale", frame=fi); pf.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(pf, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(pf, [(f0, f_smk)], total_frames=C.TOTAL_FRAMES)
        out.append(pf)

    # 2. 32 kicked-up dark dirt clods & crater ejecta rising from (0,0,0) into the stem column
    kfs_c = list(range(f0, f_end + 1, 5))
    for i in range(32):
        h1, h2, h3 = _hash01(i * 3.3 + 21.0), _hash01(i * 5.7 + 7.2), _hash01(i * 8.9 + 2.4)
        ang = 2.0 * math.pi * (i + 0.40 * h1) / 32.0
        vr = C.lerp(0.22, 0.92, h2)
        vz0 = C.lerp(1.45, 3.15, h3)
        rc = C.lerp(0.010, 0.028, h1 * h2)
        cl = make_clod_fn(f"Airburst_BridgeDirt_{i:02d}", rc, 2, C.lerp(0.75, 1.35, h1), C.lerp(0.70, 1.25, h2), C.lerp(0.55, 1.10, h3),
                          i + 140, mats["soil_clod_dark"] if (i % 3 != 0) else mats["soil_cut"], col, shadow=False, angular=True)
        for fi in kfs_c:
            t = max(0.0, (fi - f0) / float(C.FPS))
            r_xy = 0.09 + vr * t
            z = max(rc * 0.5, 0.02 + vz0 * t - 3.60 * t * t)
            cl.location = Vector((r_xy * math.cos(ang), r_xy * math.sin(ang), z))
            cl.rotation_euler = Euler((t * (6.0 + i * 0.3), t * (4.5 + i * 0.25), ang), "XYZ")
            cl.keyframe_insert("location", frame=fi); cl.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(cl, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(cl, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)
        out.append(cl)

    # 3. 26 glowing molten amber ember streaks rising & swirling inside the ground-to-airburst bridge
    kfs_e = list(range(f0, f_end + 1, 6))
    for i in range(26):
        h1, h2, h3 = _hash01(i * 2.7 + 55.0), _hash01(i * 4.9 + 12.1), _hash01(i * 7.3 + 3.8)
        ang = 2.0 * math.pi * (i + 0.3 * h1) / 26.0
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5,
                              radius1=C.lerp(0.0012, 0.0028, h3), radius2=0.0003, depth=C.lerp(0.026, 0.064, h2))
        me = bpy.data.meshes.new(f"Airburst_BridgeEmber_{i:02d}"); me.materials.append(mats["airburst_spark"]); bm.to_mesh(me); bm.free()
        em = bpy.data.objects.new(f"Airburst_BridgeEmber_{i:02d}", me); em.visible_shadow = False; col.objects.link(em)
        r0_xy, vz = C.lerp(0.06, 0.26, h1), C.lerp(0.85, 2.20, h2)
        vdir = Vector((0.35 * math.cos(ang), 0.35 * math.sin(ang), 1.0)).normalized()
        em.rotation_euler = vdir.to_track_quat("Z", "Y").to_euler("XYZ")
        for fi in kfs_e:
            t = max(0.0, (fi - f0) / float(C.FPS))
            u = C.clamp((fi - f0) / float(max(1, f_end - f0)), 0.0, 1.0)
            r_xy = r0_xy + 0.28 * t
            swirl = ang + 1.4 * t
            z = C.clamp(0.03 + vz * t - 0.55 * t * t, 0.03, 0.96)
            em.location = Vector((r_xy * math.cos(swirl), r_xy * math.sin(swirl), z))
            em.scale = Vector((1.0, 1.0, max(0.25, 1.10 - 0.65 * u)))
            em.keyframe_insert("location", frame=fi); em.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(em, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(em, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)
        out.append(em)
    return out


def build_impact_aftermath_fx(
    col: Any, mats: dict[str, Any], organic_puff_fn: Any, make_clod_fn: Any, anim_pulse_fn: Any,
) -> None:
    """At f=1418..1446: blazing real-time dirt clod shock burst on ground smash + low impact dust wisps."""
    f_t1, f_t2 = C.EV["dummy_thud_1"], C.TOTAL_FRAMES
    kfs_imp = sorted(set(list(range(f_t1, f_t2 + 1, 2)) + [f_t2]))
    for i in range(24):
        ang = math.radians(78.0 + 210.0 * (i / 23.0)) + 0.16 * math.sin(i * 3.1)
        vr = 0.95 + 0.90 * (((i * 5) % 7) / 6.0)
        vz0 = 1.65 + 1.10 * (((i * 3) % 5) / 4.0)
        r_c = 0.014 + 0.018 * (((i * 7) % 5) / 4.0)
        cl = make_clod_fn(f"VFX_ImpactClod_{i:02d}", r_c, 2, 1.24, 0.94, 0.74, i + 90,
                          mats["soil_clod_dark"] if (i % 5 != 0) else mats["soil_cut"], col, angular=True)
        for fi in kfs_imp:
            t = max(0.0, (fi - f_t1) / float(C.FPS))
            cl.location = Vector((2.52 + (0.08 + vr * t) * math.cos(ang), -0.16 + (0.08 + vr * t) * math.sin(ang), max(r_c * 0.5, 0.022 + vz0 * t - 4.90 * t * t)))
            cl.rotation_euler = Euler((t * (10.5 + i * 0.45), t * (7.8 + i * 0.35), ang), "XYZ")
            cl.keyframe_insert("location", frame=fi); cl.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(cl, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(cl, [(f_t1, f_t2)], total_frames=C.TOTAL_FRAMES)

    # Punchy ground-smash dust shock puff + 2 low-hugging skid puffs along X=2.40..2.85, Y=-0.22 (f=1418..1446)
    dust_mat = mats["dirt_dust"]
    wisp_mat = mats.get("aftermath_wisp") or dust_mat
    imp_puff = organic_puff_fn("VFX_GroundSmashDust", 0.44, 3, 0.30, 91.4, col, dust_mat, (2.54, -0.16, 0.10), flatten_z=0.36, freq_mul=0.66)
    anim_pulse_fn(imp_puff, f_t1, min(f_t2 - 4, f_t1 + 10), f_t2, 0.40, 1.92, 2.30, spin_z=0.52,
                  loc_fn=lambda ff: (C.lerp(2.48, 2.88, C.smoothstep(float(f_t1), float(f_t2), ff)), -0.18, C.lerp(0.08, 0.24, C.smoothstep(float(f_t1), float(f_t2), ff))))
    for idx, (sx0, sx1, sy0, sy1, rad_s, sd_s) in enumerate((
        (2.40, 2.66, -0.22, -0.58, 0.36, 103.7),  # Low skid puff bridging soldier impact & helmet bounce
        (2.60, 2.85, -0.22, -0.22, 0.40, 117.2),  # Low ground-skid dust trail along soldier torso/legs
    )):
        sk = organic_puff_fn(f"VFX_ImpactSkidDust_{idx}", rad_s, 3, 0.28, sd_s, col, dust_mat, (sx0, sy0, 0.08), flatten_z=0.30, freq_mul=0.62)
        anim_pulse_fn(sk, f_t1, min(f_t2 - 4, f_t1 + 9 + idx * 2), f_t2, 0.35, 1.58, 1.95, spin_z=0.40 * (1 if idx == 0 else -1),
                      loc_fn=lambda ff, _x0=sx0, _x1=sx1, _y0=sy0, _y1=sy1: (C.lerp(_x0, _x1, C.smoothstep(float(f_t1), float(f_t2), ff)), C.lerp(_y0, _y1, C.smoothstep(float(f_t1), float(f_t2), ff)), C.lerp(0.06, 0.16, C.smoothstep(float(f_t1), float(f_t2), ff))))

    # Keep aftermath dust wisps delicate and framed around the soldier & background (clear of charred crater at 1.42,1.85!)
    for k, (x0, x1, y0, z0, r_w, fz, sd) in enumerate((
        (2.35, 2.85,  1.25, 0.30, 0.54, 0.38, 43.1),
        (2.95, 3.45,  0.88, 0.24, 0.50, 0.40, 57.9),
        (2.60, 3.10, -0.35, 0.14, 0.38, 0.34, 79.6),
        (1.38, 1.65,  2.45, 0.42, 0.48, 0.44, 68.3),  # Faint rising smoke wisp trailing UP behind the charred crater
    )):
        wp = organic_puff_fn(f"VFX_AftermathWisp_{k}", r_w, 3, 0.28, sd, col, wisp_mat, (x0, y0, z0), flatten_z=fz, freq_mul=0.56)
        anim_pulse_fn(wp, 1385, 1422, C.TOTAL_FRAMES, 0.55, 1.15, 1.38, spin_z=0.32 * (1 if k % 2 == 0 else -1),
                      loc_fn=lambda ff, _x0=x0, _x1=x1, _y=y0, _z=z0: (C.lerp(_x0, _x1, C.smoothstep(1385.0, float(C.TOTAL_FRAMES), ff)), _y, _z + 0.10 * C.smoothstep(1385.0, float(C.TOTAL_FRAMES), ff)))
