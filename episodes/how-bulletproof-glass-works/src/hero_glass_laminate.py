"""hero_glass_laminate.py — Rigid Brittle Glass + Elastic PVB/PC Trampoline & 3D White Spiderweb Cracks (<= 340 lines)."""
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
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _axis_samples(lo: float, hi: float, n: int, focus: float, bias: float = 1.50) -> list[float]:
    out = [
        (focus + max(1e-6, hi - focus) * (((v - focus) / max(1e-6, hi - focus)) ** bias))
        if (v := lo + (hi - lo) * (i / float(n))) >= focus
        else (focus - max(1e-6, focus - lo) * (((focus - v) / max(1e-6, focus - lo)) ** bias))
        for i in range(n + 1)
    ]
    out[0], out[-1] = lo, hi
    return out


def _build_stepped_ply_mesh(
    name: str, x0: float, x1: float, y_cut: float, body_mat: Any, cut_mat: Any,
    col: Any, parent: Any, nx: int = 4, ny: int = 24, nz: int = 30,
) -> Any:
    """Build solid subdivided ply with optical micro-gap (0.18mm, zero air gaps) & machined `Y=0` cut-face slot."""
    gap = 0.00018
    xs = [x0 + gap + (x1 - x0 - 2.0 * gap) * (i / float(nx)) for i in range(nx + 1)]
    ys = _axis_samples(C.PANEL_Y0 + y_cut, C.PANEL_Y1, ny, focus=C.PANEL_Y0 + y_cut, bias=1.42)
    zs = _axis_samples(-C.PANEL_HALF_Z, C.PANEL_HALF_Z, nz, focus=0.0, bias=1.38)
    bm, vgrid = bmesh.new(), {}

    def _v(ix: int, iy: int, iz: int) -> Any:
        key = (ix, iy, iz)
        bv = vgrid.get(key)
        if bv is None:
            bv = vgrid[key] = bm.verts.new((xs[ix], ys[iy], zs[iz]))
        return bv

    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new((_v(0, iy, iz), _v(0, iy, iz + 1), _v(0, iy + 1, iz + 1), _v(0, iy + 1, iz)))
            bm.faces.new((_v(nx, iy, iz), _v(nx, iy + 1, iz), _v(nx, iy + 1, iz + 1), _v(nx, iy, iz + 1)))
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((_v(ix, 0, iz), _v(ix + 1, 0, iz), _v(ix + 1, 0, iz + 1), _v(ix, 0, iz + 1)))
            bm.faces.new((_v(ix, ny, iz), _v(ix, ny, iz + 1), _v(ix + 1, ny, iz + 1), _v(ix + 1, ny, iz)))
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((_v(ix, iy, 0), _v(ix, iy + 1, 0), _v(ix + 1, iy + 1, 0), _v(ix + 1, iy, 0)))
            bm.faces.new((_v(ix, iy, nz), _v(ix + 1, iy, nz), _v(ix + 1, iy + 1, nz), _v(ix, iy + 1, nz)))

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for face in bm.faces:
        if face.normal.y < -0.65:
            face.material_index, face.smooth = 1, False
        else:
            face.material_index, face.smooth = 0, (abs(face.normal.x) > 0.55)

    mesh = bpy.data.meshes.new(name)
    for m in (body_mat, cut_mat or body_mat):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _clamp_envelope(y: float, z: float, r_outer: float) -> float:
    r = math.hypot(max(0.0, y), z)
    if r >= r_outer or abs(z) >= (C.PANEL_HALF_Z - 0.018) or y >= (C.PANEL_Y1 - 0.035):
        return 0.0
    cos_term = max(0.0, 0.5 * (1.0 + math.cos(math.pi * (r / r_outer))))
    edge_z = C.smoothstep(C.PANEL_HALF_Z - 0.018, C.PANEL_HALF_Z - 0.058, abs(z))
    edge_y = C.smoothstep(C.PANEL_Y1 - 0.035, C.PANEL_Y1 - 0.095, max(0.0, y))
    return (cos_term ** 1.28) * edge_z * edge_y


