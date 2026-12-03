"""
hero_skin_needle.py — Stage 1 Hero 3-Layer Biological Skin Cross-Section, Animated Epidermal
Shedding, Real Printables Tattoo Cartridge Grip + 7-Needle Cluster & Dermal Ink Bloom.
Episode: `tattoo-macrophage-war` (Blender 5.3.0 Cycles AgX Standard, <= 325 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

STAGE1_VIS: list[tuple[int, int]] = [(1, 600), (1717, C.TOTAL_FRAMES)]
NEEDLE_VIS: list[tuple[int, int]] = [(1, 300), (1717, C.TOTAL_FRAMES)]
NEEDLE_Y, INK_CENTER = -0.020, (0.0, -0.025, float(C.DERMAL_INK_Z))


def _new_obj(name: str, data: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, data)
    obj.location, obj.visible_shadow, obj.parent = Vector(loc), shadow, parent
    col.objects.link(obj)
    return obj


def _finalize_mesh(name: str, bm: Any, mat_list: list[Any], smooth: bool = True, flat_cut_y: bool = False) -> Any:
    """Append ALL materials BEFORE `bm.to_mesh()` (Blender 5.3 rule) & compute normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = smooth and not (flat_cut_y and poly.normal.y < -0.96)
    mesh.update()
    return mesh


def _assign_mat_no_clear(obj: Any, mat: Any) -> None:
    if mat is None or obj.type != "MESH" or obj.data is None:
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _hypo_z(x: float, y: float) -> float: return 0.0052 * math.sin(26.0 * x + 1.1) * math.cos(22.0 * y) + 0.0022 * math.cos(52.0 * x - 28.0 * y)
def _papilla_z(x: float, y: float) -> float: return 0.165 + 0.0066 * math.sin(44.0 * x + 0.65 * math.sin(24.0 * y)) * math.cos(34.0 * y) + 0.0026 * math.sin(82.0 * x - 50.0 * y)
def _surface_z(x: float, y: float) -> float: return 0.198 + 0.0014 * math.sin(34.0 * x) * math.cos(28.0 * y) - 0.0052 * math.exp(-(x * x + (y - NEEDLE_Y) ** 2) / (0.0115 ** 2))
def _epi_front_y(x: float) -> float: return -C.SKIN_Y_HALF + 0.065 * math.exp(-((x / 0.088) ** 2))
def _dermis_front_y(x: float, w: float) -> float: return sa.lerp(-C.SKIN_Y_HALF, _epi_front_y(x), sa.smootherstep(0.0, 1.0, w)) + 0.118 * math.exp(-((x / 0.076) ** 2)) * sa.smoothstep(0.0, 0.24, w) * sa.smoothstep(1.0, 0.86, w)


def _build_layer_slab(
    name: str, nx: int, ny: int, nz: int, z_bot_fn: Callable[[float, float], float],
    z_top_fn: Callable[[float, float], float], front_y_fn: Callable[[float, float], float],
    mat_list: list[Any], cut_mat_idx: int = 0,
) -> Any:
    """Watertight sculpted 3D anatomical slab between heightfields with custom front cutaway contour."""
    bm, vmap = bmesh.new(), {}
    for ix in range(nx + 1):
        x = sa.lerp(-C.SKIN_X_HALF, C.SKIN_X_HALF, ix / nx)
        for iy in range(ny + 1):
            for iz in range(nz + 1):
                if ix in (0, nx) or iy in (0, ny) or iz in (0, nz):
                    w = iz / nz
                    y = sa.lerp(front_y_fn(x, w), C.SKIN_Y_HALF, iy / ny)
                    vmap[(ix, iy, iz)] = bm.verts.new((x, y, sa.lerp(z_bot_fn(x, y), z_top_fn(x, y), w)))

    def _q(a: tuple[int, int, int], b: tuple[int, int, int], c: tuple[int, int, int], d: tuple[int, int, int], mi: int = 0) -> None:
        bm.faces.new((vmap[a], vmap[b], vmap[c], vmap[d])).material_index = mi

    for ix in range(nx):
        for iy in range(ny):
            _q((ix, iy, 0), (ix, iy + 1, 0), (ix + 1, iy + 1, 0), (ix + 1, iy, 0))
            _q((ix, iy, nz), (ix + 1, iy, nz), (ix + 1, iy + 1, nz), (ix, iy + 1, nz))
        for iz in range(nz):
            _q((ix, 0, iz), (ix + 1, 0, iz), (ix + 1, 0, iz + 1), (ix, 0, iz + 1), cut_mat_idx)
            _q((ix, ny, iz), (ix, ny, iz + 1), (ix + 1, ny, iz + 1), (ix + 1, ny, iz))
    for iy in range(ny):
        for iz in range(nz):
            _q((0, iy, iz), (0, iy, iz + 1), (0, iy + 1, iz + 1), (0, iy + 1, iz))
            _q((nx, iy, iz), (nx, iy + 1, iz), (nx, iy + 1, iz + 1), (nx, iy, iz + 1))
    return _finalize_mesh(name, bm, mat_list, smooth=True, flat_cut_y=(cut_mat_idx > 0))


