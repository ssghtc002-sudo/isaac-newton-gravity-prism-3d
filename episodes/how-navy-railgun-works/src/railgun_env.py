"""railgun_env.py — Mode C Coastal Navy Proving Ground, Destroyer Deck & 32-MJ Capacitor Bay (S2-25 V2, <= 350 lines).

4K `kloofendal_48d_partly_cloudy_puresky_4k.exr` daylight HDRI + FRONT-3/4 sunlight + `visible_glossy=True`
area key/rim/fill lights + 2 projectile-tracking bore inspection lights inside the `-Y` cutaway slot,
choppy North Atlantic ocean, coastal headland, far-bay Zumwalt escort, non-skid foredeck, watertight
below-deck 32-MJ capacitor bay with copper busbar manifolds, and downrange coastal steel armor test barge.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import railgun_contract as C
import railgun_superstruct as SUP
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_CAP_FLOOR_Z = -2.40


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, uv_scale: float = 0.25, bevel_w: float = 0.0) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    m = Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        for lp in face.loops:
            p = lp.vert.co
            lp[uv_l].uv = ((p.x + cx) * uv_scale, (p.y + cy) * uv_scale) if abs(n.z) >= max(abs(n.x), abs(n.y)) else (((p.x + cx) * uv_scale, (p.z + cz) * uv_scale) if abs(n.y) >= abs(n.x) else ((p.y + cy) * uv_scale, (p.z + cz) * uv_scale))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    _link(col, root, parent)
    imp_set = set(imported)
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
    return root, [o for o in imported if o.name in bpy.data.objects and o.type == "MESH"]


def _setup_mode_c_world() -> Any:
    aid, exr = C.ASSET_IDS["hdri_exterior"], None
    for cand in (aid, "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            p = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{cand}_{res}.exr"
            if p.is_file() and p.stat().st_size > 0:
                aid, exr = cand, p
                break
        if exr is not None:
            break
    try:
        return cc0.apply_hdri_world(aid, res="4k", strength=1.12, rot_z_deg=54.0, exr_path_override=exr)
    except Exception:  # noqa: BLE001
        w = bpy.context.scene.world or bpy.data.worlds.new("Railgun_ModeC_World")
        bpy.context.scene.world = w
        w.use_nodes = True
        return w


def _build_ocean_headland_and_fleet(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=112, y_segments=96, size=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        ux, uy = v.co.x, v.co.y
        x = 55.0 + math.copysign(125.0 * abs(ux) + 210.0 * (abs(ux) ** 3), ux)
        y = 95.0 + math.copysign(110.0 * abs(uy) + 195.0 * (abs(uy) ** 3), uy)
        z = C.SEA_LEVEL_Z + 0.42 * math.sin(x * 0.058 + y * 0.042) + 0.22 * math.cos(x * 0.14 - y * 0.105) + 0.09 * math.sin(x * 0.34 + y * 0.29)
        v.co = Vector((x, y, z))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_l].uv = (lp.vert.co.x * 0.048, lp.vert.co.y * 0.048)
    me_o = bpy.data.meshes.new("Env_AtlanticOcean_Mesh")
    me_o.materials.append(mats["ocean_water_uv"])
    bm.to_mesh(me_o)
    bm.free()
    for p in me_o.polygons:
        p.use_smooth = True
    ocean = bpy.data.objects.new("Env_AtlanticOcean", me_o)
    ocean.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = False
    ocean.visible_shadow = False
    _link(col, ocean, root)
    ocean.location = (0.0, 0.0, 0.0)
    ocean.keyframe_insert("location", frame=1)
    ocean.location = (-16.0, 2.0, 0.0)
    ocean.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(ocean, "LINEAR", data_paths=("location",))

    bm_h = bmesh.new()
    bmesh.ops.create_grid(bm_h, x_segments=128, y_segments=44, size=1.0)
    for v in bm_h.verts:
        u, w = 0.5 * (v.co.x + 1.0), 0.5 * (v.co.y + 1.0)
        x, y = -180.0 + 500.0 * u, 98.0 + 210.0 * w
        ridge = max(0.0, math.sin(u * math.pi)) ** 1.25
        rise = max(0.0, (w - 0.12) / 0.88) ** 0.85
        undul = 0.55 + 0.30 * math.sin(x * 0.022 + 0.6) + 0.15 * math.cos(x * 0.068 - y * 0.045)
        v.co = Vector((x, y, -4.8 + (38.0 * ridge * rise * undul) + (2.4 * math.sin(x * 0.15) * math.cos(y * 0.12) * rise)))
    for f in bm_h.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
    me_h = bpy.data.meshes.new("Env_CoastalHeadland_Mesh")
    me_h.materials.append(mats["coastal_rock"])
    bm_h.to_mesh(me_h)
    bm_h.free()
    for p in me_h.polygons:
        p.use_smooth = True
    headland = _link(col, bpy.data.objects.new("Env_CoastalHeadland", me_h), root)

    boulders: list[Any] = []
    for idx, (bx, by, bz, sc, yaw) in enumerate(((-48.0, 114.0, -3.8, 3.6, 18.0), (28.0, 118.0, -4.2, 3.8, -32.0), (68.0, 112.0, -3.4, 4.6, 44.0), (114.0, 118.0, -2.9, 5.0, -55.0), (158.0, 124.0, -2.5, 4.5, 22.0), (-92.0, 126.0, -2.8, 5.0, 74.0)), start=1):
        br, _ = _import_glb(col, "coastal_boulder_real.glb", f"Env_CoastalBoulder_{idx}", root)
        br.location, br.rotation_euler, br.scale = (bx, by, bz), Euler((0.0, 0.0, math.radians(yaw)), "XYZ"), (sc, sc, sc * 0.82)
        boulders.append(br)

    zm_root, zm_meshes = _import_glb(col, "zumwalt_railgun_destroyer.glb", "Env_Escort_Zumwalt_DDG1000", root)
    zm_root.location = (148.0, 238.0, C.SEA_LEVEL_Z - 0.50)
    zm_root.rotation_euler = Euler((0.0, 0.0, math.radians(-16.0)), "XYZ")
    zm_root.scale = (0.76, 0.76, 0.76)
    for mo in zm_meshes:
        for i, sl in enumerate(mo.material_slots):
            mo.data.materials[i] = mats["turret_gunmetal"] if "Turret" in sl.name else mats["destroyer_hull_grey"]
    return {"ocean": ocean, "headland": headland, "boulders": boulders, "zumwalt": zm_root}


def _build_destroyer_deck(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Destroyer steel foredeck (`DECK_Z=0.00 m`) with unified `deck_nonskid_uv` & detailed naval superstructure."""
    dku, hg, gm = mats["deck_nonskid_uv"], mats["destroyer_hull_grey"], mats["turret_gunmetal"]
    yw, wh = mats["deck_stripe_yellow"], mats["deck_stripe_white"]
    for nm, b, mt, uvs, bw in (
        ("Env_Deck_AftMain", (-13.0, -6.80, -6.20, 10.20, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_FwdTurret", (-0.85, 9.60, -6.20, 10.20, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_FarBand", (-6.80, -0.85, 1.05, 10.20, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_CutRimFar", (-6.80, -0.85, 0.99, 1.06, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Deck_CutRimFwd", (-0.91, -0.84, -6.20, 1.05, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Deck_CutRimAft", (-6.81, -6.74, -6.20, 1.05, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Hull_BowFreeboard", (9.20, 9.65, -6.20, 10.20, -3.60, -0.16), hg, 0.14, 0.02),
        ("Env_Hull_FarFreeboard", (-13.0, 9.65, 9.80, 10.25, -3.60, -0.16), hg, 0.14, 0.02),
        ("Env_Hull_AftFreeboard", (-13.2, -12.75, -6.20, 10.20, -3.60, -0.16), hg, 0.14, 0.02),
        ("Env_Hull_FwdNearSide", (-0.85, 9.60, -6.25, -5.85, -3.60, -0.16), hg, 0.14, 0.02),
        ("Env_Hull_AftNearSide", (-13.2, -6.80, -6.25, -5.85, -3.60, -0.16), hg, 0.14, 0.02),
        ("Env_Deck_FarCoaming", (-12.8, 9.40, 8.60, 9.10, 0.0, 0.72), hg, 0.22, 0.015),
        ("Env_Deck_StripeFarY", (-6.2, 8.8, 1.65, 1.82, 0.0005, 0.004), yw, 0.30, 0.0),
        ("Env_Deck_StripeFwdW", (-0.6, 8.8, -1.95, -1.78, 0.0005, 0.004), wh, 0.30, 0.0),
        ("Env_Deck_MuzzleWarnY", (4.55, 4.78, -3.40, 3.40, 0.0005, 0.004), yw, 0.30, 0.0),
    ):
        _make_box(col, nm, b, mt, root, uv_scale=uvs, bevel_w=bw)
    sup = SUP.build_naval_superstructure(col, mats, root)

    hatch = bpy.data.objects.new("Env_Deck_CapCutawayCover", None)
    _link(col, hatch, root)
    for nm, b, mt in (
        ("Env_Hatch_Near", (-6.80, -0.85, -6.20, -0.088, -0.16, 0.0), dku),
        ("Env_Hatch_Far", (-6.80, -0.85, 0.36, 1.05, -0.16, 0.0), dku),
        ("Env_Hatch_AftBus", (-6.80, -3.76, -0.088, 0.36, -0.16, 0.0), dku),
        ("Env_Hatch_FwdBus", (-3.14, -0.85, -0.088, 0.36, -0.16, 0.0), dku),
        ("Env_Hatch_StripeW", (-6.40, -0.90, -1.95, -1.78, 0.0005, 0.004), wh),
    ):
        _make_box(col, nm, b, mt, hatch, uv_scale=0.22, bevel_w=0.008)
    for obj in [hatch, *hatch.children_recursive]:
        SA.keyframe_visibility(obj, ((1, 252), (475, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    # Structural deck-cutaway support bridge anchoring recessed busbar plate back into far deck during Beat 2A (f=253..474)
    bus_br = _make_box(col, "Env_CapBay_BusBridge", (-3.78, -3.12, 0.068, 1.04, -0.158, -0.002), gm, root, uv_scale=0.35, bevel_w=0.006)
    SA.keyframe_visibility(bus_br, ((253, 474),), total_frames=C.TOTAL_FRAMES)
    return {"cutaway_hatch": hatch, "superstructure": sup}


def _build_capacitor_bay(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Below-deck 32-MJ capacitor bay enclosed cleanly down below waterline (ZERO mirror shelf below floor!)."""
    bay = bpy.data.objects.new("Env_CapacitorBay_Root", None)
    _link(col, bay, root)
    st, fl, gm = mats["cap_bay_steel"], mats["cap_bay_floor"], mats["turret_gunmetal"]
    bf, br, ins = mats["copper_busbar_feed"], mats["copper_busbar_return"], mats["busbar_insulator"]

    # Trim LowerBulkhead strictly to Y=-1.78..2.86 (flush under bay lip -> ZERO protruding mirror ledge!)
    for nm, b, mt, uvs in (
        ("Env_CapBay_Floor", (-7.10, 0.45, -1.72, 2.75, _CAP_FLOOR_Z - 0.14, _CAP_FLOOR_Z), fl, 0.42),
        ("Env_CapBay_LowerBulkhead", (-7.24, 0.56, -1.78, 2.86, -3.60, _CAP_FLOOR_Z - 0.14), mats["busbar_insulator"], 0.22),
        ("Env_CapBay_CutCoamingBot", (-7.24, 0.56, -1.80, -1.66, _CAP_FLOOR_Z - 0.18, _CAP_FLOOR_Z + 0.02), gm, 0.35),
        ("Env_CapBay_WallFar", (-7.10, 0.45, 2.62, 2.86, -3.60, -0.12), st, 0.25),
        ("Env_CapBay_WallAft", (-7.24, -7.00, -1.78, 2.86, -3.60, -0.12), st, 0.25),
        ("Env_CapBay_WallFwd", (0.32, 0.56, -1.78, 2.86, -3.60, -0.12), st, 0.25),
        ("Env_CapBay_HeaderBeam", (-7.00, 0.40, 0.96, 1.14, -0.32, -0.14), gm, 0.35),
    ):
        _make_box(col, nm, b, mt, bay, uv_scale=uvs, bevel_w=0.008)
    for rx in (-6.4, -4.75, -3.05, -1.35, 0.05):
        _make_box(col, f"Env_CapBay_Rib_{int(rx * 10)}", (rx - 0.09, rx + 0.09, 2.38, 2.64, _CAP_FLOOR_Z, -0.16), st, bay)

    cap_mods: list[Any] = []
    cap_xs = (-5.70, -4.30, -2.90, -1.50)
    for idx, cx in enumerate(cap_xs, start=1):
        cr, cmeshes = _import_glb(col, "hv_capacitor_module.glb", f"Env_HV_CapacitorModule_{idx}", bay)
        cr.location, cr.scale = (cx, 1.32, _CAP_FLOOR_Z), (0.84, 0.84, 0.94)
        for mo in cmeshes:
            for si, sl in enumerate(mo.material_slots):
                low = sl.name.lower()
                if "light" in low:
                    mo.data.materials[si] = mats["capacitor_charge_glow"]
                elif "glass" in low:
                    mo.data.materials[si] = mats["cap_module_glass"]
                elif "black" in low:
                    mo.data.materials[si] = mats["cap_module_frame"]
        cap_mods.append(cr)

    _make_box(col, "Env_CapBay_BusManifold_Feed", (-5.85, -1.35, 0.36, 0.46, -1.24, -1.14), bf, bay, uv_scale=0.60, bevel_w=0.005)
    _make_box(col, "Env_CapBay_BusManifold_Ret", (-5.85, -1.35, 0.36, 0.46, -1.78, -1.68), br, bay, uv_scale=0.60, bevel_w=0.005)
    for idx, cx in enumerate(cap_xs, start=1):
        _make_box(col, f"Env_CapBay_BusTapFeed_{idx}", (cx - 0.045, cx + 0.045, 0.46, 0.69, -1.23, -1.15), bf, bay, uv_scale=0.60, bevel_w=0.003)
        _make_box(col, f"Env_CapBay_BusTapRet_{idx}", (cx - 0.045, cx + 0.045, 0.46, 0.69, -1.77, -1.69), br, bay, uv_scale=0.60, bevel_w=0.003)
        _make_box(col, f"Env_CapBay_StandoffPost_{idx}", (cx - 0.05, cx + 0.05, 0.34, 0.48, _CAP_FLOOR_Z, -1.86), st, bay, uv_scale=0.50, bevel_w=0.004)
        _make_box(col, f"Env_CapBay_InsulatorLow_{idx}", (cx - 0.065, cx + 0.065, 0.32, 0.50, -1.86, -1.78), ins, bay, uv_scale=0.80, bevel_w=0.004)
        _make_box(col, f"Env_CapBay_InsulatorMid_{idx}", (cx - 0.065, cx + 0.065, 0.32, 0.50, -1.68, -1.24), ins, bay, uv_scale=0.80, bevel_w=0.004)

    cab_bay, _ = _import_glb(col, "hv_control_cabinet.glb", "Env_HV_ControlCabinet_Bay", bay)
    cab_bay.location, cab_bay.rotation_euler = (-0.18, 2.02, _CAP_FLOOR_Z), Euler((0.0, 0.0, math.radians(-18.0)), "XYZ")

    pbox_bay, _ = _import_glb(col, "hv_power_box.glb", "Env_HV_PowerBox_Bay", bay)
    pbox_bay.location = (-2.05, 2.26, -1.35)
    for idx, rx in enumerate((-4.20, -1.65), start=1):
        rack, _ = _import_glb(col, "hv_cable_rack.glb", f"Env_HV_CableRack_{idx}", bay)
        rack.location = (rx, 2.46, -1.05)

    for idx, lx in enumerate((-5.50, -3.65, -1.85, -0.35), start=1):
        _make_box(col, f"Env_CapBay_Lamp_{idx}", (lx - 0.14, lx + 0.14, 2.34, 2.52, -0.44, -0.30), mats["worklamp_glow"], bay)
    return {"cap_bay_root": bay, "cap_modules": cap_mods}


def _build_target_barge(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Downrange coastal steel armor test barge (`X=30.8..38.8 m`) with barriers strictly on `+Y`."""
    barge = bpy.data.objects.new("Env_TargetBarge_Root", None)
    _link(col, barge, root)
    _make_box(col, "Env_TargetBarge_Hull", (30.80, 38.80, -4.10, 4.80, -3.55, -0.18), mats["destroyer_hull_grey"], barge, uv_scale=0.14, bevel_w=0.025)
    _make_box(col, "Env_TargetBarge_Pad", (30.90, 38.70, -4.00, 4.70, -0.18, 0.0), mats["proving_concrete"], barge, uv_scale=0.28, bevel_w=0.015)
    _make_box(col, "Env_TargetBarge_WarnY", (31.20, 38.40, 1.55, 1.75, 0.0005, 0.004), mats["deck_stripe_yellow"], barge, uv_scale=0.30)
    for idx, tx in enumerate(C.TARGET_PLATE_XS, start=1):
        _make_box(col, f"Env_TargetSkid_{idx}", (tx - 0.14, tx + 0.14, -0.98, 0.98, 0.0, 0.16), mats["turret_gunmetal"], barge, uv_scale=0.40, bevel_w=0.006)
    barriers: list[Any] = []
    for idx, (bx, by, yaw) in enumerate(((32.05, 2.85, 0.0), (34.15, 3.05, 0.0), (36.25, 2.85, 0.0), (31.35, 1.45, 90.0)), start=1):
        br, _ = _import_glb(col, "proving_ground_barrier.glb", f"Env_ProvingBarrier_{idx}", barge)
        br.location, br.rotation_euler = (bx, by, C.DECK_Z), Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
        barriers.append(br)
    return {"target_barge_root": barge, "barriers": barriers}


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


def _build_lights(col: Any, root: Any) -> dict[str, Any]:
    """FRONT-3/4 sunlight + sky/bay lights + dialed 18W/14W overhead bore lights (ZERO white armature blowout)."""
    lroot = bpy.data.objects.new("Env_Lights_Root", None)
    _link(col, lroot, root)
    sun_d = bpy.data.lights.new("Env_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 4.8, (1.0, 0.96, 0.89), math.radians(0.85)
    sun = bpy.data.objects.new("Env_Sun_Key", sun_d)
    sun.rotation_euler = Vector((-0.42, 0.62, -0.66)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    _add_area(col, "Env_Deck_SkyFill", (-1.0, -10.5, 6.2), (-0.5, 0.0, 2.1), 1050.0, (0.82, 0.91, 1.0), 12.0, 4.5, 110.0, lroot)
    _add_area(col, "Env_Muzzle_SkyFill", (10.0, -11.5, 6.0), (5.0, 0.0, 2.1), 1200.0, (0.84, 0.92, 1.0), 11.0, 4.5, 110.0, lroot)
    _add_area(col, "Env_Target_SkyFill", (33.5, -10.0, 5.8), (34.15, 0.0, 2.1), 720.0, (0.84, 0.92, 1.0), 10.0, 4.5, 110.0, lroot)
    _add_area(col, "Env_CapBay_CoolFill", (-3.0, -4.6, -0.45), (-3.0, 1.0, -1.25), 340.0, (0.72, 0.89, 1.0), 4.8, 1.2, 115.0, lroot)
    for idx, lx in enumerate((-5.50, -3.65, -1.85, -0.35), start=1):
        _add_area(col, f"Env_CapBay_WarmLamp_{idx}", (lx, 2.15, -0.38), (lx, 0.60, -1.45), 250.0, (1.0, 0.78, 0.48), 1.2, 0.35, 112.0, lroot)

    # Dialed overhead/grazing bore lights (`18W / 14W`) so brushed dark-mid aluminum armature & cyan B-loops stay crisp!
    b_key = _add_area(col, "Env_Bore_KeyLight", (C.ARMATURE_START_X + 0.45, -0.95, 2.55), (C.ARMATURE_START_X + 0.16, 0.0, C.BARREL_Z), 0.0, (0.94, 0.97, 1.0), 0.80, 0.22, 52.0, lroot)
    b_rim = _add_area(col, "Env_Bore_CopperRimLight", (C.ARMATURE_START_X - 0.18, -0.88, 1.82), (C.ARMATURE_START_X + 0.12, 0.0, C.BARREL_Z + 0.02), 0.0, (1.0, 0.72, 0.42), 0.75, 0.20, 56.0, lroot)
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 28), (C.EV["lorentz_launch_slam"] - 4, C.EV["mach7_plasma_crack"] + 6)))
    for fi in kfs:
        pk = C.projectile_kinematics(float(fi))
        dx = min(pk["dart_x"], C.BARREL_MUZZLE_X - 0.15)
        cut = C.cutaway_state(float(fi)) * (1.0 if pk["dart_x"] <= C.BARREL_MUZZLE_X + 0.15 else 0.0)
        b_key.location, b_rim.location = (dx + 0.45, -0.95, 2.55), (dx - 0.18, -0.88, 1.82)
        b_key.data.energy, b_rim.data.energy = 18.0 * cut, 14.0 * cut
        b_key.keyframe_insert("location", frame=fi); b_rim.keyframe_insert("location", frame=fi)
        b_key.data.keyframe_insert("energy", frame=fi); b_rim.data.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(b_key, "LINEAR", data_paths=("location",)); SA.set_fcurve_interp(b_rim, "LINEAR", data_paths=("location",))
    return {"lights_root": lroot, "sun": sun, "bore_lights": [b_key, b_rim]}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode C coastal proving ground, destroyer foredeck, 32-MJ capacitor bay & downrange target barge."""
    world = _setup_mode_c_world()
    root = (local_roots or {}).get("env") or bpy.data.objects.new("Env_RailgunWorld_Root", None)
    _link(col, root)
    if local_roots is not None:
        local_roots.setdefault("env", root)
    out: dict[str, Any] = {"world": world, "env_root": root}
    out.update(_build_ocean_headland_and_fleet(col, mats, root))
    out.update(_build_destroyer_deck(col, mats, root))
    out.update(_build_capacitor_bay(col, mats, root))
    out.update(_build_target_barge(col, mats, root))
    out.update(_build_lights(col, root))
    return out
