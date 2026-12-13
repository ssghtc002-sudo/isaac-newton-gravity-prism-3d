"""hero_mudplug_operator_gear.py — Photoreal MPFB2 Skin, Eyes, Range Wardrobe & Ballistic PPE (S2-30, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import mudplug_contract as C
import mudplug_mat_vfx as MV


def bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def parent_to_bone(obj: Any, rig: Any, bone_name: str, world_loc: Vector, world_rot: Euler) -> None:
    """Exact Blender 5.3 bone parenting using evaluated `matrix_basis` (NEVER stale pre-update `matrix_world`!)."""
    bpy.context.view_layer.update()
    mw = Matrix.Translation(world_loc) @ world_rot.to_matrix().to_4x4()
    if bone_name not in rig.pose.bones:
        obj.parent, obj.matrix_parent_inverse = rig, Matrix.Identity(4)
        obj.matrix_basis = rig.matrix_world.inverted() @ mw
        return
    pb = rig.pose.bones[bone_name]
    m_bone = rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone_name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = m_bone.inverted() @ mw


def _chain_bump(nt: Any, nrm: Any, ref_obj: Any, scale: float, detail: float, strength: float, dist: float, tag: str) -> None:
    if not nrm or (nrm.is_linked and nrm.links[0].from_node.name.startswith(tag)):
        return
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object, bmp.name = ref_obj, f"{tag}_Node"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, 0.62
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)


def warm_grade_mpfb_skin(body_obj: Any, local_root: Any) -> None:
    """AgX warm skin (`Gamma 1.20 -> HSV(0.495, 1.19, 0.70)`, Rough 0.45..0.49, Spec 0.38, SSS 0.24, 0.00045m pores)."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    seen, ref_obj = set(), (body_obj if body_obj is not None else local_root)
    skin_vals = (("Roughness", 0.46), ("Specular IOR Level", 0.38), ("Subsurface Weight", 0.24), ("SSS strength", 0.24), ("Subsurface Scale", 0.007), ("Coat Weight", 0.0), ("Clearcoat", 0.0))

    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen: return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                if not any(s in f"{n.name} {n.label} {n.node_tree.name}".lower() for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in skin_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked: n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "GAMMA" and n.name.startswith("AgX_Warm_"): n.inputs["Gamma"].default_value = 1.20
            elif n.type == "HUE_SAT" and n.name.startswith("AgX_Warm_"):
                n.inputs["Hue"].default_value, n.inputs["Saturation"].default_value, n.inputs["Value"].default_value = 0.495, 1.19, 0.70
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.20, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.19, 0.70
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked: n.inputs[sock].default_value = val
                if "Subsurface Radius" in n.inputs: n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                _chain_bump(nt, n.inputs.get("Normal"), ref_obj, 260.0, 9.0, 0.16, 0.00045, "AgX_MicroPore_")
                r_in = n.inputs.get("Roughness")
                if r_in is not None:
                    for lk in list(r_in.links): nt.links.remove(lk)
                    r_n = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=MV.noise(nt, MV.obj_vec(nt, ref_obj), 32.0, 5.0, 0.56).outputs["Fac"], b_sock=MV.noise(nt, MV.obj_vec(nt, ref_obj), 210.0, 6.0, 0.64).outputs["Fac"])
                    nt.links.new(MV.map_range(nt, r_n, 0.20, 0.80, 0.45, 0.49, "SMOOTHSTEP"), r_in)

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1: slot.material = slot.material.copy()
            _walk(slot.material.node_tree)


def _assign_pbr_mat(obj: Any, mat: Any) -> None:
    """Assign pre-built 2K fabric/denim/leather PBR material directly to garment slots (ZERO procedural wipe!)."""
    if obj is None or mat is None or not hasattr(obj, "material_slots"): return
    if len(obj.material_slots) == 0 and getattr(obj, "data", None) is not None: obj.data.materials.append(mat)
    else:
        for slot in obj.material_slots: slot.material = mat


