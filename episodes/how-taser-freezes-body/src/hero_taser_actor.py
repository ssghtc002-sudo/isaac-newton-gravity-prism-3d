"""hero_taser_actor.py — V2.1 Rigged Test Actor, Clean Face/Feet Shrink, Contorted Grimace & Grounded Fall."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import studio_animation as SA
import studio_rig_ik as RIK
import studio_vfx as VFX
import taser_contract as C

ACTOR_BLENDKIT_ID = "a748124d-1a85-41f8-859f-77b2f457ac05"
_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v


def _purge_widgets_and_fk_legs(arm: Any) -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up: bpy.data.objects.remove(obj, do_unlink=True); removed += 1
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in ("thigh", "shin", "foot", "toe")):
                try: ad.drivers.remove(drv)
                except Exception: pass
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in ("thigh", "shin", "foot", "leg", "toe")):
            if "IK_FK" in pb.keys(): pb["IK_FK"] = 1.0
            if "IK_Stretch" in pb.keys(): pb["IK_Stretch"] = 0.0
            for con in pb.constraints:
                sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
                if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn): con.influence, con.mute = 0.0, True
                elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn): con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, tuck_crown: bool = False, shadow: bool = True,
) -> Any:
    obj_file, scales, mappings, in_v = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"): continue
        toks = s.split()
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4: scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): break
        elif len(toks) == 1: mappings.append((int(toks[0]),))
        elif len(toks) >= 9: mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), float(toks[3]), float(toks[4]), float(toks[5]), float(toks[6]), float(toks[7]), float(toks[8])))

    raw_verts, uvs, faces = [], [], []
    for raw in (mhclo_path.parent / obj_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s.startswith("v "): p = s.split(); raw_verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif s.startswith("vt "): p = s.split(); uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            face = [(int(t[0]) - 1, int(t[1]) - 1 if (len(t) > 1 and t[1]) else -1) for t in (tok.split("/") for tok in s.split()[1:])]
            if len(face) >= 3: faces.append(face)

    base_vs, n_base = body_obj.data.vertices, len(body_obj.data.vertices)
    def _sc(key: str, ax: int) -> float:
        if key in scales:
            va, vb, ref = scales[key]
            if va < n_base and vb < n_base and abs(ref) > 1e-6: return abs(base_vs[vb].co[ax] - base_vs[va].co[ax]) / abs(ref)
        return 0.104

    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted: list[Vector] = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: p = base_vs[m[0]].co.copy()
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base: p = base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy))
        else: p = Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy))
        if tuck_crown and p.z > 1.718:
            u = min(1.0, (p.z - 1.718) / 0.12); ctr = Vector((0.0, -0.028, 1.710)); rel = p - ctr
            p = ctr + Vector((rel.x * (1.0 - 0.12 * u), rel.y * (1.0 - 0.10 * u), rel.z * (1.0 - 0.14 * u)))
        fitted.append(p)

    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_l, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_l.data) and 0 <= ti < len(uvs): uv_l.data[li].uv = uvs[ti]
                li += 1
    for poly in me.polygons: poly.use_smooth = True
    me.update()
    if normal_inflate_m != 0.0:
        for v in me.vertices: v.co = v.co + v.normal * normal_inflate_m
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum = sum(w for _, w in refs) or 1.0; acc: dict[str, float] = {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004: dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _build_short_hair_mat() -> Any:
    mat = bpy.data.materials.new("Mat_Actor_ShortHair"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_p = _MHCLO_DIR / "hair_short04" / "short04_diffuse.png"
    if tex_p.is_file():
        tex, hsv = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeHueSaturation")
        tex.image = bpy.data.images.load(str(tex_p), check_existing=True); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.78, 0.11
        nt.links.new(tex.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else: bsdf.inputs["Base Color"].default_value = (0.015, 0.010, 0.007, 1.0)
    tc, mp, ns, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = (12.0, 12.0, 1.6); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 8.0, 0.68
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.36, 0.0008
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])): nt.links.new(a, b)
    _set_bsdf(bsdf, (("Roughness", 0.90), ("Specular IOR Level", 0.04), ("Specular Tint", (0.02, 0.015, 0.012, 1.0)), ("Sheen Weight", 0.02), ("Sheen Tint", (0.012, 0.009, 0.007, 1.0)), ("Coat Weight", 0.0)))
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat


def _build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    def _rad(nt: Any) -> tuple[Any, Any]:
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
        if dual: ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
        dx, dy, dz = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
        for n, v, s in ((dx, abs(cx) if dual else cx, xs), (dy, cy, sep.outputs["Y"]), (dz, cz, sep.outputs["Z"])):
            n.operation, n.inputs[1].default_value = "SUBTRACT", v; nt.links.new(s, n.inputs[0])
        mx, mz, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
        for n, op in ((mx, "MULTIPLY"), (mz, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")): n.operation = op
        dv.inputs[1].default_value = max(1e-4, r_ir)
        for a, b in ((dx.outputs[0], mx.inputs[0]), (dx.outputs[0], mx.inputs[1]), (dz.outputs[0], mz.inputs[0]), (dz.outputs[0], mz.inputs[1]), (mx.outputs[0], add.inputs[0]), (mz.outputs[0], add.inputs[1]), (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0])):
            nt.links.new(a, b)
        return dv.outputs[0], dy.outputs[0]

    m_ir = bpy.data.materials.new(f"Mat_EyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx, ramp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    dn, _ = _rad(nt); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.34, (0.001, 0.001, 0.001, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.41, (0.088, 0.042, 0.014, 1.0)
    cr.elements.new(0.84).color = (0.010, 0.005, 0.002, 1.0)
    _set_bsdf(bsdf, (("Roughness", 0.22), ("Specular IOR Level", 0.38), ("Coat Weight", 0.0), ("Emission Color", (0.055, 0.026, 0.009, 1.0)), ("Emission Strength", 0.018)))
    for a, b in ((dn, ramp.inputs["Fac"]), (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    m_sc = bpy.data.materials.new(f"Mat_EyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2 = _rad(nt2)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 1.04, 1.15, 1.0, 0.0
    lty, mulc, mulf = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.008; mulc.operation, mulc.use_clamp = "MULTIPLY", True; mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, 0.16
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.20, 0.015
    _set_bsdf(bsdf2, (("Base Color", (0.93, 0.90, 0.86, 1.0)), ("Roughness", 0.16), ("Coat Weight", 0.45), ("Coat Roughness", 0.03), ("Emission Color", (0.93, 0.90, 0.86, 1.0)), ("Emission Strength", 0.022)))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def _grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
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
        body_obj.data.update()
        if body_obj.material_slots and body_obj.material_slots[0].material:
            mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
            nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.10, 0.503, 0.96, 0.80
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                tc, pore, bp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
                pore.inputs["Scale"].default_value, pore.inputs["Detail"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 1750.0, 8.0, 0.044, 0.00035
                nt.links.new(tc.outputs["Object"], pore.inputs["Vector"]); nt.links.new(pore.outputs["Fac"], bp.inputs["Height"])
                for lk in list(bsdf.inputs["Normal"].links): nt.links.remove(lk)
                nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
                for sk in ("Roughness", "Specular IOR Level", "Specular", "Coat Weight", "Clearcoat"):
                    if sk in bsdf.inputs:
                        for lk in list(bsdf.inputs[sk].links): nt.links.remove(lk)
                _set_bsdf(bsdf, (("Roughness", 0.56), ("Specular IOR Level", 0.22), ("Coat Weight", 0.0), ("Subsurface Weight", 0.24), ("Subsurface Scale", 0.005), ("Subsurface Radius", (1.0, 0.35, 0.20))))
                if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        vg = body_obj.vertex_groups.get("Mask_UnderJacket") or body_obj.vertex_groups.new(name="Mask_UnderJacket")
        vg.add([v.index for v in body_obj.data.vertices if (0.85 <= v.co.z <= 1.545 and (abs(v.co.x) < 0.38 or v.co.z > 1.24)) or v.co.z < 0.112], 1.0, "REPLACE")
        mk = body_obj.modifiers.new("Mask_UnderJacket", "MASK"); mk.vertex_group, mk.invert_vertex_group = vg.name, True
        RIK.apply_underclothes_shrink(body_obj, strength=-0.018)
        if (vg_sh := body_obj.vertex_groups.get("UnderClothes_Shrink")) is not None:
            vg_sh.remove([v.index for v in body_obj.data.vertices if v.co.z > 1.535])
        vg_ft = body_obj.vertex_groups.new(name="Shrink_Feet")
        vg_ft.add([v.index for v in body_obj.data.vertices if v.co.z < 0.168], 1.0, "REPLACE")
        m_ft = body_obj.modifiers.new("Shrink_Feet", "DISPLACE"); m_ft.vertex_group, m_ft.strength, m_ft.mid_level = vg_ft.name, -0.015, 0.0
        arm_i = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
        if arm_i is not None: body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_i)
    for obj in kept:
        low = obj.name.lower()
        if "teeth" in low and obj.type == "MESH":
            for v in obj.data.vertices: v.co.y += 0.0028
            obj.data.update()
        elif "eyelash" in low: obj.visible_shadow = False
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005); cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = _build_eye_mats(obj.name, cx, cy, cz, max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
    return kept


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else: pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _animate_actor_pose_and_fall(arm: Any, pivot_root: Any) -> None:
    """Alert -Y gaze stance -> 19Hz lock-up -> intense grimacing tetany & clenched fists on mat -> unlock."""
    RIK.force_rigify_fk_arms(arm)
    for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=12, dense_windows=((1484, 1624),)):
        ff = float(f); ox, oy, oz = C.dummy_pivot_offset(ff)
        pivot_root.location, pivot_root.rotation_euler = (ox, C.DUMMY_STAND_Y + oy, C.LAB_FLOOR_Z + oz), Euler((-math.radians(C.dummy_tip_angle_deg(ff)), 0.0, 0.0), "XYZ")
        pivot_root.keyframe_insert("location", frame=f); pivot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(pivot_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    pose_frames = sorted({1, 210, 255, 290, 315, 365, 418, 426, 450, 924, 1062, 1214, 1624, 1668, 1710, 1764, C.TOTAL_FRAMES} | set(range(476, 921, 3)) | set(range(1402, 1609, 3)))
    for f in pose_frames:
        ff = float(f); jolt = C.smoothstep(420.0, 444.0, ff) * (1.0 - C.smoothstep(1608.0, 1664.0, ff))
        anticip = C.smoothstep(255.0, 308.0, ff) * (1.0 - C.smoothstep(418.0, 426.0, ff))
        pre, tet, rel, sup = 1.0 - C.smoothstep(418.0, 440.0, ff), C.muscle_tetany_factor(ff), C.dummy_relax_factor(ff), C.smoothstep(1520.0, 1566.0, ff)
        sup_lock = sup * tet * (1.0 - rel)
        shud = (math.sin(ff * 2.02) * max(C.arc_50kv_intensity(ff), 0.45 + 0.55 * C.pulse_19hz_wave(ff)) * jolt) if (476 <= f <= 1608) else 0.0
        u_rx_l = 4.0 * pre + 9.0 * tet + 8.5 * sup_lock - 10.0 * sup * rel
        u_rx_r = 2.5 * pre + 9.0 * tet + 8.5 * sup_lock - 10.0 * sup * rel
        u_ry = 4.0 * pre + 11.5 * tet - 6.0 * sup * rel
        u_rz_l, u_rz_r = 36.0 * pre + 29.5 * (1.0 - pre) + 8.0 * tet + 5.5 * sup_lock - 8.0 * rel, 37.5 * pre + 29.5 * (1.0 - pre) + 8.0 * tet + 5.5 * sup_lock - 8.0 * rel
        f_rx_l, f_rx_r = -20.0 * pre - 48.0 * tet - 14.0 * sup_lock + 28.0 * rel, -22.5 * pre - 48.0 * tet - 14.0 * sup_lock + 28.0 * rel
        for bn, rx, ry, rz in (
            ("shoulder.L", -2.5 * pre + 5.5 * tet + 1.6 * shud - 2.5 * rel, 0.0, -3.5 * pre - 3.5 * tet + 2.5 * rel), ("shoulder.R", -2.5 * pre + 5.5 * tet - 1.6 * shud - 2.5 * rel, 0.0, 3.5 * pre + 3.5 * tet - 2.5 * rel),
            ("upper_arm_fk.L", u_rx_l + 2.4 * shud, u_ry + 1.4 * shud, -u_rz_l), ("upper_arm_fk.R", u_rx_r - 2.4 * shud, -u_ry - 1.4 * shud, u_rz_r),
            ("forearm_fk.L", f_rx_l + 2.2 * shud, -7.5 * tet, 0.0), ("forearm_fk.R", f_rx_r - 2.2 * shud, 7.5 * tet, 0.0),
            ("chest", -2.8 * jolt - 2.6 * tet + 1.2 * shud + 1.5 * rel, 0.6 * shud, 0.8 * pre), ("neck", 4.5 * anticip - 2.2 * jolt + 10.0 * sup_lock + 1.6 * shud + 1.5 * rel, -3.5 * anticip - 4.5 * sup_lock + 1.0 * shud, 0.0),
            ("head", 7.5 * anticip - 2.6 * jolt + 12.5 * sup_lock + 2.2 * shud + 2.0 * rel, -4.5 * anticip - 6.5 * sup_lock + 1.2 * shud, -2.5 * rel),
            ("thigh_fk.L", -1.2 * tet + 4.4 * sup - 2.0 * rel, -4.5 * rel, -4.5 * rel), ("thigh_fk.R", -1.2 * tet + 4.4 * sup - 2.0 * rel, 4.5 * rel, 4.5 * rel),
            ("shin_fk.L", 1.2 - 1.2 * sup + 3.5 * rel, 0.0, 0.0), ("shin_fk.R", 1.2 - 1.2 * sup + 3.0 * rel, 0.0, 0.0), ("foot_fk.L", 4.0 * sup + 4.0 * rel, 0.0, 0.0), ("foot_fk.R", 4.0 * sup + 4.0 * rel, 0.0, 0.0),
        ): _rot(arm, bn, rx, ry, rz, f)
        if jolt > 0.25:
            RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=1.15 * jolt, frame=f, rig_type="rigify")
            jaw_d = (6.6 + 1.3 * abs(shud)) if (476 <= f <= 1608) else (3.8 * jolt)
            if "jaw_master" in arm.pose.bones:
                pb_j = arm.pose.bones["jaw_master"]; pb_j.rotation_mode, pb_j.rotation_euler = "XYZ", (math.radians(jaw_d), 0.0, 0.0); pb_j.keyframe_insert("rotation_euler", frame=f)
            for b, dx, dy, dz in (("lid.T.L.002", 0.0, 0.0, -0.0018 * jolt), ("lid.T.R.002", 0.0, 0.0, -0.0018 * jolt), ("lid.B.L.002", 0.0, 0.0, 0.0024 * jolt), ("lid.B.R.002", 0.0, 0.0, 0.0024 * jolt), ("brow.B.L.001", -0.0032 * jolt, 0.0, -0.0046 * jolt), ("brow.B.R.001", 0.0032 * jolt, 0.0, -0.0046 * jolt), ("cheek.T.L.001", 0.0, 0.0, 0.0048 * jolt), ("cheek.T.R.001", 0.0, 0.0, 0.0048 * jolt), ("lip_end.L.001", 0.0062 * jolt, 0.0034 * jolt, -0.0014 * jolt), ("lip_end.R.001", -0.0062 * jolt, 0.0034 * jolt, -0.0014 * jolt), ("lip.T", 0.0, 0.0, 0.0020 * jolt), ("eye_common", -0.012 * sup_lock, 0.0, -0.018 * sup_lock)):
                RIK._set_char_loc(arm, b, dx, dy, dz, f)
        else:
            RIK.apply_calibrated_face_preset(arm, "shock_gasp", intensity=0.58 * anticip, frame=f, rig_type="rigify")
            for b, dx, dy, dz in (("eye_common", -0.012 * anticip, 0.0, -0.048 * anticip), ("brow.T.L.001", 0.0, 0.0, 0.0048 * anticip), ("brow.T.R.001", 0.0, 0.0, 0.0048 * anticip), ("lid.T.L.002", 0.0, 0.0, 0.0018 * anticip), ("lid.T.R.002", 0.0, 0.0, 0.0018 * anticip), ("lip_end.L.001", 0.0028 * anticip, 0.0012 * anticip, 0.0), ("lip_end.R.001", -0.0028 * anticip, 0.0012 * anticip, 0.0)):
                RIK._set_char_loc(arm, b, dx, dy, dz, f)
        f_curl, t_curl = 32.0 + 64.0 * tet - 30.0 * rel, 20.0 + 50.0 * tet - 18.0 * rel
        for s in ("L", "R"):
            _rot(arm, f"thumb.01_master.{s}", t_curl, 0.0, 0.0, f)
            for gi, grp in enumerate(("f_index", "f_middle", "f_ring", "f_pinky")): _rot(arm, f"{grp}.01_master.{s}", f_curl + 3.6 * gi, 0.0, 0.0, f)
    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _eval_min_z(obj: Any) -> float:
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me, mw = ev.to_mesh(), ev.matrix_world
    mz = min((mw @ v.co).z for v in me.vertices) if me.vertices else 0.0; ev.to_mesh_clear(); return mz


def build_hero_taser_actor(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Blendkit Rigify test actor, slim deep-indigo .mhclo wardrobe, zero-ghost X-ray & grounded statue fall."""
    pivot_root = local_roots.get("dummy") or bpy.data.objects.new("Dummy_Pivot_Root", None)
    if pivot_root.name not in col.objects: col.objects.link(pivot_root)
    pivot_root.location, pivot_root.rotation_mode = (0.0, C.DUMMY_STAND_Y, C.LAB_FLOOR_Z), "XYZ"
    local_roots["dummy"] = local_roots["actor"] = pivot_root
    actor_root = cc0.load_blendkit_model(ACTOR_BLENDKIT_ID, root_name="Dummy_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.location, actor_root.rotation_euler = pivot_root, (0.0, 0.0, 0.0), Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None: raise RuntimeError("Blendkit Rigify actor import produced no armature!")
    purged, body_obj = _purge_widgets_and_fk_legs(arm), next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = _grade_skin_eyes_and_shrink(meshes, body_obj)
    jacket = _load_mhclo_garment(_MHCLO_DIR / "jacket_denim" / "elvs_emt_uniform_jacket_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_DenimJacket", mats["denim_jacket"], normal_inflate_m=-0.0025)
    for v in jacket.data.vertices:
        if 1.02 <= v.co.z <= 1.54 and abs(v.co.x) < 0.28: v.co.x *= 0.92; v.co.y *= 0.93
    jacket.data.update(); jeans = _load_mhclo_garment(_MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo", body_obj, arm, col, "Dummy_MHCLO_DenimJeans", mats["denim_jeans"], normal_inflate_m=0.0012)
    for v in jeans.data.vertices:
        if v.co.z > 0.86 and v.co.y < 0.0: v.co.y += 0.014
    jeans.data.update(); boots = _load_mhclo_garment(_MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_Boots", mats["boot_leather"], normal_inflate_m=0.0018)
    hair = _load_mhclo_garment(_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Dummy_MHCLO_ShortHair", _build_short_hair_mat(), tuck_crown=False, shadow=False); garments = [jacket, jeans, boots, hair]; meshes.extend(garments)
    _animate_actor_pose_and_fall(arm, pivot_root)
    bpy.context.scene.frame_set(C.EV["dart_contact"]); bpy.context.view_layer.update()
    ej = jacket.evaluated_get(bpy.context.evaluated_depsgraph_get()); mj, mwj = ej.to_mesh(), ej.matrix_world
    chest_ys = [(mwj @ v.co).y for v in mj.vertices if abs((mwj @ v.co).x) <= 0.045 and 1.32 <= (mwj @ v.co).z <= 1.38]; ej.to_mesh_clear()
    if chest_ys: actor_root.location.y += (C.DUMMY_CHEST_Y - min(chest_ys)); bpy.context.view_layer.update()
    bpy.context.scene.frame_set(C.EV["mat_thud"]); bpy.context.view_layer.update()
    dz_jkt, dz_bt = _eval_min_z(jacket) - C.MAT_TOP_Z, _eval_min_z(boots) - C.MAT_TOP_Z
    cl_d = bpy.data.lights.new("Light_Actor_EyeCatch", "AREA"); cl_d.shape, cl_d.size, cl_d.energy, cl_d.diffuse_factor, cl_d.specular_factor = "DISK", 0.36, 18.0, 0.05, 0.65
    cl_o = bpy.data.objects.new("Light_Actor_EyeCatch", cl_d); cl_o.parent, cl_o.location, cl_o.rotation_euler = pivot_root, (0.36, -0.82, 1.88), Euler((math.radians(74.0), 0.0, math.radians(24.0)), "XYZ"); col.objects.link(cl_o)
    xray_empty = bpy.data.objects.new("XRay_Torso_Mask", None); xray_empty.parent, xray_empty.location = pivot_root, (0.0, -0.05, 1.24); xray_empty.hide_render = xray_empty.hide_viewport = True; col.objects.link(xray_empty)
    for mat in VFX.inject_spatial_xray(jacket, xray_empty, radius_m=0.25, feather_m=0.032, rim_color=(0.14, 0.82, 1.0), rim_strength=0.0):
        if (node := mat.node_tree.nodes.get("XRayEnable")) is not None:
            for f in (1, 920, 924, 938, 952, 964, 1180, 1380, 1396, 1414, 1420, C.TOTAL_FRAMES): node.outputs[0].default_value = float(C.xray_opacity(float(f))); node.outputs[0].keyframe_insert("default_value", frame=f)
        if (rn := mat.node_tree.nodes.get("XRayRadius")) is not None:
            for f, rv in ((1, 0.25), (1165, 0.25), (1185, 0.40), (1370, 0.40), (1385, 0.25), (C.TOTAL_FRAMES, 0.25)): rn.outputs[0].default_value = float(rv); rn.outputs[0].keyframe_insert("default_value", frame=f)
    if body_obj is not None: SA.keyframe_visibility(body_obj, [(1, 932), (1406, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(jacket, [(1, 1184), (1371, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    print(f"[Actor] Built V2.2 Rigify dummy ({len(meshes)} meshes, purged {purged} WGTs, mat_dz_jkt={dz_jkt:+.3f}m, mat_dz_boots={dz_bt:+.3f}m).", flush=True)
    return {"pivot_root": pivot_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": jacket, "jeans": jeans, "boots": boots, "hair": hair, "garments": garments, "meshes": meshes, "xray_empty": xray_empty}
