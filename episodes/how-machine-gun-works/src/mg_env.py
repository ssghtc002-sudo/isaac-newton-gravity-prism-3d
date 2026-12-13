"""mg_env.py — Mode C Arid Desert Firing Lane: Rolling Mesas, Sculpted Burlap Sandbags & Grounded Ammo Cans (<= 330 lines).

Upgrades:
- PURGED sharp pyramid mountain cone (`1 - abs(sin)`) -> broad, natural flat-topped arid desert mesas & rolling berms.
- Non-uniform `160×160` high-near-field desert terrain grid (`~7 cm` near tripod -> ZERO diagonal ground seams!).
- Cohesive tactical parapet of individually sculpted, irregularly slumped woven burlap sandbags (`hessian_230`).
- Real Poly Haven `ammo_can_762mm.glb` & `desert_boulder.glb` grounded naturally beside tripod leg & parapet.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT = _EP_SRC.parent
_ASSETS_DIR = _EP_ROOT / "assets"
_REPO_SRC = _EP_ROOT.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import mg_contract as C  # noqa: E402
from mg_mat_vfx import set_dark_tints  # noqa: E402


# ── Arid Mojave Desert Heightfield (Broad Rolling Mesas — ZERO Pyramid Cones!) ─

def terrain_z(x: float, y: float) -> float:
    """Seamless arid Mojave firing-lane heightfield: level tripod pad blending into broad flat-topped mesas."""
    r = math.hypot(x, y)
    pad_blend = C.smoothstep(2.0, 8.2, r)

    # Gentle organic desert gravel undulation
    micro = (
        0.10 * math.sin(x * 0.22 + y * 0.15) * math.cos(y * 0.19 - x * 0.11)
        + 0.045 * math.sin(x * 0.56 - y * 0.48)
    )
    # Lower midground berm so stratified Mojave mesas stand cleanly above firing lane
    berm_y = C.smoothstep(6.0, 18.0, y) * (1.0 - 0.55 * C.smoothstep(26.0, 38.0, y))
    berm = berm_y * (0.55 + 0.22 * math.sin(x * 0.08 + 0.9) + 0.12 * math.cos(x * 0.19 - 0.5))

    # Wide multi-layered rugged desert ridges spanning full horizon (4-7 m at y=38..62 m; ZERO solitary clay loaf!)
    r1_y = C.smoothstep(34.0, 44.0, y) * (1.0 - 0.45 * C.smoothstep(52.0, 62.0, y))
    r2_y = C.smoothstep(44.0, 56.0, y)
    r1_h = 2.6 + 1.15 * math.sin(x * 0.055 + 0.7) + 0.75 * math.cos(x * 0.12 - y * 0.04) + 0.42 * (1.0 - abs(math.sin(x * 0.24 + y * 0.13)))
    r2_h = 4.3 + 1.30 * math.sin(x * 0.038 - 1.2) + 0.85 * math.cos(x * 0.095 + 0.6) + 0.50 * (1.0 - abs(math.sin(x * 0.19 - y * 0.11)))
    crag = 0.30 * math.sin(x * 0.44 + y * 0.34) * math.cos(x * 0.31 - y * 0.26)
    mesas = max(r1_y * r1_h, r2_y * r2_h) + 0.5 * (r1_y + r2_y) * crag

    cam_damp = 0.16 if y < 0.0 else 1.0
    if -4.0 < y < 2.0:
        cam_damp = C.lerp(0.16, 1.0, C.smoothstep(-4.0, 2.0, y))
    return C.DECK_Z + pad_blend * cam_damp * (micro + berm + mesas)


def _build_desert_terrain(col: Any, mats: dict[str, Any]) -> Any:
    """Non-uniform `180x180` Mojave terrain with denser mid-far crag ridge sampling & ~8cm tripod pad."""
    mesh = bpy.data.meshes.new("Env_Desert_Range_Terrain")
    if "desert_ground" in mats:
        mesh.materials.append(mats["desert_ground"])
    bm = bmesh.new()
    n = 180
    coords = [64.0 * (0.24 * s + 0.76 * (s * s * s)) for s in (-1.0 + 2.0 * i / n for i in range(n + 1))]
    grid = [[bm.verts.new((cx, cy, terrain_z(cx, cy))) for cx in coords] for cy in coords]
    for iy in range(n):
        for ix in range(n):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new("Env_Desert_Range_Terrain", mesh)
    col.objects.link(obj)
    return obj


def _make_slumped_sandbag_mesh(name: str, length: float, width: float, height: float, seed: float, mat: Any) -> Any:
    """Sculpt realistic slumped military burlap sandbag (nx=24, nt=18, deep slump folds & pinched stitched ends)."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    nx, nt = 24, 18
    rings: list[list[Any]] = []
    for ix in range(nx + 1):
        u = (ix / float(nx)) * 2.0 - 1.0
        end_pinch = max(0.04, 1.0 - (u ** 4) * 0.94)
        sag = -0.14 * height * (1.0 - u * u) * (0.65 + 0.35 * math.sin(seed * 2.3 + u * 2.5))
        seam_ear = 0.020 * (u ** 6)
        row = []
        for it in range(nt):
            a = math.tau * (it / float(nt))
            ca, sa = math.cos(a), math.sin(a)
            y_v = 0.5 * width * ca * (0.62 + 0.38 * end_pinch) + seam_ear * ca
            z_raw = 0.5 * height * sa * end_pinch
            z_v = z_raw * (0.50 if sa < 0.0 else 1.12) + 0.5 * height * 0.54 + sag
            wrinkle = (0.016 * math.sin(u * 10.5 + a * 3.0 + seed) * math.cos(u * 5.2 - seed)
                       + 0.009 * math.sin(u * 18.0 - a * 5.0 + seed * 1.7) * (0.35 + 0.65 * abs(u)))
            x_v = 0.5 * length * u + 0.016 * (u ** 3) * (ca * ca)
            row.append(bm.verts.new((x_v, y_v + wrinkle * ca, max(0.0, z_v + wrinkle * sa))))
        rings.append(row)
    for ix in range(nx):
        for it in range(nt):
            itn = (it + 1) % nt
            bm.faces.new((rings[ix][it], rings[ix + 1][it], rings[ix + 1][itn], rings[ix][itn]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return mesh


def _build_tactical_sandbag_parapet(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[tuple[str, tuple[float, float, float], float]]]:
    """Build cohesive 3-course staggered tactical sandbag parapet curving cleanly behind the MG-240 tripod."""
    burlap_mat = mats.get("burlap")
    variants = [
        _make_slumped_sandbag_mesh(f"Mesh_Sandbag_Var{vi}", 0.56 + 0.03 * (vi % 3), 0.30 + 0.02 * ((vi + 1) % 2),
                                   0.155 + 0.012 * (vi % 2), seed=1.3 + vi * 2.1, mat=burlap_mat)
        for vi in range(5)
    ]
    bags, spheres = [], []
    courses = ((0, 0.00, 10, -2.20, 2.95, 2.15), (1, 0.132, 9, -1.92, 2.65, 2.18), (2, 0.258, 7, -1.38, 2.15, 2.22))
    idx = 0
    for c_i, dz, count, x_lo, x_hi, y_base in courses:
        for bi in range(count):
            u = bi / float(max(1, count - 1))
            bx = C.lerp(x_lo, x_hi, u) + 0.03 * math.sin(idx * 2.7)
            by = y_base - 0.14 * ((u - 0.5) * 2.0) ** 2 + 0.04 * math.cos(idx * 1.9)
            bz = terrain_z(bx, by) + dz - 0.012
            yaw = -math.atan2(-0.56 * (u - 0.5), x_hi - x_lo) + 0.09 * math.sin(idx * 3.1)
            nm = f"Env_Sandbag_C{c_i}_{bi:02d}"
            obj = bpy.data.objects.new(nm, variants[idx % len(variants)])
            obj.location, obj.rotation_euler = (bx, by, bz), (0.045 * math.sin(idx * 1.7), 0.035 * math.cos(idx * 2.3), yaw)
            obj.scale = (0.96 + 0.09 * math.sin(idx * 1.4), 0.95 + 0.08 * math.cos(idx * 2.1), 0.94 + 0.09 * math.sin(idx * 2.9))
            col.objects.link(obj); bags.append(obj); spheres.append((nm, (bx, by, bz + 0.08), 0.30))
            idx += 1
    return bags, spheres


def _create_sun(
    col: Any, name: str, rot_deg: tuple[float, float, float],
    energy: float, angle_deg: float = 0.8, color: tuple[float, float, float] = (1.0, 0.94, 0.84),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float,
    spread_deg: float = 112.0, specular_factor: float = 0.42,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(specular_factor)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _setup_world_and_lights(col: Any) -> tuple[Any, dict[str, Any]]:
    """Mode C Arid Desert Firing Lane: 4K `kloppenheim_06_puresky` HDRI + 0.8 deg sun + controlled contrast fill."""
    world = None
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=1.15, rot_z_deg=38.0)
            break
        except Exception as exc:  # noqa: BLE001
            print(f"[mg_env] HDRI {res} fallback: {exc}", flush=True)
    lights = {
        "sun": _create_sun(col, "Light_Desert_Sun", (46.0, -24.0, -28.0), 5.8, 0.8, (1.0, 0.94, 0.84)),
        "bounce": _create_area_light(col, "Light_Desert_Bounce", (0.14, -1.35, -0.42), (0.12, 0.0, -0.02), 14.0, (1.0, 0.85, 0.66), 2.6, 122.0, 0.35),
        "rim": _create_area_light(col, "Light_Desert_SkyRim", (0.24, 1.85, 1.55), (0.12, 0.0, 0.0), 42.0, (0.72, 0.88, 1.0), 2.4, 108.0, 0.55),
        "cutaway_fill": _create_area_light(col, "Light_Cutaway_Fill", (0.12, -1.65, 0.42), (0.06, 0.0, -0.01), 3.0, (1.0, 0.96, 0.90), 1.8, 118.0, 0.30),
    }
    return world, lights


def _iter_hierarchy_meshes(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop()
        if cur.type == "MESH": out.append(cur)
        stack.extend(cur.children)
    return out


def _patch_imported_dark_tints(root: Any, spec_tint: tuple[float, float, float, float], sheen_tint: tuple[float, float, float, float]) -> None:
    seen: set[int] = set()
    for obj in _iter_hierarchy_meshes(root):
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or id(mat) in seen or not mat.use_nodes or mat.node_tree is None:
                continue
            seen.add(id(mat))
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    set_dark_tints(node, spec_tint=spec_tint, sheen_tint=sheen_tint, sheen_weight=0.0)


def _clone_asset_root(src_root: Any, new_name: str, col: Any) -> Any:
    new_root = src_root.copy(); new_root.name = new_name; col.objects.link(new_root)
    def _copy_children(orig_parent: Any, dup_parent: Any) -> None:
        for ch in orig_parent.children:
            dup = ch.copy(); dup.name, dup.parent = f"{new_name}_{ch.name}", dup_parent
            col.objects.link(dup); _copy_children(ch, dup)
    _copy_children(src_root, new_root)
    return new_root


def _place_root(root: Any, loc: tuple[float, float, float], yaw_deg: float, extra_scale: float = 1.0) -> None:
    root.location, root.rotation_euler = loc, (0.0, 0.0, math.radians(yaw_deg))
    if abs(extra_scale - 1.0) > 1e-4:
        root.scale = (root.scale.x * extra_scale, root.scale.y * extra_scale, root.scale.z * extra_scale)


def _open_ammo_can_top(root: Any, mat_dark: Any, col: Any) -> None:
    """Slice closed lid & handle off Env_AmmoCan_FeedSupply and add dark recessed interior cavity for belt feed."""
    bpy.context.view_layer.update()
    cut_z = C.DECK_Z + 0.168  # World Z = -0.392 (cleanly opens top lid below rim)
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for m_obj in list(_iter_hierarchy_meshes(root)):
        if "handle" in m_obj.name.lower():
            bpy.data.objects.remove(m_obj, do_unlink=True)
            continue
        if "ammo_box" in m_obj.name.lower() and "latch" not in m_obj.name.lower():
            m_obj.data = m_obj.data.copy()
            mw, inv = m_obj.matrix_world.copy(), m_obj.matrix_world.inverted()
            bm = bmesh.new(); bm.from_mesh(m_obj.data)
            bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                                   plane_co=(0.0, 0.0, cut_z), plane_no=(0.0, 0.0, 1.0), clear_outer=True)
            for bv in bm.verts:
                xs.append(bv.co.x); ys.append(bv.co.y); zs.append(bv.co.z)
            bmesh.ops.transform(bm, matrix=inv, verts=bm.verts)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(m_obj.data); bm.free()
            sol = m_obj.modifiers.new("RimThick", "SOLIDIFY")
            sol.thickness, sol.offset = 0.0032, -1.0
    if not xs:
        return
    # Dark recessed interior liner strictly inset 12mm inside bisected world-space box walls (ZERO wall protrusion!)
    x0, x1 = min(xs) + 0.012, max(xs) - 0.012
    y0, y1 = min(ys) + 0.012, max(ys) - 0.012
    z0, z1 = min(zs) + 0.015, cut_z - 0.008
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return
    mesh = bpy.data.meshes.new("Env_AmmoCan_FeedInterior")
    mesh.materials.append(mat_dark)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for f_idx in ((0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f_idx])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free()
    col.objects.link(bpy.data.objects.new("Env_AmmoCan_FeedInterior", mesh))


def _min_dist_point_to_seg(p: tuple[float, float, float], a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ap = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
    t = C.clamp((ap[0] * ab[0] + ap[1] * ab[1] + ap[2] * ab[2]) / max(1e-8, ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2), 0.0, 1.0)
    return math.sqrt((p[0] - (a[0] + ab[0] * t)) ** 2 + (p[1] - (a[1] + ab[1] * t)) ** 2 + (p[2] - (a[2] + ab[2] * t)) ** 2)


def _verify_camera_ray_clearance(prop_spheres: list[tuple[str, tuple[float, float, float], float]]) -> float:
    sample_frames = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 15)) + list(C.QA_HERO_FRAMES) + [1, C.TOTAL_FRAMES]))
    min_margin = 1e9
    for name, center, rad in prop_spheres:
        for f in sample_frames:
            pose = C.camera_pose_at(f)
            margin = _min_dist_point_to_seg(center, pose["loc"], pose["tgt"]) - rad
            if margin < min_margin: min_margin = margin
            if margin <= 0.05:
                raise RuntimeError(f"[mg_env] Prop {name!r} at {center} intrudes on camera ray @ f={f} (margin={margin:.3f}m)")
    return min_margin


