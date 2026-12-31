"""studio_v7_headhole.py — V7 3D See-Through Forehead Bullet Hole & Auto Close-Up Engine (<= 280L)."""
from __future__ import annotations

import math
from typing import Any
import bpy, bmesh
from mathutils import Euler, Matrix, Quaternion, Vector


def _iter_fcs(action: Any, slot: Any = None) -> list[Any]:
    if action is None: return []
    try:
        from studio_animation import iter_action_fcurves
        return list(iter_action_fcurves(action, slot))
    except Exception:
        return list(getattr(action, "fcurves", []) or [])


def set_const_fcurves(id_block: Any, data_paths: tuple[str, ...] | None = None, frames: set[int] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in _iter_fcs(ad.action, getattr(ad, "action_slot", None)):
        if data_paths is None or fc.data_path in data_paths:
            for kp in fc.keyframe_points:
                if frames is None or int(round(kp.co.x)) in frames: kp.interpolation = "CONSTANT"


def clear_fcurves_from(id_block: Any, f_min: int, data_paths: tuple[str, ...] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in _iter_fcs(ad.action, getattr(ad, "action_slot", None)):
        if data_paths is None or fc.data_path in data_paths:
            for kp in reversed(list(fc.keyframe_points)):
                if kp.co.x >= float(f_min) - 0.1: fc.keyframe_points.remove(kp)
            fc.update()


def key_vis_const(obj: bpy.types.Object, f_on: int, f_off: int | None = None) -> None:
    marks = [(1, True)] + ([(f_on - 1, True)] if f_on > 2 else []) + [(f_on, False)] + ([(f_off, True)] if f_off is not None else [])
    for fr, hid in marks:
        obj.hide_render = obj.hide_viewport = hid
        obj.keyframe_insert("hide_render", frame=fr); obj.keyframe_insert("hide_viewport", frame=fr)
    set_const_fcurves(obj, ("hide_render", "hide_viewport"))


def find_hero_head_meshes(hero_rig: bpy.types.Object | None) -> tuple[bpy.types.Object | None, list[bpy.types.Material], list[bpy.types.Material], list[bpy.types.Material]]:
    """Locate Hero_Driver_Body + active skin, scalp-cap, and hair materials."""
    body = bpy.data.objects.get("Hero_Driver_Body")
    if body is None and hero_rig is not None:
        skip = ("shirt", "jean", "boot", "short", "eye", "teeth", "tongue", "scalp", "tear", "stitch", "pocket")
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ob.data and not any(x in ob.name.lower() for x in skip):
                if (ob.parent == hero_rig or any(m.type == "ARMATURE" and m.object == hero_rig for m in ob.modifiers)) and ("body" in ob.name.lower() or any(m and (".body" in m.name.lower() or "skin" in m.name.lower()) for m in ob.data.materials)):
                    body = ob; break
    skin_mats = [m for m in (body.data.materials if body and body.data else ()) if m and (".body" in m.name.lower() or "skin" in m.name.lower() or len(body.data.materials) == 1)]
    if not skin_mats and body and body.data and body.data.materials and body.data.materials[0]: skin_mats = [body.data.materials[0]]
    scalp_mats, hair_mats = [], []
    for ob in bpy.data.objects:
        nm = ob.name.lower()
        if ob.type == "MESH" and "scalpcap" in nm and ob.data: scalp_mats.extend(m for m in ob.data.materials if m and m not in scalp_mats)
        elif ob.type in ("CURVES", "MESH") and any(k in nm for k in ("hair_curves", "babyhair")) and ob.data: hair_mats.extend(m for m in ob.data.materials if m and m not in hair_mats)
    return body, list(dict.fromkeys(skin_mats)), scalp_mats, hair_mats


def compute_forehead_raycast(scene: bpy.types.Scene, hero_rig: bpy.types.Object | None, body_obj: bpy.types.Object | None, head_fallback: tuple[float, float, float], f_shot: int, cam: bpy.types.Object | None = None) -> dict[str, Any]:
    """Evaluate posed head at f_shot, compute front-3/4 forehead axis, and raycast exact skin entry/exit."""
    scene.frame_set(max(1, int(f_shot))); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    hb = hero_rig.pose.bones.get("head") if (hero_rig and hero_rig.pose) else None
    if hero_rig and hb is not None:
        mw = hero_rig.matrix_world; fore_pt = mw @ hb.head.lerp(hb.tail, 0.56); hm = (mw @ hb.matrix).to_3x3()
        head_left, head_up, face_fwd = (hm @ Vector((1, 0, 0))).normalized(), (hm @ Vector((0, 1, 0))).normalized(), (hm @ Vector((0, 0, 1))).normalized()
        if (eye_l := hero_rig.pose.bones.get("eye.L")) is not None and face_fwd.dot((mw @ eye_l.head) - (mw @ hb.head)) < 0.0:
            face_fwd, head_left = -face_fwd, -head_left
    else:
        fore_pt, head_left, head_up, face_fwd = Vector(head_fallback), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0))
    sgn = -1.0 if (cam is not None and (cam.matrix_world.translation - fore_pt).normalized().dot(head_left) < -0.25) else 1.0
    ty, tp = math.radians(11.0), math.radians(2.5)
    t_dir = (-face_fwd * math.cos(ty) - (head_left * sgn) * math.sin(ty) + head_up * math.sin(tp)).normalized()
    ray_tgt = fore_pt + face_fwd * 0.105
    p_en, p_ex, n_en, n_ex, hit = fore_pt - t_dir * 0.092, fore_pt + t_dir * 0.092, -t_dir.copy(), t_dir.copy(), False
    eb = body_obj.evaluated_get(deps) if body_obj is not None else None
    if eb is not None:
        inv = eb.matrix_world.inverted()
        df, db = (inv.to_3x3() @ t_dir).normalized(), (inv.to_3x3() @ (-t_dir)).normalized()
        ok1, l1, n1, _ = eb.ray_cast(inv @ (ray_tgt - t_dir * 0.45), df)
        ok2, l2, n2, _ = eb.ray_cast(inv @ (ray_tgt + t_dir * 0.45), db)
        if ok1 and ok2 and 0.130 <= ((w2 := eb.matrix_world @ l2) - (w1 := eb.matrix_world @ l1)).length <= 0.240:
            p_en, p_ex, hit = w1, w2, True
            n_en, n_ex = (eb.matrix_world.to_3x3() @ n1).normalized(), (eb.matrix_world.to_3x3() @ n2).normalized()
    mid = 0.5 * (p_en + p_ex)
    wmat = Matrix.Translation(mid) @ t_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    iax = wmat.inverted(); z_en_c, z_ex_c = float((iax @ p_en).z), float((iax @ p_ex).z)
    nel, nxl = (iax.to_3x3() @ n_en).normalized(), (iax.to_3x3() @ n_ex).normalized()
    z_en_r, z_ex_r, segs = [], [], 64
    for i in range(segs):
        ca, sa = math.cos(2.0 * math.pi * i / segs), math.sin(2.0 * math.pi * i / segs)
        ze = z_en_c - ((nel.x * ca + nel.y * sa) * 0.0092) / (nel.z if abs(nel.z) > 0.25 else -1.0)
        zx = z_ex_c - ((nxl.x * ca + nxl.y * sa) * 0.0118) / (nxl.z if abs(nxl.z) > 0.25 else 1.0)
        if eb is not None and hit:
            ok_e, le, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0092 * ca, 0.0092 * sa, z_en_c - 0.12))), df)
            if ok_e and abs((zr := float((iax @ (eb.matrix_world @ le)).z)) - z_en_c) < 0.016: ze = zr
            ok_x, lx, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0118 * ca, 0.0118 * sa, z_ex_c + 0.12))), db)
            if ok_x and abs((zr2 := float((iax @ (eb.matrix_world @ lx)).z)) - z_ex_c) < 0.018: zx = zr2
        z_en_r.append(ze); z_ex_r.append(zx)
    return {
        "fore_pt": fore_pt, "p_entry": p_en, "p_exit": p_ex, "mid": mid, "t_dir": t_dir,
        "thickness_mm": (p_ex - p_en).length * 1000.0, "ray_hit": hit, "world_mat": wmat,
        "z_entry": z_en_c, "z_exit": z_ex_c, "z_en_ring": z_en_r, "z_ex_ring": z_ex_r,
        "face_fwd": face_fwd, "head_up": head_up, "head_left": head_left, "side_sign": sgn,
    }


