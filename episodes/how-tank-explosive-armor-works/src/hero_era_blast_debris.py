"""hero_era_blast_debris.py — Jagged Sheared Copper Slugs, Ballistic Spall Streaks & Volumetric Blast Assembly (V2.3, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import hero_era_vfx_plumes as VP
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


def _make_spark_mesh(name: str, mat: Any, sx: float = 5.4) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        pinch = 0.22 + 0.78 * math.sin(math.pi * C.clamp(0.5 * (v.co.x + 1.0), 0.0, 1.0))
        v.co = Vector((v.co.x * sx, v.co.y * pinch, v.co.z * pinch))
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


RHA_PT = Vector((0.105 * math.cos(SLOPE_RAD), 0.0, C.JET_AXIS_Z - 0.105 * math.sin(SLOPE_RAD)))
RHA_N = Vector((-math.cos(SLOPE_RAD), 0.0, math.sin(SLOPE_RAD)))


def _clamp_front_rha(pt: Vector, margin: float = 0.062) -> Vector:
    """Strictly clamp point to front (impact) side of sloped RHA plane: dot(p - rha_center, rha_normal) >= margin."""
    d = (pt - RHA_PT).dot(RHA_N)
    return pt + RHA_N * (margin - d) if d < margin else pt


def _make_jagged_copper_slug_mesh(mats: dict[str, Any]) -> Any:
    """Compact fractured molten-copper shear fragment using warm AgX copper-gold gradient (`copper_sheared_slug`)."""
    bm, rings, segs, ring_verts = bmesh.new(), 7, 10, []
    for ri in range(rings):
        u = ri / float(rings - 1)
        x = -0.5 + u
        end_taper = 0.45 if ri == 0 else (0.62 if ri == rings - 1 else (0.90 + 0.14 * ((ri * 3) % 3 - 1)))
        ring = []
        for si in range(segs):
            a = 2.0 * math.pi * si / segs
            jag_r = 0.0040 * end_taper * (0.80 + 0.28 * (((si * 5 + ri * 3) % 7) / 6.0))
            ring.append(bm.verts.new((x, jag_r * math.cos(a), jag_r * math.sin(a))))
        ring_verts.append(ring)
    for ri in range(rings - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for si in range(segs):
            bm.faces.new((r0[si], r1[si], r1[(si + 1) % segs], r0[(si + 1) % segs]))
    bm.faces.new(list(reversed(ring_verts[0]))); bm.faces.new(ring_verts[-1])
    me = bpy.data.meshes.new("Mesh_Copper_JaggedSlug")
    me.materials.append(mats["copper_sheared_slug"])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def _make_narrow_exit_plasma_stream(name: str, mat: Any, col: Any) -> Any:
    """Slender incandescent plasma jet core exiting Beat-1C bore (surrounded by 72 individual molten spall droplets!)."""
    bm, rings, segs = bmesh.new(), 24, 32
    rv = []
    for ri in range(rings):
        u, ring = ri / float(rings - 1), []
        for si in range(segs):
            a = 2.0 * math.pi * si / segs
            x = 0.002 + 0.24 * u
            rr = max(0.002, (0.010 + 0.014 * (u ** 0.85) * (1.0 - 0.55 * max(0.0, u - 0.45) / 0.55)) * (1.0 + 0.22 * math.sin(4.0 * a + u * 8.0)))
            ring.append(bm.verts.new((x, max(0.004, 0.007 + rr * math.cos(a)), rr * math.sin(a))))
        rv.append(ring)
    for ri in range(rings - 1):
        for si in range(segs):
            bm.faces.new((rv[ri][si], rv[ri + 1][si], rv[ri + 1][(si + 1) % segs], rv[ri][(si + 1) % segs]))
    return link_bm(name, bm, mat, col, loc=(0.184, 0.0, C.JET_AXIS_Z))


def _make_displaced_dust(name: str, mat: Any, col: Any, rad: float, seed: float) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
    for v in bm.verts:
        p = v.co
        v.co *= 1.0 + 0.16 * (math.sin(p.x * 5.0 + seed) * math.cos(p.y * 4.5 - seed))
    return link_bm(name, bm, mat, col)


def build_chopped_rods_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """6 secondary sheared copper fragments + 36 front-of-RHA clamped ballistic sparks + 72 Beat-1C spalls."""
    f_det, f_spl = C.EV["era_detonate"], C.EV["hull_fragment_splatter"]
    me_slug = _make_jagged_copper_slug_mesh(mats)
    me_drop = _make_spark_mesh("Mesh_Copper_Droplet", mats["copper_molten_slug"], sx=2.4)
    me_spark = _make_spark_mesh("Mesh_Deflection_Spark", mats["deflection_sparks"], sx=5.4)
    slugs, shear_sparks, shrapnel, exit_spalls, splatter = [], [], [], [], []

    # 1. 6 compact secondary tumbling sheared copper fragments strictly inside 15-32 deg shear zone & front of RHA (`1188, 1410`)
    for idx in range(6):
        seg_len = 0.020 + 0.014 * ((idx * 3) % 5) / 4.0
        t0 = 1042 + (idx % 3) * 110 + (35 if idx >= 3 else 0)
        t1 = min(1522, t0 + 185)
        ob = bpy.data.objects.new(f"Hero_Copper_Slug_{idx:02d}", me_slug)
        rad_sc = 0.68 + 0.24 * (idx % 3) / 2.0
        ob.scale, ob.visible_shadow = (seg_len, rad_sc, rad_sc), False; col.objects.link(ob)
        st0 = C.era_sandwich_and_flyer_state(float(max(f_det + 24, min(1450, t0 + 40))))
        x_start = C.clamp((-0.019 - st0["outer_disp_m"]) / 0.8660254 + 0.022, -0.46, -0.05)
        ang_d = (17.0 + 7.0 * (idx % 3)) if (idx % 3 != 2) else (-16.0 - 6.0 * (idx % 2))
        ang_r = math.radians(ang_d)
        dist_max = 0.14 + 0.08 * (idx % 3) / 2.0
        y_lane = -0.004 + 0.010 * (idx % 3)
        for fr, u in ((t0, 0.0), ((t0 + t1) // 2, 0.5), (t1, 1.0)):
            p_raw = Vector((x_start + dist_max * math.cos(ang_r) * u, y_lane, C.JET_AXIS_Z + dist_max * math.sin(ang_r) * u - 0.022 * u * u))
            p_raw.z = C.clamp(p_raw.z, 1.20, 1.52)
            ob.location = _clamp_front_rha(p_raw, 0.065)
            ob.rotation_euler = Euler((u * (2.6 + idx * 0.4), -ang_r + 0.25 * u, 0.08 * u), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        slugs.append(ob)

    # 2. 36 Crisp Molten-Gold Ballistic Sparks strictly clamped FRONT of sloped RHA plane (`dot >= 0.062`, zero rear/pedestal strays!)
    for idx in range(36):
        t0 = 1030 + (idx * 19) % 405
        t1 = min(1520, t0 + 26 + (idx % 3) * 5)
        ob = bpy.data.objects.new(f"VFX_Shear_Drop_{idx:02d}", me_spark)
        r = 0.0010 + 0.0006 * (idx % 4) / 3.0
        ob.visible_shadow, ob.scale = False, (r * 3.8, r * 0.54, r * 0.54)
        col.objects.link(ob)
        t_ref = 1235.0 if t0 >= 1230 else float(min(1500, t0 + 12))
        st = C.era_sandwich_and_flyer_state(t_ref)
        cx = (-0.019 - st["outer_disp_m"]) / 0.8660254 + (0.045 if t0 >= 1230 else 0.0)
        ang = math.radians(14.0 + 26.0 * ((idx * 5) % 9) / 8.0) if (idx % 3 != 0) else math.radians(-12.0 - 18.0 * ((idx * 3) % 7) / 6.0)
        spd = 0.24 + 0.20 * (idx % 4) / 3.0
        for fr in (t0, (t0 + t1) // 2, t1):
            dt = (fr - t0) / float(C.FPS)
            px = max(cx - 0.025, cx + 0.008 + spd * math.cos(ang) * dt)
            pz = C.clamp(C.JET_AXIS_Z + spd * math.sin(ang) * dt - 0.55 * dt * dt, 1.18, 1.54)
            ob.location = _clamp_front_rha(Vector((px, -0.004 + 0.010 * ((idx % 4) - 1), pz)), 0.062)
            ob.rotation_euler = Euler((0.0, -ang + 0.20 * dt, 0.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        shear_sparks.append(ob)

    # 3. 72 Individual Streaking Molten Spall Droplets (+X) + 16 Entry Sparks (-X) for Beat-1C (`0360`, centered in 36mm bore!)
    for idx in range(72):
        ang = (idx * 2.39996) % (2.0 * math.pi)
        spread = 0.06 + 0.42 * ((idx * 13) % 13) / 12.0
        t0 = C.EV["ordinary_armor_pierce"] + 1 + (idx % 10) * 5
        t1 = min(476, t0 + 76 + (idx % 5) * 6)
        ob = bpy.data.objects.new(f"VFX_Ordinary_ExitSpall_{idx:02d}", me_drop if idx % 3 == 0 else me_spark)
        r = 0.0013 + 0.0009 * (idx % 4)
        ob.visible_shadow, ob.scale = False, (r * (3.6 + 1.8 * (idx % 4)), r * 0.62, r * 0.62); col.objects.link(ob)
        vx = 0.42 + 0.56 * ((idx * 7) % 11) / 10.0
        vz, vy = vx * spread * math.sin(ang), max(-0.01, vx * spread * 0.45 * math.cos(ang))
        for fr in (t0, (t0 + t1) // 2, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = Vector((0.186 + vx * dt, 0.018 + vy * dt, C.JET_AXIS_Z + vz * dt - 0.85 * dt * dt))
            ob.rotation_euler = Euler((0.0, -math.atan2(vz - 1.7 * dt, vx), math.atan2(vy, vx)), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        exit_spalls.append(ob)
    for idx in range(16):
        ang = math.radians(118.0 + 124.0 * (idx / 15.0))
        t0, t1 = 318 + (idx % 4) * 8, min(455, 396 + (idx % 4) * 8)
        ob = bpy.data.objects.new(f"VFX_Ordinary_EntrySpark_{idx:02d}", me_spark)
        r = 0.0012 + 0.0005 * (idx % 3)
        ob.visible_shadow, ob.scale = False, (r * 3.8, r * 0.58, r * 0.58); col.objects.link(ob)
        spd = 0.28 + 0.16 * (idx % 3)
        for fr in (t0, t1):
            dt = (fr - t0) / float(C.FPS)
            ob.location = Vector((0.052 + spd * math.cos(ang) * dt, 0.018 + 0.010 * ((idx % 3) - 1), C.JET_AXIS_Z + spd * math.sin(ang) * dt))
            ob.rotation_euler = Euler((0.0, -ang, 0.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
        exit_spalls.append(ob)

    # 4. Beat 4A Harmless Fragment Splatter bouncing OFF intact thick RHA hull at MAIN_HULL_FACE_X=0.121
    for idx in range(20):
        ang, f_hit = (idx * 2.39996) % (2.0 * math.pi), f_spl + (idx % 5) * 4
        f_in, f_out = max(1526, f_hit - 32), min(1686, f_hit + 58)
        ob = bpy.data.objects.new(f"Hero_Splatter_Drop_{idx:02d}", me_drop)
        r = 0.0028 + 0.0014 * (idx % 4)
        ob.visible_shadow, ob.scale = False, (r * 2.2, r * 0.85, r * 0.85); col.objects.link(ob)
        hy, hz = 0.075 * math.cos(ang), C.JET_AXIS_Z + 0.085 * math.sin(ang)
        hx = C.MAIN_HULL_FACE_X - 0.006 + (hz - C.JET_AXIS_Z) * math.tan(SLOPE_RAD)
        for fr, pt in ((f_in, (hx - 0.36, hy * 0.65, hz - 0.03 * math.sin(ang))), (f_hit, (hx, hy, hz)), (f_out, (hx - 0.46, hy + 0.26 * math.cos(ang), hz + 0.24 + 0.14 * math.sin(ang)))):
            ob.location = Vector(pt); ob.rotation_euler = Euler((0.0, math.radians(-35.0 if fr >= f_hit else 0.0), ang * 0.25), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, interp="LINEAR"); SA.keyframe_visibility(ob, ((f_in, f_out),), total_frames=C.TOTAL_FRAMES)
        splatter.append(ob)
    return {"chopped": slugs, "shear_sparks": shear_sparks, "shrapnel": shrapnel, "exit_spalls": exit_spalls, "splatter": splatter}


def build_blast_and_scorch_vfx(col: Any, mats: dict[str, Any], brick_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble crisp piezo flash, multi-shell feathered AgX blast & grounded smoke, and camera-facing RHA scorch."""
    f_det, f_fly, f_chp, f_cl = C.EV["era_detonate"], C.EV["flyer_plates_launch"], C.EV["copper_jet_chop"], C.EV["cutaway_close"]
    f_spl, f_rev, rig_root = C.EV["hull_fragment_splatter"], C.EV["intact_hull_reveal"], brick_info["rig_root"]
    hit_v, dir_v = Vector(C.BEAT1_HIT_PT), Vector(C.RPG_DIR)
    b1_sp = tuple(hit_v - dir_v * 0.015)

    # 1. Localized micro-shockflash at piezo nose impact (`f=54`), hypersonic jet entry (`f=120`), Beat 1C & Beat 3A
    bm_sp = bmesh.new(); bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=0.020)
    for v in bm_sp.verts:
        n = math.sin(v.co.z * 60.0) * math.cos(v.co.y * 50.0)
        v.co.x *= 0.65 * (1.0 + 0.18 * n); v.co.y *= 1.0 + 0.18 * n; v.co.z *= 1.0 + 0.18 * n
    splash = link_bm("VFX_Copper_ImpactSplash", bm_sp, mats["copper_splash_glow"], col)
    splash.visible_shadow = False
    for f, loc, sc in (
        (53, b1_sp, 0.25), (54, b1_sp, 0.95), (56, b1_sp, 1.15), (72, b1_sp, 0.35),
        (101, b1_sp, 0.85), (120, b1_sp, 0.92), (268, b1_sp, 0.35),
        (269, (0.052, 0.018, C.JET_AXIS_Z), 0.12), (318, (0.052, 0.018, C.JET_AXIS_Z), 0.72),
        (360, (0.052, 0.018, C.JET_AXIS_Z), 0.62), (415, (0.052, 0.018, C.JET_AXIS_Z), 0.40), (466, (0.052, 0.018, C.JET_AXIS_Z), 0.10),
        (945, (-0.024, 0.012, C.JET_AXIS_Z), 0.15), (956, (-0.022, 0.012, C.JET_AXIS_Z), 1.15),
        (998, (-0.018, 0.012, C.JET_AXIS_Z), 1.40), (1028, (-0.018, 0.012, C.JET_AXIS_Z), 0.12),
    ):
        splash.location, splash.scale = Vector(loc), (sc, sc, sc)
        splash.keyframe_insert("location", frame=f); splash.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(splash, interp="CONSTANT", frames=(268, 466))
    SA.keyframe_visibility(splash, ((53, 268), (314, 466), (947, 1028)), total_frames=C.TOTAL_FRAMES)

    # 2. Slender Beat-1C Exit Plasma Stream centered inside 36mm carved channel (`y=0.018`)
    exit_cone = _make_narrow_exit_plasma_stream("VFX_Ordinary_ExitCone", mats["ordinary_exit_jet"], col)
    exit_cone.location = Vector((0.184, 0.010, C.JET_AXIS_Z))
    exit_cone.visible_shadow = False
    for f, sx, syz in ((326, 0.15, 0.25), (342, 0.92, 0.85), (360, 1.08, 0.92), (420, 1.15, 0.78), (476, 0.45, 0.35)):
        exit_cone.scale = (sx, syz, syz); exit_cone.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(exit_cone, ((326, 476),), total_frames=C.TOTAL_FRAMES)

    # 3. Multi-Shell Feathered AgX Blast + Compact Dark-Soot Cavity Wisp + Directional Embers + Ballistic Shear Spark Fan
    flash, wave = VP.build_fireball_shells(col, mats, rig_root)
    blast_smoke = VP.build_blast_smoke_continuity(col, mats, rig_root)
    cavity_wisps = VP.build_cavity_blast_wisp(col, mats, rig_root)
    blast_sparks = VP.build_directional_blast_spark_cone(col, mats, rig_root)
    shear_gouge = VP.build_jet_shear_contact_vfx(col, mats)
    aftermath_smoke = VP.build_aftermath_rising_smoke(col, mats, rig_root)

    # 4. Thin Grazing-Rim Optical Shockwave Ring + Camera-Facing (`-X` normal!) Radial Carbon-Soot Scorch (`1710`)
    bm_r = bmesh.new()
    for i in range(48):
        a0, a1 = 2.0 * math.pi * i / 48.0, 2.0 * math.pi * (i + 1) / 48.0
        bm_r.faces.new([bm_r.verts.new((0.0, max(0.010, 0.012 + rr * math.cos(aa)), rr * math.sin(aa))) for rr, aa in ((0.055, a0), (0.095, a0), (0.095, a1), (0.055, a1))])
    shock_ring = link_bm("VFX_ERA_ShockRing", bm_r, mats["shock_ring_optical"], col, parent=rig_root, loc=(-0.014, 0.0, 0.0))
    shock_ring.visible_shadow = False
    for f, sc in ((f_det, 0.45), (f_det + 18, 1.85), (1140, 3.20)):
        shock_ring.scale = (1.0, 1.0, sc); shock_ring.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(shock_ring, ((f_det, 1140),), total_frames=C.TOTAL_FRAMES)

    bm_sc = bmesh.new(); bmesh.ops.create_grid(bm_sc, x_segments=16, y_segments=16, size=0.820)
    # Rotate -90 deg around Y so face normal points `-X` (STRAIGHT TOWARD CAMERA!) at `x_loc = 0.1030` (2mm clear of RHA!)
    bmesh.ops.transform(bm_sc, matrix=Matrix.Translation((0.1030, -0.040, 0.016)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y"), verts=bm_sc.verts)
    scorch = link_bm("Hero_Hull_ScorchDecal", bm_sc, mats["hull_scorch_splatter"], col, parent=rig_root)
    scorch.visible_shadow = False; SA.keyframe_visibility(scorch, ((1525, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    # 5. Subtle Feathered Desert Ground Dust Plumes
    dust_objs: list[Any] = list(blast_smoke) + list(cavity_wisps) + list(aftermath_smoke)
    for idx, (px, py, pz, rad) in enumerate(((-0.55, 1.45, 0.28, 0.44), (1.15, 1.95, 0.34, 0.50), (2.40, 2.85, 0.38, 0.56))):
        d_ob = _make_displaced_dust(f"VFX_Desert_DustPlume_{idx:02d}", mats["dust_kickup_plume"], col, rad, 11.0 + idx * 3.1)
        d_ob.visible_shadow = False
        for f, sc, dx, dz in ((f_fly, 0.55, 0.0, -0.04), (f_spl, 0.95, 0.14, 0.04), (f_rev, 1.20, 0.34, 0.12), (C.TOTAL_FRAMES, 1.38, 0.62, 0.18)):
            d_ob.location, d_ob.scale = Vector((px + dx, py, pz + dz)), (sc * 1.25, sc * 0.70, sc * 0.55)
            d_ob.keyframe_insert("location", frame=f); d_ob.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(d_ob, ((f_fly, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES); dust_objs.append(d_ob)

    # 6. Toned-Down AgX Molten Amber Blast Light (100% identical <=1045; gentle ember fill 18W/10W at 1188/1410!)
    ld = bpy.data.lights.new("Light_ERA_BlastGlow", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.44, 0.05), 0.08
    l_obj = bpy.data.objects.new("Light_ERA_BlastGlow", ld)
    b1_light = tuple(hit_v - dir_v * 0.10 + Vector((0.0, -0.10, 0.02)))
    l_obj.location = Vector(b1_light); col.objects.link(l_obj)
    for fr, loc_l in ((1, b1_light), (268, b1_light), (269, (-0.06, -0.10, C.JET_AXIS_Z))):
        l_obj.location = Vector(loc_l); l_obj.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(l_obj, interp="CONSTANT", frames=(268,))
    for f, e in (
        (1, 0.0), (52, 0.0), (54, 36.0), (56, 46.0), (74, 14.0), (101, 42.0), (120, 50.0), (268, 0.0),
        (322, 0.0), (332, 135.0), (360, 120.0), (460, 0.0),
        (950, 0.0), (956, 130.0), (f_det - 1, 110.0), (f_det + 4, 380.0), (1008, 340.0),
        (1045, 210.0), (1090, 26.0), (1188, 18.0), (f_chp, 14.0), (1410, 10.0), (f_cl, 0.0),
        (f_spl - 4, 0.0), (f_spl + 4, 110.0), (1665, 0.0),
    ):
        ld.energy = float(e); ld.keyframe_insert("energy", frame=f)

    def _kv(mk: str, ndn: str, pts: tuple[tuple[int, float], ...]) -> None:
        m = mats.get(mk); nd = m.node_tree.nodes.get(ndn) if (m and m.use_nodes) else None
        if nd is not None:
            for fr, val in pts: nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))

    _kv("era_blast_flash", "Flash_Strength", ((f_det - 1, 0.0), (f_det + 4, 1.05), (1008, 1.00), (1045, 0.56), (1072, 0.0)))
    _kv("era_blast_wave", "Blast_Intensity", ((f_det - 1, 0.0), (f_det + 5, 1.05), (1008, 1.00), (1045, 0.54), (1076, 0.24), (1090, 0.0)))
    _kv("era_blast_smoke_dense", "BlastSmoke_Opacity", ((f_det - 1, 0.0), (1008, 0.80), (1060, 0.55), (1088, 0.0)))
    _kv("era_blast_smoke_dense", "BlastSmoke_Ember", ((f_det - 1, 0.0), (1008, 2.00), (1060, 0.90), (1088, 0.0)))
    _kv("era_cavity_wisp", "CavityWisp_Op", ((1068, 0.0), (1095, 0.82), (1188, 0.78), (1410, 0.62), (1524, 0.0)))
    _kv("era_cavity_wisp", "CavityWisp_Ember", ((1068, 0.0), (1095, 6.20), (1188, 4.80), (1410, 2.60), (1524, 0.0)))
    _kv("aftermath_smoke", "AftermathSmoke_Op", ((1524, 0.0), (1545, 0.58), (1710, 0.52), (1800, 0.38)))
    _kv("aftermath_smoke", "AftermathSmoke_Ember", ((1524, 0.0), (1560, 0.22), (1710, 0.06), (1800, 0.0)))
    _kv("blast_smoke_pale", "Smoke_Opacity", ((1, 0.20), (120, 0.14), (268, 0.0)))
    _kv("shock_ring_optical", "Shock_Ring_Strength", ((f_det - 1, 0.0), (f_det + 6, 2.2), (1045, 1.4), (1140, 0.0)))
    _kv("dust_kickup_plume", "Dust_Opacity", ((f_fly, 0.10), (f_spl, 0.12), (f_rev, 0.10), (1710, 0.07), (C.TOTAL_FRAMES - 10, 0.04)))
    _kv("hull_scorch_splatter", "Scorch_Heat", ((1525, 0.25), (f_spl + 4, 1.25), (f_rev, 0.36), (1710, 0.28), (C.TOTAL_FRAMES, 0.10)))
    return {
        "splash": splash, "exit_cone": exit_cone, "flash": flash, "wave": wave,
        "shock_ring": shock_ring, "scorch": scorch, "dust": dust_objs,
        "blast_light": l_obj, "blast_sparks": blast_sparks, "shear_gouge": shear_gouge,
    }
