"""p23_lego_mechanics.py — S3-23 Real Hollow LEGO Geometry, Dynamic Collapse/Shatter & Solid CNC Cutaway (<= 290L)."""
from __future__ import annotations

import math, random
from typing import Any, Sequence
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]


def bm_obj(col: Any, name: str, bm: Any, mats: Sequence[Any], *, parent: Any = None, loc: Sequence[float] = (0.0, 0.0, 0.0), smooth: bool = False, shadow: bool = True, mb: bool = False) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.parent, ob.location, ob.visible_shadow = parent, Vector(loc), bool(shadow)
    if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"): ob.cycles.use_motion_blur = bool(mb)
    col.objects.link(ob); return ob


def box(bm: Any, loc: Sequence[float], sz: Sequence[float], mi: int = 0, rot: Sequence[float] = (0.0, 0.0, 0.0)) -> None:
    xf = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*sz, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=xf)["verts"])
    for f in {fc for v in vs for fc in v.link_faces}: f.material_index = mi


def cyl(bm: Any, loc: Sequence[float], r: float, h: float, segs: int = 16, mi: int = 0, axis: str = "Z") -> None:
    rot = Matrix.Rotation(math.pi * 0.5, 4, "Y" if axis == "X" else "X") if axis in ("X", "Y") else Matrix.Identity(4)
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h, matrix=Matrix.Translation(loc) @ rot)["verts"])
    for f in {fc for v in vs for fc in v.link_faces}: f.material_index = mi


def annular_tube(bm: Any, loc: Sequence[float], r_out: float, r_in: float, h: float, segs: int = 16, mi: int = 0, *, half_neg_x: bool = False) -> None:
    """Watertight full OR CNC half-sliced (X <= cx) hollow LEGO underside clutch tube (6.51 mm OD / 4.8 mm ID)."""
    cx, cy, cz = float(loc[0]), float(loc[1]), float(loc[2]); z0, z1 = cz - 0.5 * h, cz + 0.5 * h
    n_pts = (segs + 1) if half_neg_x else segs
    angs = [0.5 * math.pi + math.pi * (i / float(segs)) for i in range(n_pts)] if half_neg_x else [math.tau * i / float(segs) for i in range(n_pts)]
    ro0 = [bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z0)) for a in angs]
    ro1 = [bm.verts.new((cx + r_out * math.cos(a), cy + r_out * math.sin(a), z1)) for a in angs]
    ri0 = [bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z0)) for a in angs]
    ri1 = [bm.verts.new((cx + r_in * math.cos(a), cy + r_in * math.sin(a), z1)) for a in angs]
    for i in range(segs):
        j = (i + 1) if half_neg_x else ((i + 1) % segs)
        for q in ((ro0[i], ro0[j], ro1[j], ro1[i]), (ri0[j], ri0[i], ri1[i], ri1[j]), (ro1[i], ro1[j], ri1[j], ri1[i]), (ri0[i], ri0[j], ro0[j], ro0[i])):
            bm.faces.new(q).material_index = mi
    if half_neg_x:
        for cap in ((ro0[0], ri0[0], ri1[0], ro1[0]), (ri0[-1], ro0[-1], ro1[-1], ri1[-1])): bm.faces.new(cap).material_index = mi


