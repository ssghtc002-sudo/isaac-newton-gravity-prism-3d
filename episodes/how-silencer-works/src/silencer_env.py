"""silencer_env.py — V8 Vibrant Sunny Daylight Sky `.exr` HDRI & Warm Sunlit Hero Lighting (<= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import silencer_contract as C
import silencer_range_bg


def _build_sky_world() -> Any:
    """Real 4K 32-bit `derelict_airfield_02` .exr HDRI for BOTH metallic/glass IBL & sunlit cloudy range sky."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Silencer_SkyWorld")
    scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    exr_img = None
    try:
        exr_path = cc0.fetch_polyhaven_hdri(C.ASSET_IDS["hdri_sky"], res="4k", fmt="exr")
        exr_img = bpy.data.images.load(str(exr_path), check_existing=True)
    except Exception:  # noqa: BLE001
        try:
            exr_path = cc0.fetch_polyhaven_hdri("kloppenheim_06_puresky", res="2k", fmt="exr")
            exr_img = bpy.data.images.load(str(exr_path), check_existing=True)
        except Exception:  # noqa: BLE001
            exr_img = None

    # Branch 1 (non-camera rays): full dynamic-range 4K .exr IBL for crisp cobalt glass, gunmetal & brass reflections
    bg_hdri = nt.nodes.new("ShaderNodeBackground")
    bg_hdri.inputs["Strength"].default_value = 1.38
    if exr_img is not None:
        tc_h = nt.nodes.new("ShaderNodeTexCoord")
        mp_h = nt.nodes.new("ShaderNodeMapping")
        mp_h.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-118.0))
        env_h = nt.nodes.new("ShaderNodeTexEnvironment")
        env_h.image = exr_img
        nt.links.new(tc_h.outputs["Generated"], mp_h.inputs["Vector"])
        nt.links.new(mp_h.outputs["Vector"], env_h.inputs["Vector"])
        nt.links.new(env_h.outputs["Color"], bg_hdri.inputs["Color"])
    else:
        bg_hdri.inputs["Color"].default_value = (0.26, 0.50, 0.90, 1.0)

    # Branch 2 (camera rays): real 4K sunlit partly-cloudy airfield sky + treeline, vibrant sky blue & lush trees
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.04
    if exr_img is not None:
        tc_c = nt.nodes.new("ShaderNodeTexCoord")
        mp_c = nt.nodes.new("ShaderNodeMapping")
        # Aim vivid cerulean sky + puffy white clouds + lush dark treeline cleanly behind +Y
        mp_c.inputs["Rotation"].default_value = (math.radians(-7.5), 0.0, math.radians(-152.0))
        env_c = nt.nodes.new("ShaderNodeTexEnvironment")
        env_c.image = exr_img
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.50
        hsv.inputs["Saturation"].default_value = 1.24
        hsv.inputs["Value"].default_value = 0.94
        nt.links.new(tc_c.outputs["Generated"], mp_c.inputs["Vector"])
        nt.links.new(mp_c.outputs["Vector"], env_c.inputs["Vector"])
        nt.links.new(env_c.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bg_cam.inputs["Color"])
    else:
        bg_cam.inputs["Color"].default_value = (0.20, 0.42, 0.78, 1.0)

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_hdri.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _create_area_light(
    col: Any,
    name: str,
    loc: tuple[float, float, float],
    tgt: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size: float,
    spread_deg: float = 110.0,
    shape: str = "DISK",
    specular_factor: float = 0.50,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = float(energy)
    ld.color = color
    ld.shape = shape
    ld.size = float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = (
        d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if d.length > 1e-6
        else Euler((0.0, 0.0, 0.0), "XYZ")
    )
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _create_sun(
    col: Any,
    name: str,
    rot_deg: tuple[float, float, float],
    energy: float,
    angle_deg: float = 1.3,
    color: tuple[float, float, float] = (1.0, 0.93, 0.80),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy = float(energy)
    ld.color = color
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any]
) -> dict[str, Any]:
    """Assemble V8.2 4K airfield HDRI + 3D tactical range BG & warm sunlit hero lighting."""
    del mats
    world = _build_sky_world()
    lights: dict[str, Any] = {}

    # Warm golden-white directional Sun from rear-top-camera-side (-X, -Y, +Z -> toward-sun (-0.56, -0.56, +0.61))
    # Rakes across diamond grip checkering, cobalt slide serrations, dark gunmetal bevels & mirror-gold brass casing
    lights["sun"] = _create_sun(
        col, "Light_Daylight_Sun",
        rot_deg=(44.0, -32.0, -16.0), energy=6.2, angle_deg=1.3, color=(1.0, 0.93, 0.80),
    )

    # Wide elevated overhead-camera soft DISK fill (low specular -> zero bar reflection lines on smoked glass tube)
    lights["key"] = _create_area_light(
        col, "Light_Hero_Key",
        loc=(-0.42, -0.78, 0.92), tgt=(0.02, 0.0, -0.02),
        energy=15.0, color=(1.0, 0.97, 0.92), size=1.45,
        spread_deg=115.0, shape="DISK", specular_factor=0.45,
    )

    # Wide crisp sky-blue top-back DISK rim contrasting warm sunlit highlights on slide, frame & baffle bevels
    lights["rim"] = _create_area_light(
        col, "Light_Hero_Rim",
        loc=(0.08, 0.78, 0.88), tgt=(0.02, 0.0, 0.0),
        energy=24.0, color=(0.68, 0.85, 1.0), size=1.45,
        spread_deg=105.0, shape="DISK", specular_factor=0.55,
    )

    # Soft cool sky atmospheric bottom bounce lifting underside gunmetal & grip checkering without glass glare
    lights["fill"] = _create_area_light(
        col, "Light_Hero_BottomFill",
        loc=(-0.08, -0.58, -0.75), tgt=(-0.04, 0.0, -0.04),
        energy=10.5, color=(0.82, 0.91, 1.0), size=1.50,
        spread_deg=120.0, shape="DISK", specular_factor=0.35,
    )

    # Wide elevated suppressor-to-exit DISK pair lighting baffles, end-cap, quiet puff & exiting copper bullet
    lights["downrange"] = _create_area_light(
        col, "Light_Downrange_Key",
        loc=(0.30, -0.82, 0.90), tgt=(0.24, 0.0, 0.0),
        energy=22.0, color=(1.0, 0.96, 0.88), size=1.55,
        spread_deg=112.0, shape="DISK", specular_factor=0.48,
    )
    lights["downrange_rim"] = _create_area_light(
        col, "Light_Downrange_Rim",
        loc=(0.34, 0.78, 0.86), tgt=(0.24, 0.0, 0.0),
        energy=24.0, color=(0.68, 0.86, 1.0), size=1.50,
        spread_deg=105.0, shape="DISK", specular_factor=0.58,
    )

    bg_info = silencer_range_bg.build_tactical_range_bg(col, local_roots)
    print(f"[Env] Built V8.2 4K airfield HDRI + 3D tactical range BG + {len(lights)} warm sunlit lights", flush=True)
    return {"world": world, "lights": lights, "range_bg": bg_info}
