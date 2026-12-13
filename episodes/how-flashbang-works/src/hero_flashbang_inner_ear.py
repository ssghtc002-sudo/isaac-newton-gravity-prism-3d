"""hero_flashbang_inner_ear.py — Shared Anatomy Helpers + Carved Trabecular Temporal-Bone Inner Ear."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _set_mat0(obj: Any, mat: Any) -> None:
    if obj.data.materials:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0


def _link_bm(
    name: str, bm: Any, mat: Any, col: Any, parent: Any, shadow: bool = True, flat_sagittal: bool = False,
) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = not (flat_sagittal and abs(p.normal.x) > 0.90)
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.visible_shadow = parent, bool(shadow)
    col.objects.link(obj)
    return obj


def _make_simple_mat(
    name: str, col: tuple[float, float, float, float], rough: float, coat: float = 0.0, sss: float = 0.0,
    em_rgb: tuple[float, float, float] | None = None, em_s: float = 0.0,
) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col, float(rough)
    if "Specular IOR Level" in bsdf.inputs and rough > 0.9:
        bsdf.inputs["Specular IOR Level"].default_value = 0.01
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = float(coat), 0.08
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = float(sss), 0.002
    if em_rgb is not None and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*em_rgb, 1.0), float(em_s)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_macro_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    color: tuple[float, float, float], size: float, spread_deg: float = 75.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.color, ld.energy, ld.shape, ld.size = color, 0.0, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _make_obsidian_backdrop(
    name: str, radius: float, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    col: Any, mat: Any = None, sculpt: bool = False,
) -> Any:
    """Pole-free subdiv-4 icosphere chamber backdrop (ZERO UV-sphere poles/smudge dots)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=radius)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -radius * 0.14], context="VERTS")
    if sculpt:
        for v in bm.verts:
            v.co *= 1.0 + 0.065 * math.sin(v.co.x * 160.0 + v.co.y * 110.0) * math.cos(v.co.z * 145.0)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat or _make_simple_mat("Mat_FB_MacroObsidian", (0.002, 0.003, 0.006, 1.0), 0.98))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _add_tube_spline(bm: Any, pts: list[Vector], r0: float, r1: float, segs: int = 8, ridge_amp: float = 0.0) -> None:
    rings, n, u_v = [], len(pts), None
    for i, p in enumerate(pts):
        rad = C.lerp(r0, r1, i / max(1, n - 1)) * (1.0 + ridge_amp * math.sin(i * 2.5))
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if u_v is None:
            up = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.85 else Vector((1.0, 0.0, 0.0))
            u_v = tang.cross(up).normalized()
        else:
            u_v = (u_v - tang * u_v.dot(tang)).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / segs) + v_v * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))


