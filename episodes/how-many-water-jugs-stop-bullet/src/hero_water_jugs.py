"""hero_water_jugs.py — Authentic 1-Gallon PET Water Jugs, Bounded Cutaway Windows & Ballistic Caps (<= 280 lines)."""
from __future__ import annotations

import math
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

import hero_hydro_splash  # noqa: E402
import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def squircle_xy(theta: float, rx: float, ry: float, p: float = 3.8) -> tuple[float, float]:
    c, s = math.cos(theta), math.sin(theta)
    denom = (abs(c) ** p + abs(s) ** p) ** (1.0 / p)
    return (rx * c / max(1e-6, denom), ry * s / max(1e-6, denom))


def _jug_profile_rings(r_body: float = 0.5 * C.JUG_W) -> list[tuple[float, float, float]]:
    return [
        (0.000, r_body * 0.86, 3.6), (0.008, r_body * 0.99, 3.8), (0.026, r_body * 1.00, 3.9),
        (0.042, r_body * 0.945, 3.9), (0.052, r_body * 1.00, 3.9), (0.080, r_body * 1.00, 3.9),
        (0.092, r_body * 0.945, 3.9), (0.102, r_body * 1.00, 3.9), (0.130, r_body * 1.00, 3.9),
        (0.142, r_body * 0.945, 3.9), (0.152, r_body * 1.00, 3.9), (0.178, r_body * 0.985, 3.6),
        (0.198, r_body * 0.88, 3.0), (0.218, r_body * 0.62, 2.4), (0.232, 0.0258, 2.0),
        (0.240, 0.0288, 2.0), (0.246, 0.0226, 2.0),
    ]


