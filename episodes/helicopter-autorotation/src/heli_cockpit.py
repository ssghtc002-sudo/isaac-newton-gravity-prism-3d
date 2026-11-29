"""
heli_cockpit.py — True 1:1 Interior Airbus H145 Rescue Cockpit Avionics, Controls & Lighting (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

Mounted & parented STRICTLY INSIDE `Heli_Root` (visible from BOTH exterior glass views AND interior Beats 1B/5A!):
  - Armored rescue bucket seats (`X = +/-0.42 m`, `Y = -1.36 m`), center avionics pedestal & rear cabin bulkhead.
  - Low-profile sculpted matte-charcoal Airbus H145 glare-shield (`Y = -2.26 m`), dual glowing emerald glass-cockpit
    MFDs, pulsing crimson `ENG OUT / MASTER CAUTION` annunciator bar, live physical 3D `ENG`/`ROTOR` tachometer
    needles (`ENG` crashes 100% -> 0% in Beat 1B while `ROTOR` stays green!), and Beat 5A Radar Altimeter bar.
  - Overhead circuit-breaker switch console (`Z = 1.68 m`) with amber/red status annunciators.
  - Animated Collective Pitch Lever (`Char_Heli_CollectiveLever`) & Cyclic Stick aligned to the Pilot's gloved hands.
  - V12 `0.42 m` Softbox Eye Catchlight AREA lamp + Pulsing Crimson `ENG OUT` Bounce Light parented directly to
    `Heli_Root` so pilot faces and eyes catch crisp specular reflections in real flight!
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import heli_contract as C
import heli_fuselage as HF
import heli_materials as M


def _make_pulsing_warn_mat(total_frames: int) -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_H145_EngOutWarn")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.98, 0.06, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.10, 0.04, 1.0)

    kfs = sorted(set(range(18, 250, 4)) | {1, 17, 255, 1291, C.B5_COCKPIT_END, total_frames})
    for f in kfs:
        if f < 18:
            e_str = 0.08
        elif f <= 250:
            pulse = 0.30 + 0.70 * (0.5 + 0.5 * math.sin((f - 18) * 0.52))
            e_str = 1.95 * pulse
        elif 1291 <= f <= C.B5_COCKPIT_END:
            e_str = 0.90
        else:
            e_str = 0.45
        bsdf.inputs["Emission Strength"].default_value = e_str
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    return mat


def _build_cabin_lights(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> list[bpy.types.Object]:
    """Parent V12 0.42 m Softbox Eye Catchlight & Pulsing Red Master-Caution Bounce directly inside `Heli_Root`!"""
    # 1. V12 0.42 m Softbox Eye Catchlight aimed directly at pilots' eyes (`Z = 1.36 m, Y = -1.52 m`)
    eye_ld = bpy.data.lights.new("Light_H145_EyeSoftbox", type="AREA")
    eye_ld.shape = "RECTANGLE"
    eye_ld.size = 0.44
    eye_ld.size_y = 0.24
    eye_ld.color = (1.00, 0.93, 0.84)
    eye_ld.energy = 38.0
    if hasattr(eye_ld, "diffuse_factor"):
        eye_ld.diffuse_factor = 0.26
    if hasattr(eye_ld, "specular_factor"):
        eye_ld.specular_factor = 1.80
    eye_obj = bpy.data.objects.new("Light_H145_EyeSoftbox", eye_ld)
    eye_obj.parent = heli_root
    eye_obj.location = Vector((0.0, -2.18, 1.46))
    eye_obj.rotation_euler = (Vector((0.0, -1.52, 1.34)) - eye_obj.location).to_track_quat("-Z", "Y").to_euler()
    HF.link_obj(eye_obj, col)

    # 2. Pulsing Crimson `ENG OUT` Dashboard Bounce Light bathing both pilots in urgent emergency red during Beat 1B!
    red_ld = bpy.data.lights.new("Light_H145_RedCautionBounce", type="AREA")
    red_ld.shape = "RECTANGLE"
    red_ld.size = 0.65
    red_ld.size_y = 0.16
    red_ld.color = (1.00, 0.10, 0.04)
    red_ld.energy = 0.0
    red_obj = bpy.data.objects.new("Light_H145_RedCautionBounce", red_ld)
    red_obj.parent = heli_root
    red_obj.location = Vector((0.0, -2.16, 1.05))
    red_obj.rotation_euler = (Vector((0.0, -1.52, 1.30)) - red_obj.location).to_track_quat("-Z", "Y").to_euler()
    HF.link_obj(red_obj, col)

    for f in sorted(set(range(90, 250, 4)) | {1, 88, 255, 1290, 1455, total_frames}):
        if 96 <= f <= 245:
            pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin((f - 96) * 0.52))
            red_ld.energy = 26.0 * pulse
            eye_ld.energy = 44.0
        elif 1291 <= f <= 1450:
            red_ld.energy = 6.0
            eye_ld.energy = 46.0
        else:
            red_ld.energy = 2.0
            eye_ld.energy = 18.0
        red_ld.keyframe_insert("energy", frame=f)
        eye_ld.keyframe_insert("energy", frame=f)

    return [eye_obj, red_obj]


def build_heli_cockpit(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """Build complete 1:1 Airbus H145 Interior Cockpit, Avionics, Controls & Lights inside `Heli_Root`."""
    mat_dark = M.make_pbr("Mat_Cockpit_DarkAlum", (0.025, 0.029, 0.035), metallic=0.58, roughness=0.44)
    mat_wall = M.make_pbr("Mat_Cockpit_PaddedTrim", (0.045, 0.050, 0.058), metallic=0.18, roughness=0.64)
    mat_seat = M.make_pbr("Mat_Cockpit_SeatCloth", (0.048, 0.052, 0.058), roughness=0.88)
    mat_red = M.make_pbr("Mat_Cockpit_EmergRed", (0.76, 0.05, 0.04), metallic=0.12, roughness=0.32, coat=0.30)
    mat_mfd = M.make_pbr("Mat_Cockpit_MFDGreen", (0.06, 0.86, 0.52), roughness=0.18, emit_rgb=(0.10, 0.92, 0.56), emit_str=1.55)
    mat_cyan = M.make_pbr("Mat_Cockpit_AltCyan", (0.12, 0.82, 1.00), roughness=0.18, emit_rgb=(0.14, 0.88, 1.00), emit_str=1.65)
    mat_amber = M.make_pbr("Mat_Cockpit_AmberGrip", (0.96, 0.68, 0.08), roughness=0.30, emit_rgb=(1.00, 0.72, 0.10), emit_str=0.40)
    mat_dial = M.make_pbr("Mat_Cockpit_DialFace", (0.014, 0.016, 0.022), roughness=0.36)
    mat_warn = _make_pulsing_warn_mat(total_frames)

    bm = bmesh.new()
    # 1. Cabin Floor Deck (`Z = 0.00 m`), Center Avionics Pedestal & Rear Crew Bulkhead (`Y = -0.82 m`)
    HF.add_box(bm, (0.0, -1.62, -0.02), (1.88, 1.66, 0.06), mat_idx=0, bevel_w=0.01)
    HF.add_box(bm, (0.0, -1.86, 0.42), (0.24, 0.70, 0.72), mat_idx=0, bevel_w=0.012)
    # Rear cockpit divider bulkhead behind pilot seats (`Y = -0.86 m`) with open upper rescue cabin view
    HF.add_box(bm, (0.0, -0.86, 0.52), (1.84, 0.08, 1.04), mat_idx=1, bevel_w=0.015)
    for sx in (-0.82, 0.0, +0.82):
        HF.add_box(bm, (sx, -0.86, 1.32), (0.16 if abs(sx) > 0.1 else 0.12, 0.08, 0.72), mat_idx=1, bevel_w=0.01)
    # Red fire extinguisher & medical grab handle mounted on rear center post
    HF.add_box(bm, (0.0, -0.92, 1.18), (0.10, 0.08, 0.28), mat_idx=3, bevel_w=0.012)

    # 2. Dual Armored Airbus H145 Rescue Bucket Seats (`X = +/-0.42 m`, `Y = -1.46 m`)
    for sx in (-0.42, +0.42):
        HF.add_box(bm, (sx, -1.52, 0.40), (0.46, 0.46, 0.10), mat_idx=2, bevel_w=0.018)
        HF.add_box(bm, (sx, -1.30, 0.94), (0.44, 0.10, 0.88), mat_idx=2, bevel_w=0.018, rot_deg=(-7.0, 0.0, 0.0))
        HF.add_box(bm, (sx, -1.27, 1.42), (0.26, 0.10, 0.22), mat_idx=0, bevel_w=0.014)

    # 3. Overhead Circuit-Breaker Switch Console (`Y = -1.78, Z = 1.69 m`)
    HF.add_box(bm, (0.0, -1.74, 1.69), (0.64, 0.36, 0.06), mat_idx=1, bevel_w=0.010)
    for ix in range(-3, 4):
        HF.add_box(bm, (ix * 0.075, -1.84, 1.655), (0.042, 0.024, 0.016), mat_idx=(5 if abs(ix) <= 1 else 6), bevel_w=0.003)

    # 4. Sleek Low-Profile H145 Helionix Glass-Cockpit Glare-Shield (`Y = -2.18 m, Z = 0.88 m`)
    HF.add_box(bm, (0.0, -2.18, 0.88), (1.66, 0.28, 0.16), mat_idx=0, bevel_w=0.018, rot_deg=(8.0, 0.0, 0.0))
    # Dual Glowing Emerald MFD Displays (`-X` & `+X`) facing aft & angled toward front camera
    HF.add_box(bm, (-0.44, -2.31, 0.89), (0.30, 0.03, 0.13), mat_idx=4, bevel_w=0.005, rot_deg=(12.0, 0.0, 0.0))
    HF.add_box(bm, (0.44, -2.31, 0.89), (0.30, 0.03, 0.13), mat_idx=4, bevel_w=0.005, rot_deg=(12.0, 0.0, 0.0))
    # Prominent Pulsing Crimson `ENG OUT / MASTER CAUTION` Bar on glare-shield crest `(0.00, -2.26, 0.99)`
    HF.add_box(bm, C.STAGE["cockpit_caution_local"], (0.38, 0.060, 0.044), mat_idx=5, bevel_w=0.008)
    # Recessed Bezel Housing for Live Physical 3D Dual-Tachometer Gauge at `(0.00, -2.30, 0.89)`
    gx, gy, gz = C.STAGE["cockpit_rpm_gauge_local"]
    HF.add_box(bm, (gx, gy, gz), (0.22, 0.036, 0.145), mat_idx=7, bevel_w=0.008, rot_deg=(12.0, 0.0, 0.0))
    HF.add_box(bm, (gx + 0.055, gy - 0.020, gz + 0.036), (0.054, 0.010, 0.018), mat_idx=4, bevel_w=0.002)
    HF.add_box(bm, (gx - 0.055, gy - 0.020, gz - 0.032), (0.054, 0.010, 0.018), mat_idx=5, bevel_w=0.002)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cockpit_obj = HF.new_bmesh_obj(
        "H145_CockpitInterior",
        bm,
        [mat_dark, mat_wall, mat_seat, mat_red, mat_mfd, mat_warn, mat_amber, mat_dial],
        col,
        parent=heli_root,
        smooth=True,
    )

    # 5. Live Animated 3D `ENG` (crimson) & `ROTOR` (emerald) Tachometer Needles!
    bm_ne = bmesh.new()
    HF.add_box(bm_ne, (0.0, -0.006, 0.028), (0.009, 0.008, 0.058), mat_idx=0, bevel_w=0.002)
    needle_eng = HF.new_bmesh_obj("H145_Needle_ENG", bm_ne, [mat_warn], col, parent=heli_root, location=(gx, gy - 0.024, gz), no_shadow=True)

    bm_nr = bmesh.new()
    HF.add_box(bm_nr, (0.0, -0.010, 0.026), (0.008, 0.008, 0.054), mat_idx=0, bevel_w=0.002)
    needle_rot = HF.new_bmesh_obj("H145_Needle_ROTOR", bm_nr, [mat_mfd], col, parent=heli_root, location=(gx, gy - 0.028, gz), no_shadow=True)

    nkfs = sorted(set(range(1, 245, 4)) | set(range(1290, 1455, 5)) | {1, 18, 116, 172, 240, 1291, 1450, total_frames})
    for f in nkfs:
        eng_ang = math.radians(C.lerp(75.0, -65.0, C.engine_rpm_pct_at(float(f)) / 100.0))
        rot_ang = math.radians(C.lerp(75.0, -65.0, C.clamp(C.rotor_rpm_pct_at(float(f)) / 105.0, 0.0, 1.0)))
        needle_eng.rotation_euler = Euler((0.0, eng_ang, 0.0), "XYZ")
        needle_eng.keyframe_insert("rotation_euler", frame=f)
        needle_rot.rotation_euler = Euler((0.0, rot_ang, 0.0), "XYZ")
        needle_rot.keyframe_insert("rotation_euler", frame=f)

    # 6. Beat 5A Glowing 3D Radar Altimeter Countdown Bar (`128 -> 31 ft`)
    bm_alt = bmesh.new()
    HF.add_box(bm_alt, (0.0, 0.0, 0.055), (0.026, 0.012, 0.110), mat_idx=0, bevel_w=0.003)
    alt_bar = HF.new_bmesh_obj("H145_RadarAltBar", bm_alt, [mat_cyan], col, parent=heli_root, location=(-0.21, gy - 0.022, gz - 0.055), no_shadow=True)
    for f in range(1291, C.B5_COCKPIT_END + 1, 5):
        frac = C.clamp(C.radar_alt_ft_at(float(f)) / 130.0, 0.12, 1.0)
        alt_bar.scale = Vector((1.0, 1.0, frac))
        alt_bar.keyframe_insert("scale", frame=f)
    for f in (1, 1290, 1291, C.B5_COCKPIT_END, C.B5_COCKPIT_END + 1, total_frames):
        hide = not (1291 <= f <= C.B5_COCKPIT_END)
        alt_bar.hide_render = hide
        alt_bar.hide_viewport = hide
        alt_bar.keyframe_insert("hide_render", frame=f)
        alt_bar.keyframe_insert("hide_viewport", frame=f)

    # 7. Hero Animated Collective Pitch Lever (`Char_Heli_CollectiveLever`)
    col_pivot = bpy.data.objects.new("Char_Heli_CollectivePivot", None)
    col_pivot.parent = heli_root
    col_pivot.location = Vector(C.STAGE["cockpit_collective_pivot_local"])
    HF.link_obj(col_pivot, col)
    bm_lev = bmesh.new()
    HF.add_strut(bm_lev, Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.34, 0.14)), 0.017, 0.017, mat_idx=0, segs=12)
    HF.add_strut(bm_lev, Vector((0.0, -0.32, 0.135)), Vector((0.0, -0.48, 0.185)), 0.028, 0.028, mat_idx=1, segs=14)
    HF.add_box(bm_lev, (0.0, -0.48, 0.215), (0.044, 0.046, 0.036), mat_idx=2, bevel_w=0.006)
    lev_obj = HF.new_bmesh_obj("Char_Heli_CollectiveLever", bm_lev, [mat_dark, mat_amber, mat_red], col, parent=col_pivot, smooth=True)

    for f in sorted(set(range(116, 242, 4)) | set(range(1291, 1452, 4)) | {1, 116, 138, 178, 240, 1291, 1335, 1418, 1450, 1685, total_frames}):
        pitch_deg = C.lerp(-22.0, 22.0, C.collective_level_at(float(f)))
        col_pivot.rotation_euler = Euler((math.radians(pitch_deg), 0.0, 0.0), "XYZ")
        col_pivot.keyframe_insert("rotation_euler", frame=f)

    # 8. Pilot Cyclic Control Stick (`X = +0.42 m`, gripped cleanly by Pilot's right hand!)
    cyc_pivot = bpy.data.objects.new("Char_Heli_CyclicPivot", None)
    cyc_pivot.parent = heli_root
    cyc_pivot.location = Vector(C.STAGE["cockpit_cyclic_pivot_local"])
    HF.link_obj(cyc_pivot, col)
    bm_cyc = bmesh.new()
    HF.add_strut(bm_cyc, Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.04, 0.46)), 0.015, 0.015, mat_idx=0, segs=12)
    HF.add_box(bm_cyc, (0.0, 0.05, 0.49), (0.040, 0.058, 0.095), mat_idx=2, bevel_w=0.010)
    cyc_obj = HF.new_bmesh_obj("Char_Heli_CyclicStick", bm_cyc, [mat_dark, mat_amber, mat_red], col, parent=cyc_pivot, smooth=True)

    for f in (1, 116, 152, 240, 1291, 1360, 1425, 1450, 1685, total_frames):
        cyc_pitch = -6.0 if f <= 240 else C.lerp(-4.0, 12.0, C.smootherstep(1335.0, 1420.0, float(f)))
        cyc_pivot.rotation_euler = Euler((math.radians(cyc_pitch), 0.0, 0.0), "XYZ")
        cyc_pivot.keyframe_insert("rotation_euler", frame=f)

    lights = _build_cabin_lights(heli_root, col, total_frames)
    return {
        "frame": cockpit_obj,
        "collective_pivot": col_pivot,
        "cyclic_pivot": cyc_pivot,
        "lights": lights,
        "objs": [cockpit_obj, needle_eng, needle_rot, alt_bar, lev_obj, cyc_obj],
    }