def add_lego_brick_bm(bm: Any, cx: float, cy: float, z0: float, nx: int, ny: int, mi: int, C: Any, *, studs: bool = True, hollow: bool = False, stud_segs: int = 14, scale: float = 1.0) -> None:
    """Real-scale Part 3001 LEGO brick (`nx*8-0.2 mm` x `ny*8-0.2 mm` x `9.6 mm`) + beveled studs & optional hollow tubes."""
    s = float(scale); p, bh, wt, tt = float(C.STUD_PITCH) * s, float(C.BRICK_H) * s, float(C.WALL_THICK) * s, float(C.TOP_THICK) * s
    dx, dy = nx * p - 0.0002 * s, ny * p - 0.0002 * s
    if not hollow:
        box(bm, (cx, cy, z0 + 0.5 * bh), (dx, dy, bh), mi=mi)
    else:
        sh = bh - tt; box(bm, (cx, cy, z0 + bh - 0.5 * tt), (dx, dy, tt), mi=mi)
        for sx in (-1.0, 1.0): box(bm, (cx + sx * 0.5 * (dx - wt), cy, z0 + 0.5 * sh), (wt, dy, sh), mi=mi)
        for sy in (-1.0, 1.0): box(bm, (cx, cy + sy * 0.5 * (dy - wt), z0 + 0.5 * sh), (max(0.001, dx - 2 * wt), wt, sh), mi=mi)
        for ix in range(max(1, nx - 1)):
            for iy in range(max(1, ny - 1)):
                annular_tube(bm, (cx + (ix - 0.5 * (nx - 2)) * p, cy + (iy - 0.5 * (ny - 2)) * p, z0 + 0.5 * float(C.TUBE_H) * s), float(C.TUBE_ORAD) * s, float(C.TUBE_IRAD) * s, float(C.TUBE_H) * s, segs=14, mi=mi)
    if studs:
        sr, sh_s = float(C.STUD_RAD) * s, float(C.STUD_H) * s
        for ix in range(nx):
            for iy in range(ny):
                sx, sy = cx + (ix - 0.5 * (nx - 1)) * p, cy + (iy - 0.5 * (ny - 1)) * p
                cyl(bm, (sx, sy, z0 + bh + 0.44 * sh_s), sr, 0.88 * sh_s, segs=stud_segs, mi=mi)
                cyl(bm, (sx, sy, z0 + bh + 0.94 * sh_s), sr * 0.93, 0.12 * sh_s, segs=stud_segs, mi=mi)


def _parabolic_bench_pos(p0: Vector, vel: Vector, t: float, z_floor: float, drag_k: float = 1.15) -> Vector:
    """Real ballistic gravity arc with lively damped workbench bounce & skitter (`z >= z_floor`) — 100% reversible!"""
    if t <= 1e-6: return p0.copy()
    dr = (1.0 - math.exp(-drag_k * t)) / drag_k; z_raw = p0.z + vel.z * t - 4.905 * t * t
    if z_raw >= z_floor: return Vector((p0.x + vel.x * dr, p0.y + vel.y * dr, z_raw))
    t_hit = (vel.z + math.sqrt(max(0.0, vel.z * vel.z + 19.62 * max(0.0, p0.z - z_floor)))) / 9.81
    tb = max(0.0, t - t_hit); v_b1 = 0.44 * abs(vel.z - 9.81 * t_hit); t_b1 = (2.0 * v_b1) / 9.81
    zb = z_floor + (max(0.0, v_b1 * tb - 4.905 * tb * tb) if tb <= t_b1 else max(0.0, 0.42 * v_b1 * (tb - t_b1) - 4.905 * ((tb - t_b1) ** 2)))
    dr_eff = (1.0 - math.exp(-drag_k * t_hit)) / drag_k + 0.48 * ((1.0 - math.exp(-2.2 * tb)) / 2.2)
    return Vector((p0.x + vel.x * dr_eff, p0.y + vel.y * dr_eff, zb))


