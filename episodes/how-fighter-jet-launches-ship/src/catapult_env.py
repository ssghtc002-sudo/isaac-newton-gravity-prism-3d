"""catapult_env.py — Mode C Sunlit Carrier Flight Deck, Sealed Bow Machinery Bay, Glossy Reflection Blocker & JBD Fill (Ep #16, <= 348 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import catapult_env_details as ED
import cc0_assets as cc0
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_WATERLINE_Z = -17.0
_FLOOR_Z = -1.42
_CARRIER_OX = C.TRACK_BOW_X - 166.50  # -75.06 m aligns CVN-78 bow (+166.5) to exact X=+91.44 m


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection: col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, uv_scale: float = 0.25, bevel_w: float = 0.0) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1)))
    if bevel_w > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        for lp in face.loops:
            p = lp.vert.co
            lp[uv_l].uv = ((p.x + cx) * uv_scale, (p.y + cy) * uv_scale) if abs(n.z) >= max(abs(n.x), abs(n.y)) else (((p.x + cx) * uv_scale, (p.z + cz) * uv_scale) if abs(n.y) >= abs(n.x) else ((p.y + cy) * uv_scale, (p.z + cz) * uv_scale))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _make_cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], rad: float, mat: Any, parent: Any = None, segs: int = 24, r1: float | None = None) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=(rad if r1 is None else r1), depth=max(1e-4, d.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    if d.length > 1e-6: obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _make_bow_prism(col: Any, name: str, x0: float, xt1: float, xb1: float, yt0: float, yt1: float, yb0: float, yb1: float, z0: float, z1: float, mat: Any, parent: Any) -> Any:
    bm = bmesh.new()
    pts = ((x0, -yb0, z0), (xb1, -yb1, z0), (xb1, yb1, z0), (x0, yb0, z0), (x0, -yt0, z1), (xt1, -yt1, z1), (xt1, yt1, z1), (x0, yt0, z1))
    vs = [bm.verts.new(p) for p in pts]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.05, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    es = obj.modifiers.new("Hull_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(38.0)
    return _link(col, obj, parent)


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = _link(col, bpy.data.objects.new(root_name, None), parent)
    root.empty_display_type = "PLAIN_AXES"
    imp_set = set(imported)
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True); continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set: obj.parent = root
    return root, [o for o in imported if o.name in bpy.data.objects and o.type == "MESH"]


def _setup_mode_c_world() -> Any:
    aid, exr = "kloofendal_48d_partly_cloudy_puresky", None
    for cand in ("kloofendal_48d_partly_cloudy_puresky", "kloppenheim_06_puresky"):
        for res in ("4k", "2k"):
            p = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{cand}_{res}.exr"
            if p.is_file() and p.stat().st_size > 0:
                aid, exr = cand, p; break
        if exr is not None: break
    try:
        return cc0.apply_hdri_world(aid, res="4k", strength=1.22, rot_z_deg=18.0, exr_path_override=exr)
    except Exception:  # noqa: BLE001
        w = bpy.context.scene.world or bpy.data.worlds.new("Catapult_ModeC_World")
        bpy.context.scene.world = w; w.use_nodes = True
        return w


def _build_ocean_and_wake(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=112, size=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        ux, uy = v.co.x, v.co.y
        x = 60.0 + math.copysign(160.0 * abs(ux) + 640.0 * (abs(ux) ** 3), ux)
        y = 30.0 + math.copysign(140.0 * abs(uy) + 560.0 * (abs(uy) ** 3), uy)
        v.co = Vector((x, y, _WATERLINE_Z + 0.84 * math.sin(x * 0.055 + y * 0.038) + 0.44 * math.cos(x * 0.13 - y * 0.095) + 0.24 * math.sin(x * 0.34 + y * 0.29)))
    for f in bm.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for lp in f.loops: lp[uv_l].uv = (lp.vert.co.x * 0.042, lp.vert.co.y * 0.042)
    me = bpy.data.meshes.new("Env_OceanSurface_Mesh")
    me.materials.append(mats["ocean_water_uv"])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ocean = bpy.data.objects.new("Env_OceanSurface", me)
    ocean.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = False
    ocean.visible_shadow = False
    _link(col, ocean, root)
    ocean.location = (0.0, 0.0, 0.0); ocean.keyframe_insert("location", frame=1)
    ocean.location = (-28.0, 2.4, 0.0); ocean.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(ocean, "LINEAR", data_paths=("location",))

    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=48, y_segments=28, size=1.0)
    uv_w = bm_w.loops.layers.uv.new("UVMap")
    for v in bm_w.verts:
        t = 0.5 * (v.co.x + 1.0)
        x = 56.0 + 42.0 * t
        half_w = 24.0 - 19.5 * (t ** 1.35)
        y = v.co.y * half_w
        bow_curl = 0.65 * math.exp(-((x - 87.5) / 6.5) ** 2) * (1.0 - min(1.0, abs(y) / 14.0))
        v.co = Vector((x, y, _WATERLINE_Z + 0.42 + bow_curl + 0.22 * math.sin(x * 0.24 + y * 0.22)))
    for f in bm_w.faces:
        if f.normal.z < 0.0: f.normal_flip()
        for lp in f.loops: lp[uv_w].uv = ((lp.vert.co.x - 56.0) / 42.0, (lp.vert.co.y + 24.0) / 48.0)
    me_w = bpy.data.meshes.new("Env_BowWakeFoam_Mesh")
    me_w.materials.append(mats["ocean_wake_foam"])
    bm_w.to_mesh(me_w); bm_w.free()
    for p in me_w.polygons: p.use_smooth = True
    wake = bpy.data.objects.new("Env_BowWakeFoam", me_w)
    wake.visible_shadow = False
    return {"ocean": ocean, "wake": _link(col, wake, root)}


def _build_carrier_hull_and_wingmen(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Import CVN-78 hull + darkened weathered steel bow hull (dropped below machinery floor Z=-1.60), CVN-73 island & F-14s."""
    cvn_root, cvn_meshes = _import_glb(col, "aircraft_carrier_cvn78.glb", "Env_Carrier_CVN78_Root", root)
    cvn_root.location, cvn_root.rotation_euler = (_CARRIER_OX, 0.0, -0.030), Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")
    bpy.context.view_layer.update()
    slot_map = {"Carrier_FlightDeck_NonSkid": mats["deck_nonskid_box"], "Carrier_Hull_Island_NavalGrey": mats["carrier_hull_grey"], "Carrier_LowerHull_AntiFoulingRed": mats["carrier_hull_red"]}
    for m_obj in cvn_meshes:
        for i, sl in enumerate(m_obj.material_slots):
            if sl.name in slot_map: m_obj.data.materials[i] = slot_map[sl.name]
        mw, rot3 = m_obj.matrix_world, m_obj.matrix_world.to_3x3()
        bm = bmesh.new(); bm.from_mesh(m_obj.data)
        kill = [
            f for f in bm.faces
            if (lambda c, nz: c.z > 0.65
                or (nz > 0.65 and -28.0 <= c.x <= 92.4 and -13.5 <= c.y <= 13.5 and -1.65 <= c.z <= 0.45)
                or (-8.5 <= c.x <= 92.4 and -8.5 <= c.y <= 3.0 and -1.65 <= c.z <= 0.45))(mw @ f.calc_center_median(), abs((rot3 @ f.normal).normalized().z))
        ]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            bm.to_mesh(m_obj.data); m_obj.data.update()
        bm.free()
    # Bow hull top strictly at _FLOOR_Z - 0.18 (-1.60m) so it NEVER bleeds smooth-normal streaks through machinery-room floor!
    _make_bow_prism(col, "Env_BowHull_NavalGrey", 65.0, 91.42, 88.20, 13.4, 11.4, 10.6, 2.0, -13.6, _FLOOR_Z - 0.18, mats["carrier_hull_grey"], root)
    _make_bow_prism(col, "Env_BowHull_WaterlineRed", 65.0, 88.20, 86.80, 10.6, 2.0, 9.4, 1.2, -17.5, -13.6, mats["carrier_hull_red"], root)
    _make_box(col, "Env_BowHull_SideR", (65.0, 91.42, -13.4, -7.85, _FLOOR_Z - 0.18, -0.14), mats["carrier_hull_grey"], root, uv_scale=0.16)
    _make_box(col, "Env_BowHull_SideL", (65.0, 91.42, 2.86, 13.4, _FLOOR_Z - 0.18, -0.14), mats["carrier_hull_grey"], root, uv_scale=0.16)
    for si, sz in enumerate((-3.2, -6.8, -10.4), start=1):
        _make_box(col, f"Env_BowHull_StrakeR_{si}", (66.0, 89.2 - si * 0.6, -12.6 + si * 0.4, -12.2 + si * 0.4, sz - 0.14, sz + 0.14), mats["trough_bulkhead"], root, bevel_w=0.02)
    _make_cyl(col, "Env_BowHull_HawsepipeR", (84.8, -12.5, -4.6), (84.8, -11.4, -4.6), 0.72, mats["trough_bulkhead"], root, segs=24, r1=0.58)
    _make_cyl(col, "Env_BowHull_HawseRimR", (84.8, -12.62, -4.6), (84.8, -12.38, -4.6), 0.86, mats["island_radar_panel"], root, segs=24)
    _make_box(col, "Env_BowHull_AnchorFlukeR", (84.2, 85.4, -12.82, -12.48, -6.2, -4.9), mats["jbd_scorch_steel"], root, bevel_w=0.04)

    isl_root = ED.build_island_superstructure(col, mats, root, _make_box, _make_cyl, _import_glb)
    wingmen = ED.build_parked_wingmen(col, mats, root, _import_glb)
    ED.build_deck_padeyes(col, mats, root)
    ED.build_deck_speed_markers(col, mats, root)
    return {"carrier_root": cvn_root, "island_root": isl_root, "wingmen": wingmen}


