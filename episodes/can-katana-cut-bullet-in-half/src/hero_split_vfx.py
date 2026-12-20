"""hero_split_vfx.py — V2 Blade-Kiss Micro-Sparks (f=488), 64 Multi-Scale Split Sparks, Dark Ballistic Spall Flecks & Glint (ZERO LeadRibbons, <= 175 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import random
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import katana_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_spark_mesh(name: str, length: float, hw: float, mat: Any, col: Any, parent: Any) -> Any:
    """Crossed 2-plane tapered spark streak aligned along local +X (incandescent head at X=0 -> tail at X=-length)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for rot_x in (0.0, 0.5 * math.pi):
        ca, sa = math.cos(rot_x), math.sin(rot_x)
        v0 = bm.verts.new((-length, -hw * ca, -hw * sa))
        v1 = bm.verts.new((-length, hw * ca, hw * sa))
        v2 = bm.verts.new((0.0, hw * 0.28 * ca, hw * 0.28 * sa))
        v3 = bm.verts.new((0.0, -hw * 0.28 * ca, -hw * 0.28 * sa))
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index, f.smooth = 0, False
        for lp, uvc in zip(f.loops, ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0))):
            lp[uv_layer].uv = uvc
    return _finish_mesh(name, bm, [mat], col, parent)


def _animate_spark(
    sp: Any, f_birth: int, f_end: int, p0: Vector, vel0: Vector, grav: float,
) -> None:
    SA.keyframe_visibility(sp, [(f_birth, f_end)], total_frames=C.TOTAL_FRAMES)
    for step in range(9):
        u = step / 8.0
        fr = int(round(C.lerp(f_birth, f_end, u)))
        u_drag = 1.0 - (1.0 - u) ** 1.48
        pos = Vector((p0.x + vel0.x * u_drag, p0.y + vel0.y * u_drag, p0.z + vel0.z * u_drag - grav * (u * u)))
        vel = Vector((vel0.x * (1.0 - 0.38 * u), vel0.y * (1.0 - 0.35 * u), vel0.z - 2.0 * grav * u))
        vel = vel.normalized() if vel.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        sp.location = pos
        sp.rotation_euler = vel.to_track_quat("X", "Z").to_euler("XYZ")
        sp.scale = Vector((max(0.28, 1.0 - 0.58 * u), 1.0, 1.0))
        sp.keyframe_insert("location", frame=fr)
        sp.keyframe_insert("rotation_euler", frame=fr)
        sp.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sp, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler", "scale"))


