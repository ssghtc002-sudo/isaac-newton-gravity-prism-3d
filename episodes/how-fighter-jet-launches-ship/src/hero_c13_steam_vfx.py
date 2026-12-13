"""hero_c13_steam_vfx.py — Volumetric Wispy Deck Steam (matching 1868), Surging Breech Steam, Force Chevrons & 72 Holdback Sparks (Ep #16, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import hero_jet_vfx_meshes as JVM
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_wispy_shell(
    col: Any, name: str, length: float, r0: float, r1: float, mat: Any, parent: Any,
    loc: tuple[float, float, float], *, amp: float = 0.09, seed: float = 1.0,
) -> Any:
    """Organic noise-rippled 3D open-lathe mist/spray shell along `+X` with UV.x axial fade."""
    bm, nx, nr = bmesh.new(), 24, 28
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(nx + 1):
        u = i / float(nx)
        x, rad = u * length, C.lerp(r0, r1, u)
        ring = []
        for j in range(nr):
            th = 2.0 * math.pi * j / nr
            rip = 1.0 + amp * (math.sin(u * 11.0 + th * 3.0 + seed) * 0.6 + math.cos(u * 19.0 - th * 5.0 + seed * 1.7) * 0.4)
            ring.append(bm.verts.new((x, rad * rip * math.cos(th), rad * rip * math.sin(th))))
        rings.append(ring)
    for i in range(nx):
        u0, u1 = i / float(nx), (i + 1) / float(nx)
        for j in range(nr):
            jn, v0, v1 = (j + 1) % nr, j / float(nr), (j + 1) / float(nr)
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_rising_wispy_veil(
    col: Any, name: str, height: float, r_base: float, r_top: float, drift_x: float, drift_y: float,
    mat: Any, parent: Any, loc: tuple[float, float, float], *, seed: float = 1.0,
) -> Any:
    """Tall undulating rising wispy steam plume curling naturally UP and leeward from catapult slot (matching 1868 quality, ZERO flat ribbons!)."""
    bm, nz, nr = bmesh.new(), 22, 24
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(nz + 1):
        u = i / float(nz)
        cx = drift_x * (u ** 1.25) + 0.10 * math.sin(u * 7.4 + seed)
        cy = drift_y * (u ** 1.18) + 0.08 * math.cos(u * 9.2 + seed * 1.4)
        cz = u * height
        rad_x = C.lerp(r_base, r_top, u ** 0.72) * 1.35
        rad_y = C.lerp(r_base, r_top, u ** 0.72) * 0.85
        ring = []
        for j in range(nr):
            th = 2.0 * math.pi * j / nr
            rip = 1.0 + 0.24 * math.sin(u * 10.5 + th * 3.0 + seed) + 0.14 * math.cos(u * 17.0 - th * 4.0 + seed * 1.8)
            ring.append(bm.verts.new((cx + rad_x * rip * math.cos(th), cy + rad_y * rip * math.sin(th), cz)))
        rings.append(ring)
    for i in range(nz):
        u0, u1 = i / float(nz), (i + 1) / float(nz)
        for j in range(nr):
            jn, v0, v1 = (j + 1) % nr, j / float(nr), (j + 1) / float(nr)
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def _make_force_chevron(col: Any, name: str, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Sleek beveled glowing 3D diegetic force chevron (`>`) inside C-13 cylinder showing pressurized steam thrust."""
    bm = bmesh.new()
    # Chevron arms pointing +X in X-Z plane (thin along Y so visible from -Y camera inside cutaway bore!)
    pts_2d = ((-0.095, 0.105), (-0.030, 0.105), (0.085, 0.0), (-0.030, -0.105), (-0.095, -0.105), (0.015, 0.0))
    hy = 0.016
    vl = [bm.verts.new((px, -hy, pz)) for px, pz in pts_2d]
    vr = [bm.verts.new((px,  hy, pz)) for px, pz in pts_2d]
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vl[i], vl[j], vr[j], vr[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def _make_shear_starburst(col: Any, name: str, hx: float, hz: float, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Tiny (`<=0.025m`) wafer-thin 4-point anisotropic diamond starburst streak right at fracture gap (ZERO spheres!)."""
    bm = bmesh.new()
    for ax, az, w in ((hx, 0.0022, 0.0012), (0.0024, hz, 0.0012)):
        pts = ((-ax, 0.0, 0.0), (0.0, 0.0, az), (ax, 0.0, 0.0), (0.0, 0.0, -az))
        vf, vb = [bm.verts.new((px, -w, pz)) for px, _, pz in pts], [bm.verts.new((px, w, pz)) for px, _, pz in pts]
        bm.faces.new(list(reversed(vf))); bm.faces.new(vb)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def build_steam_sparks_and_highlights(col: Any, mats: dict[str, Any], root: Any, make_cyl: Callable[..., Any]) -> dict[str, Any]:
    """Volumetric wispy carrier deck steam (ZERO cotton-balls/ribbons), surging breech steam, force chevrons & 72 holdback sparks."""
    vfx_root = _link(col, bpy.data.objects.new("Hero_Catapult_VFX_Root", None), root)

    # 1. Surging white-hot pressurized breech steam filling cylinder behind advancing piston (0960 & 1192)
    breech_x0 = -1.75
    ch_steams: list[tuple[Any, float]] = []
    for side, sy, r_a, r_b, sd, spin_deg in (
        ("R_Outer", -C.CYL_Y_OFFSET, 0.205, 0.218, 6.1,  52.0),
        ("R_Mid",   -C.CYL_Y_OFFSET, 0.155, 0.175, 2.7, -64.0),
        ("R_Core",  -C.CYL_Y_OFFSET, 0.095, 0.125, 9.3,  78.0),
        ("L_Core",   C.CYL_Y_OFFSET, 0.150, 0.180, 3.4,  44.0),
    ):
        st_o = make_wispy_shell(col, f"Hero_Steam_Chamber_{side}", 1.0, r_a, r_b, mats["steam_chamber_mist"], vfx_root, (breech_x0, sy, C.CYL_Z), amp=0.14, seed=sd)
        SA.keyframe_visibility(st_o, ((868, 1392),), total_frames=C.TOTAL_FRAMES)
        ch_steams.append((st_o, spin_deg))

    # 2. Delicate rising wispy slot-leak curtains (REPLACES the two crumpled-paper marshmallow blobs in 0960/1192!)
    slot_vents: list[Any] = []
    for idx, (vx, vy, vz, h, r0, r1, dx, dy) in enumerate((
        (-1.55, -0.40, -0.52, 0.62, 0.05, 0.22, -0.18, 0.24),
        (-1.18, -0.40, -0.52, 0.56, 0.04, 0.20, -0.14, 0.28),
        (-1.38,  0.42, -0.52, 0.68, 0.05, 0.24, -0.16, 0.30),
    ), start=1):
        sv = make_rising_wispy_veil(col, f"Hero_Steam_SlotWisp_{idx}", h, r0, r1, dx, dy, mats["steam_slot_puff"], vfx_root, (vx, vy, vz), seed=idx * 4.7)
        SA.keyframe_visibility(sv, ((876, 1390),), total_frames=C.TOTAL_FRAMES)
        slot_vents.append(sv)

    # 3. Four glowing diegetic pressurized steam force chevrons (`>>>`) surging inside cutaway bore (0960 & 1192)
    chevrons: list[Any] = []
    for ci in range(4):
        ch = _make_force_chevron(col, f"Hero_Steam_ForceChevron_{ci+1}", mats["steam_chevron_glow"], vfx_root, (-1.55 + ci * 0.22, -C.CYL_Y_OFFSET - 0.02, C.CYL_Z))
        SA.keyframe_visibility(ch, ((885, 1388),), total_frames=C.TOTAL_FRAMES)
        chevrons.append(ch)

    for fi in SA.collect_adaptive_keyframes(1392, (), base_step=4, dense_windows=((868, 920), (950, 975), (1070, 1215))):
        if fi < 868:
            continue
        p_norm = C.clamp(C.steam_pressure_psi(float(fi)) / 1050.0, 0.0, 1.0)
        u_b = (fi - 868.0) / 524.0
        piston_tail = C.shuttle_x(float(fi)) - 0.68
        span_x = max(0.95, piston_tail - breech_x0)
        rad_s = 0.62 + 0.38 * (p_norm ** 0.50)
        for k, (st_o, spin_deg) in enumerate(ch_steams):
            pulse = 1.0 + 0.06 * math.sin(fi * 0.28 + k * 1.4)
            st_o.scale = (span_x, rad_s * pulse, rad_s * pulse)
            st_o.rotation_euler = Euler((math.radians(spin_deg * u_b), 0.0, 0.0), "XYZ")
            st_o.keyframe_insert("scale", frame=fi); st_o.keyframe_insert("rotation_euler", frame=fi)
        for k, sv in enumerate(slot_vents):
            sv_s = 0.55 + 0.45 * (p_norm ** 0.55)
            sv.scale = (sv_s, sv_s * (0.94 + 0.08 * math.sin(fi * 0.21 + k)), sv_s)
            sv.keyframe_insert("scale", frame=fi)
        # Position 4 glowing force chevrons evenly in pressurized steam pocket behind piston face!
        for ci, ch in enumerate(chevrons):
            frac = ((ci + ((fi - 885) * 0.028) % 1.0) / 4.0)
            cx = C.lerp(breech_x0 + 0.14, piston_tail - 0.12, C.clamp(frac, 0.06, 0.94))
            sc = (0.72 + 0.35 * p_norm) * (0.85 + 0.25 * math.sin(math.pi * frac))
            ch.location = (cx, -C.CYL_Y_OFFSET - 0.02, C.CYL_Z)
            ch.scale = (sc, sc, sc)
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)

    # 4. Multi-layered feathered RISING wispy carrier deck steam drifting naturally across catapult track (0120/0297/1620/1955)
    deck_wisps: list[Any] = []
    deck_stations = (
        (-2.60, 0.92, 0.12, 0.44, -0.35, 0.65),
        (-1.25, 1.05, 0.10, 0.46, -0.25, 0.72),
        (-0.20, 0.88, 0.09, 0.38, -0.18, 0.62),
        ( 0.85, 1.15, 0.11, 0.48,  0.22, 0.78),
        ( 1.95, 1.25, 0.12, 0.54,  0.30, 0.86),
        ( 5.80, 1.45, 0.15, 0.68,  0.45, 1.10),
        (16.00, 1.65, 0.18, 0.78,  0.60, 1.28),
        (31.00, 1.75, 0.18, 0.82,  0.65, 1.35),
        (48.00, 1.70, 0.18, 0.80,  0.60, 1.30),
        (66.00, 1.60, 0.16, 0.74,  0.55, 1.22),
    )
    for idx, (x0, h, r0, r1, dx, dy) in enumerate(deck_stations, start=1):
        f_pass = next((fi for fi in range(1391, 1811) if C.shuttle_x(float(fi)) - 1.2 >= x0), 1811)
        vis_wins: list[tuple[int, int]] = [(1, C.EV["cutaway_dive"] - 1)]
        if f_pass <= 1806:
            vis_wins.append((f_pass, 1810))
        vis_wins.append((1911, C.TOTAL_FRAMES))
        for lay, (xo, yo, h_m, r_m, sd_off) in enumerate(((0.0, 0.04, 1.0, 1.0, 1.9), (0.35, 0.14, 0.78, 0.84, 5.3)), start=1):
            w_o = make_rising_wispy_veil(col, f"Hero_Deck_SteamWisp_{idx}_{lay}", h * h_m, r0 * r_m, r1 * r_m, dx, dy, mats["steam_plume"], vfx_root, (x0 + xo, yo, 0.012), seed=idx * sd_off)
            SA.keyframe_visibility(w_o, tuple(vis_wins), total_frames=C.TOTAL_FRAMES)
            deck_wisps.append(w_o)

    # 5. Soft multi-layered feathered curling carrier deck steam drifting over bow edge (f=1911..2040 -> 1955, ZERO speckled wedge!)
    bow_wisps: list[Any] = []
    for bi, (bx, by, bz, blen, rmid, lz, dy, sd) in enumerate((
        (86.2,  0.10, 0.16, 4.60, 0.62, 0.85,  0.70, 1.9),
        (87.8, -0.35, 0.22, 4.80, 0.72, 1.05,  0.95, 4.3),
        (89.0,  0.45, 0.28, 4.40, 0.68, 1.15,  1.20, 6.7),
        (89.8, -0.15, 0.20, 3.90, 0.56, 0.78,  0.65, 9.1),
        (88.4,  0.80, 0.34, 4.90, 0.78, 1.32,  1.45, 11.5),
    ), start=1):
        bw = JVM.make_curling_bow_steam(col, f"Hero_Bow_DeckSteam_{bi}", blen, rmid, lz, dy, mats["bow_deck_steam"], vfx_root, (bx, by, bz), seed=sd)
        SA.keyframe_visibility(bw, ((1911, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        bow_wisps.append(bw)

    # 6. Vigorous white pressurized catapult-slot steam streaming back behind accelerating shuttle & nose gear (f=1391..1810 -> 1620!)
    trails = [
        make_wispy_shell(col, f"Hero_Catapult_SteamTrail_{k}", -1.0, 0.16 + 0.05 * k, 0.52 + 0.12 * k, mats["steam_catapult_trail"], vfx_root, (0.0, 0.08 * (k - 2), 0.16 + 0.08 * k), amp=0.18, seed=k * 3.7)
        for k in (1, 2, 3)
    ]
    for tr in trails:
        SA.keyframe_visibility(tr, ((1391, 1810),), total_frames=C.TOTAL_FRAMES)
    for fi in SA.collect_adaptive_keyframes(1810, C.HARD_CUT_PRE_FRAMES, base_step=6):
        if fi < 1391: continue
        sx, fade = C.shuttle_x(float(fi)), 1.0 - C.smoothstep(1795.0, 1810.0, float(fi))
        for k, tr in enumerate(trails, start=1):
            tr.location = (sx - 0.35 - 0.45 * (k - 1), 0.06 + 0.14 * (k - 1), 0.16 + 0.09 * (k - 1))
            tr.scale = (min(30.0, max(4.2, sx - 0.8)) * (0.82 + 0.12 * k), (0.95 + 0.16 * k) * fade, (0.90 + 0.14 * k) * fade)
            tr.keyframe_insert("location", frame=fi); tr.keyframe_insert("scale", frame=fi)
    for r_idx, (rx0, rh, rr0, rr1, rdx, rdy) in enumerate((
        (22.0, 1.55, 0.16, 0.72, -1.65, 0.95), (27.5, 1.65, 0.16, 0.76, -1.85, 1.05),
        (32.5, 1.50, 0.15, 0.68, -1.75, 0.90), (36.8, 1.35, 0.14, 0.62, -1.60, 0.82),
        (40.5, 1.15, 0.12, 0.54, -1.35, 0.72), (43.0, 0.95, 0.10, 0.44, -1.10, 0.60),
    ), start=1):
        fp = next((fi for fi in range(1391, 1811) if C.shuttle_x(float(fi)) - 0.25 >= rx0), 1811)
        if fp <= 1806:
            rw = make_rising_wispy_veil(col, f"Hero_LaunchSlot_SteamWisp_{r_idx}", rh, rr0, rr1, rdx, rdy, mats["wb_slot_steam"], vfx_root, (rx0, 0.02, 0.02), seed=r_idx * 5.1)
            SA.keyframe_visibility(rw, ((fp, 1810),), total_frames=C.TOTAL_FRAMES)
            deck_wisps.append(rw)

    # 7. 64 tight directional amber-white steel-shear sparks + tiny <=0.024m flat anisotropic starburst right at fracture gap (ZERO round spheres!)
    sparks: list[Any] = []
    for i in range(64):
        ang = -0.35 + (2.0 * math.pi * i) / 64.0 + 0.19 * (i % 7)
        elev = 0.08 + 0.82 * ((i * 11) % 17) / 16.0
        spd = 2.0 + 3.6 * ((i * 7) % 13) / 12.0
        vx, vy, vz = spd * math.cos(ang), spd * math.sin(ang) * 0.62, spd * elev
        slen = 0.056 + 0.088 * ((spd - 2.0) / 3.6)
        s_mat = mats["holdback_shear_flash"] if (i % 3 == 0) else mats["spark_amber"]
        sp = make_cyl(col, f"Hero_Holdback_Spark_{i+1:02d}", (0.0, 0.0, 0.0), (0.0, 0.0, slen), 0.0010, 0.00016, s_mat, vfx_root, segs=6)
        sp.visible_shadow = False
        SA.keyframe_visibility(sp, ((1177, 1206),), total_frames=C.TOTAL_FRAMES)
        for fi in range(1177, 1207, 2):
            dt = (fi - 1177.0) / float(C.FPS)
            sp.location = (-0.25 + vx * dt, vy * dt, max(0.02, 0.07 + vz * dt - 4.9 * dt * dt))
            sp.rotation_euler = Vector((vx, vy, vz - 9.8 * dt)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
        sparks.append(sp)

    shear_flash = _make_shear_starburst(col, "Hero_Holdback_ShearFlash", 0.024, 0.011, mats["holdback_shear_flash"], vfx_root, (-0.25, -0.01, 0.068))
    SA.keyframe_visibility(shear_flash, ((1177, 1196),), total_frames=C.TOTAL_FRAMES)
    for fi, sc in ((1177, 0.85), (1182, 1.05), (1192, 0.90), (1195, 0.35), (1196, 0.08)):
        shear_flash.scale = (sc, sc, sc); shear_flash.keyframe_insert("scale", frame=fi)

    fl_d = bpy.data.lights.new("Hero_Holdback_PopFlash", type="POINT")
    fl_d.color, fl_d.shadow_soft_size = (1.0, 0.56, 0.14), 0.06
    fl_o = _link(col, bpy.data.objects.new("Hero_Holdback_PopFlash", fl_d), vfx_root)
    fl_o.location, fl_o.visible_glossy = (-0.24, -0.06, 0.11), False
    for fi, en in ((1, 0.0), (1175, 0.0), (1178, 320.0), (1192, 110.0), (1199, 40.0), (1207, 0.0)):
        fl_d.energy = en; fl_d.keyframe_insert("energy", frame=fi)
    return {
        "vfx_root": vfx_root, "chamber_steams": [s for s, _ in ch_steams], "slot_vents": slot_vents,
        "chevrons": chevrons, "deck_wisps": deck_wisps, "bow_wisps": bow_wisps, "trails": trails, "sparks": sparks, "pop_flash": fl_o,
    }
