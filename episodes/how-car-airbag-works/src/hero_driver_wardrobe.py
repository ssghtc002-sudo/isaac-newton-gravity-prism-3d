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
    """Photoreal rich warm peach-olive AgX skin (`Val ~0.58`, `SSS 0.24 Random Walk (Skin)`, Rough 0.44 + fine pores)."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    seen, ref_obj = set(), (body_obj if body_obj is not None else local_root)
    skin_vals = (
        ("Roughness", 0.44), ("Specular IOR Level", 0.34), ("Subsurface Weight", 0.24),
        ("SSS strength", 0.24), ("Subsurface Scale", 0.0032), ("SSS scale", 0.0032),
        ("Clearcoat", 0.0), ("Pore scale", 520.0), ("Pore strength", 0.26),
    )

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
                n.inputs["Gamma"].default_value = 1.42
            elif n.type == "HUE_SAT" and n.name.startswith("AgX_Warm_"):
                n.inputs["Hue"].default_value, n.inputs["Saturation"].default_value, n.inputs["Value"].default_value = 0.491, 1.24, 0.56
            elif n.type == "BSDF_PRINCIPLED":
                if hasattr(n, "subsurface_method"):
                    try:
                        n.subsurface_method = "RANDOM_WALK_SKIN"
                    except Exception:
                        pass
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.42, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.491, 1.24, 0.56
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_SkinAO"):
                    src_c = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
                    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.06
                    mx = nt.nodes.new("ShaderNodeMix")
                    mx.name, mx.data_type, mx.blend_type, mx.clamp_factor = "AgX_SkinAO_Mix", "RGBA", "MULTIPLY", True
                    mx.inputs[0].default_value = 0.42
                    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.34, 0.27, 1.0), (0.94, 0.78, 0.65, 1.0))
                    nt.links.new(src_c, mx.inputs[6]); nt.links.new(ao_col, mx.inputs[7]); nt.links.new(mx.outputs[2], bc)
                r_in = n.inputs.get("Roughness")
                if r_in and not (r_in.is_linked and r_in.links[0].from_node.name.startswith("AgX_SkinR")):
                    for lk in list(r_in.links):
                        nt.links.remove(lk)
                    rn = MV.noise(nt, MV.obj_vec(nt, ref_obj, (1.0, 1.0, 1.0)), 140.0, 5.0, 0.60).outputs["Fac"]
                    mr = nt.nodes.new("ShaderNodeMapRange"); mr.name = "AgX_SkinR_Map"
                    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.22, 0.78
                    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.40, 0.48
                    nt.links.new(rn, mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], r_in)
                for sock, val in (("Subsurface Weight", 0.24), ("Subsurface Scale", 0.0032), ("Subsurface Radius", (1.00, 0.35, 0.20))):
                    if sock in n.inputs:
                        for lk in list(n.inputs[sock].links):
                            nt.links.remove(lk)
                        n.inputs[sock].default_value = val
                for sock, val in skin_vals:
                    if sock not in ("Roughness", "Subsurface Weight", "Subsurface Scale") and sock in n.inputs and not n.inputs[sock].is_linked:
                        n.inputs[sock].default_value = val
                chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 180.0, 6.0, 0.09, 0.0006, rough=0.58, tag="AgX_SkinGrain_")
                chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 640.0, 10.0, 0.22, 0.00035, rough=0.64, tag="AgX_Pore_")

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1:
                slot.material = slot.material.copy()
            _walk(slot.material.node_tree)


def _rebuild_clean_cloth_mat(
    obj: Any, mat_name: str, rgb: tuple[float, float, float], rough_range: tuple[float, float],
    sheen: float, root: Any, *, twill: bool = False, weave_scale: float = 24.0, pbr_id: str = "Fabric004",
) -> None:
    """Apply UV-locked real 2K CC0 woven fabric/leather PBR (fine 2.5x denim weave, Rough 0.80-0.92, Sheen 0.42)."""
    if obj is None or not hasattr(obj, "material_slots"):
        return
    from airbag_mat_pbr import _pbr_base
    tint = (rgb[0], rgb[1], rgb[2], 1.0)
    mat, nt, bsdf, _ = _pbr_base(
        mat_name, "ambientcg", pbr_id, scale=weave_scale, tint=tint, box=False,
        rough_mult=1.0, rough_fb=0.5 * (rough_range[0] + rough_range[1]), rough_range=rough_range,
        norm_str=1.15 if twill else 1.25, sheen=sheen, ao_dist=0.14, coord_obj=None,
    )
    stint = (min(1.0, rgb[0] * 1.25), min(1.0, rgb[1] * 1.25), min(1.0, rgb[2] * 1.25), 1.0)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.06 if twill else 0.08),
        (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.62), (("Sheen Tint",), stint), (("Coat Weight",), 0.0),
    ))
    uv_s = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if twill:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 165.0, 0.8
        nt.links.new(uv_s, wv.inputs["Vector"])
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.34, 0.00055, prev_n)
    else:
        MV.add_bump(nt, MV.noise(nt, uv_s, 360.0, 7.0, 0.64).outputs["Fac"], bsdf, 0.14, 0.0004, prev_n)
    for slot in obj.material_slots:
        slot.material = mat


def _shade_hair_fibrous(obj: Any, rgb: tuple[float, float, float], rough: float, spec: float, root: Any) -> None:
    """Deep dark espresso combed hair (`Base (0.010,0.006,0.003)`, Aniso 0.65 UV tangent, ZERO flat grey temple patch)."""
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
        for lk in list(bsdf.inputs["Base Color"].links) + list(bsdf.inputs["Roughness"].links):
            nt.links.remove(lk)
        uv_s = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (14.0, 110.0, 1.0)
        nt.links.new(uv_s, mp.inputs["Vector"])
        str_n = MV.noise(nt, mp.outputs["Vector"], 2.4, detail=8.0, rough=0.62, dist=0.25).outputs["Fac"]
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "X", 28.0, 3.2
        nt.links.new(uv_s, wv.inputs["Vector"])
        fib = MV.mix_n(nt, "FLOAT", 0.52, 0.0, 1.0, a_sock=str_n, b_sock=wv.outputs["Fac"])
        c_lo, c_hi = (rgb[0] * 0.55, rgb[1] * 0.55, rgb[2] * 0.55, 1.0), (rgb[0] * 1.45, rgb[1] * 1.40, rgb[2] * 1.30, 1.0)
        strands = MV.mix_n(nt, "RGBA", MV.map_range(nt, fib, 0.18, 0.84, 0.0, 1.0), c_lo, c_hi)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.045
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.12, 0.85, 0.0, 1.0, "SMOOTHSTEP"), (0.0025, 0.0014, 0.0008, 1.0), c_hi, b_sock=strands), bsdf.inputs["Base Color"])
        a_in = bsdf.inputs.get("Alpha")
        if a_in and a_in.is_linked:
            a_src = a_in.links[0].from_socket; nt.links.remove(a_in.links[0])
            nt.links.new(MV.map_range(nt, a_src, 0.24, 0.66, 0.0, 1.0, "SMOOTHSTEP"), a_in)
        nt.links.new(MV.map_range(nt, fib, 0.15, 0.85, max(0.28, rough - 0.05), min(0.55, rough + 0.08), "SMOOTHSTEP"), bsdf.inputs["Roughness"])
        MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), spec), (("Anisotropic",), 0.65), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0)))
        if "Tangent" in bsdf.inputs:
            tan = nt.nodes.new("ShaderNodeTangent"); tan.direction_type, tan.uv_map = "UV_MAP", "UVMap"
            nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
        n_prev = MV.add_bump(nt, fib, bsdf, 0.70, 0.0022)
        MV.add_bump(nt, MV.noise(nt, mp.outputs["Vector"], 7.5, 6.0, 0.65).outputs["Fac"], bsdf, 0.38, 0.0008, n_prev)


def apply_driver_wardrobe_and_clipping_fix(body: Any, equipped: dict[str, Any], sled_root: Any) -> None:
    """Enforce rich warm AgX skin, deep espresso stranded hair, dark indigo denim twill + olive shirt & zero clipping."""
    warm_grade_driver_skin(body, sled_root)
    _rebuild_clean_cloth_mat(equipped.get("Shirt"), "Mat_Driver_Olive_Jacket", (0.018, 0.025, 0.020), (0.82, 0.92), 0.44, sled_root, twill=False, weave_scale=26.0, pbr_id="Fabric004")
    _rebuild_clean_cloth_mat(equipped.get("Pants"), "Mat_Driver_Indigo_Denim", (0.008, 0.014, 0.028), (0.84, 0.90), 0.24, sled_root, twill=True, weave_scale=26.0, pbr_id="Fabric004")
    _rebuild_clean_cloth_mat(equipped.get("Shoes"), "Mat_Driver_Dark_Boots", (0.012, 0.011, 0.010), (0.46, 0.60), 0.04, sled_root, twill=False, weave_scale=14.0, pbr_id="Leather034D")
    _shade_hair_fibrous(equipped.get("Hair"), (0.010, 0.006, 0.0035), 0.34, 0.13, sled_root)
    _shade_hair_fibrous(equipped.get("Eyebrows"), (0.010, 0.006, 0.0035), 0.46, 0.12, sled_root)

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
    """Compute surface-hugging continuous 3-point shoulder + lap seatbelt straps anchored into bucket-seat shoulder bolster."""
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

    # 1. Shoulder strap: tucked neatly into seat-back upper bolster (ZERO stray floating B-pillar box!)
    sh_top_z = _shirt_top_z(sh_l.x + 0.02, 0.12, sh_l.z + 0.032)
    ch_z_hi, ch_z_lo = 0.5 * (ch_u.z + ch_m.z) + 0.045, ch_m.z - 0.04
    sh_pts = [
        Vector((sh_l.x - 0.060, 0.148, sh_top_z - 0.035)),
        Vector((sh_l.x + 0.025, 0.125, sh_top_z)),
        Vector((_shirt_x(0.065, ch_z_hi, ch_u.x + 0.145), 0.065, ch_z_hi)),
        Vector((_shirt_x(-0.040, ch_z_lo, ch_m.x + 0.155), -0.040, ch_z_lo)),
        Vector((_shirt_x(-0.135, hip.z + 0.125, hip.x + 0.135), -0.135, hip.z + 0.125)),
        buckle_slot.copy(),
    ]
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
    """Build complete taut 3-point seatbelt (shoulder + lap straps + anchored buckle receiver; ZERO stray floating B-pillar box)."""
    inv_root = sled_root.matrix_world.inverted()
    bpy.context.scene.frame_set(54); pose_fn(rig, 54, {}); bpy.context.view_layer.update()
    hip_r = inv_root @ (_bone_world(rig, "spine05") or Vector((-0.47, 0.0, 0.56)))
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

    belt.shape_key_add(name="Basis", from_mix=False)
    sk_lean = belt.shape_key_add(name="Lean", from_mix=False)
    bpy.context.scene.frame_set(1360); pose_fn(rig, 1360, {}); bpy.context.view_layer.update()
    v_lean = _belt_ribbon_coords(rig, inv_root, buckle_slot, shirt_obj, pants_obj)
    for i, co in enumerate(v_lean):
        sk_lean.data[i].co = co
    max_lean = max(1.0, float(C.dummy_pose_state(1360.0)["lean_deg"]))
    for fi in sorted({1, 1040, *range(1190, 1580, 10), C.TOTAL_FRAMES}):
        sk_lean.value = C.clamp(float(C.dummy_pose_state(float(fi))["lean_deg"]) / max_lean, 0.0, 1.0)
        sk_lean.keyframe_insert("value", frame=fi)
    SA.set_fcurve_interp(me.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")

    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Stalk", (0.036, 0.012, 0.140), b_loc + Vector((-0.012, 0.008, -0.095)), mats["seatbelt_webbing"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Housing", (0.048, 0.022, 0.068), b_loc, mats["steering_hub_polymer"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Latch", (0.040, 0.010, 0.040), b_loc + Vector((0.002, -0.001, 0.026)), mats["seatbelt_buckle"], sled_root)
    _make_bevel_box(col, "Hero_Seatbelt_Buckle_Button", (0.024, 0.024, 0.016), b_loc + Vector((0.0, -0.003, 0.022)), mats["engine_valve_red"], sled_root)
    return belt
