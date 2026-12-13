"""torpedo_env.py — Mode D Deep Subsea Ocean, Gated Sky Split, God-Rays & Glare-Free Blast Rig (<= 348 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import studio_animation as SA
import torpedo_contract as C
import torpedo_mat_vfx as MV


def _setup_subsea_world() -> Any:
    """4K HDRI IBL (subsea navy-teal below Z=0) + Beat-1 subsea vs Beats 2-4 seamless overcast maritime sky."""
    world = None
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=0.68, rot_z_deg=28.0)
            break
        except Exception:  # noqa: BLE001
            continue
    if world is None:
        world = bpy.context.scene.world or bpy.data.worlds.new("Subsea_World_Fallback")
        bpy.context.scene.world = world
        world.use_nodes = True

    nt = world.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
    bg_ibl = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Mix bg_ibl below sep.Z < 0.0 to deep subsea navy-teal (0.015, 0.055, 0.085) — kills white keel mirror bar!
    ibl_up = MV.map_range(nt, sep.outputs["Z"], -0.02, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    if bg_ibl is None:
        bg_ibl = nt.nodes.new("ShaderNodeBackground")
        bg_ibl.inputs["Strength"].default_value = 0.68
        nt.links.new(MV.mix_n(nt, "RGBA", ibl_up, (0.015, 0.055, 0.085, 1.0), (0.34, 0.56, 0.68, 1.0)), bg_ibl.inputs["Color"])
    elif bg_ibl.inputs["Color"].is_linked:
        env_link = bg_ibl.inputs["Color"].links[0]
        src_sock = env_link.from_socket
        nt.links.remove(env_link)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = (0.58, 0.80, 0.94, 1.0)
        nt.links.new(src_sock, mx.inputs[6])
        ibl_col = MV.mix_n(nt, "RGBA", ibl_up, (0.015, 0.055, 0.085, 1.0), (0.34, 0.56, 0.68, 1.0), b_sock=mx.outputs[2])
        nt.links.new(ibl_col, bg_ibl.inputs["Color"])

    # Below-water deep Mode-D dark navy-teal ocean depth gradient + subtle subsea caustic shimmer
    under_fac = MV.map_range(nt, sep.outputs["Z"], -0.45, 0.25, 0.0, 1.0, "SMOOTHSTEP")
    caustic = MV.noise(nt, tc.outputs["Generated"], 7.5, detail=4.0, rough=0.58).outputs["Fac"]
    under_base = MV.mix_n(nt, "RGBA", under_fac, (0.0014, 0.010, 0.024, 1.0), (0.007, 0.038, 0.064, 1.0))
    under_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, caustic, 0.35, 0.82, 0.0, 0.14, "SMOOTHSTEP"),
                         (0.003, 0.018, 0.036, 1.0), (0.015, 0.066, 0.098, 1.0), a_sock=under_base)

    # Above-water overcast North-Atlantic sky blended cleanly down to sep.Z=-0.02 matching sea horizon mist (0.14,0.19,0.24)
    sky_vec = nt.nodes.new("ShaderNodeMapping")
    sky_vec.inputs["Scale"].default_value = (2.2, 2.2, 9.5)
    nt.links.new(tc.outputs["Generated"], sky_vec.inputs["Vector"])
    clouds = MV.noise(nt, sky_vec.outputs["Vector"], 2.8, detail=7.0, rough=0.64, dist=0.35).outputs["Fac"]
    sky_alt = MV.map_range(nt, sep.outputs["Z"], -0.02, 0.46, 0.0, 1.0, "SMOOTHSTEP")
    sky_base = MV.mix_n(nt, "RGBA", sky_alt, (0.140, 0.190, 0.240, 1.0), (0.048, 0.076, 0.112, 1.0))
    cloud_w = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, clouds, 0.34, 0.78, 0.0, 0.52, "SMOOTHSTEP"),
                        MV.map_range(nt, sep.outputs["Z"], 0.02, 0.16, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    sky_col = MV.mix_n(nt, "RGBA", cloud_w, (0.14, 0.19, 0.24, 1.0), (0.24, 0.30, 0.36, 1.0), a_sock=sky_base)

    # Gate world sky split: 0.0 in Beat 1 (f=1..660 pure subsea), 1.0 in Beats 2-4 (f=661..1920 maritime sky above Z=0)
    sky_gate = nt.nodes.new("ShaderNodeValue")
    sky_gate.name = "WorldSkyMix"
    for f, v in ((1, 0.0), (660, 0.0), (661, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sky_gate.outputs[0].default_value = v
        sky_gate.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, "CONSTANT", frames=(660, 661))

    horizon_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], -0.025, 0.025, 0.0, 1.0, "SMOOTHSTEP"), sky_gate.outputs[0], clamp=True)
    cam_col = MV.mix_n(nt, "RGBA", horizon_mask, (0.004, 0.028, 0.052, 1.0), (0.14, 0.19, 0.24, 1.0),
                       a_sock=under_col, b_sock=sky_col)

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.0
    nt.links.new(cam_col, bg_cam.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], ms.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], ms.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    return world


def _build_ocean_surface(col: Any, surface_mat: Any) -> Any:
    """Undulating Z=0 ocean surface spanning Y=-120..+280m (Beats 2-4 ONLY so Beat 1 stays 100% subsea)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=160, y_segments=140, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    xs, ys = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts]
    x0, dx, y0, dy = min(xs), max(1e-6, max(xs) - min(xs)), min(ys), max(1e-6, max(ys) - min(ys))
    for v in bm.verts:
        x, y = C.lerp(-360.0, 360.0, (v.co.x - x0) / dx), C.lerp(-120.0, 280.0, (v.co.y - y0) / dy)
        w = 0.24 * math.sin(x * 0.068 + y * 0.048) + 0.13 * math.cos(x * 0.16 - y * 0.13 + 0.7) + 0.055 * math.sin(x * 0.42 + y * 0.38)
        v.co = Vector((x, y, C.WATERLINE_Z + w * (0.55 + 0.45 * C.smoothstep(4.0, 22.0, abs(y)))))
    for face in bm.faces:
        if face.normal.z > 0.0: face.normal_flip()
        for loop in face.loops: loop[uv_layer].uv = (loop.vert.co.x * 0.05, loop.vert.co.y * 0.05)
    me = bpy.data.meshes.new("Env_OceanSurface_Mesh")
    if surface_mat is not None: me.materials.append(surface_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_OceanSurface", me)
    obj.visible_shadow = False; col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0); obj.keyframe_insert("location", frame=1)
    obj.location = (5.0, 0.0, 0.0); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
    SA.keyframe_visibility(obj, [(661, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_seabed(col: Any, backdrop_mat: Any) -> Any:
    """Deep abyssal seabed faded smoothly to #000810 transparent (zero bottom 7% floor seam)."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=1.0)
    for v in bm.verts:
        x, y = v.co.x * 320.0, 40.0 + v.co.y * 240.0
        v.co = Vector((x, y, C.SEABED_Z + 1.8 * math.sin(x * 0.025) * math.cos(y * 0.03)))
    me = bpy.data.meshes.new("Env_AbyssalSeabed_Mesh")
    if backdrop_mat is not None: me.materials.append(backdrop_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_AbyssalSeabed", me)
    obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_god_ray_material(env_root: Any) -> Any:
    """Soft feathered sunlit subsea god-ray shafts blending smoothly from wavy waterline."""
    mat, nt, out = MV.new_mat("Mat_Subsea_GodRay")
    tc_uv = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_uv.outputs["UV"], sep.inputs["Vector"])
    one_m_u = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True)
    h_arch = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], one_m_u), v1=4.0, clamp=True)
    h_fade = MV.math_n(nt, "MULTIPLY", h_arch, h_arch, clamp=True)
    v_up = MV.map_range(nt, sep.outputs["Y"], 0.0, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    v_fade = MV.math_n(nt, "MULTIPLY", v_up, MV.map_range(nt, sep.outputs["Y"], 0.78, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    streaks = MV.noise(nt, MV.obj_vec(nt, env_root, (0.24, 0.24, 0.030)), 1.6, detail=5.0, rough=0.55).outputs["Fac"]
    streak_f = MV.map_range(nt, streaks, 0.28, 0.80, 0.12, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
    view_f = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), 0.10, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    alpha_raw = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", h_fade, v_fade), MV.math_n(nt, "MULTIPLY", streak_f, view_f))
    lp = nt.nodes.new("ShaderNodeLightPath")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", alpha_raw, v1=0.075), lp.outputs["Is Camera Ray"], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.15
    nt.links.new(MV.mix_n(nt, "RGBA", v_up, (0.08, 0.36, 0.52, 1.0), (0.34, 0.72, 0.84, 1.0)), em.inputs["Color"])
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def _build_god_ray_shafts(col: Any, env_root: Any) -> list[Any]:
    """Build 8 broad, softly blended god-ray shafts strictly at `Y >= +16.0 m` (100% ray-clear)."""
    ray_mat = _build_god_ray_material(env_root)
    specs = (
        ("GodRay_Near_01", -32.0, 17.0, 11.0, 34.0, 16.0, -5.0,  1.2), ("GodRay_Near_02", -12.0, 19.0, 12.5, 36.0, 15.0,  4.0, -1.0),
        ("GodRay_Near_03",   8.0, 18.0, 13.0, 36.0, 16.5, -3.0,  1.4), ("GodRay_Near_04",  28.0, 21.0, 12.0, 35.0, 15.5,  5.0, -1.1),
        ("GodRay_Far_01",  -58.0, 42.0, 20.0, 46.0, 16.0,  6.0,  1.8), ("GodRay_Far_02",  -18.0, 46.0, 22.0, 48.0, 15.0, -5.0, -1.5),
        ("GodRay_Far_03",   20.0, 48.0, 24.0, 50.0, 16.5,  4.0,  1.6), ("GodRay_Far_04",   58.0, 44.0, 20.0, 46.0, 15.5, -6.0, -1.4),
    )
    shafts: list[Any] = []
    for name, x, y, w, h, tilt_deg, yaw_deg, dx in specs:
        bm = bmesh.new()
        face = bm.faces.new((bm.verts.new((-0.5 * w, 0.0, -h)), bm.verts.new((0.5 * w, 0.0, -h)), bm.verts.new((0.36 * w, 0.0, 0.0)), bm.verts.new((-0.36 * w, 0.0, 0.0))))
        uv_l = bm.loops.layers.uv.new("UVMap")
        for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): loop[uv_l].uv = uv
        me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(ray_mat); bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new(name, me)
        obj.location, obj.rotation_euler = (x, y, -0.05), Euler((0.0, math.radians(tilt_deg), math.radians(yaw_deg)), "XYZ")
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False; col.objects.link(obj)
        obj.keyframe_insert("location", frame=1); obj.location = (x + dx, y, -0.05); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
        shafts.append(obj)
    return shafts


def _aim_object(obj: Any, loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> None:
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")


def _make_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float | None = None,
    spread_deg: float = 100.0, shape: str | None = None,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    ld.shape, ld.size = (shape or ("RECTANGLE" if sy is not None else "SQUARE")), float(sx)
    if sy is not None and ld.shape == "RECTANGLE": ld.size_y = float(sy)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld); _aim_object(obj, loc, tgt); obj.visible_camera = False; col.objects.link(obj)
    return obj


def _make_point_light(col: Any, name: str, loc: tuple[float, float, float], energy: float, color: tuple[float, float, float], radius: float) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    obj = bpy.data.objects.new(name, ld); obj.location, obj.visible_camera = Vector(loc), False; col.objects.link(obj)
    return obj


def _keyframe_b1_tracking_lights(
    key_l: Any, fill_l: Any, rim_l: Any, hull_l: Any, flux_l: Any, keel_flux_l: Any, bay_l: Any, bay_in_l: Any,
) -> None:
    """Track Beat 1 macro + elevated hull daylight + soft radial keel bounce + nose cutaway lights."""
    for f in sorted(set(range(1, 661, 15)) | {1, 244, 396, 454, 495, 578, 636, 660}):
        tx, _, tz = C.torpedo_pose(float(f))["loc"]
        _aim_object(key_l, (tx + 2.2, -10.5, tz - 0.4), (tx + 0.4, 0.0, tz))
        _aim_object(fill_l, (tx - 1.4, -6.4, tz - 1.4), (tx + 0.2, 0.0, tz))
        _aim_object(rim_l, (tx - 1.8, 9.5, tz - 1.2), (tx + 0.5, 0.0, tz))
        _aim_object(hull_l, (tx + 2.0, -20.0, 2.0), (tx, -6.5, -1.0))
        for obj in (key_l, fill_l, rim_l, hull_l):
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)

    for obj, e_on in ((key_l, 760.0), (fill_l, 185.0), (rim_l, 920.0), (hull_l, 2800.0)):
        for f, e in ((1, e_on), (660, e_on), (661, 0.0), (C.TOTAL_FRAMES, 0.0)):
            obj.data.energy = e; obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(obj.data, "CONSTANT", frames=(660, 661), data_paths=("energy",))

    for f in sorted(set(range(388, 780, 6)) | {1, 388, 430, 454, 495, 622, 654, 740, 772, 776, C.TOTAL_FRAMES}):
        tx, _, tz = C.torpedo_pose(float(min(f, 772)))["loc"]
        open_u, flux_s = C.nose_cutaway_open(float(f)), C.magnetic_flux_strength(float(f))
        flux_l.location = Vector((tx + 1.74, -0.36, tz + 0.54)); flux_l.keyframe_insert("location", frame=f)
        flux_l.data.energy = 18.0 * flux_s; flux_l.data.keyframe_insert("energy", frame=f)
        _aim_object(keel_flux_l, (tx + 1.76, -1.2, C.SHIP_KEEL_Z - 1.15), (tx + 1.76, 0.0, C.SHIP_KEEL_Z + 0.20))
        keel_flux_l.keyframe_insert("location", frame=f); keel_flux_l.keyframe_insert("rotation_euler", frame=f)
        keel_flux_l.data.energy = 115.0 * flux_s; keel_flux_l.data.keyframe_insert("energy", frame=f)
        _aim_object(bay_l, (tx + 1.66, -0.92, tz - 0.02), (tx + 1.66, 0.0, tz))
        bay_l.keyframe_insert("location", frame=f); bay_l.keyframe_insert("rotation_euler", frame=f)
        bay_l.data.energy = 44.0 * open_u; bay_l.data.keyframe_insert("energy", frame=f)
        bay_in_l.location = Vector((tx + 1.72, -0.14, tz + 0.08)); bay_in_l.keyframe_insert("location", frame=f)
        bay_in_l.data.energy = 14.0 * open_u; bay_in_l.data.keyframe_insert("energy", frame=f)

def _keyframe_blast_lights(blast_l: Any, keel_bounce_l: Any) -> None:
    """Sync subsea blast & wide keel bounce lights strictly below keel (cool cyan during collapse/jet, zero salmon hotdog!)."""
    det_f, jet_f = C.EV["warhead_detonate"], C.EV["water_hammer_jet"]
    dense = set(range(det_f - 2, det_f + 46, 2)) | set(range(jet_f - 6, jet_f + 92, 4))
    kfs = sorted(dense | set(range(det_f, 1860, 18)) | {1, det_f - 2, det_f, C.EV["bubble_heave_peak"], 1010, 1120, 1140, jet_f - 2, jet_f, 1620, C.TOTAL_FRAMES})
    for f in kfs:
        ff = float(f)
        flash, bub, jet = C.detonation_flash_intensity(ff), C.gas_bubble_state(ff), C.water_hammer_jet_state(ff)
        if ff < float(jet_f - 4):
            fade_warm = 1.0 - C.smoothstep(1010.0, 1115.0, ff)
            e = (125000.0 * flash + 14000.0 * bub["glow"]) * fade_warm
            col = (1.0, 0.44 + 0.08 * flash, 0.03 + 0.02 * flash)
            cx, cy, cz = bub["center"] if bub["visible"] else C.DET_POS
            pos = (cx, cy, min(-8.0, cz))
            cool_u = C.smoothstep(1080.0, 1210.0, ff)
            e_kb = (26000.0 * flash + 5800.0 * bub["glow"]) * fade_warm + 14000.0 * cool_u
            col_kb = (0.40, 0.86, 1.0) if cool_u > 0.18 else (1.0, 0.50, 0.06)
        else:
            e, col = 22000.0 * jet["intensity"], (0.36, 0.84, 1.0)
            e_kb, col_kb = 18000.0 * max(0.25 * (1.0 - C.smoothstep(1550.0, 1660.0, ff)), jet["intensity"]), (0.42, 0.86, 1.0)
            pos = (0.0, -1.5, min(-9.0, C.lerp(-16.5, -10.5, jet["intensity"])))
        blast_l.location = Vector(pos); blast_l.keyframe_insert("location", frame=f)
        blast_l.data.energy, blast_l.data.color = e, col
        blast_l.data.keyframe_insert("energy", frame=f); blast_l.data.keyframe_insert("color", frame=f)
        keel_bounce_l.data.energy, keel_bounce_l.data.color = e_kb, col_kb
        keel_bounce_l.data.keyframe_insert("energy", frame=f); keel_bounce_l.data.keyframe_insert("color", frame=f)

def _build_subsea_lighting(col: Any) -> dict[str, Any]:
    """Directional marine sun, Beat 1 macro+hull+cutaway rig, boosted B2-B4 warship fill & wide glare-free blast lights."""
    sun_d = bpy.data.lights.new("Light_Subsea_Sun", type="SUN")
    sun_d.energy, sun_d.angle, sun_d.color = 3.4, math.radians(1.6), (0.78, 0.88, 0.96)
    sun_o = bpy.data.objects.new("Light_Subsea_Sun", sun_d)
    sun_o.rotation_euler = Vector((-0.30, 0.36, -0.88)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(sun_o)

    b1_key = _make_area_light(col, "Light_B1_Macro_Key", (-24.0, -10.5, -7.75), (-25.0, 0.0, -7.3), 760.0, (0.68, 0.90, 1.0), 3.6, spread_deg=62.0)
    b1_fill = _make_area_light(col, "Light_B1_Macro_Fill", (-26.0, -6.4, -8.8), (-25.0, 0.0, -7.3), 185.0, (0.24, 0.58, 0.78), 5.2, spread_deg=110.0)
    b1_rim = _make_area_light(col, "Light_B1_Macro_Rim", (-27.0, 9.5, -8.55), (-25.0, 0.0, -7.3), 920.0, (0.42, 0.86, 1.0), 4.0, spread_deg=85.0)
    b1_hull = _make_area_light(col, "Light_B1_Hull_Caustic", (-23.0, -20.0, 2.0), (-25.0, -6.5, -1.0), 2800.0, (0.66, 0.86, 0.98), 20.0, 8.0, spread_deg=95.0)
    ship_top = _make_area_light(col, "Light_Ship_Top_Caustic", (0.0, -8.0, 24.0), (0.0, 0.0, 2.0), 28000.0, (0.68, 0.80, 0.90), 112.0, 32.0, spread_deg=118.0)
    ship_fill = _make_area_light(col, "Light_Ship_Starboard_Fill", (0.0, -38.0, -9.0), (0.0, 0.0, -4.5), 82000.0, (0.38, 0.66, 0.80), 118.0, 34.0, spread_deg=128.0)
    ship_rim = _make_area_light(col, "Light_Ship_Abyssal_Rim", (0.0, 38.0, -5.0), (0.0, 0.0, -6.5), 24000.0, (0.30, 0.78, 0.98), 108.0, 26.0, spread_deg=108.0)
    for lo in (b1_fill, b1_hull, ship_fill): lo.visible_glossy = False
    for lo in (b1_key, b1_rim, ship_top, ship_rim): lo.visible_glossy = True
    for obj, e_b1, e_wide in ((ship_top, 7500.0, 28000.0), (ship_fill, 16000.0, 82000.0), (ship_rim, 7200.0, 24000.0)):
        for f, e in ((1, e_b1), (660, e_b1), (661, e_wide), (C.TOTAL_FRAMES, e_wide)):
            obj.data.energy = e; obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(obj.data, "CONSTANT", frames=(660, 661), data_paths=("energy",))

    flux_l = _make_point_light(col, "Light_Magnetic_Flux", (0.0, -0.36, C.TORPEDO_DET_Z), 0.0, (0.06, 0.72, 1.0), 0.25)
    keel_flux_l = _make_area_light(col, "Light_Magnetic_KeelBounce", (0.0, -1.2, C.SHIP_KEEL_Z - 1.15), (0.0, 0.0, C.SHIP_KEEL_Z + 0.20), 0.0, (0.04, 0.74, 1.0), 1.8, spread_deg=100.0, shape="DISK")
    bay_l = _make_area_light(col, "Light_Nose_Cutaway_Key", (0.0, -0.92, C.TORPEDO_DET_Z), (0.0, 0.0, C.TORPEDO_DET_Z), 0.0, (1.0, 0.88, 0.70), 0.65, 0.24, spread_deg=40.0)
    bay_in_l = _make_point_light(col, "Light_Nose_Cutaway_Rim", (0.0, -0.14, C.TORPEDO_DET_Z), 0.0, (1.0, 0.80, 0.52), 0.06)
    blast_l = _make_point_light(col, "Light_Detonation_Blast", C.DET_POS, 0.0, (1.0, 0.44, 0.04), 2.2)
    blast_l.data.use_nodes = True; bnt = blast_l.data.node_tree; bem = next((n for n in bnt.nodes if n.type == "EMISSION"), None)
    if bem is not None:
        bg = bnt.nodes.new("ShaderNodeNewGeometry"); bsep = bnt.nodes.new("ShaderNodeSeparateXYZ")
        bnt.links.new(bg.outputs["Incoming"], bsep.inputs["Vector"])
        bnt.links.new(MV.map_range(bnt, bsep.outputs["Z"], -0.92, -0.42, 0.14, 1.0, "SMOOTHSTEP"), bem.inputs["Strength"])
    keel_bounce_l = _make_area_light(col, "Light_Keel_BlastBounce", (0.0, -3.5, -13.5), (0.0, 0.0, -6.8), 0.0, (1.0, 0.50, 0.06), 24.0, 12.0, spread_deg=118.0)
    for lo in (flux_l, keel_flux_l, keel_bounce_l, blast_l): lo.visible_glossy = False
    for lo in (bay_l, bay_in_l): lo.visible_glossy = True
    _keyframe_b1_tracking_lights(b1_key, b1_fill, b1_rim, b1_hull, flux_l, keel_flux_l, bay_l, bay_in_l)
    _keyframe_blast_lights(blast_l, keel_bounce_l)
    return {"sun": sun_o, "b1_key": b1_key, "b1_fill": b1_fill, "b1_rim": b1_rim, "b1_hull": b1_hull,
            "ship_top": ship_top, "ship_fill": ship_fill, "ship_rim": ship_rim, "magnetic_flux": flux_l,
            "keel_flux": keel_flux_l, "bay_key": bay_l, "detonation_blast": blast_l, "keel_bounce": keel_bounce_l}

def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    env_root = MV.pick_root(local_roots, "env", "ocean", "hero")
    return {"world": _setup_subsea_world(), "ocean_surface": _build_ocean_surface(col, mats.get("ocean_surface") if mats else None),
            "seabed": _build_seabed(col, mats.get("subsea_backdrop") if mats else None),
            "god_rays": _build_god_ray_shafts(col, env_root), "lights": _build_subsea_lighting(col)}

build_environment_and_lighting = build_environment
