"""hero_flashbang_anatomy.py — 64x48 Sagittal Eye + Orbital Depth + Inner-Ear Chamber Entrypoint."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA
from hero_flashbang_inner_ear import (
    _add_tube_spline,
    _link_bm,
    _make_macro_light,
    _make_obsidian_backdrop,
    _make_simple_mat,
    build_inner_ear_chamber,
)

_EYE_CENTER = (-0.032, 1.778, 1.635)


def _make_bleachable_retina_mat(base_ret_mat: Any, eye_root: Any) -> tuple[Any, Any]:
    """Focal fovea photoreceptor overload blooming outward from (0,+0.0101,0) while preserving crisp anterior rim."""
    mat = base_ret_mat.copy(); mat.name = "Mat_FB_Retina_ActiveBleach"; nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.label, val.outputs[0].default_value = "RetinaBleachVal", "RetinaBleachVal", 0.0
    if out is None or not out.inputs["Surface"].is_linked:
        return mat, val
    orig = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
    tc, sub, dist = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    tc.object, sub.operation, sub.inputs[1].default_value, dist.operation = eye_root, "SUBTRACT", (0.0, 0.0101, 0.0), "LENGTH"
    nt.links.new(tc.outputs["Object"], sub.inputs[0]); nt.links.new(sub.outputs["Vector"], dist.inputs[0])
    rad_m, rad_a, div, fac_m, mr = (nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange"))
    rad_m.operation, rad_m.inputs[1].default_value, rad_a.operation, rad_a.inputs[1].default_value = "MULTIPLY", 0.0115, "ADD", 0.0018
    div.operation, fac_m.operation, fac_m.use_clamp, mr.interpolation_type, mr.clamp = "DIVIDE", "MULTIPLY", True, "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.15, 1.05, 1.0, 0.0
    for a, b in ((val.outputs[0], rad_m.inputs[0]), (rad_m.outputs[0], rad_a.inputs[0]), (dist.outputs["Value"], div.inputs[0]), (rad_a.outputs[0], div.inputs[1]), (div.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], fac_m.inputs[0]), (val.outputs[0], fac_m.inputs[1])):
        nt.links.new(a, b)
    em, mx, mul, ramp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp; cr.elements[0].position, cr.elements[0].color = 0.0, (1.0, 0.36, 0.04, 1.0); cr.elements[1].position, cr.elements[1].color = 0.72, (1.0, 0.96, 0.86, 1.0)
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", 18.0
    for a, b in ((fac_m.outputs[0], ramp.inputs["Fac"]), (ramp.outputs["Color"], em.inputs["Color"]), (fac_m.outputs[0], mul.inputs[0]), (mul.outputs[0], em.inputs["Strength"]), (fac_m.outputs[0], mx.inputs["Fac"]), (orig, mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat, val


def _make_orbital_depth_mat() -> Any:
    """Dark anatomical orbital tissue-socket framing behind sagittal eye (subtle organic folds, matte shadow)."""
    mat = _make_simple_mat("Mat_FB_OrbitalDepth", (0.014, 0.008, 0.009, 1.0), 0.80)
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, ns, mx, bp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 6.0, 0.65
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.006, 0.004, 0.005, 1.0), (0.028, 0.012, 0.013, 1.0)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.32, 0.0008
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (mx.outputs[2], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    return mat


def _build_sagittal_lathe(
    name: str, prof_out: list[tuple[float, float]], prof_in: list[tuple[float, float]],
    phi_segs: int, mat: Any, col: Any, parent: Any, shadow: bool = True, cap_sub: int = 1, cap_ends: bool = True,
) -> Any:
    bm, n, out_g, in_g = bmesh.new(), len(prof_out), [], []
    for k in range(phi_segs + 1):
        phi = 0.5 * math.pi + math.pi * (k / phi_segs)
        cp, sp = (0.0 if k in (0, phi_segs) else math.cos(phi)), (1.0 if k == 0 else (-1.0 if k == phi_segs else math.sin(phi)))
        out_g.append([bm.verts.new((r * cp, y, r * sp)) for y, r in prof_out]); in_g.append([bm.verts.new((r * cp, y, r * sp)) for y, r in prof_in])
    for k in range(phi_segs):
        for i in range(n - 1):
            bm.faces.new((out_g[k][i], out_g[k][i + 1], out_g[k + 1][i + 1], out_g[k + 1][i]))
            bm.faces.new((in_g[k][i], in_g[k + 1][i], in_g[k + 1][i + 1], in_g[k][i + 1]))
    for end_k, flip in ((0, False), (phi_segs, True)):
        rows = [out_g[end_k]] + [[bm.verts.new(out_g[end_k][i].co.lerp(in_g[end_k][i].co, s / cap_sub)) for i in range(n)] for s in range(1, cap_sub)] + [in_g[end_k]]
        for s in range(cap_sub):
            for i in range(n - 1):
                q = (rows[s][i], rows[s + 1][i], rows[s + 1][i + 1], rows[s][i + 1])
                bm.faces.new(tuple(reversed(q)) if flip else q)
    if cap_ends:
        for k in range(phi_segs):
            bm.faces.new((out_g[k][0], out_g[k + 1][0], in_g[k + 1][0], in_g[k][0]))
            bm.faces.new((out_g[k][n - 1], in_g[k][n - 1], in_g[k + 1][n - 1], out_g[k + 1][n - 1]))
    return _link_bm(name, bm, mat, col, parent, shadow=shadow, flat_sagittal=True)


def _sphere_prof(r: float, deg0: float, deg1: float, steps: int, yc: float = 0.0) -> list[tuple[float, float]]:
    return [(yc - r * math.cos(math.radians(deg0 + (deg1 - deg0) * i / steps)), max(0.00015, r * math.sin(math.radians(deg0 + (deg1 - deg0) * i / steps)))) for i in range(steps + 1)]


def _build_optic_nerve_and_vessels(eye_root: Any, col: Any, sclera_mat: Any) -> tuple[list[Any], Any, Any]:
    """Optic nerve with animated electric-gold overload pulse + 10 branching retinal vessels."""
    nerve_mat = _make_simple_mat("Mat_FB_OpticAxon", (0.82, 0.54, 0.42, 1.0), 0.34, coat=0.35, sss=0.42)
    nt_n = nerve_mat.node_tree; bsdf_n = next(n for n in nt_n.nodes if n.type == "BSDF_PRINCIPLED")
    tc_n, sep_n, sub_n, ab_n, mr_n, mul_n = (nt_n.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath"))
    tc_n.object = eye_root; sub_n.operation, ab_n.operation, mul_n.operation, mr_n.clamp = "SUBTRACT", "ABSOLUTE", "MULTIPLY", True
    mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value, mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = 0.0, 0.0042, 1.0, 0.0
    np_y = nt_n.nodes.new("ShaderNodeValue"); np_y.name, np_y.outputs[0].default_value = "NervePulseY", 0.011
    np_g = nt_n.nodes.new("ShaderNodeValue"); np_g.name, np_g.outputs[0].default_value = "NervePulseGain", 0.0
    bsdf_n.inputs["Emission Color"].default_value = (1.0, 0.78, 0.18, 1.0)
    for a, b in ((tc_n.outputs["Object"], sep_n.inputs["Vector"]), (sep_n.outputs["Y"], sub_n.inputs[0]), (np_y.outputs[0], sub_n.inputs[1]), (sub_n.outputs[0], ab_n.inputs[0]), (ab_n.outputs[0], mr_n.inputs["Value"]), (mr_n.outputs["Result"], mul_n.inputs[0]), (np_g.outputs[0], mul_n.inputs[1]), (mul_n.outputs[0], bsdf_n.inputs["Emission Strength"])):
        nt_n.links.new(a, b)
    ves_mat = _make_simple_mat("Mat_FB_RetinalVessel", (0.20, 0.010, 0.009, 1.0), 0.18, coat=0.78, sss=0.18)
    objs: list[Any] = []
    for tag, r_a, r_b, flare, mat in (("Eye_Optic_Nerve", 0.00195, 0.00230, 0.00055, sclera_mat), ("Eye_Optic_AxonCore", 0.00145, 0.00175, 0.00025, nerve_mat)):
        bm, u_s, v_s, cap_s, rings, caps = bmesh.new(), 24, 24, 6, [], []
        for iu in range(u_s + 1):
            t = iu / u_s; cy, cz, rad = 0.0108 + 0.0104 * t, -0.0018 * (t * t), C.lerp(r_a, r_b, t) + flare * ((1.0 - t) ** 3)
            ring = [bm.verts.new((rad * (0.0 if iv in (0, v_s) else math.cos(0.5 * math.pi + math.pi * iv / v_s)), cy, cz + rad * (1.0 if iv == 0 else (-1.0 if iv == v_s else math.sin(0.5 * math.pi + math.pi * iv / v_s))))) for iv in range(v_s + 1)]
            rings.append(ring); caps.append([ring[0]] + [bm.verts.new(ring[0].co.lerp(ring[v_s].co, s / cap_s)) for s in range(1, cap_s)] + [ring[v_s]])
        for iu in range(u_s):
            for iv in range(v_s):
                bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]))
            for s in range(cap_s):
                bm.faces.new((caps[iu][s], caps[iu][s + 1], caps[iu + 1][s + 1], caps[iu + 1][s]))
        objs.append(_link_bm(tag, bm, mat, col, eye_root, shadow=True, flat_sagittal=True))

    bm_v = bmesh.new()
    _add_tube_spline(bm_v, [Vector((-0.00018, 0.01012 + 0.0108 * (i / 18), -0.0018 * ((i / 18) ** 2))) for i in range(19)], 0.00022, 0.00024, segs=8)
    for bi in range(10):
        phi0, r = math.radians(104.0 + bi * 16.5), 0.01007
        pts_p = [Vector((min(-0.00012, r * math.sin(math.radians(176.5 - 102.0 * (s / 16.0))) * math.cos(phi0 + 0.24 * math.sin((s / 16.0) * 4.2 + bi * 1.3))), -r * math.cos(math.radians(176.5 - 102.0 * (s / 16.0))), r * math.sin(math.radians(176.5 - 102.0 * (s / 16.0))) * math.sin(phi0 + 0.24 * math.sin((s / 16.0) * 4.2 + bi * 1.3)))) for s in range(17)]
        _add_tube_spline(bm_v, pts_p, 0.00017, 0.000055, segs=6)
        fork = [pts_p[7]] + [Vector((min(-0.00012, r * math.sin(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))) * math.cos(phi0 + (0.20 if bi % 2 == 0 else -0.20) * (s / 8.0) + 0.16 * math.sin(((7 + s) / 16.0) * 5.0 + bi))), -r * math.cos(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))), r * math.sin(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))) * math.sin(phi0 + (0.20 if bi % 2 == 0 else -0.20) * (s / 8.0) + 0.16 * math.sin(((7 + s) / 16.0) * 5.0 + bi)))) for s in range(1, 9)]
        _add_tube_spline(bm_v, fork, 0.00010, 0.000045, segs=6)
    objs.append(_link_bm("Eye_Retinal_Vessels", bm_v, ves_mat, col, eye_root, shadow=False))
    return objs, np_y, np_g


def _build_optical_caustics(eye_root: Any, col: Any, ray_mat: Any) -> list[Any]:
    objs: list[Any] = []
    for tag, r_in, r_lens, r_foc in (("Outer", 0.0027, 0.0021, 0.00042), ("Inner", 0.0013, 0.0011, 0.00022)):
        for seg_n, y0, y1, ra, rb in (("Entry", -0.0250, -0.0085, r_in, r_lens), ("Focus", -0.0052, 0.0098, r_lens, r_foc)):
            bm, n_phi, n_y = bmesh.new(), 36, 12
            grid = [[bm.verts.new((C.lerp(ra, rb, iy / n_y) * math.cos(0.5 * math.pi + math.pi * ip / n_phi) - 0.00015, C.lerp(y0, y1, iy / n_y), C.lerp(ra, rb, iy / n_y) * math.sin(0.5 * math.pi + math.pi * ip / n_phi))) for ip in range(n_phi + 1)] for iy in range(n_y + 1)]
            for iy in range(n_y):
                for ip in range(n_phi):
                    bm.faces.new((grid[iy][ip], grid[iy + 1][ip], grid[iy + 1][ip + 1], grid[iy][ip + 1]))
            objs.append(_link_bm(f"Eye_Caustic_{tag}_{seg_n}", bm, ray_mat, col, eye_root, shadow=False))
    for idx, z_in in enumerate((-0.0018, 0.0, 0.0018)):
        pts = (Vector((-0.0004, -0.0255, z_in)), Vector((-0.0004, -0.0066, z_in * 0.85)), Vector((-0.0004, 0.0098, z_in * 0.08)))
        for si, (a, b, r0, r1) in enumerate(((pts[0], pts[1], 0.00011, 0.00009), (pts[1], pts[2], 0.00009, 0.00005))):
            dv = b - a; ln = dv.length; bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=12, radius1=r0, radius2=r1, depth=ln, matrix=Matrix.Translation((0.0, 0.0, ln * 0.5)))
            ro = _link_bm(f"Eye_CoreRay_{idx}_{si}", bm, ray_mat, col, eye_root, shadow=False)
            ro.location, ro.rotation_euler = a, dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ"); objs.append(ro)
    return objs


def _build_eye_chamber(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """64x48 laminated sagittal eye + internal concave foveal caustic cup + dark orbital socket depth."""
    eye_root = local_roots.get("eye") or bpy.data.objects.new("Root_Eye_Macro", None)
    if eye_root.name not in col.objects:
        col.objects.link(eye_root)
    eye_root.location, eye_root.scale, eye_root.rotation_euler = _EYE_CENTER, (1.16, 1.16, 1.16), Euler((0.0, 0.0, math.radians(-74.0)), "XYZ")
    eye_root.hide_render = eye_root.hide_viewport = False

    ret_mat, ret_bleach_val = _make_bleachable_retina_mat(mats["retina_tissue"], eye_root)
    sclera = _build_sagittal_lathe("Eye_Sclera_Wall", _sphere_prof(0.0122, 28.0, 174.0, 64), _sphere_prof(0.01115, 28.0, 174.0, 64), 48, mats["sclera_tissue"], col, eye_root, cap_sub=2)
    choroid = _build_sagittal_lathe("Eye_Choroid_Layer", _sphere_prof(0.01112, 38.0, 174.0, 64), _sphere_prof(0.01065, 38.0, 174.0, 64), 48, mats["choroid_tissue"], col, eye_root)
    retina = _build_sagittal_lathe("Eye_Retina_Fundus", _sphere_prof(0.01062, 44.0, 179.0, 64), _sphere_prof(0.01018, 44.0, 179.0, 64), 48, ret_mat, col, eye_root)
    nerve_objs, np_y, np_g = _build_optic_nerve_and_vessels(eye_root, col, mats["sclera_tissue"])
    cornea = _build_sagittal_lathe("Eye_Cornea_Dome", _sphere_prof(0.0079, 1.5, 47.0, 48, yc=-0.0055), _sphere_prof(0.0073, 1.5, 47.0, 48, yc=-0.0055), 48, mats["cornea_glass"], col, eye_root, shadow=False)
    iris = _build_sagittal_lathe("Eye_Iris_Diaphragm", [(-0.0096 + 0.0004 * (i / 20), 0.0022 + 0.0036 * (i / 20)) for i in range(21)], [(-0.0091 + 0.0004 * (i / 20), 0.0022 + 0.0036 * (i / 20)) for i in range(21)], 48, mats["iris_macro"], col, eye_root)
    lens_o = [(-0.0083 + 0.0019 * (1.0 - math.cos(0.5 * math.pi * i / 24)), max(0.00015, 0.0044 * math.sin(0.5 * math.pi * i / 24))) for i in range(25)]
    lens_i = [(-0.0045 - 0.0019 * (1.0 - math.cos(0.5 * math.pi * i / 24)), max(0.00015, 0.0044 * math.sin(0.5 * math.pi * i / 24))) for i in range(25)]
    lens = _build_sagittal_lathe("Eye_Crystalline_Lens", lens_o, lens_i, 48, mats["cornea_glass"], col, eye_root, shadow=False, cap_sub=5, cap_ends=False)
    bleach_shell = _build_sagittal_lathe("Eye_Retina_Bleach_Wave", _sphere_prof(0.01004, 86.0, 179.0, 48), _sphere_prof(0.00994, 86.0, 179.0, 48), 40, mats["retina_bleach"], col, eye_root, shadow=False)
    fov_flare = _build_sagittal_lathe("Eye_Fovea_OverloadFlare", _sphere_prof(0.01000, 136.0, 178.5, 32), _sphere_prof(0.00984, 136.0, 178.5, 32), 32, mats["retina_bleach"], col, eye_root, shadow=False, cap_ends=False)

    eye_meshes = {o.name: o for o in (sclera, choroid, retina, cornea, iris, lens, *nerve_objs)}
    photon_rays = _build_optical_caustics(eye_root, col, mats["photon_ray"])
    orbit_socket = _make_obsidian_backdrop("Eye_Orbital_DepthSocket", 0.036, (-0.028, 1.798, 1.635), (0.0, 0.0, -8.0), col, mat=_make_orbital_depth_mat(), sculpt=True)
    liner = _make_obsidian_backdrop("Eye_Macro_Obsidian_Liner", 0.16, (-0.032, 1.792, 1.635), (0.0, 0.0, 0.0), col)
    l_key = _make_macro_light(col, "Light_Eye_MacroKey", (-0.11, 1.68, 1.72), _EYE_CENTER, (1.0, 0.94, 0.86), 0.055, 68.0)
    l_rim = _make_macro_light(col, "Light_Eye_MacroRim", (0.05, 1.85, 1.70), _EYE_CENTER, (0.58, 0.88, 1.0), 0.065, 70.0)
    ld_e = bpy.data.lights.new("Light_Retina_7MCd", type="POINT"); ld_e.color, ld_e.energy, ld_e.shadow_soft_size = (1.0, 0.94, 0.80), 0.0, 0.004
    l_eye = bpy.data.objects.new("Light_Retina_7MCd", ld_e); l_eye.parent, l_eye.location = eye_root, (-0.002, 0.006, 0.0); col.objects.link(l_eye)

    bf_node, bg_node, pr_node = (mats["retina_bleach"].node_tree.nodes.get("BleachFactor"), mats["retina_bleach"].node_tree.nodes.get("BleachGain"), mats["photon_ray"].node_tree.nodes.get("PhotonRayGain"))
    for f in sorted(set([1, 1033, 1034, 1110, 1111] + list(range(1112, 1315, 8)) + [1139, 1185, 1275, 1288, 1314, 1315, C.TOTAL_FRAMES])):
        in_e = 1111 <= f <= 1314; in_ray = 1034 <= f <= 1314; bp = C.retina_bleach_progress(float(f)) if in_e else 0.0
        ret_bleach_val.outputs[0].default_value = float(C.clamp(bp * 0.92, 0.0, 0.96)); ret_bleach_val.outputs[0].keyframe_insert("default_value", frame=f)
        if bf_node is not None:
            bf_node.outputs[0].default_value = float(bp); bf_node.outputs[0].keyframe_insert("default_value", frame=f)
        if bg_node is not None:
            bg_node.outputs[0].default_value = float(1.15 * bp if in_e else 0.0); bg_node.outputs[0].keyframe_insert("default_value", frame=f)
        if pr_node is not None:
            pr_node.outputs[0].default_value = float((0.85 + 0.95 * bp) if in_e else (0.75 if in_ray else 0.0)); pr_node.outputs[0].keyframe_insert("default_value", frame=f)
        np_y.outputs[0].default_value = float(C.lerp(0.0108, 0.0205, C.clamp((f - 1132.0) / 118.0, 0.0, 1.0))); np_y.outputs[0].keyframe_insert("default_value", frame=f)
        np_g.outputs[0].default_value = float((2.5 + 16.0 * C.smoothstep(1135.0, 1185.0, float(f))) if in_e else 0.0); np_g.outputs[0].keyframe_insert("default_value", frame=f)
        l_key.data.energy = 1.85 if in_e else 0.0; l_key.data.keyframe_insert("energy", frame=f)
        l_rim.data.energy = 1.65 if in_e else 0.0; l_rim.data.keyframe_insert("energy", frame=f)
        l_eye.data.energy = float((0.18 + 2.20 * bp * bp) if in_e else 0.0); l_eye.data.keyframe_insert("energy", frame=f)
    for obj in list(eye_meshes.values()) + [bleach_shell, fov_flare, orbit_socket, liner] + photon_rays:
        SA.keyframe_visibility(obj, [(1111, 1314)], total_frames=C.TOTAL_FRAMES)
    return {"root": eye_root, "meshes": eye_meshes, "bleach_shell": bleach_shell, "photon_rays": photon_rays, "light": l_eye}


def build_hero_flashbang_anatomy(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build sagittal eye + orbital depth socket + carved trabecular temporal-bone inner ear."""
    eye, ear = _build_eye_chamber(col, mats, local_roots), build_inner_ear_chamber(col, mats, local_roots)
    print(f"[Anatomy] Built sagittal eye ({len(eye['meshes'])} parts + orbital depth + internal caustic) + trabecular temporal-bone inner ear.", flush=True)
    return {"eye": eye, "ear": ear}
