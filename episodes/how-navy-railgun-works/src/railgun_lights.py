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
    """FRONT-3/4 sunlight + raking armor fill/rim + 45W/28W bore lights + Beat-4A/4B tracking metallic dart sky-rim."""
    lroot = bpy.data.objects.new("Env_Lights_Root", None)
    _link(col, lroot, root)
    sun_d = bpy.data.lights.new("Env_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 4.8, (1.0, 0.96, 0.89), math.radians(0.85)
    sun = bpy.data.objects.new("Env_Sun_Key", sun_d)
    sun.rotation_euler = Vector((-0.42, 0.62, -0.66)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    _add_area(col, "Env_Deck_SkyFill", (-1.0, -10.5, 6.2), (-0.5, 0.0, 2.1), 1050.0, (0.82, 0.91, 1.0), 12.0, 4.5, 110.0, lroot)
    _add_area(col, "Env_Muzzle_SkyFill", (10.0, -11.5, 6.0), (5.0, 0.0, 2.1), 1200.0, (0.84, 0.92, 1.0), 11.0, 4.5, 110.0, lroot)
    _add_area(col, "Env_Target_SkyFill", (33.5, -10.0, 5.8), (34.15, 0.0, 2.1), 780.0, (0.84, 0.92, 1.0), 10.0, 4.5, 110.0, lroot)
    # Raking -X/-Y area fill & face-rim across all 3 RHA plates so brushed steel faces & A-1/A-2/A-3 stencils read crisply!
    _add_area(col, "Env_Target_RakingFill", (30.8, -4.6, 3.15), (34.4, 0.0, 2.25), 680.0, (0.92, 0.96, 1.0), 3.6, 2.4, 78.0, lroot)
    _add_area(col, "Env_Target_FaceRim", (36.6, -3.2, 3.45), (34.1, -0.35, 2.55), 420.0, (0.94, 0.97, 1.0), 2.8, 1.8, 72.0, lroot)
    _add_area(col, "Env_CapBay_CoolFill", (-3.0, -4.6, -0.45), (-3.0, 1.0, -1.25), 360.0, (0.72, 0.89, 1.0), 4.8, 1.2, 115.0, lroot)
    for idx, lx in enumerate((-5.50, -3.65, -1.85, -0.35), start=1):
        _add_area(col, f"Env_CapBay_WarmLamp_{idx}", (lx, 2.15, -0.38), (lx, 0.60, -1.45), 260.0, (1.0, 0.78, 0.48), 1.2, 0.35, 112.0, lroot)

    # Boosted 45W bore key aimed cleanly at `(dx+0.36, 0.0, C.BARREL_Z)` + 28W copper rim light
    b_key = _add_area(col, "Env_Bore_KeyLight", (C.ARMATURE_START_X + 0.56, -0.92, 2.58), (C.ARMATURE_START_X + 0.36, 0.0, C.BARREL_Z), 0.0, (0.95, 0.98, 1.0), 0.85, 0.24, 54.0, lroot)
    b_rim = _add_area(col, "Env_Bore_CopperRimLight", (C.ARMATURE_START_X - 0.18, -0.88, 1.82), (C.ARMATURE_START_X + 0.14, 0.0, C.BARREL_Z + 0.02), 0.0, (1.0, 0.72, 0.42), 0.78, 0.22, 58.0, lroot)
    # Bright metallic sky-rim light tracking tungsten dart in Beat 4A/4B so it gleams unmistakably against dark hillside!
    d_rim = _add_area(col, "Env_Dart_SkyRimLight", (C.BARREL_MUZZLE_X + 0.35, -1.15, C.BARREL_Z + 1.05), (C.BARREL_MUZZLE_X + 0.28, 0.0, C.BARREL_Z), 0.0, (0.90, 0.96, 1.0), 0.95, 0.35, 48.0, lroot)

    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6,
        dense_windows=((C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 28), (C.EV["lorentz_launch_slam"] - 4, C.EV["mach7_plasma_crack"] + 48), (C.EV["armor_plate1_punch"] - 4, C.EV["armor_plate3_punch"] + 24)),
    )
    f_ex = C.EV["mach7_plasma_crack"]
    for fi in kfs:
        pk = C.projectile_kinematics(float(fi))
        dx_raw = pk["dart_x"]
        dx_bore = min(dx_raw, C.BARREL_MUZZLE_X - 0.15)
        cut = C.cutaway_state(float(fi)) * (1.0 if dx_raw <= C.BARREL_MUZZLE_X + 0.15 else 0.0)
        b_key.location, b_rim.location = (dx_bore + 0.56, -0.92, 2.58), (dx_bore - 0.18, -0.88, 1.82)
        b_key.data.energy, b_rim.data.energy = 45.0 * cut, 28.0 * cut
        b_key.keyframe_insert("location", frame=fi); b_rim.keyframe_insert("location", frame=fi)
        b_key.data.keyframe_insert("energy", frame=fi); b_rim.data.keyframe_insert("energy", frame=fi)

        d_rim.location = (dx_raw + 0.35, -1.15, C.BARREL_Z + 1.05)
        d_rim.data.energy = 340.0 if fi >= f_ex - 4 else 0.0
        d_rim.keyframe_insert("location", frame=fi)
        d_rim.data.keyframe_insert("energy", frame=fi)
    for lo in (b_key, b_rim, d_rim):
        SA.set_fcurve_interp(lo, "LINEAR", data_paths=("location",))
    return {"lights_root": lroot, "sun": sun, "bore_lights": [b_key, b_rim], "dart_rim_light": d_rim}
