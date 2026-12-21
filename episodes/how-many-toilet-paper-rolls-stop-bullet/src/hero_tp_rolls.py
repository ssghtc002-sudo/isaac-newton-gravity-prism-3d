"""hero_tp_rolls.py — Twin-Lane 1-Ply (18) & 2-Ply (28) TP Rolls with Ragged Torn Craters & Consistent Cutaways (<= 330 lines)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import tp_contract as C  # noqa: E402

N_SEG = 64
CORE_OUTER_R, CORE_INNER_R = 0.0220, 0.0208  # 44 mm OD kraft cardboard inner tube (1.2 mm wall)
LANE1_CUTAWAY_IDXS: tuple[int, ...] = tuple(range(0, 16))     # Rolls #1..#16 (#17..#18 intact)
LANE2_CUTAWAY_IDXS: tuple[int, ...] = tuple(range(0, 26))     # Rolls #1..#26 (#27..#28 intact)
LANE1_CUT_START = int(C.EV["xray_cutaway_open"])              # f = 399
LANE2_CUT_START = int(C.BEATS["S6_TWIN_LANE_2PLY_BLAST"][0])  # f = 895


def get_or_create_collection(scene: bpy.types.Scene, name: str) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def get_mat(mats: dict[str, Any], keys: tuple[str, ...], fallback_name: str, rgba: tuple[float, float, float, float], rough: float, metal: float = 0.0) -> bpy.types.Material:
    for k in keys:
        if k in mats and mats[k] is not None:
            return mats[k]
    mat = bpy.data.materials.get(fallback_name) or bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, metal
    return mat


def _make_crater_mat(name: str) -> bpy.types.Material:
    """Deep shadowed fibrous torn-cellulose interior material for blasted front-visible craters."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None and not bsdf.inputs["Base Color"].is_linked:
        tc, ns, mx, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 68.0, 8.0, 0.72
        mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.12, 0.11, 0.10, 1.0), (0.24, 0.22, 0.19, 1.0)
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.65, 0.0024
        for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]),
                     (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])):
            nt.links.new(a, b)
        bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.96, 0.08
    return mat


def find_hit_frame(lane: int, roll_idx: int) -> int | None:
    x_entry = C.roll_center_x(lane, roll_idx) - (C.LANE1_OUTER_R if lane == 1 else C.LANE2_OUTER_R) + 0.004
    fn, f_min = (C.bullet1_state_at, 1) if lane == 1 else (C.bullet2_state_at, int(C.EV["shot2_impact"]))
    for f in range(f_min, C.TOTAL_FRAMES + 1):
        st = fn(float(f))
        if st["visible"] and st["nose_x"] >= x_entry:
            return f
    return None


def _subtract_window(win: tuple[int, int], cut: tuple[int, int] | None) -> list[tuple[int, int]]:
    a, b = win
    if a > b:
        return []
    if cut is None:
        return [(a, b)]
    c0, c1 = cut
    out = ([(a, min(b, c0 - 1))] if a < c0 else []) + ([(max(a, c1 + 1), b)] if b > c1 else [])
    return [(x, y) for x, y in out if x <= y]


