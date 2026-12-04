"""
hero_skin_cutaway.py — V2 Anatomical 4-Layer Skin Cutaway, Elastic Dimple Shape Keys,
48 Paper-Thin Peeling Keratin Sheets, Wet Ink Beads & Cutaway Micro-Anatomy (V3 Vessels, Crimped Collagen,
Hair Follicle, Coiled Sweat Gland).
Episode: `tattoo-macrophage-war` (Blender 5.3.0 Cycles AgX Standard, <= 330 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Callable, Sequence

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_dermal_vessels  # noqa: E402
import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

STAGE1_VIS: list[tuple[int, int]] = [(1, 600), (1717, C.TOTAL_FRAMES)]
CUT_Y, NEEDLE_X, NEEDLE_Y = float(C.SKIN_CUT_Y), float(C.NEEDLE_X), float(C.NEEDLE_Y)


def _mat(mats: dict[str, Any], *keys: str) -> Any:
    return next((mats[k] for k in keys if mats.get(k) is not None), None)

def _new_obj(name: str, data: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, data)
    obj.location, obj.visible_shadow, obj.parent = Vector(loc), shadow, parent
    col.objects.link(obj)
    return obj

def _finalize_mesh(name: str, bm: Any, mat_list: Sequence[Any], smooth: bool = True, flat_cut_y: bool = False) -> Any:
    """Append ALL materials BEFORE `bm.to_mesh()` (Blender 5.3 rule) & compute normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None: mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = smooth and not (flat_cut_y and poly.normal.y < -0.94)
    mesh.update()
    return mesh

def _make_curve_obj(
    name: str, mat: Any, bevel_depth: float, col: Any, parent: Any,
    splines_pts: Sequence[Sequence[tuple[float, float, float, float]]], bevel_res: int = 4, res_u: int = 8, shadow: bool = False,
) -> Any:
    cdata = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cdata.dimensions, cdata.bevel_depth, cdata.bevel_resolution, cdata.resolution_u = "3D", float(bevel_depth), int(bevel_res), int(res_u)
    if mat is not None: cdata.materials.append(mat)
    for pts in splines_pts:
        spl = cdata.splines.new("NURBS"); spl.points.add(len(pts) - 1)
        for idx, (x, y, z, rad) in enumerate(pts):
            spl.points[idx].co, spl.points[idx].radius = (float(x), float(y), float(z), 1.0), float(rad)
        spl.use_endpoint_u = True
    return _new_obj(name, cdata, col, parent, shadow=shadow)


# ── Anatomical Heightfields, Flat Surgical Cutaway Slab & Elastic Dimple ─────

def _hypo_z(x: float, y: float) -> float:
    dy = y - CUT_Y
    return 0.0046 * math.sin(24.0 * x + 1.0) * math.cos(20.0 * dy) + 0.0020 * math.cos(48.0 * x - 26.0 * dy)

def _papilla_z(x: float, y: float) -> float:
    dy = y - CUT_Y
    return 0.165 + 0.0074 * math.sin(46.0 * x + 0.55 * math.sin(26.0 * dy)) * math.cos(30.0 * dy) + 0.0026 * math.sin(88.0 * x - 44.0 * dy)

def _surface_z(x: float, y: float) -> float:
    return 0.198 + 0.0011 * math.sin(32.0 * x) * math.cos(26.0 * (y - CUT_Y))


