"""hollowpoint_env.py — Nocturnal Tactical Action Warehouse/Alley Range & Cinema Lighting (<= 295 lines).

Mode D nocturnal action cinema: real 4K `.exr` HDRI (`courtyard_night_4k.exr`), wet reflective 2K PBR
asphalt floor, concrete warehouse bays, steel I-beams, sodium-amber vs cool teal-steel practical lights,
and a dedicated `0.42m` eye catchlight aimed at our real Rigify character (ZERO clinical gel-lab table!).
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import hollowpoint_contract as C  # noqa: E402


def _finish_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, shadow: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _add_box(name: str, center: tuple[float, float, float], size: tuple[float, float, float], mat: Any, col: Any, parent: Any = None, bevel: float = 0.0, shadow: bool = True) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _finish_bm(name, bm, mat, col, parent=parent, shadow=shadow)
    obj.location = center
    return obj


def _aim_object_at(obj: Any, target: tuple[float, float, float]) -> None:
    d = Vector(target) - Vector(obj.location)
    if d.length > 1e-6:
        obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler("XYZ")


def _add_area_light(
    name: str, loc: tuple[float, float, float], target: tuple[float, float, float],
    energy: float, rgb: tuple[float, float, float], size_x: float, size_y: float | None,
    col: Any, spread_deg: float = 85.0, diffuse_fac: float = 1.0, specular_fac: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = float(energy)
    ld.color = rgb
    ld.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ld.size = float(size_x)
    if size_y is not None:
        ld.size_y = float(size_y)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = float(diffuse_fac)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_fac)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    _aim_object_at(obj, target)
    col.objects.link(obj)
    return obj


def _setup_hdri_world() -> Any:
    """Apply real cached 4K `.exr` nocturnal HDRI with deep slate-navy camera-ray floor."""
    cache_hdris = Path("/tmp/studio_cc0_cache/hdris")
    exr_override = None
    for cand in (f"{C.ASSET_IDS['hdri_action']}_4k.exr", f"{C.ASSET_IDS['hdri_fallback']}_4k.exr", "studio_small_09_4k.exr"):
        p = cache_hdris / cand
        if p.is_file() and p.stat().st_size > 0:
            exr_override = p
            break
    return cc0_assets.apply_hdri_world(
        asset_id=C.ASSET_IDS["hdri_action"],
        res="4k",
        strength=0.62,
        rot_z_deg=28.0,
        camera_bg_linear=(0.004, 0.008, 0.015),
        camera_bg_strength=0.75,
        exr_path_override=exr_override,
    )


def _build_warehouse_architecture(col: Any, mats: dict[str, Any], env_root: Any) -> list[Any]:
    """Build moody nocturnal wet-asphalt tactical warehouse/alley bay with steel columns & trusses."""
    objs: list[Any] = []
    m_floor = mats.get("asphalt_floor")
    m_wall = mats.get("concrete_wall")
    m_steel = mats.get("warehouse_steel")
    m_amber = mats.get("lamp_amber")
    m_teal = mats.get("lamp_teal")

    # Wet asphalt floor & concrete perimeter walls
    objs.append(_add_box("Env_Wet_Asphalt_Floor", (-0.5, 1.0, -0.05), (14.0, 10.0, 0.10), m_floor, col, env_root))
    objs.append(_add_box("Env_Back_Concrete_Wall", (-0.5, 2.95, 2.25), (14.0, 0.24, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Left_Wall", (-5.2, 0.8, 2.25), (0.24, 9.0, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Right_Wall", (3.8, 0.8, 2.25), (0.24, 9.0, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Roof_Deck", (-0.5, 1.0, 4.45), (14.0, 10.0, 0.18), m_steel, col, env_root))

    # Recessed industrial corrugated roll-up bay door behind firing lane
    objs.append(_add_box("Env_BayDoor_Frame", (-0.65, 2.79, 1.55), (2.90, 0.14, 3.10), m_steel, col, env_root, bevel=0.012))
    for i in range(14):
        z_slat = 0.14 + i * 0.21
        objs.append(_add_box(f"Env_BayDoor_Slat_{i:02d}", (-0.65, 2.82, z_slat), (2.68, 0.05, 0.17), m_steel, col, env_root, bevel=0.005))

    # Structural steel H-columns & concrete plinth bases along back wall
    for idx, x_col in enumerate((-3.40, -2.10, 0.90, 2.35)):
        objs.append(_add_box(f"Env_Column_Web_{idx}", (x_col, 2.66, 2.20), (0.18, 0.28, 4.40), m_steel, col, env_root, bevel=0.008))
        objs.append(_add_box(f"Env_Column_Base_{idx}", (x_col, 2.62, 0.26), (0.34, 0.38, 0.52), m_wall, col, env_root, bevel=0.015))

    # Overhead steel roof trusses & pipe conduits
    for idx, y_tr in enumerate((0.25, 1.55, 2.45)):
        objs.append(_add_box(f"Env_Truss_Beam_{idx}", (-0.5, y_tr, 3.88), (10.0, 0.14, 0.22), m_steel, col, env_root, bevel=0.008))

    # Ground-level tactical concrete Jersey barriers & steel crates (out of firing/camera sightlines, Y >= 1.55)
    for idx, (bx, by, sx, sy, sz) in enumerate((
        (-2.55, 1.95, 1.15, 0.42, 0.78),
        ( 1.55, 1.85, 0.95, 0.46, 0.72),
        (-1.10, 2.35, 0.68, 0.52, 0.55),
    )):
        objs.append(_add_box(f"Env_Tactical_Barrier_{idx}", (bx, by, sz * 0.5), (sx, sy, sz), m_wall if idx < 2 else m_steel, col, env_root, bevel=0.018))

    # Hanging practical sodium-amber & cool teal-steel bokeh fixtures (visible softly behind bullet & character!)
    practical_specs = (
        ("Env_Practical_Amber_L", (-2.25, 2.15, 2.15), (0.06, 0.06, 0.68), m_amber),
        ("Env_Practical_Amber_Mid", (-0.85, 2.52, 2.68), (0.95, 0.06, 0.06), m_amber),
        ("Env_Practical_Teal_R", (1.28, 2.05, 1.92), (0.06, 0.06, 0.82), m_teal),
        ("Env_Practical_Teal_High", (0.55, 2.48, 2.85), (0.85, 0.06, 0.06), m_teal),
        ("Env_Practical_Amber_Low", (-1.55, 2.42, 1.38), (0.08, 0.06, 0.42), m_amber),
        ("Env_Practical_Teal_Low", (0.82, 2.38, 1.35), (0.06, 0.06, 0.45), m_teal),
    )
    for nm, loc, sz, mat in practical_specs:
        objs.append(_add_box(nm, loc, sz, mat, col, env_root, shadow=False))

    # In-World Warehouse Wall Stencil: `GOYAL S MO RANGE-06` (flush on back concrete wall, ZERO floating plaque!)
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Wall_Brand_Curve", "FONT")
    curve.body = C.WALL_BRAND_MARK
    curve.size = 0.135
    curve.extrude = 0.004
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    if font is not None:
        curve.font = font
    stencil = bpy.data.objects.new("Env_Wall_Stencil_Brand", curve)
    stencil.parent = env_root
    stencil.location = C.WALL_BRAND_POS
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    if mats.get("brand_white") is not None:
        stencil.data.materials.append(mats["brand_white"])
    col.objects.link(stencil)
    objs.append(stencil)
    return objs


def _build_action_lighting(col: Any) -> dict[str, Any]:
    """Cinematic sodium-amber vs cool teal-steel action lighting + dedicated 0.42m eye catchlight."""
    lights: dict[str, Any] = {}
    # 1. Warm sodium-amber rim light raking Glock, bullet & character left-cheek/suit
    lights["rim_amber"] = _add_area_light(
        "Light_Rim_Sodium_Amber", (-1.95, 1.35, 2.45), (-0.45, 0.0, 1.38),
        energy=320.0, rgb=(1.0, 0.56, 0.20), size_x=1.40, size_y=0.45, col=col, spread_deg=72.0,
    )
    # 2. Cool teal-steel rim backlight carving dramatic silhouette around character & X-ray chest
    lights["rim_teal"] = _add_area_light(
        "Light_Rim_Teal_Steel", (1.35, 1.45, 2.25), (0.10, 0.0, 1.42),
        energy=290.0, rgb=(0.26, 0.78, 1.0), size_x=1.25, size_y=0.55, col=col, spread_deg=68.0,
    )
    # 3. Motivated warm-neutral key light modeling Glock slide, bullet nose cuts & actor face
    lights["key_hero"] = _add_area_light(
        "Light_Key_Hero_Action", (-1.15, -1.85, 2.15), (-0.35, 0.0, 1.42),
        energy=92.0, rgb=(1.0, 0.85, 0.70), size_x=1.10, size_y=0.75, col=col, spread_deg=76.0,
    )
    # 4. Crisp cool-blue ambient fill from camera-right so dark suit & shadowed cheek retain rich detail
    lights["fill_cool"] = _add_area_light(
        "Light_Fill_Nocturnal_Cool", (0.85, -1.65, 1.55), (0.08, 0.0, 1.48),
        energy=36.0, rgb=(0.50, 0.74, 1.0), size_x=1.35, size_y=0.95, col=col, spread_deg=95.0,
    )
    # 5. Burnished copper macro specular strip above firing lane (makes 6 petals gleam!)
    lights["copper_strip"] = _add_area_light(
        "Light_Copper_Macro_Strip", (-0.35, -0.52, 2.02), (-0.35, 0.0, 1.38),
        energy=85.0, rgb=(1.0, 0.90, 0.78), size_x=1.80, size_y=0.22, col=col, spread_deg=65.0,
        diffuse_fac=0.22, specular_fac=1.55,
    )
    # 6. Dedicated 0.42m Eye Catchlight aimed directly at our Rigify male character's eyes!
    lights["eye_catchlight"] = _add_area_light(
        "Light_Actor_Eye_Catchlight", (-0.42, -0.88, 1.76), C.ACTOR_EYE_WORLD,
        energy=28.0, rgb=(0.98, 0.96, 1.0), size_x=0.42, size_y=0.42, col=col, spread_deg=44.0,
        diffuse_fac=0.06, specular_fac=1.80,
    )
    return lights


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble nocturnal tactical action warehouse set, 4K HDRI & cinematic action lights."""
    env_root = local_roots.get("lab")
    world = _setup_hdri_world()
    arch_objs = _build_warehouse_architecture(col, mats, env_root)
    lights = _build_action_lighting(col)
    return {"world": world, "arch_objects": arch_objs, "lights": lights}
