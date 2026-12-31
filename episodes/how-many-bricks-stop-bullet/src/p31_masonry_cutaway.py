"""p31_masonry_cutaway.py — S3-31 Sculpted Frogged Red Clay Bricks, Progressive Solid Shear-Cone Cutaway & Dust (<= 330L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))


def _ss(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _finish_mesh(col: Any, name: str, bm: Any, mats: Sequence[Any], loc: Sequence[float] = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob)
    return ob


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> list[Any]:
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix  # type: ignore[import-not-found]
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]; vset = set(vs)
    for f in bm.faces:
        if all(v in vset for v in f.verts): f.material_index = mi
    return vs


def _add_sculpted_brick(
    bm: Any, cx: float, cy: float, cz: float, bw: float, bd: float, bh: float,
    seed: int, *, has_frog: bool = False, mi_ext: int = 0, mi_frog: int = 1,
    yaw: float = 0.0, clamp_bottom: bool = False, max_x: float | None = None,
) -> None:
    """Build ONE clean upright watertight beveled terracotta brick in isolated bm_tmp (ZERO cross-brick transform bugs!)."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]
    rng, hx, hy, hz = random.Random(seed), 0.5 * bw, 0.5 * bd, 0.5 * bh
    m_base = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Z")
    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Diagonal((bw, bd, bh, 1.0)))
    bmesh.ops.subdivide_edges(bm_t, edges=list(bm_t.edges), cuts=4, use_grid_fill=True)
    for v in bm_t.verts:
        lx, ly, lz = float(v.co.x), float(v.co.y), float(v.co.z)
        ex, ey, ez = abs(lx) / max(1e-5, hx), abs(ly) / max(1e-5, hy), abs(lz) / max(1e-5, hz)
        ew = max(0.0, (ex + ey + ez) - 1.80)
        n1 = math.sin(lx * 62.0 + seed) * math.cos(ly * 75.0 - seed * 0.7) * math.sin(lz * 88.0 + seed * 0.3)
        chip = -0.0011 * ew * max(0.0, math.cos(lx * 135.0 - ly * 110.0 + seed * 1.9) + 0.15)
        wob = 0.0005 * n1 + rng.uniform(-0.00018, 0.00018)
        lx += (1.0 if lx >= 0.0 else -1.0) * (chip * (ex > 0.88) + wob * 0.5)
        ly += (1.0 if ly >= 0.0 else -1.0) * (chip * (ey > 0.88) + wob * 0.5)
        lz += (1.0 if lz >= 0.0 else -1.0) * (chip * (ez > 0.88) + wob * 0.4)
        if clamp_bottom and lz < -hz:
            lz = -hz
        if has_frog and lz > hz * 0.82 and abs(lx) < hx * 0.62 and abs(ly) < hy * 0.48:
            lz -= 0.0055 * (1.0 - _ss(hx * 0.44, hx * 0.62, abs(lx))) * (1.0 - _ss(hy * 0.30, hy * 0.48, abs(ly)))
        wp = m_base @ Vector((lx, ly, lz))
        if max_x is not None and wp.x > max_x:
            wp.x = max_x
        v.co = wp
    vmap = {v: bm.verts.new(v.co) for v in bm_t.verts}
    inv_m = m_base.inverted()
    for f in bm_t.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        cl = inv_m @ f.calc_center_median()
        nf.material_index = mi_frog if (has_frog and cl.z > hz * 0.72 and abs(cl.x) < hx * 0.60 and abs(cl.y) < hy * 0.45) else mi_ext
    bm_t.free()


def _frame_at_y(C: Any, y_tgt: float, fa: int, fb: int) -> int:
    lo, hi = float(fa), float(fb)
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if float(C.bullet_pos_at(mid)[1]) < y_tgt:
            lo = mid
        else:
            hi = mid
    return int(round(0.5 * (lo + hi)))