def _build_flat_slab(
    name: str, nx: int, ny: int, nz: int,
    z_bot_fn: Callable[[float, float], float], z_top_fn: Callable[[float, float], float],
    mat_list: Sequence[Any], cut_mat_idx: int = 0, rim_mat_idx: int = 0, rim_h: float = 0.0,
) -> Any:
    """Watertight anatomical slab with clean flat surgical cutaway front wall at `Y = CUT_Y`."""
    bm, vmap = bmesh.new(), {}
    for ix in range(nx + 1):
        x = sa.lerp(-C.SKIN_X_HALF, C.SKIN_X_HALF, ix / nx)
        for iy in range(ny + 1):
            y = sa.lerp(CUT_Y, C.SKIN_Y_HALF, iy / ny)
            zb, zt = z_bot_fn(x, y), z_top_fn(x, y)
            for iz in range(nz + 1):
                if ix in (0, nx) or iy in (0, ny) or iz in (0, nz):
                    z = ((zt + rim_h) if iz == nz else sa.lerp(zb, zt, iz / (nz - 1))) if rim_h > 0.0 else sa.lerp(zb, zt, iz / nz)
                    vmap[(ix, iy, iz)] = bm.verts.new((x, y, z))

    def _q(a: tuple[int, int, int], b: tuple[int, int, int], c: tuple[int, int, int], d: tuple[int, int, int], mi: int = 0) -> None:
        bm.faces.new((vmap[a], vmap[b], vmap[c], vmap[d])).material_index = mi

    for ix in range(nx):
        for iy in range(ny):
            _q((ix, iy, 0), (ix, iy + 1, 0), (ix + 1, iy + 1, 0), (ix + 1, iy, 0))
            _q((ix, iy, nz), (ix + 1, iy, nz), (ix + 1, iy + 1, nz), (ix, iy + 1, nz))
        for iz in range(nz):
            rim = rim_h > 0.0 and iz == nz - 1
            _q((ix, 0, iz), (ix + 1, 0, iz), (ix + 1, 0, iz + 1), (ix, 0, iz + 1), rim_mat_idx if rim else cut_mat_idx)
            _q((ix, ny, iz), (ix, ny, iz + 1), (ix + 1, ny, iz + 1), (ix + 1, ny, iz), rim_mat_idx if rim else 0)
    for iy in range(ny):
        for iz in range(nz):
            mi = rim_mat_idx if (rim_h > 0.0 and iz == nz - 1) else 0
            _q((0, iy, iz), (0, iy, iz + 1), (0, iy + 1, iz + 1), (0, iy + 1, iz), mi)
            _q((nx, iy, iz), (nx, iy + 1, iz), (nx, iy + 1, iz + 1), (nx, iy, iz + 1), mi)
    return _finalize_mesh(name, bm, mat_list, smooth=True, flat_cut_y=(cut_mat_idx > 0 or rim_h > 0.0))


