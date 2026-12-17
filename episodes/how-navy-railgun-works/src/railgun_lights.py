"""railgun_lights.py — Mode C Sunlight, Raking Armor Rim/Fill, 45W/28W Bore Lights & Tracking Beat-4 Dart Sky-Rim (<= 110 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_area(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any,
    *, hide_glossy: bool = False,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y, ld.spread = float(energy), color, "RECTANGLE", float(sx), float(sy), math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_glossy = not hide_glossy
    return _link(col, obj, parent)


def build_lights(col: Any, root: Any) -> dict[str, Any]:
    """Crisp 0.75deg maritime raking sun + bright deck/turret/bay fills + copper bore & tracking Mach-7 dart lights."""
    lroot = bpy.data.objects.new("Env_Lights_Root", None)
    _link(col, lroot, root)
    sun_d = bpy.data.lights.new("Env_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.4, (1.0, 0.96, 0.88), math.radians(0.75)
    sun = bpy.data.objects.new("Env_Sun_Key", sun_d)
    sun.rotation_euler = Vector((-0.58, 0.44, -0.56)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    # Crisp bright marine sky fills (`hide_glossy=True` prevents artificial mirror-bar reflections on ocean & armor plates!)
    _add_area(col, "Env_Deck_SkyFill", (-1.0, -10.5, 6.2), (-0.5, 0.0, 2.1), 1350.0, (0.84, 0.92, 1.0), 12.0, 4.5, 110.0, lroot, hide_glossy=True)
    _add_area(col, "Env_Muzzle_SkyFill", (10.0, -11.5, 6.0), (5.0, 0.0, 2.1), 1480.0, (0.86, 0.93, 1.0), 11.0, 4.5, 110.0, lroot, hide_glossy=True)
    _add_area(col, "Env_Target_SkyFill", (33.5, -10.0, 5.8), (34.15, 0.0, 2.1), 1150.0, (0.86, 0.93, 1.0), 10.0, 4.5, 110.0, lroot, hide_glossy=True)
    # Raking -X/-Y area fill & face-rim across all 3 RHA steel plates so A-1/A-2/A-3 stencils & red-hot curled petals pop!
    _add_area(col, "Env_Target_RakingFill", (30.8, -4.6, 3.15), (34.4, 0.0, 2.25), 1080.0, (0.94, 0.97, 1.0), 3.6, 2.4, 76.0, lroot)
    _add_area(col, "Env_Target_FaceRim", (36.6, -3.2, 3.45), (34.1, -0.35, 2.55), 720.0, (0.98, 0.98, 1.0), 2.8, 1.8, 70.0, lroot)
    # Crisp industrial warship capacitor bay lighting (eliminates dark muddy shadows on busbars, insulators & gauges)
    _add_area(col, "Env_CapBay_CoolFill", (-3.1, -4.5, -0.35), (-3.1, 1.0, -1.25), 540.0, (0.80, 0.92, 1.0), 5.2, 1.3, 108.0, lroot, hide_glossy=True)
    for idx, lx in enumerate((-5.50, -3.65, -1.85, -0.35), start=1):
        _add_area(col, f"Env_CapBay_WarmLamp_{idx}", (lx, 0.25, -0.36), (lx, 0.72, -1.55), 340.0, (1.0, 0.86, 0.62), 1.1, 0.32, 98.0, lroot)

    # Beat-1A (0054) crisp maritime raking sun rim across gun housing & `EMRG // GOYAL S MO` + copper-blue bore pre-charge bounce!
    hook_rim = _add_area(col, "Env_Hook_RakingRimLight", (6.80, -1.70, 3.30), (1.85, -0.42, 2.10), 0.0, (1.0, 0.94, 0.82), 2.4, 0.75, 36.0, lroot)
    pc_ld = bpy.data.lights.new("Env_Muzzle_PreChargeLight", type="POINT")
    pc_ld.color, pc_ld.shadow_soft_size, pc_ld.energy = (0.08, 0.70, 1.0), 0.055, 0.0
    pc_obj = bpy.data.objects.new("Env_Muzzle_PreChargeLight", pc_ld)
    pc_obj.location = (4.52, 0.0, C.BARREL_Z)
    pc_obj.visible_camera = False
    _link(col, pc_obj, lroot)
    for fi, e_rim, e_pc in ((1, 1080.0, 145.0), (31, 1140.0, 210.0), (54, 1200.0, 250.0), (126, 1050.0, 185.0), (127, 0.0, 0.0), (C.TOTAL_FRAMES, 0.0, 0.0)):
        hook_rim.data.energy = e_rim; hook_rim.data.keyframe_insert("energy", frame=fi)
        pc_ld.energy = e_pc; pc_ld.keyframe_insert("energy", frame=fi)

    # Boosted 72W bore key aimed cleanly at `(dx+0.36, 0.0, C.BARREL_Z)` + 48W warm copper specular rim light
    b_key = _add_area(col, "Env_Bore_KeyLight", (C.ARMATURE_START_X + 0.56, -0.92, 2.58), (C.ARMATURE_START_X + 0.36, 0.0, C.BARREL_Z), 0.0, (0.96, 0.99, 1.0), 0.85, 0.24, 54.0, lroot)
    b_rim = _add_area(col, "Env_Bore_CopperRimLight", (C.ARMATURE_START_X - 0.18, -0.88, 1.82), (C.ARMATURE_START_X + 0.14, 0.0, C.BARREL_Z + 0.02), 0.0, (1.0, 0.74, 0.44), 0.78, 0.22, 58.0, lroot)
    # Bright metallic sky-rim light tracking tungsten dart in Beat 4A/4B so it gleams unmistakably against ocean & steel plates!
    d_rim = _add_area(col, "Env_Dart_SkyRimLight", (C.BARREL_MUZZLE_X + 0.35, -1.15, C.BARREL_Z + 1.05), (C.BARREL_MUZZLE_X + 0.28, 0.0, C.BARREL_Z), 0.0, (0.92, 0.97, 1.0), 0.95, 0.35, 48.0, lroot)

    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6,
        dense_windows=((C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 28), (C.EV["lorentz_launch_slam"] - 4, C.EV["mach7_plasma_crack"] + 48), (C.EV["armor_plate1_punch"] - 4, C.TOTAL_FRAMES)),
    )
    f_ex = C.EV["mach7_plasma_crack"]
    for fi in kfs:
        pk = C.projectile_kinematics(float(fi))
        dx_raw = pk["dart_x"]
        dx_bore = min(dx_raw, C.BARREL_MUZZLE_X - 0.15)
        cut = C.cutaway_state(float(fi)) * (1.0 if dx_raw <= C.BARREL_MUZZLE_X + 0.15 else 0.0)
        b_key.location, b_rim.location = (dx_bore + 0.56, -0.92, 2.58), (dx_bore - 0.18, -0.88, 1.82)
        b_key.data.energy, b_rim.data.energy = 72.0 * cut, 48.0 * cut
        b_key.keyframe_insert("location", frame=fi); b_rim.keyframe_insert("location", frame=fi)
        b_key.data.keyframe_insert("energy", frame=fi); b_rim.data.keyframe_insert("energy", frame=fi)

        d_rim.location = (dx_raw + 0.35, -1.15, C.BARREL_Z + 1.05)
        d_rim.data.energy = 520.0 if fi >= f_ex - 4 else 0.0
        d_rim.keyframe_insert("location", frame=fi)
        d_rim.data.keyframe_insert("energy", frame=fi)
    for lo in (b_key, b_rim, d_rim):
        SA.set_fcurve_interp(lo, "LINEAR", data_paths=("location",))
    return {"lights_root": lroot, "sun": sun, "bore_lights": [b_key, b_rim], "dart_rim_light": d_rim, "hook_lights": [hook_rim, pc_obj]}