def build_thin_wall_and_shrapnel(prop_col: Any, fx_col: Any, lego_mats: list[Any], C: Any) -> dict[str, Any]:
    """Thin 2-stud wall -> grounded jagged stump + dynamic collapsing upper chunks + 16 hollow bricks + 42 reversible shards."""
    tf, p, bh, zb = int(C.TOTAL_FRAMES), float(C.STUD_PITCH), float(C.BRICK_H), float(C.Z_WALL_BASE)
    f_hit, rng = int(C.EV["thin_wall_hit"]), random.Random(23124)
    bm_int, bm_stump = bmesh.new(), bmesh.new()
    blast_bricks: list[tuple[float, float, int, int]] = []; upper_rows: dict[int, list[tuple[float, float, int, int]]] = {}
    for row in range(C.WALL_ROWS_COURSES):
        zc, x_cur, is_top = zb + row * bh, -C.WALL_HALF_X, (row == C.WALL_ROWS_COURSES - 1)
        for bi, nx in enumerate((2, 4, 4) if row % 2 else (4, 4, 2)):
            cx, mi = x_cur + 0.5 * nx * p, (row * 3 + bi + (2 if row % 2 else 0)) % 5
            add_lego_brick_bm(bm_int, cx, 0.0, zc, nx, 2, mi, C, studs=is_top, hollow=False)
            if row <= 3 or (row == 4 and abs(cx) > 0.020):
                add_lego_brick_bm(bm_stump, cx, 0.0, zc, nx, 2, mi, C, studs=(row >= 3), hollow=False)
            elif row <= 9: blast_bricks.append((cx, zc, nx, mi))
            else: upper_rows.setdefault(row, []).append((cx, zc, nx, mi))
            x_cur += nx * p
    w_int, w_stump = bm_obj(prop_col, "Prop_P23_ThinWall_Intact", bm_int, lego_mats), bm_obj(prop_col, "Prop_P23_ThinWall_Stump", bm_stump, lego_mats)
    SA.keyframe_visibility(w_int, [(1, f_hit - 1), (406, 438)], total_frames=tf)
    SA.keyframe_visibility(w_stump, [(f_hit, 405)], total_frames=tf)

    kfs = sorted(set(range(f_hit, 384, 8)) | {f_hit, f_hit + 2, f_hit + 6, 135, 144, 165, 224, 225, 264, 320, 383, 384, 390, 398, 405, 406})
    fly_objs: list[Any] = []
    # 1. Dynamic Upper-Wall Collapse (rows 10..15 -> 6 fractured multi-brick chunks toppling onto oak workbench!)
    for g_idx, grp in enumerate((
        upper_rows[10][:2] + upper_rows[11][:1], upper_rows[10][2:] + upper_rows[11][1:],
        upper_rows[12][:2] + upper_rows[13][:1], upper_rows[12][2:] + upper_rows[13][1:],
        upper_rows[14][:2] + upper_rows[15][:1], upper_rows[14][2:] + upper_rows[15][1:],
    )):
        if not grp: continue
        mx, mz = sum(b[0] for b in grp) / len(grp), sum(b[1] + 0.5 * bh for b in grp) / len(grp); bm_u = bmesh.new()
        for cx, zc, nx, mi in grp: add_lego_brick_bm(bm_u, cx - mx, 0.0, zc - mz, nx, 2, mi, C, studs=True, hollow=True, stud_segs=10)
        p0 = Vector((mx, 0.0, mz)); ob = bm_obj(fx_col, f"FX_P23_CollapseChunk_{g_idx:02d}", bm_u, lego_mats, loc=p0, mb=True)
        side = -1.0 if mx < 0.0 else 1.0
        vel = Vector((side * rng.uniform(0.14, 0.34) + rng.uniform(-0.06, 0.06), rng.uniform(0.16, 0.44), rng.uniform(0.16, 0.40)))
        w_rot = Vector((rng.uniform(4.5, 11.5), side * rng.uniform(-9.0, -3.5), rng.uniform(-8.0, 8.0)))
        for fr in kfs:
            t = C.thin_wall_sim_time(fr); ob.location, ob.rotation_euler = _parabolic_bench_pos(p0, vel, t, C.Z_BENCH + 0.012, drag_k=0.85), Euler(w_rot * (t * (1.0 - 0.32 * min(1.0, t))), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_hit, 405)], total_frames=tf); fly_objs.append(ob)

    # 2. Blast-Zone Hollow ABS Bricks (rows 4..9 -> 16 tumbling hollow bricks exposing underside clutch tubes!)
    for idx, (cx, zc, nx, mi) in enumerate(blast_bricks):
        bm_f = bmesh.new(); add_lego_brick_bm(bm_f, 0.0, 0.0, -0.5 * bh, nx, 2, 0, C, studs=True, hollow=True, stud_segs=12)
        p0 = Vector((cx, 0.0, zc + 0.5 * bh)); ob = bm_obj(fx_col, f"FX_P23_FlyBrick_{idx:02d}", bm_f, [lego_mats[mi]], loc=p0, mb=True)
        vel = Vector((cx * rng.uniform(10.0, 19.0) + rng.uniform(-0.28, 0.28), rng.uniform(0.45, 1.35), (zc + 0.5 * bh - C.Z_LINE) * 12.0 + rng.uniform(0.18, 0.72)))
        w_rot = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-14.0, 14.0), rng.uniform(-18.0, 18.0)))
        for fr in kfs:
            t = C.thin_wall_sim_time(fr); ob.location, ob.rotation_euler = _parabolic_bench_pos(p0, vel, t, C.Z_BENCH + 0.006, drag_k=1.20), Euler(w_rot * (t * (1.0 - 0.30 * min(1.0, t))), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_hit, 405)], total_frames=tf); fly_objs.append(ob)

    # 3. 42 Jagged Primary-Color ABS Splinters/Shards on exact same reversible bullet-time clock!
    shards: list[Any] = []
    for si in range(42):
        sz = rng.uniform(0.0055, 0.0155); ax, ay, az = sz, sz * rng.uniform(0.42, 0.88), sz * rng.uniform(0.18, 0.48); bm_s = bmesh.new()
        bmesh.ops.convex_hull(bm_s, input=[bm_s.verts.new((rng.uniform(-0.5, 0.5) * ax, rng.uniform(-0.5, 0.5) * ay, rng.uniform(-0.5, 0.5) * az)) for _ in range(12)])
        bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.0002, segments=1, affect="EDGES", clamp_overlap=True)
        p0 = Vector((rng.uniform(-0.024, 0.024), rng.uniform(-0.006, 0.008), C.Z_LINE + rng.uniform(-0.028, 0.028)))
        ob = bm_obj(fx_col, f"FX_P23_Shard_{si:02d}", bm_s, [lego_mats[si % len(lego_mats)]], loc=p0, mb=True)
        ang, spd = rng.uniform(0.0, math.tau), rng.uniform(0.55, 1.85)
        vel = Vector((math.cos(ang) * 0.65 * spd, rng.uniform(0.35, 1.15) * spd, math.sin(ang) * 0.55 * spd + rng.uniform(0.12, 0.55)))
        rot0, w_rot = Vector((rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi))), Vector((rng.uniform(-24.0, 24.0), rng.uniform(-22.0, 22.0), rng.uniform(-26.0, 26.0)))
        for fr in kfs:
            t = C.thin_wall_sim_time(fr); ob.location, ob.rotation_euler = _parabolic_bench_pos(p0, vel, t, C.Z_BENCH + 0.003, drag_k=1.35), Euler(rot0 + w_rot * (t * (1.0 - 0.25 * min(1.0, t))), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_hit, 405)], total_frames=tf); shards.append(ob)
    return {"thin_intact": w_int, "thin_blasted": w_stump, "flying_bricks": fly_objs, "shards": shards}


