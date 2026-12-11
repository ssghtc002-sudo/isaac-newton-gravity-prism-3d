"""hero_ak47.py — Real Blendkit AK-47 Cutaway, Long-Stroke Piston, Bolt, Spring & 7.62mm Ammo (<= 320 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import ak47_contract as C
import cc0_assets as cc0
import studio_animation as SA

_RIFLING_TWIST_M = 0.240
_PART_MATS: dict[str, str] = {
    "Dust Cover": "sapphire_glass", "Handguard": "sapphire_glass",
    "Stock": "walnut_wood", "Grip": "walnut_wood", "Breechblock": "piston_chrome",
    "Barrel": "receiver_steel", "Receiver": "receiver_steel", "Sights": "receiver_steel",
    "Fire Selector": "receiver_steel", "Trigger": "receiver_steel", "Detail": "receiver_steel", "Plane.001": "receiver_steel",
}


def _mat(mats: dict[str, Any], key: str, fallback: str = "receiver_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.025, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new(pt((x, 0.0, 0.0)))] if r <= 1e-6 else [
            bm.verts.new(pt((x, r * math.cos(k * step), r * math.sin(k * step)))) for k in range(segs)
        ] for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm


def _add_tube_x(
    bm: Any, x0: float, x1: float, r_in: float, r_out: float, z0: float, segs: int = 44, xform: Matrix | None = None,
) -> None:
    ch, step = min(0.0005, 0.25 * (r_out - r_in)), 2.0 * math.pi / segs
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    prof = ((x0, r_in + ch), (x0 + ch, r_in), (x1 - ch, r_in), (x1, r_in + ch),
            (x1, r_out - ch), (x1 - ch, r_out), (x0 + ch, r_out), (x0, r_out - ch))
    rings = [[bm.verts.new(pt((x, r * math.cos(k * step), z0 + r * math.sin(k * step)))) for k in range(segs)] for x, r in prof]
    for i, r0 in enumerate(rings):
        r1, sm = rings[(i + 1) % len(rings)], abs(prof[(i + 1) % len(prof)][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = sm


def _add_beveled_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        for v in res["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    edges = [e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts]
    bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def _world_bbox(objs: list[Any]) -> tuple[float, float, float, float, float, float]:
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))


def _load_and_align_ak47(col: Any, mats: dict[str, Any], ak_root: Any, piston_rig: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["ak47_blendkit_id"], root_name="AK47_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = ak_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.AK47_ALIGN_EULER_DEG), "XYZ")
    bk_root.location = Vector((0.0, 0.0, C.AK47_BORE_Z_SHIFT))
    bpy.context.view_layer.update()

    meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    parts: dict[str, Any] = {}
    for o in meshes:
        base = o.name if o.name in _PART_MATS else o.name.split(".")[0]
        parts[base] = o
        _set_mat(o, _mat(mats, _PART_MATS.get(base, "receiver_steel")))

    # Lock bore centerline to Y=0 (charging handle offsets native Z) & muzzle to +0.435m
    _, bx1, by0, by1, _, _ = _world_bbox([parts["Barrel"]] if "Barrel" in parts else meshes)
    bk_root.location.y -= 0.5 * (by0 + by1)
    if abs(bx1 - C.MUZZLE_X) > 0.0015:
        bk_root.location.x += C.MUZZLE_X - bx1
    bpy.context.view_layer.update()

    if "Breechblock" in parts:
        br = parts["Breechblock"]
        mw = br.matrix_world.copy()
        br.parent, br.matrix_parent_inverse, br.matrix_world = piston_rig, Matrix.Identity(4), mw
    return {"bk_root": bk_root, "parts": parts, "bbox": _world_bbox(meshes)}


def _build_gas_system(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    bm_g = bmesh.new()
    _add_tube_x(bm_g, -0.024, C.GAS_PORT_X + 0.002, 0.0052, 0.0074, 0.0, segs=44)
    _add_tube_x(bm_g, 0.052, C.GAS_PORT_X + 0.004, 0.0080, 0.0102, C.GAS_TUBE_Z, segs=44)
    p0, p1 = Vector((C.GAS_PORT_X - 0.004, 0.0, 0.005)), Vector((C.GAS_PORT_X + 0.003, 0.0, C.GAS_TUBE_Z - 0.006))
    q_port = Vector((1.0, 0.0, 0.0)).rotation_difference((p1 - p0).normalized()).to_matrix().to_4x4()
    _add_tube_x(bm_g, 0.0, (p1 - p0).length, 0.0030, 0.0046, 0.0, segs=32, xform=Matrix.Translation(p0) @ q_port)
    glass_obj = _finish_bmesh("AK_Glass_Gas_Tube", bm_g, _mat(mats, "sapphire_glass"), col, parent=parent, cast_shadow=False)

    bm_s = bmesh.new()
    for x0, x1, ri, ro, z0 in ((0.048, 0.062, 0.0098, 0.0124, C.GAS_TUBE_Z), (0.222, 0.246, 0.0098, 0.0132, C.GAS_TUBE_Z),
                               (0.222, 0.248, 0.0072, 0.0112, 0.0), (-0.028, -0.014, 0.0072, 0.0114, 0.0)):
        _add_tube_x(bm_s, x0, x1, ri, ro, z0, segs=36)
    for sy in (-0.0072, 0.0072):
        m_r = Matrix.Translation((C.GAS_PORT_X + 0.001, sy, 0.5 * C.GAS_TUBE_Z)) @ Matrix.Rotation(math.radians(-14.0), 4, "Y")
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=m_r @ Matrix.Diagonal((0.011, 0.0032, 0.026, 1.0)))
    return glass_obj, _finish_bmesh("AK_Gas_Block_Collars", bm_s, _mat(mats, "receiver_steel"), col, parent=parent)


def _build_piston_and_bolt(col: Any, mats: dict[str, Any], piston_rig: Any, bolt_rig: Any) -> tuple[Any, Any]:
    bm_p = bmesh.new()
    piston_prof = (
        (0.015, 0.0000, 0), (0.015, 0.0068, 0), (0.056, 0.0068, 0), (0.062, 0.0052, 0), (0.186, 0.0042, 0),
        (0.194, 0.0058, 0), (0.200, 0.0073, 0), (0.206, 0.0073, 0), (0.207, 0.0060, 1), (0.210, 0.0060, 1),
        (0.211, 0.0074, 0), (0.215, 0.0074, 0), (0.216, 0.0060, 1), (0.219, 0.0060, 1), (0.220, 0.0074, 0),
        (0.224, 0.0074, 0), (0.225, 0.0060, 1), (0.227, 0.0060, 1), (0.228, 0.0074, 0), (0.231, 0.0071, 0),
        (0.231, 0.0050, 0), (0.228, 0.0046, 0), (0.228, 0.0000, 0),
    )
    _revolve_x(bm_p, piston_prof, segs=44, xform=Matrix.Translation((0.0, 0.0, C.GAS_TUBE_Z)))
    _add_beveled_blocks(bm_p, (
        ((-0.022, 0.0, 0.022), (0.095, 0.0135, 0.016), 0), ((-0.028, 0.0, 0.010), (0.078, 0.0170, 0.010), 0),
        ((-0.012, -0.010, 0.014), (0.048, 0.0055, 0.009), 1),
    ), bev=0.0009)
    pair_mats = (_mat(mats, "piston_chrome"), _mat(mats, "receiver_steel"))
    piston_obj = _finish_bmesh("AK_Gas_Piston_Carrier", bm_p, pair_mats, col, parent=piston_rig)

    bm_b = bmesh.new()
    _revolve_x(bm_b, (
        (-0.062, 0.0, 0), (-0.062, 0.0046, 0), (-0.048, 0.0046, 0), (-0.045, 0.0066, 0), (-0.022, 0.0066, 0),
        (-0.022, 0.0050, 0), (-0.024, 0.0048, 1), (-0.024, 0.0014, 1), (-0.021, 0.0011, 1), (-0.021, 0.0, 1),
    ), segs=40)
    _add_beveled_blocks(bm_b, (
        ((-0.027,  0.0078, 0.0), (0.0095, 0.0055, 0.0062), 0), ((-0.027, -0.0078, 0.0), (0.0095, 0.0055, 0.0062), 0),
        ((-0.041, 0.0, 0.0085), (0.0085, 0.0048, 0.0065), 1), ((-0.026, -0.0062, 0.0025), (0.0150, 0.0032, 0.0034), 1),
    ), bev=0.0006)
    return piston_obj, _finish_bmesh("AK_Rotating_Bolt", bm_b, pair_mats, col, parent=bolt_rig)


def _build_recoil_spring(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, float]:
    x0, l0, z0, coils, pts_per, segs, cr, wr = C.RECOIL_SPRING_REAR_X, 0.162, 0.014, 24, 14, 10, 0.0052, 0.0011
    bm, n_steps, rings = bmesh.new(), coils * pts_per, []
    for i in range(n_steps + 1):
        u, th = i / float(n_steps), 2.0 * math.pi * coils * (i / float(n_steps))
        rad = Vector((0.0, math.cos(th), math.sin(th)))
        tang = Vector((l0, -2.0 * math.pi * coils * cr * math.sin(th), 2.0 * math.pi * coils * cr * math.cos(th))).normalized()
        bn, c = tang.cross(rad).normalized(), Vector((l0 * u, cr * math.cos(th), cr * math.sin(th)))
        rings.append([bm.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    spring_obj = _finish_bmesh("AK_Recoil_Spring", bm, _mat(mats, "spring_steel"), col, parent=parent)
    spring_obj.location = (x0, 0.0, z0)

    bm_r = bmesh.new()
    _revolve_x(bm_r, (
        (x0 - 0.008, 0.0, 0), (x0 - 0.008, 0.0064, 0), (x0 + 0.004, 0.0064, 0),
        (x0 + 0.005, 0.0023, 0), (x0 + l0 - 0.008, 0.0023, 0), (x0 + l0 - 0.006, 0.0, 0),
    ), segs=24, xform=Matrix.Translation((0.0, 0.0, z0)))
    return spring_obj, _finish_bmesh("AK_Recoil_Guide_Rod", bm_r, _mat(mats, "receiver_steel"), col, parent=parent), l0


def _build_762_ammo(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    bul_prof = ((-0.0125, 0.0, 0), (-0.0125, 0.0034, 0), (-0.0092, 0.0044, 0), (-0.0032, 0.0044, 0), (-0.0028, 0.0040, 0),
                (-0.0022, 0.0044, 0), (0.0012, 0.0043, 0), (0.0058, 0.0034, 0), (0.0098, 0.0019, 0), (0.0122, 0.0006, 0), (0.0125, 0.0, 0))
    cas_prof = ((-0.0195, 0.0, 1), (-0.0195, 0.0026, 1), (-0.0195, 0.0056, 0), (-0.0178, 0.0056, 0), (-0.0174, 0.0046, 0),
                (-0.0156, 0.0046, 0), (-0.0151, 0.0056, 0), (0.0075, 0.0050, 0), (0.0120, 0.0043, 0), (0.0190, 0.0043, 0),
                (0.0190, 0.0038, 0), (0.0130, 0.0038, 0), (0.0130, 0.0, 0))
    full_prof = cas_prof[:10] + tuple((x + 0.0245, r, 2) for x, r, _ in bul_prof[2:])
    m_tri = (_mat(mats, "brass_casing"), _mat(mats, "piston_chrome"), _mat(mats, "copper_bullet"))

    bm_b = bmesh.new(); _revolve_x(bm_b, bul_prof, segs=44)
    bul = _finish_bmesh("AK_Bullet_762", bm_b, m_tri[2], col)
    bm_c = bmesh.new(); _revolve_x(bm_c, cas_prof, segs=44)
    cas = _finish_bmesh("AK_Brass_Casing", bm_c, m_tri[:2], col)
    bm_f = bmesh.new(); _revolve_x(bm_f, full_prof, segs=40)
    fresh = _finish_bmesh("AK_Fresh_Round", bm_f, m_tri, col)

    bm_m = bmesh.new()
    for loc, ang_deg in (((-0.029, 0.0, -0.047), -11.0), ((-0.023, 0.0, -0.061), -14.0)):
        _revolve_x(bm_m, full_prof, segs=32, xform=Matrix.Translation(loc) @ Matrix.Rotation(math.radians(ang_deg), 4, "Y"))
    mag_stack = _finish_bmesh("AK_Mag_Stack", bm_m, m_tri, col, parent=parent)
    return {"bullet": bul, "casing": cas, "fresh_round": fresh, "mag_stack": mag_stack}


def _build_brand_engraving(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("AK_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0050, 0.00055, 0.00007, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.05
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    obj.location, obj.rotation_euler, obj.parent = C.BRAND_POS, Euler((math.pi * 0.5 - 0.07, 0.0, 0.0), "XYZ"), parent
    _set_mat(obj, _mat(mats, "brand_white"))
    col.objects.link(obj)
    return obj


def _animate_mechanisms(
    hero_root: Any, trig_piv: Any, piston_rig: Any, bolt_rig: Any, spring_obj: Any, spring_l0: float, ammo: dict[str, Any],
) -> None:
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    # Crisp physical AK-47 barrel/rifle recoil kick on shot_fire (f=28), piston_slam (f=290) & bolt_clack (f=875)
    if hero_root is not None:
        for f in SA.collect_adaptive_keyframes(tf, base_step=12, dense_windows=((26, 112), (288, 348), (873, 922))):
            rx, rpitch = C.rifle_recoil_offset(float(f))
            hero_root.location = (rx, 0.0, 0.0)
            hero_root.rotation_euler = (0.0, -math.radians(0.38 * rpitch), 0.0)
            hero_root.keyframe_insert("location", frame=f); hero_root.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(hero_root, interp="LINEAR", data_paths=lr)

    if trig_piv is not None:
        for f in sorted(set(range(12, 65, 2)) | {1, 14, 26, 28, 62, tf}):
            trig_piv.rotation_euler = (0.0, math.radians(C.trigger_pull_deg(float(f))), 0.0)
            trig_piv.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(trig_piv, interp="LINEAR", data_paths=("rotation_euler",))

    for f in SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((264, 310), (462, 502), (755, 892))):
        dx = C.piston_offset_x(float(f))
        piston_rig.location = (dx, 0.0, 0.0); piston_rig.keyframe_insert("location", frame=f)
        bolt_rig.rotation_euler = (math.radians(C.bolt_rot_deg(float(f))), 0.0, 0.0); bolt_rig.keyframe_insert("rotation_euler", frame=f)
        spring_obj.scale = (max(0.22, (spring_l0 + dx) / spring_l0), 1.0, 1.0); spring_obj.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(piston_rig, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(bolt_rig, interp="LINEAR", data_paths=("rotation_euler",))
    SA.set_fcurve_interp(spring_obj, interp="LINEAR", data_paths=("scale",))

    bul = ammo["bullet"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((24, 395),)):
        bx = C.bullet_x(float(f))
        bul.location, bul.rotation_euler = (bx, 0.0, 0.0), (max(0.0, bx - C.CHAMBER_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0)
        bul.keyframe_insert("location", frame=f); bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=lr); SA.keyframe_visibility(bul, [(1, 560)], total_frames=tf)

    cas, prev_e = ammo["casing"], None
    for f in sorted(set(range(1, 627, 4)) | set(range(26, 105, 2)) | set(range(312, 627, 2)) | {1, 315, 460, 626}):
        _, loc, rot = C.casing_eject_pose(float(f))
        prev_e = SA.unwrap_euler_xyz(rot, prev_e)
        cas.location, cas.rotation_euler = loc, prev_e
        cas.keyframe_insert("location", frame=f); cas.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(cas, interp="LINEAR", data_paths=lr); SA.keyframe_visibility(cas, [(1, 626)], total_frames=tf)

    fresh = ammo["fresh_round"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=10, dense_windows=((755, 915),)):
        _, loc, rot = C.fresh_round_pose(float(f))
        fresh.location, fresh.rotation_euler = loc, rot
        fresh.keyframe_insert("location", frame=f); fresh.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(fresh, interp="LINEAR", data_paths=lr); SA.keyframe_visibility(fresh, [(1, tf)], total_frames=tf)


def build_hero_ak47(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble aligned Blendkit AK-47 + sapphire gas tube, chrome piston, 2-lug bolt, spring & 7.62mm ammo."""
    hero_root = local_roots.get("hero")
    ak_root = _make_empty("Hero_AK47_Root", (0.0, 0.0, 0.0), col, parent=hero_root)
    piston_rig = _make_empty("AK_Piston_Rig", (0.0, 0.0, 0.0), col, parent=ak_root)
    bolt_rig = _make_empty("AK_Bolt_Rig", (0.0, 0.0, 0.0), col, parent=piston_rig)

    bk = _load_and_align_ak47(col, mats, ak_root, piston_rig)
    trig_piv = None
    if "Trigger" in bk["parts"]:
        trig_piv = _make_empty("AK_Trigger_Pivot", (-0.088, 0.0, -0.034), col, parent=ak_root)
        bpy.context.view_layer.update()
        tr = bk["parts"]["Trigger"]
        mw = tr.matrix_world.copy()
        tr.parent, tr.matrix_parent_inverse, tr.matrix_world = trig_piv, Matrix.Identity(4), mw
    gas_tube, gas_block = _build_gas_system(col, mats, ak_root)
    piston_obj, bolt_obj = _build_piston_and_bolt(col, mats, piston_rig, bolt_rig)
    spring_obj, rod_obj, spring_l0 = _build_recoil_spring(col, mats, ak_root)
    ammo = _build_762_ammo(col, mats, ak_root)
    engraving = _build_brand_engraving(col, mats, ak_root)
    _animate_mechanisms(hero_root, trig_piv, piston_rig, bolt_rig, spring_obj, spring_l0, ammo)
    return {
        "root": ak_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "piston_rig": piston_rig, "bolt_rig": bolt_rig, "gas_tube": gas_tube, "gas_block": gas_block,
        "piston": piston_obj, "bolt": bolt_obj, "recoil_spring": spring_obj, "guide_rod": rod_obj,
        "engraving": engraving, **ammo,
    }
