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


def _add_elastic_flex_shape_keys(obj: Any) -> tuple[Any, Any, Any]:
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
        # Localized structural steel buckling crease right at X=0 (f=1660..1703)
        cw = math.exp(-((x / 1.45) ** 2)) * C.clamp(1.0 - max(0.0, z - 6.5) / 5.5, 0.0, 1.0)
        wrinkle = 0.24 * math.sin(z * 1.85 + x * 1.4) + 0.14 * math.cos(z * 3.1)
        in_y = -math.copysign(0.42 * cw * (0.65 + 0.35 * math.sin(z * 2.2)), y) if abs(y) > 0.2 else 0.0
        sk_cr.data[idx].co = Vector((x + 0.16 * cw * math.sin(z * 2.4), y + in_y, z - (0.38 - wrinkle) * cw))
    return sk_hog, sk_sag, sk_cr


def _build_keel_spine_bm(x_lo: float, x_hi: float) -> Any:
    """Build compact interior steel I-beam keel girder strictly inside red hull (Y=0, sy<=1.8, Z=1.8..3.6)."""
    bm_beam = bmesh.new()
    span, x_ctr = x_hi - x_lo, 0.5 * (x_lo + x_hi)
    # Main longitudinal steel I-beam keel spine (lower/upper flange + center web + stiffener)
    for zc, sy, sz in ((1.96, 1.64, 0.28), (3.44, 1.64, 0.28), (2.70, 0.36, 1.38), (2.70, 0.88, 0.22)):
        SNAP.add_box(bm_beam, (x_ctr, 0.0, zc), (span, sy, sz))
    # Compact transverse structural frames strictly sy <= 1.72 inside red hull skin
    k = math.ceil(x_lo / 1.25) * 1.25
    while k <= x_hi + 0.05:
        if abs(k) > 0.30:
            SNAP.add_box(bm_beam, (k, 0.0, 2.70), (0.22, 1.72, 1.72))
        k += 1.25
    SNAP.add_box(bm_beam, (x_ctr, 0.38, 2.70), (span + 0.1, 0.28, 1.76))
    return bm_beam


def _build_yield_stress_band(src_mesh: Any, mat: Any, col: Any, parent: Any) -> Any:
    """Build hull-conforming localized molten-amber structural yield stress band around X=0 (f=1660..1703)."""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    to_del = [f for f in bm.faces if abs(f.calc_center_median().x) > 4.6 or f.calc_center_median().z > 7.8]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.065
        v.co.z -= 0.04
    for f in bm.faces:
        f.material_index = 0
    obj = SNAP.create_bmesh_obj("Intact_Keel_YieldBand", bm, [mat], col, parent, edge_split=False)
    obj.visible_shadow = False
    return obj


