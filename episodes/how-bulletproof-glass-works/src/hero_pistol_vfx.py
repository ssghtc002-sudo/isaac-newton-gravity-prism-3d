"""hero_pistol_vfx.py — Feathered AgX Molten Muzzle Blast, Arcing Powder Embers & Lingering Curling Gunsmoke (<= 195 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    return obj


def _build_feathered_flash_shells(col: Any, mats: dict[str, Any], p_root: Any, mx: float) -> tuple[Any, Any]:
    """Build nested billowing organic muzzle core flame + outer turbulent hot-gas bloom (ZERO spiky cones)."""
    # 1. Inner core plasma plume: turbulent forward tongue + soft turbulent transverse gas collar
    bm_c = bmesh.new()
    res_core = bmesh.ops.create_icosphere(bm_c, subdivisions=4, radius=0.026)
    for v in res_core["verts"]:
        x, y, z = v.co.x, v.co.y, v.co.z
        ang = math.atan2(z, y)
        u = C.clamp((x + 0.026) / 0.052, 0.0, 1.0)
        billow = (
            1.0
            + 0.24 * math.sin(3.0 * ang + 6.0 * u + 0.4)
            + 0.16 * math.cos(5.0 * ang - 9.0 * u)
            + 0.10 * math.sin(9.0 * ang + 14.0 * u)
        )
        if x >= 0.0:
            taper = (1.0 - 0.62 * (u ** 1.35)) * billow
            v.co = Vector((x * 5.20, y * taper * 1.15, z * taper * 1.15))
        else:
            v.co = Vector((x * 0.28, y * billow * 0.95, z * billow * 0.95))
    # Soft side gas-vent puff right at muzzle mouth
    res_puff = bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.028)
    for v in res_puff["verts"]:
        ang = math.atan2(v.co.z, v.co.y)
        w = 1.0 + 0.22 * math.sin(4.0 * ang + 0.8) + 0.14 * math.cos(7.0 * ang - 0.5)
        v.co = Vector((0.026 + v.co.x * 1.35, v.co.y * 1.48 * w, v.co.z * 1.48 * w))
    for f in bm_c.faces:
        f.smooth = True
    core_obj = _finish_bm("Pistol_Muzzle_Flash", bm_c, mats.get("muzzle_flash"), col, p_root, (mx + 0.005, 0.0, 0.0))

    # 2. Outer expanding hot-gas bloom envelope (feathered soft amber-orange fiery haze around core)
    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=4, radius=0.044)
    for v in bm_b.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        ang = math.atan2(z, y)
        u = C.clamp((x + 0.044) / 0.088, 0.0, 1.0)
        turb = 1.0 + 0.20 * math.sin(3.0 * ang - 5.0 * u) + 0.14 * math.cos(6.0 * ang + 8.0 * u)
        v.co = Vector(((x + 0.044) * 2.55, y * (0.85 + 0.55 * u) * turb, z * (0.85 + 0.55 * u) * turb))
    for f in bm_b.faces:
        f.smooth = True
    bloom_obj = _finish_bm("Pistol_Muzzle_GasBloom", bm_b, mats.get("muzzle_bloom") or mats.get("muzzle_flash"), col, p_root, (mx + 0.004, 0.0, 0.0))
    return core_obj, bloom_obj


def _build_curling_gunsmoke(col: Any, mats: dict[str, Any], p_root: Any, mx: float) -> Any:
    """Build 3 nested wispy organic gunsmoke puffs drifting upward from barrel muzzle (`f=26..64`, clear of bullet tail at `f=36`)."""
    bm, fade_vals = bmesh.new(), []
    # Keep puffs anchored cleanly near muzzle (x_local <= 0.095m) so bullet tail at x_local=+0.158m stays 100% clean!
    puff_specs = (
        (0.022,  0.002, 0.010, 0.022, 0.018, 0.020, 4, 0.3),
        (0.048, -0.004, 0.032, 0.030, 0.026, 0.030, 4, 1.8),
        (0.072,  0.005, 0.056, 0.034, 0.030, 0.035, 3, 3.4),
    )
    for cx, cy, cz, rx, ry, rz, sub, ph in puff_specs:
        res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        for v in res["verts"]:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            ang = math.atan2(nz, ny)
            wob = 1.0 + 0.26 * math.sin(3.0 * ang + 4.5 * nx + ph) + 0.16 * math.cos(5.0 * ang - 6.0 * nx)
            px = max(0.002, cx + nx * rx * wob)
            py = cy + ny * ry * wob
            pz = cz + nz * rz * wob
            v.co = Vector((px, py, pz))
            # Smoothly fade outer upper/forward extremities to 0.0 so zero hard cloud rim ever renders
            dist_f = C.clamp((px - 0.015) / 0.095, 0.0, 1.0)
            fade_vals.append(C.clamp(1.0 - 0.55 * (dist_f ** 1.3), 0.18, 1.0))
    for f in bm.faces:
        f.smooth = True
    obj = _finish_bm("Pistol_Muzzle_GasPlume", bm, mats.get("muzzle_smoke"), col, p_root, (mx + 0.004, 0.0, 0.0))
    attr = obj.data.attributes.new(name="smoke_fade", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", fade_vals)
    return obj


def _build_arcing_embers(col: Any, mats: dict[str, Any], p_root: Any, mx: float) -> tuple[Any, Any]:
    """Build 44 fine arcing unburned-powder embers & short glowing flecks with gravity droop (ZERO stiff radial spikes)."""
    rng, bm_sp, su_vals, fly = random.Random(2481), bmesh.new(), [], []
    for k in range(44):
        az = rng.uniform(0.0, 2.0 * math.pi)
        spread = rng.uniform(0.14, 0.72)
        d = Vector((1.0, math.cos(az) * spread, math.sin(az) * spread)).normalized()
        u = d.cross(Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
        v_ax = d.cross(u).normalized()
        r0_off = rng.uniform(0.008, 0.036)
        orig = Vector((rng.uniform(0.012, 0.068), math.cos(az) * r0_off, math.sin(az) * r0_off))
        # Mix tiny hot glowing powder flecks (70%) and delicate short tapered ember streaks (30%)
        is_fleck = (k % 10) >= 3
        l_len = rng.uniform(0.0025, 0.0055) if is_fleck else rng.uniform(0.007, 0.016)
        w = rng.uniform(0.0007, 0.0014) if is_fleck else rng.uniform(0.00045, 0.00095)
        travel = rng.uniform(0.08, 0.24)
        droop = Vector((0.0, rng.uniform(-0.022, 0.022), -rng.uniform(0.014, 0.048)))
        r0 = [bm_sp.verts.new(orig + (u * math.cos(a) + v_ax * math.sin(a)) * w) for a in (0.0, 1.57, 3.14, 4.71)]
        r1 = [bm_sp.verts.new(orig + d * l_len + (u * math.cos(a) + v_ax * math.sin(a)) * (w * 0.22)) for a in (0.0, 1.57, 3.14, 4.71)]
        su_vals.extend((0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0))
        fly.extend([d * (travel * 0.90) + droop] * 4 + [d * travel + droop] * 4)
        for i in range(4):
            bm_sp.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i])).smooth = False
        bm_sp.faces.new(r1).smooth = False
    sp_obj = _finish_bm("Pistol_Muzzle_Sparks", bm_sp, mats.get("impact_flash"), col, p_root, (mx + 0.006, 0.0, 0.0))
    sp_obj.data.attributes.new(name="spark_u", type="FLOAT", domain="POINT").data.foreach_set("value", su_vals)
    sp_obj.shape_key_add(name="Basis", from_mix=False)
    sp_fly = sp_obj.shape_key_add(name="Muzzle_Spark_Fly", from_mix=False)
    for i, vtx in enumerate(sp_obj.data.vertices):
        sp_fly.data[i].co = vtx.co + fly[i]
    return sp_obj, sp_fly


def build_muzzle_vfx(col: Any, mats: dict[str, Any], p_root: Any) -> dict[str, Any]:
    """Assemble organic feathered AgX amber-gold muzzle flash + gas bloom (`f=18..29`), arcing embers & curling gunsmoke (`f=26..64`)."""
    mx = C.PISTOL_MUZZLE_X
    flash_obj, bloom_obj = _build_feathered_flash_shells(col, mats, p_root, mx)
    smoke_obj = _build_curling_gunsmoke(col, mats, p_root, mx)
    sp_obj, sp_fly = _build_arcing_embers(col, mats, p_root, mx)

    ld = bpy.data.lights.new("Pistol_Muzzle_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.42, 0.06), 0.055, 0.0
    lobj = bpy.data.objects.new("Pistol_Muzzle_Flash_Light", ld)
    lobj.location, lobj.parent = (mx + 0.105, -0.036, 0.032), p_root
    col.objects.link(lobj)

    for fi, fsc, bsc in ((1, 0.01, 0.01), (17, 0.01, 0.01), (19, 0.85, 0.72), (22, 1.08, 0.96), (24, 1.18, 1.15), (26, 0.82, 1.05), (29, 0.01, 0.35), (32, 0.01, 0.01)):
        flash_obj.scale, bloom_obj.scale = (fsc, fsc, fsc), (bsc, bsc, bsc)
        flash_obj.keyframe_insert("scale", frame=fi)
        bloom_obj.keyframe_insert("scale", frame=fi)
    for fi, gsc_x, gsc_r in ((1, 0.05, 0.05), (25, 0.08, 0.08), (28, 0.42, 0.45), (33, 0.88, 0.82), (36, 1.05, 0.98), (44, 1.32, 1.25), (64, 1.65, 1.55)):
        smoke_obj.scale = (gsc_x, gsc_r, gsc_r)
        smoke_obj.keyframe_insert("scale", frame=fi)
    for fi, pw in ((1, 0.0), (19, 0.0), (22, 18.0), (24, 26.0), (26, 12.0), (28, 0.0), (1560, 0.0)):
        ld.energy = float(pw)
        ld.keyframe_insert("energy", frame=fi)
    for fi, val in ((17, 0.0), (19, 0.14), (24, 0.48), (30, 0.85), (36, 1.0)):
        sp_fly.value = val
        sp_fly.keyframe_insert("value", frame=fi)

    SA.keyframe_visibility(flash_obj, [(18, 29)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(bloom_obj, [(18, 31)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(smoke_obj, [(26, 64)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sp_obj, [(18, 34)], total_frames=C.TOTAL_FRAMES)
    return {"flash": flash_obj, "bloom": bloom_obj, "smoke": smoke_obj, "sparks": sp_obj, "light": lobj}
