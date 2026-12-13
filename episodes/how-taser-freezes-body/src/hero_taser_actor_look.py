"""hero_taser_actor_look.py — V4 Crystal-Clear Cornea + Deep Hazel Iris/Black Pupil, Dark Espresso Hair & Brows, Matte Pore Skin."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import studio_rig_ik as RIK

_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def build_short_hair_mat() -> Any:
    """Rich dark espresso hair (`(0.003..0.015)`, `Rough 0.42`, tinted brown spec, `Sheen=0`, ZERO grey clay!)."""
    mat = bpy.data.materials.new("Mat_Actor_ShortHair")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, mp, ns, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = (18.0, 18.0, 2.2)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 90.0, 8.0, 0.65
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.30, 0.0007
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)

    tex_p = _MHCLO_DIR / "hair_short04" / "short04_diffuse.png"
    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"
    mx_c.inputs[6].default_value = (0.0032, 0.0020, 0.0014, 1.0)
    mx_c.inputs[7].default_value = (0.0150, 0.0100, 0.0075, 1.0)
    if tex_p.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(tex_p), check_existing=True)
        a_mr = nt.nodes.new("ShaderNodeMapRange"); a_mr.clamp, a_mr.interpolation_type = True, "SMOOTHSTEP"
        a_mr.inputs["From Min"].default_value, a_mr.inputs["From Max"].default_value = 0.18, 0.78
        a_mr.inputs["To Min"].default_value, a_mr.inputs["To Max"].default_value = 0.0, 1.0
        nt.links.new(tex.outputs["Alpha"], a_mr.inputs["Value"])
        nt.links.new(a_mr.outputs["Result"], bsdf.inputs["Alpha"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
        m_fac = nt.nodes.new("ShaderNodeMath"); m_fac.operation, m_fac.use_clamp = "MULTIPLY", True
        nt.links.new(bw.outputs["Val"], m_fac.inputs[0]); nt.links.new(ns.outputs["Fac"], m_fac.inputs[1])
        nt.links.new(m_fac.outputs[0], mx_c.inputs[0])
    else:
        nt.links.new(ns.outputs["Fac"], mx_c.inputs[0])
    nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, (
        ("Roughness", 0.42), ("Specular IOR Level", 0.07),
        ("Specular Tint", (0.14, 0.08, 0.04, 1.0)),
        ("Sheen Weight", 0.0), ("Coat Weight", 0.0),
    ))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _grade_eyebrows(obj: Any) -> None:
    """Force ALL material slots on 3D eyebrows to rich dark espresso (`Rough 0.46`, `Sheen=0`, ZERO grey clay!)."""
    obj.visible_shadow = False
    for slot in obj.material_slots:
        if not slot.material or not slot.material.use_nodes:
            continue
        mat = slot.material = slot.material.copy()
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        for lk in list(bsdf.inputs["Base Color"].links):
            nt.links.remove(lk)
        bsdf.inputs["Base Color"].default_value = (0.008, 0.005, 0.0038, 1.0)
        if bsdf.inputs["Alpha"].is_linked:
            src_a = bsdf.inputs["Alpha"].links[0].from_socket
            nt.links.remove(bsdf.inputs["Alpha"].links[0])
            a_mr = nt.nodes.new("ShaderNodeMapRange"); a_mr.clamp, a_mr.interpolation_type = True, "SMOOTHSTEP"
            a_mr.inputs["From Min"].default_value, a_mr.inputs["From Max"].default_value = 0.08, 0.40
            a_mr.inputs["To Min"].default_value, a_mr.inputs["To Max"].default_value = 0.0, 1.0
            nt.links.new(src_a, a_mr.inputs["Value"])
            nt.links.new(a_mr.outputs["Result"], bsdf.inputs["Alpha"])
        set_bsdf(bsdf, (
            ("Roughness", 0.46), ("Specular IOR Level", 0.05),
            ("Specular Tint", (0.12, 0.07, 0.04, 1.0)),
            ("Sheen Weight", 0.0), ("Coat Weight", 0.0),
        ))


def _radial_eye_dist(nt: Any, cx: float, cz: float, r_norm: float, dual: bool) -> tuple[Any, Any, Any]:
    """Return `(tc, sep, dn)` where `dn = sqrt((x-cx)^2 + (z-cz)^2) / r_norm` in local eye object coordinates."""
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
    if dual:
        ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
    dx, dz = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    dx.operation, dx.inputs[1].default_value = "SUBTRACT", abs(cx) if dual else cx
    dz.operation, dz.inputs[1].default_value = "SUBTRACT", cz
    nt.links.new(xs, dx.inputs[0]); nt.links.new(sep.outputs["Z"], dz.inputs[0])
    mx2, mz2, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
    for n, op in ((mx2, "MULTIPLY"), (mz2, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")):
        n.operation = op
    dv.inputs[1].default_value = max(1e-4, r_norm)
    for a, b in (
        (dx.outputs[0], mx2.inputs[0]), (dx.outputs[0], mx2.inputs[1]),
        (dz.outputs[0], mz2.inputs[0]), (dz.outputs[0], mz2.inputs[1]),
        (mx2.outputs[0], add.inputs[0]), (mz2.outputs[0], add.inputs[1]),
        (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0]),
    ):
        nt.links.new(a, b)
    return tc, sep, dv.outputs[0]


def _build_eye_mats(tag: str, cx: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    """Deep dark hazel-brown iris + pure-black pupil (`PupilSize=0.24`) + crystal-clear Fresnel cornea + warm ivory sclera."""
    m_ir = bpy.data.materials.new(f"Mat_EyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx, ramp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    tc, _, dn = _radial_eye_dist(nt, cx, cz, r_ir, dual)

    ns_f = nt.nodes.new("ShaderNodeTexNoise")
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 360.0, 6.0, 0.62
    nt.links.new(tc.outputs["Object"], ns_f.inputs["Vector"])
    f_off = nt.nodes.new("ShaderNodeMapRange"); f_off.inputs["To Min"].default_value, f_off.inputs["To Max"].default_value = -0.04, 0.04
    nt.links.new(ns_f.outputs["Fac"], f_off.inputs["Value"])
    pup_m = nt.nodes.new("ShaderNodeMapRange"); pup_m.clamp = True
    pup_m.inputs["From Min"].default_value, pup_m.inputs["From Max"].default_value = 0.25, 0.30
    pup_m.inputs["To Min"].default_value, pup_m.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(dn, pup_m.inputs["Value"])
    f_mul = nt.nodes.new("ShaderNodeMath"); f_mul.operation = "MULTIPLY"
    nt.links.new(f_off.outputs["Result"], f_mul.inputs[0]); nt.links.new(pup_m.outputs["Result"], f_mul.inputs[1])
    d_mod = nt.nodes.new("ShaderNodeMath"); d_mod.operation, d_mod.use_clamp = "ADD", True
    nt.links.new(dn, d_mod.inputs[0]); nt.links.new(f_mul.outputs[0], d_mod.inputs[1])

    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.24, (0.0000, 0.0000, 0.0000, 1.0)  # Pure pitch-black pupil
    cr.elements[1].position, cr.elements[1].color = 0.29, (0.078, 0.034, 0.009, 1.0)    # Warm amber-hazel collarette
    cr.elements.new(0.56).color = (0.035, 0.015, 0.005, 1.0)                            # Deep dark hazel-brown stroma
    cr.elements.new(0.84).color = (0.004, 0.002, 0.001, 1.0)                            # Crisp dark limbal ring

    em_mr = nt.nodes.new("ShaderNodeMapRange"); em_mr.clamp = True
    em_mr.inputs["From Min"].default_value, em_mr.inputs["From Max"].default_value = 0.25, 0.34
    em_mr.inputs["To Min"].default_value, em_mr.inputs["To Max"].default_value = 0.0, 0.025
    set_bsdf(bsdf, (("Roughness", 0.22), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0), ("Emission Color", (0.065, 0.028, 0.009, 1.0))))
    for a, b in ((d_mod.outputs[0], ramp.inputs["Fac"]), (dn, em_mr.inputs["Value"]), (em_mr.outputs["Result"], bsdf.inputs["Emission Strength"]), (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    # Outer Sclera + 100% Crystal-Clear Cornea Dome (`Transparent + 0.34*Fresnel Glossy` over anterior iris!)
    m_sc = bpy.data.materials.new(f"Mat_EyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gl2, lp2 = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath"))
    _, sep2, dn2 = _radial_eye_dist(nt2, cx, cz, r_ir, dual)
    rad_c = nt2.nodes.new("ShaderNodeMapRange"); rad_c.clamp, rad_c.interpolation_type = True, "SMOOTHSTEP"
    rad_c.inputs["From Min"].default_value, rad_c.inputs["From Max"].default_value, rad_c.inputs["To Min"].default_value, rad_c.inputs["To Max"].default_value = 0.86, 1.02, 1.0, 0.0
    nt2.links.new(dn2, rad_c.inputs["Value"])
    front_y = nt2.nodes.new("ShaderNodeMapRange"); front_y.clamp, front_y.interpolation_type = True, "SMOOTHSTEP"
    front_y.inputs["From Min"].default_value, front_y.inputs["From Max"].default_value, front_y.inputs["To Min"].default_value, front_y.inputs["To Max"].default_value = -0.1360, -0.1382, 0.0, 1.0
    nt2.links.new(sep2.outputs["Y"], front_y.inputs["Value"])
    c_mask = nt2.nodes.new("ShaderNodeMath"); c_mask.operation, c_mask.use_clamp = "MULTIPLY", True
    nt2.links.new(rad_c.outputs["Result"], c_mask.inputs[0]); nt2.links.new(front_y.outputs["Result"], c_mask.inputs[1])

    fr = nt2.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.376
    fr_s = nt2.nodes.new("ShaderNodeMath"); fr_s.operation, fr_s.use_clamp, fr_s.inputs[1].default_value = "MULTIPLY", True, 0.34
    nt2.links.new(fr.outputs["Fac"], fr_s.inputs[0])
    fr_cam = nt2.nodes.new("ShaderNodeMath"); fr_cam.operation, fr_cam.use_clamp = "MULTIPLY", True
    nt2.links.new(fr_s.outputs[0], fr_cam.inputs[0]); nt2.links.new(lp2.outputs["Is Camera Ray"], fr_cam.inputs[1])
    gl2.inputs["Color"].default_value, gl2.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.012
    tr2.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx_cor = nt2.nodes.new("ShaderNodeMixShader")
    nt2.links.new(fr_cam.outputs[0], mx_cor.inputs["Fac"]); nt2.links.new(tr2.outputs["BSDF"], mx_cor.inputs[1]); nt2.links.new(gl2.outputs["BSDF"], mx_cor.inputs[2])

    set_bsdf(bsdf2, (("Base Color", (0.95, 0.92, 0.89, 1.0)), ("Roughness", 0.18), ("Specular IOR Level", 0.30), ("Coat Weight", 0.45), ("Coat Roughness", 0.020), ("Emission Color", (0.95, 0.92, 0.89, 1.0)), ("Emission Strength", 0.022)))
    mx_sc, mx_sh = nt2.nodes.new("ShaderNodeMixShader"), nt2.nodes.new("ShaderNodeMixShader")
    for a, b in ((c_mask.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_cor.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def _add_tear_meniscus(arm: Any, eye_obj: Any, col: Any) -> list[Any]:
    """Build 0.8mm wet refractive lower-lid tear meniscus bmesh strips weighted to head bone."""
    import math
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    mat = bpy.data.materials.get("Mat_Eye_TearMeniscus") or bpy.data.materials.new("Mat_Eye_TearMeniscus")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tr, lp, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    set_bsdf(bsdf, (("Base Color", (1.0, 1.0, 1.0, 1.0)), ("Roughness", 0.015), ("IOR", 1.336), ("Transmission Weight", 0.94), ("Coat Weight", 0.85), ("Coat Roughness", 0.01)))
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    pts = [v.co for v in eye_obj.data.vertices]
    r_eye = [p for p in pts if p.x > 0.0]
    if not r_eye:
        return []
    ex = 0.5 * (min(p.x for p in r_eye) + max(p.x for p in r_eye))
    ey = min(p.y for p in r_eye) - 0.0004
    ez = 0.5 * (min(p.z for p in r_eye) + max(p.z for p in r_eye)) - 0.0046
    head_vg = next((vg.name for vg in eye_obj.vertex_groups if "spine.006" in vg.name or "head" in vg.name.lower()), "DEF-spine.006")
    out_objs = []
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        bm, n_u, n_s, rings = bmesh.new(), 10, 8, []
        for iu in range(n_u + 1):
            t = -1.0 + 2.0 * (iu / float(n_u))
            ctr = Vector((sgn * ex + 0.0085 * t, ey + 0.0022 * t * t, ez + 0.0012 * t * t))
            rad = 0.00040 * (1.0 - 0.35 * t * t)
            rings.append([bm.verts.new(ctr + Vector((0.0, rad * math.cos(k * math.tau / n_s), rad * math.sin(k * math.tau / n_s)))) for k in range(n_s)])
        for iu in range(n_u):
            for k in range(n_s):
                kn = (k + 1) % n_s
                bm.faces.new((rings[iu][k], rings[iu][kn], rings[iu + 1][kn], rings[iu + 1][k])).smooth = True
        me = bpy.data.meshes.new(f"Eye_TearMeniscus_{side}_Mesh")
        me.materials.append(mat); bm.to_mesh(me); bm.free(); me.update()
        to = bpy.data.objects.new(f"Eye_TearMeniscus_{side}", me)
        to.parent, to.matrix_parent_inverse, to.matrix_local, to.visible_shadow = arm, eye_obj.matrix_parent_inverse.copy(), eye_obj.matrix_local.copy(), False
        col.objects.link(to)
        vg = to.vertex_groups.new(name=head_vg)
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
        to.modifiers.new("Armature", "ARMATURE").object = arm
        out_objs.append(to)
    return out_objs


def _grade_body_skin(body_obj: Any) -> None:
    """Natural matte pore skin (`Coat=0`, `Rough 0.47..0.54`, `Spec=0.30`, ZERO bronze glare or yellow palm tint!)."""
    for slot in body_obj.material_slots:
        if not slot.material or not slot.material.use_nodes:
            continue
        mat = slot.material = slot.material.copy()
        nt = mat.node_tree
        for bsdf in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            bc = bsdf.inputs["Base Color"]
            if bc.is_linked:
                src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                gam.inputs["Gamma"].default_value = 1.04
                hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.502, 0.92, 0.86
                nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
            tc = nt.nodes.new("ShaderNodeTexCoord")
            p_med, p_fine = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
            p_med.inputs["Scale"].default_value, p_med.inputs["Detail"].default_value = 480.0, 6.0
            p_fine.inputs["Scale"].default_value, p_fine.inputs["Detail"].default_value = 1850.0, 8.0
            nt.links.new(tc.outputs["Object"], p_med.inputs["Vector"]); nt.links.new(tc.outputs["Object"], p_fine.inputs["Vector"])
            mx_p = nt.nodes.new("ShaderNodeMix"); mx_p.data_type = "FLOAT"; mx_p.inputs[0].default_value = 0.55
            nt.links.new(p_med.outputs["Fac"], mx_p.inputs[2]); nt.links.new(p_fine.outputs["Fac"], mx_p.inputs[3])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.130, 0.00058
            nt.links.new(mx_p.outputs[0], bp.inputs["Height"])
            for lk in list(bsdf.inputs["Normal"].links):
                nt.links.remove(lk)
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
            for sk in ("Roughness", "Specular IOR Level", "Specular", "Coat Weight", "Clearcoat"):
                if sk in bsdf.inputs:
                    for lk in list(bsdf.inputs[sk].links):
                        nt.links.remove(lk)
            r_mr = nt.nodes.new("ShaderNodeMapRange"); r_mr.clamp = True
            r_mr.inputs["From Min"].default_value, r_mr.inputs["From Max"].default_value = 0.20, 0.80
            r_mr.inputs["To Min"].default_value, r_mr.inputs["To Max"].default_value = 0.54, 0.64
            nt.links.new(p_med.outputs["Fac"], r_mr.inputs["Value"])
            nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])
            set_bsdf(bsdf, (("Specular IOR Level", 0.16), ("Coat Weight", 0.0), ("Subsurface Weight", 0.24), ("Subsurface Scale", 0.0050), ("Subsurface Radius", (1.0, 0.35, 0.20))))
            if hasattr(bsdf, "subsurface_method"):
                bsdf.subsurface_method = "RANDOM_WALK_SKIN"


def grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any, arm: Any, col: Any) -> list[Any]:
    """Apply matte pore skin, crystal-clear cornea + dark hazel eyes, dark espresso brows & clean body shrink."""
    kept: list[Any] = []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("suit", "afro", "hair", "dread", "wig", "shoes04")):
            md = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
        else:
            kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        for mod in list(body_obj.modifiers):
            if mod.type == "MASK" and ("suit" in mod.name.lower() or "shoes" in mod.name.lower()):
                body_obj.modifiers.remove(mod)
        while len(body_obj.data.materials) > 1:
            body_obj.data.materials.pop()
        for p in body_obj.data.polygons:
            p.material_index = 0
        body_obj.data.update()
        _grade_body_skin(body_obj)
        vg = body_obj.vertex_groups.get("Mask_UnderJacket") or body_obj.vertex_groups.new(name="Mask_UnderJacket")
        vg.add([v.index for v in body_obj.data.vertices if (0.11 <= v.co.z <= 1.505 and (abs(v.co.x) < 0.435 or v.co.z > 1.24)) or (v.co.y > 0.045 and 1.48 <= v.co.z <= 1.532) or v.co.z < 0.115], 1.0, "REPLACE")
        mk = body_obj.modifiers.new("Mask_UnderJacket", "MASK"); mk.vertex_group, mk.invert_vertex_group = vg.name, True
        RIK.apply_underclothes_shrink(body_obj, strength=-0.012)
        if (vg_sh := body_obj.vertex_groups.get("UnderClothes_Shrink")) is not None:
            vg_sh.remove([v.index for v in body_obj.data.vertices if v.co.z > 1.520 or abs(v.co.x) > 0.440])
        vg_ft = body_obj.vertex_groups.new(name="Shrink_Feet")
        vg_ft.add([v.index for v in body_obj.data.vertices if v.co.z < 0.168], 1.0, "REPLACE")
        m_ft = body_obj.modifiers.new("Shrink_Feet", "DISPLACE"); m_ft.vertex_group, m_ft.strength, m_ft.mid_level = vg_ft.name, -0.014, 0.0
        arm_i = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
        if arm_i is not None:
            body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_i)
    for obj in list(kept):
        low = obj.name.lower()
        if "teeth" in low and obj.type == "MESH":
            for v in obj.data.vertices: v.co.y += 0.0028
            obj.data.update()
        elif "eyebrow" in low and obj.type == "MESH": _grade_eyebrows(obj)
        elif "eyelash" in low: obj.visible_shadow = False
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005)
            cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = _build_eye_mats(obj.name, cx, cz, max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
            kept.extend(_add_tear_meniscus(arm, obj, col))
    return kept


def setup_shirt_xray_slots(shirt: Any) -> int:
    """Split shirt into Slot 0 (opaque sleeves/back/collar/hem) & Slot 1 (front-torso X-ray + `torso_xray_mask`)."""
    me = shirt.data
    arm_ids = {vg.index for vg in shirt.vertex_groups if any(k in vg.name.lower() for k in ("upper_arm", "forearm", "hand"))}
    vals = [1.0 if (sum(g.weight for g in v.groups if g.group in arm_ids) < 0.18 and abs(v.co.x) < 0.192 and v.co.y < 0.045 and 0.988 < v.co.z < 1.438) else 0.0 for v in me.vertices]
    attr = me.attributes.get("torso_xray_mask") or me.attributes.new(name="torso_xray_mask", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", vals)
    if len(me.materials) == 1 and me.materials[0] is not None:
        m_xr = me.materials[0].copy(); m_xr.name = "Mat_Taser_Denim_Jacket_TorsoXRay"; me.materials.append(m_xr)
    n_xr = 0
    for poly in me.polygons:
        is_xr = all(vals[vi] > 0.5 for vi in poly.vertices)
        poly.material_index = 1 if is_xr else 0
        if is_xr: n_xr += 1
    me.update(); return n_xr


def weld_jeans_crotch_flush(jeans: Any) -> int:
    """Weld inner-thigh crotch & lift posterior perineal vertices strictly ABOVE smooth anterior arch (ZERO black triangle!)."""
    import math; import bmesh  # type: ignore[import-not-found]
    bm = bmesh.new(); bm.from_mesh(jeans.data)
    c_verts = {v for e in bm.edges if e.is_boundary for v in e.verts if abs(v.co.x) < 0.068 and 0.805 < v.co.z < 0.925}
    for v in c_verts: v.co.x *= 0.22; v.co.z = max(0.848, v.co.z)
    if c_verts: bmesh.ops.remove_doubles(bm, verts=list(c_verts), dist=0.024)
    rem = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x) < 0.072 and 0.805 < v.co.z < 0.925 for v in e.verts)]
    if rem: bmesh.ops.holes_fill(bm, edges=rem, sides=24)
    for v in bm.verts:
        if abs(v.co.x) < 0.072 and 0.785 < v.co.z < 0.888:
            wx, wy = math.exp(-((v.co.x / 0.042) ** 2)), max(0.0, min(1.0, (v.co.y + 0.040) / 0.055))
            z_min = 0.820 + (0.046 + 0.022 * wy) * wx
            if v.co.z < z_min: v.co.z = z_min
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(jeans.data); bm.free(); jeans.data.update(); return len(c_verts)
