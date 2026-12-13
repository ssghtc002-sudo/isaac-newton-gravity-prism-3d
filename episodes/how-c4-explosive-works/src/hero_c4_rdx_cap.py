"""hero_c4_rdx_cap.py — Translucent 3D RDX Crystal Lattice (`C3H6N6O6`) & Brass M6 Blasting Cap (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat and mat.use_nodes and mat.node_tree:
        node = mat.node_tree.nodes.get(node_name)
        if node is not None:
            sock = node.outputs[0]
            for f, v in pairs:
                sock.default_value = float(v)
                sock.keyframe_insert("default_value", frame=int(f))


def _mesh_from_bm(col: Any, name: str, bm: Any, mat_list: list[Any], smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_polymer_binder_strands(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Build 6 subtle translucent polymer binder strands weaving through the 3D RDX crystal lattice."""
    p_mat = mats.get("rdx_polymer_binder")
    strands: list[Any] = []
    paths = (
        ((0.020, -0.008, 0.9385), (0.046, -0.003, 0.9430), (0.078, -0.009, 0.9465), (0.118, -0.004, 0.9420)),
        ((0.022,  0.001, 0.9468), (0.055, -0.005, 0.9410), (0.088,  0.002, 0.9455), (0.119, -0.002, 0.9395)),
        ((0.024, -0.004, 0.9425), (0.052,  0.004, 0.9462), (0.084, -0.003, 0.9388), (0.116,  0.003, 0.9458)),
        ((0.028, -0.011, 0.9460), (0.062, -0.007, 0.9392), (0.095, -0.010, 0.9445), (0.120, -0.006, 0.9465)),
        ((0.026,  0.004, 0.9388), (0.060,  0.002, 0.9448), (0.092,  0.005, 0.9405), (0.118,  0.002, 0.9442)),
        ((0.021, -0.006, 0.9445), (0.049, -0.009, 0.9400), (0.080,  0.001, 0.9440), (0.114, -0.008, 0.9390)),
    )
    for idx, pts in enumerate(paths):
        cd = bpy.data.curves.new(f"Hero_RDX_Binder_{idx}", type="CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", 0.00048, 3
        sp = cd.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for pi, p in enumerate(pts):
            sp.points[pi].co = (p[0], p[1], p[2], 1.0)
        sp.use_endpoint_u = True
        if p_mat is not None:
            cd.materials.append(p_mat)
        obj = bpy.data.objects.new(f"Hero_RDX_Binder_{idx}", cd)
        obj.parent = root
        col.objects.link(obj)
        SA.keyframe_visibility(obj, [(C.EV["cutaway_open"], C.EV["cutaway_close"] - 1)], C.TOTAL_FRAMES)
        strands.append(obj)
    return strands


def build_rdx_lattice_and_cap(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build Beat 2B-3 dense 16-unit 3D RDX crystal lattice (`C3H6N6O6`) + binder strands + brass M6 cap."""
    rdx_mats = [mats.get("rdx_atom_carbon"), mats.get("rdx_atom_nitrogen"), mats.get("rdx_atom_oxygen"), mats.get("rdx_atom_hydrogen")]
    b_mat = mats.get("rdx_chemical_bond")
    # 10 larger high-fidelity RDX (C3H6N6O6) molecules across 2 depth rows (clear hex ring + N-NO2 groups)
    centers = (
        (0.026, -0.0082, 0.9425), (0.047, -0.0086, 0.9438), (0.068, -0.0080, 0.9418),
        (0.089, -0.0086, 0.9436), (0.110, -0.0082, 0.9422),
        (0.036,  0.0018, 0.9432), (0.057,  0.0022, 0.9416), (0.078,  0.0018, 0.9438),
        (0.099,  0.0022, 0.9418), (0.116,  0.0016, 0.9434),
    )
    units: list[dict[str, Any]] = []
    for idx, ctr in enumerate(centers):
        u_root = bpy.data.objects.new(f"Hero_RDX_Unit_{idx:02d}", None)
        u_root.parent, u_root.location = root, Vector(ctr)
        col.objects.link(u_root)
        bm_a, bm_b = bmesh.new(), bmesh.new()
        ring_pts, ring_types = [], []
        for k in range(6):
            th = math.radians(k * 60.0 + idx * 19.0)
            pt = Vector((0.0040 * math.cos(th), 0.0010 * (1 if k % 2 == 0 else -1), 0.0040 * math.sin(th)))
            ring_pts.append(pt)
            ring_types.append(0 if k % 2 == 0 else 1)  # alternating C (0) & N (1)
        atoms: list[tuple[Vector, int, float]] = [(p, t, 0.00135 if t == 0 else 0.00148) for p, t in zip(ring_pts, ring_types)]
        bonds: list[tuple[Vector, Vector]] = [(ring_pts[k], ring_pts[(k + 1) % 6]) for k in range(6)]
        for k in (1, 3, 5):  # 3 exo -NO2 nitro groups
            p_n = ring_pts[k]
            out_v = p_n.normalized()
            p_exo = p_n + out_v * 0.0027
            perp = Vector((-out_v.z, 0.25, out_v.x)).normalized()
            p_o1 = p_exo + (out_v * 0.58 + perp * 0.82).normalized() * 0.00205
            p_o2 = p_exo + (out_v * 0.58 - perp * 0.82).normalized() * 0.00205
            atoms.extend([(p_exo, 1, 0.00125), (p_o1, 2, 0.00122), (p_o2, 2, 0.00122)])
            bonds.extend([(p_n, p_exo), (p_exo, p_o1), (p_exo, p_o2)])
        for k in (0, 2, 4):  # Hydrogen atoms on ring carbons
            p_c = ring_pts[k]
            p_h = p_c + p_c.normalized() * 0.00195 + Vector((0.0, 0.0008, 0.0))
            atoms.append((p_h, 3, 0.00085))
            bonds.append((p_c, p_h))
        for pos, mi, rad in atoms:
            ret = bmesh.ops.create_icosphere(bm_a, subdivisions=3, radius=rad, matrix=Matrix.Translation(pos))
            vset = set(ret["verts"])
            for f in bm_a.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = mi
        for p0, p1 in bonds:
            dv = p1 - p0
            if dv.length > 1e-5:
                m_rot = dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
                bmesh.ops.create_cone(
                    bm_b, cap_ends=True, cap_tris=False, segments=12, radius1=0.00048, radius2=0.00048,
                    depth=dv.length, matrix=Matrix.Translation((p0 + p1) * 0.5) @ m_rot,
                )
        a_obj = _mesh_from_bm(col, f"Hero_RDX_Atoms_{idx:02d}", bm_a, rdx_mats, True, u_root)
        b_obj = _mesh_from_bm(col, f"Hero_RDX_Bonds_{idx:02d}", bm_b, [b_mat], True, u_root)
        SA.keyframe_visibility(a_obj, [(C.EV["cutaway_open"], C.EV["cutaway_close"] - 1)], C.TOTAL_FRAMES)
        SA.keyframe_visibility(b_obj, [(C.EV["cutaway_open"], C.EV["cutaway_close"] - 1)], C.TOTAL_FRAMES)
        base_rot = (0.22 * math.sin(idx * 1.4), 0.26 * math.cos(idx * 0.9), 0.18 * math.sin(idx * 2.1))
        units.append({"root": u_root, "atoms": a_obj, "bonds": b_obj, "base": Vector(ctr), "rot0": base_rot, "idx": idx})

    binders = _build_polymer_binder_strands(col, mats, root)

    # Animate harmonic safe vibration (Beat 2B/3A) -> supersonic 8,092 m/s snap & clamped expansion (Beat 3B)
    for f in sorted(set(list(range(445, 1340, 8)) + list(range(965, 1339, 4)))):
        st = C.molecular_cutaway_state(float(f))
        vib, fx = st["rdx_vib_m"], st["shock_front_x"]
        for u in units:
            i, bp, r0 = u["idx"], u["base"], u["rot0"]
            hit = C.smoothstep(bp.x - 0.009, bp.x + 0.018, fx) if f >= C.EV["shockwave_launch"] else 0.0
            ang = i * 1.15 + 0.4
            exp_v = Vector((0.008 * hit * (0.4 + 0.6 * math.cos(ang)), -0.0045 * hit * math.sin(ang), 0.0024 * hit * math.sin(ang * 1.7)))
            vib_v = Vector((vib * math.sin(f * 0.25 + i), vib * 0.35 * math.cos(f * 0.31 + i), vib * 0.6 * math.cos(f * 0.28 + i * 2.0))) * (1.0 - hit)
            raw = bp + vib_v + exp_v
            u["root"].location = Vector((C.clamp(raw.x, 0.022, 0.119), C.clamp(raw.y, -0.0110, 0.0042), C.clamp(raw.z, 0.9388, 0.9462)))
            u["root"].rotation_euler = Euler((r0[0] + hit * (1.8 + i * 0.25), r0[1] + hit * (-1.4 + i * 0.3), r0[2] + hit * (2.0 - i * 0.35)), "XYZ")
            u["root"].keyframe_insert("location", frame=f)
            u["root"].keyframe_insert("rotation_euler", frame=f)
            bs = max(0.001, 1.0 - C.smoothstep(0.08, 0.48, hit))
            u["bonds"].scale = (bs, bs, bs)
            u["bonds"].keyframe_insert("scale", frame=f)
    for m_k in ("rdx_atom_nitrogen", "rdx_atom_carbon", "rdx_atom_oxygen", "rdx_atom_hydrogen", "rdx_chemical_bond"):
        _key_val(mats.get(m_k), "Bond_Stress", [(445, 0.05), (603, 0.24), (688, 0.10), (919, 0.25), (967, 0.68), (1128, 0.88), (1338, 0.92)])
        _key_val(mats.get(m_k), "Detonate_Wave", [(445, 0.0), (965, 0.0), (972, 1.0), (1338, 1.0)])
    _key_val(mats.get("rdx_chemical_bond"), "Bond_Lock_Pulse", [(445, 0.12), (575, 0.28), (603, 0.78), (618, 0.88), (645, 0.45), (688, 0.15), (965, 0.0)])
    _key_val(mats.get("rdx_chemical_bond"), "Bond_Pulse_Phase", [(445, 0.0), (618, 5.2), (688, 7.6), (965, 14.0)])

    # Brass/Aluminum M6 Blasting Cap + exposed copper leads + long 0.28m curved twisted insulated firing wires
    cap_root = bpy.data.objects.new("Hero_Blasting_Cap_Rig", None)
    cap_root.parent = root
    col.objects.link(cap_root)
    bm_al = bmesh.new()
    bmesh.ops.create_cone(bm_al, cap_ends=True, cap_tris=False, segments=32, radius1=0.0036, radius2=0.0038, depth=0.028, matrix=Matrix.Translation((0.0, 0.0, -0.011)))
    cap_al = _mesh_from_bm(col, "Hero_Blasting_Cap_Tube", bm_al, [mats.get("aluminum_cap_sleeve")], True, cap_root)
    bm_br = bmesh.new()
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=32, radius1=0.0044, radius2=0.0044, depth=0.014, matrix=Matrix.Translation((0.0, 0.0, 0.009)))
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=32, radius1=0.0048, radius2=0.0042, depth=0.004, matrix=Matrix.Translation((0.0, 0.0, 0.0175)))
    cap_br = _mesh_from_bm(col, "Hero_Blasting_Cap_Brass", bm_br, [mats.get("brass_blasting_cap")], True, cap_root)
    bm_cu = bmesh.new()
    for sx in (-0.0014, 0.0014):
        bmesh.ops.create_cone(bm_cu, cap_ends=True, cap_tris=False, segments=16, radius1=0.00085, radius2=0.00085, depth=0.007, matrix=Matrix.Translation((sx, 0.0, 0.0215)))
    cap_cu = _mesh_from_bm(col, "Hero_Blasting_Cap_Copper", bm_cu, [mats.get("copper_cap_leads")], True, cap_root)

    wires = []
    for wi, (wmat, ph) in enumerate((("wire_insulation_red", 0.0), ("wire_insulation_yellow", math.pi))):
        cd = bpy.data.curves.new(f"Hero_Cap_Lead_{wi}", type="CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", 0.00105, 4
        sp = cd.splines.new("POLY")
        n_pts = 48
        pts = [
            (
                -0.145 * ((i / float(n_pts)) ** 1.45) + 0.0013 * math.cos(i * 0.58 + ph),
                0.032 * ((i / float(n_pts)) ** 1.60) + 0.0013 * math.sin(i * 0.58 + ph),
                0.022 + 0.255 * ((i / float(n_pts)) ** 0.92),
            )
            for i in range(n_pts + 1)
        ]
        sp.points.add(len(pts) - 1)
        for pi, p in enumerate(pts):
            sp.points[pi].co = (p[0], p[1], p[2], 1.0)
        if mats.get(wmat) is not None:
            cd.materials.append(mats[wmat])
        wo = bpy.data.objects.new(f"Hero_Cap_Lead_{wi}", cd)
        wo.parent = cap_root
        col.objects.link(wo)
        wires.append(wo)

    for f in (689, 750, 810, 824, 834, 1362):
        u = C.molecular_cutaway_state(float(f))["cap_inserted"]
        cap_root.location = Vector((C.BLASTING_CAP_POS[0], 0.0, C.BLASTING_CAP_POS[2] + C.lerp(0.042, 0.0, u)))
        cap_root.keyframe_insert("location", frame=f)
    _key_val(mats.get("brass_blasting_cap"), "Cap_Highlight_Glow", [(1, 0.0), (806, 0.0), (824, 1.15), (834, 1.55), (868, 0.65), (905, 0.0)])
    for o in (cap_al, cap_br, cap_cu, *wires):
        SA.keyframe_visibility(o, [(689, C.EV["c4_detonation_boom"] - 1)], C.TOTAL_FRAMES)
    return {"units": units, "binders": binders, "cap_root": cap_root, "cap_tube": cap_al, "cap_brass": cap_br, "cap_copper": cap_cu, "wires": wires}
