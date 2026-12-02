"""
vest_env.py — Bright Sky-Blue @zackdfilms Studio Environment & Soft Daylight Lighting

Matches the exact visual look of the 4 reference @zackdfilms screenshots:
  - Camera sees a silky-smooth bright sky-blue studio cyclorama gradient (#4E97E8 -> #A2D5FF)
  - Reflections & diffuse IBL come from a real 32-bit Poly Haven studio .exr HDRI (`studio_small_09`)
    so the silver Glock slide, spinning copper 9mm bullet, and human eyes get crisp studio highlights!
  - Bright, airy 3-point softbox lighting on both Stage 1 (Character + Glock) & Stage 2 (6-Layer Macro)
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import vest_contract as C  # noqa: E402


def _aim_object_at(obj: bpy.types.Object, target: tuple[float, float, float]) -> None:
    direction = Vector(target) - obj.location
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")


def _add_area_light(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size: float,
    size_y: float | None = None,
    shape: str = "RECTANGLE",
    spread_deg: float = 115.0,
    diffuse_factor: float = 1.0,
    specular_factor: float = 1.0,
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = shape
    ldata.size = size
    if shape == "RECTANGLE" and size_y is not None:
        ldata.size_y = size_y
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    if hasattr(ldata, "diffuse_factor"):
        ldata.diffuse_factor = diffuse_factor
    if hasattr(ldata, "specular_factor"):
        ldata.specular_factor = specular_factor
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    col.objects.link(lobj)
    lobj.location = Vector(loc)
    _aim_object_at(lobj, target)
    return lobj


def setup_sky_blue_studio_world() -> bpy.types.World:
    """
    Build the iconic bright sky-blue @zackdfilms studio world:
      - Camera rays -> clean smooth vertical sky-blue gradient (rich blue top -> airy pale blue horizon)
      - Lighting/Reflection rays -> Poly Haven 32-bit studio .exr HDRI + soft sky tint
    """
    world = bpy.data.worlds.get("SkyBlue_Studio_World") or bpy.data.worlds.new("SkyBlue_Studio_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (900, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (360, 320)

    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    mix_cam.location = (660, 0)

    # ── Branch 1 (Camera Rays): Smooth Vertical Sky-Blue Studio Gradient ──
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 260)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-460, 260)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # World Generated outputs ray direction Z in [-1, +1]; 9:16 portrait spans ~[-0.28, +0.38]
    mr_sky = nt.nodes.new("ShaderNodeMapRange")
    mr_sky.location = (-340, 260)
    mr_sky.clamp = True
    mr_sky.inputs["From Min"].default_value = -0.26
    mr_sky.inputs["From Max"].default_value = 0.36
    mr_sky.inputs["To Min"].default_value = 0.0
    mr_sky.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr_sky.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-120, 260)
    ramp.color_ramp.interpolation = "EASE"
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.34, 0.68, 0.98, 1.0)    # Airy bright lower sky blue (Screenshot 1-2 bottom)
    elems[1].position = 1.0
    elems[1].color = (0.045, 0.25, 0.72, 1.0)   # Crisp rich cerulean upper sky (Screenshot 1-2 top)
    e_mid = ramp.color_ramp.elements.new(0.48)
    e_mid.color = (0.14, 0.46, 0.92, 1.0)       # Iconic @zackdfilms mid-frame sky blue
    nt.links.new(mr_sky.outputs["Result"], ramp.inputs["Fac"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (220, 220)
    bg_cam.inputs["Strength"].default_value = 0.95
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    # ── Branch 2 (Lighting & Specular Reflections): Real Poly Haven 32-bit .exr Studio HDRI ──
    hdri_path = None
    for hid in (C.ASSET_IDS["hdri_studio"], C.ASSET_IDS["hdri_fallback"]):
        try:
            hdri_path = cc0.fetch_polyhaven_hdri(hid, res="2k")
            if hdri_path and Path(hdri_path).is_file():
                break
        except Exception as exc:  # noqa: BLE001
            print(f"[Env Notice] HDRI {hid} fetch skipped: {exc}")

    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    bg_ibl.location = (220, -140)
    if hdri_path and Path(hdri_path).is_file():
        tc_env = nt.nodes.new("ShaderNodeTexCoord")
        tc_env.location = (-680, -160)
        mp_env = nt.nodes.new("ShaderNodeMapping")
        mp_env.location = (-460, -160)
        mp_env.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(35.0))
        nt.links.new(tc_env.outputs["Generated"], mp_env.inputs["Vector"])

        env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
        env_tex.location = (-220, -160)
        env_tex.image = bpy.data.images.load(str(hdri_path), check_existing=True)
        nt.links.new(mp_env.outputs["Vector"], env_tex.inputs["Vector"])
        nt.links.new(env_tex.outputs["Color"], bg_ibl.inputs["Color"])
        bg_ibl.inputs["Strength"].default_value = 0.40
        print(f"[Env] Wired 32-bit .exr studio IBL: {Path(hdri_path).name}")
    else:
        bg_ibl.inputs["Color"].default_value = (0.55, 0.72, 0.95, 1.0)
        bg_ibl.inputs["Strength"].default_value = 0.40

    nt.links.new(lp.outputs["Is Camera Ray"], mix_cam.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_cam.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_cam.inputs[2])
    nt.links.new(mix_cam.outputs["Shader"], out.inputs["Surface"])
    return world


def build_studio_lighting() -> dict[str, Any]:
    """Build bright, clean, even daylight studio lighting for both Stage 1 and Stage 2."""
    setup_sky_blue_studio_world()

    col = bpy.data.collections.get("Studio_Lighting") or bpy.data.collections.new("Studio_Lighting")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    lights: dict[str, bpy.types.Object] = {}

    # ── Stage 1 Lights (Human + Foreground Hand + Glock + Spinning Bullet) ──
    # Soft warm-neutral front-left daylight Key (illuminates face, vest, silver Glock slide & copper bullet)
    lights["s1_key"] = _add_area_light(
        col,
        "S1_Key_Softbox",
        loc=(-1.35, -2.45, 2.55),
        target=(0.15, -0.08, 1.38),
        energy=125.0,
        color=(1.0, 0.98, 0.95),
        size=2.2,
        size_y=1.8,
        spread_deg=110.0,
    )
    # Bright airy sky-blue Fill from front-right (eliminates dark murky shadows!)
    lights["s1_fill"] = _add_area_light(
        col,
        "S1_Sky_Fill",
        loc=(1.95, -2.10, 1.90),
        target=(0.15, -0.08, 1.35),
        energy=55.0,
        color=(0.82, 0.92, 1.0),
        size=2.4,
        size_y=2.0,
        spread_deg=130.0,
    )
    # Crisp white top-back Rim (pops character silhouette, Glock top edge, and spinning bullet highlight)
    lights["s1_rim"] = _add_area_light(
        col,
        "S1_Back_Rim",
        loc=(0.55, 1.85, 2.60),
        target=(0.18, -0.08, 1.38),
        energy=85.0,
        color=(0.94, 0.97, 1.0),
        size=1.8,
        size_y=1.0,
        spread_deg=90.0,
    )
    # Subtle Eye Catchlight aimed right at Target Guy's eyes
    lights["s1_eye_catch"] = _add_area_light(
        col,
        "S1_Eye_Catchlight",
        loc=(0.12, -1.15, 1.78),
        target=C.TARGET_EYES_REST,
        energy=30.0,
        color=(1.0, 0.99, 0.98),
        size=0.40,
        shape="DISK",
        diffuse_factor=0.14,
        specular_factor=1.85,
    )

    # ── Stage 2 Lights (6-Layer Exploded Vest & Mushroomed Copper Bullet Macro) ──
    ox, oy, oz = C.STAGE2_ORIGIN
    # Main studio softbox from front-left-top (makes golden Kevlar weave & copper mushroom gleam!)
    lights["s2_key"] = _add_area_light(
        col,
        "S2_Macro_Key",
        loc=(ox - 0.55, oy - 0.78, oz + 0.58),
        target=(ox, oy, oz),
        energy=16.0,
        color=(1.0, 0.98, 0.94),
        size=0.65,
        size_y=0.55,
        spread_deg=95.0,
    )
    # Soft sky-blue Fill from front-right (reveals every layer gap & torn fiber depth cleanly)
    lights["s2_fill"] = _add_area_light(
        col,
        "S2_Macro_Fill",
        loc=(ox + 0.58, oy - 0.72, oz + 0.25),
        target=(ox, oy, oz),
        energy=8.5,
        color=(0.82, 0.92, 1.0),
        size=0.75,
        size_y=0.65,
        spread_deg=120.0,
    )
    # Crisp top-back Rim (makes golden Kevlar edges, frayed threads, and copper flange sparkle!)
    lights["s2_rim"] = _add_area_light(
        col,
        "S2_Macro_Rim",
        loc=(ox + 0.10, oy + 0.65, oz + 0.52),
        target=(ox, oy, oz),
        energy=14.0,
        color=(1.0, 0.96, 0.90),
        size=0.60,
        size_y=0.35,
        spread_deg=85.0,
    )
    # Warm lower bounce so underside of mushroomed copper & Kevlar net cone stays luminous
    lights["s2_under"] = _add_area_light(
        col,
        "S2_Macro_UnderFill",
        loc=(ox - 0.10, oy - 0.48, oz - 0.52),
        target=(ox, oy, oz),
        energy=4.5,
        color=(0.95, 0.93, 0.90),
        size=0.55,
        size_y=0.45,
        spread_deg=120.0,
    )

    return lights