def _roll_profile(r_out: float, lane: int) -> list[tuple[float, float, float]]:
    """Closed radial-Z profile for 64-seg watertight paper cylinder with fine wall rings for ragged crater sculpting."""
    hh, r_in = C.ROLL_HALF_H, CORE_OUTER_R
    bev = 0.0014 if lane == 1 else 0.0032
    n_grv, g_amp = (12, 0.00048) if lane == 1 else (7, 0.00095)
    b_steps, n_cap = (2 if lane == 1 else 3), n_grv * 2 + 1
    pts: list[tuple[float, float, float]] = [(r_in, C.lerp(-hh + 0.0006, hh - 0.0006, i / 5.0), i / 5.0) for i in range(6)]
    pts += [(C.lerp(r_in + 0.0005, r_out - bev, i / n_cap), hh - g_amp * (0.5 - 0.5 * math.cos(2.0 * math.pi * n_grv * i / n_cap)), 0.25 + 0.5 * i / n_cap) for i in range(n_cap + 1)]
    pts += [(r_out - bev + bev * math.sin(0.5 * math.pi * i / b_steps), hh - bev + bev * math.cos(0.5 * math.pi * i / b_steps), 0.80) for i in range(1, b_steps + 1)]
    pts += [(r_out + (0.00055 * math.sin(math.pi * i / 22.0) if lane == 2 else 0.0), C.lerp(hh - bev, -hh + bev, i / 22.0), i / 22.0) for i in range(1, 22)]
    pts += [(r_out - bev + bev * math.cos(0.5 * math.pi * i / b_steps), -hh + bev - bev * math.sin(0.5 * math.pi * i / b_steps), 0.90) for i in range(b_steps + 1)]
    pts += [(C.lerp(r_out - bev, r_in + 0.0005, i / n_cap), -hh + g_amp * (0.5 - 0.5 * math.cos(2.0 * math.pi * n_grv * (1.0 - i / n_cap))), 0.5 * (1.0 - i / n_cap)) for i in range(1, n_cap + 1)]
    return pts


def _add_torn_tissue_flap(
    bm: bmesh.types.BMesh, p0: Vector, u_dir: Vector, v_dir: Vector, n_dir: Vector,
    width: float, length: float, curl: float, rng: random.Random, mat_idx: int,
) -> None:
    """Smooth 5x3 asymmetrical curling torn white outer-sheet ribbon (bench & caliper-rail clamped)."""
    rows: list[list[Any]] = []
    taper, skew, wave_ph = rng.uniform(0.18, 0.42), rng.uniform(-0.22, 0.22), rng.uniform(0.0, 6.28)
    for iu in range(6):
        u = iu / 5.0
        w_u = width * (1.0 - taper * u) * (1.0 + 0.14 * math.sin(u * 4.5 + wave_ph))
        c_arch = curl * (u * u) + 0.0022 * math.sin(u * math.pi * 1.5 + wave_ph) * u
        row = []
        for iv in range(4):
            sv = (iv / 3.0) - 0.5
            jag = rng.uniform(-0.0052, 0.0058) if iu == 5 else (rng.uniform(-0.0022, 0.0026) if iu == 4 else 0.0)
            p = (p0 + u_dir * (u * length + jag) + v_dir * ((sv + skew * u * u) * w_u)
                 + n_dir * (c_arch + 0.0018 * math.cos(sv * math.pi) * u))
            p.y = max(-0.082, p.y)
            p.z = max(-0.043, min(0.072, p.z))
            row.append(bm.verts.new(p))
        rows.append(row)
    for iu in range(5):
        for iv in range(3):
            f = bm.faces.new((rows[iu][iv], rows[iu][iv + 1], rows[iu + 1][iv + 1], rows[iu + 1][iv]))
            f.material_index, f.smooth = mat_idx, True


