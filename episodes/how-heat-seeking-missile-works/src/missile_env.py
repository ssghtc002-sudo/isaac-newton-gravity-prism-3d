"""missile_env.py — Episode #06 Mode C High-Altitude 4K EXR Sky & Crisp Cool-Navy LWIR Vision Env (<= 240 lines).

Blender 5.3.0 Cycles safe: real 4K `kloofendal_48d_partly_cloudy_puresky` `.exr` HDRI (`strength=1.25`) tilted
so photographic clouds fill the lower horizon naturally (ZERO faceted icosphere/origami cloud meshes!),
subtle distant bokeh contrail ribbon for B1 aerial depth, crisp cool-navy/slate LWIR atmospheric sky gradient
during `EV["ir_vision_enter"]..1428` (`CONSTANT` cuts), and tracking cinema fill/rim/catchlight rig.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

RGBA = tuple[float, float, float, float]


def _ir_window() -> tuple[int, int]:
    """Exact IR vision frame window synced to `EV['ir_vision_enter']` and pre-cutaway hard cut (`1428`)."""
    f_start = int(C.EV["ir_vision_enter"])
    f_end = min(int(C.BEATS["B3_DECOY_FLARE_REJECT"][1]), int(C.EV["nose_cutaway_close"]))
    return f_start, f_end


def _load_sky_exr() -> Any | None:
    """Load 4K `kloofendal_48d_partly_cloudy_puresky` `.exr` (fallback `kloppenheim_06_puresky`)."""
    for aid, res in (("kloofendal_48d_partly_cloudy_puresky", "4k"), ("kloppenheim_06_puresky", "4k"),
                     ("kloppenheim_06_puresky", "2k")):
        try:
            fp = cc0.fetch_polyhaven_hdri(aid, res=res, fmt="exr")
            return bpy.data.images.load(str(fp), check_existing=True)
        except Exception:  # noqa: BLE001
            continue
    return None


def _wire_sky_branch(
    nt: Any, exr_img: Any, strength: float, rot_deg: tuple[float, float, float], fallback: RGBA,
    sat: float = 1.12, val: float = 1.0, tint: RGBA | None = None, tint_fac: float = 0.0,
) -> Any:
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(strength)
    if exr_img is None:
        bg.inputs["Color"].default_value = fallback
        return bg
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    mp.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot_deg)
    env.image = exr_img
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    col_out = env.outputs["Color"]
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = 0.50
    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = float(sat), float(val)
    nt.links.new(col_out, hsv.inputs["Color"])
    col_out = hsv.outputs["Color"]
    if tint is not None and tint_fac > 0.0:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value, mx.inputs[7].default_value = float(tint_fac), tint
        nt.links.new(col_out, mx.inputs[6])
        col_out = mx.outputs[2]
    nt.links.new(col_out, bg.inputs["Color"])
    return bg


def _wire_ir_dark_sky(nt: Any) -> Any:
    """Crisp cool-navy/slate LWIR atmospheric sky gradient (horizon -> zenith, Strength=1.1, zero black void)."""
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.26, 0.42
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.00, (0.025, 0.055, 0.135, 1.0)
    e_m = cr.elements.new(0.46)
    e_m.color = (0.015, 0.034, 0.088, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 1.00, (0.008, 0.018, 0.052, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.10
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    bg_ibl.inputs["Color"].default_value = (0.028, 0.058, 0.140, 1.0)
    bg_ibl.inputs["Strength"].default_value = 0.34

    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mx.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mx.inputs[2])
    return mx.outputs["Shader"]


def _build_world() -> tuple[Any, Any]:
    """Mode C 4K EXR stratosphere sky tilted for photographic horizon clouds + toggleable LWIR navy sky."""
    world = bpy.data.worlds.get("World_Missile_Stratosphere") or bpy.data.worlds.new("World_Missile_Stratosphere")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    exr_img = _load_sky_exr()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")

    # Mode C High-Altitude Sunlit Sky: real 4K EXR IBL + tilted photographic clouds filling lower-to-upper horizon
    bg_ibl = _wire_sky_branch(nt, exr_img, 1.22, (0.0, 0.0, -42.0), (0.14, 0.34, 0.72, 1.0), sat=1.08, val=0.98)
    bg_cam = _wire_sky_branch(nt, exr_img, 1.25, (7.0, -11.0, -40.0), (0.08, 0.26, 0.68, 1.0), sat=1.18, val=0.92,
                              tint=(0.78, 0.89, 1.0, 1.0), tint_fac=0.20)
    mx_day = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx_day.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mx_day.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mx_day.inputs[2])

    ir_shader = _wire_ir_dark_sky(nt)
    ir_mix = nt.nodes.new("ShaderNodeValue")
    ir_mix.name, ir_mix.label, ir_mix.outputs[0].default_value = "IRVisionMix", "IRVisionMix", 0.0
    f0, f1 = _ir_window()
    for f, v in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ir_mix.outputs[0].default_value = float(v)
        ir_mix.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="CONSTANT")

    mx_mode = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ir_mix.outputs[0], mx_mode.inputs["Fac"])
    nt.links.new(mx_day.outputs["Shader"], mx_mode.inputs[1])
    nt.links.new(ir_shader, mx_mode.inputs[2])
    nt.links.new(mx_mode.outputs["Shader"], out.inputs["Surface"])
    return world, ir_mix


def _build_b1_bokeh_contrail(col: Any, mats: dict[str, Any]) -> Any:
    """Subtle distant high-altitude contrail ribbon in upper bokeh sky during Beat 1 macro hook."""
    bm = bmesh.new()
    segs, rings = 16, 18
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        u = ri / float(rings - 1)
        x = -26.0 + 34.0 * u
        y = 32.0 + 4.5 * math.sin(u * 1.4)
        z = 7.5 + 3.2 * u - 1.2 * (u * u)
        rad = 0.09 + 0.34 * u
        r_verts.append([
            bm.verts.new((x, y + rad * math.cos(2.0 * math.pi * s / segs), z + rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Env_BokehContrail_Mesh")
    if isinstance(mats, dict) and mats.get("flare_smoke") is not None:
        me.materials.append(mats["flare_smoke"])
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new("Env_Distant_BokehContrail", me)
    obj.visible_shadow = False
    col.objects.link(obj)
    SA.keyframe_visibility(obj, [(1, 220)], total_frames=C.TOTAL_FRAMES)
    return obj


def _make_area_light(
    col: Any, name: str, energy: float, color: tuple[float, float, float], size: float,
    spread_deg: float = 96.0, diffuse_fac: float = 1.0, spec_fac: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    for attr, val in (("spread", math.radians(spread_deg)), ("diffuse_factor", float(diffuse_fac)),
                      ("specular_factor", float(spec_fac))):
        if hasattr(ld, attr):
            setattr(ld, attr, val)
    obj = bpy.data.objects.new(name, ld)
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _animate_tracking_rig(
    obj: Any, offset_day: tuple[float, float, float], energy_day: float, energy_ir: float,
) -> None:
    """Track missile (B1/B4) & drone (B2/B3/blast) cleanly with CONSTANT cuts across IR beat."""
    f0, f1 = _ir_window()
    cuts = (f0 - 1, f0, f1, f1 + 1)
    frames = sorted({*range(1, C.TOTAL_FRAMES + 1, 20), *cuts, 1860, 1922, C.TOTAL_FRAMES})
    ox, oy, oz = offset_day
    for f in frames:
        in_ir = f0 <= f <= f1
        use_drone = in_ir or f >= 1880
        anc = Vector(C.drone_pose(float(f))["loc"] if use_drone else C.missile_pose(float(f))["loc"])
        sc = 4.2 if use_drone else 1.0
        pos = anc + Vector((ox * sc, oy * sc, oz * sc))
        obj.location = pos
        d = anc - pos
        obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
        obj.data.energy = float(energy_ir if in_ir else energy_day)
        obj.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((obj, obj.data), interp="CONSTANT", frames=(f0 - 1, f1))


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build Mode C 4K EXR stratosphere sky (zero origami cloud meshes!), Sun & cool-navy LWIR sky."""
    del local_roots
    world, ir_mix = _build_world()
    contrail = _build_b1_bokeh_contrail(col, mats)

    # Crisp high-altitude stratosphere Sun (`0.75°` angular diameter)
    sun_d = bpy.data.lights.new("Light_Stratosphere_Sun", type="SUN")
    sun_d.color, sun_d.angle, sun_d.energy = (1.0, 0.96, 0.88), math.radians(0.75), 4.8
    sun_obj = bpy.data.objects.new("Light_Stratosphere_Sun", sun_d)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in (34.0, -28.0, -32.0))
    col.objects.link(sun_obj)
    f0, f1 = _ir_window()
    for f, pwr in ((1, 4.8), (f0 - 1, 4.8), (f0, 0.25), (f1, 0.25), (f1 + 1, 4.8), (C.TOTAL_FRAMES, 4.8)):
        sun_d.energy = float(pwr)
        sun_d.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(sun_d, interp="CONSTANT")

    lights: dict[str, Any] = {
        "sun": sun_obj,
        "sky_rim": _make_area_light(col, "Light_Stratosphere_SkyRim", 68.0, (0.58, 0.82, 1.0), 1.8, 92.0, 0.92, 1.10),
        "cutaway_fill": _make_area_light(col, "Light_Cutaway_ChamberFill", 26.0, (0.94, 0.97, 1.0), 0.72, 72.0, 0.95, 1.15),
        "cloud_bounce": _make_area_light(col, "Light_Stratosphere_UnderBounce", 36.0, (0.86, 0.92, 1.0), 2.4, 118.0, 1.0, 0.28),
    }
    _animate_tracking_rig(lights["sky_rim"], (0.65, 1.55, 1.45), energy_day=68.0, energy_ir=10.0)
    _animate_tracking_rig(lights["cutaway_fill"], (1.45, -1.25, 0.42), energy_day=26.0, energy_ir=3.0)
    _animate_tracking_rig(lights["cloud_bounce"], (0.40, -0.60, -1.85), energy_day=36.0, energy_ir=5.0)

    print(f"[Env] Mode C 4K EXR Stratosphere Sky (0 mesh cloud lumps) + Cool-Navy LWIR ({f0}..{f1}) + {len(lights)} lights", flush=True)
    return {"world": world, "ir_world_mix": ir_mix, "clouds": [], "contrail": contrail, "lights": lights}


build_environment_and_lighting = build_environment
