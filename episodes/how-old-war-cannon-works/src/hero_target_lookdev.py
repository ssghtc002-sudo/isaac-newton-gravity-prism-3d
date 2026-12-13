"""hero_target_lookdev.py — Photoreal AgX Redcoat Skin, Face+Hand Battle Soot & Sculpted 3D Dark-Brown Hair (<= 290 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import cannon_contract as C
import hero_target_gear as TGEAR
import studio_animation as SA


def _chain_noise_bump(nt: Any, nrm: Any, ref_obj: Any, scale: float, detail: float, strength: float, dist: float, tag: str) -> None:
    if not nrm or (nrm.is_linked and nrm.links[0].from_node.name.startswith(tag)):
        return
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object, bmp.name = ref_obj, f"{tag}_Node"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, 0.60
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    if nrm.is_linked:
        prev = nrm.links[0].from_socket
        nt.links.remove(nrm.links[0])
        nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)


def _paint_rest_battle_soot(body_obj: Any, rig: Any) -> None:
    """Paint rest-pose-locked `BattleSoot` color attribute onto face cheeks/brow/jaw AND both hands (deforms cleanly!)."""
    me = body_obj.data if body_obj and hasattr(body_obj, "data") else None
    if me is None or not me.vertices:
        return
    attr = me.color_attributes.get("BattleSoot") or me.color_attributes.new(name="BattleSoot", type="FLOAT_COLOR", domain="POINT")
    hb = rig.data.bones.get("head") if rig and rig.data else None
    head_c = (0.5 * (hb.head_local + hb.tail_local)) if hb else Vector((0.0, -0.02, 1.60))
    hand_pts = [0.5 * (b.head_local + b.tail_local) for bn in ("hand.L", "hand.R", "metacarpal2.L", "metacarpal2.R", "wrist.L", "wrist.R")
                if rig and rig.data and (b := rig.data.bones.get(bn)) is not None]
    vals = [0.0] * (len(me.vertices) * 4)
    for idx, v in enumerate(me.vertices):
        p, soot = v.co, 0.0
        dh = p - head_c
        if -0.125 <= dh.z <= 0.125 and p.y < head_c.y - 0.010 and abs(dh.x) < 0.11:
            s_rc = max(0.0, 1.0 - ((dh.x + 0.036) / 0.056) ** 2 - ((dh.z + 0.010) / 0.048) ** 2)
            s_lc = max(0.0, 1.0 - ((dh.x - 0.034) / 0.050) ** 2 - ((dh.z + 0.012) / 0.042) ** 2)
            s_br = max(0.0, 1.0 - ((dh.x + 0.008) / 0.068) ** 2 - ((dh.z - 0.052) / 0.040) ** 2)
            s_ch = max(0.0, 1.0 - ((dh.x + 0.006) / 0.054) ** 2 - ((dh.z + 0.068) / 0.036) ** 2)
            grain = 0.72 + 0.28 * math.sin(p.x * 78.0 + p.z * 68.0) * math.cos(p.y * 62.0 - p.z * 52.0)
            soot = max(soot, min(1.0, (s_rc * 1.15 + s_lc * 0.96 + s_br * 1.05 + s_ch * 0.92) * grain))
        for hp in hand_pts:
            d_hand = (p - hp).length
            if d_hand < 0.175:
                fall = max(0.0, 1.0 - d_hand / 0.175) ** 0.65
                h_grain = 0.66 + 0.34 * abs(math.sin(p.x * 58.0 + p.y * 54.0 + p.z * 66.0))
                soot = max(soot, min(1.0, fall * h_grain * 1.15))
        o = idx * 4
        vals[o], vals[o + 1], vals[o + 2], vals[o + 3] = soot, soot, soot, 1.0
    attr.data.foreach_set("color", vals)


def paint_coat_battle_soot(shirt_obj: Any) -> None:
    """Paint rest-pose-locked `CoatSoot` charcoal battle grime across upper crimson coat chest, collar & shoulders."""
    me = shirt_obj.data if shirt_obj and hasattr(shirt_obj, "data") else None
    if me is None or not me.vertices:
        return
    attr = me.color_attributes.get("CoatSoot") or me.color_attributes.new(name="CoatSoot", type="FLOAT_COLOR", domain="POINT")
    vals = [0.0] * (len(me.vertices) * 4)
    for idx, v in enumerate(me.vertices):
        p = v.co
        # Upper chest, shoulders & blast-facing right side (z in [1.10..1.54]) with gritty organic streak breakup
        z_f = max(0.0, min(1.0, (p.z - 1.08) / 0.34))
        front_f = max(0.25, min(1.0, (-p.y + 0.08) / 0.22))
        blast_bias = 0.78 + 0.28 * max(0.0, min(1.0, (0.12 - p.x) / 0.36))
        streak = 0.52 + 0.48 * abs(math.sin(p.x * 26.0 + p.z * 18.0) * math.cos(p.y * 22.0 - p.z * 24.0))
        soot = min(1.0, z_f * front_f * blast_bias * streak * 1.10)
        o = idx * 4
        vals[o], vals[o + 1], vals[o + 2], vals[o + 3] = soot, soot, soot, 1.0
    attr.data.foreach_set("color", vals)


def warm_grade_skin(body_obj: Any, local_root: Any, rig: Any = None) -> None:
    """Photoreal AgX warm skin grading (`Rough 0.44, SSS 0.29, pore bump, cavity AO`) + high-contrast face/hand soot."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    _paint_rest_battle_soot(body_obj, rig)
    seen: set[int] = set()
    ref_obj = body_obj if body_obj is not None else local_root
    grp_vals = (
        ("Roughness", 0.44), ("Clearcoat", 0.02), ("SSS strength", 0.30), ("SSS radius scale", 1.0),
        ("SSS radius R", 1.0), ("SSS radius G", 0.35), ("SSS radius B", 0.20),
        ("Pore scale", 180.0), ("Pore strength", 0.32), ("Contrast", 0.08),
    )
    skin_vals = (("Roughness", 0.44), ("Specular IOR Level", 0.42), ("Subsurface Weight", 0.29), ("Subsurface Scale", 0.012), ("Coat Weight", 0.02))

    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen:
            return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                tag = f"{n.name} {n.label} {n.node_tree.name}".lower()
                if not any(s in tag for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in grp_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked:
                            n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                m_soot = None
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.16, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                    ao, mx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
                    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.036
                    mx.name, mx.data_type, mx.blend_type, mx.inputs[0].default_value = "AgX_Warm_AO", "RGBA", "MULTIPLY", 0.34
                    nt.links.new(src, gam.inputs["Color"])
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], mx.inputs[6])
                    nt.links.new(ao.outputs["Color"], mx.inputs[7])
                    # Deform-locked matte charcoal gunpowder soot on cheek/brow/hands (blocks SSS so contrast reads clearly!)
                    att = nt.nodes.new("ShaderNodeAttribute")
                    att.attribute_name = "BattleSoot"
                    ns_s, tc_s = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexCoord")
                    tc_s.object = ref_obj
                    ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value, ns_s.inputs["Roughness"].default_value = 26.0, 6.5, 0.72
                    nt.links.new(tc_s.outputs["Object"], ns_s.inputs["Vector"])
                    ms_n = nt.nodes.new("ShaderNodeMapRange")
                    ms_n.interpolation_type = "SMOOTHSTEP"
                    ms_n.inputs["From Min"].default_value, ms_n.inputs["From Max"].default_value = 0.20, 0.70
                    ms_n.inputs["To Min"].default_value, ms_n.inputs["To Max"].default_value = 0.42, 1.0
                    nt.links.new(ns_s.outputs["Fac"], ms_n.inputs["Value"])
                    m_soot = nt.nodes.new("ShaderNodeMath")
                    m_soot.operation, m_soot.use_clamp = "MULTIPLY", True
                    nt.links.new(att.outputs["Fac"], m_soot.inputs[0])
                    nt.links.new(ms_n.outputs["Result"], m_soot.inputs[1])
                    m_fac = nt.nodes.new("ShaderNodeMath")
                    m_fac.operation, m_fac.use_clamp, m_fac.inputs[1].default_value = "MULTIPLY", True, 0.76
                    nt.links.new(m_soot.outputs["Value"], m_fac.inputs[0])
                    mx_s = nt.nodes.new("ShaderNodeMix")
                    mx_s.name, mx_s.data_type, mx_s.blend_type = "AgX_Warm_Soot", "RGBA", "MIX"
                    mx_s.inputs[7].default_value = (0.032, 0.028, 0.025, 1.0)
                    nt.links.new(m_fac.outputs["Value"], mx_s.inputs[0])
                    nt.links.new(mx.outputs[2], mx_s.inputs[6])
                    nt.links.new(mx_s.outputs[2], bc)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked:
                        n.inputs[sock].default_value = val
                if m_soot is not None:
                    # Matte charcoal soot suppresses SSS & boosts roughness so grime reads clearly at 1080x1920
                    for s_name, v_clean, v_soot in (("Subsurface Weight", 0.29, 0.04), ("Roughness", 0.44, 0.84)):
                        if s_name in n.inputs:
                            mr = nt.nodes.new("ShaderNodeMapRange")
                            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
                            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = v_clean, v_soot
                            nt.links.new(m_soot.outputs["Value"], mr.inputs["Value"])
                            nt.links.new(mr.outputs["Result"], n.inputs[s_name])
                if "Subsurface Radius" in n.inputs and not n.inputs["Subsurface Radius"].is_linked:
                    n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                if hasattr(n, "subsurface_method"):
                    try:
                        n.subsurface_method = "RANDOM_WALK_SKIN"
                    except Exception:  # noqa: BLE001
                        pass
                _chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 680.0, 10.0, 0.22, 0.00045, "AgX_Pore_")

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1:
                slot.material = slot.material.copy()
            _walk(slot.material.node_tree)


