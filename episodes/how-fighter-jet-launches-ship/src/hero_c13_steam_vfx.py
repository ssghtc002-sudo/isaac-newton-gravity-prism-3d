"""hero_c13_steam_vfx.py — 3D Billowy Catapult Steam Plumes, Continuous Breech Flood & Holdback Sparks (Ep #16, <= 220 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import catapult_contract as C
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
    bm = bmesh.new()
    nx, nr = 24, 28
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
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_soft_steam_puff(
    col: Any, name: str, rx: float, ry: float, rz: float, mat: Any, parent: Any,
    loc: tuple[float, float, float], *, seed: float = 1.0,
) -> Any:
    """Soft displaced organic 3D steam puff cloud with smooth axial/vertical UV.x feathering (zero stiff ribbons)."""
    bm = bmesh.new()
    nu, nv = 24, 16
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(nv + 1):
        v = i / float(nv)
        phi = math.pi * C.clamp(v, 0.04, 0.96)
        sp, cp = math.sin(phi), math.cos(phi)
        ring = []
        for j in range(nu):
            th = 2.0 * math.pi * j / nu
            rip = 1.0 + 0.16 * math.sin(phi * 4.0 + th * 3.0 + seed) + 0.10 * math.cos(phi * 6.0 - th * 2.0 + seed * 1.7)
            ring.append(bm.verts.new((rx * rip * sp * math.cos(th), ry * rip * sp * math.sin(th), rz * rip * (-cp))))
        rings.append(ring)
    for i in range(nv):
        u0, u1 = i / float(nv), (i + 1) / float(nv)
        for j in range(nu):
            jn, v0, v1 = (j + 1) % nu, j / float(nu), (j + 1) / float(nu)
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_3d_billow_plume(
    col: Any, name: str, length: float, r0: float, r1: float, rise_h: float, drift_y: float,
    mat: Any, parent: Any, loc: tuple[float, float, float], *, seed: float = 1.0, max_z: float | None = None,
) -> Any:
    """Low-hugging 3D multi-lobe deck steam shell drifting away/aft (`+Y`), strictly height-clamped below jet fuselage."""
    bm = bmesh.new()
    nx, nr = 32, 24
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(nx + 1):
        u = i / float(nx)
        cx = u * length
        cy = drift_y * (u ** 1.24) + 0.12 * math.sin(u * 8.2 + seed) + 0.05 * math.cos(u * 15.5 + seed * 1.9)
        cz = 0.05 + rise_h * (u ** 1.05) + 0.05 * math.sin(u * 11.4 + seed * 1.4) + 0.02 * math.cos(u * 21.0 + seed * 0.7)
        lobe_env = 0.44 + 0.56 * (max(0.0, math.sin(math.pi * C.clamp(u * 0.92 + 0.04, 0.04, 0.96))) ** 0.45)
        puff = 1.0 + 0.18 * math.sin(u * 16.0 + seed * 1.3)
        rad_base = C.lerp(r0, r1, u ** 0.76) * lobe_env * puff
        ring = []
        for j in range(nr):
            th = 2.0 * math.pi * j / nr
            billow = 1.0 + 0.22 * math.sin(u * 14.0 + th * 2.0 + seed) + 0.14 * math.cos(u * 23.0 - th * 3.0 + seed * 2.1)
            ry = rad_base * billow * 1.18
            rz = rad_base * billow * 0.72
            vz = cz + rz * math.sin(th)
            if max_z is not None:
                vz = min(max_z - loc[2], vz)
            ring.append(bm.verts.new((cx, cy + ry * math.cos(th), max(0.01, vz))))
        rings.append(ring)
    for i in range(nx):
        u0, u1 = i / float(nx), (i + 1) / float(nx)
        for j in range(nr):
            jn, v0, v1 = (j + 1) % nr, j / float(nr), (j + 1) / float(nr)
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def build_steam_sparks_and_highlights(col: Any, mats: dict[str, Any], root: Any, make_cyl: Callable[..., Any]) -> dict[str, Any]:
    """Translucent counter-scrolling breech steam, soft slot puffs, low/+Y-drifting deck steam & aft trail + holdback sparks."""
    vfx_root = _link(col, bpy.data.objects.new("Hero_Catapult_VFX_Root", None), root)

    # 1. Translucent counter-scrolling breech steam (2 wispy layers in cutaway cylinder R + 1 light core in far L)
    breech_x0 = -1.75
    ch_steams: list[tuple[Any, float]] = []
    for side, sy, r_a, r_b, sd, spin_deg in (
        ("R_Outer", -C.CYL_Y_OFFSET, 0.195, 0.210, 6.1,  42.0),
        ("R_Core",  -C.CYL_Y_OFFSET, 0.115, 0.145, 9.3, -54.0),
        ("L_Core",   C.CYL_Y_OFFSET, 0.135, 0.165, 3.4,  34.0),
    ):
        st_o = make_wispy_shell(col, f"Hero_Steam_Chamber_{side}", 1.0, r_a, r_b, mats["steam_chamber_mist"], vfx_root, (breech_x0, sy, C.CYL_Z), amp=0.12, seed=sd)
        SA.keyframe_visibility(st_o, ((868, 1392),), total_frames=C.TOTAL_FRAMES)
        ch_steams.append((st_o, spin_deg))

    # 2. Soft low-opacity feathered steam puffs rising aft of GOYAL S MO stencil (zero stiff paper ribbons)
    slot_vents: list[Any] = []
    for idx, (vx, vy, vz, rx, ry, rz) in enumerate((
        (-1.58, -0.44, -0.46, 0.18, 0.14, 0.14),
        (-1.28, -0.42, -0.44, 0.16, 0.13, 0.13),
        (-1.46,  0.42, -0.46, 0.17, 0.14, 0.14),
    ), start=1):
        sv_out = make_soft_steam_puff(col, f"Hero_Steam_SlotVent_{idx}", rx, ry, rz, mats["steam_slot_puff"], vfx_root, (vx, vy, vz), seed=idx * 4.2)
        SA.keyframe_visibility(sv_out, ((874, 1390),), total_frames=C.TOTAL_FRAMES)
        slot_vents.append(sv_out)

    for fi in SA.collect_adaptive_keyframes(1392, (), base_step=4, dense_windows=((868, 920), (950, 975), (1070, 1210))):
        if fi < 868:
            continue
        p_norm = C.clamp(C.steam_pressure_psi(float(fi)) / 1050.0, 0.0, 1.0)
        u_b = (fi - 868.0) / 524.0
        span_x = max(0.85, (C.shuttle_x(float(fi)) - 0.70) - breech_x0)
        rad_s = 0.56 + 0.42 * (p_norm ** 0.55)
        for k, (st_o, spin_deg) in enumerate(ch_steams):
            pulse = 1.0 + 0.05 * math.sin(fi * 0.24 + k * 1.4)
            st_o.scale = (span_x, rad_s * pulse, rad_s * pulse)
            st_o.rotation_euler = Euler((math.radians(spin_deg * u_b), 0.0, 0.0), "XYZ")
            st_o.keyframe_insert("scale", frame=fi)
            st_o.keyframe_insert("rotation_euler", frame=fi)
        for k, sv in enumerate(slot_vents):
            sv_s = 0.52 + 0.48 * (p_norm ** 0.60)
            sv.scale = (sv_s, sv_s * (0.94 + 0.10 * math.sin(fi * 0.19 + k)), sv_s * 1.06)
            sv.keyframe_insert("scale", frame=fi)

    # 3. Low wispy deck catapult steam curling out of slot (bounded Z<=0.62m, drifting +Y away from camera, zero smudge blobs!)
    deck_wisps: list[Any] = []
    deck_specs = (
        (-3.60,  3.1, 0.09, 0.22, 0.18, 0.58, 0.44),
        (-0.55,  2.6, 0.08, 0.20, 0.16, 0.52, 0.40),
        ( 1.45,  4.8, 0.10, 0.26, 0.24, 0.76, 0.52),
        ( 6.80,  9.5, 0.12, 0.30, 0.28, 0.94, 0.58),
        (17.00, 12.5, 0.13, 0.34, 0.32, 1.08, 0.62),
        (30.00, 14.5, 0.13, 0.36, 0.34, 1.16, 0.62),
        (46.00, 15.5, 0.13, 0.36, 0.34, 1.16, 0.62),
        (63.00, 14.5, 0.13, 0.34, 0.32, 1.10, 0.60),
    )
    for idx, (x0, ln, r0, r1, rh, dy, mz) in enumerate(deck_specs, start=1):
        # Hide deck steam ahead of shuttle (X > shuttle_x - 1.5) during launch f=1391..1810
        f_pass = next((fi for fi in range(1391, 1811) if C.shuttle_x(float(fi)) - 1.5 >= x0 + ln), 1811)
        vis_wins: list[tuple[int, int]] = [(1, C.EV["cutaway_dive"] - 1)]
        if f_pass <= 1806:
            vis_wins.append((f_pass, 1810))
        vis_wins.append((1911, C.TOTAL_FRAMES))
        w_out = make_3d_billow_plume(col, f"Hero_Deck_SteamWisp_{idx}", ln, r0, r1, rh, dy, mats["steam_plume"], vfx_root, (x0, 0.14, 0.015), seed=idx * 1.9, max_z=mz)
        w_core = make_3d_billow_plume(col, f"Hero_Deck_SteamCore_{idx}", ln * 0.88, r0 * 0.72, r1 * 0.74, rh * 0.74, dy * 0.82, mats["steam_plume"], vfx_root, (x0 + 0.25, 0.20, 0.015), seed=idx * 3.3, max_z=mz * 0.86)
        for w_o in (w_out, w_core):
            SA.keyframe_visibility(w_o, tuple(vis_wins), total_frames=C.TOTAL_FRAMES)
            deck_wisps.append(w_o)
    for fi in (1, 380, 767, 1391, 1620, 1810, 1911, 2040):
        boost = 1.08 if fi >= 1391 else 0.96
        for idx, w_o in enumerate(deck_wisps):
            w_o.scale = (1.0, boost * (0.94 + 0.04 * (idx % 3)), boost * 0.96)
            w_o.keyframe_insert("scale", frame=fi)

    # 4. Low aft catapult steam trail strictly behind nose gear (X <= shuttle_x - 1.0) & below Z=0.72m, drifting +Y
    trails = [
        make_3d_billow_plume(col, f"Hero_Catapult_SteamTrail_{k}", -1.0, 0.12 + 0.03 * k, 0.28 + 0.05 * k, 0.20 + 0.06 * k, 0.65 + 0.30 * k, mats["steam_plume"], vfx_root, (0.0, 0.14, 0.018), seed=k * 3.7, max_z=0.72)
        for k in (1, 2, 3)
    ]
    for tr in trails:
        SA.keyframe_visibility(tr, ((1391, 1810),), total_frames=C.TOTAL_FRAMES)
    for fi in SA.collect_adaptive_keyframes(1810, C.HARD_CUT_PRE_FRAMES, base_step=6):
        if fi < 1391:
            continue
        sx, fade = C.shuttle_x(float(fi)), 1.0 - C.smoothstep(1795.0, 1810.0, float(fi))
        for k, tr in enumerate(trails, start=1):
            tr.location = (sx - 1.10 - 0.55 * (k - 1), 0.12 + 0.16 * (k - 1), 0.018)
            tr.scale = (min(28.0, max(3.2, sx - 1.6)) * (0.78 + 0.12 * k), (0.94 + 0.14 * k) * fade, (0.90 + 0.06 * k) * fade)
            tr.keyframe_insert("location", frame=fi)
            tr.keyframe_insert("scale", frame=fi)

    # 5. Radial holdback release spark fan (f=1177..1206) + realistic toned PopFlash (1200 W @ f=1192)
    sparks: list[Any] = []
    for i in range(34):
        ang = (2.0 * math.pi * i) / 34.0 + 0.13 * (i % 5)
        elev = 0.12 + 0.62 * ((i * 7) % 13) / 12.0
        spd = 1.7 + 1.9 * ((i * 5) % 11) / 10.0
        vx, vy, vz = spd * math.cos(ang), spd * math.sin(ang) * 0.78, spd * elev
        sp = make_cyl(col, f"Hero_Holdback_Spark_{i+1:02d}", (0.0, 0.0, 0.0), (0.0, 0.0, 0.07 + 0.05 * (i % 3) / 2.0), 0.004, 0.0012, mats["spark_amber"], vfx_root, segs=6)
        sp.visible_shadow = False
        SA.keyframe_visibility(sp, ((1177, 1206),), total_frames=C.TOTAL_FRAMES)
        for fi in range(1177, 1207, 2):
            dt = (fi - 1177.0) / float(C.FPS)
            sp.location = (-0.24 + vx * dt, vy * dt, max(0.02, 0.22 + vz * dt - 4.9 * dt * dt))
            sp.rotation_euler = Vector((vx, vy, vz - 9.8 * dt)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi)
            sp.keyframe_insert("rotation_euler", frame=fi)
        sparks.append(sp)
    fl_d = bpy.data.lights.new("Hero_Holdback_PopFlash", type="POINT")
    fl_d.color, fl_d.shadow_soft_size = (1.0, 0.58, 0.14), 0.24
    fl_o = _link(col, bpy.data.objects.new("Hero_Holdback_PopFlash", fl_d), vfx_root)
    fl_o.location = (-0.24, -0.18, 0.22)
    for fi, en in ((1, 0.0), (1175, 0.0), (1178, 1800.0), (1192, 1200.0), (1199, 450.0), (1207, 0.0)):
        fl_d.energy = en
        fl_d.keyframe_insert("energy", frame=fi)
    return {"vfx_root": vfx_root, "chamber_steams": [s for s, _ in ch_steams], "slot_vents": slot_vents, "deck_wisps": deck_wisps, "trails": trails, "sparks": sparks, "pop_flash": fl_o}
