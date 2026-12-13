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
    """Deep North Atlantic ocean mesh (higher near-ship swell density) + distant coastal headland (ZERO floating boulders or Lego-slab escorts)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=144, y_segments=120, size=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        ux, uy = v.co.x, v.co.y
        x = 22.0 + math.copysign(105.0 * abs(ux) + 235.0 * (abs(ux) ** 3), ux)
        y = 58.0 + math.copysign(85.0 * abs(uy) + 220.0 * (abs(uy) ** 3), uy)
        z = (
            C.SEA_LEVEL_Z
            + 0.40 * math.sin(x * 0.065 + y * 0.085)
            + 0.26 * math.cos(x * 0.145 - y * 0.165)
            + 0.13 * math.sin(x * 0.34 - y * 0.29)
            + 0.07 * math.cos(x * 0.52 + y * 0.46)
        )
        v.co = Vector((x, y, z))
    for f in bm.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_l].uv = (lp.vert.co.x * 0.14, lp.vert.co.y * 0.14)
    me_o = bpy.data.meshes.new("Env_AtlanticOcean_Mesh")
    me_o.materials.append(mats["ocean_water_uv"])
    bm.to_mesh(me_o); bm.free()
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
        x, y = -180.0 + 500.0 * u, 118.0 + 210.0 * w
        ridge = max(0.0, math.sin(u * math.pi)) ** 1.25
        rise = max(0.0, (w - 0.14) / 0.86) ** 0.85
        undul = 0.55 + 0.30 * math.sin(x * 0.022 + 0.6) + 0.15 * math.cos(x * 0.068 - y * 0.045)
        v.co = Vector((x, y, -4.8 + (38.0 * ridge * rise * undul) + (2.4 * math.sin(x * 0.15) * math.cos(y * 0.12) * rise)))
    for f in bm_h.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
    me_h = bpy.data.meshes.new("Env_CoastalHeadland_Mesh")
    me_h.materials.append(mats["coastal_rock"])
    bm_h.to_mesh(me_h); bm_h.free()
    for p in me_h.polygons:
        p.use_smooth = True
    headland = _link(col, bpy.data.objects.new("Env_CoastalHeadland", me_h), root)
    return {"ocean": ocean, "headland": headland, "boulders": [], "zumwalt": None}


def _build_destroyer_deck(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Destroyer steel foredeck (`DECK_Z=0.00 m`) with painted Navy haze-grey steel hull & stealth superstructure."""
    dku, hg, gm = mats["deck_nonskid_uv"], mats["destroyer_hull_grey"], mats["turret_gunmetal"]
    yw, wh = mats["deck_stripe_yellow"], mats["deck_stripe_white"]
    for nm, b, mt, uvs, bw in (
        ("Env_Deck_AftMain", (-19.20, -6.80, -6.20, 10.60, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_FwdTurret", (-0.85, 9.60, -6.20, 10.60, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_FarBand", (-6.80, -0.85, 1.05, 10.60, -0.16, 0.0), dku, 0.22, 0.012),
        ("Env_Deck_CutRimFar", (-6.80, -0.85, 0.99, 1.06, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Deck_CutRimFwd", (-0.91, -0.84, -6.20, 1.05, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Deck_CutRimAft", (-6.81, -6.74, -6.20, 1.05, -0.16, 0.003), gm, 0.40, 0.004),
        ("Env_Hull_BowFreeboard", (9.20, 9.65, -6.20, 10.60, -3.60, -0.16), hg, 0.24, 0.02),
        ("Env_Hull_FarFreeboard", (-19.20, 9.65, 10.15, 10.65, -3.60, -0.16), hg, 0.24, 0.02),
        ("Env_Hull_AftFreeboard", (-19.40, -18.95, -6.20, 10.60, -3.60, -0.16), hg, 0.24, 0.02),
        ("Env_Hull_FwdNearSide", (-0.85, 9.60, -6.25, -5.85, -3.60, -0.16), hg, 0.24, 0.02),
        ("Env_Hull_AftNearSide", (-19.40, -6.80, -6.25, -5.85, -3.60, -0.16), hg, 0.24, 0.02),
        ("Env_Deck_FarCoaming", (-19.00, 9.40, 8.60, 9.10, 0.0, 0.72), hg, 0.26, 0.014),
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
    bus_br = _make_box(col, "Env_CapBay_BusBridge", (-3.78, -3.12, 0.068, 1.04, -0.158, -0.002), gm, root, uv_scale=0.35, bevel_w=0.006)
    SA.keyframe_visibility(bus_br, ((253, 474),), total_frames=C.TOTAL_FRAMES)
    return {"cutaway_hatch": hatch, "superstructure": sup}


def _build_capacitor_bay(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Below-deck 32-MJ capacitor bay with dark steel diamond-plate deck, authentic Navy pulsed-power cabinets & cable troughs."""
    import railgun_capbay as CAP

    bay = bpy.data.objects.new("Env_CapacitorBay_Root", None)
    _link(col, bay, root)
    st, fl, gm, ins = mats["cap_bay_steel"], mats["cap_bay_floor"], mats["turret_gunmetal"], mats["busbar_insulator"]

    for nm, b, mt, uvs in (
        ("Env_CapBay_Floor", (-7.10, 0.45, -1.72, 2.75, _CAP_FLOOR_Z - 0.14, _CAP_FLOOR_Z), fl, 0.42),
        ("Env_CapBay_LowerBulkhead", (-7.24, 0.56, -1.78, 2.86, -3.60, _CAP_FLOOR_Z - 0.14), ins, 0.22),
        ("Env_CapBay_WallFar", (-7.10, 0.45, 2.62, 2.86, -3.60, -0.12), st, 0.28),
        ("Env_CapBay_WallAft", (-7.24, -7.00, -1.78, 2.86, -3.60, -0.12), st, 0.28),
        ("Env_CapBay_WallFwd", (0.32, 0.56, -1.78, 2.86, -3.60, -0.12), st, 0.28),
        ("Env_CapBay_HeaderBeam", (-7.00, 0.40, 0.96, 1.14, -0.32, -0.14), gm, 0.35),
    ):
        _make_box(col, nm, b, mt, bay, uv_scale=uvs, bevel_w=0.008)
    for rx in (-6.4, -4.75, -3.05, -1.35, 0.05):
        _make_box(col, f"Env_CapBay_Rib_{int(rx * 10)}", (rx - 0.09, rx + 0.09, 2.38, 2.64, _CAP_FLOOR_Z, -0.16), gm, bay)

    cap_xs = (-5.65, -4.25, -2.85, -1.45)
    hv_det = CAP.build_capacitor_bay_interior(col, mats, bay, cap_xs, _CAP_FLOOR_Z)

    # Re-shade auxiliary switchgear cabinets in matte naval steel so ZERO white arcade panels remain!
    cab_bay, cab_m = _import_glb(col, "hv_control_cabinet.glb", "Env_HV_ControlCabinet_Bay", bay)
    cab_bay.location, cab_bay.rotation_euler = (-0.18, 2.02, _CAP_FLOOR_Z), Euler((0.0, 0.0, math.radians(-18.0)), "XYZ")
    for mo in cab_m:
        for i in range(len(mo.material_slots)):
            mo.data.materials[i] = mats["cap_bay_steel"]
    pbox_bay, pbox_m = _import_glb(col, "hv_power_box.glb", "Env_HV_PowerBox_Bay", bay)
    pbox_bay.location = (-2.05, 2.26, -1.35)
    for mo in pbox_m:
        for i in range(len(mo.material_slots)):
            mo.data.materials[i] = mats["cap_module_frame"]
    for idx, rx in enumerate((-4.20, -1.65), start=1):
        rack, _ = _import_glb(col, "hv_cable_rack.glb", f"Env_HV_CableRack_{idx}", bay)
        rack.location = (rx, 2.46, -1.05)

    for idx, lx in enumerate((-5.50, -3.65, -1.85, -0.35), start=1):
        _make_box(col, f"Env_CapBay_Lamp_{idx}", (lx - 0.14, lx + 0.14, 2.34, 2.52, -0.44, -0.30), mats["worklamp_glow"], bay)
    return {"cap_bay_root": bay, "cap_modules": hv_det[:4], "cap_hv_details": hv_det}


def _make_jersey_barrier(col: Any, name: str, loc: tuple[float, float, float], yaw_deg: float, mat: Any, parent: Any) -> Any:
    """Sharp-beveled weathered poured-concrete military Jersey barrier (authentic New Jersey profile, ZERO puffy marshmallows)."""
    bm = bmesh.new()
    # Cross-section in Y-Z plane (width 0.62m at base -> 55deg batter -> sloped upper wall -> 0.18m chamfered crown, height 1.06m)
    prof = ((-0.31, 0.0), (0.31, 0.0), (0.31, 0.10), (0.18, 0.34), (0.10, 1.06), (-0.10, 1.06), (-0.18, 0.34), (-0.31, 0.10))
    hl = 1.12
    v_f = [bm.verts.new((-hl, py, pz)) for py, pz in prof]
    v_b = [bm.verts.new((hl, py, pz)) for py, pz in prof]
    bm.faces.new(list(reversed(v_f)))
    bm.faces.new(v_b)
    n = len(prof)
    for i in range(n):
        jn = (i + 1) % n
        bm.faces.new((v_f[i], v_f[jn], v_b[jn], v_b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.010, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        fn = face.normal
        for lp in face.loops:
            p = lp.vert.co
            lp[uv_l].uv = (p.x * 0.45, p.z * 0.45) if abs(fn.y) >= max(abs(fn.x), abs(fn.z)) else (p.y * 0.45, p.z * 0.45)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = loc, Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(32.0)
    return _link(col, obj, parent)


def _build_target_barge(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Downrange proving-ground barge (`X=30.8..38.8m`): sharp-beveled Jersey barriers, concrete expansion joints & spall debris."""
    barge = bpy.data.objects.new("Env_TargetBarge_Root", None)
    _link(col, barge, root)
    _make_box(col, "Env_TargetBarge_Hull", (30.80, 38.80, -4.10, 4.80, -3.55, -0.18), mats["destroyer_hull_grey"], barge, uv_scale=0.22, bevel_w=0.025)
    _make_box(col, "Env_TargetBarge_Pad", (30.90, 38.70, -4.00, 4.70, -0.18, 0.0), mats["proving_concrete"], barge, uv_scale=0.32, bevel_w=0.015)
    _make_box(col, "Env_TargetBarge_WarnY", (31.20, 38.40, 1.55, 1.75, 0.0005, 0.004), mats["deck_stripe_yellow"], barge, uv_scale=0.30)
    # Recessed dark tar expansion joints gridded across concrete range pad
    for ex in (32.20, 34.10, 36.00, 37.60):
        _make_box(col, f"Env_TargetPad_JointX_{int(ex*10)}", (ex - 0.012, ex + 0.012, -3.95, 4.65, -0.002, 0.003), mats["busbar_insulator"], barge)
    for ey in (-2.00, 0.00, 2.00):
        _make_box(col, f"Env_TargetPad_JointY_{int(ey*10)}", (30.95, 38.65, ey - 0.012, ey + 0.012, -0.002, 0.003), mats["busbar_insulator"], barge)
    # Welded dark steel base skid beams beneath each RHA armor stand
    for idx, tx in enumerate(C.TARGET_PLATE_XS, start=1):
        _make_box(col, f"Env_TargetSkid_{idx}", (tx - 0.16, tx + 0.16, -1.04, 1.04, 0.0, 0.16), mats["muzzle_dark_clamp"], barge, uv_scale=0.45, bevel_w=0.006)
    # Sharp-beveled poured-concrete Jersey barriers strictly on +Y perimeter (ZERO marshmallows!)
    barriers = [
        _make_jersey_barrier(col, f"Env_ProvingBarrier_{idx}", (bx, by, C.DECK_Z), yaw, mats["proving_concrete"], barge)
        for idx, (bx, by, yaw) in enumerate(((32.05, 2.95, 0.0), (34.45, 3.05, 0.0), (36.85, 2.95, 0.0), (31.30, 1.55, 90.0)), start=1)
    ]
    # Scattered charred steel spall chunks & concrete chips on range pad below plates A-1/A-2/A-3
    for di, (dx, dy, sx, sy, sz, yaw) in enumerate((
        (33.75, -0.85, 0.09, 0.06, 0.032, 24.0), (34.45, -1.12, 0.11, 0.07, 0.038, -42.0),
        (35.15, -0.68, 0.08, 0.05, 0.026, 61.0), (35.42, -1.35, 0.13, 0.08, 0.040, 15.0),
        (33.20, -1.42, 0.07, 0.06, 0.028, -70.0), (34.85, -1.55, 0.10, 0.06, 0.030, 38.0),
        (35.75, -0.45, 0.09, 0.07, 0.035, -18.0), (34.12, -0.62, 0.07, 0.05, 0.025, 52.0),
    )):
        d_mat = mats["rha_charred_steel"] if di % 2 == 0 else mats["proving_concrete"]
        db = _make_box(col, f"Env_TargetPad_Debris_{di:02d}", (-sx, sx, -sy, sy, 0.0, sz), d_mat, barge, bevel_w=0.004)
        db.location, db.rotation_euler = (dx, dy, 0.002), Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
    return {"target_barge_root": barge, "barriers": barriers}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode C coastal proving ground, destroyer foredeck, 32-MJ capacitor bay & downrange target barge."""
    import railgun_lights as RLT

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
    out.update(RLT.build_lights(col, root))
    return out
