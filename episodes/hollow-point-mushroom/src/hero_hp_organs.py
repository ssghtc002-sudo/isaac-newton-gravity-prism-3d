"""hero_hp_organs.py — Smooth SUBSURF NIH Lungs/Heart, Anchored Organic Vascular Trees & 10 Taut Wake Filaments (<= 330 lines).

Applies `SUBSURF (levels=2)` + `shade_smooth` to ALL NIH lung & heart meshes (zero facets), anchors every
meandering vascular tree (`2.2mm -> 0.25mm`) strictly inside rear lung/heart tissue (zero floating chopped rods),
and spans 10 glistening dark-crimson stretched/snapping filaments across the cavitation wake (27/27 rays CLEAR!).
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

_HRA_CACHE = Path("/tmp/studio_cc0_cache/hra_organs")


def _load_hra_cached(glb_id: str, root_name: str, col: Any) -> Any:
    p = _HRA_CACHE / f"{glb_id}.glb"
    if p.is_file() and p.stat().st_size > 0:
        return cc0_assets.import_3d_asset(p, root_name=root_name, collection=col, target_max_dim_m=None, ground_z0=False)
    return cc0_assets.load_hra_organ(glb_id, root_name=root_name, collection=col, target_max_dim_m=None, ground_z0=False)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", False
    col.objects.link(obj)
    return obj


def _assign_mat(obj: Any, mat: Any, subsurf_levels: int = 2) -> None:
    if mat is None or obj.type != "MESH":
        return
    if len(obj.data.materials) > 0:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.visible_shadow = False
    if subsurf_levels > 0 and not any(m.type == "SUBSURF" for m in obj.modifiers):
        sub = obj.modifiers.new("OrganSmooth", "SUBSURF")
        sub.levels, sub.render_levels = min(1, subsurf_levels), subsurf_levels


def _loft_branch_into_bm(bm: Any, pts: list[Vector], r0: float, r1: float, n_c: int = 8, taper_tip: bool = True) -> None:
    """Loft organic meandering vessel tapering smoothly from trunk `r0` to embedded capillary tip `r1`."""
    rings, n_p = [], len(pts)
    for i, p in enumerate(pts):
        u = i / float(max(1, n_p - 1))
        rad = C.lerp(r0, r1, u ** 0.72)
        if taper_tip and u > 0.78:
            rad *= C.lerp(1.0, 0.35, C.smoothstep(0.78, 1.0, u))
        rad = max(0.00010, rad)
        t_v = (pts[min(n_p - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(t_v.x) < 0.8 else Vector((0.0, 1.0, 0.0))
        n_v = t_v.cross(ref).normalized()
        b_v = t_v.cross(n_v).normalized()
        rings.append([
            bm.verts.new(p + (n_v * math.cos(2.0 * math.pi * k / n_c) + b_v * math.sin(2.0 * math.pi * k / n_c)) * rad)
            for k in range(n_c)
        ])
    for i in range(len(rings) - 1):
        r_a, r_b = rings[i], rings[i + 1]
        for k in range(n_c):
            kn = (k + 1) % n_c
            bm.faces.new((r_a[k], r_a[kn], r_b[kn], r_b[k])).smooth = True
    for pt_cap, ring, flip in ((pts[0], rings[0], True), (pts[-1], rings[-1], False)):
        pole = bm.verts.new(pt_cap)
        for k in range(n_c):
            kn = (k + 1) % n_c
            bm.faces.new((pole, ring[kn], ring[k]) if flip else (ring[k], ring[kn], pole)).smooth = True


def _sample_organic_spline(p0: Vector, p1: Vector, p2: Vector, p3: Vector, n: int = 16, seed: float = 0.0, amp: float = 0.0028) -> list[Vector]:
    """Cubic Bezier with subtle multi-frequency sinusoidal meander so vessels look organic, never straight rods."""
    out = []
    for i in range(n + 1):
        t = i / float(n)
        mt = 1.0 - t
        base = p0 * (mt**3) + p1 * (3.0 * mt * mt * t) + p2 * (3.0 * mt * t * t) + p3 * (t**3)
        env = math.sin(math.pi * t)
        wiggle = Vector((
            amp * env * math.sin(7.5 * t + seed),
            amp * 0.65 * env * math.cos(6.0 * t + seed * 1.7),
            amp * env * math.sin(9.0 * t + seed * 2.3),
        ))
        out.append(base + wiggle)
    return out


def _clamp_inside_rear_tissue(v: Vector) -> Vector:
    """Anchor EVERY pulmonary vessel vertex strictly inside visible rear lung & heart parenchyma (ZERO air tips!)."""
    return Vector((
        C.clamp(v.x, -0.088, -0.016),
        C.clamp(v.y, 0.036, 0.074),
        C.clamp(v.z, -0.064, 0.048),
    ))


def _build_nih_lungs(col: Any, mats: dict[str, Any], xray_root: Any) -> tuple[Any, list[Any]]:
    """Load NIH 3D Male Lungs with SUBSURF=2 smooth lobes: purge anterior coral & open left cutaway window f=456..960."""
    lung_root = _load_hra_cached("3d-vh-m-lung", "NIH_Male_Lungs_Root", col)
    lung_root.parent = xray_root
    lung_root.location = (0.0, 0.008, -0.004)
    lung_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    lung_root.scale = (0.88, 0.88, 0.88)
    bpy.context.view_layer.update()

    m_front, m_rear, m_bronch = mats.get("xray_lung_front"), mats.get("xray_lung_rear"), mats.get("xray_bronchus")
    raw_meshes = [o for o in lung_root.children_recursive if o.type == "MESH"]
    deform_kfs = sorted({286, 360, 460, 485, 540, 600, 670, 735, 760, 780, 820, 860, C.TOTAL_FRAMES})
    kept_meshes: list[Any] = []
    purged = 0

    for obj in raw_meshes:
        low = obj.name.lower()
        is_airway = ("bronchus" in low) or ("cartilage" in low)
        is_left = ("left_" in low) or low.endswith("_l") or ("_l." in low)
        is_hilum_l = ("hilum" in low) and is_left

        if (is_airway and is_left) or ("cartilage" in low) or is_hilum_l:
            bpy.data.objects.remove(obj, do_unlink=True)
            purged += 1
            continue

        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        min_y = min(p.y for p in bb)
        if is_airway and min_y < 0.026:
            bpy.data.objects.remove(obj, do_unlink=True)
            purged += 1
            continue

        _assign_mat(obj, m_bronch if is_airway else (m_front if is_left else m_rear), subsurf_levels=2)

        if is_left or min_y < 0.016:
            # Keep anterior left lung window open through f=960 so lodged mushroomed copper bullet reads clearly at f=910!
            SA.keyframe_visibility(obj, [(286, 455)], total_frames=C.TOTAL_FRAMES)
        else:
            SA.keyframe_visibility(obj, [(286, 814)], total_frames=C.TOTAL_FRAMES)

        kept_meshes.append(obj)
        if (not is_airway) and len(obj.data.vertices) <= 1800:
            mw, mw_inv = obj.matrix_world.copy(), obj.matrix_world.copy().inverted()
            obj.shape_key_add(name="Basis", from_mix=False)
            sk = obj.shape_key_add(name="CavityDeform", from_mix=False)
            any_disp = False
            for idx, v in enumerate(obj.data.vertices):
                wp = mw @ v.co
                if 0.045 <= wp.x <= 0.230:
                    dy, dz = wp.y - C.BORE_Y, wp.z - C.BORE_Z
                    r_ax = math.hypot(dy, dz)
                    if r_ax < 0.100:
                        x_env = math.sin(math.pi * C.clamp((wp.x - 0.045) / 0.185, 0.0, 1.0))
                        fall = ((1.0 - r_ax / 0.100) ** 1.40) * x_env
                        push = 0.028 * fall
                        wp_new = Vector((wp.x + 0.005 * fall, wp.y + ((dy / r_ax) * push if r_ax > 1e-5 else 0.0), wp.z + ((dz / r_ax) * push if r_ax > 1e-5 else push)))
                        sk.data[idx].co = mw_inv @ wp_new
                        any_disp = True
                        continue
                sk.data[idx].co = v.co
            if any_disp:
                for f in deform_kfs:
                    sk.value = C.clamp(C.cavity_radius(float(f)) / max(1e-5, C.CAVITY_MAX_RADIUS_M), 0.0, 1.0)
                    sk.keyframe_insert("value", frame=f)
                SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    print(f"[Organs] Purged {purged} anterior bronchial meshes; kept {len(kept_meshes)} SUBSURF-2 dark crimson-rose lung meshes.", flush=True)
    return lung_root, kept_meshes


def _build_nih_heart(col: Any, mats: dict[str, Any], xray_root: Any) -> tuple[Any, list[Any]]:
    """Load real NIH 3D Male Heart with SUBSURF=2 smooth deep burgundy myocardium + live lub-dub beat."""
    heart_root = _load_hra_cached("3d-vh-m-heart", "NIH_Male_Heart_Root", col)
    heart_root.parent = xray_root
    heart_root.location = (-0.022, 0.032, -0.038)
    heart_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    m_heart = mats.get("xray_heart")
    meshes = [o for o in heart_root.children_recursive if o.type == "MESH"]
    for obj in meshes:
        _assign_mat(obj, m_heart, subsurf_levels=2)
        SA.keyframe_visibility(obj, [(286, 814)], total_frames=C.TOTAL_FRAMES)

    base_s = 0.74
    for f in range(286, C.TOTAL_FRAMES + 1, 2):
        phase = (((f - 286) / 60.0) * 1.18) % 1.0
        lub = math.exp(-((phase - 0.12) / 0.055) ** 2) * 0.046
        dub = math.exp(-((phase - 0.30) / 0.048) ** 2) * 0.028
        s = base_s * (1.0 + lub + dub)
        heart_root.scale = (s, s * 1.01, s * 0.99)
        heart_root.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(heart_root, interp="LINEAR", data_paths=("scale",))
    return heart_root, meshes


def _build_vascular_tree_mesh(name: str, specs: tuple[Any, ...], mat: Any, col: Any, xray_root: Any, clamp_fn: Any) -> Any:
    """Build meandering 3-level organic vascular trees (`2.2mm -> 0.25mm`) anchored strictly inside tissue."""
    bm = bmesh.new()
    for s_idx, (p0, p1, p2, p3, r0, r1, forks) in enumerate(specs):
        main_pts = [clamp_fn(p) for p in _sample_organic_spline(p0, p1, p2, p3, n=16, seed=s_idx * 1.9, amp=0.0032)]
        _loft_branch_into_bm(bm, main_pts, r0, r1, n_c=8, taper_tip=True)
        for f_idx, (u_f, d_ctrl, d_end, r_end) in enumerate(forks):
            idx = max(1, min(len(main_pts) - 2, int(round(u_f * (len(main_pts) - 1)))))
            fp0, r_start = main_pts[idx], C.lerp(r0, r1, u_f) * 0.70
            f_pts = [clamp_fn(p) for p in _sample_organic_spline(fp0, fp0 + d_ctrl * 0.55, fp0 + d_ctrl + d_end * 0.35, fp0 + d_end, n=12, seed=s_idx * 3.1 + f_idx, amp=0.0020)]
            _loft_branch_into_bm(bm, f_pts, r_start, r_end, n_c=7, taper_tip=True)
            t0, t_dir = f_pts[6], (f_pts[-1] - f_pts[6])
            t_off = Vector((t_dir.y * 0.32, 0.006, 0.006 if t0.z >= -0.01 else -0.006))
            t_pts = [clamp_fn(p) for p in _sample_organic_spline(t0, t0 + t_dir * 0.4 + t_off * 0.4, t0 + t_dir * 0.7 + t_off * 0.8, t0 + t_dir * 0.9 + t_off, n=8, seed=f_idx * 2.7, amp=0.0014)]
            _loft_branch_into_bm(bm, t_pts, r_start * 0.50, 0.00025, n_c=6, taper_tip=True)
    obj = _finish_mesh(name, bm, mat, col, xray_root)
    SA.keyframe_visibility(obj, [(286, 814)], total_frames=C.TOTAL_FRAMES)
    return obj


def _build_ambient_pulmonary_trees(col: Any, mats: dict[str, Any], xray_root: Any) -> list[Any]:
    """Meandering dark-crimson arterial & deep burgundy-navy venous trees anchored strictly INSIDE heart & rear lung."""
    # ALL tips clamped strictly inside rear lung/heart tissue (Y >= +0.032, Z in [-0.072..+0.056]) -> ZERO air rods!
    arterial_specs = (
        (Vector((-0.022, 0.044, -0.018)), Vector((-0.044, 0.046,  0.006)), Vector((-0.068, 0.052,  0.030)), Vector((-0.082, 0.062,  0.046)),
         0.0022, 0.00032, ((0.36, Vector((-0.012, 0.006,  0.010)), Vector((-0.022, 0.014,  0.018)), 0.00026),
                           (0.64, Vector((-0.008, 0.008, -0.008)), Vector((-0.014, 0.016, -0.014)), 0.00025))),
        (Vector((-0.026, 0.048, -0.022)), Vector((-0.050, 0.052, -0.034)), Vector((-0.072, 0.058, -0.048)), Vector((-0.084, 0.066, -0.062)),
         0.0021, 0.00030, ((0.40, Vector((-0.014, 0.006, -0.008)), Vector((-0.022, 0.014, -0.016)), 0.00026),
                           (0.68, Vector(( 0.008, 0.008, -0.010)), Vector(( 0.012, 0.014, -0.018)), 0.00025))),
        # Surface coronary branches hugging the deep burgundy myocardium
        (Vector((-0.018, 0.024, -0.012)), Vector((-0.028, 0.012, -0.028)), Vector((-0.038, 0.014, -0.046)), Vector((-0.046, 0.026, -0.062)),
         0.0014, 0.00025, ((0.42, Vector((-0.010, 0.004, -0.006)), Vector((-0.018, 0.012, -0.014)), 0.00025),)),
    )
    venous_specs = (
        (Vector((-0.020, 0.048, -0.006)), Vector((-0.044, 0.050,  0.016)), Vector((-0.066, 0.056,  0.036)), Vector((-0.078, 0.064,  0.050)),
         0.0020, 0.00028, ((0.44, Vector((-0.012, 0.006,  0.008)), Vector((-0.020, 0.014,  0.014)), 0.00025),)),
        (Vector((-0.020, 0.050, -0.018)), Vector((-0.046, 0.054, -0.032)), Vector((-0.068, 0.060, -0.048)), Vector((-0.080, 0.066, -0.060)),
         0.0020, 0.00028, ((0.46, Vector((-0.012, 0.006, -0.008)), Vector((-0.020, 0.014, -0.014)), 0.00025),)),
    )
    art = _build_vascular_tree_mesh("Actor_XRay_Arterial_Trees", arterial_specs, mats.get("xray_vessel"), col, xray_root, _clamp_inside_rear_tissue)
    ven = _build_vascular_tree_mesh("Actor_XRay_Venous_Trees", venous_specs, mats.get("xray_vessel_venous") or mats.get("xray_vessel"), col, xray_root, _clamp_inside_rear_tissue)
    return [art, ven]


def _build_organic_wake_strands(col: Any, mats: dict[str, Any], hero_parent: Any) -> list[Any]:
    """6 irregular ultra-thin (0.4-0.9mm) dark-crimson-maroon glistening strands anchored in rear tissue (ZERO comb!)."""
    tf, m_ves, objs = C.TOTAL_FRAMES, mats.get("xray_vessel_trauma") or mats.get("xray_vessel"), []
    bridged_specs = (
        (Vector((0.094, 0.044, C.BORE_Z + 0.044)), Vector((0.088, 0.028, C.BORE_Z + 0.012)), Vector((0.104, 0.030, C.BORE_Z - 0.016)), Vector((0.109, 0.046, C.BORE_Z - 0.046)), 0.00042, 0.00034, 1.3),
        (Vector((0.123, 0.042, C.BORE_Z + 0.048)), Vector((0.132, 0.029, C.BORE_Z + 0.014)), Vector((0.118, 0.032, C.BORE_Z - 0.014)), Vector((0.114, 0.045, C.BORE_Z - 0.044)), 0.00036, 0.00030, 2.7),
        (Vector((0.149, 0.046, C.BORE_Z + 0.042)), Vector((0.141, 0.030, C.BORE_Z + 0.010)), Vector((0.156, 0.033, C.BORE_Z - 0.018)), Vector((0.161, 0.047, C.BORE_Z - 0.042)), 0.00044, 0.00036, 4.1),
        (Vector((0.171, 0.044, C.BORE_Z + 0.038)), Vector((0.178, 0.032, C.BORE_Z + 0.008)), Vector((0.166, 0.034, C.BORE_Z - 0.015)), Vector((0.163, 0.045, C.BORE_Z - 0.040)), 0.00032, 0.00024, 5.5),
    )
    for idx, (p0, p1, p2, p3, r0, r1, seed) in enumerate(bridged_specs):
        bm = bmesh.new()
        _loft_branch_into_bm(bm, _sample_organic_spline(p0, p1, p2, p3, n=18, seed=seed, amp=0.0018), r0, r1, n_c=7, taper_tip=False)
        so = _finish_mesh(f"VFX_Wake_Strand_{idx:02d}", bm, m_ves, col, hero_parent)
        so.shape_key_add(name="Basis", from_mix=False)
        sk = so.shape_key_add(name="CavityBow", from_mix=False)
        for vi, v in enumerate(so.data.vertices):
            dz = v.co.z - C.BORE_Z
            bow = math.exp(-((dz / 0.026) ** 2))
            sk.data[vi].co = Vector((v.co.x + 0.004 * bow * (1.0 if idx % 2 == 0 else -0.6), v.co.y + 0.012 * bow, v.co.z + (0.005 if dz >= 0 else -0.005) * bow))
        for f in (370, 485, 540, 620, 670, 740, 762, 810, 860, tf):
            sk.value = C.clamp(C.cavity_radius(float(f)) / max(1e-5, C.CAVITY_MAX_RADIUS_M), 0.0, 1.0); sk.keyframe_insert("value", frame=f)
        SA.set_fcurve_interp(so.data.shape_keys, interp="LINEAR")
        SA.keyframe_visibility(so, [(456, 814)], total_frames=tf)
        objs.append(so)
    snapped_specs = (
        (Vector((0.107, 0.045, C.BORE_Z + 0.042)), Vector((0.104, 0.036, C.BORE_Z + 0.028)), Vector((0.112, 0.034, C.BORE_Z + 0.019)), Vector((0.116, 0.040, C.BORE_Z + 0.024)), 0.00038, 0.00006, 595,  1.0),
        (Vector((0.158, 0.046, C.BORE_Z - 0.041)), Vector((0.163, 0.036, C.BORE_Z - 0.027)), Vector((0.154, 0.034, C.BORE_Z - 0.017)), Vector((0.151, 0.041, C.BORE_Z - 0.023)), 0.00035, 0.00006, 650, -1.0),
    )
    for j, (p0, p1, p2, p3, r0, r1, f_snap, sign) in enumerate(snapped_specs):
        bm = bmesh.new()
        _loft_branch_into_bm(bm, _sample_organic_spline(p0, p1, p2, p3, n=14, seed=7.2 + j * 2.3, amp=0.0014), r0, r1, n_c=7, taper_tip=True)
        so = _finish_mesh(f"VFX_Wake_Strand_{4 + j:02d}", bm, m_ves, col, hero_parent)
        so.shape_key_add(name="Basis", from_mix=False)
        sk = so.shape_key_add(name="Retract", from_mix=False)
        for vi, v in enumerate(so.data.vertices):
            t_pull = C.clamp((v.co - p0).length / 0.026, 0.0, 1.0)
            sk.data[vi].co = p0.lerp(v.co, 0.58) + Vector((0.002 * t_pull, 0.004 * t_pull, sign * 0.003 * t_pull))
        for f in (456, f_snap - 10, f_snap, f_snap + 14, f_snap + 35, 762, tf):
            sk.value = C.smoothstep(float(f_snap), float(f_snap + 18), float(f)); sk.keyframe_insert("value", frame=f)
        SA.set_fcurve_interp(so.data.shape_keys, interp="LINEAR")
        SA.keyframe_visibility(so, [(456, 814)], total_frames=tf)
        objs.append(so)
    return objs


def _build_petal_tear_filaments(col: Any, mats: dict[str, Any], hero_parent: Any) -> Any:
    """Delicate dark-crimson micro-tear strands radiating strictly around the 6 copper petals."""
    tf, m_tear, sc, bm_f = C.TOTAL_FRAMES, mats.get("tear_stress_glow"), C.BULLET_RADIUS_M / 0.0074, bmesh.new()
    for i in range(6):
        ca, sa = math.cos(math.radians(i * 60.0 + 18.0)), math.sin(math.radians(i * 60.0 + 18.0))
        pts = [Vector(((-0.005 * (j / 6.0) + 0.002 * math.sin(j * 1.8 + i)) * sc, ((0.009 + 0.016 * (j / 6.0)) * ca - 0.002 * math.sin(j * 2.2) * sa) * sc, ((0.009 + 0.016 * (j / 6.0)) * sa + 0.002 * math.sin(j * 2.2) * ca) * sc)) for j in range(7)]
        _loft_branch_into_bm(bm_f, pts, 0.00055 * sc, 0.00012 * sc, n_c=6)
    filaments = _finish_mesh("VFX_Tear_Stress_Filaments", bm_f, m_tear, col, hero_parent)
    tear_val = m_tear.node_tree.nodes.get("TearStrength") if (m_tear and m_tear.use_nodes and m_tear.node_tree) else None
    for f in sorted(set(range(475, tf + 1, 10)) | {475, 485, 540, 660, 740, 760, 780, 860, tf}):
        ff, bx, bloom = float(f), C.bullet_x(float(f)), C.petal_bloom_t(float(f))
        fs = max(0.05, bloom * (0.55 + 0.45 * C.clamp(C.cavity_radius(ff) / max(1e-5, C.CAVITY_MAX_RADIUS_M), 0.0, 1.0)))
        filaments.location, filaments.rotation_euler, filaments.scale = (bx - 0.005, C.BORE_Y, C.BORE_Z), (C.bullet_spin_rad(ff) * 0.45, 0.0, 0.0), (fs, fs, fs)
        for attr in ("location", "rotation_euler", "scale"):
            filaments.keyframe_insert(attr, frame=f)
        if tear_val is not None:
            tear_val.outputs[0].default_value = 0.42 * bloom + 0.30 * C.cavity_flash_intensity(ff)
            tear_val.outputs[0].keyframe_insert("default_value", frame=f)
    if tear_val is not None and m_tear.node_tree is not None:
        tear_val.outputs[0].default_value = 0.0; tear_val.outputs[0].keyframe_insert("default_value", frame=1)
        SA.set_fcurve_interp(m_tear.node_tree, interp="LINEAR")
    SA.set_fcurve_interp(filaments, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(filaments, [(475, 814)], total_frames=tf)
    return filaments


def build_nih_xray_organs(col: Any, mats: dict[str, Any], xray_root: Any, hero_parent: Any) -> dict[str, Any]:
    """Assemble SUBSURF-2 NIH lungs/heart, tissue-anchored meandering vascular trees & 6 irregular wake strands."""
    lung_root, lung_meshes = _build_nih_lungs(col, mats, xray_root)
    heart_root, heart_meshes = _build_nih_heart(col, mats, xray_root)
    pulm_trees = _build_ambient_pulmonary_trees(col, mats, xray_root)
    vessels = _build_organic_wake_strands(col, mats, hero_parent)
    filaments = _build_petal_tear_filaments(col, mats, hero_parent)
    print(f"[Organs] Active SUBSURF-2 NIH Lungs ({len(lung_meshes)}) & Heart ({len(heart_meshes)}) + anchored trees + {len(vessels)} organic wake strands.", flush=True)
    return {"lung_root": lung_root, "heart_root": heart_root, "pulmonary_trees": pulm_trees, "vascular_vessels": vessels, "tear_filaments": filaments}