def _add_crater_flaps(bm: bmesh.types.BMesh, r_out: float, damage: str, rng: random.Random) -> None:
    """12 asymmetrical 18-45mm splayed peeling outer-sheet ribbons around front-visible `-Y/+-X` breach craters."""
    if damage == "explode":
        # 4 left front-entry ribbons (20-42mm), 5 right front-exit ribbons (22-45mm), 3 front-belly peel strips (18-38mm)
        specs = (
            [(-math.pi + rng.uniform(0.18, 1.04), rng.uniform(-0.025, 0.025), rng.uniform(0.020, 0.042), rng.uniform(0.011, 0.021), -1.0) for _ in range(4)]
            + [(-rng.uniform(0.18, 1.04), rng.uniform(-0.027, 0.027), rng.uniform(0.022, 0.045), rng.uniform(0.012, 0.024), 1.0) for _ in range(5)]
            + [(-0.5 * math.pi + rng.uniform(-0.62, 0.62), rng.uniform(-0.020, 0.020), rng.uniform(0.018, 0.038), rng.uniform(0.012, 0.022), 0.0) for _ in range(3)]
        )
        for k, (th, z0, fl_len, fl_w, sx) in enumerate(specs):
            ct, st = math.cos(th), math.sin(th)
            out_n, tan_x = Vector((ct, st, rng.uniform(-0.22, 0.36))).normalized(), Vector((-st, ct, 0.0)).normalized()
            z_bias = rng.uniform(-0.32, 0.55) if z0 >= 0.0 else rng.uniform(-0.22, 0.28)
            u_dir = (out_n * rng.uniform(0.55, 0.85) + tan_x * (rng.uniform(0.20, 0.55) * (sx if sx != 0.0 else rng.choice((-1.0, 1.0)))) + Vector((0.0, -0.35, z_bias))).normalized()
            v_dir = out_n.cross(u_dir)
            v_dir = (v_dir if v_dir.length >= 1e-4 else Vector((0.0, 0.0, 1.0))).normalized()
            _add_torn_tissue_flap(bm, Vector(((r_out - 0.0025) * ct, (r_out - 0.0025) * st, z0)), u_dir, v_dir, out_n, fl_w, fl_len, rng.uniform(0.008, 0.018), rng, 0 if k % 2 == 0 else 1)
        return

    for sx, rb, fl_b, n_flaps in ((-1.0, 0.0125, 0.009, 6), (1.0, 0.0145, 0.014, 8)):
        xb = sx * math.sqrt(max(1e-5, r_out * r_out - rb * rb))
        for k in range(n_flaps):
            ang = (2.0 * math.pi * (k + rng.uniform(-0.22, 0.22))) / float(n_flaps)
            ca, sa = math.cos(ang), math.sin(ang)
            rad_v, tan_v = Vector((0.0, ca, sa)).normalized(), Vector((0.0, -sa, ca)).normalized()
            u_dir = (Vector((sx * 0.62, 0.0, 0.0)) + rad_v * 0.78).normalized()
            n_dir = (rad_v * 0.65 - Vector((sx * 0.76, 0.0, 0.0))).normalized()
            _add_torn_tissue_flap(bm, Vector((xb, rb * ca, rb * sa)), u_dir, tan_v, n_dir, rng.uniform(0.0075, 0.0125), fl_b * rng.uniform(0.75, 1.30), rng.uniform(0.0035, 0.0075), rng, 0 if k % 2 == 0 else 1)


