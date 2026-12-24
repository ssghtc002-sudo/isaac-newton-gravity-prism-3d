"""Landmark-anchored high-res anatomical hero sculpting for Goyal S Mo master rig (Blender 5.3)."""
from __future__ import annotations

import math

import bpy
import numpy as np

_PRIMARY_LANDMARKS = (
    "head", "jaw", "eye.L", "eye.R", "oris06.L", "oris06.R",
    "oris02", "oris06", "oculi01.L", "levator02.L", "special04",
)


def _bone_in_body(rig, body, name: str, tail: bool = False) -> np.ndarray | None:
    bone = rig.data.bones.get(name)
    if bone is None:
        return None
    v = (body.matrix_world.inverted() @ rig.matrix_world) @ (bone.tail_local if tail else bone.head_local)
    return np.array([v.x, v.y, v.z], dtype=np.float64)


def _extract_landmarks(body, rig) -> dict[str, list[float]]:
    lm: dict[str, np.ndarray] = {}
    for name in _PRIMARY_LANDMARKS:
        p = _bone_in_body(rig, body, name)
        if p is not None:
            lm[name] = p
    for name, tail in (
        ("special03", True), ("oris05", True), ("oris06.L", True), ("risorius02.L", True),
        ("neck01", False), ("neck02", False), ("neck03", False), ("oculi02.L", False),
    ):
        p = _bone_in_body(rig, body, name, tail=tail)
        if p is not None:
            lm[f"{name}_tail" if tail else name] = p
    return {k: [round(float(c), 5) for c in v] for k, v in lm.items()}


def _bake_shapekeys_and_subdivide(body, rig) -> None:
    saved_pose = rig.data.pose_position
    rig.data.pose_position = "REST"
    saved_mods = [(m.name, m.show_viewport, m.show_render) for m in body.modifiers]
    for m in body.modifiers:
        m.show_viewport = False

    bpy.context.view_layer.update()
    if body.data.shape_keys is not None:
        dg = bpy.context.evaluated_depsgraph_get()
        ev_obj = body.evaluated_get(dg)
        ev_mesh = ev_obj.to_mesh()
        baked = np.empty(len(ev_mesh.vertices) * 3, dtype=np.float32)
        ev_mesh.vertices.foreach_get("co", baked)
        ev_obj.to_mesh_clear()
        body.shape_key_clear()
        body.data.vertices.foreach_set("co", baked)
        body.data.update()

    was_hidden, was_hide = body.hide_viewport, body.hide_get()
    body.hide_viewport = False
    body.hide_set(False)
    mod = body.modifiers.new("Hero_Subsurf", "SUBSURF")
    mod.subdivision_type = "CATMULL_CLARK"
    mod.levels, mod.render_levels = 1, 1
    mod.uv_smooth, mod.boundary_smooth = "PRESERVE_BOUNDARIES", "ALL"

    override = {
        "object": body, "active_object": body,
        "selected_objects": [body], "selected_editable_objects": [body],
    }
    with bpy.context.temp_override(**override):
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)

    body.hide_viewport = was_hidden
    body.hide_set(was_hide)
    for name, sv, sr in saved_mods:
        m = body.modifiers.get(name)
        if m is not None:
            m.show_viewport, m.show_render = sv, sr
    rig.data.pose_position = saved_pose
    bpy.context.view_layer.update()


def _set_smooth_shading(obj) -> None:
    if obj is None or obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", np.ones(len(obj.data.polygons), dtype=bool))
    obj.data.update()