def assign_pbr_mat(obj: Any, mat: Any) -> None:
    """Assign a real 2K PBR material across all slots of a rigged garment mesh."""
    if obj is None or mat is None or not hasattr(obj, "data"):
        return
    if obj.data.materials:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)


def _add_hair_lock(bm: Any, uv_l: Any, pts: list[Vector], widths: list[float], thicks: list[float], nrm_out: Vector) -> None:
    """Build one tapered 4-sided almond-profile curved 3D hair lock with lengthwise (U,V) strand UVs."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        lat = t.cross(nrm_out)
        if lat.length < 1e-4:
            lat = t.cross(Vector((0.0, 0.0, 1.0)))
        lat.normalize()
        up = lat.cross(t).normalized()
        w, th = widths[i] * 0.5, thicks[i] * 0.5
        rings.append([
            bm.verts.new(p - lat * w),
            bm.verts.new(p + up * th),
            bm.verts.new(p + lat * w),
            bm.verts.new(p - up * th * 0.65),
        ])
    for i in range(n - 1):
        v0, v1 = i / float(n - 1), (i + 1) / float(n - 1)
        for j in range(4):
            j2 = (j + 1) % 4
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
            u0, u1 = j * 0.25, (j + 1) * 0.25
            for lp, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_l].uv = uv
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def _recolor_brows_dark_brown(brow_obj: Any, mat: Any) -> None:
    """Ensure eyebrows match natural dark-brown 3D hair (works even on MPFB2 node-group brow shaders)."""
    if brow_obj is None:
        return
    assign_pbr_mat(brow_obj, mat)


def upgrade_hair_and_tufts(
    hair_obj: Any, brow_obj: Any, rig: Any, col: Any, root: Any,
    body_obj: Any = None, hair_mat: Any = None,
) -> Any:
    """Hide grey MPFB2 swim-cap & build sculpted rigged dark-brown 3D hair geometry + 108 overlapping hair locks!"""
    _ = root
    if hair_obj is not None:
        hair_obj.hide_render = True
        hair_obj.hide_viewport = True
    if hair_mat is not None:
        _recolor_brows_dark_brown(brow_obj, hair_mat)
    if rig is None or body_obj is None or hair_mat is None:
        return None

    hb = rig.data.bones.get("head")
    head_c = (hb.head_local.lerp(hb.tail_local, 0.54) + Vector((0.0, 0.008, 0.012))) if hb else Vector((0.0, 0.0, 1.63))
    bm_b = bmesh.new()
    bm_b.from_mesh(body_obj.data)
    bvh = BVHTree.FromBMesh(bm_b)

    def _skull_pt(d_dir: Vector, lift: float) -> tuple[Vector, Vector]:
        dn = d_dir.normalized()
        hit, nrm, _, _ = bvh.ray_cast(head_c + dn * 0.24, -dn, 0.28)
        if hit is not None:
            nout = nrm.normalized() if nrm.length > 1e-4 else dn
            if nout.dot(dn) < 0.0:
                nout = -nout
            return hit + nout * lift, nout
        return head_c + dn * (0.095 + lift), dn

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")

    # Layer 1: Textured organic volume under-cap strictly over scalp/nape/temples (prevents any bald gaps)
    n_az, n_el = 28, 10
    cap_rings = []
    for ie in range(n_el + 1):
        v = ie / float(n_el)
        row = []
        for ia in range(n_az):
            az = 2.0 * math.pi * ia / float(n_az)  # az=0 -> +X, -pi/2 -> -Y (front forehead), +pi/2 -> +Y (back nape)
            front_fac = max(0.0, -math.sin(az))
            back_fac = max(0.0, math.sin(az))
            # Hairline sits high on forehead (el_min ~ +24deg), drops cleanly over temples & low down nape (-32deg)!
            el_min = math.radians(22.0 * front_fac - 30.0 * back_fac - 4.0 * (1.0 - front_fac - back_fac))
            el = el_min + (math.radians(86.0) - el_min) * (1.0 - v)
            d_dir = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
            lift = 0.0045 + 0.0065 * (1.0 - v) + 0.0020 * math.sin(az * 7.0 + v * 5.0)
            pt, _ = _skull_pt(d_dir, lift)
            row.append(bm.verts.new(pt))
        cap_rings.append(row)
    for ie in range(n_el):
        for ia in range(n_az):
            ia2 = (ia + 1) % n_az
            f = bm.faces.new((cap_rings[ie][ia], cap_rings[ie][ia2], cap_rings[ie + 1][ia2], cap_rings[ie + 1][ia]))
            for lp, uv in zip(f.loops, ((ia / n_az, ie / n_el), (ia2 / n_az, ie / n_el), (ia2 / n_az, (ie + 1) / n_el), (ia / n_az, (ie + 1) / n_el))):
                lp[uv_l].uv = uv

    # Layer 2: 108 curved windblown 3D dark-brown hair locks sweeping naturally from crown over forehead, sides & nape
    for i in range(108):
        tier = i % 3  # 0=crown-to-forehead/sides, 1=mid-layer locks, 2=lower temple/nape/sideburn locks
        az = (i * 2.399963) % (2.0 * math.pi)
        front_fac = max(0.0, -math.sin(az))
        back_fac = max(0.0, math.sin(az))
        el0 = math.radians((68.0 if tier == 0 else (46.0 if tier == 1 else 22.0)) + 10.0 * math.sin(i * 1.7))
        el_drop = math.radians(32.0 + 18.0 * back_fac + 10.0 * ((i * 0.618) % 1.0))
        el_floor = math.radians(17.0 * front_fac - 38.0 * back_fac - 8.0 * (1.0 - front_fac - back_fac))
        swirl = (0.24 if math.cos(az) >= 0.0 else -0.20) + 0.16 * math.sin(i * 2.3)
        pts, ws, ths = [], [], []
        nrm_mid = Vector((0.0, 0.0, 1.0))
        for k in range(6):
            u = k / 5.0
            el_k = max(el_floor, el0 - el_drop * (u ** 0.92))
            az_k = az + swirl * (u ** 1.15)
            d_k = Vector((math.cos(el_k) * math.cos(az_k), math.cos(el_k) * math.sin(az_k), math.sin(el_k)))
            # Windblown lift off forehead/crown toward +X/+Y blast direction so silhouette reads rich & organic!
            lift = 0.0055 + 0.0095 * math.sin(math.pi * min(0.95, u * 0.85)) + 0.0065 * (u ** 1.5) * (0.4 + 0.6 * ((i * 0.431) % 1.0))
            pt, nout = _skull_pt(d_k, lift)
            # Subtle blast wind-sweep (+X_char slight lift at tips)
            pt += Vector((0.007 * (u ** 2), 0.009 * (u ** 2), 0.004 * (u ** 2) * front_fac))
            if k == 2:
                nrm_mid = nout
            pts.append(pt)
            ws.append((0.017 + 0.009 * ((i * 0.7548) % 1.0)) * (1.0 - 0.76 * (u ** 1.4)))
            ths.append((0.0065 + 0.0030 * ((i * 0.5698) % 1.0)) * (1.0 - 0.68 * (u ** 1.3)))
        _add_hair_lock(bm, uv_l, pts, ws, ths, nrm_mid)

    bm_b.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hair3d = TGEAR.mesh_obj("Hero_Target_Redcoat_Hair3D", bm, col, [hair_mat], parent=rig, smooth=True)
    vg = hair3d.vertex_groups.new(name="head")
    vg.add([v.index for v in hair3d.data.vertices], 1.0, "REPLACE")
    hair3d.modifiers.new("RigArmature", type="ARMATURE").object = rig
    SA.keyframe_visibility(hair3d, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)
    return hair3d