def build_sparks_spall_and_glint(col: Any, mats: dict[str, Any], vfx_root: Any) -> dict[str, Any]:
    """Build f=488 blade-kiss sparks (26), 3-wave Beat 3 sparks (128: 52A/36B/40C), 28 silver spall flecks & 4.2mm edge glint."""
    rng = random.Random(30322)
    rng_kiss = random.Random(30325)
    rng_wc = random.Random(30345)
    kiss_sparks: list[Any] = []
    # 1. 26 crisp radiating molten amber-gold contact sparks right at (0,0,0) fanning cleanly clear of blade & bullet nose at f=488!
    for idx in range(26):
        side = -1.0 if (idx % 2 == 0) else 1.0
        f_birth = 472 + (idx % 8) * 2
        f_end = min(536, f_birth + rng_kiss.randint(38, 62))
        ang_z = C.lerp(-1.26, 1.26, idx / 25.0) + rng_kiss.uniform(-0.12, 0.12)
        spd = rng_kiss.uniform(0.065, 0.145)
        length = rng_kiss.uniform(0.014, 0.028)
        hw = rng_kiss.uniform(0.00062, 0.00105)
        sp = _make_spark_mesh(f"Hero_KissSpark_{idx:02d}", length, hw, mats["spark_molten"], col, vfx_root)
        p0 = Vector((rng_kiss.uniform(-0.0020, 0.0018), side * rng_kiss.uniform(0.0010, 0.0032), rng_kiss.uniform(-0.0030, 0.0030)))
        vel0 = Vector((
            spd * math.cos(ang_z) * rng_kiss.uniform(-0.85, 0.55),
            side * rng_kiss.uniform(0.042, 0.115),
            spd * math.sin(ang_z) + rng_kiss.uniform(-0.015, 0.025),
        ))
        _animate_spark(sp, f_birth, f_end, p0, vel0, grav=0.016)
        kiss_sparks.append(sp)

    # 2. 128 multi-scale Beat 3 sparks across 3 waves (52 Wave A f=835, 36 Wave B f=975, 40 hot Wave C f=1140)
    sparks: list[Any] = []
    for idx in range(128):
        side = -1.0 if (idx % 2 == 0) else 1.0
        sp_mat = mats["spark_molten"]
        if idx < 52:
            # Wave A (f=798..834): 26 on -Y + 26 on +Y deflecting cleanly clear of blade plane (py > 0.85*px -> unoccluded!)
            f_birth = 798 + int((idx / 51.0) * 36.0)
            f_life = rng.randint(96, 185)
            if side > 0.0:
                x_origin = rng.uniform(-0.003, 0.012)
                vx = rng.uniform(-0.055, 0.095)
                vy = max(rng.uniform(0.088, 0.215), 1.18 * max(0.0, vx) + 0.032)
            else:
                x_origin = rng.uniform(-0.002, 0.022)
                vx = rng.uniform(-0.030, 0.235)
                vy = -rng.uniform(0.048, 0.178)
            p0 = Vector((x_origin, side * rng.uniform(0.0020, 0.0072), rng.uniform(-0.0068, 0.0068)))
            vel0 = Vector((vx, vy, rng.uniform(-0.092, 0.125)))
            length = rng.uniform(0.0110, 0.0320)
            hw = rng.uniform(0.00072, 0.00140)
        elif idx < 88:
            # Wave B (f=880..972): sustained bright dual-sided spray trailing split & blade exit for f=975
            w_i = idx - 52
            f_birth = 880 + int((w_i / 35.0) * 92.0)
            f_life = rng.randint(120, 225)
            x_origin = rng.uniform(0.006, 0.068)
            p0 = Vector((x_origin, side * rng.uniform(0.0024, 0.0120), rng.uniform(-0.0075, 0.0075)))
            vel0 = Vector((rng.uniform(0.085, 0.315), side * rng.uniform(0.045, 0.180), rng.uniform(-0.088, 0.128)))
            length = rng.uniform(0.0110, 0.0320)
            hw = rng.uniform(0.00072, 0.00140)
        else:
            # Wave C (f=990..1115): 40 hot incandescent sparks spanning BOTH sides of blade & trailing both diverging halves at f=1140!
            w_i = idx - 88
            f_birth = 990 + int((w_i / 39.0) * 125.0)
            f_life = rng_wc.randint(175, 250)
            hp = C.split_half_pose(float(f_birth), int(side))["loc"]
            if w_i % 3 == 0:
                p0 = Vector((rng_wc.uniform(0.024, 0.095), side * rng_wc.uniform(0.010, 0.036), rng_wc.uniform(-0.024, 0.028)))
                vel0 = Vector((rng_wc.uniform(0.140, 0.320), side * rng_wc.uniform(0.055, 0.165), rng_wc.uniform(-0.075, 0.095)))
            else:
                p0 = Vector((hp[0] - rng_wc.uniform(0.004, 0.026), hp[1] + side * rng_wc.uniform(-0.008, 0.012), hp[2] + rng_wc.uniform(-0.012, 0.012)))
                vel0 = Vector((rng_wc.uniform(0.115, 0.295), side * rng_wc.uniform(0.045, 0.145), rng_wc.uniform(-0.070, 0.090)))
            length = rng_wc.uniform(0.018, 0.042)
            hw = rng_wc.uniform(0.0011, 0.0019)
            sp_mat = mats["spark_molten_hot"]
        f_end = min(C.TOTAL_FRAMES, f_birth + f_life)
        sp = _make_spark_mesh(f"Hero_Spark_{idx:03d}" if idx >= 100 else f"Hero_Spark_{idx:02d}", length, hw, sp_mat, col, vfx_root)
        _animate_spark(sp, f_birth, f_end, p0, vel0, grav=0.040)
        sparks.append(sp)

    # 3. 28 glinting faceted silver micro-spall flecks (1.5-3.0mm) visible cleanly in f=835, f=975 & f=1140!
    flecks: list[Any] = []
    for idx in range(28):
        side = -1 if (idx % 2 == 0) else 1
        s = float(side)
        f_birth = 802 + (idx % 7) * 5
        bm_f = bmesh.new()
        bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=1.0)
        sx = rng.uniform(0.00105, 0.00185)
        sy = rng.uniform(0.00068, 0.00118)
        sz = rng.uniform(0.00078, 0.00148)
        for v in bm_f.verts:
            v.co = Vector((v.co.x * sx * rng.uniform(0.80, 1.20), v.co.y * sy, v.co.z * sz * rng.uniform(0.80, 1.20)))
        for f in bm_f.faces:
            f.material_index, f.smooth = 0, False
        fl = _finish_mesh(f"Hero_SpallFleck_{idx:02d}", bm_f, [mats["lead_spall_fleck"]], col, vfx_root)
        SA.keyframe_visibility(fl, [(f_birth, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        lag_x = rng.uniform(0.014, 0.058)
        y_off = s * rng.uniform(0.003, 0.018)
        z_off = rng.uniform(-0.014, 0.014)
        spin_rates = (rng.uniform(4.5, 9.5) * s, rng.uniform(3.5, 7.5), rng.uniform(4.5, 8.5) * s)
        for step in range(11):
            u = step / 10.0
            fr = int(round(C.lerp(f_birth, C.TOTAL_FRAMES, u)))
            hp = C.split_half_pose(float(fr), side)["loc"]
            px = max(0.005, hp[0] - lag_x * (0.42 + 0.58 * u))
            py = hp[1] * (0.82 + 0.16 * u) + y_off * (0.35 + 0.65 * u)
            pz = hp[2] + z_off * (0.40 + 0.60 * u) - 0.012 * (u * u)
            fl.location = Vector((px, py, pz))
            fl.rotation_euler = Euler((spin_rates[0] * u, spin_rates[1] * u, spin_rates[2] * u), "XYZ")
            fl.keyframe_insert("location", frame=fr)
            fl.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(fl, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
        flecks.append(fl)

    # 4. Razor-tight vertical edge-contact micro-flash (radius=0.0042m, scale=(0.75,0.65,1.55)) hugging ha edge at (0,0,0)
    bm_g = bmesh.new()
    bmesh.ops.create_icosphere(bm_g, subdivisions=2, radius=0.0042)
    for f in bm_g.faces:
        f.material_index, f.smooth = 0, True
    glint = _finish_mesh("Hero_Edge_Glint", bm_g, [mats["edge_kiss_flash"]], col, vfx_root)
    glint.location = Vector((0.0, 0.0, 0.0))
    glint.scale = Vector((0.75, 0.65, 1.55))
    SA.keyframe_visibility(glint, [(470, 536), (796, 865)], total_frames=C.TOTAL_FRAMES)
    return {"kiss_sparks": kiss_sparks, "sparks": sparks, "spall_flecks": flecks, "glint": glint}


def build_shot1a_wake_streaks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """V7 Shot 1A ONLY (f=1..84): 6 razor-thin supersonic airflow wake ribbons sweeping backward-left outside r>=1.20*R."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    cam_dir = Vector((-0.94, -0.34, 0.05)).normalized()
    # 3 upper + 3 lower aerodynamic Mach streamline streaks strictly clear of bullet rear-base sightline!
    specs = (
        (66.0, 0.0138, 0.0345, -0.014, -0.098, 0.00085, 0.64),
        (90.0, 0.0135, 0.0400, -0.012, -0.116, 0.00105, 0.60),
        (118.0, 0.0140, 0.0320, -0.018, -0.092, 0.00078, 0.66),
        (242.0, 0.0140, 0.0325, -0.018, -0.094, 0.00078, 0.66),
        (270.0, 0.0135, 0.0405, -0.012, -0.118, 0.00105, 0.60),
        (294.0, 0.0138, 0.0350, -0.014, -0.100, 0.00085, 0.64),
    )
    n_seg = 16
    for phi_deg, r0, r1, x0, x1, hw_base, pw in specs:
        phi = math.radians(phi_deg)
        cp, sp = math.cos(phi), math.sin(phi)
        pts = [
            Vector((C.lerp(x0, x1, i / float(n_seg)), C.lerp(r0, r1, (i / float(n_seg)) ** pw) * cp, C.lerp(r0, r1, (i / float(n_seg)) ** pw) * sp))
            for i in range(n_seg + 1)
        ]
        rows: list[tuple[Any, Any]] = []
        for i, p in enumerate(pts):
            u = i / float(n_seg)
            tan = (pts[min(n_seg, i + 1)] - pts[max(0, i - 1)]).normalized()
            side_v = tan.cross(cam_dir)
            side_v = side_v.normalized() if side_v.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            hw = hw_base * (0.45 + 0.85 * math.sin(math.pi * u))
            rows.append((bm.verts.new(p - side_v * hw), bm.verts.new(p + side_v * hw)))
        for i in range(n_seg):
            u0, u1 = i / float(n_seg), (i + 1) / float(n_seg)
            f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
            f.material_index, f.smooth = 0, True
            for lp, uvc in zip(f.loops, ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0))):
                lp[uv_layer].uv = uvc
    obj = _finish_mesh("Hero_Bullet_WakeStreaks_1A", bm, [mats["supersonic_wake_streaks"]], col, parent)
    obj.visible_shadow = False
    SA.keyframe_visibility(obj, [(1, 84)], total_frames=C.TOTAL_FRAMES)
    for fi in sorted(set(list(range(1, 85, 4)) + [1, 42, 84])):
        bx, _ = C.bullet_pose(float(fi))
        obj.location = Vector((bx, 0.0, 0.0))
        obj.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
    return obj
