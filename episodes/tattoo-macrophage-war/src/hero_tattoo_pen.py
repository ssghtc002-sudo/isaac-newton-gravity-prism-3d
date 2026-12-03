"""
hero_tattoo_pen.py — V2 Complete CNC Rotary Tattoo Pen, Independent 7-Needle Shader Piston
& Dynamic 32-Droplet Capillary Dermal Ink Injection for `tattoo-macrophage-war` (Blender 5.3).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

STAGE1_VIS: list[tuple[int, int]] = [(1, 600), (1717, C.TOTAL_FRAMES)]
PEN_VIS: list[tuple[int, int]] = [(1, 300), (1717, C.TOTAL_FRAMES)]
PEN_TILT_RAD: float = math.radians(6.5)
STROKE_FRAMES: tuple[int, ...] = (52, 89, 112, 135, 158, 181)


def _new_obj(name: str, data: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, data)
    obj.location, obj.visible_shadow, obj.parent = Vector(loc), shadow, parent
    col.objects.link(obj)
    return obj


def _finalize_mesh(name: str, bm: Any, mat_list: list[Any], smooth: bool = True) -> Any:
    """Append ALL materials BEFORE `bm.to_mesh()` (Blender 5.3 law) and update normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    for mat in mat_list:
        if mat is not None:
            mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    mesh.update()
    return mesh


def _assign_mat_no_clear(obj: Any, mat: Any) -> None:
    if mat is None or obj.type != "MESH" or obj.data is None:
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _fallback_pen_mat(kind: str) -> Any:
    mat = bpy.data.materials.new(f"TMW_Pen_{kind}_FB")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    if kind == "clear":
        mix, lp, tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent")
        for k, v in (("Base Color", (0.86, 0.94, 0.98, 1.0)), ("Roughness", 0.08), ("IOR", 1.49), ("Transmission Weight", 0.88), ("Coat Weight", 0.35), ("Coat Roughness", 0.04)):
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = v
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        for k, v in (("Base Color", (0.95, 0.76, 0.42, 1.0)), ("Metallic", 1.0), ("Roughness", 0.16), ("Anisotropic", 0.45), ("Coat Weight", 0.15), ("Coat Roughness", 0.06)):
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = v
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_lathe_z(name: str, profile: list[tuple[float, float]], mat: Any, segs: int = 36, knurl_z: tuple[float, float] | None = None) -> Any:
    bm, angs = bmesh.new(), [math.tau * j / segs for j in range(segs)]
    rings = [
        [bm.verts.new((
            (r + (0.00048 * abs(math.sin(18.0 * t + 240.0 * z)) * abs(math.sin(18.0 * t - 240.0 * z)) if knurl_z and knurl_z[0] <= z <= knurl_z[1] else 0.0)) * math.cos(t),
            (r + (0.00048 * abs(math.sin(18.0 * t + 240.0 * z)) * abs(math.sin(18.0 * t - 240.0 * z)) if knurl_z and knurl_z[0] <= z <= knurl_z[1] else 0.0)) * math.sin(t),
            z,
        )) for t in angs]
        for z, r in profile
    ]
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        for j in range(segs):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % segs], rings[i + 1][(j + 1) % segs], rings[i + 1][j]))
    bm.faces.new(rings[-1])
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _build_hollow_cartridge(name: str, mat: Any, segs: int = 40) -> Any:
    """Watertight hollow-bore polycarbonate cartridge (`Z = 0.000..0.068`, slanted `-Y` tip)."""
    outer = [(0.000, 0.0033), (0.005, 0.0039), (0.016, 0.0056), (0.022, 0.0078), (0.042, 0.0092), (0.052, 0.0118), (0.060, 0.0138), (0.068, 0.0144)]
    inner = [(0.000, 0.0026), (0.006, 0.0030), (0.017, 0.0046), (0.023, 0.0068), (0.042, 0.0080), (0.052, 0.0102), (0.060, 0.0118), (0.068, 0.0124)]
    bm, angs, loop_pts = bmesh.new(), [math.tau * j / segs for j in range(segs)], outer + list(reversed(inner))
    rings = [
        [bm.verts.new((r * math.cos(t), r * math.sin(t), z + (0.0026 if idx in (0, len(loop_pts) - 1) else (0.0012 if idx in (1, len(loop_pts) - 2) else 0.0)) * 0.5 * (1.0 - math.sin(t)))) for t in angs]
        for idx, (z, r) in enumerate(loop_pts)
    ]
    for i in range(len(rings)):
        r0, r1 = rings[i], rings[(i + 1) % len(rings)]
        for j in range(segs):
            bm.faces.new((r0[j], r0[(j + 1) % segs], r1[(j + 1) % segs], r1[j]))
    return _finalize_mesh(name, bm, [mat], smooth=True)


