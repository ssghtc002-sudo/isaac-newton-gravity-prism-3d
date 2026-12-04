"""
studio_compositor.py — 16-Bit PNG + Scene-Referred Linear `AgX` Optical Compositor & Cinema Bokeh (Blender 5.3.0)

Replaces lossy 8-bit JPEG worker outputs and clipped post-FFmpeg 2D blurs with a true cinema-camera optical
pipeline inside Blender 5.3.0 (`scene.compositing_node_group`):
  1. `configure_16bit_agx_render(...)`: Sets 16-bit PNG (`color_depth='16'`), Cycles `OPTIX`/`CUDA` + GPU `OIDN`,
     real motion blur, `transparent_max_bounces >= 18`, and `AgX - Punchy` view transform.
  2. `setup_agx_compositor(...)`: Builds a Blender 5.3.0 `CompositorNodeTree` (`compositor_device = 'CPU'` for
     100% headless Docker/Modal container stability) applying linear-light `Lift/Gamma/Gain`, smooth `Fog Glow`
     optical halation BEFORE AgX tone-mapping, sclera-safe chromatic dispersion (`<= 0.002` or `0.0`), and subtle
     elliptical optical vignette.
  3. `configure_cinema_dof(...)`: Enables 6-blade slightly anamorphic (`ratio=1.05`) polygonal bokeh on cameras.
"""
from __future__ import annotations

import os
from typing import Any


def configure_16bit_agx_render(
    samples: int = 16,
    scale_pct: int = 200,
    fps: int = 60,
    total_frames: int = 1800,
    shutter: float = 0.42,
    use_16bit_png: bool = True,
    look: str = "AgX - Punchy",
    exposure: float = 0.0,
) -> Any:
    """Configure Blender 5.3.0 Cycles OPTIX + GPU OIDN + 16-bit PNG + AgX linear cinema output."""
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = int(scale_pct)
    scene.render.fps = int(fps)
    scene.frame_start = 1
    scene.frame_end = int(total_frames)

    img = scene.render.image_settings
    if use_16bit_png:
        img.file_format = "PNG"
        img.color_mode = "RGB"
        img.color_depth = "16"
        img.compression = 15
    else:
        img.file_format = "PNG"
        img.color_mode = "RGB"
        img.color_depth = "8"
        img.compression = 15

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(shutter)

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = look
    except Exception:  # noqa: BLE001
        scene.view_settings.look = "None"
    scene.view_settings.exposure = float(exposure)

    cycles = scene.cycles
    cycles.samples = int(samples)
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.022
    cycles.use_denoising = True
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 4
    cycles.transmission_bounces = 10
    cycles.transparent_max_bounces = max(18, int(getattr(cycles, "transparent_max_bounces", 18)))
    cycles.caustics_reflective = False
    cycles.caustics_refractive = False
    cycles.sample_clamp_direct = 14.0
    cycles.sample_clamp_indirect = 7.0

    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ready = False
    if prefs is not None:
        cprefs = prefs.preferences
        forced = os.environ.get("STUDIO_FORCE_BACKEND", "").upper()
        order = ("CUDA", "OPTIX") if forced == "CUDA" else ("OPTIX", "CUDA")
        for dev_type in order:
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == dev_type]
                if gpus:
                    for d in cprefs.devices:
                        d.use = d.type == dev_type
                    cycles.device = "GPU"
                    gpu_ready = True
                    break
            except Exception:  # noqa: BLE001
                continue
    if gpu_ready and hasattr(cycles, "denoising_use_gpu"):
        try:
            cycles.denoising_use_gpu = True
        except Exception:  # noqa: BLE001
            pass
    elif not gpu_ready:
        cycles.device = "CPU"

    return scene