def _make_velocity_zones(C: Any, y_a: float, y_b: float, n_zones: int, fa: int, fb: int, *, stop_y: float | None = None) -> list[tuple[float, float, int, int]]:
    """Build fine overlapping carve zones locked directly to bullet nose arrival (ZERO uncut clay behind bullet!)."""
    y_hi = min(y_b, stop_y) if stop_y is not None else y_b
    zones: list[tuple[float, float, int, int]] = []
    for i in range(n_zones):
        ya, yb = y_a + (y_hi - y_a) * (i / float(n_zones)), y_a + (y_hi - y_a) * ((i + 1) / float(n_zones))
        f0 = max(fa, _frame_at_y(C, max(y_a, ya - 0.008), fa, fb) - 2)
        f1 = max(f0 + 4, min(fb, _frame_at_y(C, yb - 0.003, fa, fb) + 2))
        zones.append((ya, yb, f0, f1))
    return zones


def _build_cutaway_mid_brick(
    col: Any, name: str, y0: float, y1: float, z0: float, z1: float, bw: float,
    mats: Sequence[Any], zones: Sequence[tuple[float, float, int, int]], is_brick2: bool, C: Any,
) -> Any:
    """High-res solid half-section middle brick with creased SUBSURF + interior SMOOTH & organic Brick #2 stop pocket."""
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    hx, ny, nz, bm = 0.5 * bw, 96, 48, bmesh.new()
    front = [[bm.verts.new((0.0, y0 + (y1 - y0) * (iy / ny), z0 + (z1 - z0) * (iz / nz))) for iz in range(nz + 1)] for iy in range(ny + 1)]
    back = [[bm.verts.new((-hx, y0 + (y1 - y0) * (iy / ny), z0 + (z1 - z0) * (iz / nz))) for iz in range(nz + 1)] for iy in range(ny + 1)]
    for iy in range(ny):
        for iz in range(nz):
            ff = bm.faces.new((front[iy][iz], front[iy + 1][iz], front[iy + 1][iz + 1], front[iy][iz + 1]))
            ff.material_index, ff.smooth = 1, True
            bm.faces.new((back[iy][iz], back[iy][iz + 1], back[iy + 1][iz + 1], back[iy + 1][iz])).material_index = 0
    for iy in range(ny):
        bm.faces.new((back[iy][0], back[iy + 1][0], front[iy + 1][0], front[iy][0])).material_index = 0
        bm.faces.new((front[iy][nz], front[iy + 1][nz], back[iy + 1][nz], back[iy][nz])).material_index = 0
    for iz in range(nz):
        bm.faces.new((back[0][iz], front[0][iz], front[0][iz + 1], back[0][iz + 1])).material_index = 0
        bm.faces.new((front[ny][iz], back[ny][iz], back[ny][iz + 1], front[ny][iz + 1])).material_index = 0
    cr_layer = bm.edges.layers.float.new("crease_edge")
    for e in bm.edges:
        v0, v1 = e.verts[0].co, e.verts[1].co
        on_bdr = (
            (v0.x < -0.002 or v1.x < -0.002)
            or (abs(v0.y - y0) < 1e-4 and abs(v1.y - y0) < 1e-4) or (abs(v0.y - y1) < 1e-4 and abs(v1.y - y1) < 1e-4)
            or (abs(v0.z - z0) < 1e-4 and abs(v1.z - z0) < 1e-4) or (abs(v0.z - z1) < 1e-4 and abs(v1.z - z1) < 1e-4)
        )
        if on_bdr:
            e[cr_layer] = 1.0
    for iy in range(1, ny):
        for iz in range(1, nz):
            v = front[iy][iz]
            v.co.x += 0.00028 * math.sin(v.co.y * 190.0 + v.co.z * 210.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)

    vg = ob.vertex_groups.new(name="CarveInterior")
    int_ids = [vi for vi, v in enumerate(me.vertices) if v.co.x > -0.003 and (y0 + 0.003) < v.co.y < (y1 - 0.003) and (z0 + 0.003) < v.co.z < (z1 - 0.003)]
    if int_ids:
        vg.add(int_ids, 1.0, "REPLACE")

    ob.shape_key_add(name="Basis", from_mix=False)
    for zi, (ya, yb, f_start, f_done) in enumerate(zones):
        sk = ob.shape_key_add(name=f"Carve_{zi}", from_mix=False)
        for vi, v in enumerate(me.vertices):
            px, py, pz = float(v.co.x), float(v.co.y), float(v.co.z)
            if px < -0.004 or py < ya - 0.007 or py > yb + 0.007:
                sk.data[vi].co = Vector((px, py, pz))
                continue
            y_wt = (1.0 if zi == 0 else _ss(ya - 0.0055, ya + 0.0055, py)) * (1.0 if zi == len(zones) - 1 else (1.0 - _ss(yb - 0.0055, yb + 0.0055, py)))
            dz = pz - C.Z_LINE
            jag = 1.0 + 0.11 * math.sin(py * 135.0 + pz * 115.0) + 0.06 * math.cos(py * 235.0 - pz * 190.0)
            if not is_brick2:
                u_b = max(0.0, min(1.0, (py - C.BRICK1_Y0) / max(1e-5, C.BRICK_D)))
                r_cone, depth = (0.0105 + 0.0125 * (u_b ** 0.85)) * jag, 0.016 + 0.005 * u_b
                crater = 1.0 - _ss(r_cone * 0.28, r_cone, abs(dz))
            else:
                u_b = max(0.0, min(1.0, (py - C.BRICK2_Y0) / max(1e-5, C.Y_STOP - C.BRICK2_Y0)))
                d_stop = math.hypot((py - C.Y_STOP) * 0.92, dz)
                bowl = 1.0 - _ss(0.005, 0.022 * jag, d_stop)
                r_cone = (0.0195 * (1.0 - 0.30 * u_b) + 0.003 * math.sin(math.pi * u_b)) * jag
                ch_wt = 1.0 - _ss(C.Y_STOP - 0.004, C.Y_STOP + 0.010, py)
                crater = max((1.0 - _ss(r_cone * 0.28, r_cone, abs(dz))) * ch_wt, bowl)
                depth = 0.0185 - 0.0025 * u_b + 0.0045 * bowl
            fiss = max(((1.0 - d_l / 0.0028) * 0.0032 if d_l < 0.0028 and abs(dz) < 0.024 else 0.0 for slp, zo in ((0.55, 0.003), (-0.58, -0.003)) for d_l in (abs(dz - slp * (py - (C.BRICK1_Y0 if not is_brick2 else C.BRICK2_Y0)) - zo),)), default=0.0)
            recess = -(depth * crater + fiss) * y_wt * (0.91 + 0.09 * math.cos(py * 165.0 + pz * 140.0))
            sk.data[vi].co = Vector((px + recess, py + 0.0005 * crater * y_wt * math.sin(pz * 220.0), pz + 0.0009 * crater * y_wt * math.tanh(dz / 0.0045)))
        for fr, val in ((1, 0.0), (max(559, f_start), 0.0), (f_done, 1.0), (C.TOTAL_FRAMES, 1.0)):
            sk.value = float(val); sk.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp(me.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    sm_m = ob.modifiers.new("SmoothBore", "SMOOTH")
    sm_m.factor, sm_m.iterations, sm_m.vertex_group = 0.45, 2, "CarveInterior"
    sub_m = ob.modifiers.new("SubsurfBore", "SUBSURF")
    sub_m.levels, sub_m.render_levels, sub_m.use_creases = 1, 2, True
    SA.keyframe_visibility(ob, [C.CUTAWAY_WIN], total_frames=C.STACK_DROP_FRAME)
    return ob


def _spawn_dust_puffs(
    col: Any, prefix: str, mat: Any, specs: Sequence[tuple[Any, ...]], tf_vis: int, *, fade_out: bool = False,
) -> list[Any]:
    import bmesh, studio_animation as SA  # type: ignore[import-not-found]
    rng, puffs = random.Random(3199), []
    for i, (x0, y0, z0, dv, fa, fb, r0, r1) in enumerate(specs):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            v.co.x *= rng.uniform(0.84, 1.18); v.co.y *= rng.uniform(0.86, 1.20); v.co.z *= rng.uniform(0.82, 1.14)
        ob = _finish_mesh(col, f"{prefix}_{i:02d}", bm, [mat], loc=(x0, y0, z0), smooth=True)
        ob.visible_shadow = ob.visible_glossy = False
        if fade_out:
            ob.visible_diffuse = False
            pts = ((0.0, 0.002), (0.14, r0), (0.50, r1), (0.78, r1 * 0.80), (0.92, r0 * 0.45), (1.0, 0.0015))
            for u, sc in pts:
                fr = min(fb, max(fa, int(round(fa + (fb - fa) * u))))
                _kf(ob, fr, location=(x0 + dv[0] * u, y0 + dv[1] * u, z0 + dv[2] * u), scale=(sc, sc * 1.12, sc * 0.88), rotation_euler=(u * 0.45 + i, u * 0.30, u * 0.55))
        else:
            for step in range(5):
                u, fr = step / 4.0, min(fb, int(round(fa + (fb - fa) * (step / 4.0))))
                sc = r0 + (r1 - r0) * (u ** 0.65)
                _kf(ob, fr, location=(x0 + dv[0] * u, y0 + dv[1] * u, z0 + dv[2] * u), scale=(sc, sc * 1.14, sc * 0.90), rotation_euler=(u * 0.6 + i, u * 0.4, u * 0.8))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(fa, fb)], total_frames=tf_vis)
        puffs.append(ob)
    return puffs