def _build_jug_shell(
    name: str, rings: list[tuple[float, float, float]], n_seg: int,
    mat_solid: Any, mat_window: Any | None, col: Any, parent: Any,
) -> Any:
    """Build smooth PET shell; assign `mat_window` ONLY to front belly faces (shoulders/neck stay 100% solid!)."""
    bm = bmesh.new()
    v_rings = [[bm.verts.new((*squircle_xy((2.0 * math.pi * i) / n_seg, rad, rad, p), z)) for i in range(n_seg)] for z, rad, p in rings]
    for r in range(len(v_rings) - 1):
        r0, r1 = v_rings[r], v_rings[r + 1]
        z_mid = 0.5 * (rings[r][0] + rings[r + 1][0])
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.smooth = True
            y_avg = 0.25 * (r0[i].co.y + r0[ni].co.y + r1[ni].co.y + r1[i].co.y)
            f.material_index = 1 if ((mat_window is not None) and (0.026 < z_mid < 0.178) and (y_avg < -0.022)) else 0
    c0 = bm.verts.new((0.0, 0.0, rings[0][0] + 0.002))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        f = bm.faces.new((c0, v_rings[0][ni], v_rings[0][i]))
        f.smooth, f.material_index = True, 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_solid)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if mat_window is not None:
        mesh.materials.append(mat_window)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_water_volume(name: str, rings: list[tuple[float, float, float]], mat_wat: Any, col: Any, parent: Any) -> Any:
    """Crystal water volume (~88% full) nested 3.6mm inside PET shell with realistic concave surface meniscus."""
    w_rings = [(0.0045, 0.5 * C.JUG_W * 0.84, 3.6)]
    w_rings.extend((z, rad - 0.0036, p) for (z, rad, p) in rings if 0.008 <= z <= 0.198)
    w_rings.append((0.202, 0.5 * C.JUG_W * 0.85, 3.1))
    bm = bmesh.new()
    n_seg = 40
    v_rings = [[bm.verts.new((*squircle_xy((2.0 * math.pi * i) / n_seg, rad, rad, p), z)) for i in range(n_seg)] for z, rad, p in w_rings]
    for r in range(len(v_rings) - 1):
        r0, r1 = v_rings[r], v_rings[r + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i])).smooth = True
    c_bot = bm.verts.new((0.0, 0.0, 0.0045))
    mid_men = [bm.verts.new((*squircle_xy((2.0 * math.pi * i) / n_seg, 0.028, 0.028, 2.5), 0.1985)) for i in range(n_seg)]
    c_top = bm.verts.new((0.0, 0.0, 0.1975))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((c_bot, v_rings[0][ni], v_rings[0][i])).smooth = True
        bm.faces.new((v_rings[-1][i], v_rings[-1][ni], mid_men[ni], mid_men[i])).smooth = True
        bm.faces.new((c_top, mid_men[i], mid_men[ni])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_wat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_external_handle(name: str, mat_pet: Any, col: Any, parent: Any) -> Any:
    """Ergonomic molded 1-gallon carry handle cleanly OUTSIDE rear PET wall (ZERO water overlap/dashes!)."""
    pts = [
        Vector((0.018, 0.068, 0.204)), Vector((0.026, 0.092, 0.196)),
        Vector((0.030, 0.098, 0.168)), Vector((0.030, 0.098, 0.132)),
        Vector((0.026, 0.090, 0.106)), Vector((0.018, 0.072, 0.100)),
    ]
    bm = bmesh.new()
    n_seg, rad = 14, 0.0082
    v_rings = []
    for k, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
        rot = tang.to_track_quat("Z", "Y").to_matrix()
        v_rings.append([bm.verts.new(p + rot @ Vector((rad * math.cos(2 * math.pi * i / n_seg), rad * 0.72 * math.sin(2 * math.pi * i / n_seg), 0.0))) for i in range(n_seg)])
    for r in range(len(v_rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[r][i], v_rings[r][ni], v_rings[r + 1][ni], v_rings[r + 1][i])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_pet)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_twist_cap(name: str, mat_cap: Any, col: Any, parent: Any) -> Any:
    """Knurled HDPE threaded twist cap centered on its own base pivot (`loc.z = JUG_H - 0.002`, zero lever-arm offset!)."""
    bm = bmesh.new()
    n_seg = 40
    cap_rings = ((0.0, 0.0264), (0.0042, 0.0264), (0.0052, 0.0236), (0.0072, 0.0256), (0.0205, 0.0256), (0.0235, 0.0232))
    v_rings = []
    for r_i, (z, rad) in enumerate(cap_rings):
        ring = []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            knurl = (0.0011 * math.cos(i * 20.0 * 2.0 * math.pi / n_seg)) if r_i in (3, 4) else 0.0
            ring.append(bm.verts.new(((rad + knurl) * math.cos(th), (rad + knurl) * math.sin(th), z)))
        v_rings.append(ring)
    for r in range(len(v_rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((v_rings[r][i], v_rings[r][ni], v_rings[r + 1][ni], v_rings[r + 1][i])).smooth = True
    ct = bm.verts.new((0.0, 0.0, cap_rings[-1][0] + 0.0005))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((ct, v_rings[-1][i], v_rings[-1][ni])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_cap)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.location = Vector((0.0, 0.0, C.JUG_H - 0.002))
    col.objects.link(obj)
    return obj


def _add_bulge_shapekey(obj: Any, jug_idx: int, is_top: bool) -> Any:
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="HydroBulge", from_mix=False)
    amp = 0.036 if (is_top and jug_idx < 2) else (0.016 if is_top else 0.008)
    for i, v in enumerate(obj.data.vertices):
        co = v.co
        r_xy = math.hypot(co.x, co.y)
        if r_xy < 0.015 or co.z < 0.012 or co.z > 0.220:
            sk.data[i].co = co
            continue
        dz = (co.z - 0.120) / 0.080
        env = math.exp(-dz * dz)
        ripple = 1.0 + 0.24 * math.sin(math.atan2(co.y, co.x) * 4.0)
        sk.data[i].co = Vector((co.x + (co.x / r_xy) * amp * env * ripple, co.y + (co.y / r_xy) * amp * env * ripple, co.z + 0.005 * env))
    if is_top:
        for f in (1, 184, 240, 340, 355, 480, 490, 540, 576, 586, 592, 605, 680, 740, 996, 1080, C.TOTAL_FRAMES):
            sk.value = C.top_jug_damage(jug_idx, float(f))
            sk.keyframe_insert("value", frame=f)
    else:
        fh = C.bottom_jug_pierced_frame(jug_idx)
        for f, val in ((1, 0.0), (max(2, fh - 4), 0.0), (fh + 18, 0.62), (fh + 55, 0.34), (C.TOTAL_FRAMES, 0.30)):
            sk.value = val
            sk.keyframe_insert("value", frame=min(C.TOTAL_FRAMES, f))
    SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return sk


def _build_puncture_collar(name: str, x_off: float, f_show: int, mat_pet: Any, col: Any, parent: Any, rad: float = 0.014) -> Any:
    bm = bmesh.new()
    n_seg = 24
    v_in = [bm.verts.new((x_off, rad * math.cos(2 * math.pi * i / n_seg), 0.120 + rad * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)]
    v_out = [bm.verts.new((x_off + (0.005 if x_off > 0 else -0.003), (rad + 0.006) * math.cos(2 * math.pi * i / n_seg), 0.120 + (rad + 0.006) * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)]
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((v_in[i], v_in[ni], v_out[ni], v_out[i])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_pet)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(f_show, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_single_jug(
    row_name: str, idx: int, x_pos: float, z_shelf: float, is_top: bool,
    mats: dict[str, Any], col: Any, parent: Any,
) -> dict[str, Any]:
    j_root = bpy.data.objects.new(f"Hero_Jug_{row_name}_{idx + 1}", None)
    j_root.location = Vector((x_pos, 0.0, z_shelf))
    j_root.parent = parent
    col.objects.link(j_root)

    is_bot_hero = (not is_top) and (idx >= 3)
    use_cut = idx < 4
    mat_win = mats["pet_bot_hero_window"] if is_bot_hero else (mats["pet_jug_window"] if use_cut else None)
    mat_wat = mats["water_bot_hero_clear"] if is_bot_hero else (mats["jug_water_cutaway"] if use_cut else mats["jug_water"])

    rings = _jug_profile_rings()
    shell = _build_jug_shell(f"Hero_JugShell_{row_name}_{idx + 1}", rings, 40, mats["pet_jug"], mat_win, col, j_root)
    handle = _build_external_handle(f"Hero_JugHandle_{row_name}_{idx + 1}", mats["pet_jug"], col, j_root)
    water = _build_water_volume(f"Hero_JugWater_{row_name}_{idx + 1}", rings, mat_wat, col, j_root)
    cap = _build_twist_cap(f"Hero_JugCap_{row_name}_{idx + 1}", mats["cap_blue"] if is_top else mats["cap_red"], col, j_root)

    sk_shell = _add_bulge_shapekey(shell, idx, is_top)
    _add_bulge_shapekey(water, idx, is_top)

    torn_parts: list[Any] = []
    if is_top and idx < 2:
        f_burst = C.top_jug_burst_frame(idx)
        SA.keyframe_visibility(shell, [(1, f_burst - 1)], total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(handle, [(1, f_burst - 1)], total_frames=C.TOTAL_FRAMES)
        torn_parts = hero_hydro_splash.build_torn_peeled_jug(idx, rings, squircle_xy, mats["pet_torn"], col, j_root)
        for f, sz in ((1, 1.0), (f_burst - 1, 1.0), (f_burst + 6, 0.40), (f_burst + 10, 0.34), (f_burst + 60, 0.27), (C.TOTAL_FRAMES, 0.23)):
            water.scale = (1.0, 1.0, sz)
            water.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, f))
        SA.set_fcurve_interp(water, interp="BEZIER", handle_type="AUTO_CLAMPED")
        for fi in sorted(set([1, f_burst - 1] + list(range(f_burst, min(C.TOTAL_FRAMES, f_burst + 180), 4)) + [760, 910, 1035, 1245, 1410, C.TOTAL_FRAMES])):
            cp = C.cap_ballistic_pose(idx, float(fi))
            cap.location, cap.rotation_euler = Vector(cp["loc"]), Euler(cp["rot"], "XYZ")
            cap.keyframe_insert("location", frame=fi)
            cap.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(cap, interp="BEZIER", handle_type="AUTO_CLAMPED")
    elif is_top and idx == 2:
        _build_puncture_collar("Hero_TopJug3_EntryDent", -0.5 * C.JUG_W - 0.001, C.EV["rifle_jug3_hit"], mats["pet_torn"], col, j_root, rad=0.013)
    elif not is_top:
        fh = C.bottom_jug_pierced_frame(idx)
        _build_puncture_collar(f"Hero_BotJug{idx + 1}_EntryHole", -0.5 * C.JUG_W - 0.001, fh, mats["pet_torn"], col, j_root)
        f_exit = C.bottom_jug_exit_frame(idx)
        if f_exit < C.TOTAL_FRAMES:
            _build_puncture_collar(f"Hero_BotJug{idx + 1}_ExitHole", +0.5 * C.JUG_W + 0.001, f_exit + 1, mats["pet_torn"], col, j_root)

    return {"root": j_root, "shell": shell, "water": water, "cap": cap, "bulge_sk": sk_shell, "torn": torn_parts}


def build_hero_water_jugs(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    parent = local_roots["jugs"]
    return {
        "top": [_build_single_jug("Top", i, x, C.Z_TOP_SHELF, True, mats, col, parent) for i, x in enumerate(C.JUG_XS)],
        "bottom": [_build_single_jug("Bot", i, x, C.Z_BOT_SHELF, False, mats, col, parent) for i, x in enumerate(C.JUG_XS)],
    }
