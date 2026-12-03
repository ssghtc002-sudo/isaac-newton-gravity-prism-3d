"""
hg_gun_align.py — Handgun +X alignment & universal topological `bmesh` magazine seating
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

from hg_utils import _is_renderable_mesh, _world_bbox_exact


def _align_glock_to_plus_x(root: bpy.types.Object, meshes: list[bpy.types.Object]) -> None:
    """
    Guarantee the imported Glock points muzzle -> +X, top sights -> +Z, grip -> -Z,
    scaled to exact Glock-19 real length (0.192 m) and centered cleanly at world (0,0,0).
    """
    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox_exact(meshes)
    ext = bmax - bmin
    # Map longest axis -> X (length), 2nd longest -> Z (height), thinnest -> Y (width)
    axes = sorted([(ext.x, 0), (ext.y, 1), (ext.z, 2)], reverse=True)
    len_ax = axes[0][1]
    h_ax = axes[1][1]

    basis_map = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    v_len = basis_map[len_ax]
    v_h = basis_map[h_ax]
    v_w = v_h.cross(v_len).normalized()
    root.rotation_mode = "XYZ"
    cur_rot = root.rotation_euler.to_matrix()
    rot_m = Matrix((v_len, v_w, v_h)) @ cur_rot
    root.rotation_euler = rot_m.to_euler("XYZ")
    bpy.context.view_layer.update()

    # Step 1: Ensure slide is ALWAYS on TOP (+Z) and grip points DOWN (-Z).
    bmin, bmax = _world_bbox_exact(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    z_top_thresh = bmax.z - 0.30 * h
    z_bot_thresh = bmin.z + 0.30 * h
    top_xs: list[float] = []
    bot_xs: list[float] = []
    for m in meshes:
        if not _is_renderable_mesh(m):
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

    # Step 2: Ensure grip sits at rear (-X) and muzzle points forward (+X).
    bmin, bmax = _world_bbox_exact(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    mid_x = 0.5 * (bmin.x + bmax.x)
    z_grip_thresh = bmin.z + 0.30 * h
    grip_xs: list[float] = []
    for m in meshes:
        if not _is_renderable_mesh(m):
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

    # Uniform scale to exact Glock-19 length = 0.192 m (preserving any pre-existing root scale factor)
    bmin, bmax = _world_bbox_exact(meshes)
    cur_len = max(1e-4, bmax.x - bmin.x)
    sc = 0.192 / cur_len
    root.scale = Vector((root.scale.x * sc, root.scale.y * sc, root.scale.z * sc))
    bpy.context.view_layer.update()

    # Seat any protruding magazine sub-mesh flush against the magwell BEFORE final world bbox centering!
    _seat_protruding_magazine(meshes)

    # Center exact world bbox at (0, 0, 0) before parenting under glock_outer
    bmin, bmax = _world_bbox_exact(meshes)
    center = 0.5 * (bmin + bmax)
    root.location -= Vector((center.x, center.y, center.z))
    bpy.context.view_layer.update()


def _seat_protruding_magazine(meshes: list[bpy.types.Object]) -> bool:
    """
    Universal topological `bmesh` connected-island magazine seating across ALL `render_meshes`.
    Handles unified single-mesh firearms (e.g. Blendkit P320 `78f8c399` where slide, frame, trigger,
    and magazine are disconnected `bmesh` islands inside 1 `Mesh`), unnamed magazine sub-meshes,
    multi-island magazines (baseplate + separate mag tube), and welded 1-island manifold meshes.
    Slides the protruding magazine upward along the ~14° P320 grip chute (`delta_w = (0.24 * dz, 0, dz)`)
    leaving a crisp `3.5 mm` flush baseplate lip beneath the magwell!
    """
    bpy.context.view_layer.update()
    render_meshes = [m for m in meshes if _is_renderable_mesh(m)]
    if not render_meshes:
        return False

    overall_bmin, overall_bmax = _world_bbox_exact(render_meshes)
    gun_len = max(1e-5, float(overall_bmax.x - overall_bmin.x))
    gun_h = max(1e-5, float(overall_bmax.z - overall_bmin.z))

    mesh_bms: list[tuple[bpy.types.Object, bmesh.types.BMesh]] = []
    all_islands: list[dict[str, Any]] = []

    try:
        for mesh_idx, m in enumerate(render_meshes):
            bm = bmesh.new()
            bm.from_mesh(m.data)
            bm.verts.ensure_lookup_table()
            mesh_bms.append((m, bm))

            mw = m.matrix_world.copy()
            n_verts = len(bm.verts)
            visited = bytearray(n_verts)
            for v0 in bm.verts:
                i0 = v0.index
                if visited[i0]:
                    continue
                visited[i0] = 1
                comp_indices = [i0]
                q_head = 0
                pw0 = mw @ v0.co
                ix0 = ix1 = float(pw0.x)
                iy0 = iy1 = float(pw0.y)
                iz0 = iz1 = float(pw0.z)
                while q_head < len(comp_indices):
                    vi = comp_indices[q_head]
                    q_head += 1
                    v_cur = bm.verts[vi]
                    for e in v_cur.link_edges:
                        v_nb = e.other_vert(v_cur)
                        ni = v_nb.index
                        if not visited[ni]:
                            visited[ni] = 1
                            comp_indices.append(ni)
                            pw = mw @ v_nb.co
                            px, py, pz = float(pw.x), float(pw.y), float(pw.z)
                            if px < ix0:
                                ix0 = px
                            elif px > ix1:
                                ix1 = px
                            if py < iy0:
                                iy0 = py
                            elif py > iy1:
                                iy1 = py
                            if pz < iz0:
                                iz0 = pz
                            elif pz > iz1:
                                iz1 = pz
                all_islands.append(
                    {
                        "id": len(all_islands),
                        "mesh_idx": mesh_idx,
                        "vert_indices": comp_indices,
                        "imin": Vector((ix0, iy0, iz0)),
                        "imax": Vector((ix1, iy1, iz1)),
                    }
                )

        if not all_islands:
            return False

        # Fallback if the entire gun is 1 single welded manifold island: smoothly tuck narrow
        # protruding magazine stick-out below the flared magwell lip (z < bmin.z + 12mm -> bmin.z + 10mm)
        if len(all_islands) == 1:
            m0, bm0 = mesh_bms[0]
            mw0 = m0.matrix_world.copy()
            try:
                inv_mw3 = mw0.to_3x3().inverted()
            except ValueError:
                return False
            z_lip = float(overall_bmin.z) + 0.012
            z_target_floor = float(overall_bmin.z) + 0.010
            x_grip_limit = float(overall_bmin.x) + 0.55 * gun_len
            tucked_verts = 0
            for v in bm0.verts:
                pw = mw0 @ v.co
                if pw.z < z_lip and pw.x < x_grip_limit:
                    u = max(0.0, min(1.0, (float(pw.z) - float(overall_bmin.z)) / 0.012))
                    z_new = z_target_floor + u * (z_lip - z_target_floor)
                    dz_v = z_new - float(pw.z)
                    if dz_v > 1e-6:
                        v.co += inv_mw3 @ Vector((0.24 * dz_v, 0.0, dz_v))
                        tucked_verts += 1
            if tucked_verts > 0:
                bm0.to_mesh(m0.data)
                m0.data.update()
                bpy.context.view_layer.update()
                print(
                    f"[Hero Gun MagSeat] Seated welded 1-island manifold mag stick-out "
                    f"({tucked_verts} verts tucked up to +10.0mm along ~14 deg chute)"
                )
                return True
            return False

        # Primary topological check: bottom magazine / baseplate island(s) (< 55% gun barrel-to-beavertail X length)
        mag_ids: set[int] = set()
        for isl in all_islands:
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            if float(isl["imin"].z) <= float(overall_bmin.z) + 0.002 and isl_dx < 0.55 * gun_len:
                mag_ids.add(isl["id"])

        if not mag_ids:
            return False

        # Include co-axial internal mag-tube/spring islands resting right inside a separate floorplate
        bp_islands = [isl for isl in all_islands if isl["id"] in mag_ids]
        bp_min_x = min(float(isl["imin"].x) for isl in bp_islands)
        bp_max_x = max(float(isl["imax"].x) for isl in bp_islands)
        bp_dx = max(1e-5, bp_max_x - bp_min_x)
        bp_dy = max(float(isl["imax"].y - isl["imin"].y) for isl in bp_islands)

        for isl in all_islands:
            if isl["id"] in mag_ids:
                continue
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            isl_dy = float(isl["imax"].y - isl["imin"].y)
            if (
                isl_dx < 0.55 * gun_len
                and float(isl["imin"].z) <= float(overall_bmin.z) + 0.0065
                and isl_dy <= bp_dy * 1.05
                and float(isl["imin"].x) >= bp_min_x - 0.005
                and float(isl["imax"].x) <= bp_max_x + 0.035
            ):
                mag_ids.add(isl["id"])

        other_grip_zs: list[float] = []
        for isl in all_islands:
            if isl["id"] in mag_ids:
                continue
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            isl_dy = float(isl["imax"].y - isl["imin"].y)
            in_grip_region = float(isl["imax"].z) > float(overall_bmin.z) + 0.20 * gun_h
            is_flared_magwell = (
                float(isl["imin"].z) > float(overall_bmin.z) + 0.007
                and isl_dx > bp_dx * 1.10
                and isl_dy > bp_dy * 1.08
            )
            if in_grip_region or is_flared_magwell:
                other_grip_zs.append(float(isl["imin"].z))

        if not other_grip_zs:
            return False

        non_mag_min_z = min(other_grip_zs)
        if non_mag_min_z - float(overall_bmin.z) <= 0.0045:
            return False

        dz = min(0.022, (non_mag_min_z - 0.0035) - float(overall_bmin.z))
        if dz <= 0.0:
            return False

        delta_w = Vector((0.24 * dz, 0.0, dz))
        islands_by_mesh: dict[int, list[dict[str, Any]]] = {}
        for isl in all_islands:
            if isl["id"] in mag_ids:
                islands_by_mesh.setdefault(int(isl["mesh_idx"]), []).append(isl)

        updated_data_ptrs: set[int] = set()
        for mesh_idx, mesh_isls in islands_by_mesh.items():
            m_obj, bm_obj = mesh_bms[mesh_idx]
            d_ptr = m_obj.data.as_pointer() if hasattr(m_obj.data, "as_pointer") else id(m_obj.data)
            if d_ptr in updated_data_ptrs:
                continue
            updated_data_ptrs.add(d_ptr)
            try:
                delta_local = m_obj.matrix_world.to_3x3().inverted() @ delta_w
            except ValueError:
                continue
            for isl in mesh_isls:
                for vi in isl["vert_indices"]:
                    bm_obj.verts[vi].co += delta_local
            bm_obj.to_mesh(m_obj.data)
            m_obj.data.update()

        bpy.context.view_layer.update()
        print(
            f"[Hero Gun MagSeat] Seated bmesh magazine island(s) by dz=+{dz * 1000.0:.1f}mm "
            f"(dx=+{0.24 * dz * 1000.0:.1f}mm, islands={len(mag_ids)}/{len(all_islands)})"
        )
        return True
    finally:
        for _, bm_cleanup in mesh_bms:
            bm_cleanup.free()
