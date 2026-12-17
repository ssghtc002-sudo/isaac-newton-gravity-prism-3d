"""hero_crash_debris.py — Slow-Motion Front-End Crush Deformation, Shattering Glass, Paint Flakes & Sparks (<= 350 lines).

Provides:
1. `add_progressive_crush_shape_key`: BVH-safe 0.32m progressive accordion crumple + 11.5cm V-buckled hood tenting
   + fender flare across bumper, body shell, hood, fenders, headlight housing & grille.
2. `build_crash_debris_and_sparks`: 42 tumbling beveled polycarbonate headlight glass shards, 32 metallic red paint
   flakes & grille fragments, 18 concrete barrier chips, 3 feathered shadow-bypassed impact dust wisps, 75 molten
   sparks, and a brief warm impact flash point light synced to `f=38..126` slow-motion crash impact.
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_mesh(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return _link(col, bpy.data.objects.new(name, me), parent)


def add_progressive_crush_shape_key(obj: Any, x_start: float = -0.82, max_push: float = 0.32, ripple_amp: float = 0.022) -> Any:
    """Dramatic slow-mo front-end accordion crush + 11.5cm V-buckled hood tenting; mathematically barrier-safe (`x_rel <= 0`)."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Crumple", from_mix=False)
    span = max(0.08, 0.0 - x_start)
    for idx, v in enumerate(obj.data.vertices):
        co = v.co
        if co.x > x_start:
            u = C.clamp((co.x - x_start) / span, 0.0, 1.0)
            # Exponent 1.35 guarantees `co.x + max_push - max_push * u**1.35 <= 0.0` for all u in [0,1] (ZERO barrier overlap!)
            push = max_push * (u ** 1.35)
            # Dramatic V-fold hood buckle (peaks at mid-hood u~0.48, highest along center spine) + lower bumper fold
            center_w = 1.0 - 0.32 * C.clamp(abs(co.y) / 0.72, 0.0, 1.0)
            if co.z > 0.56:
                hood_tent = 0.115 * (max(0.0, math.sin(u * math.pi)) ** 1.35) * center_w
                v_crease = 0.024 * math.sin(u * math.pi * 2.5) * (u ** 0.75) * center_w
                kink_z = hood_tent + v_crease
            elif co.z < 0.36:
                kink_z = -0.024 * (u ** 1.1)
            else:
                kink_z = 0.018 * math.sin(u * math.pi * 2.0) * (u ** 0.9)
            # Multi-frequency sheet-metal accordion crinkles & outward front-fender splay
            crinkle = ripple_amp * (u ** 0.85) * (
                0.65 * math.sin(co.y * 17.0 + co.x * 22.0)
                + 0.35 * math.cos(co.z * 26.0 - co.x * 31.0)
            )
            sgn_y = 1.0 if co.y >= 0.0 else -1.0
            fender_flare = (0.056 * (u ** 1.15) + 0.016 * math.sin(u * math.pi * 2.0)) * sgn_y * C.clamp(abs(co.y) / 0.35, 0.25, 1.0)
            sk.data[idx].co = Vector((co.x - push, co.y + fender_flare, max(0.04, co.z + kink_z + crinkle)))
    return sk


def _make_shard_mesh(name: str, mat: Any, sx: float, sy: float, sz: float, seed: int) -> Any:
    rng = random.Random(seed)
    bm = bmesh.new()
    m = Matrix.Scale(sx, 4, (1, 0, 0)) @ Matrix.Scale(sy, 4, (0, 1, 0)) @ Matrix.Scale(sz, 4, (0, 0, 1))
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5, matrix=m)
    for v in bm.verts:
        v.co.x *= rng.uniform(0.70, 1.32)
        v.co.y *= rng.uniform(0.68, 1.34)
        v.co.z *= rng.uniform(0.72, 1.28)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    return me


def _animate_ballistic_piece(
    obj: Any, p0: Vector, vel: Vector, rot0: Euler, spin: Vector,
    t0: int, life: int, grav: float = -2.9, scale0: float = 1.0, scale_end: float = 0.85,
) -> None:
    """Slow-motion parabolic trajectory with continuous 3D tumble and clean CONSTANT visibility."""
    for u in (0.0, 0.25, 0.55, 0.85, 1.0):
        fi = t0 + int(round(life * u))
        dt = (life * u) / float(C.FPS)
        pos = p0 + vel * dt + Vector((0.0, 0.0, 0.5 * grav * dt * dt))
        if pos.z < 0.015:
            pos.z = 0.015
        obj.location = pos
        obj.rotation_euler = Euler((rot0.x + spin.x * dt, rot0.y + spin.y * dt, rot0.z + spin.z * dt), "XYZ")
        s = C.lerp(scale0, scale_end, u)
        obj.scale = (s, s, s)
        obj.keyframe_insert("location", frame=fi)
        obj.keyframe_insert("rotation_euler", frame=fi)
        obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(obj, interp="LINEAR")
    SA.keyframe_visibility(obj, ((t0, min(C.TOTAL_FRAMES, t0 + life)),), C.TOTAL_FRAMES)