def _make_steam_mat() -> Any:
    """Delicate feathered UV-tapered + domain-warped curling heat-smoke wisp shader (ZERO white egg blobs!)."""
    mat = bpy.data.materials.get("Mat_P23_StopSteam") or bpy.data.materials.new("Mat_P23_StopSteam")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tr, bs, uv, sep, sub_u, abs_u, mr_u, mr_v0, mr_v1, m_v, mp, ns, mr_n, m_e, m_a, m_op, lp, mx1, mx2 = (
        n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled",
            "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath",
            "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath",
            "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath",
            "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader",
        )
    )
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.86, 0.85, 0.84, 1.0), 0.94
    sub_u.operation, sub_u.inputs[1].default_value, abs_u.operation = "SUBTRACT", 0.5, "ABSOLUTE"
    mr_u.clamp, mr_u.interpolation_type = True, "SMOOTHSTEP"
    for k, v in (("From Min", 0.04), ("From Max", 0.48), ("To Min", 1.0), ("To Max", 0.0)): mr_u.inputs[k].default_value = v
    for mr, a, b, c, d in ((mr_v0, 0.0, 0.22, 0.0, 1.0), (mr_v1, 0.45, 1.0, 1.0, 0.0), (mr_n, 0.34, 0.78, 0.0, 1.0)):
        mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
        for k, v in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)): mr.inputs[k].default_value = v
    mp.inputs["Scale"].default_value = (3.0, 1.1, 3.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value = 9.0, 6.0, 1.6
    m_v.operation = m_e.operation = m_a.operation = m_op.operation = "MULTIPLY"; m_op.inputs[1].default_value = 0.14
    for a, b in (
        (uv.outputs["UV"], sep.inputs["Vector"]), (sep.outputs["X"], sub_u.inputs[0]), (sub_u.outputs["Value"], abs_u.inputs[0]),
        (abs_u.outputs["Value"], mr_u.inputs["Value"]), (sep.outputs["Y"], mr_v0.inputs["Value"]), (sep.outputs["Y"], mr_v1.inputs["Value"]),
        (mr_v0.outputs["Result"], m_v.inputs[0]), (mr_v1.outputs["Result"], m_v.inputs[1]),
        (uv.outputs["UV"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_n.inputs["Value"]),
        (mr_u.outputs["Result"], m_e.inputs[0]), (m_v.outputs["Value"], m_e.inputs[1]),
        (m_e.outputs["Value"], m_a.inputs[0]), (mr_n.outputs["Result"], m_a.inputs[1]),
        (m_a.outputs["Value"], m_op.inputs[0]), (m_op.outputs["Value"], mx1.inputs["Fac"]),
        (tr.outputs["BSDF"], mx1.inputs[1]), (bs.outputs["BSDF"], mx1.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def _build_smoke_ribbon_bm(h: float, w0: float, w1: float, ph: float, twist: float) -> Any:
    """Delicate curling 24-segment UV-mapped smoke wisp ribbon (cross-quad pair for soft 360-deg parallax)."""
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); n_st = 24
    for ang0 in (0.0, 0.5 * math.pi):
        rows = []
        for i in range(n_st + 1):
            v = i / float(n_st); z = v * h; w = (w0 + (w1 - w0) * (v ** 0.75)) * (0.45 + 0.55 * math.sin(v * math.pi * 0.92))
            cx = 0.0045 * (v ** 1.1) * math.sin(v * 5.2 + ph); cy = 0.0040 * (v ** 1.1) * math.cos(v * 4.4 + ph * 1.3)
            th = ang0 + twist * v; dx, dy = w * math.cos(th), w * math.sin(th)
            rows.append((bm.verts.new((cx - dx, cy - dy, z)), bm.verts.new((cx + dx, cy + dy, z)), v))
        for i in range(n_st):
            f = bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0])); f.smooth = True
            for lp, uvc in zip(f.loops, ((0.0, rows[i][2]), (1.0, rows[i][2]), (1.0, rows[i + 1][2]), (0.0, rows[i + 1][2]))):
                lp[uv_l].uv = uvc
    return bm


