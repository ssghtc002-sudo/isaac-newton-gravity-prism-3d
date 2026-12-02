"""
hero_armor_weapons_asset.py — V17 Real-Asset Weapons, 36-Shard Voronoi Ceramic,
260-Spline Deforming Golden Kevlar Weave, Trauma Foam & Real NIH HRA / Z-Anatomy Living Chest
for `bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet".

Blender 5.3.0 safety rules enforced throughout:
  - Always append `mesh.materials` BEFORE `bm.to_mesh(mesh)`.
  - Uses `iter_action_fcurves()` for Slotted Action `CONSTANT` visibility keyframes.
  - Real Blendkit AK-47, 9mm Parabellum, Chef Knife, NIH HuBMAP HRA Male Heart,
    and Z-Anatomy Thoracic Ribcage/Sternum loaded via `src/cc0_assets.py`.
  - Real baked `studio_physics.shatter_mesh_voronoi` 36-shard beveled ceramic fracture.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bpj_contract as C  # noqa: E402
import cc0_assets as cc0  # noqa: E402
import studio_physics  # noqa: E402


# ── Blender 5.3 Slotted-Action & Visibility Helpers ──

def _iter_action_fcurves(action: Any) -> list[Any]:
    if action is None:
        return []
    if hasattr(action, "fcurves") and action.fcurves:
        return list(action.fcurves)
    out: list[Any] = []
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for cb in getattr(strip, "channelbags", ()):
                out.extend(getattr(cb, "fcurves", ()))
    return out


def _set_constant_on_paths(obj: Any, data_paths: tuple[str, ...] = ("hide_render", "hide_viewport")) -> None:
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in _iter_action_fcurves(ad.action):
        if fc.data_path in data_paths:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def _set_vis_windows(obj: Any, windows: list[tuple[int, int]]) -> None:
    """Make `obj` visible ONLY during inclusive frame windows using CONSTANT keyframes."""
    if obj is None:
        return
    # Collect toggle frames
    pts: dict[int, bool] = {1: True}
    for f0, f1 in windows:
        f0 = max(1, int(f0))
        f1 = min(C.TOTAL_FRAMES, int(f1))
        if f0 > 1:
            pts.setdefault(f0 - 1, True)
        pts[f0] = False
        if f1 < C.TOTAL_FRAMES:
            pts[f1 + 1] = True
    pts.setdefault(C.TOTAL_FRAMES, not any(f0 <= C.TOTAL_FRAMES <= f1 for f0, f1 in windows))

    for fr in sorted(pts):
        hidden = pts[fr]
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert("hide_render", frame=fr)
        obj.keyframe_insert("hide_viewport", frame=fr)
    _set_constant_on_paths(obj)


def _set_hierarchy_vis_windows(root_obj: Any, windows: list[tuple[int, int]], skip_names: tuple[str, ...] = ()) -> None:
    if root_obj is None:
        return
    stack = [root_obj]
    seen: set[int] = set()
    while stack:
        o = stack.pop()
        if o is None or id(o) in seen:
            continue
        seen.add(id(o))
        if any(s in o.name.lower() for s in skip_names):
            o.hide_render = True
            o.hide_viewport = True
        else:
            _set_vis_windows(o, windows)
        stack.extend(getattr(o, "children", ()))


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    stack = [root_obj]
    found = False
    while stack:
        o = stack.pop()
        if o is None:
            continue
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
                max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
                found = True
        stack.extend(getattr(o, "children", ()))
    if not found:
        return Vector((-0.05, -0.05, -0.05)), Vector((0.05, 0.05, 0.05))
    return min_v, max_v


def _override_hierarchy_material(root_obj: Any, mat: Any) -> None:
    if root_obj is None or mat is None:
        return
    stack = [root_obj]
    while stack:
        o = stack.pop()
        if o is None:
            continue
        if o.type == "MESH" and o.data is not None:
            if len(o.data.materials) == 0:
                o.data.materials.append(mat)
            else:
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = mat
        stack.extend(getattr(o, "children", ()))


# ── Geometry Primitives (Fast, Beveled, Smooth, Material-First) ──

def _build_morph_rifle_bullet(
    name: str,
    col: bpy.types.Collection,
    mat_copper: Any,
    mat_lead: Any,
    include_mushroom_key: bool = True,
) -> bpy.types.Object:
    """
    7.62mm copper-jacketed spitzer rifle bullet (28mm L x 7.62mm D, pointing +X, tip at X=0).
    Includes optional `Mushroom` Shape Key morphing smoothly into a flattened copper penny with curled petals!
    """
    n_rings = 24
    n_seg = 24
    length = 0.0285
    radius = 0.0039

    bm = bmesh.new()
    rings_verts: list[list[Any]] = []
    ring_meta: list[tuple[float, float]] = []  # (u in 0..1 from tail to tip, base_r)

    for ri in range(n_rings + 1):
        u = ri / float(n_rings)  # 0 = tail (-length), 1 = tip (0.0)
        x = -length * (1.0 - u)
        if u < 0.08:
            r = radius * (0.86 + 0.14 * (u / 0.08))  # boat-tail bevel
        elif u < 0.48:
            r = radius
        else:
            s = (u - 0.48) / 0.52
            r = radius * max(0.03, (1.0 - s ** 1.75))  # sharp spitzer ogive
        ring_meta.append((u, r))
        row: list[Any] = []
        for si in range(n_seg):
            ang = (si / float(n_seg)) * math.tau
            v = bm.verts.new((x, r * math.cos(ang), r * math.sin(ang)))
            row.append(v)
        rings_verts.append(row)

    for ri in range(n_rings):
        r0 = rings_verts[ri]
        r1 = rings_verts[ri + 1]
        for si in range(n_seg):
            s_next = (si + 1) % n_seg
            f = bm.faces.new((r0[si], r0[s_next], r1[s_next], r1[si]))
            f.smooth = True
            f.material_index = 0

    # Tail & tip caps
    f_tail = bm.faces.new(list(reversed(rings_verts[0])))
    f_tail.material_index = 1
    f_tip = bm.faces.new(rings_verts[-1])
    f_tip.material_index = 0

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_copper)
    mesh.materials.append(mat_lead)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    if include_mushroom_key:
        obj.shape_key_add(name="Basis", from_mix=False)
        sk = obj.shape_key_add(name="Mushroom", from_mix=False)
        idx = 0
        for ri in range(n_rings + 1):
            u, r_base = ring_meta[ri]
            for si in range(n_seg):
                ang = (si / float(n_seg)) * math.tau
                # Flatten length into 6.8mm pancake coin & flare 6 copper petals radially to 9.5mm radius!
                petal = 1.0 + 0.14 * math.cos(6.0 * ang)
                if u < 0.22:
                    xm = -0.0072 + u * 0.008
                    rm = radius * (1.18 + 0.65 * u)
                else:
                    s = (u - 0.22) / 0.78
                    # Curl front jacket back slightly into copper mushroom petals!
                    xm = -0.0054 + 0.0054 * math.sin(s * math.pi * 0.62)
                    rm = radius * (1.35 + 1.15 * math.sin(s * math.pi * 0.78)) * petal
                sk.data[idx].co = Vector((xm, rm * math.cos(ang), rm * math.sin(ang)))
                idx += 1

    return obj


def _build_open_cone(
    name: str,
    length: float,
    r_tip: float,
    r_base: float,
    mat: Any,
    col: bpy.types.Collection,
    segs: int = 24,
) -> bpy.types.Object:
    """Open cone along -X from tip (0,0,0) back to (-length,0,0) with end_fill_type='NOTHING'."""
    bm = bmesh.new()
    ring0 = [bm.verts.new((0.0, r_tip * math.cos(a), r_tip * math.sin(a))) for a in [i * math.tau / segs for i in range(segs)]]
    ring1 = [bm.verts.new((-length, r_base * math.cos(a), r_base * math.sin(a))) for a in [i * math.tau / segs for i in range(segs)]]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring1[i], ring1[j], ring0[j], ring0[i]))
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_muzzle_flash_starburst(col: bpy.types.Collection, mat_flash: Any) -> bpy.types.Object:
    """Multi-lobe open fiery AK-47 muzzle blast cone pointing +X from AK47_MUZZLE_WORLD."""
    bm = bmesh.new()
    segs = 20
    # Forward main jet + 2 angled compensator side jets
    jets = [
        (0.0, 0.26, 0.008, 0.055, (0.0, 0.0, 0.0)),
        (0.0, 0.14, 0.006, 0.032, (0.0, math.radians(-38.0), math.radians(52.0))),
        (0.0, 0.14, 0.006, 0.032, (0.0, math.radians(-38.0), math.radians(-52.0))),
    ]
    for x0, x1, r0, r1, rot in jets:
        rmat = Euler(rot, "XYZ").to_matrix().to_4x4()
        ring_a = []
        ring_b = []
        ring_c = []
        xm = 0.55 * (x0 + x1)
        for i in range(segs):
            ang = i * math.tau / segs
            spiky = 1.0 + 0.28 * math.cos(5.0 * ang)
            pa = rmat @ Vector((x0, r0 * math.cos(ang), r0 * math.sin(ang)))
            pb = rmat @ Vector((xm, r1 * spiky * math.cos(ang), r1 * spiky * math.sin(ang)))
            pc = rmat @ Vector((x1, r0 * 0.5 * math.cos(ang), r0 * 0.5 * math.sin(ang)))
            ring_a.append(bm.verts.new(pa))
            ring_b.append(bm.verts.new(pb))
            ring_c.append(bm.verts.new(pc))
        for i in range(segs):
            j = (i + 1) % segs
            f1 = bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i]))
            f2 = bm.faces.new((ring_b[i], ring_b[j], ring_c[j], ring_c[i]))
            f1.smooth = True
            f2.smooth = True

    mesh = bpy.data.meshes.new("AK47_MuzzleFlash_Mesh")
    mesh.materials.append(mat_flash)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("AK47_MuzzleFlash", mesh)
    obj.location = C.AK47_MUZZLE_WORLD
    obj.visible_shadow = False
    col.objects.link(obj)

    for fr, sc in ((1, 0.01), (26, 0.01), (28, 0.48), (30, 0.62), (34, 0.36), (38, 0.12), (42, 0.01)):
        obj.scale = (sc, sc, sc)
        obj.keyframe_insert("scale", frame=fr)
    _set_vis_windows(obj, [(27, 42)])
    return obj


def _build_anatomical_rib_fallback(name: str, col: bpy.types.Collection, mat_bone: Any) -> bpy.types.Object:
    """Fallback anatomical curved sternum + 5 anterior rib pairs ONLY if Z-Anatomy append yields 0 objects."""
    bm = bmesh.new()
    # Curved sternum plate
    res_s = bmesh.ops.create_cube(bm, size=1.0)
    for v in res_s["verts"]:
        v.co.x = v.co.x * 0.012
        v.co.y = v.co.y * 0.044
        v.co.z = v.co.z * 0.165
    # 5 paired curved ribs wrapping gently backward (+X)
    for r_idx in range(-2, 3):
        rz = r_idx * 0.032
        for side in (-1.0, 1.0):
            n_seg = 12
            prev_ring = None
            for si in range(n_seg):
                t = si / float(n_seg - 1)
                cy = side * (0.022 + 0.115 * math.sin(t * math.pi * 0.55))
                cx = 0.004 + 0.078 * (1.0 - math.cos(t * math.pi * 0.62))
                cz = rz - 0.012 * t
                ring = []
                for k in range(8):
                    a = k * math.tau / 8.0
                    ring.append(bm.verts.new((cx + 0.0055 * math.cos(a), cy, cz + 0.0085 * math.sin(a))))
                if prev_ring is not None:
                    for k in range(8):
                        kn = (k + 1) % 8
                        f = bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
                        f.smooth = True
                prev_ring = ring

    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat_bone)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _load_living_anatomy_pair(
    prefix: str,
    heart_loc: tuple[float, float, float],
    ribs_loc: tuple[float, float, float],
    col: bpy.types.Collection,
    mats: dict[str, Any],
    vis_windows: list[tuple[int, int]],
    heart_scale_m: float = 0.125,
    ribs_scale_m: float = 0.22,
) -> tuple[Any, Any]:
    """Load real NIH HuBMAP Male Heart (.glb) + Z-Anatomy Sternum/Ribs (.blend) with heartbeat animation."""
    # 1. Real NIH HRA Heart
    heart_root = None
    try:
        heart_root = cc0.load_hra_organ("heart", root_name=f"{prefix}_HRA_Heart", collection=col, target_max_dim_m=heart_scale_m, ground_z0=False)
        _override_hierarchy_material(heart_root, mats["clinical_heart"])
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroAssets] HRA Heart fallback ({prefix}): {exc}", flush=True)
        bm_h = bmesh.new()
        bmesh.ops.create_icosphere(bm_h, subdivisions=3, radius=heart_scale_m * 0.45)
        for v in bm_h.verts:
            v.co.z *= 1.18
            v.co.y *= 0.88
            if v.co.z < 0:
                v.co.x *= 0.72
                v.co.y *= 0.78
        for f in bm_h.faces:
            f.smooth = True
        hm = bpy.data.meshes.new(f"{prefix}_HeartFallback_Mesh")
        hm.materials.append(mats["clinical_heart"])
        bm_h.to_mesh(hm)
        bm_h.free()
        heart_root = bpy.data.objects.new(f"{prefix}_HeartFallback", hm)
        col.objects.link(heart_root)

    heart_root.location = heart_loc
    base_scale = Vector(heart_root.scale)
    # Keyframe physiological LUB-DUB cardiac contraction pulse across active windows
    for f0, f1 in vis_windows:
        for fr in range(f0, f1 + 1, 3):
            pulse = 1.0 + 0.062 * C.heart_beat_phase_at(fr)
            heart_root.scale = (base_scale.x * pulse, base_scale.y * pulse, base_scale.z * pulse)
            heart_root.keyframe_insert("scale", frame=fr)
    _set_hierarchy_vis_windows(heart_root, vis_windows)

    # 2. Real Z-Anatomy Thoracic Sternum & Ribs (strip muscles/vessels/labels so ONLY clean skeletal bone shows!)
    ribs_root = None
    try:
        ribs_root = cc0.load_zanatomy_part(
            "sternum costal",
            root_name=f"{prefix}_ZAnatomy_Ribs",
            collection=col,
            target_max_dim_m=ribs_scale_m,
            ground_z0=False,
        )
        _bad_rib_toks = (
            "pectoral", "muscle", "subclavius", "transversus", "serratus", "diaphragm",
            "intercostal", "artery", "vein", "nerve", "node", "lymph", "pleura", "fascia",
            "ligament", "joint", "label", "line", "text",
        )
        kept_bones = 0
        for ch in list(ribs_root.children_recursive):
            nm = ch.name.lower()
            if ch.type != "MESH" or any(bt in nm for bt in _bad_rib_toks):
                try:
                    bpy.data.objects.remove(ch, do_unlink=True)
                except Exception:
                    ch.hide_render = True
                    ch.hide_viewport = True
            else:
                kept_bones += 1
        if kept_bones == 0:
            raise RuntimeError("0 pure skeletal bone meshes after muscle strip")
        _override_hierarchy_material(ribs_root, mats["clinical_bone"])
        # Rotate Z-Anatomy (faces -Y) so sternum faces -X (toward incoming bullet!)
        ribs_root.rotation_euler = (0.0, 0.0, math.radians(-90.0))
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroAssets] Z-Anatomy ribs fallback ({prefix}): {exc}", flush=True)
        ribs_root = _build_anatomical_rib_fallback(f"{prefix}_RibsFallback", col, mats["clinical_bone"])

    ribs_root.location = ribs_loc
    _set_hierarchy_vis_windows(ribs_root, vis_windows)
    return heart_root, ribs_root


def _build_beveled_armor_panel(
    name: str,
    center: tuple[float, float, float],
    thickness_x: float,
    width_y: float,
    height_z: float,
    mat: Any,
    col: bpy.types.Collection,
    subdiv_yz: int = 1,
    bevel_w: float = 0.0012,
) -> bpy.types.Object:
    """Create a subdivided beveled armor sheet centered at `center` along X."""
    bm = bmesh.new()
    if subdiv_yz <= 1:
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= thickness_x
            v.co.y *= width_y
            v.co.z *= height_z
        if bevel_w > 0.0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    else:
        # Subdivided front/back grid solidified for smooth backface-bulge / puncture shape keys
        bmesh.ops.create_grid(bm, x_segments=subdiv_yz, y_segments=subdiv_yz, size=0.5)
        for v in bm.verts:
            u, w = v.co.x, v.co.y
            v.co.x = -thickness_x * 0.5
            v.co.y = u * width_y
            v.co.z = w * height_z
        res = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        ext_verts = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
        for v in ext_verts:
            v.co.x += thickness_x
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    col.objects.link(obj)
    return obj


def _build_kevlar_260_spline_weave(
    col: bpy.types.Collection,
    mat_kevlar: Any,
    local_root: bpy.types.Object,
) -> bpy.types.Object:
    """
    Build 260 physical 3D interwoven golden Kevlar yarns (130 horizontal warp + 130 vertical weft)
    as a single smooth deformed mesh with 3 deterministic Shape Keys:
      - `RifleCone`    (+24mm radial cone at center Z=1.37)
      - `PistolCone`   (+15mm radial cone at Z=1.415 for Beat 5A 9mm stop)
      - `KnifeParting` (parts individual yarns around Z=1.330 outward ±6.5mm in Y/Z for Beat 5B Chef Knife!)
    """
    cx = C.LAYER_X["kevlar_weave"]
    cz = C.STAGE2_CENTER_Z
    w_y = C.PANEL_WIDTH_M
    h_z = C.PANEL_HEIGHT_M

    n_warp = 130  # horizontal yarns running along Y at distinct Z
    n_weft = 130  # vertical yarns running along Z at distinct Y
    n_pts = 26    # smooth curve segments per yarn
    r_yarn = 0.00095
    sides = 4     # diamond/rounded cross-section (smooth shaded -> fast & crisp 260-yarn detail!)

    bm = bmesh.new()
    # Store (is_warp, y0, z0) metadata per vertex for analytical Shape Keys
    vert_meta: list[tuple[bool, float, float, float]] = []

    def _add_yarn(is_warp: bool, fixed_coord: float, yarn_idx: int) -> None:
        prev_ring = None
        for pi in range(n_pts):
            t = pi / float(n_pts - 1) - 0.5  # -0.5..+0.5
            if is_warp:
                y_c = t * w_y
                z_c = fixed_coord
                wave_x = 0.00105 * math.sin(y_c * 140.0 + (yarn_idx % 2) * math.pi)
            else:
                y_c = fixed_coord
                z_c = t * h_z
                wave_x = -0.00105 * math.sin(z_c * 140.0 + (yarn_idx % 2) * math.pi)
            ring = []
            for s in range(sides):
                a = s * math.tau / sides + math.pi * 0.25
                if is_warp:
                    vx = wave_x + r_yarn * math.cos(a)
                    vy = y_c
                    vz = z_c + r_yarn * math.sin(a)
                else:
                    vx = wave_x + r_yarn * math.cos(a)
                    vy = y_c + r_yarn * math.sin(a)
                    vz = z_c
                v = bm.verts.new((vx, vy, vz))
                vert_meta.append((is_warp, vx, vy, vz))
                ring.append(v)
            if prev_ring is not None:
                for s in range(sides):
                    sn = (s + 1) % sides
                    f = bm.faces.new((prev_ring[s], prev_ring[sn], ring[sn], ring[s]))
                    f.smooth = True
            prev_ring = ring

    for i in range(n_warp):
        z_off = ((i / float(n_warp - 1)) - 0.5) * h_z
        _add_yarn(True, z_off, i)
    for j in range(n_weft):
        y_off = ((j / float(n_weft - 1)) - 0.5) * w_y
        _add_yarn(False, y_off, j)

    mesh = bpy.data.meshes.new("Stage2_Kevlar_260Splines_Mesh")
    mesh.materials.append(mat_kevlar)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Stage2_Kevlar_260Splines", mesh)
    obj.location = (cx, 0.0, cz)
    col.objects.link(obj)
    obj.parent = local_root
    obj.matrix_parent_inverse = local_root.matrix_world.inverted()

    # Shape Keys
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_rifle = obj.shape_key_add(name="RifleCone", from_mix=False)
    sk_pistol = obj.shape_key_add(name="PistolCone", from_mix=False)
    sk_knife = obj.shape_key_add(name="KnifeParting", from_mix=False)

    z_pistol_local = C.PISTOL_9MM_Z - cz   # +0.045
    z_knife_local = C.CHEF_KNIFE_Z - cz    # -0.040

    for idx, (is_warp, vx, vy, vz) in enumerate(vert_meta):
        # 1. RifleCone (+24mm radial cone at center)
        d_r = math.hypot(vy, vz)
        dx_r = 0.024 * math.exp(-((d_r / 0.042) ** 2))
        sk_rifle.data[idx].co = Vector((vx + dx_r, vy, vz))

        # 2. PistolCone (+15mm radial cone at Beat 5A 9mm lane)
        d_p = math.hypot(vy, vz - z_pistol_local)
        dx_p = 0.015 * math.exp(-((d_p / 0.030) ** 2))
        sk_pistol.data[idx].co = Vector((vx + dx_p, vy, vz))

        # 3. KnifeParting: parts yarns cleanly sideways around Beat 5B knife blade (Y=0, Z=z_knife_local)!
        dz_k = vz - z_knife_local
        d_k = math.hypot(vy, dz_k)
        # Blade lies vertically in XZ plane -> pushes weft yarns outward in +-Y, and slightly parts warp yarns in +-Z
        env_k = math.exp(-((d_k / 0.024) ** 2))
        push_y = (1.0 if vy >= 0.0 else -1.0) * 0.0068 * env_k * (1.0 - math.exp(-(abs(vy) + 0.001) / 0.004))
        if abs(vy) < 0.0035:
            push_y = (1.0 if vy >= 0.0 else -1.0) * 0.0072 * math.exp(-((dz_k / 0.026) ** 2))
        push_z = (1.0 if dz_k >= 0.0 else -1.0) * 0.0045 * math.exp(-((d_k / 0.018) ** 2)) if is_warp else 0.0
        push_x = 0.0045 * env_k
        sk_knife.data[idx].co = Vector((vx + push_x, vy + push_y, vz + push_z))

    # Animate Shape Keys cleanly from contract SSOT
    for fr in range(301, 2041, 4):
        if fr <= 1608:
            sk_rifle.value = min(1.0, C.kevlar_cone_depth_m_at(fr) / 0.024)
            sk_pistol.value = 0.0
            sk_knife.value = 0.0
        else:
            sk_rifle.value = 0.0
            sk_pistol.value = min(1.0, C.kevlar_cone_depth_m_at(fr) / 0.015)
            knife_x = C.chef_knife_tip_world_at(fr)[0]
            part_t = max(0.0, min(1.0, (knife_x - (cx - 0.002)) / 0.026))
            sk_knife.value = part_t
        sk_rifle.keyframe_insert("value", frame=fr)
        sk_pistol.keyframe_insert("value", frame=fr)
        sk_knife.keyframe_insert("value", frame=fr)

    # Sharp reset at Beat 5 boundary
    for fr, rv, pv, kv in ((1608, sk_rifle.value, 0.0, 0.0), (1609, 0.0, 0.0, 0.0)):
        sk_rifle.value, sk_pistol.value, sk_knife.value = rv, pv, kv
        sk_rifle.keyframe_insert("value", frame=fr)
        sk_pistol.keyframe_insert("value", frame=fr)
        sk_knife.keyframe_insert("value", frame=fr)

    _set_vis_windows(obj, [(301, 2040)])
    return obj


def _build_laser_calipers(col: bpy.types.Collection, mats: dict[str, Any]) -> list[bpy.types.Object]:
    """Minimal diegetic bare laser caliper rails (38mm bulge vs 44mm rib-crack plane) — ZERO text plaques!"""
    objs: list[bpy.types.Object] = []
    z_bar = C.STAGE2_CENTER_Z + 0.098
    y_bar = -0.025

    # 1. Fixed crimson 44mm lethal rib-limit plane tick at X = LAYER_X["rib_limit_44mm"] (40.062)
    bm_lim = bmesh.new()
    bmesh.ops.create_cube(bm_lim, size=1.0)
    for v in bm_lim.verts:
        v.co.x *= 0.0014
        v.co.y *= 0.0022
        v.co.z *= 0.22
    m_lim = bpy.data.meshes.new("LaserCaliper_44mmLimit_Mesh")
    m_lim.materials.append(mats["laser_caliper_red"])
    bm_lim.to_mesh(m_lim)
    bm_lim.free()
    o_lim = bpy.data.objects.new("LaserCaliper_44mmLimit", m_lim)
    o_lim.location = (C.LAYER_X["rib_limit_44mm"], y_bar, C.STAGE2_CENTER_Z)
    o_lim.visible_shadow = False
    col.objects.link(o_lim)
    _set_vis_windows(o_lim, [(1183, 1608)])
    objs.append(o_lim)

    # 2. Animated cyan caliper span from rear liner base (40.041) to dynamic bulge apex (40.041 + bulge)
    bm_sp = bmesh.new()
    bmesh.ops.create_cube(bm_sp, size=1.0)
    for v in bm_sp.verts:
        v.co.x = (v.co.x + 0.5) * 1.0  # unit length [0..1] along +X
        v.co.y *= 0.0014
        v.co.z *= 0.0014
    m_sp = bpy.data.meshes.new("LaserCaliper_38mmSpan_Mesh")
    m_sp.materials.append(mats["laser_caliper_cyan"])
    bm_sp.to_mesh(m_sp)
    bm_sp.free()
    o_sp = bpy.data.objects.new("LaserCaliper_38mmSpan", m_sp)
    o_sp.location = (C.LAYER_X["trauma_foam"], y_bar, z_bar)
    o_sp.visible_shadow = False
    col.objects.link(o_sp)
    for fr in range(1183, 1609, 4):
        span = max(0.0015, C.backface_bulge_m_at(fr))
        o_sp.scale = (span, 1.0, 1.0)
        o_sp.keyframe_insert("scale", frame=fr)
    _set_vis_windows(o_sp, [(1183, 1608)])
    objs.append(o_sp)

    # 3. Animated cyan apex tick tracking exact front of bulge
    bm_tk = bmesh.new()
    bmesh.ops.create_cube(bm_tk, size=1.0)
    for v in bm_tk.verts:
        v.co.x *= 0.0014
        v.co.y *= 0.0018
        v.co.z *= 0.018
    m_tk = bpy.data.meshes.new("LaserCaliper_ApexTick_Mesh")
    m_tk.materials.append(mats["laser_caliper_cyan"])
    bm_tk.to_mesh(m_tk)
    bm_tk.free()
    o_tk = bpy.data.objects.new("LaserCaliper_ApexTick", m_tk)
    o_tk.visible_shadow = False
    col.objects.link(o_tk)
    for fr in range(1183, 1609, 4):
        o_tk.location = (C.LAYER_X["trauma_foam"] + C.backface_bulge_m_at(fr), y_bar, z_bar)
        o_tk.keyframe_insert("location", frame=fr)
    _set_vis_windows(o_tk, [(1183, 1608)])
    objs.append(o_tk)
    return objs


# ── Main Public Builder ──

def build_hero_assets(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    # ═════════════════════════════════════════════════════════════════════════
    # STAGE 1: Real Blendkit AK-47, Muzzle Blast, 7.62mm Round & Living Heart
    # ═════════════════════════════════════════════════════════════════════════

    # 1A. Real Blendkit AK-47 aligned so barrel muzzle sits right at AK47_MUZZLE_WORLD pointing +X!
    ak_root = None
    for key in ("ak47_blendkit", "ak47_blendkit_fallback"):
        try:
            ak_root = cc0.load_blendkit_model(
                C.ASSET_IDS[key],
                root_name="Hero_AK47_Root",
                collection=col,
                target_max_dim_m=0.88,
                ground_z0=False,
            )
            break
        except Exception as exc:  # noqa: BLE001
            print(f"[HeroAssets] AK-47 {key} load note: {exc}", flush=True)

    if ak_root is not None:
        mn, mx = _world_bbox(ak_root)
        dims = mx - mn
        # Orient longest axis along +X (barrel length) and second-longest along Z (height)
        if dims.y >= dims.x and dims.y >= dims.z:
            ak_root.rotation_euler = (0.0, 0.0, math.radians(-90.0))
        elif dims.z >= dims.x and dims.z >= dims.y:
            ak_root.rotation_euler = (0.0, math.radians(90.0), 0.0)
        bpy.context.view_layer.update()
        mn, mx = _world_bbox(ak_root)
        # Shift so barrel front (+X max) bore aligns DEAD-CENTER at AK47_MUZZLE_WORLD!
        muzzle_w = Vector(C.AK47_MUZZLE_WORLD)
        cur_tip = Vector((mx.x, 0.5 * (mn.y + mx.y), mn.z + (mx.z - mn.z) * 0.79))
        base_loc = ak_root.location + (muzzle_w - cur_tip)
        ak_root.location = base_loc

        for fr, dx in ((1, 0.0), (26, 0.0), (28, -0.008), (31, -0.018), (36, -0.010), (50, 0.0), (2280, 0.0)):
            ak_root.location = (base_loc.x + dx, base_loc.y, base_loc.z)
            ak_root.keyframe_insert("location", frame=fr)
        _set_hierarchy_vis_windows(ak_root, [(1, 300), (2041, C.TOTAL_FRAMES)])
    out["ak47"] = ak_root

    # 1B. Muzzle Fireball + Expanding Shock Ring + Ejecting Brass Casing
    out["muzzle_flash"] = _build_muzzle_flash_starburst(col, mats["muzzle_flash"])

    bm_sr = bmesh.new()
    bmesh.ops.create_circle(bm_sr, cap_ends=False, radius=0.012, segments=28)
    edges_0 = bm_sr.edges[:]
    res_e = bmesh.ops.extrude_edge_only(bm_sr, edges=edges_0)
    verts_1 = [g for g in res_e["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in verts_1:
        v.co *= 1.45
    bmesh.ops.rotate(bm_sr, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90.0), 3, "Y"), verts=bm_sr.verts[:])
    m_sr = bpy.data.meshes.new("AK47_ShockRing_Mesh")
    m_sr.materials.append(mats["mach_cone"])
    bm_sr.to_mesh(m_sr)
    bm_sr.free()
    o_sr = bpy.data.objects.new("AK47_ShockRing", m_sr)
    o_sr.visible_shadow = False
    col.objects.link(o_sr)
    for fr in range(28, 52, 2):
        u = (fr - 28.0) / 24.0
        o_sr.location = (C.AK47_MUZZLE_WORLD[0] + 0.14 * u, 0.0, C.AK47_MUZZLE_WORLD[2])
        sc = 0.6 + 6.5 * u
        o_sr.scale = (1.0, sc, sc)
        o_sr.keyframe_insert("location", frame=fr)
        o_sr.keyframe_insert("scale", frame=fr)
    _set_vis_windows(o_sr, [(28, 50)])

    # Tumbling Brass Casing
    bm_bc = bmesh.new()
    bmesh.ops.create_cone(bm_bc, cap_ends=True, segments=14, radius1=0.0056, radius2=0.0046, depth=0.039)
    for f in bm_bc.faces:
        f.smooth = True
    m_bc = bpy.data.meshes.new("AK47_BrassCasing_Mesh")
    m_bc.materials.append(mats["copper_jacket"])
    bm_bc.to_mesh(m_bc)
    bm_bc.free()
    o_bc = bpy.data.objects.new("AK47_BrassCasing", m_bc)
    col.objects.link(o_bc)
    ej = C.AK47_EJECT_WORLD
    for fr in range(29, 85, 3):
        t = (fr - 29.0) / 55.0
        o_bc.location = (ej[0] - 0.18 * t, ej[1] - 0.28 * t, ej[2] + 0.18 * t - 0.42 * t * t)
        o_bc.rotation_euler = (t * 14.0, t * 22.0, t * 9.0)
        o_bc.keyframe_insert("location", frame=fr)
        o_bc.keyframe_insert("rotation_euler", frame=fr)
    _set_vis_windows(o_bc, [(29, 84)])

    # 1C. Stage 1 Hero Spinning 7.62mm Rifle Round + Mach Vapor Cone
    s1_bullet = _build_morph_rifle_bullet("Stage1_RifleBullet_762", col, mats["copper_jacket"], mats["lead_core"], include_mushroom_key=False)
    s1_cone = _build_open_cone("Stage1_MachCone", length=0.11, r_tip=0.0045, r_base=0.044, mat=mats["mach_cone"], col=col)
    s1_cone.parent = s1_bullet
    s1_cone.location = (0.002, 0.0, 0.0)
    for fr in list(range(28, 210, 3)) + list(range(210, 301, 10)):
        s1_bullet.location = C.stage1_bullet_world_at(fr)
        s1_bullet.rotation_euler = (math.radians(C.bullet_spin_deg_at(fr)), 0.0, 0.0)
        s1_bullet.keyframe_insert("location", frame=fr)
        s1_bullet.keyframe_insert("rotation_euler", frame=fr)
    _set_vis_windows(s1_bullet, [(28, 300)])
    _set_vis_windows(s1_cone, [(28, 206)])
    out["stage1_bullet"] = s1_bullet

    # 1D. Stage 1 Living Chest Anatomy Seated Deep INSIDE Defender's Torso (Beat 1C Peephole!)
    s1_heart, s1_ribs = _load_living_anatomy_pair(
        prefix="Stage1_Defender",
        heart_loc=C.DEFENDER_HEART_WORLD,
        ribs_loc=(C.DEFENDER_HEART_WORLD[0] + 0.005, C.DEFENDER_HEART_WORLD[1] + 0.005, C.DEFENDER_HEART_WORLD[2] - 0.010),
        col=col,
        mats=mats,
        vis_windows=[(187, 300)],
        heart_scale_m=0.095,
        ribs_scale_m=0.172,
    )
    if s1_ribs is not None:
        # Match Defender's front-3/4 facing (-0.78, -0.62) so ribs curve inside torso & NEVER poke out!
        s1_ribs.rotation_euler = (0.0, 0.0, math.radians(-52.0))
    out["stage1_heart"] = s1_heart
    out["stage1_ribs"] = s1_ribs

    # 1E. Stage 1 Beat 6A Plucked Flat Copper Slug
    plucked = _build_morph_rifle_bullet("Stage1_PluckedFlatSlug", col, mats["copper_jacket"], mats["lead_core"], include_mushroom_key=True)
    plucked.data.shape_keys.key_blocks["Mushroom"].value = 1.0
    plucked.scale = (1.35, 1.35, 1.35)
    for fr in range(2041, 2241, 3):
        plucked.location = C.plucked_slug_world_at(fr)
        spin = 0.0 if fr < 2190 else (fr - 2190) * 0.45
        plucked.rotation_euler = (spin, 0.35, 0.6 + spin * 0.7)
        plucked.keyframe_insert("location", frame=fr)
        plucked.keyframe_insert("rotation_euler", frame=fr)
    _set_vis_windows(plucked, [(2041, 2235)])
    out["plucked_slug"] = plucked

    # ═════════════════════════════════════════════════════════════════════════
    # STAGE 2: Half-Cutaway 6-Layer Living-Chest Cross-Section (`Y in [0.00, +0.22 m]`)
    # Clean architectural half-section along Y=0 so front-3/4 camera NEVER sees foreground wall block!
    # ═════════════════════════════════════════════════════════════════════════
    z0 = C.STAGE2_CENTER_Z
    cut_w = 0.22
    cut_cy = cut_w * 0.5  # +0.11 m -> panel spans strictly Y = [0.00, +0.22 m]!

    # Layer 1: 1000D Cordura Outer Shell (X=40.000) with Entry Puncture Petals at Y=0.0
    cordura = _build_beveled_armor_panel(
        "Stage2_Layer1_Cordura",
        (C.LAYER_X["cordura_shell"], cut_cy, z0),
        thickness_x=0.0030,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["cordura_1000d"],
        col=col,
        subdiv_yz=22,
    )
    cordura.shape_key_add(name="Basis", from_mix=False)
    sk_rip = cordura.shape_key_add(name="Puncture", from_mix=False)
    for i, v in enumerate(cordura.data.vertices):
        wy = v.co.y + cut_cy
        d = math.hypot(wy, v.co.z)
        env = math.exp(-((d / 0.018) ** 2))
        ang = math.atan2(v.co.z, wy)
        flare = 0.0095 * env * (1.0 + 0.35 * math.cos(5.0 * ang))
        sk_rip.data[i].co = Vector((v.co.x + 0.013 * env, v.co.y + flare * math.cos(ang), v.co.z + flare * math.sin(ang)))
    for fr, val in ((301, 0.0), (350, 0.0), (368, 0.65), (390, 1.0), (1608, 1.0)):
        sk_rip.value = val
        sk_rip.keyframe_insert("value", frame=fr)
    _set_vis_windows(cordura, [(301, 1608)])
    out["cordura"] = cordura

    # Layer 2: 8mm Boron-Carbide Ceramic Plate (X=40.007) -> 36-Shard Voronoi Shatter!
    ceramic_intact = _build_beveled_armor_panel(
        "Stage2_Layer2_CeramicIntact",
        (C.LAYER_X["ceramic_plate"], cut_cy, z0),
        thickness_x=0.0080,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["ceramic_outer"],
        col=col,
        subdiv_yz=1,
        bevel_w=0.0014,
    )
    shards = studio_physics.shatter_mesh_voronoi(
        ceramic_intact,
        shard_count=36,
        bevel_width=0.0007,
        inner_material=mats["ceramic_fracture_inner"],
        seed=42,
        collection=col,
        hide_original_at_frame=C.EV["ceramic_shatter"],
    )
    _set_vis_windows(ceramic_intact, [(301, C.EV["ceramic_shatter"] - 1)])

    # Deterministic radial slow-mo ballistic shatter trajectory for all 36 beveled Voronoi shards!
    rng = random.Random(42)
    impact_pt = Vector((C.LAYER_X["ceramic_plate"], 0.0, z0))
    for s_idx, sh in enumerate(shards):
        p0 = sh.location.copy()
        dvec = p0 - impact_pt
        dist = max(0.008, dvec.length)
        radial = dvec.normalized() if dvec.length > 1e-4 else Vector((1.0, rng.uniform(0.1, 1.0), rng.uniform(-1, 1))).normalized()
        speed_fac = 0.022 + 0.085 * math.exp(-((dist / 0.075) ** 2))
        vel = Vector((
            -0.022 * rng.uniform(0.3, 1.0) + 0.018 * math.exp(-((dist / 0.045) ** 2)),
            max(-0.025, radial.y * speed_fac * rng.uniform(0.75, 1.25)),
            radial.z * speed_fac * rng.uniform(0.75, 1.25),
        ))
        rot_v = Vector((rng.uniform(-3.2, 3.2), rng.uniform(-3.8, 3.8), rng.uniform(-3.8, 3.8)))
        sh.location = p0
        sh.rotation_euler = (0.0, 0.0, 0.0)
        sh.keyframe_insert("location", frame=C.EV["ceramic_shatter"])
        sh.keyframe_insert("rotation_euler", frame=C.EV["ceramic_shatter"])
        for fr in (520, 560, 620, 750, 972, 1182, 1608):
            u = min(1.0, (fr - C.EV["ceramic_shatter"]) / 260.0)
            ease = 1.0 - (1.0 - u) ** 2.1
            sh.location = p0 + vel * ease
            sh.rotation_euler = (rot_v.x * ease, rot_v.y * ease, rot_v.z * ease)
            sh.keyframe_insert("location", frame=fr)
            sh.keyframe_insert("rotation_euler", frame=fr)
        _set_vis_windows(sh, [(C.EV["ceramic_shatter"], 1608)])
    out["ceramic_shards"] = shards

    # Clean Ceramic Plate Lift Prop for Beat 5A ("without that hard plate...")
    ceramic_lift = _build_beveled_armor_panel(
        "Stage2_Layer2_CeramicLiftBeat5",
        (C.LAYER_X["ceramic_plate"], cut_cy, z0),
        thickness_x=0.0080,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["ceramic_outer"],
        col=col,
        subdiv_yz=1,
        bevel_w=0.0014,
    )
    for fr in range(1609, 1681, 3):
        ceramic_lift.location = (C.LAYER_X["ceramic_plate"], cut_cy, z0 + C.ceramic_lift_z_at(fr))
        ceramic_lift.keyframe_insert("location", frame=fr)
    _set_vis_windows(ceramic_lift, [(1609, 1680)])
    out["ceramic_lift"] = ceramic_lift

    # Layer 3: 30-Ply Woven Golden Kevlar (260 Physical 3D Spline Yarns!)
    out["kevlar_weave"] = _build_kevlar_260_spline_weave(col, mats["kevlar_golden"], local_roots["kevlar"])

    # Layer 4: Pearlescent UHMWPE Dyneema Backer (X=40.030) with Backface Bulge at Y=0.0
    uhmwpe = _build_beveled_armor_panel(
        "Stage2_Layer4_UHMWPE",
        (C.LAYER_X["uhmwpe_backer"], cut_cy, z0),
        thickness_x=0.0080,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["uhmwpe_backer"],
        col=col,
        subdiv_yz=22,
    )
    uhmwpe.shape_key_add(name="Basis", from_mix=False)
    sk_u = uhmwpe.shape_key_add(name="BackfaceBulge", from_mix=False)
    for i, v in enumerate(uhmwpe.data.vertices):
        d = math.hypot(v.co.y + cut_cy, v.co.z)
        sk_u.data[i].co = Vector((v.co.x + 0.016 * math.exp(-((d / 0.052) ** 2)), v.co.y, v.co.z))
    for fr in range(973, 1609, 6):
        t_b = max(C.backface_bulge_m_at(fr) / 0.015, 0.35 * max(0.0, (fr - 973.0) / 210.0) if fr < 1183 else 0.0)
        sk_u.value = min(1.0, t_b)
        sk_u.keyframe_insert("value", frame=fr)
    _set_vis_windows(uhmwpe, [(301, 1608)])
    out["uhmwpe"] = uhmwpe

    # Layer 5: EVA Anti-Trauma Foam (X=40.041) + 3D Hex Spacer Mesh (X=40.049)
    trauma = _build_beveled_armor_panel(
        "Stage2_Layer5_TraumaFoam",
        (C.LAYER_X["trauma_foam"], cut_cy, z0),
        thickness_x=0.0085,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["trauma_foam"],
        col=col,
        subdiv_yz=24,
    )
    spacer = _build_beveled_armor_panel(
        "Stage2_Layer6_SpacerMesh",
        (C.LAYER_X["trauma_foam"] + 0.0085, cut_cy, z0),
        thickness_x=0.0045,
        width_y=cut_w,
        height_z=C.PANEL_HEIGHT_M,
        mat=mats["spacer_mesh_3d"],
        col=col,
        subdiv_yz=24,
    )
    for panel_obj, amp in ((trauma, 0.0155), (spacer, 0.0150)):
        panel_obj.shape_key_add(name="Basis", from_mix=False)
        sk_b = panel_obj.shape_key_add(name="BackfaceBulge", from_mix=False)
        for i, v in enumerate(panel_obj.data.vertices):
            d = math.hypot(v.co.y + cut_cy, v.co.z)
            sk_b.data[i].co = Vector((v.co.x + amp * math.exp(-((d / 0.058) ** 2)), v.co.y, v.co.z))
        for fr in range(1180, 1609, 4):
            sk_b.value = min(1.0, C.backface_bulge_m_at(fr) / 0.015)
            sk_b.keyframe_insert("value", frame=fr)
        _set_vis_windows(panel_obj, [(301, 1608)])
    out["trauma_foam"] = trauma
    out["spacer_mesh"] = spacer

    # Diegetic Laser Calipers (Beat 4: 38mm vs 44mm rib-crack plane)
    out["calipers"] = _build_laser_calipers(col, mats)

    # Stage 2 Real Living Anatomy: Z-Anatomy Ribs (`X=40.064`) + NIH HRA Beating Heart (`X=40.102`)
    s2_heart, s2_ribs = _load_living_anatomy_pair(
        prefix="Stage2_LivingChest",
        heart_loc=(C.LAYER_X["beating_heart"], 0.0, z0),
        ribs_loc=(C.LAYER_X["sternum_ribs"], 0.0, z0),
        col=col,
        mats=mats,
        vis_windows=[(301, 1608)],
        heart_scale_m=0.135,
        ribs_scale_m=0.25,
    )
    out["stage2_heart"] = s2_heart
    out["stage2_ribs"] = s2_ribs

    # Stage 2 Hero Morphing 7.62mm Rifle Bullet (Beats 2, 3 & 4)
    s2_bullet = _build_morph_rifle_bullet("Stage2_HeroBullet_762", col, mats["copper_jacket"], mats["lead_core"], include_mushroom_key=True)
    sk_mush = s2_bullet.data.shape_keys.key_blocks["Mushroom"]
    for fr in range(301, 1609, 3):
        s2_bullet.location = C.stage2_rifle_bullet_world_at(fr)
        s2_bullet.rotation_euler = (math.radians(C.bullet_spin_deg_at(fr)), 0.0, 0.0)
        s2_bullet.keyframe_insert("location", frame=fr)
        s2_bullet.keyframe_insert("rotation_euler", frame=fr)
        sk_mush.value = C.bullet_mushroom_factor_at(fr)
        sk_mush.keyframe_insert("value", frame=fr)
    _set_vis_windows(s2_bullet, [(301, 1608)])
    out["stage2_bullet"] = s2_bullet

    # Stage 2 Beat 5A: Real Blendkit 9mm Pistol Bullet (caught dead by soft Kevlar at Z=1.415)
    pistol_9mm = None
    try:
        pistol_9mm = cc0.load_blendkit_model(
            C.ASSET_IDS["pistol_9mm_blendkit"],
            root_name="Stage2_Blendkit_9mm",
            collection=col,
            target_max_dim_m=0.017,
            ground_z0=False,
        )
        # Keep projectile bullet mesh only; hide casing/powder/primer permanently
        for child in list(pistol_9mm.children_recursive):
            nm = child.name.lower()
            if any(k in nm for k in ("casing", "powder", "primer")):
                child.hide_render = True
                child.hide_viewport = True
            elif child.type == "MESH":
                _override_hierarchy_material(child, mats["copper_jacket"])
        # Align 9mm nose along +X
        pistol_9mm.rotation_euler = (0.0, 0.0, math.radians(-90.0))
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroAssets] 9mm Blendkit fallback: {exc}", flush=True)
        pistol_9mm = _build_morph_rifle_bullet("Stage2_9mmFallback", col, mats["copper_jacket"], mats["lead_core"], include_mushroom_key=False)
        pistol_9mm.scale = (0.58, 1.18, 1.18)

    for fr in range(1609, 2041, 4):
        pistol_9mm.location = C.pistol_9mm_world_at(fr)
        pistol_9mm.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(pistol_9mm, [(1609, 2040)], skip_names=("casing", "powder", "primer"))
    out["pistol_9mm"] = pistol_9mm

    # Stage 2 Beat 5B: Real Blendkit Steel Chef Knife sliding cleanly between parted Kevlar yarns!
    knife_pivot = bpy.data.objects.new("Stage2_ChefKnife_TipPivot", None)
    col.objects.link(knife_pivot)
    knife_root = None
    try:
        knife_root = cc0.load_blendkit_model(
            C.ASSET_IDS["chef_knife_blendkit"],
            root_name="Stage2_Blendkit_ChefKnife",
            collection=col,
            target_max_dim_m=0.26,
            ground_z0=False,
        )
        # Orient blade longest axis along +X with flat spine vertical in XZ
        mn, mx = _world_bbox(knife_root)
        dims = mx - mn
        if dims.y >= dims.x and dims.y >= dims.z:
            knife_root.rotation_euler = (0.0, 0.0, math.radians(-90.0))
        elif dims.z >= dims.x and dims.z >= dims.y:
            knife_root.rotation_euler = (0.0, math.radians(90.0), 0.0)
        bpy.context.view_layer.update()
        # Ensure flat thickness is along Y (thinnest axis = Y!)
        mn, mx = _world_bbox(knife_root)
        dims = mx - mn
        if dims.z < dims.y:
            knife_root.rotation_euler = (math.radians(90.0), knife_root.rotation_euler[1], knife_root.rotation_euler[2])
            bpy.context.view_layer.update()
            mn, mx = _world_bbox(knife_root)
        # Shift so sharp front tip (+X max) sits at local (0,0,0) of knife_pivot!
        knife_root.parent = knife_pivot
        knife_root.location = (-mx.x, -0.5 * (mn.y + mx.y), -0.5 * (mn.z + mx.z))
        for ch in knife_root.children_recursive:
            if ch.type == "MESH" and "blade" in ch.name.lower():
                _override_hierarchy_material(ch, mats["steel_blade"])
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroAssets] Chef Knife fallback: {exc}", flush=True)
        bm_k = bmesh.new()
        bmesh.ops.create_cube(bm_k, size=1.0)
        for v in bm_k.verts:
            if v.co.x > 0:
                v.co.x = 0.0
                v.co.y *= 0.0005
                v.co.z *= 0.002
            else:
                v.co.x = -0.18
                v.co.y *= 0.0024
                v.co.z *= 0.036
        mk = bpy.data.meshes.new("Stage2_KnifeFallback_Mesh")
        mk.materials.append(mats["steel_blade"])
        bm_k.to_mesh(mk)
        bm_k.free()
        knife_root = bpy.data.objects.new("Stage2_KnifeFallback", mk)
        knife_root.parent = knife_pivot
        col.objects.link(knife_root)

    for fr in range(1813, 2041, 3):
        knife_pivot.location = C.chef_knife_tip_world_at(fr)
        knife_pivot.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(knife_pivot, [(1813, 2040)])
    out["chef_knife"] = knife_pivot

    return out
