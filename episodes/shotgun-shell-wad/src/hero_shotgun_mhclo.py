"""hero_shotgun_mhclo.py — Pure-Python MakeHuman `.mhclo` Sculpted Garment Fitter, UnderClothes Shrink & 3D Belt."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.kdtree import KDTree  # type: ignore[import-not-found]

MHCLO_DIR = Path(__file__).resolve().parent.parent / "assets" / "mhclo"


def _parse_obj(obj_path: Path) -> tuple[list[tuple[float, float]], list[list[int]], list[list[int]]]:
    uvs, faces, fuvs, nv = [], [], [], 0
    for raw in obj_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if s.startswith("v "):
            nv += 1
        elif s.startswith("vt "):
            p = s.split()
            uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            fv, fvt = [], []
            for tok in s.split()[1:]:
                sp = tok.split("/")
                vi = int(sp[0])
                fv.append(vi - 1 if vi > 0 else nv + vi)
                ti = int(sp[1]) if (len(sp) > 1 and sp[1]) else 0
                fvt.append((ti - 1 if ti > 0 else len(uvs) + ti) if ti else -1)
            if len(fv) >= 3:
                faces.append(fv); fuvs.append(fvt)
    return uvs, faces, fuvs


def _parse_del_verts(tokens: list[str]) -> set[int]:
    out, i = set(), 0
    while i < len(tokens):
        if i + 2 < len(tokens) and tokens[i + 1] == "-":
            a, b = int(tokens[i]), int(tokens[i + 2])
            out.update(range(min(a, b), max(a, b) + 1)); i += 3
        else:
            if tokens[i].lstrip("-").isdigit():
                out.add(int(tokens[i]))
            i += 1
    return out


def load_mhclo_garment(
    stem: str, body_obj: Any, arm: Any, actor_root: Any, col: Any, obj_name: str, materials: list[Any],
    subdiv_level: int = 1, tuck_waist_z: float | None = None, taper_boot_shaft_z: float | None = None,
    sole_split_z: float | None = None, flare_cuff_z: float | None = None,
) -> tuple[Any, set[int]]:
    """Fit real MakeHuman `.mhclo` + `.obj` onto `Human` with exact Rigify DEF-* vertex-weight interpolation."""
    mp, op = MHCLO_DIR / f"{stem}.mhclo", MHCLO_DIR / f"{stem}.obj"
    if not mp.is_file() or not op.is_file():
        raise FileNotFoundError(f"Missing staged MHCLO garment: {mp} / {op}")
    obj_uvs, faces, face_uvs = _parse_obj(op)
    bvs = [v.co.copy() for v in body_obj.data.vertices]
    sx = sy = sz = 0.1
    in_v, in_d, pts, anchors, dtoks = False, False, [], [], []

    for raw in mp.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("x_scale "):
            _, a, b, r = s.split(); sx = abs(bvs[int(a)].x - bvs[int(b)].x) / max(1e-6, float(r))
        elif s.startswith("z_scale "):
            _, a, b, r = s.split(); sy = abs(bvs[int(a)].y - bvs[int(b)].y) / max(1e-6, float(r))
        elif s.startswith("y_scale "):
            _, a, b, r = s.split(); sz = abs(bvs[int(a)].z - bvs[int(b)].z) / max(1e-6, float(r))
        elif s.startswith("verts "):
            in_v, in_d = True, False
        elif s.startswith("delete_verts"):
            in_v, in_d = False, True; dtoks.extend(s.split()[1:])
        elif in_d:
            dtoks.extend(s.split())
        elif in_v:
            toks = s.split()
            if len(toks) == 1:
                v0 = int(toks[0]); pts.append(bvs[v0].copy()); anchors.append(((v0,), (1.0,)))
            elif len(toks) >= 9:
                v0, v1, v2 = int(toks[0]), int(toks[1]), int(toks[2])
                w0, w1, w2 = float(toks[3]), float(toks[4]), float(toks[5])
                ox, oy, oz = float(toks[6]), float(toks[7]), float(toks[8])
                base = bvs[v0] * w0 + bvs[v1] * w1 + bvs[v2] * w2
                pts.append(base + Vector((ox * sx, -oz * sy, oy * sz)))
                anchors.append(((v0, v1, v2), (w0, w1, w2)))

    if tuck_waist_z is not None:
        for p in pts:
            if p.z < tuck_waist_z and abs(p.x) < 0.24:
                t = max(0.0, min(1.0, (tuck_waist_z - p.z) / 0.08))
                p.x *= 1.0 - 0.06 * t; p.y = -0.015 + (p.y + 0.015) * (1.0 - 0.09 * t)
    def _leg_axis_bins(z_lo: float, z_hi: float) -> dict[tuple[int, int], tuple[float, float]]:
        acc: dict[tuple[int, int], list[float]] = {}
        for p in pts:
            if z_lo <= p.z <= z_hi:
                k = (1 if p.x >= 0.0 else -1, int(p.z * 25.0))
                b = acc.setdefault(k, [0.0, 0.0, 0.0])
                b[0] += p.x; b[1] += p.y; b[2] += 1.0
        return {k: (v[0] / v[2], v[1] / v[2]) for k, v in acc.items() if v[2] > 0.0}

    if flare_cuff_z is not None:
        bins = _leg_axis_bins(0.01, flare_cuff_z + 0.06)
        for p in pts:
            if p.z < flare_cuff_z:
                u = max(0.0, min(1.0, (flare_cuff_z - p.z) / 0.22))
                t = u * u * (3.0 - 2.0 * u)
                side, bi = (1 if p.x >= 0.0 else -1), int(p.z * 25.0)
                cx, cy = bins.get((side, bi)) or bins.get((side, bi + 1)) or (0.195 * side, -0.020)
                dx, dy = p.x - cx, p.y - cy
                rr = math.hypot(dx, dy)
                if rr > 1e-4:
                    p.x += (dx / rr) * (0.0085 * t)
                    p.y += (dy / rr) * (0.0085 * t)
    if taper_boot_shaft_z is not None:
        bins = _leg_axis_bins(taper_boot_shaft_z, 0.38)
        for p in pts:
            if p.z > taper_boot_shaft_z:
                t = max(0.0, min(1.0, (p.z - taper_boot_shaft_z) / 0.16))
                side, bi = (1 if p.x >= 0.0 else -1), int(p.z * 25.0)
                cx, cy = bins.get((side, bi)) or bins.get((side, bi - 1)) or (0.195 * side, -0.015)
                p.x = cx + (p.x - cx) * (1.0 - 0.18 * t); p.y = cy + (p.y - cy) * (1.0 - 0.18 * t)

    me = bpy.data.meshes.new(f"{obj_name}_Mesh")
    for m in materials:
        me.materials.append(m)
    me.from_pydata([tuple(p) for p in pts], [], faces)
    if obj_uvs and len(face_uvs) == len(me.polygons):
        uvl = me.uv_layers.new(name="UVMap")
        for pi, poly in enumerate(me.polygons):
            fvt = face_uvs[pi]
            for li, l_idx in enumerate(poly.loop_indices):
                ti = fvt[li] if li < len(fvt) else -1
                if 0 <= ti < len(obj_uvs):
                    uvl.data[l_idx].uv = obj_uvs[ti]
    for poly in me.polygons:
        poly.use_smooth = True
        if sole_split_z is not None and len(materials) > 1:
            avg_z = sum(pts[vi].z for vi in poly.vertices) / max(1, len(poly.vertices))
            poly.material_index = 1 if avg_z < sole_split_z else 0
    me.update()

    obj = bpy.data.objects.new(obj_name, me)
    obj.parent = arm if body_obj.parent is arm else actor_root
    obj.matrix_parent_inverse = body_obj.matrix_parent_inverse.copy()
    obj.location, obj.rotation_euler, obj.scale = body_obj.location.copy(), body_obj.rotation_euler.copy(), body_obj.scale.copy()
    obj.visible_shadow = True
    col.objects.link(obj)

    src_vgs, dst_vgs = body_obj.vertex_groups, {}
    vg_cache = [[(g.group, g.weight) for g in v.groups] for v in body_obj.data.vertices]
    n_src = len(vg_cache)
    for ci, (a_vs, a_ws) in enumerate(anchors):
        accum: dict[int, float] = {}
        for vi, wt in zip(a_vs, a_ws):
            if wt > 1e-6 and vi < n_src:
                for gi, gw in vg_cache[vi]:
                    accum[gi] = accum.get(gi, 0.0) + gw * wt
        tot = sum(accum.values())
        if tot <= 1e-6:
            continue
        for gi, val in accum.items():
            wn = val / tot
            if wn < 0.002:
                continue
            vg = dst_vgs.get(gi) or obj.vertex_groups.new(name=src_vgs[gi].name)
            dst_vgs[gi] = vg
            vg.add((ci,), wn, "REPLACE")

    arm_mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object, arm_mod.use_vertex_groups = arm, True
    if subdiv_level > 0:
        sub = obj.modifiers.new(name="Subdivision", type="SUBSURF")
        sub.levels = sub.render_levels = subdiv_level
    return obj, _parse_del_verts(dtoks)


def apply_underclothes_shrink_and_mask(body_obj: Any, covered_delete_verts: set[int]) -> dict[str, int]:
    """Keep Human 100% skin-only (1 slot), apply `UnderClothes_Shrink (-0.011)` BEFORE Armature & mask interior skin."""
    for mod in list(body_obj.modifiers):
        if any(k in mod.name.lower() for k in ("suit", "shoes04", "underclothes_shrink", "underclothes_mask")):
            body_obj.modifiers.remove(mod)
    me = body_obj.data
    while len(me.materials) > 1:
        me.materials.pop()
    for poly in me.polygons:
        poly.material_index = 0
    me.update()

    hand_vg = {
        g.index for g in body_obj.vertex_groups
        if any(k in g.name.lower() for k in ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky", "fingernail"))
    }
    shrink_vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    mask_vg = body_obj.vertex_groups.get("UnderClothes_Mask") or body_obj.vertex_groups.new(name="UnderClothes_Mask")
    s_ids, m_ids = [], []
    for i, v in enumerate(me.vertices):
        hw = sum(g.weight for g in v.groups if g.group in hand_vg)
        if v.co.z < 1.505 and hw < 0.25:
            s_ids.append(i)
        if hw < 0.10 and v.co.z < 1.465 and (i in covered_delete_verts or abs(v.co.x) < 0.36):
            m_ids.append(i)
    if s_ids:
        shrink_vg.add(s_ids, 1.0, "REPLACE")
    if m_ids:
        mask_vg.add(m_ids, 1.0, "REPLACE")

    disp = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    disp.vertex_group, disp.direction, disp.mid_level, disp.strength = shrink_vg.name, "NORMAL", 0.0, -0.011
    idx_d = list(body_obj.modifiers).index(disp)
    while idx_d > 0:
        body_obj.modifiers.move(idx_d, idx_d - 1); idx_d -= 1
    mm = body_obj.modifiers.new(name="UnderClothes_Mask", type="MASK")
    mm.vertex_group, mm.invert_vertex_group = mask_vg.name, True
    return {"skin_materials": len(me.materials), "shrink_verts": len(s_ids), "masked_verts": len(m_ids)}


def build_3d_buckled_belt(pants_obj: Any, arm: Any, actor_root: Any, col: Any, mat_belt: Any, mat_buckle: Any) -> Any:
    """Build real beveled 3D leather waist belt + brushed gunmetal prong buckle weighted onto cargo trouser waist."""
    pvs = [v.co.copy() for v in pants_obj.data.vertices]
    wp = [p for p in pvs if 1.035 <= p.z <= 1.095]
    cx, cy = sum(p.x for p in wp) / max(1, len(wp)), sum(p.y for p in wp) / max(1, len(wp))
    z_bot, z_top, n_seg = 1.044, 1.084, 48
    radii = []
    for k in range(n_seg):
        th = 2.0 * math.pi * k / n_seg
        ux, uy = math.cos(th), math.sin(th)
        cand = [(p.x - cx) * ux + (p.y - cy) * uy for p in wp if abs(math.atan2(p.y - cy, p.x - cx) - math.atan2(uy, ux)) < 0.20]
        radii.append(max(cand) if cand else 0.155)
    sm_r = [0.25 * radii[(k - 1) % n_seg] + 0.50 * radii[k] + 0.25 * radii[(k + 1) % n_seg] for k in range(n_seg)]

    bm, rings = bmesh.new(), []
    for k in range(n_seg):
        th = 2.0 * math.pi * k / n_seg
        ux, uy, ri, ro = math.cos(th), math.sin(th), sm_r[k] + 0.0008, sm_r[k] + 0.0068
        rings.append([bm.verts.new((cx + r * ux, cy + r * uy, z)) for r, z in ((ri, z_bot), (ro, z_bot), (ro, z_top), (ri, z_top))])
    for k in range(n_seg):
        r0, r1 = rings[k], rings[(k + 1) % n_seg]
        for j in range(4):
            f = bm.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4]))
            f.material_index, f.smooth = 0, True

    fy, zc = cy - sm_r[(3 * n_seg) // 4] - 0.0085, 0.5 * (z_bot + z_top)
    for pos, dims, mi in (
        ((0.0, fy, zc + 0.022), (0.058, 0.008, 0.006), 1), ((0.0, fy, zc - 0.022), (0.058, 0.008, 0.006), 1),
        ((-0.027, fy, zc), (0.007, 0.009, 0.050), 1), ((0.027, fy, zc), (0.007, 0.009, 0.050), 1),
        ((0.002, fy - 0.002, zc), (0.026, 0.004, 0.005), 1), ((0.044, fy + 0.002, zc), (0.012, 0.012, 0.046), 0),
    ):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * dims[0] + pos[0], v.co.y * dims[1] + pos[1], v.co.z * dims[2] + pos[2]))
        for f in {fa for v in ret["verts"] for fa in v.link_faces}:
            f.material_index, f.smooth = mi, False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Target_Tactical_Belt_Mesh")
    me.materials.append(mat_belt); me.materials.append(mat_buckle)
    bm.to_mesh(me); bm.free(); me.update()

    belt_obj = bpy.data.objects.new("Target_Tactical_Belt", me)
    belt_obj.parent, belt_obj.matrix_parent_inverse = pants_obj.parent, pants_obj.matrix_parent_inverse.copy()
    belt_obj.location, belt_obj.rotation_euler, belt_obj.scale = pants_obj.location.copy(), pants_obj.rotation_euler.copy(), pants_obj.scale.copy()
    belt_obj.visible_shadow = True
    col.objects.link(belt_obj)

    kd = KDTree(len(pvs))
    for i, co in enumerate(pvs):
        kd.insert(co, i)
    kd.balance()
    src_vgs, src_verts, dst_vgs = pants_obj.vertex_groups, pants_obj.data.vertices, {}
    for bi, v in enumerate(me.vertices):
        _, pi, _ = kd.find(v.co)
        for g in src_verts[pi].groups:
            if g.weight >= 0.005:
                vg = dst_vgs.get(g.group) or belt_obj.vertex_groups.new(name=src_vgs[g.group].name)
                dst_vgs[g.group] = vg; vg.add([bi], g.weight, "REPLACE")
    arm_mod = belt_obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object, arm_mod.use_vertex_groups = arm, True
    return belt_obj


def bind_vest_armature_datatransfer(obj: Any, body_obj: Any, arm: Any, actor_root: Any) -> None:
    """Transfer smooth torso/chest/clavicle weights from `Human` via DataTransfer + attach ARMATURE modifier."""
    obj.parent, obj.matrix_parent_inverse = (arm if body_obj.parent is arm else actor_root), body_obj.matrix_parent_inverse.copy()
    obj.location, obj.rotation_euler, obj.scale = body_obj.location.copy(), body_obj.rotation_euler.copy(), body_obj.scale.copy()
    dt = obj.modifiers.new(name="Vest_DataTransfer", type="DATA_TRANSFER")
    dt.object, dt.use_vert_data, dt.data_types_verts, dt.vert_mapping = body_obj, True, {"VGROUP_WEIGHTS"}, "POLYINTERP_NEAREST"
    bpy.context.view_layer.update()
    try:
        bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active = obj
        bpy.ops.object.datalayout_transfer(modifier=dt.name); bpy.ops.object.modifier_apply(modifier=dt.name)
    except Exception:  # noqa: BLE001
        if dt.name in obj.modifiers:
            obj.modifiers.remove(dt)
    keep_toks = ("spine", "chest", "torso", "pelvis", "shoulder", "clavicle", "breast", "rib")
    for vg in [g for g in obj.vertex_groups if not any(t in g.name.lower() for t in keep_toks)]:
        obj.vertex_groups.remove(vg)
    ch_vg = obj.vertex_groups.get("DEF-spine.003") or obj.vertex_groups.new(name="DEF-spine.003")
    sh_idxs = {g.index for g in obj.vertex_groups if "shoulder" in g.name.lower() or "clavicle" in g.name.lower()}
    for i, v in enumerate(obj.data.vertices):
        ws = [(g.group, (min(0.40, g.weight) if g.group in sh_idxs else g.weight)) for g in v.groups if g.weight > 0.005]
        tot = sum(w for _, w in ws)
        if tot <= 1e-4:
            ch_vg.add((i,), 1.0, "REPLACE")
        else:
            for gi, w in ws:
                obj.vertex_groups[gi].add((i,), w / tot, "REPLACE")
    arm_mod = obj.modifiers.new(name="Armature", type="ARMATURE"); arm_mod.object, arm_mod.use_vertex_groups = arm, True


def build_inner_cummerbund_liner(shirt_torso: list[Vector], body_obj: Any, arm: Any, actor_root: Any, col: Any, mat_liner: Any) -> Any:
    """Build snug wrap-around side cummerbund/inner lining (+4.5mm outside shirt torso) eliminating hollow armpit/hem voids."""
    n_seg, z_levels = 36, (1.105, 1.155, 1.210, 1.265, 1.320, 1.375, 1.430)
    bm, out_rings, in_rings = bmesh.new(), [], []
    for zl in z_levels:
        band = [p for p in shirt_torso if abs(p.z - zl) <= 0.040]
        cy = sum(p.y for p in band) / max(1, len(band)) if band else -0.028
        rads = []
        for k in range(n_seg):
            th = 2.0 * math.pi * k / n_seg
            ux, uy = math.cos(th), math.sin(th)
            cand = [p.x * ux + (p.y - cy) * uy for p in band if abs(((math.atan2(p.y - cy, p.x) - th + math.pi) % (2.0 * math.pi)) - math.pi) < 0.24]
            rads.append((max(cand) if cand else 0.135) + 0.0045)
        sm = [0.25 * rads[(k - 1) % n_seg] + 0.50 * rads[k] + 0.25 * rads[(k + 1) % n_seg] for k in range(n_seg)]
        out_rings.append([bm.verts.new((sm[k] * math.cos(2.0 * math.pi * k / n_seg), cy + sm[k] * math.sin(2.0 * math.pi * k / n_seg), zl)) for k in range(n_seg)])
        in_rings.append([bm.verts.new(((sm[k] - 0.003) * math.cos(2.0 * math.pi * k / n_seg), cy + (sm[k] - 0.003) * math.sin(2.0 * math.pi * k / n_seg), zl)) for k in range(n_seg)])
    for r_i in range(len(z_levels) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((out_rings[r_i][k], out_rings[r_i][kn], out_rings[r_i + 1][kn], out_rings[r_i + 1][k])).smooth = True
            bm.faces.new((in_rings[r_i][kn], in_rings[r_i][k], in_rings[r_i + 1][k], in_rings[r_i + 1][kn])).smooth = True
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((in_rings[0][k], in_rings[0][kn], out_rings[0][kn], out_rings[0][k])).smooth = True
        bm.faces.new((out_rings[-1][k], out_rings[-1][kn], in_rings[-1][kn], in_rings[-1][k])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Target_Vest_InnerLiner_Mesh"); me.materials.append(mat_liner); bm.to_mesh(me); bm.free(); me.update()
    liner = bpy.data.objects.new("Target_Vest_InnerLiner", me); liner.visible_shadow = True; col.objects.link(liner)
    bind_vest_armature_datatransfer(liner, body_obj, arm, actor_root)
    return liner
