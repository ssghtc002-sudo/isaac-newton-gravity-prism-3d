"""hero_target_debris.py — Photoreal Tricorne Hat, 1.8cm Buttons, Leather Gear, Jagged Oak Splinters & Crisp Impact VFX (<= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_cannon_blast_vfx as BVFX
import studio_animation as SA


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, shadow
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _build_tricorne_hat_bm() -> Any:
    """Authentic 18th-century British 3-cornered cocked matte charcoal tricorne: deep crown, sharply folded 3-point brim, thin gold braid & cockade."""
    bm = bmesh.new()
    # Rounded skull crown (hollow bottom so even tilted it never looks like a flat grey saucer)
    n_c, n_v = 48, 10
    c_rings = []
    for iv in range(n_v + 1):
        lat = 0.5 * math.pi * (iv / float(n_v))
        rr = 0.098 * math.cos(lat)
        zz = 0.008 + 0.098 * math.sin(lat)
        c_rings.append([bm.verts.new((rr * 1.06 * math.cos(2.0 * math.pi * ic / n_c), rr * math.sin(2.0 * math.pi * ic / n_c), zz)) for ic in range(n_c)])
    for iv in range(n_v):
        for ic in range(n_c):
            ic2 = (ic + 1) % n_c
            bm.faces.new((c_rings[iv][ic], c_rings[iv][ic2], c_rings[iv + 1][ic2], c_rings[iv + 1][ic])).material_index = 0

    # Sharply cocked 3-cornered triangular brim: 3 flat upturned leaves pinched cleanly into 3 dramatic points!
    n_r = 9
    rings = []
    for ir in range(n_r + 1):
        u = ir / float(n_r)
        row = []
        for ic in range(n_c):
            ang = 2.0 * math.pi * ic / float(n_c)
            # Peak at the 3 points (ang = 0, 120, 240 deg), fold sharply UP along the 3 straight sides between points!
            tri_cos = math.cos(3.0 * ang)
            side_fold = 0.5 * (1.0 - tri_cos)  # 1.0 on the 3 upturned sides, 0.0 at the 3 pinched corners
            corner_peak = 0.5 * (1.0 + tri_cos)  # 1.0 at the 3 pinched corners
            # Triangular horizontal radius: pinched tight on flat sides, jutting cleanly out to 3 sharp corners
            r_horiz = 0.096 + u * (0.042 * side_fold + 0.135 * (corner_peak ** 1.35))
            # Dramatic vertical upward cocking (80 deg fold along the 3 sides + crisp upturned corners!)
            z_cock = 0.008 + 0.118 * (u ** 1.15) * (0.72 * side_fold + 0.42 * corner_peak)
            row.append(bm.verts.new((r_horiz * math.cos(ang), r_horiz * math.sin(ang), z_cock)))
        rings.append(row)
    for ir in range(n_r):
        for ic in range(n_c):
            ic2 = (ic + 1) % n_c
            f = bm.faces.new((rings[ir][ic], rings[ir + 1][ic], rings[ir + 1][ic2], rings[ir][ic2]))
            f.material_index = 1 if ir == n_r - 1 else 0  # Subtle thin ~8mm gold braid trim along outer rim only

    # Black silk pleated cockade rosette + small antique brass rosette button on front-left upturned leaf
    res_ck = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.028, radius2=0.024, depth=0.007,
                                   matrix=Matrix.Translation((0.042, -0.112, 0.088)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    for f in bm.faces:
        if all(v in set(res_ck["verts"]) for v in f.verts):
            f.material_index = 0
    rc = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.011, radius2=0.009, depth=0.009,
                               matrix=Matrix.Translation((0.042, -0.117, 0.088)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    cvs = set(rc["verts"])
    for f in bm.faces:
        if all(v in cvs for v in f.verts):
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_plume_bm() -> Any:
    """Curved tapered ivory ostrich plume feather rising from the tricorne hat cockade."""
    bm = bmesh.new()
    pts = [Vector((0.0, 0.0, 0.0)), Vector((0.016, -0.016, 0.055)), Vector((0.048, -0.024, 0.115)), Vector((0.095, -0.016, 0.155))]
    rads = [0.005, 0.014, 0.015, 0.004]
    BVFX._add_tube_along(bm, pts, rads, n_rad=10, twist=0.18)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_jagged_splinter_bm(length: float, width: float, thick: float, seed: int) -> Any:
    """Sculpted jagged splintered oak plank with irregular fractured multi-tooth ends & real wood UVs (ZERO Jenga boxes)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    n_x, n_y = 6, 4
    top_g, bot_g = [], []
    for ix in range(n_x + 1):
        u = ix / float(n_x)
        row_t, row_b = [], []
        for iy in range(n_y + 1):
            v = iy / float(n_y)
            jag = 0.0
            if ix == 0:
                jag = -0.24 * length * (0.35 + 0.65 * abs(math.sin(iy * 2.3 + seed * 1.7)))
            elif ix == n_x:
                jag = 0.26 * length * (0.35 + 0.65 * abs(math.cos(iy * 2.7 - seed * 1.3)))
            x = (u - 0.5) * length + jag
            taper_y = 0.58 + 0.42 * math.sin(math.pi * (0.12 + 0.76 * u))
            y = (v - 0.5) * width * taper_y + 0.006 * math.sin(u * 9.0 + seed)
            z_var = 0.5 * thick * (0.72 + 0.28 * math.sin(u * 7.0 + v * 5.0 + seed))
            row_t.append(bm.verts.new((x, y, z_var)))
            row_b.append(bm.verts.new((x, y, -z_var)))
        top_g.append(row_t)
        bot_g.append(row_b)
    for ix in range(n_x):
        for iy in range(n_y):
            f_t = bm.faces.new((top_g[ix][iy], top_g[ix + 1][iy], top_g[ix + 1][iy + 1], top_g[ix][iy + 1]))
            f_b = bm.faces.new((bot_g[ix][iy + 1], bot_g[ix + 1][iy + 1], bot_g[ix + 1][iy], bot_g[ix][iy]))
            f_t.material_index = f_b.material_index = 0
    for ix in range(n_x):
        f1 = bm.faces.new((bot_g[ix][0], bot_g[ix + 1][0], top_g[ix + 1][0], top_g[ix][0]))
        f2 = bm.faces.new((top_g[ix][-1], top_g[ix + 1][-1], bot_g[ix + 1][-1], bot_g[ix][-1]))
        f1.material_index = f2.material_index = 1
    for iy in range(n_y):
        fe0 = bm.faces.new((top_g[0][iy], top_g[0][iy + 1], bot_g[0][iy + 1], bot_g[0][iy]))
        fe1 = bm.faces.new((bot_g[-1][iy], bot_g[-1][iy + 1], top_g[-1][iy + 1], top_g[-1][iy]))
        fe0.material_index = fe1.material_index = 1
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_l].uv = (lp.vert.co.y * 2.2, lp.vert.co.x * 1.4)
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
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
    for f in sorted(set(range(t_imp, 1272, 2)) | {t_imp, 1236, 1266, 1270}):
        dt = max(0.0, (f - t_imp) / float(C.FPS))
        pos = start_pos + vel * dt + Vector((0.0, 0.0, -4.4 * dt * dt))
        rot = Euler((r0.x + rot_vel.x * dt, r0.y + rot_vel.y * dt, r0.z + rot_vel.z * dt), "XYZ")
        obj.location, obj.rotation_euler = pos, rot
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(1100 if pre_visible else t_imp, 1270)], total_frames=C.TOTAL_FRAMES)


