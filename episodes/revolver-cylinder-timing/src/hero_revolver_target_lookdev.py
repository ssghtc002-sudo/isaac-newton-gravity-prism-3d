"""hero_revolver_target_lookdev.py — Suit/Afro Purge, Photoreal Eyes, Matte AgX Pore+Stubble Skin & 3D Eyebrows (<= 290 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import revolver_contract as C
import studio_animation as SA


def set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, shadow: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(shadow)
    col.objects.link(obj)
    return obj


def purge_old_clothes_and_paint_stubble(meshes: list[Any], body_obj: Any) -> list[Any]:
    """Delete legacy Blendkit suit/afro/shoes meshes, unmask `Human`, and paint subtle 5-o'clock `StubbleMask`."""
    kept: list[Any] = []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("suit", "afro", "hair", "dread", "wig", "shoes04")):
            md = obj.data if obj.type == "MESH" else None
            obj.hide_render = obj.hide_viewport = True
            bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
            continue
        kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        for mod in list(body_obj.modifiers):
            if mod.type == "MASK" and ("suit" in mod.name.lower() or "shoes" in mod.name.lower()):
                body_obj.modifiers.remove(mod)
        me = body_obj.data
        if "ScalpBuzzMask" in me.attributes:
            me.attributes.remove(me.attributes["ScalpBuzzMask"])
        # Keep ONLY 1 skin material on Human base body (ZERO painted-on spandex!)
        while len(me.materials) > 1:
            me.materials.pop()
        for p in me.polygons:
            p.material_index = 0
        attr = me.attributes.get("StubbleMask") or me.attributes.new(name="StubbleMask", type="FLOAT", domain="POINT")
        vals = [0.0] * len(me.vertices)
        for i, v in enumerate(me.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            # Subtle 5-o'clock jaw/chin/cheek/upper-lip beard shadow (z=1.575..1.652, front face y<-0.068)
            if 1.575 <= z <= 1.656 and y < -0.064 and abs(x) <= 0.068:
                wz_lo = C.smoothstep(1.575, 1.594, z)
                z_top = 1.646 - 0.020 * ((abs(x) / 0.065) ** 1.4)
                wz_hi = 1.0 - C.smoothstep(z_top - 0.010, z_top + 0.010, z)
                wy = C.smoothstep(-0.064, -0.095, y)
                wx = 1.0 - C.smoothstep(0.048, 0.068, abs(x))
                mouth_gap = 1.0 - 0.85 * math.exp(-(((z - 1.628) / 0.010) ** 2 + (x / 0.024) ** 2))
                vals[i] = C.clamp(wz_lo * wz_hi * wy * wx * mouth_gap, 0.0, 1.0)
        attr.data.foreach_set("value", vals)
        me.update()
    return kept


def woven_mat(
    name: str, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float],
    rough: float = 0.88, spec: float = 0.12, sheen_tint: tuple[float, float, float, float] = (0.02, 0.02, 0.018, 1.0),
    weave_scale: float = 260.0, sheen_weight: float = 0.28, bump_str: float = 0.38, bump_dist: float = 0.0006,
    use_wave: bool = True,
) -> Any:
    """Deep matte rugged woven/micro-grain PBR material with dark Sheen Tint (ZERO concentric moiré, ZERO white sheen!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, tc, ns, c_mx, bp = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord",
                                  "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump")
    )
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = (weave_scale * 2.2 if use_wave else weave_scale), 8.0, 0.72
    c_mx.data_type, c_mx.inputs[6].default_value, c_mx.inputs[7].default_value = "RGBA", col_a, col_b
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, bump_dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    if use_wave:
        wx, wy, g_mx, w_mx = (nt.nodes.new(t) for t in ("ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeMix"))
        wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", weave_scale
        wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", weave_scale
        g_mx.data_type, g_mx.inputs[0].default_value, w_mx.data_type, w_mx.inputs[0].default_value = "FLOAT", 0.50, "FLOAT", 0.36
        for a, b in ((tc.outputs["Object"], wx.inputs["Vector"]), (tc.outputs["Object"], wy.inputs["Vector"]), (wx.outputs["Fac"], g_mx.inputs[2]), (wy.outputs["Fac"], g_mx.inputs[3]), (g_mx.outputs[0], w_mx.inputs[2]), (ns.outputs["Fac"], w_mx.inputs[3])):
            nt.links.new(a, b)
        fac_out = w_mx.outputs[0]
    else:
        fac_out = ns.outputs["Fac"]
    for a, b in ((fac_out, c_mx.inputs[0]), (c_mx.outputs[2], bsdf.inputs["Base Color"]), (fac_out, bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec), ("Specular Tint", (0.08, 0.08, 0.08, 1.0)), ("Sheen Weight", sheen_weight), ("Sheen Roughness", 0.78), ("Sheen Tint", sheen_tint), ("Coat Weight", 0.0)))
    return mat


def leather_mat(
    name: str, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float],
    rough: float = 0.76, spec: float = 0.09, spec_tint: tuple[float, float, float, float] = (0.45, 0.25, 0.14, 1.0),
) -> Any:
    """Matte tumbled saddle-brown leather shader (`Voronoi F1` grain bump, warm Specular Tint, ZERO silver washout)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, tc, vor, ns, c_mx, bp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 320.0, 95.0, 7.0
    c_mx.data_type, c_mx.inputs[6].default_value, c_mx.inputs[7].default_value = "RGBA", col_a, col_b
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.62, 0.0010
    for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], c_mx.inputs[0]), (c_mx.outputs[2], bsdf.inputs["Base Color"]), (vor.outputs["Distance"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec), ("Specular Tint", spec_tint), ("Metallic", 0.0), ("Coat Weight", 0.0)))
    return mat