def setup_agx_compositor(
    mode: str = "cinema",
    glare_threshold: float = 1.15,
    glare_size: float = 0.55,
    glare_strength: float = 0.35,
    dispersion: float = 0.0,
    vignette_factor: float = 0.18,
    shadow_lift_rgba: tuple[float, float, float, float] = (0.985, 0.992, 1.012, 1.0),
    highlight_gain_rgba: tuple[float, float, float, float] = (1.025, 1.010, 0.988, 1.0),
) -> Any:
    """
    Build a Blender 5.3.0 native `CompositorNodeTree` (`scene.compositing_node_group`) operating in
    32-bit scene-referred linear light BEFORE AgX tone-mapping:
      - `mode='clinical'`: neutral clean whites, gentle specular glare, zero vignette/CA (protects `p05 >= 0.28`).
      - `mode='cinema'`: subtle cool-shadow / warm-highlight lift-gain, ARRI-style Fog Glow halation, soft vignette.
      - `mode='action'`: punchier glare + optional clamped dispersion (`<= 0.006` for wide vehicle/ballistic shots).
    """
    import bpy

    scene = bpy.context.scene
    scene.render.use_compositing = True
    # Headless Modal containers default to CPU compositor for stability; opt in to GPU via env var
    if hasattr(scene.render, "compositor_device"):
        if os.environ.get("BLENDER_GPU_COMPOSITOR", "0") == "1":
            try:
                scene.render.compositor_device = "GPU"
            except Exception:  # noqa: BLE001
                scene.render.compositor_device = "CPU"
        else:
            scene.render.compositor_device = "CPU"

    if mode == "clinical":
        shadow_lift_rgba = (1.0, 1.0, 1.0, 1.0)
        highlight_gain_rgba = (1.0, 1.0, 1.0, 1.0)
        vignette_factor = 0.0
        dispersion = 0.0
        glare_threshold = max(1.6, glare_threshold)
    elif mode == "cinema":
        # V16 rule: clamp dispersion <= 0.002 on portrait/character cinema to prevent yellow-green sclera fringing
        dispersion = min(0.002, max(0.0, dispersion))
    elif mode == "action":
        dispersion = min(0.006, max(0.0, dispersion))

    old_tree = getattr(scene, "compositing_node_group", None)
    if old_tree is not None:
        bpy.data.node_groups.remove(old_tree)

    tree = bpy.data.node_groups.new("StudioAgXCompositor", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    nodes = tree.nodes
    links = tree.links

    rl = nodes.new("CompositorNodeRLayers")
    rl.location = (0, 0)
    cur_sock = rl.outputs["Image"]

    # 1. Scene-referred linear Lift/Gamma/Gain
    cb = nodes.new("CompositorNodeColorBalance")
    cb.location = (240, 0)
    if "Type" in cb.inputs:
        cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    if "Color Lift" in cb.inputs:
        cb.inputs["Color Lift"].default_value = shadow_lift_rgba
    if "Color Gain" in cb.inputs:
        cb.inputs["Color Gain"].default_value = highlight_gain_rgba
    links.new(cur_sock, cb.inputs["Image"])
    cur_sock = cb.outputs["Image"]

    # 2. Scene-referred optical Fog Glow halation (smooth highlight roll-off before AgX!)
    glare = nodes.new("CompositorNodeGlare")
    glare.location = (480, 0)
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Fog Glow"
    if "Quality" in glare.inputs:
        glare.inputs["Quality"].default_value = "High"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = float(glare_threshold)
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = float(glare_size)
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = float(glare_strength)
    links.new(cur_sock, glare.inputs["Image"])
    cur_sock = glare.outputs["Image"]

    # 3. Optional strictly-clamped optical lens dispersion
    if dispersion > 0.0:
        lens = nodes.new("CompositorNodeLensdist")
        lens.location = (700, 0)
        if "Dispersion" in lens.inputs:
            lens.inputs["Dispersion"].default_value = float(dispersion)
        if "Jitter" in lens.inputs:
            lens.inputs["Jitter"].default_value = False
        if "Fit" in lens.inputs:
            lens.inputs["Fit"].default_value = True
        links.new(cur_sock, lens.inputs["Image"])
        cur_sock = lens.outputs["Image"]

    # 4. Subtle cinema optical vignette (disabled automatically in 'clinical' mode)
    if vignette_factor > 1e-3:
        ell = nodes.new("CompositorNodeEllipseMask")
        ell.location = (480, -320)
        if "Size" in ell.inputs:
            ell.inputs["Size"].default_value = (0.90, 0.90)
        blur = nodes.new("CompositorNodeBlur")
        blur.location = (680, -320)
        if "Type" in blur.inputs:
            blur.inputs["Type"].default_value = "Gaussian"
        if "Size" in blur.inputs:
            blur.inputs["Size"].default_value = (220.0, 220.0)
        links.new(ell.outputs["Mask"], blur.inputs["Image"])

        mix_vig = nodes.new("ShaderNodeMix")
        mix_vig.location = (920, 0)
        mix_vig.data_type = "RGBA"
        mix_vig.blend_type = "MULTIPLY"
        mix_vig.inputs[0].default_value = float(vignette_factor)
        links.new(cur_sock, mix_vig.inputs[6])
        links.new(blur.outputs["Image"], mix_vig.inputs[7])
        cur_sock = mix_vig.outputs[2]

    out = nodes.new("NodeGroupOutput")
    out.location = (1160, 0)
    links.new(cur_sock, out.inputs["Image"])
    return tree


def configure_cinema_dof(
    cam_data: Any,
    focus_distance: float = 1.5,
    fstop: float = 2.0,
    blades: int = 6,
    ratio: float = 1.05,
    rotation_rad: float = 0.26,
) -> None:
    """Configure real 6-blade ARRI/Cooke polygonal cinema bokeh on a Blender Camera datablock."""
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = float(focus_distance)
    cam_data.dof.aperture_fstop = float(fstop)
    cam_data.dof.aperture_blades = int(blades)
    cam_data.dof.aperture_ratio = float(ratio)
    cam_data.dof.aperture_rotation = float(rotation_rad)


def apply_native_4k_cycles_turbo(scene: Any, scale_pct: int) -> None:
    """Apply persistent BVH, Light Tree, fast local NVMe PNG I/O, and Native 4K GPU OIDN Cycles tuning."""
    scene.render.use_persistent_data = True
    cycles = scene.cycles
    if hasattr(cycles, "use_light_tree"):
        cycles.use_light_tree = True

    fast_png = os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1"
    scene.render.image_settings.compression = 0 if fast_png else 1

    if int(scale_pct) >= 200:
        cycles.adaptive_threshold = 0.032
        cycles.max_bounces = 6
        cycles.diffuse_bounces = 3
        cycles.glossy_bounces = 3
        cycles.transmission_bounces = 6
        cycles.volume_bounces = 0
        cycles.transparent_max_bounces = max(16, int(getattr(cycles, "transparent_max_bounces", 16)))

