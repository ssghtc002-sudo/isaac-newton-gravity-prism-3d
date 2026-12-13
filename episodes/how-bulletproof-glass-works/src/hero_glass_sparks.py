"""hero_glass_sparks.py — Impact flash, short ballistic micro-sparks (shape-key travel, not scale) & glass spray (<= 200 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def add_faceted_shard_prism(bm: Any, m4: Any, sx: float, sy: float, sz: float, rng: random.Random, mat_idx: int = 0) -> None:
    """Append a razor-thin angular 3-to-4 sided fractured crystal glass splinter wedge."""
    n_sides, taper = rng.choice((3, 4)), rng.uniform(0.18, 0.40)
    top_v, bot_v = [], []
    for k in range(n_sides):
        a = (2.0 * math.pi * k / n_sides) + rng.uniform(-0.30, 0.30)
        ry, rz = sy * rng.uniform(0.50, 1.20), sz * rng.uniform(0.45, 1.05)
        top_v.append(bm.verts.new(m4 @ Vector((-0.5 * sx, math.cos(a) * ry, math.sin(a) * rz))))
        bot_v.append(bm.verts.new(m4 @ Vector((0.5 * sx, math.cos(a) * ry * taper, math.sin(a) * rz * taper))))
    for f in (bm.faces.new(list(reversed(top_v))), bm.faces.new(bot_v)):
        f.smooth, f.material_index = False, mat_idx
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        f = bm.faces.new((top_v[k], top_v[kn], bot_v[kn], bot_v[k]))
        f.smooth, f.material_index = False, mat_idx


def bm_to_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    return obj


def build_impact_flash(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Build tight localized amber-gold impact flash, 48 micro-sparks & crisp glass-dust burst at bullet nose `X=0`."""
    rng, bm = random.Random(6601), bmesh.new()
    flash_mat = mats.get("impact_flash")
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.011)
    for v in bm.verts:
        ang = math.atan2(v.co.z, v.co.y)
        spike = 1.0 + 0.42 * max(0.0, math.sin(7.0 * ang + v.co.x * 45.0)) + rng.uniform(-0.08, 0.16)
        v.co = Vector((v.co.x * 0.24 * spike, max(-0.006, v.co.y * spike), v.co.z * spike))
    for f in bm.faces:
        f.smooth = True
    obj = bm_to_obj("Micro_Impact_Flash", bm, flash_mat, col, parent, (-0.0015, 0.001, 0.0))

    bm_s, su_vals, fly = bmesh.new(), [], []
    for k in range(48):
        az = -0.94 * math.pi + 1.88 * math.pi * (k / 47.0) + rng.uniform(-0.08, 0.08)
        r_ring = rng.uniform(0.002, 0.012)
        orig = Vector((rng.uniform(-0.0015, 0.0004), max(-0.006, math.cos(az) * r_ring), math.sin(az) * r_ring))
        d = Vector((-rng.uniform(0.18, 0.56), rng.uniform(-0.36, 0.78) * abs(math.cos(az)) + 0.12, math.sin(az) * rng.uniform(0.65, 1.25))).normalized()
        u = d.cross(Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
        v_ax = d.cross(u).normalized()
        l0, l1, w = rng.uniform(0.0015, 0.004), rng.uniform(0.006, 0.011), rng.uniform(0.00028, 0.00058)
        travel, drop = rng.uniform(0.032, 0.115), rng.uniform(0.003, 0.018)
        r0 = [bm_s.verts.new(orig + d * l0 + (u * math.cos(a) + v_ax * math.sin(a)) * w) for a in (0.0, 1.57, 3.14, 4.71)]
        r1 = [bm_s.verts.new(orig + d * l1 + (u * math.cos(a) + v_ax * math.sin(a)) * (w * 0.14)) for a in (0.0, 1.57, 3.14, 4.71)]
        su_vals.extend((0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0))
        fly.extend([d * (travel * 0.88) + Vector((0.0, 0.0, -drop))] * 4 + [d * travel + Vector((0.0, 0.0, -drop))] * 4)
        for i in range(4):
            bm_s.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i])).smooth = False
        bm_s.faces.new(r1).smooth = False
    bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces))
    sp_obj = bm_to_obj("Impact_Spark_Streaks", bm_s, flash_mat, col, parent, (0.000, 0.001, 0.0))
    su_attr = sp_obj.data.attributes.new(name="spark_u", type="FLOAT", domain="POINT")
    su_attr.data.foreach_set("value", su_vals)
    sp_obj.shape_key_add(name="Basis", from_mix=False)
    sp_fly = sp_obj.shape_key_add(name="Spark_Fly", from_mix=False)
    for i, vtx in enumerate(sp_obj.data.vertices):
        sp_fly.data[i].co = vtx.co + fly[i]

    bm_g = bmesh.new()
    for k in range(88):
        is_dust = k >= 62
        az = rng.uniform(-0.92 * math.pi, 0.92 * math.pi)
        rad = rng.uniform(0.004, 0.036) if not is_dust else rng.uniform(0.006, 0.042)
        m4 = Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
        m4.translation = Vector((-rng.uniform(0.002, 0.034), max(-0.012, abs(math.cos(az)) * rad * 0.82), math.sin(az) * rad))
        s = rng.uniform(0.0012, 0.0028) if is_dust else rng.uniform(0.0010, 0.0034)
        add_faceted_shard_prism(bm_g, m4, s * 0.42, s * 1.25, s * 0.95, rng, mat_idx=(1 if is_dust else 0))
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    spray_obj = bm_to_obj("Impact_Glass_Spray", bm_g, [mats.get("shard_sparkle"), mats.get("glass_dust")], col, parent, (0.000, 0.001, 0.0))

    ldata = bpy.data.lights.new("Impact_Flash_Light", type="POINT")
    ldata.color, ldata.shadow_soft_size, ldata.energy = (1.0, 0.64, 0.16), 0.014, 0.0
    lobj = bpy.data.objects.new("Impact_Flash_Light", ldata)
    lobj.location, lobj.parent = (-0.018, -0.020, 0.006), parent
    col.objects.link(lobj)

    f0 = C.EV["outer_impact"]
    for f, sc, g_sc, pw in ((f0 - 2, 0.01, 0.10, 0.0), (f0, 0.85, 0.25, 78.0), (f0 + 4, 1.15, 0.72, 118.0), (f0 + 6, 1.18, 0.95, 128.0), (f0 + 11, 0.62, 1.12, 38.0), (f0 + 20, 0.01, 1.24, 0.0), (f0 + 85, 0.01, 1.38, 0.0)):
        obj.scale, spray_obj.scale, ldata.energy = (sc, sc, sc), (g_sc, g_sc, g_sc), pw
        for o in (obj, spray_obj):
            o.keyframe_insert("scale", frame=f)
        ldata.keyframe_insert("energy", frame=f)
    for f, val in ((f0 - 2, 0.0), (f0, 0.04), (f0 + 3, 0.34), (f0 + 7, 0.64), (f0 + 12, 0.86), (f0 + 18, 1.0)):
        sp_fly.value = val
        sp_fly.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(obj, [(f0 - 1, f0 + 19)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sp_obj, [(f0, f0 + 18)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(spray_obj, [(f0, f0 + 95)], total_frames=C.TOTAL_FRAMES)
    return obj, sp_obj, spray_obj, lobj

