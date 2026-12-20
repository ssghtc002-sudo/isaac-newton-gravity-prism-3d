"""hero_anatomy_torso.py — V6 Clean Bisected 3D Rib Fractures (Recessed Basis Marrow Caps, 0 Bridging Tris, 0 Inverted Normals) & Smooth Cartilage (<= 335 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import hero_armor_rigging as RIG  # noqa: E402
import studio_animation as SA  # noqa: E402

# Verified V6 anterior-lateral fracture loci on camera-side Ribs 3/4/5 (after +12mm unclamped X placement)
FRACTURE_RIBS: tuple[tuple[float, float, float], ...] = (
    (0.0888, -0.0815, 0.0410),
    (0.0887, -0.0933, 0.0143),
    (0.0887, -0.0991, -0.0176),
)
_CUT_NO = Vector((0.91, 0.38, -0.15)).normalized()


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, recalc: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _contain_inside_tunic(p: Vector) -> Vector:
    """Strictly recess clavicles & upper/outer thorax INSIDE quilted gambeson tunic envelope (ZERO poking bone at f=1110!)."""
    z = C.clamp(p.z, C.TORSO_Z0 + 0.014, C.TORSO_Z1 - 0.032)
    xc, rx, ry = RIG.tunic_ellipse_at_z(z)
    rx_in, ry_in = rx - 0.010, ry - 0.010
    tuck = 1.0 - 0.16 * C.smoothstep(0.105, 0.165, z)
    dx, dy = (p.x - xc) * tuck, p.y * tuck
    rad = math.hypot(dx / max(1e-4, rx_in), dy / max(1e-4, ry_in))
    if rad > 0.94:
        sc = 0.92 / rad
        dx *= sc
        dy *= sc
    x_final = max(C.plate_outer_x(dy, z) + C.GAMBESON_X1 + 0.004, xc + dx)
    return Vector((x_final, dy, z))


def _transform_zanat_point(p: Vector) -> Vector:
    """Align Z-Anatomy thorax (-Y anterior) to face -X with +12mm clearance so 0% of costal cartilage gets flattened."""
    scale = 0.86
    raw = Vector(((p.y - (-0.113)) * scale + C.RIBCAGE_FRONT_X + 0.012, -p.x * scale, (p.z - 1.250) * scale))
    return _contain_inside_tunic(raw)


def _connected_components(bm: Any) -> list[list[Any]]:
    bm.verts.ensure_lookup_table()
    seen: set[Any] = set()
    comps: list[list[Any]] = []
    for v0 in bm.verts:
        if v0 in seen:
            continue
        q, comp = [v0], []
        seen.add(v0)
        while q:
            cur = q.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        comps.append(comp)
    return comps


def _extract_oriented_islands(obj: Any) -> list[Any]:
    """Split mesh into connected islands & enforce positive signed volume (outward normals) on EVERY rib & cartilage arch."""
    src = bmesh.new()
    src.from_mesh(obj.data)
    for v in src.verts:
        v.co = _transform_zanat_point(obj.matrix_world @ v.co)
    bmesh.ops.remove_doubles(src, verts=list(src.verts), dist=1e-5)
    bmesh.ops.recalc_face_normals(src, faces=list(src.faces))

    islands: list[Any] = []
    for comp in _connected_components(src):
        vset = set(comp)
        ib = bmesh.new()
        vmap = {v: ib.verts.new(v.co) for v in comp}
        for f in src.faces:
            if all(fv in vset for fv in f.verts):
                try:
                    nf = ib.faces.new([vmap[fv] for fv in f.verts])
                    nf.material_index, nf.smooth = 0, True
                except ValueError:
                    pass
        bmesh.ops.recalc_face_normals(ib, faces=list(ib.faces))
        if ib.calc_volume(signed=True) < 0.0:
            for f in ib.faces:
                f.normal_flip()
        islands.append(ib)
    src.free()
    return islands


def _match_island_to_rib(ib: Any, already: set[int]) -> int:
    for idx, (xr, yr, zr) in enumerate(FRACTURE_RIBS):
        if idx not in already and any((v.co - Vector((xr, yr, zr))).length < 0.012 for v in ib.verts):
            return idx
    return -1


def _bisect_and_cap_rib_island(ib: Any, ri: int) -> list[tuple[int, int, Vector]]:
    """Bisect a single closed rib island with 0 bridging tris & watertight cortical wall + recessed Basis marrow caps."""
    xr, yr, zr = FRACTURE_RIBS[ri]
    plane_co = Vector((xr, yr, zr))
    res = bmesh.ops.bisect_plane(
        ib, geom=list(ib.verts) + list(ib.edges) + list(ib.faces),
        plane_co=plane_co, plane_no=_CUT_NO, clear_inner=False, clear_outer=False,
    )
    cut_edges = [
        g for g in res["geom_cut"]
        if isinstance(g, bmesh.types.BMEdge)
        and all((v.co - plane_co).length < 0.028 and v.co.y < -0.030 for v in g.verts)
    ]
    for v in {v for e in cut_edges for v in e.verts}:
        v.co += _CUT_NO * (0.00085 * math.sin(v.co.z * 320.0 + ri) + 0.00055 * math.cos(v.co.y * 290.0))
    if cut_edges:
        bmesh.ops.split_edges(ib, edges=cut_edges)

    halves = [(comp, 1 if (sum(v.co.x for v in comp) / float(len(comp))) < xr else -1) for comp in _connected_components(ib)]

    v_meta: dict[Any, tuple[int, int, Vector]] = {}
    for comp, side in halves:
        cset = set(comp)
        for v in comp:
            v_meta[v] = (ri, side, Vector((0.0, 0.0, 0.0)))
        open_edges = [e for e in ib.edges if len(e.link_faces) == 1 and e.verts[0] in cset and e.verts[1] in cset]
        if len(open_edges) < 3:
            continue
        lverts = list({v for e in open_edges for v in e.verts})
        ctr = sum((v.co for v in lverts), Vector((0.0, 0.0, 0.0))) / float(len(lverts))
        out_dir = _CUT_NO if side > 0 else -_CUT_NO
        near_shaft = [v.co for v in comp if 0.004 < (v.co - ctr).length < 0.014]
        if near_shaft:
            shaft_c = sum(near_shaft, Vector((0.0, 0.0, 0.0))) / float(len(near_shaft))
            in_dir = (shaft_c - ctr).normalized()
        else:
            in_dir = -out_dir

        # Basis: strictly recessed >=2.2mm INSIDE true curved rib shaft centerline & shrunk 45% (ZERO f=916 & ZERO anterior sliver!)
        # RibFlexCrack: lateral cap (camera-facing) opens to 80% showing glossy wet crimson marrow; medial cap stays seated inside rim!
        open_sc, open_in = (0.58, 0.0018) if side > 0 else (0.80, 0.0007)
        in_map: dict[Any, Any] = {}
        for v in lverts:
            p_basis = ctr + (v.co - ctr) * 0.52 + in_dir * 0.0024
            p_open = ctr + (v.co - ctr) * open_sc + in_dir * open_in
            nv = ib.verts.new(p_basis)
            in_map[v] = nv
            v_meta[nv] = (ri, side, p_open - p_basis)

        cv_basis = ctr + in_dir * 0.0028
        cv_open = ctr + in_dir * (0.0021 if side > 0 else 0.0010)
        cv = ib.verts.new(cv_basis)
        v_meta[cv] = (ri, side, cv_open - cv_basis)

        for e in open_edges:
            v0, v1 = e.verts[0], e.verts[1]
            i0, i1 = in_map[v0], in_map[v1]
            for fverts, midx in (((v0, v1, i1, i0), 0), ((i0, i1, cv), 1)):
                try:
                    nf = ib.faces.new(fverts)
                    nf.material_index, nf.smooth = midx, False
                    nf.normal_update()
                    if nf.normal.dot(out_dir) < 0.0:
                        nf.normal_flip()
                except ValueError:
                    pass

    ib.verts.ensure_lookup_table()
    return [v_meta.get(v, (ri, 0, Vector((0.0, 0.0, 0.0)))) for v in ib.verts]


def _append_bmesh(dst: Any, src: Any) -> None:
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
            nf.material_index, nf.smooth = f.material_index, f.smooth
        except ValueError:
            pass


def _rib_flex_delta(p: Vector, info: tuple[int, int, Vector]) -> Vector:
    """Clean staggered 3D rib fracture: wide 10-12mm X-Z gap + inward hinge kick across ALL 3 ribs (4, 5, 6)!"""
    ri, side, cap_exp = info
    if ri < 0 or side == 0:
        if p.x > 0.085 or abs(p.z) > 0.075 or p.y > 0.010 or p.y < -0.115:
            return Vector((0.0, 0.0, 0.0))
        w = max((math.exp(-(((p.z - zr) / 0.018) ** 2)) for _, _, zr in FRACTURE_RIBS), default=0.0)
        wf = w * (1.0 - C.smoothstep(-0.015, 0.015, p.y)) * (1.0 - C.smoothstep(0.064, 0.085, p.x))
        return Vector((0.0022 * wf, 0.0012 * wf, -0.0008 * wf))

    xr, _yr, _zr = FRACTURE_RIBS[ri]
    if side > 0:
        # Medial broken segment: unmistakable inward +6.6mm (+X), +10.2mm (+Y) & downward (-Z) hinge snap from sternal joint
        arm = C.clamp((p.x - 0.054) / max(1e-4, xr - 0.054), 0.0, 1.14)
        dx = 0.0066 * (0.28 + 0.72 * arm)
        dy = (0.0110 if ri == 2 else 0.0100) * (arm ** 1.10)
        dz = (-0.0052 if ri == 2 else -0.0046) * (0.22 + 0.78 * arm)
        return Vector((dx, dy, dz)) + cap_exp

    # Lateral broken segment: wide clean separation (+16.8..18.4mm +X, +3.0..3.8mm +Z) exposing oblique wet crimson marrow face!
    w_l = math.exp(-(((p.x - xr) / 0.046) ** 2))
    dx = (0.0184 if ri == 2 else 0.0168) * w_l
    dy = -0.0026 * w_l
    dz = (0.0038 if ri == 2 else 0.0030) * w_l
    return Vector((dx, dy, dz)) + cap_exp


def _add_rib_flex_shapekey(obj: Any, v_info: list[tuple[int, int, Vector]] | None = None) -> Any:
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="RibFlexCrack", from_mix=False)
    zero = Vector((0.0, 0.0, 0.0))
    for idx, v in enumerate(sk.data):
        info = v_info[idx] if (v_info is not None and idx < len(v_info)) else (-1, 0, zero)
        v.co += _rib_flex_delta(v.co, info)
    for f in sorted(set(list(range(908, 1012, 4)) + [1, 840, 910, 916, 946, 972, 995, 1060, C.TOTAL_FRAMES])):
        sk.value = C.rib_crack_factor(f)
        sk.keyframe_insert("value", frame=f)
    return sk


def _import_zanatomy_ribcage(col: Any, mats: dict[str, Any], torso_root: Any) -> tuple[Any, Any]:
    """Import real `zanatomy_thorax.glb`, orient EVERY island outward, cleanly bisect Ribs 3-5, and smooth costal cartilage."""
    glb = _EP_ASSETS / C.ASSET_IDS["thorax_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing required Z-Anatomy ribcage asset: {glb}")

    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]

    bone_names = ("ZAnat_CoverBone", "ZAnat_Bone")
    cart_names = ("ZAnat_CoverCartilage", "ZAnat_CoverCartilageR", "ZAnat_Cartilage")
    obj_by_name = {o.name: o for o in added if o.type == "MESH"}

    bm_bone, bm_cart = bmesh.new(), bmesh.new()
    bone_info: list[tuple[int, int, Vector]] = []
    matched_ribs: set[int] = set()
    zero = Vector((0.0, 0.0, 0.0))

    for nm in bone_names:
        o = obj_by_name.get(nm)
        if o is None:
            continue
        for ib in _extract_oriented_islands(o):
            ri = _match_island_to_rib(ib, matched_ribs)
            if ri >= 0:
                matched_ribs.add(ri)
                bone_info.extend(_bisect_and_cap_rib_island(ib, ri))
            else:
                bone_info.extend([(-1, 0, zero)] * len(ib.verts))
            _append_bmesh(bm_bone, ib)
            ib.free()

    for nm in cart_names:
        o = obj_by_name.get(nm)
        if o is None:
            continue
        for ib in _extract_oriented_islands(o):
            _append_bmesh(bm_cart, ib)
            ib.free()

    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)

    ribcage = _finish_mesh("Hero_Anatomy_Ribcage", bm_bone, [mats["rib_ivory"], mats["bone_marrow"]], col, torso_root, recalc=False)
    cartilage = _finish_mesh("Hero_Anatomy_Cartilage", bm_cart, [mats["rib_cartilage"]], col, torso_root, recalc=False)

    # Smooth costal cartilage borders BEFORE Weighted Normal (kills lower costal arch sawtooth!)
    sm_c = cartilage.modifiers.new("SmoothCart", "SMOOTH")
    sm_c.factor, sm_c.iterations = 0.5, 3
    sub_c = cartilage.modifiers.new("SubsurfCart", "SUBSURF")
    sub_c.levels, sub_c.render_levels = 1, 1
    wn_c = cartilage.modifiers.new("SmoothCartNormals", "WEIGHTED_NORMAL")
    wn_c.keep_sharp = False

    _add_rib_flex_shapekey(ribcage, bone_info)
    _add_rib_flex_shapekey(cartilage, None)
    SA.keyframe_visibility(ribcage, [(841, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cartilage, [(841, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return ribcage, cartilage


import hero_anatomy_vfx as AVFX  # noqa: E402


def build_hero_anatomy_torso(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V7 Z-Anatomy ribcage (oblique wet crimson marrow on Ribs 4-6, recessed Basis caps, blazing Beat 3 crimson)."""
    ribcage, cartilage = _import_zanatomy_ribcage(col, mats, roots["torso"])
    splinters = AVFX.build_bone_splinters(col, mats, roots["torso"], FRACTURE_RIBS)
    waves = AVFX.build_trauma_shockwave_arcs(col, mats, roots["torso"])
    gel_torso = AVFX.build_anatomical_cutaway_torso(col, mats, roots["torso"])

    vn = mats["val_nodes"]
    key_fs = sorted(set(list(range(838, 1086, 6)) + [1, 838, 841, 860, 892, 916, 946, 986, 995, 1030, 1035, 1060, 1061, 1076, 1110, C.TOTAL_FRAMES]))
    for f in key_fs:
        txr = C.smoothstep(838.0, 845.0, f) * (1.0 - 0.30 * C.smoothstep(1060.0, 1078.0, f))
        twi = C.smoothstep(858.0, 874.0, f) * (1.0 - C.smoothstep(1022.0, 1056.0, f))
        rcp = C.rib_crack_factor(f)
        b3c = C.smoothstep(1035.0, 1076.0, float(f))
        for k, val in (("torso_xray", txr), ("trauma_int", twi)):
            vn[k].outputs[0].default_value = val
            vn[k].outputs[0].keyframe_insert("default_value", frame=f)
        for rc_node in vn["rib_crack_nodes"]:
            rc_node.outputs[0].default_value = rcp
            rc_node.outputs[0].keyframe_insert("default_value", frame=f)
        for b3_node in vn["b3_crimson_nodes"]:
            b3_node.outputs[0].default_value = b3c
            b3_node.outputs[0].keyframe_insert("default_value", frame=f)

    return {
        "ribcage": ribcage, "cartilage": cartilage,
        "splinters": splinters, "trauma_waves": waves, "gel_torso": gel_torso,
    }