def _make_paper_mesh(name: str, lane: int, mat_paper: Any, mat_torn: Any, mat_crater: Any, damage: str = "intact", seed: int = 101) -> bpy.types.Mesh:
    """Smooth 64-seg watertight TP roll mesh (intact, explode, punched, or stop_bulge) with front-visible ragged craters."""
    rng, r_out = random.Random(seed), (C.LANE1_OUTER_R if lane == 1 else C.LANE2_OUTER_R)
    prof, bm = _roll_profile(r_out, lane), bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    rings, crater_flags, z_gash = [], [], ((seed % 5) - 2) * 0.0038
    for r0, z0, _v in prof:
        ring, cflags = [], []
        for s in range(N_SEG):
            th = (2.0 * math.pi * s) / float(N_SEG)
            ct, st = math.cos(th), math.sin(th)
            r = r0 + (0.00065 * math.sin(th * 16.0 + z0 * 110.0) * math.cos(th * 8.0 - z0 * 90.0) if (lane == 2 and r0 > r_out - 0.004 and abs(z0) < C.ROLL_HALF_H - 0.003) else 0.0)
            x, y, z, in_c = r * ct, r * st, z0, False
            if damage == "explode" and r0 > CORE_OUTER_R + 0.003 and abs(z0) < 0.044:
                if abs(ct) > 0.18:
                    is_ex = ct > 0.0
                    ys = y + (0.026 if is_ex else 0.024)
                    d_yz, ang_yz = math.hypot(ys, z), math.atan2(z, ys)
                    jag = 1.0 + 0.26 * math.sin(4.0 * ang_yz + (seed if not is_ex else -0.8 * seed)) + 0.16 * math.cos((8.0 if is_ex else 7.0) * ang_yz + seed) + 0.09 * math.sin(11.0 * ang_yz)
                    cr_r = (0.0285 if is_ex else 0.0255) * jag
                    if d_yz < cr_r:
                        dep = C.smoothstep(cr_r, 0.0, d_yz) * C.smoothstep(0.18, 0.52, abs(ct))
                        rn = max(CORE_OUTER_R + 0.003, r - (0.027 if is_ex else 0.024) * dep)
                        x, y, in_c = rn * ct, rn * st, dep > 0.18
                    elif d_yz < cr_r + 0.015:
                        rn = r + (0.0082 if is_ex else 0.0068) * C.smoothstep(cr_r + 0.015, cr_r, d_yz) * C.smoothstep(0.18, 0.48, abs(ct)) * jag
                        x, y = rn * ct, rn * st
                if (not in_c) and st < -0.52 and abs(z0 - z_gash) < 0.018:
                    g_r = 0.0115 * (1.0 + 0.28 * math.sin(th * 9.0 + seed * 1.1) + 0.16 * math.cos(th * 15.0 - seed))
                    dg = abs(z0 - z_gash - 0.0035 * math.sin(th * 6.0 + seed))
                    if dg < g_r:
                        dep_g = C.smoothstep(g_r, 0.0, dg) * C.smoothstep(-0.52, -0.82, st)
                        rn = max(CORE_OUTER_R + 0.004, r - 0.0165 * dep_g)
                        x, y, in_c = rn * ct, rn * st, dep_g > 0.24
            elif damage in ("punched", "stop_bulge") and r0 > CORE_OUTER_R + 0.003 and abs(z0) < 0.036:
                d_yz, ang_yz = math.hypot(y, z), math.atan2(z, y)
                jag = 1.0 + 0.22 * math.sin(5.0 * ang_yz + seed) + 0.14 * math.cos(9.0 * ang_yz - seed * 0.7)
                if ct > 0.58 and damage == "stop_bulge" and d_yz < 0.034:
                    x += 0.0145 * C.smoothstep(0.034, 0.0, d_yz) * C.smoothstep(0.58, 0.92, ct)
                elif abs(ct) > 0.58 and d_yz < 0.034:
                    sx, cr_r = (1.0 if ct > 0.0 else -1.0), (0.0165 if ct > 0.0 else 0.0145) * jag
                    if d_yz < cr_r:
                        dep = C.smoothstep(cr_r, 0.0, d_yz) * C.smoothstep(0.58, 0.84, abs(ct))
                        x, in_c = x - sx * (0.0135 if sx > 0 else 0.0130) * dep, dep > 0.26
                    else:
                        rim = C.smoothstep(cr_r + 0.011, cr_r, d_yz) * C.smoothstep(0.58, 0.82, abs(ct))
                        x += sx * (0.0036 if sx > 0 else 0.0022) * rim * jag
                        if sx > 0.0:
                            y, z = y * (1.0 + 0.030 * rim), z * (1.0 + 0.030 * rim)
            ring.append(bm.verts.new((x, y, z)))
            cflags.append(in_c)
        rings.append(ring)
        crater_flags.append(cflags)

    np = len(prof)
    for pi in range(np):
        pn = (pi + 1) % np
        ra, rb, va, vb, fa_c, fb_c = rings[pi], rings[pn], prof[pi][2], prof[pn][2], crater_flags[pi], crater_flags[pn]
        for s in range(N_SEG):
            sn = (s + 1) % N_SEG
            f = bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
            is_c = fa_c[s] and fa_c[sn] and fb_c[sn] and fb_c[s]
            f.smooth, f.material_index = (not is_c), (2 if is_c else 0)
            u0, u1 = s / float(N_SEG), (s + 1) / float(N_SEG)
            for lp, uv in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))):
                lp[uv_l].uv = uv
    if damage in ("explode", "punched"):
        _add_crater_flaps(bm, r_out, damage, rng)
    mesh = bpy.data.meshes.new(name)
    for m in (mat_paper, mat_torn, mat_crater):
        mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _make_cardboard_core_mesh(name: str, mat_core: Any, torn: bool = False) -> bpy.types.Mesh:
    """Smooth 64-seg watertight 44 mm OD (1.2 mm wall) kraft cardboard inner core tube."""
    bm, hh = bmesh.new(), C.ROLL_HALF_H + 0.00025
    prof = [(CORE_INNER_R, z) for z in (-hh, -0.015, 0.0, 0.015, hh)] + [(CORE_OUTER_R, z) for z in (hh, 0.015, 0.0, -0.015, -hh)]
    rings = []
    for r0, z0 in prof:
        ring = []
        for s in range(N_SEG):
            th = (2.0 * math.pi * s) / float(N_SEG)
            ct, st = math.cos(th), math.sin(th)
            x, y = r0 * ct, r0 * st
            if torn and abs(z0) < 0.018 and abs(st) < 0.65:
                w = C.smoothstep(0.018, 0.0, abs(z0)) * C.smoothstep(0.65, 0.0, abs(st))
                x, y = x + (0.0085 if ct > 0.0 else 0.0055) * w, y + (0.0045 if st >= 0.0 else -0.0045) * w
            ring.append(bm.verts.new((x, y, z0)))
        rings.append(ring)
    np = len(prof)
    for pi in range(np):
        ra, rb = rings[pi], rings[(pi + 1) % np]
        for s in range(N_SEG):
            f = bm.faces.new((ra[s], ra[(s + 1) % N_SEG], rb[(s + 1) % N_SEG], rb[s]))
            f.material_index, f.smooth = 0, True
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_core)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _animate_impact_recoil(obj: bpy.types.Object, f_hit: int, is_explode: bool) -> None:
    keys = (
        (max(1, f_hit - 1), (1.0, 1.0, 1.0)), (f_hit, (0.97, 1.0, 1.0)),
        (min(C.TOTAL_FRAMES, f_hit + 3), (1.03 if is_explode else 1.02, 1.06 if is_explode else 1.03, 1.04 if is_explode else 1.02)),
        (min(C.TOTAL_FRAMES, f_hit + 10), (1.0, 1.01 if is_explode else 1.0, 1.01 if is_explode else 1.0)),
    )
    for fr, sc in keys:
        obj.scale = Vector(sc)
        obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER")


