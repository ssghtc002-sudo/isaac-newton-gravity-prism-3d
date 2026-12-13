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
    """Apply real cached 4K `.exr` nocturnal HDRI with rich deep slate-blue camera-ray floor."""
    import os
    cache_hdris = Path(os.environ.get("STUDIO_CC0_CACHE", "/tmp/studio_cc0_cache")) / "hdris"
    exr_override = None
    for cand in (f"{C.ASSET_IDS['hdri_action']}_4k.exr", f"{C.ASSET_IDS['hdri_fallback']}_4k.exr", "studio_small_09_4k.exr"):
        p = cache_hdris / cand
        if p.is_file() and p.stat().st_size > 0:
            exr_override = p
            break
    return cc0_assets.apply_hdri_world(
        asset_id=C.ASSET_IDS["hdri_action"],
        res="4k",
        strength=0.56,
        rot_z_deg=28.0,
        camera_bg_linear=(0.012, 0.018, 0.028),
        camera_bg_strength=0.85,
        exr_path_override=exr_override,
    )


def _build_warehouse_architecture(col: Any, mats: dict[str, Any], env_root: Any) -> list[Any]:
    """Build richly textured illuminated indoor tactical shooting range with steel I-beams, baffles & floor lanes."""
    objs: list[Any] = []
    m_floor = mats.get("asphalt_floor")
    m_wall = mats.get("concrete_wall")
    m_steel = mats.get("warehouse_steel")
    m_bay = mats.get("bay_door_steel") or m_wall
    m_stripe = mats.get("range_stripe") or m_wall
    m_amber = mats.get("lamp_amber")
    m_teal = mats.get("lamp_teal")

    # Wet asphalt range floor & textured concrete perimeter walls
    objs.append(_add_box("Env_Wet_Asphalt_Floor", (-0.5, 1.0, -0.05), (14.0, 10.0, 0.10), m_floor, col, env_root))
    objs.append(_add_box("Env_Back_Concrete_Wall", (-0.5, 2.95, 2.25), (14.0, 0.24, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Left_Wall", (-5.2, 0.8, 2.25), (0.24, 9.0, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Right_Wall", (3.8, 0.8, 2.25), (0.24, 9.0, 4.60), m_wall, col, env_root))
    objs.append(_add_box("Env_Roof_Deck", (-0.5, 1.0, 4.45), (14.0, 10.0, 0.18), m_steel, col, env_root))

    # Corrugated dark slate-steel ballistic range bay door spanning cleanly behind Glock, bullet & character
    objs.append(_add_box("Env_BayDoor_Frame", (-0.30, 2.81, 1.55), (6.20, 0.12, 3.10), m_bay, col, env_root, bevel=0.010))
    for i in range(14):
        z_slat = 0.14 + i * 0.21
        objs.append(_add_box(f"Env_BayDoor_Slat_{i:02d}", (-0.30, 2.83, z_slat), (5.96, 0.045, 0.165), m_bay, col, env_root, bevel=0.005))

    import studio_animation as SA  # noqa: E402
    # Structural steel I-beam bay pilasters (idx 0..4 LOCKED for f<=790; idx 5 @ 3.08 opens 1.99m Beat-4 Bay-06 wall panel!)
    for idx, x_col in enumerate((-2.90, -2.05, -1.25, -0.42, 0.88, 3.08)):
        objs.append(_add_box(f"Env_Column_Web_{idx}", (x_col, 2.70, 2.20), (0.11, 0.24, 4.40), m_steel, col, env_root, bevel=0.006))
        objs.append(_add_box(f"Env_Column_Flange_{idx}", (x_col, 2.59, 2.20), (0.18, 0.04, 4.40), m_steel, col, env_root, bevel=0.004))
        objs.append(_add_box(f"Env_Column_Base_{idx}", (x_col, 2.64, 0.24), (0.28, 0.34, 0.48), m_wall, col, env_root, bevel=0.012))

    # Horizontal steel ballistic baffle rails & muted tactical range datum stripes along back wall & floor
    for idx, z_rail in enumerate((1.06, 2.18)):
        objs.append(_add_box(f"Env_Baffle_Rail_{idx}", (-0.40, 2.74, z_rail), (7.60, 0.08, 0.09), m_steel, col, env_root, bevel=0.005))
    objs.append(_add_box("Env_Range_Wall_Datum", (-0.40, 2.77, 1.14), (7.50, 0.02, 0.045), m_stripe, col, env_root, shadow=False))
    for idx, x_lane in enumerate((-1.65, -0.82, 0.25, 1.32)):
        objs.append(_add_box(f"Env_Floor_Lane_{idx}", (x_lane, 1.55, 0.002), (0.055, 2.40, 0.004), m_stripe, col, env_root, shadow=False))

    # Overhead steel roof trusses & acoustic range baffles
    for idx, y_tr in enumerate((0.25, 1.45, 2.45)):
        objs.append(_add_box(f"Env_Truss_Beam_{idx}", (-0.5, y_tr, 3.88), (10.0, 0.14, 0.22), m_steel, col, env_root, bevel=0.008))

    # Ground-level tactical concrete Jersey barriers & steel ballistic crates (Y >= 1.95)
    for idx, (bx, by, sx, sy, sz) in enumerate((
        (-2.55, 1.95, 1.15, 0.42, 0.78),
        ( 1.85, 1.95, 0.95, 0.46, 0.72),
        (-1.10, 2.35, 0.68, 0.52, 0.55),
    )):
        objs.append(_add_box(f"Env_Tactical_Barrier_{idx}", (bx, by, sz * 0.5), (sx, sy, sz), m_wall if idx < 2 else m_steel, col, env_root, bevel=0.018))

    # Hooded practical light fixtures: Bay1/2/3 LOCKED on f<=799; Beat-4 Bay3_B4 & Bay4 cleanly panel-mounted (ZERO pilaster clip!)
    practical_specs = (
        ("Env_Practical_Amber_Bay1", (-1.95, 2.64, 2.12), (0.54, 0.04, 0.045), m_amber, None),
        ("Env_Practical_Teal_Bay2", (-1.02, 2.64, 2.14), (0.54, 0.04, 0.045), m_teal, None),
        ("Env_Practical_Amber_Bay3", (0.96, 2.64, 2.26), (0.52, 0.04, 0.045), m_amber, [(1, 799)]),
        ("Env_Practical_Amber_Bay3_B4", (0.23, 2.665, 2.26), (0.42, 0.04, 0.042), m_amber, [(800, C.TOTAL_FRAMES)]),
        ("Env_Practical_Teal_Bay4", (1.965, 2.665, 2.30), (0.50, 0.04, 0.042), m_teal, None),
    )
    for nm, loc, sz, mat, vis_rng in practical_specs:
        hood = _add_box(f"{nm}_Hood", (loc[0], loc[1] + 0.018, loc[2] + 0.040), (sz[0] + 0.08, 0.08, 0.036), m_steel, col, env_root, bevel=0.004)
        bar = _add_box(nm, loc, sz, mat, col, env_root, shadow=False)
        if vis_rng is not None:
            SA.keyframe_visibility(hood, vis_rng, total_frames=C.TOTAL_FRAMES)
            SA.keyframe_visibility(bar, vis_rng, total_frames=C.TOTAL_FRAMES)
        objs.extend((hood, bar))
    # Beat-4 2K weathered concrete_wall_006 PBR across ALL bay wall panels behind actor (left panel f>=808 -> f<=790 untouched!)
    m_b4c = mats.get("beat4_concrete_panel") or m_wall
    m_st = mats.get("bay06_stencil_matte") or m_wall
    objs.append(_add_box("Env_Bay06_Concrete_Panel", (2.67, 2.75, 1.55), (2.10, 0.09, 3.10), m_b4c, col, env_root, bevel=0.010))
    p_left = _add_box("Env_Bay06_Concrete_Panel_Left", (0.335, 2.75, 1.55), (2.57, 0.09, 3.10), m_b4c, col, env_root, bevel=0.010)
    SA.keyframe_visibility(p_left, [(808, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    objs.append(p_left)
    objs.append(_add_box("Env_Bay06_Concrete_Pillar", (3.08, 2.57, 1.55), (0.24, 0.28, 3.10), m_b4c, col, env_root, bevel=0.012))
    objs.append(_add_box("Env_Bay06_Concrete_Joint", (2.67, 2.70, 0.96), (2.08, 0.025, 0.035), m_steel, col, env_root, bevel=0.003))
    j_left = _add_box("Env_Bay06_Concrete_Joint_Left", (0.335, 2.70, 0.96), (2.55, 0.025, 0.035), m_steel, col, env_root, bevel=0.003)
    SA.keyframe_visibility(j_left, [(808, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    objs.append(j_left)
    # Unobstructed Bay-06 wall stencil centered between pilasters x=0.88 (edge 0.97) & x=3.08 (edge 2.96), +0.008m proud of Y=2.705!
    fd = bpy.data.curves.new("Env_Bay06_Concrete_Marking_Font", type="FONT")
    fd.body, fd.size, fd.extrude, fd.align_x, fd.align_y = "GOYAL S MO // BAY 06", 0.096, 0.002, "CENTER", "CENTER"
    fd.materials.append(m_st)
    fobj = bpy.data.objects.new("Env_Bay06_Concrete_Marking", fd)
    fobj.parent, fobj.location, fobj.rotation_euler, fobj.visible_shadow = env_root, (1.965, 2.697, 1.48), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), False
    SA.keyframe_visibility(fobj, [(808, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    col.objects.link(fobj)
    objs.append(fobj)
    return objs


def audit_bay06_stencil_and_sconces(scene: Any, deps: Any) -> None:
    """Assert Bay-06 stencil >=0.25m pilaster margins, +0.008m proud of wall, 0 blocked rays @ f=895/945 & clean sconces."""
    fobj = bpy.data.objects.get("Env_Bay06_Concrete_Marking")
    assert fobj is not None, "Env_Bay06_Concrete_Marking missing!"
    scene.frame_set(945); deps.update()
    eo = fobj.evaluated_get(deps)
    pts = [eo.matrix_world @ Vector(c) for c in eo.bound_box]
    sx0, sx1 = min(p.x for p in pts), max(p.x for p in pts)
    sy_min, sy_max = min(p.y for p in pts), max(p.y for p in pts)
    sz0, sz1 = min(p.z for p in pts), max(p.z for p in pts)
    m_l, m_r = sx0 - 0.97, 2.96 - sx1
    proud = 2.705 - sy_max
    assert m_l >= 0.25 and m_r >= 0.25, f"Bay06 stencil margin < 0.25m: left={m_l:.3f}m right={m_r:.3f}m X=[{sx0:.3f},{sx1:.3f}]"
    assert proud >= 0.005, f"Bay06 stencil not proud of Y=2.705 wall: sy=[{sy_min:.4f},{sy_max:.4f}] proud={proud:.4f}m"
    targets = (("L", Vector((sx0, sy_min, 0.5 * (sz0 + sz1)))), ("C", Vector((0.5 * (sx0 + sx1), sy_min, 0.5 * (sz0 + sz1)))), ("R", Vector((sx1, sy_min, 0.5 * (sz0 + sz1)))))
    for fv in (895, 945):
        scene.frame_set(fv); deps.update()
        cam_p = scene.camera.matrix_world.translation.copy()
        for tag, pt in targets:
            rd, dist = (pt - cam_p).normalized(), (pt - cam_p).length
            ok, _hl, _n, _i, hit_obj, _m = scene.ray_cast(deps, cam_p + rd * 0.02, rd, distance=max(0.05, dist - 0.015))
            if ok and hit_obj.name != fobj.name:
                raise RuntimeError(f"f={fv} Bay06 stencil [{tag}] BLOCKED by {hit_obj.name}")
    pilasters = ((-0.51, -0.33), (0.79, 0.97), (2.96, 3.20))
    for sname in ("Env_Practical_Amber_Bay3_B4_Hood", "Env_Practical_Teal_Bay4_Hood"):
        so = bpy.data.objects.get(sname)
        assert so is not None, f"{sname} missing!"
        spts = [so.matrix_world @ Vector(c) for c in so.bound_box]
        bx0, bx1 = min(p.x for p in spts), max(p.x for p in spts)
        for px0, px1 in pilasters:
            assert bx1 < px0 - 0.05 or bx0 > px1 + 0.05, f"{sname} [{bx0:.3f},{bx1:.3f}] clips pilaster [{px0:.3f},{px1:.3f}]!"
    print(f"  [ENV R12 PASS] Bay06 stencil X=[{sx0:.3f},{sx1:.3f}] margins=(L:{m_l:.2f}m,R:{m_r:.2f}m) proud={2.705 - fobj.location.y:.3f}m | f895&f945 L/C/R raycast=6/6 CLEAR | sconces=0 clips", flush=True)



def _build_action_lighting(col: Any) -> dict[str, Any]:
    """Cinema tactical range lighting: illuminated concrete/steel backdrop (sRGB 28-65) + warm-key / cool-rim hero separation."""
    import studio_animation as SA  # noqa: E402

    lights: dict[str, Any] = {}
    # A. Dedicated Architectural Range Wall-Wash & Bay Grazing Lights (directed strictly at +Y walls/pilasters, ZERO foreground washout!)
    lights["range_wall_cool"] = _add_area_light(
        "Light_Range_WallWash_Cool", (-0.45, 1.85, 3.25), (-0.45, 2.88, 1.35),
        energy=95.0, rgb=(0.44, 0.70, 1.0), size_x=5.80, size_y=0.65, col=col, spread_deg=84.0,
    )
    lights["range_bay_amber_l"] = _add_area_light(
        "Light_Range_WallAccent_Amber_L", (-1.55, 1.95, 2.42), (-1.55, 2.88, 1.42),
        energy=46.0, rgb=(1.0, 0.58, 0.22), size_x=1.55, size_y=0.50, col=col, spread_deg=78.0,
    )
    lights["range_bay_amber_r"] = _add_area_light(
        "Light_Range_WallAccent_Amber_R", (0.82, 1.95, 2.48), (0.48, 2.88, 1.42),
        energy=42.0, rgb=(1.0, 0.62, 0.26), size_x=1.60, size_y=0.50, col=col, spread_deg=80.0,
    )
    # 1. Warm sodium-amber rear-left rim carving Glock slide, copper petals & character left contour
    lights["rim_amber"] = _add_area_light(
        "Light_Rim_Sodium_Amber", (-1.85, 1.55, 2.35), (-0.45, 0.0, 1.38),
        energy=76.0, rgb=(1.0, 0.58, 0.22), size_x=1.40, size_y=0.45, col=col, spread_deg=85.0,
    )
    # 2. Crisp cool-steel rear-right rim separating character head, ear, neck & dark tactical jacket from illuminated range wall
    lights["rim_teal"] = _add_area_light(
        "Light_Rim_Teal_Steel", (1.18, 1.48, 2.22), (0.08, 0.02, 1.50),
        energy=96.0, rgb=(0.34, 0.78, 1.0), size_x=1.25, size_y=0.60, col=col, spread_deg=78.0,
    )
    # 3. Clean neutral-warm key light modeling Glock gunmetal, copper nose cuts & natural character skin (ZERO orange plastic!)
    lights["key_hero"] = _add_area_light(
        "Light_Key_Hero_Action", (-1.08, -1.72, 2.22), (-0.32, 0.0, 1.44),
        energy=22.0, rgb=(1.0, 0.91, 0.82), size_x=1.25, size_y=0.82, col=col, spread_deg=88.0,
    )
    # 4. Soft cool-steel fill from camera-right revealing dark charcoal ripstop jacket folds
    lights["fill_cool"] = _add_area_light(
        "Light_Fill_Nocturnal_Cool", (0.85, -1.65, 1.55), (0.08, 0.0, 1.48),
        energy=13.5, rgb=(0.50, 0.74, 1.0), size_x=1.40, size_y=1.00, col=col, spread_deg=105.0,
    )
    # 5. Restrained specular-only overhead strip (diffuse=0.0!) making copper petals gleam without white organ glare
    lights["copper_strip"] = _add_area_light(
        "Light_Copper_Macro_Strip", (-0.35, -0.52, 2.02), (-0.35, 0.0, 1.38),
        energy=24.0, rgb=(1.0, 0.90, 0.78), size_x=1.60, size_y=0.20, col=col, spread_deg=66.0,
        diffuse_fac=0.0, specular_fac=0.66,
    )
    # 6. Crisp 0.42m Eye Catchlight (diffuse=0.0, controlled specular=0.82 -> alive eyes, ZERO waxy nose glare!)
    lights["eye_catchlight"] = _add_area_light(
        "Light_Actor_Eye_Catchlight", (-0.40, -0.84, 1.76), C.ACTOR_EYE_WORLD,
        energy=12.0, rgb=(0.98, 0.96, 1.0), size_x=0.42, size_y=0.42, col=col, spread_deg=42.0,
        diffuse_fac=0.0, specular_fac=0.82,
    )
    # 7. Gentle cool-neutral low fill sculpting jawline & under-nose without flattening chiaroscuro modeling
    lights["face_fill"] = _add_area_light(
        "Light_Actor_FaceFill", (-0.36, -1.06, 1.44), C.ACTOR_EYE_WORLD,
        energy=7.5, rgb=(0.88, 0.91, 0.96), size_x=0.90, size_y=0.65, col=col, spread_deg=108.0,
        diffuse_fac=1.0, specular_fac=0.05,
    )
    # 8. Subtle warm amber-gold payoff rim kissing the stopped 6-petal copper bullet inside thoracic cavity @ f=860..960
    ld_pay = bpy.data.lights.new("Light_Bullet_Payoff_Rim", type="POINT")
    ld_pay.color, ld_pay.shadow_soft_size, ld_pay.energy = (1.0, 0.64, 0.22), 0.018, 0.0
    if hasattr(ld_pay, "diffuse_factor"):
        ld_pay.diffuse_factor = 0.14
    if hasattr(ld_pay, "specular_factor"):
        ld_pay.specular_factor = 1.85
    pay_obj = bpy.data.objects.new("Light_Bullet_Payoff_Rim", ld_pay)
    pay_obj.location = (C.BULLET_STOP_X - 0.026, -0.056, C.BORE_Z + 0.026)
    col.objects.link(pay_obj)
    for f, e in ((1, 0.0), (800, 0.0), (808, 1.8), (814, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld_pay.energy = e
        ld_pay.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld_pay, interp="LINEAR", data_paths=("energy",))
    lights["payoff_bullet_rim"] = pay_obj
    # 9. Beat-4-only sprawl key (ultra-low specular -> ZERO floor hotspot!) + rim separating fallen torso & face (0.0 on f=1..825!)
    sp_key = _add_area_light(
        "Light_Beat4_Sprawl_Key", (0.20, -1.15, 1.55), (0.88, 0.48, 0.20),
        energy=0.0, rgb=(1.0, 0.92, 0.84), size_x=1.25, size_y=0.75, col=col, spread_deg=76.0,
        diffuse_fac=1.0, specular_fac=0.06,
    )
    sp_rim = _add_area_light(
        "Light_Beat4_Sprawl_Rim", (1.65, 1.35, 1.25), (0.85, 0.45, 0.18),
        energy=0.0, rgb=(0.46, 0.82, 1.0), size_x=1.40, size_y=0.50, col=col, spread_deg=68.0,
        diffuse_fac=0.55, specular_fac=0.28,
    )
    for l_obj, e_peak in ((sp_key, 28.0), (sp_rim, 32.0)):
        for f, e in ((1, 0.0), (826, 0.0), (864, e_peak), (C.TOTAL_FRAMES, e_peak)):
            l_obj.data.energy = e
            l_obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(l_obj.data, interp="LINEAR", data_paths=("energy",))
    lights["beat4_sprawl_key"] = sp_key
    lights["beat4_sprawl_rim"] = sp_rim
    import hollowpoint_env_r14 as R14
    R14.add_beat4_cinema_lights(col, lights)
    return lights


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble illuminated indoor tactical range set, 4K HDRI & cinematic action lights."""
    env_root = local_roots.get("lab")
    world = _setup_hdri_world()
    arch_objs = _build_warehouse_architecture(col, mats, env_root)
    lights = _build_action_lighting(col)
    return {"world": world, "arch_objects": arch_objs, "lights": lights}
