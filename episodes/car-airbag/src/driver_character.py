"""driver_character.py — Cinema V2 Photoreal AgX MPFB2 Driver, Micro-Pore Skin, Cornea Reflection & Acting."""
from __future__ import annotations
import math
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, mpfb_characters as mc, studio_animation, studio_rig_ik as rig_ik

def _link_col(obj: Any, col: Any) -> None:
    if obj is not None and obj.name not in col.objects: col.objects.link(obj)

def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None

def _parent_to_bone(obj: Any, rig: Any, bone_name: str) -> None:
    if bone_name not in rig.pose.bones: obj.parent = rig; return
    mw, pb = obj.matrix_world.copy(), rig.pose.bones[bone_name]
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone_name
    obj.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))).inverted()
    obj.matrix_world = mw

def _chain_noise_bump(
    nt: Any, nrm: Any, ref_obj: Any, scale: float, detail: float, strength: float, dist: float, rough: float = 0.5, tag: str = "AgX_Bump",
) -> None:
    """Wire local-space Noise -> Bump into `Normal` socket while preserving any existing normal link."""
    if not nrm or (nrm.is_linked and nrm.links[0].from_node.name.startswith(tag)): return
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object, bmp.name = ref_obj, f"{tag}_Node"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, rough
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)

def _make_disk_lamp(
    name: str, loc: Vector, tgt: Vector, size: float, energy: float, color: tuple[float, float, float],
    col: Any, root: Any, diff: float = 1.0, spec: float = 1.0, spread_deg: float | None = None,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.energy, ld.color, ld.diffuse_factor, ld.specular_factor = "DISK", size, energy, color, diff, spec
    if spread_deg is not None and hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.rotation_euler, lo.parent, lo.visible_camera = loc, (tgt - loc).to_track_quat("-Z", "Y").to_euler(), root, False
    _link_col(lo, col); return lo

def _warm_grade_skin(body_obj: Any, local_root: Any = None) -> None:
    """AgX warm skin grading + 4K micro-pore bump (Scale=680, Detail=10) on copied MPFB2 BSDF groups."""
    if not body_obj or not hasattr(body_obj, "material_slots"): return
    seen, ref_obj = set(), (body_obj if body_obj is not None else local_root)
    skin_vals = (("Roughness", 0.40), ("Specular IOR Level", 0.48), ("Subsurface Weight", 0.30))
    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen: return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                tag = f"{n.name} {n.label} {n.node_tree.name}".lower()
                if not any(s in tag for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in skin_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked: n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.16, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked: n.inputs[sock].default_value = val
                if "Subsurface Radius" in n.inputs: n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                _chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 680.0, 10.0, 0.14, 0.0003, rough=0.62, tag="AgX_Pore_")
    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1: slot.material = slot.material.copy()
            _walk(slot.material.node_tree)

def _override_garment_mat(obj: Any, rgb: tuple[float, float, float], rough: float, sheen: float, root: Any) -> None:
    """Matte charcoal-blue rescue jacket / dark jeans override with local-space micro-weave bump."""
    for slot in (obj.material_slots if obj and hasattr(obj, "material_slots") else ()):
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree: continue
        if mat.users > 1: mat = mat.copy(); slot.material = mat
        nt = mat.node_tree
        if not (bsdf := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)): continue
        for lk in list(bsdf.inputs["Base Color"].links): nt.links.remove(lk)
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        for k, v in (("Roughness", rough), ("Sheen Weight", sheen), ("Sheen Roughness", 0.45), ("Specular IOR Level", 0.32)):
            if k in bsdf.inputs and not bsdf.inputs[k].is_linked: bsdf.inputs[k].default_value = v
        _chain_noise_bump(nt, bsdf.inputs.get("Normal"), root, 540.0, 6.0, 0.08, 0.0005, tag="Cloth_Weave_")

