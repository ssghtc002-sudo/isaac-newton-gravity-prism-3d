"""torpedo_env.py — Split-Level Ocean Surface + 4K .exr HDRI Sky, Subsea God-Rays & Glare-Free Lighting (V2.2, <= 345 lines)."""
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


def _wave_z(x: float, y: float) -> float:
    """Deterministic ocean wave displacement at (x, y) around waterline Z=0.0m."""
    dist_damp = 1.0 - 0.72 * C.smoothstep(240.0, 1200.0, math.hypot(x, y))
    w = (
        0.30 * math.sin(x * 0.062 + y * 0.044)
        + 0.16 * math.cos(x * 0.15 - y * 0.12 + 0.7)
        + 0.07 * math.sin(x * 0.38 + y * 0.34)
    ) * dist_damp
    return C.WATERLINE_Z + w * (0.58 + 0.42 * C.smoothstep(4.0, 26.0, abs(y)))


def _setup_subsea_world() -> Any:
    """4K .exr HDRI sky (Beats 2-4 above horizon) + continuous Mode-D subsea gradient (Beat 1 full, Beats 2-4 below waterline)."""
    world = None
    for res in ("4k", "2k"):
        try:
            world = cc0.apply_hdri_world("kloppenheim_06_puresky", res=res, strength=1.15, rot_z_deg=32.0)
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

    # WorldSkyMode: 0.0 in Beat 1 (pure subsea), 1.0 in Beats 2-4 (open 4K .exr HDRI sky above waterline!)
    sky_mode = nt.nodes.new("ShaderNodeValue")
    sky_mode.name = "WorldSkyMode"
    sky_mode.outputs[0].default_value = 0.0
    for f, v in ((1, 0.0), (660, 0.0), (661, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sky_mode.outputs[0].default_value = v
        sky_mode.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, "CONSTANT", frames=(660, 661))

    # Extract raw 4K .exr HDRI socket (or daylight fallback)
    hdri_sock = None
    if bg_ibl is not None and bg_ibl.inputs["Color"].is_linked:
        env_link = bg_ibl.inputs["Color"].links[0]
        hdri_sock = env_link.from_socket
        nt.links.remove(env_link)
    if bg_ibl is None:
        bg_ibl = nt.nodes.new("ShaderNodeBackground")

    # Non-camera IBL: below horizon deep subsea navy; above horizon muted caustic (Beat 1) -> full 4K HDRI daylight (Beats 2-4)
    ibl_up = MV.map_range(nt, sep.outputs["Z"], -0.02, 0.12, 0.0, 1.0, "SMOOTHSTEP")
    if hdri_sock is not None:
        mx_b1 = nt.nodes.new("ShaderNodeMix")
        mx_b1.data_type, mx_b1.blend_type, mx_b1.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx_b1.inputs[7].default_value = (0.30, 0.56, 0.68, 1.0)
        nt.links.new(hdri_sock, mx_b1.inputs[6])
        top_ibl = MV.mix_n(nt, "RGBA", sky_mode.outputs[0], (0.30, 0.56, 0.68, 1.0), (0.85, 0.92, 1.0, 1.0),
                           a_sock=mx_b1.outputs[2], b_sock=hdri_sock)
    else:
        top_ibl = MV.mix_n(nt, "RGBA", sky_mode.outputs[0], (0.20, 0.45, 0.58, 1.0), (0.58, 0.74, 0.90, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", ibl_up, (0.012, 0.044, 0.070, 1.0), (0.50, 0.70, 0.86, 1.0), b_sock=top_ibl), bg_ibl.inputs["Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", sky_mode.outputs[0], 0.68, 1.15), bg_ibl.inputs["Strength"])

    # Continuous deep subsea ocean gradient (Beat 1 100% locked; Beats 2-4 lifted out of crushed #000000 black into deep-ocean dark-teal scattering!)
    low_fac = MV.map_range(nt, sep.outputs["Z"], -0.46, -0.10, 0.0, 1.0, "SMOOTHSTEP")
    mid_fac = MV.map_range(nt, sep.outputs["Z"], -0.10, -0.008, 0.0, 1.0, "SMOOTHSTEP")
    hi_fac = MV.map_range(nt, sep.outputs["Z"], -0.008, 0.38, 0.0, 1.0, "SMOOTHSTEP")
    deep_b1 = MV.mix_n(nt, "RGBA", low_fac, (0.0005, 0.0032, 0.009, 1.0), (0.0018, 0.012, 0.028, 1.0))
    mid_b1 = MV.mix_n(nt, "RGBA", mid_fac, (0.0018, 0.012, 0.028, 1.0), (0.016, 0.088, 0.128, 1.0), a_sock=deep_b1)
    grad_b1 = MV.mix_n(nt, "RGBA", hi_fac, (0.016, 0.088, 0.128, 1.0), (0.040, 0.165, 0.210, 1.0), a_sock=mid_b1)
    # Beats 2-4 deep-ocean dark-teal scatter falloff (lifts lower 45% black void subtly while keeping abyssal depth)
    low_b24 = MV.map_range(nt, sep.outputs["Z"], -0.56, -0.14, 0.0, 1.0, "SMOOTHSTEP")
    mid_b24 = MV.map_range(nt, sep.outputs["Z"], -0.14, -0.010, 0.0, 1.0, "SMOOTHSTEP")
    deep_b24 = MV.mix_n(nt, "RGBA", low_b24, (0.0022, 0.0135, 0.028, 1.0), (0.0075, 0.042, 0.070, 1.0))
    grad_b24 = MV.mix_n(nt, "RGBA", mid_b24, (0.0075, 0.042, 0.070, 1.0), (0.022, 0.112, 0.158, 1.0), a_sock=deep_b24)
    sub_grad = MV.mix_n(nt, "RGBA", sky_mode.outputs[0], (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=grad_b1, b_sock=grad_b24)
    caustic = MV.noise(nt, tc.outputs["Generated"], 7.5, detail=4.0, rough=0.58).outputs["Fac"]
    caust_lo = MV.mix_n(nt, "FLOAT", sky_mode.outputs[0], 0.08, 0.24)
    caust_w = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, caustic, 0.34, 0.84, 0.0, 0.16, "SMOOTHSTEP"),
                        MV.map_range(nt, sep.outputs["Z"], -0.36, 0.10, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    caust_w = MV.math_n(nt, "ADD", caust_w, MV.math_n(nt, "MULTIPLY", caust_lo, MV.map_range(nt, caustic, 0.42, 0.86, 0.0, 0.10, "SMOOTHSTEP")), clamp=True)
    subsea_cam = MV.mix_n(nt, "RGBA", caust_w, (0.003, 0.018, 0.036, 1.0), (0.052, 0.215, 0.265, 1.0), a_sock=sub_grad)

    # Split-level camera background (Beats 2-4): open 4K .exr HDRI sky above horizon, deep subsea below waterline!
    bg_sub = nt.nodes.new("ShaderNodeBackground"); bg_sub.inputs["Strength"].default_value = 1.0
    nt.links.new(subsea_cam, bg_sub.inputs["Color"])

    bg_sky = nt.nodes.new("ShaderNodeBackground"); bg_sky.inputs["Strength"].default_value = 1.05
    if hdri_sock is not None:
        nt.links.new(hdri_sock, bg_sky.inputs["Color"])
    else:
        sky_g = MV.map_range(nt, sep.outputs["Z"], 0.0, 0.55, 0.0, 1.0, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "RGBA", sky_g, (0.52, 0.68, 0.82, 1.0), (0.16, 0.36, 0.66, 1.0)), bg_sky.inputs["Color"])

    # Transition sits strictly at sep.Z in [-0.010, -0.001], completely covered by the opaque ocean horizon strip!
    above_hor = MV.map_range(nt, sep.outputs["Z"], -0.010, -0.001, 0.0, 1.0, "SMOOTHSTEP")
    use_sky = MV.math_n(nt, "MULTIPLY", sky_mode.outputs[0], above_hor, clamp=True)
    bg_cam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(use_sky, bg_cam.inputs["Fac"])
    nt.links.new(bg_sub.outputs["Background"], bg_cam.inputs[1])
    nt.links.new(bg_sky.outputs["Background"], bg_cam.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], ms.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], ms.inputs[1])
    nt.links.new(bg_cam.outputs["Shader"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    return world


def _ocean_front_y(x: float) -> float:
    """Organic choppy front shoreline strictly BEHIND the destroyer port beam (Y >= +11.0m, ZERO foreground hull/plume cut!)."""
    return 12.6 + 1.05 * math.sin(x * 0.085) + 0.55 * math.cos(x * 0.21 + 0.9)


def _build_ocean_surface(col: Any, surface_mat: Any, meniscus_mat: Any) -> tuple[Any, Any]:
    """V2.3: Opaque choppy Z=0 ocean strictly BEHIND ship hull (Y >= +11.0m -> +1800m) + subtle dark-marine trailing lip."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=172, y_segments=144, size=1.0)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    xs, ys = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts]
    x0, dx, y0, dy = min(xs), max(1e-6, max(xs) - min(xs)), min(ys), max(1e-6, max(ys) - min(ys))
    for v in bm.verts:
        sx = 2.0 * ((v.co.x - x0) / dx) - 1.0
        uy = (v.co.y - y0) / dy
        x = math.copysign(950.0 * (0.22 * abs(sx) + 0.78 * (abs(sx) ** 2.0)), sx)
        yf = _ocean_front_y(x)
        y = yf + (1800.0 - yf) * (0.18 * uy + 0.82 * (uy ** 2.25))
        near_chop = 0.24 * (1.0 - C.smoothstep(0.0, 0.14, uy)) * math.sin(x * 0.28 + y * 0.22)
        v.co = Vector((x, y, _wave_z(x, y) + near_chop))
    for face in bm.faces:
        if face.normal.z < 0.0:
            face.normal_flip()
        for loop in face.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 0.05, loop.vert.co.y * 0.05)
    me = bpy.data.meshes.new("Env_OceanSurface_Mesh")
    if surface_mat is not None:
        me.materials.append(surface_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_OceanSurface", me)
    obj.visible_shadow = False; col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0); obj.keyframe_insert("location", frame=1)
    obj.location = (6.0, 0.0, 0.0); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
    SA.keyframe_visibility(obj, [(661, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # Subtle dark-marine feathered edge lip strictly behind hull (Y >= +11.0m — NEVER crosses foreground hull or plumes!)
    bm_m = bmesh.new(); uv_m = bm_m.loops.layers.uv.new("UVMap")
    nx = 180
    top_v, bot_v = [], []
    for ix in range(nx + 1):
        u = ix / float(nx)
        x = C.lerp(-280.0, 280.0, u)
        yf = _ocean_front_y(x)
        wz = _wave_z(x, yf) + 0.24 * math.sin(x * 0.28 + yf * 0.22)
        top_v.append(bm_m.verts.new((x, yf - 0.02, wz + 0.02)))
        bot_v.append(bm_m.verts.new((x, yf - 0.02, wz - 0.68)))
    for ix in range(nx):
        u0, u1 = ix / float(nx), (ix + 1) / float(nx)
        f = bm_m.faces.new((bot_v[ix], bot_v[ix + 1], top_v[ix + 1], top_v[ix]))
        for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            lp[uv_m].uv = uv
    me_m = bpy.data.meshes.new("Env_OceanMeniscus_Mesh")
    if meniscus_mat is not None:
        me_m.materials.append(meniscus_mat)
    bm_m.to_mesh(me_m); bm_m.free()
    for poly in me_m.polygons:
        poly.use_smooth = True
    men_obj = bpy.data.objects.new("Env_OceanMeniscus", me_m)
    men_obj.visible_shadow = False; col.objects.link(men_obj)
    men_obj.location = (0.0, 0.0, 0.0); men_obj.keyframe_insert("location", frame=1)
    men_obj.location = (6.0, 0.0, 0.0); men_obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(men_obj, "LINEAR", data_paths=("location",))
    SA.keyframe_visibility(men_obj, [(661, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return obj, men_obj


def _build_seabed(col: Any, backdrop_mat: Any) -> Any:
    """Deep abyssal seabed faded smoothly to #000810 transparent."""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=1.0)
    for v in bm.verts:
        x, y = v.co.x * 320.0, 40.0 + v.co.y * 240.0
        v.co = Vector((x, y, C.SEABED_Z + 1.8 * math.sin(x * 0.025) * math.cos(y * 0.03)))
    me = bpy.data.meshes.new("Env_AbyssalSeabed_Mesh")
    if backdrop_mat is not None:
        me.materials.append(backdrop_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Env_AbyssalSeabed", me)
    obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_god_ray_material(env_root: Any, alpha_gain: float = 0.068, name: str = "Mat_Subsea_GodRay") -> Any:
    """Soft feathered sunlit subsea god-ray shafts strictly below waterline."""
    mat, nt, out = MV.new_mat(name)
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
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", alpha_raw, v1=alpha_gain), lp.outputs["Is Camera Ray"], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.10
    nt.links.new(MV.mix_n(nt, "RGBA", v_up, (0.08, 0.36, 0.52, 1.0), (0.32, 0.70, 0.84, 1.0)), em.inputs["Color"])
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def _build_god_ray_shafts(col: Any, env_root: Any) -> list[Any]:
    """Build 8 softly blended subsea god-ray shafts (Y >= +17m) + 2 subtle split-hull chasm light shafts (f=1712..1920)."""
    ray_mat = _build_god_ray_material(env_root, 0.068, "Mat_Subsea_GodRay")
    breach_mat = _build_god_ray_material(env_root, 0.092, "Mat_Subsea_BreachRay")
    specs = (
        ("GodRay_Near_01", -32.0, 17.0, 11.0, 44.0, 16.0, -5.0,  1.2, ray_mat, None),
        ("GodRay_Near_02", -12.0, 19.0, 12.5, 46.0, 15.0,  4.0, -1.0, ray_mat, None),
        ("GodRay_Near_03",   8.0, 18.0, 13.0, 46.0, 16.5, -3.0,  1.4, ray_mat, None),
        ("GodRay_Near_04",  28.0, 21.0, 12.0, 45.0, 15.5,  5.0, -1.1, ray_mat, None),
        ("GodRay_Far_01",  -58.0, 42.0, 20.0, 56.0, 16.0,  6.0,  1.8, ray_mat, None),
        ("GodRay_Far_02",  -18.0, 46.0, 22.0, 58.0, 15.0, -5.0, -1.5, ray_mat, None),
        ("GodRay_Far_03",   20.0, 48.0, 24.0, 60.0, 16.5,  4.0,  1.6, ray_mat, None),
        ("GodRay_Far_04",   58.0, 44.0, 20.0, 56.0, 15.5, -6.0, -1.4, ray_mat, None),
        ("GodRay_Breach_01", -0.6,  3.2, 13.5, 34.0, 11.0, -4.0,  0.8, breach_mat, (1712, C.TOTAL_FRAMES)),
        ("GodRay_Breach_02",  1.4,  5.6, 16.0, 38.0, 14.0,  5.0, -0.6, breach_mat, (1718, C.TOTAL_FRAMES)),
    )
    shafts: list[Any] = []
    for name, x, y, w, h, tilt_deg, yaw_deg, dx, rmat, vis in specs:
        bm = bmesh.new()
        face = bm.faces.new((bm.verts.new((-0.5 * w, 0.0, -h)), bm.verts.new((0.5 * w, 0.0, -h)), bm.verts.new((0.36 * w, 0.0, 0.0)), bm.verts.new((-0.36 * w, 0.0, 0.0))))
        uv_l = bm.loops.layers.uv.new("UVMap")
        for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_l].uv = uv
        me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(rmat); bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new(name, me)
        obj.location, obj.rotation_euler = (x, y, -0.35), Euler((0.0, math.radians(tilt_deg), math.radians(yaw_deg)), "XYZ")
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False; col.objects.link(obj)
        obj.keyframe_insert("location", frame=1); obj.location = (x + dx, y, -0.35); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
        if vis is not None:
            SA.keyframe_visibility(obj, [vis], total_frames=C.TOTAL_FRAMES)
        shafts.append(obj)
    return shafts


import torpedo_env_lights as EL


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    env_root = MV.pick_root(local_roots, "env", "ocean", "hero")
    ocean_obj, men_obj = _build_ocean_surface(
        col, mats.get("ocean_surface") if mats else None, mats.get("ocean_meniscus") if mats else None,
    )
    return {
        "world": _setup_subsea_world(), "ocean_surface": ocean_obj, "ocean_meniscus": men_obj,
        "seabed": _build_seabed(col, mats.get("subsea_backdrop") if mats else None),
        "god_rays": _build_god_ray_shafts(col, env_root), "lights": EL.build_subsea_lighting(col),
    }


build_environment_and_lighting = build_environment
