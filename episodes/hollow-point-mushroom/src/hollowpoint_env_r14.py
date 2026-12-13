"""hollowpoint_env_r14.py — Round-14 Beat-4 cinema lighting: 5600K cool strip rim, right-void bounce fill & glossy-invisible softboxes."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import studio_animation as SA

# (name, loc, aim, energy W, (w, h) m, spread deg, diffuse, specular) — ramped in over f=815..850 (standing actor -> sprawl)
_B4_RIM_STRIP = ("Light_Beat4_Strip_Rim_5600K", (-1.55, 2.05, 1.35), (0.35, 0.55, 0.30), 135.0, (2.20, 0.16), 70.0, 1.0, 0.55)
_B4_BOUNCE = ("Light_Beat4_Void_Bounce", (1.30, 0.90, 2.60), (3.70, 1.60, 1.30), 210.0, (3.40, 2.20), 95.0, 1.0, 0.10)


def _aim(obj: Any, target: tuple[float, float, float]) -> None:
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler("XYZ")


def _add(col: Any, spec: tuple[Any, ...], kelvin: float | None, rgb: tuple[float, float, float]) -> Any:
    name, loc, aim, energy, (sx, sy), spread, dif, spc = spec
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y, ld.spread = "RECTANGLE", sx, sy, math.radians(spread)
    ld.diffuse_factor, ld.specular_factor = dif, spc
    if kelvin is not None and hasattr(ld, "use_temperature"):
        ld.use_temperature, ld.temperature, ld.color = True, float(kelvin), (1.0, 1.0, 1.0)
    else:
        ld.color = rgb
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    _aim(obj, aim)
    col.objects.link(obj)
    obj.visible_glossy = False  # large softboxes never mirror as white rectangles in the floor / lacquered shoes
    for f, e in ((1, 0.0), (812, 0.0), (850, float(energy)), (C.TOTAL_FRAMES, float(energy))):
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return obj


def add_beat4_cinema_lights(col: Any, lights: dict[str, Any]) -> None:
    """Cool 5600K strip rim (hero/floor separation) + warm-neutral bounce into the black right void; all big area lights `visible_glossy=False`."""
    lights["beat4_strip_rim"] = _add(col, _B4_RIM_STRIP, 5600.0, (0.86, 0.93, 1.0))
    lights["beat4_void_bounce"] = _add(col, _B4_BOUNCE, None, (0.62, 0.74, 0.95))
    for obj in lights.values():
        ld = getattr(obj, "data", None)
        if getattr(obj, "type", "") == "LIGHT" and getattr(ld, "type", "") == "AREA" and max(ld.size, getattr(ld, "size_y", 0.0)) >= 0.9:
            obj.visible_glossy = False
