"""hero_flame_vfx.py — Turbulent Napalm Rope, Velocity-Aligned Sparks/Droplets, Clinging Drips & Feathered AgX Flames (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import flamethrower_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _serpentine_arc_pt(u: float) -> Vector:
    p = Vector(C.gel_arc_point(u))
    env = C.smoothstep(0.001, 0.045, u) * (1.0 - 0.65 * C.smoothstep(0.92, 1.0, u))
    dy = env * (0.032 * math.sin(u * 52.0) + 0.018 * math.cos(u * 96.0 + 0.7))
    dz = env * (0.036 * math.sin(u * 44.0 + 1.1) + 0.016 * math.cos(u * 88.0 - 0.5))
    return p + Vector((0.0, dy, dz))


def _make_arc_segment_mesh(
    name: str, u0: float, u1: float, r_start: float, r_end: float, mat: Any, col: Any,
    amp: float = 0.24, rings: int = 16, segs: int = 22, seed: float = 0.0,
    z_lift: float = 0.0, flame_crest: bool = False, end_taper: bool = False, parent: Any | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); up_ref = Vector((0.0, 0.0, 1.0))
    p_start, p_end = _serpentine_arc_pt(u0), _serpentine_arc_pt(u1)
    tx = (p_end - p_start).normalized()
    ty = up_ref.cross(tx); ty = ty.normalized() if ty.length > 1e-5 else Vector((0.0, 1.0, 0.0))
    tz = tx.cross(ty).normalized()
    rot_m = Matrix((tx, ty, tz)).transposed(); rot_inv = rot_m.transposed()

    grid: list[list[Any]] = []
    for ri in range(rings + 1):
        t = ri / float(rings); u = C.lerp(u0, u1, t)
        p = _serpentine_arc_pt(u) + Vector((0.0, 0.0, z_lift * (max(0.0, u) ** 0.75)))
        tang = (_serpentine_arc_pt(min(1.0, u + 0.003)) - _serpentine_arc_pt(max(0.0, u - 0.003))).normalized()
        side = tang.cross(up_ref); side = side.normalized() if side.length > 1e-5 else Vector((0.0, 1.0, 0.0))
        norm = side.cross(tang).normalized()
        s_t = max(0.0, math.sin(math.pi * t))
        taper = (0.30 + 0.70 * (s_t ** 0.35)) if end_taper else 1.0
        pulse = (0.76 + 0.28 * math.sin(u * 42.0 + seed) + 0.16 * math.cos(u * 86.0 - seed * 1.3)) if flame_crest else (0.86 + 0.16 * math.sin(u * 56.0 + seed))
        wall_blend = (1.0 - 0.55 * C.smoothstep(0.955, 1.0, u)) if not flame_crest else (1.0 + 0.35 * C.smoothstep(0.94, 1.0, u))
        r_u = C.lerp(r_start, r_end, t) * taper * pulse * wall_blend
        row = []
        for si in range(segs):
            ang = math.tau * (si / float(segs))
            up_mask = max(0.0, math.sin(ang))
            crest = (1.0 + 1.12 * (up_mask ** 1.15) * (0.50 + 0.50 * math.sin(u * 108.0 + ang * 2.0 + seed) + 0.28 * math.cos(u * 172.0 - ang * 3.0))) if flame_crest else 1.0
            w = crest * (1.0 + amp * (math.sin(u * 68.0 + ang * 3.0 + seed) * math.cos(u * 35.0 - ang * 2.0) + 0.44 * math.sin(u * 124.0 + ang * 5.0)))
            row.append(bm.verts.new(rot_inv @ ((p - p_start) + (side * math.cos(ang) + norm * math.sin(ang)) * (r_u * w))))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.rotation_euler, obj.visible_shadow = p_start, rot_m.to_euler("XYZ"), False
    return _link(col, obj, parent)


def _hash(seed: float) -> float:
    x = math.sin(seed * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def _make_billowing_flame_plume(name: str, height: float, rad_x: float, rad_y: float, mat: Any, col: Any, seed: float = 0.0, lean_y: float = 0.0, parent: Any | None = None) -> Any:
    """Asymmetric curling turbulent 3D flame tongue with UVMap (uv.y=0..1) for organic tip erosion."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    rings, segs, grid = 24, 24, []
    for ri in range(rings + 1):
        u = ri / float(rings)
        s_u = max(0.0, math.sin(math.pi * (u ** 0.78)))
        waist = 0.78 + 0.28 * math.sin(u * 10.5 + seed) + 0.12 * math.cos(u * 18.0 - seed * 1.4)
        prof = max(0.03, (s_u ** 0.46) * (1.0 - 0.30 * u) * waist)
        curl_x = -0.09 * (u ** 1.25) + 0.065 * math.sin(u * 6.4 + seed) * u
        curl_y = lean_y * (u ** 1.35) + 0.115 * math.sin(u * 5.8 + seed * 1.7) * u
        row = []
        for si in range(segs):
            ang = math.tau * (si / float(segs)) + 1.35 * u * (1.0 if lean_y >= 0.0 else -1.0)
            billow = 1.0 + 0.30 * math.sin(ang * 3.0 + u * 8.2 + seed) + 0.18 * math.cos(ang * 5.0 - u * 6.5 + seed * 0.6)
            row.append(bm.verts.new((curl_x + rad_x * prof * billow * math.cos(ang), curl_y + rad_y * prof * billow * math.sin(ang), u * height)))
        grid.append(row)
    for ri in range(rings):
        u0, u1 = ri / float(rings), (ri + 1) / float(rings)
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
            for lp, uv in zip(f.loops, ((si / segs, u0), (sn / segs, u0), (sn / segs, u1), (si / segs, u1))):
                lp[uv_layer].uv = uv
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False
    return _link(col, obj, parent)


