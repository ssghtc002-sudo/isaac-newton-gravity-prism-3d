"""hero_era_blast_debris.py — Massive AgX Blast, Velocity Arrows, Chopped Copper & Molten Slag (V2, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import studio_animation as SA

SLOPE_RAD = math.radians(30.0)


def link_bm(name: str, bm: Any, mats: list[Any] | Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    """Append materials BEFORE `bm.to_mesh` (5.3 rule) and link smooth mesh object."""
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_spark_mesh(name: str, mat: Any, sx: float = 9.0) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        pinch = 0.25 + 0.75 * math.sin(math.pi * max(0.0, min(1.0, 0.5 * (v.co.x + 1.0))))
        v.co = Vector((v.co.x * sx, v.co.y * pinch, v.co.z * pinch))
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def _make_copper_rod_segment_mesh(mats: dict[str, Any]) -> Any:
    bm, rings, segs, ring_verts = bmesh.new(), 16, 20, []
    for ri in range(rings):
        u = ri / float(rings - 1)
        x, pinch = -0.5 + u, 0.34 + 0.66 * (max(0.0, math.sin(math.pi * u)) ** 0.70)
        cz, cy, r = 0.22 * (u - 0.5) ** 2 + 0.055 * math.sin(u * 9.0), 0.03 * math.cos(u * 7.0), 0.0085 * pinch
        ring_verts.append([bm.verts.new((x, cy + r * math.cos(2.0 * math.pi * si / segs), cz + r * math.sin(2.0 * math.pi * si / segs))) for si in range(segs)])
    for ri in range(rings - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for si in range(segs): bm.faces.new((r0[si], r1[si], r1[(si + 1) % segs], r0[(si + 1) % segs]))
    bm.faces.new(list(reversed(ring_verts[0]))); bm.faces.new(ring_verts[-1])
    for f in bm.faces: f.material_index = 1 if abs(f.calc_center_median().x) > 0.34 else 0
    me = bpy.data.meshes.new("Mesh_Copper_RodSegment")
    me.materials.append(mats["copper_spear"]); me.materials.append(mats["deflection_sparks"])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def _make_velocity_arrow_obj(name: str, mat: Any, col: Any, parent: Any, dir_xz: tuple[float, float], length: float = 0.155) -> Any:
    bm, shaft_len, head_len = bmesh.new(), length * 0.62, length * 0.38
    res_s = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0.5 * shaft_len, 0.0, 0.0)) @ Matrix.Diagonal((shaft_len, 0.008, 0.015, 1.0)), verts=res_s["verts"])
    res_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=4, radius1=0.028, radius2=0.001, depth=head_len)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((shaft_len + 0.5 * head_len, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y") @ Matrix.Rotation(math.pi * 0.25, 4, "Z"), verts=res_h["verts"])
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.atan2(-dir_xz[1], dir_xz[0]), 4, "Y"), verts=bm.verts)
    obj = link_bm(name, bm, mat, col, parent=parent); obj.visible_shadow = False
    return obj


def _make_jagged_slot_blast(name: str, mat: Any, col: Any, parent: Any, *, x_c: float, x_half: float, y_min: float, y_max: float, z_half: float, vent_z: float, amp: float, seed: float) -> Any:
    bm = bmesh.new()
    for v in bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)["verts"]:
        p = v.co
        j = 1.0 + (amp * 0.45) * ((math.sin(p.x * 4.2 + p.z * 5.0 + seed) * math.cos(p.y * 4.5 - seed) + 0.55 * math.sin(p.z * 8.0 - p.x * 6.5 + seed * 1.3)) / 1.55)
        v.co = Vector((x_c + p.x * x_half * j, max(y_min, 0.5 * (y_min + y_max) + p.y * 0.5 * (y_max - y_min) * j), p.z * z_half * j))
    for sgn in (-1.0, 1.0):
        for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)["verts"]:
            p = v.co
            j = 1.0 + (amp * 0.42) * ((math.sin(p.z * 5.5 + p.x * 6.0 + seed + sgn * 1.7) + 0.45 * math.cos(p.y * 7.0 - p.z * 8.0 + seed)) / 1.45)
            flare = 1.0 + 0.44 * max(0.0, sgn * p.z)
            v.co = Vector((x_c + p.x * (x_half * 1.35) * flare * j, max(y_min + 0.002, (y_min + 0.024) + p.y * 0.024 * flare * j), sgn * (z_half * 0.90 + 0.5 * (1.0 + sgn * p.z) * vent_z * j)))
    for v in bm.verts: v.co.y = max(y_min, v.co.y)
    return link_bm(name, bm, mat, col, parent=parent)


def _make_directional_exit_cone(name: str, mat: Any, col: Any) -> Any:
    """Multi-layered wispy Beat-1C exit plasma-jet with jagged staggered back edge (ZERO triangular Dorito!)."""
    bm, rings, segs = bmesh.new(), 32, 48
    for layer_idx, (max_len, r0_l, r1_l, jag) in enumerate(((0.24, 0.009, 0.032, 0.16), (0.34, 0.012, 0.072, 0.34))):
        rv = []
        for ri in range(rings):
            u, ring = ri / float(rings - 1), []
            for si in range(segs):
                a = 2.0 * math.pi * si / segs
                x = 0.002 + max_len * u * (1.0 + jag * (0.60 * math.sin(3.0 * a + layer_idx * 1.7) + 0.40 * math.cos(6.0 * a - 1.1)))
                rr = max(0.003, (r0_l + r1_l * (u ** 0.95) * (1.0 - 0.32 * max(0.0, u - 0.55) / 0.45)) * (1.0 + (0.32 * u) * (0.62 * math.sin(5.0 * a + u * 6.0) + 0.38 * math.cos(8.0 * a - u * 5.0))))
                ring.append(bm.verts.new((x, max(0.004, 0.008 + rr * math.cos(a)), rr * math.sin(a))))
            rv.append(ring)
        for ri in range(rings - 1):
            for si in range(segs): bm.faces.new((rv[ri][si], rv[ri + 1][si], rv[ri + 1][(si + 1) % segs], rv[ri][(si + 1) % segs]))
    return link_bm(name, bm, mat, col, loc=(0.182, 0.0, C.JET_AXIS_Z))


def _make_sheared_vent_wisp(name: str, mat: Any, col: Any, parent: Any, sgn_z: float, seed: float) -> Any:
    """Organic wind-sheared exhaust/dust wisp ribbon venting strictly along angled ERA slot (±Z_local, ZERO spheres!)."""
    bm, rings, segs, rv = bmesh.new(), 22, 24, []
    for ri in range(rings):
        u = ri / float(rings - 1)
        z, rx, ry, dx = sgn_z * (0.045 + 0.360 * u), 0.012 + 0.052 * (u ** 0.85), 0.014 + 0.030 * (u ** 0.90), -0.045 * (u ** 1.35) + 0.016 * math.sin(u * 5.2 + seed)
        rv.append([bm.verts.new((-0.010 + dx + rx * (1.0 + 0.38 * math.sin(3.0 * (2.0 * math.pi * si / segs) + u * 6.0 + seed) * math.cos(2.0 * (2.0 * math.pi * si / segs) - u * 4.0)) * math.cos(2.0 * math.pi * si / segs), max(0.018, 0.036 + ry * math.sin(2.0 * math.pi * si / segs)), z + 0.018 * u * math.sin(4.0 * (2.0 * math.pi * si / segs) + seed))) for si in range(segs)])
    for ri in range(rings - 1):
        for si in range(segs): bm.faces.new((rv[ri][si], rv[ri + 1][si], rv[ri + 1][(si + 1) % segs], rv[ri][(si + 1) % segs]))
    return link_bm(name, bm, mat, col, parent=parent)


def _make_displaced_dust(name: str, mat: Any, col: Any, rad: float, seed: float) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
    for v in bm.verts:
        p = v.co
        v.co *= 1.0 + 0.38 * ((math.sin(p.x * 11.0 + seed) * math.cos(p.y * 9.0 - seed) + 0.5 * math.sin(p.z * 15.0 + seed)) / 1.5)
    return link_bm(name, bm, mat, col)


def build_chopped_rods_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """22 bold chopped copper chunks, 52 shear sparks/droplets, 64 Beat-1C exit slag + 12 entry sparks & Beat-4 splatter."""
    f_det, f_spl = C.EV["era_detonate"], C.EV["hull_fragment_splatter"]
    me_rod = _make_copper_rod_segment_mesh(mats)
    me_spark = _make_spark_mesh("Mesh_Deflection_Spark", mats["deflection_sparks"], sx=10.5)
    me_drop = _make_spark_mesh("Mesh_Copper_Droplet", mats["copper_droplet"], sx=3.4)
    rods, shear_sparks, exit_spalls, splatter = [], [], [], []

    # 1. 22 Bold Gleaming Sheared Molten Copper Rod Chunks concentrated at BOTH plate shear planes (X=-0.35..+0.08, Z=1.18..1.58)
    for idx in range(22):
        zone, wave_i = idx % 2, idx // 2
        seg_len = 0.036 + 0.034 * ((idx * 5) % 7) / 6.0
        t0 = 1038 + wave_i * 34 + (12 if zone == 1 else 0)
        t1 = min(1523, t0 + 255)
        ob = bpy.data.objects.new(f"Hero_Copper_RodSeg_{idx:02d}", me_rod)
        ob.scale = (seg_len, 1.0, 1.0); col.objects.link(ob)
        st0 = C.era_sandwich_and_flyer_state(float(max(f_det + 30, min(1450, t0 + 55))))
        x_start = C.clamp((-0.018 - st0["outer_disp_m"]) / 0.8660254 + 0.025, -0.35, -0.02) if zone == 0 else C.clamp((0.004 + st0["inner_disp_m"]) / 0.8660254 - 0.010, -0.08, 0.05)
        x_end = C.clamp(x_start + (0.210 if zone == 0 else 0.085), -0.32, 0.085)
        y_lane = -0.008 + 0.012 * (idx % 4)
        z_step0 = (0.016 + 0.014 * (wave_i % 4)) if zone == 0 else (-0.018 - 0.014 * (wave_i % 4))
        z_step1 = (0.145 + 0.026 * (wave_i % 4)) if zone == 0 else (-0.155 - 0.024 * (wave_i % 4))
        p0 = math.radians(-22.0 - 8.0 * (wave_i % 3)) if zone == 0 else math.radians(24.0 + 9.0 * (wave_i % 3))
        p1 = math.radians(-78.0 - 16.0 * (wave_i % 3)) if zone == 0 else math.radians(82.0 + 16.0 * (wave_i % 3))
        for fr, u in ((t0, 0.0), ((t0 + t1) // 2, 0.5), (t1, 1.0)):
            ob.location = Vector((C.lerp(x_start, x_end, u), y_lane, C.clamp(C.JET_AXIS_Z + C.lerp(z_step0, z_step1, u), 1.18, 1.58)))
            ob.rotation_euler = Euler((u * 2.1, C.lerp(p0, p1, u), (0.22 if zone == 0 else -0.24) * u), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        rods.append(ob)

    # 2. 52 Dense Shear Sparks & Molten Copper Droplets spraying right off BOTH flying steel shear planes
    for idx in range(52):
        is_drop, is_inner = idx >= 30, idx % 2 == 1
        t0 = 1046 + (idx * 17) % 385
        t1 = min(1522, t0 + (96 if is_drop else 68))
        ob = bpy.data.objects.new(f"VFX_Shear_{'Drop' if is_drop else 'Spark'}_{idx:02d}", me_drop if is_drop else me_spark)
        r = (0.0036 + 0.0016 * (idx % 3)) if is_drop else (0.0014 + 0.0006 * (idx % 3))
        ob.visible_shadow, ob.scale = False, (r * (2.8 if is_drop else 4.6), r * (0.95 if is_drop else 0.55), r * (0.95 if is_drop else 0.55))
        col.objects.link(ob)
        st = C.era_sandwich_and_flyer_state(float(min(1500, t0 + 20)))
        cx = ((0.004 + st["inner_disp_m"]) / 0.8660254) if is_inner else ((-0.019 - st["outer_disp_m"]) / 0.8660254)
        ang = math.radians((-76.0 + 22.0 * (idx % 6)) if is_inner else (20.0 + 22.0 * (idx % 6)))
        spd = (0.34 if is_drop else 0.30) + 0.16 * (idx % 3)
        for fr in (t0, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = Vector((min(C.MAIN_HULL_FACE_X - 0.008, cx + spd * math.cos(ang) * dt), -0.008 + 0.014 * ((idx % 4) - 1), C.JET_AXIS_Z + spd * math.sin(ang) * dt))
            ob.rotation_euler = Euler((0.0, -ang, 0.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        shear_sparks.append(ob)

    # 3. 64 Staggered Incandescent Beat-1C Exit Molten Slag Streaks (+X) + 12 Entry Splash Sparks (-X at x=0.056)
    for idx in range(64):
        ang, spread = (idx * 2.39996) % (2.0 * math.pi), 0.05 + 0.32 * ((idx * 13) % 13) / 12.0
        t0, t1 = C.EV["ordinary_armor_pierce"] + 1 + (idx % 9) * 6, min(476, C.EV["ordinary_armor_pierce"] + 88 + (idx % 9) * 6)
        ob = bpy.data.objects.new(f"VFX_Ordinary_ExitSpall_{idx:02d}", me_drop if idx % 3 == 0 else me_spark)
        r = 0.0014 + 0.0009 * (idx % 4)
        ob.visible_shadow, ob.scale = False, (r * (3.8 + 1.8 * (idx % 4)), r * 0.65, r * 0.65); col.objects.link(ob)
        vx = 0.36 + 0.46 * ((idx * 7) % 11) / 10.0
        vz, vy = vx * spread * math.sin(ang), max(-0.02, vx * spread * 0.48 * math.cos(ang))
        for fr in (t0, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = Vector((0.184 + vx * dt, 0.008 + vy * dt, C.JET_AXIS_Z + vz * dt))
            ob.rotation_euler = Euler((0.0, -math.atan2(vz, vx), math.atan2(vy, vx)), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        exit_spalls.append(ob)
    for idx in range(12):
        ang = math.radians(122.0 + 116.0 * (idx / 11.0))
        t0, t1 = 318 + (idx % 4) * 9, min(455, 396 + (idx % 4) * 9)
        ob = bpy.data.objects.new(f"VFX_Ordinary_EntrySpark_{idx:02d}", me_spark)
        r = 0.0013 + 0.0005 * (idx % 3)
        ob.visible_shadow, ob.scale = False, (r * 4.4, r * 0.6, r * 0.6); col.objects.link(ob)
        spd = 0.24 + 0.14 * (idx % 3)
        for fr in (t0, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = Vector((0.056 + spd * math.cos(ang) * dt, 0.006 + 0.012 * ((idx % 3) - 1), C.JET_AXIS_Z + spd * math.sin(ang) * dt))
            ob.rotation_euler = Euler((0.0, -ang, 0.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        exit_spalls.append(ob)

    # 4. Beat 4A Harmless Fragment Splatter bouncing OFF intact thick RHA hull at MAIN_HULL_FACE_X=0.121
    for idx in range(22):
        ang, f_hit = (idx * 2.39996) % (2.0 * math.pi), f_spl + (idx % 5) * 4
        f_in, f_out = max(1526, f_hit - 32), min(1686, f_hit + 58)
        ob = bpy.data.objects.new(f"Hero_Splatter_Drop_{idx:02d}", me_spark if idx % 2 == 0 else me_drop)
        r = 0.0026 + 0.0014 * (idx % 4)
        ob.visible_shadow, ob.scale = False, (r * 2.6, r * 0.85, r * 0.85); col.objects.link(ob)
        hy, hz = 0.075 * math.cos(ang), C.JET_AXIS_Z + 0.085 * math.sin(ang)
        hx = C.MAIN_HULL_FACE_X - 0.006 + (hz - C.JET_AXIS_Z) * math.tan(SLOPE_RAD)
        for fr, pt in ((f_in, (hx - 0.36, hy * 0.65, hz - 0.03 * math.sin(ang))), (f_hit, (hx, hy, hz)), (f_out, (hx - 0.46, hy + 0.26 * math.cos(ang), hz + 0.30 + 0.16 * math.sin(ang)))):
            ob.location = Vector(pt); ob.rotation_euler = Euler((0.0, math.radians(-35.0 if fr >= f_hit else 0.0), ang * 0.25), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="LINEAR"); SA.keyframe_visibility(ob, ((f_in, f_out),), total_frames=C.TOTAL_FRAMES)
        splatter.append(ob)
    return {"chopped": rods, "shear_sparks": shear_sparks, "exit_spalls": exit_spalls, "splatter": splatter}


def build_blast_and_scorch_vfx(col: Any, mats: dict[str, Any], brick_info: dict[str, Any]) -> dict[str, Any]:
    """Balanced AgX molten blast (950W peak, Flash=6.2, Blast=5.2), wind-sheared slot wisps <=0.075, wispy exit plume & scorch fan."""
    f_det, f_fly, f_chp, f_cl = C.EV["era_detonate"], C.EV["flyer_plates_launch"], C.EV["copper_jet_chop"], C.EV["cutaway_close"]
    f_spl, f_rev, rig_root = C.EV["hull_fragment_splatter"], C.EV["intact_hull_reveal"], brick_info["rig_root"]

    # 1. Piezo impact flash (f=55 on bare M1A2), Beat 1C entry splash (crisp & fiery at f=360!) & Beat 3A outer-plate pierce
    bm_sp = bmesh.new(); bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=0.026)
    for v in bm_sp.verts:
        n = math.sin(v.co.z * 95.0) * math.cos(v.co.y * 85.0)
        v.co.x *= 0.45 * (1.0 + 0.32 * n); v.co.y *= 1.0 + 0.35 * n; v.co.z *= 1.0 + 0.35 * n
    splash = link_bm("VFX_Copper_ImpactSplash", bm_sp, mats["copper_splash_glow"], col)
    splash.visible_shadow = False
    for f, loc, sc in (
        (53, (-0.020, 0.0, C.JET_AXIS_Z), 0.15), (56, (-0.015, 0.0, C.JET_AXIS_Z), 1.85), (104, (-0.015, 0.0, C.JET_AXIS_Z), 0.15),
        (269, (0.056, 0.008, C.JET_AXIS_Z), 0.15), (318, (0.056, 0.008, C.JET_AXIS_Z), 1.50), (360, (0.056, 0.008, C.JET_AXIS_Z), 1.38), (415, (0.056, 0.008, C.JET_AXIS_Z), 0.85), (466, (0.056, 0.008, C.JET_AXIS_Z), 0.15),
        (945, (-0.024, 0.012, C.JET_AXIS_Z), 0.15), (956, (-0.022, 0.012, C.JET_AXIS_Z), 1.55), (998, (-0.018, 0.012, C.JET_AXIS_Z), 1.85), (1028, (-0.018, 0.012, C.JET_AXIS_Z), 0.15),
    ):
        splash.location, splash.scale = Vector(loc), (sc, sc, sc)
        splash.keyframe_insert("location", frame=f); splash.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(splash, interp="CONSTANT", frames=(104, 466))
    SA.keyframe_visibility(splash, ((54, 104), (314, 466), (947, 1028)), total_frames=C.TOTAL_FRAMES)

    # 2. Wispy Axial-Faded Beat-1C Exit Plasma-Jet (ZERO sharp Dorito cone back edge!)
    exit_cone = _make_directional_exit_cone("VFX_Ordinary_ExitCone", mats["ordinary_exit_jet"], col)
    exit_cone.visible_shadow = False
    for f, sx, syz in ((326, 0.12, 0.20), (342, 0.95, 0.85), (360, 1.18, 0.96), (420, 1.24, 0.84), (476, 0.55, 0.40)):
        exit_cone.scale = (sx, syz, syz); exit_cone.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(exit_cone, ((326, 476),), total_frames=C.TOTAL_FRAMES)

    # 3. Balanced Slot-Confined Jagged ERA Detonation Flash & Fireball (Y >= +0.010, ZERO white-out blowout!)
    flash = _make_jagged_slot_blast("VFX_ERA_BlastFlash", mats["era_blast_flash"], col, rig_root, x_c=-0.010, x_half=0.018, y_min=0.010, y_max=0.058, z_half=0.118, vent_z=0.095, amp=0.52, seed=4.1)
    wave = _make_jagged_slot_blast("VFX_ERA_BlastWave", mats["era_blast_wave"], col, rig_root, x_c=-0.010, x_half=0.026, y_min=0.010, y_max=0.062, z_half=0.132, vent_z=0.165, amp=0.60, seed=7.3)
    flash.visible_shadow = wave.visible_shadow = False
    for ob, f_end, sx_max, sz_max in ((flash, 1068, 1.65, 1.38), (wave, 1090, 1.95, 1.58)):
        for f in (f_det - 1, f_det + 5, f_det + 18, 1045, f_end):
            u = C.smoothstep(float(f_det), float(f_det + 18), float(f))
            ob.scale = (C.lerp(0.38, sx_max, u), 1.0, C.lerp(0.45, sz_max, u)); ob.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(ob, ((f_det, f_end),), total_frames=C.TOTAL_FRAMES)

    # 4. Bright Directional Velocity Arrows tracking BOTH flying steel plates (f=1090..1518)
    arr_out = _make_velocity_arrow_obj("VFX_VelocityArrow_Outer", mats["velocity_arrow"], col, rig_root, (-0.435, -0.115))
    arr_in = _make_velocity_arrow_obj("VFX_VelocityArrow_Inner", mats["velocity_arrow"], col, rig_root, (0.072, -0.185))
    for f in (1088, f_fly, 1188, 1300, f_chp, 1410, 1518):
        st = C.era_sandwich_and_flyer_state(float(f))
        arr_out.location = Vector((-0.075 - st["outer_disp_m"], 0.022, 0.135 + st["outer_lat_m"]))
        arr_in.location = Vector((0.025 + st["inner_disp_m"], 0.022, -0.135 + st["inner_lat_m"]))
        arr_out.keyframe_insert("location", frame=f); arr_in.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp((arr_out, arr_in), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(arr_out, ((1090, 1518),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(arr_in, ((1090, 1518),), total_frames=C.TOTAL_FRAMES)

    # 5. Wispy Feathered Optical Shockwave Ring (Y >= +0.010) + Broad Shallow Beat-4 Scorch Fan (+0.1032)
    bm_r = bmesh.new()
    for i in range(48):
        a0, a1 = 2.0 * math.pi * i / 48.0, 2.0 * math.pi * (i + 1) / 48.0
        bm_r.faces.new([bm_r.verts.new((0.0, max(0.010, 0.012 + rr * math.cos(aa)), rr * math.sin(aa))) for rr, aa in ((0.050, a0), (0.098, a0), (0.098, a1), (0.050, a1))])
    shock_ring = link_bm("VFX_ERA_ShockRing", bm_r, mats["shock_ring_optical"], col, parent=rig_root, loc=(-0.014, 0.0, 0.0))
    shock_ring.visible_shadow = False
    for f, sc in ((f_det, 0.45), (f_det + 18, 1.85), (1188, 3.60), (1410, 5.20), (1460, 5.90)):
        shock_ring.scale = (1.0, 1.0, sc); shock_ring.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(shock_ring, ((f_det, 1460),), total_frames=C.TOTAL_FRAMES)

    bm_sc = bmesh.new(); bmesh.ops.create_grid(bm_sc, x_segments=8, y_segments=8, size=0.265)
    bmesh.ops.transform(bm_sc, matrix=Matrix.Translation((0.1032, 0.0, 0.025)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=bm_sc.verts)
    scorch = link_bm("Hero_Hull_ScorchDecal", bm_sc, mats["hull_scorch_splatter"], col, parent=rig_root)
    scorch.visible_shadow = False; SA.keyframe_visibility(scorch, ((1525, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    # 6. Ground-Level Desert Dust Plumes + Organic Wind-Sheared Angled-Slot Vent Wisps (ZERO spherical cotton-balls!)
    dust_objs: list[Any] = []
    for idx, (px, py, pz, rad) in enumerate(((-0.55, 1.45, 0.28, 0.44), (1.15, 1.95, 0.34, 0.50), (2.40, 2.85, 0.38, 0.56))):
        d_ob = _make_displaced_dust(f"VFX_Desert_DustPlume_{idx:02d}", mats["dust_kickup_plume"], col, rad, 11.0 + idx * 3.1)
        d_ob.visible_shadow = False
        for f, sc, dx, dz in ((f_fly, 0.55, 0.0, -0.04), (f_spl, 0.95, 0.14, 0.04), (f_rev, 1.20, 0.34, 0.12), (C.TOTAL_FRAMES, 1.38, 0.62, 0.18)):
            d_ob.location, d_ob.scale = Vector((px + dx, py, pz + dz)), (sc * 1.25, sc * 0.70, sc * 0.55)
            d_ob.keyframe_insert("location", frame=f); d_ob.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(d_ob, ((f_fly, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES); dust_objs.append(d_ob)
    for idx, sgn in enumerate((1.0, -1.0)):
        wisp = _make_sheared_vent_wisp(f"VFX_ERA_SlotVentWisp_{idx:02d}", mats["blast_smoke_pale"], col, rig_root, sgn, 21.0 + idx * 5.3)
        wisp.visible_shadow = False
        for f, sc_z, sc_xy in ((f_det + 10, 0.35, 0.55), (1188, 1.10, 0.95), (1410, 1.55, 1.15), (1485, 1.85, 1.25)):
            wisp.scale = (sc_xy, sc_xy * 0.85, sc_z); wisp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(wisp, ((f_det + 10, 1485),), total_frames=C.TOTAL_FRAMES); dust_objs.append(wisp)

    # 7. Calibrated AgX Molten Orange Blast Light (950W peak @ f=1003, 260W Beat-1C!) & Keyframed VFX Intensities
    ld = bpy.data.lights.new("Light_ERA_BlastGlow", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.42, 0.05), 0.14
    l_obj = bpy.data.objects.new("Light_ERA_BlastGlow", ld)
    l_obj.location = Vector((-0.02, -0.08, C.JET_AXIS_Z)); col.objects.link(l_obj)
    for f, e in (
        (1, 0.0), (53, 0.0), (56, 380.0), (104, 0.0), (322, 0.0), (332, 260.0), (368, 240.0), (460, 0.0),
        (950, 0.0), (956, 280.0), (f_det - 1, 220.0), (f_det + 4, 950.0), (1012, 820.0),
        (1045, 420.0), (1090, 180.0), (f_chp, 140.0), (f_cl, 0.0), (f_spl - 4, 0.0), (f_spl + 4, 220.0), (1665, 0.0),
    ):
        ld.energy = float(e); ld.keyframe_insert("energy", frame=f)

    def _kv(mk: str, ndn: str, pts: tuple[tuple[int, float], ...]) -> None:
        m = mats.get(mk); nd = m.node_tree.nodes.get(ndn) if (m and m.use_nodes) else None
        if nd is not None:
            for fr, val in pts: nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))

    _kv("era_blast_flash", "Flash_Strength", ((f_det - 1, 0.0), (f_det + 4, 6.2), (1012, 5.6), (1045, 2.6), (1068, 0.0)))
    _kv("era_blast_wave", "Blast_Intensity", ((f_det - 1, 0.0), (f_det + 5, 5.2), (1015, 4.8), (1045, 2.2), (1076, 0.7), (1090, 0.0)))
    _kv("blast_smoke_pale", "Smoke_Opacity", ((1, 0.055), (140, 0.055), (f_det + 8, 0.0), (1080, 0.072), (1188, 0.068), (1410, 0.042), (1485, 0.0)))
    _kv("shock_ring_optical", "Shock_Ring_Strength", ((f_det - 1, 0.0), (f_det + 6, 4.2), (1188, 2.2), (1410, 1.3), (1460, 0.0)))
    _kv("velocity_arrow", "Arrow_Glow_Strength", ((1088, 0.0), (1105, 5.8), (1410, 5.2), (1518, 0.0)))
    _kv("dust_kickup_plume", "Dust_Opacity", ((f_fly, 0.08), (f_spl, 0.11), (f_rev, 0.09), (1710, 0.07), (C.TOTAL_FRAMES - 10, 0.04)))
    _kv("hull_scorch_splatter", "Scorch_Heat", ((1525, 0.25), (f_spl + 4, 1.65), (f_rev, 0.55), (C.TOTAL_FRAMES, 0.15)))
    return {"splash": splash, "exit_cone": exit_cone, "flash": flash, "wave": wave, "shock_ring": shock_ring, "scorch": scorch, "dust": dust_objs, "blast_light": l_obj, "arrows": (arr_out, arr_in)}
