"""hero_c4_detonation_vfx.py — Cap Spark, 8,092 m/s Shockwave, 3-Shell Fireball, Wilson Edge & Sheared I-Beam (<= 350 lines)."""
from __future__ import annotations
import math
from pathlib import Path
from typing import Any
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import cc0_assets as cc0, c4_contract as C, c4_env, studio_animation as SA
ASSETS_DIR, VEC3 = Path(__file__).resolve().parent.parent / "assets", tuple[float, float, float]


def _key_val(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    if mat and mat.use_nodes and mat.node_tree:
        n = mat.node_tree.nodes.get(node_name)
        if n is not None:
            sock = n.outputs[0]
            for f, v in pairs:
                sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(f))


def _mesh_from_bm(col: Any, name: str, bm: Any, mat_list: list[Any], smooth: bool = True, parent: Any = None, loc: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.location = Vector(loc)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_point_light(col: Any, name: str, loc: VEC3, color: VEC3, soft_r: float, parent: Any) -> tuple[Any, Any]:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = color, soft_r, 0.0
    obj = bpy.data.objects.new(name, ld); obj.parent, obj.location = parent, Vector(loc)
    col.objects.link(obj)
    return obj, ld


def _build_cap_spark_and_shockwave(col: Any, mats: dict[str, Any], root: Any, shock_root: Any = None) -> dict[str, Any]:
    """Beat 3B electric blasting-cap spark flash + razor-sharp 8,092 m/s shockwave front (`<= 2.0 W` light)."""
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=0.0052)
    for v in bm_sp.verts:
        v.co *= 1.0 + 0.34 * math.sin(v.co.x * 520.0) * math.cos(v.co.z * 480.0)
    for k in range(6):
        th, ph = k * (math.pi / 3.0) + 0.25, 0.45 * math.sin(k * 1.9)
        d = Vector((math.cos(th) * math.cos(ph), math.sin(ph) * 0.5, math.sin(th) * math.cos(ph))).normalized()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=8, radius1=0.0011, radius2=0.0002, depth=0.015, matrix=Matrix.Translation(d * 0.0085) @ d.to_track_quat("Z", "X").to_matrix().to_4x4())
    spark = _mesh_from_bm(col, "VFX_Cap_Spark_Flash", bm_sp, [mats.get("cap_spark_flash")], True, root, (C.BLASTING_CAP_POS[0], -0.002, 0.946))
    sp_l_obj, sp_ld = _make_point_light(col, "Light_C4_Cap_Spark", (C.BLASTING_CAP_POS[0], -0.008, 0.946), (0.62, 0.92, 1.0), 0.015, root)

    sp_vals: list[tuple[int, float]] = []
    for f in sorted(set(list(range(914, 1008, 3)) + [914, 919, 924, 967, 1006])):
        g = C.molecular_cutaway_state(float(f))["spark_glow"]
        sc = 0.08 + 1.35 * g
        spark.scale, spark.rotation_euler = (sc, sc, sc), Euler((f * 0.14, f * 0.11, f * 0.19), "XYZ")
        spark.keyframe_insert("scale", frame=f); spark.keyframe_insert("rotation_euler", frame=f)
        sp_ld.energy = 4.0 * g; sp_ld.keyframe_insert("energy", frame=f)
        sp_vals.append((f, 20.0 * g))
    _key_val(mats.get("cap_spark_flash"), "Spark_Flash_Strength", [(1, 0.0), *sp_vals, (1010, 0.0)])
    SA.keyframe_visibility(spark, [(914, 1006)], C.TOTAL_FRAMES)

    bm_sw = bmesh.new()
    ny, nz = 24, 24
    grid = [[bm_sw.verts.new((0.0065 * max(0.0, 1.0 - 0.55 * (((-0.015 + 0.025 * iy / ny) / 0.015) ** 2 + ((-0.0108 + 0.0216 * iz / nz) / 0.0115) ** 2)) + 0.0010 * math.sin((-0.0108 + 0.0216 * iz / nz) * 340.0 + (-0.015 + 0.025 * iy / ny) * 260.0), -0.015 + 0.025 * iy / ny, -0.0108 + 0.0216 * iz / nz)) for iz in range(nz + 1)] for iy in range(ny + 1)]
    for iy in range(ny):
        for iz in range(nz):
            bm_sw.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1]))
    shock = _mesh_from_bm(col, "VFX_Shockwave_8092_Front", bm_sw, [mats.get("shockwave_8092_front")], True, root, (C.BLASTING_CAP_POS[0], 0.0, 0.9425))
    sh_l_obj, sh_ld = _make_point_light(col, "Light_C4_Shock_Wave", (C.BLASTING_CAP_POS[0], -0.012, 0.9425), (0.55, 0.88, 1.0), 0.018, root)

    if shock_root is not None:
        shock_root.location = Vector((-0.030, 0.0, 0.9425))
        shock_root.keyframe_insert("location", frame=1); shock_root.keyframe_insert("location", frame=965)
    sh_str, sh_ph = [(1, 0.0), (965, 0.0)], [(965, 0.0)]
    for f in sorted(set(list(range(966, 1338, 4)) + [967, 974, 1128, 1176, 1262, 1336])):
        st = C.molecular_cutaway_state(float(f))
        fx = min(0.118, st["shock_front_x"])
        env = C.smoothstep(966.0, 976.0, float(f)) * (1.0 - C.smoothstep(1306.0, 1336.0, float(f)))
        shock.location, shock.scale = Vector((fx, 0.0, 0.9425)), (0.72 + 0.45 * env, 0.85 + 0.15 * env, 0.85 + 0.15 * env)
        shock.keyframe_insert("location", frame=f); shock.keyframe_insert("scale", frame=f)
        if shock_root is not None:
            shock_root.location = Vector((fx, 0.0, 0.9425)); shock_root.keyframe_insert("location", frame=f)
        sh_l_obj.location = Vector((fx, -0.014, 0.9425)); sh_l_obj.keyframe_insert("location", frame=f)
        sh_ld.energy = 1.6 * env; sh_ld.keyframe_insert("energy", frame=f)
        sh_str.append((f, 21.0 * env))
        sh_ph.append((f, (f - 966.0) * 0.045))
    sh_ld.energy = 0.0
    sh_ld.keyframe_insert("energy", frame=1338)
    _key_val(mats.get("shockwave_8092_front"), "Shock_Front_Strength", sh_str + [(1338, 0.0)])
    _key_val(mats.get("shockwave_8092_front"), "Shock_Wave_Phase", sh_ph)
    SA.keyframe_visibility(shock, [(966, 1336)], C.TOTAL_FRAMES)
    return {"spark": spark, "spark_light": sp_l_obj, "shockwave": shock, "shock_light": sh_l_obj}