def _make_viscous_splat(name: str, scale_xyz: tuple[float, float, float], mat: Any, col: Any, subdiv: int = 4, amp: float = 0.12, seed: float = 0.0, teardrop: bool = False, parent: Any | None = None) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        d = 1.0 + amp * (math.sin(p.y * 3.2 + seed) * math.cos(p.z * 3.0 - seed) + 0.42 * math.sin(p.z * 5.2 + p.y * 4.6 + seed * 1.4))
        taper = (1.18 - 0.56 * p.z) if teardrop else 1.0
        meander = (0.28 * math.sin(p.z * 4.2 + seed) * (1.0 - p.z * p.z)) if teardrop else 0.0
        v.co = Vector((p.x * scale_xyz[0] * d, (p.y * d * taper + meander) * scale_xyz[1], p.z * scale_xyz[2] * d))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False
    return _link(col, obj, parent)


def _make_soot_wisp(name: str, height: float, radius: float, mat: Any, col: Any, seed: float) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); rings, segs, grid = 18, 14, []
    for ri in range(rings + 1):
        u = ri / float(rings)
        r = radius * (0.48 + 1.55 * math.sin(math.pi * min(1.0, u * 0.90)))
        dx, dy = -0.18 * u + 0.22 * u * math.sin(u * 4.2 + seed), 0.28 * u * math.cos(u * 3.6 - seed)
        grid.append([bm.verts.new((dx + r * math.cos(math.tau * s / segs + 2.2 * u), dy + r * math.sin(math.tau * s / segs + 2.2 * u), u * height)) for s in range(segs)])
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False
    return _link(col, obj, None)