def _add_ply_shapekeys(
    obj: Any, key_name: str, max_dx: float, r_outer: float, x0: float, x1: float,
    cavity_front: float = 0.0, thinning: float = 0.0, neck_pull: float = 0.0, front_bonded: bool = False,
) -> tuple[Any, Any | None]:
    """Build deformation shape keys; `thinning < 0` keeps rear-bonded PVB (`L6`) a thin uniform membrane hugging `L7`."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name=key_name, from_mix=False)
    gap, inner_t = 0.00018, max(1e-4, (x1 - x0) - 0.00036)
    for i, v in enumerate(obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        env = _clamp_envelope(y, z, r_outer)
        u_x = C.clamp((x - (x0 + gap)) / inner_t, 0.0, 1.0)
        if front_bonded:
            dx = max_dx * env * (u_x ** 0.78)
            dz = -neck_pull * z * env * (1.0 - env) * u_x if neck_pull > 0.0 else 0.0
        elif thinning < 0.0:
            # Rear face (u_x=1) tracks L7 1:1; front face (u_x=0) shifts +|thinning|*max_dx so L6 thins slightly & never bloats
            dx = max_dx * env * (1.0 + abs(thinning) * (1.0 - u_x))
            dz = -neck_pull * z * env * (1.0 - env) if neck_pull > 0.0 else 0.0
        else:
            dx = max_dx * env * (1.0 - thinning * u_x)
            dz = -neck_pull * z * env * (1.0 - env) if neck_pull > 0.0 else 0.0
        kb.data[i].co = Vector((x + dx, y, z + dz))
    kb.value = 0.0

    kb_cav = None
    if cavity_front > 0.0:
        kb_cav = obj.shape_key_add(name="Crater_Dent", from_mix=False)
        for i, v in enumerate(obj.data.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            r, u_x = math.hypot(max(0.0, y), z), C.clamp((x - (x0 + gap)) / inner_t, 0.0, 1.0)
            c_dx = cavity_front * (max(0.0, 0.5 * (1.0 + math.cos(math.pi * (r / 0.036)))) ** 1.55) * ((1.0 - u_x) ** 1.55) if (r < 0.036 and u_x < 0.999) else 0.0
            kb_cav.data[i].co = Vector((x + c_dx, y, z))
        kb_cav.value = 0.0
    return kb, kb_cav


def _build_outer_shatter_shards(col: Any, parent: Any, mats: dict[str, Any]) -> list[Any]:
    """TRUE glossy optical emerald glass shard prisms exploding off L1 (ZERO opaque white paper confetti)."""
    rng, sparkle_mat, shards = random.Random(75211), mats.get("shard_sparkle") or mats.get("glass_l1_body"), []
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=6, dense_windows=((C.EV["outer_impact"] - 2, C.EV["tip_crunch"] + 28),))
    for idx in range(38):
        ring = 0 if idx < 18 else 1
        theta = (((idx / 18.0 if ring == 0 else (idx - 18) / 20.0) * math.pi) - 0.5 * math.pi) * 1.15 + rng.uniform(-0.14, 0.14)
        r_start = (0.010 + rng.uniform(0.0, 0.022)) if ring == 0 else (0.030 + rng.uniform(0.0, 0.036))
        x0, y0, z0 = rng.uniform(0.002, 0.018), max(0.002, abs(math.cos(theta)) * r_start), math.sin(theta) * r_start

        bm = bmesh.new()
        sx, sy, sz = rng.uniform(0.0020, 0.0044), rng.uniform(0.007, 0.018), rng.uniform(0.005, 0.013)
        n_poly, taper = rng.choice((3, 4, 5)), rng.uniform(0.32, 0.72)
        top_v, bot_v = [], []
        for k in range(n_poly):
            a = (2.0 * math.pi * k / n_poly) + rng.uniform(-0.34, 0.34)
            ry, rz = sy * (1.32 if k == 0 else rng.uniform(0.45, 0.95)), sz * rng.uniform(0.45, 0.95)
            top_v.append(bm.verts.new((-0.5 * sx, math.cos(a) * ry, math.sin(a) * rz)))
            bot_v.append(bm.verts.new((0.5 * sx, math.cos(a) * ry * taper, math.sin(a) * rz * taper)))
        bm.faces.new(list(reversed(top_v)))
        bm.faces.new(bot_v)
        for k in range(n_poly):
            bm.faces.new((top_v[k], top_v[(k + 1) % n_poly], bot_v[(k + 1) % n_poly], bot_v[k]))
        for f in bm.faces:
            f.smooth = False
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

        mesh = bpy.data.meshes.new(f"Outer_Shard_{idx:02d}")
        if sparkle_mat is not None:
            mesh.materials.append(sparkle_mat)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Outer_Shard_{idx:02d}", mesh)
        obj.parent = parent
        col.objects.link(obj)

        vx = -rng.uniform(0.09, 0.28) if ring == 0 else -rng.uniform(0.05, 0.16)
        vy, vz = rng.uniform(-0.070, 0.12), (1.0 if z0 >= 0.0 else -1.0) * rng.uniform(0.06, 0.22) + rng.uniform(-0.03, 0.03)
        r_vel = (rng.uniform(-11.0, 11.0), rng.uniform(-13.0, 13.0), rng.uniform(-11.0, 11.0))
        r0 = (rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28))
        for fi in kfs:
            p = C.outer_shatter_progress(float(fi))
            t_post, u_move = max(0.0, (fi - C.EV["outer_shatter"]) / float(C.FPS)) * 0.14, max(0.0, p) ** 0.82
            obj.location = (x0 + vx * u_move - 0.05 * t_post * p, max(-0.075, y0 + vy * u_move), z0 + vz * u_move - 0.08 * (t_post ** 2) * p)
            obj.rotation_euler = Euler((r0[0] + r_vel[0] * u_move, r0[1] + r_vel[1] * u_move, r0[2] + r_vel[2] * u_move), "XYZ")
            sc = 0.02 + 0.98 * C.smoothstep(C.EV["outer_impact"] - 1, C.EV["outer_impact"] + 16, float(fi))
            obj.scale = (sc, sc, sc)
            for attr in ("location", "rotation_euler", "scale"):
                obj.keyframe_insert(attr, frame=fi)
        SA.keyframe_visibility(obj, [(C.EV["outer_impact"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        shards.append(obj)
    return shards


def _add_fracture_ribbon_seg(
    bm: Any, p0: Vector, p1: Vector, span0: float, span1: float, tilt: float, dx_max: float, thick: float = 0.00018,
) -> None:
    d = p1 - p0
    if d.length < 1e-5:
        return
    t = d.normalized()
    u0 = t.cross(Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
    w_dir = (u0 * math.cos(tilt) + t.cross(u0).normalized() * math.sin(tilt)).normalized()
    n_dir, ht = t.cross(w_dir).normalized(), 0.5 * thick

    def _cl(pt: Vector) -> Vector:
        return Vector((C.clamp(pt.x, 0.0006, dx_max), max(0.0001, pt.y), C.clamp(pt.z, -C.PANEL_HALF_Z + 0.010, C.PANEL_HALF_Z - 0.010)))

    r0 = [bm.verts.new(_cl(p0 + w_dir * (sw * 0.5 * span0) + n_dir * (sn * ht))) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r1 = [bm.verts.new(_cl(p1 + w_dir * (sw * 0.5 * span1) + n_dir * (sn * ht))) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k])).smooth = False
    bm.faces.new(r1).smooth = False


def _build_spiderweb_crack_fins(
    name: str, x_anchor: float, dx_max: float, r_in: float, r_max: float, n_rays: int,
    mat: Any, col: Any, parent: Any, seed: int, add_crater: bool = False,
) -> Any:
    """Build razor-thin delicate 3D Hertzian fracture spiderwebs + concentric crystalline arcs (ZERO cardboard spikes)."""
    rng, bm, tan_48 = random.Random(seed), bmesh.new(), math.tan(math.radians(48.0))
    ray_pts: list[list[Vector]] = []
    for i in range(n_rays):
        ang = -0.495 * math.pi + 0.990 * math.pi * (i / max(1, n_rays - 1)) + rng.uniform(-0.028, 0.028)
        reach, slope = rng.uniform(0.76, 1.00), tan_48 * rng.uniform(0.88, 1.24)
        span_root, tilt, r0_s = rng.uniform(0.0013, 0.0026), rng.uniform(-1.15, 1.15), r_in * rng.uniform(0.45, 0.95)
        pts = [Vector((0.0008, max(0.0002, math.cos(ang) * r0_s), math.sin(ang) * r0_s))]
        for step_i in range(1, 7):
            u = step_i / 6.0
            lx = dx_max * reach * (u ** 0.88)
            rad = min(r_max * reach, r0_s + lx * slope + rng.uniform(-0.004, 0.004))
            aj = ang + rng.uniform(-0.072, 0.072)
            nxt = Vector((lx, max(0.0002, math.cos(aj) * rad), math.sin(aj) * rad))
            s0, s1 = C.lerp(span_root, 0.00065, (step_i - 1) / 6.0), C.lerp(span_root, 0.00042, u)
            _add_fracture_ribbon_seg(bm, pts[-1], nxt, s0, s1, tilt + rng.uniform(-0.22, 0.22), dx_max, thick=0.00024)
            pts.append(nxt)
            if step_i in (1, 3, 5) and rng.random() < 0.86:
                fa = aj + rng.choice((-1.0, 1.0)) * rng.uniform(0.18, 0.40)
                f_lx = min(dx_max * 0.97, lx + dx_max * rng.uniform(0.14, 0.28))
                f_rad = min(r_max * 0.96, rad + (f_lx - lx) * slope * 1.08)
                f_mid = Vector((0.5 * (lx + f_lx), max(0.0003, math.cos(fa) * 0.5 * (rad + f_rad)), math.sin(fa) * 0.5 * (rad + f_rad)))
                f_tip = Vector((f_lx, max(0.0003, math.cos(fa + rng.uniform(-0.07, 0.07)) * f_rad), math.sin(fa + rng.uniform(-0.07, 0.07)) * f_rad))
                _add_fracture_ribbon_seg(bm, nxt, f_mid, s1 * 0.92, 0.00072, tilt + 0.55, dx_max, thick=0.00020)
                _add_fracture_ribbon_seg(bm, f_mid, f_tip, 0.00072, 0.00038, tilt + 0.68, dx_max, thick=0.00018)
        ray_pts.append(pts)

    for i in range(len(ray_pts) - 1):
        for st in (1, 2, 3, 4, 5):
            if rng.random() < 0.86:
                p_a, p_b = ray_pts[i][st], ray_pts[i + 1][st]
                mid = 0.5 * (p_a + p_b) + Vector((rng.uniform(-0.0020, 0.0020), rng.uniform(-0.0022, 0.0022), rng.uniform(-0.0030, 0.0030)))
                mid.y = max(0.0003, mid.y)
                t_arc, s_arc = rng.uniform(-0.90, 0.90), C.lerp(0.00145, 0.00058, st / 6.0)
                _add_fracture_ribbon_seg(bm, p_a, mid, s_arc, s_arc * 0.86, t_arc, dx_max, thick=0.00020)
                _add_fracture_ribbon_seg(bm, mid, p_b, s_arc * 0.86, s_arc * 0.72, t_arc + 0.20, dx_max, thick=0.00020)

    # Delicate Y=0 cutaway-face diagonal Hertzian shear hairlines expanding cleanly across each glass ply
    for sz in (-1.0, 1.0):
        for b_idx in range(7):
            z0 = sz * (r_in * (0.32 + 0.25 * b_idx))
            c_pts = [Vector((0.0009, 0.0002, z0))]
            for k in range(1, 6):
                u = k / 5.0
                nxt = Vector((dx_max * u, 0.0002, z0 + sz * (dx_max * u * tan_48 * (0.50 + 0.13 * b_idx)) + rng.uniform(-0.0035, 0.0035)))
                _add_fracture_ribbon_seg(bm, c_pts[-1], nxt, 0.0015, 0.00068, 0.0, dx_max, thick=0.00032)
                c_pts.append(nxt)

    # Fine crystalline entry crater micro-facets on outer strike glass (`L1`)
    if add_crater:
        for k in range(32):
            a0 = -0.49 * math.pi + 0.98 * math.pi * (k / 31.0)
            a1 = a0 + rng.uniform(0.07, 0.16)
            r0, r1 = rng.uniform(0.007, 0.018), rng.uniform(0.020, 0.034)
            p_a = Vector((rng.uniform(0.0008, 0.007), max(0.0002, math.cos(a0) * r0), math.sin(a0) * r0))
            p_b = Vector((rng.uniform(0.005, 0.020), max(0.0002, math.cos(a1) * r1), math.sin(a1) * r1))
            _add_fracture_ribbon_seg(bm, p_a, p_b, 0.0019, 0.0010, rng.uniform(-0.8, 0.8), dx_max, thick=0.00036)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = (x_anchor, 0.0, 0.0), parent
    col.objects.link(obj)
    return obj


def build_hero_laminate(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build rigid TIR-proof optical glass plies + sleek elastic PVB membranes + clear sapphire L7 trampoline."""
    root = local_roots.get("glass") or local_roots.get("hero")
    mat_pairs = {
        "glass_hard": (mats.get("glass_l1_body"), mats.get("glass_l1_cut")),
        "glass_core": (mats.get("glass_core_body"), mats.get("glass_core_cut")),
        "glass_back": (mats.get("glass_core_body"), mats.get("glass_core_cut")),
        "pvb":        (mats.get("pvb_plastic"), mats.get("pvb_cut_edge")),
        "polycarb":   (mats.get("polycarb_back"), mats.get("polycarb_cut_edge")),
    }
    y_step_map = {"glass_hard": 0.0000, "pvb": -0.0003, "glass_core": 0.0000, "glass_back": 0.0000, "polycarb": -0.0006}
    # (key_name, max_dx, r_outer, crater_front, thinning, neck_pull, front_bonded)
    deform_specs: dict[str, tuple[str, float, float, float, float, float, bool]] = {
        "L1_outer_glass": ("Ply_Rigid",        0.0000, 0.050, 0.0110,  0.000, 0.00, False),
        "L2_pvb_1":       ("PVB_Stretch",      0.0035, 0.072, 0.0000,  0.000, 0.10, True),
        "L3_mid_glass":   ("Cone_MicroFlex",   0.0015, 0.090, 0.0040,  0.000, 0.00, False),
        "L4_pvb_2":       ("PVB_Stretch",      0.0055, 0.095, 0.0000,  0.000, 0.14, True),
        "L5_inner_glass": ("Cone_MicroFlex",   0.0025, 0.105, 0.0000,  0.000, 0.00, False),
        "L6_pvb_3":       ("PVB_Stretch",      C.POLYCARB_MAX_BULGE_M, 0.215, 0.0000, -0.088, 0.06, False),
        "L7_polycarb":    ("Trampoline_Bulge", C.POLYCARB_MAX_BULGE_M, 0.215, 0.0000,  0.140, 0.06, False),
    }

    plies, shape_keys, crater_keys = {}, {}, {}
    for lname, ltype, x0, x1 in C.LAYERS:
        nx = 4 if ltype in ("glass_hard", "glass_core", "polycarb", "pvb") else 2
        b_mat, c_mat = mat_pairs[ltype]
        ply = _build_stepped_ply_mesh(lname, x0, x1, y_step_map[ltype], b_mat, c_mat, col, root, nx=nx, ny=24, nz=30)
        kname, max_dx, r_out, cav, thin, neck, fb = deform_specs[lname]
        plies[lname] = ply
        kb_bulge, kb_cav = _add_ply_shapekeys(ply, kname, max_dx, r_out, x0, x1, cavity_front=cav, thinning=thin, neck_pull=neck, front_bonded=fb)
        shape_keys[lname] = kb_bulge
        if kb_cav is not None:
            crater_keys[lname] = kb_cav

    web_l1 = _build_spiderweb_crack_fins("CrackWeb_L1", 0.001, 0.069, 0.010, 0.150, 48, mats.get("glass_cracked_l1"), col, root, 101, add_crater=True)
    web_l3 = _build_spiderweb_crack_fins("CrackWeb_L3", 0.089, 0.069, 0.024, 0.185, 52, mats.get("glass_cracked_l3"), col, root, 202)
    web_l5 = _build_spiderweb_crack_fins("CrackWeb_L5", 0.177, 0.061, 0.052, 0.205, 48, mats.get("glass_cracked_l5"), col, root, 303)

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=(
        (C.EV["outer_impact"] - 2, C.EV["outer_shatter"] + 24), (C.EV["crack_start"] - 4, C.EV["cone_peak"] + 16),
        (C.EV["pvb_engage"] - 4, C.EV["pvb_soak_peak"] + 16), (C.EV["polycarb_engage"] - 4, C.EV["slug_trapped"] + 24),
    ))
    for fi in kfs:
        ff = float(fi)
        sh, cn, pvb = C.outer_shatter_progress(ff), C.hertzian_cone_progress(ff), C.pvb_stretch_factor(ff)
        disp = C.ply_bulge_displacements(ff)
        for lname, (_, max_dx, _, _, _, _, _) in deform_specs.items():
            kb = shape_keys[lname]
            kb.value = 0.0 if max_dx <= 1e-6 else float(C.clamp(disp[lname] / max_dx, 0.0, 1.0))
            kb.keyframe_insert("value", frame=fi)
        for cname, cval in (("L1_outer_glass", sh), ("L3_mid_glass", cn)):
            if cname in crater_keys:
                crater_keys[cname].value = float(cval)
                crater_keys[cname].keyframe_insert("value", frame=fi)
        p_l1 = max(0.0, sh) ** 0.35
        p_l3 = C.smoothstep(float(C.EV["mushroom_peak"] - 4), float(C.EV["cone_peak"] - 40), ff)
        p_l5 = C.smoothstep(float(C.EV["cone_spread"] - 20), float(C.EV["cone_peak"] + 24), ff)
        for web, x_anc, prog in ((web_l1, 0.001, p_l1), (web_l3, 0.089, p_l3), (web_l5, 0.177, C.clamp(max(p_l5, 0.6 * pvb), 0.0, 1.0))):
            sc = 0.12 + 0.88 * prog
            web.scale, web.location = (sc, sc, sc), (x_anc, 0.0, 0.0)
            web.keyframe_insert("scale", frame=fi)
            web.keyframe_insert("location", frame=fi)

    SA.keyframe_visibility(web_l1, [(C.EV["outer_impact"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(web_l3, [(C.EV["mushroom_peak"] - 6, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(web_l5, [(C.EV["cone_spread"] - 22, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"root": root, "plies": plies, "shape_keys": shape_keys, "crack_webs": (web_l1, web_l3, web_l5), "outer_shards": _build_outer_shatter_shards(col, root, mats)}
