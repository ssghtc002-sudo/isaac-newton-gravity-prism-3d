"""hero_dummy_skin.py — Range Dummy Skin Binding, Snug Ribbed Cuffs, Smooth Neck/Collar & Silky Sideburn Hair (<= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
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


def bind_armature_weights(
    arm_obj: Any, by_role: dict[str, Any], decals: list[Any], extra_shirt: list[Any] | None = None,
) -> None:
    """Assign smooth masked bone-segment capsule weights + ARMATURE modifier (zero waist-wing rips)."""
    def _rigid(obj: Any, bname: str) -> None:
        obj.vertex_groups.new(name=bname).add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        obj.modifiers.new("DummyRig", "ARMATURE").object = arm_obj

    for key, bname in (("pants", "pelvis"), ("boots", "pelvis"), ("hair", "head"), ("glasses", "head"), ("eye", "head"), ("brow", "head"), ("lash", "head"), ("tear", "head")):
        for ob in by_role.get(key, ()): _rigid(ob, bname)
    for dec in decals: _rigid(dec, "chest")
    for ob in by_role.get("teeth", ()):
        v_h, v_j = ob.vertex_groups.new(name="head"), ob.vertex_groups.new(name="jaw")
        for v in ob.data.vertices:
            z_split = 0.5985 + 0.16 * (v.co.y + 0.140) - 0.06 * v.co.x
            if v.co.z >= z_split:
                v.co.y -= 0.0018; v.co.z -= 0.0040  # Reveal 2.5-3.5mm of upper incisor tips cleanly beneath upper lip
                v_h.add([v.index], 1.0, "REPLACE")
            else:
                v.co.y += 0.0020
                v_j.add([v.index], 1.0, "REPLACE")
        ob.data.update()
        ob.modifiers.new("DummyRig", "ARMATURE").object = arm_obj
    for ob in by_role.get("mouth", ()):
        v_h, v_j = ob.vertex_groups.new(name="head"), ob.vertex_groups.new(name="jaw")
        for v in ob.data.vertices:
            wh = C.smoothstep(0.593, 0.602, v.co.z)
            if wh > 1e-4: v_h.add([v.index], wh, "REPLACE")
            if 1.0 - wh > 1e-4: v_j.add([v.index], 1.0 - wh, "REPLACE")
        ob.modifiers.new("DummyRig", "ARMATURE").object = arm_obj

    segs = {nm: (Vector(h), Vector(t)) for nm, _, h, t in BONE_SPECS}
    shirt_like = list(by_role.get("shirt", ())) + list(extra_shirt or ())

    for role, objs in (("body", by_role.get("body", ())), ("shirt", shirt_like)):
        for ob in objs:
            is_main_shirt = (role == "shirt" and "shirt" in ob.name.lower() and all(k not in ob.name.lower() for k in ("collar", "seam", "cuff")))
            s_gates = _shirt_arm_gates(ob.data, 0.335) if is_main_shirt else None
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
            if is_main_shirt:
                sp = ob.modifiers.new("ShirtPoseSmooth", "SMOOTH")
                sp.factor, sp.iterations = 0.25, 1


def _boundary_loops(bm: Any) -> list[list[Any]]:
    seen, loops = set(), []
    for e0 in [e for e in bm.edges if e.is_boundary]:
        if e0 in seen: continue
        comp, st = [], [e0]; seen.add(e0)
        while st:
            e = st.pop(); comp.append(e)
            for v in e.verts:
                for ne in v.link_edges:
                    if ne.is_boundary and ne not in seen: seen.add(ne); st.append(ne)
        loops.append(comp)
    return loops


def cap_boundary_loops(bm: Any) -> None:
    """Close open GLB loops smoothly: 2-ring neck extension (0 step-seam!) & clean watertight boundary caps."""
    for comp in _boundary_loops(bm):
        verts = list({v for e in comp for v in e.verts})
        ctr = sum((v.co for v in verts), Vector()) / max(1, len(verts))
        if 0.45 <= ctr.z <= 0.55 and abs(ctr.x) < 0.14:
            cur_edges = comp
            for dz, sc in ((-0.020, 0.97), (-0.036, 0.86)):
                ext = bmesh.ops.extrude_edge_only(bm, edges=cur_edges)
                cur_edges = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMEdge)]
                for g in ext["geom"]:
                    if isinstance(g, bmesh.types.BMVert):
                        g.co.x = ctr.x + (g.co.x - ctr.x) * sc
                        g.co.y = ctr.y + (g.co.y - ctr.y) * sc
                        g.co.z += dz
    if (bnd := [e for e in bm.edges if e.is_boundary]):
        bmesh.ops.triangulate(bm, faces=bmesh.ops.holes_fill(bm, edges=bnd, sides=64)["faces"])
    for comp in _boundary_loops(bm):
        ctr = bm.verts.new(sum((v.co for e in comp for v in e.verts), Vector()) / (2.0 * len(comp)))
        for e in comp: bm.faces.new((e.verts[0], e.verts[1], ctr))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()


def cap_shirt_cuffs_and_holes(bm_s: Any) -> None:
    """Build plush rolled ribbed wrist cuffs sealing snugly onto wrists + uniform rolled crew-neck collar return."""
    for comp in _boundary_loops(bm_s):
        vlist = list({v for e in comp for v in e.verts})
        ctr = sum((v.co for v in vlist), Vector()) / max(1, len(vlist))
        if len(comp) <= 6:
            bmesh.ops.holes_fill(bm_s, edges=comp, sides=8)
        elif abs(ctr.x) > 0.20 and 0.05 <= ctr.z <= 0.25:
            # Smooth rounded ribbed cuff hem lip hugging wrist cleanly (0 dark cave, 0 jagged 14-gon rim!)
            in_dir = Vector((-0.002 if ctr.x > 0 else 0.002, 0.009, 0.003))
            ext = bmesh.ops.extrude_edge_only(bm_s, edges=comp)
            for g in ext["geom"]:
                if isinstance(g, bmesh.types.BMVert):
                    g.co = ctr + (g.co - ctr) * 0.94 + in_dir
        elif 0.47 <= ctr.z <= 0.54 and abs(ctr.x) < 0.12:
            cur_edges = comp
            for sc, dz in ((0.94, 0.0025), (0.86, -0.009)):
                ext = bmesh.ops.extrude_edge_only(bm_s, edges=cur_edges)
                cur_edges = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMEdge)]
                for g in ext["geom"]:
                    if isinstance(g, bmesh.types.BMVert):
                        g.co.x = ctr.x + (g.co.x - ctr.x) * sc
                        g.co.y = ctr.y + (g.co.y - ctr.y) * sc
                        g.co.z += dz


def clean_clothing_and_hair(body_obj: Any, shirt_obj: Any, pants_obj: Any, hair_obj: Any) -> None:
    """Smooth neck (0 step-seam), snug tapered olive cuffs (0 black voids, Solidify>=3.5mm), ribbed crew collar & silky sideburns."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    if body_obj is not None and shirt_obj is not None:
        bm = bmesh.new(); bm.from_mesh(body_obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        cap_boundary_loops(bm)
        neck_vs = [v for v in bm.verts if 0.482 <= v.co.z <= 0.556 and abs(v.co.x) < 0.095]
        for _ in range(5):
            bmesh.ops.smooth_vert(bm, verts=neck_vs, factor=0.48, use_axis_x=True, use_axis_y=True, use_axis_z=False)
        for v in bm.verts:
            p = v.co
            if p.z > 0.430 and abs(p.x) > 0.080:
                sh_w = C.smoothstep(0.082, 0.205, abs(p.x)) * C.smoothstep(0.430, 0.485, p.z)
                v.co.z -= 0.014 * sh_w
            if 0.09 <= p.z <= 0.37 and abs(p.x) <= 0.135:
                v.co -= v.normal * 0.007
            elif 0.44 <= p.z <= 0.492 and abs(p.x) < 0.14:
                t_nk = 1.0 - C.smoothstep(0.462, 0.492, p.z)
                v.co.x *= (1.0 - 0.14 * t_nk)
                v.co.y = -0.042 + (p.y + 0.042) * (1.0 - 0.12 * t_nk)
            elif p.x > 0.20 and p.y > -0.236 and 0.03 <= p.z <= 0.17:
                t_w = C.smoothstep(-0.236, -0.200, p.y)
                cx_a, cz_a = 0.278, 0.104
                rv = Vector((p.x - cx_a, 0.0, p.z - cz_a))
                if rv.length > 0.008:
                    tgt_r = rv.length + (0.0280 - rv.length) * t_w
                    rn = rv.normalized()
                    v.co.x, v.co.z = cx_a + rn.x * tgt_r, cz_a + rn.z * tgt_r
                else:
                    v.co = Vector((0.278, -0.190, 0.104))  # Keep wrist-cap center centered inside forearm.L sleeve
            elif p.x < -0.20 and p.y > -0.298 and 0.09 <= p.z <= 0.23:
                t_w = C.smoothstep(-0.298, -0.262, p.y)
                cx_a, cz_a = -0.287, 0.163
                rv = Vector((p.x - cx_a, 0.0, p.z - cz_a))
                if rv.length > 0.008:
                    tgt_r = rv.length + (0.0260 - rv.length) * t_w
                    rn = rv.normalized()
                    v.co.x, v.co.z = cx_a + rn.x * tgt_r, cz_a + rn.z * tgt_r
                else:
                    v.co = Vector((-0.287, -0.248, 0.163))  # Keep wrist-cap center centered inside forearm.R sleeve
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(body_obj.data); bm.free(); body_obj.data.update()

        body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
        bm_s = bmesh.new(); bm_s.from_mesh(shirt_obj.data); bmesh.ops.remove_doubles(bm_s, verts=bm_s.verts, dist=1e-4); bm_s.faces.ensure_lookup_table()
        for v in bm_s.verts:
            p = v.co
            if p.z > 0.430 and abs(p.x) > 0.080:
                sh_w = C.smoothstep(0.082, 0.205, abs(p.x)) * C.smoothstep(0.430, 0.485, p.z)
                v.co.z -= 0.015 * sh_w
                v.co.x *= (1.0 - 0.032 * sh_w)  # Round outer acromion corner smoothly into deltoid
            if p.z > 0.482 and abs(p.x) <= 0.135:
                cw = C.smoothstep(0.482, 0.498, p.z)
                dx, dy = p.x + 0.006, p.y + 0.041
                ang = math.atan2(dy, dx)
                tgt_r = 0.0625 + 0.0020 * math.cos(2.0 * ang)
                cur_r = max(1e-4, math.hypot(dx, dy))
                new_r = cur_r + (tgt_r - cur_r) * (0.76 * cw)
                v.co.x = -0.006 + (dx / cur_r) * new_r
                v.co.y = -0.041 + (dy / cur_r) * new_r
                tgt_z = 0.4935 + 0.0088 * math.sin(ang)
                v.co.z = p.z + (tgt_z - p.z) * (0.86 * cw)
                loc, _, _, _ = body_bvh.find_nearest(v.co, 0.025)
                if loc is not None and (rad := Vector((v.co.x + 0.006, v.co.y + 0.041, 0.0))).length > 1e-4:
                    rad.normalize()
                    if (gap := (v.co - loc).dot(rad)) < 0.0018: v.co += rad * (0.0020 - gap)
            elif p.x > 0.205 and p.y < -0.118 and 0.05 <= p.z <= 0.24:
                tw = C.smoothstep(-0.118, -0.168, p.y)
                cx_t, cz_t = 0.278, 0.104
                v.co.x += (cx_t - 0.269) * (0.95 * tw)
                v.co.y = p.y + (min(p.y - 0.036, -0.225) - p.y) * (0.96 * C.smoothstep(-0.165, -0.188, p.y)) - 0.021 * tw
                v.co.z += (cz_t - 0.119) * (0.96 * tw)
                rv = Vector((v.co.x - cx_t, 0.0, v.co.z - cz_t))
                if rv.length > 0.015:
                    tgt_r = rv.length + (0.0256 - rv.length) * (0.98 * tw)
                    rv_n = rv.normalized()
                    v.co.x, v.co.z = cx_t + rv_n.x * tgt_r, cz_t + rv_n.z * tgt_r
            elif p.x < -0.205 and p.y < -0.185 and 0.10 <= p.z <= 0.28:
                tw = C.smoothstep(-0.185, -0.238, p.y)
                cx_t, cz_t = -0.287, 0.163
                v.co.x += (cx_t + 0.282) * (0.95 * tw)
                v.co.y = p.y + (min(p.y - 0.022, -0.272) - p.y) * (0.90 * C.smoothstep(-0.236, -0.258, p.y)) - 0.015 * tw
                v.co.z += (cz_t - 0.169) * (0.96 * tw)
                rv = Vector((v.co.x - cx_t, 0.0, v.co.z - cz_t))
                if rv.length > 0.015:
                    tgt_r = rv.length + (0.0252 - rv.length) * (0.98 * tw)
                    rv_n = rv.normalized()
                    v.co.x, v.co.z = cx_t + rv_n.x * tgt_r, cz_t + rv_n.z * tgt_r
            elif -0.04 <= p.z <= 0.115 and abs(p.x) <= 0.195 and (rad := Vector((p.x, p.y + 0.075, 0.0))).length > 1e-4:
                v.co += rad.normalized() * (0.005 * (1.0 - C.smoothstep(0.010, 0.115, p.z)))
            elif 0.15 <= p.z <= 0.45 and abs(p.x) <= 0.195 and p.y < -0.06:
                # Subtle organic cloth tension folds across chest/armpits (cleanly masked clear of chest decal circle!)
                d_dec = math.hypot(p.x, p.z - 0.355)
                fold_gate = C.smoothstep(0.052, 0.088, d_dec) * C.smoothstep(0.15, 0.22, p.z) * (1.0 - C.smoothstep(0.41, 0.46, p.z))
                if fold_gate > 0.01:
                    rip = 0.0018 * math.sin(36.0 * p.z + 18.0 * abs(p.x) + 0.8) + 0.0011 * math.cos(54.0 * p.z - 28.0 * p.x)
                    v.co.y -= rip * fold_gate
        cap_shirt_cuffs_and_holes(bm_s)
        col_vs = [v for v in bm_s.verts if v.co.z > 0.480 and abs(v.co.x) < 0.13]
        cuff_vs = [v for v in bm_s.verts if (v.co.x > 0.22 and v.co.y < -0.155) or (v.co.x < -0.22 and v.co.y < -0.220)]
        for _ in range(5):
            bmesh.ops.smooth_vert(bm_s, verts=col_vs, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bmesh.ops.smooth_vert(bm_s, verts=cuff_vs, factor=0.40, use_axis_x=True, use_axis_y=False, use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        bm_s.to_mesh(shirt_obj.data); bm_s.free(); shirt_obj.data.update()
        sm = shirt_obj.modifiers.new("ShirtRelax", "SMOOTH")
        sm.factor, sm.iterations = 0.22, 1
        sol = shirt_obj.modifiers.new("ShirtThickness", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_even_offset = 0.0052, 1.0, False
        sol.nonmanifold_thickness_mode, sol.nonmanifold_boundary_mode = "CONSTRAINTS", "FLAT"
        sub = shirt_obj.modifiers.new("ShirtSmoothSub", "SUBSURF")
        sub.levels, sub.render_levels = 1, 1
        bpy.context.view_layer.update()
        ev_s = shirt_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me_se = ev_s.to_mesh()
        s_bvh = BVHTree.FromPolygons([v.co for v in me_se.vertices], [list(p.vertices) for p in me_se.polygons])
        for v in body_obj.data.vertices:
            p = v.co
            if not ((p.x > 0.20 and p.y > -0.206 and 0.02 <= p.z <= 0.28) or (p.x < -0.20 and p.y > -0.268 and 0.06 <= p.z <= 0.28)):
                continue
            if math.hypot(p.x - (0.278 if p.x > 0 else -0.287), p.z - (0.104 if p.x > 0 else 0.163)) < 0.012:
                continue
            sloc, snrm, _, _ = s_bvh.find_nearest(p, 0.032)
            if sloc is not None and (p - sloc).dot(snrm) > -0.0008:
                v.co = sloc - snrm * 0.0020
        ev_s.to_mesh_clear()
        body_obj.data.update()

    if pants_obj is not None:
        for v in pants_obj.data.vertices:
            if v.co.z > -0.025 and abs(v.co.x) < 0.22 and (rad := Vector((v.co.x, v.co.y + 0.075, 0.0))).length > 1e-4:
                v.co -= rad.normalized() * (0.009 * C.smoothstep(-0.025, 0.020, v.co.z))
        pants_obj.data.update()
    _ = hair_obj  # Rebuilt as layered feathered hair-strand cards by hero_dummy_details.build_feathered_hair_cards()
