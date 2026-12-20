"""crossbow_strand_hair.py — V40 Groomed Cycles Strand Hair (real `Curves` hair + Principled Hair BSDF, <= 350 lines).

Replaces the "helmet" look of MakeHuman hair cards: thousands of 3D strands are grown ON the evaluated hair-card shell
(flow field projected onto the shell tangent plane, re-snapped every step so the groom keeps the hairstyle volume),
then bone-parented to the head deform bone so they follow every head turn. The card shell stays as a dark scalp base.
"""
from __future__ import annotations

import random
from typing import Any, Callable

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

FlowFn = Callable[[Vector, Vector], Vector]


def hair_material(name: str, *, melanin: float, redness: float, rough: float = 0.34, tint: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    """Physically-based Chiang Principled Hair (melanin parametrisation, root-to-tip melanin variation, zero plastic)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    if hasattr(hb, "model"):
        try: hb.model = "CHIANG"
        except Exception: pass  # noqa: BLE001
    if hasattr(hb, "parametrization"):
        hb.parametrization = "MELANIN"
    info = nt.nodes.new("ShaderNodeHairInfo")
    rnd = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(info.outputs["Random"], rnd.inputs["Value"])
    rnd.inputs["To Min"].default_value, rnd.inputs["To Max"].default_value = melanin - 0.06, min(1.0, melanin + 0.05)
    nt.links.new(rnd.outputs["Result"], hb.inputs["Melanin"])
    for key, val in (("Melanin Redness", redness), ("Roughness", rough), ("Radial Roughness", 0.30), ("Coat", 0.12),
                     ("IOR", 1.55), ("Random Roughness", 0.18), ("Random Color", 0.10)):
        if key in hb.inputs:
            hb.inputs[key].default_value = val
    if "Tint" in hb.inputs:
        hb.inputs["Tint"].default_value = (*tint, 1.0)
    nt.links.new(hb.outputs[0], out.inputs["Surface"])
    return mat


def _shell_bvh(shells: list[Any]) -> tuple[BVHTree, list[tuple[Vector, Vector, Vector, float]], Vector]:
    deps = bpy.context.evaluated_depsgraph_get()
    verts: list[Vector] = []
    polys: list[tuple[int, ...]] = []
    tris: list[tuple[Vector, Vector, Vector, float]] = []
    for sh in shells:
        ev = sh.evaluated_get(deps)
        me = ev.to_mesh()
        base = len(verts)
        mw = ev.matrix_world
        verts.extend(mw @ v.co for v in me.vertices)
        me.calc_loop_triangles()
        for lt in me.loop_triangles:
            ids = tuple(base + i for i in lt.vertices)
            polys.append(ids)
            a, b, c = verts[ids[0]], verts[ids[1]], verts[ids[2]]
            tris.append((a, b, c, ((b - a).cross(c - a)).length * 0.5))
        ev.to_mesh_clear()
    center = sum(verts, Vector()) / max(1, len(verts))
    return BVHTree.FromPolygons(verts, polys), tris, center


def _outward(n: Vector, p: Vector, center: Vector) -> Vector:
    return n if n.dot(p - center) >= 0.0 else -n


def grow_strands(
    shells: list[Any], arm: Any, name: str, mat: Any, flow: FlowFn, *, n_strands: int, len_range: tuple[float, float],
    k_pts: int = 8, root_r: float = 0.000055, tip_r: float = 0.000012, lift: tuple[float, float] = (0.0006, 0.0022),
    seed: int = 7, clump: float = 0.0012, keep: Callable[[Vector, Vector], bool] | None = None,
    length_fn: Callable[[Vector], float] | None = None,
) -> Any:
    """Grow `n_strands` groomed strands over the evaluated shell(s) and bone-parent them to the head."""
    rng = random.Random(seed)
    bvh, tris, center = _shell_bvh([s for s in shells if s is not None])
    if not tris:
        return None
    cum, acc = [], 0.0
    for t in tris:
        acc += t[3]; cum.append(acc)
    import bisect
    positions: list[float] = []
    radii: list[float] = []
    made = 0
    tries = 0
    while made < n_strands and tries < n_strands * 4:
        tries += 1
        a, b, c, _ = tris[min(len(tris) - 1, bisect.bisect_left(cum, rng.random() * acc))]
        u, v = rng.random(), rng.random()
        if u + v > 1.0: u, v = 1.0 - u, 1.0 - v
        p = a + (b - a) * u + (c - a) * v
        n = _outward(((b - a).cross(c - a)).normalized(), p, center)
        if keep is not None and not keep(p, n):
            continue
        L = rng.uniform(*len_range) * (length_fn(p) if length_fn else 1.0)
        step = L / float(k_pts - 1)
        jit = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * clump
        pts = [p + n * lift[0]]
        d = flow(p, n)
        free = False
        for i in range(1, k_pts):
            t = i / float(k_pts - 1)
            q = pts[-1] + d * step
            if not free:
                hit = bvh.find_nearest(q)
                if hit[0] is not None:
                    nq = _outward(hit[1], hit[0], center)
                    q_s = hit[0] + nq * (lift[0] + (lift[1] - lift[0]) * t)
                    if (q_s - pts[-1]).length < 0.35 * step:
                        free = True
                    else:
                        q = q_s
                        d_new = flow(q, nq)
                        d = (d * 0.35 + d_new * 0.65).normalized()
            if free:
                d = (d + Vector((0.0, 0.0, -0.35))).normalized()
                q = pts[-1] + d * step * 0.45
            pts.append(q + jit * t * t)
        for i, q in enumerate(pts):
            positions.extend((q.x, q.y, q.z))
            radii.append(root_r + (tip_r - root_r) * (i / float(k_pts - 1)) ** 1.3)
        made += 1
    curves = bpy.data.hair_curves.new(name)
    curves.add_curves([k_pts] * made)
    curves.position_data.foreach_set("vector", positions)
    rad_attr = curves.attributes.get("radius") or curves.attributes.new("radius", "FLOAT", "POINT")
    rad_attr.data.foreach_set("value", radii)
    curves.materials.append(mat)
    obj = bpy.data.objects.new(name, curves)
    bpy.context.scene.collection.objects.link(obj)
    _parent_to_head(obj, arm)
    print(f"[StrandHair] `{name}`: {made} groomed strands x {k_pts} pts (len {len_range[0]*100:.1f}-{len_range[1]*100:.1f} cm)", flush=True)
    return obj


def _parent_to_head(obj: Any, arm: Any) -> None:
    if arm is None:
        return
    bone = next((b for b in ("DEF-head", "DEF-spine.006", "head", "Head") if b in arm.data.bones), None)
    if bone is None:
        return
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", bone
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    bone_world = arm.matrix_world @ pb.matrix
    tail_ofs = bone_world.to_3x3() @ Vector((0.0, pb.length, 0.0))
    parent_m = bone_world.copy(); parent_m.translation = bone_world.translation + tail_ofs
    obj.matrix_parent_inverse = parent_m.inverted()
    obj.matrix_basis = world
    bpy.context.view_layer.update()


def radial_crown_flow(crown: Vector, fwd: Vector, sweep: float = 0.35) -> FlowFn:
    """Short men's cut: strands radiate from the crown whorl, front swept forward-sideways, sides/back lie down."""
    def _f(p: Vector, n: Vector) -> Vector:
        rad = p - crown
        want = rad.normalized() + Vector((0.0, 0.0, -0.55)) + fwd.normalized() * sweep * max(0.0, rad.normalized().dot(fwd))
        t = want - n * want.dot(n)
        return t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, -1.0))
    return _f


def ponytail_flow(anchor: Vector, center: Vector) -> FlowFn:
    """Pulled-back ponytail: scalp strands converge on the tie point, then fall straight down the tail."""
    def _f(p: Vector, n: Vector) -> Vector:
        to_a = anchor - p
        behind = (p - center).dot((anchor - center).normalized())
        if to_a.length < 0.03 or (p.z < anchor.z - 0.01 and behind > 0.03):
            want = Vector((0.0, 0.0, -1.0)) + (anchor - center).normalized() * 0.10
        else:
            want = to_a.normalized() + Vector((0.0, 0.0, -0.15))
        t = want - n * want.dot(n)
        return t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, -1.0))
    return _f


def configure_cycles_curves() -> None:
    scn = bpy.context.scene
    cc = getattr(scn, "cycles_curves", None)
    if cc is not None:
        for attr, val in (("shape", "RIBBONS"), ("subdivisions", 2)):
            if hasattr(cc, attr):
                try: setattr(cc, attr, val)
                except Exception: pass  # noqa: BLE001
    if hasattr(scn.render, "hair_type"):
        scn.render.hair_type = "STRAND"

