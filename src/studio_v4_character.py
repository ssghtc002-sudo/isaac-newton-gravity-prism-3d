"""studio_v4_character.py — V4 Anti-Uncanny Character Realism, Wardrobe Variety, Rembrandt Lighting & Micro-Life (Blender 5.3)."""
from __future__ import annotations
import math, random
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
import studio_animation as SA

_EYE_LL_COL, _V4_ACC_PREFIX = "LL_V4_EyesOnly", "V4_Acc_"
_LEGACY_HIDE, _NO_SHADOW_TOK = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt"), ("high-poly", "cornea", "meniscus", "tear", "lash", "brow")
# style -> (shirt_rgb, accent_rgb, trouser_rgb, pattern, rough, sheen, pockets, glasses, ear_def, tac_vest, hoodie, watch)
_WARDROBE_STYLES: dict[str, tuple[Any, ...]] = {
    "sleep_henley":        ((0.022, 0.032, 0.052), (0.036, 0.048, 0.074), (0.022, 0.025, 0.032), "heather", 0.90, 0.44, True,  None, False, False, False, False),
    "tech_hoodie":         ((0.018, 0.020, 0.026), (0.030, 0.034, 0.042), (0.018, 0.020, 0.026), "fleece",  0.92, 0.46, False, None, False, False, False, False),
    "loft_denim_duct":     ((0.018, 0.036, 0.074), (0.038, 0.064, 0.112), (0.020, 0.024, 0.032), "denim",   0.86, 0.42, True,  None, False, False, False, False),
    "alley_bowling":       ((0.014, 0.016, 0.020), (0.320, 0.042, 0.036), (0.016, 0.018, 0.022), "bowling", 0.78, 0.42, False, None, False, False, False, False),
    "range_tactical":      ((0.026, 0.038, 0.020), (0.016, 0.024, 0.014), (0.058, 0.050, 0.034), "ripstop", 0.88, 0.42, True,  None, False, False, False, False),
    "patio_drenched":      ((0.038, 0.056, 0.044), (0.024, 0.036, 0.028), (0.022, 0.026, 0.030), "weave",   0.88, 0.42, True,  None, False, False, False, False),
    "vault_tactical_vest": ((0.013, 0.015, 0.019), (0.022, 0.025, 0.030), (0.015, 0.017, 0.020), "ripstop", 0.86, 0.42, False, None, False, False, False, False),
    "casino_vest":         ((0.036, 0.013, 0.024), (0.260, 0.240, 0.215), (0.016, 0.018, 0.022), "vest",    0.78, 0.42, False, None, False, False, False, False),
    "workshop_flannel":    ((0.135, 0.018, 0.015), (0.014, 0.016, 0.022), (0.022, 0.030, 0.048), "plaid",   0.90, 0.46, True,  None, False, False, False, False),
}
_set_many = lambda nd, pairs: [setattr(s, "default_value", v) for k, v in pairs if nd is not None and (s := nd.inputs.get(k)) is not None and not s.is_linked]
_links = lambda nt, pairs: [nt.links.new(a, b) for a, b in pairs]
_find_principled = lambda mat: next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
_target_col = lambda scene, obj: obj.users_collection[0] if (obj is not None and getattr(obj, "users_collection", None)) else (scene.collection if scene is not None else bpy.context.scene.collection)
def _unlink_set(nt: Any, nd: Any, name: str, val: Any) -> None:
    if nd is not None and (s := nd.inputs.get(name)) is not None: [nt.links.remove(lk) for lk in list(s.links)]; s.default_value = val
def _resolve_hero(hero_objs: Any) -> dict[str, Any]:
    if isinstance(hero_objs, dict) and any(k in hero_objs for k in ("rig", "body", "shirt", "objects")):
        base, objs = dict(hero_objs), list(hero_objs.get("objects") or []) + list(hero_objs.get("tear_meniscus") or [])
        objs += (list(base["rig"].children_recursive) if base.get("rig") else []) + [v for k, v in base.items() if k not in ("objects", "tear_meniscus") and isinstance(v, bpy.types.Object)]
    elif hero_objs is None: base, objs = {}, list(bpy.data.objects)
    elif isinstance(hero_objs, bpy.types.Object): base, objs = {}, [hero_objs] + list(hero_objs.children_recursive)
    else: base, objs = {}, [o for o in hero_objs if isinstance(o, bpy.types.Object)]; objs += [c for o in list(objs) if o.type == "ARMATURE" for c in o.children_recursive]
    uniq = list(dict.fromkeys(o for o in objs if o is not None))
    out: dict[str, Any] = {k: base.get(k) for k in ("rig", "body", "eyes", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "pockets", "undershirt", "jeans", "jeans_stitch", "boots", "scalp_cap")}
    out["tear_meniscus"], out["objects"] = list(base.get("tear_meniscus") or []), uniq
    for o in uniq:
        low = o.name.lower()
        if o.type == "ARMATURE" and out["rig"] is None: out["rig"] = o
        elif o.type == "CURVES":
            for k, tok in (("brows", "brow"), ("lashes", "lash"), ("stubble", "stubble"), ("babyhair", "babyhair"), ("hair", "hair")):
                if tok in low and out[k] is None: out[k] = o; break
        elif o.type == "MESH":
            if "driver_body" in low and "." not in o.name and out["body"] is None: out["body"] = o
            elif ("high-poly" in low or ("eye" in low and "brow" not in low and "lash" not in low)) and out["eyes"] is None: out["eyes"] = o
            elif ("tearmeniscus" in low or "tear_meniscus" in low) and o not in out["tear_meniscus"]: out["tear_meniscus"].append(o)
            else:
                for k, toks in (("scalp_cap", ("scalpcap", "scalp_cap")), ("pockets", ("pocket",)), ("undershirt", ("undershirt", "whitetee")), ("jeans_stitch", ("jeansstitch", "jeans_stitch")), ("shirt", ("shirt",)), ("jeans", ("jeans",)), ("boots", ("boots",))):
                    if out[k] is None and any(t in low for t in toks): out[k] = o; break
    meshes = [o for o in uniq if o.type == "MESH"]
    if out["body"] is None and meshes: out["body"] = max(meshes, key=lambda m: len(m.data.vertices))
    return out
