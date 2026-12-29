"""studio_v6_cinema.py — Shared V6 Cinema Overhaul Toolkit (<= 220L).

Provides:
1. `purge_all_blue_effects`: removes all blue/cyan rewind rings, trails & blue light casts.
2. `kill_circular_xray_lens`: permanently hides tiny circular X-ray lens rings/bezels.
3. `make_full_shell_xray_material`: turns outer shells cleanly translucent for full-frame teardown.
4. `enforce_bulletcam_target_visibility`: keeps targets sharp & visible on Bullet-Cam (`f/6.3..8.0`).
5. `build_shocking_headshot_twist`: re-exported from `studio_v6_headshot.py`.
6. `audit_v6_scene`: fast headless verification gate for all V6 constraints.
"""
from __future__ import annotations

from typing import Any, Sequence
import bpy
from bpy_extras.object_utils import world_to_camera_view
from studio_v6_headshot import build_shocking_headshot_twist  # noqa: F401

_BLUE_OBJ_KEYS = (
    "rewindring", "rewind_ring", "healring", "heal_ring", "cyanring", "cyan_ring",
    "bluering", "blue_ring", "timering", "time_ring", "blueglow", "blue_glow",
    "blueaura", "blue_aura", "rewind_glow", "rewind_vfx", "time_halo", "rewind_halo",
    "cyan_halo", "cyan_trail", "blue_trail", "rewind_beam", "rewind_wave", "rewind_pulse",
    "heal_wave", "heal_glow", "chrono_ring",
)
_LENS_OBJ_KEYS = (
    "xray_lens", "xraylens", "xray_bezel", "xraybezel", "xray_ring", "xrayring",
    "xray_glass", "xrayglass", "xray_frame", "xrayframe", "xray_mount", "xraymount",
    "xray_stand", "xraystand", "xray_disc", "xraydisc", "xray_rim", "xrayrim",
    "lens_bezel", "lens_ring", "lens_glass", "lens_frame", "lens_mount", "lens_rim",
    "lens_pedestal", "lens_bracket", "magnifier", "loupe", "optic_ring", "portal_ring",
    "portal_bezel", "scope_bezel", "cutaway_bezel", "cutaway_ring", "cutaway_lens",
)
_LENS_SAFE_KEYS = ("eye", "cornea", "iris", "pupil", "cam", "glock", "sight", "lamp", "bulb")


def _hide_permanently(obj: bpy.types.Object) -> None:
    ad = obj.animation_data
    if ad and ad.action:
        try:
            from studio_animation import iter_action_fcurves
            fcs = list(iter_action_fcurves(ad.action))
        except Exception:
            fcs = list(getattr(ad.action, "fcurves", []))
        for fc in fcs:
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.co.y = 1.0
                    kp.interpolation = "CONSTANT"
    obj.hide_render = True
    obj.hide_viewport = True


def purge_all_blue_effects(scene: bpy.types.Scene) -> dict[str, int]:
    """Eliminate all blue/cyan rewind rings, energy trails, cyan emissions, and blue light casts."""
    hidden_objs, fixed_mats, fixed_lights = 0, 0, 0
    for obj in list(bpy.data.objects):
        nm = obj.name.lower()
        if any(k in nm for k in _BLUE_OBJ_KEYS):
            _hide_permanently(obj)
            hidden_objs += 1
        elif obj.type == "LIGHT" and obj.data:
            c = obj.data.color
            if "rewind" in nm or "cyan" in nm or "blue" in nm:
                obj.data.energy = 0.0
                _hide_permanently(obj)
                fixed_lights += 1
            elif c[2] > max(c[0] * 1.15, 0.72) and ("sky" not in nm and "sun" not in nm):
                obj.data.color = (1.0, 0.94, 0.88)
                fixed_lights += 1
            if getattr(obj.data, "use_temperature", False) and float(getattr(obj.data, "temperature", 5500.0)) > 6300.0:
                if "sky" not in nm and "sun" not in nm:
                    obj.data.temperature = 5600.0
                    fixed_lights += 1

    for mat in list(bpy.data.materials):
        if not mat.use_nodes or not mat.node_tree:
            continue
        mnm = mat.name.lower()
        is_fx = any(k in mnm for k in (
            "rewind", "cyan", "blue", "glow", "xray", "shock", "trail", "ring",
            "halo", "beam", "pulse", "slip", "wave", "heal", "chrono", "aura",
        ))
        touched = False
        for n in mat.node_tree.nodes:
            if n.type == "EMISSION":
                col = n.inputs["Color"].default_value
                if col[2] > col[0] * 1.25 and col[2] > 0.15:
                    n.inputs["Color"].default_value = (1.0, 0.92, 0.80, 1.0)
                    if any(k in mnm for k in ("rewind", "heal", "cyan", "chrono")):
                        n.inputs["Strength"].default_value = 0.0
                    touched = True
            elif n.type == "BSDF_PRINCIPLED":
                if "Emission Color" in n.inputs:
                    ec = n.inputs["Emission Color"].default_value
                    if ec[2] > ec[0] * 1.25 and ec[2] > 0.15:
                        n.inputs["Emission Color"].default_value = (1.0, 0.92, 0.80, 1.0)
                        if any(k in mnm for k in ("rewind", "heal", "cyan", "chrono")):
                            n.inputs["Emission Strength"].default_value = 0.0
                        touched = True
                if is_fx:
                    bc = n.inputs["Base Color"].default_value
                    if bc[2] > bc[0] * 1.30 and bc[2] > 0.15:
                        n.inputs["Base Color"].default_value = (0.85, 0.82, 0.78, 1.0)
                        touched = True
            elif n.type == "VALTORGB" and is_fx:
                for el in n.color_ramp.elements:
                    c = el.color
                    if c[2] > c[0] * 1.30 and c[2] > 0.15:
                        el.color = (min(1.0, c[0] + 0.55), min(1.0, c[1] + 0.35), min(1.0, c[2] * 0.65), c[3])
                        touched = True
        if touched:
            fixed_mats += 1
    return {"hidden_blue_objs": hidden_objs, "fixed_blue_mats": fixed_mats, "fixed_blue_lights": fixed_lights}


