"""p26_diamond_optics.py — S3-26 Icy-White Dispersive Diamond, Light-Linked Sparkles, {111} Wedges & Octahedral Shards (<= 330L)."""
from __future__ import annotations

import math, random
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]


def _bm_finish(col: Any, name: str, bm: Any, mats: Sequence[Any], smooth: bool = False, loc: Sequence[float] = (0.0, 0.0, 0.0)) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob); return ob


def build_p26_diamond_mat(name: str, ref_obj: Any = None, *, abbe: float = 34.0) -> Any:
    """Water-white Cauchy dispersive diamond (IOR 2.417, Abbe=34.0, Rough=0.004, shadow+deep-TIR safe, zero black extinction)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    W4SH._set(bsdf, **{"Base Color": (0.998, 0.999, 1.0, 1.0), "Metallic": 0.0, "IOR": 2.417, "Transmission Weight": 1.0,
                       "Roughness": 0.004, "Specular IOR Level": 1.0, "Coat Weight": 0.25, "Coat Roughness": 0.003, "Coat IOR": 2.417, "Thin Wall": False})
    nt.links.new(W4SH._bump(nt, W4SH._noise(nt, vec, 220.0, 3.0, 0.45), 0.004, 0.00004), bsdf.inputs["Normal"])
    if "Transmission Dispersion Scale" in bsdf.inputs:
        W4SH._set(bsdf, **{"Transmission Dispersion Scale": 1.0, "Transmission Dispersion Abbe Number": float(abbe)})
        surf = bsdf.outputs["BSDF"]
    else:
        gs = []
        for col_c, ior_c in (((1.0, 0.0, 0.0, 1.0), 2.405), ((0.0, 1.0, 0.0, 1.0), 2.417), ((0.0, 0.0, 1.0, 1.0), 2.454)):
            g = nt.nodes.new("ShaderNodeBsdfGlass")
            g.inputs["Color"].default_value, g.inputs["Roughness"].default_value, g.inputs["IOR"].default_value = col_c, 0.004, ior_c
            gs.append(g.outputs["BSDF"])
        a1, a2, mx_c = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(gs[0], a1.inputs[0]); nt.links.new(gs[1], a1.inputs[1]); nt.links.new(a1.outputs["Shader"], a2.inputs[0]); nt.links.new(gs[2], a2.inputs[1])
        mx_c.inputs["Fac"].default_value = 0.20; nt.links.new(a2.outputs["Shader"], mx_c.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_c.inputs[2]); surf = mx_c.outputs["Shader"]
    W4SH._shadow_tir_bypass(nt, out, surf, (0.985, 0.994, 1.0), max_trans_depth=11)
    return mat


def build_p26_cleavage_facet_mat(name: str, ref_obj: Any = None) -> Any:
    """Pure icy-white transparent dispersive {111} cleavage facet shader (Trans=1.0, Rough=0.006, ZERO milky diffuse wax!)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 42.0, 0.6, 2.0
    nt.links.new(vec, wv.inputs["Vector"]); nt.links.new(W4SH._bump(nt, wv.outputs["Factor"], 0.015, 0.00004), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{"Base Color": (0.996, 0.998, 1.0, 1.0), "Metallic": 0.0, "IOR": 2.417, "Transmission Weight": 1.0,
                       "Roughness": 0.006, "Specular IOR Level": 1.0, "Coat Weight": 0.30, "Coat Roughness": 0.004, "Coat IOR": 2.417, "Emission Strength": 0.0, "Thin Wall": False})
    if "Transmission Dispersion Scale" in bsdf.inputs:
        W4SH._set(bsdf, **{"Transmission Dispersion Scale": 1.0, "Transmission Dispersion Abbe Number": 34.0})
    W4SH._shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.99, 0.996, 1.0), max_trans_depth=12)
    return mat


