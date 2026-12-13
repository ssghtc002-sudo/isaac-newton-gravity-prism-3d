"""hero_warship.py — Intact Elastic-Flexing Arleigh Burke DDG (f<1704) + Buckled Snap Halves (<= 305 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_warship_snap as SNAP  # noqa: E402
import studio_animation as SA  # noqa: E402
import torpedo_contract as C  # noqa: E402

ASSETS_DIR = _EP_SRC.parent / "assets"
DESTROYER_GLB = ASSETS_DIR / "destroyer_hull_real.glb"
PROPELLER_GLB = ASSETS_DIR / "marine_propeller_real.glb"

# P0-1: Lower ship so red antifouling band sits cleanly below Z=0.0m sea plane
HULL_Z_SHIFT = -10.28
KEEL_PIVOT_Z = -7.15
WIN_X0, WIN_X1 = -9.60, 9.60
WIN_Z0, WIN_Z1 = 0.48, 3.88  # Relative to KEEL_PIVOT_Z (world Z = -5.77 .. -2.37m)


def _import_glb_first_mesh(glb_path: Path, col: Any) -> Any:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes: list[Any] = []
    for o in [obj for obj in bpy.data.objects if obj not in before]:
        if o.type == "MESH":
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
            meshes.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    if not meshes:
        raise RuntimeError(f"No mesh found in {glb_path}")
    return meshes[0]


def _assign_waterline_materials(bm: Any) -> None:
    """Planar-bisect hull at Z=-0.60m and Z=+0.30m for razor-straight naval boot-top waterline band."""
    boot_lo = -0.60 - KEEL_PIVOT_Z
    boot_hi = 0.30 - KEEL_PIVOT_Z
    for plane_z in (boot_lo, boot_hi):
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(
            bm, geom=geom, plane_co=(0.0, 0.0, plane_z), plane_no=(0.0, 0.0, 1.0),
            clear_inner=False, clear_outer=False,
        )
    for f in bm.faces:
        cz = f.calc_center_median().z
        f.material_index = 1 if cz < boot_lo else (2 if cz <= boot_hi else 0)


def _add_elastic_flex_shape_keys(obj: Any, buckle_amp: float = 1.0, sill_crimp: bool = False) -> tuple[Any, Any, Any]:
    """Add smooth `HogArch` (+3.40m), C2 V-bend `SagWhip` (-3.80m, 9.5deg), and pre-snap `YieldCrease` buckling at X=0."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_hog = obj.shape_key_add(name="HogArch", from_mix=False)
    sk_sag = obj.shape_key_add(name="SagWhip", from_mix=False)
    sk_cr = obj.shape_key_add(name="YieldCrease", from_mix=False)
    r_hinge, v_tan = 5.5, math.tan(math.radians(9.5))
    for idx, v in enumerate(obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        g = math.exp(-((x / 32.0) ** 2))
        dz_h = 3.40 * g - 1.35 * (1.0 - g)
        slope_h = -(3.40 + 1.35) * (2.0 * x / (32.0 * 32.0)) * g
        sk_hog.data[idx].co = Vector((x - z * slope_h * 0.55, y, z + dz_h))
        dist_h = math.hypot(x, r_hinge)
        dz_s = -3.80 + (dist_h - r_hinge) * v_tan
        slope_s = (x / dist_h) * v_tan
        sk_sag.data[idx].co = Vector((x - z * slope_s * 0.62, y, z + dz_s))
        # Localized structural steel buckling crease/kink right at X=0 (amplified on internal 3D I-beams!)
        cw = math.exp(-((x / 1.75) ** 2)) * C.clamp(1.0 - max(0.0, z - 7.5) / 5.5, 0.0, 1.0) * buckle_amp
        wrinkle = 0.24 * math.sin(z * 1.85 + x * 1.4) + 0.14 * math.cos(z * 3.1)
        in_y = -math.copysign(0.42 * cw * (0.65 + 0.35 * math.sin(z * 2.2)), y) if abs(y) > 0.2 else 0.0
        dz_cr = -(0.48 - wrinkle) * cw
        if sill_crimp and z < 1.55 and abs(x) < 3.6:
            # V2.5 (1700): Crisp V-buckle & downward keel sill kink at bottom edge of cutaway bay (ONLY on cutaway meshes!)
            sw = math.exp(-((x / 1.95) ** 2)) * C.clamp(1.0 - max(0.0, z - 0.90) / 0.68, 0.0, 1.0)
            dz_cr += (-0.82 + 0.42 * min(1.0, abs(x) / 1.65)) * sw
            in_y += 0.34 * sw
        sk_cr.data[idx].co = Vector((x + 0.18 * cw * math.sin(z * 2.4), y + in_y, z + dz_cr))
    return sk_hog, sk_sag, sk_cr


def _build_keel_spine_bm(x_lo: float, x_hi: float) -> Any:
    """Build interior steel I-beam keel girder strictly inside red hull (Y=0, sy<=1.8, Z=1.8..3.6)."""
    bm_beam = bmesh.new()
    span, x_ctr = x_hi - x_lo, 0.5 * (x_lo + x_hi)
    for zc, sy, sz in ((1.96, 1.64, 0.28), (3.44, 1.64, 0.28), (2.70, 0.36, 1.38), (2.70, 0.88, 0.22)):
        SNAP.add_box(bm_beam, (x_ctr, 0.0, zc), (span, sy, sz))
    k = math.ceil(x_lo / 1.25) * 1.25
    while k <= x_hi + 0.05:
        if abs(k) > 0.30:
            SNAP.add_box(bm_beam, (k, 0.0, 2.70), (0.22, 1.72, 1.72))
        k += 1.25
    SNAP.add_box(bm_beam, (x_ctr, 0.38, 2.70), (span + 0.1, 0.28, 1.76))
    return bm_beam


def _build_cutaway_hull(src_mesh: Any, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """V2.5 (1700): Wide hero-scale CNC cutaway bay with subdivided V-buckling bottom keel sill & beveled solid armor rim."""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    x0, x1, z0, z1 = -8.20, 8.20, 0.72, 8.10
    for plane_co, plane_no in (
        ((x0, 0.0, 0.0), (1.0, 0.0, 0.0)), ((x1, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.0, 0.0, z0), (0.0, 0.0, 1.0)), ((0.0, 0.0, z1), (0.0, 0.0, 1.0)),
    ):
        bmesh.ops.bisect_plane(
            bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
            plane_co=plane_co, plane_no=plane_no, clear_inner=False, clear_outer=False,
        )
    to_del = [
        f for f in bm.faces
        if (x0 + 0.02 < f.calc_center_median().x < x1 - 0.02)
        and (z0 + 0.02 < f.calc_center_median().z < z1 - 0.02)
        and (f.calc_center_median().y < -0.45)
    ]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")

    # Subdivide bottom cutaway sill edges so YieldCrease V-buckles & crimps the lower keel edge cleanly!
    sill_edges = [
        e for e in bm.edges
        if all((x0 - 0.14 <= v.co.x <= x1 + 0.14) and (abs(v.co.z - z0) < 0.35) and (v.co.y < -0.45) for v in e.verts)
        and e.calc_length() > 0.70
    ]
    if sill_edges:
        bmesh.ops.subdivide_edges(bm, edges=sill_edges, cuts=3, use_grid_fill=False)

    # 2-step beveled inward extrusion ONLY on cutaway window rim loop for crisp solid CNC steel armor thickness
    rim_edges = [
        e for e in bm.edges
        if e.is_boundary
        and all((x0 - 0.14 <= v.co.x <= x1 + 0.14) and (z0 - 0.14 <= v.co.z <= z1 + 0.14) and (v.co.y < -0.55) for v in e.verts)
    ]
    if rim_edges:
        cx_m, cz_m = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        ret1 = bmesh.ops.extrude_edge_only(bm, edges=rim_edges)
        ev1 = [g for g in ret1["geom"] if isinstance(g, bmesh.types.BMVert)]
        ee1 = [g for g in ret1["geom"] if isinstance(g, bmesh.types.BMEdge) and g.is_boundary]
        for v in ev1:
            v.co.y += 0.09
            v.co.x += math.copysign(0.06, cx_m - v.co.x) if abs(v.co.x - cx_m) > 1.0 else 0.0
            v.co.z += math.copysign(0.06, cz_m - v.co.z) if abs(v.co.z - cz_m) > 1.0 else 0.0
        for f in [g for g in ret1["geom"] if isinstance(g, bmesh.types.BMFace)]:
            f.material_index = 3
        if ee1:
            ret2 = bmesh.ops.extrude_edge_only(bm, edges=ee1)
            for v in [g for g in ret2["geom"] if isinstance(g, bmesh.types.BMVert)]:
                v.co.y += 0.34
            for f in [g for g in ret2["geom"] if isinstance(g, bmesh.types.BMFace)]:
                f.material_index = 3

    return SNAP.create_bmesh_obj(
        "Destroyer_Intact_Cutaway", bm,
        [mats["hull_grey"], mats["hull_red_antifoul"], mats["hull_boottop"], mats["keel_steel"]],
        col, parent, edge_split=True,
    )


def _build_split_half(src_mesh: Any, name: str, keep_bow: bool, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """V2.5 (1740/1840): Subdivide & buckle ONLY hull below weather deck (z<12.2) — keeps antenna mast & superstructure 100% rigid!"""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_inner=keep_bow, clear_outer=(not keep_bow))
    # Subdivide ONLY hull-side edges below main deck (z < 12.2m) — NEVER touch upper superstructure or needle antenna mast!
    near_edges = [e for e in bm.edges if any(abs(v.co.x) < 8.5 for v in e.verts) and all(v.co.z < 12.2 for v in e.verts) and e.calc_length() > 1.6]
    if near_edges:
        bmesh.ops.subdivide_edges(bm, edges=near_edges, cuts=2, use_grid_fill=False)
    SNAP.buckle_fracture_seam(bm, +1.0 if keep_bow else -1.0)
    return SNAP.create_bmesh_obj(
        name, bm, [mats["hull_grey"], mats["hull_red_antifoul"], mats["hull_boottop"]],
        col, parent, edge_split=True, split_sharp_bmesh=True,
    )


def _build_stern_propellers(col: Any, mats: dict[str, Any], parent: Any, tag: str, shared_mesh: Any = None) -> tuple[list[Any], Any]:
    props: list[Any] = []
    if shared_mesh is None:
        p0 = _import_glb_first_mesh(PROPELLER_GLB, col)
        p0.data.transform(Matrix.Rotation(math.pi * 0.5, 4, "Y") @ p0.matrix_world)
        p0.matrix_world = Matrix.Identity(4)
        p0.data.update()
        for poly in p0.data.polygons:
            poly.use_smooth = True
        if len(p0.data.materials) == 0:
            p0.data.materials.append(mats["bronze_prop"])
        else:
            p0.data.materials[0] = mats["bronze_prop"]
        shared_mesh = p0.data
        bpy.data.objects.remove(p0, do_unlink=True)
    for idx, py in enumerate((-4.1, 4.1)):
        p_obj = bpy.data.objects.new(f"Destroyer_Screw_{tag}_{'Stbd' if idx == 0 else 'Port'}", shared_mesh)
        p_obj.parent, p_obj.location = parent, Vector((-60.5, py, -0.35))
        col.objects.link(p_obj)
        props.append(p_obj)
    return props, shared_mesh


def build_hero_warship(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build intact continuous elastic-flexing DDG (f<1620), 3D internal steel girder cutaway (f=1620..1703) & snapped halves (f>=1704)."""
    ship_root = local_roots.get("ship") or bpy.data.objects.new("Warship_Root", None)
    if ship_root.name not in col.objects:
        col.objects.link(ship_root)
    local_roots["ship"] = ship_root
    ship_root.hide_render = ship_root.hide_viewport = False

    intact_root = bpy.data.objects.new("Ship_Intact_Root", None)
    bow_root = bpy.data.objects.new("Ship_Bow_Root", None)
    stern_root = bpy.data.objects.new("Ship_Stern_Root", None)
    for r in (intact_root, bow_root, stern_root):
        r.parent, r.location = ship_root, Vector((0.0, 0.0, KEEL_PIVOT_Z))
        col.objects.link(r)

    raw_ship = _import_glb_first_mesh(DESTROYER_GLB, col)
    raw_ship.data.transform(Matrix.Translation((0.0, 0.0, HULL_Z_SHIFT - KEEL_PIVOT_Z)) @ Matrix.Rotation(math.pi, 4, "Z") @ raw_ship.matrix_world)
    raw_ship.matrix_world = Matrix.Identity(4)
    raw_ship.data.update()

    bm_int = bmesh.new()
    bm_int.from_mesh(raw_ship.data)
    _assign_waterline_materials(bm_int)
    stray = [f for f in bm_int.faces if -3.0 < f.calc_center_median().x < 3.0 and f.calc_center_median().z > 12.8]
    if stray:
        bmesh.ops.delete(bm_int, geom=stray, context="FACES")
    bm_int.to_mesh(raw_ship.data)
    intact_hull = SNAP.create_bmesh_obj("Destroyer_Intact_Hull", bm_int, [mats["hull_grey"], mats["hull_red_antifoul"], mats["hull_boottop"]], col, intact_root, edge_split=True)
    hog_h, sag_h, cr_h = _add_elastic_flex_shape_keys(intact_hull)

    # Authentic 3D internal steel keel/girder stress cutaway (f=1620..1703, contoured flush inside curved hull!)
    cutaway_hull = _build_cutaway_hull(raw_ship.data, mats, col, intact_root)
    hog_c, sag_c, cr_c = _add_elastic_flex_shape_keys(cutaway_hull, buckle_amp=1.35, sill_crimp=True)
    cut_chamber, cut_girders = SNAP.build_internal_cutaway_girders(mats, col, intact_root)
    hog_ch, sag_ch, cr_ch = _add_elastic_flex_shape_keys(cut_chamber, buckle_amp=1.85, sill_crimp=True)
    hog_g, sag_g, cr_g = _add_elastic_flex_shape_keys(cut_girders, buckle_amp=1.85, sill_crimp=True)
    intact_screws, prop_mesh = _build_stern_propellers(col, mats, intact_root, "Intact")

    # 2. Fractured Bow & Stern Halves (f = 1704..1920) with asymmetric torn steel plates & mangled I-beams
    bow_hull = _build_split_half(raw_ship.data, "Destroyer_Bow_Hull", True, mats, col, bow_root)
    stern_hull = _build_split_half(raw_ship.data, "Destroyer_Stern_Hull", False, mats, col, stern_root)
    raw_mesh = raw_ship.data
    bpy.data.objects.remove(raw_ship, do_unlink=True)
    bpy.data.meshes.remove(raw_mesh)

    bm_bk = _build_keel_spine_bm(0.25, 2.80)
    bm_sk = _build_keel_spine_bm(-2.80, -0.25)
    snap_screws, _ = _build_stern_propellers(col, mats, stern_root, "Snap", shared_mesh=prop_mesh)
    bow_objs = [
        bow_hull,
        SNAP.create_bmesh_obj("Bow_Keel_IBeam", bm_bk, [mats["keel_steel"]], col, bow_root, edge_split=True),
        *SNAP.build_fracture_bulkhead_and_girders("Bow", +1.0, mats, col, bow_root),
    ]
    stern_objs = [
        stern_hull,
        SNAP.create_bmesh_obj("Stern_Keel_IBeam", bm_sk, [mats["keel_steel"]], col, stern_root, edge_split=True),
        *SNAP.build_fracture_bulkhead_and_girders("Stern", -1.0, mats, col, stern_root),
        *snap_screws,
    ]
    debris = SNAP.build_fracture_debris(col, mats)

    # Focused cool steel rim light on widened 16.4m dark gunmetal cutaway bay (visible_glossy=False; active ONLY f=1620..1703!)
    ld = bpy.data.lights.new("KeelBay_SteelRim_Light", type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = 0.0, (0.76, 0.88, 1.0), "RECTANGLE", 14.4, 4.8
    if hasattr(ld, "spread"):
        ld.spread = math.radians(38.0)
    bay_light = bpy.data.objects.new("KeelBay_SteelRim_Light", ld)
    bay_light.parent, bay_light.location, bay_light.rotation_euler = intact_root, Vector((0.0, -9.8, 4.4)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    bay_light.visible_camera = False
    bay_light.visible_glossy = False
    bay_light.visible_transmission = False
    col.objects.link(bay_light)
    for fi_l, e_l in ((1, 0.0), (1619, 0.0), (1625, 880.0), (1700, 1280.0), (1703, 1280.0), (1704, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld.energy = e_l
        ld.keyframe_insert("energy", frame=fi_l)

    cut_start, snap_f = 1620, int(C.EV["keel_snap"])
    kfs = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
        dense_windows=((C.EV["warhead_detonate"] - 2, C.EV["bubble_heave_peak"] + 16),
                       (C.EV["water_hammer_jet"] - 4, C.EV["hull_whip_impact"] + 30),
                       (cut_start - 2, snap_f + 48)),
    )
    flex_sets = ((hog_h, sag_h, cr_h), (hog_c, sag_c, cr_c), (hog_ch, sag_ch, cr_ch), (hog_g, sag_g, cr_g))
    for fi in kfs:
        ff = float(fi)
        st = C.ship_hull_state(ff)
        crease_u = C.smoothstep(1635.0, 1702.0, ff) if fi < snap_f else 0.0
        intact_root.location = Vector((0.0, 0.0, KEEL_PIVOT_Z + float(st["heave_z"])))
        intact_root.keyframe_insert("location", frame=fi)
        bay_light.location = Vector((0.0, -9.2, 3.8 + 3.40 * float(st["hog_u"]) - 3.80 * float(st["sag_u"])))
        bay_light.keyframe_insert("location", frame=fi)
        for hk, sk, ck in flex_sets:
            hk.value, sk.value, ck.value = float(st["hog_u"]), float(st["sag_u"]), crease_u
            hk.keyframe_insert("value", frame=fi)
            sk.keyframe_insert("value", frame=fi)
            ck.keyframe_insert("value", frame=fi)

        bx, by, bz = st["bow_loc"]
        sx, sy, sz = st["stern_loc"]
        bow_root.location, stern_root.location = Vector((bx, by, KEEL_PIVOT_Z + bz)), Vector((sx, sy, KEEL_PIVOT_Z + sz))
        bow_root.rotation_euler = Euler((0.0, -float(st["bow_pitch_rad"]), 0.0), "XYZ")
        stern_root.rotation_euler = Euler((0.0, -float(st["stern_pitch_rad"]), 0.0), "XYZ")
        for r in (bow_root, stern_root):
            r.keyframe_insert("location", frame=fi)
            r.keyframe_insert("rotation_euler", frame=fi)

        t_s = fi / float(C.FPS)
        for idx, sc in enumerate(intact_screws):
            sc.rotation_euler = Euler(((1.0 if idx == 0 else -1.0) * t_s * 3.8, 0.0, 0.0), "XYZ")
            sc.keyframe_insert("rotation_euler", frame=fi)

    # Animate localized red-hot/amber structural yield stress glow on internal 3D steel I-beams (f=1625..1703)
    stress_mat = mats.get("keel_stress_steel") or mats.get("gold_highlight")
    stress_node = stress_mat.node_tree.nodes.get("StressGlowFactor") if stress_mat else None
    if stress_node is not None:
        for fi in sorted({1, 1620, 1650, 1665, 1680, 1696, 1700, 1703, 1704, 1740, 1840, C.TOTAL_FRAMES}):
            val = C.keel_stress_glow(float(fi)) if fi >= 1660 else C.smoothstep(1620.0, 1660.0, float(fi)) * 0.25
            stress_node.outputs[0].default_value = val if fi < snap_f else 0.0
            stress_node.outputs[0].keyframe_insert("default_value", frame=fi)

    SA.keyframe_visibility(intact_hull, [(1, cut_start - 1)], total_frames=C.TOTAL_FRAMES)
    for o in (cutaway_hull, cut_chamber, cut_girders):
        SA.keyframe_visibility(o, [(cut_start, snap_f - 1)], total_frames=C.TOTAL_FRAMES)
    for sc in intact_screws:
        SA.keyframe_visibility(sc, [(1, snap_f - 1)], total_frames=C.TOTAL_FRAMES)
    for o in [*bow_objs, *stern_objs]:
        SA.keyframe_visibility(o, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "root": ship_root, "intact_root": intact_root, "bow_root": bow_root, "stern_root": stern_root,
        "intact_hull": intact_hull, "cutaway_hull": cutaway_hull, "bow_hull": bow_hull, "stern_hull": stern_hull, "debris": debris,
    }
