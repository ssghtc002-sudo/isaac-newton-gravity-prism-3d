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
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import flamethrower_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0: mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _serpentine_arc_pt(u: float) -> Vector:
    p, env = Vector(C.gel_arc_point(u)), C.smoothstep(0.001, 0.045, u) * (1.0 - 0.65 * C.smoothstep(0.92, 1.0, u))
    return p + Vector((0.0, env * (0.032 * math.sin(u * 52.0) + 0.018 * math.cos(u * 96.0 + 0.7)), env * (0.036 * math.sin(u * 44.0 + 1.1) + 0.016 * math.cos(u * 88.0 - 0.5))))


def _make_arc_segment_mesh(
    name: str, u0: float, u1: float, r_root: float, r_far: float, mat: Any, col: Any,
    amp: float = 0.24, rings: int = 16, segs: int = 22, seed: float = 0.0,
    z_lift: float = 0.0, flame_crest: bool = False, open_root: bool = False, parent: Any | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap"); up_ref = Vector((0.0, 0.0, 1.0))
    p_start, p_end = _serpentine_arc_pt(u0), _serpentine_arc_pt(u1)
    tx = (p_end - p_start).normalized(); ty = up_ref.cross(tx)
    ty = ty.normalized() if ty.length > 1e-5 else Vector((0.0, 1.0, 0.0)); tz = tx.cross(ty).normalized()
    rot_m = Matrix((tx, ty, tz)).transposed(); rot_inv = rot_m.transposed(); grid: list[list[Any]] = []
    for ri in range(rings + 1):
        t = ri / float(rings); u = C.lerp(u0, u1, t)
        p = _serpentine_arc_pt(u) + Vector((0.0, 0.0, z_lift * (max(0.0, u) ** 0.85)))
        tang = (_serpentine_arc_pt(min(1.0, u + 0.003)) - _serpentine_arc_pt(max(0.0, u - 0.003))).normalized()
        side = tang.cross(up_ref); side = side.normalized() if side.length > 1e-5 else Vector((0.0, 1.0, 0.0)); norm = side.cross(tang).normalized()
        pulse = (0.78 + 0.24 * math.sin(u * 42.0 + seed) + 0.14 * math.cos(u * 86.0 - seed * 1.3)) if flame_crest else (0.88 + 0.14 * math.sin(u * 56.0 + seed))
        wall_blend = (1.0 - 0.55 * C.smoothstep(0.955, 1.0, u)) if not flame_crest else (1.0 + 0.35 * C.smoothstep(0.94, 1.0, u))
        r_u, amp_u, row = (r_root + (r_far - r_root) * (max(0.0, u) ** 0.65)) * pulse * wall_blend, amp * C.smoothstep(0.0, 0.012, u), []
        for si in range(segs):
            ang = math.tau * (si / float(segs)); up_mask = max(0.0, math.sin(ang))
            crest = (1.0 + 1.15 * C.smoothstep(0.0, 0.018, u) * (up_mask ** 1.15) * (0.50 + 0.50 * math.sin(u * 108.0 + ang * 2.0 + seed) + 0.28 * math.cos(u * 172.0 - ang * 3.0))) if flame_crest else 1.0
            w = crest * (1.0 + amp_u * (math.sin(u * 68.0 + ang * 3.0 + seed) * math.cos(u * 35.0 - ang * 2.0) + 0.44 * math.sin(u * 124.0 + ang * 5.0)))
            row.append(bm.verts.new(rot_inv @ ((p - p_start) + (side * math.cos(ang) + norm * math.sin(ang)) * (r_u * w))))
        grid.append(row)
    for ri in range(rings):
        ux0, ux1 = ((ri / float(rings)), ((ri + 1) / float(rings))) if open_root else (1.0, 1.0)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
            for lp, uv in zip(f.loops, ((ux0, 0.0), (ux1, 0.0), (ux1, 0.0), (ux0, 0.0))): lp[uv_layer].uv = uv
    for cap in (([bm.faces.new(grid[0][::-1])] if not open_root else []) + [bm.faces.new(grid[rings])]):
        for lp in cap.loops: lp[uv_layer].uv = (1.0, 0.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler, obj.visible_shadow = p_start, rot_m.to_euler("XYZ"), False
    return _link(col, obj, parent)


def _hash(seed: float) -> float:
    x = math.sin(seed * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def _make_billowing_flame_plume(name: str, height: float, rad_x: float, rad_y: float, mat: Any, col: Any, seed: float = 0.0, lean_y: float = 0.0, lean_x: float = -0.09, parent: Any | None = None) -> Any:
    """Asymmetric curling turbulent 3D flame tongue with UVMap (uv.x=1.0, uv.y=0..1) for organic tip erosion."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    rings, segs, grid = 22, 22, []
    for ri in range(rings + 1):
        u = ri / float(rings); s_u = max(0.0, math.sin(math.pi * (u ** 0.78)))
        waist = 0.78 + 0.28 * math.sin(u * 10.5 + seed) + 0.12 * math.cos(u * 18.0 - seed * 1.4)
        prof = max(0.03, (s_u ** 0.46) * (1.0 - 0.30 * u) * waist)
        curl_x, curl_y = lean_x * (u ** 1.25) + 0.065 * math.sin(u * 6.4 + seed) * u, lean_y * (u ** 1.35) + 0.115 * math.sin(u * 5.8 + seed * 1.7) * u
        row = []
        for si in range(segs):
            ang = math.tau * (si / float(segs)) + 1.35 * u * (1.0 if lean_y >= 0.0 else -1.0)
            billow = 1.0 + 0.30 * math.sin(ang * 3.0 + u * 8.2 + seed) + 0.18 * math.cos(ang * 5.0 - u * 6.5 + seed * 0.6)
            row.append(bm.verts.new((curl_x + rad_x * prof * billow * math.cos(ang), curl_y + rad_y * prof * billow * math.sin(ang), u * height)))
        grid.append(row)
    for ri in range(rings):
        u0, u1 = ri / float(rings), (ri + 1) / float(rings)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
            for lp, uv in zip(f.loops, ((1.0, u0), (1.0, u0), (1.0, u1), (1.0, u1))): lp[uv_layer].uv = uv
    for cap, uy in ((bm.faces.new(grid[0][::-1]), 0.0), (bm.faces.new(grid[rings]), 1.0)):
        for lp in cap.loops: lp[uv_layer].uv = (1.0, uy)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; return _link(col, obj, parent)


def _make_viscous_splat(name: str, scale_xyz: tuple[float, float, float], mat: Any, col: Any, subdiv: int = 4, amp: float = 0.12, seed: float = 0.0, teardrop: bool = False, radial_splat: bool = False, parent: Any | None = None) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co; d = 1.0 + amp * (math.sin(p.y * 3.2 + seed) * math.cos(p.z * 3.0 - seed) + 0.42 * math.sin(p.z * 5.2 + p.y * 4.6 + seed * 1.4))
        if radial_splat:
            ang = math.atan2(p.z, p.y)
            d *= max(0.32, 0.92 + 0.36 * math.sin(ang * 7.0 + seed) + 0.24 * math.cos(ang * 11.0 - seed * 1.6) + 0.16 * math.sin(ang * 17.0 + seed * 2.3))
        taper, meander = ((1.16 - 0.58 * p.z), (0.32 * math.sin(p.z * 4.6 + seed) * (1.0 - p.z * p.z))) if teardrop else (1.0, 0.0)
        v.co = Vector((p.x * scale_xyz[0] * (0.7 + 0.3 * d), (p.y * d * taper + meander) * scale_xyz[1], p.z * scale_xyz[2] * d))
    for f in bm.faces:
        for lp in f.loops: lp[uv_layer].uv = (1.0, 0.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; return _link(col, obj, parent)


def _make_soot_wisp(name: str, height: float, radius: float, mat: Any, col: Any, seed: float) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); rings, segs, grid = 18, 14, []
    for ri in range(rings + 1):
        u = ri / float(rings); r = radius * (0.48 + 1.55 * math.sin(math.pi * min(1.0, u * 0.90)))
        dx, dy = -0.18 * u + 0.22 * u * math.sin(u * 4.2 + seed), 0.28 * u * math.cos(u * 3.6 - seed)
        grid.append([bm.verts.new((dx + r * math.cos(math.tau * s / segs + 2.2 * u), dy + r * math.sin(math.tau * s / segs + 2.2 * u), u * height)) for s in range(segs)])
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs; bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; return _link(col, obj, None)


def _make_point_light(name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, col: Any, spec_fac: float = 1.0) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.energy, ld.shadow_soft_size = rgb, 0.0, radius
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    lo = bpy.data.objects.new(name, ld); lo.location = loc
    return _link(col, lo, None)


def _build_gel_rope_arc(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any], list[Any], list[Any]]:
    cores, flames, wisps, tongues, n_segs = [], [], [], [], 24
    f_ign, f_hit = float(C.EV["muzzle_ignite"]), float(C.EV["concrete_splash"])
    core_mat = mats.get("burning_gel_core", mats["burning_gel_rope"])
    for idx in range(n_segs):
        u0 = 0.0 if idx == 0 else max(0.0, idx / float(n_segs) - 0.005)
        u1 = min(1.0, (idx + 1) / float(n_segs) + 0.005)
        f_on, f_off = int(round(C.lerp(f_ign, f_hit, u0))), min(C.TOTAL_FRAMES, int(round(1605.0 + 65.0 * u1)) + 4)
        hot_core = _make_arc_segment_mesh(f"VFX_BurningRopeCore_{idx:02d}", u0, u1, 0.010, 0.088, core_mat, col, amp=0.30, rings=18 if idx == 0 else 14, segs=18, seed=1.1 + idx * 0.9, z_lift=0.036, flame_crest=False, open_root=(idx == 0), parent=parent)
        flame = _make_arc_segment_mesh(f"VFX_BurningRope_{idx:02d}", u0, u1, 0.016, 0.160, mats["burning_gel_rope"], col, amp=0.48, rings=20 if idx == 0 else 16, segs=24, seed=0.4 + idx * 0.7, z_lift=0.105, flame_crest=True, open_root=(idx == 0), parent=parent)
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

    for ti, (u_t, h_t, rx_t, ry_t, lean_y, lean_x) in enumerate((
        (0.008, 0.34, 0.055, 0.048, -0.08, 0.24), (0.013, 0.44, 0.068, 0.056,  0.12, 0.30), (0.019, 0.52, 0.078, 0.064, -0.14, 0.34),
        (0.027, 0.58, 0.088, 0.072,  0.16, 0.38), (0.036, 0.66, 0.098, 0.080, -0.18, 0.42), (0.048, 0.72, 0.108, 0.086,  0.20, 0.44),
        (0.064, 0.78, 0.116, 0.092, -0.22, 0.46), (0.086, 0.84, 0.124, 0.098,  0.22, 0.48), (0.120, 0.90, 0.132, 0.105, -0.24, 0.50),
        (0.180, 0.96, 0.142, 0.112,  0.24, 0.52), (0.280, 1.04, 0.152, 0.118, -0.26, 0.54), (0.420, 1.10, 0.160, 0.124,  0.26, 0.52),
        (0.580, 1.08, 0.158, 0.122, -0.25, 0.48), (0.740, 1.02, 0.150, 0.116,  0.24, 0.44),
    )):
        f_on, f_off = int(round(C.lerp(f_ign, f_hit, u_t))), min(C.TOTAL_FRAMES, int(round(1605.0 + 65.0 * u_t)) + 6)
        px, py, pz = _serpentine_arc_pt(u_t)
        tg = _make_billowing_flame_plume(f"VFX_ArcFlameTongue_{ti:02d}", h_t, rx_t, ry_t, mats["splash_fire"], col, seed=1.7 + ti * 2.1, lean_y=lean_y, lean_x=lean_x, parent=parent)
        tg.location = (px, py + (0.022 if ti % 2 == 0 else -0.022), pz + 0.015)
        SA.keyframe_visibility(tg, [(f_on, f_off)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(f_on, f_off + 1, 14)) | {f_on, min(C.TOTAL_FRAMES, f_on + 8), 1170, f_off}):
            r_in = C.smoothstep(float(f_on), float(f_on + 8), float(fi)) * (1.0 - C.smoothstep(float(f_off - 10), float(f_off), float(fi)))
            flk = 0.84 + 0.24 * math.sin(fi * 0.58 + ti * 1.4)
            tg.scale = (max(0.06, r_in * flk), max(0.06, r_in * (0.88 + 0.18 * flk)), max(0.06, r_in * (0.82 + 0.28 * flk)))
            tg.keyframe_insert("scale", frame=fi)
        tongues.append(tg)

    soot_us = (0.012, 0.022, 0.036, 0.056, 0.088, 0.14, 0.22, 0.32, 0.44, 0.56, 0.68, 0.80, 0.90)
    for si, u_s in enumerate(soot_us):
        f_on = int(round(C.lerp(f_ign, f_hit, u_s))) + 4
        px, py, pz = _serpentine_arc_pt(u_s)
        wisp = _make_soot_wisp(f"VFX_SootWisp_{si:02d}", 0.58 + 1.45 * (u_s ** 0.55), 0.065 + 0.28 * (u_s ** 0.55), mats["soot_wisp"], col, si * 1.7 + 0.5)
        wisp.location = (px, py, pz + 0.06 + 0.10 * (u_s ** 0.5))
        SA.keyframe_visibility(wisp, [(min(C.TOTAL_FRAMES, f_on), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(f_on, C.TOTAL_FRAMES + 1, 24)) | {min(C.TOTAL_FRAMES, f_on), 1170, C.TOTAL_FRAMES}):
            wisp.location = (px + 0.04 * math.sin(fi * 0.04 + si), py + 0.06 * math.sin(fi * 0.05 + si), pz + 0.06 + 0.12 * math.sin(fi * 0.07 + si))
            wisp.keyframe_insert("location", frame=fi)
        wisps.append(wisp)
    return cores, flames, wisps, tongues


def _build_concrete_splash_and_drips(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    wx, wz, f_hit = C.WALL_X - 0.003, C.WALL_HIT_Z, C.EV["concrete_splash"]
    core_mat = mats.get("burning_gel_core", mats["splash_fire"])
    gel_patch = _make_viscous_splat("VFX_ConcreteGelSplash", (0.005, 0.36, 0.28), mats["splash_gel"], col, subdiv=4, amp=0.30, seed=2.1, radial_splat=True, parent=parent)
    gel_patch.location = (wx, 0.0, wz)
    SA.keyframe_visibility(gel_patch, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    molten_bed = _make_viscous_splat("VFX_ConcreteMoltenCore", (0.006, 0.20, 0.16), core_mat, col, subdiv=3, amp=0.26, seed=3.7, radial_splat=True, parent=parent)
    molten_bed.location = (wx - 0.005, 0.0, wz)
    SA.keyframe_visibility(molten_bed, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    sats = []
    for si, (sy, sz, sx_t, ry, rz) in enumerate((
        (-0.38,  0.19, 0.0045, 0.22, 0.08), ( 0.34,  0.15, 0.0045, 0.24, 0.09), (-0.25, -0.21, 0.0050, 0.12, 0.22),
        ( 0.29, -0.18, 0.0050, 0.13, 0.21), (-0.50, -0.05, 0.0040, 0.16, 0.06), ( 0.48,  0.07, 0.0040, 0.17, 0.07),
        (-0.14,  0.30, 0.0045, 0.07, 0.18), ( 0.16,  0.28, 0.0045, 0.08, 0.16),
    )):
        sat = _make_viscous_splat(f"VFX_ConcreteSplatLobe_{si}", (sx_t, ry, rz), mats["splash_gel"], col, subdiv=3, amp=0.28, seed=4.5 + si * 2.3, radial_splat=True, parent=parent)
        sat.location = (wx, sy, wz + sz); SA.keyframe_visibility(sat, [(f_hit + 1 + (si % 3), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES); sats.append(sat)

    drips = []
    for i, (dy, dz0, len_m, wy_r) in enumerate((
        (-0.54,  0.11, 0.42, 0.007), (-0.46, -0.06, 0.72, 0.011), (-0.38,  0.20, 0.32, 0.006), (-0.30,  0.02, 0.96, 0.014),
        (-0.22, -0.14, 0.58, 0.009), (-0.14,  0.16, 0.84, 0.012), (-0.07, -0.05, 0.48, 0.008), ( 0.00,  0.12, 0.98, 0.015),
        ( 0.08, -0.10, 0.38, 0.007), ( 0.15,  0.15, 0.88, 0.013), ( 0.22, -0.03, 0.66, 0.010), ( 0.30,  0.18, 0.30, 0.006),
        ( 0.37, -0.09, 0.78, 0.011), ( 0.45,  0.08, 0.52, 0.009), ( 0.52, -0.02, 0.36, 0.007), ( 0.59,  0.13, 0.26, 0.006),
    )):
        dr = _make_viscous_splat(f"VFX_ConcreteDrip_{i:02d}", (0.0045, wy_r, 0.50), mats["splash_gel"], col, subdiv=3, amp=0.22, seed=7.3 + i * 2.1, teardrop=True, parent=parent)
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

    wall_light = _make_point_light("VFX_WallContactGlow", (C.WALL_X - 0.52, -0.14, wz + 0.08), (1.0, 0.34, 0.008), 0.22, col, spec_fac=0.35)
    for fi in sorted(set(range(f_hit - 2, C.TOTAL_FRAMES + 1, 6)) | {1, f_hit, 1520, 1562, 1644, C.TOTAL_FRAMES}):
        st = C.concrete_splash_state(float(fi)); r_s, b_i = max(0.04, st["radius_m"] / 0.52), st["burn_intensity"]
        drip_f = C.clamp(st["drip_m"] / 0.37, 0.0, 1.0)
        gel_patch.scale = (1.0, r_s, r_s * 0.90); gel_patch.keyframe_insert("scale", frame=fi)
        molten_bed.scale = (1.0, max(0.05, r_s * b_i), max(0.05, r_s * b_i * 0.88)); molten_bed.keyframe_insert("scale", frame=fi)
        for sat in sats:
            sat.scale = (1.0, r_s * 0.92, r_s * 0.92); sat.keyframe_insert("scale", frame=fi)
        wall_light.data.energy = 240.0 * b_i * (0.88 + 0.16 * math.sin(fi * 0.62)); wall_light.data.keyframe_insert("energy", frame=fi)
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
    """48 velocity-streaked muzzle pyrotechnic cinders (`f=1110..1240`) + 28 wall impact sparks + 12 arc embers & droplets."""
    items: list[Any] = []
    for i in range(88):
        is_arc, is_wall = (i >= 76), (48 <= i < 76)
        h1, h2, h3, h4 = _hash(i * 3.7 + 1.1), _hash(i * 7.3 + 2.9), _hash(i * 11.9 + 5.3), _hash(i * 17.1 + 8.7)
        rad, slen = 0.0010 + 0.0008 * h1, 0.0075 + 0.0110 * h2
        sp = _make_viscous_splat(f"VFX_Spark_{i:02d}", (slen, rad, rad), mats["spark_amber"], col, subdiv=1, amp=0.04, seed=i * 1.9)
        f0 = (C.EV["muzzle_ignite"] + 20 + int(h3 * 220)) if is_arc else ((C.EV["concrete_splash"] + int(h3 * 44)) if is_wall else (C.EV["flare_pop"] + int(h3 * 100)))
        dur = int(34 + 30 * h4)
        az, el = (h1 - 0.5) * 2.5, (h2 - 0.30) * 1.8
        spd, grav = 0.65 + 1.15 * h4, 0.90 + 0.95 * h3
        arc_base = _serpentine_arc_pt(0.05 + 0.80 * h1) if is_arc else Vector((0.0, 0.0, 0.0))
        SA.keyframe_visibility(sp, [(f0, min(C.TOTAL_FRAMES, f0 + dur))], total_frames=C.TOTAL_FRAMES)
        def _pos(u: float, arc: bool = is_arc, wall: bool = is_wall, a: float = az, e: float = el, s: float = spd, g: float = grav, ab: Vector = arc_base) -> Vector:
            if arc:
                return ab + Vector((1.55 * s * u, 0.55 * math.sin(a) * u, 0.65 * math.sin(e) * u - g * u * u))
            if wall:
                return Vector((C.WALL_X - 0.04 - 1.80 * s * u, 1.45 * math.sin(a) * u, C.WALL_HIT_Z + 1.25 * math.sin(e) * u - g * u * u))
            return Vector((C.MUZZLE_X + 0.01 + 1.45 * s * u, 0.48 * math.sin(a) * u, C.WAND_Z + 0.015 + 0.58 * math.sin(e) * u - g * 0.72 * u * u))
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
        dr = _make_viscous_splat(f"VFX_FlameDrop_{j:02d}", (0.015, 0.005, 0.005), mats["splash_gel"], col, subdiv=2, amp=0.10, seed=11.0 + j)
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
    cores, flames, wisps, arc_tongues = _build_gel_rope_arc(col, mats, arc_root)
    splash = _build_concrete_splash_and_drips(col, mats, wall_root)
    sparks = _build_sparks_and_droplets(col, mats)
    print(f"[hero_flame_vfx] Built {len(flames)} nozzle-bore arc segs, {len(arc_tongues)} curling arc tongues, {len(wisps)} soot wisps, {len(splash['drips'])} rivulets & {len(sparks)} sparks/drops.", flush=True)
    return {"gel_cores": cores, "flame_segments": flames, "arc_tongues": arc_tongues, "soot_wisps": wisps, "muzzle_roar": arc_tongues[0], "sparks": sparks, "lights": (splash["wall_light"],), **splash}