def _build_skin_layers_and_collagen(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Hypodermis (+28 fat lobules), Dermis (+22 3D woven collagen splines) & Living Epidermis."""
    hypo = _new_obj("TMW_Hypodermis", _build_layer_slab("TMW_Hypodermis_Mesh", 28, 10, 6, lambda _x, _y: float(C.HYPODERMIS_Z[0]), _hypo_z, lambda _x, _w: -C.SKIN_Y_HALF, [mats["hypodermis_fat"]]), col, root)
    bm_fat, rng = bmesh.new(), random.Random(2018)
    for row in range(2):
        for i in range(14):
            cx, cz, rad = sa.lerp(-0.236, 0.236, (i + 0.5 * row) / 13.5) + rng.uniform(-0.005, 0.005), (-0.024 if row == 0 else -0.056) + rng.uniform(-0.006, 0.006), rng.uniform(0.0115, 0.0185)
            for v in bmesh.ops.create_icosphere(bm_fat, subdivisions=2, radius=1.0)["verts"]:
                n = 1.0 + 0.14 * math.sin(3.2 * v.co.x + i) * math.cos(2.7 * v.co.z + row)
                v.co = Vector((cx + v.co.x * rad * 1.15 * n, -C.SKIN_Y_HALF + 0.002 + v.co.y * rad * 0.72 * n, cz + v.co.z * rad * 0.92 * n))
    lobules = _new_obj("TMW_Hypodermis_FatLobules", _finalize_mesh("TMW_FatLobules_Mesh", bm_fat, [mats["hypodermis_fat"]]), col, root)
    dermis = _new_obj("TMW_Dermis", _build_layer_slab("TMW_Dermis_Mesh", 44, 14, 16, _hypo_z, _papilla_z, _dermis_front_y, [mats["dermis_tissue"], mats["dermis_cut_face"]], cut_mat_idx=1), col, root)
    epidermis = _new_obj("TMW_Epidermis", _build_layer_slab("TMW_Epidermis_Mesh", 44, 18, 5, _papilla_z, _surface_z, lambda x, _w: _epi_front_y(x), [mats["epidermis_top"]]), col, root)

    cdata = bpy.data.curves.new("TMW_CollagenNetwork_Curve", "CURVE")
    cdata.dimensions, cdata.bevel_depth, cdata.bevel_resolution, cdata.resolution_u = "3D", 0.0022, 4, 8
    cdata.materials.append(mats["collagen_fiber"])
    for idx in range(22):
        spl = cdata.splines.new("NURBS")
        spl.points.add(10)
        is_diag, side = idx >= 14, (-1.0 if idx % 2 == 0 else 1.0)
        z_base, y_off = sa.lerp(0.014, 0.148, (idx % 14) / 13.0), sa.lerp(0.004, 0.022, (idx * 7 % 11) / 10.0)
        for k in range(11):
            t = k / 10.0
            px = sa.lerp(-0.252, 0.252, t) if not is_diag else (side * sa.lerp(0.032, 0.248, t) if idx < 20 else sa.lerp(-0.12, 0.12, t))
            pz = sa.clamp(z_base + 0.008 * math.sin(18.0 * px + idx * 0.9), 0.010, 0.155) if not is_diag else sa.clamp(sa.lerp(0.016, 0.150, t if idx % 3 else 1.0 - t), 0.010, 0.156)
            spl.points[k].co = (px, _dermis_front_y(px, sa.clamp(pz / 0.165, 0.05, 0.95)) + y_off + 0.004 * math.cos(14.0 * px + idx), pz, 1.0)
        spl.use_endpoint_u = True
    collagen = _new_obj("TMW_Collagen_Network", cdata, col, root, shadow=False)
    for obj in (hypo, lobules, dermis, epidermis, collagen):
        sa.keyframe_visibility(obj, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"hypodermis": hypo, "fat_lobules": lobules, "dermis": dermis, "epidermis": epidermis, "collagen_network": collagen}


def _build_hex_mesh(name: str, mat: Any, radius: float, thickness: float, bevel_w: float, seed: int) -> Any:
    bm, rng, bot, top = bmesh.new(), random.Random(seed), [], []
    for k in range(6):
        ang, r = math.radians(60.0 * k + 30.0), radius * rng.uniform(0.90, 1.06)
        bot.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), 0.0)))
        top.append(bm.verts.new((r * 0.96 * math.cos(ang), r * 0.96 * math.sin(ang), thickness)))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for k in range(6):
        bm.faces.new((bot[k], bot[(k + 1) % 6], top[(k + 1) % 6], top[k]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _build_shedding_flakes_and_surface_ink(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """36 beveled hexagonal keratin flakes + adhered Surface Ink Smudge on exact 8 central flakes."""
    flake_meshes = [_build_hex_mesh(f"TMW_Flake_Mesh_{k}", mats["epidermis_flake"], 0.0245, 0.0024, 0.0006, 101 + k) for k in range(4)]
    ink_meshes = [_build_hex_mesh(f"TMW_SurfInk_Mesh_{k}", mats["tattoo_ink_surface"], 0.0205, 0.0015, 0.0004, 211 + k) for k in range(4)]
    coords = []
    for iy, yf in enumerate((0.0, 0.28, 0.56, 1.0)):
        for ix in range(9):
            fx = sa.clamp(sa.lerp(-0.214, 0.214, ix / 8.0) + (0.010 if iy % 2 else -0.010), -0.220, 0.220)
            fy = sa.lerp(max(-0.114, _epi_front_y(fx) + 0.016), 0.076, yf)
            coords.append((fx, fy, _surface_z(fx, fy) + 0.0020))

    cands = sorted(
        (i for i, (fx, fy, _) in enumerate(coords) if -0.080 <= fx <= 0.080 and -0.080 <= fy <= 0.020),
        key=lambda i: coords[i][0] ** 2 + (coords[i][1] - NEEDLE_Y) ** 2,
    )
    ink_indices, rng = set(cands[:8]), random.Random(3030)
    kfs = sorted(set(range(308, 601, 4)) | {1, 300, 310, 430, 560, 600, 1717, C.TOTAL_FRAMES})
    flakes, surface_ink_shards = [], []
    for idx, (fx, fy, fz) in enumerate(coords):
        fl = _new_obj(f"TMW_EpidermisFlake_{idx:02d}", flake_meshes[idx % 4], col, root, (fx, fy, fz))
        fl.rotation_mode = "XYZ"
        rz0, u_x, jit = rng.uniform(-0.25, 0.25), sa.clamp((fx + 0.22) / 0.44, 0.0, 1.0), rng.uniform(-0.045, 0.045)
        lift_h, dx, dy = rng.uniform(0.160, 0.280), rng.uniform(0.140, 0.240), rng.uniform(-0.016, 0.036)
        cx, cy, sz = math.radians(rng.uniform(28.0, 64.0)), math.radians(rng.uniform(-54.0, -20.0)), math.radians(rng.uniform(-35.0, 35.0))
        for fr in kfs:
            sp = C.shed_progress_at(fr)
            p = 0.0 if sp <= 0.0 else max(0.0, sa.smootherstep(max(0.0, u_x * 0.48 + jit), min(1.0, u_x * 0.48 + 0.42 + jit), sp))
            sc = sa.lerp(1.0, 0.001, sa.smootherstep(0.76, 1.0, p))
            fl.location = Vector((fx + dx * (p ** 1.25), fy + dy * p, fz + lift_h * (p ** 1.35)))
            fl.rotation_euler, fl.scale = Euler((cx * p, cy * p, rz0 + sz * p), "XYZ"), Vector((sc, sc, sc))
            for attr in ("location", "rotation_euler", "scale"):
                fl.keyframe_insert(attr, frame=fr)
        sa.set_fcurve_interp(fl, interp="CONSTANT", frames=(600,))
        sa.keyframe_visibility(fl, STAGE1_VIS, C.TOTAL_FRAMES)
        flakes.append(fl)
        if idx in ink_indices:
            sm = _new_obj(f"TMW_SurfaceInkShard_{len(surface_ink_shards):02d}", ink_meshes[idx % 4], col, fl, (0.0, 0.0, 0.0017))
            sa.keyframe_visibility(sm, STAGE1_VIS, C.TOTAL_FRAMES)
            surface_ink_shards.append(sm)
    return {"epidermis_flakes": flakes, "surface_ink_shards": surface_ink_shards}


def _build_lathe_z(name: str, profile: list[tuple[float, float]], mat: Any, segs: int = 28) -> Any:
    bm, angs = bmesh.new(), [math.tau * j / segs for j in range(segs)]
    rings = [[bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for t in angs] for z, r in profile]
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        for j in range(segs):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % segs], rings[i + 1][(j + 1) % segs], rings[i + 1][j]))
    bm.faces.new(rings[-1])
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _get_cartridge_tip_mat(mats: dict[str, Any]) -> Any:
    if "cartridge_tip" in mats:
        return mats["cartridge_tip"]
    mat = bpy.data.materials.new("TMW_CartridgeTip_Polycarb")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, mix, lp, tr, bsdf = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled"))
    bsdf.inputs["Base Color"].default_value = (0.74, 0.87, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value, bsdf.inputs["Transmission Weight"].default_value = 0.14, 1.49, 0.80
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_tattoo_needle_and_grip(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Real Printables `488968` tattoo grip + translucent cartridge nozzle + 7-needle cluster."""
    rig = _new_obj("TMW_Needle_Rig", None, col, root, (C.NEEDLE_X, NEEDLE_Y, C.needle_z_at(1)), shadow=False)
    rig.rotation_mode, rig.rotation_euler = "XYZ", Euler((0.0, math.radians(8.0), 0.0), "XYZ")

    bm_n, angs = bmesh.new(), [math.tau * j / 10 for j in range(10)]
    for ox, oy in [(0.0, 0.0)] + [(0.0012 * math.cos(math.tau * k / 6.0), 0.0012 * math.sin(math.tau * k / 6.0)) for k in range(6)]:
        tip = bm_n.verts.new((ox, oy, 0.0))
        r1 = [bm_n.verts.new((ox + 0.00046 * math.cos(t), oy + 0.00046 * math.sin(t), 0.011)) for t in angs]
        r2 = [bm_n.verts.new((ox + 0.00048 * math.cos(t), oy + 0.00048 * math.sin(t), 0.068)) for t in angs]
        for j in range(10):
            jn = (j + 1) % 10
            bm_n.faces.new((tip, r1[jn], r1[j]))
            bm_n.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
        bm_n.faces.new(r2)
    needles = _new_obj("TMW_Needle_Cluster_7", _finalize_mesh("TMW_Needle7_Mesh", bm_n, [mats["needle_steel"]]), col, rig)
    nozzle = _new_obj("TMW_Cartridge_Nozzle", _build_lathe_z("TMW_CartridgeNozzle_Mesh", [(0.025, 0.0028), (0.028, 0.0036), (0.044, 0.0068), (0.062, 0.0124), (0.068, 0.0148), (0.073, 0.0142)], _get_cartridge_tip_mat(mats)), col, rig)

    grip_root, grip_children = None, []
    try:
        grip_root = cc0_assets.load_printables_model(C.ASSET_IDS["printables_tattoo_grip"], root_name="TMW_Printables_Grip", collection=col, target_max_dim_m=0.130, ground_z0=True)
        bpy.context.view_layer.update()
        meshes = [o for o in grip_root.children_recursive if o.type == "MESH"]
        if meshes:
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dx, dy, dz = (max(getattr(p, a) for p in pts) - min(getattr(p, a) for p in pts) for a in ("x", "y", "z"))
            if dx > dz and dx >= dy:
                grip_root.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
            elif dy > dz and dy > dx:
                grip_root.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
            bpy.context.view_layer.update()
            min_z = min((m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box)
            grip_root.parent, grip_root.location = rig, Vector((0.0, 0.0, 0.068 - min_z))
            for m in meshes:
                _assign_mat_no_clear(m, mats["tattoo_grip_metal"])
                for p in m.data.polygons:
                    p.use_smooth = True
                m.data.update()
            grip_children = meshes
    except Exception:
        grip_root = None

    if grip_root is None or not grip_children:
        prof = [(0.068, 0.0145), (0.075, 0.0175), (0.088, 0.0192), (0.098, 0.0170), (0.112, 0.0202), (0.126, 0.0180), (0.145, 0.0204), (0.168, 0.0196), (0.194, 0.0168), (0.198, 0.0140)]
        grip_root = _new_obj("TMW_TattooGrip_Fallback", _build_lathe_z("TMW_TattooGrip_Mesh", prof, mats["tattoo_grip_metal"], 36), col, rig)
        grip_children = [grip_root]

    kfs = sorted(set(range(1, 241, 2)) | set(range(240, 301, 6)) | set(range(1717, C.TOTAL_FRAMES + 1, 4)) | {1, 52, 78, 90, 192, 238, 300, 1717, C.TOTAL_FRAMES})
    for fr in kfs:
        rig.location = Vector((C.NEEDLE_X, NEEDLE_Y, C.needle_z_at(fr)))
        rig.keyframe_insert("location", frame=fr)
    sa.set_fcurve_interp(rig, interp="CONSTANT", frames=(300,))
    for obj in [rig, needles, nozzle, grip_root, *grip_children]:
        sa.keyframe_visibility(obj, NEEDLE_VIS, C.TOTAL_FRAMES)
    return {"needle_rig": rig, "needle_cluster": needles, "cartridge_nozzle": nozzle, "tattoo_grip": grip_root}


def _build_dermal_ink_deposit(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """14 craggy obsidian-indigo ink globules blooming inside dermis + fine needle-track trail."""
    rng, globules = random.Random(4889), []
    kfs = sorted(set(range(44, 169, 4)) | {1, 44, 52, 90, 165, 300, 600, 1717, C.TOTAL_FRAMES})
    for i in range(14):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        rad = rng.uniform(0.011, 0.016) if i < 4 else rng.uniform(0.0062, 0.0115)
        for v in bm.verts:
            v.co = v.co * (rad * (1.0 + 0.20 * math.sin(3.6 * v.co.x + i * 1.3) * math.cos(3.1 * v.co.y - i) + 0.12 * math.cos(5.2 * v.co.z + i * 0.7)))
        ang, dist = math.tau * i / 14.0 + rng.uniform(-0.2, 0.2), (rng.uniform(0.003, 0.014) if i < 4 else rng.uniform(0.014, 0.036))
        pos = (INK_CENTER[0] + dist * math.cos(ang), INK_CENTER[1] + rng.uniform(-0.012, 0.010), INK_CENTER[2] + 0.65 * dist * math.sin(ang))
        glob = _new_obj(f"TMW_DermalInkGlobule_{i:02d}", _finalize_mesh(f"TMW_InkGlob_Mesh_{i:02d}", bm, [mats["tattoo_ink_boulder"]]), col, root, pos)
        f0, f1 = 45.0 + 3.8 * i, min(165.0, 96.0 + 5.0 * i)
        for fr in kfs:
            sc = 0.01 if (fr < 45 or fr >= 1717) else sa.lerp(0.01, 1.0, sa.smootherstep(f0, f1, float(fr)))
            glob.scale = Vector((sc, sc, sc))
            glob.keyframe_insert("scale", frame=fr)
        sa.set_fcurve_interp(glob, interp="CONSTANT", frames=(600,))
        sa.keyframe_visibility(glob, STAGE1_VIS, C.TOTAL_FRAMES)
        globules.append(glob)

    tr_prof = [(0.095, 0.0024), (0.120, 0.0018), (0.150, 0.0015), (0.175, 0.0012), (0.194, 0.0009)]
    trail = _new_obj("TMW_NeedleInkTrail", _build_lathe_z("TMW_NeedleTrail_Mesh", tr_prof, mats["tattoo_ink_boulder"], 14), col, root, (C.NEEDLE_X, NEEDLE_Y, 0.0), shadow=False)
    for fr in (1, 51, 52, 74, 110, 300, 600, 1717, C.TOTAL_FRAMES):
        sc = 0.01 if (fr < 52 or fr >= 1717) else sa.lerp(0.01, 1.0, sa.smootherstep(52.0, 110.0, float(fr)))
        trail.scale = Vector((sc, sc, 1.0))
        trail.keyframe_insert("scale", frame=fr)
    sa.set_fcurve_interp(trail, interp="CONSTANT", frames=(600,))
    sa.keyframe_visibility(trail, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"dermal_ink_globules": globules, "needle_ink_trail": trail}


def build_hero_skin_and_needle(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Stage 1 (`X = 0.0`) hero skin layers, shedding flakes, Printables grip + 7-needle & dermal ink."""
    stage1_root = local_roots.get("stage1_root")
    if stage1_root is None:
        stage1_root = _new_obj("Root_Stage1", None, col, loc=tuple(C.STAGE1_ORIGIN), shadow=False)
        stage1_root.hide_render = stage1_root.hide_viewport = True
        local_roots["stage1_root"] = stage1_root
    out = {
        **_build_skin_layers_and_collagen(col, mats, stage1_root),
        **_build_shedding_flakes_and_surface_ink(col, mats, stage1_root),
        **_build_tattoo_needle_and_grip(col, mats, stage1_root),
        **_build_dermal_ink_deposit(col, mats, stage1_root),
    }
    bpy.context.view_layer.update()
    return out
