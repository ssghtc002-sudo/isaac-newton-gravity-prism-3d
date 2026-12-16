"""sub_env.py — Mode C->D Continuous Ocean World, Wave Surface, God-Rays & Lighting (Episode #15, <= 348 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cinema_camera as CAM
import studio_animation as SA
import sub_contract as C
import sub_mat_vfx as MV

_CUT_PRE = C.HARD_CUT_PRE_FRAMES[0]  # 1756


def _resolve_hdri_path() -> tuple[str, Path | None]:
    """Locate warm-cached 4K ocean sky `.exr` HDRI first, falling back to Poly Haven IDs."""
    for aid in ("kloppenheim_06_puresky", "kloofendal_48d_partly_cloudy_puresky"):
        for res in ("4k", "2k"):
            p = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{aid}_{res}.exr"
            if p.is_file() and p.stat().st_size > 0:
                return aid, p
    return "kloppenheim_06_puresky", None


def _key_val_node(nt: Any, val_node: Any, pairs: list[tuple[int, float]] | tuple[tuple[int, float], ...], cut_frames: tuple[int, ...] = ()) -> None:
    """Keyframe a `ShaderNodeValue` output across frames with optional `CONSTANT` cut snaps."""
    sock = val_node.outputs[0]
    for f, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    if cut_frames:
        SA.set_fcurve_interp(nt, "CONSTANT", frames=cut_frames)


def _setup_ocean_world() -> tuple[Any, Any]:
    """Build Mode C sunlit 4K HDRI -> Mode D deep pelagic indigo world driven by actual camera submersion."""
    aid, exr_override = _resolve_hdri_path()
    try:
        world = cc0.apply_hdri_world(aid, res="4k", strength=1.15, rot_z_deg=24.0, exr_path_override=exr_override)
    except Exception:  # noqa: BLE001
        world = bpy.context.scene.world or bpy.data.worlds.new("Sub_Ocean_World")
        bpy.context.scene.world = world
        world.use_nodes = True

    nt = world.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
    bg_ibl = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground")
    env_sock = bg_ibl.inputs["Color"].links[0].from_socket if bg_ibl.inputs["Color"].is_linked else None
    if bg_ibl.inputs["Color"].is_linked: nt.links.remove(bg_ibl.inputs["Color"].links[0])

    # Drive Subsea_Depth_Mix -> 1.0 by cz=-2.0m & kill dry sky leakage (n_sky_vis=0.0 for cz <= -1.5m!)
    kfs = sorted(set(range(1, C.TOTAL_FRAMES + 1, 24)) | set(range(840, 955, 10)) | set(range(1230, 1320, 10)) | {720, 790, 791, 940, 1008, 1154, 1210, 1380, 1545, 1680, _CUT_PRE, _CUT_PRE + 1, C.TOTAL_FRAMES})
    depth_pairs, sky_pairs = [], []
    for f in kfs:
        cz = float(CAM.effective_camera_pose_at(float(f))["loc"][2])
        depth_pairs.append((f, 0.0 if (f > _CUT_PRE or cz >= -0.1) else C.smoothstep(-0.1, -2.0, cz)))
        sky_pairs.append((f, 1.0 if (f > _CUT_PRE or cz >= -0.1) else (1.0 - C.smoothstep(-0.1, -1.5, cz))))
    n_depth, n_sky_vis = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    n_depth.name, n_sky_vis.name = "Subsea_Depth_Mix", "Subsea_UpSky_Vis"
    _key_val_node(nt, n_depth, depth_pairs, (_CUT_PRE, 790))
    _key_val_node(nt, n_sky_vis, sky_pairs, (_CUT_PRE, 790))
    depth_s = n_depth.outputs[0]

    # IBL background: full 4K sunlit sky above water -> lush marine-cyan IBL underwater (illuminates hull & tiles)
    ibl_tint = MV.mix_n(nt, "RGBA", depth_s, (1.0, 1.0, 1.0, 1.0), (0.52, 0.86, 1.0, 1.0))
    if env_sock is not None:
        mx_ibl = nt.nodes.new("ShaderNodeMix")
        mx_ibl.data_type, mx_ibl.blend_type, mx_ibl.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(env_sock, mx_ibl.inputs[6]); nt.links.new(ibl_tint, mx_ibl.inputs[7]); nt.links.new(mx_ibl.outputs[2], bg_ibl.inputs["Color"])
    else:
        nt.links.new(ibl_tint, bg_ibl.inputs["Color"])
    nt.links.new(MV.map_range(nt, depth_s, 0.0, 1.0, 1.22, 0.96), bg_ibl.inputs["Strength"])

    # Camera background: Mode C sunlit HDRI sky -> Mode D rich illuminated marine turquoise-cyan gradient (ZERO pitch black!)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ray_z = sep.outputs["Z"]

    bg_sky = nt.nodes.new("ShaderNodeBackground")
    n_haze = nt.nodes.new("ShaderNodeValue"); n_haze.name = "Horizon_Haze_Active"
    _key_val_node(nt, n_haze, ((1, 1.0), (1000, 1.0), (1040, 0.0), (1490, 0.0), (_CUT_PRE, 0.0), (_CUT_PRE + 1, 1.0), (C.TOTAL_FRAMES, 1.0)), (_CUT_PRE,))
    sea_hor_c = MV.mix_n(nt, "RGBA", n_haze.outputs[0], (0.022, 0.115, 0.195, 1.0), (0.24, 0.36, 0.44, 1.0))
    hor_t = MV.mix_n(nt, "FLOAT", n_haze.outputs[0], 0.0, 1.0, a_sock=MV.map_range(nt, ray_z, -0.025, 0.020, 0.0, 1.0, "SMOOTHSTEP"), b_sock=MV.map_range(nt, ray_z, -0.055, 0.018, 0.0, 1.0, "SMOOTHSTEP"))
    nt.links.new(MV.mix_n(nt, "RGBA", hor_t, (0.022, 0.115, 0.195, 1.0), (0.42, 0.68, 0.88, 1.0), a_sock=sea_hor_c, b_sock=env_sock), bg_sky.inputs["Color"])
    bg_sky.inputs["Strength"].default_value = 1.12

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.018, 0.095, 0.175, 1.0)
    cr.elements[1].position, cr.elements[1].color = 1.0, (0.210, 0.720, 0.880, 1.0)
    for pos, col4 in ((0.28, (0.032, 0.165, 0.275, 1.0)), (0.52, (0.056, 0.275, 0.415, 1.0)), (0.78, (0.110, 0.480, 0.640, 1.0))):
        cr.elements.new(pos).color = col4
    nt.links.new(MV.map_range(nt, ray_z, -0.55, 0.55, 0.0, 1.0, "SMOOTHSTEP"), ramp.inputs["Fac"])

    n_sub_str = nt.nodes.new("ShaderNodeValue")
    n_sub_str.name = "Subsea_Bg_Strength"
    _key_val_node(nt, n_sub_str, ((1, 1.0), (920, 1.52), (1260, 1.48), (1540, 1.42), (_CUT_PRE, 1.42), (_CUT_PRE + 1, 1.0), (C.TOTAL_FRAMES, 1.0)), (_CUT_PRE,))
    bg_sub = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(ramp.outputs["Color"], bg_sub.inputs["Color"]); nt.links.new(n_sub_str.outputs[0], bg_sub.inputs["Strength"])

    up_sky = MV.map_range(nt, ray_z, 0.012, 0.14, 0.0, 1.0, "SMOOTHSTEP")
    eff_depth = MV.math_n(nt, "MULTIPLY", depth_s, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "MULTIPLY", up_sky, n_sky_vis.outputs[0], clamp=True), clamp=True), clamp=True)
    ms_cam, lp, ms_out = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(eff_depth, ms_cam.inputs["Fac"]); nt.links.new(bg_sky.outputs["Background"], ms_cam.inputs[1]); nt.links.new(bg_sub.outputs["Background"], ms_cam.inputs[2])
    nt.links.new(lp.outputs["Is Camera Ray"], ms_out.inputs["Fac"]); nt.links.new(bg_ibl.outputs["Background"], ms_out.inputs[1]); nt.links.new(ms_cam.outputs["Shader"], ms_out.inputs[2])
    nt.links.new(ms_out.outputs["Shader"], out.inputs["Surface"])
    return world, n_depth


def _stretch_axis(u: float, inner: float, outer: float) -> float:
    """Nonlinear coordinate stretch: fine wave density near hero, sweeping seamlessly to distant horizon."""
    au = abs(u)
    return math.copysign(inner * au + (outer - inner) * (au ** 3), u)


def _build_ocean_surface(col: Any, surface_mat: Any) -> Any:
    """Continuous high-subdiv open-ocean surface centered at submarine Y=0 (ZERO coarse quads, seams, or accordion pleats)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=200, y_segments=180, size=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        x = 34.0 + _stretch_axis(v.co.x, 115.0, 680.0)
        y = _stretch_axis(v.co.y, 95.0, 560.0) + 180.0 * (max(0.0, v.co.y) ** 2)
        swell = 0.44 * math.sin(x * 0.052 + y * 0.036) + 0.20 * math.cos(x * 0.128 - y * 0.092 + 0.7)
        chop = 0.10 * math.sin(x * 0.34 + y * 0.29) + 0.055 * math.cos(x * 0.62 - y * 0.48)
        v.co = Vector((x, y, C.WATERLINE_Z + swell + chop))
    for face in bm.faces:
        if face.normal.z < 0.0:
            face.normal_flip()
        for loop in face.loops:
            loop[uv_l].uv = (loop.vert.co.x * 0.04, loop.vert.co.y * 0.04)

    me = bpy.data.meshes.new("Env_OceanSurface_Mesh")
    if surface_mat is not None:
        me.materials.append(surface_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("Env_OceanSurface", me)
    sub_m = obj.modifiers.new("Ocean_Subsurf", "SUBSURF")
    sub_m.levels, sub_m.render_levels = 1, 2
    obj.visible_shadow = False
    col.objects.link(obj)
    # Smooth organic breach swell (f=1863) & splashdown crater (f=1926) shape keys (ZERO periodic radial accordion pleats!)
    sk_base = obj.shape_key_add(name="Basis", from_mix=False)
    sk_swell = obj.shape_key_add(name="BreachSwell", from_mix=False)
    sk_crater = obj.shape_key_add(name="SplashCrater", from_mix=False)
    for i, vb in enumerate(sk_base.data):
        vx, vy, vz = vb.co.x, vb.co.y, vb.co.z
        r_b, dz_b = math.hypot((vx - 38.0) * 0.82, (vy - 0.4) * 1.08), 0.0
        if r_b < 62.0:
            ang_b = math.atan2(vy - 0.4, vx - 38.0)
            asym = 1.0 + 0.16 * math.cos(ang_b - 0.4) + 0.12 * math.sin(3.0 * ang_b + 0.7)
            ring_b = (-1.6 * math.exp(-((r_b / 8.5) ** 2)) + 2.05 * math.exp(-((r_b - 15.0) / 8.2) ** 2) - 1.1 * math.exp(-((r_b - 28.0) / 9.5) ** 2) + 0.75 * math.exp(-((r_b - 42.0) / 10.0) ** 2)) * asym
            chop_b = (0.68 * math.sin(vx * 0.48 + vy * 0.42) + 0.44 * math.cos(vx * 0.92 - vy * 0.78) + 0.28 * math.sin(vx * 1.55 + vy * 1.35)) * math.exp(-((r_b / 32.0) ** 2))
            dz_b += ring_b + chop_b
        r_fg = math.hypot((vx - 68.0) * 0.72, (vy + 46.0) * 0.92)
        if r_fg < 115.0:
            dz_b += math.exp(-((r_fg / 68.0) ** 2)) * (0.38 * math.sin(vx * 0.16 + vy * 0.34 + 0.4 * math.sin(vx * 0.08)) + 0.22 * math.cos(vx * 0.31 - vy * 0.48 + 0.9) + 0.12 * math.sin(vx * 0.64 + vy * 0.82))
        if abs(dz_b) > 1e-5: sk_swell.data[i].co = Vector((vx, vy, vz + dz_b))
        r_c = math.hypot((vx - 42.0) * 0.72, (vy - 0.6) * 1.12)
        if r_c < 66.0:
            crater = -2.8 * math.exp(-((r_c / 10.8) ** 2)) + 4.1 * math.exp(-((r_c - 19.5) / 8.6) ** 2) - 1.25 * math.exp(-((r_c - 35.0) / 10.5) ** 2)
            ripple = 0.55 * math.cos(r_c * 0.36) * math.exp(-r_c / 36.0)
            sk_crater.data[i].co = Vector((vx, vy, vz + crater + ripple))
    for sk, keys in ((sk_swell, ((1, 0.0), (1842, 0.0), (1863, 0.94), (1895, 1.0), (1936, 0.42), (C.TOTAL_FRAMES, 0.20))), (sk_crater, ((1, 0.0), (1914, 0.0), (1926, 0.88), (1950, 1.0), (C.TOTAL_FRAMES, 0.78)))):
        for kf, kv in keys: sk.value = kv; sk.keyframe_insert("value", frame=kf)
    obj.location = (0.0, 0.0, 0.0); obj.keyframe_insert("location", frame=1)
    obj.location = (6.8, -1.6, 0.0); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
    return obj


def _build_seabed(col: Any, seabed_mat: Any) -> Any:
    """Deep abyssal seabed at `Z = -90.0 m`; auto-hidden in mid-water (`Z_cam > -55m`) to prevent black horizon wall."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=44, y_segments=44, size=1.0)
    for v in bm.verts:
        x, y = 30.0 + v.co.x * 680.0, 140.0 + v.co.y * 520.0
        v.co = Vector((x, y, C.SEABED_Z + 2.6 * math.sin(x * 0.022) * math.cos(y * 0.026) + 1.1 * math.sin(x * 0.075 + y * 0.055)))
    me = bpy.data.meshes.new("Env_AbyssalSeabed_Mesh")
    if seabed_mat is not None: me.materials.append(seabed_mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new("Env_AbyssalSeabed", me)
    obj.visible_shadow = False
    if min(float(CAM.effective_camera_pose_at(float(f))["loc"][2]) for f in range(1, C.TOTAL_FRAMES + 1, 15)) > -55.0:
        obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _build_god_ray_material() -> Any:
    """Luminous sunlit turquoise-cyan god-ray shafts (cubed horizontal feather, zero curtain stripes, alpha <= 0.135)."""
    mat, nt, out = MV.new_mat("Mat_Sub_GodRay")
    tc_uv, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_uv.outputs["UV"], sep.inputs["Vector"])
    h_arch = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True)), v1=4.0, clamp=True)
    h_fade = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", h_arch, h_arch, clamp=True), h_arch, clamp=True)
    v_up = MV.map_range(nt, sep.outputs["Y"], 0.22, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    v_fade = MV.math_n(nt, "MULTIPLY", v_up, MV.map_range(nt, sep.outputs["Y"], 0.86, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    streak_f = MV.map_range(nt, MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (0.18, 0.18, 0.028)), 0.7, 0.25, 1.6, detail=4.5, rough=0.56), 0.24, 0.76, 0.18, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    view_f = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), 0.10, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    n_vis = nt.nodes.new("ShaderNodeValue"); n_vis.name = "GodRay_Subsea_Vis"
    _key_val_node(nt, n_vis, ((1, 0.0), (800, 0.0), (885, 1.0), (1380, 1.0), (1500, 0.76), (_CUT_PRE, 0.72), (_CUT_PRE + 1, 0.0), (C.TOTAL_FRAMES, 0.0)), (_CUT_PRE,))
    lp = nt.nodes.new("ShaderNodeLightPath")
    raw_a = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", h_fade, v_fade), MV.math_n(nt, "MULTIPLY", streak_f, view_f))
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", raw_a, v1=0.135), MV.math_n(nt, "MULTIPLY", n_vis.outputs[0], lp.outputs["Is Camera Ray"]), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.05
    nt.links.new(MV.mix_n(nt, "RGBA", v_up, (0.14, 0.62, 0.84, 1.0), (0.50, 0.92, 1.0, 1.0)), em.inputs["Color"])
    MV.mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_god_ray_shafts(col: Any) -> list[Any]:
    """Build 8 wide feathered sunlit god-ray shafts pushed deep to `Y = 32..68 m` (0% curtain stripes)."""
    ray_mat = _build_god_ray_material()
    specs = (
        ("GodRay_Near_01", -34.0, 32.0, 24.0, 46.0, 14.0, -5.0, 1.6), ("GodRay_Near_02", 2.0, 35.0, 28.0, 48.0, 13.5, 4.0, -1.2),
        ("GodRay_Near_03", 38.0, 34.0, 30.0, 50.0, 15.0, -3.0, 1.5), ("GodRay_Near_04", 74.0, 38.0, 28.0, 50.0, 14.5, 5.0, -1.3),
        ("GodRay_Far_01", -52.0, 56.0, 36.0, 58.0, 15.0, 6.0, 2.0), ("GodRay_Far_02", -4.0, 62.0, 40.0, 60.0, 14.0, -5.0, -1.8),
        ("GodRay_Far_03", 44.0, 64.0, 42.0, 62.0, 15.5, 4.0, 1.9), ("GodRay_Far_04", 92.0, 68.0, 38.0, 60.0, 14.5, -6.0, -1.6),
    )
    shafts: list[Any] = []
    for name, x, y, w, h, tilt_deg, yaw_deg, dx in specs:
        bm = bmesh.new()
        face = bm.faces.new((bm.verts.new((-0.5 * w, 0.0, -h)), bm.verts.new((0.5 * w, 0.0, -h)), bm.verts.new((0.36 * w, 0.0, 0.0)), bm.verts.new((-0.36 * w, 0.0, 0.0))))
        uv_l = bm.loops.layers.uv.new("UVMap")
        for loop, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): loop[uv_l].uv = uv
        me = bpy.data.meshes.new(f"{name}_Mesh")
        me.materials.append(ray_mat); bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new(name, me)
        obj.location, obj.rotation_euler = (x, y, -0.25), Euler((0.0, math.radians(tilt_deg), math.radians(yaw_deg)), "XYZ")
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
        col.objects.link(obj)
        obj.keyframe_insert("location", frame=1); obj.location = (x + dx, y, -0.25); obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
        shafts.append(obj)
    return shafts


def _aim(obj: Any, loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> None:
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")


def _area(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], sx: float, spread: float = 105.0, glossy: bool = False) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(sx)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread)
    obj = bpy.data.objects.new(name, ld)
    _aim(obj, loc, tgt)
    obj.visible_camera = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = False
    col.objects.link(obj)
    return obj


def _spot(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], deg: float = 46.0) -> Any:
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.energy, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = float(energy), color, math.radians(deg), 0.58, 1.6
    obj = bpy.data.objects.new(name, ld)
    _aim(obj, loc, tgt)
    obj.visible_camera = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = False
    col.objects.link(obj)
    return obj


def _point(col: Any, name: str, loc: tuple[float, float, float], energy: float, color: tuple[float, float, float], radius: float) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.visible_camera = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = False
    col.objects.link(obj)
    return obj


def _build_ocean_lighting(col: Any) -> dict[str, Any]:
    """Mode C->D lighting: ONLY 4K HDRI + crisp 0.9deg SUN drive glossy glints; strong underwater key/fill/rim carve hull."""
    sun_d = bpy.data.lights.new("Light_Ocean_Sun", type="SUN")
    sun_d.energy, sun_d.angle, sun_d.color = 7.2, math.radians(0.88), (1.0, 0.96, 0.88)
    sun_o = bpy.data.objects.new("Light_Ocean_Sun", sun_d)
    sun_o.rotation_euler = Vector((-0.34, 0.44, -0.83)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    sun_o.visible_glossy = True
    sun_o.visible_transmission = True
    col.objects.link(sun_o)
    for f, e, col3 in ((1, 7.2, (1.0, 0.96, 0.88)), (760, 7.0, (1.0, 0.96, 0.88)), (960, 5.6, (0.78, 0.96, 1.0)), (1450, 4.4, (0.68, 0.94, 1.0)), (_CUT_PRE, 4.4, (0.68, 0.94, 1.0)), (_CUT_PRE + 1, 7.6, (1.0, 0.95, 0.86)), (C.TOTAL_FRAMES, 7.6, (1.0, 0.95, 0.86))):
        sun_d.energy, sun_d.color = e, col3
        sun_d.keyframe_insert("energy", frame=f); sun_d.keyframe_insert("color", frame=f)
    SA.set_fcurve_interp(sun_d, "CONSTANT", frames=(_CUT_PRE,))

    sub_key = _area(col, "Light_Sub_Key", (4.0, -14.0, 26.0), (0.0, 0.0, -1.6), 28000.0, (0.88, 0.96, 1.0), 36.0, 96.0, glossy=False)
    sub_fill = _area(col, "Light_Sub_Fill", (2.0, -48.0, 6.0), (0.0, 0.0, -1.6), 14000.0, (0.42, 0.78, 0.94), 56.0, 120.0, glossy=False)
    sub_rim = _area(col, "Light_Sub_Rim", (0.0, 38.0, 12.0), (0.0, 0.0, -1.6), 28000.0, (0.52, 0.88, 1.0), 44.0, 100.0, glossy=False)
    spec_rim = _spot(col, "Light_Sub_SpecRim", (24.0, 22.0, 18.0), (14.0, 0.0, -1.6), 48000.0, (0.68, 0.94, 1.0), 46.0)
    work_a = _point(col, "Light_MBT_Work_A", (-6.0, -3.6, 0.2), 0.0, (1.0, 0.76, 0.42), 0.65)
    work_b = _point(col, "Light_MBT_Work_B", (8.0, -3.6, 0.2), 0.0, (1.0, 0.76, 0.42), 0.65)
    blow_l = _point(col, "Light_HPAir_Blow", (26.0, -3.8, -30.0), 0.0, (0.52, 0.95, 1.0), 1.6)

    kfs = sorted(set(range(1, C.TOTAL_FRAMES + 1, 14)) | set(C.EV.values()) | {1, _CUT_PRE, _CUT_PRE + 1, C.TOTAL_FRAMES})
    for f in kfs:
        ff = float(f)
        pose = C.sub_pose(ff)
        sx, _, sz = pose["loc"]
        cp, sp = math.cos(pose["pitch_rad"]), math.sin(pose["pitch_rad"])
        subsea = C.smoothstep(760.0, 1360.0, ff) if f <= _CUT_PRE else 0.0
        b3_w = C.smoothstep(1060.0, 1200.0, ff) * (1.0 - C.smoothstep(1460.0, 1545.0, ff))
        bow_dx = 22.0 * b3_w
        _aim(sub_key, (sx + 8.0 + bow_dx, -16.0, sz + 26.0), (sx + 2.0 + bow_dx, 0.0, sz))
        _aim(sub_fill, (sx + 6.0 + bow_dx, -44.0, sz + 4.0 - 8.0 * subsea - 6.0 * b3_w), (sx + bow_dx, 0.0, sz - 1.5 * b3_w))
        _aim(sub_rim, (sx - 4.0 + bow_dx, 36.0, sz + 16.0), (sx + bow_dx, 0.0, sz))
        _aim(spec_rim, (sx + 18.0 + bow_dx, 18.0, sz + 24.0), (sx + 10.0 + bow_dx, -2.0, sz + 1.0))
        sub_key.data.energy, sub_key.data.color = C.lerp(28000.0, 92000.0, subsea) * (1.0 + 0.65 * b3_w), (C.lerp(0.90, 0.48, subsea), C.lerp(0.96, 0.90, subsea), 1.0)
        sub_fill.data.energy, sub_fill.data.color = C.lerp(14000.0, 68000.0, subsea) * (1.0 + 0.78 * b3_w), (C.lerp(0.48, 0.36, subsea), C.lerp(0.76, 0.84, subsea), C.lerp(0.92, 1.0, subsea))
        sub_rim.data.energy = C.lerp(28000.0, 94000.0, subsea) * (1.0 + 0.60 * b3_w)
        spec_rim.data.energy, spec_rim.data.color = C.lerp(26000.0, 132000.0, subsea) * (1.0 + 0.65 * b3_w), (0.68, 0.95, 1.0)
        for obj in (sub_key, sub_fill, sub_rim, spec_rim):
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
            obj.data.keyframe_insert("energy", frame=f); obj.data.keyframe_insert("color", frame=f)
        work_e = (5800.0 + 4200.0 * subsea) * C.cutaway_open(ff)
        for w_obj, lx in ((work_a, -6.0), (work_b, 8.0)):
            w_obj.location, w_obj.data.energy = Vector((sx + lx * cp - 1.6 * sp, -3.7, sz + lx * sp + 1.6 * cp)), work_e
            w_obj.keyframe_insert("location", frame=f); w_obj.data.keyframe_insert("energy", frame=f)
        blow_l.location, blow_l.data.energy = Vector((sx + 2.0 * cp, -4.0, sz - 2.2 * cp)), 12500.0 * C.air_blow_intensity(ff)
        blow_l.keyframe_insert("location", frame=f); blow_l.data.keyframe_insert("energy", frame=f)

    SA.set_fcurve_interp((sub_key, sub_fill, sub_rim, spec_rim, sub_key.data, sub_fill.data, sub_rim.data, spec_rim.data), "CONSTANT", frames=(_CUT_PRE,))
    return {"sun": sun_o, "sub_key": sub_key, "sub_fill": sub_fill, "sub_rim": sub_rim, "spec_rim": spec_rim, "work_a": work_a, "work_b": work_b, "hp_air_blow": blow_l}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C->D continuous ocean world, wave surface, abyssal seabed, god-rays & lighting."""
    _ = local_roots
    world, depth_node = _setup_ocean_world()
    return {"world": world, "depth_node": depth_node, "ocean_surface": _build_ocean_surface(col, mats.get("ocean_surface") if mats else None), "seabed": _build_seabed(col, mats.get("seabed_abyss") if mats else None), "god_rays": _build_god_ray_shafts(col), "lights": _build_ocean_lighting(col)}


build_environment_and_lighting = build_environment