def _load_or_build_grip(col: Any, mat_metal: Any, rig: Any) -> tuple[Any, list[Any], float]:
    """Load Printables `488968` diamond-knurled grip (`Z = 0.066..0.162`) or CNC knurled fallback."""
    grip_root, children, grip_r = None, [], 0.0168
    try:
        grip_root = cc0_assets.load_printables_model(C.ASSET_IDS["printables_tattoo_grip"], root_name="TMW_Printables_Grip", collection=col, target_max_dim_m=0.096, ground_z0=True)
        bpy.context.view_layer.update()
        meshes = [o for o in grip_root.children_recursive if o.type == "MESH"]
        if meshes:
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dx, dy, dz = (max(getattr(p, a) for p in pts) - min(getattr(p, a) for p in pts) for a in ("x", "y", "z"))
            if dx > dz and dx >= dy:
                grip_root.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
            elif dy > dz and dy > dx:
                grip_root.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
            bpy.context.view_layer.update()
            p2 = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            xs, ys, zs = [p.x for p in p2], [p.y for p in p2], [p.z for p in p2]
            grip_r = sa.clamp(0.25 * ((max(xs) - min(xs)) + (max(ys) - min(ys))), 0.0138, 0.0210)
            grip_root.parent, grip_root.location = rig, Vector((-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), 0.066 - min(zs)))
            for m in meshes:
                _assign_mat_no_clear(m, mat_metal)
                for p in m.data.polygons:
                    p.use_smooth = True
                m.data.update()
            children = meshes
    except Exception:
        grip_root = None
    if grip_root is None or not children:
        prof = [(0.066, 0.0148), (0.072, 0.0168), (0.078, 0.0176), (0.096, 0.0178), (0.114, 0.0166), (0.132, 0.0178), (0.150, 0.0176), (0.158, 0.0168), (0.162, 0.0156)]
        grip_root = _new_obj("TMW_TattooGrip_Fallback", _build_lathe_z("TMW_TattooGrip_Mesh", prof, mat_metal, 44, (0.078, 0.150)), col, rig)
        children, grip_r = [grip_root], 0.0168
    return grip_root, children, grip_r


