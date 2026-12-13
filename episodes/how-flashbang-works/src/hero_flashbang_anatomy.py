"""hero_flashbang_anatomy.py — 64x48 Sagittal Eye + Recessed Dark Orbital Bone Cavity + Electric Optic Nerve Surge."""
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
    _make_simple_mat,
    build_inner_ear_chamber,
)

_EYE_CENTER = (-0.032, 1.778, 1.635)


def _make_bleachable_retina_mat(base_ret_mat: Any, eye_root: Any) -> tuple[Any, Any]:
    """Glowing saturated photoreceptor bleaching flash erupting from fovea (0,+0.0101,0) across retinal fundus."""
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
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.14, 1.05, 1.0, 0.0
    for a, b in ((val.outputs[0], rad_m.inputs[0]), (rad_m.outputs[0], rad_a.inputs[0]), (dist.outputs["Value"], div.inputs[0]), (rad_a.outputs[0], div.inputs[1]), (div.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], fac_m.inputs[0]), (val.outputs[0], fac_m.inputs[1])):
        nt.links.new(a, b)
    em, mx, mul, ramp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (1.0, 0.30, 0.01, 1.0)
    e_mid = cr.elements.new(0.45); e_mid.color = (1.0, 0.76, 0.10, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 0.85, (1.0, 0.98, 0.90, 1.0)
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", 18.0
    for a, b in ((fac_m.outputs[0], ramp.inputs["Fac"]), (ramp.outputs["Color"], em.inputs["Color"]), (fac_m.outputs[0], mul.inputs[0]), (mul.outputs[0], em.inputs["Strength"]), (fac_m.outputs[0], mx.inputs["Fac"]), (orig, mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat, val


def _make_orbital_cavity_mat() -> Any:
    """Fine high-frequency porous matte ivory-tan orbital bone (`Noise 125/220`, `(0.22..0.38,0.18..0.32,0.14..0.25)`, ZERO black leopard spots!)."""
    mat = bpy.data.materials.new("Mat_FB_OrbitalCavity"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, n1, n2, sep, rec, mr_n, mx_bone, mx_rec, ao, mx_ao, rm, m_b, bp = (nt.nodes.new(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise",
        "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMix",
        "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump",
    ))
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 125.0, 8.0, 0.74
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = 220.0, 7.0, 0.76
    rec.interpolation_type, rec.clamp, rec.inputs["From Min"].default_value, rec.inputs["From Max"].default_value = "SMOOTHSTEP", True, -0.016, -0.002
    mr_n.interpolation_type, mr_n.clamp, mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.24, 0.76
    mx_bone.data_type, mx_bone.inputs[6].default_value, mx_bone.inputs[7].default_value = "RGBA", (0.22, 0.18, 0.14, 1.0), (0.38, 0.32, 0.25, 1.0)
    mx_rec.data_type, mx_rec.inputs[6].default_value = "RGBA", (0.09, 0.065, 0.050, 1.0)
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    mx_ao.data_type, mx_ao.inputs[6].default_value = "RGBA", (0.055, 0.042, 0.032, 1.0)
    rm.clamp, rm.inputs["From Min"].default_value, rm.inputs["From Max"].default_value, rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = True, 0.18, 0.80, 0.86, 0.94
    m_b.data_type, m_b.inputs[0].default_value = "FLOAT", 0.50
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.52, 0.00038
    for a, b in (
        (tc.outputs["Object"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]),
        (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], rec.inputs["Value"]), (n1.outputs["Fac"], mr_n.inputs["Value"]),
        (mr_n.outputs["Result"], mx_bone.inputs[0]), (rec.outputs["Result"], mx_rec.inputs[0]), (mx_bone.outputs[2], mx_rec.inputs[7]),
        (ao.outputs["AO"], mx_ao.inputs[0]), (mx_rec.outputs[2], mx_ao.inputs[7]), (mx_ao.outputs[2], bsdf.inputs["Base Color"]),
        (n1.outputs["Fac"], rm.inputs["Value"]), (rm.outputs["Result"], bsdf.inputs["Roughness"]),
        (n1.outputs["Fac"], m_b.inputs[2]), (n2.outputs["Fac"], m_b.inputs[3]), (m_b.outputs[0], bp.inputs["Height"]),
        (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.04, 0.0010
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.0, 0.50
    return mat


def _add_capped_muscle_belly(bm: Any, pts: list[Vector], r_max: float, segs: int = 16) -> None:
    """Solid closed tapered oval striated muscle belly (smoothly capped at BOTH ends, zero hollow open straws!)."""
    rings, n, u_v = [], len(pts), None
    for i, p in enumerate(pts):
        u = i / max(1, n - 1)
        taper = max(0.24, max(0.0, math.sin(math.pi * (0.08 + 0.84 * u))) ** 0.65)
        rx, rz = r_max * taper * 0.72, r_max * taper * 1.10
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        u_v = tang.cross(Vector((1.0, 0.0, 0.0))).normalized() if u_v is None else (u_v - tang * u_v.dot(tang)).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + u_v * (rz * math.cos(2.0 * math.pi * k / segs)) + v_v * (rx * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs): nk = (k + 1) % segs; bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    v0, v1 = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * (r_max * 0.35)), bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * (r_max * 0.35))
    for k in range(segs):
        nk = (k + 1) % segs; bm.faces.new((v0, rings[0][nk], rings[0][k])); bm.faces.new((v1, rings[-1][k], rings[-1][nk]))


def _make_striated_muscle_mat() -> Any:
    """Wet striated extraocular muscle belly shader (`Coat 0.80, Rough 0.22`, fibrous crimson + pale tendon tip)."""
    mat = bpy.data.materials.new("Mat_FB_RectusMuscle"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, wv, sep, tend, mx_c, mx_t, bp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Z", 260.0, 3.2
    mx_c.data_type, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", (0.095, 0.009, 0.008, 1.0), (0.26, 0.032, 0.024, 1.0)
    tend.interpolation_type, tend.clamp, tend.inputs["From Min"].default_value, tend.inputs["From Max"].default_value, tend.inputs["To Min"].default_value, tend.inputs["To Max"].default_value = "SMOOTHSTEP", True, -0.002, 0.004, 1.0, 0.0
    mx_t.data_type, mx_t.inputs[7].default_value = "RGBA", (0.52, 0.34, 0.30, 1.0)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.32, 0.00028
    for a, b in ((tc.outputs["Object"], wv.inputs["Vector"]), (tc.outputs["Object"], sep.inputs["Vector"]), (wv.outputs["Fac"], mx_c.inputs[0]), (sep.outputs["Y"], tend.inputs["Value"]), (tend.outputs["Result"], mx_t.inputs[0]), (mx_c.outputs[2], mx_t.inputs[6]), (mx_t.outputs[2], bsdf.inputs["Base Color"]), (wv.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    bsdf.inputs["Roughness"].default_value = 0.22
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.80, 0.08
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.32, 0.0020
    return mat


def _build_orbital_bone_cavity(eye_root: Any, col: Any) -> list[Any]:
    """Fine matte porous ivory-tan orbital bone cavity + solid capped wet striated rectus muscles (ZERO 12-o'clock tab!)."""
    bm, ny, nz, grid = bmesh.new(), 64, 64, []
    for iz in range(nz + 1):
        z = C.lerp(-0.072, 0.072, iz / nz); row = []
        for iy in range(ny + 1):
            y = C.lerp(-0.068, 0.078, iy / ny)
            d_orb, ridge_d = math.hypot((y - 0.002) / 0.021, z / 0.019), math.hypot((y + 0.004) / 0.025, z / 0.024)
            org = 0.0006 * math.sin(y * 143.0 + z * 97.0) + 0.0004 * math.cos(y * 89.0 - z * 173.0 + 1.3)
            x = -0.0018 - 0.020 * math.exp(-d_orb * d_orb * 1.25) - 0.013 * math.exp(-((z + 0.0018) / 0.0065) ** 2) * C.smoothstep(0.008, 0.020, y) + 0.0068 * math.exp(-((ridge_d - 1.02) / 0.30) ** 2) + org
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iz in range(nz):
        for iy in range(ny): bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy]))
    cav = _link_bm("Eye_Orbital_BoneCavity", bm, _make_orbital_cavity_mat(), col, eye_root, shadow=True)
    if sum(p.normal.x for p in cav.data.polygons) < 0.0: cav.data.flip_normals(); cav.data.update()
    ss = cav.modifiers.new("Subsurf", "SUBSURF"); ss.levels, ss.render_levels = 1, 2
    bm_m = bmesh.new()
    for sgn in (1.0, -1.0):
        _add_capped_muscle_belly(bm_m, [Vector((-0.0056 - 0.0040 * (i / 14), 0.0024 + 0.028 * (i / 14), sgn * (0.0104 - 0.0069 * ((i / 14) ** 1.15)))) for i in range(15)], 0.0023, segs=16)
    mus = _link_bm("Eye_Rectus_Muscles", bm_m, _make_striated_muscle_mat(), col, eye_root, shadow=True)
    return [cav, mus]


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


def _build_optic_nerve_and_vessels(eye_root: Any, col: Any, sclera_mat: Any) -> tuple[list[Any], Any, Any, list[Any]]:
    """Dark translucent amber-tissue optic nerve sheath + high-contrast electric-gold/cyan neural surge filaments & pulse nodes."""
    sheath_mat = bpy.data.materials.new("Mat_FB_OpticSheath"); sheath_mat.use_nodes = True; nsh = sheath_mat.node_tree; nsh.nodes.clear()
    osh, bsh, tsh, lwsh, pwsh, mrsh, msh, lpsh, msh2 = (nsh.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    bsh.inputs["Base Color"].default_value, bsh.inputs["Roughness"].default_value = (0.045, 0.022, 0.012, 1.0), 0.44
    if "Specular IOR Level" in bsh.inputs: bsh.inputs["Specular IOR Level"].default_value = 0.18
    if "Coat Weight" in bsh.inputs: bsh.inputs["Coat Weight"].default_value, bsh.inputs["Coat Roughness"].default_value = 0.18, 0.18
    lwsh.inputs["Blend"].default_value, pwsh.operation, pwsh.inputs[1].default_value, pwsh.use_clamp = 0.42, "POWER", 2.4, True
    mrsh.clamp, mrsh.inputs["From Min"].default_value, mrsh.inputs["From Max"].default_value, mrsh.inputs["To Min"].default_value, mrsh.inputs["To Max"].default_value = True, 0.0, 1.0, 0.06, 0.36
    for a, b in ((lwsh.outputs["Facing"], pwsh.inputs[0]), (pwsh.outputs[0], mrsh.inputs["Value"]), (mrsh.outputs["Result"], msh.inputs["Fac"]), (tsh.outputs["BSDF"], msh.inputs[1]), (bsh.outputs["BSDF"], msh.inputs[2]), (lpsh.outputs["Is Shadow Ray"], msh2.inputs["Fac"]), (msh.outputs["Shader"], msh2.inputs[1]), (tsh.outputs["BSDF"], msh2.inputs[2]), (msh2.outputs["Shader"], osh.inputs["Surface"])):
        nsh.links.new(a, b)

    nerve_mat = _make_simple_mat("Mat_FB_OpticAxon", (0.026, 0.012, 0.008, 1.0), 0.64, coat=0.08, sss=0.10)
    nt_n = nerve_mat.node_tree; bsdf_n = next(n for n in nt_n.nodes if n.type == "BSDF_PRINCIPLED")
    tc_n, sep_n, sub_n, ab_n, mr_n, mul_n = (nt_n.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath"))
    tc_n.object = eye_root; sub_n.operation, ab_n.operation, mul_n.operation, mr_n.clamp = "SUBTRACT", "ABSOLUTE", "MULTIPLY", True
    mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value, mr_n.inputs["To Min"].default_value, mr_n.inputs["To Max"].default_value = 0.0, 0.0075, 1.0, 0.0
    np_y = nt_n.nodes.new("ShaderNodeValue"); np_y.name, np_y.outputs[0].default_value = "NervePulseY", 0.0165
    np_g = nt_n.nodes.new("ShaderNodeValue"); np_g.name, np_g.outputs[0].default_value = "NervePulseGain", 2.0
    cr_n = nt_n.nodes.new("ShaderNodeValToRGB")
    cr_n.color_ramp.elements[0].position, cr_n.color_ramp.elements[0].color = 0.05, (0.01, 0.24, 0.42, 1.0)
    cr_n.color_ramp.elements[1].position, cr_n.color_ramp.elements[1].color = 0.65, (0.48, 0.24, 0.01, 1.0)
    for a, b in ((tc_n.outputs["Object"], sep_n.inputs["Vector"]), (sep_n.outputs["Y"], sub_n.inputs[0]), (np_y.outputs[0], sub_n.inputs[1]), (sub_n.outputs[0], ab_n.inputs[0]), (ab_n.outputs[0], mr_n.inputs["Value"]), (mr_n.outputs["Result"], cr_n.inputs["Fac"]), (cr_n.outputs["Color"], bsdf_n.inputs["Emission Color"]), (mr_n.outputs["Result"], mul_n.inputs[0]), (np_g.outputs[0], mul_n.inputs[1]), (mul_n.outputs[0], bsdf_n.inputs["Emission Strength"])):
        nt_n.links.new(a, b)

    # High-contrast saturated electric-gold `(1.0,0.65,0.02)` + electric-cyan `(0.02,0.72,1.0)` neural overload filaments
    surge_gold = _make_simple_mat("Mat_FB_NeuralSurgeGold", (1.0, 0.65, 0.02, 1.0), 0.1, em_rgb=(1.0, 0.65, 0.02), em_s=10.5)
    surge_cyan = _make_simple_mat("Mat_FB_NeuralSurgeCyan", (0.02, 0.72, 1.0, 1.0), 0.1, em_rgb=(0.02, 0.72, 1.0), em_s=9.5)
    ves_mat = _make_simple_mat("Mat_FB_RetinalVessel", (0.18, 0.008, 0.008, 1.0), 0.18, coat=0.78, sss=0.18)

    objs: list[Any] = []
    for tag, r_a, r_b, flare, mat, x_off in (("Eye_Optic_Nerve", 0.0023, 0.0029, 0.00068, sheath_mat, 0.0), ("Eye_Optic_AxonCore", 0.00165, 0.00205, 0.00032, nerve_mat, 0.00012)):
        bm, u_s, v_s, cap_s, rings, caps = bmesh.new(), 32, 28, 6, [], []
        for iu in range(u_s + 1):
            t = iu / u_s; cy, cz, rad = 0.0104 + 0.0250 * t, -0.0034 * (t * t), C.lerp(r_a, r_b, t) + flare * ((1.0 - t) ** 3)
            ring = [bm.verts.new((x_off + rad * (0.0 if iv in (0, v_s) else math.cos(0.5 * math.pi + math.pi * iv / v_s)), cy, cz + rad * (1.0 if iv == 0 else (-1.0 if iv == v_s else math.sin(0.5 * math.pi + math.pi * iv / v_s))))) for iv in range(v_s + 1)]
            rings.append(ring); caps.append([ring[0]] + [bm.verts.new(ring[0].co.lerp(ring[v_s].co, s / cap_s)) for s in range(1, cap_s)] + [ring[v_s]])
        for iu in range(u_s):
            for iv in range(v_s):
                bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]))
            for s in range(cap_s):
                bm.faces.new((caps[iu][s], caps[iu][s + 1], caps[iu + 1][s + 1], caps[iu + 1][s]))
        no = _link_bm(tag, bm, mat, col, eye_root, shadow=(tag == "Eye_Optic_AxonCore"), flat_sagittal=True)
        ss = no.modifiers.new("Subsurf", "SUBSURF"); ss.levels, ss.render_levels = 1, 2
        objs.append(no)

    # 6 PROUD visible branching electric-gold & cyan neural surge filaments (+X = +0.00036..+0.00052!) erupting down dark optic nerve
    bm_ng, bm_nc = bmesh.new(), bmesh.new()
    for fi, z_off in enumerate((-0.00125, -0.00072, -0.00022, 0.00022, 0.00072, 0.00125)):
        pts_nf = [
            Vector((0.00036 + 0.00018 * abs(math.sin(i * 0.65 + fi)), 0.0096 + 0.0255 * (i / 26), -0.0034 * ((i / 26) ** 2) + z_off * C.smoothstep(0.0, 0.14, i / 26) + 0.00026 * math.sin(i * 0.95 + fi * 1.5)))
            for i in range(27)
        ]
        _add_tube_spline(bm_ng if fi % 2 == 0 else bm_nc, pts_nf, 0.00028, 0.00020, segs=8)
    objs.append(_link_bm("Eye_Optic_NeuralSurge_Gold", bm_ng, surge_gold, col, eye_root, shadow=False))
    objs.append(_link_bm("Eye_Optic_NeuralSurge_Cyan", bm_nc, surge_cyan, col, eye_root, shadow=False))

    # 10 animated glowing electric action-potential pulse nodes racing visibly along the dark optic nerve
    pulse_nodes: list[Any] = []
    for pi in range(10):
        bm_p = bmesh.new(); bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=0.00068 if pi % 2 == 0 else 0.00054)
        po = _link_bm(f"Eye_NeuralPulse_{pi:02d}", bm_p, surge_gold if pi % 2 == 0 else surge_cyan, col, eye_root, shadow=False)
        z_lane = (-0.0009, -0.0003, 0.0003, 0.0009, 0.0)[pi % 5]
        for f in range(1111, 1315, 4):
            t = ((f - 1111 + pi * 7) % 44) / 43.0
            po.location = (0.00046 + 0.00016 * math.sin(t * 9.0 + pi), 0.0102 + 0.0245 * t, -0.0034 * (t * t) + z_lane * C.smoothstep(0.0, 0.15, t))
            sc = 0.68 + 0.55 * math.sin(math.pi * t)
            po.scale = (sc, sc * 1.85, sc)
            po.keyframe_insert("location", frame=f); po.keyframe_insert("scale", frame=f)
        pulse_nodes.append(po)

    bm_v = bmesh.new()
    _add_tube_spline(bm_v, [Vector((0.00018, 0.01012 + 0.022 * (i / 20), -0.0032 * ((i / 20) ** 2))) for i in range(21)], 0.00022, 0.00024, segs=8)
    for bi in range(10):
        phi0, r = math.radians(104.0 + bi * 16.5), 0.01007
        pts_p = [Vector((min(-0.00012, r * math.sin(math.radians(176.5 - 102.0 * (s / 16.0))) * math.cos(phi0 + 0.24 * math.sin((s / 16.0) * 4.2 + bi * 1.3))), -r * math.cos(math.radians(176.5 - 102.0 * (s / 16.0))), r * math.sin(math.radians(176.5 - 102.0 * (s / 16.0))) * math.sin(phi0 + 0.24 * math.sin((s / 16.0) * 4.2 + bi * 1.3)))) for s in range(17)]
        _add_tube_spline(bm_v, pts_p, 0.00017, 0.000055, segs=6)
        fork = [pts_p[7]] + [Vector((min(-0.00012, r * math.sin(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))) * math.cos(phi0 + (0.20 if bi % 2 == 0 else -0.20) * (s / 8.0) + 0.16 * math.sin(((7 + s) / 16.0) * 5.0 + bi))), -r * math.cos(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))), r * math.sin(math.radians(176.5 - 102.0 * ((7 + s) / 16.0))) * math.sin(phi0 + (0.20 if bi % 2 == 0 else -0.20) * (s / 8.0) + 0.16 * math.sin(((7 + s) / 16.0) * 5.0 + bi)))) for s in range(1, 9)]
        _add_tube_spline(bm_v, fork, 0.00010, 0.000045, segs=6)
    objs.append(_link_bm("Eye_Retinal_Vessels", bm_v, ves_mat, col, eye_root, shadow=False))
    _ = sclera_mat
    return objs, np_y, np_g, pulse_nodes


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
    """64x48 wet sagittal eye + dark recessed orbital bone cavity + solid striated muscles + electric-gold/cyan optic nerve surge."""
    eye_root = local_roots.get("eye") or bpy.data.objects.new("Root_Eye_Macro", None)
    if eye_root.name not in col.objects:
        col.objects.link(eye_root)
    eye_root.location, eye_root.scale, eye_root.rotation_euler = _EYE_CENTER, (1.18, 1.18, 1.18), Euler((0.0, 0.0, math.radians(-74.0)), "XYZ")
    eye_root.hide_render = eye_root.hide_viewport = False

    ret_mat, ret_bleach_val = _make_bleachable_retina_mat(mats["retina_tissue"], eye_root)
    sclera = _build_sagittal_lathe("Eye_Sclera_Wall", _sphere_prof(0.0122, 28.0, 174.0, 64), _sphere_prof(0.01115, 28.0, 174.0, 64), 48, mats["sclera_tissue"], col, eye_root, cap_sub=2)
    choroid = _build_sagittal_lathe("Eye_Choroid_Layer", _sphere_prof(0.01112, 38.0, 174.0, 64), _sphere_prof(0.01065, 38.0, 174.0, 64), 48, mats["choroid_tissue"], col, eye_root)
    retina = _build_sagittal_lathe("Eye_Retina_Fundus", _sphere_prof(0.01062, 44.0, 179.0, 64), _sphere_prof(0.01018, 44.0, 179.0, 64), 48, ret_mat, col, eye_root)
    nerve_objs, np_y, np_g, pulse_nodes = _build_optic_nerve_and_vessels(eye_root, col, mats["sclera_tissue"])
    cornea = _build_sagittal_lathe("Eye_Cornea_Dome", _sphere_prof(0.0079, 1.5, 47.0, 48, yc=-0.0055), _sphere_prof(0.0073, 1.5, 47.0, 48, yc=-0.0055), 48, mats["cornea_glass"], col, eye_root, shadow=False)
    iris = _build_sagittal_lathe("Eye_Iris_Diaphragm", [(-0.0096 + 0.0004 * (i / 20), 0.0022 + 0.0036 * (i / 20)) for i in range(21)], [(-0.0091 + 0.0004 * (i / 20), 0.0022 + 0.0036 * (i / 20)) for i in range(21)], 48, mats["iris_macro"], col, eye_root)
    lens_o = [(-0.0083 + 0.0019 * (1.0 - math.cos(0.5 * math.pi * i / 24)), max(0.00015, 0.0044 * math.sin(0.5 * math.pi * i / 24))) for i in range(25)]
    lens_i = [(-0.0045 - 0.0019 * (1.0 - math.cos(0.5 * math.pi * i / 24)), max(0.00015, 0.0044 * math.sin(0.5 * math.pi * i / 24))) for i in range(25)]
    lens = _build_sagittal_lathe("Eye_Crystalline_Lens", lens_o, lens_i, 48, mats["cornea_glass"], col, eye_root, shadow=False, cap_sub=5, cap_ends=False)
    bleach_shell = _build_sagittal_lathe("Eye_Retina_Bleach_Wave", _sphere_prof(0.01004, 86.0, 179.0, 48), _sphere_prof(0.00994, 86.0, 179.0, 48), 40, mats["retina_bleach"], col, eye_root, shadow=False)
    fov_flare = _build_sagittal_lathe("Eye_Fovea_OverloadFlare", _sphere_prof(0.01000, 136.0, 178.5, 32), _sphere_prof(0.00984, 136.0, 178.5, 32), 32, mats["retina_bleach"], col, eye_root, shadow=False, cap_ends=False)

    eye_meshes = {o.name: o for o in (sclera, choroid, retina, cornea, iris, lens, *nerve_objs)}
    photon_rays = _build_optical_caustics(eye_root, col, mats["photon_ray"])
    orbit_objs = _build_orbital_bone_cavity(eye_root, col)
    l_key = _make_macro_light(col, "Light_Eye_MacroKey", (-0.11, 1.68, 1.72), _EYE_CENTER, (1.0, 0.90, 0.78), 0.045, 52.0)
    l_rim = _make_macro_light(col, "Light_Eye_MacroRim", (0.05, 1.85, 1.70), _EYE_CENTER, (0.24, 0.80, 1.0), 0.055, 58.0)
    ld_e = bpy.data.lights.new("Light_Retina_7MCd", type="POINT"); ld_e.color, ld_e.energy, ld_e.shadow_soft_size = (1.0, 0.72, 0.24), 0.0, 0.004
    l_eye = bpy.data.objects.new("Light_Retina_7MCd", ld_e); l_eye.parent, l_eye.location = eye_root, (0.002, 0.007, 0.0); col.objects.link(l_eye)

    bf_node, bg_node, pr_node = (mats["retina_bleach"].node_tree.nodes.get("BleachFactor"), mats["retina_bleach"].node_tree.nodes.get("BleachGain"), mats["photon_ray"].node_tree.nodes.get("PhotonRayGain"))
    for f in sorted(set([1, 1033, 1034, 1110, 1111] + list(range(1112, 1315, 8)) + [1139, 1185, 1275, 1288, 1314, 1315, C.TOTAL_FRAMES])):
        in_e = 1111 <= f <= 1314; bp = C.retina_bleach_progress(float(f)) if in_e else 0.0
        ret_bleach_val.outputs[0].default_value = float(C.clamp(bp * 0.94, 0.0, 0.96)); ret_bleach_val.outputs[0].keyframe_insert("default_value", frame=f)
        if bf_node is not None:
            bf_node.outputs[0].default_value = float(bp); bf_node.outputs[0].keyframe_insert("default_value", frame=f)
        if bg_node is not None:
            bg_node.outputs[0].default_value = float(1.15 * bp if in_e else 0.0); bg_node.outputs[0].keyframe_insert("default_value", frame=f)
        if pr_node is not None:
            pr_node.outputs[0].default_value = float((0.90 + 0.95 * bp) if in_e else 0.0); pr_node.outputs[0].keyframe_insert("default_value", frame=f)
        np_y.outputs[0].default_value = float(C.lerp(0.0112, 0.0285, C.clamp((f - 1125.0) / 150.0, 0.0, 1.0))); np_y.outputs[0].keyframe_insert("default_value", frame=f)
        np_g.outputs[0].default_value = float((1.2 + 1.4 * C.smoothstep(1132.0, 1185.0, float(f))) if in_e else 0.0); np_g.outputs[0].keyframe_insert("default_value", frame=f)
        l_key.data.energy = 0.14 if in_e else 0.0; l_key.data.keyframe_insert("energy", frame=f)
        l_rim.data.energy = 0.12 if in_e else 0.0; l_rim.data.keyframe_insert("energy", frame=f)
        l_eye.data.energy = float((0.06 + 0.34 * bp * bp) if in_e else 0.0); l_eye.data.keyframe_insert("energy", frame=f)
    for obj in list(eye_meshes.values()) + [bleach_shell, fov_flare] + orbit_objs + photon_rays + pulse_nodes:
        SA.keyframe_visibility(obj, [(1111, 1314)], total_frames=C.TOTAL_FRAMES)
    return {"root": eye_root, "meshes": eye_meshes, "bleach_shell": bleach_shell, "photon_rays": photon_rays, "light": l_eye}


def build_hero_flashbang_anatomy(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build dark recessed orbital/retina anatomy + recessed trabecular temporal-bone inner ear."""
    eye, ear = _build_eye_chamber(col, mats, local_roots), build_inner_ear_chamber(col, mats, local_roots)
    print(f"[Anatomy] Built sagittal eye ({len(eye['meshes'])} parts + dark orbital cavity + striated muscles + electric neural surge) + trabecular temporal-bone inner ear.", flush=True)
    return {"eye": eye, "ear": ear}