def _make_translucent_vestibule_mat(base_bone_mat: Any) -> Any:
    """Crystal-clear glass-bone semicircular canal window (Facing^2.8 -> 0.94..0.28 transparent inside, crisp bone rim)."""
    mat = base_bone_mat.copy(); mat.name = "Mat_FB_Vestibule_Window"; nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return mat
    orig = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
    tr, lp, lw, pw, mx_v, mx_sh, mr = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    lw.inputs["Blend"].default_value, pw.operation, pw.inputs[1].default_value, pw.use_clamp = 0.50, "POWER", 2.8, True
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.0, 1.0, 0.94, 0.28
    for a, b in ((lw.outputs["Facing"], pw.inputs[0]), (pw.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], mx_v.inputs["Fac"]), (orig, mx_v.inputs[1]), (tr.outputs["BSDF"], mx_v.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_v.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _build_spiral_cochlea_and_canals(ear_root: Any, col: Any, vest_mat: Any, fluid_mat: Any) -> tuple[list[Any], Any]:
    """2.5-turn spiral cochlea + amber-orange basilar hair-cell stereocilia ridges + 3 vivid-cyan semicircular canals."""
    objs, bm_c, bm_b, n_s = [], bmesh.new(), bmesh.new(), 116
    c_pts = [Vector((-0.0048 + C.lerp(0.0052, 0.0007, i / n_s) * math.cos((i / n_s) * 5.0 * math.pi), 0.0016 - 0.0028 * (i / n_s), -0.0018 + C.lerp(0.0052, 0.0007, i / n_s) * math.sin((i / n_s) * 5.0 * math.pi))) for i in range(n_s + 1)]
    _add_tube_spline(bm_c, c_pts, 0.00138, 0.00044, segs=16)
    _add_tube_spline(bm_b, c_pts, 0.00072, 0.00028, segs=12, ridge_amp=0.22)
    objs.append(_link_bm("Ear_Cochlea_SpiralShell", bm_c, vest_mat, col, ear_root, shadow=False))

    m_hc = bpy.data.materials.new("Mat_FB_Basilar_HairCells"); m_hc.use_nodes = True; nt = m_hc.node_tree; nt.nodes.clear()
    out, em, tc, sep, sub, ab, mr, cr, wv, m_w = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeValToRGB", "ShaderNodeTexWave", "ShaderNodeMath"))
    tc.object = ear_root; wave_x = nt.nodes.new("ShaderNodeValue"); wave_x.name, wave_x.outputs[0].default_value = "CochleaWaveX", -0.0032
    sub.operation, ab.operation, m_w.operation, m_w.use_clamp, mr.clamp = "SUBTRACT", "ABSOLUTE", "MULTIPLY", True, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 0.0038, 1.0, 0.0
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "DIAGONAL", 280.0
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.0, (1.0, 0.28, 0.005, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.85, (1.0, 0.68, 0.04, 1.0)
    str_m = nt.nodes.new("ShaderNodeMath"); str_m.operation, str_m.inputs[1].default_value = "MULTIPLY", 5.0
    str_a = nt.nodes.new("ShaderNodeMath"); str_a.operation, str_a.inputs[1].default_value = "ADD", 4.0
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (tc.outputs["Object"], wv.inputs["Vector"]), (sep.outputs["X"], sub.inputs[0]), (wave_x.outputs[0], sub.inputs[1]), (sub.outputs[0], ab.inputs[0]), (ab.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], m_w.inputs[0]), (wv.outputs["Fac"], m_w.inputs[1]), (m_w.outputs[0], cr.inputs["Fac"]), (cr.outputs["Color"], em.inputs["Color"]), (m_w.outputs[0], str_m.inputs[0]), (str_m.outputs[0], str_a.inputs[0]), (str_a.outputs[0], em.inputs["Strength"]), (em.outputs["Emission"], out.inputs["Surface"])):
        nt.links.new(a, b)
    objs.append(_link_bm("Ear_Cochlea_BasilarMembrane", bm_b, m_hc, col, ear_root, shadow=False))

    bm_v = bmesh.new(); bmesh.ops.create_icosphere(bm_v, subdivisions=3, radius=0.0024, matrix=Matrix.Translation((0.0018, 0.0004, 0.0008)))
    objs.append(_link_bm("Ear_Vestibule_Ampulla", bm_v, vest_mat, col, ear_root, shadow=False))
    for cname, ctr, rot_d, r_maj in (("Superior", (0.0028, 0.0005, 0.0050), (0.0, 0.0, 10.0), 0.0038), ("Posterior", (0.0046, -0.0022, 0.0014), (0.0, 86.0, 18.0), 0.0035), ("Lateral", (0.0042, 0.0024, 0.0006), (86.0, 0.0, -12.0), 0.0032)):
        rot_m = Euler(tuple(math.radians(a) for a in rot_d), "XYZ").to_matrix().to_4x4()
        c_vec, bn = Vector(ctr), (rot_m.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        for tag, r_tube, n_v, mat in (("Bone", 0.00090, 14, vest_mat), ("Fluid", 0.00056, 12, fluid_mat)):
            bm_t, n_u, rings = bmesh.new(), 48, []
            for iu in range(n_u):
                a = 2.0 * math.pi * iu / n_u; rn = (rot_m.to_3x3() @ Vector((math.cos(a), 0.0, math.sin(a)))).normalized(); p = c_vec + rn * r_maj
                rings.append([bm_t.verts.new(p + (rn * math.cos(2.0 * math.pi * iv / n_v) + bn * math.sin(2.0 * math.pi * iv / n_v)) * r_tube) for iv in range(n_v)])
            for iu in range(n_u):
                nu = (iu + 1) % n_u
                for iv in range(n_v):
                    nv = (iv + 1) % n_v; bm_t.faces.new((rings[iu][iv], rings[iu][nv], rings[nu][nv], rings[nu][iv]))
            objs.append(_link_bm(f"Ear_Canal{tag}_{cname}", bm_t, mat, col, ear_root, shadow=False))
    return objs, wave_x


def _make_temporal_trabecular_mat() -> Any:
    """Dark obsidian-charcoal/aged bone cutaway temporal housing with 3D multi-scale Voronoi-F1 trabecular pores."""
    mat = _make_simple_mat("Mat_FB_TemporalHousing", (0.025, 0.020, 0.017, 1.0), 0.78)
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, v1, v2, ns, m_p, mr, mx, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump"))
    v1.feature, v1.inputs["Scale"].default_value = "F1", 170.0
    v2.feature, v2.inputs["Scale"].default_value = "F1", 410.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 6.0
    m_p.operation, mr.clamp = "MINIMUM", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.14, 0.62
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.005, 0.004, 0.005, 1.0), (0.095, 0.076, 0.056, 1.0)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.68, 0.0014
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    for a, b in ((tc.outputs["Object"], v1.inputs["Vector"]), (tc.outputs["Object"], v2.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (v1.outputs["Distance"], m_p.inputs[0]), (v2.outputs["Distance"], m_p.inputs[1]), (m_p.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]), (mr.outputs["Result"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    return mat


def _build_carved_temporal_housing(col: Any, mat: Any) -> list[Any]:
    """Tightly fitted carved cutaway temporal-bone cavity (~0.018m behind labyrinth so crisp in DoF) + dark backstop."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.032)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.004], context="VERTS")
    for v in bm.verts:
        und = 1.0 + 0.08 * math.sin(v.co.x * 210.0 + v.co.z * 165.0) * math.cos(v.co.y * 140.0)
        v.co = Vector((v.co.x * 1.15 * und, v.co.y * 0.72 * und, v.co.z * 1.18 * und))
    me = bpy.data.meshes.new("Ear_Macro_TemporalHousing_Mesh"); me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    housing = bpy.data.objects.new("Ear_Macro_TemporalHousing", me)
    housing.location, housing.visible_shadow = (-0.056, 1.855, 1.619), True
    housing.rotation_euler = Euler((0.0, 0.0, math.radians(-42.0)), "XYZ")
    mod_s = housing.modifiers.new("Solidify", "SOLIDIFY"); mod_s.thickness, mod_s.offset = 0.0045, 1.0
    col.objects.link(housing)
    backstop = _make_obsidian_backdrop("Ear_Macro_Obsidian_Backstop", 0.11, (-0.052, 1.862, 1.619), (0.0, 0.0, -42.0), col)
    return [housing, backstop]


def build_inner_ear_chamber(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Z-Anatomy ossicles/eardrum + 2.5-turn cochlea + electric-cyan canals inside crisp carved trabecular temporal bone."""
    ear_root = local_roots.get("inner_ear") or bpy.data.objects.new("Root_InnerEar_Macro", None)
    if ear_root.name not in col.objects:
        col.objects.link(ear_root)
    ear_root.location, ear_root.scale, ear_root.rotation_euler = C.INNER_EAR_POS, (1.28, 1.28, 1.28), Euler((math.radians(12.0), 0.0, math.radians(136.0)), "XYZ")
    ear_root.hide_render = ear_root.hide_viewport = False

    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / "inner_ear_labyrinth_zanatomy.glb"))
    ear_meshes: dict[str, Any] = {}
    for obj in [o for o in bpy.data.objects if o not in before]:
        if obj.type in ("CAMERA", "LIGHT") or "Vestibule" in obj.name:
            bpy.data.objects.remove(obj, do_unlink=True); continue
        if obj.name not in col.objects:
            col.objects.link(obj)
        if obj.parent is None:
            obj.parent = ear_root
        if obj.type == "MESH":
            ear_meshes[obj.name] = obj
    vest_mat = _make_translucent_vestibule_mat(mats["ear_bone"])
    for mname, obj in ear_meshes.items():
        _set_mat0(obj, mats["eardrum_membrane"] if "Tympanic" in mname else mats["ear_bone"])

    labyrinth_objs, wave_x_node = _build_spiral_cochlea_and_canals(ear_root, col, vest_mat, mats["balance_fluid"])
    housing_objs = _build_carved_temporal_housing(col, _make_temporal_trabecular_mat())
    l_key = _make_macro_light(col, "Light_Ear_MacroKey", (-0.19, 1.71, 1.72), C.INNER_EAR_POS, (1.0, 0.90, 0.76), 0.055, 68.0)
    l_rim = _make_macro_light(col, "Light_Ear_MacroRim", (0.04, 1.94, 1.68), C.INNER_EAR_POS, (0.45, 0.88, 1.0), 0.070, 72.0)
    ld_f = bpy.data.lights.new("Light_Canal_FluidGlow", type="POINT"); ld_f.color, ld_f.energy, ld_f.shadow_soft_size = (0.04, 0.86, 1.0), 0.0, 0.005
    l_fl = bpy.data.objects.new("Light_Canal_FluidGlow", ld_f); l_fl.parent, l_fl.location = ear_root, (-0.004, 0.004, 0.004); col.objects.link(l_fl)

    ph_node, fg_node = mats["balance_fluid"].node_tree.nodes.get("SloshPhase"), mats["balance_fluid"].node_tree.nodes.get("FluidGlow")
    drum, ossicles = ear_meshes.get("Tympanic membrane.l"), [ear_meshes.get(k) for k in ("Malleus.l", "Incus.l", "Stapes.l")]
    for f in sorted(set([1, 1430, 1431, 1488] + list(range(1490, 1651, 2)) + [1650, 1651, C.TOTAL_FRAMES])):
        ff = float(f); in_ear = 1431 <= f <= 1650; pw, slosh = C.ear_pressure_wave(ff), C.canal_slosh_angle_rad(ff); vib = pw * math.sin((ff - 1528.0) * 1.45)
        if drum is not None:
            drum.location, drum.scale = (-0.0022 * pw + 0.0012 * vib, 0.0, 0.0), (1.0 + 0.08 * pw, 1.0 + 0.05 * vib, 1.0 + 0.05 * vib)
            drum.keyframe_insert("location", frame=f); drum.keyframe_insert("scale", frame=f)
        for idx, oss in enumerate(ossicles):
            if oss is None:
                continue
            w_lag = C.ear_pressure_wave(ff - idx * 1.5) * math.sin((ff - 1528.0 - idx * 1.5) * 1.45)
            oss.rotation_euler = Euler((math.radians(16.0 * w_lag), math.radians(12.0 * w_lag), 0.0), "XYZ"); oss.keyframe_insert("rotation_euler", frame=f)
        wave_x_node.outputs[0].default_value = float(C.lerp(-0.0032, -0.0068, C.clamp((ff - 1520.0) / 125.0, 0.0, 1.0))); wave_x_node.outputs[0].keyframe_insert("default_value", frame=f)
        if ph_node is not None:
            ph_node.outputs[0].default_value = float((ff - 1431.0) * 0.055 + slosh * 12.0); ph_node.outputs[0].keyframe_insert("default_value", frame=f)
        if fg_node is not None:
            fg_node.outputs[0].default_value = float(C.clamp(1.15 + 0.55 * abs(slosh) + 0.35 * pw, 1.15, 1.85) if in_ear else 0.0); fg_node.outputs[0].keyframe_insert("default_value", frame=f)
        l_key.data.energy = 2.15 if in_ear else 0.0; l_key.data.keyframe_insert("energy", frame=f)
        l_rim.data.energy = 1.85 if in_ear else 0.0; l_rim.data.keyframe_insert("energy", frame=f)
        l_fl.data.energy = float((0.045 + 0.070 * abs(slosh) + 0.045 * pw) if in_ear else 0.0); l_fl.data.keyframe_insert("energy", frame=f)
    for obj in list(ear_meshes.values()) + labyrinth_objs + housing_objs:
        SA.keyframe_visibility(obj, [(1431, 1650)], total_frames=C.TOTAL_FRAMES)
    return {"root": ear_root, "meshes": ear_meshes, "fluid_rings": labyrinth_objs, "light_key": l_key, "light_fluid": l_fl}