def build_twin_lane_rolls(scene: bpy.types.Scene, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 18 Dense 1-Ply rolls (Lane 1) & 28 Fluffy 2-Ply rolls (Lane 2) with ragged torn craters & clean cutaway handoff."""
    col = get_or_create_collection(scene, "Hero_TP_Rolls")
    root, l1_root, l2_root = bpy.data.objects.new("Hero_TwinLane_Rolls_Root", None), bpy.data.objects.new("Hero_Lane1_1Ply_Root", None), bpy.data.objects.new("Hero_Lane2_2Ply_Root", None)
    l1_root.parent = l2_root.parent = root
    for o in (root, l1_root, l2_root):
        col.objects.link(o)

    m_1ply = get_mat(mats, ("tp_1ply_outer", "paper_1ply", "tp_1ply"), "Mat_TP_1Ply_FB", (0.94, 0.93, 0.90, 1.0), 0.84)
    m_2ply = get_mat(mats, ("tp_2ply_outer", "paper_2ply", "tp_2ply"), "Mat_TP_2Ply_FB", (0.97, 0.965, 0.95, 1.0), 0.90)
    m_torn = get_mat(mats, ("snow_shred", "tp_1ply_outer", "paper_torn"), "Mat_TP_Torn_FB", (0.95, 0.94, 0.91, 1.0), 0.88)
    m_crater = _make_crater_mat("Mat_TP_CraterInterior")
    m_core = get_mat(mats, ("kraft_cardboard", "cardboard", "cardboard_core"), "Mat_KraftCore_FB", (0.42, 0.29, 0.17, 1.0), 0.88)

    mesh_intact = {1: _make_paper_mesh("TP_L1_Intact_M", 1, m_1ply, m_torn, m_crater, "intact", 11), 2: _make_paper_mesh("TP_L2_Intact_M", 2, m_2ply, m_torn, m_crater, "intact", 22)}
    mesh_punched = {1: _make_paper_mesh("TP_L1_Punched_M", 1, m_1ply, m_torn, m_crater, "punched", 13), 2: _make_paper_mesh("TP_L2_Punched_M", 2, m_2ply, m_torn, m_crater, "punched", 24)}
    mesh_stop = {1: _make_paper_mesh("TP_L1_StopBulge_M", 1, m_1ply, m_torn, m_crater, "stop_bulge", 15), 2: _make_paper_mesh("TP_L2_StopBulge_M", 2, m_2ply, m_torn, m_crater, "stop_bulge", 26)}
    mesh_core_ok, mesh_core_torn = _make_cardboard_core_mesh("TP_KraftCore_OK_M", m_core, False), _make_cardboard_core_mesh("TP_KraftCore_Torn_M", m_core, True)

    lane_specs = (
        (1, l1_root, C.Y_LANE1, C.LANE1_N_ROLLS, m_1ply, 8, 15, set(LANE1_CUTAWAY_IDXS), (LANE1_CUT_START, C.TOTAL_FRAMES)),
        (2, l2_root, C.Y_LANE2, C.LANE2_N_ROLLS, m_2ply, 10, 25, set(LANE2_CUTAWAY_IDXS), (LANE2_CUT_START, C.TOTAL_FRAMES)),
    )
    out_rolls: dict[int, list[dict[str, Any]]] = {1: [], 2: []}
    hit_frames: dict[int, list[int | None]] = {1: [], 2: []}

    for lane, lroot, yl, n_rolls, m_pap, n_expl, stop_idx, cut_set, cut_win in lane_specs:
        for idx in range(n_rolls):
            cx, f_hit = C.roll_center_x(lane, idx), find_hit_frame(lane, idx)
            hit_frames[lane].append(f_hit)
            c_win, tag = (cut_win if idx in cut_set else None), f"L{lane}_R{idx + 1:02d}"
            obj_int, core_int = bpy.data.objects.new(f"TP_{tag}_Intact", mesh_intact[lane]), bpy.data.objects.new(f"TP_{tag}_CoreIntact", mesh_core_ok)
            for o in (obj_int, core_int):
                o.location, o.parent = Vector((cx, yl, 0.0)), lroot
                col.objects.link(o)
            obj_dmg = core_dmg = None
            if f_hit is None or idx > stop_idx:
                wins = _subtract_window((1, C.TOTAL_FRAMES), c_win)
                SA.keyframe_visibility(obj_int, wins, C.TOTAL_FRAMES)
                SA.keyframe_visibility(core_int, wins, C.TOTAL_FRAMES)
            else:
                int_wins, dmg_wins = _subtract_window((1, max(1, f_hit - 1)), c_win), _subtract_window((f_hit, C.TOTAL_FRAMES), c_win)
                SA.keyframe_visibility(obj_int, int_wins, C.TOTAL_FRAMES)
                SA.keyframe_visibility(core_int, int_wins, C.TOTAL_FRAMES)
                dm = _make_paper_mesh(f"TP_{tag}_Expl_M", lane, m_pap, m_torn, m_crater, "explode", 100 * lane + idx * 17 + 7) if idx < n_expl else (mesh_stop[lane] if idx == stop_idx else mesh_punched[lane])
                obj_dmg, core_dmg = bpy.data.objects.new(f"TP_{tag}_Damaged", dm), bpy.data.objects.new(f"TP_{tag}_CoreTorn", mesh_core_torn)
                for o in (obj_dmg, core_dmg):
                    o.location, o.parent = Vector((cx, yl, 0.0)), lroot
                    col.objects.link(o)
                    SA.keyframe_visibility(o, dmg_wins, C.TOTAL_FRAMES)
                if dmg_wins:
                    _animate_impact_recoil(obj_dmg, f_hit, is_explode=(idx < n_expl))
            out_rolls[lane].append({"idx": idx, "roll_num": idx + 1, "cx": cx, "hit_frame": f_hit, "intact": obj_int, "damaged": obj_dmg, "core_intact": core_int, "core_damaged": core_dmg})

    return {"collection": col, "root": root, "lane1_root": l1_root, "lane2_root": l2_root, "lane1_rolls": out_rolls[1], "lane2_rolls": out_rolls[2], "hit_frames_l1": hit_frames[1], "hit_frames_l2": hit_frames[2]}
