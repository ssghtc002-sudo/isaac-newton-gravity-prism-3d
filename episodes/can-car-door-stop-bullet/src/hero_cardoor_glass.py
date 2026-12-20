"""hero_cardoor_glass.py — Flush Closed A-Pillar Glass, Shattered Cutaway Pane, Hairline Cracks & Shards (<= 175 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import hero_cardoor_ext as HCE  # noqa: E402
import studio_animation as SA  # noqa: E402


def build_closed_glass_pane(mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Dedicated closed-door front glass pane (f < 165) conforming 100% flush inside sloped A-pillar channel."""
    bm, ny, nz = bmesh.new(), 24, 28
    y1, z0, z1 = 0.73, 0.82, 1.392
    verts: list[list[Any]] = []
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * (iz / nz)
        y_front = HCE.apillar_y_at_z(z)
        verts.append([bm.verts.new((C.DOOR_WINDOW_X, y_front + (y1 - y_front) * (iy / ny), z)) for iy in range(ny + 1)])
    for iz in range(nz):
        for iy in range(ny):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            f.smooth, f.material_index = True, 0
    obj = HCE.finish_bm("Hero_Door_Window_Closed", bm, (mats["door_glass"], mats["door_glass_edge"]), col, parent)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset, sol.material_offset_rim = 0.0048, 0.0, 1
    return obj


