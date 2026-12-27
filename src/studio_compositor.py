"""studio_compositor.py — V5 16-Bit PNG + Scene-Referred Linear AgX 35mm Optical Compositor (Blender 5.3.0)."""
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
    """Configure Blender 5.3.0 Cycles OPTIX + GPU OIDN HIGH + PNG + AgX linear cinema output."""
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, int(scale_pct)
    scene.render.fps, scene.frame_start, scene.frame_end = int(fps), 1, int(total_frames)
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, float(shutter)

    img = scene.render.image_settings
    img.file_format, img.color_mode, img.color_depth, img.compression = "PNG", "RGB", ("16" if use_16bit_png else "8"), 15

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = look
    except Exception:  # noqa: BLE001
        scene.view_settings.look = "None"
    scene.view_settings.exposure = float(exposure)

    c = scene.cycles
    c.samples, c.use_animated_seed, c.use_adaptive_sampling = int(samples), True, True
    c.adaptive_threshold, c.adaptive_min_samples = 0.015, max(8, int(samples) // 4)
    if hasattr(c, "use_light_tree"):
        c.use_light_tree = True
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    if hasattr(c, "denoising_input_passes"):
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_quality"):
        c.denoising_quality = "HIGH"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 4, 5, 8
    c.transparent_max_bounces = max(28, int(getattr(c, "transparent_max_bounces", 28)))
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy, c.sample_clamp_direct, c.sample_clamp_indirect = 0.75, 12.0, 8.0
    if hasattr(c, "volume_biased"):
        c.volume_biased = True
    c.volume_step_rate, c.volume_max_steps, c.volume_bounces = 2.2, 64, 0
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", 1.30
    if hasattr(scene, "cycles_curves"):
        scene.cycles_curves.shape = "THICK"

    prefs = bpy.context.preferences.addons.get("cycles")
    gpu_ready = False
    if prefs is not None:
        cprefs = prefs.preferences
        forced = os.environ.get("STUDIO_FORCE_BACKEND", "").upper()
        for dev_type in (("CUDA", "OPTIX") if forced == "CUDA" else ("OPTIX", "CUDA")):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                if any(d.type == dev_type for d in cprefs.devices):
                    for d in cprefs.devices:
                        d.use = d.type == dev_type
                    c.device, gpu_ready = "GPU", True
                    break
            except Exception:  # noqa: BLE001
                continue
    if gpu_ready and hasattr(c, "denoising_use_gpu"):
        try:
            c.denoising_use_gpu = True
        except Exception:  # noqa: BLE001
            pass
    elif not gpu_ready:
        c.device = "CPU"
    return scene


def _set_cb_rgba(cb: Any, name: str, idx: int, rgba: tuple[float, float, float, float]) -> None:
    """Set Blender 5.3 CompositorNodeColorBalance RGBA input safely across socket naming versions."""
    if f"Color {name}" in cb.inputs:
        cb.inputs[f"Color {name}"].default_value = rgba
    elif len(cb.inputs) > idx and cb.inputs[idx].type == "RGBA":
        cb.inputs[idx].default_value = rgba
    else:
        for sock in cb.inputs:
            if sock.name == name and sock.type == "RGBA":
                sock.default_value = rgba
                return


def _set_glare(gl: Any, thr: float, sz: float, strength: float, smooth: float = 0.40, maximum: float = 8.0, tint: tuple[float, float, float, float] | None = None) -> None:
    """Configure Blender 5.3 CompositorNodeGlare Fog Glow inputs with clamping."""
    vals: list[tuple[str, Any]] = [
        ("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", float(thr)),
        ("Smoothness", float(smooth)), ("Clamp", True), ("Maximum", float(maximum)),
        ("Size", float(sz)), ("Strength", float(strength)),
    ]
    if tint is not None:
        vals.append(("Tint", tint))
    for k, v in vals:
        if k in gl.inputs:
            gl.inputs[k].default_value = v


def _add_frame_driver(sock: Any, loop_frames: int = 0) -> None:
    dr = sock.driver_add("default_value")
    dr.driver.expression = f"frame % {int(loop_frames)}" if int(loop_frames) > 0 else "frame"


def setup_agx_compositor(
    scene: Any = None,
    mode: str = "cinema",
    glare_threshold: float = 1.45,
    glare_size: float = 0.56,
    glare_strength: float = 0.24,
    dispersion: float = 0.0,
    vignette_factor: float = 0.18,
    shadow_lift_rgba: tuple[float, float, float, float] = (0.985, 0.992, 1.012, 1.0),
    highlight_gain_rgba: tuple[float, float, float, float] = (1.025, 1.010, 0.988, 1.0),
    look: str = "AgX - Punchy",
    halation: bool = True,
    halation_fac: float = 0.09,
    halation_threshold: float = 1.85,
    halation_size: float = 0.28,
    grain_fac: float = 0.012,
    glare_smoothness: float = 0.40,
    glare_maximum: float = 8.0,
    loop_frames: int = 0,
    lock_v5: bool = True,
) -> Any:
    """Build V5 35mm optical CompositorNodeTree (Blender 5.3 CPU): clamped Fog Glow, parallel Halation, scaled Vignette & 3D Grain."""
    import bpy

    if isinstance(scene, str):
        mode, scene = scene, bpy.context.scene
    elif scene is None:
        scene = bpy.context.scene

    scene.render.use_compositing = True
    if hasattr(scene.render, "compositor_device"):
        if os.environ.get("BLENDER_GPU_COMPOSITOR", "0") == "1":
            try:
                scene.render.compositor_device = "GPU"
            except Exception:  # noqa: BLE001
                scene.render.compositor_device = "CPU"
        else:
            scene.render.compositor_device = "CPU"

    scene.view_settings.view_transform = "AgX"
    if look:
        try:
            scene.view_settings.look = str(look)
        except Exception:  # noqa: BLE001
            scene.view_settings.look = "None"

    if mode == "clinical":
        shadow_lift_rgba = highlight_gain_rgba = (1.0, 1.0, 1.0, 1.0)
        vignette_factor, dispersion, halation = 0.0, 0.0, False
        glare_threshold, grain_fac = max(1.6, float(glare_threshold)), min(0.008, max(0.0, float(grain_fac)))
    elif mode == "cinema":
        dispersion = min(0.002, max(0.0, float(dispersion)))
    elif mode == "action":
        dispersion = min(0.006, max(0.0, float(dispersion)))

    if (old_tree := getattr(scene, "compositing_node_group", None)) is not None:
        bpy.data.node_groups.remove(old_tree)

    tree = bpy.data.node_groups.new("StudioAgXCompositor", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    nodes, links = tree.nodes, tree.links

    rl = nodes.new("CompositorNodeRLayers")
    rl.location = (0, 0)
    raw_sock = cur_sock = rl.outputs["Image"]

    # 1. Scene-referred linear Lift/Gamma/Gain
    cb = nodes.new("CompositorNodeColorBalance")
    cb.name, cb.location = "V5_ColorBalance", (220, 0)
    if "Type" in cb.inputs:
        cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    _set_cb_rgba(cb, "Lift", 4, shadow_lift_rgba)
    _set_cb_rgba(cb, "Gain", 8, highlight_gain_rgba)
    links.new(cur_sock, cb.inputs["Image"])
    cur_sock = cb.outputs["Image"]

    # 2. Glare #1: Clamped optical Fog Glow
    glare = nodes.new("CompositorNodeGlare")
    glare.name, glare.location = "V5_Glare_FogGlow", (440, 0)
    _set_glare(glare, glare_threshold, glare_size, glare_strength, glare_smoothness, glare_maximum)
    links.new(cur_sock, glare.inputs["Image"])
    cur_sock = glare.outputs["Image"]

    # 3. True Parallel 35mm Optical Halation: raw RLayers.Image -> Glare #2 -> outputs["Glare"] ADD
    if halation and float(halation_fac) > 1e-4:
        hal = nodes.new("CompositorNodeGlare")
        hal.name, hal.location = "V5_Glare_Halation", (440, -320)
        _set_glare(hal, halation_threshold, halation_size, 1.0, 0.35, 10.0, (1.0, 0.18, 0.04, 1.0))
        links.new(raw_sock, hal.inputs["Image"])
        mix_hal = nodes.new("ShaderNodeMix")
        mix_hal.name, mix_hal.location = "V5_HalationAdd", (680, 0)
        mix_hal.data_type, mix_hal.blend_type, mix_hal.clamp_result = "RGBA", "ADD", False
        mix_hal.inputs[0].default_value = float(halation_fac)
        links.new(cur_sock, mix_hal.inputs[6])
        links.new(hal.outputs["Glare"], mix_hal.inputs[7])
        cur_sock = mix_hal.outputs[2]

    # 4. Optional lens dispersion (Lens Distortion = 0.0 by default)
    if float(dispersion) > 0.0:
        lens = nodes.new("CompositorNodeLensdist")
        lens.name, lens.location = "V5_LensDist", (880, 0)
        for k, v in (("Dispersion", float(dispersion)), ("Jitter", False), ("Fit", True)):
            if k in lens.inputs:
                lens.inputs[k].default_value = v
        links.new(cur_sock, lens.inputs["Image"])
        cur_sock = lens.outputs["Image"]

    # 5. Resolution-scaled soft elliptical vignette
    if float(vignette_factor) > 1e-3:
        blur_px = float(max(24, round(0.24 * scene.render.resolution_x * scene.render.resolution_percentage / 100.0)))
        ell, blur = nodes.new("CompositorNodeEllipseMask"), nodes.new("CompositorNodeBlur")
        ell.name, ell.location, blur.name, blur.location = "V5_VigMask", (680, -340), "V5_VigBlur", (880, -340)
        if "Size" in ell.inputs:
            ell.inputs["Size"].default_value = (0.92, 0.92)
        if "Type" in blur.inputs:
            blur.inputs["Type"].default_value = "Gaussian"
        if "Size" in blur.inputs:
            blur.inputs["Size"].default_value = (blur_px, blur_px)
        links.new(ell.outputs["Mask"], blur.inputs["Image"])
        mix_vig = nodes.new("ShaderNodeMix")
        mix_vig.name, mix_vig.location, mix_vig.data_type, mix_vig.blend_type = "V5_VignetteMul", (1080, 0), "RGBA", "MULTIPLY"
        mix_vig.inputs[0].default_value = float(vignette_factor)
        links.new(cur_sock, mix_vig.inputs[6])
        links.new(blur.outputs["Image"], mix_vig.inputs[7])
        cur_sock = mix_vig.outputs[2]

    # 6. Shadow-weighted animated 3D micro film grain (ImageCoordinates.Pixel + #frame -> WhiteNoise 3D)
    if float(grain_fac) > 1e-5:
        ic, sep, cmb = nodes.new("CompositorNodeImageCoordinates"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
        ic.name, ic.location, sep.location, cmb.name, cmb.location = "V5_GrainCoords", (880, -640), (1040, -640), "V5_GrainVec3D", (1200, -640)
        links.new(cur_sock, ic.inputs["Image"])
        links.new(ic.outputs["Pixel"], sep.inputs["Vector"])
        links.new(sep.outputs["X"], cmb.inputs["X"])
        links.new(sep.outputs["Y"], cmb.inputs["Y"])
        _add_frame_driver(cmb.inputs["Z"], loop_frames)

        wn = nodes.new("ShaderNodeTexWhiteNoise")
        wn.name, wn.location, wn.noise_dimensions = "V5_FilmGrainNoise", (1360, -640), "3D"
        links.new(cmb.outputs["Vector"], wn.inputs["Vector"])
        if "W" in wn.inputs:
            _add_frame_driver(wn.inputs["W"], loop_frames)

        mr = nodes.new("ShaderNodeMapRange")
        mr.name, mr.location, mr.clamp = "V5_GrainCenter", (1540, -640), True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = -0.5, 0.5
        links.new(wn.outputs["Value"], mr.inputs["Value"])

        bw = nodes.new("CompositorNodeRGBToBW")
        bw.name, bw.location = "V5_GrainLuma", (1200, -860)
        links.new(cur_sock, bw.inputs["Image"])
        cl, sc, w_sh, gr_mul = (nodes.new("ShaderNodeMath") for _ in range(4))
        cl.operation, cl.use_clamp, cl.inputs[1].default_value = "MULTIPLY", True, 1.0
        sc.operation, sc.inputs[1].default_value = "MULTIPLY", 0.55
        w_sh.name, w_sh.operation, w_sh.use_clamp, w_sh.inputs[0].default_value = "V5_GrainShadowMask", "SUBTRACT", True, 1.0
        gr_mul.operation = "MULTIPLY"
        links.new(bw.outputs["Val"], cl.inputs[0])
        links.new(cl.outputs["Value"], sc.inputs[0])
        links.new(sc.outputs["Value"], w_sh.inputs[1])
        links.new(mr.outputs["Result"], gr_mul.inputs[0])
        links.new(w_sh.outputs["Value"], gr_mul.inputs[1])

        mix_gr = nodes.new("ShaderNodeMix")
        mix_gr.name, mix_gr.location = "V5_FilmGrainAdd", (1960, 0)
        mix_gr.data_type, mix_gr.blend_type, mix_gr.clamp_result = "RGBA", "ADD", False
        mix_gr.inputs[0].default_value = float(grain_fac)
        links.new(cur_sock, mix_gr.inputs[6])
        links.new(gr_mul.outputs["Value"], mix_gr.inputs[7])
        cur_sock = mix_gr.outputs[2]

    out = nodes.new("NodeGroupOutput")
    out.location = (2180, 0)
    links.new(cur_sock, out.inputs["Image"])
    scene["_v5_comp_locked"] = bool(lock_v5)
    return tree


def configure_cinema_dof(cam_data: Any, focus_distance: float = 1.5, fstop: float = 2.0, blades: int = 6, ratio: float = 1.05, rotation_rad: float = 0.26) -> None:
    """Configure real 6-blade ARRI/Cooke polygonal cinema bokeh on a Blender Camera datablock."""
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance, cam_data.dof.aperture_fstop = float(focus_distance), float(fstop)
    cam_data.dof.aperture_blades, cam_data.dof.aperture_ratio, cam_data.dof.aperture_rotation = int(blades), float(ratio), float(rotation_rad)


def apply_native_4k_cycles_turbo(scene: Any, scale_pct: int) -> None:
    """Apply persistent BVH, Light Tree, fast local NVMe PNG I/O, and Native 4K GPU OIDN Cycles tuning."""
    scene.render.use_persistent_data = True
    c = scene.cycles
    c.use_animated_seed = True
    if hasattr(c, "use_light_tree"):
        c.use_light_tree = True
    if hasattr(c, "volume_biased"):
        c.volume_biased = True
    c.volume_step_rate, c.volume_max_steps, c.volume_bounces = 2.2, 64, 0
    if hasattr(c, "denoising_quality"):
        c.denoising_quality = "HIGH"
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", 1.30
    scene.render.image_settings.compression = 0 if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1" else 1
    if int(scale_pct) >= 200:
        c.adaptive_threshold, c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 0.012, 8, 4, 5, 8
        c.transparent_max_bounces = max(28, int(getattr(c, "transparent_max_bounces", 28)))
