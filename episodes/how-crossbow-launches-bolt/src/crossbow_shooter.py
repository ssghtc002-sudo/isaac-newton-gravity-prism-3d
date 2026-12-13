"""crossbow_shooter.py — Photoreal MPFB2 Rigify Tactical Crossbow Shooter (.mhclo Wardrobe & Gloves, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_contract as C
import crossbow_mat_vfx as MV
import studio_rig_ik as RIK

ACTOR_BLENDKIT_ID = "a748124d-1a85-41f8-859f-77b2f457ac05"
_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v


def _purge_widgets_and_fk_all(arm: Any) -> int:
    """Purge Rigify WGT widgets and force BOTH arms & legs to pure FK (`IK_FK=1.0`, zero A-pose)."""
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True); removed += 1
    RIK.force_rigify_fk_arms(arm)
    leg_toks, ad = ("thigh", "shin", "foot", "leg", "toe"), getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in leg_toks):
                try: ad.drivers.remove(drv)
                except Exception: pass
    for pb in arm.pose.bones:
        if not any(t in pb.name.lower() for t in leg_toks): continue
        for k, val in (("IK_FK", 1.0), ("FK_limb_follow", 0.0), ("IK_Stretch", 0.0)):
            if k in pb.keys(): pb[k] = val
        for con in pb.constraints:
            sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn): con.influence, con.mute = 0.0, True
            elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn): con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, tuck_crown: bool = False, shadow: bool = True,
) -> Any:
    """Pure-Python `.mhclo` garment fitter with exact Rigify vertex-weight transfer."""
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
    def _sc(k: str, ax: int) -> float:
        if k in scales:
            va, vb, ref = scales[k]
            if va < n_base and vb < n_base and abs(ref) > 1e-6:
                return abs(base_vs[vb].co[ax] - base_vs[va].co[ax]) / abs(ref)
        return 0.104

    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted: list[Vector] = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base:
            p = base_vs[m[0]].co.copy()
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base:
            p = base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy))
        else:
            p = Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy))
        if tuck_crown and p.z > 1.715:
            u = min(1.0, (p.z - 1.715) / 0.12); ctr = Vector((0.0, -0.028, 1.705)); rel = p - ctr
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
        wsum, acc = (sum(w for _, w in refs) or 1.0), {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _build_garment_mats() -> dict[str, Any]:
    """Build tactical ripstop jacket, slate jeans, leather boots, pebbled leather gloves & short hair PBR."""
    def _pbr(name: str, src: str, aid: str, scale: float, tint: tuple[float, float, float, float], r_lo: float, r_hi: float, sheen: float = 0.25, sat: float = 1.0, norm_s: float = 0.48) -> Any:
        try:
            maps = cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
            mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=norm_s, tint_rgba=tint)
        except Exception:
            mat, _, bsdf, _ = MV.new_mat(name, principled=True); bsdf.inputs["Base Color"].default_value = tint
        nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if bsdf.inputs["Roughness"].is_linked:
            s = bsdf.inputs["Roughness"].links[0].from_socket; nt.links.remove(bsdf.inputs["Roughness"].links[0])
            nt.links.new(MV.map_range(nt, s, 0.1, 0.9, r_lo, r_hi), bsdf.inputs["Roughness"])
        else: bsdf.inputs["Roughness"].default_value = 0.5 * (r_lo + r_hi)
        _set_bsdf(bsdf, (("Metallic", 0.0), ("Sheen Weight", sheen), ("Sheen Roughness", 0.65), ("Sheen Tint", (0.06, 0.06, 0.06, 1.0)), ("Specular IOR Level", 0.30)))
        bc = bsdf.inputs["Base Color"]
        if sat != 1.0 and bc.is_linked:
            s0 = bc.links[0].from_socket; nt.links.remove(bc.links[0]); hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = sat; nt.links.new(s0, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], bc)
        return mat

    hair, nt, out = MV.new_mat("Mat_Shooter_ShortHair")
    bsdf, tex_p = nt.nodes.new("ShaderNodeBsdfPrincipled"), _MHCLO_DIR / "hair_short04" / "short04_diffuse.png"
    if tex_p.is_file():
        tex, hsv = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeHueSaturation")
        tex.image = bpy.data.images.load(str(tex_p), check_existing=True)
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.72, 0.09
        nt.links.new(tex.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else: bsdf.inputs["Base Color"].default_value = (0.014, 0.010, 0.006, 1.0)
    _set_bsdf(bsdf, (("Roughness", 0.94), ("Specular IOR Level", 0.03), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    boots = _pbr("Mat_Shooter_Boots", "ambientcg", "Leather034D", 6.5, (0.085, 0.062, 0.044, 1.0), 0.68, 0.80, 0.02)
    nt_b, bsdf_b = boots.node_tree, next(n for n in boots.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf_b, (("Specular IOR Level", 0.16), ("Coat Weight", 0.0)))
    MV.add_bump(nt_b, MV.noise(nt_b, MV.obj_vec(nt_b, None), 320.0, detail=6.0, rough=0.65).outputs["Fac"], bsdf_b, 0.24, 0.0008, normal_in=(bsdf_b.inputs["Normal"].links[0].from_socket if bsdf_b.inputs["Normal"].is_linked else None))
    jacket, nt_j, bsdf_j, _ = MV.new_mat("Mat_Shooter_TacticalJacket", principled=True)
    rip = MV.mix_n(nt_j, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt_j, MV.obj_vec(nt_j, None, (260.0, 260.0, 12.0)), 1.4, detail=4.0, rough=0.55).outputs["Fac"], b_sock=MV.noise(nt_j, MV.obj_vec(nt_j, None, (12.0, 260.0, 260.0)), 1.4, detail=4.0, rough=0.55).outputs["Fac"])
    ao_j = nt_j.nodes.new("ShaderNodeAmbientOcclusion"); ao_j.samples, ao_j.only_local, ao_j.inputs["Distance"].default_value = 8, True, 0.08
    j_col = MV.mix_n(nt_j, "RGBA", MV.noise(nt_j, MV.obj_vec(nt_j, None), 7.5, detail=5.0, rough=0.60).outputs["Fac"], (0.036, 0.045, 0.034, 1.0), (0.058, 0.072, 0.054, 1.0))
    nt_j.links.new(MV.mix_n(nt_j, "RGBA", MV.map_range(nt_j, ao_j.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.018, 0.014, 1.0), (0.05, 0.06, 0.05, 1.0), b_sock=j_col), bsdf_j.inputs["Base Color"])
    nt_j.links.new(MV.map_range(nt_j, rip, 0.15, 0.85, 0.82, 0.94), bsdf_j.inputs["Roughness"]); MV.add_bump(nt_j, rip, bsdf_j, 0.24, 0.00035)
    _set_bsdf(bsdf_j, (("Metallic", 0.0), ("Specular IOR Level", 0.14), ("Coat Weight", 0.0), ("Sheen Weight", 0.30), ("Sheen Roughness", 0.72), ("Sheen Tint", (0.05, 0.06, 0.05, 1.0))))
    gloves, nt_gl, bsdf_gl, _ = MV.new_mat("Mat_Shooter_TacticalGloves", principled=True)
    suede = MV.noise(nt_gl, MV.obj_vec(nt_gl, None), 820.0, detail=6.0, rough=0.66).outputs["Fac"]
    ao_g = nt_gl.nodes.new("ShaderNodeAmbientOcclusion"); ao_g.samples, ao_g.only_local, ao_g.inputs["Distance"].default_value = 8, True, 0.035
    g_col = MV.mix_n(nt_gl, "RGBA", suede, (0.020, 0.022, 0.026, 1.0), (0.034, 0.036, 0.042, 1.0))
    nt_gl.links.new(MV.mix_n(nt_gl, "RGBA", MV.map_range(nt_gl, ao_g.outputs["AO"], 0.20, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.008, 0.009, 0.011, 1.0), (0.03, 0.03, 0.03, 1.0), b_sock=g_col), bsdf_gl.inputs["Base Color"])
    nt_gl.links.new(MV.map_range(nt_gl, suede, 0.15, 0.85, 0.74, 0.88), bsdf_gl.inputs["Roughness"]); MV.add_bump(nt_gl, suede, bsdf_gl, 0.16, 0.00016)
    _set_bsdf(bsdf_gl, (("Metallic", 0.0), ("Specular IOR Level", 0.12), ("Coat Weight", 0.0), ("Sheen Weight", 0.14), ("Sheen Roughness", 0.78), ("Sheen Tint", (0.04, 0.04, 0.05, 1.0))))
    return {"jacket": jacket, "jeans": _pbr("Mat_Shooter_TacticalJeans", "polyhaven", "denim_fabric_06", 7.0, (0.055, 0.064, 0.078, 1.0), 0.78, 0.90, 0.30, sat=0.7), "boots": boots, "gloves": gloves, "hair": hair}


def _polish_eye_materials(eye_obj: Any) -> None:
    """Copy actor eye materials for warm ivory sclera, crisp wet cornea catchlights & zero dark shadow casts."""
    eye_obj.visible_shadow = False
    for slot in eye_obj.material_slots:
        if slot.material is None or not slot.material.use_nodes: continue
        mat = slot.material = slot.material.copy()
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                _set_bsdf(n, (("Roughness", 0.03), ("Specular IOR Level", 0.72), ("Coat Weight", 1.0), ("Coat Roughness", 0.01)))
                if ("sclera" in mat.name.lower() or "eye" in eye_obj.name.lower()) and not n.inputs["Emission Strength"].is_linked:
                    _set_bsdf(n, (("Emission Color", (0.95, 0.92, 0.89, 1.0)), ("Emission Strength", 0.022)))
            elif n.type == "GROUP":
                for k, v in (("PupilSize", 0.24), ("InnerLayerRoughness", 0.22), ("ScleraColor", (0.95, 0.92, 0.89, 1.0))):
                    if k in n.inputs: n.inputs[k].default_value = v


def _grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
    """Apply photoreal matte AgX warm skin grading, glossy shadow-bypassed eyes & UnderClothes shrink."""
    kept: list[Any] = []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("suit", "afro", "hair", "dread", "wig", "shoes04")):
            md = obj.data if obj.type == "MESH" else None; bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0: bpy.data.meshes.remove(md)
        else:
            kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        for mod in list(body_obj.modifiers):
            if mod.type == "MASK" and ("suit" in mod.name.lower() or "shoes" in mod.name.lower()): body_obj.modifiers.remove(mod)
        while len(body_obj.data.materials) > 1: body_obj.data.materials.pop()
        for p in body_obj.data.polygons: p.material_index = 0
        body_obj.data.update()
        if body_obj.material_slots and body_obj.material_slots[0].material:
            mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
            nt, bsdf = mat.node_tree, next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value = 1.16, 0.495
                    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.14, 0.84
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                for sk in ("Roughness", "Specular IOR Level", "Coat Weight"):
                    if sk in bsdf.inputs and bsdf.inputs[sk].is_linked:
                        for lk in list(bsdf.inputs[sk].links): nt.links.remove(lk)
                MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, None), 1750.0, detail=8.0, rough=0.60).outputs["Fac"], bsdf, 0.058, 0.00038)
                oil = MV.noise(nt, MV.obj_vec(nt, None), 48.0, detail=4.0, rough=0.55).outputs["Fac"]
                nt.links.new(MV.map_range(nt, oil, 0.20, 0.80, 0.48, 0.62), bsdf.inputs["Roughness"])
                _set_bsdf(bsdf, (("Specular IOR Level", 0.28), ("Coat Weight", 0.0), ("Subsurface Weight", 0.28), ("Subsurface Scale", 0.006), ("Subsurface Radius", (1.0, 0.35, 0.20))))
        inc = ("spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip", "hand", "finger", "thumb", "palm")
        exc = ("neck", "head", "jaw", "eye", "foot", "toe")
        sel = {g.index for g in body_obj.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}
        vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
        for v in body_obj.data.vertices:
            w = sum(g.weight for g in v.groups if g.group in sel)
            if w > 0.15: vg.add([v.index], min(1.0, w), "REPLACE")
        mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
        mod.vertex_group, mod.strength, mod.mid_level = vg.name, -0.009, 0.0
        arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
        cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
        if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx: body_obj.modifiers.move(cur_idx, arm_idx)
    for obj in kept:
        if any(t in obj.name.lower() for t in ("eyelash", "eye", "default simple")): _polish_eye_materials(obj)
    return kept


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else: pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _aim_hand_bone(arm: Any, bname: str, tgt_dir_w: Vector, prev_q: dict[str, Quaternion], f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None: return
    bpy.context.view_layer.update()
    cur_dir = (arm.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    if cur_dir.length < 1e-6: return
    r_w, m_w, m_cur = cur_dir.rotation_difference(tgt_dir_w.normalized()).to_matrix(), arm.matrix_world.to_3x3().normalized(), pb.matrix.to_3x3()
    q_new = (pb.matrix_basis.to_quaternion() @ (m_cur.inverted() @ (m_w.inverted() @ r_w @ m_w) @ m_cur).to_quaternion()).normalized()
    prev = prev_q.get(bname)
    if prev is not None and prev.dot(q_new) < 0.0: q_new = -q_new
    prev_q[bname] = q_new.copy()
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q_new; pb.keyframe_insert("rotation_quaternion", frame=f)


def _animate_shooter_pose(arm: Any) -> None:
    """Pose grounded marksman with shoulder-seated stock, bent elbows, cheek weld & zero-clip gloved pistol grip."""
    keyframes = (1, 220, 444, 683, 780, 891, 896, 932, 950, 960, 1084, 1134, 1146, 1185, 1302, C.TOTAL_FRAMES)
    prev_q: dict[str, Quaternion] = {}
    for f in keyframes:
        ff = float(f)
        pull = C.trigger_and_latch_state(ff)["trigger_pull"]
        breath_amp = 1.0 - 0.78 * C.smoothstep(700.0, 760.0, ff) * (1.0 - C.smoothstep(970.0, 1050.0, ff))
        breath = math.sin(2.0 * math.pi * 0.28 * (ff / float(C.FPS))) * breath_amp
        dt_snap = (ff - float(C.EV["limb_snap_start"])) / float(C.FPS)
        recoil = math.exp(-dt_snap * 11.0) * math.sin(dt_snap * 34.0) if 0.0 <= dt_snap <= 0.65 else 0.0
        for bn, rx, ry, rz in (
            ("torso", 9.0 + 0.7 * breath - 1.5 * recoil, 0.0, 0.0), ("chest", 10.0 + 1.0 * breath - 2.0 * recoil, 0.0, 14.0),
            ("neck", 6.0, 4.0, -16.0), ("head", 9.0 - 0.8 * recoil, -13.0, -9.0),
            ("shoulder.R", 6.0, 0.0, -10.0), ("shoulder.L", 8.0, 0.0, 12.0),
            ("thigh_fk.L", -10.0, 0.0, -5.0), ("thigh_fk.R", 7.0, 0.0, 5.0),
            ("shin_fk.L", 14.0, 0.0, 0.0), ("shin_fk.R", 10.0, 0.0, 0.0),
            ("foot_fk.L", -4.0, 0.0, 0.0), ("foot_fk.R", -16.0, 0.0, 0.0),
        ):
            _rot(arm, bn, rx, ry, rz, f)
        # Solve right wrist directly in grounded world space so palm grips pistol grip BELOW trigger box (Z<=1.306, ZERO clip!)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", (-0.214 - 0.006 * recoil, -0.026, 1.202 + 0.002 * breath), (-0.36, -0.44, 1.00), prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", (0.112 - 0.005 * recoil, 0.046, 1.284 + 0.002 * breath), (-0.10, 0.36, 1.00), prev_quats=prev_q, frame=f)
        _aim_hand_bone(arm, "hand_fk.R", Vector((0.88, 0.14, 0.38)), prev_q, f); _aim_hand_bone(arm, "hand_fk.L", Vector((0.92, -0.22, 0.30)), prev_q, f)
        for grp in ("f_middle", "f_ring", "f_pinky"):
            _rot(arm, f"{grp}.01_master.R", 78.0, 0.0, 0.0, f); _rot(arm, f"{grp}.01_master.L", 48.0, 0.0, 0.0, f)
        _rot(arm, "f_index.01_master.L", 44.0, 0.0, 0.0, f)
        _rot(arm, "thumb.01_master.R", 34.0, -16.0, 14.0, f); _rot(arm, "thumb.01_master.L", 24.0, 12.0, -10.0, f)
        _rot(arm, "f_index.01_master.R", 6.0 + 10.0 * pull, 0.0, 0.0, f); _rot(arm, "f_index.01.R", 4.0 + 8.0 * pull, 0.0, 0.0, f)
        _rot(arm, "f_index.02.R", 20.0 + 22.0 * pull, 0.0, 0.0, f); _rot(arm, "f_index.03.R", 18.0 + 20.0 * pull, 0.0, 0.0, f)


def build_crossbow_shooter(col: Any, mats: dict[str, Any], crossbow_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble photoreal MPFB2 Rigify tactical crossbow shooter grounded at `SHOOTER_POS` facing `+X`."""
    shooter_root = bpy.data.objects.new("Crossbow_Shooter_Root", None)
    shooter_root.empty_display_type, shooter_root.empty_display_size = "PLAIN_AXES", 0.16
    shooter_root.location, shooter_root.rotation_euler = Vector((C.SHOOTER_POS[0], C.SHOOTER_POS[1] + 0.112, C.GROUND_Z)), Euler((0.0, 0.0, math.radians(64.0)), "XYZ")
    col.objects.link(shooter_root)
    actor_root = cc0.load_blendkit_model(ACTOR_BLENDKIT_ID, root_name="Crossbow_Shooter_Actor", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.location, actor_root.scale, actor_root.rotation_euler = shooter_root, Vector((0.0, 0.0, 0.0)), Vector((0.955, 0.955, 0.955)), Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None: raise RuntimeError("Crossbow shooter Rigify actor import produced no armature!")
    purged = _purge_widgets_and_fk_all(arm)
    body_obj = next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = _grade_skin_eyes_and_shrink(meshes, body_obj)
    gmats = _build_garment_mats()
    jacket = _load_mhclo_garment(_MHCLO_DIR / "jacket_denim" / "elvs_emt_uniform_jacket_male.mhclo", body_obj, arm, col, "Shooter_TacticalJacket", gmats["jacket"], normal_inflate_m=0.0038)
    jeans = _load_mhclo_garment(_MHCLO_DIR / "pants_jeans" / "punkduck_male_classic_jeans.mhclo", body_obj, arm, col, "Shooter_TacticalJeans", gmats["jeans"], normal_inflate_m=0.0024)
    boots = _load_mhclo_garment(_MHCLO_DIR / "boots_ankle" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Shooter_Boots", gmats["boots"], normal_inflate_m=0.0020)
    gloves = _load_mhclo_garment(_MHCLO_DIR / "gloves_short" / "toigo_gloves_short.mhclo", body_obj, arm, col, "Shooter_TacticalGloves", gmats["gloves"], normal_inflate_m=0.0018)
    sub_g = gloves.modifiers.new("Glove_Subsurf", "SUBSURF"); sub_g.levels = sub_g.render_levels = 1
    hair = _load_mhclo_garment(_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Shooter_ShortHair", gmats["hair"], normal_inflate_m=0.0028, tuck_crown=False, shadow=False)
    meshes.extend([jacket, jeans, boots, gloves, hair])
    ld = bpy.data.lights.new("Light_Shooter_EyeCatchlight", type="AREA")
    ld.energy, ld.color, ld.size = 20.0, (1.0, 0.97, 0.92), 0.22
    if hasattr(ld, "spread"): ld.spread = math.radians(32.0)
    cl_obj = bpy.data.objects.new("Light_Shooter_EyeCatchlight", ld)
    cl_obj.location = Vector((-0.34, -0.62, 1.66))
    cl_obj.rotation_euler = (Vector((-0.41, 0.05, 1.56)) - cl_obj.location).to_track_quat("-Z", "Y").to_euler()
    for attr, val in (("visible_camera", False), ("visible_diffuse", False), ("visible_glossy", True)):
        if hasattr(cl_obj, attr): setattr(cl_obj, attr, val)
    col.objects.link(cl_obj)
    # Ground boots FIRST in stance pose, THEN run two-bone IK so gloved hands stay exact to pistol grip & trigger!
    for bn, rx, ry, rz in (("torso", 9.0, 0.0, 0.0), ("thigh_fk.L", -10.0, 0.0, -5.0), ("thigh_fk.R", 7.0, 0.0, 5.0), ("shin_fk.L", 14.0, 0.0, 0.0), ("shin_fk.R", 10.0, 0.0, 0.0), ("foot_fk.L", -4.0, 0.0, 0.0), ("foot_fk.R", -16.0, 0.0, 0.0)):
        _rot(arm, bn, rx, ry, rz, 780)
    bpy.context.scene.frame_set(780); bpy.context.view_layer.update()
    ev_b = boots.evaluated_get(bpy.context.evaluated_depsgraph_get()); mb = ev_b.to_mesh()
    min_z = min((ev_b.matrix_world @ v.co).z for v in mb.vertices) if mb.vertices else 0.0
    ev_b.to_mesh_clear(); shooter_root.location.z += C.GROUND_Z - min_z; bpy.context.view_layer.update()
    _animate_shooter_pose(arm)
    print(f"[Shooter] Built Rigify tactical shooter ({len(meshes)} meshes, {purged} WGTs purged, AO ripstop jacket + suede gloves, foot_dz={min_z:+.4f}m)", flush=True)
    return {"shooter_root": shooter_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": jacket, "jeans": jeans, "boots": boots, "gloves": gloves, "hair": hair, "catchlight": cl_obj, "meshes": meshes}
