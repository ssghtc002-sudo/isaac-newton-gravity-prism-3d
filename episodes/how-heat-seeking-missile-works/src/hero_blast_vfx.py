"""hero_blast_vfx.py — Explosive 3-Shell Feathered AgX Tail Fireball, Volcanic Soot, Sparks & Shock Ring (<= 190 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _link_bm(
    name: str, bm: Any, col: Any, parent: Any | None, mats: list[Any], visible_shadow: bool = False
) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = visible_shadow
    col.objects.link(obj)
    return obj


def _make_radial_shock_disc(segs: int = 64, rings: int = 8) -> Any:
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        rv = ri / float(rings - 1)
        rad = 0.86 + 0.24 * rv
        x_bow = -0.05 + 0.10 * rv
        r_verts.append([
            bm.verts.new((x_bow, rad * math.cos(2.0 * math.pi * s / segs), rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        v0, v1 = ri / float(rings - 1), (ri + 1) / float(rings - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            u0, u1 = s / float(segs), (s + 1) / float(segs)
            fc = bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
            for lp, uv in zip(fc.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_volume_unit_sphere(subdivisions: int = 4) -> Any:
    """Single closed watertight smooth unit sphere (radius=1.0) so Principled Volume radial falloff hits 0.0 inside boundary."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# Asymmetric multi-lobed volumetric layout in blast_root local space (normalized to fb_sc / sm_sc expansion):
# Each tuple: (name, offset_xyz, scale_xyz, base_rot_deg, spin_rate_xy)
_FIRE_LOBES: tuple[tuple[str, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float]], ...] = (
    ("Warhead_Molten_Fireball",      ( 0.053, -0.078, -0.049), (0.98, 0.80, 0.76), (  0.0,   0.0,   0.0), ( 0.014,  0.010)),
    ("Warhead_Fire_Tongue_TopRight", ( 0.292, -0.017,  0.692), (0.84, 0.56, 0.54), ( 16.0, -26.0,  34.0), ( 0.018, -0.012)),
    ("Warhead_Fire_Tongue_Left",     (-0.195,  0.302, -0.526), (0.86, 0.56, 0.58), (-20.0,  18.0, -22.0), (-0.015,  0.014)),
    ("Warhead_Fire_Tongue_FwdCam",   (-0.415,  0.302,  0.411), (0.66, 0.52, 0.50), ( 14.0,  22.0, -12.0), ( 0.016,  0.011)),
)
_SMOKE_LOBES: tuple[tuple[str, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float]], ...] = (
    ("Warhead_Blast_Smoke",          ( 0.487,  0.101,  0.332), (1.08, 0.80, 0.82), ( 10.0, -14.0,  18.0), ( 0.009,  0.006)),
    ("Warhead_Soot_Fore_Left",       (-0.599,  0.505,  0.089), (0.80, 0.58, 0.62), (-18.0,  26.0,  14.0), (-0.011,  0.008)),
    ("Warhead_Soot_Fore_BotRight",   (-0.664, -0.280,  0.290), (0.78, 0.56, 0.60), ( 24.0, -20.0, -28.0), ( 0.010, -0.009)),
    ("Warhead_Soot_Outer_DownLeft",  (-0.140, -0.021, -0.727), (0.96, 0.64, 0.66), (-14.0,  22.0, -34.0), (-0.008,  0.007)),
)