def _vertex_masks(body, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    vg_body = body.vertex_groups.get("body")
    if vg_body is not None:
        in_body = np.zeros(n, dtype=bool)
        bg_i = vg_body.index
        for v in body.data.vertices:
            for g in v.groups:
                if g.group == bg_i and g.weight > 0.5:
                    in_body[v.index] = True
                    break
    else:
        in_body = np.ones(n, dtype=bool)

    lip_mask = np.zeros(n, dtype=bool)
    ear_mask = np.zeros(n, dtype=bool)
    lip_idx = {i for i, m in enumerate(body.data.materials) if m and "lip" in m.name.lower()}
    ear_idx = {i for i, m in enumerate(body.data.materials) if m and "ear" in m.name.lower()}
    if lip_idx or ear_idx:
        for poly in body.data.polygons:
            if poly.material_index in lip_idx:
                for vi in poly.vertices:
                    lip_mask[vi] = True
            elif poly.material_index in ear_idx:
                for vi in poly.vertices:
                    ear_mask[vi] = True
    return in_body, lip_mask, ear_mask


def _gauss(val: np.ndarray, center: float | np.ndarray, sigma: float) -> np.ndarray:
    d = (val - center) / sigma
    return np.exp(-0.5 * d * d)


def _sstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _fgate(y: np.ndarray, y_back: float, y_front: float) -> np.ndarray:
    return _sstep(-y_back, -y_front, -y)


def _band(x: np.ndarray, lo0: float, lo1: float, hi0: float, hi1: float) -> np.ndarray:
    return _sstep(lo0, lo1, x) * (1.0 - _sstep(hi0, hi1, x))


def _seg_dist(px: np.ndarray, pz: np.ndarray, x0: float, z0: float, x1: float, z1: float):
    vx, vz = x1 - x0, z1 - z0
    t = np.clip(((px - x0) * vx + (pz - z0) * vz) / max(vx * vx + vz * vz, 1e-10), 0.0, 1.0)
    return np.hypot(px - (x0 + t * vx), pz - (z0 + t * vz)), t


def _sculpt_face_vertices(body, lm: dict[str, list[float]]) -> tuple[float, float, int]:
    _set_smooth_shading(body)
    mesh = body.data
    n = len(mesh.vertices)
    raw, nrm_raw = np.empty(n * 3, dtype=np.float64), np.empty(n * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", raw)
    mesh.vertices.foreach_get("normal", nrm_raw)
    pts, nrm = raw.reshape(-1, 3), nrm_raw.reshape(-1, 3)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    in_body, lip_mask, ear_mask = _vertex_masks(body, n)

    eye_l = np.array(lm.get("eye.L", [0.0294, -0.1298, 1.6422]))
    oculi = np.array(lm.get("oculi01.L", [0.0344, -0.1524, 1.6630]))
    lev2 = np.array(lm.get("levator02.L", [0.0030, -0.1639, 1.6225]))
    oris6 = np.array(lm.get("oris06", [0.0, -0.1604, 1.5890]))
    oris5_t = np.array(lm.get("oris05_tail", [0.0, -0.1621, 1.5760]))
    oris2 = np.array(lm.get("oris02", [0.0, -0.1427, 1.5439]))
    spec4 = np.array(lm.get("special04", [0.0, -0.1209, 1.5219]))
    nose_tip = np.array(lm.get("special03_tail", [0.0, -0.1750, 1.6060]))
    neck2 = np.array(lm.get("neck02", [0.0, -0.0198, 1.5268]))
    ris2 = np.array(lm.get("risorius02.L_tail", [0.0473, -0.1329, 1.6024]))

    ex, ez = float(abs(eye_l[0])), float(eye_l[2])
    my, mz = float(oris5_t[1]), float(oris5_t[2]) - 0.004
    mw = max(float(abs(lm.get("oris06.L_tail", [0.024, my, mz])[0])) + 0.012, 0.024)
    nt_z, chin_z, brow_z = float(nose_tip[2]), float(spec4[2]) + 0.014, float(oculi[2]) + 0.001

    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    ax, sx = np.abs(x), np.tanh(x / 0.0025)
    head_mask = in_body & (z > float(neck2[2]) - 0.085)
    oral_cav = (ax < 0.038) & (z > mz - 0.024) & (z < mz + 0.026) & (y > my + 0.014)
    outer_head = head_mask & (~oral_cav)
    front_face = outer_head & (y < -0.045)
    ff = front_face.astype(np.float64)

    # Watertight eyelid margin guard (0.0 within 3.4 mm of upper/lower lid slit)
    slit_z = ez - 0.0018 + 0.0028 * np.cos(np.clip((ax - ex) / 0.016, -1.0, 1.0) * math.pi * 0.5)
    slit_dist = np.hypot(np.maximum(np.abs(ax - ex) - 0.0145, 0.0), z - slit_z)
    eyelid_guard = 1.0 - _fgate(y, -0.124, -0.134) * (1.0 - _sstep(0.0034, 0.0062, slit_dist))
    eye_safe = ff * eyelid_guard
    disp = np.zeros_like(pts)

    # (a) Supraorbital brow ridge, glabella indent & temporal plane
    brow_arch = brow_z + 0.0026 * np.cos(np.clip((ax - (ex + 0.002)) / 0.024, -1.0, 1.0) * math.pi * 0.5)
    w_brow = eye_safe * _gauss(z, brow_arch, 0.0078) * _band(ax, 0.006, 0.016, 0.048, 0.062) * _fgate(y, -0.118, -0.132)
    disp[:, 1] -= 0.0017 * w_brow
    disp[:, 0] += 0.00035 * sx * w_brow
    disp[:, 1] += 0.0008 * eye_safe * _gauss(ax, 0.0, 0.0085) * _gauss(z, ez + 0.0155, 0.0075) * _fgate(y, -0.138, -0.148)
    disp[:, 0] -= 0.00065 * sx * ff * _gauss(ax, 0.068, 0.011) * _gauss(z, ez + 0.022, 0.018) * _gauss(y, -0.110, 0.022)

    # (b) Zygomatic cheekbones & subtle sub-malar hollow
    w_cheek = eye_safe * _gauss(ax, 0.052, 0.0135) * _gauss(z, float(ris2[2]) + 0.014, 0.0115) * _fgate(y, -0.072, -0.105)
    disp[:, 0] += 0.0012 * sx * w_cheek
    disp[:, 1] -= 0.0013 * w_cheek
    w_subm = ff * _gauss(ax, 0.050, 0.012) * _gauss(z, mz + 0.010, 0.013) * _fgate(y, -0.062, -0.095) * _sstep(0.032, 0.044, ax)
    disp[:, 0] -= 0.00105 * sx * w_subm
    disp[:, 1] += 0.00055 * w_subm

    # (c) Masculine jawline, gonial angle, sculpted chin & subtle dimple
    w_gon = outer_head * _gauss(ax, 0.055, 0.011) * _gauss(z, chin_z + 0.024, 0.013) * _gauss(y, -0.076, 0.024)
    disp[:, 0] += 0.00145 * sx * w_gon
    disp[:, 1] -= 0.00055 * w_gon
    disp[:, 2] -= 0.00045 * w_gon
    jaw_d, jaw_t = _seg_dist(ax, z, 0.020, chin_z + 0.002, 0.054, chin_z + 0.022)
    w_jaw = outer_head * _gauss(jaw_d, 0.0, 0.0075) * np.sin(jaw_t * math.pi) * _fgate(y, -0.055, -0.088)
    disp[:, 0] += 0.00085 * sx * w_jaw
    disp[:, 1] -= 0.00045 * w_jaw
    w_chin = ff * _gauss(ax, 0.0, 0.019) * _gauss(z, chin_z + 0.003, 0.011) * _fgate(y, -0.125, -0.142)
    disp[:, 1] -= 0.0016 * w_chin + 0.00045 * ff * _gauss(ax, 0.012, 0.006) * _gauss(z, chin_z + 0.004, 0.008) * _fgate(y, -0.130, -0.144)
    disp[:, 2] -= 0.0004 * w_chin
    disp[:, 1] += 0.00042 * ff * _gauss(ax, 0.0, 0.0038) * _gauss(z, chin_z + 0.006, 0.0052) * _fgate(y, -0.138, -0.148)
    disp[:, 1] += 0.00055 * ff * _gauss(ax, 0.0, 0.016) * _gauss(z, float(oris2[2]) + 0.010, 0.0042) * _fgate(y, -0.138, -0.148)

    # (d) Supratarsal eyelid crease & lower-lid tear trough (margin-protected)
    cr_z = ez + 0.0094 + 0.0022 * np.cos(np.clip((ax - ex) / 0.017, -1.0, 1.0) * math.pi * 0.5)
    disp[:, 1] += 0.00095 * eye_safe * _gauss(z, cr_z, 0.0026) * _band(ax, ex - 0.016, ex - 0.008, ex + 0.010, ex + 0.019) * _fgate(y, -0.128, -0.140)
    tr_z = ez - 0.0138 - 0.0032 * np.clip((ax - ex) / 0.017, -1.0, 1.0)
    disp[:, 1] += 0.0006 * eye_safe * _gauss(z, tr_z, 0.0036) * _band(ax, ex - 0.017, ex - 0.009, ex + 0.011, ex + 0.020) * _fgate(y, -0.126, -0.138)

    # (e) Nasal bridge, tip, alar wing crease & philtrum
    br_z = _band(z, nt_z + 0.004, nt_z + 0.014, float(lev2[2]) + 0.014, ez + 0.006)
    disp[:, 1] -= 0.0010 * eye_safe * _gauss(ax, 0.0, 0.0055) * br_z * _fgate(y, -0.148, -0.158)
    disp[:, 0] -= 0.00045 * sx * eye_safe * _gauss(ax, 0.0115, 0.0040) * br_z * _fgate(y, -0.144, -0.154)
    disp[:, 1] -= 0.0005 * ff * _gauss(ax, 0.0, 0.0065) * _gauss(z, nt_z - 0.002, 0.0065) * _fgate(y, -0.160, -0.170)
    al_d, al_t = _seg_dist(ax, z, 0.0135, nt_z + 0.003, 0.0185, nt_z - 0.008)
    disp[:, 1] += 0.00085 * ff * _gauss(al_d, 0.0, 0.0024) * np.sin(al_t * math.pi) * _fgate(y, -0.144, -0.154)
    w_phil = ff * _band(z, mz + 0.005, mz + 0.009, float(oris6[2]) - 0.001, nt_z - 0.006) * _fgate(y, -0.148, -0.156)
    disp[:, 1] += w_phil * (0.00065 * _gauss(ax, 0.0, 0.0030) - 0.00042 * _gauss(ax, 0.0056, 0.0026))

    # (f) Lip vermilion border & subtle organic vertical micro-creases
    lip_out = ff * (lip_mask.astype(np.float64) if lip_mask.any() else _gauss(z, mz, 0.012)) * _fgate(y, -0.140, -0.150) * _sstep(0.15, 0.45, -nrm[:, 1])
    bow_z = mz + 0.0056 + 0.0016 * np.sin(np.clip(ax / 0.011, 0.0, 1.0) * math.pi) - 0.0032 * np.clip(ax / mw, 0.0, 1.0) ** 2
    disp[:, 1] -= 0.00055 * ff * _gauss(z, bow_z, 0.0018) * (1.0 - _sstep(mw * 0.72, mw * 1.05, ax)) * _fgate(y, -0.145, -0.155)
    lvm_z = mz - 0.0074 + 0.0042 * np.clip(ax / mw, 0.0, 1.0) ** 2
    disp[:, 1] -= 0.00045 * ff * _gauss(z, lvm_z, 0.0020) * (1.0 - _sstep(mw * 0.68, mw * 1.02, ax)) * _fgate(y, -0.142, -0.153)
    slit_clr = _sstep(0.0015, 0.0038, np.abs(z - (mz - 0.0005)))
    disp[:, 1] -= 0.00024 * np.cos(2.0 * math.pi * ax / 0.0034 + 0.55 * np.sin(ax * 420.0)) * lip_out * slit_clr * (1.0 - _sstep(mw * 0.75, mw, ax))

    # (g) Natural resting nasolabial contour + gentle cheek cushion
    nl_d, nl_t = _seg_dist(ax, z, 0.0185, nt_z - 0.008, mw + 0.0085, mz - 0.003)
    nl_env = ff * np.sin(nl_t * math.pi) * _fgate(y, -0.130, -0.145)
    disp[:, 1] += 0.0007 * nl_env * _gauss(nl_d, 0.0, 0.0038)
    disp[:, 1] -= 0.00032 * nl_env * _gauss(nl_d, 0.0055, 0.0042) * _sstep(0.002, 0.006, ax - (0.0185 + nl_t * (mw - 0.010)))

    # (h) Neck sternocleidomastoid V-contour & subtle Adam's apple
    neck_env = in_body.astype(np.float64) * _band(z, 1.452, 1.472, 1.524, 1.542) * _fgate(y, -0.048, -0.072)
    scm_d, scm_t = _seg_dist(ax, z, 0.012, 1.458, 0.047, 1.532)
    w_scm = neck_env * _gauss(scm_d, 0.0, 0.0088) * np.sin(np.clip(scm_t, 0.05, 0.95) * math.pi)
    disp[:, 0] += 0.00065 * sx * w_scm
    disp[:, 1] -= 0.00095 * w_scm
    disp[:, 1] += 0.00065 * neck_env * _gauss(ax, 0.0, 0.011) * _gauss(z, 1.472, 0.011)
    disp[:, 1] -= 0.0011 * neck_env * _gauss(ax, 0.0, 0.0072) * _gauss(z, 1.498, 0.0085) * _fgate(y, -0.076, -0.090)

    # (i) Crisp ear cartilage (helix rim & concha recess)
    if ear_mask.any():
        em = (ear_mask & in_body).astype(np.float64)
        er = np.hypot((y + 0.047) / 0.014, (z - 1.624) / 0.023)
        disp += nrm * (0.00065 * em * (_gauss(er, 0.88, 0.24) - _gauss(er, 0.25, 0.28)))[:, None]

    # Safety clamp (< 4.5 mm) & finite guard
    mag = np.linalg.norm(disp, axis=1)
    disp *= np.where(mag > 0.0040, 0.0040 / np.maximum(mag, 1e-12), 1.0)[:, None]
    disp = np.where(np.isfinite(disp), disp, 0.0)
    mesh.vertices.foreach_set("co", (pts + disp).astype(np.float32).ravel())
    mesh.update()

    fmag = np.linalg.norm(disp, axis=1)
    face_m = fmag[front_face]
    return float(fmag.max() * 1000.0), float(face_m.mean() * 1000.0) if len(face_m) else 0.0, int(head_mask.sum())


def _polish_teeth_material(teeth_obj) -> None:
    if teeth_obj is None or teeth_obj.type != "MESH":
        return
    _set_smooth_shading(teeth_obj)
    for mat in teeth_obj.data.materials:
        if mat is None:
            continue
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        tex = next((nd for nd in nt.nodes if nd.type == "TEX_IMAGE"), None)
        is_gum = "gum" in mat.name.lower()
        if tex is not None and not is_gum:
            for lnk in list(bsdf.inputs["Base Color"].links):
                nt.links.remove(lnk)
            sep, sub = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeMath")
            sub.operation = "SUBTRACT"
            nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs[0], sub.inputs[0])
            nt.links.new(sep.outputs[1], sub.inputs[1])
            gum_m = nt.nodes.new("ShaderNodeMapRange")
            gum_m.clamp = True
            gum_m.inputs["From Min"].default_value, gum_m.inputs["From Max"].default_value = 0.06, 0.16
            nt.links.new(sub.outputs[0], gum_m.inputs["Value"])

            luma, ao = nt.nodes.new("ShaderNodeRGBToBW"), nt.nodes.new("ShaderNodeMapRange")
            ao.clamp = True
            ao.inputs["From Min"].default_value, ao.inputs["From Max"].default_value = 0.25, 0.65
            ao.inputs["To Min"].default_value, ao.inputs["To Max"].default_value = 0.78, 1.00
            nt.links.new(tex.outputs["Color"], luma.inputs["Color"])
            nt.links.new(luma.outputs[0], ao.inputs["Value"])

            ivory = nt.nodes.new("ShaderNodeMix")
            ivory.data_type, ivory.blend_type = "RGBA", "MULTIPLY"
            ivory.inputs[0].default_value, ivory.inputs[6].default_value = 1.0, (0.86, 0.82, 0.74, 1.0)
            nt.links.new(ao.outputs[0], ivory.inputs[7])

            cmix, rmix = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
            cmix.data_type, rmix.data_type = "RGBA", "FLOAT"
            cmix.inputs[7].default_value = (0.52, 0.21, 0.23, 1.0)
            rmix.inputs[2].default_value, rmix.inputs[3].default_value = 0.14, 0.26
            nt.links.new(gum_m.outputs[0], cmix.inputs[0])
            nt.links.new(ivory.outputs[2], cmix.inputs[6])
            nt.links.new(cmix.outputs[2], bsdf.inputs["Base Color"])
            nt.links.new(gum_m.outputs[0], rmix.inputs[0])
            nt.links.new(rmix.outputs[0], bsdf.inputs["Roughness"])
        else:
            bsdf.inputs["Base Color"].default_value = (0.52, 0.21, 0.23, 1.0) if is_gum else (0.86, 0.82, 0.74, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.26 if is_gum else 0.14
        for sock, val in (("Specular IOR Level", 0.56), ("Coat Weight", 0.85), ("Coat Roughness", 0.06), ("Subsurface Weight", 0.18), ("Subsurface Scale", 0.004)):
            if sock in bsdf.inputs:
                bsdf.inputs[sock].default_value = val


def sculpt_goyal_hero_mesh(body, rig, eye_obj=None, teeth_obj=None) -> dict:
    """Bake MPFB2 morphs, Catmull-Clark Subsurf L1 (~75k verts), and sculpt adult male hero anatomy."""
    if eye_obj is None and rig is not None:
        eye_obj = next((c for c in rig.children if c.type == "MESH" and ("high-poly" in c.name.lower() or "eye" in c.name.lower()) and "brow" not in c.name.lower() and "lash" not in c.name.lower()), None)
    if teeth_obj is None and rig is not None:
        teeth_obj = next((c for c in rig.children if c.type == "MESH" and "teeth" in c.name.lower()), None)
    landmarks = _extract_landmarks(body, rig)
    _bake_shapekeys_and_subdivide(body, rig)
    max_mm, mean_mm, head_verts = _sculpt_face_vertices(body, landmarks)
    _set_smooth_shading(eye_obj)
    _polish_teeth_material(teeth_obj)
    return {
        "verts": len(body.data.vertices), "head_verts": head_verts, "landmarks": landmarks,
        "max_disp_mm": round(max_mm, 3), "mean_face_disp_mm": round(mean_mm, 3),
        "vgroups": len(body.vertex_groups), "uvs": len(body.data.uv_layers),
    }