def kill_circular_xray_lens(
    scene: bpy.types.Scene,
    extra_keys: Sequence[str] = (),
    keep_names: Sequence[str] = (),
) -> list[str]:
    """Hide all circular magnifying X-ray lens rings, glass discs, frames, and pedestals."""
    keys = tuple(_LENS_OBJ_KEYS) + tuple(k.lower() for k in extra_keys)
    keeps = tuple(k.lower() for k in keep_names)
    hidden: list[str] = []
    for obj in list(bpy.data.objects):
        nm = obj.name.lower()
        if any(s in nm for s in _LENS_SAFE_KEYS) or any(k in nm for k in keeps):
            continue
        if any(k in nm for k in keys):
            _hide_permanently(obj)
            hidden.append(obj.name)
    return hidden


def make_full_shell_xray_material(
    name: str,
    tint_rgb: tuple[float, float, float] = (0.88, 0.86, 0.82),
    edge_alpha: float = 0.24,
    core_alpha: float = 0.06,
) -> bpy.types.Material:
    """Clean full-object architectural X-ray shell (ZERO circular lens, ZERO blue cast, shadow-bypassed)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr_sh = nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["To Min"].default_value = core_alpha
    mp.inputs["To Max"].default_value = edge_alpha
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    mx_vis, mx_shd = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], mx_vis.inputs["Fac"])
    nt.links.new(tr_sh.outputs["BSDF"], mx_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx_vis.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_shd.inputs["Fac"])
    nt.links.new(mx_vis.outputs["Shader"], mx_shd.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], mx_shd.inputs[2])
    nt.links.new(mx_shd.outputs["Shader"], out.inputs["Surface"])
    return mat


def enforce_bulletcam_target_visibility(
    cam: bpy.types.Object,
    f_windows: Sequence[tuple[int, int]],
    fstop: float = 22.0,
    restore_fstop: float = 2.8,
) -> int:
    """Keep target objects sharp and recognizable straight down the bullet's flight path."""
    if not cam or not cam.data:
        return 0
    cam.data.dof.use_dof = True
    eff_fstop = max(float(fstop), 22.0)
    n = 0
    for f0, f1 in f_windows:
        if f0 > 2:
            cam.data.dof.aperture_fstop = restore_fstop
            cam.data.dof.keyframe_insert("aperture_fstop", frame=int(f0) - 2)
        for fr in (int(f0), int((f0 + f1) // 2), int(f1)):
            cam.data.dof.aperture_fstop = eff_fstop
            cam.data.dof.keyframe_insert("aperture_fstop", frame=fr)
        cam.data.dof.aperture_fstop = restore_fstop
        cam.data.dof.keyframe_insert("aperture_fstop", frame=int(f1) + 2)
        n += 1
    return n


def audit_v6_scene(
    scene: bpy.types.Scene,
    f_bulletcam: int,
    f_xray: int,
    f_headshot: int,
) -> dict[str, Any]:
    """Fast headless V6 verification gate: 0 blue VFX, 0 circular lens, visible target & headshot bullet."""
    vis_lens, vis_blue = [], []
    scene.frame_set(int(f_xray))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        nm = o.name.lower()
        if not o.hide_render and not any(s in nm for s in _LENS_SAFE_KEYS) and any(k in nm for k in _LENS_OBJ_KEYS):
            vis_lens.append(o.name)
        if not o.hide_render and any(k in nm for k in _BLUE_OBJ_KEYS):
            vis_blue.append(o.name)

    scene.frame_set(int(f_bulletcam))
    bpy.context.view_layer.update()
    cam = scene.camera
    bc_fstop = round(float(cam.data.dof.aperture_fstop), 2) if cam and cam.data else 0.0

    scene.frame_set(min(scene.frame_end, int(f_headshot) + 6))
    bpy.context.view_layer.update()
    hb = bpy.data.objects.get("V6_Headshot_Bullet")
    hb_ndc, hb_ok = None, False
    if hb and not hb.hide_render and cam:
        p = world_to_camera_view(scene, cam, hb.matrix_world.translation)
        hb_ndc = (round(p.x * 2 - 1, 3), round(p.y * 2 - 1, 3), round(p.z, 3))
        hb_ok = (p.z > 0.05) and (abs(hb_ndc[0]) <= 0.92) and (abs(hb_ndc[1]) <= 0.92)

    return {
        "passed": (len(vis_lens) == 0) and (len(vis_blue) == 0) and (bc_fstop >= 5.0) and hb_ok,
        "vis_circular_lens": vis_lens, "vis_blue_vfx": vis_blue,
        "bulletcam_fstop": bc_fstop, "headshot_bullet_ndc": hb_ndc, "headshot_bullet_ok": hb_ok,
    }