def _build_cornea_airbag_card(ec_r: Vector, col: Any, root: Any, total_frames: int) -> Any:
    """Glossy-only curved white-nylon reflector disc expanding along eye.R mirror ray during Beat 4A."""
    rmat = bpy.data.materials.new("Mat_Cornea_AirbagReflector"); rmat.use_nodes = True
    mesh = bpy.data.meshes.new("Driver_Cornea_AirbagCard_Mesh"); mesh.materials.append(rmat)  # append BEFORE bm.to_mesh!
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        ang, r_xy = math.atan2(v.co.z, v.co.x), math.hypot(v.co.x, v.co.z)
        fold = 1.0 + 0.055 * math.sin(ang * 5.0) * r_xy + 0.035 * math.cos(ang * 3.0 + 0.7) * r_xy
        v.co.x *= fold; v.co.z *= fold; v.co.y *= 0.34
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    card = bpy.data.objects.new("Driver_Cornea_AirbagCard", mesh)
    # Place big bright stitched airbag reflector right along the exact camera->cornea mirror reflection ray!
    cpos = Vector((ec_r.x + 0.030, ec_r.y - 0.155, ec_r.z - 0.006))
    card.location, card.rotation_euler, card.parent = cpos, (ec_r - cpos).to_track_quat("Y", "Z").to_euler(), root
    card.visible_camera = card.visible_diffuse = card.visible_shadow = card.visible_transmission = card.visible_volume_scatter = False
    card.visible_glossy = True; _link_col(card, col)

    nt = rmat.node_tree; nt.nodes.clear()
    out, em, tc = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeTexCoord"))
    w1, w2, lw, cmix = (nt.nodes.new(t) for t in ("ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeLayerWeight", "ShaderNodeMix"))
    m_w, m_f, m_tot = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    mr_w = nt.nodes.new("ShaderNodeMapRange")
    tc.object, w1.wave_type, w1.bands_direction, w2.wave_type, w2.bands_direction = card, "BANDS", "X", "BANDS", "Z"
    for w in (w1, w2):
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = 18.0, 1.2, 3.0
    m_w.operation, m_f.operation, m_tot.operation, m_f.use_clamp = "MULTIPLY", "MULTIPLY_ADD", "MULTIPLY", True
    m_f.inputs[1].default_value, m_f.inputs[2].default_value = -0.58, 1.0  # bright pillow center -> shaded edge
    mr_w.inputs["To Min"].default_value, mr_w.inputs["To Max"].default_value, lw.inputs["Blend"].default_value = 0.55, 1.0, 0.42
    cmix.data_type, cmix.inputs[6].default_value, cmix.inputs[7].default_value = "RGBA", (0.28, 0.34, 0.42, 1.0), (1.0, 0.99, 0.96, 1.0)
    em.inputs["Strength"].default_value = 28.0
    for s, d in ((tc.outputs["Object"], w1.inputs["Vector"]), (tc.outputs["Object"], w2.inputs["Vector"]),
                 (w1.outputs["Fac"], m_w.inputs[0]), (w2.outputs["Fac"], m_w.inputs[1]),
                 (m_w.outputs["Value"], mr_w.inputs["Value"]), (lw.outputs["Facing"], m_f.inputs[0]),
                 (mr_w.outputs["Result"], m_tot.inputs[0]), (m_f.outputs["Value"], m_tot.inputs[1]),
                 (m_tot.outputs["Value"], cmix.inputs[0]), (cmix.outputs[2], em.inputs["Color"]), (em.outputs["Emission"], out.inputs["Surface"])):
        nt.links.new(s, d)

    studio_animation.keyframe_visibility(card, [(871, 975)], total_frames=total_frames)
    for fk in (871, 880, 895, 910, 920, 935, 950, 965, 975):
        sc = 0.035 if fk <= 880 else C.lerp(0.035, 0.24, C.smoothstep(880, 965, fk))
        card.scale = (sc, sc, sc); card.keyframe_insert("scale", frame=fk)
    return card

