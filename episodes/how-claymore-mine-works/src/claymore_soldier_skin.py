"""claymore_soldier_skin.py — AgX Warm Skin Grading (`RANDOM_WALK_SKIN` + Pores), Photoreal Eyes & Helmet (<= 160 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_rig_ik as RIK

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    def _rad(nt: Any) -> tuple[Any, Any]:
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
        if dual:
            ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
        dx, dy, dz = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
        for n, v, s in ((dx, abs(cx) if dual else cx, xs), (dy, cy, sep.outputs["Y"]), (dz, cz, sep.outputs["Z"])):
            n.operation, n.inputs[1].default_value = "SUBTRACT", v; nt.links.new(s, n.inputs[0])
        mx, mz, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
        for n, op in ((mx, "MULTIPLY"), (mz, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")):
            n.operation = op
        dv.inputs[1].default_value = max(1e-4, r_ir)
        for a, b in ((dx.outputs[0], mx.inputs[0]), (dx.outputs[0], mx.inputs[1]), (dz.outputs[0], mz.inputs[0]), (dz.outputs[0], mz.inputs[1]), (mx.outputs[0], add.inputs[0]), (mz.outputs[0], add.inputs[1]), (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0])):
            nt.links.new(a, b)
        return dv.outputs[0], dy.outputs[0]

    m_ir = bpy.data.materials.new(f"Mat_SoldierEyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx, ramp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    dn, _ = _rad(nt); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.34, (0.001, 0.001, 0.001, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.41, (0.090, 0.046, 0.016, 1.0)
    cr.elements.new(0.84).color = (0.012, 0.006, 0.002, 1.0)
    _set_bsdf(bsdf, (("Roughness", 0.22), ("Specular IOR Level", 0.38), ("Coat Weight", 0.0), ("Emission Color", (0.055, 0.028, 0.010, 1.0)), ("Emission Strength", 0.018)))
    for a, b in ((dn, ramp.inputs["Fac"]), (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    m_sc = bpy.data.materials.new(f"Mat_SoldierEyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2 = _rad(nt2)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 1.04, 1.15, 1.0, 0.0
    lty, mulc, mulf = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.008
    mulc.operation, mulc.use_clamp, mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, "MULTIPLY", True, 0.16
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.20, 0.015
    _set_bsdf(bsdf2, (("Base Color", (0.94, 0.91, 0.88, 1.0)), ("Roughness", 0.16), ("Coat Weight", 0.45), ("Coat Roughness", 0.03), ("Emission Color", (0.94, 0.91, 0.88, 1.0)), ("Emission Strength", 0.022)))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def _ss(e0: float, e1: float, x: float) -> float:
    t = 0.0 if x <= e0 else (1.0 if x >= e1 else (x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)

def _build_face_masks(body_obj: Any) -> None:
    """Compute deformation-locked `stubble_mask` (jaw/chin/mustache) & `lip_mask` in `DEF-spine.006` rest space."""
    arm = body_obj.find_armature() or (body_obj.parent if body_obj.parent and body_obj.parent.type == "ARMATURE" else None)
    head_b = arm.data.bones.get("DEF-spine.006") if arm is not None else None
    if head_b is None: return
    inv, y_off, me = head_b.matrix_local.inverted(), head_b.length - 0.145, body_obj.data
    def _by(names: tuple[str, ...], fb: float, lo: float, hi: float) -> float:
        for nm in names:
            b = arm.data.bones.get(nm)
            if b is not None and lo <= ((inv @ b.head_local).y - y_off) <= hi: return (inv @ b.head_local).y - y_off
        return fb
    y_nose, y_lt = _by(("DEF-nose.004", "nose.004", "DEF-nose.003"), -0.026, -0.042, -0.010), _by(("lip.T", "DEF-lip.T.L", "lip.T.L"), -0.044, -0.058, -0.030)
    y_lb, y_ch = _by(("lip.B", "DEF-lip.B.L", "lip.B.L"), -0.056, -0.070, -0.040), _by(("chin", "DEF-chin", "chin.001"), -0.090, -0.104, -0.072)
    y_lm, ry_l, st_vals, lp_vals = 0.5 * (y_lt + y_lb), max(0.0085, 0.5 * abs(y_lt - y_lb) + 0.0045), [], []
    for v in me.vertices:
        q = inv @ v.co; hx, hy, hz = q.x, q.y - y_off, q.z; ax = abs(hx)
        lp = (1.0 - _ss(0.66, 1.12, math.hypot(ax / 0.027, (hy - y_lm) / ry_l))) * _ss(0.072, 0.086, hz)
        y_top = (y_lb - 0.002) + ((y_nose + 0.015) - (y_lb - 0.002)) * _ss(0.020, 0.062, ax)
        beard = (1.0 - _ss(y_top - 0.006, y_top + 0.012, hy)) * _ss(y_ch - 0.036, y_ch - 0.010, hy) * _ss(0.006, 0.032, hz) * (1.0 - _ss(0.066, 0.086, ax))
        stache = _ss(y_lt + 0.001, y_lt + 0.007, hy) * (1.0 - _ss(y_nose - 0.003, y_nose + 0.006, hy)) * (1.0 - _ss(0.024, 0.042, ax)) * _ss(0.068, 0.084, hz)
        lp_vals.append(lp); st_vals.append(max(0.0, min(1.0, max(beard, stache) * (1.0 - 0.92 * lp))))
    for aname, vals in (("stubble_mask", st_vals), ("lip_mask", lp_vals)):
        (me.attributes.get(aname) or me.attributes.new(name=aname, type="FLOAT", domain="POINT")).data.foreach_set("value", vals)

def grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
    """AgX matte micro-pore skin (`Scale 185-260, Dist 0.00082m`, `Rough 0.48-0.55`), 5-o'clock stubble & natural lips."""
    kept: list[Any] = []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("suit", "afro", "hair", "dread", "wig", "shoes04")):
            md = obj.data if obj.type == "MESH" else None; bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0: bpy.data.meshes.remove(md)
        else: kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        for mod in list(body_obj.modifiers):
            if mod.type == "MASK" and ("suit" in mod.name.lower() or "shoes" in mod.name.lower()): body_obj.modifiers.remove(mod)
        while len(body_obj.data.materials) > 1: body_obj.data.materials.pop()
        for p in body_obj.data.polygons: p.material_index = 0
        body_obj.data.update(); _build_face_masks(body_obj)
        if body_obj.material_slots and body_obj.material_slots[0].material:
            mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
            nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                tc_p, a_st, a_lp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeAttribute")
                a_st.attribute_name, a_lp.attribute_name = "stubble_mask", "lip_mask"
                n_st, v_st, mr_v, mx_f, mr_f = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange"))
                n_st.inputs["Scale"].default_value, n_st.inputs["Detail"].default_value, n_st.inputs["Roughness"].default_value = 295.0, 9.0, 0.84
                v_st.feature, v_st.inputs["Scale"].default_value = "F1", 460.0; mx_f.data_type, mx_f.inputs[0].default_value = "FLOAT", 0.45
                for mr, a0, a1, b0, b1 in ((mr_v, 0.0, 0.55, 1.0, 0.15), (mr_f, 0.18, 0.82, 0.36, 1.0)):
                    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, a0, a1, b0, b1
                for a, b in ((tc_p.outputs["Object"], n_st.inputs["Vector"]), (tc_p.outputs["Object"], v_st.inputs["Vector"]), (v_st.outputs["Distance"], mr_v.inputs["Value"]), (n_st.outputs["Fac"], mx_f.inputs[2]), (mr_v.outputs["Result"], mx_f.inputs[3]), (mx_f.outputs[0], mr_f.inputs["Value"])): nt.links.new(a, b)
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv, mx_c, nm_s, mx_m = (nt.nodes.new(t) for t in ("ShaderNodeGamma", "ShaderNodeHueSaturation", "ShaderNodeMix", "ShaderNodeTexNoise", "ShaderNodeMix"))
                    gam.inputs["Gamma"].default_value = 1.16; hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.04, 0.80
                    mx_c.data_type, mx_c.inputs[0].default_value, mx_c.inputs[7].default_value = "RGBA", 0.08, (0.31, 0.19, 0.13, 1.0)
                    nm_s.inputs["Scale"].default_value, nm_s.inputs["Detail"].default_value, nm_s.inputs["Roughness"].default_value = 38.0, 7.0, 0.72
                    mx_m.data_type, mx_m.blend_type, mx_m.inputs[0].default_value = "RGBA", "MULTIPLY", 0.24
                    mul_lp, mx_lp, mul_s1, mul_s2, mx_st = (nt.nodes.new(t) for t in ("ShaderNodeMath", "ShaderNodeMix", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMix"))
                    mul_lp.operation, mul_lp.use_clamp, mul_lp.inputs[1].default_value = "MULTIPLY", True, 0.62; mx_lp.data_type, mx_lp.inputs[7].default_value = "RGBA", (0.18, 0.078, 0.062, 1.0)
                    mul_s1.operation, mul_s1.use_clamp = "MULTIPLY", True; mul_s2.operation, mul_s2.use_clamp, mul_s2.inputs[1].default_value = "MULTIPLY", True, 0.64; mx_st.data_type, mx_st.inputs[7].default_value = "RGBA", (0.016, 0.013, 0.011, 1.0)
                    for a, b in ((src, gam.inputs["Color"]), (gam.outputs["Color"], hsv.inputs["Color"]), (hsv.outputs["Color"], mx_c.inputs[6]), (tc_p.outputs["Object"], nm_s.inputs["Vector"]), (mx_c.outputs[2], mx_m.inputs[6]), (nm_s.outputs["Fac"], mx_m.inputs[7]), (a_lp.outputs["Fac"], mul_lp.inputs[0]), (mul_lp.outputs["Value"], mx_lp.inputs[0]), (mx_m.outputs[2], mx_lp.inputs[6]), (a_st.outputs["Fac"], mul_s1.inputs[0]), (mr_f.outputs["Result"], mul_s1.inputs[1]), (mul_s1.outputs["Value"], mul_s2.inputs[0]), (mul_s2.outputs["Value"], mx_st.inputs[0]), (mx_lp.outputs[2], mx_st.inputs[6]), (mx_st.outputs[2], bc)): nt.links.new(a, b)
                np1, np2, n_oil, mx_p, bp_p, bp_s, w_lp, bp_l = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeBump", "ShaderNodeTexWave", "ShaderNodeBump"))
                for nd, sc, dt, rg in ((np1, 185.0, 10.0, 0.78), (np2, 260.0, 9.0, 0.80), (n_oil, 34.0, 5.0, 0.60)): nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg
                mx_p.data_type, mx_p.inputs[0].default_value = "FLOAT", 0.50; bp_p.inputs["Strength"].default_value, bp_p.inputs["Distance"].default_value = 0.72, 0.00082
                bp_s.inputs["Distance"].default_value, bp_l.inputs["Distance"].default_value = 0.00085, 0.00045; w_lp.wave_type, w_lp.bands_direction, w_lp.inputs["Scale"].default_value = "BANDS", "X", 320.0
                ms_b, ml_b, rmr, mr_l = (nt.nodes.new(t) for t in ("ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix"))
                ms_b.operation, ms_b.use_clamp, ms_b.inputs[1].default_value = "MULTIPLY", True, 0.85; ml_b.operation, ml_b.use_clamp, ml_b.inputs[1].default_value = "MULTIPLY", True, 0.45
                rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = True, 0.22, 0.78, 0.48, 0.55; mr_l.data_type, mr_l.inputs[3].default_value = "FLOAT", 0.36
                if bsdf.inputs["Normal"].is_linked: nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bp_p.inputs["Normal"])
                for a, b in ((tc_p.outputs["Object"], np1.inputs["Vector"]), (tc_p.outputs["Object"], np2.inputs["Vector"]), (tc_p.outputs["Object"], n_oil.inputs["Vector"]), (tc_p.outputs["Object"], w_lp.inputs["Vector"]), (np1.outputs["Fac"], mx_p.inputs[2]), (np2.outputs["Fac"], mx_p.inputs[3]), (mx_p.outputs[0], bp_p.inputs["Height"]), (a_st.outputs["Fac"], ms_b.inputs[0]), (ms_b.outputs["Value"], bp_s.inputs["Strength"]), (mx_f.outputs[0], bp_s.inputs["Height"]), (bp_p.outputs["Normal"], bp_s.inputs["Normal"]), (a_lp.outputs["Fac"], ml_b.inputs[0]), (ml_b.outputs["Value"], bp_l.inputs["Strength"]), (w_lp.outputs["Fac"], bp_l.inputs["Height"]), (bp_s.outputs["Normal"], bp_l.inputs["Normal"]), (bp_l.outputs["Normal"], bsdf.inputs["Normal"]), (n_oil.outputs["Fac"], rmr.inputs["Value"]), (a_lp.outputs["Fac"], mr_l.inputs[0]), (rmr.outputs["Result"], mr_l.inputs[2]), (mr_l.outputs[0], bsdf.inputs["Roughness"])): nt.links.new(a, b)
                if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                _set_bsdf(bsdf, (("Specular IOR Level", 0.24), ("Coat Weight", 0.0), ("Subsurface Weight", 0.16), ("Subsurface Scale", 0.0018), ("Subsurface Radius", (1.0, 0.35, 0.20))))
        RIK.apply_underclothes_shrink(body_obj, strength=-0.011)
    for obj in kept:
        low = obj.name.lower()
        if "eyebrow" in low or "brow" in low:
            obj.visible_shadow = False
            for sl in obj.material_slots:
                if sl.material and sl.material.use_nodes:
                    b_n = next((n for n in sl.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if b_n is not None and not b_n.inputs["Base Color"].is_linked:
                        b_n.inputs["Base Color"].default_value = (0.012, 0.008, 0.005, 1.0)
        elif "eyelash" in low: obj.visible_shadow = False
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005)
            cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = _build_eye_mats(obj.name, cx, cy, cz, max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
    return kept


def _add_strap_ribbon(bm: Any, pts: tuple[Vector, ...], sx: float, w: float = 0.0075, t: float = 0.0018, mat_i: int = 0) -> None:
    rings = []
    for i, p in enumerate(pts):
        tan = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        nrm = Vector((sx * 0.72, -0.45, 0.52)).normalized() if abs(p.x) > 0.025 else Vector((0.0, -0.88, 0.48)).normalized()
        bn = tan.cross(nrm).normalized(); nrm = bn.cross(tan).normalized()
        rings.append([bm.verts.new(p + bn * a + nrm * b) for a, b in ((-w, -t), (w, -t), (w, t), (-w, t))])
    for i in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])).material_index = mat_i