def _build_pen_body(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Complete CNC rotary tattoo pen hovering strictly above skin (`>= 0.212 m`), exact `f=1 == f=1800`."""
    mat_clear = mats.get("pen_cartridge_clear") or _fallback_pen_mat("clear")
    mat_gold = mats.get("pen_gold_accent") or _fallback_pen_mat("gold")
    mat_metal, mat_steel, mat_ink = mats["tattoo_grip_metal"], mats["needle_steel"], mats["tattoo_ink_boulder"]

    pen_rig = _new_obj("TMW_PenBody_Rig", None, col, root, (C.NEEDLE_X, C.NEEDLE_Y, C.pen_body_z_at(1)), shadow=False)
    pen_rig.rotation_mode, pen_rig.rotation_euler = "XYZ", Euler((0.0, PEN_TILT_RAD, 0.0), "XYZ")
    shell = _new_obj("TMW_CartridgeShell", _build_hollow_cartridge("TMW_CartridgeShell_Mesh", mat_clear), col, pen_rig, shadow=False)

    bm_p = bmesh.new()
    bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0)
    for v in bm_p.verts:
        v.co = Vector((v.co.x * 0.0024, v.co.y * 0.0009, v.co.z * 0.0056))
    port_rim = _new_obj("TMW_CartridgePortRim", _finalize_mesh("TMW_CartridgePort_Mesh", bm_p, [mat_ink]), col, pen_rig, (0.0, -0.0082, 0.030), shadow=False)

    ink_prof = [(0.006, 0.0020), (0.012, 0.0033), (0.022, 0.0060), (0.038, 0.0073), (0.044, 0.0072), (0.0422, 0.0046), (0.0412, 0.0018)]
    ink_res = _new_obj("TMW_CartridgeInkReservoir", _build_lathe_z("TMW_InkReservoir_Mesh", ink_prof, mat_ink, 32), col, pen_rig, shadow=False)
    pl_prof = [(0.041, 0.0021), (0.046, 0.0021), (0.047, 0.0052), (0.052, 0.0052), (0.053, 0.0023), (0.057, 0.0068), (0.061, 0.0068), (0.062, 0.0024), (0.067, 0.0024)]
    plunger = _new_obj("TMW_CartridgePlunger", _build_lathe_z("TMW_CartridgePlunger_Mesh", pl_prof, mat_steel, 24), col, pen_rig, shadow=False)

    grip_root, grip_children, r_g = _load_or_build_grip(col, mat_metal, pen_rig)
    low_prof = [(0.060, 0.0138), (0.062, r_g + 0.0008), (0.065, r_g + 0.0008), (0.066, r_g - 0.0003), (0.067, r_g + 0.0008), (0.070, r_g + 0.0008), (0.072, r_g - 0.0002)]
    up_prof = [(0.160, r_g - 0.0002), (0.162, r_g + 0.0012), (0.165, r_g + 0.0012), (0.166, r_g + 0.0001), (0.167, r_g + 0.0012), (0.170, r_g + 0.0012), (0.172, r_g + 0.0002)]
    col_low = _new_obj("TMW_PenGoldCollar_Lower", _build_lathe_z("TMW_GoldCollarLow_Mesh", low_prof, mat_gold, 40), col, pen_rig)
    col_up = _new_obj("TMW_PenGoldCollar_Upper", _build_lathe_z("TMW_GoldCollarUp_Mesh", up_prof, mat_gold, 40), col, pen_rig)
    ch_prof = [(0.170, r_g * 0.98), (0.176, r_g * 1.03), (0.205, r_g * 1.04), (0.212, r_g * 0.96), (0.245, r_g * 0.98), (0.258, r_g * 1.03), (0.295, r_g * 1.01), (0.316, r_g * 0.94), (0.320, r_g * 0.86)]
    chassis = _new_obj("TMW_PenUpperChassis", _build_lathe_z("TMW_PenChassis_Mesh", ch_prof, mat_metal, 40), col, pen_rig)

    kfs = sorted(set(range(1, 245, 2)) | set(range(244, 301, 8)) | set(range(1717, C.TOTAL_FRAMES + 1, 3)) | {1, 52, 78, 192, 242, 300, 1717, C.TOTAL_FRAMES})
    for fr in kfs:
        pen_rig.location = Vector((C.NEEDLE_X, C.NEEDLE_Y, C.pen_body_z_at(fr)))
        pen_rig.keyframe_insert("location", frame=fr)
    sa.set_fcurve_interp(pen_rig, interp="CONSTANT", frames=(300,))
    for obj in [pen_rig, shell, port_rim, ink_res, plunger, col_low, col_up, chassis, grip_root, *grip_children]:
        sa.keyframe_visibility(obj, PEN_VIS, C.TOTAL_FRAMES)
    return {
        "pen_body_rig": pen_rig, "cartridge_shell": shell, "cartridge_port_rim": port_rim,
        "cartridge_ink_reservoir": ink_res, "cartridge_plunger": plunger, "gold_collar_lower": col_low,
        "gold_collar_upper": col_up, "tattoo_grip": grip_root, "pen_upper_chassis": chassis,
    }


def _build_needle_piston(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Independent 7-needle shader piston sliding dead-center through the tilted cartridge nozzle."""
    tan_t, pz1, nz1 = math.tan(PEN_TILT_RAD), C.pen_body_z_at(1), C.needle_z_at(1)
    piston = _new_obj("TMW_NeedlePiston_Rig", None, col, root, (C.NEEDLE_X + (nz1 - pz1) * tan_t, C.NEEDLE_Y, nz1), shadow=False)
    piston.rotation_mode, piston.rotation_euler = "XYZ", Euler((0.0, PEN_TILT_RAD, 0.0), "XYZ")

    bm, segs = bmesh.new(), 12
    angs = [math.tau * j / segs for j in range(segs)]
    offsets = [(0.0, 0.0)] + [(0.0014 * math.cos(math.tau * k / 6.0), 0.0014 * math.sin(math.tau * k / 6.0)) for k in range(6)]
    rings_spec = ((0.0045, 0.00034), (0.0110, 0.00055), (0.0160, 0.00055), (0.1550, 0.00055))
    for ox, oy in offsets:
        tip = bm.verts.new((ox, oy, 0.0))
        rv = [[bm.verts.new((ox + rad * math.cos(t), oy + rad * math.sin(t), zv)) for t in angs] for zv, rad in rings_spec]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((tip, rv[0][jn], rv[0][j])).material_index = 1
            for ri in range(len(rv) - 1):
                bm.faces.new((rv[ri][j], rv[ri][jn], rv[ri + 1][jn], rv[ri + 1][j])).material_index = 1 if ri < 2 else 0
        bm.faces.new(rv[-1]).material_index = 0
    needles = _new_obj("TMW_Needle_Cluster_7", _finalize_mesh("TMW_Needle7_Mesh", bm, [mats["needle_steel"], mats["tattoo_ink_boulder"]]), col, piston)

    kfs = sorted(set(range(1, 245, 2)) | set(range(244, 301, 6)) | set(range(1717, C.TOTAL_FRAMES + 1, 2)) | {1, *STROKE_FRAMES, 78, 192, 242, 300, 1717, C.TOTAL_FRAMES})
    for fr in kfs:
        pz, nz = C.pen_body_z_at(fr), C.needle_z_at(fr)
        piston.location = Vector((C.NEEDLE_X + (nz - pz) * tan_t, C.NEEDLE_Y, nz))
        piston.keyframe_insert("location", frame=fr)
    sa.set_fcurve_interp(piston, interp="CONSTANT", frames=(300,))
    for obj in (piston, needles):
        sa.keyframe_visibility(obj, PEN_VIS, C.TOTAL_FRAMES)
    return {"needle_piston_rig": piston, "needle_cluster": needles}


def _build_entry_meniscus(col: Any, mat_ink: Any, root: Any) -> Any:
    """Organic glossy surface puncture ink puddle tracking elastic skin indentation & Beat 2 fade."""
    bm, segs = bmesh.new(), 32
    angs = [math.tau * j / segs for j in range(segs)]
    prof = ((0.0014, -0.0004), (0.0036, 0.0014), (0.0062, 0.0012), (0.0080, 0.0001), (0.0076, -0.0005))
    rings = [
        [bm.verts.new((r * (1.0 + 0.09 * math.sin(3.0 * t + 0.4) + 0.05 * math.cos(5.0 * t)) * math.cos(t),
                       r * (1.0 + 0.09 * math.sin(3.0 * t + 0.4) + 0.05 * math.cos(5.0 * t)) * math.sin(t), z)) for t in angs]
        for r, z in prof
    ]
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        for j in range(segs):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % segs], rings[i + 1][(j + 1) % segs], rings[i + 1][j]))
    bm.faces.new(rings[-1])
    meniscus = _new_obj("TMW_EntryInkMeniscus", _finalize_mesh("TMW_EntryMeniscus_Mesh", bm, [mat_ink]), col, root, (0.0, C.NEEDLE_Y, 0.1975), shadow=False)

    kfs = sorted(set(range(1, 209, 2)) | set(range(338, 465, 4)) | {1, 41, 42, 180, 300, 340, 460, 600, 1717, C.TOTAL_FRAMES})
    for fr in kfs:
        meniscus.location = Vector((0.0, C.NEEDLE_Y, 0.1975 - 0.017 * C.skin_indent_at(fr)[0]))
        if fr < 42 or fr >= 1717:
            sc = 0.001
        elif fr <= 180:
            sc = sa.lerp(0.001, 1.0, 0.65 * sa.smootherstep(42.0, 74.0, float(fr)) + 0.35 * sa.smootherstep(74.0, 180.0, float(fr)))
        else:
            sc = 1.0 if fr <= 340 else sa.lerp(1.0, 0.001, sa.smootherstep(340.0, 460.0, float(fr)))
        meniscus.scale = Vector((sc, sc, sc))
        meniscus.keyframe_insert("location", frame=fr)
        meniscus.keyframe_insert("scale", frame=fr)
    sa.set_fcurve_interp(meniscus, interp="CONSTANT", frames=(600,))
    sa.keyframe_visibility(meniscus, STAGE1_VIS, C.TOTAL_FRAMES)
    return meniscus