def _enhance_driver_eyes(equipped: dict[str, Any], rig: Any, col: Any, root: Any, total_frames: int) -> dict[str, Any]:
    """Shadow-free mirror-gloss eyes, tear meniscus, catchlight, Beat 4A raking key & cornea airbag card."""
    for key in ("Eyes", "Eyelashes", "Eyebrows"):
        if equipped.get(key) is not None: equipped[key].visible_shadow = False
    for slot in (equipped["Eyes"].material_slots if equipped.get("Eyes") else ()):
        if not slot.material or not slot.material.use_nodes: continue
        for n in slot.material.node_tree.nodes:
            if n.type == "GROUP" and "EnhancedEye" in (n.name + n.label) and n.node_tree:
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                for k, v in (("OuterLayerRoughness", 0.008), ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22)):
                    if k in n.inputs: n.inputs[k].default_value = v
                for gn in n.node_tree.nodes:
                    if gn.type == "BSDF_GLOSSY": gn.inputs["Roughness"].default_value = 0.006
                    elif gn.type == "LAYER_WEIGHT": gn.inputs["Blend"].default_value = 0.58

    tmat = bpy.data.materials.new("Mat_Driver_TearMeniscus"); tmat.use_nodes = True
    nt = tmat.node_tree; nt.nodes.clear()
    out, mix, tr, lp, bsdf = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeBsdfPrincipled"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.98, 0.99, 1.0, 1.0), 0.02, 1.333
    for k, v in (("Transmission Weight", 0.92), ("Specular IOR Level", 0.78)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"]); nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2]); nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    meniscus: list[Any] = []
    for side in ("R", "L"):
        ec = _bone_world(rig, f"eye.{side}") or Vector((C.DRIVER_EYE[0] + (-0.032 if side == "R" else 0.032), C.DRIVER_EYE[1], C.DRIVER_EYE[2]))
        cd = bpy.data.curves.new(f"Driver_TearMeniscus_{side}", type="CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", 0.0004, 2
        sp = cd.splines.new("POLY"); sp.points.add(8)
        for i in range(9):
            u = (i / 8.0) * 2.0 - 1.0
            sp.points[i].co = (ec.x + u * 0.0115, ec.y - 0.0115 + 0.0024 * u * u, ec.z - 0.0046 + 0.0018 * u * u, 1.0)
        m_obj = bpy.data.objects.new(f"Driver_TearMeniscus_{side}", cd)
        m_obj.data.materials.append(tmat); m_obj.visible_shadow = False
        _link_col(m_obj, col); _parent_to_bone(m_obj, rig, "head"); meniscus.append(m_obj)

    lamp = _make_disk_lamp("Driver_Eye_Catchlight", Vector((C.DRIVER_EYE[0] - 0.16, C.DRIVER_EYE[1] - 0.72, C.DRIVER_EYE[2] + 0.24)),
                           Vector(C.DRIVER_EYE), 0.42, 48.0, (0.98, 0.99, 1.0), col, root, diff=0.08, spec=1.70)
    # Turn catchlight OFF during Beat 4A so the booming white airbag reflector is the crystal-clear cornea reflection!
    for fk, ev in ((1, 48.0), (870, 48.0), (871, 0.0), (975, 0.0), (976, 48.0), (total_frames, 48.0)):
        lamp.data.energy = ev; lamp.data.keyframe_insert("energy", frame=fk)
    studio_animation.set_fcurve_interp(lamp.data, interp="CONSTANT", data_paths=("energy",))
    ec_r = Vector((C.DRIVER_EYE[0] - 0.032, C.DRIVER_EYE[1], C.DRIVER_EYE[2]))
    rlamp = _make_disk_lamp("Beat4A_Raking_Key", Vector((ec_r.x - 0.42, ec_r.y - 0.24, ec_r.z + 0.16)),
                            ec_r, 0.25, 0.0, (0.96, 0.98, 1.0), col, root, spread_deg=68.0)
    for fk, ev in ((1, 0.0), (870, 0.0), (871, 2.2), (975, 2.2), (976, 0.0), (total_frames, 0.0)):
        rlamp.data.energy = ev; rlamp.data.keyframe_insert("energy", frame=fk)
    studio_animation.set_fcurve_interp(rlamp.data, interp="CONSTANT", data_paths=("energy",))
    return {"meniscus": meniscus, "catchlight": lamp, "raking_key": rlamp, "cornea_card": _build_cornea_airbag_card(ec_r, col, root, total_frames)}

def _build_seatbelt(col: Any, mats: dict[str, Any], rig: Any, root: Any) -> Any:
    """Diagonal 3-point seatbelt webbing with 5cm inward pretensioner cinch at EV['pretensioner_fire']."""
    sh_r = _bone_world(rig, "clavicle.R", tail=True) or Vector((-0.54, 0.37, 1.03))
    chest, hip = _bone_world(rig, "spine03") or Vector((-0.38, 0.34, 0.85)), _bone_world(rig, "pelvis") or Vector((-0.38, 0.44, 0.62))
    p0, p3 = Vector(C.PRETENSIONER_POS), Vector((hip.x + 0.21, hip.y - 0.07, hip.z - 0.04))
    p1_t, p2_t = Vector((sh_r.x - 0.015, sh_r.y - 0.045, sh_r.z + 0.055)), Vector((chest.x, chest.y - 0.135, chest.z + 0.015))
    def _ribbon_verts(slack: float) -> list[Vector]:
        c = [p0, p1_t + Vector((-0.012 * slack, -0.028 * slack, 0.018 * slack)), p2_t + Vector((0.0, -0.050 * slack, 0.008 * slack)), p3]
        pts = [((1 - t) ** 3) * c[0] + 3 * ((1 - t) ** 2) * t * c[1] + 3 * (1 - t) * (t ** 2) * c[2] + (t ** 3) * c[3] for t in (i / 24.0 for i in range(25))]
        verts: list[Vector] = []
        for i, p in enumerate(pts):
            tan = (pts[min(24, i + 1)] - pts[max(0, i - 1)]).normalized()
            side = tan.cross(Vector((0.0, -1.0, 0.22)).normalized()).normalized(); nrm = side.cross(tan).normalized()
            verts.extend([p - side * 0.024 + nrm * 0.0014, p + side * 0.024 + nrm * 0.0014, p + side * 0.024 - nrm * 0.0014, p - side * 0.024 - nrm * 0.0014])
        return verts

    mesh, smat = bpy.data.meshes.new("Driver_Seatbelt_Mesh"), mats.get("Seatbelt_Web")
    try: _ = smat.name if smat is not None else None
    except ReferenceError: smat = None
    if smat is None:
        smat = bpy.data.materials.new("Seatbelt_Web"); smat.use_nodes = True
        if bsdf := smat.node_tree.nodes.get("Principled BSDF"):
            bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.045, 0.048, 0.054, 1.0), 0.78
    mesh.materials.append(smat)  # append BEFORE bm.to_mesh!
    v_slack, v_taut = _ribbon_verts(1.0), _ribbon_verts(0.0)
    bm = bmesh.new(); bv = [bm.verts.new(co) for co in v_slack]
    for i in range(24):
        for k in range(4): bm.faces.new((bv[i * 4 + k], bv[i * 4 + (k + 1) % 4], bv[(i + 1) * 4 + (k + 1) % 4], bv[(i + 1) * 4 + k]))
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("Driver_Seatbelt_Webbing", mesh)
    obj.parent = root; _link_col(obj, col); obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Pretensioner_Tight", from_mix=False)
    for i, co in enumerate(v_taut): sk.data[i].co = co
    pf = C.EV["pretensioner_fire"]
    for f, val in ((1, 0.0), (pf - 1, 0.0), (pf + 8, 1.04), (pf + 16, 1.0), (1620, 1.0), (1700, 0.55), (1780, 0.0), (C.TOTAL_FRAMES, 0.0)):
        sk.value = val; sk.keyframe_insert("value", frame=f)
    return obj

def _set_wheel_grip(rig: Any, side: str, curl: float, frame: int) -> None:
    su = side.upper()[0]; has5 = f"finger5-1.{su}" in rig.pose.bones
    specs = [((2, 3, 4, 5) if has5 else (1, 2, 3, 4), ((1, 0.85), (2, 1.12), (3, 0.78)), 1.0)]
    if has5: specs.append(((1,), ((1, 0.45), (2, 0.82), (3, 0.75)), 0.58))
    for f_idxs, segs, scale in specs:
        for fi in f_idxs:
            for seg, m in segs:
                if pb := rig.pose.bones.get(f"finger{fi}-{seg}.{su}"):
                    pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(curl * scale * m), 0.0, 0.0), "XYZ")
                    pb.keyframe_insert("rotation_euler", frame=frame)