def _build_helmet_chinstrap(arm: Any, col: Any, strap_mat: Any, hw_mat: Any = None) -> Any:
    """Continuous MICH Y-suspension chinstrap with matte buckles routing snugly under chin."""
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        _add_strap_ribbon(bm, (Vector((sx * 0.092, 0.056, 0.016)), Vector((sx * 0.085, 0.018, 0.024)), Vector((sx * 0.076, -0.024, 0.032))), sx, w=0.0068, t=0.0016, mat_i=0)
        _add_strap_ribbon(bm, (Vector((sx * 0.092, 0.044, -0.022)), Vector((sx * 0.086, 0.008, 0.002)), Vector((sx * 0.076, -0.024, 0.032))), sx, w=0.0068, t=0.0016, mat_i=0)
        _add_strap_ribbon(bm, (
            Vector((sx * 0.076, -0.024, 0.032)), Vector((sx * 0.068, -0.056, 0.050)),
            Vector((sx * 0.052, -0.080, 0.066)), Vector((sx * 0.028, -0.092, 0.079)),
            Vector((0.0, -0.095, 0.084)),
        ), sx, w=0.0078, t=0.0018, mat_i=0)
        # Matte polymer Y-junction & jaw adjustment buckles
        for bx, by, bz, sz_b in ((sx * 0.077, -0.024, 0.033, (0.007, 0.015, 0.016)), (sx * 0.054, -0.078, 0.066, (0.006, 0.012, 0.013))):
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((bx, by, bz)) @ Matrix.Diagonal((*sz_b, 1.0)))
            for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Soldier_HelmetChinstrap_Mesh")
    me.materials.append(strap_mat); me.materials.append(hw_mat or strap_mat)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Soldier_HelmetChinstrap", me)
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
    obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
    obj.location = (0.0, -0.145, 0.0); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def build_soldier_eyebrows(arm: Any, col: Any) -> Any:
    """Sculpted matte dark-brown 3D brow arches parented to `DEF-spine.006` right above goggle brow line (`0078`)."""
    mat = bpy.data.materials.new("Mat_Soldier_Eyebrows3D"); mat.use_nodes = True; nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf, (("Base Color", (0.011, 0.008, 0.006, 1.0)), ("Roughness", 0.86), ("Specular IOR Level", 0.08)))
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        pts = [Vector((sx * (0.014 + 0.036 * u), 0.056 + 0.0065 * math.sin(math.pi * u) - 0.003 * u, 0.095 - 0.014 * (u ** 1.6))) for u in (k / 7.0 for k in range(8))]
        rings = []
        for i, p in enumerate(pts):
            u = i / 7.0; hw, ht = 0.0046 * (0.55 + 0.45 * math.sin(math.pi * u)), 0.0024 * (0.45 + 0.55 * math.sin(math.pi * u))
            rings.append([bm.verts.new(p + Vector((0.0, dy, dz))) for dy, dz in ((-hw, -ht), (hw, -ht), (hw, ht), (-hw, ht))])
        for i in range(len(rings) - 1):
            for k in range(4): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % 4], rings[i][(k + 1) % 4]))
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Soldier_Eyebrows3D_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Soldier_Eyebrows3D", me)
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
    obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
    obj.location = (0.0, -0.145, 0.0); obj.visible_shadow = False; col.objects.link(obj)
    return obj