def build_p26_crystal_dust_mat(name: str, ref_obj: Any = None) -> Any:
    """Sparkling refractive icy-white crystal micro-dust (pure dispersion + subtle Fresnel glint, zero muddy confetti)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    nt.links.new(W4SH._mix_rgb(nt, W4SH._noise(nt, vec, 120.0, 3.0, 0.50), (0.90, 0.96, 1.0), (1.0, 0.98, 0.95)), bsdf.inputs["Base Color"])
    W4SH._set(bsdf, **{"Metallic": 0.0, "IOR": 2.417, "Transmission Weight": 0.96, "Roughness": 0.006,
                       "Specular IOR Level": 1.0, "Coat Weight": 0.40, "Coat Roughness": 0.004, "Emission Color": (0.94, 0.98, 1.0, 1.0)})
    nt.links.new(W4SH._mr(nt, lw.outputs["Fresnel"], 0.55, 0.98, 0.0, 1.15, smooth=True), bsdf.inputs["Emission Strength"])
    W4SH._shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.99, 0.996, 1.0), max_trans_depth=6)
    return mat


def build_diamond_bm(R: float, micro_bevel: bool = True) -> Any:
    """57-facet Tolkowsky Round Brilliant diamond bmesh with crisp facet micro-bevel for icy specular glints."""
    bm = bmesh.new()
    ring = lambda n, r, z, ph=0.0: [bm.verts.new((r * math.cos(math.tau * i / n + ph), r * math.sin(math.tau * i / n + ph), z)) for i in range(n)]
    vt = ring(8, 0.56 * R, 0.324 * R)
    vs = ring(8, 0.78 * R, 0.185 * R, math.pi / 8)
    vgu, vgl = ring(16, R, 0.020 * R), ring(16, R, -0.020 * R)
    vp = ring(8, 0.76 * R, -0.220 * R, math.pi / 8)
    vc = bm.verts.new((0.0, 0.0, -0.862 * R))
    bm.faces.new(vt)
    for i in range(8):
        j, g0, g1, g2 = (i + 1) % 8, 2 * i, 2 * i + 1, (2 * i + 2) % 16
        for f in (
            (vt[i], vs[i], vt[j]), (vt[i], vgu[g0], vs[i]), (vt[j], vs[i], vgu[g2]),
            (vs[i], vgu[g0], vgu[g1]), (vs[i], vgu[g1], vgu[g2]),
            (vgl[g0], vp[i], vgl[g1]), (vgl[g1], vp[i], vgl[g2]),
            (vgl[g0], vc, vp[i]), (vp[i], vc, vgl[g2]),
        ):
            bm.faces.new(f)
    for i in range(16):
        bm.faces.new((vgu[i], vgl[i], vgl[(i + 1) % 16], vgu[(i + 1) % 16]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if micro_bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(0.00014, R * 0.0045), segments=1, affect="EDGES", clamp_overlap=True)
    return bm


def _bisect_solid(bm: Any, plane_co: Sequence[float], plane_no: Sequence[float], clear_outer: bool = True, clear_inner: bool = False, cut_mi: int = 1) -> None:
    prev_f = set(bm.faces)
    res = bmesh.ops.bisect_plane(
        bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        plane_co=Vector(plane_co), plane_no=Vector(plane_no).normalized(),
        clear_outer=clear_outer, clear_inner=clear_inner,
    )
    cut_edges = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    for f in bm.faces:
        if f not in prev_f:
            f.material_index = int(cut_mi)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def build_hero_diamond_with_crack(col: Any, name: str, R: float, m_dia: Any, m_cleave: Any, loc: Sequence[float]) -> tuple[Any, Any]:
    """Build intact Tolkowsky diamond + subtle non-emissive internal {111} crack facet (hidden until exact f=132+ contact!)."""
    ob = _bm_finish(col, name, build_diamond_bm(R, micro_bevel=True), [m_dia], smooth=False, loc=loc)
    bmc, a111 = bmesh.new(), math.radians(54.7356)
    pts = [
        ((0.46 * R) * math.cos(t), (0.42 * R) * math.sin(t) * math.cos(a111), (0.42 * R) * math.sin(t) * math.sin(a111) - 0.14 * R)
        for k in range(10) for t in (math.tau * k / 10.0,)
    ]
    bmc.faces.new([bmc.verts.new(p) for p in pts])
    bmesh.ops.solidify(bmc, geom=list(bmc.faces), thickness=0.00022)
    cl_ob = _bm_finish(col, f"{name}_Crack111", bmc, [m_cleave], smooth=False, loc=(0.0, 0.0, 0.0))
    cl_ob.parent, cl_ob.visible_shadow = ob, False
    return ob, cl_ob


def build_p26_cleavage_cutaway(col: Any, C: Any, m_dia: Any, m_cleave: Any) -> list[Any]:
    """Pure icy-white transparent dispersive cutaway: Mat_P26_HeroDiamond on all facets + 4 {111} wedges strictly <= crown Z!"""
    del m_cleave
    objs: list[Any] = []
    # 1. Diamond #1 half-section (visible 577..605 until bullet punches straight through at f=606!)
    bm1 = build_diamond_bm(C.DIAMOND1_RAD, micro_bevel=False)
    _bisect_solid(bm1, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), clear_outer=True, cut_mi=0)
    d1_cut = _bm_finish(col, "Prop_P26_Diamond1_Cutaway", bm1, [m_dia], smooth=False, loc=C.DIAMOND1_POS)
    SA.keyframe_visibility(d1_cut, [(577, 605)], total_frames=C.STACK_DROP_FRAME)
    objs.append(d1_cut)

    # 2. Diamond #2 Front +X Slice (smoothly peels open f=577..608 on "Slice the gem open"!)
    base_p = Vector(C.DIAMOND2_POS)
    crown_z_max = float(C.DIAMOND2_POS[2] + 0.324 * C.DIAMOND2_RAD - 0.00012)
    bm_fr = build_diamond_bm(C.DIAMOND2_RAD, micro_bevel=False)
    _bisect_solid(bm_fr, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), clear_outer=False, clear_inner=True, cut_mi=0)
    d2_fr = _bm_finish(col, "Prop_P26_Diamond2_FrontSlice", bm_fr, [m_dia], smooth=False, loc=base_p)
    for fr in (577, 586, 598, 608):
        u = SA.smoothstep(577.0, 608.0, float(fr))
        d2_fr.location = base_p + Vector((0.055 * u, -0.015 * u, 0.014 * u))
        d2_fr.rotation_euler = Euler((0.0, math.radians(-18.0 * u), math.radians(14.0 * u)), "XYZ")
        d2_fr.keyframe_insert("location", frame=fr); d2_fr.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(d2_fr, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(d2_fr, [(577, 608)], total_frames=C.STACK_DROP_FRAME)
    objs.append(d2_fr)

    # 3. Four Pure Transparent {111} Octahedral Crystal Wedges (100% Mat_P26_HeroDiamond, STRICTLY <= crown_z_max!)
    a111 = math.radians(54.7356)
    n_a = Vector((0.0, -math.sin(a111), math.cos(a111))).normalized()
    n_b = Vector((0.0, math.sin(a111), math.cos(a111))).normalized()
    wedge_specs = (
        ("UpperCrown", (False, True), (False, True), Vector((0.0, 0.0042, -0.0014)), (3.2, -1.2, 1.0)),
        ("FrontFlank", (True, False), (False, True), Vector((0.0, -0.0052, -0.0022)), (-6.4, 1.4, -1.8)),
        ("RearFlank", (False, True), (True, False), Vector((0.0, 0.0074, -0.0022)), (6.2, 1.8, 2.2)),
        ("LowerCulet", (True, False), (True, False), Vector((0.0, 0.0014, -0.0038)), (-4.6, -1.2, 1.0)),
    )
    for tag, (oa, ia), (ob_c, ib_c), disp_v, rot_deg in wedge_specs:
        bm_w = build_diamond_bm(C.DIAMOND2_RAD, micro_bevel=False)
        _bisect_solid(bm_w, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), clear_outer=True, cut_mi=0)
        _bisect_solid(bm_w, (0.0, -0.001, -0.0015), n_a, clear_outer=oa, clear_inner=ia, cut_mi=0)
        _bisect_solid(bm_w, (0.0, 0.002, -0.0025), n_b, clear_outer=ob_c, clear_inner=ib_c, cut_mi=0)
        if len(bm_w.faces) < 4:
            bm_w.free(); continue
        bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.00028, segments=1, affect="EDGES", clamp_overlap=True)
        w_ob = _bm_finish(col, f"Prop_P26_D2Wedge_{tag}", bm_w, [m_dia], smooth=False, loc=base_p)
        local_vs = [v.co.copy() for v in w_ob.data.vertices]
        rest_off = Vector((0.0, disp_v.y, min(0.0, disp_v.z))).normalized() * 0.00032 if disp_v.length > 1e-6 else Vector()
        for fr in (577, 675, 767, 780, 825, 890, 972):
            u_pre = SA.smoothstep(610.0, 767.0, float(fr))
            u_spl = SA.smoothstep(768.0, 945.0, float(fr))
            eu = Euler(tuple(math.radians(a * (u_spl ** 0.85)) for a in rot_deg), "XYZ")
            rm = eu.to_matrix()
            loc_w = base_p + rest_off * (0.4 + 0.6 * u_pre) + disp_v * (u_spl ** 0.82)
            # Hard mathematical crown clamp: 0.0mm protrusion above crown table at EVERY frame!
            max_z = max((rm @ co).z for co in local_vs)
            if loc_w.z + max_z > crown_z_max:
                loc_w.z = crown_z_max - max_z
            w_ob.location, w_ob.rotation_euler = loc_w, eu
            w_ob.keyframe_insert("location", frame=fr); w_ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(w_ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(w_ob, [(577, 972)], total_frames=C.STACK_DROP_FRAME)
        objs.append(w_ob)
    return objs


def _make_octahedral_shard_bm(sz: float, rng: random.Random) -> Any:
    """True beveled octahedral/prismatic crystal diamond shard (zero flat brown confetti!)."""
    bm = bmesh.new()
    rx, ry, rz = sz * rng.uniform(0.55, 1.05), sz * rng.uniform(0.48, 0.95), sz * rng.uniform(0.52, 1.12)
    vs = [
        bm.verts.new((rx, 0.0, 0.0)), bm.verts.new((-rx * rng.uniform(0.7, 1.05), 0.0, 0.0)),
        bm.verts.new((0.0, ry, 0.0)), bm.verts.new((0.0, -ry * rng.uniform(0.7, 1.05), 0.0)),
        bm.verts.new((0.0, 0.0, rz)), bm.verts.new((0.0, 0.0, -rz * rng.uniform(0.65, 1.05))),
    ]
    if rng.random() < 0.45:  # Cleaved prism facet offset for natural crystal variety
        vs.append(bm.verts.new((rx * rng.uniform(-0.4, 0.5), ry * rng.uniform(-0.4, 0.5), rz * rng.uniform(0.3, 0.8))))
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=max(0.00012, sz * 0.035), segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_octahedral_crystal_burst(
    col: Any, name: str, center: Sequence[float], count: int, *,
    mat: Any, f_impact: int, f_end: int, vel_dir: Sequence[float],
    z_plinth: float = 1.525, spread: float = 0.85, size_range: tuple[float, float] = (0.0038, 0.0135),
    speed_range: tuple[float, float] = (0.45, 2.15), settle_on_plinth: bool = True, seed: int = 261,
) -> list[Any]:
    """Octahedral beveled crystal diamond shards that explode on impact and bounce/settle cleanly on the velvet plinth!"""
    rng, ctr, fps = random.Random(int(seed)), Vector(center), 60.0
    f0, f1 = max(1, int(f_impact)), max(int(f_impact) + 4, int(f_end))
    fwd = Vector(vel_dir).normalized()
    u_ax = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    v_ax = u_ax.cross(fwd).normalized()
    kf_step = max(2, min(8, (f1 - f0) // 14))
    kfs = sorted(set(range(f0, f1 + 1, kf_step)) | {f0, min(f1, f0 + 2), min(f1, f0 + 6), f1})
    shards: list[Any] = []
    for i in range(int(count)):
        sz = rng.uniform(float(size_range[0]), float(size_range[1]))
        ob = _bm_finish(col, f"{name}_{i:02d}", _make_octahedral_shard_bm(sz, rng), [mat], smooth=False, loc=ctr)
        if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"):
            ob.cycles.use_motion_blur = True
        is_settler = settle_on_plinth and (i % 3 != 0)
        spd = rng.uniform(0.28, 0.82) if is_settler else rng.uniform(float(speed_range[0]), float(speed_range[1]))
        ang, rad = rng.uniform(0.0, math.tau), rng.uniform(0.22, 1.0) * float(spread)
        vel = (fwd * rng.uniform(0.12, 0.95) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad + Vector((0.0, 0.0, rng.uniform(0.25, 0.85)))).normalized() * spd
        p = ctr + Vector((rng.uniform(-0.5, 0.5) * sz, rng.uniform(-0.5, 0.5) * sz, rng.uniform(-0.4, 0.4) * sz))
        v = vel.copy(); rot = Vector((rng.uniform(-3.0, 3.0), rng.uniform(-3.0, 3.0), rng.uniform(-3.0, 3.0)))
        w = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0)))
        # Simulate deterministic frame-by-frame trajectory with velvet plinth bounce & friction settle!
        traj: dict[int, tuple[Vector, Vector]] = {}
        dt_f = 1.0 / fps
        for fr in range(f0, f1 + 1):
            traj[fr] = (p.copy(), rot.copy())
            v *= 0.988
            v.z -= 9.81 * dt_f
            p = p + v * dt_f
            rot = rot + w * dt_f
            on_plinth = abs(p.x) <= 0.102 and (0.095 <= p.y <= 0.405)
            z_fl = (z_plinth + sz * 0.42) if on_plinth else (1.100 + sz * 0.42 if abs(p.x) <= 0.72 and p.y <= 0.65 else 0.004 + sz * 0.4)
            if p.z < z_fl:
                p.z = z_fl
                if abs(v.z) > 0.18:
                    v.z = -v.z * 0.30; v.x *= 0.52; v.y *= 0.52; w *= 0.45
                else:
                    v.x *= 0.35; v.y *= 0.35; v.z = 0.0; w *= 0.25
        for fr in kfs:
            pos_k, rot_k = traj[fr]
            ob.location, ob.rotation_euler = pos_k, Euler(rot_k, "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=max(f1 + 5, 1265))
        shards.append(ob)
    return shards


def build_rewind_octahedral_shards(col: Any, C: Any, m_dia: Any) -> list[Any]:
    """20 beveled octahedral diamond shards converging cleanly back into Diamond #1 during banked rewind (368..397)."""
    rng, ctr, fwd, shards = random.Random(2609), Vector(C.DIAMOND1_POS), Vector(C.ACT1_MUZZLE_DIR).normalized(), []
    for i in range(20):
        sz = rng.uniform(0.004, 0.0115)
        ob = _bm_finish(col, f"VFX_P26_RewindShard_{i:02d}", _make_octahedral_shard_bm(sz, rng), [m_dia], smooth=False, loc=ctr)
        p_far = ctr + fwd * rng.uniform(0.08, 0.30) + Vector((rng.uniform(-0.12, 0.12), 0.0, rng.uniform(-0.07, 0.12)))
        for fr in (368, 376, 386, 397):
            u = SA.smoothstep(368.0, 397.0, float(fr))
            ob.location = p_far.lerp(ctr, u)
            ob.rotation_euler = Euler(((1.0 - u) * 5.2 + i, (1.0 - u) * 4.1, (1.0 - u) * 6.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(368, 397)], total_frames=C.STACK_DROP_FRAME)
        shards.append(ob)
    return shards