def create_hole_axis(col: bpy.types.Collection, hero_rig: bpy.types.Object | None, info: dict[str, Any]) -> bpy.types.Object:
    """Create Empty `V7_HeadHole_Axis` bone-parented rigidly to `head` bone (0.000mm rigid slip)."""
    if (old := bpy.data.objects.get("V7_HeadHole_Axis")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ax = bpy.data.objects.new("V7_HeadHole_Axis", None); ax.empty_display_type, ax.empty_display_size = "ARROWS", 0.04
    col.objects.link(ax); wmat: Matrix = info["world_mat"]
    if hero_rig is not None and hero_rig.pose and "head" in hero_rig.pose.bones:
        hb = hero_rig.pose.bones["head"]; ax.parent, ax.parent_type, ax.parent_bone = hero_rig, "BONE", "head"
        ax.matrix_parent_inverse = (hero_rig.matrix_world @ hb.matrix @ Matrix.Translation((0.0, hb.length, 0.0))).inverted() @ wmat
        ax.matrix_basis = Matrix.Identity(4)
    else: ax.matrix_world = wmat
    bpy.context.view_layer.update()
    return ax


def splice_headhole_shaders(skin_mats: list[bpy.types.Material], scalp_mats: list[bpy.types.Material], hair_mats: list[bpy.types.Material], axis_obj: bpy.types.Object, f_impact: int, f_end: int, hole_radius_m: float = 0.0092) -> int:
    """Splice pixel-sharp organic see-through bullet cutout + charred entry/exit rim onto skin, scalp & hair."""
    patched, seen = 0, set()
    for mat, kind in [(m, "skin") for m in skin_mats] + [(m, "scalp") for m in scalp_mats] + [(m, "hair") for m in hair_mats]:
        if mat is None or id(mat) in seen or not getattr(mat, "node_tree", None): continue
        seen.add(id(mat)); nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", False)), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out is None or not out.inputs["Surface"].is_linked or any(n.name.startswith("V7HH_") for n in nt.nodes): continue
        def _n(typ: str, nm: str, op: str | None = None) -> Any:
            nd = nt.nodes.new(typ); nd.name = nm
            if op is not None: nd.operation = op
            return nd
        def _mr(nm: str, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
            nd = _n("ShaderNodeMapRange", nm); nd.clamp = True
            for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = v
            return nd
        orig_surf = out.inputs["Surface"].links[0].from_socket
        tc = _n("ShaderNodeTexCoord", "V7HH_TexCoord"); tc.object = axis_obj
        sep, cmb, vlen = _n("ShaderNodeSeparateXYZ", "V7HH_SepXYZ"), _n("ShaderNodeCombineXYZ", "V7HH_RadVec"), _n("ShaderNodeVectorMath", "V7HH_RadLen", "LENGTH")
        zabs, zlim = _n("ShaderNodeMath", "V7HH_ZAbs", "ABSOLUTE"), _n("ShaderNodeMath", "V7HH_ZLim", "LESS_THAN")
        zlim.inputs[1].default_value = 0.24 if kind == "hair" else 0.16
        val_act = _n("ShaderNodeValue", "V7_HeadHole_Active")
        for fr, v in ((1, 0.0), (max(1, f_impact - 1), 0.0), (f_impact, 1.0), (f_end, 1.0)):
            val_act.outputs[0].default_value = float(v); val_act.outputs[0].keyframe_insert("default_value", frame=fr)
        set_const_fcurves(nt)
        gate, r_pad = _n("ShaderNodeMath", "V7HH_Gate", "MULTIPLY"), (0.0022 if kind == "hair" else (0.0008 if kind == "scalp" else 0.0))
        mr_r = _mr("V7HH_RHole", 0.0, 0.085, hole_radius_m + r_pad, hole_radius_m + 0.0026 + r_pad)
        r_sub, mr_h = _n("ShaderNodeMath", "V7HH_RSub", "SUBTRACT"), _mr("V7HH_HoleAA", -0.00025, 0.00025)
        inv_h, h_fac = _n("ShaderNodeMath", "V7HH_HoleInv", "SUBTRACT"), _n("ShaderNodeMath", "V7HH_HoleFac", "MULTIPLY"); inv_h.inputs[0].default_value = 1.0
        for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], cmb.inputs["X"]), (sep.outputs["Y"], cmb.inputs["Y"]), (cmb.outputs["Vector"], vlen.inputs[0]), (sep.outputs["Z"], zabs.inputs[0]), (zabs.outputs["Value"], zlim.inputs[0]), (zlim.outputs["Value"], gate.inputs[0]), (val_act.outputs[0], gate.inputs[1]), (sep.outputs["Z"], mr_r.inputs["Value"]), (vlen.outputs["Value"], r_sub.inputs[0]), (mr_r.outputs["Result"], r_sub.inputs[1]), (mr_h.outputs["Result"], inv_h.inputs[1]), (inv_h.outputs["Value"], h_fac.inputs[0]), (gate.outputs["Value"], h_fac.inputs[1])): nt.links.new(a, b)
        if kind in ("skin", "scalp"):
            ns = _n("ShaderNodeTexNoise", "V7HH_RimNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 5.0
            em, r_ed = _mr("V7HH_EdgeOff", 0.25, 0.75, -0.00055, 0.00055), _n("ShaderNodeMath", "V7HH_REdge", "ADD")
            for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], em.inputs["Value"]), (r_sub.outputs["Value"], r_ed.inputs[0]), (em.outputs["Result"], r_ed.inputs[1]), (r_ed.outputs["Value"], mr_h.inputs["Value"])): nt.links.new(a, b)
            if (bsdf := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                nm, r_ns = _mr("V7HH_NoiseOff", 0.25, 0.75, -0.0014, 0.0014), _n("ShaderNodeMath", "V7HH_RNoisy", "ADD")
                for a, b in ((ns.outputs["Fac"], nm.inputs["Value"]), (r_sub.outputs["Value"], r_ns.inputs[0]), (nm.outputs["Result"], r_ns.inputs[1])): nt.links.new(a, b)
                def _rf(tag: str, w: float, g: float) -> Any:
                    mr, iv, mg, mf = _mr(f"V7HH_{tag}MR", 0.0, w), _n("ShaderNodeMath", f"V7HH_{tag}Inv", "SUBTRACT"), _n("ShaderNodeMath", f"V7HH_{tag}G", "MULTIPLY"), _n("ShaderNodeMath", f"V7HH_{tag}Fac", "MULTIPLY")
                    iv.inputs[0].default_value, mg.inputs[1].default_value = 1.0, g
                    for a, b in ((r_ns.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], iv.inputs[1]), (iv.outputs["Value"], mg.inputs[0]), (mg.outputs["Value"], mf.inputs[0]), (gate.outputs["Value"], mf.inputs[1])): nt.links.new(a, b)
                    return mf.outputs["Value"]
                br_s, gr_s, ch_s = _rf("Bruise", 0.0080, 0.62), _rf("Graze", 0.0052, 0.62), _rf("Char", 0.0028, 0.96)
                mx_b, mx_g, mx_c = _n("ShaderNodeMix", "V7HH_BruiseMix"), _n("ShaderNodeMix", "V7HH_GrazeMix"), _n("ShaderNodeMix", "V7HH_CharMix")
                for mx_n, col_v in ((mx_b, (0.068, 0.022, 0.016, 1.0)), (mx_g, (0.25, 0.142, 0.092, 1.0)), (mx_c, (0.014, 0.008, 0.007, 1.0))):
                    mx_n.data_type, mx_n.clamp_factor, mx_n.inputs[7].default_value = "RGBA", True, col_v
                bc_in = bsdf.inputs["Base Color"]
                if bc_in.is_linked: obc = bc_in.links[0].from_socket; nt.links.remove(bc_in.links[0]); nt.links.new(obc, mx_b.inputs[6])
                else: mx_b.inputs[6].default_value = tuple(bc_in.default_value)
                for a, b in ((br_s, mx_b.inputs[0]), (gr_s, mx_g.inputs[0]), (mx_b.outputs[2], mx_g.inputs[6]), (ch_s, mx_c.inputs[0]), (mx_g.outputs[2], mx_c.inputs[6]), (mx_c.outputs[2], bc_in)): nt.links.new(a, b)
                rm_fac = _n("ShaderNodeMath", "V7HH_MatteFac", "MAXIMUM"); rm_fac.use_clamp = True
                nt.links.new(ch_s, rm_fac.inputs[0]); nt.links.new(gr_s, rm_fac.inputs[1])
                for s_nm, nd_nm, tgt_v in (("Roughness", "V7HH_RoughMix", 0.96), ("Specular IOR Level", "V7HH_SpecMix", 0.01), ("Coat Weight", "V7HH_CoatMix", 0.0)):
                    if (sk_in := bsdf.inputs.get(s_nm)) is None: continue
                    mx_f = _n("ShaderNodeMix", nd_nm); mx_f.data_type, mx_f.clamp_factor, mx_f.inputs[3].default_value = "FLOAT", True, tgt_v
                    if sk_in.is_linked: osk = sk_in.links[0].from_socket; nt.links.remove(sk_in.links[0]); nt.links.new(osk, mx_f.inputs[2])
                    else: mx_f.inputs[2].default_value = float(sk_in.default_value)
                    nt.links.new(rm_fac.outputs["Value"], mx_f.inputs[0]); nt.links.new(mx_f.outputs[0], sk_in)
        else: nt.links.new(r_sub.outputs["Value"], mr_h.inputs["Value"])
        tr, ms = _n("ShaderNodeBsdfTransparent", "V7HH_Transp"), _n("ShaderNodeMixShader", "V7HH_CutMix")
        nt.links.remove(out.inputs["Surface"].links[0])
        for a, b in ((h_fac.outputs["Value"], ms.inputs["Fac"]), (orig_surf, ms.inputs[1]), (tr.outputs["BSDF"], ms.inputs[2]), (ms.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        patched += 1
    return patched


def build_headhole_tube(col: bpy.types.Collection, axis_obj: bpy.types.Object, info: dict[str, Any], f_impact: int, f_end: int) -> bpy.types.Object:
    """Build 64-seg beveled inner-bore tunnel `V7_HeadHole_Tube` with ultra-matte bore & warm-tan grazed entry bevel lip."""
    if (old := bpy.data.objects.get("V7_HeadHole_Tube")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    z_en_r, z_ex_r, segs = info["z_en_ring"], info["z_ex_ring"], len(info["z_en_ring"])
    prof = [(0.00, 0.0108, +0.0008), (0.00, 0.0100, +0.0001), (0.00, 0.0092, +0.0004), (0.00, 0.0089, +0.0022), (0.08, 0.0089, 0.0), (0.25, 0.0093, 0.0), (0.50, 0.0099, 0.0), (0.75, 0.0107, 0.0), (0.92, 0.0114, 0.0), (1.00, 0.0116, -0.0024), (1.00, 0.0119, -0.0003), (1.00, 0.0122, -0.0001), (1.00, 0.0124, -0.0008)]
    bm = bmesh.new()
    rings = [[bm.verts.new((rad * math.cos(2 * math.pi * i / segs), rad * math.sin(2 * math.pi * i / segs), z_en_r[i] * (1.0 - u) + z_ex_r[i] * u + dz)) for i in range(segs)] for u, rad, dz in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((r0[i], r1[i], r1[(i + 1) % segs], r0[(i + 1) % segs]))
    mesh = bpy.data.meshes.new("V7_HeadHole_Tube_Mesh")
    mat = bpy.data.materials.get("Mat_V7_HeadHole_InnerBore") or bpy.data.materials.new("Mat_V7_HeadHole_InnerBore")
    if not getattr(mat, "node_tree", None): mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value, ao.inputs["Color"].default_value = 16, 0.065, (0.010, 0.005, 0.004, 1.0)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.92
    tc, sep, mr_lip = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    tc.object, mr_lip.clamp, mr_lip.interpolation_type = axis_obj, True, "SMOOTHSTEP"
    z_en_c = float(info["z_entry"])
    for k, v in (("From Min", z_en_c - 0.0005), ("From Max", z_en_c + 0.0020), ("To Min", 0.42), ("To Max", 0.0)): mr_lip.inputs[k].default_value = v
    mx_lip = nt.nodes.new("ShaderNodeMix"); mx_lip.data_type, mx_lip.clamp_factor, mx_lip.inputs[7].default_value = "RGBA", True, (0.14, 0.075, 0.048, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    ns, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 260.0, 6.0, 0.30, 0.0009
    for a, b in ((ao.outputs["Color"], mx.inputs[6]), (ao.outputs["AO"], mx.inputs[7]), (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr_lip.inputs["Value"]), (mr_lip.outputs["Result"], mx_lip.inputs[0]), (mx.outputs[2], mx_lip.inputs[6]), (mx_lip.outputs[2], bsdf.inputs["Base Color"]), (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    mesh.materials.append(mat); bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    obj = bpy.data.objects.new("V7_HeadHole_Tube", mesh); col.objects.link(obj)
    obj.parent, obj.matrix_basis = axis_obj, Matrix.Identity(4); key_vis_const(obj, f_impact, f_end + 1)
    return obj


def rebuild_anchored_hole_smoke(col: bpy.types.Collection, axis_obj: bpy.types.Object | None, f_impact: int, f_end: int) -> list[bpy.types.Object]:
    """Replace floating wisps with 3 continuously anchored translucent curling smoke ribbons rooted inside the forehead orifice."""
    if axis_obj is None: return []
    tube = bpy.data.objects.get("V7_HeadHole_Tube")
    z_en = min((float(v.co.z) for v in tube.data.vertices), default=-0.092) if (tube and tube.data and len(tube.data.vertices)) else -0.092
    w_rot = axis_obj.matrix_world.to_3x3()
    up_loc = (w_rot.inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    side_loc = up_loc.cross(Vector((0.0, 0.0, -1.0))); side_loc = side_loc.normalized() if side_loc.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    out_loc = side_loc.cross(up_loc).normalized()
    base_q = Matrix((out_loc, side_loc, up_loc)).transposed().to_quaternion().normalized()
    p_base, ribbons = Vector((0.0, 0.0, z_en + 0.002)), []
    specs = ((3, 0.088, 0.0036, 0.0135, 0.012, 0.0, 0.15), (8, 0.074, 0.0030, 0.0110, -0.010, 1.8, 0.11), (14, 0.060, 0.0025, 0.0090, 0.008, 3.6, 0.08))
    for i, (dly, h_m, r0, r1, curl_a, ph, alpha) in enumerate(specs):
        nm = f"V7_HoleSmoke_{i}"
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        mat = bpy.data.materials.get(f"Mat_V7_HoleRibbon_{i}") or bpy.data.materials.new(f"Mat_V7_HoleRibbon_{i}")
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tr, bsdf, tc, mp, sep, lw, ns, lp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeLightPath"))
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.86, 0.84, 0.81, 1.0), 0.94
        if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (0.88, 0.85, 0.82, 1.0), 0.04
        lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.48, 5.2 + 0.8 * i, 4.5
        inv, pw, m1, m2, m3, m4 = (n("ShaderNodeMath") for _ in range(6))
        inv.operation, inv.inputs[0].default_value, pw.operation, pw.inputs[1].default_value = "SUBTRACT", 1.0, "POWER", 2.0
        for m_nd in (m1, m2, m3, m4): m_nd.operation, m_nd.use_clamp = "MULTIPLY", True
        m4.inputs[1].default_value = alpha
        mr_n, mr_b, mr_t = (n("ShaderNodeMapRange") for _ in range(3))
        for mr, a0, a1, b0, b1 in ((mr_n, 0.30, 0.78, 0.0, 1.0), (mr_b, 0.0, 0.07, 0.45, 1.0), (mr_t, 0.62, 1.0, 1.0, 0.0)):
            mr.clamp = True; mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a0, a1, b0, b1
        mx1, mx2 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader")
        for a, b in ((tc.outputs["UV"], sep.inputs["Vector"]), (tc.outputs["UV"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_n.inputs["Value"]), (sep.outputs["Y"], mr_b.inputs["Value"]), (sep.outputs["Y"], mr_t.inputs["Value"]), (lw.outputs["Facing"], inv.inputs[1]), (inv.outputs["Value"], pw.inputs[0]), (pw.outputs["Value"], m1.inputs[0]), (mr_n.outputs["Result"], m1.inputs[1]), (mr_b.outputs["Result"], m2.inputs[0]), (mr_t.outputs["Result"], m2.inputs[1]), (m1.outputs["Value"], m3.inputs[0]), (m2.outputs["Value"], m3.inputs[1]), (m3.outputs["Value"], m4.inputs[0]), (m4.outputs["Value"], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bsdf.outputs["BSDF"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        f0 = min(f_end, f_impact + dly)
        mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=f0)
        mp.inputs["Location"].default_value = (0.0, -2.6 - 0.5 * i, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=max(f0 + 4, f_end))
        bm = bmesh.new(); uv_lay = bm.loops.layers.uv.new("UVMap"); n_r, n_s, rings = 18, 14, []
        for ir in range(n_r):
            v = ir / float(n_r - 1); rad = (r0 + (r1 - r0) * (v ** 0.78)) * (1.0 + 0.20 * math.sin(v * 9.5 + ph))
            cx, cy, cz = 0.008 * math.sin(v * math.pi * 0.85) + 0.004 * math.sin(v * 5.2 + ph) * v, curl_a * math.sin(v * math.pi * 1.65 + ph) * (v ** 0.72), h_m * v
            rings.append([bm.verts.new((cx + rad * 0.78 * math.sin(math.tau * k / n_s), cy + rad * (1.15 if k % 2 == 0 else 0.88) * math.cos(math.tau * k / n_s), cz)) for k in range(n_s)])
        for ir in range(n_r - 1):
            v0, v1 = ir / float(n_r - 1), (ir + 1) / float(n_r - 1)
            for k in range(n_s):
                kn = (k + 1) % n_s; f = bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])); f.smooth = True
                for lp_bm, uv_c in zip(f.loops, ((k / n_s, v0), ((k + 1) / n_s, v0), ((k + 1) / n_s, v1), (k / n_s, v1))): lp_bm[uv_lay].uv = uv_c
        me = bpy.data.meshes.new(nm + "_M"); me.materials.append(mat); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.visible_shadow = False; col.objects.link(ob)
        ob.parent, ob.location, ob.rotation_mode = axis_obj, p_base.copy(), "QUATERNION"
        key_vis_const(ob, f0, f_end + 5); span = max(8, f_end - f0); pq_s = None
        for step in range(7):
            u = step / 6.0; fr = min(f_end, int(round(f0 + span * u)))
            grow = min(1.0, 0.22 + 0.78 * (min(1.0, (fr - f0) / 22.0) ** 0.75))
            q = (base_q @ Euler((math.radians(4.5 * math.sin(u * 4.2 + ph)), math.radians(5.5 * math.cos(u * 3.6 + ph)), math.radians(6.0 * math.sin(u * 3.1 - ph))), "XYZ").to_quaternion()).normalized()
            if pq_s is not None and q.dot(pq_s) < 0.0: q = -q
            pq_s = q.copy(); ob.location, ob.scale, ob.rotation_quaternion = p_base.copy(), (0.72 + 0.34 * grow, 0.72 + 0.34 * grow, grow), q
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("rotation_quaternion", frame=fr)
        ribbons.append(ob)
    return ribbons



def apply_closeup_and_shake(scene: bpy.types.Scene, cam: bpy.types.Object | None, info: dict[str, Any], f_shot: int, f_impact: int, f_end: int, keep_prop_below_m: float = 0.0, force_closeup: bool = False) -> dict[str, Any]:
    """Auto-punch dramatic front-3/4 headshot close-up if head_frac < 0.25 + damped recoil shake + crisp DoF."""
    if cam is None or cam.data is None: return {"closeup": False, "head_frac_before": 0.0, "head_frac_after": 0.0}
    scene.frame_set(max(1, int(f_shot))); bpy.context.view_layer.update()
    p_en: Vector = info["p_entry"]
    dist0, lens0 = max(0.05, (cam.matrix_world.translation - p_en).length), max(1.0, float(cam.data.lens))
    hf0 = 0.23 / max(2.0 * dist0 * (18.0 / lens0), 1e-4); cam.data.dof.use_dof, use_q = True, (cam.rotation_mode == "QUATERNION")
    def _shk(fr: int) -> tuple[float, float, float, float]:
        if fr < f_impact or fr > f_impact + 12: return (0.0, 0.0, 0.0, 0.0)
        dt = float(fr - f_impact); u = dt / 12.0; env = math.exp(-3.1 * u) * (1.0 - u)
        return (0.011 * env * math.sin(dt * 1.95 + 0.4), 0.009 * env * math.sin(dt * 2.55 + 1.3), -0.008 * env * math.sin(dt * 1.45), 0.011 * env * math.sin(dt * 2.2))
    if (hf0 < 0.25) or bool(force_closeup):
        if hasattr(scene.render, "motion_blur_position"):
            scene.render.motion_blur_position = "START"
        f_pre = max(1, int(f_shot) - 1); scene.frame_set(f_pre); bpy.context.view_layer.update()
        cam.keyframe_insert("location", frame=f_pre); cam.keyframe_insert("rotation_quaternion" if use_q else "rotation_euler", frame=f_pre)
        for dp in ("lens", "dof.focus_distance", "dof.aperture_fstop"): cam.data.keyframe_insert(dp, frame=f_pre)
        for con in cam.constraints:
            for fr_c, inf in ((f_pre, 1.0), (f_shot, 0.0), (f_end, 0.0)): con.influence = inf; con.keyframe_insert("influence", frame=fr_c)
            set_const_fcurves(cam, (f'constraints["{con.name}"].influence',), {f_pre})
        clear_fcurves_from(cam, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
        clear_fcurves_from(cam.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
        ff, hu, hl, sgn = info["face_fwd"], info["head_up"], info["head_left"], float(info["side_sign"])
        lens_cu, dist_cu = 62.0, (0.23 / 0.29) / (2.0 * (18.0 / 62.0))
        cy0, ce0 = math.radians(21.5 * sgn), math.radians(1.5)
        to_c0 = (ff * math.cos(cy0) * math.cos(ce0) + hl * math.sin(cy0) * math.cos(ce0) + hu * math.sin(ce0)).normalized()
        hit, hloc, _, _, hobj, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), p_en + to_c0 * 0.16, to_c0, distance=dist_cu)
        if hit and hobj and not any(k in hobj.name.lower() for k in ("hero", "goyal", "v6_", "v7_")) and 0.65 <= ((hloc - p_en).length - 0.14) < dist_cu:
            dist_cu = (hloc - p_en).length - 0.14; lens_cu = max(38.0, min(68.0, 36.0 * dist_cu * 0.29 / 0.23))
        look_base, prev_q, prev_e = p_en - hu * (0.092 + max(0.0, float(keep_prop_below_m))), None, None
        for fr in sorted(set(range(f_shot, min(f_end, f_impact + 14) + 1)) | {min(f_end, f_impact + 24), f_end}):
            u = max(0.0, min(1.0, (fr - (f_impact + 2)) / 22.0)); us = u * u * (3.0 - 2.0 * u)
            cy, ce = math.radians((21.5 + 4.0 * us) * sgn), math.radians(1.5 + 5.7 * us)
            to_c = (ff * math.cos(cy) * math.cos(ce) + hl * math.sin(cy) * math.cos(ce) + hu * math.sin(ce)).normalized()
            base_loc = p_en + to_c * (dist_cu * (1.0 - 0.035 * us)); fwd = (look_base - base_loc).normalized()
            q = fwd.to_track_quat("-Z", "Y"); sx, sy, sz, sr = _shk(fr)
            loc = base_loc + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy + fwd * sz
            if abs(sr) > 1e-6: q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q, cam.location = q.copy(), loc; cam.keyframe_insert("location", frame=fr)
            if use_q: cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
            else:
                eu = q.to_euler(cam.rotation_mode, prev_e) if prev_e is not None else q.to_euler(cam.rotation_mode)
                prev_e, cam.rotation_euler = eu.copy(), eu; cam.keyframe_insert("rotation_euler", frame=fr)
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens_cu, 5.6, max(0.20, (loc - p_en).length)
            for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
        set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), {f_pre})
        set_const_fcurves(cam.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), {f_pre})
        return {"closeup": True, "head_frac_before": round(hf0, 3), "head_frac_after": round(0.23 / (2.0 * dist_cu * (18.0 / lens_cu)), 3), "lens": round(lens_cu, 1), "dist": round(dist_cu, 3)}
    samples = [(fr, cam.location.copy(), cam.rotation_quaternion.copy() if use_q else cam.rotation_euler.copy(), cam.matrix_world.to_3x3().copy(), max(5.6, float(cam.data.dof.aperture_fstop)))
               for fr in range(max(1, f_impact - 1), min(f_end, f_impact + 13) + 1) if (scene.frame_set(fr) or bpy.context.view_layer.update() or True)]
    for fr, loc0, rot0, rm, fs0 in samples:
        sx, sy, sz, sr = _shk(fr)
        loc = loc0 + (rm @ Vector((1, 0, 0))) * sx + (rm @ Vector((0, 1, 0))) * sy + (rm @ Vector((0, 0, -1))) * sz
        cam.location = loc; cam.keyframe_insert("location", frame=fr)
        if use_q: cam.rotation_quaternion = (Matrix.Rotation(sr, 3, (rm @ Vector((0, 0, -1))).normalized()).to_quaternion() @ rot0).normalized(); cam.keyframe_insert("rotation_quaternion", frame=fr)
        else: cam.rotation_euler = Euler((rot0.x, rot0.y, rot0.z + sr), cam.rotation_mode); cam.keyframe_insert("rotation_euler", frame=fr)
        cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = fs0, max(0.20, (loc - p_en).length)
        cam.data.keyframe_insert("dof.aperture_fstop", frame=fr); cam.data.keyframe_insert("dof.focus_distance", frame=fr)
    for fr in (f_shot, f_end):
        scene.frame_set(fr); bpy.context.view_layer.update()
        cam.data.dof.focus_distance = max(0.20, (cam.matrix_world.translation - p_en).length); cam.data.keyframe_insert("dof.focus_distance", frame=fr)
    return {"closeup": False, "head_frac_before": round(hf0, 3), "head_frac_after": round(hf0, 3), "lens": round(lens0, 1), "dist": round(dist0, 3)}
