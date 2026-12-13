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


def _carve_clean_cnc_window(bm: Any, x_lo: float, x_hi: float) -> None:
    """Planar-bisect starboard underwater midships faces along exact CNC bounds before deletion (ZERO sawtooth!)."""
    cand = [f for f in bm.faces if f.calc_center_median().y < -2.2 and (x_lo - 3.5) <= f.calc_center_median().x <= (x_hi + 3.5) and (WIN_Z0 - 2.2) <= f.calc_center_median().z <= (WIN_Z1 + 2.2)]
    if not cand:
        return
    for co, no in (((x_lo, 0.0, 0.0), (1.0, 0.0, 0.0)), ((x_hi, 0.0, 0.0), (1.0, 0.0, 0.0)),
                   ((0.0, 0.0, WIN_Z0), (0.0, 0.0, 1.0)), ((0.0, 0.0, WIN_Z1), (0.0, 0.0, 1.0))):
        sub_f = [f for f in bm.faces if f.calc_center_median().y < -2.2 and (x_lo - 3.5) <= f.calc_center_median().x <= (x_hi + 3.5) and (WIN_Z0 - 2.2) <= f.calc_center_median().z <= (WIN_Z1 + 2.2)]
        sub_e = list({e for f in sub_f for e in f.edges})
        sub_v = list({v for f in sub_f for v in f.verts})
        if sub_f:
            bmesh.ops.bisect_plane(bm, geom=sub_v + sub_e + sub_f, plane_co=co, plane_no=no, clear_inner=False, clear_outer=False)

    to_del = [
        f for f in bm.faces
        if f.calc_center_median().y < -2.5
        and (x_lo + 0.02) <= f.calc_center_median().x <= (x_hi - 0.02)
        and (WIN_Z0 + 0.02) <= f.calc_center_median().z <= (WIN_Z1 - 0.02)
    ]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")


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