def _build_impact_dust_wisps(col: Any, mat_dust: Any, sled_root: Any) -> list[Any]:
    """3 ultra-soft feathered impact dust/vapor wisps expanding at barrier-bumper seam (f=40..118, shadow-bypass)."""
    wisps: list[Any] = []
    specs = (
        ("Upper", (1.60, -0.46, 0.56), (-0.18, -0.22, 0.26), (0.05, 0.05, 0.05), (0.28, 0.24, 0.22)),
        ("Mid",   (1.61, -0.30, 0.42), (-0.14, -0.28, 0.16), (0.06, 0.05, 0.05), (0.32, 0.26, 0.22)),
        ("Low",   (1.62, -0.52, 0.26), (-0.22, -0.26, 0.10), (0.05, 0.05, 0.04), (0.26, 0.24, 0.18)),
    )
    for tag, p0_t, dp_t, s0, s1 in specs:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            v.co *= 1.0 + 0.24 * math.sin(v.co.x * 4.2 + v.co.z * 3.8) * math.cos(v.co.y * 4.5)
        obj = _finish_mesh(col, f"VFX_Crash_DustWisp_{tag}", bm, mat_dust, sled_root, smooth=True)
        obj.visible_shadow = False
        p0, dp = Vector(p0_t), Vector(dp_t)
        for fi, u in ((40, 0.0), (54, 0.28), (74, 0.65), (96, 0.90), (118, 1.0)):
            obj.location = p0 + dp * u
            obj.scale = tuple(C.lerp(s0[i], s1[i], u ** 0.72) for i in range(3))
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(obj, ((40, 118),), C.TOTAL_FRAMES)
        wisps.append(obj)
    return wisps


