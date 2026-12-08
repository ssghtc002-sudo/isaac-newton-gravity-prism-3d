"""hero_atomic_vfx.py — Beat-3 Atomic Fission Cascade, Beat-5 Light-Speed X-Ray Race & Fusion Star, Beat-6 Fireball (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import clamp, keyframe_visibility, lerp, lerp3, smootherstep


def _create_nucleus_mesh(name: str, mat_p: Any, mat_n: Any, r_nuc: float = 0.0046) -> Any:
    """Clustered 3D atomic nucleus (12 tightly packed metallic crimson protons + silver-blue neutrons)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_p)  # 0
    mesh.materials.append(mat_n)  # 1
    bm = bmesh.new()

    golden = (1.0 + math.sqrt(5.0)) * 0.5
    dirs = [
        (0, 0, 0), (1, golden, 0), (-1, golden, 0), (1, -golden, 0), (-1, -golden, 0),
        (0, 1, golden), (0, -1, golden), (0, 1, -golden), (0, -1, -golden),
        (golden, 0, 1), (-golden, 0, 1), (golden, 0, -1), (-golden, 0, -1),
    ]
    for idx, (dx, dy, dz) in enumerate(dirs):
        ln = math.hypot(dx, dy, dz) or 1.0
        off = 0.0 if idx == 0 else r_nuc * 1.45 / ln
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r_nuc)
        m_idx = idx % 2
        for v in ret["verts"]:
            v.co = (v.co.x + dx * off, v.co.y + dy * off, v.co.z + dz * off)
            for f in v.link_faces:
                f.material_index = m_idx
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _create_sphere_mesh(name: str, mat: Any, radius: float, subdiv: int = 2, displace: float = 0.0) -> Any:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    if displace > 0.0:
        for v in bm.verts:
            n = math.sin(v.co.x * 11.0) * math.cos(v.co.y * 13.0) * math.sin(v.co.z * 9.0)
            v.co *= 1.0 + displace * n
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _create_torus_mesh(name: str, mat: Any, major_r: float, minor_r: float, n_maj: int = 36, n_min: int = 12) -> Any:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    rings = []
    for i in range(n_maj):
        a = (i / n_maj) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(n_min):
            b = (j / n_min) * math.tau
            rr = major_r + minor_r * math.cos(b)
            row.append(bm.verts.new((rr * ca, rr * sa, minor_r * math.sin(b))))
        rings.append(row)
    for i in range(n_maj):
        in_ = (i + 1) % n_maj
        for j in range(n_min):
            jn = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_fission_cascade(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-3 3D plutonium atomic lattice & 4-generation fission chain reaction inside Stage 1."""
    import bpy  # type: ignore[import-not-found]

    nuc_mesh = _create_nucleus_mesh("FX_PlutoniumNucleus_Mesh", mats["proton"], mats["neutron_nuc"], 0.0046)
    frag_mesh = _create_sphere_mesh("FX_DaughterFrag_Mesh", mats["daughter"], 0.0072, subdiv=2)
    neut_mesh = _create_sphere_mesh("FX_FastNeutron_Mesh", mats["neutron_fast"], 0.0036, subdiv=1)
    ring_mesh = _create_torus_mesh("FX_FissionEnergyRing_Mesh", mats["energy_ring"], 1.0, 0.08, n_maj=28, n_min=8)

    cx, cy, cz = C.STAGE1_CENTER
    # Deterministic 3-gen fission tree: (rel_pos, split_frame, parent_idx)
    nodes_spec: list[tuple[tuple[float, float, float], int, int]] = [
        ((0.0, 0.0, 0.0), 780, -1),
        # Gen 2 (3 targets hit at f=845)
        ((-0.036, -0.010,  0.022), 845, 0),
        (( 0.038, -0.008,  0.018), 845, 0),
        (( 0.002, -0.012, -0.036), 845, 0),
        # Gen 3 (9 targets hit at f=920)
        ((-0.068,  0.005,  0.045), 920, 1),
        ((-0.052, -0.018, -0.008), 920, 1),
        ((-0.014,  0.012,  0.056), 920, 1),
        (( 0.066,  0.006,  0.044), 920, 2),
        (( 0.056, -0.016, -0.012), 920, 2),
        (( 0.018,  0.014,  0.058), 920, 2),
        ((-0.032,  0.008, -0.060), 920, 3),
        (( 0.034,  0.006, -0.058), 920, 3),
        (( 0.000, -0.022, -0.068), 920, 3),
    ]

    # Incoming Gen-0 stray neutron from left-bottom -> Nucleus #0
    n0 = bpy.data.objects.new("FX_Neutron_Gen0", neut_mesh)
    n0.parent, n0.visible_shadow = root, False
    col.objects.link(n0)
    for f, p in ((742, (cx - 0.072, cy - 0.022, cz - 0.018)), (780, (cx, cy, cz))):
        n0.location = p
        n0.keyframe_insert("location", frame=f)
    keyframe_visibility(n0, [(742, 780)], total_frames=C.TOTAL_FRAMES)

    for idx, (rel, f_split, p_idx) in enumerate(nodes_spec):
        pos = (cx + rel[0], cy + rel[1], cz + rel[2])
        nuc = bpy.data.objects.new(f"FX_Nucleus_{idx:02d}", nuc_mesh)
        nuc.location, nuc.parent = pos, root
        col.objects.link(nuc)
        nuc.scale = (1.0, 1.0, 1.0)
        nuc.keyframe_insert("scale", frame=f_split - 12)
        nuc.scale = (1.38, 0.78, 0.85)
        nuc.keyframe_insert("scale", frame=f_split - 2)
        keyframe_visibility(nuc, [(695, f_split - 1)], total_frames=C.TOTAL_FRAMES)

        if p_idx >= 0:
            p_rel, p_split, _ = nodes_spec[p_idx]
            p_pos = (cx + p_rel[0], cy + p_rel[1], cz + p_rel[2])
            nt = bpy.data.objects.new(f"FX_Neutron_{p_idx:02d}_{idx:02d}", neut_mesh)
            nt.parent, nt.visible_shadow = root, False
            col.objects.link(nt)
            nt.location = p_pos
            nt.keyframe_insert("location", frame=p_split)
            nt.location = pos
            nt.keyframe_insert("location", frame=f_split)
            keyframe_visibility(nt, [(p_split, f_split - 1)], total_frames=C.TOTAL_FRAMES)

        for sign in (-1.0, 1.0):
            fg = bpy.data.objects.new(f"FX_Frag_{idx:02d}_{'a' if sign < 0 else 'b'}", frag_mesh)
            fg.parent, fg.visible_shadow = root, False
            col.objects.link(fg)
            fg.location = pos
            fg.keyframe_insert("location", frame=f_split)
            fg.location = (pos[0] + sign * 0.026, pos[1] - 0.008, pos[2] + sign * 0.014)
            fg.keyframe_insert("location", frame=f_split + 42)
            keyframe_visibility(fg, [(f_split, 1118)], total_frames=C.TOTAL_FRAMES)

        if idx < 4:
            rg = bpy.data.objects.new(f"FX_SplitRing_{idx:02d}", ring_mesh)
            rg.location, rg.rotation_euler = pos, (math.radians(90.0), 0.0, 0.0)
            rg.parent, rg.visible_shadow = root, False
            col.objects.link(rg)
            for df, sc in ((0, 0.006), (26, 0.045), (52, 0.082)):
                rg.scale = (sc, sc, sc)
                rg.keyframe_insert("scale", frame=f_split + df)
            keyframe_visibility(rg, [(f_split, f_split + 52)], total_frames=C.TOTAL_FRAMES)

    fcore = bpy.data.objects.new("FX_Stage1_FissionBloom", _create_sphere_mesh("FX_S1Bloom_Mesh", mats["fireball"], 1.0, 3, 0.06))
    fcore.location, fcore.parent, fcore.visible_shadow = C.STAGE1_CENTER, root, False
    col.objects.link(fcore)
    for f, r in ((975, 0.015), (1080, 0.135), (1240, 0.245), (1460, 0.310), (1860, 0.360)):
        fcore.scale = (r, r, r)
        fcore.keyframe_insert("scale", frame=f)
    keyframe_visibility(fcore, [(975, 1964)], total_frames=C.TOTAL_FRAMES)


def _build_xray_race_and_fusion(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-5 speed-of-light violet X-ray energy rings racing ahead of orange debris + Stage-2 fusion star."""
    import bpy  # type: ignore[import-not-found]

    # Sleek luminous electric-violet toroidal wavefront arcs (zero lampshade cones!)
    xmesh = _create_torus_mesh("FX_XRayWaveArc_Mesh", mats["xray_violet"], 0.34, 0.024, n_maj=44, n_min=14)
    for i in range(6):
        w = bpy.data.objects.new(f"FX_VioletXRay_{i:02d}", xmesh)
        w.parent, w.visible_shadow = root, False
        col.objects.link(w)
        f0 = 1460 + i * 14
        for f in range(f0, f0 + 115, 6):
            u = clamp((f - f0) / 108.0, 0.0, 1.0)
            w.location = (0.0, 0.0, lerp(-0.34, 1.06, u ** 0.72))
            sc = lerp(0.72, 1.10, math.sin(u * math.pi))
            w.scale = (sc, sc, 1.35)
            w.keyframe_insert("location", frame=f)
            w.keyframe_insert("scale", frame=f)
        keyframe_visibility(w, [(f0, f0 + 114)], total_frames=C.TOTAL_FRAMES)

    wrap_mesh = _create_torus_mesh("FX_XRayWrapRing_Mesh", mats["xray_violet"], 1.0, 0.045, 40, 12)
    for idx, rz in enumerate((0.36, 0.54, 0.72, 0.88)):
        wr = bpy.data.objects.new(f"FX_XRayWrap_{idx:02d}", wrap_mesh)
        wr.location, wr.parent, wr.visible_shadow = (0.0, 0.0, rz), root, False
        col.objects.link(wr)
        for f in range(1565, 1720, 6):
            u = smootherstep(1565.0, 1715.0, float(f))
            r = lerp(0.40, 0.14, u)
            wr.scale = (r, r, 0.85)
            wr.keyframe_insert("scale", frame=f)
        keyframe_visibility(wr, [(1565, 1724)], total_frames=C.TOTAL_FRAMES)

    # Smooth high-subdiv turbulent fiery orange primary blast plume lagging far behind violet X-rays
    deb = bpy.data.objects.new("FX_OrangeBlastDebris", _create_sphere_mesh("FX_OrangeDebris_Mesh", mats["orange_debris"], 1.0, 4, 0.04))
    deb.parent, deb.visible_shadow = root, False
    col.objects.link(deb)
    for f in range(1460, 1850, 10):
        z_f = C.debris_front_z_at(f)
        deb.location = (0.0, 0.0, 0.5 * (-0.38 + z_f))
        h = max(0.08, 0.5 * (z_f - (-0.38)))
        deb.scale = (0.32, 0.32, h)
        deb.keyframe_insert("location", frame=f)
        deb.keyframe_insert("scale", frame=f)
    keyframe_visibility(deb, [(1460, 1858)], total_frames=C.TOTAL_FRAMES)

    h_mesh = _create_sphere_mesh("FX_HydrogenNucleus_Mesh", mats["hydrogen"], 0.019, subdiv=2)
    sx, sy, sz = C.STAGE2_CENTER
    for i in range(10):
        ang0 = (i / 10.0) * math.tau
        z_off = ((i % 5) - 2) * 0.09
        ho = bpy.data.objects.new(f"FX_Hydrogen_{i:02d}", h_mesh)
        ho.parent, ho.visible_shadow = root, False
        col.objects.link(ho)
        for f in range(1600, 1722, 6):
            u = smootherstep(1600.0, 1716.0, float(f))
            rad = lerp(0.18, 0.008, u)
            ang = ang0 + 2.4 * u
            ho.location = (sx + rad * math.cos(ang), sy + rad * math.sin(ang), sz + z_off * (1.0 - 0.85 * u))
            ho.keyframe_insert("location", frame=f)
        keyframe_visibility(ho, [(1600, 1717)], total_frames=C.TOTAL_FRAMES)

    # Blinding 100M-deg blue-white Miniature Fusion Star + twin tilted solar corona rings!
    star = bpy.data.objects.new("FX_Stage2_MiniatureStar", _create_sphere_mesh("FX_MinStar_Mesh", mats["fusion_star"], 1.0, 4, 0.02))
    star.location, star.parent, star.visible_shadow = C.STAGE2_CENTER, root, False
    col.objects.link(star)
    corona_mesh = _create_torus_mesh("FX_StarCorona_Mesh", mats["fusion_star"], 1.0, 0.055, 44, 12)
    coronas = []
    for ci, tilt in enumerate(((58.0, 22.0, 0.0), (-52.0, -30.0, 15.0))):
        co = bpy.data.objects.new(f"FX_StarCorona_{ci}", corona_mesh)
        co.location, co.parent, co.visible_shadow = C.STAGE2_CENTER, root, False
        co.rotation_euler = tuple(math.radians(a) for a in tilt)
        col.objects.link(co)
        keyframe_visibility(co, [(1715, 1967)], total_frames=C.TOTAL_FRAMES)
        coronas.append(co)
    for f in range(1710, 1966, 6):
        u_ig = smootherstep(1710.0, 1765.0, float(f))
        r = lerp(0.04, 0.34, u_ig) + 0.14 * smootherstep(1765.0, 1950.0, float(f))
        star.scale = (r, r, r)
        star.keyframe_insert("scale", frame=f)
        for ci, co in enumerate(coronas):
            rc = r * (1.35 + 0.12 * ci)
            co.scale = (rc, rc, rc)
            co.keyframe_insert("scale", frame=f)
    keyframe_visibility(star, [(1710, 1967)], total_frames=C.TOTAL_FRAMES)


def _build_midair_fireball_and_wilson(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-6 smooth turbulent blackbody mid-air fireball + dramatic horizontal white Wilson condensation ring."""
    import bpy  # type: ignore[import-not-found]

    fb = bpy.data.objects.new("FX_MidAir_Fireball", _create_sphere_mesh("FX_Fireball_Mesh", mats["fireball"], 1.0, 5, 0.025))
    fb.location, fb.parent, fb.visible_shadow = (0.0, 0.0, -0.18), root, False
    col.objects.link(fb)

    wc = bpy.data.objects.new("FX_Wilson_CondensationRing", _create_torus_mesh("FX_Wilson_Mesh", mats["wilson_ring"], 1.0, 0.15, 56, 18))
    wc.location, wc.parent, wc.visible_shadow = (0.0, 0.0, -0.18), root, False
    col.objects.link(wc)

    for f in range(1965, 2068, 4):
        rf = C.fireball_radius_at(f) * 0.72
        fb.scale = (rf, rf, rf)
        fb.keyframe_insert("scale", frame=f)
        u = clamp((f - 1972.0) / 82.0, 0.0, 1.0)
        rw = lerp(0.75, 5.80, u ** 0.75)
        wc.scale = (rw, rw, lerp(0.32, 1.15, u))
        wc.keyframe_insert("scale", frame=f)
    keyframe_visibility(fb, [(1965, 2067)], total_frames=C.TOTAL_FRAMES)
    keyframe_visibility(wc, [(1972, 2067)], total_frames=C.TOTAL_FRAMES)


def build_atomic_and_vfx(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Assemble all Beat-3 atomic fission, Beat-5 X-ray/fusion star, and Beat-6 mid-air blast VFX."""
    _build_fission_cascade(col, root, mats)
    _build_xray_race_and_fusion(col, root, mats)
    _build_midair_fireball_and_wilson(col, root, mats)
