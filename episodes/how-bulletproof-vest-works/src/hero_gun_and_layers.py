"""
hero_gun_and_layers.py — Real Blendkit Glock 9mm, Round-Nose / Mushrooming 9mm Copper Bullet,
and 6-Layer Exploding Kevlar Vest Stack with Real Radial Tearing & Net-Cone Catch.

Zero fake glowing Mach rings, zero neon trails, zero floating text plaques.
Matches the exact photoreal @zackdfilms reference screenshots 1:1.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import vest_contract as C  # noqa: E402


def _set_vis_constant(obj: bpy.types.Object, hide: bool, frame: int) -> None:
    obj.hide_viewport = hide
    obj.hide_render = hide
    obj.keyframe_insert("hide_viewport", frame=frame)
    obj.keyframe_insert("hide_render", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        act = obj.animation_data.action
        fcs = []
        if hasattr(act, "layers"):
            for lyr in act.layers:
                for st in getattr(lyr, "strips", []):
                    for bag in getattr(st, "channelbags", []):
                        fcs.extend(list(getattr(bag, "fcurves", [])))
        if not fcs and hasattr(act, "fcurves"):
            fcs = list(act.fcurves)
        for fc in fcs:
            if fc.data_path in ("hide_viewport", "hide_render"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _set_visibility_window(obj: bpy.types.Object, start_f: int, end_f: int) -> None:
    """Show object ONLY on [start_f..end_f] using CONSTANT keyframes."""
    if start_f > 1:
        _set_vis_constant(obj, True, 1)
    _set_vis_constant(obj, False, start_f)
    if end_f < C.TOTAL_FRAMES:
        _set_vis_constant(obj, True, end_f + 1)


def _link_tree_to_col(root: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    stack = [root]
    out: list[bpy.types.Object] = []
    while stack:
        o = stack.pop()
        out.append(o)
        if col not in o.users_collection:
            col.objects.link(o)
        for c in list(o.children):
            stack.append(c)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 1. Real Blendkit Glock 9mm (Auto-Aligned +X, Brushed Silver Slide Blowback)
# ─────────────────────────────────────────────────────────────────────────────

def _world_bbox(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    xs, ys, zs = [], [], []
    for o in objs:
        if o.type != "MESH" or not o.data or len(o.data.vertices) == 0:
            continue
        mw = o.matrix_world
        for corner in o.bound_box:
            p = mw @ Vector(corner)
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
    if not xs:
        return Vector((-0.1, -0.02, -0.06)), Vector((0.1, 0.02, 0.06))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def _align_glock_to_plus_x(root: bpy.types.Object, meshes: list[bpy.types.Object]) -> None:
    """
    Guarantee the imported Glock points muzzle -> +X, top sights -> +Z, grip -> -Z,
    scaled to exact Glock-19 real length (0.188 m) with trigger/barrel origin centered cleanly.
    """
    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox(meshes)
    ext = bmax - bmin
    # Map longest axis -> X (length), 2nd longest -> Z (height), thinnest -> Y (width)
    axes = sorted([(ext.x, 0), (ext.y, 1), (ext.z, 2)], reverse=True)
    len_ax = axes[0][1]
    h_ax = axes[1][1]

    # Build rotation matrix so len_ax -> +X and h_ax -> +Z
    basis_map = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    v_len = basis_map[len_ax]
    v_h = basis_map[h_ax]
    v_w = v_h.cross(v_len).normalized()
    # We want R * v_len = (1,0,0), R * v_w = (0,1,0), R * v_h = (0,0,1)
    root.rotation_mode = "XYZ"
    cur_rot = root.rotation_euler.to_matrix()
    rot_m = Matrix((v_len, v_w, v_h)) @ cur_rot
    root.rotation_euler = rot_m.to_euler("XYZ")
    bpy.context.view_layer.update()

    # Step 1: Ensure slide is ALWAYS on TOP (+Z) and grip points DOWN (-Z).
    # Compare X-span of vertices in the top 30% of height vs bottom 30% of height:
    # on any pistol, the slide spans ~19cm in X while the grip spans ~6cm.
    bmin, bmax = _world_bbox(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    z_top_thresh = bmax.z - 0.30 * h
    z_bot_thresh = bmin.z + 0.30 * h
    top_xs: list[float] = []
    bot_xs: list[float] = []
    for m in meshes:
        if m.type != "MESH" or not m.data:
            continue
        mw = m.matrix_world
        n_v = len(m.data.vertices)
        step = max(1, n_v // 4000)
        for _iv in range(0, n_v, step):
            p = mw @ m.data.vertices[_iv].co
            if p.z > z_top_thresh:
                top_xs.append(p.x)
            elif p.z < z_bot_thresh:
                bot_xs.append(p.x)

    flipped_x = False
    top_x_range = (max(top_xs) - min(top_xs)) if top_xs else 0.0
    bot_x_range = (max(bot_xs) - min(bot_xs)) if bot_xs else 0.0
    if bot_x_range > top_x_range:
        rot_m = Matrix.Rotation(math.pi, 3, "X") @ root.rotation_euler.to_matrix()
        root.rotation_euler = rot_m.to_euler("XYZ")
        bpy.context.view_layer.update()
        flipped_x = True

    # Step 2: Recompute bbox and check average X of bottom 30% grip vertices.
    # If avg_grip_x > mid_x, rotate 180 deg around Z so grip is at rear (-X) and muzzle points +X!
    bmin, bmax = _world_bbox(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    mid_x = 0.5 * (bmin.x + bmax.x)
    z_grip_thresh = bmin.z + 0.30 * h
    grip_xs: list[float] = []
    for m in meshes:
        if m.type != "MESH" or not m.data:
            continue
        mw = m.matrix_world
        n_v = len(m.data.vertices)
        step = max(1, n_v // 4000)
        for _iv in range(0, n_v, step):
            p = mw @ m.data.vertices[_iv].co
            if p.z < z_grip_thresh:
                grip_xs.append(p.x)

    flipped_z = False
    avg_grip_x = (sum(grip_xs) / len(grip_xs)) if grip_xs else mid_x
    if grip_xs and avg_grip_x > mid_x:
        rot_m = Matrix.Rotation(math.pi, 3, "Z") @ root.rotation_euler.to_matrix()
        root.rotation_euler = rot_m.to_euler("XYZ")
        bpy.context.view_layer.update()
        flipped_z = True

    print(
        f"[Hero Glock Align] top_x_range={top_x_range:.4f} bot_x_range={bot_x_range:.4f} "
        f"flipped_x={flipped_x} avg_grip_x={avg_grip_x:.4f} mid_x={mid_x:.4f} flipped_z={flipped_z}"
    )

    # Uniform scale to exact Glock-19 length = 0.192 m
    bmin, bmax = _world_bbox(meshes)
    cur_len = max(1e-4, bmax.x - bmin.x)
    sc = 0.192 / cur_len
    root.scale = Vector((sc, sc, sc))
    bpy.context.view_layer.update()

    # Shift children so root origin sits right at pistol center (muzzle at +0.098, top slide at +0.045)
    bmin, bmax = _world_bbox(meshes)
    center = 0.5 * (bmin + bmax)
    # Offset root so center aligns to world (0,0,0) before final placement
    root.location -= Vector((center.x, center.y, center.z))
    bpy.context.view_layer.update()


def _split_and_style_glock_slide(
    gun_root: bpy.types.Object,
    meshes: list[bpy.types.Object],
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """
    Create a dedicated `Glock_Slide_Mover` child Empty, assign brushed stainless silver
    to the upper slide (exact Screenshot 1 & 2!) and matte dark-grey polymer to the lower frame,
    and physically split slide faces if the imported Glock was a single merged mesh.
    """
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    slide_mover.empty_display_type = "PLAIN_AXES"
    slide_mover.empty_display_size = 0.04
    col.objects.link(slide_mover)
    slide_mover.parent = gun_root
    slide_mover.location = Vector((0.0, 0.0, 0.0))

    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox(meshes)
    z_split = bmin.z + 0.68 * (bmax.z - bmin.z)  # Top 32% = slide + sights

    slide_assigned = 0
    for m in list(meshes):
        if m.type != "MESH" or not m.data:
            continue
        low = m.name.lower()
        mb_min, mb_max = _world_bbox([m])
        # Already a dedicated slide / sight mesh?
        if any(tok in low for tok in ("slide", "sight", "barrel", "ejector")) or mb_min.z >= z_split - 0.008:
            m.data.materials.clear()
            m.data.materials.append(mats["glock_slide"])
            if "barrel" not in low:
                # Re-parent cleanly to slide_mover preserving world transform
                mw = m.matrix_world.copy()
                m.parent = slide_mover
                m.matrix_world = mw
                slide_assigned += 1
        elif mb_max.z > z_split + 0.008 and mb_min.z < z_split - 0.015:
            # Unified mesh containing BOTH slide and frame -> split cleanly at z_split!
            bm_slide = bmesh.new()
            bm_frame = bmesh.new()
            bm_src = bmesh.new()
            bm_src.from_mesh(m.data)
            mw = m.matrix_world
            bm_src.faces.ensure_lookup_table()
            slide_face_ids = set()
            for f in bm_src.faces:
                fc_w = mw @ f.calc_center_median()
                if fc_w.z >= z_split:
                    slide_face_ids.add(f.index)

            if slide_face_ids and len(slide_face_ids) < len(bm_src.faces):
                # Build slide copy & frame copy
                bm_slide.from_mesh(m.data)
                bm_slide.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_slide,
                    geom=[f for f in bm_slide.faces if f.index not in slide_face_ids],
                    context="FACES",
                )
                slide_mesh = bpy.data.meshes.new(f"{m.name}_SlideSplit")
                slide_mesh.materials.append(mats["glock_slide"])
                bm_slide.to_mesh(slide_mesh)
                for p in slide_mesh.polygons:
                    p.use_smooth = True
                slide_obj = bpy.data.objects.new(f"{m.name}_SlideSplit", slide_mesh)
                col.objects.link(slide_obj)
                slide_obj.parent = slide_mover
                slide_obj.matrix_world = mw

                bm_frame.from_mesh(m.data)
                bm_frame.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_frame,
                    geom=[f for f in bm_frame.faces if f.index in slide_face_ids],
                    context="FACES",
                )
                m.data.materials.clear()
                m.data.materials.append(mats["glock_polymer"])
                bm_frame.to_mesh(m.data)
                for p in m.data.polygons:
                    p.use_smooth = True
                slide_assigned += 1
            else:
                m.data.materials.clear()
                m.data.materials.append(mats["glock_polymer"])
            bm_slide.free()
            bm_frame.free()
            bm_src.free()
        else:
            m.data.materials.clear()
            m.data.materials.append(mats["glock_polymer"])

    print(f"[Hero Glock] Styled brushed-silver slide & polymer frame (animated slide parts: {slide_assigned})")
    return slide_mover


def _build_procedural_glock_fallback(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Safety fallback if Blendkit download is offline."""
    root = bpy.data.objects.new("Hero_Glock_Root", None)
    col.objects.link(root)
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    col.objects.link(slide_mover)
    slide_mover.parent = root

    # Slide block
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.186, 0.026, 0.028, 1.0)) @ Matrix.Translation((0.0, 0.0, 0.022)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    sm = bpy.data.meshes.new("Glock_Slide_Fallback")
    sm.materials.append(mats["glock_slide"])
    bm.to_mesh(sm)
    bm.free()
    so = bpy.data.objects.new("Glock_Slide_Fallback", sm)
    col.objects.link(so)
    so.parent = slide_mover

    # Frame + grip
    bm2 = bmesh.new()
    bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Diagonal((0.180, 0.025, 0.022, 1.0)) @ Matrix.Translation((-0.002, 0.0, -0.002)))
    bmesh.ops.create_cube(
        bm2,
        size=1.0,
        matrix=Matrix.Translation((-0.058, 0.0, -0.056)) @ Matrix.Rotation(math.radians(-18.0), 4, "Y") @ Matrix.Diagonal((0.044, 0.026, 0.098, 1.0)),
    )
    bmesh.ops.bevel(bm2, geom=list(bm2.edges), offset=0.002, segments=2, affect="EDGES")
    fm = bpy.data.meshes.new("Glock_Frame_Fallback")
    fm.materials.append(mats["glock_polymer"])
    bm2.to_mesh(fm)
    bm2.free()
    fo = bpy.data.objects.new("Glock_Frame_Fallback", fm)
    col.objects.link(fo)
    fo.parent = root
    return root, slide_mover