def mask_and_shrink_under_bdu(body_obj: Any, arm: Any, col: Any, shirt_mat: Any) -> Any:
    """Watertight Rigify torso/shoulder shrink + MASK below neck base + fitted OD crew-neck undershirt (ZERO bare skin!)."""
    if body_obj is None or body_obj.type != "MESH" or arm is None:
        return None
    neck_b = arm.data.bones.get("DEF-spine.004") or arm.data.bones.get("DEF-spine.005")
    neck_z = float(neck_b.head_local.z) if neck_b is not None else 1.43
    me_src = body_obj.data
    vg_map = {vg.index: vg.name for vg in body_obj.vertex_groups}
    inc_t = ("spine", "shoulder", "upper_arm", "forearm", "pelvis", "thigh", "shin", "breast", "clavicle")
    exc_t = ("spine.004", "spine.005", "spine.006", "neck", "head", "jaw", "eye", "hand", "wrist", "finger", "thumb", "foot", "toe")
    sel_g = {i for i, nm in vg_map.items() if any(t in nm.lower() for t in inc_t) and not any(e in nm.lower() for e in exc_t)}
    shrink_vs, mask_vs, shirt_vs = [], [], set()
    for v in me_src.vertices:
        w = sum(g.weight for g in v.groups if g.group in sel_g)
        if w > 0.12 and v.co.z < neck_z + 0.015:
            shrink_vs.append((v.index, min(1.0, w)))
        if (w > 0.15 and v.co.z < neck_z - 0.012) or v.co.z < neck_z - 0.045:
            mask_vs.append(v.index)
        if (neck_z - 0.24) <= v.co.z <= (neck_z + 0.018) and math.hypot(v.co.x, v.co.y) < 0.24:
            shirt_vs.add(v.index)
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    if shrink_vs:
        vg_s = body_obj.vertex_groups.get("UnderBDU_Shrink") or body_obj.vertex_groups.new(name="UnderBDU_Shrink")
        for vi, wt in shrink_vs: vg_s.add([vi], wt, "REPLACE")
        ms = body_obj.modifiers.get("UnderBDU_Shrink") or body_obj.modifiers.new("UnderBDU_Shrink", "DISPLACE")
        ms.vertex_group, ms.strength, ms.mid_level = vg_s.name, -0.011, 0.0
        ci = next((i for i, m in enumerate(body_obj.modifiers) if m == ms), None)
        if arm_idx is not None and ci is not None and ci > arm_idx: body_obj.modifiers.move(ci, arm_idx)
    if mask_vs:
        vg_m = body_obj.vertex_groups.get("UnderBDU_Mask") or body_obj.vertex_groups.new(name="UnderBDU_Mask")
        vg_m.add(mask_vs, 1.0, "REPLACE")
        mm = body_obj.modifiers.get("UnderBDU_Mask") or body_obj.modifiers.new("UnderBDU_Mask", "MASK")
        mm.vertex_group, mm.invert_vertex_group = vg_m.name, True
        arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
        ci = next((i for i, m in enumerate(body_obj.modifiers) if m == mm), None)
        if arm_idx is not None and ci is not None and ci > arm_idx: body_obj.modifiers.move(ci, arm_idx)
    # Build fitted military OD crew-neck undershirt covering chest/collar opening cleanly
    o2n, nvs, nfs = {}, [], []
    for p in me_src.polygons:
        if not all(vi in shirt_vs for vi in p.vertices): continue
        fi = []
        for vi in p.vertices:
            if vi not in o2n:
                v = me_src.vertices[vi]; o2n[vi] = len(nvs); nvs.append(tuple(v.co + v.normal * 0.0022))
            fi.append(o2n[vi])
        nfs.append(fi)
    if not nfs: return None
    me = bpy.data.meshes.new("Soldier_OD_Undershirt_Mesh"); me.materials.append(shirt_mat)
    me.from_pydata(nvs, [], nfs); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    u_obj = bpy.data.objects.new("Soldier_OD_Undershirt", me)
    u_obj.parent, u_obj.matrix_parent_inverse, u_obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(u_obj); dst_vgs: dict[str, Any] = {}
    for ovi, nvi in o2n.items():
        for ge in me_src.vertices[ovi].groups:
            gn = vg_map.get(ge.group)
            if gn and not gn.startswith(("UnderClothes", "UnderGloves", "UnderBDU", "Delete")) and ge.weight > 0.004:
                dvg = dst_vgs.get(gn) or u_obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([nvi], min(1.0, ge.weight), "REPLACE")
    u_obj.modifiers.new("Armature", "ARMATURE").object = arm
    return u_obj