def build_crash_debris_and_sparks(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Spawn slow-mo headlight glass shards, cherry-red paint flakes, grille debris, concrete chips, dust & 75 sparks."""
    rng = random.Random(2727)
    root = _link(col, bpy.data.objects.new("VFX_Crash_Debris_Root", None), sled_root)

    # 1. 75 crisp molten amber-white impact sparks bursting from bumper-barrier contact (f=38..108)
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=Matrix.Diagonal((0.052, 0.0014, 0.0014, 1.0)))
    me_sp = bpy.data.meshes.new("VFX_Crash_Spark_Mesh"); me_sp.materials.append(mats["ember_spark"])
    bm_sp.to_mesh(me_sp); bm_sp.free()
    sparks: list[Any] = []
    for k in range(75):
        obj = _link(col, bpy.data.objects.new(f"VFX_Crash_Spark_{k:02d}", me_sp), root)
        t0, life = 38 + (k % 18), rng.randint(18, 36)
        p0 = Vector((1.622 + rng.uniform(-0.025, 0.012), rng.uniform(-0.62, 0.04), rng.uniform(0.22, 0.68)))
        vel = Vector((-rng.uniform(0.55, 2.25), rng.uniform(-1.35, 0.20), rng.uniform(0.20, 1.75)))
        obj.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
        for u in (0.0, 0.42, 1.0):
            fi = t0 + int(round(life * u))
            dt = (life * u) / float(C.FPS)
            obj.location = p0 + vel * dt + Vector((0.0, 0.0, -3.4 * dt * dt))
            s = (1.20 - 0.72 * u) * rng.uniform(0.70, 1.45)
            obj.scale = (s, s, s)
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(obj, interp="LINEAR")
        SA.keyframe_visibility(obj, ((t0, t0 + life),), C.TOTAL_FRAMES)
        sparks.append(obj)

    # 2. 42 shattering polycarbonate headlight glass shards bursting from FL headlight (f=42..126)
    glass_m = mats.get("headlight_shard_glass", mats["headlight_polycarb_glass"])
    glass_variants = [_make_shard_mesh(f"VFX_GlassShard_V{v}_Mesh", glass_m, 0.030, 0.020, 0.0045, 310 + v) for v in range(4)]
    shards: list[Any] = []
    for k in range(42):
        obj = _link(col, bpy.data.objects.new(f"VFX_Headlight_Shard_{k:02d}", glass_variants[k % 4]), root)
        obj.visible_shadow = False
        t0, life = 42 + (k % 10), rng.randint(44, 72)
        p0 = Vector((1.28 + rng.uniform(-0.06, 0.14), -0.59 + rng.uniform(-0.08, 0.08), 0.59 + rng.uniform(-0.05, 0.06)))
        vel = Vector((-rng.uniform(0.20, 1.15), -rng.uniform(0.35, 1.25), rng.uniform(0.18, 1.05)))
        rot0 = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ")
        spin = Vector((rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0)))
        _animate_ballistic_piece(obj, p0, vel, rot0, spin, t0, life, grav=-2.4, scale0=rng.uniform(0.65, 1.45), scale_end=rng.uniform(0.55, 1.20))
        shards.append(obj)

    # 3. 32 cherry-red metallic paint flakes & matte charcoal bumper/grille fragments (f=40..128)
    paint_v = [_make_shard_mesh(f"VFX_PaintFlake_V{v}_Mesh", mats["sedan_body_paint"], 0.026, 0.018, 0.0030, 410 + v) for v in range(3)]
    grille_v = [_make_shard_mesh(f"VFX_GrilleFrag_V{v}_Mesh", mats["steering_hub_polymer"], 0.036, 0.014, 0.0090, 450 + v) for v in range(2)]
    flakes: list[Any] = []
    for k in range(32):
        me_f = paint_v[k % 3] if k < 20 else grille_v[k % 2]
        obj = _link(col, bpy.data.objects.new(f"VFX_Crash_Flake_{k:02d}", me_f), root)
        t0, life = 40 + (k % 12), rng.randint(46, 74)
        p0 = Vector((1.52 + rng.uniform(-0.14, 0.09), rng.uniform(-0.62, 0.06), rng.uniform(0.30, 0.72)))
        vel = Vector((-rng.uniform(0.28, 1.30), -rng.uniform(0.20, 1.10), rng.uniform(0.22, 1.18)))
        rot0 = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ")
        spin = Vector((rng.uniform(-11.0, 11.0), rng.uniform(-11.0, 11.0), rng.uniform(-11.0, 11.0)))
        _animate_ballistic_piece(obj, p0, vel, rot0, spin, t0, life, grav=-2.6, scale0=rng.uniform(0.65, 1.35), scale_end=0.80)
        flakes.append(obj)

    # 4. 18 concrete barrier impact chips + 3 feathered dust wisps + brief molten spark flash light
    chip_me = _make_shard_mesh("VFX_BarrierChip_Mesh", mats["barrier_concrete_raw"], 0.020, 0.018, 0.016, 510)
    for k in range(18):
        obj = _link(col, bpy.data.objects.new(f"VFX_Barrier_Chip_{k:02d}", chip_me), root)
        t0, life = 40 + (k % 10), rng.randint(40, 68)
        p0 = Vector((1.625, rng.uniform(-0.64, 0.02), rng.uniform(0.22, 0.70)))
        vel = Vector((-rng.uniform(0.15, 0.85), -rng.uniform(0.30, 0.95), rng.uniform(0.10, 0.85)))
        _animate_ballistic_piece(obj, p0, vel, Euler((0.4 * k, 0.7 * k, 0.2 * k), "XYZ"), Vector((6.0, -5.0, 7.0)), t0, life, grav=-3.1, scale0=rng.uniform(0.55, 1.25), scale_end=0.75)

    dust_wisps = _build_impact_dust_wisps(col, mats.get("crash_dust_wisp", mats["talc_puff"]), root)

    ld = bpy.data.lights.new("VFX_Crash_Impact_Light", type="POINT")
    ld.color, ld.shadow_soft_size = (1.00, 0.56, 0.14), 0.14
    fl_light = _link(col, bpy.data.objects.new("VFX_Crash_Impact_Light", ld), root)
    fl_light.location = (1.55, -0.45, 0.54)
    for fi, pw in ((1, 0.0), (37, 0.0), (44, 24.0), (54, 34.0), (66, 18.0), (86, 0.0)):
        ld.energy = float(pw)
        ld.keyframe_insert("energy", frame=fi)
    return {"root": root, "sparks": sparks, "shards": shards, "flakes": flakes, "dust": dust_wisps, "flash_light": fl_light}