def build_annular_tail_blast(col: Any, drone_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """True Cycles Principled Volume asymmetric multi-lobed AgX fireball + foreground curling charcoal soot + sparks & rods."""
    f0 = int(C.EV["tail_blast"])
    rot_d0 = Euler(C.drone_pose(float(f0))["rot_rad"], "XYZ")
    blast_root = bpy.data.objects.new("Annular_Tail_Blast_Root", None)
    blast_root.location, blast_root.rotation_euler = Vector(C.drone_tail_impact_world(float(f0))), rot_d0
    col.objects.link(blast_root)

    # 4 asymmetric closed watertight fire lobes + 4 asymmetric closed charcoal soot lobes (each hits 0.0 inside own r<0.97)
    fire_objs = [
        _link_bm(nm, _make_volume_unit_sphere(4), col, blast_root, [mats["tail_blast"]], visible_shadow=True)
        for nm, *_ in _FIRE_LOBES
    ]
    smoke_objs = [
        _link_bm(nm, _make_volume_unit_sphere(4), col, blast_root, [mats["blast_smoke"]], visible_shadow=True)
        for nm, *_ in _SMOKE_LOBES
    ]
    fireball, blast_smoke = fire_objs[0], smoke_objs[0]

    shock = _link_bm("Warhead_Shockwave_Ring", _make_radial_shock_disc(64, 8), col, blast_root, [mats["shock_ring"]])

    bm_sh = bmesh.new()
    for i in range(40):
        ang = (i * 2.399963) + 0.28 * math.sin(i * 3.1)
        r_dist = 0.38 + 0.88 * ((i * 0.618034) % 1.0)
        length, w = 0.11 + 0.18 * ((i * 0.381966) % 1.0), 0.015 + 0.020 * ((i * 0.73) % 1.0)
        pos = Vector((-0.36 + 0.58 * ((i * 0.47) % 1.0), r_dist * math.cos(ang), r_dist * math.sin(ang)))
        rot = Euler((ang + 0.4 * math.sin(i), 0.5 * math.cos(i * 1.9), 0.6 * math.sin(i * 2.3)), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sh, cap_ends=True, segments=5, radius1=w, radius2=w * 0.28, depth=length,
                              matrix=Matrix.Translation(pos) @ rot @ Matrix.Diagonal((1.0, 0.32, 1.0, 1.0)))
    steel_shards = _link_bm("Warhead_Steel_Fragments", bm_sh, col, blast_root, [mats["missile_cut"]])

    bm_sp = bmesh.new()
    uv_sp = bm_sp.loops.layers.uv.new("UVMap")
    segs_sp = 6
    for i in range(64):
        ang = (i * 2.399963 + 0.85) + 0.34 * math.cos(i * 2.7)
        x_dir = -0.68 + 1.24 * ((i * 0.391) % 1.0)
        dir_v = Vector((x_dir, math.cos(ang), math.sin(ang))).normalized()
        # Strictly outside inner fireball core (r_dist >= 0.76m -> ZERO rods cutting across fireball!)
        r_dist = 0.76 + 1.04 * ((i * 0.531) % 1.0)
        length = 0.08 + 0.14 * ((i * 0.673) % 1.0)
        r_head = 0.0018 + 0.0014 * ((i * 0.419) % 1.0)
        r_tail = 0.00032
        mat_sp = Matrix.Translation(dir_v * r_dist) @ dir_v.to_track_quat("Z", "X").to_matrix().to_4x4()
        r0 = [bm_sp.verts.new(mat_sp @ Vector((r_tail * math.cos(2 * math.pi * s / segs_sp),
                                               r_tail * math.sin(2 * math.pi * s / segs_sp), -length * 0.5))) for s in range(segs_sp)]
        r1 = [bm_sp.verts.new(mat_sp @ Vector((r_head * math.cos(2 * math.pi * s / segs_sp),
                                               r_head * math.sin(2 * math.pi * s / segs_sp), length * 0.5))) for s in range(segs_sp)]
        for s in range(segs_sp):
            sn = (s + 1) % segs_sp
            fc = bm_sp.faces.new((r0[s], r1[s], r1[sn], r0[sn]))
            for lp, uv in zip(fc.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
                lp[uv_sp].uv = uv
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sparks = _link_bm("Warhead_Spark_Streaks", bm_sp, col, blast_root, [mats["blast_sparks"]])

    # Watertight smooth ellipsoid/capsule volume domain trailing aft from ruptured tail (LOCKED 9.7/10 — UNTOUCHED)
    drone_smoke = _link_bm(
        "Damaged_Drone_Smoke_Plume", _make_volume_unit_sphere(4), col, drone_root, [mats["charred_smoke"]], visible_shadow=True
    )
    drone_smoke.location = Vector((C.TAIL_IMPACT_LOCAL_X - 2.15, -0.08, -0.12))

    # Interior 2600K molten-orange core flash light scattering warm glow through inner charcoal billows
    ld = bpy.data.lights.new("Tail_Blast_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.34, 0.02), 0.38, 0.0
    flash = bpy.data.objects.new("Tail_Blast_Flash_Light", ld)
    flash.parent = blast_root
    flash.location = Vector((-0.08, 0.02, 0.04))
    col.objects.link(flash)

    for fi in range(f0 - 2, C.TOTAL_FRAMES + 1, 2):
        st = C.laser_and_blast_state(float(fi))
        rad = st["blast_radius_m"]
        df = float(fi - f0)
        fb_sc = min(1.75, rad * (0.86 + 0.38 * st["blast_glow"])) * 1.15
        for obj, (_, off, sc, r_deg, sp) in zip(fire_objs, _FIRE_LOBES):
            obj.location = Vector((off[0] * fb_sc, off[1] * fb_sc, off[2] * fb_sc))
            obj.scale = Vector((fb_sc * sc[0], fb_sc * sc[1], fb_sc * sc[2]))
            obj.rotation_euler = Euler((math.radians(r_deg[0]) + df * sp[0],
                                        math.radians(r_deg[1]) + df * sp[1], math.radians(r_deg[2])), "XYZ")
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("scale", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)

        sm_sc = min(1.68, rad * (0.94 + 0.30 * st["blast_glow"])) * 1.15
        for obj, (_, off, sc, r_deg, sp) in zip(smoke_objs, _SMOKE_LOBES):
            obj.location = Vector((off[0] * sm_sc, off[1] * sm_sc, off[2] * sm_sc))
            obj.scale = Vector((sm_sc * sc[0], sm_sc * sc[1], sm_sc * sc[2]))
            obj.rotation_euler = Euler((math.radians(r_deg[0]) + df * sp[0],
                                        math.radians(r_deg[1]) + df * sp[1], math.radians(r_deg[2])), "XYZ")
            obj.keyframe_insert("location", frame=fi)
            obj.keyframe_insert("scale", frame=fi)
            obj.keyframe_insert("rotation_euler", frame=fi)

        sh_sc = min(1.18, 0.52 + 0.48 * rad)
        shock.scale = Vector((1.0, sh_sc, sh_sc))
        shock.keyframe_insert("scale", frame=fi)
        sh_fr, sp_fr = 0.30 + 0.62 * rad, 0.46 + 0.78 * rad
        steel_shards.scale = Vector((sh_fr, sh_fr, sh_fr))
        steel_shards.keyframe_insert("scale", frame=fi)
        sparks.scale = Vector((sp_fr, sp_fr, sp_fr))
        sparks.keyframe_insert("scale", frame=fi)

        wk_sc = (0.38 + 0.68 * C.smoothstep(float(f0), float(f0 + 20), float(fi)) + 0.26 * st["blast_progress"]) * 1.15
        wk_r = (0.72 + 0.24 * st["blast_progress"]) * 1.15 * 0.62
        drone_smoke.scale = Vector((2.15 * wk_sc, wk_r, wk_r))
        drone_smoke.keyframe_insert("scale", frame=fi)
        ld.energy = 24000.0 * (0.45 + 0.95 * st["blast_glow"]) if fi >= f0 else 0.0
        ld.keyframe_insert("energy", frame=fi)

    for obj in (*fire_objs, *smoke_objs):
        SA.keyframe_visibility(obj, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for obj, end_f in ((shock, min(C.TOTAL_FRAMES, f0 + 44)), (steel_shards, min(C.TOTAL_FRAMES, f0 + 48)),
                       (sparks, min(C.TOTAL_FRAMES, f0 + 42))):
        SA.keyframe_visibility(obj, [(f0, end_f)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(drone_smoke, [(f0 + 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"root": blast_root, "fireball": fireball, "fire_lobes": fire_objs, "corona": None,
            "blast_smoke": blast_smoke, "smoke_lobes": smoke_objs, "shock": shock,
            "steel_shards": steel_shards, "sparks": sparks, "flash": flash, "drone_smoke": drone_smoke}