def build_thick_wall_and_cnc_cutaway(prop_col: Any, fx_col: Any, lego_mats: list[Any], m_melt: Any, m_char: Any, C: Any) -> dict[str, Any]:
    """14-stud solid wall + real beveled hollow-brick CNC cutaway (ZERO tan skewer bar!) + feathered wisps + hand brick."""
    del m_char
    tf_vis, p, bh, zb = int(C.STACK_DROP_FRAME), float(C.STUD_PITCH), float(C.BRICK_H), float(C.Z_WALL_BASE)
    f_td0, f_td1, wt, tt = int(C.BEATS["4B_CUTAWAY_CRUSH"][0]), int(C.BEATS["5_STUD14_DEAD_STOP"][1]), float(C.WALL_THICK), 0.0012

    # 1. 7-Tier Interlocking 14-Stud Solid Wall (visible f439..597 & f1135..STACK_DROP_FRAME)
    tiers: list[Any] = []
    for ti in range(C.N_TIERS):
        yc, bm_t = C.Y_WALL_FRONT + (2.0 * ti + 1.0) * p, bmesh.new()
        for row in range(C.WALL_ROWS_COURSES):
            zc, is_top, x_cur = zb + row * bh, (row == C.WALL_ROWS_COURSES - 1), -C.WALL_HALF_X
            for bi, nx in enumerate((2, 4, 4) if (row + ti) % 2 else (4, 4, 2)):
                add_lego_brick_bm(bm_t, x_cur + 0.5 * nx * p, yc, zc, nx, 2, (row + ti * 2 + bi) % 5, C, studs=is_top, hollow=False, stud_segs=10)
                x_cur += nx * p
        if ti == C.N_TIERS - 1: cyl(bm_t, (0.0, C.Y_WALL_BACK + 0.0009, C.Z_LINE), 0.0095, 0.0020, segs=18, mi=0, axis="Y")
        ob = bm_obj(prop_col, f"Prop_P23_ThickTier_{ti}", bm_t, lego_mats)
        for fr in sorted(set(range(439, 552, 4)) | {439, 540, 550, 1135, C.TOTAL_FRAMES}):
            ob.location = Vector((0.0, 0.0, 0.085 * (1.0 - C.stack_tier_progress(ti, fr)) if fr <= 550 else 0.0)); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(439, f_td0 - 1), (f_td1 + 1, tf_vis)], total_frames=tf_vis); tiers.append(ob)

    # 2. REAL BEVELED HOLLOW ABS BRICK CROSS-SECTION CUTAWAY (EVERY row 0..15 exposed hollow chambers + recessed bore trench!)
    bm_cut = bmesh.new()
    for row in range(C.WALL_ROWS_COURSES):
        zc, is_top, is_bore, y_cur = zb + row * bh, (row == C.WALL_ROWS_COURSES - 1), (row in (7, 8)), float(C.Y_WALL_FRONT)
        for bi, ny in enumerate((2, 4, 4, 4) if (row % 2 == 0) else (4, 4, 4, 2)):
            dy, yc, mi = ny * p - 0.00025, y_cur + 0.5 * ny * p, (row * 2 + bi) % 5
            if is_bore:
                # Deep recessed hollowed colored ABS brick cavity backwall + broken rib stubs (ZERO solid skewer rod!)
                box(bm_cut, (-0.0275, yc, zc + 0.5 * bh), (0.025, dy, bh - 0.0002), mi=mi)
                for sy_s in (-1.0, 1.0): box(bm_cut, (-0.0132, yc + sy_s * 0.5 * (dy - wt), zc + 0.5 * bh), (0.0036, wt, bh - 0.0004), mi=mi)
            else:
                box(bm_cut, (-0.02575, yc, zc + 0.5 * bh), (0.0285, dy, bh - 0.0002), mi=mi)
                box(bm_cut, (-0.00575, yc, zc + bh - 0.5 * tt), (0.0115, dy, tt), mi=mi)
                for sy_s in (-1.0, 1.0): box(bm_cut, (-0.00575, yc + sy_s * 0.5 * (dy - wt), zc + 0.5 * (bh - tt)), (0.0115, wt, bh - tt), mi=mi)
                for iy in range(ny - 1): annular_tube(bm_cut, (-0.0002, y_cur + (iy + 1.0) * p, zc + 0.5 * (bh - tt)), float(C.TUBE_ORAD), float(C.TUBE_IRAD), bh - tt, segs=12, mi=mi, half_neg_x=True)
                for iy in range(ny):
                    sy = y_cur + (iy + 0.5) * p; cyl(bm_cut, (-0.0042, sy, zc + bh + 0.5 * float(C.STUD_H)), float(C.STUD_RAD), float(C.STUD_H), segs=12, mi=mi)
                    if is_top:
                        for sx in (-0.012, -0.020, -0.028, -0.036): cyl(bm_cut, (sx, sy, zc + bh + 0.5 * float(C.STUD_H)), float(C.STUD_RAD), float(C.STUD_H), segs=12, mi=mi)
            y_cur += ny * p
    cut_half = bm_obj(prop_col, "Prop_P23_Cutaway_SolidHalf", bm_cut, lego_mats)
    SA.keyframe_visibility(cut_half, [(f_td0, f_td1)], total_frames=C.TOTAL_FRAMES)

    # 3. 14 Split Animated Hollow-Cell Bore Slices (fracturing & peeling cleanly around the deforming 9mm bullet!)
    cells: list[Any] = []; td_kfs = sorted(set(range(f_td0, f_td1 + 1, 12)) | {f_td0, 690, 790, 791, 828, 1044, 1045, 1076, f_td1})
    for k in range(C.THICK_STUDS):
        yk = float(C.Y_WALL_FRONT) + (k + 0.5) * p
        for sgn, tag, r_idx in ((+1.0, "Up", 8), (-1.0, "Dn", 7)):
            mi, bm_c, z_off = (r_idx * 2 + (k // 3)) % 5, bmesh.new(), 0.5 * bh * sgn
            box(bm_c, (-0.0062, 0.0, z_off + 0.5 * (bh - tt) * sgn), (0.0124, p - 0.0003, tt), mi=0)
            box(bm_c, (-0.0062, -0.5 * (p - wt), z_off), (0.0124, wt, bh - 0.0004), mi=0)
            annular_tube(bm_c, (-0.0003, 0.0, z_off), float(C.TUBE_ORAD), float(C.TUBE_IRAD), bh - tt, segs=12, mi=0, half_neg_x=True)
            ob = bm_obj(prop_col, f"Prop_P23_CutCell{tag}_{k:02d}", bm_c, [lego_mats[mi]], loc=(0.0, yk, C.Z_LINE))
            for fr in td_kfs:
                cr = SA.smoothstep(yk - 0.0045, yk + 0.0055, C.bullet_pos_at(fr)[1] + 0.5 * float(C.BULLET_LEN))
                ob.location, ob.rotation_euler, ob.scale = Vector((-0.0012 * cr, yk + 0.0032 * cr, C.Z_LINE + sgn * 0.0046 * cr)), Euler((-sgn * math.radians(24.0 * cr), 0.0, math.radians(6.0 * cr)), "XYZ"), Vector((1.0, 1.0 - 0.34 * cr, 1.0 - 0.16 * cr))
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_td0, f_td1)], total_frames=C.TOTAL_FRAMES); cells.append(ob)

    # 4. Tight Dark Charred-ABS Scorched Melt Rim hugging bullet shoulder (exposes gleaming mushroomed copper nose!)
    bm_mc = bmesh.new(); bmesh.ops.create_uvsphere(bm_mc, u_segments=24, v_segments=14, radius=1.0)
    for v in bm_mc.verts:
        rib = 1.0 + 0.24 * math.sin(7.0 * math.atan2(v.co.z, v.co.x) + 5.0 * v.co.y)
        v.co = Vector((min(0.0005, v.co.x * 0.0050 * rib), v.co.y * 0.0042, v.co.z * 0.0052 * rib))
    melt_collar = bm_obj(fx_col, "FX_P23_MeltCollar", bm_mc, [m_melt], loc=(-0.0016, C.Y_BULLET_STOP + 0.0015, C.Z_LINE), smooth=True)
    for fr in sorted(set(range(740, f_td1 + 1, 14)) | {740, 790, 828, 1045, 1076, f_td1}):
        sc = 0.25 + 0.75 * SA.smoothstep(740.0, 1068.0, float(fr))
        melt_collar.location, melt_collar.scale = Vector((-0.0016, C.bullet_pos_at(fr)[1] + 0.0016, C.Z_LINE)), Vector((sc, sc, sc))
        melt_collar.keyframe_insert("location", frame=fr); melt_collar.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(melt_collar, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(melt_collar, [(745, f_td1)], total_frames=C.TOTAL_FRAMES)

    # 5. 36 Crisp Flying Glossy ABS Plastic Shards + 3 Delicate Feathered Curling Smoke Wisp Ribbons!
    cut_shards: list[Any] = []; rng_c = random.Random(23600)
    for i in range(36):
        f_sp = f_td0 + 4 + int((i / 35.0) * (int(C.EV["bullet_stop"]) - f_td0 - 16)); f_en = min(f_td1, f_sp + rng_c.randint(28, 52))
        sz, bm_cs = rng_c.uniform(0.0028, 0.0072), bmesh.new()
        bmesh.ops.convex_hull(bm_cs, input=[bm_cs.verts.new((rng_c.uniform(-0.5, 0.5) * sz, rng_c.uniform(-0.5, 0.5) * sz * 0.7, rng_c.uniform(-0.5, 0.5) * sz * 0.35)) for _ in range(10)])
        p0 = Vector((0.0015, C.bullet_pos_at(float(f_sp))[1] + 0.004, C.Z_LINE + rng_c.uniform(-0.006, 0.006)))
        ob = bm_obj(fx_col, f"FX_P23_CutShard_{i:02d}", bm_cs, [lego_mats[i % 5]], loc=p0, mb=True)
        vel, w_rot = Vector((rng_c.uniform(0.18, 0.56), rng_c.uniform(-0.18, 0.42), rng_c.uniform(-0.22, 0.48))), Vector((rng_c.uniform(-22.0, 22.0), rng_c.uniform(-20.0, 20.0), rng_c.uniform(-22.0, 22.0)))
        for fr in sorted(set(range(f_sp, f_en + 1, 6)) | {f_sp, f_en}):
            dt = (fr - f_sp) / float(C.FPS) * 0.32
            ob.location, ob.rotation_euler = p0 + vel * dt + Vector((0.0, 0.0, -3.2 * dt * dt)), Euler(w_rot * dt, "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_sp, f_en)], total_frames=C.TOTAL_FRAMES); cut_shards.append(ob)

    m_stm, steams = _make_steam_mat(), []
    for wi, (f_st, h_m, ph, tw, y_off) in enumerate(((1050, 0.044, 0.2, 2.2, 0.001), (1068, 0.052, 2.1, -2.5, 0.003), (1080, 0.038, 4.0, 1.8, -0.002))):
        bm_st = _build_smoke_ribbon_bm(h_m, 0.0022, 0.0068, ph, tw)
        ob = bm_obj(fx_col, f"FX_P23_StopSteam_{wi}", bm_st, [m_stm], loc=(0.0025, C.Y_BULLET_STOP + y_off, C.Z_LINE + 0.004), smooth=True, shadow=False)
        for stp in range(6):
            u, fr = stp / 5.0, int(round(f_st + (f_td1 - f_st) * (stp / 5.0)))
            ob.location = Vector((0.0025 + 0.0025 * math.sin(u * math.pi + ph), C.Y_BULLET_STOP + y_off + 0.003 * u, C.Z_LINE + 0.004 + 0.012 * u))
            ob.scale = Vector((0.55 + 0.65 * u, 0.55 + 0.65 * u, 0.22 + 0.92 * (u ** 0.72)))
            ob.rotation_euler = Euler((0.0, 0.0, 0.45 * u * (1.0 if wi % 2 == 0 else -1.0)), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f_st, f_td1)], total_frames=C.TOTAL_FRAMES); steams.append(ob)

    # 6. Hero Intact Pinched Bright Glossy Red 2x4 LEGO Brick (100% INTACT through f1296 / STACK_DROP_FRAME!)
    bm_hb = bmesh.new(); add_lego_brick_bm(bm_hb, 0.0, 0.0, -0.5 * bh * 1.08, 4, 2, 0, C, studs=True, hollow=True, stud_segs=18, scale=1.08)
    hero_brick = bm_obj(prop_col, "Prop_P23_HeroHandBrick", bm_hb, [lego_mats[0]], loc=C.HERO_BRICK_POS)
    SA.keyframe_visibility(hero_brick, [(C.BEATS["6A_HERO_BRICK_REVEAL"][0], tf_vis)], total_frames=tf_vis)
    return {"thick_tiers": tiers, "cutaway_half": cut_half, "cut_tubes": cells, "melt_streak": None, "melt_collar": melt_collar, "cut_shards": cut_shards, "steams": steams, "hero_brick": hero_brick}
