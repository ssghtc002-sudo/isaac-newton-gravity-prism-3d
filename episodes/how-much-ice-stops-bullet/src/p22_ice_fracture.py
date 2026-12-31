"""p22_ice_fracture.py — S3-22 Progressive Block-1 Refractive Fracture, Granular Slush & Irregular 3D Cracks (<= 335L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import p22_ice_shaders as P22SH  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4SET  # noqa: E402


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def _finish_bm(col: Any, name: str, bm: Any, mats: Sequence[Any], smooth: bool | None = True, loc: Sequence[float] = (0.0, 0.0, 0.0), mb: bool = False) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if smooth is not None:
        for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc)
    if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"): ob.cycles.use_motion_blur = bool(mb)
    col.objects.link(ob)
    return ob


def make_crystal_box_bm(loc: Sequence[float], size: Sequence[float], bevel_off: float, mi: int = 0, px_face_mi: int | None = None) -> Any:
    """Beveled optical crystal ice block with exact flat planar faces (zero curved pillow distortion) & smooth bevel rims."""
    bm = bmesh.new(); _add_box(bm, loc, size, mi=mi)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=float(bevel_off), segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    area_thr = 0.25 * min(size[0] * size[1], size[1] * size[2], size[0] * size[2])
    for f in bm.faces:
        is_main = f.calc_area() >= area_thr; f.smooth = not is_main
        if px_face_mi is not None and is_main and f.normal.x > 0.95: f.material_index = int(px_face_mi)
    return bm


def _make_jagged_fracture_sheet_bm(length: float, width: float, thick: float, rng: random.Random) -> Any:
    """Irregular, jagged, multi-faceted 3D conchoidal glass fracture plane (ZERO uniform 4-sided herringbone blades!)."""
    bm, L, W, T = bmesh.new(), float(length), float(width), float(thick)
    rings, xb = [], 0.0
    for u, tap in ((0.00, 0.84), (0.20, 1.06), (0.46, 0.92), (0.72, 0.62), (0.91, 0.30)):
        y = u * L; xb += rng.uniform(-0.14, 0.14) * W * (0.35 + 0.65 * u)
        z_hi, z_lo = W * tap * rng.uniform(0.30, 0.72), -W * tap * rng.uniform(0.22, 0.64)
        zm = max(z_lo * 0.55, min(z_hi * 0.55, rng.uniform(-0.14, 0.14) * W * tap))
        ht = max(0.00018, 0.5 * T * (1.0 - 0.68 * u))
        pts = ((xb + ht, y, zm), (xb + 0.45 * ht, y, 0.5 * (zm + z_hi)), (xb, y, z_hi),
               (xb - ht, y, zm), (xb - 0.45 * ht, y, 0.5 * (zm + z_lo)), (xb, y, z_lo))
        rings.append([bm.verts.new(p) for p in pts])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(6): bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    tip = bm.verts.new((xb + rng.uniform(-0.12, 0.12) * W, L, rng.uniform(-0.22, 0.22) * W))
    for k in range(6): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 6], tip))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(0.00022, 0.14 * T), segments=1, affect="EDGES", clamp_overlap=True)
    return bm


def _orient_fracture(obj: Any, f_dir: Vector, twist_rad: float) -> None:
    q_al = Vector((0.0, 1.0, 0.0)).rotation_difference(f_dir)
    obj.rotation_euler = (Matrix.Rotation(float(twist_rad), 3, f_dir).to_quaternion() @ q_al).to_euler("XYZ")


def _build_slab6_progressive_bore(col: Any, C: Any, m_bore: Any, rng: random.Random) -> Any:
    """Progressive translucent refractive bore channel synced 1:1 to bullet Y across f135..156 (and rewind f380..390)."""
    bm, n_ring, segs, L = bmesh.new(), 24, 28, float(C.SLAB6_D)
    rings = []
    for ir in range(n_ring):
        u = ir / float(n_ring - 1)
        r_base = 0.0110 * math.exp(-u * 14.0) + 0.0056 + 0.0135 * (u ** 3.2)
        rings.append([
            bm.verts.new((r * math.cos(a), u * L, r * math.sin(a)))
            for si in range(segs)
            for a in (math.tau * si / float(segs),)
            for r in (max(0.0032, r_base * (1.0 + 0.26 * math.sin(5.0 * a + 9.0 * u) + 0.18 * math.cos(8.0 * a - 12.0 * u) + rng.uniform(-0.09, 0.09))),)
        ])
    for r0, r1 in zip(rings, rings[1:]):
        for si in range(segs): bm.faces.new((r0[si], r0[(si + 1) % segs], r1[(si + 1) % segs], r1[si])).smooth = False
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bore = _finish_bm(col, "Hero_P22_Slab6Bore", bm, [m_bore], smooth=False, loc=(0.0, C.Y_SLAB6_FRONT, C.Z_LINE))
    bore.visible_shadow = False
    for fr in (135, 136, 138, 140, 142, 144, 146, 148, 150, 152, 154, 156, 165, 380, 382, 385, 388, 390):
        p = 0.04 if fr <= 135 else (0.09 if fr == 136 else max(0.05, C.slab6_progress_at(float(fr))))
        rxz = 0.34 if fr <= 135 else (0.46 + 0.54 * (p ** 0.62))
        bore.scale = Vector((rxz, p, rxz)); bore.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(bore, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bore, [(135, 389)], total_frames=C.STACK_DROP_FRAME)
    return bore


def build_slab6_and_shatter(col: Any, C: Any, m_ice6: Any, m_bore: Any, m_crack: Any) -> dict[str, Any]:
    """Act-1 6-inch crystal slab: intact f1..155 -> progressive entry/mid/exit refractive cracks f135..165 -> exit shatter."""
    ctr6, rng, f_ex = (0.0, C.Y_SLAB6_CTR, C.Z_LINE), random.Random(227), int(C.EV["ice_slab_exit"])
    slab_intact = _finish_bm(col, "Hero_P22_IceSlab6_Intact", make_crystal_box_bm((0.0, 0.0, 0.0), (C.SLAB6_W, C.SLAB6_D, C.SLAB6_H), 0.0032), [m_ice6], smooth=None, loc=ctr6)
    SA.keyframe_visibility(slab_intact, [(1, f_ex - 1), (390, 416)], total_frames=C.STACK_DROP_FRAME)

    # 4 tightly-mated optical sub-blocks: seamless zero-gap handoff at exact bullet exit (f156) -> dynamic shatter jolt f156..166!
    slab_chunks = []
    for idx, (sx, sz) in enumerate(((-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0))):
        bm_q = make_crystal_box_bm((0.0, 0.0, 0.0), (0.5 * C.SLAB6_W - 0.0004, C.SLAB6_D, 0.5 * C.SLAB6_H - 0.0004), 0.0016)
        ch = _finish_bm(col, f"Hero_P22_IceSlab6_Chunk_{idx}", bm_q, [m_ice6], smooth=None)
        p0 = Vector((sx * 0.25 * C.SLAB6_W, C.Y_SLAB6_CTR, C.Z_LINE + sz * 0.25 * C.SLAB6_H))
        dp = Vector((sx * rng.uniform(0.0012, 0.0024), rng.uniform(0.0006, 0.0018), sz * rng.uniform(0.0010, 0.0022)))
        dr = Euler((sz * rng.uniform(0.006, 0.015), sx * rng.uniform(0.010, 0.022), sx * sz * rng.uniform(0.008, 0.020)), "XYZ")
        for fr, w in ((f_ex, 0.0), (f_ex + 5, 0.65), (f_ex + 10, 1.0), (380, 1.0), (389, 0.0)):
            ch.location, ch.rotation_euler = p0 + dp * w, Euler((dr.x * w, dr.y * w, dr.z * w), "XYZ")
            ch.keyframe_insert("location", frame=fr); ch.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ch, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ch, [(f_ex, 389)], total_frames=C.STACK_DROP_FRAME); slab_chunks.append(ch)

    slab_bore = _build_slab6_progressive_bore(col, C, m_bore, rng)
    crack_root = bpy.data.objects.new("Hero_P22_Slab6CrackRoot", None)
    crack_root.location = Vector((0.0, C.Y_SLAB6_FRONT, C.Z_LINE)); col.objects.link(crack_root)
    slab_wedges, k_idx = [], 0
    # 30 progressive glossy translucent refractive ice-crack planes: Entry (f135..144) -> Mid (f145..155) -> Exit (f156..165)
    for count, u0, u1, f0_z, f1_z, l_lo, l_hi, y_lo, y_hi in (
        (9, 0.04, 0.32, 135, 144, 0.022, 0.056, 0.08, 0.62),
        (10, 0.35, 0.70, 145, 155, 0.032, 0.074, -0.32, 0.55),
        (11, 0.73, 0.96, 156, 165, 0.040, 0.088, -0.58, 0.06),
    ):
        for j in range(count):
            t_z = j / float(max(1, count - 1))
            u_y = max(0.03, min(0.97, u0 + (u1 - u0) * t_z + rng.uniform(-0.022, 0.022)))
            f_on, ang = int(round(f0_z + (f1_z - f0_z) * t_z)), rng.uniform(0.0, math.tau)
            rad_dir = Vector((math.cos(ang), rng.uniform(y_lo, y_hi), math.sin(ang))).normalized()
            y_root = u_y * C.SLAB6_D
            max_y = ((C.SLAB6_D - 0.004 - y_root) / rad_dir.y) if rad_dir.y > 0.02 else (((y_root - 0.004) / -rad_dir.y) if rad_dir.y < -0.02 else 0.12)
            ln = min(rng.uniform(l_lo, l_hi), max(0.016, max_y))
            wo = _finish_bm(col, f"Hero_P22_Slab6Crack_{k_idx:02d}", _make_jagged_fracture_sheet_bm(ln, rng.uniform(0.010, 0.024), rng.uniform(0.0008, 0.0018), rng), [m_crack], smooth=False)
            wo.parent, wo.visible_shadow = crack_root, False
            r0 = rng.uniform(0.003, 0.007)
            wo.location = Vector((r0 * math.cos(ang), y_root, r0 * math.sin(ang)))
            _orient_fracture(wo, rad_dir, rng.uniform(-1.2, 1.2))
            for fr, sc in ((f_on, 0.06), (min(389, f_on + 6), 1.0), (380, 1.0), (389, 0.08)):
                wo.scale = Vector((sc, sc, sc)); wo.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(wo, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(wo, [(f_on, 389)], total_frames=C.STACK_DROP_FRAME)
            slab_wedges.append(wo); k_idx += 1

    shards_en = W4SET.build_shatter_debris_burst(col, "VFX_P22_IceShardEntry", (0.0, C.Y_SLAB6_FRONT - 0.008, C.Z_LINE), 14, mat=m_ice6, f_impact=C.EV["ice_slab_hit"], f_end=363, vel_dir=(0.0, -0.65, 0.35), spread=0.82, size_range=(0.006, 0.019), seed=221)
    shards_ex = W4SET.build_shatter_debris_burst(col, "VFX_P22_IceShardExit", (0.0, C.Y_SLAB6_BACK + 0.010, C.Z_LINE), 26, mat=m_ice6, f_impact=f_ex, f_end=363, vel_dir=(0.0, 1.0, 0.14), spread=0.72, size_range=(0.008, 0.026), seed=222)
    shards_ex2 = W4SET.build_shatter_debris_burst(col, "VFX_P22_IceShardTrail", (0.0, C.Y_SLAB6_BACK + 0.006, C.Z_LINE), 16, mat=m_crack, f_impact=f_ex + 3, f_end=363, vel_dir=(0.0, 0.62, 0.28), spread=0.88, size_range=(0.005, 0.018), seed=226)

    mist_root = bpy.data.objects.new("VFX_P22_FrostPlumeRoot", None)
    mist_root.location = Vector((0.0, C.Y_SLAB6_BACK + 0.020, C.Z_LINE)); col.objects.link(mist_root)
    m_mist, wisps, rng_m = P22SH.make_frost_mist_mat("Mat_P22_FrostSprayMist", mist_root), [], random.Random(229)
    for i in range(5):
        bm_w = bmesh.new(); bmesh.ops.create_icosphere(bm_w, subdivisions=3, radius=rng_m.uniform(0.020, 0.036))
        for v in bm_w.verts: v.co = Vector((v.co.x * rng_m.uniform(0.8, 1.2), v.co.y * rng_m.uniform(1.0, 1.45), v.co.z * rng_m.uniform(0.8, 1.15)))
        wo = _finish_bm(col, f"VFX_P22_FrostWisp_{i:02d}", bm_w, [m_mist], smooth=True)
        wo.parent, wo.visible_shadow = mist_root, False
        f0, off = f_ex + i * 2, Vector((rng_m.uniform(-0.055, 0.055), rng_m.uniform(0.02, 0.15), rng_m.uniform(-0.04, 0.055)))
        for fr, sc, mult in ((f0, 0.22, 0.0), (f0 + 26, 1.05, 0.55), (345, 1.32, 1.0)):
            wo.location, wo.scale = off * mult, Vector((sc, sc * 1.12, sc))
            wo.keyframe_insert("location", frame=fr); wo.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(wo, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(wo, [(f0, 348)], total_frames=C.STACK_DROP_FRAME); wisps.append(wo)
    return {"slab6_intact": slab_intact, "slab6_broken": slab_chunks, "slab6_bore": slab_bore,
            "slab6_wedges": slab_wedges, "slab6_shards": shards_en + shards_ex + shards_ex2, "frost_wisps": wisps}


def _slush_radius_at(u: float) -> float:
    """Exact crushed-ice cavity wall radius profile shared by slush mesh, flush-anchored fracture planes & embedded grit."""
    flare = 0.0085 * math.exp(-u * 26.0)
    body_r = 0.0125 + 0.0145 * math.sin(math.pi * (u ** 0.72)) + 0.0032 * math.sin(17.0 * u)
    return max(0.0065, (body_r + flare) * (1.0 - 0.52 * max(0.0, (u - 0.86) / 0.14) ** 1.5))


def _build_granular_slush_plug(col: Any, C: Any, plug_root: Any, m_snow: Any, y_len: float) -> Any:
    """High-res (44x48 + Subsurf 2 + sharp fine Voronoi/Clouds crystal grit Displace) crushed-ice slush channel."""
    bm_p, n_rings, segs, plug_len, rings = bmesh.new(), 44, 48, max(0.05, float(y_len) - 0.010), []
    for ir in range(n_rings):
        u = ir / float(n_rings - 1); rad, ring = _slush_radius_at(u), []
        for s_i in range(segs):
            a = math.tau * s_i / float(segs)
            jag = 1.0 + 0.15 * math.sin(7.0 * a + 15.0 * u) + 0.10 * math.cos(11.0 * a - 12.0 * u) + 0.07 * math.sin(17.0 * a + 23.0 * u)
            vx, vz = rad * jag * math.cos(a), rad * jag * math.sin(a)
            if vx > -0.0035:
                lip, c_pos = math.sin(math.pi * max(0.02, min(0.98, u))), max(0.0, math.cos(a))
                vx = -0.0035 + 0.0040 * (c_pos ** 0.85) * (0.35 + 0.65 * lip) - 0.0038 * (c_pos ** 2.2) * lip
            ring.append(bm_p.verts.new((vx, u * plug_len, vz)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s_i in range(segs): bm_p.faces.new((r0[s_i], r0[(s_i + 1) % segs], r1[(s_i + 1) % segs], r1[s_i]))
    bm_p.faces.new(list(reversed(rings[0]))); bm_p.faces.new(rings[-1])
    snow_plug = _finish_bm(col, "Hero_P22_SnowPlugCone", bm_p, [m_snow], smooth=True)
    snow_plug.parent = plug_root
    sub = snow_plug.modifiers.new("Slush_Subsurf", "SUBSURF"); sub.levels = sub.render_levels = 2
    for m_nm, t_nm, t_type, n_sc, strn, mid, dep in (("Slush_VoronoiDisp", "Tex_P22_SlushVoronoi", "VORONOI", 0.0044, 0.0042, 0.45, 4), ("Slush_CloudsDisp", "Tex_P22_SlushClouds", "CLOUDS", 0.0022, 0.0022, 0.50, 5)):
        tex = bpy.data.textures.get(t_nm) or bpy.data.textures.new(t_nm, type=t_type); tex.noise_scale = float(n_sc)
        if hasattr(tex, "noise_depth"): tex.noise_depth = int(dep)
        md = snow_plug.modifiers.new(m_nm, "DISPLACE"); md.texture, md.texture_coords, md.strength, md.mid_level = tex, "LOCAL", float(strn), float(mid)
    for fr in sorted(set(range(575, 1065, 6)) | {575, 672, 816, 942, 1059, 1114, 1115, C.TOTAL_FRAMES}):
        p = max(0.03, C.cutaway_progress_at(float(fr))); rs = 0.48 + 0.52 * (p ** 0.70)
        snow_plug.scale = Vector((rs, p, rs)); snow_plug.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(snow_plug, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(snow_plug, [(575, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
    return snow_plug


def _build_bullet_nose_stress_burst(col: Any, C: Any, m_crack: Any, m_snow: Any) -> tuple[Any, list[Any], Any]:
    """Compact hairline glass-crack stress glints (ZERO twin V-horns!) + granular crushed-slush cap (+3..8mm ahead of nose)."""
    root = bpy.data.objects.new("Hero_P22_NoseStressRoot", None); col.objects.link(root)
    kfs = sorted(set(range(575, 1062, 6)) | {575, 576, 600, 672, 765, 816, 840, 942, 1059, 1114, C.TOTAL_FRAMES})
    for fr in kfs:
        p_s = 0.16 if fr <= 576 else (0.16 + 0.56 * C.smoothstep(576.0, 820.0, float(fr)) + 0.10 * C.smoothstep(820.0, 1059.0, float(fr)))
        root.location, root.scale = Vector((0.0, C.bullet_y_at(float(fr)), C.Z_LINE)), Vector((p_s, p_s, p_s))
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(root, "BEZIER", handle_type="AUTO_CLAMPED")
    rng, cracks = random.Random(237), []
    for k in range(10):
        az = 0.64 * math.pi + (0.72 * math.pi) * (k / 9.0) + rng.uniform(-0.07, 0.07)
        co = _finish_bm(col, f"Hero_P22_NoseCrack_{k:02d}", _make_jagged_fracture_sheet_bm(rng.uniform(0.0045, 0.0095), rng.uniform(0.0020, 0.0038), rng.uniform(0.0003, 0.0006), rng), [m_crack], smooth=False)
        co.parent, co.visible_shadow = root, False; r0 = rng.uniform(0.0024, 0.0044)
        co.location = Vector((min(-0.0018, r0 * math.cos(az)), rng.uniform(0.0040, 0.0085), r0 * math.sin(az) * 0.72))
        f_dir = Vector((math.cos(az) * rng.uniform(0.45, 0.88), rng.uniform(0.55, 0.92), math.sin(az) * rng.uniform(0.18, 0.42))).normalized()
        _orient_fracture(co, f_dir, rng.uniform(-0.85, 0.85))
        SA.keyframe_visibility(co, [(576, 1114)], total_frames=C.STACK_DROP_FRAME); cracks.append(co)

    # Granular crushed-slush compression cap hugging flattened copper nose (+3..8mm ahead along +Y travel axis!)
    bm_cap, n_r, n_s, cap_len, rings = bmesh.new(), 14, 28, 0.0084, []
    for ir in range(n_r):
        u = ir / float(n_r - 1)
        rad = (0.0114 * math.sin(math.pi * (0.14 + 0.84 * u)) + 0.0022 * (1.0 - u)) * (1.0 - 0.12 * u)
        rad = max(0.0012, rad)
        ring = []
        for si in range(n_s):
            a = math.tau * si / float(n_s)
            jag = 1.0 + 0.14 * math.sin(6.0 * a + 11.0 * u) + 0.09 * math.cos(9.0 * a - 8.0 * u)
            vx, vz = rad * jag * math.cos(a), rad * jag * math.sin(a)
            if vx > 0.0022: vx = 0.0022 + 0.18 * (vx - 0.0022)
            ring.append(bm_cap.verts.new((vx, -0.0005 + u * cap_len, vz)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for si in range(n_s): bm_cap.faces.new((r0[si], r0[(si + 1) % n_s], r1[(si + 1) % n_s], r1[si]))
    bm_cap.faces.new(list(reversed(rings[0]))); bm_cap.faces.new(rings[-1])
    cap = _finish_bm(col, "Hero_P22_NoseSlushCap", bm_cap, [m_snow], smooth=True)
    sub = cap.modifiers.new("Cap_Subsurf", "SUBSURF"); sub.levels = sub.render_levels = 2
    for m_nm, t_nm, t_type, n_sc, strn in (("Cap_VorDisp", "Tex_P22_CapVor", "VORONOI", 0.0028, 0.0020), ("Cap_CloudDisp", "Tex_P22_CapCloud", "CLOUDS", 0.0016, 0.0012)):
        tex = bpy.data.textures.get(t_nm) or bpy.data.textures.new(t_nm, type=t_type); tex.noise_scale = float(n_sc)
        md = cap.modifiers.new(m_nm, "DISPLACE"); md.texture, md.texture_coords, md.strength, md.mid_level = tex, "LOCAL", float(strn), 0.48
    for fr in kfs:
        ff = float(fr); mush, bsc = C.bullet_mushroom_at(ff), C.bullet_hero_scale_at(ff)
        nose_y = C.bullet_y_at(ff) + (0.5 * C.BULLET_LEN - 0.0034 * mush) * bsc
        cs = 0.25 + 0.75 * C.smoothstep(576.0, 810.0, ff)
        cap.location, cap.scale = Vector((0.0, nose_y, C.Z_LINE)), Vector((cs, 0.65 + 0.40 * cs, cs))
        cap.keyframe_insert("location", frame=fr); cap.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cap, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(cap, [(576, 1114)], total_frames=C.STACK_DROP_FRAME)
    return root, cracks, cap


def build_block24_and_cutaway(col: Any, C: Any, m_ice24: Any, m_ice_cut: Any, m_cut_deep: Any, m_snow: Any, m_crack: Any) -> dict[str, Any]:
    """24-inch optical block + crystal cutaway + gritty slush + flush-anchored glass fractures + leading nose slush cap."""
    block_intact = _finish_bm(col, "Hero_P22_IceBlock24_Intact", make_crystal_box_bm((0.0, 0.0, 0.0), (C.BLOCK24_W, C.BLOCK24_D, C.BLOCK24_H), 0.0040), [m_ice24], smooth=None, loc=(0.0, C.Y_BLOCK24_CTR, C.Z_LINE))
    for fr in sorted(set(range(417, 446)) | {450, 500, 574, 1115, C.TOTAL_FRAMES}):
        block_intact.location = Vector((0.0, C.Y_BLOCK24_CTR, C.block24_drop_z_at(float(fr)))); block_intact.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(block_intact, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(block_intact, [(417, 574), (1115, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    bm_c = make_crystal_box_bm((-0.0775, 0.0, 0.0), (0.145, C.BLOCK24_D, C.BLOCK24_H), 0.0030, mi=0, px_face_mi=1)
    hy, hz, bw_r, prev_e = 0.5 * C.BLOCK24_D, 0.5 * C.BLOCK24_H, 0.011, set(bm_c.edges)
    for loc_r, sz_r in (
        ((-0.0025, 0.0, hz - 0.5 * bw_r), (0.0050, C.BLOCK24_D, bw_r)), ((-0.0025, 0.0, -hz + 0.5 * bw_r), (0.0050, C.BLOCK24_D, bw_r)),
        ((-0.0025, hy - 0.5 * bw_r, 0.0), (0.0050, bw_r, C.BLOCK24_H - 2.0 * bw_r)),
        ((-0.0025, -hy + 0.5 * bw_r, 0.5 * (hz - bw_r + 0.022)), (0.0050, bw_r, (hz - bw_r) - 0.022)),
        ((-0.0025, -hy + 0.5 * bw_r, -0.5 * (hz - bw_r + 0.022)), (0.0050, bw_r, (hz - bw_r) - 0.022)),
    ):
        _add_box(bm_c, loc_r, sz_r, mi=0)
    bmesh.ops.bevel(bm_c, geom=[e for e in bm_c.edges if e not in prev_e], offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    block_cutaway = _finish_bm(col, "Hero_P22_IceBlock24_SolidHalf", bm_c, [m_ice_cut, m_cut_deep], smooth=None, loc=(0.0, C.Y_BLOCK24_CTR, C.Z_LINE))
    SA.keyframe_visibility(block_cutaway, [(575, 1114)], total_frames=C.STACK_DROP_FRAME)

    plug_root = bpy.data.objects.new("Hero_P22_HertzianSnowPlugRoot", None)
    plug_root.location = Vector((0.0, C.Y_BLOCK24_FRONT, C.Z_LINE)); col.objects.link(plug_root)
    y_len = C.Y_BULLET_STOP - C.Y_BLOCK24_FRONT
    snow_plug = _build_granular_slush_plug(col, C, plug_root, m_snow, y_len)

    # 28 compact translucent glass-crack cleavage planes deeply embedded inside slush core (ZERO detached shards or overhanging arches!)
    crack_fins, ice_chips, rng, rng_c = [], [], random.Random(224), random.Random(228)
    clusters = ((0.06, 0.18), (0.21, 0.36), (0.40, 0.55), (0.58, 0.72), (0.74, 0.81))
    for i in range(28):
        c0, c1 = clusters[i % len(clusters)]
        u_pos = rng.uniform(c0, c1)
        f_pass = int(round(575 + (1059 - 575) * (1.0 - (1.0 - u_pos) ** (1.0 / 1.90))))
        f_on = min(1058, f_pass + 16)  # Delay until wider slush body embeds root (ZERO detached floating shard at f=0810!)
        env, r_w, az, tier = math.sin(math.pi * max(0.08, min(0.92, u_pos))), _slush_radius_at(u_pos), rng.uniform(0.56 * math.pi, 1.44 * math.pi), i % 3
        ln = ((0.012 + 0.010 * env) if tier == 0 else ((0.009 + 0.007 * env) if tier == 1 else (0.006 + 0.005 * env))) * rng.uniform(0.82, 1.12)
        wd = ((0.0065 + 0.0035 * env) if tier == 0 else ((0.0050 + 0.0025 * env) if tier == 1 else (0.0038 + 0.0020 * env))) * rng.uniform(0.80, 1.12)
        y_sweep = rng.uniform(-0.34, 0.24)  # Tightly radial/rearward cleavage (ZERO forward overhanging arch at f=0885..0900!)
        f_dir = Vector((math.cos(az) * rng.uniform(0.55, 1.0), y_sweep, math.sin(az) * rng.uniform(0.52, 0.96))).normalized()
        fo = _finish_bm(col, f"Hero_P22_CrackFin_{i:02d}", _make_jagged_fracture_sheet_bm(ln, wd, rng.uniform(0.0005, 0.0011), rng), [m_crack], smooth=False)
        fo.parent, fo.visible_shadow = plug_root, False
        r_anc = min(0.0038, 0.30 * r_w)  # Deeply buried inside >=0.0065m slush core!
        fo.location = Vector((min(-0.0050, r_anc * math.cos(az)), u_pos * (y_len - 0.018), r_anc * math.sin(az)))
        _orient_fracture(fo, f_dir, rng.uniform(-1.1, 1.1))
        for fr, sc in ((f_on, 0.10), (min(C.TOTAL_FRAMES, f_on + 12), 1.0), (C.TOTAL_FRAMES, 1.0)):
            fo.scale = Vector((sc, sc, sc)); fo.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(fo, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(fo, [(f_on, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME); crack_fins.append(fo)

    # 44 crisp faceted crystalline ice granules seated DEEP FLUSH inside slush wall (ZERO detached mid-air chips!)
    for i in range(44):
        u_pos = 0.05 + 0.77 * rng_c.random()
        f_pass = int(round(575 + (1059 - 575) * (1.0 - (1.0 - u_pos) ** (1.0 / 1.90))))
        f_on = min(1058, f_pass + 14)
        r_w, az, sz = _slush_radius_at(u_pos), rng_c.uniform(0.48 * math.pi, 1.52 * math.pi), rng_c.uniform(0.0020, 0.0052)
        bm_ch = bmesh.new()
        bmesh.ops.convex_hull(bm_ch, input=[bm_ch.verts.new((rng_c.uniform(-0.45, 0.45) * sz, rng_c.uniform(-0.65, 0.65) * sz, rng_c.uniform(-0.48, 0.48) * sz)) for _ in range(12)])
        bmesh.ops.bevel(bm_ch, geom=list(bm_ch.edges), offset=0.00018, segments=1, affect="EDGES", clamp_overlap=True)
        ch = _finish_bm(col, f"Hero_P22_IceChip_{i:02d}", bm_ch, [m_crack if i % 2 == 0 else m_ice_cut], smooth=False)
        ch.parent, ch.visible_shadow = plug_root, False; r_chip = min(0.0052, r_w * rng_c.uniform(0.36, 0.62))
        ch.location = Vector((max(-0.011, min(-0.001, r_chip * math.cos(az))), u_pos * (y_len - 0.016), r_chip * math.sin(az)))
        ch.rotation_euler = Euler((rng_c.uniform(-math.pi, math.pi), rng_c.uniform(-math.pi, math.pi), rng_c.uniform(-math.pi, math.pi)), "XYZ")
        for fr, sc in ((f_on, 0.14), (min(C.TOTAL_FRAMES, f_on + 8), 1.0), (C.TOTAL_FRAMES, 1.0)):
            ch.scale = Vector((sc, sc, sc)); ch.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ch, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ch, [(f_on, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME); ice_chips.append(ch)

    nose_root, nose_cracks, nose_cap = _build_bullet_nose_stress_burst(col, C, m_crack, m_snow)
    spall2 = W4SET.build_shatter_debris_burst(col, "VFX_P22_Block24EntrySpall", (0.0, C.Y_BLOCK24_FRONT - 0.008, C.Z_LINE), 18, mat=m_ice_cut, f_impact=C.EV["teardown_start"], f_end=720, vel_dir=(0.0, -0.75, 0.25), spread=0.80, size_range=(0.004, 0.012), seed=225)
    return {"block24_intact": block_intact, "block24_cutaway": block_cutaway, "snow_plug_root": plug_root,
            "snow_plug": snow_plug, "crack_fins": crack_fins, "ice_chips": ice_chips,
            "nose_stress_root": nose_root, "nose_cracks": nose_cracks, "nose_slush_cap": nose_cap, "entry_spall2": spall2}