def build_p26_sparkle_softboxes(col: Any, C: Any, diamond_objs: Sequence[Any]) -> dict[str, Any]:
    """3 bright icy-white light-linked specular/transmission reflection softboxes (linked ONLY to LL_P26_DiamondOnly!)."""
    ll = bpy.data.collections.get("LL_P26_DiamondOnly") or bpy.data.collections.new("LL_P26_DiamondOnly")
    for ob in diamond_objs:
        if ob is not None and ob.name not in ll.objects:
            ll.objects.link(ob)
    specs = (
        ("L_P26_DiamondSparkle1", (-0.52, -0.32, 2.38), (0.0, 0.25, 1.62), 0.95, 0.70, 165.0, 125.0, 6600.0),
        ("L_P26_DiamondSparkle2", (0.68, 0.16, 2.28), (0.0, 0.25, 1.62), 0.80, 0.55, 140.0, 105.0, 6000.0),
        ("L_P26_DiamondSparkle3", (-0.12, 1.02, 2.32), (0.0, 0.25, 1.62), 1.05, 0.55, 150.0, 115.0, 7800.0),
        ("L_P26_DiamondSparkle4", (-0.95, 0.28, 1.96), (0.0, 0.30, 1.63), 0.70, 0.55, 65.0, 130.0, 6800.0),
    )
    out: dict[str, Any] = {"collection": ll}
    for nm, loc, tgt, sx, sy, e_norm, e_cut, kelv in specs:
        if (old := bpy.data.objects.get(nm)) is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA")
        ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", sx, sy, e_norm
        for k, v in (("use_temperature", True), ("temperature", kelv), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(85.0)), ("diffuse_factor", 0.0), ("specular_factor", 1.0)):
            if hasattr(ld, k):
                setattr(ld, k, v)
        for fr, ev in ((1, e_norm), (576, e_norm), (577, e_cut), (972, e_cut), (973, e_norm), (int(C.TOTAL_FRAMES), e_norm)):
            ld.energy = ev; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
        lo = bpy.data.objects.new(nm, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_diffuse = False
        lo.visible_glossy = lo.visible_transmission = True
        if hasattr(lo, "visible_volume_scatter"):
            lo.visible_volume_scatter = False
        if hasattr(lo, "light_linking"):
            lo.light_linking.receiver_collection = ll
        col.objects.link(lo)
        out[nm] = lo
    return out
