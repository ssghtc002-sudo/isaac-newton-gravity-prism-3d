"""hero_driver_wardrobe.py — Photoreal AgX Skin, Fibrous Hair, Dark Denim/Olive Wardrobe & Taut 3-Point Seatbelt (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import airbag_contract as C
import airbag_mat_vfx as MV
import studio_animation as SA


def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def chain_noise_bump(nt: Any, nrm: Any, ref_obj: Any, scale: float, detail: float, strength: float, dist: float, rough: float = 0.55, tag: str = "AgX_Bump") -> None:
    if not nrm or (nrm.is_linked and nrm.links[0].from_node.name.startswith(tag)):
        return
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object, bmp.name = ref_obj, f"{tag}_Node"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, rough
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)


def warm_grade_driver_skin(body_obj: Any, local_root: Any) -> None:
    """Enforce natural warm AgX skin (Gamma 1.16 -> HSV(0.495, 1.16, 0.84), Rough 0.44, SSS 0.28, low clearcoat)."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    seen, ref_obj = set(), (body_obj if body_obj is not None else local_root)
    skin_vals = (("Roughness", 0.44), ("Specular IOR Level", 0.36), ("Subsurface Weight", 0.28), ("SSS strength", 0.28), ("Clearcoat", 0.02))

    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen:
            return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                if not any(s in f"{n.name} {n.label} {n.node_tree.name}".lower() for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in skin_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked:
                            n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "GAMMA" and n.name.startswith("AgX_Warm_"):
                n.inputs["Gamma"].default_value = 1.16
            elif n.type == "HUE_SAT" and n.name.startswith("AgX_Warm_"):
                n.inputs["Hue"].default_value, n.inputs["Saturation"].default_value, n.inputs["Value"].default_value = 0.495, 1.16, 0.84
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.16, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked:
                        n.inputs[sock].default_value = val
                if "Subsurface Radius" in n.inputs:
                    n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 680.0, 10.0, 0.14, 0.0003, rough=0.62, tag="AgX_Pore_")

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1:
                slot.material = slot.material.copy()
            _walk(slot.material.node_tree)


def _rebuild_clean_cloth_mat(
    obj: Any, mat_name: str, rgb: tuple[float, float, float], rough_range: tuple[float, float],
    sheen: float, root: Any, *, twill: bool = False, weave_scale: float = 520.0,
) -> None:
    """Replace ALL material slots on a garment with clean AO-shaded dark fabric PBR (ZERO legacy image washout!)."""
    if obj is None or not hasattr(obj, "material_slots"):
        return
    mat, nt, bsdf, _ = MV.new_mat(mat_name, principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.10
    n_var = MV.noise(nt, vec, 28.0, 5.0, 0.60).outputs["Fac"]
    # Subtle woven thread variation + crevice AO keeping linear RGB strictly dark (< 0.05)
    dark = (rgb[0] * 0.45, rgb[1] * 0.45, rgb[2] * 0.45, 1.0)
    lite = (rgb[0] * 1.15, rgb[1] * 1.15, rgb[2] * 1.15, 1.0)
    base_var = MV.mix_n(nt, "RGBA", MV.map_range(nt, n_var, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (*rgb, 1.0), lite)
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark, (*rgb, 1.0), b_sock=base_var)
    nt.links.new(col, bsdf.inputs["Base Color"])
    r_noise = MV.noise(nt, vec, weave_scale * 0.6, 5.0, 0.58).outputs["Fac"]
    nt.links.new(MV.map_range(nt, r_noise, 0.2, 0.8, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    stint = (min(1.0, rgb[0] * 1.35), min(1.0, rgb[1] * 1.35), min(1.0, rgb[2] * 1.35), 1.0)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08),
        (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.62), (("Sheen Tint",), stint), (("Coat Weight",), 0.0),
    ))
    n_weave = MV.noise(nt, vec, weave_scale, 7.0, 0.62).outputs["Fac"]
    n_out = MV.add_bump(nt, n_weave, bsdf, 0.18, 0.0005)
    if twill:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 210.0, 0.8
        nt.links.new(vec, wv.inputs["Vector"])
        n_out = MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.22, 0.00045, n_out)
        # Subtle denim double-seam topstitch ridge along leg sides
        wv2 = nt.nodes.new("ShaderNodeTexWave")
        wv2.wave_type, wv2.bands_direction = "BANDS", "X"
        wv2.inputs["Scale"].default_value = 42.0
        nt.links.new(vec, wv2.inputs["Vector"])
        MV.add_bump(nt, MV.map_range(nt, wv2.outputs["Fac"], 0.94, 0.99, 0.0, 1.0, "SMOOTHSTEP"), bsdf, 0.16, 0.0006, n_out)
    for slot in obj.material_slots:
        slot.material = mat