def _bone_parent(ob: Any, rig: Any, bone: str) -> None:
    if rig is None or bone not in rig.data.bones: return
    b = rig.data.bones[bone]; ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", bone
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0.0, b.length, 0.0))).inverted()
def _make_clear_mat(name: str, rgba: tuple[float, float, float, float], ior: float = 1.56, rough: float = 0.024, coat: float = 0.45) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tr, lp, mx = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    _set_many(bsdf, (("Base Color", rgba), ("Roughness", rough), ("IOR", ior), ("Transmission Weight", 0.96), ("Specular IOR Level", 0.55), ("Coat Weight", coat), ("Coat Roughness", 0.025)))
    _links(nt, ((lp.outputs["Is Shadow Ray"], mx.inputs[0]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"]))); return mat
def _find_existing_catchlight() -> Any:
    return next((ob for ob in bpy.data.objects if ob.type == "LIGHT" and ob.name != "V4_EyeCatchlight" and ("catchlight" in ob.name.lower() or "eye" in ob.name.lower())), None)
def _ensure_eye_catchlight(col: Any, eye_pos: Vector, eye_objs: list[Any], key_side: float = 1.0) -> Any:
    if _find_existing_catchlight() is not None: return None
    ll = bpy.data.collections.get(_EYE_LL_COL) or bpy.data.collections.new(_EYE_LL_COL)
    [ll.objects.link(ob) for ob in eye_objs if ob is not None and ll not in ob.users_collection]
    l_ob = bpy.data.objects.get("V4_EyeCatchlight") or bpy.data.objects.new("V4_EyeCatchlight", bpy.data.lights.new("V4_EyeCatchlight", "AREA"))
    if l_ob.name not in col.objects: col.objects.link(l_ob)
    ld = l_ob.data; ld.shape, ld.size, ld.energy, ld.color = "SQUARE", 0.032, 95.0, (0.99, 0.99, 1.0)
    [setattr(ld, k, v) for k, v in (("spread", math.radians(48.0)), ("diffuse_factor", 0.0), ("specular_factor", 1.0)) if hasattr(ld, k)]
    l_ob.visible_camera, l_ob.visible_diffuse, l_ob.visible_glossy = False, False, True
    if hasattr(l_ob, "visible_transmission"): l_ob.visible_transmission = False
    if hasattr(l_ob, "light_linking"): l_ob.light_linking.receiver_collection = ll
    l_pos = eye_pos + Vector((-0.18 * key_side, -0.60, 0.17)); l_ob.location, l_ob.rotation_euler = l_pos, (eye_pos - l_pos).to_track_quat("-Z", "Y").to_euler("XYZ"); return l_ob
def _spawn_drenched_droplets(col: Any, rig: Any, body: Any, shirt: Any) -> list[Any]:
    [bpy.data.objects.remove(old, do_unlink=True) for nm in ("V4_Drenched_FaceDrops", "V4_Drenched_CollarDrops") if (old := bpy.data.objects.get(nm)) is not None]
    if body is None or rig is None: return []
    mat, up = _make_clear_mat("Mat_V4_WetDrop", (0.92, 0.84, 0.72, 1.0), ior=1.338, rough=0.025, coat=0.55), Vector((0.0, 0.0, 1.0))
    def _cling(name: str, src: Any, pts: list[tuple[float, float, float, float, float]], head_vg: bool) -> Any:
        co = np.empty(len(src.data.vertices) * 3, dtype=np.float32); src.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); s_lay = bm.verts.layers.int.new("si")
        for tx, ty, tz, r, sz in pts:
            idx = int(np.argmin(np.sum((co - np.array((tx, ty, tz), dtype=np.float32)) ** 2, axis=1))); v0 = src.data.vertices[idx]; p0 = Vector(v0.co)
            nrm = Vector(v0.normal).normalized() if v0.normal.length > 1e-5 else Vector((0.0, -1.0, 0.0)); dn = up - nrm * up.dot(nrm); dn = dn.normalized() if dn.length > 1e-4 else Vector((0.0, 1.0, 0.0)); sd = dn.cross(nrm).normalized()
            for bv in bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)["verts"]:
                lz, ly = float(bv.co.z), float(bv.co.y); tap = 0.42 + 0.58 * max(0.0, min(1.0, (1.0 - ly) * 0.65))
                bv.co = p0 + nrm * (r * (0.04 + (0.30 * lz if lz > 0 else 0.08 * lz))) + sd * (bv.co.x * r * tap) + dn * (ly * r * sz); bv[s_lay] = idx
        bm.verts.ensure_lookup_table(); v_src = [v[s_lay] for v in bm.verts]; [setattr(f, "smooth", True) for f in bm.faces]
        bm.normal_update(); bm.to_mesh(mesh); bm.free(); ob = bpy.data.objects.new(name, mesh); col.objects.link(ob); ob.parent, ob.visible_shadow = rig, False
        arm = ob.modifiers.new("Armature", "ARMATURE"); arm.object, arm.use_deform_preserve_volume = rig, True
        if head_vg: ob.vertex_groups.new(name="head").add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        else: vgs = {g.index: ob.vertex_groups.new(name=g.name) for g in src.vertex_groups}; [vgs[g.group].add([vi], g.weight, "REPLACE") for vi, si in enumerate(v_src) for g in src.data.vertices[si].groups if g.group in vgs and g.weight > 1e-4]
        return ob
    face_pts = [(-0.036, -0.152, 1.682, 0.0014, 2.8), (0.022, -0.156, 1.688, 0.0012, 2.4), (-0.012, -0.162, 1.672, 0.0011, 2.2), (-0.044, -0.148, 1.615, 0.0016, 3.0), (0.042, -0.146, 1.610, 0.0015, 2.8), (-0.036, -0.150, 1.588, 0.0013, 2.5), (0.034, -0.150, 1.584, 0.0012, 2.3), (0.006, -0.172, 1.622, 0.0011, 2.4), (-0.005, -0.174, 1.606, 0.0012, 2.0)]
    out = [_cling("V4_Drenched_FaceDrops", body, face_pts, True)]
    if shirt is not None and shirt.type == "MESH": out.append(_cling("V4_Drenched_CollarDrops", shirt, [(-0.095, -0.092, 1.418, 0.0018, 2.1), (0.088, -0.096, 1.415, 0.0017, 2.0), (-0.056, -0.132, 1.385, 0.0019, 2.3), (0.050, -0.134, 1.388, 0.0018, 2.1)], False))
    return out

def upgrade_v4_photoreal_skin_and_eyes(scene: Any, hero_objs: Any, drenched: bool = False) -> dict[str, Any]:
    """V4 non-destructive anti-plastic skin polish + intact goyal_hero_master jet-black velvet pupils & dark-brown irises."""
    hero = _resolve_hero(hero_objs); body, eyes, rig, tears = hero["body"], hero["eyes"], hero["rig"], hero["tear_meniscus"]
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(18, int(scene.cycles.transparent_max_bounces))
    st: dict[str, Any] = {"skin_mats": 0, "eye_mats": 0, "droplets": 0, "catchlight": ""}
    def _dist(nt: Any, obj_s: Any, ctr: tuple[float, float, float], rad: float) -> Any:
        vm, mr = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange"); vm.operation, vm.inputs[1].default_value, mr.clamp, mr.interpolation_type = "DISTANCE", ctr, True, "SMOOTHSTEP"
        _set_many(mr, (("From Min", 0.0), ("From Max", rad), ("To Min", 1.0), ("To Max", 0.0))); _links(nt, ((obj_s, vm.inputs[0]), (vm.outputs["Value"], mr.inputs["Value"]))); return mr.outputs["Result"]
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, bsdf = mat.name.lower(), _find_principled(mat); is_lip = "lip" in low
        if bsdf is None or any(t in low for t in ("nail", "brow", "lash", "eye", "teeth", "tongue")) or (not is_lip and not any(t in low for t in (".body", ".ear", "skin"))): continue
        nt, n = mat.node_tree, mat.node_tree.nodes.new
        if not is_lip and nt.nodes.get("V4_SkinZone_Blush") is None:
            tc = n("ShaderNodeTexCoord"); tc.name, tc.object = "V4_SkinZone_TC", body; ov = tc.outputs["Object"]
            b_ms = [_dist(nt, ov, c, r) for c, r in (((0.0, -0.168, 1.608), 0.032), ((0.044, -0.138, 1.604), 0.052), ((-0.044, -0.138, 1.604), 0.052), ((0.086, -0.048, 1.625), 0.040), ((-0.086, -0.048, 1.625), 0.040))]
            b_acc = b_ms[0]
            for bm_s in b_ms[1:]: mx = n("ShaderNodeMath"); mx.operation = "MAXIMUM"; _links(nt, ((b_acc, mx.inputs[0]), (bm_s, mx.inputs[1]))); b_acc = mx.outputs["Value"]
            o_mx = n("ShaderNodeMath"); o_mx.operation = "MAXIMUM"; _links(nt, ((_dist(nt, ov, (0.0, -0.140, 1.686), 0.064), o_mx.inputs[0]), (_dist(nt, ov, (0.0, -0.125, 1.548), 0.070), o_mx.inputs[1])))
            bc = bsdf.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else None
            if bc.is_linked: nt.links.remove(bc.links[0])
            m_bl, m_ol, m_fr, sc_b, sc_o, nf, nfm = (n(k) for k in ("ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
            for nd, nm in ((m_bl, "V4_SkinZone_Blush"), (m_ol, "V4_SkinZone_Olive"), (m_fr, "V4_SkinZone_Freckle")): nd.name, nd.data_type, nd.blend_type, nd.clamp_factor = nm, "RGBA", "MULTIPLY", True
            sc_b.operation = sc_o.operation = "MULTIPLY"; sc_b.inputs[1].default_value, sc_o.inputs[1].default_value, nfm.clamp = 0.08, 0.05, True
            m_bl.inputs[7].default_value, m_ol.inputs[7].default_value, m_fr.inputs[0].default_value = (1.0, 0.84, 0.80, 1.0), (0.94, 0.99, 0.93, 1.0), 0.04
            _set_many(nf, (("Scale", 240.0), ("Detail", 8.0), ("Roughness", 0.68))); _set_many(nfm, (("To Min", 0.86), ("To Max", 1.04)))
            if src_c is not None: nt.links.new(src_c, m_bl.inputs[6])
            else: m_bl.inputs[6].default_value = tuple(bc.default_value)
            _links(nt, ((b_acc, sc_b.inputs[0]), (o_mx.outputs["Value"], sc_o.inputs[0]), (ov, nf.inputs["Vector"]), (nf.outputs["Fac"], nfm.inputs["Value"]), (sc_b.outputs["Value"], m_bl.inputs[0]), (m_bl.outputs[2], m_ol.inputs[6]), (sc_o.outputs["Value"], m_ol.inputs[0]), (m_ol.outputs[2], m_fr.inputs[6]), (nfm.outputs["Result"], m_fr.inputs[7]), (m_fr.outputs[2], bc)))
            np1, np2, npm, bmp = (n(k) for k in ("ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
            _set_many(np1, (("Scale", 420.0), ("Detail", 6.0))); _set_many(np2, (("Scale", 140.0), ("Detail", 5.0))); npm.data_type, npm.inputs[0].default_value, bmp.name = "FLOAT", 0.40, "V4_SkinPore_Bump"
            _set_many(bmp, (("Strength", 0.16), ("Distance", 0.00028))); _links(nt, ((ov, np1.inputs["Vector"]), (ov, np2.inputs["Vector"]), (np1.outputs["Fac"], npm.inputs[2]), (np2.outputs["Fac"], npm.inputs[3]), (npm.outputs[0], bmp.inputs["Height"])))
            if bsdf.inputs["Normal"].is_linked: prev_n = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(prev_n, bmp.inputs["Normal"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if not is_lip:
            _unlink_set(nt, bsdf, "Subsurface Scale", 0.008)
            _set_many(bsdf, (("Subsurface Weight", 0.24), ("Subsurface Radius", (1.0, 0.36, 0.18)), ("Specular IOR Level", 0.38), ("IOR", 1.38), ("Sheen Weight", 0.12), ("Sheen Roughness", 0.58), ("Sheen Tint", (1.0, 0.92, 0.84, 1.0))))
            if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
            otc = nt.nodes.get("V4_SkinZone_TC") or n("ShaderNodeTexCoord"); ov = otc.outputs["Object"]
            on, omr, otz = nt.nodes.get("V4_SkinOil_Noise") or n("ShaderNodeTexNoise"), nt.nodes.get("V4_SkinOil_MR") or n("ShaderNodeMapRange"), nt.nodes.get("V4_SkinOil_TZ") or n("ShaderNodeMath")
            on.name, omr.name, otz.name, omr.clamp, otz.operation = "V4_SkinOil_Noise", "V4_SkinOil_MR", "V4_SkinOil_TZ", True, "SUBTRACT"
            _set_many(on, (("Scale", 26.0), ("Detail", 5.0))); _set_many(omr, (("To Min", 0.22 if drenched else 0.36), ("To Max", 0.38 if drenched else 0.52)))
            if (tz_m := nt.nodes.get("V4_SkinOil_TZMask")) is None: tz_m = n("ShaderNodeMath"); tz_m.name, tz_m.operation, tz_m.inputs[1].default_value = "V4_SkinOil_TZMask", "MULTIPLY", 0.28; nt.links.new(_dist(nt, ov, (0.0, -0.158, 1.648), 0.068), tz_m.inputs[0])
            [nt.links.remove(lk) for lk in list(bsdf.inputs["Roughness"].links)]
            _links(nt, ((ov, on.inputs["Vector"]), (on.outputs["Fac"], otz.inputs[0]), (tz_m.outputs["Value"], otz.inputs[1]), (otz.outputs["Value"], omr.inputs["Value"]), (omr.outputs["Result"], bsdf.inputs["Roughness"])))
        _unlink_set(nt, bsdf, "Coat Weight", 0.34 if drenched else 0.0); _unlink_set(nt, bsdf, "Coat Roughness", 0.16 if drenched else 0.28); st["skin_mats"] += 1
    [setattr(ob, "visible_shadow", False) for ob in [eyes, hero["lashes"], hero["brows"]] + tears + [o for o in hero["objects"] if any(t in o.name.lower() for t in _NO_SHADOW_TOK)] if ob is not None and hasattr(ob, "visible_shadow")]
    eye_mats = {m for m in bpy.data.materials if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes))} | ({m for m in eyes.data.materials if m and m.node_tree} if (eyes and eyes.data) else set())
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            _set_many(nd, (("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("Clearcoat", 0.0)))
            if nd.node_tree is not None and (lw := nd.node_tree.nodes.get("Hero_Cornea_LW")) is not None and (bs := lw.inputs.get("Blend")) is not None and not bs.is_linked and float(bs.default_value) > 0.052:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                nd.node_tree.nodes["Hero_Cornea_LW"].inputs["Blend"].default_value = 0.052
            st["eye_mats"] += 1
    col = _target_col(scene, rig or body)
    if drenched: st["droplets"] = len(_spawn_drenched_droplets(col, rig, body, hero["shirt"]))
    if scene is not None and (cl := _ensure_eye_catchlight(col, (rig.matrix_world @ Vector((0.0, -0.142, 1.642))) if rig else Vector((0.0, -0.142, 1.642)), [eyes] + tears, 1.0)) is not None: st["catchlight"] = cl.name
    return st

def lock_v4_cuda_safe_espresso_hair(scene: Any, hair_objs: Any, wet: bool = False) -> dict[str, int]:
    """Enforce Cycles 5.3 OptiX CUDA-safe HUANG MELANIN hair + luminous espresso strand breakup & radius >= 1.2e-5."""
    if scene is not None and (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "THICK"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    objs = ([o for o in _resolve_hero(hair_objs)["objects"] if o.type == "CURVES"] if isinstance(hair_objs, dict) else ([o for o in bpy.data.objects if o.type == "CURVES"] if hair_objs is None else ([hair_objs] if isinstance(hair_objs, bpy.types.Object) else [o for o in hair_objs if isinstance(o, bpy.types.Object)])))
    clamped, mats_done, seen = 0, 0, set()
    for ob in objs:
        if "babyhair" in ob.name.lower() or "baby_hair" in ob.name.lower(): ob.hide_viewport = ob.hide_render = False
        if ob.type == "CURVES" and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", np.maximum(rad, np.float32(1.2e-5))); ob.data.update_tag(); clamped += 1
        for mat in (ob.data.materials if getattr(ob, "data", None) else ()):
            if mat is None or mat.name in seen: continue
            seen.add(mat.name); mat.use_nodes = True; nt, is_lash = mat.node_tree, ("lash" in mat.name.lower()); nt.nodes.clear(); n = nt.nodes.new
            out, hp, hi, diff, msh, mr_m, mr_r, cmx = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfHairPrincipled", "ShaderNodeHairInfo", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMix"))
            hp.model, hp.parametrization, mr_m.clamp, mr_r.clamp, cmx.data_type, cmx.clamp_factor = "HUANG", "MELANIN", True, True, "RGBA", True
            _set_many(mr_m, (("To Min", 0.95 if is_lash else (0.86 if wet else 0.72)), ("To Max", 0.99 if is_lash else (0.92 if wet else 0.82))))
            _set_many(mr_r, (("To Min", 0.28 if is_lash else (0.18 if wet else 0.26)), ("To Max", 0.36 if is_lash else (0.24 if wet else 0.34))))
            _set_many(hp, (("Radial Roughness", 0.18 if wet else 0.28), ("Coat", 0.0), ("Reflection", 0.30), ("Secondary Reflection", 0.28), ("Transmission", 0.18), ("Melanin Redness", 0.14), ("IOR", 1.48), ("Offset", 0.045), ("Random Roughness", 0.22)))
            cmx.inputs[6].default_value = (0.006, 0.004, 0.002, 1.0) if is_lash else ((0.022, 0.013, 0.007, 1.0) if wet else (0.032, 0.019, 0.010, 1.0))
            cmx.inputs[7].default_value = (0.012, 0.007, 0.004, 1.0) if is_lash else ((0.038, 0.022, 0.012, 1.0) if wet else (0.058, 0.034, 0.019, 1.0))
            msh.inputs[0].default_value = 0.52 if is_lash else (0.18 if wet else 0.20)
            lks = [(hi.outputs["Random"], mr_m.inputs["Value"]), (mr_m.outputs["Result"], hp.inputs["Melanin"]), (hi.outputs["Random"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], hp.inputs["Roughness"]), (hi.outputs["Random"], cmx.inputs[0]), (cmx.outputs[2], diff.inputs["Color"]), (hp.outputs["BSDF"], msh.inputs[1]), (diff.outputs["BSDF"], msh.inputs[2]), (msh.outputs["Shader"], out.inputs["Surface"])]
            if (rnd_in := hp.inputs.get("Random")) is not None: lks.append((hi.outputs["Random"], rnd_in))
            _links(nt, lks); mats_done += 1
    if (sc_m := bpy.data.materials.get("Mat_Goyal_ScalpCap")) is not None and (sb := _find_principled(sc_m)) is not None: _unlink_set(sc_m.node_tree, sb, "Base Color", (0.012, 0.006, 0.003, 1.0)); _unlink_set(sc_m.node_tree, sb, "Roughness", 0.94)
    return {"curves_clamped": clamped, "hair_mats_locked": mats_done}

def _build_fabric_mat(mat: Any, obj: Any, base_rgb: tuple[float, float, float], acc_rgb: tuple[float, float, float], pat: str, rough: float, sheen: float, wet: bool) -> None:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, ao, aom, w1, w2, ns, mf, mf2, bmp, cmix = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeMix"))
    if obj is not None: tc.object = obj
    ov = tc.outputs["Object"]; w1.wave_type = w2.wave_type = "BANDS"; w1.bands_direction, w2.bands_direction = ("X" if pat in ("plaid", "ripstop") else "DIAGONAL"), "Z"
    sc1 = 165.0 if pat == "ripstop" else (240.0 if pat in ("denim", "weave", "vest") else 180.0)
    _set_many(w1, (("Scale", sc1), ("Distortion", 1.4), ("Detail", 3.0))); _set_many(w2, (("Scale", sc1 * 0.92), ("Distortion", 1.2), ("Detail", 3.0))); _set_many(ns, (("Scale", 65.0), ("Detail", 6.0), ("Roughness", 0.65)))
    mf.data_type, mf.inputs[0].default_value, mf2.data_type, mf2.inputs[0].default_value, cmix.data_type, cmix.clamp_factor = "FLOAT", 0.48, "FLOAT", 0.30, "RGBA", True; cmix.inputs[6].default_value, cmix.inputs[7].default_value = (*base_rgb, 1.0), (*acc_rgb, 1.0)
    _set_many(bmp, (("Strength", 0.44 if pat in ("denim", "plaid", "ripstop") else 0.36), ("Distance", 0.0020)))
    _links(nt, ((ov, w1.inputs["Vector"]), (ov, w2.inputs["Vector"]), (ov, ns.inputs["Vector"]), (w1.outputs["Fac"], mf.inputs[2]), (w2.outputs["Fac"], mf.inputs[3]), (mf.outputs[0], mf2.inputs[2]), (ns.outputs["Fac"], mf2.inputs[3]), (mf2.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])))
    if pat == "plaid":
        px, pz, pm = n("ShaderNodeTexWave"), n("ShaderNodeTexWave"), n("ShaderNodeMath"); px.bands_direction, pz.bands_direction, pm.operation = "X", "Z", "MAXIMUM"; px.inputs["Scale"].default_value = pz.inputs["Scale"].default_value = 18.0
        _links(nt, ((ov, px.inputs["Vector"]), (ov, pz.inputs["Vector"]), (px.outputs["Fac"], pm.inputs[0]), (pz.outputs["Fac"], pm.inputs[1]), (pm.outputs["Value"], cmix.inputs[0])))
    elif pat in ("bowling", "vest"):
        sep, ax, mr = n("ShaderNodeSeparateXYZ"), n("ShaderNodeMath"), n("ShaderNodeMapRange"); ax.operation, mr.clamp = "ABSOLUTE", True; _links(nt, ((ov, sep.inputs["Vector"]), (sep.outputs["X"], ax.inputs[0]), (mr.outputs["Result"], cmix.inputs[0])))
        if pat == "bowling":
            d1, a2 = n("ShaderNodeMath"), n("ShaderNodeMath"); d1.operation, d1.inputs[1].default_value, a2.operation = "SUBTRACT", 0.088, "ABSOLUTE"
            _set_many(mr, (("From Min", 0.011), ("From Max", 0.014), ("To Min", 1.0), ("To Max", 0.0))); _links(nt, ((ax.outputs["Value"], d1.inputs[0]), (d1.outputs["Value"], a2.inputs[0]), (a2.outputs["Value"], mr.inputs["Value"])))
        else: _set_many(mr, (("From Min", 0.172), ("From Max", 0.188))); nt.links.new(ax.outputs["Value"], mr.inputs["Value"])
    else: mr = n("ShaderNodeMapRange"); mr.clamp = True; _set_many(mr, (("To Min", 0.08 if pat in ("heather", "fleece", "denim") else 0.04), ("To Max", 0.34 if pat in ("heather", "fleece", "denim") else 0.22))); _links(nt, ((ns.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], cmix.inputs[0])))
    ao.samples, ao.inputs["Distance"].default_value, aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value = 8, 0.14, "RGBA", "MULTIPLY", True, 0.56
    _links(nt, ((cmix.outputs[2], aom.inputs[6]), (ao.outputs["AO"], aom.inputs[7]))); col_out: Any = aom.outputs[2]
    stint = tuple(min(1.0, c * 1.45 + 0.02) for c in base_rgb) + (1.0,)
    _set_many(bsdf, (("Roughness", rough), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.08), ("Sheen Roughness", 0.72), ("Sheen Tint", stint)))
    if wet:
        wn, wm, wc, wr, wcw = (n(k) for k in ("ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMath"))
        _set_many(wn, (("Scale", 6.2), ("Detail", 5.0))); wm.clamp, wm.interpolation_type = True, "SMOOTHSTEP"; _set_many(wm, (("From Min", 0.44), ("From Max", 0.62)))
        wc.data_type, wc.blend_type, wc.clamp_factor, wc.inputs[7].default_value, wr.data_type, wr.clamp_factor, wr.inputs[2].default_value, wr.inputs[3].default_value = "RGBA", "MULTIPLY", True, (0.34, 0.30, 0.26, 1.0), "FLOAT", True, rough, 0.36
        wcw.operation, wcw.inputs[1].default_value = "MULTIPLY", 0.35; _set_many(bsdf, (("Coat Roughness", 0.14),))
        _links(nt, ((ov, wn.inputs["Vector"]), (wn.outputs["Fac"], wm.inputs["Value"]), (wm.outputs["Result"], wc.inputs[0]), (col_out, wc.inputs[6]), (wm.outputs["Result"], wr.inputs[0]), (wr.outputs[0], bsdf.inputs["Roughness"]), (wm.outputs["Result"], wcw.inputs[0]), (wcw.outputs["Value"], bsdf.inputs["Coat Weight"]))); col_out = wc.outputs[2]
    geo, bf, msh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader")
    _set_many(bf, (("Base Color", tuple(c * 0.78 for c in base_rgb) + (1.0,)), ("Roughness", 0.92), ("Specular IOR Level", 0.02)))
    _links(nt, ((col_out, bsdf.inputs["Base Color"]), (geo.outputs["Backfacing"], msh.inputs[0]), (bsdf.outputs["BSDF"], msh.inputs[1]), (bf.outputs["BSDF"], msh.inputs[2]), (msh.outputs["Shader"], out.inputs["Surface"])))
def _spawn_wardrobe_accessories(col: Any, rig: Any, glasses: str | None, ear_def: bool, tac_vest: bool, hoodie: bool, watch: bool) -> list[str]:
    """Purge any legacy V4_Acc_* procedural bmesh props (ZERO-BOXY-BMESH LAW) and return empty list."""
    _ = (col, rig, glasses, ear_def, tac_vest, hoodie, watch)
    [bpy.data.objects.remove(ob, do_unlink=True) for ob in list(bpy.data.objects) if ob.name.startswith(_V4_ACC_PREFIX)]
    return []

def apply_v4_wardrobe_variety(scene: Any, hero_objs: Any, style: str = "sleep_henley", drenched: bool = False) -> dict[str, Any]:
    """Differentiate hero wardrobe across 9 rich dark-cinema woven/plaid/stripe/denim fabric styles + pocket toggle."""
    hero = _resolve_hero(hero_objs); s_rgb, a_rgb, t_rgb, pat, rgh, shn, show_p, g_tint, ear_d, t_vest, hoodie, watch = _WARDROBE_STYLES.get(style, _WARDROBE_STYLES["sleep_henley"]); is_wet = bool(drenched or style == "patio_drenched")
    [(setattr(ob, "hide_viewport", True), setattr(ob, "hide_render", True)) for ob in hero["objects"] if ob.type != "CURVES" and any(t in ob.name.lower() for t in _LEGACY_HIDE)]
    if hero["pockets"] is not None: hero["pockets"].hide_viewport = hero["pockets"].hide_render = not show_p
    if (shirt := hero["shirt"]) is not None and shirt.data and len(shirt.data.materials): _build_fabric_mat(shirt.data.materials[0], shirt, s_rgb, a_rgb, pat, rgh, shn, is_wet)
    if (jeans := hero["jeans"]) is not None and jeans.data and len(jeans.data.materials): _build_fabric_mat(jeans.data.materials[0], jeans, t_rgb, tuple(c * 1.28 for c in t_rgb), "denim", 0.88, 0.42, is_wet)
    return {"style": style, "drenched": is_wet, "pockets_visible": show_p, "accessories": _spawn_wardrobe_accessories(_target_col(scene, hero["rig"] or shirt), hero["rig"], g_tint, ear_d, t_vest, hoodie, watch)}

def apply_v4_rembrandt_face_lighting(scene: Any, head_world_pos: tuple[float, float, float], key_side: int = 1, warm_temp: tuple[float, float, float] = (1.0, 0.88, 0.74), rim_rgb: tuple[float, float, float] = (0.45, 0.72, 1.0), char_objs: Any = None, frame_start: int = 1, frame_end: int = 1500) -> dict[str, Any]:
    """Install subtle Beat-6 cinema sculpting polish (16W Key / 0W Fill / 22W hair-shoulder Rim + deduped catchlight)."""
    hero = _resolve_hero(char_objs); col, hp, sd = _target_col(scene, hero["rig"]), Vector(head_world_pos), (1.0 if int(key_side) >= 0 else -1.0)
    f0, f1, sf_end = max(1, int(frame_start)), max(int(frame_start), int(frame_end)), int(getattr(scene, "frame_end", frame_end)) if scene is not None else int(frame_end)
    def _area(name: str, off: tuple[float, float, float], rgb: tuple[float, float, float], e: float, sx: float, sy: float, spread: float, spec: float, vis_glossy: bool = False) -> Any:
        if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(name, "AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, rgb, e
        if hasattr(ld, "spread"): ld.spread = math.radians(spread)
        if hasattr(ld, "specular_factor"): ld.specular_factor = spec
        ob = bpy.data.objects.new(name, ld); col.objects.link(ob); pos = hp + Vector(off); ob.location, ob.rotation_euler = pos, (hp - pos).to_track_quat("-Z", "Y").to_euler("XYZ"); ob.visible_camera, ob.visible_glossy, ob.visible_transmission = False, vis_glossy, False
        if f0 > 1 or f1 < sf_end:
            [(setattr(ld, "energy", float(val)), ld.keyframe_insert("energy", frame=int(fr))) for fr, val in ((1, 0.0 if f0 > 1 else e), (max(1, f0 - 1), 0.0 if f0 > 1 else e), (f0, e), (f1, e), (min(sf_end, f1 + 1), 0.0 if f1 < sf_end else e))]; SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
        return ob
    kl, fl, rl = _area("V4_Rembrandt_Key", (sd * 0.92, -0.92, 0.68), warm_temp, 16.0, 0.68, 0.92, 62.0, 0.22, False), _area("V4_Rembrandt_Fill", (-sd * 1.18, -0.82, 0.14), (0.72, 0.84, 1.0), 0.0, 1.15, 1.15, 88.0, 0.0, False), _area("V4_Rembrandt_Rim", (-sd * 0.82, 0.96, 0.56), rim_rgb, 22.0, 0.44, 0.88, 48.0, 0.32, True)
    cl = _ensure_eye_catchlight(col, hp + Vector((0.0, -0.095, 0.0)), [hero["eyes"]] + hero["tear_meniscus"], key_side=sd)
    return {"key": kl.name, "fill": fl.name, "rim": rl.name, "catchlight": cl.name if cl is not None else "", "ratio": "sculpt_16_0_22"}

def add_v4_living_micro_motion(armature_obj: Any, start_frame: int, end_frame: int, breath_amp: float = 1.0, intensity: float = 1.0, seed: int = 42) -> dict[str, int]:
    """Layer additive 0.28Hz breathing, clavicle lift, head micro-drift, eye saccades & 3f/5f double-blinks (Blender 5.3)."""
    if armature_obj is None or armature_obj.type != "ARMATURE": return {"bones_animated": 0, "blinks": 0}
    rng, f0, f1 = random.Random(int(seed)), max(1, int(start_frame)), max(int(start_frame) + 1, int(end_frame))
    fps = float(getattr(getattr(bpy.context, "scene", None), "render", None).fps if getattr(bpy.context, "scene", None) else 60) or 60.0
    p0, p1, p2, p3 = (rng.uniform(0.0, 6.283) for _ in range(4)); ad = getattr(armature_obj, "animation_data", None)
    fc_map = {(fc.data_path, fc.array_index): fc for fc in (SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if (ad and ad.action) else [])}
    sacc: list[tuple[int, float, float]] = [(f0, 0.0, 0.0)]; cf = f0 + rng.randint(42, 95)
    while cf < f1 - 12: sacc.append((cf, rng.uniform(-1.9, 1.9) * intensity, rng.uniform(-0.9, 0.9) * intensity)); cf += rng.randint(48, 110)
    def _delta(bn: str, fr: int) -> tuple[float, float, float]:
        t = (fr - f0) / fps; ph = 2.0 * math.pi * 0.28 * t + p0; br = (0.55 * math.sin(ph) - 0.14 * math.sin(2.0 * ph) + 0.08 * math.sin(0.61 * ph)) * breath_amp
        if bn == "spine02": return (-0.85 * br, 0.18 * math.sin(0.53 * t + p1) * intensity, 0.0)
        if bn == "spine01": return (-1.15 * br, 0.22 * math.sin(0.41 * t + p2) * intensity, 0.28 * math.sin(0.31 * t + p3) * intensity)
        if bn == "clavicle.L": return (0.0, -0.95 * br, 0.35 * br)
        if bn == "clavicle.R": return (0.0, 0.90 * (br + 0.08 * math.sin(ph + 0.25) * breath_amp), -0.32 * br)
        if bn == "neck01": return (0.48 * br, 0.42 * math.sin(0.47 * t + p1) * intensity, 0.55 * math.sin(0.29 * t + p2) * intensity)
        if bn == "head": return (0.78 * math.sin(0.23 * t + p2) * intensity + 0.28 * br, 0.58 * math.sin(0.37 * t + p3) * intensity, 1.05 * math.sin(0.17 * t + p1) * intensity)
        py = pp = 0.0
        for sf, sy, sp in sacc:
            if fr < sf: break
            u = SA.smootherstep(0.0, 3.0, float(fr - sf)); py, pp = SA.lerp(py, sy, u), SA.lerp(pp, sp, u)
        return (pp, 0.0, py)
    targets = [bn for bn in ("spine02", "spine01", "clavicle.L", "clavicle.R", "neck01", "head", "eye.L", "eye.R") if bn in armature_obj.pose.bones]
    for bn in targets:
        pb, mr, dp_q = armature_obj.pose.bones[bn], armature_obj.data.bones[bn].matrix_local.to_3x3(), f'pose.bones["{bn}"].rotation_quaternion'
        ex = {int(round(kp.co.x)) for i in range(4) if (fc := fc_map.get((dp_q, i))) for kp in fc.keyframe_points if f0 <= kp.co.x <= f1}
        s_fs = sorted(set(range(f0, f1 + 1, 6)) | ex | {f0, f1} | ({sf + d for sf, _, _ in sacc for d in (-1, 0, 3) if f0 <= sf + d <= f1} if bn.startswith("eye.") else set()))
        base_q = [Quaternion(tuple(fc_map[(dp_q, i)].evaluate(fr) if (dp_q, i) in fc_map else pb.rotation_quaternion[i] for i in range(4))).normalized() for fr in s_fs]
        pb.rotation_mode, prev_q = "QUATERNION", None
        for fr, qb in zip(s_fs, base_q):
            rx, ry, rz = _delta(bn, fr); qd = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(); qn = (qb @ qd).normalized()
            if prev_q is not None and prev_q.dot(qn) < 0.0: qn = -qn
            prev_q, pb.rotation_quaternion = qn.copy(), qn; pb.keyframe_insert("rotation_quaternion", frame=int(fr))
    SA.set_fcurve_interp(armature_obj, "BEZIER", handle_type="AUTO_CLAMPED")
    body = next((o for o in armature_obj.children_recursive if o.type == "MESH" and o.data.shape_keys and "FACS_Blink_Both" in o.data.shape_keys.key_blocks), None); blinks = 0
    if body is not None:
        sk = body.data.shape_keys; kb = sk.key_blocks["FACS_Blink_Both"]; sad = getattr(sk, "animation_data", None)
        bfc = next((fc for fc in (SA.iter_action_fcurves(sad.action, getattr(sad, "action_slot", None)) if (sad and sad.action) else []) if fc.data_path == 'key_blocks["FACS_Blink_Both"].value'), None)
        bf = f0 + rng.randint(72, 138)
        while bf < f1 - 24:
            if bfc is None or bfc.evaluate(bf) < 0.15:
                seq = [(bf - 1, 0.0), (bf + 2, 0.96), (bf + 3, 0.96), (bf + 8, 0.0)] + ([(bf + 11, 0.0), (bf + 14, 0.78), (bf + 15, 0.78), (bf + 20, 0.0)] if (rng.random() < 0.22 and bf + 22 < f1) else [])
                [(setattr(kb, "value", float(val)), kb.keyframe_insert("value", frame=int(fr))) for fr, val in seq]; blinks += 1
            bf += rng.randint(150, 260)
        SA.set_fcurve_interp(sk, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"bones_animated": len(targets), "blinks": blinks}
