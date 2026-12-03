"""
hg_gun_slide.py — Handgun slide splitting, 4K PBR preservation, and `-0.034 m` recoil blowback
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_gunmetal import _enrich_gunmetal_contrast
from hg_utils import (
    _has_ancestor_in,
    _is_renderable_mesh,
    _mesh_has_real_pbr_material,
    _world_bbox_exact,
)


def _split_and_style_glock_slide(
    glock_outer: bpy.types.Object,
    meshes: list[bpy.types.Object],
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """
    Create a dedicated `Glock_Slide_Mover` child Empty directly under `glock_outer` (unit-scale aligned +X!)
    and rig/split upper slide geometry for crisp `-0.034 m` recoil blowback, preserving 100% of real 4K PBR UVs.
    """
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    slide_mover.empty_display_type = "PLAIN_AXES"
    slide_mover.empty_display_size = 0.04
    col.objects.link(slide_mover)
    slide_mover.parent = glock_outer
    slide_mover.location = Vector((0.0, 0.0, 0.0))

    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox_exact(meshes)
    z_split = bmin.z + 0.68 * (bmax.z - bmin.z)  # Top 32% = slide + sights

    slide_assigned = 0
    preserved_4k_count = 0
    fallback_styled_count = 0
    slide_candidates: list[bpy.types.Object] = []

    _SLIDE_TOKENS = ("slide", "sight", "ejector", "extractor", "striker", "breech", "optic", "rear_plate")
    _FRAME_TOKENS = (
        "frame", "grip", "trigger", "rail", "mag", "lower", "body",
        "guard", "pin", "catch", "lever", "beavertail", "takedown", "spring", "rod",
    )

    for m in list(meshes):
        if not _is_renderable_mesh(m):
            continue
        low = m.name.lower()
        has_pbr = _mesh_has_real_pbr_material(m)
        mb_min, mb_max = _world_bbox_exact([m])

        is_slide_tok = any(tok in low for tok in _SLIDE_TOKENS)
        is_frame_tok = any(tok in low for tok in _FRAME_TOKENS)
        is_barrel_tok = "barrel" in low

        # Case A: Dedicated slide / sight / ejector / barrel mesh
        if is_slide_tok or is_barrel_tok or (mb_min.z >= z_split - 0.008 and not is_frame_tok):
            if has_pbr:
                preserved_4k_count += 1
            else:
                m.data.materials.clear()
                m.data.materials.append(mats["glock_slide"])
                for p in m.data.polygons:
                    p.material_index = 0
                fallback_styled_count += 1
            if not is_barrel_tok and not is_frame_tok:
                slide_candidates.append(m)

        # Case B: Unified mesh containing BOTH slide and frame -> split cleanly at z_split!
        elif not is_frame_tok and mb_max.z > z_split + 0.008 and mb_min.z < z_split - 0.015:
            bm_slide = bmesh.new()
            bm_frame = bmesh.new()
            bm_src = bmesh.new()
            bm_src.from_mesh(m.data)
            mw = m.matrix_world.copy()
            bm_src.faces.ensure_lookup_table()
            slide_face_ids = set()
            for f in bm_src.faces:
                fc_w = mw @ f.calc_center_median()
                if fc_w.z >= z_split:
                    slide_face_ids.add(f.index)

            if slide_face_ids and len(slide_face_ids) < len(bm_src.faces):
                orig_mats = list(m.data.materials)
                orig_obj_slots = [
                    (i, s.link, s.material)
                    for i, s in enumerate(m.material_slots)
                    if s.link == "OBJECT" and s.material is not None
                ]

                # Build split slide mesh (preserving UVs & original 4K materials!)
                bm_slide.from_mesh(m.data)
                bm_slide.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_slide,
                    geom=[f for f in bm_slide.faces if f.index not in slide_face_ids],
                    context="FACES",
                )
                slide_mesh = bpy.data.meshes.new(f"{m.name}_SlideSplit")
                if has_pbr:
                    # Append ALL original materials BEFORE to_mesh so every face keeps exact 4K UV texture!
                    for orig_mat in orig_mats:
                        slide_mesh.materials.append(orig_mat)
                    bm_slide.to_mesh(slide_mesh)
                    preserved_4k_count += 1
                else:
                    for f in bm_slide.faces:
                        f.material_index = 0
                    slide_mesh.materials.append(mats["glock_slide"])
                    bm_slide.to_mesh(slide_mesh)
                    for p in slide_mesh.polygons:
                        p.use_smooth = True
                    fallback_styled_count += 1

                slide_obj = bpy.data.objects.new(f"{m.name}_SlideSplit", slide_mesh)
                col.objects.link(slide_obj)
                if has_pbr and orig_obj_slots:
                    for slot_idx, link_mode, slot_mat in orig_obj_slots:
                        if slot_idx < len(slide_obj.material_slots):
                            slide_obj.material_slots[slot_idx].link = link_mode
                            slide_obj.material_slots[slot_idx].material = slot_mat
                slide_obj.parent = slide_mover
                slide_obj.matrix_world = mw

                # Rebuild lower frame mesh in-place (preserving original 4K materials & UVs!)
                bm_frame.from_mesh(m.data)
                bm_frame.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_frame,
                    geom=[f for f in bm_frame.faces if f.index in slide_face_ids],
                    context="FACES",
                )
                if has_pbr:
                    bm_frame.to_mesh(m.data)
                else:
                    for f in bm_frame.faces:
                        f.material_index = 0
                    m.data.materials.clear()
                    m.data.materials.append(mats["glock_polymer"])
                    bm_frame.to_mesh(m.data)
                    for p in m.data.polygons:
                        p.use_smooth = True
                slide_assigned += 1
            else:
                if has_pbr:
                    preserved_4k_count += 1
                else:
                    m.data.materials.clear()
                    m.data.materials.append(mats["glock_polymer"])
                    for p in m.data.polygons:
                        p.material_index = 0
                    fallback_styled_count += 1

            bm_slide.free()
            bm_frame.free()
            bm_src.free()

        # Case C: Lower frame / grip / trigger / picatinny rail / magazine mesh
        else:
            if has_pbr:
                preserved_4k_count += 1
            else:
                m.data.materials.clear()
                m.data.materials.append(mats["glock_polymer"])
                for p in m.data.polygons:
                    p.material_index = 0
                fallback_styled_count += 1

    # Re-parent dedicated slide meshes cleanly to slide_mover (skipping children of already-selected slide parts)
    slide_cand_set = set(slide_candidates)
    for m in slide_candidates:
        if _has_ancestor_in(m, slide_cand_set):
            continue
        mw = m.matrix_world.copy()
        m.parent = slide_mover
        m.matrix_world = mw
        slide_assigned += 1

    # Enrich gunmetal contrast & clamp minimum roughness (>= 0.34) across slide + frame
    all_styled_meshes = list(meshes) + [c for c in slide_mover.children if _is_renderable_mesh(c)]
    _enrich_gunmetal_contrast(all_styled_meshes)

    print(
        f"[Hero Handgun] Preserved 4K PBR materials on {preserved_4k_count} mesh(es), "
        f"fallback-styled {fallback_styled_count} untextured mesh(es), "
        f"rigged {slide_assigned} animated slide part(s)."
    )
    return slide_mover