def _stage_firing_lane_props(col: Any, mats: dict[str, Any]) -> tuple[dict[str, list[Any]], float]:
    """Stage sculpted burlap sandbag parapet, desert photogrammetry boulders & open/spare 7.62mm ammo cans."""
    staged: dict[str, list[Any]] = {"sandbags": [], "boulders": [], "ammo_cans": []}
    bags, spheres = _build_tactical_sandbag_parapet(col, mats)
    staged["sandbags"].extend(bags)

    b_path = _ASSETS_DIR / "desert_boulder.glb"
    b_placements = (("Env_Boulder_MidRight", 3.15, 4.40, -0.07, 22.0, 1.30), ("Env_Boulder_MidLeft", -2.95, 4.75, -0.08, -48.0, 1.55),
                    ("Env_Boulder_Downrange", 6.60, 7.80, -0.14, 110.0, 2.50), ("Env_Boulder_FarLeft", -6.10, 9.80, -0.18, -16.0, 3.00))
    if b_path.is_file():
        b_proto = cc0.import_3d_asset(b_path, root_name=b_placements[0][0], collection=col, target_max_dim_m=1.40, ground_z0=True)
        _patch_imported_dark_tints(b_proto, spec_tint=(0.28, 0.24, 0.19, 1.0), sheen_tint=(0.12, 0.10, 0.08, 1.0))
        for idx, (nm, x, y, dz, yaw, sc) in enumerate(b_placements):
            inst = b_proto if idx == 0 else _clone_asset_root(b_proto, nm, col)
            z = terrain_z(x, y) + dz
            _place_root(inst, (x, y, z), yaw, sc); staged["boulders"].append(inst); spheres.append((nm, (x, y, z + 0.24 * sc), 0.55 * sc))

    ac_path = _ASSETS_DIR / "ammo_can_762mm.glb"
    ac_placements = (("Env_AmmoCan_FeedSupply", 0.06, 0.38, 0.000, 270.0, 1.05),
                     ("Env_AmmoCan_TripodLeftA", -0.62, 0.72, 0.000, 202.0, 1.00), ("Env_AmmoCan_TripodLeftB", -0.84, 0.86, 0.000, 166.0, 1.00))
    if ac_path.is_file():
        ac_proto = cc0.import_3d_asset(ac_path, root_name=ac_placements[0][0], collection=col, target_max_dim_m=0.28, ground_z0=True)
        if "ammo_can" in mats:
            for m_obj in _iter_hierarchy_meshes(ac_proto):
                for slot in m_obj.material_slots: slot.material = mats["ammo_can"]
                if not m_obj.material_slots: m_obj.data.materials.append(mats["ammo_can"])
        for idx, (nm, x, y, dz, yaw, sc) in enumerate(ac_placements):
            inst = ac_proto if idx == 0 else _clone_asset_root(ac_proto, nm, col)
            z = terrain_z(x, y) + dz
            _place_root(inst, (x, y, z), yaw, sc); staged["ammo_cans"].append(inst); spheres.append((nm, (x, y, z + 0.095), 0.16))
        _open_ammo_can_top(ac_proto, mats["link_dark"], col)

    min_margin = _verify_camera_ray_clearance(spheres) if spheres else 999.0
    return staged, min_margin


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Arid Desert Firing Lane, 4K sky HDRI, multi-layered ridges, open ammo can & tactical props."""
    del local_roots
    world, lights = _setup_world_and_lights(col)
    terrain = _build_desert_terrain(col, mats)
    props, min_margin = _stage_firing_lane_props(col, mats)
    n_props = sum(len(v) for v in props.values())
    print(f"[mg_env] Built Mode C Mojave Lane: 180x180 ridge terrain, {n_props} props (min cam-ray margin={min_margin:.2f}m)", flush=True)
    return {"world": world, "lights": lights, "terrain": terrain, "props": props, "min_ray_margin_m": min_margin}


build_environment_and_lighting = build_environment
