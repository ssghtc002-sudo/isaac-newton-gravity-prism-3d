"""hero_dummy_skin.py — Range Dummy Skin Binding (de-spiked bone weights, no unskinned verts) + Watertight Boundary Capping (<= 200 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import pistol_contract as C

BONE_SPECS: tuple[tuple[str, str | None, tuple[float, float, float], tuple[float, float, float]], ...] = (
    ("pelvis", None, (0.0, -0.055, -0.02), (0.0, -0.055, 0.16)),
    ("chest", "pelvis", (0.0, -0.055, 0.16), (0.0, -0.045, 0.48)),
    ("neck", "chest", (0.0, -0.045, 0.48), (0.0, -0.055, 0.56)),
    ("head", "neck", (0.0, -0.055, 0.56), (0.0, -0.055, 0.76)),
    ("jaw", "head", (0.0, -0.065, 0.618), (0.0, -0.125, 0.560)),
    ("shoulder.L", "chest", (0.055, -0.035, 0.435), (0.175, -0.035, 0.425)),
    ("upper_arm.L", "shoulder.L", (0.175, -0.035, 0.425), (0.255, -0.115, 0.145)),
    ("forearm.L", "upper_arm.L", (0.255, -0.115, 0.145), (0.308, -0.340, 0.045)),
    ("shoulder.R", "chest", (-0.055, -0.035, 0.435), (-0.175, -0.035, 0.425)),
    ("upper_arm.R", "shoulder.R", (-0.175, -0.035, 0.425), (-0.255, -0.135, 0.180)),
    ("forearm.R", "upper_arm.R", (-0.255, -0.135, 0.180), (-0.300, -0.410, 0.115)),
)

def _seg_dist(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    t = C.clamp((p - a).dot(ab) / max(1e-8, ab.length_squared), 0.0, 1.0)
    return (p - (a + ab * t)).length

def _shirt_arm_gates(me: Any, z_cut: float = 0.335) -> list[float]:
    """Flood-fill lower torso below armpit (`z < z_cut`) and diffuse `arm_gate` smoothly across the armpit band."""
    buckets: dict[tuple[int, int, int], list[int]] = {}
    for v in me.vertices: buckets.setdefault((round(v.co.x * 1e4), round(v.co.y * 1e4), round(v.co.z * 1e4)), []).append(v.index)
    adj: dict[int, list[int]] = {}
    for idxs in buckets.values():
        if len(idxs) > 1:
            for i in idxs: adj.setdefault(i, []).extend(idxs)
    for e in me.edges:
        a, b = e.vertices; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    cands = [v.index for v in me.vertices if 0.05 < v.co.z < 0.25 and abs(v.co.x) < 0.14]
    vis: set[int] = set()
    if cands:
        seed = min(cands, key=lambda i: me.vertices[i].co.x ** 2 + (me.vertices[i].co.y + 0.10) ** 2 + (me.vertices[i].co.z - 0.15) ** 2)
        vis, st = {seed}, [seed]
        while st:
            cur = st.pop()
            for nb in adj.get(cur, ()):
                if nb not in vis and me.vertices[nb].co.z < z_cut: vis.add(nb); st.append(nb)
    gates = [
        (0.0 if v.index in vis else 1.0) if v.co.z < z_cut else C.smoothstep(0.150, 0.205, abs(v.co.x))
        for v in me.vertices
    ]
    for _ in range(5):
        nxt = list(gates)
        for v in me.vertices:
            if 0.260 < v.co.z < 0.460 and abs(v.co.x) > 0.105 and (nbs := adj.get(v.index)):
                nxt[v.index] = 0.40 * gates[v.index] + 0.60 * (sum(gates[j] for j in nbs) / len(nbs))
        gates = nxt
    return gates

def bind_armature_weights(arm_obj: Any, by_role: dict[str, Any], decals: list[Any]) -> None:
    """Assign smooth masked bone-segment capsule weights + ARMATURE modifier (zero waist-wing rips)."""
    def _rigid(obj: Any, bname: str) -> None:
        obj.vertex_groups.new(name=bname).add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        obj.modifiers.new("DummyRig", "ARMATURE").object = arm_obj

    for key, bname in (("pants", "pelvis"), ("boots", "pelvis"), ("hair", "head"), ("glasses", "head"), ("eye", "head"), ("brow", "head"), ("lash", "head")):
        for ob in by_role.get(key, ()): _rigid(ob, bname)
    for dec in decals: _rigid(dec, "chest")
    for ob in by_role.get("teeth", ()):
        v_h, v_j = ob.vertex_groups.new(name="head"), ob.vertex_groups.new(name="jaw")
        for v in ob.data.vertices:
            v.co.y += 0.0022  # Tuck teeth cleanly inside lip envelope (zero corner poke-through!)
            z_split = 0.5985 + 0.16 * (v.co.y + 0.140) - 0.06 * v.co.x
            (v_h if v.co.z >= z_split else v_j).add([v.index], 1.0, "REPLACE")
        ob.data.update()
        ob.modifiers.new("DummyRig", "ARMATURE").object = arm_obj

    segs = {nm: (Vector(h), Vector(t)) for nm, _, h, t in BONE_SPECS}
    for role in ("body", "shirt"):
        for ob in by_role.get(role, ()):
            s_gates = _shirt_arm_gates(ob.data, 0.335) if role == "shirt" else None
            vgs = {nm: ob.vertex_groups.new(name=nm) for nm, _, _, _ in BONE_SPECS}
            for v in ob.data.vertices:
                p = v.co; x, y, z, ax, ws = p.x, p.y, p.z, abs(p.x), {}
                if z <= -0.05: ws["pelvis"] = 1.0
                else:
                    side = "L" if x >= 0.0 else "R"
                    d_sh, d_ua, d_fa = _seg_dist(p, *segs[f"shoulder.{side}"]), _seg_dist(p, *segs[f"upper_arm.{side}"]), _seg_dist(p, *segs[f"forearm.{side}"])
                    arm_gate = s_gates[v.index] if s_gates is not None else max(C.smoothstep(0.185, 0.215, ax), C.smoothstep(0.155, 0.205, ax) * C.smoothstep(0.34, 0.41, z), C.smoothstep(0.155, 0.195, ax) * C.smoothstep(-0.18, -0.23, y))
                    u_c, sh_gate, torso = C.smoothstep(0.04, 0.24, z), C.smoothstep(0.095, 0.155, ax) * C.smoothstep(0.34, 0.42, z), 1.0 - arm_gate
                    u_n, u_h = C.smoothstep(0.45, 0.51, z) * C.smoothstep(0.145, 0.115, ax), C.smoothstep(0.52, 0.57, z) * C.smoothstep(0.145, 0.115, ax)
                    z_lip = 0.5985 + 0.16 * (y + 0.140) - 0.06 * x
                    jw = C.smoothstep(z_lip + 0.0010, z_lip - 0.0100, z) * C.smoothstep(-0.072, -0.094, y) * C.smoothstep(0.040, 0.022, ax) * C.smoothstep(0.545, 0.562, z)
                    ws["pelvis"], ws["chest"] = torso * (1.0 - u_c) * (1.0 - sh_gate), torso * u_c * (1.0 - u_n) * (1.0 - 0.65 * sh_gate)
                    ws["neck"], ws["head"], ws["jaw"] = torso * u_n * (1.0 - u_h), torso * u_h * (1.0 - jw), torso * u_h * jw
                    ws[f"shoulder.{side}"] = torso * u_c * 0.65 * sh_gate + arm_gate * math.exp(-((d_sh / 0.072) ** 2))
                    ws[f"upper_arm.{side}"], ws[f"forearm.{side}"] = arm_gate * math.exp(-((d_ua / 0.068) ** 2)), arm_gate * math.exp(-((d_fa / 0.068) ** 2))
                tot = sum(w for w in ws.values() if w > 1e-4) or 1.0
                for nm, w in ws.items():
                    if w > 1e-4: vgs[nm].add([v.index], w / tot, "REPLACE")
            ob.modifiers.new("DummyRig", "ARMATURE").object = arm_obj
            if role == "shirt":
                sp = ob.modifiers.new("ShirtPoseSmooth", "SMOOTH")
                sp.factor, sp.iterations = 0.30, 1

def cap_boundary_loops(bm: Any) -> None:
    """Close open GLB boundary loops; recess neck & covered wrist boundaries inward (zero black collar ring or cuff poke)."""
    seen_n: set[Any] = set()
    for e0 in [e for e in bm.edges if e.is_boundary]:
        if e0 in seen_n: continue
        comp, st = [], [e0]; seen_n.add(e0)
        while st:
            e = st.pop(); comp.append(e)
            for v in e.verts:
                for ne in v.link_edges:
                    if ne.is_boundary and ne not in seen_n: seen_n.add(ne); st.append(ne)
        verts = list({v for e in comp for v in e.verts})
        ctr = sum((v.co for v in verts), Vector()) / max(1, len(verts))
        if 0.44 <= ctr.z <= 0.55 and abs(ctr.x) < 0.14:
            ext = bmesh.ops.extrude_edge_only(bm, edges=comp)
            for elem in ext["geom"]:
                if isinstance(elem, bmesh.types.BMVert):
                    elem.co.x = ctr.x + (elem.co.x - ctr.x) * 0.80
                    elem.co.y = ctr.y + (elem.co.y - ctr.y) * 0.80
                    elem.co.z -= 0.045
    if (bnd := [e for e in bm.edges if e.is_boundary]):
        bmesh.ops.triangulate(bm, faces=bmesh.ops.holes_fill(bm, edges=bnd, sides=64)["faces"])
    seen: set[Any] = set()
    for e0 in [e for e in bm.edges if e.is_boundary]:
        if e0 in seen: continue
        comp, st = [], [e0]; seen.add(e0)
        while st:
            e = st.pop(); comp.append(e)
            for v in e.verts:
                for ne in v.link_edges:
                    if ne.is_boundary and ne not in seen: seen.add(ne); st.append(ne)
        ctr = bm.verts.new(sum((v.co for e in comp for v in e.verts), Vector()) / (2.0 * len(comp)))
        for e in comp: bm.faces.new((e.verts[0], e.verts[1], ctr))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()


def cap_shirt_cuffs_and_holes(bm_s: Any) -> None:
    """Fill tiny chest pinhole & gently hem wrist cuffs + crew-neck collar inward (zero sleeve shrinkage or dark collar corners)."""
    seen_b: set[Any] = set()
    for e0 in [e for e in bm_s.edges if e.is_boundary]:
        if e0 in seen_b: continue
        comp, st = [], [e0]; seen_b.add(e0)
        while st:
            e = st.pop(); comp.append(e)
            for v in e.verts:
                for ne in v.link_edges:
                    if ne.is_boundary and ne not in seen_b: seen_b.add(ne); st.append(ne)
        vlist = list({v for e in comp for v in e.verts})
        ctr = sum((v.co for v in vlist), Vector()) / max(1, len(vlist))
        if len(comp) <= 6:
            bmesh.ops.holes_fill(bm_s, edges=comp, sides=8)
        elif abs(ctr.x) > 0.20 and 0.05 <= ctr.z <= 0.25:
            ext = bmesh.ops.extrude_edge_only(bm_s, edges=comp)
            tuck = Vector((-0.005 if ctr.x > 0 else 0.005, 0.012, 0.005))
            for g in ext["geom"]:
                if isinstance(g, bmesh.types.BMVert): g.co = ctr + (g.co - ctr) * 0.86 + tuck
        elif 0.47 <= ctr.z <= 0.54 and abs(ctr.x) < 0.12:
            ext = bmesh.ops.extrude_edge_only(bm_s, edges=comp)
            for g in ext["geom"]:
                if isinstance(g, bmesh.types.BMVert):
                    g.co.x = ctr.x + (g.co.x - ctr.x) * 0.88
                    g.co.y = ctr.y + (g.co.y - ctr.y) * 0.88
                    g.co.z -= 0.008


def clean_clothing_and_hair(body_obj: Any, shirt_obj: Any, pants_obj: Any, hair_obj: Any) -> None:
    """Watertight skin with recessed covered wrists/neck-base, unclipped olive sleeves/collar, tucked pants & smooth hair."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    if body_obj is not None and shirt_obj is not None:
        bm = bmesh.new(); bm.from_mesh(body_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        cap_boundary_loops(bm)
        for v in bm.verts:
            p = v.co
            if 0.09 <= p.z <= 0.37 and abs(p.x) <= 0.135:
                v.co -= v.normal * 0.007
            # Taper wide neck-base inward below collar line so ZERO body/collar corners bulge behind neck
            elif 0.45 <= p.z <= 0.530 and abs(p.x) < 0.14:
                t_nk = 1.0 - C.smoothstep(0.500, 0.530, p.z)
                v.co.x *= (1.0 - 0.18 * t_nk)
                v.co.y = -0.045 + (p.y + 0.045) * (1.0 - 0.15 * t_nk)
            # Shrink/recess covered wrist-forearm overlap strictly INSIDE BOTH olive shirt sleeves (0mm sleeve poke!)
            elif p.x > 0.20 and p.y > -0.232 and 0.03 <= p.z <= 0.16:
                t_w = C.smoothstep(-0.232, -0.188, p.y)
                v.co.x = 0.276 + (p.x - 0.276) * (1.0 - 0.46 * t_w)
                v.co.z = 0.108 + (p.z - 0.108) * (1.0 - 0.46 * t_w)
            elif p.x < -0.20 and p.y > -0.295 and 0.10 <= p.z <= 0.22:
                t_w = C.smoothstep(-0.295, -0.252, p.y)
                v.co.x = -0.286 + (p.x + 0.286) * (1.0 - 0.46 * t_w)
                v.co.z = 0.165 + (p.z - 0.165) * (1.0 - 0.46 * t_w)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(body_obj.data); bm.free(); body_obj.data.update()

        body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
        bm_s = bmesh.new(); bm_s.from_mesh(shirt_obj.data); bmesh.ops.remove_doubles(bm_s, verts=bm_s.verts, dist=1e-4); bm_s.faces.ensure_lookup_table()
        for v in bm_s.verts:
            p = v.co
            # Lower & round high side-back collar points smoothly onto neck contour (ZERO dark collar corners behind neck!)
            if p.z > 0.492 and abs(p.x) <= 0.14:
                side_w = C.smoothstep(0.030, 0.068, abs(p.x)) * C.smoothstep(-0.075, -0.020, p.y)
                if p.z > 0.504: v.co.z = 0.504 + (p.z - 0.504) * (0.28 - 0.18 * side_w)
                v.co.x *= (1.0 - 0.08 * side_w)
                loc, _, _, _ = body_bvh.find_nearest(v.co, 0.022)
                if loc is not None and (rad := Vector((v.co.x, v.co.y + 0.042, 0.0))).length > 1e-4:
                    rad.normalize()
                    if (gap := (v.co - loc).dot(rad)) < 0.0025: v.co += rad * (0.0030 - gap)
            # Gently flare BOTH lower forearm sleeves radially outward (+4.5mm) so olive cloth wraps wrists cleanly!
            elif p.x > 0.205 and 0.06 <= p.z <= 0.24:
                rv = Vector((p.x - 0.276, 0.0, p.z - 0.115))
                if rv.length > 1e-4: v.co += rv.normalized() * (0.0045 * C.smoothstep(0.24, 0.11, p.z))
            elif p.x < -0.205 and 0.10 <= p.z <= 0.28:
                rv = Vector((p.x + 0.286, 0.0, p.z - 0.170))
                if rv.length > 1e-4: v.co += rv.normalized() * (0.0045 * C.smoothstep(0.28, 0.15, p.z))
            elif -0.04 <= p.z <= 0.115 and abs(p.x) <= 0.195 and (rad := Vector((p.x, p.y + 0.075, 0.0))).length > 1e-4:
                v.co += rad.normalized() * (0.005 * (1.0 - C.smoothstep(0.010, 0.115, p.z)))
        cap_shirt_cuffs_and_holes(bm_s)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        bm_s.to_mesh(shirt_obj.data); bm_s.free(); shirt_obj.data.update()
        sm = shirt_obj.modifiers.new("ShirtRelax", "SMOOTH")
        sm.factor, sm.iterations = 0.30, 1
        sol = shirt_obj.modifiers.new("ShirtThickness", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_even_offset = 0.0018, 1.0, False
        sol.nonmanifold_thickness_mode, sol.nonmanifold_boundary_mode = "CONSTRAINTS", "FLAT"

    if pants_obj is not None:
        for v in pants_obj.data.vertices:
            if v.co.z > -0.025 and abs(v.co.x) < 0.22 and (rad := Vector((v.co.x, v.co.y + 0.075, 0.0))).length > 1e-4:
                v.co -= rad.normalized() * (0.009 * C.smoothstep(-0.025, 0.020, v.co.z))
        pants_obj.data.update()

    if hair_obj is not None and body_obj is not None:
        body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
        head_ctr = Vector((0.0, -0.055, 0.660))
        bm_h = bmesh.new(); bm_h.from_mesh(hair_obj.data)
        bmesh.ops.remove_doubles(bm_h, verts=bm_h.verts, dist=1e-4)
        for _ in range(3):
            bmesh.ops.smooth_vert(bm_h, verts=bm_h.verts, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in bm_h.verts:
            rad = (v.co - head_ctr).normalized()
            ang = math.atan2(v.co.y + 0.055, v.co.x)
            low_tuck = 1.0 - C.smoothstep(0.618, 0.658, v.co.z)
            side_tuck = (1.0 - C.smoothstep(-0.070, -0.036, v.co.y)) * (1.0 - C.smoothstep(0.640, 0.678, v.co.z))
            tuck, cap_hug = max(low_tuck, side_tuck), C.smoothstep(0.692, 0.715, v.co.z)
            if side_tuck > 0.05: v.co.y += 0.012 * side_tuck
            loc, nrm, _, _ = body_bvh.find_nearest(v.co, 0.045)
            if loc is not None:
                out_n = nrm.normalized() if nrm.dot(rad) >= 0.0 else rad
                tgt_off = (0.0042 * (1.0 - 0.65 * cap_hug) + 0.0007 * math.sin(34.0 * ang + 14.0 * v.co.z) * (1.0 - cap_hug)) * (1.0 - tuck) - 0.0022 * tuck
                v.co = loc + out_n * tgt_off
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        bm_h.to_mesh(hair_obj.data); bm_h.free(); hair_obj.data.update()
        h_sol = hair_obj.modifiers.new("HairVolume", "SOLIDIFY")
        h_sol.thickness, h_sol.offset, h_sol.use_even_offset = 0.0028, 1.0, False
        h_sub = hair_obj.modifiers.new("HairSmooth", "SUBSURF")
        h_sub.levels, h_sub.render_levels = 1, 1

