"""p31_env_props_teardown.py — S3-31 Sunlit Masonry Yard, Grounded Pivoting Clamp & Violent Multi-Stage CMU Shatter (<= 330L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p31_masonry_cutaway as MCUT  # noqa: E402
import p31_masonry_shaders as MSH  # noqa: E402


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(obj, a, v)
        obj.keyframe_insert(a, frame=int(fr))


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix  # type: ignore[import-not-found]
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vset = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mi


def _finish(col: Any, name: str, bm: Any, mats: Sequence[Any], loc: Sequence[float] = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
    return MCUT._finish_mesh(col, name, bm, mats, loc=loc, smooth=smooth)


def _build_bg_pallets(col: Any, m_brick: Any, m_cmu: Any, m_wood: Any) -> list[Any]:
    """Grounded sunlit masonry-yard bokeh pallets of dark red clay bricks & spare dark-grey CMU (Z=0.000)."""
    import bmesh  # type: ignore[import-not-found]
    objs, rng = [], random.Random(3109)
    for pi, (px, py, yaw) in enumerate(((-1.85, 2.35, 0.22), (1.82, 2.55, -0.28), (-1.75, 0.78, 0.14))):
        bm_w, bm_b = bmesh.new(), bmesh.new()
        for sx in (-0.42, 0.0, 0.42):
            _add_box(bm_w, (sx, 0.0, 0.045), (0.09, 0.92, 0.09))
        for iy in range(6):
            _add_box(bm_w, (0.0, -0.39 + iy * 0.156, 0.102), (0.98, 0.115, 0.024))
        bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.003, segments=1, affect="EDGES", clamp_overlap=True)
        pw = _finish(col, f"Env_P31_PalletWood_{pi}", bm_w, [m_wood], loc=(px, py, 0.0))
        pw.rotation_euler = (0.0, 0.0, yaw)
        for layer in range(6 if pi < 2 else 4):
            z_c = 0.1465 + layer * 0.067
            for ix in range(4):
                for iy in range(6):
                    _add_box(
                        bm_b,
                        (-0.345 + ix * 0.230 + rng.uniform(-0.004, 0.004), -0.33 + iy * 0.132, z_c),
                        (0.214, 0.102, 0.064), (0.0, 0.0, rng.uniform(-0.03, 0.03)),
                    )
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.002, segments=1, affect="EDGES", clamp_overlap=True)
        pb = _finish(col, f"Env_P31_PalletBricks_{pi}", bm_b, [m_brick], loc=(px, py, 0.0))
        pb.rotation_euler = (0.0, 0.0, yaw)
        objs.extend((pw, pb))
    bm_c = bmesh.new()
    for ox, oy, oz, rz in ((1.68, 1.55, 0.095, 0.18), (1.72, 1.58, 0.285, -0.06), (2.12, 1.62, 0.095, 0.42)):
        c, s = math.cos(rz), math.sin(rz)
        for lx, ly, sx, sy in (
            (0.0, -0.079, 0.39, 0.032), (0.0, 0.079, 0.39, 0.032),
            (-0.179, 0.0, 0.032, 0.126), (0.0, 0.0, 0.032, 0.126), (0.179, 0.0, 0.032, 0.126),
        ):
            _add_box(bm_c, (ox + lx * c - ly * s, oy + lx * s + ly * c, oz), (sx, sy, 0.190), (0.0, 0.0, rz))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.002, segments=1, affect="EDGES", clamp_overlap=True)
    objs.append(_finish(col, "Env_P31_SpareCMU", bm_c, [m_cmu]))
    return objs


def _build_steel_stand_and_clamp(col: Any, C: Any, m_steel: Any, m_brass: Any) -> dict[str, Any]:
    """Welded steel stand + permanently grounded brass rods + swinging top clamp bar (ZERO floating / ZERO clipping!)."""
    import bmesh, studio_animation as SA  # type: ignore[import-not-found]
    zb, zs, cy = C.Z_BENCH, C.Z_STAND, 0.5 * (C.BRICK1_Y0 + C.BRICK2_Y1)
    rod_x, rod_h = 0.136, 0.242  # 28.5mm outside ±0.1075 bricks -> zero brick clipping!
    bm = bmesh.new()
    _add_box(bm, (0.0, cy, zb + 0.007), (0.48, 0.34, 0.014), mi=0)
    for sx in (-0.20, 0.20):
        for sy in (-0.13, 0.13):
            _add_box(bm, (sx, cy + sy, zb + 0.019), (0.018, 0.018, 0.010), mi=1)
        _add_box(bm, (sx * 0.88, cy, 0.5 * (zb + 0.014 + zs - 0.012)), (0.044, 0.24, zs - zb - 0.026), mi=0)
    _add_box(bm, (0.0, cy, zb + 0.072), (0.34, 0.044, 0.036), mi=0)
    _add_box(bm, (0.0, cy, zs - 0.006), (0.46, 0.28, 0.012), mi=0)
    _add_box(bm, (0.0, C.BRICK2_Y1 + 0.012, zs + 0.008), (0.42, 0.016, 0.016), mi=0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES", clamp_overlap=True)
    stand = _finish(col, "Prop_P31_SteelStand", bm, [m_steel, m_brass])

    # Permanently bolted vertical threaded brass rods grounded flush onto Z_STAND (NEVER floating!)
    bm_r = bmesh.new()
    for sx in (-rod_x, rod_x):
        _add_box(bm_r, (sx, cy, zs + 0.006), (0.030, 0.030, 0.012), mi=0)  # Steel weld flange bolted to stand
        _add_box(bm_r, (sx, cy, zs + 0.5 * rod_h), (0.014, 0.014, rod_h), mi=1)
        _add_box(bm_r, (sx, cy, zs + rod_h + 0.006), (0.022, 0.022, 0.012), mi=1)  # Top retaining cap
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    rods = _finish(col, "Prop_P31_ClampRods", bm_r, [m_steel, m_brass])
    SA.keyframe_visibility(rods, C.BRICK_EXT_WINS, total_frames=C.STACK_DROP_FRAME)

    # Top clamping steel crossbar pivoted around grounded left rod (-rod_x, cy): swings open while bricks drop, then locks!
    bm_cl = bmesh.new()
    _add_box(bm_cl, (rod_x, 0.0, 0.008), (2.0 * rod_x + 0.034, 0.044, 0.016), mi=0)
    for lx in (0.0, 2.0 * rod_x):
        _add_box(bm_cl, (lx, 0.0, 0.022), (0.028, 0.028, 0.014), mi=1)  # Clamping hex nuts on crossbar
    bmesh.ops.bevel(bm_cl, geom=list(bm_cl.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    clamp = _finish(col, "Prop_P31_TopClamp", bm_cl, [m_steel, m_brass], loc=(-rod_x, cy, zs + 0.214))
    z_open, z_lock = zs + 0.214, zs + 3.0 * C.BRICK_H + 0.001
    for fr, rz_deg, zp in (
        (403, 118.0, z_open), (465, 118.0, z_open), (473, 0.0, z_open),
        (478, 0.0, z_lock), (481, 0.0, z_lock - 0.0015), (485, 0.0, z_lock), (C.TOTAL_FRAMES, 0.0, z_lock),
    ):
        _kf(clamp, fr, location=(-rod_x, cy, zp), rotation_euler=(0.0, 0.0, math.radians(rz_deg)))
    SA.set_fcurve_interp(clamp, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(clamp, C.BRICK_EXT_WINS, total_frames=C.STACK_DROP_FRAME)

    # Half-clamp for cutaway beat (left grounded rod + half top bar, X <= -0.002)
    bm_hc = bmesh.new()
    _add_box(bm_hc, (-rod_x, cy, zs + 0.006), (0.030, 0.030, 0.012), mi=0)
    _add_box(bm_hc, (-rod_x, cy, zs + 0.5 * rod_h), (0.014, 0.014, rod_h), mi=1)
    _add_box(bm_hc, (-rod_x, cy, z_lock + 0.022), (0.028, 0.028, 0.014), mi=1)
    _add_box(bm_hc, (-0.5 * rod_x - 0.010, cy, z_lock + 0.008), (rod_x + 0.016, 0.044, 0.016), mi=0)
    bmesh.ops.bevel(bm_hc, geom=list(bm_hc.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    cut_clamp = _finish(col, "Prop_P31_CutawayClamp", bm_hc, [m_steel, m_brass])
    SA.keyframe_visibility(cut_clamp, [C.CUTAWAY_WIN], total_frames=C.STACK_DROP_FRAME)
    return {"stand": stand, "rods": rods, "clamp": clamp, "cut_clamp": cut_clamp}


def _spawn_cmu_blast_slabs(
    col: Any, prefix: str, specs: Sequence[tuple[Any, ...]], m_cmu: Any, m_spall: Any, C: Any,
) -> list[Any]:
    """Spawn jagged faceted concrete wall chunks resting flush until their exact blast frame, then violently exploding."""
    import bmesh, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    rng, slabs = random.Random(31106), []
    z_floor = C.Z_BENCH + 0.012
    for i, (x0, y0, z0, sx, sy, sz, f_go, vel_v) in enumerate(specs):
        bm = bmesh.new()
        pts = [bm.verts.new((rng.uniform(-0.52, 0.52) * sx, rng.uniform(-0.52, 0.52) * sy, rng.uniform(-0.52, 0.52) * sz)) for _ in range(16)]
        bmesh.ops.convex_hull(bm, input=pts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, segments=1, affect="EDGES", clamp_overlap=True)
        for f in bm.faces:
            f.material_index = 0 if abs(f.normal.y) > 0.72 else 1
        ob = _finish(col, f"{prefix}_{i:02d}", bm, [m_cmu, m_spall], loc=(x0, y0, z0))
        if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"):
            ob.cycles.use_motion_blur = True
        p0, vel = Vector((x0, y0, z0)), Vector(vel_v)
        w_rot = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-14.0, 14.0), rng.uniform(-16.0, 16.0)))
        _kf(ob, 106, location=p0, rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ"))
        if f_go > 106:
            _kf(ob, f_go - 1, location=p0, rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ"))
        for fr in sorted(set(range(f_go, 360, 8)) | {f_go, min(359, f_go + 2), min(359, f_go + 6), 359}):
            t = max(0.0, (fr - f_go) / float(C.FPS))
            drag = (1.0 - math.exp(-1.15 * t)) / 1.15
            pos = p0 + vel * drag + Vector((0.0, 0.0, -4.905 * t * t))
            if pos.z < z_floor and abs(pos.x) < 0.90 and pos.y < 0.70:
                pos.z = z_floor + 0.008 * abs(math.sin(t * 14.0))
            else:
                pos.z = max(0.015, pos.z)
            _kf(ob, fr, location=pos, rotation_euler=Euler(w_rot * t, "XYZ"))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(106, 359)], total_frames=C.STACK_DROP_FRAME)
        slabs.append(ob)
    return slabs


def _build_cmu_act1(col: Any, C: Any, m_cmu: Any, m_spall: Any, m_dust: Any) -> dict[str, Any]:
    """Monolithic porous dark-grey CMU (f=1..105) -> violent continuous multi-stage web/rear-wall explosion (f=106..402)."""
    import bmesh, studio_animation as SA, studio_wave4_sets as W4S  # type: ignore[import-not-found]
    w, d, h, t = C.CMU_W, C.CMU_D, C.CMU_H, C.CMU_WEB
    y0, y1, cy, cz = C.CMU_Y0, C.CMU_Y1, 0.5 * (C.CMU_Y0 + C.CMU_Y1), C.Z_STAND + 0.5 * h

    # Seamless monolithic hollow 2-core CMU (f=1..105) — ZERO vertical drywall seams!
    bm_i = bmesh.new()
    for loc, sz in (
        ((0.0, y0 + 0.5 * t, cz), (w, t, h)),
        ((0.0, y1 - 0.5 * t, cz), (w, t, h)),
        ((-0.5 * w + 0.5 * t, cy, cz), (t, d - 2 * t, h)),
        ((0.0, cy, cz), (t, d - 2 * t, h)),
        ((0.5 * w - 0.5 * t, cy, cz), (t, d - 2 * t, h)),
    ):
        _add_box(bm_i, loc, sz, mi=0)
    bmesh.ops.bevel(bm_i, geom=list(bm_i.edges), offset=0.0024, segments=2, affect="EDGES", clamp_overlap=True)
    cmu_intact = _finish(col, "Prop_P31_CMU_Intact", bm_i, [m_cmu])
    SA.keyframe_visibility(cmu_intact, [C.CMU_INTACT_WIN], total_frames=C.STACK_DROP_FRAME)

    # Violently blown-out jagged CMU carcass (f=106..402): ONLY broken outer wings + cracked base remain!
    bm_s, rng = bmesh.new(), random.Random(31128)
    for sx in (-1.0, 1.0):
        # Cracked outer side pillars + jagged stub front/rear corners (entire center blown wide open!)
        _add_box(bm_s, (sx * (0.5 * w - 0.5 * t), cy, cz - 0.006), (t, d - 0.004, h - 0.012), (0.0, sx * 0.04, 0.0), mi=0)
        _add_box(bm_s, (sx * 0.148, y0 + 0.5 * t, cz - 0.016), (0.094, t, h - 0.032), (0.0, sx * 0.05, 0.0), mi=0)
        _add_box(bm_s, (sx * 0.156, y1 - 0.5 * t, cz - 0.028), (0.078, t, h - 0.056), (0.0, sx * 0.07, 0.0), mi=0)
    # Broken jagged lower sill resting on steel stand (no neat square window, no vertical seams!)
    _add_box(bm_s, (0.0, y0 + 0.5 * t, C.Z_STAND + 0.020), (0.210, t, 0.040), mi=0)
    _add_box(bm_s, (0.0, y1 - 0.5 * t, C.Z_STAND + 0.016), (0.220, t, 0.032), mi=0)
    _add_box(bm_s, (0.0, cy, C.Z_STAND + 0.018), (t, d - 2 * t, 0.036), mi=0)
    # Jagged Voronoi concrete fracture teeth along broken inner edges (material 1 = raw aggregate spall)
    for sx in (-1.0, 1.0):
        for kz in range(5):
            zf = C.Z_STAND + 0.036 + kz * 0.032
            pts_f = [bm_s.verts.new((sx * (0.098 + rng.uniform(-0.022, 0.016)), y0 + rng.uniform(0.002, t - 0.002), zf + rng.uniform(-0.018, 0.018))) for _ in range(10)]
            bmesh.ops.convex_hull(bm_s, input=pts_f)
            pts_r = [bm_s.verts.new((sx * (0.114 + rng.uniform(-0.026, 0.016)), y1 - rng.uniform(0.002, t - 0.002), zf + rng.uniform(-0.018, 0.016))) for _ in range(10)]
            bmesh.ops.convex_hull(bm_s, input=pts_r)
    for f in bm_s.faces:
        if abs(f.calc_center_median().x) < 0.125 and f.calc_center_median().z > C.Z_STAND + 0.034:
            f.material_index = 1
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.0014, segments=1, affect="EDGES", clamp_overlap=True)
    cmu_shat = _finish(col, "Prop_P31_CMU_Shattered", bm_s, [m_cmu, m_spall])
    SA.keyframe_visibility(cmu_shat, [C.CMU_SHATTER_WIN], total_frames=C.STACK_DROP_FRAME)

    # 24 large exploding concrete wall slabs: Front (f=106) -> Center web (f=116) -> Rear wall blowout (f=126..128)
    slab_specs: list[tuple[Any, ...]] = []
    # Front wall blast chunks (launch IMMEDIATELY on f=106 -> zero intact hold on f=107..127!)
    for idx, (ox, oz, vx, vy, vz) in enumerate((
        (-0.048, 0.048, -0.95, -0.85, 0.90), (0.048, 0.052, 0.90, -0.78, 1.05),
        (-0.068, 0.002, -1.15, -0.60, 0.42), (0.068, -0.004, 1.18, -0.55, 0.36),
        (0.000, 0.068, 0.15, -0.50, 1.25), (-0.036, -0.036, -0.72, -0.95, 0.28),
        (0.038, -0.032, 0.78, -0.92, 0.22), (0.000, 0.012, -0.20, 1.45, 0.55),
    )):
        slab_specs.append((ox, y0 + 0.016, cz + oz, 0.062, 0.034, 0.056, 106, (vx, vy, vz)))
    # Center web chunks shattering mid-core at f=116
    for ox, oz, vx, vy, vz in (
        (0.0, 0.058, -0.45, 1.65, 1.10), (0.0, 0.012, 0.52, 2.05, 0.52),
        (0.0, -0.026, -0.58, 1.80, 0.30), (0.0, 0.072, 0.35, 1.50, 1.35),
    ):
        slab_specs.append((ox, cy, cz + oz, 0.038, 0.062, 0.056, 116, (vx, vy, vz)))
    # Rear wall & upper crown massive blowout chunks blasting violently out back (+Y) at f=126..128!
    for ox, oz, vx, vy, vz, fgo in (
        (-0.068, 0.056, -0.78, 2.35, 1.15, 126), (0.000, 0.064, 0.12, 2.65, 1.30, 126),
        (0.072, 0.052, 0.86, 2.30, 1.12, 126), (-0.088, 0.008, -1.05, 2.15, 0.58, 127),
        (-0.028, 0.014, -0.36, 2.85, 0.72, 127), (0.030, 0.010, 0.42, 2.95, 0.65, 127),
        (0.090, 0.004, 1.08, 2.10, 0.48, 127), (-0.054, -0.034, -0.68, 2.40, 0.32, 128),
        (0.002, -0.030, 0.08, 2.75, 0.38, 128), (0.058, -0.032, 0.72, 2.45, 0.30, 128),
        (-0.042, 0.074, -0.55, 1.95, 1.48, 128), (0.044, 0.074, 0.60, 2.00, 1.42, 128),
    ):
        slab_specs.append((ox, y1 - 0.016, cz + oz, 0.074, 0.036, 0.064, fgo, (vx, vy, vz)))
    slabs = _spawn_cmu_blast_slabs(col, "Prop_P31_CMU_BlastSlab", slab_specs, m_cmu, m_spall, C)

    # Secondary high-velocity lethal concrete spall burst + thick grey concrete dust + Rewind reverse dust suction!
    fr_spall = W4S.build_shatter_debris_burst(col, "VFX_P31_CMUFrontChip", (0.0, y0 - 0.006, C.Z_LINE), 20, mat=m_spall, f_impact=106, f_end=359, vel_dir=(0.0, -1.0, 0.18), spread=0.78, size_range=(0.007, 0.022), seed=3106)
    bk_spall = W4S.build_shatter_debris_burst(col, "VFX_P31_CMURearSpall", (0.0, y1 + 0.012, C.Z_LINE), 34, mat=m_spall, f_impact=126, f_end=359, vel_dir=(0.0, 1.0, 0.10), spread=0.68, size_range=(0.009, 0.034), seed=3128)
    dust = MCUT._spawn_dust_puffs(col, "VFX_P31_CMUDust", m_dust, (
        (0.0, y0 - 0.018, C.Z_LINE, (0.0, -0.22, 0.08), 106, 359, 0.055, 0.22),
        (0.0, cy, C.Z_LINE + 0.04, (0.0, 0.12, 0.18), 114, 359, 0.060, 0.26),
        (0.0, y1 + 0.02, C.Z_LINE, (0.0, 0.44, 0.10), 126, 359, 0.065, 0.34),
        (-0.06, y1 + 0.04, C.Z_LINE + 0.03, (-0.16, 0.38, 0.16), 128, 359, 0.055, 0.28),
        (0.06, y1 + 0.03, C.Z_LINE - 0.02, (0.18, 0.40, 0.06), 130, 359, 0.058, 0.29),
        # Coaxial reverse concrete dust suction pulling inward during Banked Rewind (f=360..402)
        (0.04, y1 + 0.16, C.Z_LINE + 0.03, (-0.04, -0.28, -0.03), 360, 396, 0.12, 0.025),
        (-0.05, y0 - 0.18, C.Z_LINE - 0.02, (0.05, 0.24, 0.02), 364, 400, 0.11, 0.022),
    ), C.STACK_DROP_FRAME)
    return {"intact": cmu_intact, "shattered": cmu_shat, "slabs": slabs, "spall": fr_spall + bk_spall, "dust": dust}


def _matte_bench_material(bench_obj: Any) -> None:
    """Enforce dark matte walnut wood PBR (Rough 0.86-0.96, Spec 0.08, Coat 0.0) & flat plank tops (zero white glare)."""
    if bench_obj is None or not getattr(bench_obj, "data", None) or not bench_obj.data.materials:
        return
    for p in bench_obj.data.polygons:
        p.use_smooth = (p.area < 0.010)
    mat = bench_obj.data.materials[0]
    if mat is None or not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    for nd in nt.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MULTIPLY":
            if not nd.inputs[7].is_linked and float(nd.inputs[0].default_value) > 0.95:
                nd.inputs[7].default_value = (0.195, 0.122, 0.072, 1.0)
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        src_sock = r_in.links[0].from_socket
        nt.links.remove(r_in.links[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.86, 0.96
        nt.links.new(src_sock, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], r_in)
    else:
        r_in.default_value = 0.90
    for nm, val in (("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.92), ("Specular Tint", (0.30, 0.20, 0.12, 1.0))):
        if nm in bsdf.inputs and not bsdf.inputs[nm].is_linked:
            bsdf.inputs[nm].default_value = val


def _key_const_energy(ld: Any, keys: Sequence[tuple[int, float]]) -> None:
    import studio_animation as SA  # type: ignore[import-not-found]
    for fr, en in keys:
        ld.energy = float(en)
        ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))


def build_p31_env_props_teardown(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble S3-31 balanced sunlit masonry yard, matte bench, rewind/cutaway light cuts, grounded clamp & masonry."""
    import bpy, studio_wave4_sets as W4S  # type: ignore[import-not-found]
    tcol = col or scene.collection
    env = W4S.build_wave4_room_shell(
        scene, tcol, preset="brick_wall", room_bounds=C.ROOM_BOUNDS, bench_z=C.Z_BENCH,
        bench_rgb=(0.15, 0.10, 0.062), wall_rgb=(0.16, 0.125, 0.090), floor_rgb=(0.12, 0.11, 0.095),
        hdri_name="kloppenheim_06_puresky", hdri_str=0.46, key_kelvin=4600.0, rim_kelvin=5800.0,
        key_w=72.0, rim_w=22.0, key_pos=(-2.45, -1.35, 2.55), rim_pos=(1.55, 1.45, 2.15),
        target_pos=(0.0, 0.30, C.Z_LINE), is_outdoor=True,
    )
    _matte_bench_material(env.get("bench_top"))

    lights = env.get("lights", {})
    if (sun := lights.get("sun")) is not None and sun.data:
        sun.data.energy, sun.data.angle = 1.95, math.radians(1.1)
        if hasattr(sun.data, "temperature"):
            sun.data.use_temperature, sun.data.temperature, sun.data.color = True, 4600.0, (1.0, 1.0, 1.0)
    if (fill := lights.get("fill")) is not None and fill.data:
        _key_const_energy(fill.data, ((1, 5.5), (359, 5.5), (360, 1.6), (402, 1.6), (403, 5.5), (559, 5.5), (560, 1.4), (1065, 1.4), (1066, 5.5), (C.TOTAL_FRAMES, 5.5)))
    if (rim := lights.get("rim")) is not None and rim.data:
        if hasattr(rim.data, "temperature"):
            rim.data.temperature = 5600.0
        _key_const_energy(rim.data, ((1, 20.0), (359, 20.0), (360, 5.2), (402, 5.2), (403, 20.0), (559, 20.0), (560, 4.8), (1065, 4.8), (1066, 20.0), (C.TOTAL_FRAMES, 20.0)))
    if (hbk := lights.get("hero_base_key")) is not None and hbk.data:
        hbk.data.energy = 16.0
        if hasattr(hbk.data, "temperature"):
            hbk.data.temperature = 4600.0

    anchor = bpy.data.objects.new("Root_P31_MasonryLocal", None)
    anchor.location = C.BRICK_CENTER
    tcol.objects.link(anchor)
    mats = MSH.build_p31_materials(anchor)
    m_wood = env["bench_top"].data.materials[0] if env["bench_top"].data.materials else mats["steel"]
    return {
        "env": env, "anchor": anchor, "mats": mats,
        "pallets": _build_bg_pallets(tcol, mats["brick"], mats["cmu"], m_wood),
        "stand": _build_steel_stand_and_clamp(tcol, C, mats["steel"], mats["brass"]),
        "cmu": _build_cmu_act1(tcol, C, mats["cmu"], mats["spall"], mats["cmu_dust"]),
        "bricks": MCUT.build_bricks_and_solid_cutaway(tcol, C, mats),
    }
