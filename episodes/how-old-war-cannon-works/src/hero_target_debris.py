"""hero_target_debris.py — Photoreal Tricorne Hat, 1.8cm Buttons, Leather Gear, Jagged Oak Splinters & Crisp Impact VFX (<= 320 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA
import studio_framing_qa as QA


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, shadow
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons)); obj.data.update()
    return obj


def _build_tricorne_hat_bm() -> Any:
    """Authentic 18th-century British 3-cornered cocked matte charcoal tricorne: deep crown, folded brim, gold braid & cockade."""
    bm, n_c, n_v, n_r = bmesh.new(), 48, 10, 9
    c_rings = [[bm.verts.new((0.098 * math.cos(0.5 * math.pi * iv / n_v) * 1.06 * math.cos(2.0 * math.pi * ic / n_c),
                              0.098 * math.cos(0.5 * math.pi * iv / n_v) * math.sin(2.0 * math.pi * ic / n_c),
                              0.008 + 0.098 * math.sin(0.5 * math.pi * iv / n_v))) for ic in range(n_c)] for iv in range(n_v + 1)]
    for iv in range(n_v):
        for ic in range(n_c):
            ic2 = (ic + 1) % n_c
            bm.faces.new((c_rings[iv][ic], c_rings[iv][ic2], c_rings[iv + 1][ic2], c_rings[iv + 1][ic])).material_index = 0
    rings = []
    for ir in range(n_r + 1):
        u, row = ir / float(n_r), []
        for ic in range(n_c):
            ang = 2.0 * math.pi * ic / float(n_c)
            tri_cos = math.cos(3.0 * ang)
            side_fold, corner_peak = 0.5 * (1.0 - tri_cos), 0.5 * (1.0 + tri_cos)
            r_horiz = 0.096 + u * (0.042 * side_fold + 0.135 * (corner_peak ** 1.35))
            z_cock = 0.008 + 0.118 * (u ** 1.15) * (0.72 * side_fold + 0.42 * corner_peak)
            row.append(bm.verts.new((r_horiz * math.cos(ang), r_horiz * math.sin(ang), z_cock)))
        rings.append(row)
    for ir in range(n_r):
        for ic in range(n_c):
            ic2 = (ic + 1) % n_c
            bm.faces.new((rings[ir][ic], rings[ir + 1][ic], rings[ir + 1][ic2], rings[ir][ic2])).material_index = 1 if ir == n_r - 1 else 0
    for rad1, rad2, dep, ym, mi in ((0.028, 0.024, 0.007, -0.112, 0), (0.011, 0.009, 0.009, -0.117, 1)):
        rc = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=rad1, radius2=rad2, depth=dep,
                                   matrix=Matrix.Translation((0.042, ym, 0.088)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        cvs = set(rc["verts"])
        for f in bm.faces:
            if all(v in cvs for v in f.verts): f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_plume_bm() -> Any:
    """Curved tapered ivory ostrich plume feather rising from the tricorne hat cockade."""
    bm = bmesh.new()
    pts = [Vector((0.0, 0.0, 0.0)), Vector((0.016, -0.016, 0.055)), Vector((0.048, -0.024, 0.115)), Vector((0.095, -0.016, 0.155))]
    BVFX._add_tube_along(bm, pts, [0.005, 0.014, 0.015, 0.004], n_rad=10, twist=0.18)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_jagged_splinter_bm(length: float, width: float, thick: float, seed: int) -> Any:
    """Sculpted jagged splintered oak plank with irregular fractured multi-tooth ends & real wood UVs (ZERO Jenga boxes)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    n_x, n_y, top_g, bot_g = 6, 4, [], []
    for ix in range(n_x + 1):
        u, row_t, row_b = ix / float(n_x), [], []
        for iy in range(n_y + 1):
            v = iy / float(n_y)
            jag = (-0.24 * length * (0.35 + 0.65 * abs(math.sin(iy * 2.3 + seed * 1.7)))) if ix == 0 else (
                (0.26 * length * (0.35 + 0.65 * abs(math.cos(iy * 2.7 - seed * 1.3)))) if ix == n_x else 0.0
            )
            x = (u - 0.5) * length + jag
            y = (v - 0.5) * width * (0.58 + 0.42 * math.sin(math.pi * (0.12 + 0.76 * u))) + 0.006 * math.sin(u * 9.0 + seed)
            z_var = 0.5 * thick * (0.72 + 0.28 * math.sin(u * 7.0 + v * 5.0 + seed))
            row_t.append(bm.verts.new((x, y, z_var))); row_b.append(bm.verts.new((x, y, -z_var)))
        top_g.append(row_t); bot_g.append(row_b)
    for ix in range(n_x):
        for iy in range(n_y):
            bm.faces.new((top_g[ix][iy], top_g[ix + 1][iy], top_g[ix + 1][iy + 1], top_g[ix][iy + 1])).material_index = 0
            bm.faces.new((bot_g[ix][iy + 1], bot_g[ix + 1][iy + 1], bot_g[ix + 1][iy], bot_g[ix][iy])).material_index = 0
        bm.faces.new((bot_g[ix][0], bot_g[ix + 1][0], top_g[ix + 1][0], top_g[ix][0])).material_index = 1
        bm.faces.new((top_g[ix][-1], top_g[ix + 1][-1], bot_g[ix + 1][-1], bot_g[ix][-1])).material_index = 1
    for iy in range(n_y):
        bm.faces.new((top_g[0][iy], top_g[0][iy + 1], bot_g[0][iy + 1], bot_g[0][iy])).material_index = 1
        bm.faces.new((bot_g[-1][iy], bot_g[-1][iy + 1], top_g[-1][iy + 1], top_g[-1][iy])).material_index = 1
    for f in bm.faces:
        for lp in f.loops: lp[uv_l].uv = (lp.vert.co.y * 2.2, lp.vert.co.x * 1.4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _animate_ballistic_piece(
    obj: Any, start_pos: Vector, vel: Vector, rot_vel: Vector,
    t_imp: int, pre_visible: bool = False, pre_rot: Euler | None = None,
) -> None:
    r0 = pre_rot or Euler((0.0, 0.0, 0.0), "XYZ")
    if pre_visible:
        for f in (1100, t_imp - 1):
            obj.location, obj.rotation_euler = start_pos, r0
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
    for f in sorted(set(range(t_imp, 1272, 2)) | {t_imp, 1236, 1266, 1270}):
        dt = max(0.0, (f - t_imp) / float(C.FPS))
        obj.location = start_pos + vel * dt + Vector((0.0, 0.0, -4.4 * dt * dt))
        obj.rotation_euler = Euler((r0.x + rot_vel.x * dt, r0.y + rot_vel.y * dt, r0.z + rot_vel.z * dt), "XYZ")
        obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(1100 if pre_visible else t_imp, 1270)], total_frames=C.TOTAL_FRAMES)