def _pose_driver_frame(rig: Any, f: int) -> None:
    """Deterministic tucked driving, alarmed furrow/shock, 85%-open Beat 4A cornea macro & warm relief."""
    t, off_y = (f - 1) / float(C.FPS), C.driver_head_offset_y_at(f)
    vel_y = C.driver_head_offset_y_at(min(C.TOTAL_FRAMES, f + 2)) - C.driver_head_offset_y_at(max(1, f - 2))
    fwd, breath, brace = -off_y, math.sin(t * 2.1) * 0.55, C.smoothstep(85, 145, f) * (1.0 - C.smoothstep(1620, 1735, f))
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        mc.set_bone_char_rot(rig, f"thigh01.{su}", -82.0 + 1.5 * brace, 3.0 * sgn, 4.0 * sgn, frame=f)
        mc.set_bone_char_rot(rig, f"shin01.{su}", 76.0 - 2.0 * brace, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"foot.{su}", -10.0, 0.0, 0.0, frame=f)
    whip, pt = (-C.clamp(vel_y * 210.0, 0.0, 24.0) if 1295 <= f <= 1365 else 0.0), fwd * 95.0
    for b, rx, rz in (("spine01", pt * 0.16 + breath * 0.35, 0.0), ("spine02", pt * 0.24 + breath * 0.45, 0.0),
                      ("spine03", pt * 0.30 + breath * 0.55, 0.0), ("neck01", pt * 0.18 + whip * 0.45, 0.0),
                      ("head", pt * 0.22 + whip * 0.65, math.sin(t * 0.9) * 1.1)):
        mc.set_bone_char_rot(rig, b, rx, 0.0, rz, frame=f)

    # True 2-Bone IK onto exact 9 & 3 o'clock wheel rim with natural downward-bent elbows (no locked straight arm!)
    if f <= 975 or f >= 1750:
        for su, sgn, tgt_w, pole_w in (("L", 1.0, (-0.21, -0.14, 1.02), (-0.14, 0.24, 0.66)), ("R", -1.0, (-0.55, -0.14, 1.02), (-0.62, 0.24, 0.66))):
            mc.set_bone_char_rot(rig, f"clavicle.{su}", -3.0, -sgn * 2.0, -sgn * 6.0, frame=f)
            rig_ik.solve_two_bone_ik_world(rig, f"upperarm01.{su}", f"lowerarm01.{su}", f"hand.{su}", tgt_w, pole_w, (f"upperarm02.{su}", f"lowerarm02.{su}"), frame=f)
            _set_wheel_grip(rig, su, 64.0 + 8.0 * brace, frame=f)
    else:
        calm = C.smoothstep(1621, 1720, f)
        for su, sgn in (("L", 1.0), ("R", -1.0)):
            ua = (C.lerp(-34.0, -10.0, calm), sgn * C.lerp(28.0, 44.0, calm), sgn * C.lerp(-6.0, -12.0, calm))
            la = (C.lerp(-52.0, -30.0, calm), sgn * C.lerp(2.0, 6.0, calm), sgn * C.lerp(-10.0, -16.0, calm))
            mc.apply_arm_with_clavicle(rig, su, ua, la, frame=f)
            mc.apply_hand_gesture(rig, su.lower(), "shock" if f < 1621 else "relaxed", frame=f)

    jaw, brow, smile = 0.5, 0.05, 0.0
    if 85 <= f <= 192:
        u = C.smoothstep(85, 112, f); jaw, brow = C.lerp(0.5, 10.2, u) - 2.2 * C.smoothstep(145, 185, f), C.lerp(0.05, -0.85, u)
    elif 193 <= f <= 300: jaw, brow = 5.5, -0.65
    elif 871 <= f <= 975: jaw, brow = 6.2, -0.45
    elif 976 <= f <= 1365: jaw, brow = min(11.8, 9.2 + (2.6 * C.smoothstep(1295, 1318, f) if f >= 1295 else 0.0)), -0.85
    elif 1366 <= f <= 1499:
        u = C.smoothstep(1415, 1499, f); jaw, brow = C.lerp(5.5, 3.2, u), C.lerp(-0.55, -0.10, u)
    elif 1500 <= f <= 1735:
        u = C.smoothstep(1500, 1650, f)
        exhale = 1.6 * math.sin(C.clamp((f - 1625) / 45.0) * math.pi) if 1625 <= f <= 1670 else 0.0
        jaw, brow, smile = C.lerp(3.2, 1.4, u) + exhale, C.lerp(-0.10, 0.24, u), C.lerp(0.18, 0.58, u)
    elif f >= 1736:
        u = C.smoothstep(1736, 1796, f); jaw, brow, smile = C.lerp(1.4, 0.5, u), C.lerp(0.24, 0.05, u), C.lerp(0.58, 0.0, u)

    mc.apply_facial_acting(rig, t, frame=f, jaw_open_deg=min(12.0, jaw), brow_lift=brow, smile=smile, blink_period=3.4, blink_phase=0.6, eye_yaw_deg=0.0, eye_pitch_deg=-2.5)
    if 85 <= f <= 192 or 976 <= f <= 1365:  # Wide startled shock eyes during impact & 200 mph blast
        for su in ("L", "R"): mc.set_bone_char_rot(rig, f"orbicularis03.{su}", -9.5, 0.0, 0.0, frame=f)
    elif 871 <= f <= 975:  # Beat 4A Cornea Blink Macro: gaze at wheel hub, eyelids stay 85% open!
        lid = C.lerp(-7.0, 2.5, C.smoothstep(892, 965, f))
        for su, yaw in (("L", -2.0), ("R", -1.5)):
            mc.set_bone_char_rot(rig, f"orbicularis03.{su}", lid, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"eye.{su}", -5.0, 0.0, yaw, frame=f)
    elif 1420 <= f <= 1595:
        lid = C.lerp(10.0, 2.0, C.smoothstep(1420, 1595, f))
        for su in ("L", "R"): mc.set_bone_char_rot(rig, f"orbicularis03.{su}", lid, 0.0, 0.0, frame=f)