def _shade_hair_fibrous(obj: Any, rgb: tuple[float, float, float], rough: float, spec: float, root: Any) -> None:
    """Matte fibrous dark brown hair (Rough 0.48, Spec 0.25, directional strand bump, preserves alpha tips)."""
    for slot in (obj.material_slots if obj and hasattr(obj, "material_slots") else ()):
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        if mat.users > 1:
            mat = mat.copy(); slot.material = mat
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        for lk in list(bsdf.inputs["Base Color"].links):
            nt.links.remove(lk)
        vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "Z"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 145.0, 6.2
        wv.inputs["Detail"].default_value = 6.0
        nt.links.new(vec, wv.inputs["Vector"])
        c_hi = (rgb[0] * 1.45, rgb[1] * 1.38, rgb[2] * 1.30, 1.0)
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wv.outputs["Fac"], 0.15, 0.85, 0.0, 1.0), (*rgb, 1.0), c_hi), bsdf.inputs["Base Color"])
        for lk in list(bsdf.inputs["Roughness"].links):
            nt.links.remove(lk)
        MV.set_bsdf(bsdf, (
            (("Roughness",), rough), (("Specular IOR Level", "Specular"), spec),
            (("Anisotropic",), 0.22), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.05),
        ))
        n_prev = MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.28, 0.0006)
        MV.add_bump(nt, MV.noise(nt, vec, 960.0, 7.0, 0.65).outputs["Fac"], bsdf, 0.16, 0.0004, n_prev)


def apply_driver_wardrobe_and_clipping_fix(body: Any, equipped: dict[str, Any], sled_root: Any) -> None:
    """Enforce warm AgX skin, fibrous matte dark brown hair, dark indigo denim, dark olive-charcoal jacket & zero clipping."""
    warm_grade_driver_skin(body, sled_root)
    # 1. Pure dark olive-charcoal bomber jacket + pure dark indigo denim jeans (ZERO baby-blue/pale-mint washout!)
    _rebuild_clean_cloth_mat(equipped.get("Shirt"), "Mat_Driver_Olive_Jacket", (0.018, 0.024, 0.018), (0.78, 0.88), 0.45, sled_root, twill=False, weave_scale=580.0)
    _rebuild_clean_cloth_mat(equipped.get("Pants"), "Mat_Driver_Indigo_Denim", (0.007, 0.014, 0.040), (0.82, 0.92), 0.22, sled_root, twill=True, weave_scale=460.0)
    _rebuild_clean_cloth_mat(equipped.get("Shoes"), "Mat_Driver_Dark_Boots", (0.012, 0.011, 0.010), (0.46, 0.56), 0.02, sled_root, twill=False, weave_scale=320.0)
    _shade_hair_fibrous(equipped.get("Hair"), (0.022, 0.012, 0.007), 0.48, 0.25, sled_root)
    _shade_hair_fibrous(equipped.get("Eyebrows"), (0.020, 0.011, 0.007), 0.52, 0.20, sled_root)

    # 2. Eliminate hip & outer-thigh clipping: -22mm body shrink + tuck jeans waist inside flared jacket hem
    if body is not None:
        vg = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink")
        tor_ids = [v.index for v in body.data.vertices if 0.16 <= v.co.z <= 1.38 and abs(v.co.x) <= 0.26]
        if tor_ids:
            vg.add(tor_ids, 1.0, "REPLACE")
        mod = body.modifiers.get("UnderClothes_Shrink") or body.modifiers.new("UnderClothes_Shrink", "DISPLACE")
        mod.vertex_group, mod.strength, mod.mid_level = vg.name, -0.022, 0.0

    for key, vg_nm, pred, strength in (
        ("Pants", "Waist_Tuck", lambda z: C.smoothstep(0.86, 0.96, z), -0.015),
        ("Shirt", "Hem_Flare", lambda z: 1.0 - C.smoothstep(0.98, 1.12, z), 0.011),
    ):
        ob = equipped.get(key)
        if ob is not None and vg_nm not in ob.modifiers:
            vg_c = ob.vertex_groups.new(name=vg_nm)
            for v in ob.data.vertices:
                w = pred(v.co.z)
                if w > 0.0:
                    vg_c.add([v.index], w, "REPLACE")
            mc_mod = ob.modifiers.new(vg_nm, "DISPLACE")
            mc_mod.vertex_group, mc_mod.strength, mc_mod.mid_level = vg_nm, strength, 0.0
            arm_idx = next((i for i, m in enumerate(ob.modifiers) if m.type == "ARMATURE"), -1)
            if arm_idx >= 0:
                ob.modifiers.move(len(ob.modifiers) - 1, arm_idx)