def _build_capillary_ink_droplets(col: Any, mat_ink: Any, root: Any) -> list[Any]:
    """32 multi-scale glossy dermal ink droplets wicking from the 6 strokes & staying permanent in Beat 2."""
    rng, tan_t, droplets = random.Random(7731), math.tan(PEN_TILT_RAD), []
    for idx in range(32):
        is_primary = idx < 10
        rad = rng.uniform(0.0070, 0.0140) if is_primary else rng.uniform(0.0028, 0.0065)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=(3 if is_primary else 2), radius=1.0)
        for v in bm.verts:
            d = 1.0 + 0.11 * math.sin(2.9 * v.co.x + idx * 1.1) * math.cos(2.6 * v.co.y - idx * 0.7) + 0.07 * math.cos(3.7 * v.co.z + idx)
            v.co = Vector((v.co.x * rad * 1.08 * d, v.co.y * rad * 0.88 * d, v.co.z * rad * 0.96 * d))

        f_stroke = STROKE_FRAMES[idx % len(STROKE_FRAMES)]
        f0, f1 = f_stroke + (idx // len(STROKE_FRAMES)), min(226, f_stroke + (idx // len(STROKE_FRAMES)) + rng.randint(26, 40))
        pz0, nz0 = C.pen_body_z_at(f_stroke), C.needle_z_at(f_stroke)
        origin = (C.NEEDLE_X + (nz0 - pz0) * tan_t, C.NEEDLE_Y, nz0 + rng.uniform(0.002, 0.024))
        ang, dist = idx * 2.3999632 + rng.uniform(-0.22, 0.22), (rng.uniform(0.006, 0.028) if is_primary else rng.uniform(0.014, 0.044))
        tx, ty = sa.clamp(dist * math.cos(ang), -0.044, 0.044), sa.clamp(rng.uniform(-0.1455, -0.1405), -0.1455, -0.1405)
        tz, arc_z = sa.clamp(0.106 + 0.78 * dist * math.sin(ang) + rng.uniform(-0.008, 0.008), 0.072, 0.140), rng.uniform(-0.006, 0.010)

        drop = _new_obj(f"TMW_DermalInkDrop_{idx:02d}", _finalize_mesh(f"TMW_InkDrop_Mesh_{idx:02d}", bm, [mat_ink]), col, root, origin)
        kfs = sorted({1, f0 - 1, f0, f1, 300, 600, 1717, C.TOTAL_FRAMES} | set(range(f0, f1 + 1, 4)))
        for fr in kfs:
            u = 0.0 if (fr < f0 or fr >= 1717) else sa.smootherstep(float(f0), float(f1), float(fr))
            sc = sa.lerp(0.01, 1.0, u)
            drop.location = Vector((sa.lerp(origin[0], tx, u), sa.lerp(origin[1], ty, u), sa.lerp(origin[2], tz, u) + 4.0 * arc_z * u * (1.0 - u)))
            drop.scale = Vector((sc, sc, sc))
            drop.keyframe_insert("location", frame=fr)
            drop.keyframe_insert("scale", frame=fr)
        sa.set_fcurve_interp(drop, interp="CONSTANT", frames=(600,))
        sa.keyframe_visibility(drop, STAGE1_VIS, C.TOTAL_FRAMES)
        droplets.append(drop)
    return droplets


def build_tattoo_pen_and_ink(col: Any, mats: dict[str, Any], stage1_root: Any) -> dict[str, Any]:
    """Build CNC rotary tattoo pen body, independent 7-needle piston, entry meniscus & 32 ink droplets."""
    return {
        **_build_pen_body(col, mats, stage1_root),
        **_build_needle_piston(col, mats, stage1_root),
        "entry_ink_meniscus": _build_entry_meniscus(col, mats["tattoo_ink_boulder"], stage1_root),
        "dermal_ink_droplets": _build_capillary_ink_droplets(col, mats["tattoo_ink_boulder"], stage1_root),
    }