def _spawn_macro_chips(
    col: Any, prefix: str, center: Sequence[float], count: int, mat: Any,
    f0: int, f1: int, vel_dir: Sequence[float], spd_rng: tuple[float, float], sz_rng: tuple[float, float], seed: int, tf_vis: int,
) -> list[Any]:
    """Slow-mo tumbling cutaway terracotta chips staying visibly inside the tight macro frame across f=560..990."""
    import bmesh, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    rng, ctr, fwd, chips = random.Random(seed), Vector(center), Vector(vel_dir).normalized(), []
    u_ax = fwd.cross(Vector((0, 0, 1)) if abs(fwd.z) < 0.9 else Vector((1, 0, 0))).normalized()
    v_ax = u_ax.cross(fwd).normalized()
    kfs = sorted(set(range(f0, f1 + 1, max(4, (f1 - f0) // 10))) | {f0, min(f1, f0 + 3), f1})
    for i in range(count):
        sz, bm = rng.uniform(*sz_rng), bmesh.new()
        bmesh.ops.convex_hull(bm, input=[bm.verts.new((rng.uniform(-0.5, 0.5) * sz, rng.uniform(-0.5, 0.5) * sz * 0.85, rng.uniform(-0.5, 0.5) * sz * 0.65)) for _ in range(12)])
        ob = _finish_mesh(col, f"{prefix}_{i:02d}", bm, [mat], loc=ctr)
        ang, rad = rng.uniform(0.0, math.tau), rng.uniform(0.25, 0.95)
        vel = (fwd * rng.uniform(0.55, 1.15) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad + Vector((0, 0, rng.uniform(0.08, 0.42)))).normalized() * rng.uniform(*spd_rng)
        p0 = ctr + Vector((rng.uniform(-0.004, 0.008), rng.uniform(-0.008, 0.008), rng.uniform(-0.010, 0.010)))
        w_rot = Vector((rng.uniform(-10.0, 10.0), rng.uniform(-10.0, 10.0), rng.uniform(-10.0, 10.0)))
        for fr in kfs:
            t = max(0.0, (fr - f0) / 60.0)
            _kf(ob, fr, location=p0 + vel * ((1.0 - math.exp(-1.8 * t)) / 1.8) + Vector((0.0, 0.0, -0.55 * t * t)), rotation_euler=Euler(w_rot * t, "XYZ"))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=tf_vis)
        chips.append(ob)
    return chips


def build_bricks_and_solid_cutaway(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build upright watertight dark kiln-fired bricks + high-res smooth bore cutaway + 3 clean non-overlapping dust puffs."""
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    bw, bd, bh, zs = C.BRICK_W, C.BRICK_D, C.BRICK_H, C.Z_STAND
    m_brk, m_clay, m_pwd, m_mrt, m_crk = mats["brick"], mats["clay"], mats["powder"], mats["mortar"], mats["crack"]
    m_cbrk, m_cclay, m_cpwd = mats["cut_brick"], mats["cut_clay"], mats["cut_powder"]
    rng, rows = random.Random(31042), []

    # 1. Exterior 2-deep x 3-course upright dark red clay brick stacks (f=403..559 & f=1066..1259 — UNTOUCHED!)
    for ri, (yc, f_s, f_land) in enumerate(((0.5 * (C.BRICK1_Y0 + C.BRICK1_Y1), 403, 426), (0.5 * (C.BRICK2_Y0 + C.BRICK2_Y1), 440, 466))):
        bm = bmesh.new()
        for ci in range(C.BRICK_COURSES):
            jx, jy, jw = rng.uniform(-0.0010, 0.0010), rng.uniform(-0.0006, 0.0006), rng.uniform(-0.004, 0.004)
            _add_sculpted_brick(bm, jx, yc + jy, zs + (ci + 0.5) * bh, bw, bd - 0.0016, bh - 0.0018, 3100 + ri * 17 + ci * 7, has_frog=(ci == 2), mi_ext=0, mi_frog=1, yaw=jw, clamp_bottom=(ci == 0))
            if ci < C.BRICK_COURSES - 1:
                _add_box(bm, (0.0, yc, zs + (ci + 1.0) * bh), (bw - 0.005, bd - 0.006, 0.0022), mi=2)
        ob = _finish_mesh(col, f"Prop_P31_BrickRow{ri + 1}", bm, [m_brk, m_clay, m_mrt], smooth=False)
        for fr, dz in ((f_s, 0.16), (f_land - 3, 0.022), (f_land, 0.0), (f_land + 3, 0.0025), (f_land + 7, 0.0), (C.TOTAL_FRAMES, 0.0)):
            _kf(ob, fr, location=(0.0, 0.0, dz))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f_s, 559), (1066, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
        rows.append(ob)

    # Post-shot front entry spall crater + settled clay dust mound on steel stand (f=1066..1259 — UNTOUCHED!)
    bm_ec = bmesh.new()
    for k in range(10):
        a, r = math.tau * k / 10.0, rng.uniform(0.008, 0.015)
        _add_box(bm_ec, (r * math.cos(a), C.BRICK1_Y0 - 0.001, C.Z_LINE + r * math.sin(a)), (0.006, 0.005, 0.006), (0.3, a, 0.2), mi=0)
    _add_box(bm_ec, (0.0, C.BRICK1_Y0 - 0.0018, C.Z_LINE), (0.012, 0.005, 0.012), (0.0, 0.35, 0.0), mi=1)
    bmesh.ops.convex_hull(bm_ec, input=[bm_ec.verts.new((rng.uniform(-0.048, 0.048), C.BRICK1_Y0 - rng.uniform(0.004, 0.042), zs + rng.uniform(0.0, 0.0055))) for _ in range(18)])
    for f in bm_ec.faces:
        if f.calc_center_median().z < zs + 0.010:
            f.material_index = 2
    ext_marks = _finish_mesh(col, "Prop_P31_ExtImpactMarks", bm_ec, [m_clay, m_crk, m_pwd])
    SA.keyframe_visibility(ext_marks, [(1066, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    # 2. Solid 0-deg upright watertight half-section top & bottom courses (f=560..1065; deep gritty kiln terracotta!)
    bm_tb, hx = bmesh.new(), 0.5 * bw
    for bi, yc in enumerate((0.5 * (C.BRICK1_Y0 + C.BRICK1_Y1), 0.5 * (C.BRICK2_Y0 + C.BRICK2_Y1))):
        for ci in (0, 2):
            _add_sculpted_brick(bm_tb, -0.5 * hx, yc, zs + (ci + 0.5) * bh, hx, bd - 0.0014, bh - 0.0014, 3300 + bi * 19 + ci * 7, has_frog=(ci == 2), mi_ext=0, mi_frog=1, yaw=0.0, clamp_bottom=(ci == 0), max_x=0.0)
        for mj in (1, 2):
            _add_box(bm_tb, (-0.5 * hx - 0.001, yc, zs + mj * bh), (hx - 0.002, bd - 0.003, 0.0020), mi=2)
    for f in bm_tb.faces:
        if f.calc_center_median().x > -0.0025 and f.normal.x > 0.65 and f.material_index == 0:
            f.material_index = 1
    cut_tb = _finish_mesh(col, "Prop_P31_CutawayTopBot", bm_tb, [m_cbrk, m_cclay, m_mrt])
    SA.keyframe_visibility(cut_tb, [C.CUTAWAY_WIN], total_frames=C.STACK_DROP_FRAME)

    # 3. High-res progressive SOLID middle-course Brick #1 & Brick #2 synced to bullet nose!
    b1_zones = _make_velocity_zones(C, C.BRICK1_Y0, C.BRICK1_Y1 - 0.0008, 10, 560, 744)
    b2_zones = _make_velocity_zones(C, C.BRICK2_Y0 + 0.0008, C.BRICK2_Y1, 8, 744, 1026, stop_y=C.Y_STOP + 0.012)
    cut_b1 = _build_cutaway_mid_brick(col, "Prop_P31_CutBrick1_Mid", C.BRICK1_Y0, C.BRICK1_Y1 - 0.0008, zs + bh + 0.0008, zs + 2 * bh - 0.0008, bw, [m_cbrk, m_cclay], b1_zones, False, C)
    cut_b2 = _build_cutaway_mid_brick(col, "Prop_P31_CutBrick2_Mid", C.BRICK2_Y0 + 0.0008, C.BRICK2_Y1, zs + bh + 0.0008, zs + 2 * bh - 0.0008, bw, [m_cbrk, m_cclay], b2_zones, True, C)

    # 4. Recessed compacted warm terracotta rubble chunks & crushed powder wedge inside carved crater
    rubble, rng_r = [], random.Random(31777)
    rubble_specs = (
        [(0.234 + 0.013 * i, (-1.0 if i % 2 == 0 else 1.0) * (0.008 + 0.0014 * i), _frame_at_y(C, 0.234 + 0.013 * i, 560, 744), False) for i in range(7)]
        + [(0.332 + 0.010 * i, (-1.0 if i % 2 == 0 else 1.0) * (0.012 - 0.0008 * i), _frame_at_y(C, 0.332 + 0.010 * i, 744, 1026), True) for i in range(6)]
        + [(C.Y_STOP + 0.009, 0.0, 965, True), (C.Y_STOP + 0.007, 0.009, 975, True), (C.Y_STOP + 0.007, -0.009, 982, True)]
    )
    for idx, (yr, zr, f_on, is_pwd) in enumerate(rubble_specs):
        bm_r, sx, sy, sz = bmesh.new(), rng_r.uniform(0.0045, 0.0085), rng_r.uniform(0.0055, 0.011), rng_r.uniform(0.0045, 0.0075)
        bmesh.ops.convex_hull(bm_r, input=[bm_r.verts.new((min(-0.002, -0.007 + rng_r.uniform(-0.5, 0.5) * sx), rng_r.uniform(-0.5, 0.5) * sy, rng_r.uniform(-0.5, 0.5) * sz)) for _ in range(12)])
        ob_r = _finish_mesh(col, f"Prop_P31_CraterRubble_{idx:02d}", bm_r, [m_cpwd if is_pwd else m_cclay], loc=(0.0, yr, C.Z_LINE + zr))
        for fr, sc in ((max(560, f_on - 2), 0.05), (min(1065, f_on + 8), 1.0), (1065, 1.0)):
            _kf(ob_r, fr, scale=(sc, sc, sc))
        SA.set_fcurve_interp(ob_r, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob_r, [(f_on, 1065)], total_frames=C.STACK_DROP_FRAME)
        rubble.append(ob_r)

    # 5. Staggered slow-mo chips & <=3 clean non-overlapping smoothly-fading bore clay dust puffs (ZERO strobing!)
    chips = (
        _spawn_macro_chips(col, "VFX_P31_Brick1ChipsA", (0.008, C.BRICK1_Y0 + 0.006, C.Z_LINE), 22, m_cclay, 560, 725, (0.55, -0.80, 0.25), (0.14, 0.42), (0.004, 0.011), 3156, C.STACK_DROP_FRAME)
        + _spawn_macro_chips(col, "VFX_P31_Brick1ChipsB", (0.008, C.BRICK1_Y0 + 0.062, C.Z_LINE), 18, m_cpwd, 636, 815, (0.85, -0.35, 0.22), (0.12, 0.36), (0.003, 0.009), 3164, C.STACK_DROP_FRAME)
        + _spawn_macro_chips(col, "VFX_P31_Brick2CrumbsA", (0.008, C.BRICK2_Y0 + 0.012, C.Z_LINE), 20, m_cclay, 744, 935, (0.90, 0.18, 0.20), (0.10, 0.32), (0.003, 0.009), 3174, C.STACK_DROP_FRAME)
        + _spawn_macro_chips(col, "VFX_P31_Brick2CrumbsB", (0.008, C.Y_STOP - 0.012, C.Z_LINE), 16, m_cpwd, 845, 1005, (0.85, -0.20, 0.18), (0.08, 0.24), (0.0025, 0.007), 3186, C.STACK_DROP_FRAME)
    )
    red_dust = _spawn_dust_puffs(col, "VFX_P31_RedDust", mats["red_dust"], (
        (0.015, C.BRICK1_Y0 - 0.004, C.Z_LINE + 0.004, (0.028, -0.045, 0.024), 560, 738, 0.014, 0.036),
        (0.015, C.BRICK1_Y1 + 0.004, C.Z_LINE + 0.004, (0.024, 0.010, 0.022), 716, 898, 0.013, 0.034),
        (0.014, C.Y_STOP - 0.006, C.Z_LINE + 0.003, (0.018, 0.005, 0.016), 880, 1020, 0.010, 0.026),
    ), C.STACK_DROP_FRAME, fade_out=True)
    settle_dust = _spawn_dust_puffs(col, "VFX_P31_RedDustSettle", mats["red_dust_light"], (
        (-0.03, C.BRICK1_Y0 - 0.02, zs + 0.08, (0.03, -0.03, -0.035), 1066, 1118, 0.045, 0.065),
        (0.04, C.BRICK1_Y0 - 0.01, zs + 0.07, (-0.02, -0.04, -0.030), 1066, 1122, 0.038, 0.058),
    ), C.STACK_DROP_FRAME)

    keep_anchor = bpy.data.objects.new("Anchor_P31_BrickKeep", None)
    keep_anchor.location = (0.0, C.BRICK_CENTER[1], C.Z_STAND + 0.14)
    col.objects.link(keep_anchor)
    return {"rows": rows, "ext_marks": ext_marks, "cutaway": [cut_tb, cut_b1, cut_b2], "rubble": rubble, "chips": chips, "red_dust": red_dust + settle_dust, "keep_anchor": keep_anchor}