def equip_tactical_helmet(arm: Any, col: Any, kevlar_mat: Any, hw_mat: Any, strap_mat: Any = None) -> list[Any]:
    """Import `helmet_real.glb`, align NVG mount onto forehead, apply 2K Kevlar PBR & add under-chin Y-chinstrap."""
    hp = ASSETS_DIR / "helmet_real.glb"
    if not hp.is_file(): return []
    before, h_objs = set(bpy.data.objects.keys()), []
    bpy.ops.import_scene.gltf(filepath=str(hp))
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        if obj.type != "MESH": continue
        is_hw, mw = "hardware" in obj.name.lower(), obj.matrix_world.copy()
        bm = bmesh.new(); bm.from_mesh(obj.data)
        for v in bm.verts: v.co = mw @ v.co
        bm.verts.ensure_lookup_table(); visited: set[int] = set(); kill: list[Any] = []
        for v in bm.verts:
            if v.index in visited: continue
            st, comp = [v], []; visited.add(v.index)
            while st:
                cur = st.pop(); comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited: visited.add(nb.index); st.append(nb)
            if not ((len(comp) >= 120 or (len(comp) >= 18 and min(p.co.z for p in comp) >= -0.004)) if is_hw else len(comp) >= 500): kill.extend(comp)
        if kill: bmesh.ops.delete(bm, geom=kill, context="VERTS")
        for v in bm.verts: v.co = Vector((-v.co.y, v.co.z, -v.co.x))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(obj.data); bm.free(); obj.data.update()
        mat = hw_mat if is_hw else kevlar_mat
        if obj.data.materials: [obj.data.materials.__setitem__(i, mat) for i in range(len(obj.data.materials))]
        else: obj.data.materials.append(mat)
        obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
        obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
        obj.location, obj.rotation_euler, obj.scale = (0.0, -0.068, -0.008), Euler((math.radians(7.0), 0.0, 0.0), "XYZ"), (0.95, 0.95, 0.95)
        h_objs.append(obj)
    h_objs.append(_build_helmet_chinstrap(arm, col, strap_mat or hw_mat, hw_mat))
    return h_objs
