"""hero_target_gear.py — Zero-Clip Buff-Leather Cross-Belts, Brass Plate & Scuffed Boots with Stacked Heel & Welt (<= 335 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj is not None and col not in obj.users_collection:
        col.objects.link(obj)
    if obj is not None and parent is not None:
        obj.parent = parent
    return obj


def mesh_obj(
    name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = False,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _add_pre_armature_displace(obj: Any, vg_name: str, weights: list[tuple[int, float]], strength: float) -> None:
    """Insert a vertex-group inward DISPLACE modifier strictly BEFORE ARMATURE (zero post-pose bleed)."""
    if not weights:
        return
    vg = obj.vertex_groups.get(vg_name) or obj.vertex_groups.new(name=vg_name)
    for idx, w in weights:
        vg.add([idx], w, "REPLACE")
    mod = obj.modifiers.new(vg_name, type="DISPLACE")
    mod.vertex_group, mod.strength, mod.mid_level = vg_name, strength, 0.0
    arm_idx = next((i for i, m in enumerate(obj.modifiers) if m.type == "ARMATURE"), -1)
    if arm_idx >= 0 and hasattr(obj.modifiers, "move"):
        obj.modifiers.move(len(obj.modifiers) - 1, arm_idx)


def mask_and_shrink_trousers_for_boots(pants: Any, body: Any) -> None:
    """Delete concealed trouser faces inside boots/gaiters (z<0.362) & pre-armature tuck cuff -16mm (ZERO white poke)."""
    if pants is not None:
        bm = bmesh.new()
        bm.from_mesh(pants.data)
        del_faces = [f for f in bm.faces if all(v.co.z < 0.362 for v in f.verts)]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(pants.data)
            pants.data.update()
        bm.free()
        tuck = [(v.index, max(0.0, min(1.0, (0.408 - v.co.z) / 0.048))) for v in pants.data.vertices if v.co.z <= 0.408]
        _add_pre_armature_displace(pants, "BootCuff_Tuck", tuck, -0.016)
    if body is not None:
        leg_w = [(v.index, max(0.0, min(1.0, (0.42 - v.co.z) / 0.05))) for v in body.data.vertices if v.co.z <= 0.42]
        _add_pre_armature_displace(body, "BootLeg_Shrink", leg_w, -0.015)


def _sample_rest_face_weights(bvh_s: BVHTree, src_obj: Any, pt: Vector, allowed_substr: tuple[str, ...] | None = None) -> dict[str, float]:
    """Smooth inverse-distance interpolated bone weights from rest-pose `src_obj` (for lower-leg gaiters)."""
    _, _, fidx, _ = bvh_s.find_nearest(pt)
    if fidx is None or fidx >= len(src_obj.data.polygons):
        return {}
    src_verts, src_names = src_obj.data.vertices, [g.name for g in src_obj.vertex_groups]
    acc: dict[str, float] = {}
    w_sum = 0.0
    for vi in src_obj.data.polygons[fidx].vertices:
        sv = src_verts[vi]
        inv_d = 1.0 / max(1e-4, (sv.co - pt).length)
        for ge in sv.groups:
            if ge.weight <= 1e-4:
                continue
            gname = src_names[ge.group]
            if allowed_substr is not None and not any(tok in gname for tok in allowed_substr):
                continue
            acc[gname] = acc.get(gname, 0.0) + ge.weight * inv_d
            w_sum += ge.weight * inv_d
    return {k: v / w_sum for k, v in acc.items()} if w_sum > 1e-6 else {}


def _bind_garment_rest_weights(
    obj: Any, src_obj: Any, rig: Any, offset_m: float, thick_m: float,
    bevel_m: float = 0.0010, allowed_substr: tuple[str, ...] | None = None,
    use_shrinkwrap: bool = False, wrap_mode: str = "OUTSIDE_SURFACE",
) -> None:
    """Bind leather gaiters via rest-pose bone weights + ARMATURE + SOLIDIFY + BEVEL."""
    _ = (offset_m, use_shrinkwrap, wrap_mode)
    for vg in src_obj.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    bm_s = bmesh.new()
    bm_s.from_mesh(src_obj.data)
    bvh_s = BVHTree.FromBMesh(bm_s)
    for v in obj.data.vertices:
        for gname, wval in _sample_rest_face_weights(bvh_s, src_obj, v.co, allowed_substr).items():
            obj.vertex_groups[gname].add([v.index], wval, "REPLACE")
    bm_s.free()
    obj.modifiers.new("RigArmature", type="ARMATURE").object = rig
    if thick_m > 0.0:
        sol = obj.modifiers.new("LeatherThick", type="SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim = thick_m, 1.0, True
    if bevel_m > 0.0:
        bv = obj.modifiers.new("EdgeBevel", type="BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_m, 2, "ANGLE", math.radians(38.0)
    SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)


def _project_pt(bvh: BVHTree, origin: Vector, direction: Vector, fallback: Vector) -> tuple[Vector, Vector]:
    hit, nrm, _, _ = bvh.ray_cast(origin, direction, 0.85)
    if hit is not None:
        n_out = nrm.normalized() if nrm.length > 1e-4 else -direction.normalized()
        if n_out.dot(direction) > 0.0:
            n_out = -n_out
        return hit, n_out
    return fallback, -direction.normalized()


def build_fitted_redcoat_harness(col: Any, rig: Any, shirt: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Delegate smooth taut buff-leather belt & rigid brass plate harness to `hero_target_belts.py`."""
    import hero_target_belts as TBELTS

    return TBELTS.build_fitted_redcoat_harness(col, rig, shirt, mats)