def _shade_hair_fibrous(obj: Any, rgb: tuple[float, float, float], r_lo: float, r_hi: float, spec: float, root: Any) -> None:
    """Anisotropic longitudinal combed hair strands with micro-strand bump & modulated specular roughness (0.36..0.44)."""
    for slot in (obj.material_slots if obj and hasattr(obj, "material_slots") else ()):
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree: continue
        if mat.users > 1: mat = mat.copy(); slot.material = mat
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None: continue
        for lk in list(bsdf.inputs["Base Color"].links): nt.links.remove(lk)
        vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "X"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 95.0, 8.5, 8.0
        nt.links.new(vec, wv.inputs["Vector"])
        fine = MV.noise(nt, MV.obj_vec(nt, root, (260.0, 65.0, 42.0)), 1.0, 7.0, 0.68).outputs["Fac"]
        strands = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=wv.outputs["Fac"], b_sock=fine)
        c_hi = (rgb[0] * 2.8, rgb[1] * 2.6, rgb[2] * 2.4, 1.0)
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, strands, 0.16, 0.84, 0.0, 1.0), (*rgb, 1.0), c_hi), bsdf.inputs["Base Color"])
        for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
        nt.links.new(MV.map_range(nt, strands, 0.18, 0.82, r_lo, r_hi, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
        MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), spec), (("Anisotropic",), 0.65), (("Anisotropic Rotation",), 0.25), (("Coat Weight",), 0.0)))
        n_prev = MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.62, 0.0011)
        MV.add_bump(nt, fine, bsdf, 0.34, 0.0005, n_prev)