def _sample_mesh_verts(obj: Any, inv_root: Any) -> list[Vector]:
    if obj is None:
        return []
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps); me = ev.to_mesh(); me.transform(inv_root @ ev.matrix_world)
    vs = [v.co.copy() for v in me.vertices]
    ev.to_mesh_clear()
    return vs


def _belt_ribbon_coords(rig: Any, inv_root: Any, buckle_slot: Vector, shirt_obj: Any = None, pants_obj: Any = None) -> list[Vector]:
    """Compute surface-hugging continuous 3-point shoulder + lap seatbelt straps terminating inside buckle_slot."""
    def _bl(nm: str, fb: tuple[float, float, float], tail: bool = False) -> Vector:
        w = _bone_world(rig, nm, tail=tail)
        return (inv_root @ w) if w is not None else Vector(fb)

    sh_l = _bl("clavicle.L", (-0.46, 0.14, 0.98), tail=True)
    ch_u = _bl("spine01", (-0.44, 0.0, 0.93))
    ch_m = _bl("spine03", (-0.45, 0.0, 0.76))
    hip = _bl("spine05", (-0.47, 0.0, 0.56))
    s_vs, p_vs = _sample_mesh_verts(shirt_obj, inv_root), _sample_mesh_verts(pants_obj, inv_root)

    def _shirt_x(yy: float, zz: float, fb: float) -> float:
        xs = [v.x for v in s_vs if abs(v.y - yy) < 0.055 and abs(v.z - zz) < 0.055]
        return (max(xs) + 0.006) if xs else fb

    def _shirt_top_z(xx: float, yy: float, fb: float) -> float:
        zs = [v.z for v in s_vs if abs(v.x - xx) < 0.055 and abs(v.y - yy) < 0.050]
        return (max(zs) + 0.005) if zs else fb

    def _pants_top_z(xx: float, yy: float, fb: float) -> float:
        zs = [v.z for v in p_vs if abs(v.x - xx) < 0.065 and abs(v.y - yy) < 0.045]
        return (max(zs) + 0.006) if zs else fb

    # 1. Shoulder strap: B-pillar D-ring -> tight over left collarbone -> flush across chest -> into inserted latch slot!
    sh_top_z = _shirt_top_z(sh_l.x + 0.02, 0.12, sh_l.z + 0.032)
    ch_z_hi, ch_z_lo = 0.5 * (ch_u.z + ch_m.z) + 0.045, ch_m.z - 0.04
    sh_pts = [
        Vector((-0.565, 0.175, 1.035)),
        Vector((sh_l.x + 0.025, 0.125, sh_top_z)),
        Vector((_shirt_x(0.065, ch_z_hi, ch_u.x + 0.145), 0.065, ch_z_hi)),
        Vector((_shirt_x(-0.040, ch_z_lo, ch_m.x + 0.155), -0.040, ch_z_lo)),
        Vector((_shirt_x(-0.135, hip.z + 0.125, hip.x + 0.135), -0.135, hip.z + 0.125)),
        buckle_slot.copy(),
    ]
    # 2. Lap strap: left floor/seat anchor (+Y) -> tautly across top of denim thighs/pelvis -> into inserted latch slot!
    lap_x = hip.x + 0.145
    lap_pts = [
        Vector((hip.x + 0.045, 0.228, hip.z - 0.035)),
        Vector((lap_x - 0.015, 0.170, _pants_top_z(lap_x, 0.170, hip.z + 0.065))),
        Vector((lap_x, 0.075, _pants_top_z(lap_x, 0.075, hip.z + 0.088))),
        Vector((lap_x, -0.045, _pants_top_z(lap_x, -0.045, hip.z + 0.088))),
        Vector((lap_x - 0.010, -0.155, _pants_top_z(lap_x, -0.155, hip.z + 0.070))),
        buckle_slot.copy(),
    ]

    def _resample(ctrl: list[Vector], n: int = 21) -> list[Vector]:
        out_p: list[Vector] = []
        m = len(ctrl) - 1
        for i in range(n):
            u = (i / float(n - 1)) * m
            idx = min(m - 1, int(u)); t = u - idx
            p0, p1 = ctrl[max(0, idx - 1)], ctrl[idx]
            p2, p3 = ctrl[idx + 1], ctrl[min(m, idx + 2)]
            out_p.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
        return out_p

    out: list[Vector] = []
    for ctrl, ref_n in ((sh_pts, Vector((0.92, -0.15, 0.36)).normalized()), (lap_pts, Vector((0.35, 0.0, 0.94)).normalized())):
        pts = _resample(ctrl, 21)
        for i, p in enumerate(pts):
            tan = (pts[min(20, i + 1)] - pts[max(0, i - 1)]).normalized()
            side = tan.cross(ref_n)
            side = side.normalized() if side.length > 1e-5 else Vector((0.0, 1.0, 0.0))
            nrm = side.cross(tan).normalized()
            out.extend([p - side * 0.023 + nrm * 0.0018, p + side * 0.023 + nrm * 0.0018, p + side * 0.023 - nrm * 0.0018, p - side * 0.023 - nrm * 0.0018])
    return out