def _build_impact_vfx(col: Any, mats: dict[str, Any], env_root: Any) -> dict[str, Any]:
    """Directional oak splinter-dust trail + 68 flying wood-chips along cannonball impact path + 42 spark streaks."""
    t_imp = C.TARGET_IMPACT_F
    imp_pos = Vector((C.TARGET_X - 0.24, -0.02, C.BORE_Z + 0.02))
    # Aligned along cannonball glancing impact path (+X, slight -Y toward camera side, slight +Z rise)
    trail_dir = Vector((0.92, -0.22, 0.28)).normalized()
    trail_rot = trail_dir.to_track_quat("X", "Z").to_euler()

    # 1. 3 organic directional oak-sawdust trail ribbons streaming along the cannonball path (ZERO grey cotton balls!)
    trail_specs = (
        (0.54, 0.058, 0.052, ( 0.00,  0.00,  0.00), ( 0.0,  0.0,  0.0), 2.3),
        (0.46, 0.048, 0.044, ( 0.08, -0.02,  0.05), ( 0.0, -6.0, -5.0), 6.1),
        (0.42, 0.045, 0.042, ( 0.06,  0.03, -0.03), ( 0.0,  5.0,  6.0), 10.7),
    )
    dust_trails = []
    for i, (lx, ry, rz, (ox, oy, oz), r_off, sd) in enumerate(trail_specs):
        pl = BVFX._forward_plume_lobe(
            f"VFX_Impact_DustTrail_{i}", 4, lx, ry, rz, 0.30, sd,
            col, mats["impact_dust"], env_root, (imp_pos.x + ox, imp_pos.y + oy, imp_pos.z + oz),
        )
        pl.rotation_euler = Euler((trail_rot.x + math.radians(r_off[0]), trail_rot.y + math.radians(r_off[1]), trail_rot.z + math.radians(r_off[2])), "XYZ")
        dust_trails.append(pl)

    # 2. 68 fine directional oak wood-chips & micro-splinters spraying cleanly along the impact trajectory cone
    bm_ch = bmesh.new()
    for i in range(68):
        ang = (i * 2.399963) % (2.0 * math.pi)
        u_d = ((i * 0.618034) % 1.0) ** 0.85
        along = 0.04 + 0.62 * u_d
        spr = (0.018 + 0.155 * ((i * 0.754877) % 1.0)) * (0.28 + 0.72 * u_d)
        vdir = (trail_dir + Vector((0.0, spr * math.cos(ang), spr * math.sin(ang)))).normalized()
        c_pos = trail_dir * along + Vector((0.0, spr * math.cos(ang), spr * math.sin(ang)))
        rot_m = vdir.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(i * 1.1, 4, "X")
        cl = 0.018 + 0.034 * ((i * 0.431) % 1.0)
        cw = 0.004 + 0.009 * ((i * 0.569) % 1.0)
        ct = 0.002 + 0.003 * ((i * 0.317) % 1.0)
        bmesh.ops.create_cube(bm_ch, size=1.0, matrix=Matrix.Translation(c_pos) @ rot_m @ Matrix.Diagonal((cl, cw, ct, 1.0)))
    bmesh.ops.recalc_face_normals(bm_ch, faces=bm_ch.faces)
    wood_chips = _mesh_obj("VFX_Impact_WoodChips", bm_ch, col, [mats["target_wood"]], parent=env_root, loc=tuple(imp_pos), smooth=False, shadow=False)

    # 3. 42 crisp tiny golden spark streaks spraying along the cannonball strike cone
    bm_sp = bmesh.new()
    for i in range(42):
        ang = (i * 2.399963) % (2.0 * math.pi)
        dx = -0.10 + 0.78 * ((i * 0.618034) % 1.0)
        spr = 0.14 + 0.48 * ((i * 0.754877) % 1.0)
        vdir = Vector((dx, spr * math.cos(ang), spr * math.sin(ang))).normalized()
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=6, radius1=0.0007, radius2=0.0013,
                              depth=0.020 + 0.024 * ((i * 0.431) % 1.0), matrix=Matrix.Translation(vdir * (0.08 + 0.44 * ((i * 0.517) % 1.0))) @ rot_m)
    sparks = _mesh_obj("VFX_Impact_Sparks", bm_sp, col, [mats["spark_amber"]], parent=env_root, loc=tuple(imp_pos), shadow=False)

    flash = BVFX._point_light("Light_Impact_Flash", (imp_pos.x - 0.18, 0.22, imp_pos.z + 0.14), (1.0, 0.56, 0.14), 0.14, col, env_root)

    for f in sorted(set(range(t_imp - 1, 1272, 2)) | {t_imp - 1, t_imp, t_imp + 4, 1236, 1252, 1266}):
        u = C.smoothstep(float(t_imp), float(t_imp + 24), float(f))
        fade = 1.0 - C.smoothstep(float(t_imp + 12), float(t_imp + 38), float(f))
        sp_sc = max(0.05, 0.35 + 1.05 * u)
        sparks.scale = (sp_sc, sp_sc, sp_sc)
        sparks.keyframe_insert("scale", frame=f)
        ch_sc = max(0.06, 0.40 + 1.05 * u)
        wood_chips.scale = (ch_sc * (0.95 + 0.22 * u), ch_sc, ch_sc)
        wood_chips.keyframe_insert("scale", frame=f)
        flash.data.energy = 18.0 * C.smoothstep(float(t_imp - 1), float(t_imp + 2), float(f)) * fade
        flash.data.keyframe_insert("energy", frame=f)
        for i, pl in enumerate(dust_trails):
            ox, oy, oz = trail_specs[i][3]
            pl.location = tuple(imp_pos + Vector((ox, oy, oz)) + trail_dir * (0.16 * u))
            sx = max(0.05, (0.48 + 1.08 * u) * (0.28 + 0.72 * fade))
            sr = max(0.04, (0.55 + 0.85 * u) * (0.24 + 0.76 * fade))
            pl.scale = (sx, sr, sr)
            pl.keyframe_insert("location", frame=f)
            pl.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp([*dust_trails, wood_chips, sparks, flash.data], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (*dust_trails, wood_chips, sparks, flash):
        SA.keyframe_visibility(obj, [(t_imp, 1270)], total_frames=C.TOTAL_FRAMES)
    return {"dust_puffs": dust_trails, "wood_chips": wood_chips, "sparks": sparks, "flash": flash}


def build_target_debris_and_impact_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build authentic 3-cornered tricorne hat, buttons, jagged oak splinters & directional splinter-dust impact trail."""
    env_root = local_roots.get("env")
    t_imp = C.TARGET_IMPACT_F
    tx, tz = C.TARGET_X, C.BORE_Z
    m_felt, m_brass, m_plume = mats["tricorne_felt"], mats["redcoat_brass"], mats["plume_feather"]
    m_oak, m_split = mats["oak_deck"], mats["target_wood"]
    pieces: list[Any] = []

    # 1-2. Authentic 3-cornered cocked charcoal British Tricorne Hat + ivory plume flying upward in clear 3/4 silhouette!
    hat = _mesh_obj("Debris_Tricorne_Hat", _build_tricorne_hat_bm(), col, [m_felt, m_brass], parent=env_root)
    sol_h = hat.modifiers.new("HatThick", type="SOLIDIFY")
    sol_h.thickness, sol_h.offset = 0.0035, 0.0
    hat_rot0 = Euler((math.radians(10.0), math.radians(-8.0), math.radians(-38.0)), "XYZ")
    _animate_ballistic_piece(hat, Vector((tx + 0.02, 0.0, tz + 0.205)), Vector((0.45, -0.18, 3.25)), Vector((2.6, 1.8, 3.2)), t_imp, pre_visible=True, pre_rot=hat_rot0)
    plume = _mesh_obj("Debris_Tricorne_Plume", _build_plume_bm(), col, [m_plume], parent=hat, loc=(0.042, -0.112, 0.088))
    SA.keyframe_visibility(plume, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)
    pieces.extend([hat, plume])

    # 3-10. 8 Realistic ~1.8cm Domed Antique-Brass Uniform Buttons popping cleanly off his coat
    for i in range(8):
        ang = (i * 2.399963) % (2.0 * math.pi)
        bm_bt = bmesh.new()
        bmesh.ops.create_uvsphere(bm_bt, u_segments=14, v_segments=8, radius=0.009, matrix=Matrix.Diagonal((1.0, 1.0, 0.45, 1.0)))
        btn = _mesh_obj(f"Debris_Brass_Button_{i}", bm_bt, col, [m_brass], parent=env_root)
        p0 = Vector((tx - 0.11, -0.05 + 0.10 * (i % 2), tz - 0.26 - 0.065 * (i // 2)))
        vel = Vector((-0.55 + 1.75 * ((i * 0.618) % 1.0), 1.55 * math.cos(ang), 1.15 + 1.55 * abs(math.sin(ang))))
        _animate_ballistic_piece(btn, p0, vel, Vector((16.0, 20.0, 14.0)), t_imp, pre_visible=False)
        pieces.append(btn)

    # 11-22. 12 Jagged Splintered Oak Planks exploding behind/right of Redcoat (strictly clear of his face & cannonball!)
    for i in range(12):
        ang = (i * 2.399963 + 0.35) % (2.0 * math.pi)
        lx = 0.24 + 0.30 * ((i * 0.618) % 1.0)
        ly = 0.055 + 0.055 * ((i * 0.754) % 1.0)
        lz = 0.018 + 0.018 * ((i * 0.431) % 1.0)
        pl = _mesh_obj(f"Debris_Splinter_Plank_{i:02d}", _build_jagged_splinter_bm(lx, ly, lz, i), col, [m_oak, m_split], parent=env_root, smooth=False)
        p0 = Vector((tx + 0.45 + 0.25 * (i % 3), 0.35 + 0.65 * math.sin(ang), tz - 0.18 + 0.55 * math.cos(ang)))
        vel = Vector((2.6 + 2.4 * ((i * 0.618) % 1.0), 1.45 * math.cos(ang) + 0.35, 1.2 + 2.4 * (0.5 + 0.5 * math.sin(ang))))
        rvel = Vector((10.0 + 14.0 * math.cos(ang), 14.0 * math.sin(ang), 12.0 + 12.0 * ((i * 0.37) % 1.0)))
        _animate_ballistic_piece(pl, p0, vel, rvel, t_imp, pre_visible=False)
        pieces.append(pl)

    vfx = _build_impact_vfx(col, mats, env_root)
    return {"debris_pieces": pieces, **vfx}