def _make_stencil_text(col: Any, name: str, text: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], size: float, mat: Any, parent: Any) -> Any:
    cd = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    cd.body, cd.size, cd.extrude, cd.align_x, cd.align_y, cd.space_character = text, size, 0.0025, "CENTER", "CENTER", 1.06
    obj = bpy.data.objects.new(name, cd)
    obj.location, obj.rotation_euler = loc, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    obj.data.materials.append(mat)
    return _link(col, obj, parent)


def _build_hero_deck_and_stripes(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """UV-mapped matte dark non-skid hero flight deck (`Z=0.0`), recessed cutaway lips & weathered dark steel bow cover."""
    dk, st_c, sh_m, bh = mats["deck_nonskid_uv"], mats["cutaway_section_steel"], mats["shuttle_forged_steel"], mats["trough_bulkhead"]
    yw, wh, rd, hull_m = mats["deck_stripe_yellow"], mats["deck_stripe_white"], mats["deck_stripe_red"], mats["carrier_hull_grey"]
    static_boxes = (
        ("Env_HeroDeck_Aft", (-28.0, -4.5, -13.5, 13.5, -0.14, 0.0), dk, 0.16, 0.0),
        ("Env_HeroDeck_NearOuter", (-4.5, 91.44, -13.5, -4.20, -0.14, 0.0), dk, 0.16, 0.0),
        ("Env_HeroDeck_FarOuter", (-4.5, 91.44, 1.08, 13.5, -0.14, 0.0), dk, 0.16, 0.0),
        ("Env_Deck_CoverFar", (-4.5, 22.5, 0.20, 1.08, -0.22, 0.0), dk, 0.16, 0.012),
        ("Env_Deck_CutFaceFar", (-4.5, 22.5, 0.18, 0.22, -0.22, -0.04), mats["deck_cutface_steel"], 0.25, 0.006),
        ("Env_Deck_CoverLipL", (-3.5, 22.5, 0.185, 0.285, -0.048, 0.0015), sh_m, 0.25, 0.004),
        ("Env_HeroDeck_MidNear", (22.5, 86.78, -4.20, -0.20, -0.14, 0.0), dk, 0.16, 0.012),
        ("Env_HeroDeck_MidFar", (22.5, 86.8, 0.20, 1.08, -0.14, 0.0), dk, 0.16, 0.012),
        ("Env_HeroDeck_BowFar", (86.8, 91.44, 0.20, 1.08, -0.22, 0.0), dk, 0.16, 0.012),
        # Dark riveted steel fascia wrapping bow deck overhang so f=1868 has ZERO floating concrete slab!
        ("Env_HeroDeck_BowEdgeFascia", (86.76, 91.50, 0.16, 0.24, -0.28, -0.004), bh, 0.30, 0.008),
        ("Env_HeroDeck_BowEdgeLip", (86.76, 91.50, 0.16, 1.12, -0.30, -0.22), bh, 0.30, 0.006),
        ("Env_HeroDeck_CutRimFar", (-4.5, 91.44, 1.02, 1.08, -0.22, -0.002), st_c, 0.25, 0.004),
        ("Env_HeroDeck_SlotLipL", (22.5, 86.62, 0.185, 0.285, -0.048, 0.0015), sh_m, 0.25, 0.004),
        ("Env_HeroDeck_SlotLipR", (22.5, 86.62, -0.285, -0.185, -0.048, 0.0015), sh_m, 0.25, 0.004),
        ("Env_Stripe_FarYellow", (-18.0, 90.6, 1.12, 1.28, 0.0005, 0.0035), yw, 0.25, 0.0),
        ("Env_Stripe_MidNearYellow", (22.5, 86.6, -1.28, -1.12, 0.0005, 0.0035), yw, 0.25, 0.0),
        ("Env_Stripe_FarWhite", (-18.0, 90.6, 2.85, 3.02, 0.0005, 0.0035), wh, 0.25, 0.0),
        ("Env_Stripe_JbdRedL", (-19.2, -13.4, 5.55, 5.75, 0.0005, 0.0035), rd, 0.25, 0.0),
        ("Env_Stripe_JbdRedR", (-19.2, -13.4, -5.75, -5.55, 0.0005, 0.0035), rd, 0.25, 0.0),
        ("Env_Stripe_BowFoul", (90.55, 90.85, 1.10, 12.5, 0.0005, 0.0035), yw, 0.25, 0.0),
    )
    for nm, b, mt, uvs, bvw in static_boxes:
        _make_box(col, nm, b, mt, root, uv_scale=uvs, bevel_w=bvw)

    cover = _link(col, bpy.data.objects.new("Env_Deck_CutawayCover_Root", None), root)
    for nm, b, mt, uvs, bvw in (
        ("Env_Deck_CoverNear", (-4.5, 22.5, -4.20, -0.20, -0.14, 0.0), dk, 0.16, 0.012),
        ("Env_Deck_CoverLipR", (-3.5, 22.5, -0.285, -0.185, -0.048, 0.0015), sh_m, 0.25, 0.004),
        ("Env_Deck_TrackWellFloorL", (-3.5, 22.5, 0.042, 0.195, -0.050, -0.026), st_c, 0.25, 0.002),
        ("Env_Deck_TrackWellFloorR", (-3.5, 22.5, -0.195, -0.042, -0.050, -0.026), st_c, 0.25, 0.002),
        ("Env_Stripe_CoverNearYellow", (-4.5, 22.5, -1.28, -1.12, 0.0005, 0.0035), yw, 0.25, 0.0),
    ):
        _make_box(col, nm, b, mt, cover, uv_scale=uvs, bevel_w=bvw)
    _make_stencil_text(col, "Env_Brand_DeckStencil", C.BRAND_MARK, C.BRAND_POS, (0.0, 0.0, 0.0), 0.132, mats["stencil_brand"], cover)
    for obj in [cover, *cover.children_recursive]:
        SA.keyframe_visibility(obj, ((1, C.EV["cutaway_dive"] - 1), (1391, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    # 100% SEAL BOW CUTAWAY FOR f<=1810 and f>=1911 with weathered dark steel plating & gunmetal bow catwalk (zero pale beige wood in 1955!)
    bow_cov = _make_box(col, "Env_Bow_CutawayCover", (86.8, 91.44, -4.20, -0.14, -0.14, 0.0), dk, root, uv_scale=0.16, bevel_w=0.012)
    bow_seal_parts = [bow_cov]
    for nm, b, mt, uvs, bvw in (
        ("Env_Bow_CoverLipR", (86.8, 91.44, -0.22, -0.12, -0.05, 0.001), sh_m, 0.25, 0.0),
        ("Env_Bow_EdgeCoaming", (91.32, 91.50, -11.40, 11.40, -0.24, 0.02), bh, 0.25, 0.008),
        ("Env_Stripe_BowCoverNearYellow", (86.6, 90.8, -1.28, -1.12, 0.0005, 0.0035), yw, 0.25, 0.0),
        ("Env_Bow_HullSealSide", (86.5, 91.44, -7.85, -4.16, _FLOOR_Z - 0.18, -0.12), hull_m, 0.16, 0.0),
        ("Env_Bow_HullSealFront", (91.32, 91.50, -7.85, 2.90, _FLOOR_Z - 0.18, -0.12), bh, 0.16, 0.0),
        ("Env_Bow_Catwalk", (91.44, 92.26, -11.40, 11.40, -0.95, -0.78), bh, 0.25, 0.01),
        ("Env_Bow_SafetyNetRail", (92.18, 92.28, -11.40, 11.40, -0.42, -0.34), mats["island_window_frame"], 0.25, 0.0),
    ):
        bow_seal_parts.append(_make_box(col, nm, b, mt, root, uv_scale=uvs, bevel_w=bvw))
    for bi, by in enumerate((-10.5, -8.0, -5.5, -3.0, -0.5, 2.0, 4.5, 7.0, 9.5), start=1):
        bow_seal_parts.append(_make_box(col, f"Env_Bow_CatwalkStanchion_{bi}", (92.16, 92.28, by - 0.05, by + 0.05, -0.82, -0.34), mats["island_window_frame"], root))
        bow_seal_parts.append(_make_cyl(col, f"Env_Bow_CatwalkBracket_{bi}", (91.32, by, -1.68), (92.18, by, -0.88), 0.065, bh, root, segs=12))
    for obj in bow_seal_parts:
        SA.keyframe_visibility(obj, ((1, 1810), (1911, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    return {"cutaway_cover": cover, "bow_cutaway_cover": bow_cov}


def _build_below_deck_gallery(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Enclosed below-deck C-13 gallery + full-width diamond-plate floor + riveted bow hull enclosure + glossy reflection blockers."""
    gal = _link(col, bpy.data.objects.new("Env_BelowDeck_Gallery_Root", None), root)
    bh, cw, st_c = mats["trough_bulkhead"], mats["trough_catwalk_grate"], mats["cutaway_section_steel"]
    for nm, b, mt, uvs, bvw in (
        # Continuous flat-normal UV-mapped dark diamond-plate floor across ENTIRE bay (Y=-8.2..+2.9, X=-8.0..92.6 -> ZERO void or stretched streaks in 1868!)
        ("Env_Gal_Floor", (-8.0, 92.60, -8.20, 2.90, _FLOOR_Z - 0.16, _FLOOR_Z), cw, 0.55, 0.0),
        ("Env_Gal_WallFar", (-8.0, 92.20, 2.65, 2.92, _FLOOR_Z, -0.04), bh, 0.25, 0.0),
        ("Env_Gal_WallRear", (-8.0, 92.20, -8.20, -7.85, _FLOOR_Z, -0.04), bh, 0.25, 0.0),
        ("Env_Gal_WallAft", (-8.20, -7.95, -7.85, 2.75, _FLOOR_Z, -0.04), bh, 0.25, 0.0),
        ("Env_Gal_CeilingFar", (-8.0, 92.20, 1.121, 2.75, -0.22, -0.04), bh, 0.25, 0.0),
        ("Env_Gal_CutBevelBeam", (-4.5, 91.50, 1.02, 1.12, -0.22, -0.04), st_c, 0.25, 0.008),
        # Thick riveted carrier bow hull plating & structural bulkheads framing water-brake bay (1868)
        ("Env_Gal_BowBulkheadNear", (86.58, 86.82, -7.85, -0.78, _FLOOR_Z, -0.04), bh, 0.25, 0.012),
        ("Env_Gal_BowBulkheadFar", (86.58, 86.82, 0.78, 2.68, _FLOOR_Z, -0.04), bh, 0.25, 0.012),
        ("Env_Gal_BowBulkheadTop", (86.58, 86.82, -0.82, 0.82, -0.44, -0.04), bh, 0.25, 0.012),
        ("Env_Gal_BowBulkheadBot", (86.58, 86.82, -0.82, 0.82, _FLOOR_Z, -1.16), bh, 0.25, 0.012),
        ("Env_Gal_BowCutFaceAft", (86.76, 86.88, -4.22, -0.14, -0.24, -0.01), st_c, 0.25, 0.010),
        ("Env_Gal_BowFwdHullPlate", (91.56, 92.18, -7.85, 2.90, _FLOOR_Z, -0.22), bh, 0.25, 0.012),
        ("Env_Gal_BowFwdCoaming", (91.42, 92.22, -7.85, 2.90, -0.28, -0.18), st_c, 0.25, 0.008),
    ):
        _make_box(col, nm, b, mt, gal, uv_scale=uvs, bevel_w=bvw)
    for gx in (87.4, 88.6, 89.8, 91.0):
        _make_box(col, f"Env_Gal_BowDeckGusset_{int(gx*10)}", (gx - 0.08, gx + 0.08, 0.85, 2.65, -0.56, -0.20), bh, gal, bevel_w=0.008)
    # Glossy-only industrial machinery-bay reflection blocker (kills blue sky reflections in chrome pistons 0960/1192 & lance 1868!)
    for rnm, rb in (("Env_Trough_ReflCeilBreech", (-6.0, 24.0, -5.8, 1.4, -0.06, 0.02)), ("Env_Trough_ReflWallBreech", (-6.0, 24.0, -5.6, -5.4, _FLOOR_Z, 0.60)), ("Env_Trough_ReflCeilBow", (84.0, 92.4, -5.8, 1.4, -0.06, 0.02)), ("Env_Trough_ReflWallBow", (84.0, 92.4, -5.6, -5.4, _FLOOR_Z, 0.60))):
        rb_o = _make_box(col, rnm, rb, bh, gal, uv_scale=0.30)
        rb_o.visible_camera = rb_o.visible_shadow = False; rb_o.visible_glossy = rb_o.visible_diffuse = True
        SA.keyframe_visibility(rb_o, ((786, 1390), (1811, 1910)), total_frames=C.TOTAL_FRAMES)
    ED.build_gallery_machinery(col, mats, gal, _FLOOR_Z, _make_box, _make_cyl, _import_glb, _make_stencil_text)
    return {"gallery_root": gal}


def _add_area(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any, *, visible_glossy: bool = True, visible_diffuse: bool = True) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y, ld.spread = float(energy), color, "RECTANGLE", float(sx), float(sy), math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_glossy, obj.visible_diffuse = bool(visible_glossy), bool(visible_diffuse)
    return _link(col, obj, parent)


def _build_lights(col: Any, root: Any) -> dict[str, Any]:
    lroot = _link(col, bpy.data.objects.new("Env_Lights_Root", None), root)
    sun_d = bpy.data.lights.new("Env_Sun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 5.2, (1.0, 0.97, 0.91), math.radians(0.62)
    sun = _link(col, bpy.data.objects.new("Env_Sun_Key", sun_d), lroot)
    sun.rotation_euler = Euler((math.radians(52.0), 0.0, math.radians(38.0)), "XYZ")
    _add_area(col, "Env_Deck_SkyFill_Start", (-4.0, -14.0, 6.5), (-3.0, 0.0, 1.2), 1850.0, (0.78, 0.89, 1.0), 14.0, 5.0, 112.0, lroot, visible_glossy=False)
    _add_area(col, "Env_Deck_SkyFill_Bow", (86.0, -14.0, 6.0), (90.0, 0.0, 1.2), 1650.0, (0.78, 0.89, 1.0), 12.0, 5.0, 112.0, lroot, visible_glossy=False)
    _add_area(col, "Env_JBD_RearSkyBounce", (-26.2, -9.2, 3.8), (-18.4, 0.0, 1.30), 3200.0, (0.74, 0.88, 1.0), 10.0, 4.5, 105.0, lroot, visible_glossy=False)
    _add_area(col, "Env_Deck_JetSpecRim", (2.5, -17.5, 4.4), (-4.5, 0.0, 1.75), 2400.0, (0.86, 0.94, 1.0), 16.0, 2.2, 68.0, lroot, visible_glossy=True, visible_diffuse=False)
    for i, lx in enumerate((-2.4, 1.6, 6.2, 11.5, 17.0, 88.0, 90.2), start=1):
        _add_area(col, f"Env_Trough_WarmLamp_{i}", (lx, 2.02, -0.32), (lx, 0.0, -0.82), 620.0, (1.0, 0.80, 0.52), 1.05, 0.24, 64.0, lroot, visible_glossy=True)
    _add_area(col, "Env_Trough_SteamBacklight", (-1.05, 1.28, -0.80), (-1.05, -0.42, -0.82), 920.0, (0.88, 0.96, 1.0), 2.3, 0.48, 74.0, lroot, visible_glossy=True)
    _add_area(col, "Env_Trough_WaterBrakeKey", (89.30, -2.10, -0.18), (90.15, -0.42, -0.82), 520.0, (0.94, 0.98, 1.0), 2.2, 0.18, 52.0, lroot, visible_glossy=False)
    _add_area(col, "Env_Trough_WaterBrakeBack", (90.05, 0.32, -0.52), (90.05, -0.42, -0.82), 1650.0, (0.02, 0.54, 1.0), 2.2, 0.30, 72.0, lroot, visible_glossy=False)
    for i, lx in enumerate((-1.2, 2.4, 8.8, 15.6, 89.4), start=1):
        _add_area(col, f"Env_Trough_CoolRim_{i}", (lx, -2.55, -0.26), (lx + 0.35, 0.0, -0.82), 260.0, (0.74, 0.89, 1.0), 2.2, 0.30, 56.0, lroot, visible_glossy=True)
    for i, lx in enumerate((-0.4, 6.0, 13.5, 89.2), start=1):
        _add_area(col, f"Env_Trough_SpecRake_{i}", (lx, -1.85, -0.44), (lx + 0.45, 0.0, -0.82), 480.0, (0.88, 0.95, 1.0), 2.4, 0.14, 46.0, lroot, visible_glossy=True, visible_diffuse=False)
    return {"lights_root": lroot, "sun": sun}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode C carrier flight deck, ocean horizon, CVN-73 island, sealed bow machinery room & JBD shadow lift."""
    world = _setup_mode_c_world()
    root = _link(col, (local_roots or {}).get("env") or bpy.data.objects.new("Env_CarrierWorld_Root", None))
    if local_roots is not None: local_roots.setdefault("env", root)
    out: dict[str, Any] = {"world": world, "env_root": root}
    for fn in (_build_ocean_and_wake, _build_carrier_hull_and_wingmen, _build_hero_deck_and_stripes, _build_below_deck_gallery):
        out.update(fn(col, mats, root))
    out.update(_build_lights(col, root))
    return out