def _build_detonation_fireball_and_rings(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Beat 4 3-shell feathered fireball + razor-thin ice-white Wilson shock dome (Opacity <= 0.10) + low ground dust wave."""
    import hero_c4_aftermath as AFT

    fb_info = AFT.build_three_layer_fireball(col, mats, root)

    # Razor-thin hemispherical Wilson shock-front shell (Fresnel^4.2 grazing edge only -> ZERO milky grey fill!)
    bm_mr = bmesh.new()
    r_segs, p_segs = 84, 22
    mr_grid = []
    for ir in range(r_segs):
        a = 2.0 * math.pi * ir / float(r_segs)
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for ip in range(p_segs + 1):
            u = ip / float(p_segs)
            phi = 0.02 + u * (math.pi * 0.47)
            rip = 1.0 + 0.007 * math.sin(a * 9.0 + u * 8.0) * math.cos(phi)
            rad = math.cos(phi) * rip
            ring.append(bm_mr.verts.new((rad * ca, rad * sa, math.sin(phi) * rip)))
        mr_grid.append(ring)
    for ir in range(r_segs):
        ir2 = (ir + 1) % r_segs
        for ip in range(p_segs):
            bm_mr.faces.new((mr_grid[ir][ip], mr_grid[ir2][ip], mr_grid[ir2][ip + 1], mr_grid[ir][ip + 1]))
    mach_ring = _mesh_from_bm(col, "VFX_Mach_Blast_Ring", bm_mr, [mats.get("mach_blast_ring")], True, root, (0.0, 0.14, 0.04))

    # Low rolling toroidal ground shockwave dust wave hugging concrete pad (Z <= 0.85m, never crosses sky!)
    bm_du = bmesh.new()
    d_segs, dp_segs = 56, 16
    for r_base, r_tube, h_mul, ph in ((0.86, 0.38, 0.34, 0.0), (0.58, 0.26, 0.24, 1.4)):
        du_grid = []
        for ir in range(d_segs):
            a = 2.0 * math.pi * ir / float(d_segs)
            ca, sa = math.cos(a), math.sin(a)
            ring = []
            for ip in range(dp_segs + 1):
                u = ip / float(dp_segs)
                th = u * math.pi
                billow = 1.0 + 0.14 * math.sin(a * 6.0 + u * 5.0 + ph) * math.sin(th)
                rad = (r_base + r_tube * math.cos(th)) * billow
                ring.append(bm_du.verts.new((rad * ca, rad * sa, 0.02 + h_mul * math.sin(th) * billow)))
            du_grid.append(ring)
        for ir in range(d_segs):
            ir2 = (ir + 1) % d_segs
            for ip in range(dp_segs):
                bm_du.faces.new((du_grid[ir][ip], du_grid[ir2][ip], du_grid[ir2][ip + 1], du_grid[ir][ip + 1]))
    dust_plume = _mesh_from_bm(col, "VFX_Blast_Dust_Plume", bm_du, [mats.get("blast_dust_plume")], True, root, (0.0, 0.14, 0.02))

    mr_op, du_op = [(1362, 0.0)], [(1362, 0.0)]
    for f in sorted(set(list(range(1363, 1681, 4)) + [1363, 1368, 1380, 1390, 1392, 1393, 1398, 1455, 1456, 1459, 1460, 1495, 1548, 1680])):
        st = C.detonation_and_ibeam_state(float(f))
        dt = (f - C.EV["c4_detonation_boom"]) / float(C.FPS)
        r_mr, op_mr = st["condensation_r"] * 1.12, st["condensation_op"]
        mach_ring.scale = (r_mr, r_mr * 0.94, r_mr * 0.96)
        mach_ring.keyframe_insert("scale", frame=f)
        mr_fade = 1.0 - C.smoothstep(1380.0, 1392.0, float(f))
        mr_op.append((f, min(0.10, 0.16 * op_mr) * mr_fade if f <= 1392 else 0.0))

        r_du = 0.62 + 3.45 * (max(0.0, dt) ** 0.66)
        dust_plume.scale = (r_du, r_du * 0.90, 0.42 + 0.46 * min(1.0, dt * 0.55))
        dust_plume.keyframe_insert("scale", frame=f)
        du_op.append((f, 0.20 * C.smoothstep(1455.0, 1515.0, float(f)) * math.exp(-dt * 0.24) * (1.0 - 0.42 * C.smoothstep(1500.0, 1680.0, float(f)))))

    _key_val(mats.get("mach_blast_ring"), "Blast_Ring_Opacity", mr_op)
    _key_val(mats.get("blast_dust_plume"), "Dust_Opacity", du_op)
    SA.keyframe_visibility(mach_ring, [(C.EV["c4_detonation_boom"], 1392)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(dust_plume, [(1455, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return {**fb_info, "mach_ring": mach_ring, "dust_plume": dust_plume}


def _split_ibeam_half(src_mesh: Any, col: Any, name: str, keep_sign: float, mats: dict[str, Any], root: Any) -> Any:
    """Shear `steel_ibeam_target.glb` with ragged torn molten-amber bevel edges (zero concave-bay bridging)."""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    for f in bm.faces:
        f.material_index = 0
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res = bmesh.ops.bisect_plane(
        bm, geom=geom, plane_co=(keep_sign * 0.015, 0.0, 0.0), plane_no=(-keep_sign, 0.0, 0.0),
        clear_outer=True, clear_inner=False,
    )
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
    if cut_edges:
        filled = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=cut_edges)
        for g in filled.get("geom", ()):
            if isinstance(g, bmesh.types.BMFace) and g.is_valid:
                g.material_index = 1
    bad = [f for f in bm.faces if f.material_index == 1 and 0.04 < f.calc_center_median().z < 0.18 and abs(f.calc_center_median().y) > 0.014]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
    cap_edges = [e for e in bm.edges if e.is_valid and any(f.material_index == 1 for f in e.link_faces)]
    if cap_edges:
        bmesh.ops.subdivide_edges(bm, edges=cap_edges, cuts=2, use_grid_fill=False)
    cap_faces = [f for f in bm.faces if f.is_valid and f.material_index == 1]
    if cap_faces:
        ext = bmesh.ops.extrude_face_region(bm, geom=cap_faces)
        ext_verts = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert) and g.is_valid]
        for g in ext["geom"]:
            if isinstance(g, bmesh.types.BMFace) and g.is_valid:
                g.material_index = 1
        for v in ext_verts:
            z, y = v.co.z, v.co.y
            jag = 0.0040 * math.sin(z * 82.0 + y * 98.0 + keep_sign) + 0.0024 * math.cos(z * 168.0 - y * 135.0)
            nx = v.co.x - keep_sign * (0.0095 + jag)
            v.co.x = keep_sign * max(0.0022, nx * keep_sign)
            if z < 0.036 or z > 0.184:
                v.co.y += (0.0032 if y >= 0.0 else -0.0032) * (0.6 + 0.4 * math.sin(z * 90.0))
                v.co.z += (0.0026 if z > 0.184 else -0.0022) * (0.5 + 0.5 * math.cos(y * 110.0))
    bm.normal_update()
    for f in bm.faces:
        if f.material_index == 1 and (f.normal.x * (-keep_sign)) < 0.0:
            f.normal_flip()
    return _mesh_from_bm(col, name, bm, [mats.get("ibeam_rusted_steel"), mats.get("ibeam_sheared_hot_edge")], False, root)


def _ibeam_pose_at(rest: Vector, f: float) -> tuple[Vector, Euler, Vector, Euler]:
    """Asymmetric I-beam flight: Left blasts high-left with ~6 m/s + tumble across 1547..1549; Right gouges pad."""
    ff = float(f)
    u = C.clamp(C.detonation_and_ibeam_state(ff)["ibeam_shear_m"] / 1.38, 0.0, 1.0)
    k = u / C.clamp(C.detonation_and_ibeam_state(1548.0)["ibeam_shear_m"] / 1.38, 0.1, 1.0)
    k_g, crack, u_early = min(1.0, k), 0.025 * C.smoothstep(1372.0, 1480.0, ff), 0.16 * C.smoothstep(1364.0, 1412.0, ff)
    if ff <= 1548.0:
        tb = max(0.0, (ff - 1518.0) / 30.0)
        kl, kr = u_early + 0.84 * (tb ** 1.75), u_early + 0.84 * (tb ** 2.25)
        l_loc = rest + Vector((-(0.0015 + crack + 1.24 * kl), -1.28 * kl, 0.92 * kl))
        l_rot = Euler((math.radians(28.0 * kr), math.radians(66.0 * kr), math.radians(-42.0 * kr)), "XYZ")
    else:
        dfp, v_s, w_s = ff - 1548.0, 0.84 * 1.75 / 30.0, 0.84 * 2.25 / 30.0
        l_loc = rest + Vector((-(0.0265 + 1.24 * (1.0 + v_s * dfp)), -1.28 * (1.0 + v_s * dfp), max(-rest.z + 0.24, 0.92 * (1.0 + v_s * dfp) - 0.5 * (5.8 / 3600.0) * dfp * dfp)))
        l_rot = Euler((math.radians(28.0 * (1.0 + w_s * dfp)), math.radians(66.0 * (1.0 + w_s * dfp)), math.radians(-42.0 * (1.0 + w_s * dfp))), "XYZ")
    r_loc = Vector((rest.x + 0.0015 + crack + 1.16 * k, rest.y - 1.88 * k, max(0.24, rest.z + 0.44 * math.sin(math.pi * k_g) - 0.88 * (k_g ** 1.35))))
    r_rot = Euler((math.radians(-22.0 * k_g), math.radians(46.0 * k_g), math.radians(34.0 * k_g)), "XYZ")
    return l_loc, l_rot, r_loc, r_rot


def _build_sheared_ibeam_and_sparks(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Intact I-beam `f=1..1362` -> closer dramatic halves + gouge dust + 84 razor-thin needle ember streaks."""
    tmp_root = cc0.import_3d_asset(ASSETS_DIR / "steel_ibeam_target.glb", root_name="_Tmp_IBeam_Src", collection=col, ground_z0=True)
    src_obj = next((o for o in [tmp_root, *tmp_root.children_recursive] if o.type == "MESH" and o.data is not None), None)
    if src_obj is None: raise RuntimeError("steel_ibeam_target.glb contained no mesh")
    me_src = src_obj.data.copy()
    me_src.transform(tmp_root.matrix_world.inverted() @ src_obj.matrix_world)
    for o in [tmp_root, *list(tmp_root.children_recursive)]: bpy.data.objects.remove(o, do_unlink=True)
    rest = Vector((c4_env.IBEAM_REST_POS[0], c4_env.IBEAM_REST_POS[1], c4_env.IBEAM_REST_POS[2] + 0.0015))
    bm_int = bmesh.new(); bm_int.from_mesh(me_src)
    intact = _mesh_from_bm(col, "Hero_IBeam_Intact", bm_int, [mats.get("ibeam_rusted_steel")], False, root, tuple(rest))
    left = _split_ibeam_half(me_src, col, "Hero_IBeam_Left", -1.0, mats, root)
    right = _split_ibeam_half(me_src, col, "Hero_IBeam_Right", +1.0, mats, root)
    bpy.data.meshes.remove(me_src, do_unlink=True)
    SA.keyframe_visibility(intact, [(1, C.EV["c4_detonation_boom"] - 1)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(left, [(C.EV["c4_detonation_boom"], C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(right, [(C.EV["c4_detonation_boom"], C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    for f in sorted(set([1, 1362, 1363, 1372] + list(range(1376, 1681, 4)) + [1495, 1545, 1546, 1547, 1548, 1549, 1550, 1551, 1680])):
        l_loc, l_rot, r_loc, r_rot = _ibeam_pose_at(rest, float(f))
        left.location, left.rotation_euler, right.location, right.rotation_euler = l_loc, l_rot, r_loc, r_rot
        for obj in (left, right): obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
    _key_val(mats.get("ibeam_sheared_hot_edge"), "Shear_Heat", [(1, 0.0), (1362, 0.0), (1376, 12.0), (1495, 24.0), (1548, 22.0), (1680, 11.0)])

    # Grounded concrete gouge dust puff erupting where Hero_IBeam_Right slams into foreground pad
    bm_gd = bmesh.new(); bmesh.ops.create_icosphere(bm_gd, subdivisions=3, radius=0.38)
    for v in bm_gd.verts:
        v.co = Vector((v.co.x * 1.45, v.co.y * 1.15, max(0.02, (v.co.z + 0.30) * 0.65) * (1.0 + 0.22 * math.sin(v.co.x * 9.0 + v.co.y * 8.0))))
    gouge_dust = _mesh_from_bm(col, "VFX_IBeam_Gouge_Dust", bm_gd, [mats.get("blast_dust_plume")], True, root, (1.06, -1.62, 0.02))
    for f in (1516, 1526, 1540, 1548, 1575, 1620, 1680):
        ug = C.smoothstep(1516.0, 1600.0, float(f))
        gouge_dust.scale = (0.35 + 1.35 * ug, 0.35 + 1.15 * ug, 0.28 + 0.95 * ug)
        gouge_dust.rotation_euler = Euler((0.0, 0.0, 0.45 * ug), "XYZ")
        gouge_dust.keyframe_insert("scale", frame=f); gouge_dust.keyframe_insert("rotation_euler", frame=f)
    SA.keyframe_visibility(gouge_dust, [(1516, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)

    # Razor-thin needle-fine hot-amber/orange ballistic ember streaks (radius1=0.0018, radius2=0.0003, depth=0.045..0.085)
    sparks: list[Any] = []
    origin = Vector((0.0, c4_env.IBEAM_REST_POS[1], c4_env.IBEAM_REST_POS[2] + 0.115))
    gouge_pt = Vector((1.06, -1.62, 0.07))
    bm_proto, bm_sl = bmesh.new(), bmesh.new()
    bmesh.ops.create_cone(bm_proto, cap_ends=True, cap_tris=False, segments=6, radius1=0.0018, radius2=0.0003, depth=0.064)
    bmesh.ops.create_cone(bm_sl, cap_ends=True, cap_tris=False, segments=6, radius1=0.0019, radius2=0.0003, depth=0.056)
    me_sp, me_sl = bpy.data.meshes.new("VFX_IBeam_Spark_Proto"), bpy.data.meshes.new("VFX_IBeam_MoltenSlag_Proto")
    for me, bm_p in ((me_sp, bm_proto), (me_sl, bm_sl)):
        if mats.get("ibeam_shear_sparks") is not None:
            me.materials.append(mats["ibeam_shear_sparks"])
        bm_p.to_mesh(me); bm_p.free()

    for idx in range(84):
        is_gouge, is_slag = idx >= 60, 36 <= idx < 60
        nm = f"VFX_IBeam_Gouge_Spark_{idx-60:02d}" if is_gouge else (f"VFX_IBeam_Molten_Slag_{idx-36:02d}" if is_slag else f"VFX_IBeam_Shear_Spark_{idx:02d}")
        sp = bpy.data.objects.new(nm, me_sl if (is_slag or is_gouge) else me_sp)
        sp.parent = root; col.objects.link(sp)
        if is_gouge:
            f0 = 1520 + (idx - 60) * 2
            f1 = min(C.TOTAL_FRAMES, f0 + 58)
            o_pt = gouge_pt + Vector((0.08 * math.cos(idx * 2.1), 0.08 * math.sin(idx * 1.7), 0.0))
            ang, spd = -math.pi * 0.9 + ((idx - 60) / 24.0) * math.pi * 1.6, 1.8 + (idx % 6) * 0.48
            vx, vy, vz = spd * math.cos(ang), spd * math.sin(ang) * 0.65 - 0.35, 1.35 + (idx % 5) * 0.42
        elif is_slag:
            side_r = (idx % 2 == 1)
            f0 = 1492 + ((idx - 36) % 12) * 5
            f1 = min(C.TOTAL_FRAMES, f0 + 82)
            l_loc, l_rot, r_loc, r_rot = _ibeam_pose_at(rest, float(f0))
            base_loc, base_rot = (r_loc, r_rot) if side_r else (l_loc, l_rot)
            o_pt = base_loc + (base_rot.to_matrix() @ Vector((0.02 if side_r else -0.02, 0.02 * math.sin(idx), 0.05 + 0.12 * ((idx % 4) / 3.0))))
            vx, vy, vz = (0.85 if side_r else -1.05) * (0.45 + 0.14 * (idx % 5)), (-0.32 if side_r else -0.12) + 0.22 * math.sin(idx * 1.7), (0.55 if side_r else 0.85) + 0.24 * (idx % 3)
        else:
            f0 = (C.EV["c4_detonation_boom"] + 5 + (idx % 12) * 2) if idx < 22 else (C.EV["steel_beam_shear"] - 14 + (idx % 14) * 2)
            f1 = min(C.TOTAL_FRAMES, f0 + 86)
            o_pt = origin
            ang, spd = (idx * 2.39996) % (2.0 * math.pi), 2.8 + (idx % 7) * 0.62
            vx, vy, vz = spd * math.cos(ang), 0.52 * spd * math.sin(ang) + 0.45, 1.65 + (idx % 5) * 0.58
        len_mul = 0.72 + 0.58 * ((idx % 5) / 4.0)  # depth 0.045..0.085m
        for f in range(f0, f1 + 1, 6):
            t = (f - f0) / float(C.FPS)
            sp.location = Vector((o_pt.x + vx * t, o_pt.y + vy * t, max(0.03, o_pt.z + vz * t - 4.80 * t * t)))
            vel = Vector((vx, vy, vz - 9.60 * t))
            if vel.length > 1e-4:
                sp.rotation_euler = vel.normalized().to_track_quat("Z", "X").to_euler("XYZ")
            sc = 1.0 - 0.40 * C.clamp((f - f0) / float(f1 - f0 + 1), 0.0, 1.0)
            sp.scale = (sc, sc, sc * len_mul)
            sp.keyframe_insert("location", frame=f); sp.keyframe_insert("rotation_euler", frame=f); sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(f0, f1)], C.TOTAL_FRAMES)
        sparks.append(sp)
    return {"ibeam_intact": intact, "ibeam_left": left, "ibeam_right": right, "gouge_dust": gouge_dust, "sparks": sparks}


def build_c4_detonation_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None, env_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble Beat 3B cap spark & shockwave + Beat 4 3-shell blast, ice-white Wilson edge, torn I-beam & 96 chunks."""
    import hero_c4_aftermath as AFT

    root = bpy.data.objects.new("Hero_C4_Detonation_VFX_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.10
    col.objects.link(root)

    shk_root = (local_roots or {}).get("shockwave")
    cap_vfx = _build_cap_spark_and_shockwave(col, mats, root, shk_root)
    det_vfx = _build_detonation_fireball_and_rings(col, mats, root)
    ibeam_vfx = _build_sheared_ibeam_and_sparks(col, mats, root)
    debris = AFT.animate_aftermath_destruction(col, mats, root, env_info)
    print(f"[Hero_C4_Detonation_VFX] Built 3-shell blast + Wilson edge + torn I-beam + {len(ibeam_vfx['sparks'])} needle embers + {len(debris)} debris.", flush=True)
    return {"root": root, **cap_vfx, **det_vfx, **ibeam_vfx, "debris": debris}
