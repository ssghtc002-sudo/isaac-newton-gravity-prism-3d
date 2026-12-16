"""hero_glass_laminate.py — 7-Ply Sapphire Glass vs Amber Polymer, Glowing Perimeter Edge Strips & Impact Stress Rings (<= 340 lines)."""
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
from glass_mat_highlights import LAYER_RING_SPECS  # noqa: E402
from hero_glass_fracture import build_l1_impact_star, build_puncture_collar, build_spiderweb_crack_fins  # noqa: E402


def _axis_samples(lo: float, hi: float, n: int, focus: float, bias: float = 1.45) -> list[float]:
    out = [
        (focus + max(1e-6, hi - focus) * (((v - focus) / max(1e-6, hi - focus)) ** bias))
        if (v := lo + (hi - lo) * (i / float(n))) >= focus
        else (focus - max(1e-6, focus - lo) * (((focus - v) / max(1e-6, focus - lo)) ** bias))
        for i in range(n + 1)
    ]
    out[0], out[-1] = lo, hi
    return out


def _build_stepped_ply_mesh(
    name: str, x0: float, x1: float, y_cut: float, body_mat: Any, cut_mat: Any, rim_mat: Any,
    col: Any, parent: Any, nx_mid: int = 4, ny: int = 24, nz: int = 30,
) -> Any:
    """Build solid subdivided ply with 0.18mm micro-gap, machined `Y=0` cut-face (slot 1) & glowing perimeter rim strip (slot 2)."""
    gap = 0.00018
    xa, xb = x0 + gap, x1 - gap
    rim_x = min(0.0022, 0.17 * max(1e-4, xb - xa))
    xs = [xa] + [xa + rim_x + (xb - xa - 2.0 * rim_x) * (i / float(nx_mid)) for i in range(nx_mid + 1)] + [xb]
    nx = len(xs) - 1

    y0 = C.PANEL_Y0 + y_cut
    ys = [y0] + _axis_samples(y0 + 0.0024, C.PANEL_Y1, ny - 1, focus=y0 + 0.0024, bias=1.35)
    rim_z = 0.0028
    zs = [-C.PANEL_HALF_Z] + _axis_samples(-C.PANEL_HALF_Z + rim_z, C.PANEL_HALF_Z - rim_z, nz - 2, focus=0.0, bias=1.32) + [C.PANEL_HALF_Z]
    bm, vgrid = bmesh.new(), {}

    def _v(ix: int, iy: int, iz: int) -> Any:
        key = (ix, iy, iz)
        bv = vgrid.get(key)
        if bv is None:
            bv = vgrid[key] = bm.verts.new((xs[ix], ys[iy], zs[iz]))
        return bv

    for iy in range(ny):
        for iz in range(nz):
            f_lo = bm.faces.new((_v(0, iy, iz), _v(0, iy, iz + 1), _v(0, iy + 1, iz + 1), _v(0, iy + 1, iz)))
            f_hi = bm.faces.new((_v(nx, iy, iz), _v(nx, iy + 1, iz), _v(nx, iy + 1, iz + 1), _v(nx, iy, iz + 1)))
            f_lo.material_index = f_hi.material_index = 2 if iy == 0 else 0
            f_lo.smooth = f_hi.smooth = (iy > 0)
    for ix in range(nx):
        for iz in range(nz):
            f_cut = bm.faces.new((_v(ix, 0, iz), _v(ix + 1, 0, iz), _v(ix + 1, 0, iz + 1), _v(ix, 0, iz + 1)))
            f_cut.material_index = 2 if (ix in (0, nx - 1) or iz in (0, nz - 1)) else 1
            f_cut.smooth = False
            f_bak = bm.faces.new((_v(ix, ny, iz), _v(ix, ny, iz + 1), _v(ix + 1, ny, iz + 1), _v(ix + 1, ny, iz)))
            f_bak.material_index, f_bak.smooth = 0, False
    for ix in range(nx):
        for iy in range(ny):
            f_bot = bm.faces.new((_v(ix, iy, 0), _v(ix, iy + 1, 0), _v(ix + 1, iy + 1, 0), _v(ix + 1, iy, 0)))
            f_top = bm.faces.new((_v(ix, iy, nz), _v(ix + 1, iy, nz), _v(ix + 1, iy + 1, nz), _v(ix, iy + 1, nz)))
            f_bot.material_index = f_top.material_index = 2 if iy == 0 else 0
            f_bot.smooth = f_top.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    for m in (body_mat, cut_mat or body_mat, rim_mat or cut_mat or body_mat):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _clamp_envelope(y: float, z: float, r_outer: float) -> float:
    """Pure C1-smooth taut parabolic dome envelope peaked directly at `(y=0, z=0)` (ZERO double-ring jelly ridges)."""
    r = math.hypot(max(0.0, y), z)
    if r >= r_outer or abs(z) >= (C.PANEL_HALF_Z - 0.014) or y >= (C.PANEL_Y1 - 0.028):
        return 0.0
    u = r / max(1e-6, r_outer)
    dome = (1.0 - u * u) ** 2
    edge_z = C.smoothstep(C.PANEL_HALF_Z - 0.014, C.PANEL_HALF_Z - 0.048, abs(z))
    edge_y = C.smoothstep(C.PANEL_Y1 - 0.028, C.PANEL_Y1 - 0.080, max(0.0, y))
    return dome * edge_z * edge_y


