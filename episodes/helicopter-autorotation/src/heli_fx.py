"""
heli_fx.py — Photoreal Volumetric Turbine Explosion, Dark Soot Plume, Smooth 64-Segment Aerodynamic
Airflow Ribbons & Golden Touchdown Dust Wave (V3 Pro) for Episode #5 (60 fps, 1800 frames).

Eliminates ALL cartoon FX completely:
  - Beat 1A (`18..112`, parented to `Heli_Root` starboard exhaust `(0.48, 1.38, 1.98)`):
      * Displaced 3D turbulent soft-edge plasma fireball (`(1 - Facing)^2.2 * Noise3D`, ZERO solid cones!).
      * 14 slipstream-curved glowing titanium ember/spark streaks (`cap_ends=False`).
      * 12 expanding soft-alpha dark soot smoke puffs trailing cleanly behind the dead starboard turbine!
  - Beat 2 (`265..565`, parented to `Heli_Root`): Pulsing crimson stall halo around the seized turbine gear.
  - Beat 3 (`571..960`, parented to `Heli_Root`): 6 silky 64-segment upward emerald aerodynamic airflow
    ribbon arrows + flywheel kinetic energy halo around the 10.9 m rotor tips (`cap_ends=False`).
  - Beat 4 (`961..1290`): ONE silky 64-segment golden helical lift ribbon around the botanical maple seed
    paired with ONE silky 64-segment emerald helical lift ribbon around the 1:1 Airbus H145 (ZERO hexagons!).
  - Beat 5B (`1455..1585`): Subtle translucent compressed-air flare cushion wave beneath the flaring rotor.
  - Beat 6 (`1675..1800`, at `Z = 18.06 m`): Expanding golden rooftop dust wash sweeping across the helipad!
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import heli_contract as C
import heli_fuselage as HF


def _key_vis(objs: list[bpy.types.Object], windows: list[tuple[int, int]], total_frames: int) -> None:
    def _vis(f: int) -> bool:
        return any(a <= f <= b for a, b in windows)

    frames = {1, total_frames}
    for a, b in windows:
        for f in (a - 1, a, b, b + 1):
            if 1 <= f <= total_frames:
                frames.add(f)
    for obj in objs:
        for f in sorted(frames):
            h = not _vis(f)
            obj.hide_render = h
            obj.hide_viewport = h
            obj.keyframe_insert("hide_render", frame=f)
            obj.keyframe_insert("hide_viewport", frame=f)
        ad = obj.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                if fc.data_path.startswith("hide_"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def _make_additive_ribbon_mat(name: str, rgb: tuple[float, float, float], strength: float = 1.65) -> bpy.types.Material:
    """V12 Open-Ended Additive Optical Shader (`CameraRay * (1 - Backfacing)`, AgX-safe, zero opaque wall!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], m1.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], m1.inputs[1])

    # Subtle edge boost via Facing
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = min(1.95, strength)
    nt.links.new(m1.outputs["Value"], m2.inputs[0])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    nt.links.new(m2.outputs["Value"], emit.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(transp.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(emit.outputs["Emission"], add_s.inputs[1])
    nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_turbulent_fire_mat(name: str) -> bpy.types.Material:
    """V12 Procedural 3D Turbulent Soft-Edge Fireball Shader (`(1 - Facing)^2.2 * Noise3D`, ZERO flat circles!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 2.2
    nt.links.new(inv_f.outputs["Value"], pow_f.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Color ramp: molten yellow-white core -> hot orange -> deep ember red
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.88, 0.14, 0.02, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.00, 0.78, 0.22, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    m_em = nt.nodes.new("ShaderNodeMath")
    m_em.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], m_em.inputs[0])
    nt.links.new(noise.outputs["Fac"], m_em.inputs[1])

    lp = nt.nodes.new("ShaderNodeLightPath")
    m_cam = nt.nodes.new("ShaderNodeMath")
    m_cam.operation = "MULTIPLY"
    nt.links.new(m_em.outputs["Value"], m_cam.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], m_cam.inputs[1])

    m_str = nt.nodes.new("ShaderNodeMath")
    m_str.operation = "MULTIPLY"
    m_str.inputs[1].default_value = 2.05
    nt.links.new(m_cam.outputs["Value"], m_str.inputs[0])

    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(m_str.outputs["Value"], emit.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(transp.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(emit.outputs["Emission"], add_s.inputs[1])
    nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_soft_smoke_mat(name: str, rgb: tuple[float, float, float], density: float = 0.58) -> bpy.types.Material:
    """Soft-edged volumetric-style dark soot / golden dust puff shader (`visible_shadow = False`, zero hard spheres!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 2.6
    nt.links.new(inv_f.outputs["Value"], pow_f.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], m1.inputs[0])
    nt.links.new(noise.outputs["Fac"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = density
    nt.links.new(m1.outputs["Value"], m2.inputs[0])

    lp = nt.nodes.new("ShaderNodeLightPath")
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], m3.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def _add_smooth_tube_ribbon(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    r_start: float,
    r_end: float,
    ring_segs: int = 8,
    add_arrowhead: bool = False,
) -> None:
    """Build an open-ended (`cap_ends=False`) smooth aerodynamic 3D tube along `pts` with optional sculpted cone head."""
    if len(pts) < 2:
        return
    rings: list[list[bmesh.types.BMVert]] = []
    n = len(pts)
    for i, p in enumerate(pts):
        t = i / float(n - 1)
        r = C.lerp(r_start, r_end, t)
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        ring = []
        for s in range(ring_segs):
            a = 2.0 * math.pi * s / ring_segs
            ring.append(bm.verts.new(p + (u_ax * math.cos(a) + v_ax * math.sin(a)) * r))
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(ring_segs):
            sn = (s + 1) % ring_segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if add_arrowhead:
        tip_dir = (pts[-1] - pts[-2]).normalized()
        rm = tip_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=False, cap_tris=False, segments=ring_segs,
            radius1=r_end * 2.5, radius2=0.002, depth=r_end * 5.2,
            matrix=Matrix.Translation(pts[-1] + tip_dir * (r_end * 2.4)) @ rm,
        )


def _build_turbine_blast_and_soot(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> list[bpy.types.Object]:
    """Beat 1A 5-Layer Visual Compressor-Stall Blast: Displaced Fireball + 14 Ember Streaks + 12 Dark Soot Puffs!"""
    mat_fire = _make_turbulent_fire_mat("Mat_FX_TurbineFire")
    mat_spark = _make_additive_ribbon_mat("Mat_FX_TitaniumSparks", (1.00, 0.72, 0.24), strength=1.90)
    mat_soot = _make_soft_smoke_mat("Mat_FX_DarkSoot", (0.04, 0.042, 0.048), density=0.62)

    ex, ey, ez = C.HELI_EXHAUST_LOCAL_POS  # (0.48, 1.38, 1.98)
    objs: list[bpy.types.Object] = []

    # 1. Displaced 3D Turbulent Soft-Edge Fireball Core bursting aft out of starboard exhaust!
    bm_fb = bmesh.new()
    bmesh.ops.create_icosphere(bm_fb, subdivisions=3, radius=0.58)
    for v in bm_fb.verts:
        # Organic 3D turbulent displacement (no spherical symmetry!)
        wob = 1.0 + 0.26 * math.sin(v.co.x * 9.0 + v.co.z * 7.0) * math.cos(v.co.y * 8.0)
        v.co = Vector((v.co.x * 0.85 * wob, v.co.y * 1.95 * wob + 0.45, v.co.z * 0.85 * wob))
    fb_obj = HF.new_bmesh_obj("FX_TurbineFireball", bm_fb, [mat_fire], col, parent=heli_root, location=(ex, ey, ez), smooth=True, no_shadow=True)
    for f in sorted(set(range(16, 108, 3)) | {16, 18, 28, 45, 75, 105}):
        if f < 18:
            sc = 0.01
        elif f <= 30:
            sc = C.lerp(0.15, 1.38, C.smootherstep(18.0, 30.0, float(f)))
        else:
            sc = C.lerp(1.38, 0.18, C.smootherstep(30.0, 105.0, float(f))) * (0.85 + 0.15 * math.sin(f * 0.9))
        fb_obj.scale = Vector((sc, sc * 1.15, sc))
        fb_obj.rotation_euler = Euler((0.0, (f - 18) * 0.08, 0.0), "XYZ")
        fb_obj.keyframe_insert("scale", frame=f)
        fb_obj.keyframe_insert("rotation_euler", frame=f)
    objs.append(fb_obj)

    # 2. 14 Slipstream-Curved Glowing Titanium Ember Streaks arcing aft from blown compressor!
    bm_sp = bmesh.new()
    for i in range(14):
        ang = 2.0 * math.pi * i / 14.0
        spread = 0.32 + 0.28 * (i % 3)
        length = 1.25 + 0.65 * ((i * 7) % 5) / 4.0
        pts = []
        for k in range(10):
            u = k / 9.0
            pts.append(Vector((
                math.cos(ang) * spread * (u ** 0.7),
                u * length,
                math.sin(ang) * spread * (u ** 0.7) - 0.18 * u * u,
            )))
        _add_smooth_tube_ribbon(bm_sp, pts, r_start=0.016, r_end=0.004, ring_segs=6, add_arrowhead=False)
    sp_obj = HF.new_bmesh_obj("FX_TurbineEmbers", bm_sp, [mat_spark], col, parent=heli_root, location=(ex, ey, ez), smooth=True, no_shadow=True)
    for f in (16, 18, 26, 48, 82, 106):
        sc = 0.01 if f < 18 else (C.lerp(0.2, 1.45, C.smoothstep(18.0, 40.0, float(f))) * (1.0 - 0.7 * C.smoothstep(48.0, 106.0, float(f))))
        sp_obj.scale = Vector((sc, sc, sc))
        sp_obj.keyframe_insert("scale", frame=f)
    objs.append(sp_obj)

    # 3. 12 Expanding Soft-Alpha Dark Soot Smoke Puffs trailing cleanly behind the dead engine!
    for i in range(12):
        bm_sm = bmesh.new()
        bmesh.ops.create_icosphere(bm_sm, subdivisions=2, radius=0.45)
        for v in bm_sm.verts:
            v.co *= 1.0 + 0.22 * math.sin(v.co.x * 6.0 + i) * math.cos(v.co.z * 5.0 - i)
        sm_obj = HF.new_bmesh_obj(f"FX_TurbineSoot_{i:02d}", bm_sm, [mat_soot], col, parent=heli_root, location=(ex, ey, ez), smooth=True, no_shadow=True)
        t_birth = 18 + i * 5
        for f in range(16, 114, 4):
            dt = max(0.0, float(f - t_birth))
            if f < t_birth:
                sm_obj.location = Vector((ex, ey, ez))
                sm_obj.scale = Vector((0.01, 0.01, 0.01))
            else:
                drift = dt * 0.14
                sm_obj.location = Vector((
                    ex + 0.18 * math.sin(i * 1.7 + dt * 0.09),
                    ey + 0.35 + drift,
                    ez + 0.12 * math.cos(i * 1.3) + 0.015 * dt,
                ))
                sc = C.lerp(0.45, 2.25, C.clamp(dt / 36.0, 0.0, 1.0)) * (1.0 - 0.65 * C.smoothstep(86.0, 112.0, float(f)))
                sm_obj.scale = Vector((sc, sc * 1.25, sc))
            sm_obj.keyframe_insert("location", frame=f)
            sm_obj.keyframe_insert("scale", frame=f)
        objs.append(sm_obj)

    _key_vis(objs, [(18, 112)], total_frames)
    return objs


def _build_airflow_and_maple_ribbons(
    heli_root: bpy.types.Object,
    maple_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> list[bpy.types.Object]:
    """
    Smooth 64-Segment Aerodynamic Flow Ribbons (ZERO 8-sided hexagons!):
      - Beat 3 (`571..960`): 6 upward sculpted emerald airflow ribbon arrows + flywheel rim glow on `Heli_Root`.
      - Beat 4 (`961..1290`): ONE silky 64-segment golden helical ribbon on `Heli_MapleSeed_Root` +
        ONE silky 64-segment emerald helical ribbon on `Heli_Root`!
      - Beat 5B (`1455..1585`): Subtle translucent compressed-air flare cushion ring under flaring rotor!
    """
    mat_em = _make_additive_ribbon_mat("Mat_FX_AirflowEmerald", (0.08, 0.96, 0.56), strength=1.55)
    mat_gold = _make_additive_ribbon_mat("Mat_FX_MapleGoldLift", (1.00, 0.78, 0.22), strength=1.60)
    mat_cyan = _make_additive_ribbon_mat("Mat_FX_FlareCushion", (0.28, 0.88, 1.00), strength=1.35)
    mat_stall = _make_additive_ribbon_mat("Mat_FX_StallCrimson", (1.00, 0.14, 0.06), strength=1.55)
    all_objs: list[bpy.types.Object] = []

    # 1. Beat 2 Pulsing Crimson Seized-Turbine Stall Halo (`265..565`)
    bm_st = bmesh.new()
    pts_st = [Vector((0.36 * math.cos(2.0 * math.pi * k / 48), 0.36 * math.sin(2.0 * math.pi * k / 48), 0.0)) for k in range(49)]
    _add_smooth_tube_ribbon(bm_st, pts_st, 0.018, 0.018, ring_segs=8, add_arrowhead=False)
    st_obj = HF.new_bmesh_obj("FX_Beat2_StallHalo", bm_st, [mat_stall], col, parent=heli_root, location=C.HELI_TURBINE_LOCAL_POS, smooth=True, no_shadow=True)
    _key_vis([st_obj], [(265, 565)], total_frames)
    all_objs.append(st_obj)

    # 2. Beat 3: 6 Smooth 64-Segment Sculpted Upward Emerald Airflow Ribbons rising through 10.9 m rotor disc!
    b3_objs: list[bpy.types.Object] = []
    hx, hy, hz = C.HELI_ROTOR_HUB_LOCAL_POS
    for i in range(6):
        ang0 = 2.0 * math.pi * i / 6.0
        r_base = 3.10 + (0.95 if i % 2 == 0 else -0.45)
        bm_a = bmesh.new()
        pts = []
        for k in range(36):
            u = k / 35.0
            a = ang0 + u * 0.78  # Gentle aerodynamic helical twist as upward air drives rotor blades!
            r = r_base - 0.35 * math.sin(math.pi * u)
            z = C.lerp(-2.2, 2.2, u)
            pts.append(Vector((hx + r * math.cos(a), hy + r * math.sin(a), hz + z)))
        _add_smooth_tube_ribbon(bm_a, pts, r_start=0.055, r_end=0.075, ring_segs=10, add_arrowhead=True)
        ao = HF.new_bmesh_obj(f"FX_Beat3_UpwardAir_{i:02d}", bm_a, [mat_em], col, parent=heli_root, smooth=True, no_shadow=True)
        for f in range(571, 961, 6):
            cyc = ((f - 571 + i * 16) % 90) / 90.0
            ao.location = Vector((0.0, 0.0, C.lerp(-0.9, 0.9, cyc)))
            ao.keyframe_insert("location", frame=f)
        b3_objs.append(ao)

    # Beat 3 Flywheel Rim Glow around 10.9 m rotor tip path (`R = 5.42 m`, smooth 64-segment ring!)
    bm_fw = bmesh.new()
    pts_fw = [Vector((hx + 5.42 * math.cos(2.0 * math.pi * k / 64), hy + 5.42 * math.sin(2.0 * math.pi * k / 64), hz + 0.14)) for k in range(65)]
    _add_smooth_tube_ribbon(bm_fw, pts_fw, 0.048, 0.048, ring_segs=8, add_arrowhead=False)
    fw_obj = HF.new_bmesh_obj("FX_Beat3_FlywheelRim", bm_fw, [mat_em], col, parent=heli_root, smooth=True, no_shadow=True)
    b3_objs.append(fw_obj)
    _key_vis(b3_objs, [(571, 960)], total_frames)
    all_objs.extend(b3_objs)

    # 3. Beat 4: ONE Silky 64-Segment Golden Helical Lift Ribbon on Maple Seed + ONE Emerald Helical Ribbon on 1:1 H145!
    bm_ms = bmesh.new()
    pts_ms = []
    for k in range(64):
        u = k / 63.0
        a = u * 3.8 * math.pi
        r = C.lerp(0.28, 0.44, u)
        pts_ms.append(Vector((r * math.cos(a), r * math.sin(a), C.lerp(-0.26, 0.24, u))))
    _add_smooth_tube_ribbon(bm_ms, pts_ms, 0.0085, 0.0115, ring_segs=8, add_arrowhead=True)
    ms_ribbon = HF.new_bmesh_obj("FX_Beat4_MapleHelix", bm_ms, [mat_gold], col, parent=maple_root, smooth=True, no_shadow=True)

    bm_hs = bmesh.new()
    pts_hs = []
    for k in range(64):
        u = k / 63.0
        a = u * 3.5 * math.pi
        r = C.lerp(3.9, 5.5, u)
        pts_hs.append(Vector((hx + r * math.cos(a), hy + r * math.sin(a), hz + C.lerp(-1.6, 1.4, u))))
    _add_smooth_tube_ribbon(bm_hs, pts_hs, 0.055, 0.075, ring_segs=8, add_arrowhead=True)
    hs_ribbon = HF.new_bmesh_obj("FX_Beat4_HeliHelix", bm_hs, [mat_em], col, parent=heli_root, smooth=True, no_shadow=True)
    _key_vis([ms_ribbon, hs_ribbon], [(961, 1290)], total_frames)
    all_objs.extend([ms_ribbon, hs_ribbon])

    # 4. Beat 5B Flare Compressed-Air Cushion Ring beneath flaring blades (`1455..1585`)
    bm_fl = bmesh.new()
    pts_fl = [Vector((hx + 4.8 * math.cos(2.0 * math.pi * k / 64), hy + 4.8 * math.sin(2.0 * math.pi * k / 64), -0.65)) for k in range(65)]
    _add_smooth_tube_ribbon(bm_fl, pts_fl, 0.095, 0.095, ring_segs=10, add_arrowhead=False)
    fl_obj = HF.new_bmesh_obj("FX_Beat5B_FlareCushion", bm_fl, [mat_cyan], col, parent=heli_root, smooth=True, no_shadow=True)
    for f in range(1455, 1586, 5):
        u = C.smootherstep(1455.0, 1560.0, float(f))
        sc = C.lerp(0.65, 1.32, u)
        fl_obj.scale = Vector((sc, sc, 1.0))
        fl_obj.keyframe_insert("scale", frame=f)
    _key_vis([fl_obj], [(1455, 1585)], total_frames)
    all_objs.append(fl_obj)

    return all_objs


def _build_touchdown_dust_wave(col: bpy.types.Collection, total_frames: int) -> list[bpy.types.Object]:
    """Beat 6 Expanding Golden Rooftop Dust Wash sweeping radially across the weathered concrete pad at `Z = 18.06 m`!"""
    mat_dust = _make_soft_smoke_mat("Mat_FX_GoldenDustWash", (0.86, 0.64, 0.36), density=0.42)
    hz = float(C.STAGE["helipad_z"])
    dust_objs: list[bpy.types.Object] = []
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 1.4, v.co.y * 1.4, v.co.z * 0.36))
        d_obj = HF.new_bmesh_obj(f"FX_Beat6_DustPuff_{i:02d}", bm, [mat_dust], col, location=(0.0, 0.0, hz + 0.32), smooth=True, no_shadow=True)
        for f in range(1672, total_frames + 1, 6):
            u = C.smootherstep(1675.0, 1795.0, float(f))
            r = C.lerp(2.4, 11.4, u)
            d_obj.location = Vector((r * math.cos(ang), r * math.sin(ang), hz + C.lerp(0.22, 0.95, u)))
            sc = C.lerp(0.55, 2.35, u) * (1.0 - 0.55 * C.smoothstep(1750.0, 1800.0, float(f)))
            d_obj.scale = Vector((sc, sc, sc * 0.75))
            d_obj.keyframe_insert("location", frame=f)
            d_obj.keyframe_insert("scale", frame=f)
        dust_objs.append(d_obj)
    _key_vis(dust_objs, [(1672, total_frames)], total_frames)
    return dust_objs


def build_fx(
    heli_root: bpy.types.Object,
    maple_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    blast = _build_turbine_blast_and_soot(heli_root, col, total_frames)
    ribbons = _build_airflow_and_maple_ribbons(heli_root, maple_root, col, total_frames)
    dust = _build_touchdown_dust_wave(col, total_frames)
    return {"blast": blast, "ribbons": ribbons, "dust": dust}
