"""hero_target_deck.py — Enemy Warship Deck, 4-Sided Dark-Oak Shattered Breach, Broken Handrails & PBR Mast/Shrouds (<= 285 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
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


def _uv_box_oak(bm: Any, uv_scale: float = 0.50) -> None:
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            c = lp.vert.co
            u, v = (c.z, c.y) if ax >= ay and ax >= az else ((c.z, c.x) if ay >= az else (c.y, c.x))
            lp[uv_l].uv = (u * uv_scale, v * uv_scale)


def _add_jagged_stub(
    bm: Any, p0: Vector, direction: Vector, length: float, width: float, thick: float,
    seed: int, outer_idx: int = 0, split_idx: int = 1, wall_normal: Vector | None = None,
    blocky_step: bool = False,
) -> None:
    """Fractured oak plank/rail stub: exterior hull faces ALWAYS dark oak (`outer_idx`); raw oak ONLY on torn tips!"""
    d = direction.normalized()
    wn = (wall_normal or Vector((0.0, 1.0, 0.0))).normalized()
    n2 = wn - d * wn.dot(d)
    if n2.length < 1e-4:
        n2 = Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.9 else Vector((0.0, 0.0, 1.0))
    n2.normalize()  # Thickness axis across hull wall (camera-facing front/back = +/-n2!)
    n1 = d.cross(n2).normalized()  # Plank width/height axis parallel to hull face

    n_s, n_w = 5, 6
    front_g, back_g = [], []
    # Quantized blocky/stepped shear profiles for authentic snapped heavy oak beams (zero uniform pointed triangles!)
    step_profiles = (
        (0.08, 0.10, 0.72, 0.76, 0.70, 0.28, 0.24),
        (0.84, 0.80, 0.34, 0.30, 0.32, 0.06, 0.04),
        (0.22, 0.26, 0.24, 0.62, 0.66, 0.60, 0.12),
        (0.56, 0.52, 0.48, 0.14, 0.12, 0.44, 0.42),
        (0.10, 0.48, 0.50, 0.88, 0.84, 0.32, 0.28),
    )
    prof = step_profiles[seed % len(step_profiles)]
    for ix in range(n_s + 1):
        u = ix / float(n_s)
        row_f, row_b = [], []
        for iw in range(n_w + 1):
            v = iw / float(n_w) - 0.5
            if blocky_step:
                tooth = prof[iw]
                jag = (0.42 * length * tooth) if ix == n_s else ((0.22 * length * tooth) if ix == n_s - 1 else 0.0)
                taper_w = 1.0 - 0.03 * u
                taper_t = 1.0 - (0.14 * (u ** 2) if ix >= n_s - 1 else 0.03 * u)
            else:
                tooth = 0.20 + 0.80 * abs(math.sin(iw * 2.15 + seed * 1.73) * math.cos(iw * 1.1 - seed * 0.9))
                jag = (0.58 * length * tooth) if ix == n_s else ((0.18 * length * tooth) if ix == n_s - 1 else 0.0)
                taper_w = 1.0 - 0.14 * (u ** 1.4)
                taper_t = 1.0 - (0.38 * (u ** 2.2) if ix >= n_s - 1 else 0.06 * u)
            dist = u * length + jag
            shear_y = 0.018 * (u ** 2) * math.sin(iw * 1.9 + seed)
            pt = p0 + d * dist + n1 * (v * width * taper_w) + n2 * shear_y
            ht = 0.5 * thick * taper_t
            row_f.append(bm.verts.new(pt - n2 * ht))
            row_b.append(bm.verts.new(pt + n2 * ht))
        front_g.append(row_f)
        back_g.append(row_b)

    for ix in range(n_s):
        for iw in range(n_w):
            # Camera-facing & outer hull faces ALWAYS dark weathered oak (muted split wood ONLY on sheared end-grain!)
            bm.faces.new((front_g[ix][iw], front_g[ix + 1][iw], front_g[ix + 1][iw + 1], front_g[ix][iw + 1])).material_index = outer_idx
            bm.faces.new((back_g[ix][iw + 1], back_g[ix + 1][iw + 1], back_g[ix + 1][iw], back_g[ix][iw])).material_index = outer_idx
    for ix in range(n_s):
        mi_side = split_idx if ix == n_s - 1 else outer_idx
        bm.faces.new((back_g[ix][0], back_g[ix + 1][0], front_g[ix + 1][0], front_g[ix][0])).material_index = mi_side
        bm.faces.new((front_g[ix][-1], front_g[ix + 1][-1], back_g[ix + 1][-1], back_g[ix][-1])).material_index = mi_side
    for iw in range(n_w):
        bm.faces.new((front_g[0][iw], front_g[0][iw + 1], back_g[0][iw + 1], back_g[0][iw])).material_index = outer_idx
        bm.faces.new((back_g[-1][iw], back_g[-1][iw + 1], front_g[-1][iw + 1], front_g[-1][iw])).material_index = split_idx


def _add_bevel_box(bm: Any, ctr: tuple[float, float, float], sz: tuple[float, float, float], bev: float = 0.008) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    vs = set(res["verts"])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs], offset=bev, segments=2, affect="EDGES")


def _add_cyl_uv_spar(
    bm: Any, p0: Vector, p1: Vector, r0: float, r1: float, segs: int, mat_idx: int, u_rep: float = 2.0, v_scale: float = 0.55,
) -> None:
    """Create a tapered cylindrical wooden mast/yardarm spar with true cylindrical UVs for 2K timber PBR."""
    uv_l = bm.loops.layers.uv.verify()
    axis = p1 - p0
    length = max(1e-4, axis.length)
    d = axis / length
    up = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    n1 = d.cross(up).normalized()
    n2 = d.cross(n1).normalized()
    n_len = 8
    rings = []
    for iz in range(n_len + 1):
        u = iz / float(n_len)
        rr = r0 + (r1 - r0) * u
        ctr = p0 + axis * u
        rings.append([bm.verts.new(ctr + (n1 * math.cos(2.0 * math.pi * ic / segs) + n2 * math.sin(2.0 * math.pi * ic / segs)) * rr) for ic in range(segs)])
    for iz in range(n_len):
        v0, v1 = (iz / float(n_len)) * length * v_scale, ((iz + 1) / float(n_len)) * length * v_scale
        for ic in range(segs):
            ic2 = (ic + 1) % segs
            f = bm.faces.new((rings[iz][ic], rings[iz][ic2], rings[iz + 1][ic2], rings[iz + 1][ic]))
            f.material_index = mat_idx
            u0, u1 = (ic / float(segs)) * u_rep, ((ic + 1) / float(segs)) * u_rep
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    bm.faces.new(rings[0][::-1]).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _add_braided_rope_span(bm: Any, p0: Vector, p1: Vector, r0: float, r1: float, mat_idx: int, n_seg: int = 24, n_rad: int = 10) -> None:
    """Create a 3D twisted braided hemp shroud/ratline rope with dense helical UV mapping along its length."""
    uv_l = bm.loops.layers.uv.verify()
    d = (p1 - p0)
    length = max(1e-4, d.length)
    pts = [p0.lerp(p1, i / float(n_seg - 1)) for i in range(n_seg)]
    rads = [r0 + (r1 - r0) * (i / float(n_seg - 1)) for i in range(n_seg)]
    before = len(bm.faces)
    BVFX._add_tube_along(bm, pts, rads, n_rad=n_rad, twist=0.18)
    for idx_f, f in enumerate(list(bm.faces)[before:]):
        f.material_index = mat_idx
        seg_i = idx_f // n_rad
        rad_j = idx_f % n_rad
        v0, v1 = (seg_i / float(n_seg - 1)) * length * 5.2, ((seg_i + 1) / float(n_seg - 1)) * length * 5.2
        u0, u1 = rad_j / float(n_rad), (rad_j + 1) / float(n_rad)
        for lp, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
            lp[uv_l].uv = uv


def build_enemy_warship_deck(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Wide enemy warship gun-deck with 4-sided dark-oak shattered breach, broken handrails & PBR mast/shrouds."""
    oak = mats.get("oak_deck") or mats.get("target_wood")
    bul = mats.get("oak_bulwark") or mats.get("oak_carriage") or oak
    raw_wood = mats.get("raw_split_wood") or mats.get("target_wood") or oak
    mast_wood = mats.get("target_mast_wood") or bul
    shroud_rope = mats.get("target_shroud_rope") or mats.get("hemp_rope_uv") or mats.get("hemp_rope")
    iron = mats.get("iron_ball")
    tx, tz = C.TARGET_X, C.TARGET_DECK_Z

    # 1. Wide planked enemy warship gun-deck (top surface at exact world Z = C.TARGET_DECK_Z = -0.660m)
    bm_d = bmesh.new()
    for ip in range(28):
        _add_bevel_box(bm_d, (1.50, -4.20 + ip * 0.28, -0.055), (7.80, 0.265, 0.11), 0.008)
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((1.50, -0.45, -1.22)) @ Matrix.Diagonal((7.70, 7.80, 2.22, 1.0)))
    _uv_box_oak(bm_d, 0.52)
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    deck_obj = _mesh_obj("Env_Target_Deck_Platform", bm_d, col, [oak], parent=env_root, loc=(tx, 0.0, tz))

    # 2A. Main persistent bulwark (rails recessed to -0.96 / +0.97 so jagged broken stubs replace BOTH 90deg ends!)
    bm_b = bmesh.new()
    for ctr, sz in (
        ((-1.64, 2.35, 0.84), (1.58, 0.28, 1.68)),  # Far-left solid bulwark (X: -2.43..-0.85)
        (( 3.14, 2.35, 0.84), (4.56, 0.28, 1.68)),  # Right solid bulwark (X: +0.86..+5.42)
        (( 0.005, 2.35, 0.28), (1.74, 0.28, 0.56)), # Lower hull wall below shattered breach
        ((-1.70, 2.35, 1.72), (1.48, 0.38, 0.10)),  # Cap rail left (stops at -0.96 -> shattered organically)
        (( 3.20, 2.35, 1.72), (4.46, 0.38, 0.10)),  # Cap rail right (starts at +0.97 -> shattered organically)
        (( 1.50, 2.18, 0.08), (7.80, 0.22, 0.16)),  # Waterway deck curb
        ((-1.70, 2.35, 2.18), (1.48, 0.09, 0.09)),  # Top rail left (stops at -0.96 -> ZERO 90deg saw-cut!)
        (( 3.20, 2.35, 2.18), (4.46, 0.09, 0.09)),  # Top rail right (starts at +0.97 -> ZERO 90deg saw-cut!)
    ):
        _add_bevel_box(bm_b, ctr, sz, 0.008)
    for kx in (-1.85, 1.55, 2.95, 4.45):
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((kx, 2.14, 0.56)) @ Matrix.Diagonal((0.18, 0.22, 1.12, 1.0)))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((kx, 2.35, 1.95)) @ Matrix.Diagonal((0.10, 0.10, 0.44, 1.0)))
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Translation((-0.35, 2.14, 0.28)) @ Matrix.Diagonal((0.18, 0.22, 0.56, 1.0)))
    _uv_box_oak(bm_b, 0.50)
    for f in bm_b.faces:
        f.material_index = 0
    for bx_p in (-1.85, 1.55, 2.95, 4.45):
        for bz_p in (0.42, 0.92, 1.42):
            rb = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=8, radius1=0.016, radius2=0.013, depth=0.022,
                                       matrix=Matrix.Translation((bx_p, 2.20, bz_p)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
            bvs = set(rb["verts"])
            for f in bm_b.faces:
                if all(v in bvs for v in f.verts):
                    f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bulwark_obj = _mesh_obj("Env_Target_Warship_Bulwark", bm_b, col, [bul, iron], parent=env_root, loc=(tx, 0.0, tz))

    # 2B. Pre-impact intact bulwark section spanning full breach & rail gap (f=1095..1225)
    bm_in = bmesh.new()
    for ctr, sz in (
        (( 0.005, 2.35, 1.12), (1.74, 0.28, 1.12)),
        (( 0.005, 2.35, 1.72), (1.96, 0.38, 0.10)),
        (( 0.005, 2.35, 2.18), (1.96, 0.09, 0.09)),
        ((-0.35,  2.35, 1.95), (0.10, 0.10, 0.44)),
        (( 0.45,  2.35, 1.95), (0.10, 0.10, 0.44)),
        ((-0.35,  2.14, 0.84), (0.18, 0.22, 0.56)),
    ):
        _add_bevel_box(bm_in, ctr, sz, 0.007)
    _uv_box_oak(bm_in, 0.50)
    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    intact_obj = _mesh_obj("Env_Target_Bulwark_Intact", bm_in, col, [bul], parent=env_root, loc=(tx, 0.0, tz))

    # 2C. Post-impact 4-SIDED jagged dark-oak breach (irregular blocky/stepped fractured oak timber ends on left edge!)
    bm_br = bmesh.new()
    # LEFT edge irregular blocky/stepped snapped oak planks (varied lengths & stepped chunky ends, ZERO uniform triangles!)
    for ip, (zz, ln, dy, dz, sd) in enumerate((
        (0.64, 0.48, -0.02,  0.02, 0), (0.82, 0.24,  0.03, -0.01, 1), (1.00, 0.34, -0.02,  0.03, 2),
        (1.18, 0.15,  0.02, -0.02, 3), (1.36, 0.30, -0.03,  0.02, 4), (1.52, 0.22,  0.02, -0.03, 1), (1.64, 0.44, -0.02, 0.03, 0),
    )):
        _add_jagged_stub(bm_br, Vector((-0.87, 2.35 + dy, zz)), Vector((1.0, dy * 1.2 - 0.08, dz)), ln, 0.178, 0.28, sd, blocky_step=True)
    # RIGHT edge staggered shattered planks jutting -X into hole (convincing 4-sided jagged breach!)
    for ip, (zz, ln, dy, dz) in enumerate((
        (0.64, 0.42,  0.02,  0.02), (0.82, 0.34, -0.03, -0.02), (1.00, 0.26,  0.03,  0.03),
        (1.18, 0.30, -0.02, -0.04), (1.36, 0.24,  0.03,  0.02), (1.52, 0.35, -0.03, -0.03), (1.64, 0.40,  0.02, 0.04),
    )):
        _add_jagged_stub(bm_br, Vector(( 0.88, 2.35 + dy, zz)), Vector((-1.0, dy * 1.4 - 0.14, dz)), ln, 0.175, 0.28, 73 + ip * 5, blocky_step=(ip % 2 == 0))
    # Organically shattered LEFT & RIGHT cap-rail (Z=1.72) AND top handrail (Z=2.18) multi-fang broken ends (ZERO 90deg cuts!)
    for ox, sgn, sd in ((-0.97, 1.0, 29), (0.98, -1.0, 37)):
        _add_jagged_stub(bm_br, Vector((ox, 2.35, 1.72)), Vector((sgn, -0.14,  0.06)), 0.36, 0.11, 0.36, sd)
        _add_jagged_stub(bm_br, Vector((ox, 2.26, 1.73)), Vector((sgn, -0.22, -0.08)), 0.28, 0.08, 0.14, sd + 4)
        _add_jagged_stub(bm_br, Vector((ox, 2.35, 2.18)), Vector((sgn, -0.12,  0.08)), 0.34, 0.09, 0.095, sd + 11)
        _add_jagged_stub(bm_br, Vector((ox, 2.34, 2.15)), Vector((sgn, -0.24, -0.14)), 0.26, 0.055, 0.065, sd + 17)
        _add_jagged_stub(bm_br, Vector((ox, 2.37, 2.21)), Vector((sgn,  0.14,  0.16)), 0.22, 0.045, 0.055, sd + 23)
    # Top-edge downward-bent snapped fangs along upper breach corners (completes 4-sided jagged breach!)
    for ox, dx, ln, sd in ((-0.54, 0.28, 0.22, 83), (-0.34, 0.18, 0.16, 89), (0.58, -0.26, 0.24, 97), (0.36, -0.16, 0.18, 103)):
        _add_jagged_stub(bm_br, Vector((ox, 2.34, 1.70)), Vector((dx, -0.22, -1.0)), ln, 0.14, 0.18, sd)
    # Stepped horizontal snapped oak plank ends along lower breach sill (ZERO upright shark-tooth stakes!)
    for ix_s, (ox, sgn, zz, ln, wd, dy, dz) in enumerate((
        (-0.87,  1.0, 0.52, 0.62, 0.145, -0.02,  0.03),
        (-0.87,  1.0, 0.62, 0.42, 0.130,  0.02, -0.02),
        ( 0.88, -1.0, 0.50, 0.66, 0.145,  0.02,  0.02),
        ( 0.88, -1.0, 0.60, 0.44, 0.130, -0.02, -0.02),
        (-0.26,  1.0, 0.53, 0.28, 0.115, -0.03,  0.04),
        ( 0.28, -1.0, 0.51, 0.30, 0.115,  0.02,  0.03),
    )):
        _add_jagged_stub(bm_br, Vector((ox, 2.35 + dy, zz)), Vector((sgn, -0.10, dz)), ln, wd, 0.27, 61 + ix_s * 7)
    # 2 thicker broken internal ship-frame rib timbers sheared organically at low jagged diagonal angles
    _add_jagged_stub(bm_br, Vector((-0.36, 2.18, 0.46)), Vector(( 0.34, -0.22, 0.90)), 0.15, 0.19, 0.21, 131)
    _add_jagged_stub(bm_br, Vector(( 0.44, 2.24, 0.46)), Vector((-0.38, -0.18, 0.90)), 0.13, 0.18, 0.20, 149)
    _uv_box_oak(bm_br, 0.50)
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    breach_obj = _mesh_obj("Env_Target_Bulwark_Breached", bm_br, col, [bul, raw_wood], parent=env_root, loc=(tx, 0.0, tz))

    # 3. Real 2K PBR weathered-timber warship mast & yardarm (with cylindrical UVs + iron hoops) & 3D braided hemp shrouds + ratlines!
    bm_m = bmesh.new()
    _add_cyl_uv_spar(bm_m, Vector((2.20, 4.10, 0.0)), Vector((2.20, 4.10, 11.6)), 0.24, 0.13, 28, mat_idx=0, u_rep=2.0, v_scale=0.55)
    _add_cyl_uv_spar(bm_m, Vector((-1.10, 4.10, 5.20)), Vector((5.50, 4.10, 5.20)), 0.075, 0.075, 20, mat_idx=0, u_rep=1.5, v_scale=0.65)
    # Forged iron mast-hoop bands around the wooden mast
    for hz in (2.20, 3.15, 4.10, 5.05, 5.35, 6.20):
        rh = bmesh.ops.create_cone(bm_m, cap_ends=False, segments=24, radius1=0.225 - 0.008 * hz, radius2=0.223 - 0.008 * hz, depth=0.055,
                                   matrix=Matrix.Translation((2.20, 4.10, hz)))
        hvs = set(rh["verts"])
        for f in bm_m.faces:
            if all(v in hvs for v in f.verts):
                f.material_index = 2
    # 5 twisted 3D braided hemp shrouds + horizontal ratline rungs between visible port shrouds
    top_p = Vector((2.20, 4.10, 10.6))
    shroud_bases = [Vector((sx, 2.40, 1.72)) for sx in (-0.80, 0.40, 1.60, 3.20, 4.40)]
    for p0 in shroud_bases:
        _add_braided_rope_span(bm_m, p0, top_p, 0.022, 0.018, mat_idx=1, n_seg=28, n_rad=10)
    for ir in range(1, 12):
        u_r = ir * 0.068
        for idx_s in (0, 1):
            ra = shroud_bases[idx_s].lerp(top_p, u_r)
            rb = shroud_bases[idx_s + 1].lerp(top_p, u_r)
            _add_braided_rope_span(bm_m, ra, rb, 0.009, 0.009, mat_idx=1, n_seg=8, n_rad=6)
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    rigging_obj = _mesh_obj("Env_Target_Warship_Rigging", bm_m, col, [mast_wood, shroud_rope, iron], parent=env_root, loc=(tx, 0.0, tz), smooth=True)

    for obj in (deck_obj, bulwark_obj, rigging_obj):
        SA.keyframe_visibility(obj, [(1095, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(intact_obj, [(1095, C.TARGET_IMPACT_F - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(breach_obj, [(C.TARGET_IMPACT_F, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "target_deck": deck_obj, "target_bulwark": bulwark_obj, "target_bulwark_intact": intact_obj,
        "target_bulwark_breach": breach_obj, "target_rigging": rigging_obj,
    }