def _add_anatomical_boot_sole(bm_sole: Any, fx: float, mat_idx: int = 0) -> None:
    """Distinct 18th-century stacked block heel, recessed arch waist & tapered projecting leather sole welt."""
    def _bev_box(ctr: tuple[float, float, float], sz: tuple[float, float, float], bev: float) -> None:
        rs = bmesh.ops.create_cube(bm_sole, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
        svs = set(rs["verts"])
        bmesh.ops.bevel(bm_sole, geom=[e for e in bm_sole.edges if e.verts[0] in svs and e.verts[1] in svs], offset=bev, segments=2, affect="EDGES")

    # 1. Distinct 30mm tall stacked block heel (z in [-0.024, +0.006]) with clear arch cutout ahead of y=-0.046
    _bev_box((fx, -0.009, -0.009), (0.084, 0.074, 0.030), 0.0030)
    # 2. Recessed arch waist bridge (raised 18mm above heel & sole bottoms so block-heel silhouette pops!)
    _bev_box((fx, -0.070,  0.000), (0.062, 0.056, 0.012), 0.0022)
    # 3. Tapered oval heavy leather forefoot sole (z in [-0.022, -0.003]) + projecting stitched welt rim (+5mm wider!)
    n_c = 20
    for z_lo, z_hi, rx, ry, yc in ((-0.022, -0.004, 0.048, 0.078, -0.160), (-0.005, 0.005, 0.054, 0.084, -0.160)):
        r_bot, r_top = [], []
        for ic in range(n_c):
            ang = 2.0 * math.pi * ic / float(n_c)
            # Slightly narrower rounded toe at -Y, fuller ball of foot near mid-sole
            toe_pinch = 0.84 + 0.16 * max(0.0, math.sin(ang))
            px = fx + rx * toe_pinch * math.cos(ang)
            py = yc + ry * math.sin(ang)
            r_bot.append(bm_sole.verts.new((px, py, z_lo)))
            r_top.append(bm_sole.verts.new((px, py, z_hi)))
        for ic in range(n_c):
            ic2 = (ic + 1) % n_c
            bm_sole.faces.new((r_bot[ic], r_bot[ic2], r_top[ic2], r_top[ic])).material_index = mat_idx
        bm_sole.faces.new(r_bot[::-1]).material_index = mat_idx
        bm_sole.faces.new(r_top).material_index = mat_idx
    for f in bm_sole.faces:
        f.material_index = mat_idx


def build_rigged_leather_gaiters(col: Any, rig: Any, pants: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Scuffed dark leather military boots/gaiters with rolled cuff, ankle strap, brass buttons & distinct heel/welt."""
    bm_p = bmesh.new()
    bm_p.from_mesh(pants.data)
    bvh_p = BVHTree.FromBMesh(bm_p)
    bm, bm_sole = bmesh.new(), bmesh.new()
    n_c = 24
    z_levels = (0.086, 0.128, 0.176, 0.226, 0.274, 0.320, 0.358, 0.376, 0.392, 0.378)
    flares = (0.0070, 0.0068, 0.0070, 0.0072, 0.0075, 0.0078, 0.0082, 0.0148, 0.0168, 0.0138)
    for side in ("L", "R"):
        sgn = 1.0 if side == "L" else -1.0
        b_lo, b_hi = rig.data.bones.get(f"lowerleg02.{side}"), rig.data.bones.get(f"lowerleg01.{side}")
        if b_lo is None or b_hi is None:
            continue
        p0, p1 = b_lo.tail_local, b_hi.head_local
        rings = []
        for zz, fl in zip(z_levels, flares):
            u = max(0.0, min(1.0, (zz - p0.z) / max(1e-4, p1.z - p0.z)))
            ctr = p0.lerp(p1, u)
            row = []
            for ic in range(n_c):
                ang = 2.0 * math.pi * ic / float(n_c)
                d_out = Vector((math.cos(ang), math.sin(ang), 0.0))
                hit, _ = _project_pt(bvh_p, ctr + d_out * 0.22, -d_out, ctr + d_out * 0.058)
                row.append(bm.verts.new(hit + d_out * fl))
            rings.append(row)
        for iz in range(len(rings) - 1):
            for ic in range(n_c):
                ic2 = (ic + 1) % n_c
                bm.faces.new((rings[iz][ic], rings[iz][ic2], rings[iz + 1][ic2], rings[iz + 1][ic])).material_index = 0
        # 5 antique brass gaiter buttons down outer calf seam
        for ib in range(5):
            zz = 0.145 + ib * 0.052
            u = max(0.0, min(1.0, (zz - p0.z) / max(1e-4, p1.z - p0.z)))
            ctr = p0.lerp(p1, u)
            d_side = Vector((sgn, -0.18, 0.0)).normalized()
            hit, _ = _project_pt(bvh_p, ctr + d_side * 0.22, -d_side, ctr + d_side * 0.062)
            rb = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0055, matrix=Matrix.Translation(hit + d_side * 0.0108))
            bvs = set(rb["verts"])
            for f in bm.faces:
                if all(v in bvs for v in f.verts):
                    f.material_index = 1
        bf, bt = rig.data.bones.get(f"foot.{side}"), rig.data.bones.get(f"toe1-1.{side}")
        if bf is not None and bt is not None:
            _add_anatomical_boot_sole(bm_sole, 0.5 * (bf.head_local.x + bt.head_local.x), mat_idx=0)
    bm_p.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gaiters = mesh_obj("Hero_Target_Redcoat_Gaiters", bm, col, [mats["leather_gear"], mats["redcoat_brass"]], parent=rig, smooth=True)
    _bind_garment_rest_weights(
        gaiters, pants, rig, offset_m=0.0, thick_m=0.0038, bevel_m=0.0008,
        allowed_substr=("lowerleg", "upperleg", "foot"), use_shrinkwrap=False,
    )
    bmesh.ops.recalc_face_normals(bm_sole, faces=bm_sole.faces)
    sole_mat = mats.get("boot_sole_welt") or mats["leather_gear"]
    soles = mesh_obj("Hero_Target_Redcoat_BootSoles", bm_sole, col, [sole_mat], parent=rig, smooth=False)
    for bn in ("foot.L", "foot.R"):
        soles.vertex_groups.new(name=bn)
    for v in soles.data.vertices:
        soles.vertex_groups["foot.L" if v.co.x >= 0.0 else "foot.R"].add([v.index], 1.0, "REPLACE")
    soles.modifiers.new("RigArmature", type="ARMATURE").object = rig
    SA.keyframe_visibility(soles, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)
    return gaiters, soles
