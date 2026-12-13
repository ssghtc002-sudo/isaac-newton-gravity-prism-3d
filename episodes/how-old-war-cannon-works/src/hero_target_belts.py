"""hero_target_belts.py — Smooth Taut 5mm Buff-Leather Waist & Cross-Belts (Torso-Only Weights, ZERO SHRINKWRAP, <= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
from mathutils.kdtree import KDTree  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA

_TORSO_BONES = ("spine", "pelvis", "chest", "root")
_ARM_BONES = ("arm", "hand", "wrist", "finger", "thumb", "metacarpal", "clavicle", "shoulder")


def _torso_vert_indices(shirt: Any) -> set[int]:
    """Identify strictly torso vertices on `shirt` (100% excludes sleeves/arms/shoulders in A-pose)."""
    vnames = [g.name.lower() for g in shirt.vertex_groups]
    out: set[int] = set()
    for v in shirt.data.vertices:
        tw, aw = 0.0, 0.0
        for ge in v.groups:
            if ge.weight <= 1e-4:
                continue
            gn = vnames[ge.group]
            if any(k in gn for k in _TORSO_BONES):
                tw += ge.weight
            if any(k in gn for k in _ARM_BONES):
                aw += ge.weight
        if (tw >= 0.45 and aw < 0.18) or (not vnames and abs(v.co.x) < 0.21):
            out.add(v.index)
    return out


def _build_torso_bvh_and_kd(shirt: Any, torso_ids: set[int]) -> tuple[BVHTree, Any, list[int]]:
    """Build sleeve-free torso BVHTree + KDTree of torso-only vertices for zero-spike belt projection & weighting."""
    bm_t = bmesh.new()
    bm_t.from_mesh(shirt.data)
    bm_t.verts.ensure_lookup_table()
    drop_f = [f for f in bm_t.faces if not all(v.index in torso_ids for v in f.verts)]
    if drop_f:
        bmesh.ops.delete(bm_t, geom=drop_f, context="FACES")
    bvh_t = BVHTree.FromBMesh(bm_t)
    bm_t.free()
    t_list = sorted(torso_ids)
    kd = KDTree(len(t_list))
    for i, vi in enumerate(t_list):
        kd.insert(shirt.data.vertices[vi].co, i)
    kd.balance()
    return bvh_t, kd, t_list


def _sample_torso_weights_kd(kd: Any, t_list: list[int], shirt: Any, rig: Any, pt: Vector) -> dict[str, float]:
    """Sample strictly torso-only (`spine`/`pelvis`/`chest`/`root`) weights from `shirt` with guaranteed Z-bone fallback."""
    vnames = [g.name for g in shirt.vertex_groups]
    acc: dict[str, float] = {}
    w_sum = 0.0
    for _co, idx, dist in kd.find_n(pt, 8):
        inv_d = 1.0 / max(1e-4, dist)
        for ge in shirt.data.vertices[t_list[idx]].groups:
            if ge.weight <= 1e-4:
                continue
            gn = vnames[ge.group]
            gl = gn.lower()
            if any(k in gl for k in _TORSO_BONES) and not any(k in gl for k in _ARM_BONES):
                acc[gn] = acc.get(gn, 0.0) + ge.weight * inv_d
                w_sum += ge.weight * inv_d
    if w_sum > 1e-6:
        return {k: v / w_sum for k, v in acc.items()}
    best_b, best_d = "spine03", 99.0
    for b in rig.data.bones:
        bl = b.name.lower()
        if any(k in bl for k in _TORSO_BONES) and not any(k in bl for k in _ARM_BONES):
            d = abs(0.5 * (b.head_local.z + b.tail_local.z) - pt.z)
            if d < best_d:
                best_b, best_d = b.name, d
    return {best_b: 1.0}


def _bind_torso_leather(
    obj: Any, shirt: Any, rig: Any, kd: Any, t_list: list[int],
    thick_m: float, bevel_m: float = 0.0012, smooth_iters: int = 6,
    rigid_groups: list[tuple[list[int], Vector]] | None = None,
) -> None:
    """Bind leather belts/plates strictly to torso bones ONLY (ZERO arm weights, ZERO SHRINKWRAP) + Solidify + Bevel."""
    me = obj.data
    n_v = len(me.vertices)
    w_per_v: list[dict[str, float]] = [{} for _ in range(n_v)]
    if rigid_groups is not None:
        for idxs, ctr in rigid_groups:
            rw = _sample_torso_weights_kd(kd, t_list, shirt, rig, ctr)
            for vi in idxs:
                w_per_v[vi] = dict(rw)
    else:
        for v in me.vertices:
            w_per_v[v.index] = _sample_torso_weights_kd(kd, t_list, shirt, rig, v.co)
        adj: list[list[int]] = [[] for _ in range(n_v)]
        for e in me.edges:
            a, b = e.vertices[0], e.vertices[1]
            adj[a].append(b)
            adj[b].append(a)
        for _ in range(smooth_iters):
            nxt: list[dict[str, float]] = []
            for vi in range(n_v):
                acc: dict[str, float] = {k: val * 2.0 for k, val in w_per_v[vi].items()}
                for nb in adj[vi]:
                    for k, val in w_per_v[nb].items():
                        acc[k] = acc.get(k, 0.0) + val
                tot = sum(acc.values()) or 1.0
                nxt.append({k: val / tot for k, val in acc.items()})
            w_per_v = nxt

    for gn in sorted({k for wd in w_per_v for k in wd}):
        obj.vertex_groups.new(name=gn)
    for vi, wd in enumerate(w_per_v):
        for gn, wval in wd.items():
            if wval > 1e-4:
                obj.vertex_groups[gn].add([vi], wval, "REPLACE")

    obj.modifiers.new("RigArmature", type="ARMATURE").object = rig
    if thick_m > 0.0:
        sol = obj.modifiers.new("LeatherThick", type="SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim = thick_m, 1.0, True
    if bevel_m > 0.0:
        bv = obj.modifiers.new("EdgeBevel", type="BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_m, 2, "ANGLE", math.radians(38.0)
    SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)


def _smooth_taut_profile(vals: list[float], iters: int = 12, keep_min: bool = True, cyclic: bool = False) -> list[float]:
    """Smooth a 1D belt profile while bridging tautly outside raw surface envelope (zero pocket/fold crumpling)."""
    cur = list(vals)
    n = len(cur)
    for _ in range(iters):
        nxt = list(cur)
        for i in range(n):
            if cyclic:
                a, b = cur[(i - 1) % n], cur[(i + 1) % n]
            else:
                if i == 0 or i == n - 1:
                    continue
                a, b = cur[i - 1], cur[i + 1]
            sm = 0.25 * a + 0.50 * cur[i] + 0.25 * b
            nxt[i] = min(sm, vals[i]) if keep_min else max(sm, vals[i])
        cur = nxt
    return cur


def _add_taut_cross_strap(
    bm: Any, bvh_t: BVHTree, project_pt: Any, sgn: float, lift: float, bridge_bump: float = 0.0,
) -> float:
    """Build one smooth, taut, flat 48mm leather chest strap bridging cleanly over torso envelope (zero crumpling)."""
    n_u, half_w = 34, 0.024
    c_xs, c_zs, y_raw, sl_raw = [], [], [], []
    t_vec = Vector((sgn * 0.228, 0.0, 0.376)).normalized()
    n_lat = Vector((-t_vec.z, 0.0, t_vec.x))
    for i in range(n_u + 1):
        u = i / float(n_u)
        cx, cz = sgn * (-0.116 + 0.228 * u), 1.054 + 0.376 * u
        c_xs.append(cx)
        c_zs.append(cz)
        ys_w = []
        for wf in (-1.0, -0.5, 0.0, 0.5, 1.0):
            px, pz = cx + n_lat.x * half_w * wf, cz + n_lat.z * half_w * wf
            hit, _ = project_pt(bvh_t, Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), Vector((px, -0.145, pz)))
            ys_w.append(hit.y)
        sl_i = max(-0.42, min(0.42, (ys_w[-1] - ys_w[0]) / max(1e-4, 2.0 * half_w)))
        y_raw.append(min(ys_w[k] - sl_i * half_w * (-1.0 + 0.5 * k) for k in range(5)))
        sl_raw.append(sl_i)
    y_sm = _smooth_taut_profile(y_raw, iters=14, keep_min=True, cyclic=False)
    sl_sm = list(sl_raw)
    for _ in range(8):
        sl_sm = [sl_sm[0]] + [0.25 * sl_sm[i - 1] + 0.5 * sl_sm[i] + 0.25 * sl_sm[i + 1] for i in range(1, n_u)] + [sl_sm[-1]]

    rows = []
    for i in range(n_u + 1):
        u = i / float(n_u)
        bump = bridge_bump * math.exp(-(((u - 0.50) / 0.16) ** 2)) if bridge_bump > 0.0 else 0.0
        sh_tuck = 0.0025 * (max(0.0, (u - 0.90) / 0.10) ** 2)
        y0 = y_sm[i] - (lift + bump) + sh_tuck
        row = []
        for k in range(5):
            wf = -1.0 + 0.5 * k
            px, pz = c_xs[i] + n_lat.x * half_w * wf, c_zs[i] + n_lat.z * half_w * wf
            py = y0 + sl_sm[i] * half_w * wf + 0.0018 * (wf * wf)
            row.append(bm.verts.new((px, py, pz)))
        rows.append(row)
    for i in range(n_u):
        for k in range(4):
            bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
    return y_sm[n_u // 2]


def _orient_outward(bm: Any, cy: float = -0.015, front_only: bool = False) -> None:
    for f in bm.faces:
        c = f.calc_center_median()
        ref = Vector((0.0, -1.0, 0.0)) if front_only else Vector((c.x, c.y - cy, 0.0))
        if f.normal.dot(ref) < 0.0:
            f.normal_flip()


def build_fitted_redcoat_harness(col: Any, rig: Any, shirt: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Smooth, taut 5mm buff-leather waist & cross-belts (+13..16mm proud of coat, torso-only weights, ZERO SHRINKWRAP)."""
    import hero_target_gear as TGEAR

    torso_ids = _torso_vert_indices(shirt)
    bvh_t, kd_t, t_list = _build_torso_bvh_and_kd(shirt, torso_ids)

    # 1. Gentle torso-only pre-armature coat recess (-8.5mm waist cinch, -5.5mm chest cross-belt recess; sleeves untouched!)
    cinch, cross_w = [], []
    for vi in torso_ids:
        v = shirt.data.vertices[vi]
        z = v.co.z
        if 0.990 <= z <= 1.118:
            w = 0.5 * (1.0 - math.cos(math.pi * (z - 0.990) / 0.030)) if z < 1.020 else (
                1.0 if z <= 1.088 else 0.5 * (1.0 + math.cos(math.pi * (z - 1.088) / 0.030))
            )
            cinch.append((vi, w))
        if v.co.y < -0.02 and 1.045 <= z <= 1.440:
            u = (z - 1.054) / 0.376
            d_min = min(abs(v.co.x + (-0.116 + 0.228 * u)), abs(v.co.x - (-0.116 + 0.228 * u)))
            if d_min < 0.036:
                cross_w.append((vi, 0.5 * (1.0 + math.cos(math.pi * d_min / 0.036))))
    TGEAR._add_pre_armature_displace(shirt, "Belt_Cinch", cinch, -0.0085)
    TGEAR._add_pre_armature_displace(shirt, "CrossBelt_Recess", cross_w, -0.0055)

    # 2. Smooth 360deg taut horizontal waist belt (4-harmonic Fourier oval + 6.5mm -> +15.0mm proud of cinched coat!)
    waist_ys = [shirt.data.vertices[vi].co.y for vi in torso_ids if 1.02 <= shirt.data.vertices[vi].co.z <= 1.09]
    cy = (sum(waist_ys) / len(waist_ys)) if waist_ys else -0.015
    n_a = 64
    r_raw: list[float] = []
    for ia in range(n_a):
        ang = 2.0 * math.pi * ia / float(n_a)
        d_out = Vector((math.sin(ang), -math.cos(ang), 0.0))
        r_best = 0.145
        for k_z, pz in enumerate((1.026, 1.040, 1.054, 1.068, 1.082)):
            ctr = Vector((0.0, cy, pz))
            hit, _ = TGEAR._project_pt(bvh_t, ctr + d_out * 0.42, -d_out, ctr + d_out * 0.15)
            rr = max(0.095, min(0.220, (hit - ctr).dot(d_out)))
            r_best = rr if (k_z == 0 or rr > r_best) else r_best
        r_raw.append(r_best)
    r_f = []
    for ia in range(n_a):
        ang = 2.0 * math.pi * ia / float(n_a)
        val = sum(r_raw) / n_a
        for k in range(1, 5):
            ck = (2.0 / n_a) * sum(r_raw[j] * math.cos(2.0 * math.pi * k * j / n_a) for j in range(n_a))
            sk = (2.0 / n_a) * sum(r_raw[j] * math.sin(2.0 * math.pi * k * j / n_a) for j in range(n_a))
            val += ck * math.cos(k * ang) + sk * math.sin(k * ang)
        r_f.append(max(val, r_raw[ia]))
    r_belt = _smooth_taut_profile(r_f, iters=6, keep_min=False, cyclic=True)

    bm_a = bmesh.new()
    y_chest_mid = _add_taut_cross_strap(bm_a, bvh_t, TGEAR._project_pt, -1.0, lift=0.0085, bridge_bump=0.0)
    w_rows = []
    for iz in range(5):
        pz = 1.025 + 0.058 * (iz / 4.0)
        w_rows.append([bm_a.verts.new(((r_belt[ia] + 0.0065) * math.sin(2.0 * math.pi * ia / n_a),
                                       cy - (r_belt[ia] + 0.0065) * math.cos(2.0 * math.pi * ia / n_a), pz)) for ia in range(n_a)])
    for iz in range(4):
        for ia in range(n_a):
            ia2 = (ia + 1) % n_a
            bm_a.faces.new((w_rows[iz][ia], w_rows[iz][ia2], w_rows[iz + 1][ia2], w_rows[iz + 1][ia]))
    _orient_outward(bm_a, cy=cy)
    harness_a = TGEAR.mesh_obj("Hero_Target_Redcoat_CrossBelts", bm_a, col, [mats["white_wool"]], parent=rig, smooth=True)
    _bind_torso_leather(harness_a, shirt, rig, kd_t, t_list, thick_m=0.0050, bevel_m=0.0012, smooth_iters=6)

    # 3. Over-strap B (+16.5mm proud of recessed coat + smooth +3.0mm bridge over Belt A at center X!)
    bm_b = bmesh.new()
    _add_taut_cross_strap(bm_b, bvh_t, TGEAR._project_pt, 1.0, lift=0.0110, bridge_bump=0.0035)
    _orient_outward(bm_b, cy=cy, front_only=True)
    harness_b = TGEAR.mesh_obj("Hero_Target_Redcoat_CrossBeltB", bm_b, col, [mats["white_wool"]], parent=rig, smooth=True)
    _bind_torso_leather(harness_b, shirt, rig, kd_t, t_list, thick_m=0.0050, bevel_m=0.0012, smooth_iters=6)

    # 4. Rigid antique-brass X-belt breastplate & waist buckle riding flush on outer leather faces (rigid torso weights!)
    bm_p = bmesh.new()
    y_waist_front, y_chest_front = cy - (r_belt[0] + 0.0118), y_chest_mid - 0.0198
    rigid_spec: list[tuple[list[int], Vector]] = []
    for z0, z_span, x_half, y_f in ((1.214, 0.068, 0.031, y_chest_front), (1.028, 0.052, 0.026, y_waist_front)):
        v_start = len(bm_p.verts)
        p_rows = [[bm_p.verts.new((x_half * (-1.0 + 0.5 * ix), y_f + 0.0032 * ((-1.0 + 0.5 * ix) ** 2), z0 + z_span * (iz / 4.0)))
                   for ix in range(5)] for iz in range(5)]
        for iz in range(4):
            for ix in range(4):
                bm_p.faces.new((p_rows[iz][ix], p_rows[iz][ix + 1], p_rows[iz + 1][ix + 1], p_rows[iz + 1][ix]))
        rigid_spec.append((list(range(v_start, len(bm_p.verts))), Vector((0.0, y_f + 0.015, z0 + 0.5 * z_span))))
    _orient_outward(bm_p, cy=cy, front_only=True)
    plate = TGEAR.mesh_obj("Hero_Target_Redcoat_BeltPlate", bm_p, col, [mats["redcoat_brass"]], parent=rig, smooth=True)
    _bind_torso_leather(plate, shirt, rig, kd_t, t_list, thick_m=0.0036, bevel_m=0.0010, rigid_groups=rigid_spec)
    return (harness_a, harness_b), plate
