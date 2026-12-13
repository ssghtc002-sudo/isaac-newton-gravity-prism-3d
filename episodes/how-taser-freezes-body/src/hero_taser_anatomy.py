"""hero_taser_anatomy.py — V2.2 Real Z-Anatomy Thoracic Skeleton/Muscles/Lungs/Heart + Golden 72-BPM SA-Node Pacemaker."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import hero_taser_muscles as MUSC
import hero_taser_thorax as THX
import studio_animation as SA
import taser_contract as C

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_ZANAT_GLB = _ASSETS_DIR / "zanatomy_thorax.glb"

# Exact alignment of real Z-Anatomy thorax inside our fitted MPFB2 torso (`pivot_root` local coords)
_ZANAT_LOC = (0.0, 0.012, 0.022)
_ZANAT_SCALE = (0.95, 0.95, 0.98)

_MAT_MAP: dict[str, str] = {
    "ZAnat_Bone": "bone_rib",
    "ZAnat_CoverBone": "bone_rib",
    "ZAnat_Cartilage": "cartilage",
    "ZAnat_CoverCartilage": "cartilage",
    "ZAnat_CoverCartilageR": "cartilage",
    "ZAnat_Lung": "lung_tissue",
    "ZAnat_CoverLungL": "lung_tissue",
    "ZAnat_CoverLungR": "lung_tissue",
    "ZAnat_Heart": "heart_tissue",
    "ZAnat_Aorta": "aorta_tissue",
    "ZAnat_Vena": "vena_cava",
    "ZAnat_Coronary": "coronary_vessel",
    "ZAnat_MusclePec": "muscle_pec",
    "ZAnat_CoverPec": "muscle_pec",
    "ZAnat_MuscleRectus": "muscle_rectus",
    "ZAnat_Tendon": "tendon",
    "ZAnat_MuscleOblique": "muscle_oblique",
    "ZAnat_Diaphragm": "diaphragm",
}


def _assign_mat(obj: Any, mat: Any) -> None:
    while len(obj.data.materials) > 0:
        obj.data.materials.pop()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
        p.use_smooth = True
    obj.data.update()


def _make_conduction_tube(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any,
) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 16, True
    cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 5
    cu.materials.append(mat)
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (x, y, z, rad) in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co, bp.radius = (x, y, z), float(rad)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_sa_node_pacemaker(
    heart_pivot: Any, heart_mesh: Any, col: Any, mats: dict[str, Any],
) -> list[Any]:
    """Build surface-locked warm-golden SA-node pacemaker + AV/His-Purkinje cardiac conduction tree on real myocardium."""
    sa_mat = mats["sa_node_gold"]
    created: list[Any] = []

    bvh = BVHTree.FromPolygons(
        [heart_mesh.matrix_basis @ v.co for v in heart_mesh.data.vertices],
        [tuple(p.vertices) for p in heart_mesh.data.polygons],
    )

    def _proj(x: float, z: float, offset: float = 0.0010) -> tuple[float, float, float]:
        loc, norm, _, _ = bvh.ray_cast(Vector((x, -0.18, z)), Vector((0.0, 1.0, 0.0)))
        if loc is not None:
            nd = norm.normalized() if norm.y < -0.15 else Vector((0.0, -1.0, 0.0))
            p = loc + nd * offset
            return (p.x, p.y, p.z)
        nloc, nnorm, _, _ = bvh.find_nearest(Vector((x, -0.05, z)))
        if nloc is not None:
            nd = nnorm.normalized() if nnorm.y < -0.15 else Vector((0.0, -1.0, 0.0))
            p = nloc + nd * offset
            return (p.x, p.y, p.z)
        return (x, -0.044, z)

    # 1. SA-Node Pacemaker Cluster (superior right atrium) & AV-Node junction
    for tag, xz, rad in (("SA_Node", (-0.024, 0.026), 0.0058), ("AV_Node", (-0.005, 0.008), 0.0040)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new(f"Heart_{tag}_Mesh")
        me.materials.append(sa_mat)
        bm.to_mesh(me); bm.free(); me.update()
        nd = bpy.data.objects.new(f"Heart_{tag}", me)
        nd.parent, nd.location, nd.visible_shadow = heart_pivot, _proj(xz[0], xz[1], 0.0014), False
        col.objects.link(nd)
        SA.keyframe_visibility(nd, [(924, 1418)], total_frames=C.TOTAL_FRAMES)
        created.append(nd)

    # 2. Delicate warm-golden internodal & ventricular His-Purkinje conduction pathways hugging anterior epicardium
    paths = (
        ("Internodal_Ant", [(-0.024, 0.026, 1.0), (-0.015, 0.018, 0.88), (-0.005, 0.008, 0.92)], 0.00125),
        ("Internodal_Lat", [(-0.024, 0.026, 0.9), (-0.030, 0.014, 0.74), (-0.020, 0.004, 0.70), (-0.005, 0.008, 0.84)], 0.00105),
        ("Bundle_Left", [(-0.005, 0.008, 0.95), (0.008, -0.004, 0.84), (0.020, -0.018, 0.72), (0.032, -0.028, 0.56), (0.042, -0.020, 0.38)], 0.00120),
        ("Bundle_Right", [(-0.005, 0.008, 0.92), (-0.014, -0.008, 0.80), (-0.016, -0.024, 0.66), (-0.002, -0.035, 0.48), (0.016, -0.032, 0.34)], 0.00112),
        ("Purkinje_L1", [(0.020, -0.018, 0.74), (0.034, -0.008, 0.54), (0.046, 0.004, 0.34)], 0.00088),
        ("Purkinje_L2", [(0.008, -0.004, 0.70), (0.024, 0.002, 0.52), (0.038, 0.010, 0.32)], 0.00080),
        ("Purkinje_R1", [(-0.016, -0.024, 0.70), (-0.026, -0.014, 0.50), (-0.032, -0.002, 0.30)], 0.00082),
    )
    for pname, pts2d, rad in paths:
        pts3d = [(*_proj(x, z, 0.0010), r) for x, z, r in pts2d]
        to = _make_conduction_tube(f"Heart_Conduction_{pname}", pts3d, rad, sa_mat, col, heart_pivot)
        SA.keyframe_visibility(to, [(924, 1418)], total_frames=C.TOTAL_FRAMES)
        created.append(to)
    return created


def _build_cardiac_lights(heart_pivot: Any, col: Any) -> list[Any]:
    """Soft biological lighting + warm-golden 72-BPM SA-node pulse light illuminating the glistening beating heart."""
    lights = []
    for nm, loc, col_rgb, e_max, soft in (
        ("Light_Heart_WarmKey", (-0.12, -0.18, 0.08), (1.0, 0.70, 0.48), 4.2, 0.22),
        ("Light_Heart_GoldenSA", (0.01, -0.10, 0.02), (1.0, 0.74, 0.20), 2.8, 0.09),
        ("Light_Heart_WarmRim", (0.14, 0.08, 0.08), (1.0, 0.44, 0.28), 2.6, 0.20),
        ("Light_Thorax_Fill", (-0.18, -0.26, -0.08), (0.85, 0.92, 1.00), 1.9, 0.28),
        ("Light_Thorax_UpperFascia", (-0.02, -0.04, 0.14), (1.0, 0.78, 0.68), 3.2, 0.18),
    ):
        ld = bpy.data.lights.new(nm, "POINT")
        ld.color, ld.shadow_soft_size = col_rgb, soft
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = 0.28 if "Golden" in nm else 0.22
        lo = bpy.data.objects.new(nm, ld)
        lo.parent, lo.location = heart_pivot, loc
        if hasattr(lo, "visible_glossy"):
            lo.visible_glossy = ("Golden" in nm)
        if hasattr(lo, "visible_transmission"):
            lo.visible_transmission = False
        col.objects.link(lo)
        for f in (1, 738, 760, 836, 924, 1076, 1180, 1214, 1265, 1380, 1418, C.TOTAL_FRAMES):
            ld.energy = e_max * C.xray_opacity(float(f)) * (0.90 + 2.2 * max(0.0, C.heart_beat_scale(float(f)) - 0.992))
            ld.keyframe_insert("energy", frame=f)
        lights.append(lo)
    return lights


def build_anatomy(pivot_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import clean Z-Anatomy thorax + smoothed 1265 oblique rim + clipped abdomen + tucked vena stub + clear 1076 heart."""
    if not _ZANAT_GLB.is_file():
        raise FileNotFoundError(f"Missing staged Z-Anatomy thorax GLB: {_ZANAT_GLB}")

    thorax_root = bpy.data.objects.new("Thorax_ZAnat_Root", None)
    thorax_root.parent, thorax_root.location, thorax_root.scale = pivot_root, _ZANAT_LOC, _ZANAT_SCALE
    col.objects.link(thorax_root)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ZANAT_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    by_name: dict[str, Any] = {}
    for obj in list(new_objs):
        if obj.type != "MESH": continue
        mw = obj.matrix_world.copy()
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        obj.parent, obj.matrix_parent_inverse, obj.matrix_basis, obj.visible_shadow = thorax_root, Matrix.Identity(4), mw, False
        base_nm = obj.name.split(".")[0]
        if base_nm in _MAT_MAP: _assign_mat(obj, mats[_MAT_MAP[base_nm]])
        by_name[base_nm] = obj
    for obj in list(new_objs):
        if obj.type != "MESH" and obj.name in bpy.data.objects: bpy.data.objects.remove(obj, do_unlink=True)

    heart_obj = by_name["ZAnat_Heart"]
    h_pts = [heart_obj.matrix_basis @ v.co for v in heart_obj.data.vertices]
    hc = Vector((0.5 * (min(v.x for v in h_pts) + max(v.x for v in h_pts)), 0.5 * (min(v.y for v in h_pts) + max(v.y for v in h_pts)), 0.5 * (min(v.z for v in h_pts) + max(v.z for v in h_pts))))
    heart_pivot = bpy.data.objects.new("Hero_NIH_Heart_Pivot", None)
    heart_pivot.parent, heart_pivot.location = thorax_root, hc
    col.objects.link(heart_pivot)

    heart_meshes: list[Any] = []
    for k in ("ZAnat_Heart", "ZAnat_Coronary"):
        if k in by_name:
            ho = by_name[k]
            ho.parent, ho.matrix_parent_inverse, ho.matrix_basis = heart_pivot, Matrix.Identity(4), Matrix.Translation(-hc) @ ho.matrix_basis
            SA.keyframe_visibility(ho, [(740, 1418)], total_frames=C.TOTAL_FRAMES)
            heart_meshes.append(ho)

    heart_meshes.extend(_build_sa_node_pacemaker(heart_pivot, heart_obj, col, mats))

    for f in sorted(set(range(740, 1421, 2)) | {1, C.EV["heartbeat_lub1"], C.TOTAL_FRAMES}):
        s = C.heart_beat_scale(float(f))
        heart_pivot.scale = (s, s * 0.996, 1.0 + (s - 1.0) * 0.85)
        heart_pivot.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(heart_pivot, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))

    cover_925 = ("ZAnat_CoverBone", "ZAnat_CoverCartilage", "ZAnat_CoverCartilageR", "ZAnat_CoverPec", "ZAnat_CoverLungL")
    cover_1265 = ("ZAnat_CoverLungR",)
    for k in ("ZAnat_Bone", "ZAnat_Cartilage", "ZAnat_Lung", "ZAnat_Aorta", "ZAnat_Vena", "ZAnat_Tendon", "ZAnat_Diaphragm"):
        if k in by_name: SA.keyframe_visibility(by_name[k], [(740, 1418)], total_frames=C.TOTAL_FRAMES)
    if "ZAnat_Lung" in by_name:
        lg = by_name["ZAnat_Lung"]; y0 = float(lg.location.y)
        for f, dy in ((740, 0.0), (1168, 0.0), (1182, 0.028), (1374, 0.028), (1390, 0.0)):
            lg.location.y = y0 + dy; lg.keyframe_insert("location", index=1, frame=f)
    for k in cover_925:
        if k in by_name: SA.keyframe_visibility(by_name[k], [(740, 924)], total_frames=C.TOTAL_FRAMES)
    for k in cover_1265:
        if k in by_name: SA.keyframe_visibility(by_name[k], [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)

    obl_1265 = None
    if "ZAnat_MuscleOblique" in by_name:
        obl_orig = by_name["ZAnat_MuscleOblique"]
        THX.keep_clean_oblique_islands(obl_orig)
        obl_1265 = bpy.data.objects.new("ZAnat_MuscleOblique_1265", obl_orig.data.copy())
        obl_1265.parent, obl_1265.matrix_parent_inverse, obl_1265.matrix_basis = thorax_root, Matrix.Identity(4), obl_orig.matrix_basis.copy()
        obl_1265.visible_shadow = False
        col.objects.link(obl_1265)
        _assign_mat(obl_1265, mats["muscle_oblique_1265"])
        THX.polish_oblique_1265(obl_1265, _ZANAT_LOC, _ZANAT_SCALE)
    THX.polish_anatomy_meshes(by_name, _ZANAT_LOC, _ZANAT_SCALE)
    main_muscles = [by_name[k] for k in ("ZAnat_MusclePec", "ZAnat_MuscleRectus", "ZAnat_MuscleOblique") if k in by_name]
    cover_muscles = [by_name[k] for k in ("ZAnat_CoverPec",) if k in by_name]
    nerves = MUSC.build_flush_motor_nerves(pivot_root, col, mats, main_muscles, cover_muscles)
    if obl_1265 is not None:
        nerves.extend(MUSC.build_1265_organic_nerves(pivot_root, col, mats, obl_1265))
        MUSC.animate_muscle_tetany(obl_1265, [(1175, 1380)])
    for mo in main_muscles:
        # Gate Pec/Rectus/legacy Oblique outside 1175..1380 so 0836/1076 stay 100% locked while 1265 uses sealed ZAnat_MuscleOblique_1265!
        MUSC.animate_muscle_tetany(mo, [(740, 1174), (1381, 1418)])
    for mo in cover_muscles: MUSC.animate_muscle_tetany(mo, [(740, 924)])

    cavity = THX.build_thoracic_cavity_enclosure(pivot_root, col, mats)
    lights = _build_cardiac_lights(heart_pivot, col)
    print(f"[Anatomy] Loaded V8 polished Z-Anatomy thorax ({len(by_name)} groups, sealed 1265 genus-0 oblique, royal-blue S-nerves) + {len(nerves)} nerves.", flush=True)
    return {
        "heart_pivot": heart_pivot, "heart_meshes": heart_meshes, "heart_light": lights[0],
        "heart_center": hc, "lungs": [by_name[k] for k in ("ZAnat_Lung", "ZAnat_CoverLungL", "ZAnat_CoverLungR") if k in by_name],
        "cavity": cavity, "ribs": [by_name["ZAnat_Bone"]] if "ZAnat_Bone" in by_name else [],
        "muscles": [*main_muscles, *cover_muscles, *([obl_1265] if obl_1265 is not None else [])], "nerves": nerves, "nerve_beads": [],
    }