def _add_elastic_flex_shape_keys(obj: Any) -> tuple[Any, Any]:
    """Add smooth continuous `HogArch` (+3.40m arch) & C2 V-bend `SagWhip` (-3.80m, 9.5deg matching f=1704 snap)."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_hog = obj.shape_key_add(name="HogArch", from_mix=False)
    sk_sag = obj.shape_key_add(name="SagWhip", from_mix=False)
    r_hinge, v_tan = 5.5, math.tan(math.radians(9.5))
    for idx, v in enumerate(obj.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        g = math.exp(-((x / 32.0) ** 2))
        dz_h = 3.40 * g - 1.35 * (1.0 - g)
        slope_h = -(3.40 + 1.35) * (2.0 * x / (32.0 * 32.0)) * g
        dx_h = -z * slope_h * 0.55
        sk_hog.data[idx].co = Vector((x + dx_h, y, z + dz_h))
        # C2 V-bend sag past yield: midships drops -3.80m while bow/stern pitch UP 9.5deg seamlessly into f=1704 snap!
        dist_h = math.hypot(x, r_hinge)
        dz_s = -3.80 + (dist_h - r_hinge) * v_tan
        slope_s = (x / dist_h) * v_tan
        dx_s = -z * slope_s * 0.62
        sk_sag.data[idx].co = Vector((x + dx_s, y, z + dz_s))
    return sk_hog, sk_sag


def _build_keel_spine_bm(x_lo: float, x_hi: float, include_bezel: bool = True) -> tuple[Any, Any]:
    """Build dark parkerized steel I-beam keel girder, transverse bulkheads & CNC cutaway bezel."""
    bm_beam = bmesh.new()
    span = x_hi - x_lo
    x_ctr = 0.5 * (x_lo + x_hi)
    # Main longitudinal steel I-beam keel spine (lower/upper flange + center web)
    for zc, sy, sz in ((0.92, 2.30, 0.34), (3.32, 2.30, 0.34), (2.12, 0.42, 2.25)):
        SNAP.add_box(bm_beam, (x_ctr, -1.95, zc), (span, sy, sz))
    # Longitudinal mid-web stiffener stringer
    SNAP.add_box(bm_beam, (x_ctr, -2.50, 2.12), (span, 0.55, 0.24))
    # Transverse structural frames / bulkheads spaced every 2.40m
    k = math.ceil(x_lo / 2.40) * 2.40
    while k <= x_hi + 0.05:
        if abs(k) > 0.35:
            SNAP.add_box(bm_beam, (k, -1.55, 2.15), (0.26, 4.40, 3.45))
        k += 2.40
    # Dark interior backing bulkhead plate (prevents any see-through)
    SNAP.add_box(bm_beam, (x_ctr, 0.45, 2.18), (span + 0.4, 0.40, 4.20))
    if include_bezel:
        # Flush recessed CNC cutaway frame (+0.55m inward in Y inside red hull skin — ZERO proud drop-shadow!)
        SNAP.add_box(bm_beam, (x_ctr, -1.90, WIN_Z0 - 0.02), (span + 0.20, 0.68, 0.18))
        SNAP.add_box(bm_beam, (x_ctr, -5.03, WIN_Z1 + 0.02), (span + 0.20, 0.80, 0.20))
        slant_x = math.atan2(3.13, WIN_Z1 - WIN_Z0)
        slant_h = math.hypot(3.13, WIN_Z1 - WIN_Z0)
        for x_post in (x_lo, x_hi):
            if abs(x_post) > 1.0:
                SNAP.add_box(bm_beam, (x_post, -3.47, 0.5 * (WIN_Z0 + WIN_Z1)), (0.24, 0.50, slant_h), rot_x=slant_x)

    # Flush central structural stress-zone overlay (shaded by smooth exp(-(x/2.2)^2) deep amber gradient)
    bm_stress = bmesh.new()
    sx0, sx1 = max(x_lo, -4.4), min(x_hi, 4.4)
    if sx1 > sx0 + 0.2:
        sc, ss = 0.5 * (sx0 + sx1), sx1 - sx0
        for zc, sy, sz in ((0.92, 2.34, 0.36), (3.32, 2.34, 0.36), (2.12, 0.46, 2.28)):
            SNAP.add_box(bm_stress, (sc, -1.96, zc), (ss, sy, sz))
    return bm_beam, bm_stress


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
    hog_h, sag_h = _add_elastic_flex_shape_keys(intact_hull)

    bm_ik, bm_is = _build_keel_spine_bm(WIN_X0, WIN_X1, include_bezel=False)
    intact_keel = SNAP.create_bmesh_obj("Intact_Keel_IBeam", bm_ik, [mats["keel_steel"]], col, intact_root, edge_split=True)
    intact_keel.visible_shadow = False
    intact_keel.hide_render = intact_keel.hide_viewport = True
    intact_stress = SNAP.create_bmesh_obj("Intact_Keel_Stress", bm_is, [mats["gold_highlight"]], col, intact_root, edge_split=True)
    intact_stress.visible_shadow = False
    intact_stress.hide_render = intact_stress.hide_viewport = True
    hog_k, sag_k = _add_elastic_flex_shape_keys(intact_keel)
    hog_s, sag_s = _add_elastic_flex_shape_keys(intact_stress)
    intact_screws, prop_mesh = _build_stern_propellers(col, mats, intact_root, "Intact")

    # 2. Fractured Bow & Stern Halves (f = 1704..1920) with buckled torn plates & glowing snapped girders
    bow_hull = _build_split_half(raw_ship.data, "Destroyer_Bow_Hull", True, mats, col, bow_root)
    stern_hull = _build_split_half(raw_ship.data, "Destroyer_Stern_Hull", False, mats, col, stern_root)
    raw_mesh = raw_ship.data
    bpy.data.objects.remove(raw_ship, do_unlink=True)
    bpy.data.meshes.remove(raw_mesh)

    bm_bk, bm_bs = _build_keel_spine_bm(0.25, WIN_X1, include_bezel=False)
    bm_sk, bm_ss = _build_keel_spine_bm(WIN_X0, -0.25, include_bezel=False)
    snap_screws, _ = _build_stern_propellers(col, mats, stern_root, "Snap", shared_mesh=prop_mesh)
    bow_objs = [
        bow_hull,
        SNAP.create_bmesh_obj("Bow_Keel_IBeam", bm_bk, [mats["keel_steel"]], col, bow_root, edge_split=True),
        SNAP.create_bmesh_obj("Bow_Keel_Stress", bm_bs, [mats["gold_highlight"]], col, bow_root, edge_split=True),
        *SNAP.build_fracture_bulkhead_and_girders("Bow", +1.0, mats, col, bow_root),
    ]
    stern_objs = [
        stern_hull,
        SNAP.create_bmesh_obj("Stern_Keel_IBeam", bm_sk, [mats["keel_steel"]], col, stern_root, edge_split=True),
        SNAP.create_bmesh_obj("Stern_Keel_Stress", bm_ss, [mats["gold_highlight"]], col, stern_root, edge_split=True),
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

    # Animate intact elastic hog/sag (f<1704) + snapped dramatic 21deg+ V-sink (f>=1704)
    snap_f = int(C.EV["keel_snap"])
    kfs = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
        dense_windows=((C.EV["warhead_detonate"] - 2, C.EV["bubble_heave_peak"] + 16),
                       (C.EV["water_hammer_jet"] - 4, C.EV["hull_whip_impact"] + 30),
                       (snap_f - 4, snap_f + 48)),
    )
    for fi in kfs:
        st = C.ship_hull_state(float(fi))
        intact_root.location = Vector((0.0, 0.0, KEEL_PIVOT_Z + float(st["heave_z"])))
        intact_root.keyframe_insert("location", frame=fi)
        bay_light.location = Vector((0.0, -3.4, 2.18 + 3.40 * float(st["hog_u"]) - 3.80 * float(st["sag_u"])))
        bay_light.keyframe_insert("location", frame=fi)
        for hk, sk in ((hog_h, sag_h), (hog_k, sag_k), (hog_s, sag_s)):
            hk.value, sk.value = float(st["hog_u"]), float(st["sag_u"])
            hk.keyframe_insert("value", frame=fi)
            sk.keyframe_insert("value", frame=fi)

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

    # Animate diegetic keel stress glow node ONLY during hogging/whipping/snapping
    stress_mat = mats.get("gold_highlight")
    stress_node = stress_mat.node_tree.nodes.get("StressGlowFactor") if stress_mat else None
    if stress_node is not None:
        for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 12)) | {1, 785, 975, 1290, 1440, 1625, 1704, 1740, 1840, C.TOTAL_FRAMES}):
            stress_node.outputs[0].default_value = C.keel_stress_glow(float(fi))
            stress_node.outputs[0].keyframe_insert("default_value", frame=fi)

    for o in [intact_hull, *intact_screws]:
        SA.keyframe_visibility(o, [(1, snap_f - 1)], total_frames=C.TOTAL_FRAMES)
    for o in [*bow_objs, *stern_objs]:
        SA.keyframe_visibility(o, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "root": ship_root, "intact_root": intact_root, "bow_root": bow_root, "stern_root": stern_root,
        "intact_hull": intact_hull, "bow_hull": bow_hull, "stern_hull": stern_hull, "debris": debris,
    }