def _rebuild_photoreal_eye(eye_obj: Any, tag: str) -> dict[str, Any]:
    """Single-surface exact-axis angular eye shader: crisp jet-black pupil + widened espresso iris (Coat=0.22, Spec=0.20)."""
    eye_obj.visible_shadow = False
    for m in eye_obj.modifiers:
        if m.type == "MASK":
            m.show_render = m.show_viewport = False
    me = eye_obj.data
    s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
    s1 = [me.vertices[vi].co for p in me.polygons if p.material_index == 1 for vi in p.vertices]
    if not s0 or not s1:
        return {}
    ctr_i = Vector((0.5 * (min(p.x for p in s0) + max(p.x for p in s0)), 0.5 * (min(p.y for p in s0) + max(p.y for p in s0)), 0.5 * (min(p.z for p in s0) + max(p.z for p in s0))))
    ctr_s = Vector((0.5 * (min(p.x for p in s1) + max(p.x for p in s1)), 0.5 * (min(p.y for p in s1) + max(p.y for p in s1)), 0.5 * (min(p.z for p in s1) + max(p.z for p in s1))))
    gaze = (ctr_i - ctr_s).normalized()

    mat = bpy.data.materials.new(f"Mat_Target_Eye_{tag}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, lp, tr, mx_sh = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc, v_sub, v_nrm, v_dot = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeVectorMath"))
    v_sub.operation, v_sub.inputs[1].default_value = "SUBTRACT", tuple(ctr_s)
    v_nrm.operation, v_dot.operation, v_dot.inputs[1].default_value = "NORMALIZE", "DOT_PRODUCT", tuple(gaze)
    r_col, r_rgh, r_em = (nt.nodes.new("ShaderNodeValToRGB") for _ in range(3))
    ns_f, mr_f, c_mul = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix")
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value = 260.0, 6.0
    mr_f.clamp, mr_f.inputs["To Min"].default_value, mr_f.inputs["To Max"].default_value = True, 0.86, 1.12
    c_mul.data_type, c_mul.blend_type, c_mul.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    # Color ramp on cos_theta = dot(normalize(P_obj - ctr_s), gaze_local): sclera -> limbal (0.772) -> dark espresso -> jet-black pupil (0.916)
    cc = r_col.color_ramp
    cc.elements[0].position, cc.elements[0].color = 0.748, (0.86, 0.82, 0.78, 1.0)
    cc.elements[1].position, cc.elements[1].color = 0.772, (0.004, 0.002, 0.001, 1.0)
    cc.elements.new(0.812).color = (0.020, 0.0080, 0.0026, 1.0)
    cc.elements.new(0.868).color = (0.022, 0.0088, 0.0028, 1.0)
    cc.elements.new(0.904).color = (0.012, 0.0050, 0.0018, 1.0)
    cc.elements.new(0.916).color = (0.001, 0.001, 0.001, 1.0)
    cc.elements.new(1.000).color = (0.001, 0.001, 0.001, 1.0)
    # Roughness ramp: 0.14 moist sclera -> 0.020 wet cornea across iris & pupil
    rr = r_rgh.color_ramp
    rr.elements[0].position, rr.elements[0].color = 0.748, (0.14, 0.14, 0.14, 1.0)
    rr.elements[1].position, rr.elements[1].color = 0.772, (0.020, 0.020, 0.020, 1.0)
    # Emission ramp: exact 0.0 on sclera & jet-black pupil; subtle 0.008 dark-espresso shadow floor on iris band only
    ee = r_em.color_ramp
    ee.elements[0].position, ee.elements[0].color = 0.768, (0.0, 0.0, 0.0, 1.0)
    ee.elements[1].position, ee.elements[1].color = 0.805, (0.008, 0.008, 0.008, 1.0)
    ee.elements.new(0.902).color = (0.006, 0.006, 0.006, 1.0)
    ee.elements.new(0.914).color = (0.0, 0.0, 0.0, 1.0)
    set_bsdf(bsdf, (("Specular IOR Level", 0.16), ("Coat Weight", 0.16), ("Coat Roughness", 0.026), ("Coat IOR", 1.38), ("Subsurface Weight", 0.0), ("Emission Color", (0.022, 0.009, 0.003, 1.0))))
    for a, b in (
        (tc.outputs["Object"], v_sub.inputs[0]), (v_sub.outputs["Vector"], v_nrm.inputs[0]),
        (v_nrm.outputs["Vector"], v_dot.inputs[0]), (v_sub.outputs["Vector"], ns_f.inputs["Vector"]),
        (ns_f.outputs["Fac"], mr_f.inputs["Value"]), (v_dot.outputs["Value"], r_col.inputs["Fac"]),
        (v_dot.outputs["Value"], r_rgh.inputs["Fac"]), (v_dot.outputs["Value"], r_em.inputs["Fac"]),
        (r_col.outputs["Color"], c_mul.inputs[6]), (mr_f.outputs["Result"], c_mul.inputs[7]),
        (c_mul.outputs[2], bsdf.inputs["Base Color"]), (r_rgh.outputs["Color"], bsdf.inputs["Roughness"]),
        (r_em.outputs["Color"], bsdf.inputs["Emission Strength"]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]),
        (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    for si in range(len(eye_obj.data.materials)):
        eye_obj.data.materials[si] = mat
    return {"center": tuple(ctr_s), "iris_center": tuple(ctr_i), "gaze_local": tuple(gaze), "pupil_cos": 0.916, "iris_cos": 0.772}


def _grade_matte_agx_skin(nt: Any, bsdf: Any) -> None:
    """De-glossed photoreal AgX skin (Rough=0.56, Spec=0.28, Coat=0.0), micro-pore bump & subtle 5-o'clock stubble."""
    bc, skin_sock = bsdf.inputs["Base Color"], None
    if bc.is_linked:
        src = bc.links[0].from_socket
        for lk in list(bc.links):
            nt.links.remove(lk)
        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
        gam.inputs["Gamma"].default_value = 1.14
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.498, 1.06, 0.80
        nt.links.new(src, gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
        skin_sock = hsv.outputs["Color"]

    attr, tc, pore_n, stub_n, bp, mul_s, col_mx, r_mx = (
        nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeTexCoord"),
        nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"),
        nt.nodes.new("ShaderNodeBump"), nt.nodes.new("ShaderNodeMath"),
        nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"),
    )
    attr.attribute_name = "StubbleMask"
    pore_n.inputs["Scale"].default_value, pore_n.inputs["Detail"].default_value, pore_n.inputs["Roughness"].default_value = 1800.0, 8.0, 0.65
    stub_n.inputs["Scale"].default_value, stub_n.inputs["Detail"].default_value = 3200.0, 10.0
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.035, 0.0003
    mul_s.operation, mul_s.use_clamp = "MULTIPLY", True
    col_mx.data_type, col_mx.blend_type, col_mx.inputs[7].default_value = "RGBA", "MULTIPLY", (0.58, 0.56, 0.54, 1.0)
    r_mx.data_type, r_mx.inputs[2].default_value, r_mx.inputs[3].default_value = "FLOAT", 0.56, 0.68
    for a, b in (
        (tc.outputs["Object"], pore_n.inputs["Vector"]), (tc.outputs["Object"], stub_n.inputs["Vector"]),
        (attr.outputs["Fac"], mul_s.inputs[0]), (stub_n.outputs["Fac"], mul_s.inputs[1]),
        (mul_s.outputs["Value"], col_mx.inputs[0]), (col_mx.outputs[2], bc),
        (attr.outputs["Fac"], r_mx.inputs[0]), (r_mx.outputs[0], bsdf.inputs["Roughness"]),
        (pore_n.outputs["Fac"], bp.inputs["Height"]),
    ):
        nt.links.new(a, b)
    if skin_sock is not None:
        nt.links.new(skin_sock, col_mx.inputs[6])
    else:
        col_mx.inputs[6].default_value = (0.20, 0.11, 0.068, 1.0)
    for lk in list(bsdf.inputs["Normal"].links):
        nt.links.remove(lk)
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf(bsdf, (("Specular IOR Level", 0.28), ("Coat Weight", 0.0), ("Subsurface Weight", 0.22), ("Subsurface Scale", 0.007), ("Subsurface Radius", (1.0, 0.35, 0.20))))
    if hasattr(bsdf, "subsurface_method"):
        try:
            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception:
            pass


def grade_character_materials(meshes: list[Any], body_obj: Any) -> dict[str, Any]:
    """Build matte AgX skin (1 material ONLY on Human!), photoreal eyes, saddle-brown leather belt & moiré-free charcoal cap."""
    m_belt = leather_mat("Mat_Target_LeatherBelt", (0.055, 0.022, 0.008, 1.0), (0.095, 0.038, 0.014, 1.0), rough=0.76, spec=0.09, spec_tint=(0.45, 0.25, 0.14, 1.0))
    m_cap = woven_mat("Mat_Target_TacticalCapTwill", (0.011, 0.011, 0.012, 1.0), (0.018, 0.018, 0.019, 1.0), rough=0.94, spec=0.05, sheen_tint=(0.012, 0.012, 0.013, 1.0), weave_scale=340.0, sheen_weight=0.02, bump_str=0.08, bump_dist=0.0003, use_wave=False)
    m_visor = woven_mat("Mat_Target_TacticalCapVisor", (0.009, 0.009, 0.010, 1.0), (0.015, 0.015, 0.016, 1.0), rough=0.94, spec=0.05, sheen_tint=(0.010, 0.010, 0.011, 1.0), weave_scale=340.0, sheen_weight=0.02, bump_str=0.08, bump_dist=0.0003, use_wave=False)
    m_lining = woven_mat("Mat_Target_CapLining", (0.068, 0.063, 0.057, 1.0), (0.080, 0.075, 0.068, 1.0), rough=0.92, spec=0.04, sheen_tint=(0.035, 0.033, 0.030, 1.0), weave_scale=280.0, sheen_weight=0.03, bump_str=0.08, bump_dist=0.0003, use_wave=False)
    eye_info: dict[str, Any] = {}
    eye_idx = 0
    for obj in meshes:
        low = obj.name.lower()
        if "default simple" in low:
            eye_idx += 1
            tag = "L" if eye_idx == 1 else "R"
            eye_info[tag] = _rebuild_photoreal_eye(obj, tag)
            continue
        if "eyelash" in low:
            obj.visible_shadow = False
        if obj is body_obj:
            for slot in obj.material_slots:
                if slot.material and slot.material.node_tree:
                    bsdf = next((n for n in slot.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf is not None:
                        _grade_matte_agx_skin(slot.material.node_tree, bsdf)
    return {"belt": m_belt, "cap_twill": m_cap, "cap_visor": m_visor, "cap_lining": m_lining, "eye_info": eye_info}


def build_sculpted_eyebrows(arm: Any, col: Any, meshes: list[Any]) -> list[Any]:
    """Build 2 thicker, darker 3D espresso eyebrows flush on brow ridge, parented to DEF-spine.006."""
    pb = arm.pose.bones.get("DEF-spine.006")
    if pb is None:
        return []
    for o in meshes:
        if "eyebrow" in o.name.lower():
            o.hide_render = o.hide_viewport = True
    human = next((o for o in meshes if o.name.lower() == "human"), None)
    deps, bone_inv, brow_pts = bpy.context.evaluated_depsgraph_get(), (arm.matrix_world @ pb.matrix).inverted(), []
    if human is not None and human.type == "MESH":
        eo = human.evaluated_get(deps)
        me, mw = eo.to_mesh(), eo.matrix_world
        brow_pts = [bp for v in me.vertices for bp in (bone_inv @ (mw @ v.co),) if 0.036 <= bp.y <= 0.074 and bp.z >= 0.055 and abs(bp.x) <= 0.072]
        eo.to_mesh_clear()
    mat_eb = woven_mat("Mat_Target_Eyebrows_3D", (0.012, 0.008, 0.006, 1.0), (0.007, 0.0045, 0.0032, 1.0), rough=0.76, spec=0.08, sheen_tint=(0.012, 0.008, 0.006, 1.0), weave_scale=420.0)
    tail_off, created = Vector((0.0, pb.bone.length, 0.0)), []
    for sgn, tag in ((1.0, "L"), (-1.0, "R")):
        bm, rings = bmesh.new(), []
        for i in range(11):
            u = i / 10.0
            x, y = sgn * C.lerp(0.0130, 0.0525, u), 0.0492 + 0.0054 * math.sin(math.pi * (u ** 0.76)) - 0.0024 * (u ** 2.0)
            near = [p for p in brow_pts if abs(p.x - x) <= 0.008 and abs(p.y - y) <= 0.008]
            z = (sum(sorted((p.z for p in near), reverse=True)[:3]) / max(1, min(3, len(near)))) + 0.0015 if near else 0.112
            p_c = Vector((x, y, z)) - tail_off
            tp = (max(0.0, math.sin(math.pi * (0.08 + 0.88 * u))) ** 0.66) * (1.0 - 0.32 * (u ** 1.8))
            hr, dr, yaw = max(0.0010, 0.0058 * tp), max(0.0008, 0.0028 * tp), sgn * (0.14 + 0.56 * (u ** 1.25))
            fwd = Vector((math.sin(yaw), 0.0, math.cos(yaw))).normalized()
            rings.append([bm.verts.new(p_c + fwd * (dr * math.cos(2.0 * math.pi * k / 10)) + Vector((0.0, hr * math.sin(2.0 * math.pi * k / 10), 0.0))) for k in range(10)])
        for i in range(10):
            for k in range(10):
                bm.faces.new((rings[i][k], rings[i][(k + 1) % 10], rings[i + 1][(k + 1) % 10], rings[i + 1][k])).smooth = True
        eb = finish_mesh(f"Target_Eyebrow_{tag}", bm, mat_eb, col, shadow=False)
        eb.parent, eb.parent_type, eb.parent_bone, eb.matrix_parent_inverse = arm, "BONE", "DEF-spine.006", Matrix.Identity(4)
        for f, dy in ((859, 0.0), (886, 0.0), (891, 0.0075), (895, 0.0095), (904, 0.0082), (960, 0.0055)):
            eb.location = (0.0, dy, 0.0)
            eb.keyframe_insert("location", frame=f)
        SA.set_fcurve_interp(eb, interp="LINEAR", data_paths=("location",))
        created.append(eb)
    return created