def apply_range_wardrobe_and_eyes(col: Any, rig: Any, body: Any, equipped: dict[str, Any], env_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Grade warm pore skin, photoreal eyes + catchlight, real 2K PBR wardrobe, sealed cuffs & soft natural shirt hem."""
    import studio_rig_ik as rig_ik
    warm_grade_mpfb_skin(body, rig)
    _assign_pbr_mat(equipped.get("Shirt"), mats["op_shirt_cloth"])
    _assign_pbr_mat(equipped.get("Pants"), mats["op_pants_denim"])
    _assign_pbr_mat(equipped.get("Shoes"), mats["op_boots_leather"])
    _shade_hair_fibrous(equipped.get("Hair"), (0.012, 0.007, 0.004), 0.36, 0.44, 0.42, rig)
    _shade_hair_fibrous(equipped.get("Eyebrows"), (0.006, 0.0035, 0.002), 0.52, 0.62, 0.14, rig)

    for key in ("Eyes", "Eyelashes", "Eyebrows"):
        if equipped.get(key) is not None: equipped[key].visible_shadow = False
    for slot in (equipped["Eyes"].material_slots if equipped.get("Eyes") else ()):
        if not slot.material or not slot.material.use_nodes: continue
        for n in slot.material.node_tree.nodes:
            if n.type == "GROUP" and "EnhancedEye" in (n.name + n.label) and n.node_tree:
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                for k, v in (("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0)), ("OuterLayerRoughness", 0.012), ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22)):
                    if k in n.inputs: n.inputs[k].default_value = v

    # Wrist/hand-safe shrink + gentle cuff taper + post-Armature cuff smooth (zero pinch!) + full hip Waist_Tuck
    rig_ik.apply_underclothes_shrink(body, strength=-0.011)
    shirt = equipped.get("Shirt")
    if shirt is not None:
        bpy.context.view_layer.update()
        w_pts = [p for p in (bone_world(rig, "wrist.L"), bone_world(rig, "wrist.R")) if p is not None]
        if w_pts:
            rig_ik.cinch_shirt_cuffs(shirt, w_pts, radius_m=0.065, cinch_factor=0.88)
            vg_s = shirt.vertex_groups.get("Cuff_Smooth") or shirt.vertex_groups.new(name="Cuff_Smooth")
            mw_s = shirt.matrix_world
            for v in shirt.data.vertices:
                d_w = min((mw_s @ v.co - wp).length for wp in w_pts)
                if d_w < 0.088: vg_s.add([v.index], 1.0 - d_w / 0.088, "REPLACE")
            sm = shirt.modifiers.new("Cuff_Smooth", "SMOOTH")
            sm.vertex_group, sm.factor, sm.iterations = "Cuff_Smooth", 0.45, 3
        for v in shirt.data.vertices:
            if v.co.y < -0.01 and abs(v.co.x) < 0.165 and v.co.z < 0.915:
                v.co.z += (0.915 - v.co.z) * 0.72 * max(0.0, 1.0 - abs(v.co.x) / 0.165)
        shirt.data.update()
    tuck_fn = lambda co: C.smoothstep(0.82 if abs(co.x) > 0.10 else 0.87, 0.89 if abs(co.x) > 0.10 else 0.93, co.z)
    drape_fn = lambda co: 1.0 - C.smoothstep(0.95, 1.08, co.z)
    for key, nm, pred, st in (("Pants", "Waist_Tuck", tuck_fn, -0.022), ("Shirt", "Hem_Drape", drape_fn, 0.006)):
        ob = equipped.get(key)
        if ob is not None and nm not in ob.modifiers:
            vgc = ob.vertex_groups.new(name=nm)
            for v in ob.data.vertices:
                w = pred(v.co)
                if w > 0.0: vgc.add([v.index], w, "REPLACE")
            dm = ob.modifiers.new(nm, "DISPLACE"); dm.vertex_group, dm.strength, dm.mid_level = nm, st, 0.0
            ai = next((i for i, m in enumerate(ob.modifiers) if m.type == "ARMATURE"), -1)
            if ai >= 0: ob.modifiers.move(len(ob.modifiers) - 1, ai)

    eye_l, eye_r = bone_world(rig, "eye.L"), bone_world(rig, "eye.R")
    eye_mid = 0.5 * (eye_l + eye_r) if (eye_l and eye_r) else Vector((C.OPERATOR_POS[0], C.OPERATOR_POS[1], 1.62))
    ld = bpy.data.lights.new("Operator_Eye_Catchlight", type="AREA")
    ld.shape, ld.size, ld.energy, ld.color = "DISK", 0.40, 52.0, (0.99, 0.96, 0.92)
    ld.diffuse_factor, ld.specular_factor = 0.0, 1.15
    lo = bpy.data.objects.new("Operator_Eye_Catchlight", ld)
    loc = eye_mid + Vector((0.36, -0.58, 0.16))
    lo.location, lo.rotation_euler = loc, (eye_mid - loc).to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = False
    col.objects.link(lo); lo.parent = env_root
    return {"catchlight": lo, "eye_mid": eye_mid}


def _link_head_prop(col: Any, name: str, bm: Any, mat_list: list[Any], rig: Any, world_loc: Vector, world_rot: Euler, bone: str = "head", shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list: me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.rotation_mode, ob.visible_shadow = "XYZ", shadow
    col.objects.link(ob); parent_to_bone(ob, rig, bone, world_loc, world_rot)
    return ob


def _build_safety_lens_mat() -> Any:
    """Clear AR-coated polycarbonate safety glasses (`Transparent + crisp low-glare Fresnel`, `shadow_bypass`)."""
    mat, nt, out = MV.new_mat("Mat_Op_SafetyLensClear")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.96, 0.99, 1.0, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.88, 0.96, 1.0, 1.0), 0.025
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
    fres = MV.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.04, 0.34, "SMOOTHSTEP")
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fres, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out, tint=(0.98, 0.99, 1.0, 1.0))
    return mat


def equip_ballistic_glasses_and_earpro(col: Any, rig: Any, mats: dict[str, Any]) -> list[Any]:
    """Equip smooth sculpted wraparound clear safety glasses & VDI-30 olive/black shooting earmuffs (exact head coords!)."""
    bpy.context.view_layer.update()
    eye_l = bone_world(rig, "eye.L") or (rig.matrix_world @ Vector(( 0.032, -0.095, 1.635)))
    eye_r = bone_world(rig, "eye.R") or (rig.matrix_world @ Vector((-0.032, -0.095, 1.635)))
    eye_c, head_rot = 0.5 * (eye_l + eye_r), rig.rotation_euler.copy()
    fwd, up = (rig.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized(), Vector((0.0, 0.0, 1.0))

    m_lens = _build_safety_lens_mat()
    m_ppe, _, bsdf, _ = MV.new_mat("Mat_Op_BallisticPPE_Polymer", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.015, 0.017, 0.020, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.36), (("Specular IOR Level",), 0.42)))
    m_cup, nt_c, bsdf2, _ = MV.new_mat("Mat_Op_EarPro_CupOD", principled=True)
    vc = MV.obj_vec(nt_c, rig)
    vor = nt_c.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 950.0
    nt_c.links.new(vc, vor.inputs["Vector"])
    peb = MV.mix_n(nt_c, "FLOAT", 0.50, 0.5, 0.5, a_sock=MV.noise(nt_c, vc, 520.0, 8.0, 0.68).outputs["Fac"], b_sock=vor.outputs["Distance"])
    ao_c = nt_c.nodes.new("ShaderNodeAmbientOcclusion"); ao_c.samples, ao_c.only_local, ao_c.inputs["Distance"].default_value = 8, True, 0.025
    nt_c.links.new(MV.mix_n(nt_c, "RGBA", MV.map_range(nt_c, ao_c.outputs["AO"], 0.20, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.010, 0.015, 0.008, 1.0), (0.026, 0.036, 0.020, 1.0)), bsdf2.inputs["Base Color"])
    nt_c.links.new(MV.map_range(nt_c, peb, 0.20, 0.80, 0.44, 0.50), bsdf2.inputs["Roughness"])
    MV.set_bsdf(bsdf2, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.30), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt_c, peb, bsdf2, 0.62, 0.0005)
    m_pad, _, bsdf3, _ = MV.new_mat("Mat_Op_EarPro_FoamPad", principled=True)
    MV.set_bsdf(bsdf3, ((("Base Color",), (0.008, 0.009, 0.010, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.78), (("Specular IOR Level",), 0.14)))

    # 1. Wraparound clear polycarbonate ballistic safety glasses + dark matte brow/rim frame + temple arms
    bm_gl, n_u, n_v, grid_f, grid_b = bmesh.new(), 28, 7, [], []
    for iu in range(n_u + 1):
        u = (iu / float(n_u)) * 2.0 - 1.0
        x, y = u * 0.075, 0.028 * (u * u)
        z_bot = -0.022 + 0.010 * math.exp(-((u / 0.19) ** 2))
        z_top = 0.020 - 0.0025 * (u * u)
        rf, rb = [], []
        for iv in range(n_v + 1):
            zv = C.lerp(z_bot, z_top, iv / float(n_v))
            rf.append(bm_gl.verts.new((x, y - 0.0028, zv)))
            rb.append(bm_gl.verts.new((x, y + 0.0006, zv)))
        grid_f.append(rf); grid_b.append(rb)
    for iu in range(n_u):
        for iv in range(n_v):
            f1 = bm_gl.faces.new([grid_f[iu][iv], grid_f[iu + 1][iv], grid_f[iu + 1][iv + 1], grid_f[iu][iv + 1]])
            f2 = bm_gl.faces.new([grid_b[iu + 1][iv], grid_b[iu][iv], grid_b[iu][iv + 1], grid_b[iu + 1][iv + 1]])
            f1.material_index = f2.material_index = 1 if (iv == n_v - 1 or iv == 0) else 0
            f1.smooth = f2.smooth = True
    for sgn in (-1.0, 1.0):
        ret = bmesh.ops.create_cube(bm_gl, size=1.0)
        for v in ret["verts"]:
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            t = vy + 0.5
            v.co = Vector((sgn * (0.075 + 0.012 * t) + vx * 0.0050, 0.027 + t * 0.128, 0.012 - 0.006 * t + vz * 0.0085))
    for f in bm_gl.faces:
        if f.calc_center_median().y > 0.029: f.material_index = 1
    glasses = _link_head_prop(col, "Hero_Operator_BallisticGlasses", bm_gl, [m_lens, m_ppe], rig, eye_c + fwd * 0.037, head_rot, shadow=False)

    # 2. Matte dark-olive/black padded over-ear shooting earmuffs anchored directly over ear canals!
    bm_ep = bmesh.new()
    for sgn in (-1.0, 1.0):
        ret_p = bmesh.ops.create_icosphere(bm_ep, subdivisions=3, radius=1.0)
        for v in ret_p["verts"]:
            v.co = Vector((sgn * (0.079 + v.co.x * 0.014), v.co.y * 0.044, v.co.z * 0.056))
        ret_c = bmesh.ops.create_icosphere(bm_ep, subdivisions=3, radius=1.0)
        for v in ret_c["verts"]:
            v.co = Vector((sgn * (0.100 + v.co.x * 0.026), v.co.y * 0.040, v.co.z * 0.052))
    for f in bm_ep.faces:
        f.material_index = 1 if abs(f.calc_center_median().x) < 0.092 else 0
    n_hb, hb_rings = 24, []
    for k in range(n_hb + 1):
        ang = C.lerp(-0.48 * math.pi, 0.48 * math.pi, k / float(n_hb))
        cx, cz, nx, nz = 0.102 * math.sin(ang), 0.142 * math.cos(ang) + 0.012, math.sin(ang), math.cos(ang)
        hb_rings.append([bm_ep.verts.new((cx + nx * 0.011 * math.cos(2.0 * math.pi * j / 12.0), 0.019 * math.sin(2.0 * math.pi * j / 12.0), cz + nz * 0.011 * math.cos(2.0 * math.pi * j / 12.0))) for j in range(12)])
    for k in range(n_hb):
        for j in range(12):
            jn = (j + 1) % 12
            f = bm_ep.faces.new([hb_rings[k][j], hb_rings[k + 1][j], hb_rings[k + 1][jn], hb_rings[k][jn]])
            f.material_index, f.smooth = 1, True
    ear_center = eye_c - fwd * 0.076 - up * 0.010
    earpro = _link_head_prop(col, "Hero_Operator_EarPro", bm_ep, [m_cup, m_pad], rig, ear_center, head_rot, shadow=True)
    return [glasses, earpro]


def _palm_world(rig: Any, side: str) -> Vector:
    """Exact evaluated world palm center between wrist and middle knuckle."""
    w = bone_world(rig, f"wrist.{side}", tail=True) or bone_world(rig, f"lowerarm01.{side}", tail=True)
    k = bone_world(rig, f"finger3-1.{side}", tail=False) or bone_world(rig, f"finger2-1.{side}", tail=False)
    if w is not None and k is not None:
        return 0.45 * w + 0.55 * k
    return w if w is not None else (rig.matrix_world @ Vector((0.08 if side == "L" else -0.08, -0.28, 1.08)))


def attach_lanyard_handle_and_snap(col: Any, rig: Any, lanyard_obj: Any, mats: dict[str, Any], kf_list: list[int]) -> Any:
    """Attach solid matte-dark machined T-handle gripped by BOTH hands & route ONE taut cord around outer brass pulley."""
    scene = bpy.context.scene; scene.frame_set(1500); bpy.context.view_layer.update()
    pl_0, pr_0 = _palm_world(rig, "L"), _palm_world(rig, "R")
    mid_0 = 0.5 * (pl_0 + pr_0)
    pulley_in, pulley_apex, pulley_out = Vector((-1.8574, -0.3418, 1.056)), Vector((-1.8753, -0.3420, 1.056)), Vector((-1.8862, -0.3278, 1.056))
    bar_dir = (pl_0 - pr_0).normalized() if (pl_0 - pr_0).length > 1e-4 else Vector((0.7, 0.7, 0.0)).normalized()
    stem_dir, bar_len = (pulley_out - mid_0).normalized(), max(0.15, (pl_0 - pr_0).length + 0.055)

    bm_h = bmesh.new()
    # Solid machined T-handle grip crossbar along local Z + center stem along local +X toward outer brass pulley
    for v in bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=24, radius1=0.0135, radius2=0.0135, depth=bar_len)["verts"]:
        v.co = Vector((v.co.x, v.co.y, v.co.z))
    for v in bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=18, radius1=0.0085, radius2=0.0065, depth=0.052)["verts"]:
        v.co = Vector((v.co.z + 0.028, v.co.x, v.co.y))
    bmesh.ops.bevel(bm_h, geom=list(bm_h.edges), offset=0.0012, segments=2, affect="EDGES")
    x_ax = (stem_dir - bar_dir * stem_dir.dot(bar_dir)).normalized()
    y_ax = bar_dir.cross(x_ax).normalized()
    rot_m = Matrix(((x_ax.x, y_ax.x, bar_dir.x), (x_ax.y, y_ax.y, bar_dir.y), (x_ax.z, y_ax.z, bar_dir.z)))
    bone_r = "wrist.R" if "wrist.R" in rig.pose.bones else "lowerarm01.R"
    t_handle = _link_head_prop(col, "Hero_Lanyard_THandle", bm_h, [mats["gunmetal_barrel"]], rig, mid_0, rot_m.to_euler("XYZ"), bone=bone_r, shadow=True)

    if lanyard_obj is not None and lanyard_obj.type == "CURVE" and lanyard_obj.data.splines:
        sp = lanyard_obj.data.splines[0]
        if len(sp.points) >= 8:
            sp.points[3].co, sp.points[4].co, sp.points[5].co = (pulley_in.x, pulley_in.y, pulley_in.z, 1.0), (pulley_apex.x, pulley_apex.y, pulley_apex.z, 1.0), (pulley_out.x, pulley_out.y, pulley_out.z, 1.0)
            for fi in kf_list:
                scene.frame_set(fi); bpy.context.view_layer.update()
                pl, pr = _palm_world(rig, "L"), _palm_world(rig, "R")
                mid = 0.5 * (pl + pr)
                stem_tip = mid + (pulley_out - mid).normalized() * 0.050
                open_mid = 0.5 * (pulley_out + stem_tip)
                sp.points[6].co, sp.points[7].co = (open_mid.x, open_mid.y, open_mid.z, 1.0), (stem_tip.x, stem_tip.y, stem_tip.z, 1.0)
                sp.points[6].keyframe_insert("co", frame=fi); sp.points[7].keyframe_insert("co", frame=fi)
    scene.frame_set(1)
    return t_handle
