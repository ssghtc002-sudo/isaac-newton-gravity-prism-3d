"""eod_env_props.py — Plump Pillowed Burlap Sandbags, Deeply Grounded Hillside Boulders & Beat 3B Backdrop (<= 195 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import eod_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _make_plump_sandbag_mesh(name: str, mat: Any, seed: int) -> Any:
    """Sculpted rough burlap sandbag with fabric pinch creases, gravity sag & stitched seam ridge (ZERO smooth balloons!)."""
    bm, u_segs, v_segs = bmesh.new(), 30, 18
    half_l = 0.255 + 0.018 * math.sin(seed * 1.9)
    half_w = 0.148 + 0.010 * math.cos(seed * 2.3)
    h_max = 0.124 + 0.010 * math.sin(seed * 3.1)
    grid: list[list[Any]] = []
    for iv in range(v_segs + 1):
        v = iv / float(v_segs)
        s_len = 2.0 * v - 1.0
        x = s_len * half_l
        belly = math.sqrt(max(0.0, 1.0 - min(1.0, (abs(s_len) / 0.90) ** 2.4)))
        ear = 0.24 * math.exp(-((abs(s_len) - 0.94) / 0.08) ** 2)
        cinch = 1.0 - 0.48 * math.exp(-((abs(s_len) - 0.82) / 0.07) ** 2)
        ry = half_w * max(0.15, (belly * 0.96 + ear * 1.15) * cinch)
        rz = h_max * max(0.09, (belly * 0.96 + ear * 0.42) * cinch)
        pinch_w = C.smoothstep(0.45, 0.85, abs(s_len))
        row: list[Any] = []
        for iu in range(u_segs):
            a = 2.0 * math.pi * iu / float(u_segs)
            ca, sa = math.cos(a), math.sin(a)
            z_raw = 0.48 * h_max + rz * (sa * (0.60 if sa < 0.0 else 1.04))
            lump = 1.0 + 0.068 * math.sin(s_len * 5.0 + a * 2.0 + seed) + 0.042 * math.cos(s_len * 9.0 - a * 3.0 + seed * 1.7)
            crease = 1.0 + 0.065 * pinch_w * math.sin(a * 6.0 + s_len * 4.0 + seed)
            y_val = ry * ca * lump * crease
            z_val = max(0.0, z_raw * (0.92 + 0.08 * lump) * crease)
            if abs(sa) < 0.20:
                y_val *= 1.0 + 0.075 * (1.0 - abs(sa) / 0.20)
            row.append(bm.verts.new((x, y_val, z_val)))
        grid.append(row)
    for iv in range(v_segs):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((grid[iv][iu], grid[iv][niu], grid[iv + 1][niu], grid[iv + 1][iu]))
    bm.faces.new(list(reversed(grid[0])))
    bm.faces.new(grid[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_sandbag_walls(col: Any, mat: Any) -> list[Any]:
    """Build staggered brick-bond plump woven burlap sandbag barricades + IED crate bunker bags (ZERO GLB pancakes!)."""
    proto_meshes = [_make_plump_sandbag_mesh(f"Env_Sandbag_Proto_{k}", mat, k + 3) for k in range(5)]
    roots: list[Any] = []

    def _add_cluster(root_name: str, bags: list[tuple[VEC3, VEC3, VEC3]]) -> Any:
        root = bpy.data.objects.new(root_name, None)
        root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.12
        col.objects.link(root)
        for idx, (loc, rot_d, sc) in enumerate(bags):
            me = proto_meshes[(idx * 3 + len(root_name)) % len(proto_meshes)]
            obj = bpy.data.objects.new(f"{root_name}_Bag_{idx:02d}", me)
            obj.parent = root
            obj.location = Vector(loc)
            obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_d), "XYZ")
            obj.scale = Vector(sc)
            col.objects.link(obj)
        roots.append(root)
        return root

    # 1. North perimeter sandbag barricade (3 double-deep staggered courses along Y = 4.45..4.72)
    north_bags: list[tuple[VEC3, VEC3, VEC3]] = []
    for row in range(4):
        z_r = row * 0.114
        x_stag = 0.24 if (row % 2) else 0.0
        for depth_i, dy in enumerate((-0.14, 0.15)):
            if row == 3 and depth_i == 0:
                continue
            x = -2.90 + x_stag
            bi = 0
            while x <= 6.25:
                seed = row * 31 + depth_i * 17 + bi
                yaw = 4.5 * math.sin(seed * 1.7)
                roll = 2.8 * math.cos(seed * 2.1)
                sc = (0.96 + 0.08 * math.sin(seed * 1.3), 0.95 + 0.10 * math.cos(seed * 1.9), 0.96 + 0.08 * math.sin(seed * 2.7))
                north_bags.append(((x, 4.56 + dy + 0.018 * math.sin(seed), z_r), (roll, 1.5 * math.sin(seed), yaw), sc))
                x += 0.495
                bi += 1
    _add_cluster("Env_Sandbag_Wall_North", north_bags)

    # 2. East perimeter sandbag wall along X = 6.95
    east_bags: list[tuple[VEC3, VEC3, VEC3]] = []
    for row in range(4):
        z_r = row * 0.114
        y_stag = 0.24 if (row % 2) else 0.0
        for depth_i, dx in enumerate((-0.14, 0.14)):
            y = -0.35 + y_stag
            bi = 0
            while y <= 2.95:
                seed = 200 + row * 23 + depth_i * 11 + bi
                east_bags.append(((6.95 + dx, y, z_r), (2.0 * math.sin(seed), 1.5 * math.cos(seed), 90.0 + 4.0 * math.sin(seed * 1.4)), (0.98, 1.0, 1.0)))
                y += 0.495
                bi += 1
    _add_cluster("Env_Sandbag_Wall_East", east_bags)

    # 3. Grounded bunker sandbags flanking the IED timber crate base (visible in 0210)
    bx, by = C.BOMB_POS[0], C.BOMB_POS[1]
    ied_bags: list[tuple[VEC3, VEC3, VEC3]] = []
    ring_specs = (
        (0.0, -0.46, 0.0, 4.0), (0.0, 0.46, 0.0, -5.0),
        (-0.46, 0.0, 0.0, 88.0), (0.46, 0.0, 0.0, 93.0),
        (-0.24, -0.44, 0.112, 12.0), (0.24, -0.44, 0.112, -10.0),
        (-0.45, -0.18, 0.112, 82.0), (0.45, 0.18, 0.112, 96.0),
    )
    for idx, (dx, dy, dz, yaw) in enumerate(ring_specs):
        ied_bags.append(((bx + dx, by + dy, dz), (1.8 * math.sin(idx), 1.4 * math.cos(idx), yaw), (0.84, 0.88, 0.94)))
    _add_cluster("Env_Sandbag_IED_Ring", ied_bags)
    return roots


def compute_grounded_boulder_pose(
    x: float, y: float, scale: float, yaw_deg: float, terrain_fn: Callable[[float, float], float],
) -> tuple[VEC3, VEC3]:
    """Compute deeply embedded boulder Z (sunk 40-50% below lowest downhill footprint edge) + slope-matched tilt."""
    rad = 0.72 * scale
    samples = [
        terrain_fn(x, y),
        terrain_fn(x + rad, y), terrain_fn(x - rad, y),
        terrain_fn(x, y + rad), terrain_fn(x, y - rad),
        terrain_fn(x + 0.7 * rad, y - 0.7 * rad), terrain_fn(x - 0.7 * rad, y - 0.7 * rad),
    ]
    z_min = min(samples)
    # Sink ~44% of boulder height below lowest downhill terrain corner so ZERO air gap EVER appears!
    z_embed = z_min - 0.38 * scale
    dz_dx = (terrain_fn(x + rad, y) - terrain_fn(x - rad, y)) / max(0.1, 2.0 * rad)
    dz_dy = (terrain_fn(x, y + rad) - terrain_fn(x, y - rad)) / max(0.1, 2.0 * rad)
    pitch_x = math.degrees(math.atan(dz_dy)) * 0.55
    roll_y = -math.degrees(math.atan(dz_dx)) * 0.55
    return (x, y, z_embed), (pitch_x, roll_y, yaw_deg)


def build_xray_backdrop_vignette(col: Any, mats: dict[str, Any]) -> Any:
    """Feathered dark midnight-teal curved clinical vignette behind tech ONLY in Beat 3B (f=1348..1675)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=16, size=1.0)
    for v in bm.verts:
        u, w = v.co.x, v.co.y
        v.co = Vector((u * 2.15, 0.35 * (u * u), w * 2.25))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Env_XRay_Backdrop_Vignette_Mesh")
    if mats.get("clinical_backing") is not None:
        me.materials.append(mats["clinical_backing"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Env_XRay_Backdrop_Vignette", me)
    # Centered strictly behind EOD tech along Beat 3B camera sightline (cam at +1.36,-2.48 -> tech at 0.03,0.0)
    obj.location = Vector((-0.72, 1.38, 1.32))
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(-29.0)), "XYZ")
    obj.visible_shadow = False
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1348, 1675)], total_frames=C.TOTAL_FRAMES)
    return obj