def _make_point_light(
    name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, col: Any, spec_fac: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.energy, ld.shadow_soft_size = rgb, 0.0, radius
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    lo = bpy.data.objects.new(name, ld); lo.location = loc
    return _link(col, lo, None)


def _build_gel_rope_arc(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any], list[Any]]:
    cores, flames, wisps, n_segs = [], [], [], 24
    f_ign, f_hit = float(C.EV["muzzle_ignite"]), float(C.EV["concrete_splash"])
    core_mat = mats.get("burning_gel_core", mats["burning_gel_rope"])
    for idx in range(n_segs):
        u0, u1 = max(0.0, idx / float(n_segs) - 0.005), min(1.0, (idx + 1) / float(n_segs) + 0.005)
        u0_fire = 0.0005 if idx == 0 else u0
        f_on, f_off = int(round(C.lerp(f_ign, f_hit, u0))), min(C.TOTAL_FRAMES, int(round(1605.0 + 65.0 * u1)) + 4)
        hot_core = _make_arc_segment_mesh(f"VFX_BurningRopeCore_{idx:02d}", u0_fire, u1, 0.024 + 0.068 * u0_fire, 0.024 + 0.068 * u1, core_mat, col, amp=0.30, rings=16, segs=18, seed=1.1 + idx * 0.9, z_lift=0.036, flame_crest=False, end_taper=False, parent=parent)
        flame = _make_arc_segment_mesh(f"VFX_BurningRope_{idx:02d}", u0_fire, u1, 0.044 + 0.116 * u0_fire, 0.044 + 0.116 * u1, mats["burning_gel_rope"], col, amp=0.48, rings=18, segs=24, seed=0.4 + idx * 0.7, z_lift=0.105, flame_crest=True, end_taper=False, parent=parent)
        SA.keyframe_visibility(hot_core, [(f_on, f_off)], total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(flame, [(f_on, f_off)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set([f_on, min(C.TOTAL_FRAMES, f_on + 8), f_off - 10, f_off]) | set(range(f_on, f_off, 16))):
            ramp = C.smoothstep(float(f_on), float(f_on + 8), float(fi))
            tail = 1.0 - C.smoothstep(float(f_off - 10), float(f_off), float(fi))
            rad_s = max(0.10, tail * (0.35 + 0.65 * ramp))
            sc = (max(0.08, ramp), rad_s, rad_s)
            flame.scale = sc; flame.keyframe_insert("scale", frame=fi)
            hot_core.scale = sc; hot_core.keyframe_insert("scale", frame=fi)
        cores.append(hot_core); flames.append(flame)
        if idx % 2 == 0 and idx < n_segs - 1:
            px, py, pz = _serpentine_arc_pt(0.5 * (u0 + u1))
            wisp = _make_soot_wisp(f"VFX_SootWisp_{idx:02d}", 1.35 + 0.75 * u1, 0.18 + 0.22 * u1, mats["soot_wisp"], col, idx * 1.3)
            wisp.location = (px, py, pz + 0.12)
            SA.keyframe_visibility(wisp, [(min(C.TOTAL_FRAMES, f_on + 6), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            for fi in sorted(set(range(f_on + 6, C.TOTAL_FRAMES + 1, 24)) | {min(C.TOTAL_FRAMES, f_on + 6), C.TOTAL_FRAMES}):
                wisp.location = (px, py + 0.08 * math.sin(fi * 0.05 + idx), pz + 0.12 + 0.15 * math.sin(fi * 0.07 + idx))
                wisp.keyframe_insert("location", frame=fi)
            wisps.append(wisp)
    return cores, flames, wisps


def _build_concrete_splash_and_drips(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    wx, wz, f_hit = C.WALL_X - 0.004, C.WALL_HIT_Z, C.EV["concrete_splash"]
    core_mat = mats.get("burning_gel_core", mats["splash_fire"])
    gel_patch = _make_viscous_splat("VFX_ConcreteGelSplash", (0.010, 0.38, 0.30), mats["splash_gel"], col, subdiv=4, amp=0.26, seed=2.1, parent=parent)
    gel_patch.location = (wx, 0.0, wz)
    SA.keyframe_visibility(gel_patch, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    molten_bed = _make_viscous_splat("VFX_ConcreteMoltenCore", (0.015, 0.24, 0.19), core_mat, col, subdiv=3, amp=0.24, seed=3.7, parent=parent)
    molten_bed.location = (wx - 0.012, 0.0, wz)
    SA.keyframe_visibility(molten_bed, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    sats = []
    for si, (sy, sz, ry, rz) in enumerate((
        (-0.37, 0.18, 0.22, 0.15), (0.31, 0.12, 0.24, 0.17), (-0.23, -0.19, 0.19, 0.22),
        (0.28, -0.16, 0.20, 0.22), (-0.49, -0.04, 0.14, 0.12), (0.46, 0.06, 0.15, 0.13),
    )):
        sat = _make_viscous_splat(f"VFX_ConcreteSplatLobe_{si}", (0.009, ry, rz), mats["splash_gel"], col, subdiv=3, amp=0.24, seed=4.5 + si * 2.3, parent=parent)
        sat.location = (wx, sy, wz + sz); SA.keyframe_visibility(sat, [(f_hit + 1 + (si % 3), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES); sats.append(sat)

    drips = []
    for i, (dy, dz0, len_m, wy_r) in enumerate((
        (-0.56,  0.11, 0.38, 0.012), (-0.48, -0.06, 0.68, 0.017), (-0.39,  0.21, 0.28, 0.010), (-0.31,  0.02, 0.92, 0.023),
        (-0.23, -0.14, 0.54, 0.015), (-0.15,  0.17, 0.80, 0.019), (-0.08, -0.05, 0.44, 0.013), (-0.01,  0.12, 0.96, 0.022),
        ( 0.07, -0.10, 0.34, 0.011), ( 0.14,  0.15, 0.86, 0.020), ( 0.21, -0.03, 0.62, 0.016), ( 0.29,  0.19, 0.26, 0.010),
        ( 0.36, -0.09, 0.74, 0.018), ( 0.44,  0.08, 0.48, 0.014), ( 0.51, -0.02, 0.32, 0.011), ( 0.58,  0.13, 0.22, 0.009),
    )):
        dr = _make_viscous_splat(f"VFX_ConcreteDrip_{i:02d}", (0.009, wy_r, 0.50), mats["splash_gel"], col, subdiv=3, amp=0.18, seed=7.3 + i * 2.1, teardrop=True, parent=parent)
        SA.keyframe_visibility(dr, [(f_hit + 2 + (i % 4), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES); drips.append((dr, dy, dz0, len_m))

    tongues = []
    for i, (ty, tz0, th, rx, ry, lean) in enumerate((
        (-0.04, -0.08, 1.50, 0.17, 0.24,  0.24), (-0.30, -0.11, 1.24, 0.14, 0.19, -0.26), ( 0.26, -0.06, 1.32, 0.15, 0.20,  0.28),
        (-0.16, -0.20, 0.96, 0.12, 0.17, -0.18), ( 0.14, -0.18, 1.06, 0.13, 0.17,  0.16), (-0.46, -0.05, 0.74, 0.10, 0.14, -0.22),
        ( 0.43, -0.04, 0.82, 0.11, 0.15,  0.25), ( 0.06,  0.15, 1.18, 0.13, 0.18, -0.20), (-0.20,  0.10, 0.88, 0.11, 0.15,  0.19),
    )):
        loc = (wx - 0.08 - 0.025 * (i % 3), ty, wz + tz0)
        tg = _make_billowing_flame_plume(f"VFX_ConcreteFlamePlume_{i}", th, rx, ry, mats["splash_fire"], col, seed=3.1 + i * 2.3, lean_y=lean, parent=parent)
        tg_c = _make_billowing_flame_plume(f"VFX_ConcreteFlameCore_{i}", th * 0.72, rx * 0.54, ry * 0.54, core_mat, col, seed=5.4 + i * 1.9, lean_y=lean * 0.85, parent=parent)
        tg.location, tg_c.location = loc, (loc[0] + 0.015, loc[1], loc[2] + 0.02)
        SA.keyframe_visibility(tg, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(tg_c, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        tongues.append((tg, tg_c, i))

    wall_soot = []
    for i, (sy, sz, sr, sh) in enumerate((
        (-0.50, 0.28, 0.26, 1.75), (-0.34, 0.44, 0.30, 1.95), (-0.16, 0.56, 0.34, 2.20), (0.02, 0.62, 0.34, 2.30),
        ( 0.18, 0.54, 0.32, 2.15), ( 0.34, 0.42, 0.29, 1.90), ( 0.48, 0.30, 0.26, 1.75), (-0.06, 0.38, 0.30, 2.00),
    )):
        sw = _make_soot_wisp(f"VFX_WallSoot_{i}", sh, sr, mats["soot_wisp"], col, 9.1 + i * 1.7)
        sw.location = (wx - 0.16 - 0.04 * (i % 2), sy, wz + sz); SA.keyframe_visibility(sw, [(f_hit + 5, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES); wall_soot.append(sw)

    wall_light = _make_point_light("VFX_WallContactGlow", (C.WALL_X - 0.52, -0.14, wz + 0.08), (1.0, 0.38, 0.012), 0.22, col, spec_fac=0.35)
    for fi in sorted(set(range(f_hit - 2, C.TOTAL_FRAMES + 1, 6)) | {1, f_hit, 1520, 1562, 1644, C.TOTAL_FRAMES}):
        st = C.concrete_splash_state(float(fi)); r_s, b_i = max(0.04, st["radius_m"] / 0.52), st["burn_intensity"]
        drip_f = C.clamp(st["drip_m"] / 0.37, 0.0, 1.0)
        gel_patch.scale = (1.0, r_s, r_s * 0.90); gel_patch.keyframe_insert("scale", frame=fi)
        molten_bed.scale = (1.0, max(0.05, r_s * b_i), max(0.05, r_s * b_i * 0.88)); molten_bed.keyframe_insert("scale", frame=fi)
        for sat in sats:
            sat.scale = (1.0, r_s * 0.92, r_s * 0.92); sat.keyframe_insert("scale", frame=fi)
        wall_light.data.energy = 260.0 * b_i * (0.88 + 0.16 * math.sin(fi * 0.62)); wall_light.data.keyframe_insert("energy", frame=fi)
        for tg, tg_c, ti in tongues:
            tf = 0.86 + 0.24 * math.sin(fi * 0.54 + ti * 1.3)
            sc_t = (max(0.06, b_i * r_s), max(0.06, b_i * r_s * tf), max(0.06, b_i * (0.78 + 0.32 * tf)))
            tg.scale = sc_t; tg.keyframe_insert("scale", frame=fi)
            tg_c.scale = sc_t; tg_c.keyframe_insert("scale", frame=fi)
        for idx, (dr, dy, dz0, len_m) in enumerate(drips):
            cur_len = len_m * (0.42 + 0.58 * drip_f)
            dr.location = (wx, dy, wz + dz0 - 0.5 * cur_len)
            dr.scale = (max(0.1, b_i), max(0.1, b_i * (0.90 + 0.10 * math.sin(fi * 0.45 + idx))), max(0.06, b_i * cur_len))
            dr.keyframe_insert("location", frame=fi); dr.keyframe_insert("scale", frame=fi)
    return {"gel_patch": gel_patch, "fire_blanket": tongues[0][0], "fire_tongues": [t[0] for t in tongues], "drips": [d[0] for d in drips], "wall_soot": wall_soot, "wall_light": wall_light}


def _build_sparks_and_droplets(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Organic randomized gravity-arc amber cinders (`slen 4-10mm`, `rad 1.2-2.0mm`, ZERO parallel white rows!) & droplets."""
    items: list[Any] = []
    for i in range(56):
        is_arc, is_wall = (i >= 46), (24 <= i < 46)
        k = (i - 46) if is_arc else ((i - 24) if is_wall else i)
        h1, h2, h3, h4 = _hash(i * 3.7 + 1.1), _hash(i * 7.3 + 2.9), _hash(i * 11.9 + 5.3), _hash(i * 17.1 + 8.7)
        rad, slen = 0.0012 + 0.0008 * h1, 0.0040 + 0.0060 * h2
        sp = _make_viscous_splat(f"VFX_Spark_{i:02d}", (slen, rad, rad), mats["spark_amber"], col, subdiv=1, amp=0.04, seed=i * 1.9)
        f0 = (C.EV["muzzle_ignite"] + 18 + int(h3 * 220)) if is_arc else ((C.EV["concrete_splash"] + int(h3 * 36)) if is_wall else (C.EV["flare_pop"] + int(h3 * 65)))
        dur = int(34 + 26 * h4)
        az, el = (h1 - 0.5) * 2.4, (h2 - 0.32) * 1.7
        spd, grav = 0.55 + 0.95 * h4, 0.95 + 0.90 * h3
        arc_base = _serpentine_arc_pt(0.06 + 0.80 * h1) if is_arc else Vector((0.0, 0.0, 0.0))
        SA.keyframe_visibility(sp, [(f0, min(C.TOTAL_FRAMES, f0 + dur))], total_frames=C.TOTAL_FRAMES)
        def _pos(u: float, arc: bool = is_arc, wall: bool = is_wall, a: float = az, e: float = el, s: float = spd, g: float = grav, ab: Vector = arc_base) -> Vector:
            if arc:
                return ab + Vector((1.55 * s * u, 0.55 * math.sin(a) * u, 0.65 * math.sin(e) * u - g * u * u))
            if wall:
                return Vector((C.WALL_X - 0.05 - 1.65 * s * u, 1.35 * math.sin(a) * u, C.WALL_HIT_Z + 1.10 * math.sin(e) * u - g * u * u))
            return Vector((C.MUZZLE_X + 0.02 + 1.35 * s * u, 0.42 * math.sin(a) * u, C.WAND_Z + 0.01 + 0.52 * math.sin(e) * u - g * 0.72 * u * u))
        for step in range(0, dur + 1, 4):
            fi, u = min(C.TOTAL_FRAMES, f0 + step), step / float(dur)
            p0, vel = _pos(u), _pos(min(1.0, u + 0.04)) - _pos(u)
            sp.location = p0
            if vel.length > 1e-5:
                sp.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
        items.append(sp)

    for j in range(14):
        is_wall, k = (j >= 8), (j - 8 if j >= 8 else j)
        dr = _make_viscous_splat(f"VFX_FlameDrop_{j:02d}", (0.015, 0.006, 0.006), mats["splash_gel"], col, subdiv=2, amp=0.10, seed=11.0 + j)
        f0, dur = ((C.EV["concrete_splash"] + 2 + k * 6) if is_wall else (C.EV["muzzle_ignite"] + 6 + k * 8)), 52
        SA.keyframe_visibility(dr, [(f0, min(C.TOTAL_FRAMES, f0 + dur))], total_frames=C.TOTAL_FRAMES)
        p_orig = Vector((C.WALL_X - 0.08, -0.35 + 0.14 * k, C.WALL_HIT_Z + 0.12)) if is_wall else _serpentine_arc_pt(0.015 + 0.055 * (k / 7.0))
        vx, vy, vz0 = ((-0.75 - 0.25 * (k % 3), -0.30 + 0.12 * k, 0.35 + 0.15 * (k % 3)) if is_wall else (1.35 + 0.30 * (k % 3), -0.18 + 0.06 * k, 0.18 - 0.04 * k))
        for step in range(0, dur + 1, 5):
            fi, t = min(C.TOTAL_FRAMES, f0 + step), step / float(C.FPS)
            p0, vel = p_orig + Vector((vx * t, vy * t, vz0 * t - 4.9 * t * t)), Vector((vx, vy, vz0 - 9.8 * t))
            dr.location = (p0.x, p0.y, max(0.02, p0.z))
            if vel.length > 1e-5:
                dr.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
            dr.keyframe_insert("location", frame=fi); dr.keyframe_insert("rotation_euler", frame=fi)
        items.append(dr)
    return items


def build_flame_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    arc_root, wall_root = local_roots.get("vfx") or local_roots.get("hero"), local_roots.get("hero")
    core_mat = mats.get("burning_gel_core", mats["burning_gel_rope"])
    cores, flames, wisps = _build_gel_rope_arc(col, mats, arc_root)
    splash = _build_concrete_splash_and_drips(col, mats, wall_root)
    sparks = _build_sparks_and_droplets(col, mats)

    roar = _make_arc_segment_mesh("VFX_MuzzleRoarPlume", 0.0005, 0.074, 0.042, 0.142, mats["burning_gel_rope"], col, amp=0.48, rings=18, segs=24, seed=2.2, z_lift=0.105, flame_crest=True, end_taper=False, parent=arc_root)
    roar_core = _make_arc_segment_mesh("VFX_MuzzleRoarCore", 0.0005, 0.068, 0.024, 0.088, core_mat, col, amp=0.30, rings=16, segs=18, seed=3.6, z_lift=0.040, flame_crest=False, end_taper=False, parent=arc_root)
    SA.keyframe_visibility(roar, [(C.EV["muzzle_ignite"], 1640)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(roar_core, [(C.EV["muzzle_ignite"], 1640)], total_frames=C.TOTAL_FRAMES)
    for fi in sorted(set(range(1118, 1650, 8)) | {1, 1127, 1170, 1380, 1474, 1520, C.TOTAL_FRAMES}):
        ut, uh = C.gel_jet_progress(float(fi))
        active = 1.0 if (uh > 0.001 and ut < 0.95) else 0.0
        s = max(0.05, active * C.smoothstep(1126.0, 1142.0, float(fi)) * (0.90 + 0.14 * math.sin(fi * 0.73)))
        sc = (min(1.0, s * 1.10), s, s)
        roar.scale = sc; roar.keyframe_insert("scale", frame=fi)
        roar_core.scale = sc; roar_core.keyframe_insert("scale", frame=fi)
    print(f"[hero_flame_vfx] Built {len(flames)} multi-shell arc segs, {len(splash['fire_tongues'])} AgX plumes, {len(splash['drips'])} rivulets & {len(sparks)} sparks/droplets.", flush=True)
    return {"gel_cores": cores, "flame_segments": flames, "soot_wisps": wisps, "muzzle_roar": roar, "sparks": sparks, "lights": (splash["wall_light"],), **splash}