def _add_and_key_skin_shapekeys(dermis: Any, epidermis: Any) -> None:
    """Attach & key `Needle_PushIn` + `Needle_PullUp` elastic dimple shape keys from `C.skin_indent_at`."""
    dermis.shape_key_add(name="Basis", from_mix=False)
    d_push, d_pull = dermis.shape_key_add(name="Needle_PushIn", from_mix=False), dermis.shape_key_add(name="Needle_PullUp", from_mix=False)
    for idx, v in enumerate(dermis.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        g, zm = math.exp(-((x - NEEDLE_X) ** 2 + (y - NEEDLE_Y) ** 2) / (0.036 ** 2)), sa.smootherstep(0.100, 0.152, z)
        d_push.data[idx].co, d_pull.data[idx].co = Vector((x, y, z - 0.015 * g * zm)), Vector((x, y, z + 0.0035 * g * zm))

    epidermis.shape_key_add(name="Basis", from_mix=False)
    e_push, e_pull = epidermis.shape_key_add(name="Needle_PushIn", from_mix=False), epidermis.shape_key_add(name="Needle_PullUp", from_mix=False)
    for idx, v in enumerate(epidermis.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        dx, dy = x - NEEDLE_X, y - NEEDLE_Y
        r2 = dx * dx + dy * dy
        r, inv_r = math.sqrt(r2), 1.0 / max(math.sqrt(r2), 1e-6)
        zb, zt = _papilla_z(x, y), _surface_z(x, y) + 0.0020
        w = sa.clamp((z - zb) / max(1e-4, zt - zb), 0.0, 1.0)
        g_bot, g_up, f_keep = math.exp(-r2 / (0.036 ** 2)), math.exp(-r2 / (0.028 ** 2)), sa.smoothstep(0.0, 0.007, y - CUT_Y)
        g_top = 0.78 * math.exp(-r2 / (0.032 ** 2)) + 0.22 * math.exp(-r2 / (0.012 ** 2))
        pinch = 0.0036 * (r / 0.032) * math.exp(-r2 / (0.025 ** 2)) * w
        p_up = 0.0012 * (r / 0.028) * math.exp(-r2 / (0.022 ** 2)) * w
        e_push.data[idx].co = Vector((x - pinch * dx * inv_r, y - pinch * dy * inv_r * f_keep, z + sa.lerp(-0.015 * g_bot, -0.019 * g_top, w)))
        e_pull.data[idx].co = Vector((x - p_up * dx * inv_r, y - p_up * dy * inv_r * f_keep, z + sa.lerp(0.0035 * g_bot, 0.0045 * g_up, w)))

    for fr in sorted(set(range(1, 209, 2)) | {1, 52, 78, 90, 192, 208, 300, 600, 1717, C.TOTAL_FRAMES}):
        push_in, pull_up = C.skin_indent_at(fr)
        for sk_p, sk_u in ((d_push, d_pull), (e_push, e_pull)):
            sk_p.value, sk_u.value = float(push_in), float(pull_up)
            sk_p.keyframe_insert("value", frame=fr); sk_u.keyframe_insert("value", frame=fr)
    for obj in (dermis, epidermis): sa.set_fcurve_interp(obj.data.shape_keys, interp="CONSTANT", frames=(600,))


def _build_4layer_slabs_and_fat(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Hypodermis (+34 adipose lobules & fibrous septa), Dermis, and Living Epidermis + Stratum Corneum rim."""
    m_fat, m_epi, m_sc = _mat(mats, "hypodermis_fat"), _mat(mats, "epidermis_top"), _mat(mats, "stratum_corneum", "epidermis_flake", "epidermis_top")
    hypo = _new_obj("TMW_Hypodermis", _build_flat_slab("TMW_Hypodermis_Mesh", 32, 12, 6, lambda _x, _y: float(C.HYPODERMIS_Z[0]), _hypo_z, [m_fat]), col, root)

    bm_fat, rng = bmesh.new(), random.Random(2026)
    for r_idx, (cnt, z0, x0, x1) in enumerate(((12, -0.016, -0.238, 0.238), (11, -0.041, -0.226, 0.226), (11, -0.064, -0.232, 0.232))):
        for i in range(cnt):
            cx, cz, rad = sa.lerp(x0, x1, i / max(1, cnt - 1)) + rng.uniform(-0.005, 0.005), z0 + rng.uniform(-0.004, 0.004), rng.uniform(0.0115, 0.0162)
            for v in bmesh.ops.create_icosphere(bm_fat, subdivisions=2, radius=1.0)["verts"]:
                n = 1.0 + 0.14 * math.sin(3.2 * v.co.x + i) * math.cos(2.7 * v.co.z + r_idx)
                v.co = Vector((cx + v.co.x * rad * 1.24 * n, CUT_Y + 0.002 + v.co.y * rad * 0.62 * n, cz + v.co.z * rad * 0.90 * n))
    lobules = _new_obj("TMW_Hypodermis_FatLobules", _finalize_mesh("TMW_FatLobules_Mesh", bm_fat, [m_fat]), col, root)

    septa_pts = [[(sa.lerp(-0.236, 0.236, s / 13.0) + 0.012 * math.sin(k * 1.4 + s), CUT_Y - 0.0028 + 0.0025 * math.cos(k + s), sa.lerp(0.002, -0.076, k / 5.0), 1.0) for k in range(6)] for s in range(14)]
    septa = _make_curve_obj("TMW_Hypodermis_Septa", _mat(mats, "collagen_fiber"), 0.0010, col, root, septa_pts, bevel_res=3, res_u=6)
    dermis = _new_obj("TMW_Dermis", _build_flat_slab("TMW_Dermis_Mesh", 56, 20, 12, _hypo_z, _papilla_z, [_mat(mats, "dermis_tissue"), _mat(mats, "dermis_cut_face", "dermis_tissue")], cut_mat_idx=1), col, root)
    epidermis = _new_obj("TMW_Epidermis", _build_flat_slab("TMW_Epidermis_Mesh", 56, 20, 5, _papilla_z, _surface_z, [m_epi, m_sc], cut_mat_idx=0, rim_mat_idx=1, rim_h=0.0020), col, root)
    _add_and_key_skin_shapekeys(dermis, epidermis)
    for obj in (hypo, lobules, septa, dermis, epidermis): sa.keyframe_visibility(obj, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"hypodermis": hypo, "fat_lobules": lobules, "hypodermis_septa": septa, "dermis": dermis, "epidermis": epidermis}


# ── 48 Paper-Thin Organic Peeling Keratin Sheets + 12 Central Ink Smears ─────

def _build_keratin_sheet_mesh(name: str, mat: Any, n_sides: int, radius: float, thickness: float, seed: int) -> Any:
    """Paper-thin (`0.45 mm`) irregular 5-to-7-sided Voronoi keratin sheet with organic curled rim."""
    bm, rng = bmesh.new(), random.Random(seed)
    phase = rng.uniform(0.0, math.tau)
    angs = [math.tau * k / n_sides + rng.uniform(-0.22, 0.22) for k in range(n_sides)]
    rads = [radius * rng.uniform(0.76, 1.18) for _ in range(n_sides)]
    _zw = lambda fr, a: 0.00055 * (fr * fr) * (0.65 + 0.45 * math.sin(2.0 * a + phase)) + 0.00022 * fr * math.cos(3.0 * a - phase)
    cb, ct = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, 0.0, thickness))
    mb, mt, ob, ot = [], [], [], []
    for ang, r in zip(angs, rads):
        ca, sa_a, zm, zo = math.cos(ang), math.sin(ang), _zw(0.56, ang), _zw(1.0, ang)
        mb.append(bm.verts.new((0.56 * r * ca, 0.56 * r * sa_a, zm))); mt.append(bm.verts.new((0.56 * r * ca, 0.56 * r * sa_a, zm + thickness)))
        ob.append(bm.verts.new((r * ca, r * sa_a, zo))); ot.append(bm.verts.new((r * ca, r * sa_a, zo + thickness)))
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        bm.faces.new((cb, mb[kn], mb[k])); bm.faces.new((ct, mt[k], mt[kn]))
        bm.faces.new((mb[k], mb[kn], ob[kn], ob[k])); bm.faces.new((mt[k], ot[k], ot[kn], mt[kn])); bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _build_ink_bead_mesh(name: str, mat: Any, radius: float, seed: int) -> Any:
    """Wet ink: soft-edged tapered smear film (meniscus → 0 at rim) + 3-5 glossy rounded flat-bottomed beads."""
    bm, rng, segs, nr, t_f = bmesh.new(), random.Random(seed), 20, 5, 0.00022
    ph, rings = rng.uniform(0.0, math.tau), []
    c = bm.verts.new((0.0, 0.0, t_f))
    for k in range(1, nr + 1):
        u = k / nr
        rings.append([bm.verts.new((radius * u * (1.0 + 0.16 * math.sin(3.0 * a + ph) + 0.08 * math.cos(5.0 * a - ph)) * math.cos(a),
                                    radius * u * (1.0 + 0.16 * math.sin(3.0 * a + ph) + 0.08 * math.cos(5.0 * a - ph)) * math.sin(a),
                                    t_f * (1.0 - u * u) ** 1.5 + 0.0006 * u * u)) for a in (math.tau * j / segs for j in range(segs))])
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c, rings[0][j], rings[0][jn]))
        for k in range(nr - 1): bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][jn], rings[k][jn]))
    for _ in range(rng.randint(3, 5)):
        br, ang, dist = radius * rng.uniform(0.16, 0.30), rng.uniform(0.0, math.tau), radius * rng.uniform(0.0, 0.55)
        bx, by, ey = dist * math.cos(ang), dist * math.sin(ang), rng.uniform(0.75, 1.0)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)["verts"]:
            v.co = Vector((bx + v.co.x * br, by + v.co.y * br * ey, max(v.co.z, -0.25) * br * 0.55 + 0.6 * t_f))
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _keyframe_surf_ink_fade(epidermis_mat: Any) -> None:
    """Keyframe `SurfInk_Fade` on `mats['epidermis_top']` (`0->1` across 335..495, `CONSTANT` reset at 600)."""
    if epidermis_mat is None or not getattr(epidermis_mat, "use_nodes", False) or epidermis_mat.node_tree is None: return
    nt = epidermis_mat.node_tree
    node = nt.nodes.get("SurfInk_Fade") or next((n for n in nt.nodes if n.label == "SurfInk_Fade"), None)
    if node is None or not node.outputs: return
    sock = node.outputs[0]
    pairs = [(1, 0.0), (335, 0.0), *((fr, sa.smootherstep(335.0, 495.0, float(fr))) for fr in range(355, 496, 20)), (495, 1.0), (600, 1.0), (601, 0.0), (1717, 0.0), (C.TOTAL_FRAMES, 0.0)]
    for fr, val in pairs:
        sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(fr))
    sa.set_fcurve_interp(nt, interp="CONSTANT", frames=(600,))


def _build_shedding_sheets_and_surface_ink(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """48 ultra-thin (`0.45 mm`) organic peeling keratin sheets + 12 central wet surface ink beads/smear films."""
    specs = ((5, 0.017), (6, 0.020), (7, 0.023), (6, 0.019), (5, 0.025), (7, 0.016))
    m_fl, m_ink = _mat(mats, "epidermis_flake", "epidermis_top"), _mat(mats, "tattoo_ink_surface", "tattoo_ink_boulder")
    flake_meshes = [_build_keratin_sheet_mesh(f"TMW_KeratinSheet_M{k}", m_fl, ns, rad, 0.00045, 501 + k) for k, (ns, rad) in enumerate(specs)]
    ink_meshes = [_build_ink_bead_mesh(f"TMW_SurfInkBead_M{k}", m_ink, rad * 0.60, 601 + k) for k, (_ns, rad) in enumerate(specs)]
    x_cols = (-0.226, -0.184, -0.142, -0.100, -0.058, -0.019, 0.019, 0.058, 0.100, 0.142, 0.184, 0.226)
    y_rows, rng = (-0.118, -0.088, -0.056, 0.018), random.Random(3048)
    kfs_base = sorted(set(range(308, 601, 4)) | {1, 208, 300, 310, 430, 451, 560, 600, 1717, C.TOTAL_FRAMES})
    kfs_near = sorted(set(kfs_base) | set(range(12, 206, 4)))

    flakes, surface_ink_shards = [], []
    for iy, yr in enumerate(y_rows):
        for ix, xc in enumerate(x_cols):
            idx, is_central = iy * 12 + ix, (4 <= ix <= 7) and (iy <= 2)
            fx = sa.clamp(xc + rng.uniform(-0.0055, 0.0055), -0.066 if is_central else -0.236, 0.066 if is_central else 0.236)
            fy = sa.clamp(yr + rng.uniform(-0.0065, 0.0065), -0.130 if is_central else -0.124, -0.047 if is_central else 0.098)
            fz = _surface_z(fx, fy) + 0.0022 + rng.uniform(0.0, 0.0003)
            fl = _new_obj(f"TMW_EpidermisFlake_{idx:02d}", flake_meshes[idx % 6], col, root, (fx, fy, fz))
            fl.rotation_mode = "XYZ"
            rz0, t0 = rng.uniform(-0.35, 0.35), sa.clamp(sa.clamp((fx + 0.24) / 0.48, 0.0, 1.0) * 0.42 + rng.uniform(-0.035, 0.035), 0.0, 0.46)
            t1, lift_h, dx, dy = min(0.95, t0 + 0.42), rng.uniform(0.160, 0.280), rng.uniform(0.150, 0.260), rng.uniform(-0.015, 0.032)
            cx, cy, sz = math.radians(rng.uniform(42.0, 85.0)), math.radians(rng.uniform(-82.0, -36.0)), math.radians(rng.uniform(-45.0, 45.0))
            r2_n = (fx - NEEDLE_X) ** 2 + (fy - NEEDLE_Y) ** 2
            near = r2_n < (0.058 ** 2)
            g_dn, g_up = 0.78 * math.exp(-r2_n / (0.032 ** 2)) + 0.22 * math.exp(-r2_n / (0.012 ** 2)), math.exp(-r2_n / (0.028 ** 2))
            for fr in (kfs_near if near else kfs_base):
                sp = C.shed_progress_at(fr)
                p = 0.0 if sp <= 0.0 else max(0.0, sa.smootherstep(t0, t1, sp))
                sc = sa.lerp(1.0, 0.001, sa.smootherstep(0.66, 0.96, p))
                dz_d = (-0.019 * g_dn * C.skin_indent_at(fr)[0] + 0.0045 * g_up * C.skin_indent_at(fr)[1]) if (near and fr <= 208) else 0.0
                fl.location = Vector((fx + dx * (p ** 1.22), fy + dy * p, fz + dz_d + lift_h * (p ** 1.32)))
                fl.rotation_euler, fl.scale = Euler((cx * (p ** 0.85), cy * (p ** 0.90), rz0 + sz * p), "XYZ"), Vector((sc, sc, sc))
                for attr in ("location", "rotation_euler", "scale"): fl.keyframe_insert(attr, frame=fr)
            sa.set_fcurve_interp(fl, interp="CONSTANT", frames=(600,))
            sa.keyframe_visibility(fl, STAGE1_VIS, C.TOTAL_FRAMES)
            flakes.append(fl)
            if is_central:
                sm = _new_obj(f"TMW_SurfaceInkShard_{len(surface_ink_shards):02d}", ink_meshes[idx % 6], col, fl, (0.0, 0.0, 0.00046), shadow=False)
                sa.keyframe_visibility(sm, STAGE1_VIS, C.TOTAL_FRAMES); surface_ink_shards.append(sm)
    _keyframe_surf_ink_fade(_mat(mats, "epidermis_top"))
    return {"epidermis_flakes": flakes, "surface_ink_shards": surface_ink_shards}


# ── Cutaway Micro-Anatomy (V3 Vessel Tree, Crimped Collagen, Hair Follicle, Sweat)

def _build_vessels_and_collagen(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """V3 5-tier dermal microcirculation (`hero_dermal_vessels`) + 14 wavy crimped collagen bundles (5-7 twisted fibres)."""
    rng, splines = random.Random(1313), []
    for b in range(14):
        z0, tilt, ph = sa.lerp(0.022, 0.146, b / 13.0) + rng.uniform(-0.004, 0.004), rng.uniform(-0.05, 0.05), rng.uniform(0.0, math.tau)
        x0, x1 = (-0.250, 0.250) if b % 3 else (rng.uniform(-0.25, -0.05), rng.uniform(0.05, 0.25))
        nf, rb, rf_mm = rng.randint(5, 7), rng.uniform(0.0016, 0.0028), rng.uniform(0.35, 1.10)
        crimp_k, crimp_a, twist = rng.uniform(150.0, 230.0), rng.uniform(0.0026, 0.0042), rng.uniform(55.0, 85.0)
        for fi in range(nf):
            a0, rr = math.tau * fi / nf, rf_mm * rng.uniform(0.85, 1.15)
            pts = []
            for k in range(111):
                x = sa.lerp(x0, x1, k / 110.0)
                zc = z0 + tilt * x + 0.007 * math.sin(9.0 * x + ph) + crimp_a * math.sin(crimp_k * x + 0.6 * math.sin(23.0 * x + b)) + 0.0003 * fi * math.sin(crimp_k * x)
                a = a0 + twist * x
                pts.append((x, -0.1398 + 0.35 * rb * math.cos(a), sa.clamp(zc + rb * math.sin(a), 0.008, 0.156), rr * (0.70 + 0.30 * math.sin(31.0 * x + fi))))
            splines.append(pts)
    collagen = _make_curve_obj("TMW_Collagen_Network", _mat(mats, "collagen_bundle", "collagen_fiber"), 0.001, col, root, splines, bevel_res=2, res_u=2)
    sa.keyframe_visibility(collagen, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"collagen_network": collagen, **hero_dermal_vessels.build_dermal_vessels(col, mats, root, _papilla_z)}


def _build_hair_follicle_and_sweat_gland(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Left-flank sculpted Hair Follicle+Bulb+Slanted Shaft & right-flank Coiled Eccrine Sweat Gland+Duct on cutaway wall."""
    bm, segs, rings = bmesh.new(), 18, []
    prof = ((0.018, 0.0016), (0.021, 0.0052), (0.028, 0.0072), (0.036, 0.0064), (0.046, 0.0044), (0.068, 0.0036),
            (0.105, 0.0032), (0.148, 0.0028), (0.184, 0.0025), (0.199, 0.0021), (0.214, 0.0017), (0.230, 0.0012), (0.245, 0.0005))
    for pz, rad in prof:
        u = (pz - 0.018) / (0.245 - 0.018)
        cx, cy = -0.180 + 0.042 * (u ** 1.15), -0.1415 + 0.0012 * math.sin(math.pi * u)
        rings.append([bm.verts.new((cx + rad * math.cos(math.tau * j / segs), cy + rad * math.sin(math.tau * j / segs), pz)) for j in range(segs)])
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        for j in range(segs): bm.faces.new((rings[i][j], rings[i][(j + 1) % segs], rings[i + 1][(j + 1) % segs], rings[i + 1][j]))
    bm.faces.new(rings[-1])
    hair = _new_obj("TMW_Hair_Follicle", _finalize_mesh("TMW_HairFollicle_Mesh", bm, [_mat(mats, "hair_follicle", "tattoo_ink_surface")]), col, root)

    gland_pts = [
        (0.182 + (0.0095 + 0.0038 * math.cos(u * 1.4 * math.tau)) * math.cos(u * 3.6 * math.tau),
         -0.1416 + 0.0020 * math.sin(u * 3.6 * math.tau), sa.lerp(0.029, 0.056, u) + 0.0038 * math.sin(u * 1.4 * math.tau), 1.0)
        for u in (k / 35.0 for k in range(36))
    ] + [
        (0.182 + sr * math.cos(u * 4.5 * math.tau), -0.1416 + 0.45 * sr * math.sin(u * 4.5 * math.tau), sa.lerp(0.060, 0.197, u), sa.lerp(0.88, 0.56, u))
        for u in (k / 23.0 for k in range(1, 24)) for sr in (sa.lerp(0.0042, 0.0016, sa.smoothstep(0.0, 0.35, u)),)
    ]
    sweat = _make_curve_obj("TMW_Sweat_Gland", _mat(mats, "sweat_gland", "collagen_fiber"), 0.0021, col, root, [gland_pts], bevel_res=5, res_u=10, shadow=True)
    for obj in (hair, sweat): sa.keyframe_visibility(obj, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"hair_follicle": hair, "sweat_gland": sweat}


def build_skin_cutaway(col: Any, mats: dict[str, Any], stage1_root: Any) -> dict[str, Any]:
    """Build photoreal V2 4-layer anatomical skin cutaway, elastic dimple, 48 thin flakes & micro-anatomy."""
    out = {
        **_build_4layer_slabs_and_fat(col, mats, stage1_root),
        **_build_shedding_sheets_and_surface_ink(col, mats, stage1_root),
        **_build_vessels_and_collagen(col, mats, stage1_root),
        **_build_hair_follicle_and_sweat_gland(col, mats, stage1_root),
    }
    bpy.context.view_layer.update()
    return out
