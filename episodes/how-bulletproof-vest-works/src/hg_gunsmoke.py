"""
hg_gunsmoke.py — Billowing multi-harmonic gunsmoke plume (`f_shot+2 .. f_shot+37`)
from muzzle & open slide ejection port for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Euler, Vector

import vest_contract as C
from hg_fallbacks import _fallback_gunsmoke_puff, _make_fading_gunsmoke_material
from hg_utils import _set_visibility_window


def _build_gunsmoke_plume(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """
    Billowing Gunsmoke Plume (`f_shot+2 .. f_shot+37`):
    4 organic multi-harmonic displaced translucent smoke clouds using `mats["gunsmoke_puff"]`
    (with clamped LINEAR `Smoke_Fade` dissolve), expanding & drifting forward-up from the
    muzzle AND curling upward from the open slide ejection port!
    """
    f_shot = int(C.EV["gunshot"])       # 33
    f_smoke_0 = f_shot + 2              # 35
    f_smoke_0b = f_shot + 3             # 36
    f_smoke_1 = f_shot + 37             # 70

    base_smoke_mat = mats.get("gunsmoke_puff") or _fallback_gunsmoke_puff()
    mx, my, mz = C.GUN_MUZZLE_POS
    ex, ey, ez = C.GUN_EJECT_PORT

    cloud_specs = [
        # (name, seed, f_start, f_end, base_r, start_pos, end_pos, sc_start, sc_end, rot_end_deg)
        (
            "Gunsmoke_Puff_1_MuzzleLead",
            11,
            f_smoke_0,
            f_smoke_1,
            0.032,
            (mx + 0.016, my - 0.002, mz + 0.004),
            (mx + 0.165, my - 0.020, mz + 0.072),
            0.34,
            2.15,
            (42.0, -28.0, 55.0),
        ),
        (
            "Gunsmoke_Puff_2_MuzzleRise",
            23,
            f_smoke_0b,
            f_smoke_1,
            0.028,
            (mx + 0.004, my - 0.008, mz + 0.010),
            (mx + 0.095, my - 0.028, mz + 0.105),
            0.28,
            1.95,
            (-36.0, 48.0, -40.0),
        ),
        (
            "Gunsmoke_Puff_3_MuzzleVortex",
            37,
            f_smoke_0,
            f_smoke_1,
            0.029,
            (mx + 0.028, my + 0.010, mz - 0.006),
            (mx + 0.135, my + 0.018, mz + 0.044),
            0.30,
            1.88,
            (30.0, 38.0, 62.0),
        ),
        (
            "Gunsmoke_Puff_4_EjectPort",
            53,
            f_smoke_0b,
            f_smoke_1,
            0.021,
            (ex + 0.004, ey - 0.006, ez + 0.006),
            (ex - 0.020, ey - 0.034, ez + 0.096),
            0.26,
            1.72,
            (-45.0, -26.0, 48.0),
        ),
    ]

    built: list[bpy.types.Object] = []
    for name, seed, f0, f1, base_r, p0, p1, sc0, sc1, rot1 in cloud_specs:
        # Build organic displaced volumetric cloud mesh (multi-harmonic billowing lobes)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=base_r)
        for v in bm.verts:
            co = v.co
            n = co.normalized()
            lobe = (
                1.0
                + 0.24 * math.sin(3.0 * n.x + 2.5 * n.y + seed * 0.7)
                + 0.18 * math.cos(4.0 * n.y - 3.2 * n.z + seed * 1.3)
                + 0.14 * math.sin(5.0 * n.z + 2.8 * n.x - seed * 0.9)
            )
            # Slightly elongated billow along flow direction
            v.co = Vector((co.x * lobe * 1.18, co.y * lobe * 0.95, co.z * lobe * 0.98))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        span_f = max(8, f1 - f0)
        fade_keys = [
            (f0 - 1, 0.00),
            (f0, 0.65),
            (min(f0 + 3, f1), 1.00),
            (f0 + int(round(0.37 * span_f)), 0.84),
            (f0 + int(round(0.65 * span_f)), 0.44),
            (f0 + int(round(0.85 * span_f)), 0.14),
            (f1, 0.00),
        ]
        puff_mat = _make_fading_gunsmoke_material(base_smoke_mat, f"Mat_{name}", fade_keys)

        mesh = bpy.data.meshes.new(name)
        mesh.materials.append(puff_mat)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True

        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.rotation_mode = "XYZ"
        obj.visible_shadow = False

        kf_list = sorted(
            set(range(f0, f1 + 1, 4))
            | {f0, f_shot + 3, f_shot + 5, f_shot + 11, int(C.SUB_SHOTS["1A_gun_aim_fire"][1]), f1}
        )
        for f in kf_list:
            if f < f0 or f > f1:
                continue
            u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            # Snappy initial muzzle blast expansion easing smoothly into lazy upward drift!
            u_pos = math.pow(u, 0.62)
            u_sc = math.pow(u, 0.54)
            obj.location = Vector((
                C.lerp(p0[0], p1[0], u_pos),
                C.lerp(p0[1], p1[1], u_pos),
                C.lerp(p0[2], p1[2], u_pos),
            ))
            sc = C.lerp(sc0, sc1, u_sc)
            obj.scale = Vector((sc * 1.08, sc, sc * 0.96))
            obj.rotation_euler = Euler((
                math.radians(rot1[0] * u),
                math.radians(rot1[1] * u),
                math.radians(rot1[2] * u),
            ), "XYZ")
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)

        _set_visibility_window(obj, f0, f1)
        built.append(obj)

    return built