def build_hero_glock(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """Load real Blendkit Glock 9mm, align +X, style two-tone silver/polymer, animate slide blowback + brass casing."""
    glock_outer = bpy.data.objects.new("Hero_Glock_Anchor", None)
    glock_outer.empty_display_type = "PLAIN_AXES"
    glock_outer.empty_display_size = 0.06
    col.objects.link(glock_outer)

    loaded_root = None
    slide_mover = None
    for aid_key in ("glock_blendkit", "glock_backup_blendkit"):
        try:
            res = cc0.load_blendkit_model(
                C.ASSET_IDS[aid_key],
                root_name=f"Blendkit_{aid_key}",
                collection=col,
            )
            if res is not None:
                loaded_root = res if isinstance(res, bpy.types.Object) else res.get("root")
                if loaded_root is not None:
                    print(f"[Hero Glock] Loaded real Blendkit Glock ({aid_key}: {C.ASSET_IDS[aid_key][:8]})")
                    break
        except Exception as exc:  # noqa: BLE001
            print(f"[Hero Glock Notice] {aid_key} skipped: {exc}")

    if loaded_root is not None:
        all_objs = _link_tree_to_col(loaded_root, col)
        meshes = [o for o in all_objs if o.type == "MESH"]
        _align_glock_to_plus_x(loaded_root, meshes)
        # Re-parent under glock_outer preserving local aligned transform
        loaded_root.parent = glock_outer
        slide_mover = _split_and_style_glock_slide(loaded_root, meshes, col, mats)
    else:
        loaded_root, slide_mover = _build_procedural_glock_fallback(col, mats)
        loaded_root.parent = glock_outer

    # Animate Glock recoil & slide blowback in Beat 1A/1B
    glock_outer.rotation_mode = "XYZ"
    rx_base, ry_base, rz_base = 0.0, 0.0, 0.0
    sample_frames = sorted(set(range(1, 90, 2)) | {40, 41, 42, 43, 44, 45, 46, 48, 50, 54, 60, 72, 120, 192, 270})
    for f in sample_frames:
        rec = C.glock_recoil_at(float(f))
        glock_outer.location = Vector((
            C.GUN_REST_POS[0] + rec["kick_dx"],
            C.GUN_REST_POS[1],
            C.GUN_REST_POS[2] + 0.004 * (rec["pitch_deg"] / 9.5),
        ))
        glock_outer.rotation_euler = Euler((rx_base, math.radians(-rec["pitch_deg"]), rz_base), "XYZ")
        glock_outer.keyframe_insert("location", frame=f)
        glock_outer.keyframe_insert("rotation_euler", frame=f)

        if slide_mover is not None:
            # Slide moves along local -X of gun_root
            slide_mover.location = Vector((rec["slide_dx"], 0.0, 0.0))
            slide_mover.keyframe_insert("location", frame=f)

    # Hide Glock outside Stage 1 Beat 1A/1B
    for obj in _link_tree_to_col(glock_outer, col):
        _set_visibility_window(obj, 1, 195)

    # ── Ejecting 9mm Brass Shell Casing (Visible right beside slide in Shots F2 & F3!) ──
    casing_obj = _build_brass_casing(col, mats)
    casing_obj.rotation_mode = "XYZ"
    for f in range(42, 196, 2):
        cx, cy, cz, rx, ry, rz = C.shell_casing_world_at(float(f))
        casing_obj.location = Vector((cx, cy, cz))
        casing_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        casing_obj.keyframe_insert("location", frame=f)
        casing_obj.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(casing_obj, C.EV["shell_eject_start"], 192)

    # ── Crisp Short Muzzle Flash (f=42..46 only) ──
    flash_obj = _build_muzzle_flash(col, mats)
    flash_obj.location = Vector((C.GUN_MUZZLE_POS[0] + 0.025, C.GUN_MUZZLE_POS[1], C.GUN_MUZZLE_POS[2]))
    _set_visibility_window(flash_obj, C.EV["gunshot"], C.EV["gunshot"] + 3)

    return {
        "anchor": glock_outer,
        "slide": slide_mover,
        "casing": casing_obj,
        "flash": flash_obj,
    }


def _build_brass_casing(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Clean rimmed 9x19mm brass shell casing (1.5x slight heroic scale for crisp readability in 9:16)."""
    bm = bmesh.new()
    scale_f = 1.65  # Slightly heroic so golden ejecting casing reads clearly like Screenshot 2!
    L = 0.019 * scale_f
    R = 0.00495 * scale_f
    profile = [
        (0.0, 0.0005),
        (0.0, R),
        (0.0014 * scale_f, R),
        (0.0017 * scale_f, R * 0.86),
        (0.0029 * scale_f, R * 0.86),
        (0.0033 * scale_f, R * 0.99),
        (L, R * 0.96),
        (L, R * 0.84),
        (L * 0.25, R * 0.82),
        (L * 0.25, 0.0004),
    ]
    n_seg = 28
    rings = []
    for x_p, r_p in profile:
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            v = bm.verts.new((x_p - 0.5 * L, r_p * math.cos(ang), r_p * math.sin(ang)))
            ring.append(v)
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Brass_9mm_Casing")
    mesh.materials.append(mats["brass_casing"])
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Brass_9mm_Casing", mesh)
    col.objects.link(obj)
    return obj


def _build_muzzle_flash(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Compact star-shaped muzzle flash (only visible 4 frames at gunshot)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=False,
        cap_tris=False,
        segments=12,
        radius1=0.006,
        radius2=0.028,
        depth=0.068,
        matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"),
    )
    for v in bm.verts:
        if v.co.x > 0.0:
            ang = math.atan2(v.co.z, v.co.y)
            spike = 1.0 + 0.42 * math.cos(5.0 * ang)
            v.co.y *= spike
            v.co.z *= spike
    mesh = bpy.data.meshes.new("Muzzle_Flash_9mm")
    mesh.materials.append(mats["muzzle_flash"])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Muzzle_Flash_9mm", mesh)
    col.objects.link(obj)
    obj.visible_shadow = False
    return obj


# ─────────────────────────────────────────────────────────────────────────────
# 2. Clean Round-Nose 9mm Copper Bullet + Shape-Key Mushrooming (Screenshots 3 & 4!)
# ─────────────────────────────────────────────────────────────────────────────

def _create_round_nose_9mm_bullet_mesh(
    name: str,
    mat: bpy.types.Material,
    scale_mult: float = 1.50,
    with_mushroom_keys: bool = False,
) -> bpy.types.Object:
    """
    Create an exact smooth round-curved 9x19mm FMJ copper bullet pointing +X:
      - Origin sits at the NOSE TIP (x=0.0) so impact X coordinates are 0.000mm exact!
      - Rear flat beveled base sits at x = -length.
      - Optional Shape Keys (`Mushroom_Mid`, `Mushroom_Flat`) morph the front half into
        the exact organic flattened copper flower-pancake from @zackdfilms Screenshot 4!
    """
    L = 0.0156 * scale_mult   # Real 9mm FMJ length 15.6mm * heroic macro scale
    R = 0.00451 * scale_mult  # Real 9mm FMJ radius 4.51mm * heroic macro scale

    n_theta = 48
    # Axial stations s in [0.0 (rear base) .. 1.0 (round nose tip)]
    s_vals = [0.0, 0.015, 0.05] + [0.08 + 0.92 * (i / 28.0) for i in range(1, 29)]

    def _profile_radius(s: float) -> tuple[float, float]:
        """Return (x_local, radius) for clean round-nose 9mm FMJ (nose at x=0, base at x=-L)."""
        if s <= 0.015:
            return (-L, R * 0.86)  # Subtle flat heel chamfer (exact Screenshot 3 base!)
        if s <= 0.05:
            u = (s - 0.015) / 0.035
            return (-L * (1.0 - s), R * (0.86 + 0.14 * u))
        if s <= 0.44:
            return (-L * (1.0 - s), R)  # Clean cylindrical bearing surface
        # Smooth tangent round-nose ogive curve (exact Screenshot 3 round curve!)
        u = (s - 0.44) / 0.56
        # Quarter-ellipse smooth curve: r = R * sqrt(1 - u^2)
        r = R * math.sqrt(max(0.0, 1.0 - u * u))
        return (-L * (1.0 - s), max(0.00018 * scale_mult, r))

    bm = bmesh.new()
    rings = []
    # Center base vertex
    v_base_center = bm.verts.new((-L, 0.0, 0.0))
    for s in s_vals:
        x_p, r_p = _profile_radius(s)
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            ring.append(bm.verts.new((x_p, r_p * math.cos(th), r_p * math.sin(th))))
        rings.append(ring)
    v_tip_center = bm.verts.new((0.0, 0.0, 0.0))

    # Base fan
    r_first = rings[0]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((v_base_center, r_first[nj], r_first[j]))
    # Body quads
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_theta):
            nj = (j + 1) % n_theta
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    # Tip fan
    r_last = rings[-1]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((r_last[j], r_last[nj], v_tip_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)

    if with_mushroom_keys:
        sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
        sk_mid = obj.shape_key_add(name="Mushroom_Mid", from_mix=False)
        sk_flat = obj.shape_key_add(name="Mushroom_Flat", from_mix=False)

        for idx, v in enumerate(mesh.vertices):
            co = v.co.copy()
            s = C.clamp(1.0 + co.x / L, 0.0, 1.0)  # 0 at rear base, 1 at nose tip
            rad = math.hypot(co.y, co.z)
            th = math.atan2(co.z, co.y)

            # Organic irregular 5+7 lobe mushroom flower contour (EXACT Screenshot 4!)
            lobe = (
                1.0
                + 0.19 * math.sin(5.0 * th + 0.35)
                + 0.12 * math.cos(7.0 * th - 0.70)
                + 0.09 * math.sin(3.0 * th + 1.10)
            )
            ripple = 0.0005 * scale_mult * math.sin(9.0 * th + s * 10.0)

            # ── Mushroom_Mid (early flattening at Layer 3) ──
            if s > 0.45:
                u = (s - 0.45) / 0.55
                # Nose flattens axially back toward x = -0.22*L and flares 1.48x radially
                new_x = C.lerp(co.x, -0.20 * L, u * 0.65)
                flare = 1.0 + 0.52 * math.sin(u * math.pi * 0.85) * (0.85 + 0.15 * lobe)
                sk_mid.data[idx].co = Vector((new_x, co.y * flare, co.z * flare))
            else:
                sk_mid.data[idx].co = Vector((co.x * 0.90, co.y, co.z))

            # ── Mushroom_Flat (full iconic copper mushroom pancake — Screenshot 4!) ──
            if s <= 0.36:
                # Rear copper shank stays cleanly cylindrical (just slightly compressed axially!)
                new_x = -L * (0.58 - 0.24 * (s / 0.36))
                sk_flat.data[idx].co = Vector((new_x, co.y * 1.03, co.z * 1.03))
            else:
                u = (s - 0.36) / 0.64  # 0 at shank neck -> 1 at smashed front face
                # Flatten front half into a thick irregular pancake pressing right at x ≈ -0.02*L..0.0!
                # Outer rim curls slightly backward like rolled-back copper jacket petals!
                curl_back = -0.14 * L * math.sin(u * math.pi) * (0.4 + 0.6 * u)
                new_x = C.lerp(-0.34 * L, -0.015 * L, math.pow(u, 0.45)) + curl_back + ripple
                # Radial expansion peaks around u=0.68 -> 2.38x diameter with organic lobes!
                bell = math.sin(min(1.0, u * 1.15) * math.pi * 0.78)
                target_r = R * (1.03 + 1.48 * bell * lobe)
                if rad > 1e-6:
                    scale_r = target_r / rad
                    sk_flat.data[idx].co = Vector((new_x, co.y * scale_r, co.z * scale_r))
                else:
                    sk_flat.data[idx].co = Vector((-0.012 * L, 0.0, 0.0))

        sk_basis.value = 1.0
        sk_mid.value = 0.0
        sk_flat.value = 0.0

    return obj


def build_bullets(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Object]:
    """Build Stage 1 clean spinning 9mm bullet + Stage 2 progressive mushrooming 9mm bullet + Beat 6 lodged slug."""
    # 1. Stage 1 clean spinning bullet (Beat 1A..Beat 2 — Shots F2, F3, F5, F6)
    b1 = _create_round_nose_9mm_bullet_mesh("Bullet_9mm_Stage1", mats["copper_clean"], scale_mult=1.55, with_mushroom_keys=False)
    col.objects.link(b1)
    b1.rotation_mode = "XYZ"
    for f in range(40, 515, 3):
        x, y, z, spin = C.stage1_bullet_world_at(float(f))
        b1.location = Vector((x, y, z))
        b1.rotation_euler = Euler((math.radians(spin), 0.0, 0.0), "XYZ")
        b1.keyframe_insert("location", frame=f)
        b1.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(b1, C.EV["gunshot"], 510)

    # 2. Stage 2 progressive mushrooming 9mm bullet (Beat 4 & Beat 5 — Shots F9..F14)
    b2 = _create_round_nose_9mm_bullet_mesh("Bullet_9mm_Stage2_Hero", mats["copper_mushroom"], scale_mult=1.65, with_mushroom_keys=True)
    col.objects.link(b2)
    b2.rotation_mode = "XYZ"
    sks = b2.data.shape_keys.key_blocks
    for f in range(775, 1565, 3):
        st = C.stage2_bullet_state_at(float(f))
        b2.location = Vector((st["x"], st["y"], st["z"]))
        b2.rotation_euler = Euler((math.radians(st["spin_deg"]), 0.0, 0.0), "XYZ")
        b2.keyframe_insert("location", frame=f)
        b2.keyframe_insert("rotation_euler", frame=f)

        sks["Mushroom_Mid"].value = st["mush_mid"] * (1.0 - st["mush_flat"])
        sks["Mushroom_Flat"].value = st["mush_flat"]
        sks["Mushroom_Mid"].keyframe_insert("value", frame=f)
        sks["Mushroom_Flat"].keyframe_insert("value", frame=f)
    _set_visibility_window(b2, 781, 1560)

    # 3. Beat 6 lodged mushroomed slug resting cleanly in front of Target Guy's vest!
    b6 = _create_round_nose_9mm_bullet_mesh("Bullet_9mm_Lodged_Beat6", mats["copper_mushroom"], scale_mult=1.35, with_mushroom_keys=True)
    col.objects.link(b6)
    b6.data.shape_keys.key_blocks["Mushroom_Flat"].value = 1.0
    b6.rotation_mode = "XYZ"
    b6.rotation_euler = Euler((0.0, 0.0, math.radians(-22.0)), "XYZ")
    for f in (1561, 1572, 1588, 1620, 1755, 1920, 2100):
        rec = C.target_body_recoil_at(float(f))
        b6.location = Vector((
            C.TARGET_CHEST_HIT[0] - 0.008 + rec[0],
            C.TARGET_CHEST_HIT[1] - 0.015 + rec[1],
            C.TARGET_CHEST_HIT[2] + rec[2],
        ))
        b6.keyframe_insert("location", frame=f)
    _set_visibility_window(b6, 1570, C.TOTAL_FRAMES)

    return {"stage1": b1, "stage2": b2, "beat6_lodged": b6}


# ─────────────────────────────────────────────────────────────────────────────
# 3. 6-Layer 3D Exploding Vest Stack (Real Radial Tearing + Kevlar Net Cone + Foam)
# ─────────────────────────────────────────────────────────────────────────────

def _build_tearable_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a slightly curved ergonomic vest layer with a high-detail 8-petal polar tear zone
    at the center (Y=0, Z=0). At `Tear = 0.0` it is 100% seamless; at `Tear = 1.0` the 8 jagged
    fabric/Kevlar petals violently peel forward (+X) and outward around a real punched hole!
    """
    n_petals = 8
    r_hole = 0.0175   # Radius of the torn petal star
    r_outer = 0.032   # Outer transition ring

    bm = bmesh.new()

    # Helper for subtle vest curvature along Y (convex toward -X)
    def _curve_x(y: float) -> float:
        return 0.014 * ((y / (0.5 * width_y)) ** 2)

    # 1. Outer solid rectangular frame with octagonal cutout of radius r_outer
    # Build 2 rings: outer square perimeter (16 pts) and circular ring at r_outer (16 pts)
    n_ring = n_petals * 2  # 16 segments around circle
    ring_inner = []
    ring_outer = []
    half_y = 0.5 * width_y
    half_z = 0.5 * height_z

    for i in range(n_ring):
        ang = 2.0 * math.pi * i / n_ring
        ca, sa = math.cos(ang), math.sin(ang)
        yi, zi = r_outer * ca, r_outer * sa
        ring_inner.append(bm.verts.new((_curve_x(yi), yi, zi)))

        # Ray-intersect box [-half_y, half_y] x [-half_z, half_z]
        ty = half_y / max(1e-5, abs(ca))
        tz = half_z / max(1e-5, abs(sa))
        t_box = min(ty, tz)
        yo, zo = t_box * ca, t_box * sa
        ring_outer.append(bm.verts.new((_curve_x(yo), yo, zo)))

    # Mid ring between r_outer and outer edge for smooth curvature
    ring_mid = []
    for i in range(n_ring):
        yi = 0.5 * (ring_inner[i].co.y + ring_outer[i].co.y)
        zi = 0.5 * (ring_inner[i].co.z + ring_outer[i].co.z)
        ring_mid.append(bm.verts.new((_curve_x(yi), yi, zi)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_inner[i], ring_mid[i], ring_mid[ni], ring_inner[ni]))
        bm.faces.new((ring_mid[i], ring_outer[i], ring_outer[ni], ring_mid[ni]))

    # Ring from r_hole to r_outer
    ring_hole = []
    for i in range(n_ring):
        ang = 2.0 * math.pi * i / n_ring
        yh, zh = r_hole * math.cos(ang), r_hole * math.sin(ang)
        ring_hole.append(bm.verts.new((_curve_x(yh), yh, zh)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_hole[i], ring_inner[i], ring_inner[ni], ring_hole[ni]))

    # 2. 8 SEPARATE triangular tear petals attached ONLY at r_hole (so they peel cleanly open!)
    petal_vert_meta: list[tuple[int, float, float]] = []  # (vert_idx, petal_mid_angle, radial_frac)
    bm.verts.ensure_lookup_table()
    for p_idx in range(n_petals):
        i0 = p_idx * 2
        i1 = p_idx * 2 + 1
        i2 = (p_idx * 2 + 2) % n_ring
        a0 = 2.0 * math.pi * i0 / n_ring
        a1 = 2.0 * math.pi * i1 / n_ring
        a2 = 2.0 * math.pi * i2 / n_ring

        # Create petal mid-ring and tip vertices (unmerged between adjacent petals so seams tear!)
        v_h0 = ring_hole[i0]
        v_h1 = ring_hole[i1]
        v_h2 = ring_hole[i2]

        r_m = r_hole * 0.52
        v_m0 = bm.verts.new((_curve_x(r_m * math.cos(a0)), r_m * math.cos(a0), r_m * math.sin(a0)))
        v_m1 = bm.verts.new((_curve_x(r_m * math.cos(a1)), r_m * math.cos(a1), r_m * math.sin(a1)))
        v_m2 = bm.verts.new((_curve_x(r_m * math.cos(a2)), r_m * math.cos(a2), r_m * math.sin(a2)))
        v_tip = bm.verts.new((0.0, 0.0005 * math.cos(a1), 0.0005 * math.sin(a1)))

        bm.faces.new((v_h0, v_m0, v_m1, v_h1))
        bm.faces.new((v_h1, v_m1, v_m2, v_h2))
        bm.faces.new((v_m0, v_tip, v_m1))
        bm.faces.new((v_m1, v_tip, v_m2))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    # Shape Keys: Basis (intact) -> Tear (8 jagged petals peeled violently forward +X and outward!)
    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_tear = obj.shape_key_add(name="Tear", from_mix=False)
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        rad = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if rad < r_hole - 1e-4:
            # Petal interior: peel outward to r_hole + 0.005 and push forward (+X) like blown-open flaps!
            frac = 1.0 - (rad / r_hole)  # 0 at hinge, 1 at center tip
            jagged = 1.0 + 0.25 * math.sin(ang * 5.0 + 0.7)
            push_x = (0.017 * frac + 0.004 * frac * frac) * jagged
            new_r = r_hole + 0.0065 * frac * jagged
            sk_tear.data[idx].co = Vector((co.x + push_x, new_r * math.cos(ang), new_r * math.sin(ang)))
        elif rad < r_outer + 0.005:
            # Surrounding collar bulges forward smoothly along +X
            u = 1.0 - C.clamp((rad - r_hole) / (r_outer - r_hole), 0.0, 1.0)
            sk_tear.data[idx].co = Vector((co.x + 0.009 * u * u, co.y * (1.0 + 0.08 * u), co.z * (1.0 + 0.08 * u)))
        else:
            sk_tear.data[idx].co = co
    sk_basis.value = 1.0
    sk_tear.value = 0.0

    # Real thickness via Solidify + slight Bevel
    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    return obj


def _build_frayed_strands(
    name: str,
    mat: bpy.types.Material,
    n_strands: int,
    seed: int,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create 3D frayed fiber/yarn tufts bursting around a torn bullet hole (scales 0->1 on tear)."""
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.00075
    curve_data.bevel_resolution = 2
    curve_data.materials.append(mat)

    for i in range(n_strands):
        ang = 2.0 * math.pi * (i / n_strands) + 0.31 * math.sin(i * 2.7 + seed)
        r0 = 0.0145 + 0.003 * math.cos(i * 1.9 + seed)
        L = 0.016 + 0.011 * (0.5 + 0.5 * math.sin(i * 3.1 + seed))
        curl = 0.005 * math.cos(i * 4.3 + seed)

        sp = curve_data.splines.new("POLY")
        sp.points.add(3)
        pts = [
            (0.0, r0 * math.cos(ang), r0 * math.sin(ang), 1.0),
            (0.38 * L, (r0 + 0.003) * math.cos(ang), (r0 + 0.003) * math.sin(ang), 0.9),
            (0.76 * L, (r0 + 0.007) * math.cos(ang + 0.14), (r0 + 0.007) * math.sin(ang + 0.14) + curl, 0.55),
            (1.05 * L, (r0 + 0.011) * math.cos(ang + 0.25), (r0 + 0.011) * math.sin(ang + 0.25) + curl * 1.5, 0.18),
        ]
        for k, (px, py, pz, rad_k) in enumerate(pts):
            sp.points[k].co = (px, py, pz, 1.0)
            sp.points[k].radius = rad_k

    obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(obj)
    return obj


def _build_deformable_grid_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    grid_n: int,
    shape_name: str,
    max_depth_x: float,
    cone_radius: float,
    pull_inward: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a high-resolution curved armor panel with a smooth impact deformation Shape Key:
      - Layer 4 (Kevlar 3): sharp impact crater pocket for the mushroomed copper bullet (Screenshot 4!)
      - Layer 5 (Catch Mesh): deep 4.6cm soccer-net trampoline cone + radial pull wrinkles!
      - Layer 6 (Trauma Foam): soft broad cushion depression absorbing the net bulge!
    """
    bm = bmesh.new()
    verts_grid = []
    half_y = 0.5 * width_y
    half_z = 0.5 * height_z
    for iz in range(grid_n + 1):
        row = []
        vz = -half_z + height_z * (iz / grid_n)
        for iy in range(grid_n + 1):
            vy = -half_y + width_y * (iy / grid_n)
            vx = 0.014 * ((vy / half_y) ** 2)
            row.append(bm.verts.new((vx, vy, vz)))
        verts_grid.append(row)

    for iz in range(grid_n):
        for iy in range(grid_n):
            bm.faces.new((
                verts_grid[iz][iy],
                verts_grid[iz][iy + 1],
                verts_grid[iz + 1][iy + 1],
                verts_grid[iz + 1][iy],
            ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_def = obj.shape_key_add(name=shape_name, from_mix=False)

    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_radius:
            u = 1.0 - (r / cone_radius)
            # Smooth trampoline cone profile + subtle star tension folds along warp/weft axes!
            cone = (u ** 1.65)
            fold = 1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi)
            dx = max_depth_x * cone * fold
            # Pull surrounding woven threads inward slightly toward center like a stretched net!
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    return obj


def _build_kevlar_net_overlay_cords(
    parent_panel: bpy.types.Object,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Overlay real 3D warp & weft braided Kevlar cords across Layer 5 (Catch Mesh)
    using matching Net_Stretch Shape Key so the viewer literally sees individual threads
    stretching like a net cone to catch the flattened bullet!
    """
    bm = bmesh.new()
    n_lines = 13
    n_pts = 32
    half_y = 0.5 * width_y * 0.94
    half_z = 0.5 * height_z * 0.94
    half_r = 0.00065

    def _add_cord(pts_3d: list[Vector]) -> None:
        # Extrude thin 4-sided thread tube along polyline
        prev_ring = None
        for idx_p, p in enumerate(pts_3d):
            if idx_p < len(pts_3d) - 1:
                tang = (pts_3d[idx_p + 1] - p).normalized()
            else:
                tang = (p - pts_3d[idx_p - 1]).normalized()
            n1 = Vector((1.0, 0.0, 0.0))
            n2 = tang.cross(n1).normalized()
            ring = [
                bm.verts.new(p + n1 * half_r),
                bm.verts.new(p + n2 * half_r),
                bm.verts.new(p - n1 * half_r),
                bm.verts.new(p - n2 * half_r),
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((prev_ring[k], ring[k], ring[nk], prev_ring[nk]))
            prev_ring = ring

    for i in range(n_lines):
        t = -1.0 + 2.0 * (i / (n_lines - 1))
        # Vertical (weft) cord
        vy = t * half_y
        vx_base = 0.014 * ((vy / (0.5 * width_y)) ** 2) - 0.0032
        pts_v = [Vector((vx_base, vy, -half_z + 2.0 * half_z * (k / (n_pts - 1)))) for k in range(n_pts)]
        _add_cord(pts_v)
        # Horizontal (warp) cord
        vz = t * half_z
        pts_h = []
        for k in range(n_pts):
            yy = -half_y + 2.0 * half_y * (k / (n_pts - 1))
            xx = 0.014 * ((yy / (0.5 * width_y)) ** 2) - 0.0035
            pts_h.append(Vector((xx, yy, vz)))
        _add_cord(pts_h)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("L5_KevlarNet_3DCords")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("L5_KevlarNet_3DCords", mesh)
    col.objects.link(obj)
    obj.parent = parent_panel

    sk_b = obj.shape_key_add(name="Basis", from_mix=False)
    sk_s = obj.shape_key_add(name="Net_Stretch", from_mix=False)
    cone_r = 0.088
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_r:
            u = 1.0 - (r / cone_r)
            dx = 0.048 * (u ** 1.65) * (1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi))
            radial_pull = 1.0 - 0.18 * (u * (1.0 - 0.55 * u))
            sk_s.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_s.data[idx].co = co
    sk_b.value = 1.0
    sk_s.value = 0.0
    return obj


def build_stage2_vest_layers(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """Build all 6 animated 3D bulletproof vest layers + frayed fiber tufts in Stage 2."""
    ox, oy, oz = C.STAGE2_ORIGIN
    layers: list[bpy.types.Object] = []
    strands_list: list[bpy.types.Object] = []
    net_cords: bpy.types.Object | None = None

    for idx, spec in enumerate(C.LAYER_SPECS):
        key = spec["key"]
        mat = mats[spec["kind"]]
        w_y, h_z, thick = spec["width_y"], spec["height_z"], spec["thickness"]

        if idx in (0, 1, 2):
            panel = _build_tearable_panel(key, mat, w_y, h_z, thick, col)
            strand_mat = mats["nylon"] if idx == 0 else mats["kevlar_strand"]
            strands = _build_frayed_strands(f"{key}_FrayedStrands", strand_mat, 22 if idx > 0 else 16, idx + 11, col)
            strands.parent = panel
            strands.location = Vector((0.0, 0.0, 0.0))
            strands_list.append(strands)
        elif idx == 3:
            # Layer 4: Kevlar 3 — hero mushroom impact crater pocket (Screenshot 4!)
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=48,
                shape_name="Dent_Impact", max_depth_x=0.022, cone_radius=0.056, pull_inward=0.10, col=col,
            )
            strands_list.append(None)
        elif idx == 4:
            # Layer 5: Dense Kevlar Catch Mesh — deep 4.8cm trampoline net cone!
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=52,
                shape_name="Net_Stretch", max_depth_x=0.048, cone_radius=0.088, pull_inward=0.18, col=col,
            )
            net_cords = _build_kevlar_net_overlay_cords(panel, mats["kevlar_strand"], w_y, h_z, col)
            strands_list.append(None)
        else:
            # Layer 6: Soft EVA Trauma Foam Pad — broad soft cushion depression!
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=44,
                shape_name="Foam_Cushion", max_depth_x=0.018, cone_radius=0.072, pull_inward=0.04, col=col,
            )
            strands_list.append(None)

        layers.append(panel)

        # Animate X separation (Beat 3 open -> Beat 4/5 cutaway spacing)
        for f in sorted(set(range(510, 795, 5)) | {511, 525, 600, 615, 720, 735, 785, 1560}):
            lx = C.layer_world_x_at(idx, float(f))
            panel.location = Vector((lx, oy, oz))
            panel.keyframe_insert("location", frame=f)

        _set_visibility_window(panel, 511, 1560)
        if strands_list[idx] is not None:
            _set_visibility_window(strands_list[idx], 781, 1560)
        if idx in (0, 1, 2):
            # Temporarily hide front 3 layers during Beat 4C_mushroom_cu (f=1081..1200)
            # for a 100% unobstructed hero macro of the mushroomed bullet on Layer 4 (Shot F12)
            _set_vis_constant(panel, True, 1081)
            _set_vis_constant(panel, False, 1201)
            if strands_list[idx] is not None:
                _set_vis_constant(strands_list[idx], True, 1081)
                _set_vis_constant(strands_list[idx], False, 1201)

    if net_cords is not None:
        _set_visibility_window(net_cords, 511, 1560)

    # Animate Shape Keys (line-wise tearing L1->L2->L3, dent L4, net stretch L5, foam cushion L6)
    anim_frames = sorted(
        set(range(780, 1561, 4))
        | {511, 600, 720, 825, 845, 860, 900, 930, 945, 990, 1025, 1045, 1085, 1150, 1185, 1205, 1310, 1395, 1445, 1490, 1560}
    )
    for f in anim_frames:
        st = C.stage2_bullet_state_at(float(f))

        # Layers 1, 2, 3 tears + frayed strands scaling in cleanly
        for i, key_name in ((0, "tear_l1"), (1, "tear_l2"), (2, "tear_l3")):
            val = st[key_name]
            sk = layers[i].data.shape_keys.key_blocks["Tear"]
            sk.value = val
            sk.keyframe_insert("value", frame=f)
            if strands_list[i] is not None:
                sc = max(0.001, val)
                strands_list[i].scale = Vector((sc, sc, sc))
                strands_list[i].keyframe_insert("scale", frame=f)

        # Layer 4 mushroom impact crater
        sk4 = layers[3].data.shape_keys.key_blocks["Dent_Impact"]
        sk4.value = st["dent_l4"]
        sk4.keyframe_insert("value", frame=f)

        # Layer 5 Kevlar net cone stretch + 3D braided overlay cords
        sk5 = layers[4].data.shape_keys.key_blocks["Net_Stretch"]
        sk5.value = st["net_stretch"]
        sk5.keyframe_insert("value", frame=f)
        if net_cords is not None:
            sk5c = net_cords.data.shape_keys.key_blocks["Net_Stretch"]
            sk5c.value = st["net_stretch"]
            sk5c.keyframe_insert("value", frame=f)

        # Layer 6 Trauma Foam cushion compression
        sk6 = layers[5].data.shape_keys.key_blocks["Foam_Cushion"]
        sk6.value = st["foam_dent"]
        sk6.keyframe_insert("value", frame=f)

    return {
        "layers": layers,
        "strands": strands_list,
        "net_cords": net_cords,
    }


def build_all_hero_props(mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    col = bpy.data.collections.get("Hero_Props") or bpy.data.collections.new("Hero_Props")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    glock = build_hero_glock(col, mats)
    bullets = build_bullets(col, mats)
    stage2 = build_stage2_vest_layers(col, mats)
    return {
        "glock": glock,
        "bullets": bullets,
        "stage2": stage2,
    }