def _build_split_half(src_mesh: Any, name: str, keep_bow: bool, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_inner=keep_bow, clear_outer=(not keep_bow))
    SNAP.buckle_fracture_seam(bm, +1.0 if keep_bow else -1.0)
    return SNAP.create_bmesh_obj(name, bm, [mats["hull_grey"], mats["hull_red_antifoul"], mats["hull_boottop"]], col, parent, edge_split=True)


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
    """Build intact continuous elastic-flexing DDG (`f<1704`) + buckled/torn snap halves (`f>=1704`)."""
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

    # Assign waterline materials ONCE before cloning/splitting & remove stray midship vertical pillars in center gap
    bm_int = bmesh.new()
    bm_int.from_mesh(raw_ship.data)
    _assign_waterline_materials(bm_int)
    stray = [f for f in bm_int.faces if -3.0 < f.calc_center_median().x < 3.0 and f.calc_center_median().z > 12.8]
    if stray:
        bmesh.ops.delete(bm_int, geom=stray, context="FACES")
    bm_int.to_mesh(raw_ship.data)
    intact_hull = SNAP.create_bmesh_obj("Destroyer_Intact_Hull", bm_int, [mats["hull_grey"], mats["hull_red_antifoul"], mats["hull_boottop"]], col, intact_root, edge_split=True)
    hog_h, sag_h, cr_h = _add_elastic_flex_shape_keys(intact_hull)

    # Localized molten-amber diegetic structural yield stress band + buckling crease at X=0 (f=1660..1703)
    yield_band = _build_yield_stress_band(raw_ship.data, mats["gold_highlight"], col, intact_root)
    hog_y, sag_y, cr_y = _add_elastic_flex_shape_keys(yield_band)
    intact_screws, prop_mesh = _build_stern_propellers(col, mats, intact_root, "Intact")

    # 2. Fractured Bow & Stern Halves (f = 1704..1920) with asymmetric torn plates & interior keel I-beams (X in 0.25..2.80)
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

    # Tightly focused interior keel bay rim light parented to intact_root (0W for f>=1695, glossy enabled for steel keel gleam!)
    ld = bpy.data.lights.new("KeelBay_SteelRim_Light", type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = 210.0, (0.76, 0.88, 0.98), "RECTANGLE", 12.0, 1.2
    if hasattr(ld, "spread"):
        ld.spread = math.radians(42.0)
    bay_light = bpy.data.objects.new("KeelBay_SteelRim_Light", ld)
    bay_light.parent, bay_light.location, bay_light.rotation_euler = intact_root, Vector((0.0, -3.4, 2.18)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    bay_light.visible_camera = False
    bay_light.visible_glossy = True
    col.objects.link(bay_light)
    for fi_l, e_l in ((1, 210.0), (1680, 210.0), (1695, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld.energy = e_l
        ld.keyframe_insert("energy", frame=fi_l)

    # Animate intact elastic hog/sag (f<1704) + pre-snap buckling crease + snapped dramatic 21deg+ V-sink (f>=1704)
    snap_f = int(C.EV["keel_snap"])
    kfs = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
        dense_windows=((C.EV["warhead_detonate"] - 2, C.EV["bubble_heave_peak"] + 16),
                       (C.EV["water_hammer_jet"] - 4, C.EV["hull_whip_impact"] + 30),
                       (1658, snap_f + 48)),
    )
    for fi in kfs:
        ff = float(fi)
        st = C.ship_hull_state(ff)
        crease_u = C.smoothstep(1660.0, 1702.0, ff) if fi < snap_f else 0.0
        intact_root.location = Vector((0.0, 0.0, KEEL_PIVOT_Z + float(st["heave_z"])))
        intact_root.keyframe_insert("location", frame=fi)
        bay_light.location = Vector((0.0, -3.4, 2.18 + 3.40 * float(st["hog_u"]) - 3.80 * float(st["sag_u"])))
        bay_light.keyframe_insert("location", frame=fi)
        for hk, sk, ck in ((hog_h, sag_h, cr_h), (hog_y, sag_y, cr_y)):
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

    # Animate localized diegetic pre-snap keel stress glow node ONLY during f=1660..1703
    stress_mat = mats.get("gold_highlight")
    stress_node = stress_mat.node_tree.nodes.get("StressGlowFactor") if stress_mat else None
    if stress_node is not None:
        for fi in sorted({1, 1655, 1660, 1672, 1684, 1696, 1700, 1703, 1704, 1740, 1840, C.TOTAL_FRAMES}):
            stress_node.outputs[0].default_value = C.keel_stress_glow(float(fi))
            stress_node.outputs[0].keyframe_insert("default_value", frame=fi)

    for o in [intact_hull, *intact_screws]:
        SA.keyframe_visibility(o, [(1, snap_f - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(yield_band, [(1660, snap_f - 1)], total_frames=C.TOTAL_FRAMES)
    for o in [*bow_objs, *stern_objs]:
        SA.keyframe_visibility(o, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "root": ship_root, "intact_root": intact_root, "bow_root": bow_root, "stern_root": stern_root,
        "intact_hull": intact_hull, "bow_hull": bow_hull, "stern_hull": stern_hull, "debris": debris,
    }