def build_glass_pane(name: str, with_hole: bool, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Build crystal-clear CNC cutaway tempered window glass (`mat 0`) with emerald-green bevel edge (`mat 1`)."""
    bm = bmesh.new()
    y0, y1, z0, z1 = 0.002, 0.72, 0.82, 1.38
    ny, nz = 38, 34
    hy, hz, hr = 0.012, C.DOOR_HIT_Z, 0.028
    verts: list[list[Any]] = []
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * (iz / nz)
        row = []
        for iy in range(ny + 1):
            y = y0 + (y1 - y0) * (iy / ny)
            if with_hole:
                dy, dz = y - hy, z - hz
                d = math.hypot(dy, dz)
                ang = math.atan2(dz, dy)
                r_loc = hr * (1.0 + 0.22 * math.sin(7.0 * ang + 0.5) + 0.14 * math.cos(13.0 * ang))
                if 0.004 < d < r_loc * 1.18:
                    push = r_loc / max(1e-5, d)
                    y, z = hy + dy * push, hz + dz * push
            row.append(bm.verts.new((C.DOOR_WINDOW_X, y, z)))
        verts.append(row)
    for iz in range(nz):
        for iy in range(ny):
            v00, v10, v11, v01 = verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]
            if with_hole:
                cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
                cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
                ang = math.atan2(cz - hz, cy - hy)
                r_loc = hr * (1.0 + 0.22 * math.sin(7.0 * ang + 0.5) + 0.14 * math.cos(13.0 * ang))
                if math.hypot(cy - hy, cz - hz) < r_loc * 0.96:
                    continue
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth, f.material_index = True, 0
    obj = HCE.finish_bm(name, bm, (mats["door_glass"], mats["door_glass_edge"]), col, parent)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset, sol.material_offset_rim = 0.0048, 0.0, 1
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.0009, 2
    return obj


def build_spiderweb_cracks(mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Razor-thin internal stress hairlines (`0.0006–0.0009m`, embedded strictly inside 4.8mm glass — ZERO saw-blade!)."""
    bm = bmesh.new()
    gx, hy, hz = C.DOOR_WINDOW_X, 0.012, C.DOOR_HIT_Z
    rng = random.Random(424)
    for i in range(18):
        ang = math.radians(-84.0 + i * (168.0 / 17.0)) + rng.uniform(-0.04, 0.04)
        length = rng.uniform(0.10, 0.24)
        y_prev, z_prev = hy + 0.025 * math.cos(ang), hz + 0.025 * math.sin(ang)
        for step in range(1, 7):
            r_cur = 0.025 + (length - 0.025) * (step / 6.0)
            a_jit = ang + rng.uniform(-0.06, 0.06) * (step / 6.0)
            yc, zc = max(0.004, hy + r_cur * math.cos(a_jit)), C.clamp(hz + r_cur * math.sin(a_jit), 0.83, 1.37)
            seg_len = math.hypot(yc - y_prev, zc - z_prev)
            if seg_len > 1e-4:
                HCE.add_box_m(bm, (gx, 0.5 * (y_prev + yc), 0.5 * (z_prev + zc)), (0.0028, seg_len, 0.0008), 0, math.atan2(zc - z_prev, yc - y_prev))
            y_prev, z_prev = yc, zc
    for rad in (0.040, 0.072, 0.115):
        for k in range(14):
            a0, a1 = math.radians(-82.0 + k * (164.0 / 14)), math.radians(-82.0 + (k + 1) * (164.0 / 14))
            p0, p1 = (hy + rad * math.cos(a0), hz + rad * math.sin(a0)), (hy + rad * math.cos(a1), hz + rad * math.sin(a1))
            if p0[0] > 0.004 and p1[0] > 0.004 and 0.83 < p0[1] < 1.37 and 0.83 < p1[1] < 1.37:
                HCE.add_box_m(bm, (gx, 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])), (0.0024, math.hypot(p1[0] - p0[0], p1[1] - p0[1]), 0.0006), 0, math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    obj = HCE.finish_bm("Hero_Door_Glass_Spiderweb", bm, (mats["door_glass_crack"],), col, parent)
    for fi in (1, C.DOOR_GLASS_HIT_FRAME - 1, C.DOOR_GLASS_HIT_FRAME, C.TOTAL_FRAMES):
        HCE.kf_vis(obj, fi >= C.DOOR_GLASS_HIT_FRAME, fi)
    SA.set_fcurve_interp(obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    return obj


def build_shatter_glass_cubes(mats: dict[str, Any], col: Any, parent: Any) -> list[Any]:
    """60 sharp crystalline shards bursting in a directional forward spray cone strictly inside cavity (f >= 424)."""
    rng, shards = random.Random(424), []
    f0 = C.DOOR_GLASS_HIT_FRAME
    x_min, x_max = C.DOOR_X_OUTER + 0.006, C.DOOR_X_INNER - 0.006
    z_floor = C.DOOR_Z_BOT + 0.014
    kf_list = (1, f0 - 1, f0, 434, 445, 462, 485, 515, 550, 595, 635, 670, 695, 730, 760, 765)
    for i in range(60):
        bm = bmesh.new()
        is_fine = i >= 38
        sz = rng.uniform(0.0014, 0.0030) if is_fine else rng.uniform(0.0032, 0.0068)
        r = bmesh.ops.create_cube(bm, size=sz)
        bmesh.ops.scale(bm, vec=(rng.uniform(1.1, 1.9), rng.uniform(0.55, 1.15), rng.uniform(0.55, 1.15)), verts=r["verts"])
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=sz * 0.10, segments=1, affect="EDGES")
        so = HCE.finish_bm(f"VFX_Glass_Shard_{i:02d}", bm, (mats["glass_cube"],), col, parent)
        cone_ang = rng.uniform(0.0, 2.0 * math.pi)
        cone_spread = rng.uniform(0.12, 0.62)
        spd = rng.uniform(0.075, 0.195) if i < 32 else rng.uniform(0.032, 0.115)
        vx0 = spd * math.cos(cone_spread) + 0.028
        vy0 = abs(math.cos(cone_ang)) * spd * math.sin(cone_spread) * 0.65 + 0.006
        vz0 = math.sin(cone_ang) * spd * math.sin(cone_spread) * 0.72
        x0 = C.clamp(C.DOOR_WINDOW_X + rng.uniform(0.003, 0.009), x_min + 0.004, x_max - 0.004)
        y0 = rng.uniform(0.004, 0.022)
        z0 = C.DOOR_HIT_Z + rng.uniform(-0.016, 0.016)
        spin = Vector((rng.uniform(-11.0, 11.0), rng.uniform(-11.0, 11.0), rng.uniform(-11.0, 11.0)))
        for fi in kf_list:
            vis = f0 <= fi <= 760
            HCE.kf_vis(so, vis, fi)
            if vis:
                t = (fi - f0) / float(C.FPS)
                raw_x = x0 + vx0 * t
                px = raw_x if raw_x <= x_max else C.clamp(x_max - 0.36 * (raw_x - x_max), x_min + 0.004, x_max - 0.001)
                px = C.clamp(px, x_min + 0.002, x_max - 0.001)
                py = C.clamp(y0 + vy0 * t, 0.004, C.DOOR_Y1 - 0.022)
                pz = max(z_floor, z0 + vz0 * t - 0.135 * t * t)
                so.location = (px, py, pz)
                so.rotation_euler = (spin.x * t, spin.y * t, spin.z * t)
                so.keyframe_insert("location", frame=fi)
                so.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(so, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        SA.set_fcurve_interp(so, "LINEAR", data_paths=("location",))
        shards.append(so)
    return shards