def _in_marine_ndc_keepout(nx: float, ny: float) -> bool:
    """Keep dark splinters/chips clear of marine's head, neck, right torso & outstretched left arm at f=1236."""
    return (0.12 <= nx <= 0.76 and -0.14 <= ny <= 0.22) or (0.14 <= nx <= 0.99 and -0.40 <= ny <= 0.04)


def _build_impact_vfx(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Feathered charcoal/oak wispy plumes, sawdust/charcoal ball wake, 96 3D tumbled wood chips & burnt-amber embers."""
    t_imp = C.TARGET_IMPACT_F
    breach_pos = Vector((C.TARGET_X - 0.68, 1.55, C.BORE_Z + 0.02))
    cone_end = Vector((C.TARGET_X + 0.98, 0.35, C.BORE_Z + 0.12))
    trail_vec = cone_end - breach_pos
    trail_dir = trail_vec.normalized()
    trail_rot = trail_dir.to_track_quat("X", "Z").to_euler()
    n1 = trail_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    n2 = trail_dir.cross(n1).normalized()

    # 1. 5 layered feathered charcoal-grey & muted oak-dust wispy plumes
    puff_specs = (
        (0.22, (0.30, 0.16, 0.18), ( 0.08,  0.04, -0.08), 2.3),
        (0.40, (0.34, 0.17, 0.16), ( 0.04, -0.02,  0.06), 6.1),
        (0.56, (0.36, 0.16, 0.15), (-0.02, -0.06, -0.04), 10.7),
        (0.74, (0.32, 0.15, 0.14), ( 0.04,  0.02,  0.05), 14.9),
        (0.92, (0.28, 0.13, 0.13), ( 0.02, -0.04, -0.02), 18.4),
    )
    dust_trails = []
    for i, (frac, rads, (ox, oy, oz), sd) in enumerate(puff_specs):
        p_ctr = breach_pos + trail_vec * frac + Vector((ox, oy, oz))
        pf = BVFX._organic_lobe(f"VFX_Impact_DustPuff_{i}", 4, rads, 0.28, sd, col, mats["impact_dust"], env_root, tuple(p_ctr))
        pf.rotation_euler = trail_rot
        dust_trails.append(pf)

    # 1B. Organic feathered warm sawdust & charcoal smoke wake trailing behind cannonball (ZERO white-silver cigar!)
    bm_wk = bmesh.new()
    bmesh.ops.create_icosphere(bm_wk, subdivisions=4, radius=1.0)
    for v in bm_wk.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (1.0 - p.x)))
        r_wk = (0.042 + 0.095 * (u ** 0.78)) * (0.22 + 0.78 * math.sin(math.pi * min(0.96, 0.06 + 0.90 * u)))
        turb = 1.0 + 0.30 * math.sin(u * 16.0 + p.y * 6.0) * math.cos(p.z * 6.2 - u * 11.0)
        v.co = Vector((-0.072 - u * 0.44, p.y * r_wk * turb, p.z * r_wk * turb))
    bmesh.ops.recalc_face_normals(bm_wk, faces=bm_wk.faces)
    wake_mat = mats.get("impact_ball_wake") or mats["impact_dust"]
    ball_wake = _mesh_obj("VFX_Impact_BallWake", bm_wk, col, [wake_mat], parent=env_root, smooth=True, shadow=False)
    b_dir = Vector((10.30, -5.50, 0.47)).normalized()
    ball_wake.rotation_euler = b_dir.to_track_quat("X", "Z").to_euler()

    # 2. 96 irregular varied-size 3D tumbled wood chips/shards with marine silhouette NDC clearance at f=1236!
    pose36, sw, sh, dt36 = C.camera_pose_at(1236.0), 36.0 * (float(C.RES_X) / float(C.RES_Y)), 36.0, (1236 - t_imp) / float(C.FPS)
    ch_sc36 = max(0.10, 0.58 + 0.62 * C.smoothstep(float(t_imp), float(t_imp + 24), 1236.0))
    ch_loc36 = breach_pos + trail_dir * (1.85 * dt36)
    rng = random.Random(17761236)
    bm_ch = bmesh.new()
    m_oak = mats.get("oak_bulwark") or mats["oak_deck"]
    raw_mat = mats.get("raw_split_wood") or mats["target_wood"]
    for i in range(96):
        c_pos = Vector((0.0, 0.0, 0.0))
        for _try in range(8):
            az = rng.uniform(0.0, 2.0 * math.pi)
            u_d = rng.random() ** 0.85
            along = 0.08 + 2.15 * u_d
            spr = (0.05 + 0.52 * (rng.random() ** 0.75)) * (0.26 + 0.74 * u_d)
            cand = trail_dir * along + n1 * (spr * math.cos(az)) + n2 * (spr * math.sin(az))
            w36 = ch_loc36 + cand * ch_sc36
            nx_c, ny_c, _ = QA.project_world_to_ndc((w36.x, w36.y, w36.z), pose36["loc"], pose36["tgt"], float(pose36["lens"]), float(pose36["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
            c_pos = cand
            if not _in_marine_ndc_keepout(nx_c, ny_c):
                break
        rot_m = Euler((rng.uniform(0.0, 6.28), rng.uniform(-3.14, 3.14), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
        cl, cw, ct = rng.uniform(0.016, 0.064), rng.uniform(0.008, 0.028), rng.uniform(0.004, 0.014)
        before_f = len(bm_ch.faces)
        bmesh.ops.create_cone(
            bm_ch, cap_ends=True, cap_tris=False, segments=4, radius1=cw * 0.65, radius2=cw * rng.uniform(0.22, 0.52),
            depth=cl, matrix=Matrix.Translation(c_pos) @ rot_m @ Matrix.Diagonal((1.0, ct / max(1e-4, cw), 1.0, 1.0)),
        )
        mi = 0 if (i % 3 != 0) else 1
        for f_c in list(bm_ch.faces)[before_f:]:
            f_c.material_index = mi
    bmesh.ops.recalc_face_normals(bm_ch, faces=bm_ch.faces)
    wood_chips = _mesh_obj("VFX_Impact_WoodChips", bm_ch, col, [m_oak, raw_mat], parent=env_root, loc=tuple(breach_pos), smooth=False, shadow=False)

    # 3. 16 subtle burnt-amber hot micro-embers inside the rightward (+X) breach->ball cone
    bm_sp = bmesh.new()
    for i in range(16):
        ang, u_d = (i * 2.399963) % (2.0 * math.pi), 0.16 + 0.84 * ((i * 0.618034) % 1.0)
        along, spr = 0.18 + 1.85 * u_d, (0.02 + 0.18 * ((i * 0.754877) % 1.0)) * (0.30 + 0.70 * u_d)
        lat = n1 * (spr * math.cos(ang)) + n2 * (spr * math.sin(ang))
        rot_m = (trail_dir + lat * 0.22).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_sp, cap_ends=True, cap_tris=False, segments=6, radius1=0.00045, radius2=0.00085,
            depth=0.016 + 0.016 * ((i * 0.431) % 1.0), matrix=Matrix.Translation(trail_dir * along + lat) @ rot_m,
        )
    sparks = _mesh_obj("VFX_Impact_Embers", bm_sp, col, [mats.get("impact_ember") or mats["spark_amber"]], parent=env_root, loc=tuple(breach_pos), shadow=False)
    flash = BVFX._point_light("Light_Impact_Flash", (breach_pos.x + 0.15, breach_pos.y - 0.55, breach_pos.z + 0.10), (1.0, 0.52, 0.14), 0.16, col, env_root)

    for f in sorted(set(range(t_imp - 1, 1272, 2)) | {t_imp - 1, t_imp, t_imp + 4, 1235, 1236, 1237, 1252, 1266}):
        u = C.smoothstep(float(t_imp), float(t_imp + 24), float(f))
        fade, dt_w = 1.0 - C.smoothstep(float(t_imp + 14), float(t_imp + 42), float(f)), max(0.0, (f - t_imp) / float(C.FPS))
        _, bx_f = C.cannonball_pose(float(f))
        by_f, bz_f = C.cannonball_yz(float(f))
        wk_s = max(0.08, (0.55 + 0.65 * C.smoothstep(float(t_imp), float(t_imp + 10), float(f))) * (0.25 + 0.75 * fade))
        ball_wake.location, ball_wake.scale = (bx_f, by_f, bz_f), (wk_s, wk_s, wk_s)
        ball_wake.keyframe_insert("location", frame=f)
        ball_wake.keyframe_insert("scale", frame=f)
        sp_sc, ch_sc = max(0.08, 0.55 + 0.65 * u), max(0.10, 0.58 + 0.62 * u)
        sparks.scale = (sp_sc, sp_sc, sp_sc)
        sparks.keyframe_insert("scale", frame=f)
        wood_chips.location, wood_chips.scale = tuple(breach_pos + trail_dir * (1.85 * dt_w)), (ch_sc, ch_sc, ch_sc)
        wood_chips.keyframe_insert("location", frame=f)
        wood_chips.keyframe_insert("scale", frame=f)
        flash.data.energy = 10.0 * C.smoothstep(float(t_imp - 1), float(t_imp + 2), float(f)) * fade
        flash.data.keyframe_insert("energy", frame=f)
        for i, pf in enumerate(dust_trails):
            frac, _, (ox, oy, oz), _ = puff_specs[i]
            ps = max(0.08, (0.64 + 0.66 * u) * (0.35 + 0.65 * fade))
            pf.location, pf.scale = tuple(breach_pos + trail_vec * (frac * (0.72 + 0.36 * u)) + Vector((ox, oy, oz + 0.06 * u))), (ps, ps, ps)
            pf.keyframe_insert("location", frame=f)
            pf.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp([*dust_trails, ball_wake, wood_chips, sparks, flash.data], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (*dust_trails, ball_wake, wood_chips, sparks, flash):
        SA.keyframe_visibility(obj, [(t_imp, 1270)], total_frames=C.TOTAL_FRAMES)
    return {"dust_puffs": dust_trails, "ball_wake": ball_wake, "wood_chips": wood_chips, "sparks": sparks, "flash": flash}


def build_target_debris_and_impact_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build blast-aligned flying tricorne hat, uniform buttons & 56 varied 3D-tumbled chunky oak shards."""
    env_root, t_imp, tx, tz = local_roots.get("env"), C.TARGET_IMPACT_F, C.TARGET_X, C.BORE_Z
    m_felt, m_brass, m_plume = mats["tricorne_felt"], mats["redcoat_brass"], mats["plume_feather"]
    m_oak, m_split = mats.get("oak_bulwark") or mats["oak_deck"], mats.get("raw_split_wood") or mats["target_wood"]
    pieces: list[Any] = []

    # 1-2. British Tricorne Hat + ivory plume blown backward along +X/+Z blast trajectory ABOVE & BEHIND Redcoat's head!
    hat = _mesh_obj("Debris_Tricorne_Hat", _build_tricorne_hat_bm(), col, [m_felt, m_brass], parent=env_root)
    sol_h = hat.modifiers.new("HatThick", type="SOLIDIFY")
    sol_h.thickness, sol_h.offset = 0.0035, 0.0
    hat_rot0 = Euler((math.radians(8.0), math.radians(-10.0), math.radians(-42.0)), "XYZ")
    _animate_ballistic_piece(
        hat, Vector((tx + 0.08, 0.02, tz + 0.16)), Vector((4.85, 0.32, 2.70)), Vector((2.4, 4.8, 2.8)),
        t_imp, pre_visible=True, pre_rot=hat_rot0,
    )
    plume = _mesh_obj("Debris_Tricorne_Plume", _build_plume_bm(), col, [m_plume], parent=hat, loc=(0.042, -0.112, 0.088))
    SA.keyframe_visibility(plume, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)
    pieces.extend([hat, plume])

    # 3-8. 6 Realistic ~1.8cm Domed Antique-Brass Uniform Buttons popping off his coat
    for i in range(6):
        ang, bm_bt = (i * 2.399963) % (2.0 * math.pi), bmesh.new()
        bmesh.ops.create_uvsphere(bm_bt, u_segments=14, v_segments=8, radius=0.009, matrix=Matrix.Diagonal((1.0, 1.0, 0.45, 1.0)))
        btn = _mesh_obj(f"Debris_Brass_Button_{i}", bm_bt, col, [m_brass], parent=env_root)
        p0 = Vector((tx - 0.06, -0.05 + 0.08 * (i % 2), tz - 0.24 - 0.065 * (i // 2)))
        vel = Vector((0.85 + 1.45 * ((i * 0.618) % 1.0), 0.95 * math.cos(ang), 0.95 + 1.15 * abs(math.sin(ang))))
        _animate_ballistic_piece(btn, p0, vel, Vector((16.0, 20.0, 14.0)), t_imp, pre_visible=False)
        pieces.append(btn)

    # 9-64. 56 chunky irregular broken-oak shards with TRUE full-3D tumble angles & extended head/torso/left-arm NDC clearance!
    breach_o, cone_dir = Vector((tx - 0.72, 1.50, tz + 0.00)), Vector((0.88, -0.45, 0.12)).normalized()
    n1 = cone_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    n2 = cone_dir.cross(n1).normalized()
    pose36, sw, sh, dt36 = C.camera_pose_at(1236.0), 36.0 * (float(C.RES_X) / float(C.RES_Y)), 36.0, (1236 - t_imp) / float(C.FPS)
    rng_s = random.Random(20261236)
    for i in range(56):
        ang, u_s, u_r = (i * 2.399963 + 0.18) % (2.0 * math.pi), (i * 0.618034) % 1.0, (i * 0.754877) % 1.0
        kind = i % 3  # 0=chunky broken plank block, 1=irregular wedge board, 2=jagged oak splinter
        if kind == 0:
            lx, ly, lz = rng_s.uniform(0.075, 0.155), rng_s.uniform(0.036, 0.068), rng_s.uniform(0.016, 0.032)
        elif kind == 1:
            lx, ly, lz = rng_s.uniform(0.130, 0.235), rng_s.uniform(0.028, 0.052), rng_s.uniform(0.012, 0.024)
        else:
            lx, ly, lz = rng_s.uniform(0.145, 0.265), rng_s.uniform(0.018, 0.034), rng_s.uniform(0.009, 0.018)
        pl = _mesh_obj(f"Debris_Splinter_Plank_{i:02d}", _build_jagged_splinter_bm(lx, ly, lz, i), col, [m_oak, m_split], parent=env_root, smooth=False)
        rad0 = 0.06 + 0.36 * ((i * 0.569) % 1.0)
        p0 = breach_o + n1 * (rad0 * math.cos(ang)) + n2 * (rad0 * 0.92 * math.sin(ang)) + cone_dir * (0.04 + 0.42 * u_s)
        spd = 2.6 + 6.8 * ((i * 0.819) % 1.0)
        vel = cone_dir * spd + n1 * (1.20 * math.cos(ang)) + n2 * (1.60 * math.sin(ang)) + Vector((0.35, 0.0, 0.70))
        # Iterative NDC avoidance at f=1236 so ZERO shards tangle marine's head, torso OR outstretched left arm!
        for _ in range(5):
            p36 = p0 + vel * dt36 + Vector((0.0, 0.0, -4.4 * dt36 * dt36))
            nx36, ny36, _ = QA.project_world_to_ndc((p36.x, p36.y, p36.z), pose36["loc"], pose36["tgt"], float(pose36["lens"]), float(pose36["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
            if not _in_marine_ndc_keepout(nx36, ny36):
                break
            if ny36 >= -0.04:
                vel.z += 2.20
                vel.x -= 0.75
            else:
                vel.x -= 2.40
                vel.z += 0.90
        pre_r = Euler((rng_s.uniform(0.0, 2.0 * math.pi), rng_s.uniform(-math.pi, math.pi), rng_s.uniform(0.0, 2.0 * math.pi)), "XYZ")
        rvel = Vector((rng_s.uniform(-16.0, 16.0), rng_s.uniform(-14.0, 14.0), rng_s.uniform(-14.0, 14.0)))
        _animate_ballistic_piece(pl, p0, vel, rvel, t_imp, pre_visible=False, pre_rot=pre_r)
        pieces.append(pl)

    return {"debris_pieces": pieces, **_build_impact_vfx(col, mats, env_root)}


