"""v21_bath_lights.py — S3-11 V21 4K HDRI World, Mirror LED Wall-Wash & AgX Cinema Lighting Rig (<= 120 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_animation as SA  # noqa: E402
import v21_tp_contract as C  # noqa: E402


def _add_light(
    name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5,
    spread_deg: float = 95.0, vis_glossy: bool = False, vis_diffuse: bool = True,
    spot_deg: float = 40.0, diff_fac: float = 1.0, spec_fac: float = 1.0,
    vis_trans: bool = False, spot_blend: float = 0.55, spot_radius: float = 0.08,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size, ld.size_y = "RECTANGLE", float(size), float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "SPOT": ld.spot_size, ld.spot_blend, ld.shadow_soft_size = math.radians(spot_deg), float(spot_blend), float(spot_radius)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj


def _setup_hdri_world(scene: Any, hdri_path: str | Path | None = None) -> bpy.types.World:
    exr_ov = Path(hdri_path) if hdri_path is not None and Path(hdri_path).is_file() else None
    if exr_ov is None:
        try: exr_ov = cc0_assets.fetch_polyhaven_hdri("modern_bathroom", res="4k", fmt="exr")
        except Exception: exr_ov = None
    try:
        world = cc0_assets.apply_hdri_world(asset_id="modern_bathroom", res="4k", strength=0.30, rot_z_deg=25.0, exr_path_override=exr_ov) if exr_ov is not None else cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=0.30, rot_z_deg=25.0)
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_V21_BathroomFallback")
        world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.48, 0.46, 0.44, 1.0), 0.30
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world


def _gate_light_windows(l_obj: bpy.types.Object, windows: tuple[tuple[int, int], ...], energy: float, tf: int) -> None:
    pts: dict[int, float] = {1: 0.0}
    for w0, w1 in windows:
        if int(w0) > 1 and not any(a <= int(w0) - 1 <= b for a, b in windows):
            pts[int(w0) - 1] = 0.0
        pts[int(w0)] = float(energy)
        if int(w1) < tf: pts[int(w1) + 1] = 0.0
    if tf not in pts: pts[tf] = float(energy) if any(w0 <= tf <= w1 for w0, w1 in windows) else 0.0
    for fr, en in sorted(pts.items()):
        l_obj.data.energy = en; l_obj.data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(l_obj.data, interp="CONSTANT")


def _step_light_energy(l_obj: bpy.types.Object, steps: tuple[tuple[int, float], ...]) -> None:
    for fr, en in steps:
        l_obj.data.energy = float(en); l_obj.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(l_obj.data, interp="CONSTANT")


def build_v21_bath_lights(col: Any, mirror_bounds: tuple[float, float, float, float, float]) -> tuple[list[bpy.types.Object], dict[str, Any]]:
    """Build S3-11 V21 AgX cinema lighting rig + 2800K rear mirror cove wall-wash + Beat-14 cornea catchlight."""
    gx, tf = C.GUN_POS[0], int(C.TOTAL_FRAMES)
    l_vanity = _add_light("L_V21_VanityKey", col, "AREA", (-0.36, -1.06, 0.92), (0.30, 0.06, -0.22), 28.0, (1.00, 0.87, 0.72), 1.30, 0.85, 96.0, False, True, diff_fac=1.0, spec_fac=0.07)
    l_cool = _add_light("L_V21_CoolFill", col, "AREA", (-0.90, -1.46, 0.36), (0.24, 0.14, -0.36), 13.0, (0.84, 0.92, 1.00), 1.40, 1.10, 116.0, False, True)
    _step_light_energy(l_cool, ((1, 13.0), (1265, 13.0), (1266, 8.0), (tf, 8.0)))
    l_gkey = _add_light("L_V21_GunKey", col, "AREA", (gx - 0.065, -0.82, 0.56), (gx, 0.0, -0.02), 15.0, (1.00, 0.95, 0.88), 0.72, 0.42, 48.0, True, True)
    l_gspec = _add_light("L_V21_GunSpecStrip", col, "AREA", (gx - 0.005, -0.42, 0.44), (gx, 0.0, 0.0), 9.0, (1.00, 0.97, 0.92), 0.78, 0.14, 48.0, True, False)
    _gate_light_windows(l_gkey, C.GUN_VIS_WINDOWS, 15.0, tf); _gate_light_windows(l_gspec, C.GUN_VIS_WINDOWS, 9.0, tf)
    l_rim = _add_light("L_V21_RearRim", col, "AREA", (0.84, 0.08, 0.56), (0.40, 0.0, 0.02), 20.0, (1.00, 0.88, 0.72), 0.70, 0.45, 65.0, True, True, spec_fac=0.65, vis_trans=True)
    l_hair = _add_light("L_V21_HeroHairKey", col, "SPOT", (0.14, -0.50, 0.78), (0.44, 0.02, 0.14), 24.0, (1.00, 0.90, 0.76), vis_glossy=True, vis_diffuse=False, spot_deg=26.0, diff_fac=0.0, spec_fac=1.0, vis_trans=True, spot_blend=0.65, spot_radius=0.14)
    l_eye = _add_light("L_V21_EyeCatchlight", col, "AREA", (-0.32, -0.92, 0.24), C.CHAR_EYES_WORLD, 5.5, (1.00, 0.98, 0.95), 0.14, 0.14, 48.0, True, False, diff_fac=0.0, spec_fac=0.55)
    l_deadpan = _add_light("L_V21_DeadpanCatchlight", col, "AREA", (-0.56, -0.58, 0.46), (0.345, -0.068, -0.035), 95.0, (1.00, 0.99, 0.97), 0.032, 0.032, 38.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    _gate_light_windows(l_hair, ((1, 645), (876, tf)), 24.0, tf); _gate_light_windows(l_eye, ((1, 645), (876, tf)), 5.5, tf)
    _gate_light_windows(l_deadpan, ((1266, tf),), 95.0, tf)
    l_collar = _add_light("L_V21_CollarPocketFill", col, "AREA", (0.14, -0.34, -0.18), (0.40, -0.01, -0.16), 3.0, (1.0, 0.90, 0.80), 0.26, 0.26, vis_glossy=False, vis_diffuse=True, diff_fac=1.0, spec_fac=0.0, vis_trans=False)
    _gate_light_windows(l_collar, ((1015, 1104),), 3.0, tf)
    l_hold = _add_light("L_V21_HolderKey", col, "SPOT", (-0.18, -0.08, 0.14), C.HOLDER_POS, 26.0, (1.00, 0.90, 0.76), spot_deg=28.0)
    # Upper hallway bounce: X_max=-1.556 <= -1.45 & Z_max=1.331 < 1.350 (zero door-header triangle, lights up to Z=1.35)
    l_hall = _add_light("L_V21_HallwayBounce", col, "AREA", (-1.74, 0.0, 1.12), (-2.20, 0.0, 0.72), 22.0, (1.00, 0.82, 0.62), 1.05, 0.56, 175.0, False, True)
    l_dfill = _add_light("L_V21_DoorWallFill", col, "AREA", (-0.35, -0.85, 1.15), (-1.25, 0.0, -0.10), 12.0, (1.00, 0.92, 0.82), 0.95, 0.75, 105.0, False, True)
    l_cbounce = _add_light("L_V21_CamWallBounce", col, "AREA", (-0.25, -1.40, 0.85), (-0.35, -2.58, 0.25), 24.0, (1.00, 0.92, 0.82), 1.80, 1.10, 110.0, False, True)
    _step_light_energy(l_cbounce, ((1, 24.0), (1265, 24.0), (1266, 12.0), (tf, 12.0)))

    # 4 soft 2800K rear wall-wash AREA strips tucked in 16mm mirror standoff, aimed +Y onto subway tiles (spread=130deg)
    mx0, mx1, mz0, mz1, mym = mirror_bounds
    mxc, mzc, myw, wy, m_col = 0.5 * (mx0 + mx1), 0.5 * (mz0 + mz1), mym + 0.013, C.BATH_SIDE_WALL_Y, (1.00, 0.54, 0.16)
    mw_lights = [
        _add_light(f"L_V21_MirrorWash_{tag}", col, "AREA", loc, tgt, en, m_col, sx, sy, 130.0, False, True)
        for tag, loc, tgt, en, sx, sy in (
            ("Top", (mxc, myw, mz1 - 0.014), (mxc, wy, mz1 - 0.0095), 2.4, (mx1 - mx0) - 0.030, 0.008),
            ("Bot", (mxc, myw, mz0 + 0.014), (mxc, wy, mz0 + 0.0095), 2.4, (mx1 - mx0) - 0.030, 0.008),
            ("L", (mx0 + 0.014, myw, mzc), (mx0 + 0.0095, wy, mzc), 3.1, 0.008, (mz1 - mz0) - 0.030),
            ("R", (mx1 - 0.014, myw, mzc), (mx1 - 0.0095, wy, mzc), 3.1, 0.008, (mz1 - mz0) - 0.030),
        )
    ]
    lights = [l_vanity, l_cool, l_gkey, l_gspec, l_rim, l_hair, l_eye, l_deadpan, l_collar, l_hold, l_hall, l_dfill, l_cbounce] + mw_lights
    lmap = {
        "vanity_key": l_vanity, "cool_fill": l_cool, "gun_key": l_gkey, "gun_spec": l_gspec, "rear_rim": l_rim,
        "hero_hair_key": l_hair, "eye_catchlight": l_eye, "deadpan_catchlight": l_deadpan, "collar_pocket_fill": l_collar,
        "holder_key": l_hold, "hallway_bounce": l_hall, "door_wall_fill": l_dfill, "cam_wall_bounce": l_cbounce, "mirror_wash": mw_lights,
    }
    return lights, lmap
