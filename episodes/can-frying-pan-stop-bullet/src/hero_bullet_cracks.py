"""hero_bullet_cracks.py — V4 Animated UV-Tree Fracture Veins, Deforming 9mm Bullet & Supersonic Air Slipstream (<= 245 lines)."""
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
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import pan_contract as C  # noqa: E402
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


def build_stress_veins(col: Any, mats: dict[str, Any], pan_root: Any) -> Any:
    """Razor-thin jagged crystalline fracture tree (`0.00028->0.00011m`) w/ recessed dark AO groove & `CrackProg` UV."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("CrackProg")
    rng = random.Random(46507)

    def _jagged_pts(p0: tuple[float, float], p1: tuple[float, float], n_pts: int, kx_amp: float, kz_amp: float) -> list[Vector]:
        pts = [Vector((p0[0], 0.0, p0[1]))]
        for k in range(1, n_pts - 1):
            u = k / float(n_pts - 1)
            sgn = 1.0 if (k % 2 == 1) else -1.0
            xk = C.clamp(C.lerp(p0[0], p1[0], u) + sgn * rng.uniform(0.45, 1.05) * kx_amp, 0.00035, C.PAN_WALL_T - 0.00022)
            zk = C.lerp(p0[1], p1[1], u) - sgn * rng.uniform(0.45, 1.15) * kz_amp
            pts.append(Vector((xk, 0.0, zk)))
        pts.append(Vector((p1[0], 0.0, p1[1])))
        return pts

    def _sweep_ribbon(pts: list[Vector], r0: float, r1: float, u0: float, u1: float, y_edge: float, y_ctr: float, mat_idx: int) -> None:
        rows: list[tuple[Any, Any, Any]] = []
        u_vals: list[float] = []
        n = len(pts)
        for k, pk in enumerate(pts):
            frac = k / float(n - 1)
            u_vals.append(C.lerp(u0, u1, frac))
            t0 = (pts[k] - pts[k - 1]).normalized() if k > 0 else (pts[1] - pts[0]).normalized()
            t1 = (pts[k + 1] - pts[k]).normalized() if k < n - 1 else (pts[-1] - pts[-2]).normalized()
            t_mid = (t0 + t1).normalized() if (t0 + t1).length > 1e-4 else t1
            u_vec = Vector((-t_mid.z, 0.0, t_mid.x)).normalized()
            n1 = Vector((-t1.z, 0.0, t1.x)).normalized()
            ms = 1.0 if k in (0, n - 1) else min(1.08, 1.0 / max(0.72, abs(u_vec.dot(n1))))
            hw = C.lerp(r0, r1, frac) * ms
            p_l = pk - u_vec * hw + Vector((0.0, y_edge, 0.0))
            p_c = pk + Vector((0.0, y_ctr, 0.0))
            p_r = pk + u_vec * hw + Vector((0.0, y_edge, 0.0))
            for p_co in (p_l, p_c, p_r):
                p_co.x = C.clamp(p_co.x, 0.00010, C.PAN_WALL_T - 0.00008)
            rows.append((bm.verts.new(p_l), bm.verts.new(p_c), bm.verts.new(p_r)))

        for k in range(n - 1):
            a, b = rows[k], rows[k + 1]
            ua, ub = u_vals[k], u_vals[k + 1]
            for (i0, i1, v0, v1) in ((0, 1, 0.0, 0.5), (1, 2, 0.5, 1.0)):
                try:
                    f = bm.faces.new((a[i0], a[i1], b[i1], b[i0]))
                    f.material_index, f.smooth = mat_idx, False
                    for lp, uvc in zip(f.loops, ((ua, v0), (ua, v1), (ub, v1), (ub, v0))):
                        lp[uv_layer].uv = uvc
                except ValueError:
                    pass

    def _sweep_crack(pts: list[Vector], r0: float, r1: float, u0: float, u1: float) -> None:
        # Recessed dark shadow/AO groove flanking razor-thin incandescent molten core
        _sweep_ribbon(pts, r0 * 2.25, r1 * 2.25, u0, u1, -0.00014, -0.00016, 1)
        _sweep_ribbon(pts, r0, r1, u0, u1, -0.00022, -0.00028, 0)

    # 7 razor-thin primary brittle cleavage cracks radiating from bullet nose across wall to rear face
    primaries = [
        _jagged_pts((0.0004, 0.0016), (0.0098, 0.0360), 11, 0.00048, 0.0014),
        _jagged_pts((0.0004, -0.0016), (0.0098, -0.0385), 11, 0.00048, 0.0015),
        _jagged_pts((0.0005, 0.0040), (0.0097, 0.0530), 11, 0.00045, 0.0017),
        _jagged_pts((0.0005, -0.0040), (0.0097, -0.0550), 11, 0.00045, 0.0017),
        _jagged_pts((0.0008, 0.0008), (0.0098, 0.0155), 9, 0.00042, 0.0012),
        _jagged_pts((0.0008, -0.0008), (0.0098, -0.0165), 9, 0.00042, 0.0012),
        _jagged_pts((0.0010, 0.0000), (0.0098, 0.0025), 8, 0.00034, 0.0009),
    ]
    for p_chain in primaries:
        _sweep_crack(p_chain, 0.00028, 0.00011, 0.00, 0.90)

    # 12 fine secondary dendritic forks sprouting from primary kink nodes (f=465..565)
    forks = (
        (primaries[0], 3, (0.0098, 0.0235), 0.95), (primaries[1], 3, (0.0098, -0.0245), 0.95),
        (primaries[0], 6, (0.0098, 0.0445), 0.99), (primaries[1], 6, (0.0098, -0.0465), 0.99),
        (primaries[0], 7, (0.0098, 0.0305), 1.00), (primaries[1], 7, (0.0098, -0.0320), 1.00),
        (primaries[2], 4, (0.0097, 0.0600), 1.00), (primaries[3], 4, (0.0097, -0.0610), 1.00),
        (primaries[4], 3, (0.0098, 0.0055), 0.94), (primaries[5], 3, (0.0098, -0.0062), 0.94),
        (primaries[4], 5, (0.0098, 0.0215), 0.98), (primaries[5], 5, (0.0098, -0.0225), 0.98),
    )
    fork_chains: list[tuple[list[Vector], float, float]] = []
    for p_chain, k_idx, end_xz, u_end in forks:
        p_node = p_chain[k_idx]
        u_start = 0.90 * (k_idx / float(len(p_chain) - 1))
        fc = _jagged_pts((p_node.x, p_node.z), end_xz, 8, 0.00036, 0.0012)
        _sweep_crack(fc, 0.00018, 0.00008, u_start, u_end)
        fork_chains.append((fc, u_start, u_end))

    # 6 hairline tertiary crystalline micro-splinters for realistic cast-iron branching
    for f_idx, dz_off in ((0, -0.0065), (1, 0.0065), (2, 0.0072), (3, -0.0072), (8, -0.0045), (9, 0.0045)):
        fc, us, ue = fork_chains[f_idx]
        p_mid = fc[3]
        u_m = C.lerp(us, ue, 3.0 / float(len(fc) - 1))
        tc = _jagged_pts((p_mid.x, p_mid.z), (min(0.0098, p_mid.x + 0.0032), p_mid.z + dz_off), 6, 0.00024, 0.0008)
        _sweep_crack(tc, 0.00012, 0.00006, u_m, min(1.0, ue))

    veins = _finish_mesh("Hero_Stress_Veins", bm, [mats["stress_vein"], mats["crack_groove"]], col, pan_root)
    SA.keyframe_visibility(veins, [(1, False), (C.EV["cutaway_enter"], True), (C.EV["rear_cut_seal"], False)])
    return veins


def _build_supersonic_slipstream(col: Any, mats: dict[str, Any], bullet_root: Any) -> Any:
    """Ultra-thin nested Fresnel air-slipstream wake shells + 4 vortex wisps trailing spinning 9mm bullet (f=1..348)."""
    bm = bmesh.new()
    # 2 nested open aerodynamic wake cones trailing from bullet shoulder (-0.005m) back to -0.155m
    for r_start, r_end, x0, x1 in ((0.0132, 0.0265, -0.005, -0.152), (0.0155, 0.0360, -0.010, -0.140)):
        n_u, n_v = 18, 36
        rings = []
        for iu in range(n_u + 1):
            u = iu / float(n_u)
            x = C.lerp(x0, x1, u)
            rad = C.lerp(r_start, r_end, u ** 0.78)
            row = [bm.verts.new((x, rad * math.cos(2 * math.pi * iv / n_v), rad * math.sin(2 * math.pi * iv / n_v))) for iv in range(n_v)]
            rings.append(row)
        for iu in range(n_u):
            r0, r1 = rings[iu], rings[iu + 1]
            for iv in range(n_v):
                vn = (iv + 1) % n_v
                f = bm.faces.new((r0[iv], r0[vn], r1[vn], r1[iv]))
                f.material_index, f.smooth = 0, True

    # 4 delicate helical air-vortex filament ribbons streaming off the spinning copper jacket
    for k in range(4):
        phi0 = k * 0.5 * math.pi + 0.35
        n_s = 20
        prev = None
        for i in range(n_s + 1):
            u = i / float(n_s)
            x = C.lerp(-0.012, -0.148, u)
            rad = C.lerp(0.0140, 0.0290, u)
            ang = phi0 + u * 2.8
            hw = 0.0026 * (1.0 + 1.2 * u)
            c = Vector((x, rad * math.cos(ang), rad * math.sin(ang)))
            tan = Vector((0.0, -math.sin(ang), math.cos(ang)))
            v_pair = (bm.verts.new(c - tan * hw), bm.verts.new(c + tan * hw))
            if prev is not None:
                f = bm.faces.new((prev[0], prev[1], v_pair[1], v_pair[0]))
                f.material_index, f.smooth = 0, True
            prev = v_pair

    slip = _finish_mesh("Hero_Bullet_Slipstream", bm, [mats["supersonic_slipstream"]], col, bullet_root)
    SA.keyframe_visibility(slip, [(1, True), (C.EV["front_impact"] - 1, False)])
    return slip


def build_hero_bullet_and_slipstream(col: Any, mats: dict[str, Any], bullet_root: Any) -> tuple[Any, Any]:
    """Import real `bullet_9mm_parabellum.glb`, add `NoseFlatten` shape key, animate yaw/flight & attach slipstream."""
    glb = _ASSETS_DIR / C.ASSET_IDS["bullet_glb"]
    bullet_obj = None
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
        if src is not None:
            bm = bmesh.new()
            bm.from_mesh(src.data)
            pts = [src.matrix_world @ v.co for v in bm.verts]
            z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
            rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
            sx = C.BULLET_LEN / max(1e-5, z1 - z0)
            sr = C.BULLET_RADIUS / rmax
            for v in bm.verts:
                p = src.matrix_world @ v.co
                v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
            # Weld 200 glTF UV-seam split edges so SUBSURF never pulls stipple pinholes on the rear rim
            bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
            # Inset inner lead-core cap +0.5mm inside copper jacket base rim (ZERO side-profile z-fighting/dots!)
            for v in bm.verts:
                if v.co.x < -C.BULLET_LEN * 0.960 and math.hypot(v.co.y, v.co.z) < 0.78 * C.BULLET_RADIUS:
                    v.co.x += 0.0005
            for f in bm.faces:
                c = f.calc_center_median()
                f.material_index = 1 if (c.x < -C.BULLET_LEN * 0.94 and math.hypot(c.y, c.z) < 0.78 * C.BULLET_RADIUS) else 0
                f.smooth = True
            bullet_obj = _finish_mesh("Hero_Bullet_9mm", bm, [mats["copper_jacket"], mats["lead_core"]], col, bullet_root)
            sub = bullet_obj.modifiers.new("SmoothSubdiv", "SUBSURF")
            sub.levels, sub.render_levels = 1, 1

            # Subtle cast-iron impact nose flattening + shoulder mushrooming shape key
            bullet_obj.shape_key_add(name="Basis", from_mix=False)
            sk = bullet_obj.shape_key_add(name="NoseFlatten", from_mix=False)
            for v in sk.data:
                if v.co.x > -0.016:
                    w = C.smoothstep(-0.016, 0.0, v.co.x)
                    ang = math.atan2(v.co.z, v.co.y)
                    # Flatten nose tip + slight asymmetric cast-iron impact bulge
                    x_flat = min(v.co.x, -0.0046) + 0.16 * max(0.0, v.co.x + 0.0046)
                    r_bulge = 1.0 + 0.14 * w * (1.0 - 0.35 * w) + 0.04 * w * math.sin(3.0 * ang + 0.8)
                    v.co = Vector((x_flat, v.co.y * r_bulge, v.co.z * r_bulge))
            for fr, val in ((1, 0.0), (C.EV["front_impact"], 0.0), (465, 0.28), (565, 0.78), (C.EV["punch_through"], 1.0), (C.TOTAL_FRAMES, 1.0)):
                sk.value = float(val)
                sk.keyframe_insert("value", frame=fr)
        for o in added:
            if o and o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)

    slip = _build_supersonic_slipstream(col, mats, bullet_root)

    # Animate deterministic flight, 3.1->8.7mm cutaway advance, rifling spin & post-penetration yaw/pitch
    kf = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 4)) + list(range(340, 390)) + list(range(610, 660)) + [465, 565, 930, C.TOTAL_FRAMES]))
    for fi in kf:
        bx, rs, ls, spin = C.bullet_pose(float(fi))
        yaw_d, pitch_d = C.bullet_yaw_pitch_deg(float(fi))
        bullet_root.location = Vector((bx, 0.0, 0.0))
        bullet_root.rotation_euler = Euler((spin, math.radians(pitch_d), math.radians(yaw_d)), "XYZ")
        bullet_root.scale = Vector((ls, rs, rs))
        bullet_root.keyframe_insert("location", frame=fi)
        bullet_root.keyframe_insert("rotation_euler", frame=fi)
        bullet_root.keyframe_insert("scale", frame=fi)
    return bullet_obj, slip
