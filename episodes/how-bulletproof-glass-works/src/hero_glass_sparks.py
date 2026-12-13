"""hero_glass_sparks.py — Feathered Pulverized Glass-Dust Cloud, Directional Backward Micro Shards & Amber Impact Sparks (<= 175 lines)."""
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


def _build_pulverized_dust_cloud(col: Any, parent: Any, dust_cloud_mat: Any) -> Any:
    """Build tight multi-shell feathered pulverized glass-dust spray around impact rim (ZERO lampshade/paper-cup cone!)."""
    bm, fade_vals = bmesh.new(), []
    # 3 overlapping organic billowing dust puff envelopes fanning backward (-X) from impact entry rim
    puff_specs = (
        (-0.008, 0.004,  0.006, 0.015, 0.024, 0.026, 4, 0.4),
        (-0.014, 0.008, -0.008, 0.018, 0.028, 0.029, 3, 1.7),
        (-0.020, 0.003,  0.001, 0.022, 0.036, 0.038, 3, 3.1),
    )
    for cx, cy, cz, rx, ry, rz, sub, ph in puff_specs:
        res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        for v in res["verts"]:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            ang = math.atan2(nz, ny)
            wob = 1.0 + 0.24 * math.sin(3.0 * ang + 4.0 * nx + ph) + 0.16 * math.cos(5.0 * ang - 6.0 * nx)
            px = min(0.003, cx + nx * rx * wob)
            py = cy + ny * ry * wob
            pz = cz + nz * rz * wob
            v.co = Vector((px, py, pz))
            # Soft edge fade stronger near trailing edge so zero hard geometric boundary ever shows
            fade_vals.append(C.clamp(1.0 - 0.55 * max(0.0, (-px - 0.006) / 0.034), 0.18, 1.0))
    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = bm_to_obj("Micro_Impact_Flash", bm, dust_cloud_mat, col, parent, (-0.001, 0.0, 0.0))
    attr = obj.data.attributes.new(name="cloud_fade", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", fade_vals)
    return obj


def build_impact_flash(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Build feathered pulverized glass-dust cloud, 48 fiery amber micro-sparks & crisp backward-ejecting micro glass shards."""
    rng = random.Random(6601)
    flash_mat = mats.get("impact_flash")
    dust_cloud_mat = mats.get("impact_dust_cloud") or mats.get("glass_dust")
    obj = _build_pulverized_dust_cloud(col, parent, dust_cloud_mat)

    # Keep locked amber-gold impact sparks intact (10/10 at f=72)
    bm_s, su_vals, fly = bmesh.new(), [], []
    for k in range(48):
        az = -0.94 * math.pi + 1.88 * math.pi * (k / 47.0) + rng.uniform(-0.08, 0.08)
        r_ring = rng.uniform(0.008, 0.018)
        orig = Vector((rng.uniform(-0.0020, 0.0002), max(-0.006, math.cos(az) * r_ring), math.sin(az) * r_ring))
        d = Vector((-rng.uniform(0.18, 0.56), rng.uniform(-0.36, 0.78) * abs(math.cos(az)) + 0.12, math.sin(az) * rng.uniform(0.65, 1.25))).normalized()
        u = d.cross(Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
        v_ax = d.cross(u).normalized()
        l0, l1, w = rng.uniform(0.0015, 0.004), rng.uniform(0.006, 0.011), rng.uniform(0.00028, 0.00056)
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
    sp_obj.data.attributes.new(name="spark_u", type="FLOAT", domain="POINT").data.foreach_set("value", su_vals)
    sp_obj.shape_key_add(name="Basis", from_mix=False)
    sp_fly = sp_obj.shape_key_add(name="Spark_Fly", from_mix=False)
    for i, vtx in enumerate(sp_obj.data.vertices):
        sp_fly.data[i].co = vtx.co + fly[i]

    # Crisp directional micro glass shards ejecting backward (-X & radially) from bullet entry point
    bm_g, eject_vecs = bmesh.new(), []
    for k in range(104):
        is_fleck = k >= 78
        az = rng.uniform(-0.92 * math.pi, 0.92 * math.pi)
        rad = rng.uniform(0.010, 0.026)
        orig = Vector((-rng.uniform(0.001, 0.008), max(-0.006, abs(math.cos(az)) * rad * 0.78), math.sin(az) * rad))
        ej_dir = Vector((-rng.uniform(0.45, 0.95), rng.uniform(-0.18, 0.65) * abs(math.cos(az)), math.sin(az) * rng.uniform(0.45, 1.15))).normalized()
        ej_dist = rng.uniform(0.025, 0.082) if not is_fleck else rng.uniform(0.018, 0.055)
        m4 = Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
        m4.translation = orig
        s = rng.uniform(0.0009, 0.0020) if is_fleck else rng.uniform(0.0016, 0.0046)
        v_before = len(bm_g.verts)
        add_faceted_shard_prism(bm_g, m4, s * 0.32, s * 1.45, s * 0.85, rng, mat_idx=(1 if is_fleck else 0))
        eject_vecs.extend([ej_dir * ej_dist] * (len(bm_g.verts) - v_before))
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    spray_obj = bm_to_obj("Impact_Glass_Spray", bm_g, [mats.get("shard_sparkle"), mats.get("glass_dust")], col, parent, (0.000, 0.001, 0.0))
    spray_obj.shape_key_add(name="Basis", from_mix=False)
    sp_ej = spray_obj.shape_key_add(name="Shard_Eject", from_mix=False)
    for i, vtx in enumerate(spray_obj.data.vertices):
        sp_ej.data[i].co = vtx.co + eject_vecs[i]

    ldata = bpy.data.lights.new("Impact_Flash_Light", type="POINT")
    ldata.color, ldata.shadow_soft_size, ldata.energy = (1.0, 0.44, 0.05), 0.018, 0.0
    lobj = bpy.data.objects.new("Impact_Flash_Light", ldata)
    lobj.location, lobj.parent = (-0.022, -0.024, 0.008), parent
    col.objects.link(lobj)

    f0 = C.EV["outer_impact"]
    for f, sc, g_sc, pw in (
        (f0 - 2, 0.02, 0.15, 0.0), (f0, 0.55, 0.45, 16.0), (f0 + 4, 0.92, 0.85, 22.0),
        (f0 + 6, 1.08, 1.00, 18.0), (f0 + 12, 1.26, 1.05, 8.0), (f0 + 22, 1.45, 1.08, 0.0), (f0 + 85, 0.02, 1.12, 0.0),
    ):
        obj.scale, spray_obj.scale, ldata.energy = (sc, sc, sc), (g_sc, g_sc, g_sc), pw
        for o in (obj, spray_obj):
            o.keyframe_insert("scale", frame=f)
        ldata.keyframe_insert("energy", frame=f)
    for f, val, ej in ((f0 - 2, 0.0, 0.0), (f0, 0.04, 0.05), (f0 + 3, 0.34, 0.28), (f0 + 6, 0.58, 0.52), (f0 + 12, 0.86, 0.78), (f0 + 24, 1.0, 1.0)):
        sp_fly.value, sp_ej.value = val, ej
        sp_fly.keyframe_insert("value", frame=f)
        sp_ej.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(obj, [(f0, f0 + 22)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sp_obj, [(f0, f0 + 18)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(spray_obj, [(f0, f0 + 95)], total_frames=C.TOTAL_FRAMES)
    return obj, sp_obj, spray_obj, lobj