def _make_bevel_box(col: Any, name: str, dims: tuple[float, float, float], loc: Vector, mat: Any, parent: Any, rot_x: float = 0.0) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, (rot_x, 0.0, 0.0)
    col.objects.link(ob); ob.parent = parent
    return ob


def build_locked_seatbelt(col: Any, mats: dict[str, Any], rig: Any, sled_root: Any, pose_fn: Any, shirt_obj: Any = None, pants_obj: Any = None) -> Any:
    """Build complete taut 3-point seatbelt (shoulder + lap straps + inserted latch + anchored buckle receiver)."""
    inv_root = sled_root.matrix_world.inverted()
    bpy.context.scene.frame_set(54); pose_fn(rig, 54, {}); bpy.context.view_layer.update()
    hip_r = inv_root @ (_bone_world(rig, "spine05") or Vector((-0.47, 0.0, 0.56)))
    # Anchor right-hip buckle receiver cleanly to seat side + insert metallic latch tongue INSIDE receiver!
    b_loc = Vector((hip_r.x + 0.115, -0.214, hip_r.z + 0.022))
    buckle_slot = b_loc + Vector((0.004, 0.0, 0.036))

    v_rest = _belt_ribbon_coords(rig, inv_root, buckle_slot, shirt_obj, pants_obj)
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in v_rest]
    for seg_i in range(2):
        off = seg_i * 21 * 4
        for i in range(20):
            for k in range(4):
                bm.faces.new((verts[off + i * 4 + k], verts[off + i * 4 + (k + 1) % 4], verts[off + (i + 1) * 4 + (k + 1) % 4], verts[off + (i + 1) * 4 + k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Hero_Driver_Seatbelt_Mesh"); me.materials.append(mats["seatbelt_webbing"])
    bm.to_mesh(me); bm.free()
    belt = bpy.data.objects.new("Hero_Driver_Seatbelt", me)
    col.objects.link(belt); belt.parent = sled_root

    # Shape key tracking forward torso flexion tightly against chest (ZERO floating gap behind neck!)
    belt.shape_key_add(name="Basis", from_mix=False)
    sk_lean = belt.shape_key_add(name="Lean", from_mix=False)
    bpy.context.scene.frame_set(1445); pose_fn(rig, 1445, {}); bpy.context.view_layer.update()
    v_lean = _belt_ribbon_coords(rig, inv_root, buckle_slot, shirt_obj, pants_obj)
    for i, co in enumerate(v_lean):
        sk_lean.data[i].co = co
    max_lean = max(1.0, float(C.dummy_pose_state(1445.0)["lean_deg"]))
    for fi in sorted({1, 1040, *range(1190, 1580, 10), C.TOTAL_FRAMES}):
        sk_lean.value = C.clamp(float(C.dummy_pose_state(float(fi))["lean_deg"]) / max_lean, 0.0, 1.0)
        sk_lean.keyframe_insert("value", frame=fi)
    SA.set_fcurve_interp(me.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Anchored buckle stalk -> receiver housing -> inserted metallic latch tongue -> red release button + upper B-pillar D-ring
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Stalk", (0.036, 0.012, 0.140), b_loc + Vector((-0.012, 0.008, -0.095)), mats["seatbelt_webbing"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Housing", (0.048, 0.022, 0.068), b_loc, mats["steering_hub_polymer"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Latch", (0.040, 0.010, 0.040), b_loc + Vector((0.002, -0.001, 0.026)), mats["seatbelt_buckle"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Button", (0.024, 0.024, 0.016), b_loc + Vector((0.0, -0.003, 0.022)), mats["engine_valve_red"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Upper_DRing", (0.040, 0.022, 0.056), Vector((-0.575, 0.180, 1.038)), mats["seatbelt_buckle"], sled_root)
    return belt