def _add_ply_shapekeys(
    obj: Any, key_name: str, max_dx: float, r_outer: float, x0: float, x1: float,
    cavity_front: float = 0.0, thinning: float = 0.0, neck_pull: float = 0.0,
) -> tuple[Any, Any | None]:
    """Build smooth parabolic deformation shape keys; perimeter strips deform identically with zero detachment."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name=key_name, from_mix=False)
    gap, inner_t = 0.00018, max(1e-4, (x1 - x0) - 0.00036)
    for i, v in enumerate(obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        env = _clamp_envelope(y, z, r_outer)
        u_x = C.clamp((x - (x0 + gap)) / inner_t, 0.0, 1.0)
        dx = max_dx * env * ((1.0 + abs(thinning) * (1.0 - u_x)) if thinning < 0.0 else (1.0 - thinning * u_x))
        dz = -neck_pull * z * env * (1.0 - env) if neck_pull > 0.0 else 0.0
        kb.data[i].co = Vector((x + dx, y, z + dz))
    kb.value = 0.0

    kb_cav = None
    if cavity_front > 0.0:
        kb_cav = obj.shape_key_add(name="Crater_Dent", from_mix=False)
        for i, v in enumerate(obj.data.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            r, u_x = math.hypot(max(0.0, y), z), C.clamp((x - (x0 + gap)) / inner_t, 0.0, 1.0)
            c_dx = cavity_front * (max(0.0, 1.0 - (r / 0.036) ** 2) ** 1.6) * ((1.0 - u_x) ** 1.4) if (r < 0.036 and u_x < 0.999) else 0.0
            kb_cav.data[i].co = Vector((x + c_dx, y, z))
        kb_cav.value = 0.0
    return kb, kb_cav


def _build_layer_stress_rings(
    col: Any, parent: Any, mats: dict[str, Any], deform_specs: dict[str, tuple[str, float, float, float, float, float]],
) -> list[tuple[str, Any, Any, int, int, int]]:
    """Build thin radial impact-plane stress wave half-disks centered inside each ply (follow exact ply bulge)."""
    layer_bounds = {lname: (x0, x1) for lname, _lt, x0, x1 in C.LAYERS}
    rings: list[tuple[str, Any, Any, int, int, int]] = []
    n_ang, n_rad, r_in, r_out = 36, 10, 0.016, 0.155
    for lname, _ekey, rkey, f_start, f_end, f_peak in LAYER_RING_SPECS:
        x0, x1 = layer_bounds[lname]
        x_mid = 0.5 * (x0 + x1)
        bm = bmesh.new()
        grid: list[list[Any]] = []
        for ir in range(n_rad + 1):
            rr = C.lerp(r_in, r_out, ir / float(n_rad))
            row = []
            for ia in range(n_ang + 1):
                ang = -0.495 * math.pi + 0.990 * math.pi * (ia / float(n_ang))
                row.append(bm.verts.new((x_mid, max(0.0012, math.cos(ang) * rr), math.sin(ang) * rr)))
            grid.append(row)
        for ir in range(n_rad):
            for ia in range(n_ang):
                bm.faces.new((grid[ir][ia], grid[ir + 1][ia], grid[ir + 1][ia + 1], grid[ir][ia + 1])).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(f"Hero_StressRing_{lname}")
        rmat = mats.get(rkey)
        if rmat is not None:
            mesh.materials.append(rmat)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Hero_StressRing_{lname}", mesh)
        obj.parent = parent
        col.objects.link(obj)
        obj.shape_key_add(name="Basis", from_mix=False)
        kb = obj.shape_key_add(name="Ring_Bulge", from_mix=False)
        _, max_dx, r_env, _, _, _ = deform_specs[lname]
        for i, v in enumerate(obj.data.vertices):
            env = _clamp_envelope(v.co.y, v.co.z, r_env)
            kb.data[i].co = Vector((v.co.x + max_dx * env, v.co.y, v.co.z))
        kb.value = 0.0
        SA.keyframe_visibility(obj, [(f_start, f_end)], total_frames=C.TOTAL_FRAMES)
        rings.append((lname, obj, kb, f_start, f_end, f_peak))
    return rings


def _build_outer_shatter_shards(col: Any, parent: Any, mats: dict[str, Any]) -> list[Any]:
    """Glossy optical sapphire-cyan glass shard prisms exploding off L1 (ZERO opaque white paper confetti)."""
    rng, sparkle_mat, shards = random.Random(75211), mats.get("shard_sparkle") or mats.get("glass_l1_body"), []
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=6, dense_windows=((C.EV["outer_impact"] - 2, C.EV["tip_crunch"] + 28),))
    for idx in range(42):
        ring = 0 if idx < 20 else 1
        theta = (((idx / 20.0 if ring == 0 else (idx - 20) / 22.0) * math.pi) - 0.5 * math.pi) * 1.15 + rng.uniform(-0.14, 0.14)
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
        SA.keyframe_visibility(obj, [(C.EV["outer_impact"], 760)], total_frames=C.TOTAL_FRAMES)
        shards.append(obj)
    return shards


def build_hero_laminate(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 7-ply Sapphire-Ice Glass vs Warm Amber-Gold Polymer stack w/ glowing perimeter rims & active stress rings."""
    root = local_roots.get("glass") or local_roots.get("hero")
    y_step_map = {"glass_hard": 0.0000, "pvb": -0.0004, "glass_core": 0.0000, "glass_back": 0.0000, "polycarb": -0.0006}
    deform_specs: dict[str, tuple[str, float, float, float, float, float]] = {
        "L1_outer_glass": ("Ply_Rigid",        0.0000, 0.050, 0.0110,  0.000, 0.00),
        "L2_pvb_1":       ("PVB_Stretch",      0.0220, 0.118, 0.0000,  0.080, 0.06),
        "L3_mid_glass":   ("Cone_MicroFlex",   0.0018, 0.090, 0.0040,  0.000, 0.00),
        "L4_pvb_2":       ("PVB_Stretch",      0.0260, 0.138, 0.0000,  0.080, 0.06),
        "L5_inner_glass": ("Cone_MicroFlex",   0.0030, 0.105, 0.0000,  0.000, 0.00),
        "L6_pvb_3":       ("PVB_Stretch",      C.POLYCARB_MAX_BULGE_M, 0.218, 0.0000, -0.035, 0.00),
        "L7_polycarb":    ("Trampoline_Bulge", C.POLYCARB_MAX_BULGE_M, 0.218, 0.0000,  0.035, 0.00),
    }
    ply_mats = {
        "L1_outer_glass": (mats.get("glass_l1_body"), mats.get("glass_l1_cut"), mats.get("edge_l1")),
        "L2_pvb_1":       (mats.get("pvb_l2_body"),   mats.get("pvb_l2_cut"),   mats.get("edge_l2")),
        "L3_mid_glass":   (mats.get("glass_l3_body"), mats.get("glass_l3_cut"), mats.get("edge_l3")),
        "L4_pvb_2":       (mats.get("pvb_l4_body"),   mats.get("pvb_l4_cut"),   mats.get("edge_l4")),
        "L5_inner_glass": (mats.get("glass_l5_body"), mats.get("glass_l5_cut"), mats.get("edge_l5")),
        "L6_pvb_3":       (mats.get("pvb_l6_body"),   mats.get("pvb_l6_cut"),   mats.get("edge_l6")),
        "L7_polycarb":    (mats.get("polycarb_back"), mats.get("polycarb_cut_edge"), mats.get("edge_l7")),
    }
    plies, shape_keys, crater_keys = {}, {}, {}
    for lname, ltype, x0, x1 in C.LAYERS:
        hi_res = ltype in ("pvb", "polycarb")
        b_mat, c_mat, r_mat = ply_mats[lname]
        ply = _build_stepped_ply_mesh(lname, x0, x1, y_step_map[ltype], b_mat, c_mat, r_mat, col, root, nx_mid=4, ny=(34 if hi_res else 24), nz=(44 if hi_res else 30))
        kname, max_dx, r_out, cav, thin, neck = deform_specs[lname]
        plies[lname] = ply
        kb_bulge, kb_cav = _add_ply_shapekeys(ply, kname, max_dx, r_out, x0, x1, cavity_front=cav, thinning=thin, neck_pull=neck)
        shape_keys[lname] = kb_bulge
        if kb_cav is not None:
            crater_keys[lname] = kb_cav

    web_l1 = build_spiderweb_crack_fins("CrackWeb_L1", 0.001, 0.069, 0.009, 0.155, 52, mats.get("glass_cracked_l1"), col, root, 101, add_crater=True)
    web_l3 = build_spiderweb_crack_fins("CrackWeb_L3", 0.089, 0.069, 0.022, 0.190, 56, mats.get("glass_cracked_l3"), col, root, 202)
    web_l5 = build_spiderweb_crack_fins("CrackWeb_L5", 0.177, 0.061, 0.048, 0.205, 52, mats.get("glass_cracked_l5"), col, root, 303)
    star_l1 = build_l1_impact_star(mats.get("glass_cracked_l1"), col, root)
    collar_l2 = build_puncture_collar("Hero_Puncture_Collar_L2", 0.087, 0.025, 0.024, mats.get("pvb_puncture"), col, root, 2011)
    collar_l4 = build_puncture_collar("Hero_Puncture_Collar_L4", 0.175, 0.028, 0.026, mats.get("pvb_puncture"), col, root, 4019)
    stress_rings = _build_layer_stress_rings(col, root, mats, deform_specs)

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=(
        (C.EV["outer_impact"] - 2, C.EV["outer_shatter"] + 24), (C.EV["mushroom_peak"] - 4, C.EV["cone_peak"] + 16),
        (C.EV["pvb_engage"] - 4, C.EV["pvb_soak_peak"] + 16), (C.EV["polycarb_engage"] - 4, C.EV["slug_trapped"] + 24),
    ))
    for fi in kfs:
        ff = float(fi)
        sh, cn = C.outer_shatter_progress(ff), C.hertzian_cone_progress(ff)
        disp = C.ply_bulge_displacements(ff)
        for lname, (_, max_dx, _, _, _, _) in deform_specs.items():
            kb = shape_keys[lname]
            kb.value = 0.0 if max_dx <= 1e-6 else float(C.clamp(disp[lname] / max_dx, 0.0, 1.0))
            kb.keyframe_insert("value", frame=fi)
        for cname, cval in (("L1_outer_glass", sh), ("L3_mid_glass", cn)):
            if cname in crater_keys:
                crater_keys[cname].value = float(cval)
                crater_keys[cname].keyframe_insert("value", frame=fi)
        for lname, robj, rkb, f0, _f1, fpk in stress_rings:
            _, max_dx, _, _, _, _ = deform_specs[lname]
            rkb.value = 0.0 if max_dx <= 1e-6 else float(C.clamp(disp[lname] / max_dx, 0.0, 1.0))
            rkb.keyframe_insert("value", frame=fi)
            rsc = 0.55 + 0.52 * C.smoothstep(float(f0), float(fpk + 45), ff)
            robj.scale = (1.0, rsc, rsc)
            robj.keyframe_insert("scale", frame=fi)

        p_l1 = C.clamp(0.42 * C.smoothstep(float(C.EV["outer_impact"]), 73.0, ff) + 0.58 * C.smoothstep(73.0, 224.0, ff), 0.0, 1.0)
        p_l3 = C.smoothstep(float(C.EV["mushroom_peak"] - 4), float(C.EV["cone_peak"] - 40), ff)
        p_l5 = C.smoothstep(float(C.L5_CRACK_START), float(C.EV["pvb_engage"] + 45), ff)
        for web, x_anc, prog in ((web_l1, 0.001, p_l1), (web_l3, 0.089, p_l3), (web_l5, 0.177, p_l5)):
            sc = 0.14 + 0.86 * prog
            web.scale, web.location = (sc, sc, sc), (x_anc, 0.0, 0.0)
            web.keyframe_insert("scale", frame=fi)
            web.keyframe_insert("location", frame=fi)
        st_sc = 0.18 + 0.82 * C.smoothstep(float(C.EV["outer_impact"]), 74.0, ff)
        star_l1.scale = (st_sc, st_sc, st_sc)
        star_l1.keyframe_insert("scale", frame=fi)
        c2_open = C.smoothstep(448.0, 565.0, ff)
        collar_l2.location = (0.086 + disp["L2_pvb_1"] * 0.88, 0.0, 0.0)
        collar_l2.scale = (0.15 + 0.85 * c2_open, 0.25 + 0.75 * c2_open, 0.25 + 0.75 * c2_open)
        c4_open = C.smoothstep(705.0, 845.0, ff)
        collar_l4.location = (0.174 + disp["L4_pvb_2"] * 0.88, 0.0, 0.0)
        collar_l4.scale = (0.15 + 0.85 * c4_open, 0.25 + 0.75 * c4_open, 0.25 + 0.75 * c4_open)
        for c_obj in (collar_l2, collar_l4):
            c_obj.keyframe_insert("location", frame=fi)
            c_obj.keyframe_insert("scale", frame=fi)

    SA.keyframe_visibility(web_l1, [(C.EV["outer_impact"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(star_l1, [(C.EV["outer_impact"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(web_l3, [(C.EV["mushroom_peak"] - 6, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(web_l5, [(C.L5_CRACK_START, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(collar_l2, [(450, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(collar_l4, [(708, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "root": root, "plies": plies, "shape_keys": shape_keys,
        "crack_webs": (web_l1, web_l3, web_l5, star_l1), "puncture_collars": (collar_l2, collar_l4),
        "stress_rings": [r[1] for r in stress_rings], "outer_shards": _build_outer_shatter_shards(col, root, mats),
    }