def build_driver_character(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Spawn Cinema V2 warm-graded MPFB2 driver with micro-pore skin, Beat 4A cornea reflection & acting."""
    root = roots.get("stage1")
    cfg = {
        "age": 0.58, "gender": 1.0, "muscle": 0.58, "weight": 0.48, "height": 0.56, "target_height_m": 1.76,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "culturalibre_hair_01.mhclo", "short02.mhclo"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_tint_rgb": (0.14, 0.10, 0.07), "hair_tint_fac": 0.55, "hair_roughness": 0.38,
        "iris_major_rgb": (0.24, 0.46, 0.66), "iris_minor_rgb": (0.10, 0.22, 0.36),
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo", "mindfront_cargo_pants_male.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo", "shoes03.mhclo"],
    }
    res = mc.create_realistic_scientist(name="Airbag_Driver", floor_z=C.DRIVER_POS[2] - 0.34, start_xy=(C.DRIVER_POS[0], C.DRIVER_POS[1]), yaw_deg=0.0, cfg=cfg)
    rig, body, equipped = res["rig"], res["body"], res["equipped"]
    for obj in (rig, body, *equipped.values()): _link_col(obj, col)
    if root is not None: rig.parent = root
    _warm_grade_skin(body, root)
    rig_ik.apply_underclothes_shrink(body, strength=-0.011)
    _override_garment_mat(equipped.get("Shirt"), (0.07, 0.11, 0.17), 0.78, 0.42, root or body)
    _override_garment_mat(equipped.get("Pants"), (0.045, 0.065, 0.105), 0.84, 0.35, root or body)
    _override_garment_mat(equipped.get("Hair"), (0.036, 0.024, 0.018), 0.40, 0.05, root or body)
    _pose_driver_frame(rig, 1); bpy.context.view_layer.update()
    if eye_r := _bone_world(rig, "eye.R"):
        rig.location += Vector((C.DRIVER_EYE[0] - 0.032, C.DRIVER_EYE[1] + 0.016, C.DRIVER_EYE[2])) - eye_r; bpy.context.view_layer.update()
    eye_fx, belt = _enhance_driver_eyes(equipped, rig, col, root, total_frames), _build_seatbelt(col, mats, rig, root)
    frames = set(range(1, 301, 6)) | set(range(871, total_frames + 1, 6))
    for lo, hi, st in ((78, 195, 3), (871, 1030, 3), (1290, 1425, 3), (1500, 1680, 4)):
        frames.update(range(lo, min(total_frames, hi) + 1, st))
    frames.update((1, 78, 79, 85, 112, 145, 192, 300, 871, 880, 920, 965, 975, 976, 994, 1230, 1231, 1300, 1345, 1365, 1380, 1400, 1415, 1500, 1510, 1620, 1621, 1640, 1735, total_frames))
    for f in sorted(f for f in frames if 1 <= f <= total_frames): _pose_driver_frame(rig, f)
    if rig.animation_data and rig.animation_data.action:
        for fc in studio_animation.iter_action_fcurves(rig.animation_data.action, rig.animation_data.action_slot):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in C.HARD_CUT_PRE_FRAMES: kp.interpolation = "CONSTANT"
    return {"rig": rig, "body": body, "equipped": equipped, "seatbelt": belt, **eye_fx}
