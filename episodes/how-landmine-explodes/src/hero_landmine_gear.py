"""hero_landmine_gear.py — 2K Woven Military Fatigues, 3D Tactical Chest Rig/Collar/Belt & Body Mask (<= 240 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import landmine_contract as C


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def build_combat_fabric_mat(
    name: str,
    tint: tuple[float, float, float, float],
    rough: float = 0.88,
    sheen: float = 0.40,
    uv_scale: float = 14.0,
    weave_str: float = 0.55,
    use_box: bool = False,
    extra_norm_path: Path | None = None,
    ripstop_scale: float = 170.0,
    bump_dist: float = 0.0010,
) -> Any:
    """Real 2K woven military ripstop/Cordura PBR (Rough 0.84-0.94, Sheen 0.40, fine 2K weave + dirt, ZERO corduroy)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")

    maps: dict[str, Path] = {}
    for src, aid in (("polyhaven", "rough_linen"), ("ambientcg", "Fabric031"), ("polyhaven", "hessian_230")):
        try:
            maps = cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
            if maps: break
        except Exception:
            continue

    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object" if use_box else "UV"], mp.inputs["Vector"])

    base_s = None
    if "albedo" in maps:
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True)
        if use_box: tx.projection, tx.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tx.outputs["Color"], bw.inputs["Color"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.10, 0.75
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.74, 1.06
        nt.links.new(bw.outputs["Val"], mr.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(mr.outputs["Result"], mx.inputs[6]); base_s = mx.outputs[2]
    else:
        bsdf.inputs["Base Color"].default_value = tint

    # Object-space height + blast-facing (-Y front) proving-ground dirt dust & heavy charcoal blast soot + deep AO
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
    low_z = nt.nodes.new("ShaderNodeMapRange"); low_z.clamp, low_z.interpolation_type = True, "SMOOTHSTEP"
    low_z.inputs["From Min"].default_value, low_z.inputs["From Max"].default_value, low_z.inputs["To Min"].default_value, low_z.inputs["To Max"].default_value = 0.12, 1.24, 1.0, 0.30
    nt.links.new(sep_o.outputs["Z"], low_z.inputs["Value"])
    front_y = nt.nodes.new("ShaderNodeMapRange"); front_y.clamp, front_y.interpolation_type = True, "SMOOTHSTEP"
    front_y.inputs["From Min"].default_value, front_y.inputs["From Max"].default_value, front_y.inputs["To Min"].default_value, front_y.inputs["To Max"].default_value = -0.22, 0.14, 1.0, 0.24
    nt.links.new(sep_o.outputs["Y"], front_y.inputs["Value"])

    n_var = nt.nodes.new("ShaderNodeTexNoise"); n_var.inputs["Scale"].default_value, n_var.inputs["Detail"].default_value, n_var.inputs["Roughness"].default_value = 4.8, 6.0, 0.68
    nt.links.new(tc.outputs["Object"], n_var.inputs["Vector"])
    mv = nt.nodes.new("ShaderNodeMapRange"); mv.clamp = True
    mv.inputs["From Min"].default_value, mv.inputs["From Max"].default_value, mv.inputs["To Min"].default_value, mv.inputs["To Max"].default_value = 0.22, 0.78, 0.74, 1.08
    nt.links.new(n_var.outputs["Fac"], mv.inputs["Value"])
    dirt_r = nt.nodes.new("ShaderNodeMapRange"); dirt_r.clamp, dirt_r.interpolation_type = True, "SMOOTHSTEP"
    dirt_r.inputs["From Min"].default_value, dirt_r.inputs["From Max"].default_value, dirt_r.inputs["To Min"].default_value, dirt_r.inputs["To Max"].default_value = 0.34, 0.76, 0.0, 0.56
    nt.links.new(n_var.outputs["Fac"], dirt_r.inputs["Value"])
    dirt_m = nt.nodes.new("ShaderNodeMath"); dirt_m.operation, dirt_m.use_clamp = "MULTIPLY", True
    nt.links.new(dirt_r.outputs["Result"], dirt_m.inputs[0]); nt.links.new(low_z.outputs["Result"], dirt_m.inputs[1])

    n_soot = nt.nodes.new("ShaderNodeTexNoise"); n_soot.inputs["Scale"].default_value, n_soot.inputs["Detail"].default_value, n_soot.inputs["Roughness"].default_value, n_soot.inputs["Distortion"].default_value = 7.2, 6.0, 0.72, 0.65
    nt.links.new(tc.outputs["Object"], n_soot.inputs["Vector"])
    soot_r = nt.nodes.new("ShaderNodeMapRange"); soot_r.clamp, soot_r.interpolation_type = True, "SMOOTHSTEP"
    soot_r.inputs["From Min"].default_value, soot_r.inputs["From Max"].default_value, soot_r.inputs["To Min"].default_value, soot_r.inputs["To Max"].default_value = 0.36, 0.76, 0.0, 0.64
    nt.links.new(n_soot.outputs["Fac"], soot_r.inputs["Value"])
    soot_m = nt.nodes.new("ShaderNodeMath"); soot_m.operation, soot_m.use_clamp = "MULTIPLY", True
    nt.links.new(soot_r.outputs["Result"], soot_m.inputs[0]); nt.links.new(front_y.outputs["Result"], soot_m.inputs[1])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.16
    ao_mr = nt.nodes.new("ShaderNodeMapRange"); ao_mr.clamp = True
    ao_mr.inputs["From Min"].default_value, ao_mr.inputs["From Max"].default_value, ao_mr.inputs["To Min"].default_value, ao_mr.inputs["To Max"].default_value = 0.14, 0.88, 0.22, 1.0
    nt.links.new(ao.outputs["AO"], ao_mr.inputs["Value"])
    mul_ao = nt.nodes.new("ShaderNodeMath"); mul_ao.operation = "MULTIPLY"
    nt.links.new(mv.outputs["Result"], mul_ao.inputs[0]); nt.links.new(ao_mr.outputs["Result"], mul_ao.inputs[1])

    col_mx = nt.nodes.new("ShaderNodeMix"); col_mx.data_type, col_mx.blend_type, col_mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    col_mx.inputs[6].default_value = tint
    if base_s is not None: nt.links.new(base_s, col_mx.inputs[6])
    nt.links.new(mul_ao.outputs["Value"], col_mx.inputs[7])
    dirt_mx = nt.nodes.new("ShaderNodeMix"); dirt_mx.data_type, dirt_mx.inputs[7].default_value = "RGBA", (0.082, 0.060, 0.034, 1.0)
    nt.links.new(dirt_m.outputs["Value"], dirt_mx.inputs[0]); nt.links.new(col_mx.outputs[2], dirt_mx.inputs[6])
    soot_mx = nt.nodes.new("ShaderNodeMix"); soot_mx.data_type, soot_mx.inputs[7].default_value = "RGBA", (0.010, 0.0095, 0.009, 1.0)
    nt.links.new(soot_m.outputs["Value"], soot_mx.inputs[0]); nt.links.new(dirt_mx.outputs[2], soot_mx.inputs[6])
    nt.links.new(soot_mx.outputs[2], bsdf.inputs["Base Color"])

    if "roughness" in maps:
        tr = nt.nodes.new("ShaderNodeTexImage"); ri = bpy.data.images.load(str(maps["roughness"]), check_existing=True); ri.colorspace_settings.name = "Non-Color"; tr.image = ri
        if use_box: tr.projection, tr.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        rm = nt.nodes.new("ShaderNodeMapRange"); rm.clamp = True
        rm.inputs["From Min"].default_value, rm.inputs["From Max"].default_value = 0.10, 0.90
        rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = max(0.85, rough - 0.03), min(0.95, rough + 0.05)
        nt.links.new(tr.outputs["Color"], rm.inputs["Value"]); nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = float(rough)

    norm_s = None
    if "normal" in maps:
        tn = nt.nodes.new("ShaderNodeTexImage"); ni = bpy.data.images.load(str(maps["normal"]), check_existing=True); ni.colorspace_settings.name = "Non-Color"; tn.image = ni
        if use_box: tn.projection, tn.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        if not use_box:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.72
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_s = nm.outputs["Normal"]
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tn.outputs["Color"], sep.inputs["Color"])
            bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value, bn.inputs["Distance"].default_value = 0.50, 0.0015
            nt.links.new(sep.outputs["Red"], bn.inputs["Height"]); norm_s = bn.outputs["Normal"]
    if extra_norm_path and extra_norm_path.is_file() and not use_box:
        te = nt.nodes.new("ShaderNodeTexImage"); ei = bpy.data.images.load(str(extra_norm_path), check_existing=True); ei.colorspace_settings.name = "Non-Color"; te.image = ei
        nt.links.new(tc.outputs["UV"], te.inputs["Vector"])
        se = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(te.outputs["Color"], se.inputs["Color"])
        be = nt.nodes.new("ShaderNodeBump"); be.inputs["Strength"].default_value, be.inputs["Distance"].default_value = 0.72, 0.0024
        nt.links.new(se.outputs["Red"], be.inputs["Height"])
        if norm_s is not None: nt.links.new(norm_s, be.inputs["Normal"])
        norm_s = be.outputs["Normal"]

    # Non-aliasing fine isotropic micro-weave grain + broad organic macro cloth-fold bump (ZERO corduroy TexWave!)
    ng = nt.nodes.new("ShaderNodeTexNoise"); ng.inputs["Scale"].default_value, ng.inputs["Detail"].default_value, ng.inputs["Roughness"].default_value = 280.0, 6.0, 0.68
    nt.links.new(tc.outputs["Object"], ng.inputs["Vector"])
    bp_w = nt.nodes.new("ShaderNodeBump"); bp_w.inputs["Strength"].default_value, bp_w.inputs["Distance"].default_value = float(weave_str), float(bump_dist)
    nt.links.new(ng.outputs["Fac"], bp_w.inputs["Height"])
    if norm_s is not None: nt.links.new(norm_s, bp_w.inputs["Normal"])

    nf = nt.nodes.new("ShaderNodeTexNoise"); nf.inputs["Scale"].default_value, nf.inputs["Detail"].default_value, nf.inputs["Roughness"].default_value, nf.inputs["Distortion"].default_value = 5.8, 4.0, 0.56, 1.55
    nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])
    bp_f = nt.nodes.new("ShaderNodeBump"); bp_f.inputs["Strength"].default_value, bp_f.inputs["Distance"].default_value = 0.54, 0.0062
    nt.links.new(nf.outputs["Fac"], bp_f.inputs["Height"]); nt.links.new(bp_w.outputs["Normal"], bp_f.inputs["Normal"])
    nt.links.new(bp_f.outputs["Normal"], bsdf.inputs["Normal"])

    sh_tint = (min(0.18, tint[0] * 1.15), min(0.18, tint[1] * 1.15), min(0.18, tint[2] * 1.15), 1.0)
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.22), ("Specular Tint", sh_tint),
                     ("Sheen Weight", float(sheen)), ("Sheen Roughness", 0.84), ("Sheen Tint", sh_tint), ("Coat Weight", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def mask_clothed_body_vertices(body_obj: Any, shirt_obj: Any = None) -> int:
    """Hide covered torso/waist/legs/feet ONLY — preserve 100% continuous arm/bicep skin (ZERO jagged cuff hole!)."""
    if body_obj is None or body_obj.type != "MESH":
        return 0
    vg_names = {g.index: g.name for g in body_obj.vertex_groups}
    hide_tokens = ("def-spine", "def-pelvis", "def-breast", "def-thigh", "def-shin", "def-foot", "def-toe", "joint-pelvis", "joint-spine")
    keep_tokens = ("def-spine.004", "def-spine.005", "def-spine.006", "neck", "head", "upper_arm", "forearm", "hand", "finger", "thumb")

    mask_vg = body_obj.vertex_groups.get("Masked_ClothedBody") or body_obj.vertex_groups.new(name="Masked_ClothedBody")
    if len(body_obj.data.vertices):
        mask_vg.remove(range(len(body_obj.data.vertices)))
    masked = 0
    for v in body_obj.data.vertices:
        z, ax = v.co.z, abs(v.co.x)
        if z >= 1.505 or (z >= 1.430 and ax < 0.095):
            continue  # Preserve head & bare neck cleanly
        if ax >= 0.185 and z >= 0.90:
            continue  # Preserve 100% intact deltoids, biceps, sleeves, elbows & forearms (ZERO cuff sawtooth!)
        w_hide, w_keep = 0.0, 0.0
        for g in v.groups:
            nm = vg_names.get(g.group, "").lower()
            if any(k in nm for k in keep_tokens): w_keep += g.weight
            elif any(h in nm for h in hide_tokens): w_hide += g.weight
        if (w_hide > 0.25 and w_keep < 0.18) or (z < 1.38 and ax < 0.175 and w_keep < 0.15):
            mask_vg.add([v.index], 1.0, "REPLACE"); masked += 1

    mod = body_obj.modifiers.get("Mask_ClothedSkin") or body_obj.modifiers.new("Mask_ClothedSkin", type="MASK")
    mod.vertex_group, mod.invert_vertex_group = mask_vg.name, True
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
    if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx:
        body_obj.modifiers.move(cur_idx, arm_idx)
    return masked


def shrink_shirt_under_vest(shirt_obj: Any) -> int:
    """Shrink shirt torso -14mm under chest rig with matching spine weights + add clean 3.2mm Solidify rolled cuff."""
    if shirt_obj is None or shirt_obj.type != "MESH":
        return 0
    me = shirt_obj.data
    vg_s2 = shirt_obj.vertex_groups.get("DEF-spine.002") or shirt_obj.vertex_groups.new(name="DEF-spine.002")
    vg_s3 = shirt_obj.vertex_groups.get("DEF-spine.003") or shirt_obj.vertex_groups.new(name="DEF-spine.003")
    all_vgs = list(shirt_obj.vertex_groups)
    shrunk = 0
    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        ax = abs(x)
        # Smooth mask for shirt regions covered by cummerbund (z=1.10..1.33) or front/back plates (z=1.10..1.42, |x|<0.15)
        wz_cb = C.smoothstep(1.090, 1.125, z) * (1.0 - C.smoothstep(1.305, 1.345, z))
        wx_cb = 1.0 - C.smoothstep(0.180, 0.225, ax)
        wz_pl = C.smoothstep(1.095, 1.135, z) * (1.0 - C.smoothstep(1.395, 1.430, z))
        wx_pl = 1.0 - C.smoothstep(0.125, 0.160, ax)
        cov = max(wz_cb * wx_cb, wz_pl * wx_pl)
        if cov > 0.01:
            rad_v = Vector((x, y + 0.025, 0.0))
            if rad_v.length > 1e-4:
                v.co = v.co - rad_v.normalized() * (0.015 * cov)
            shrunk += 1
            if cov > 0.65:
                for vg in all_vgs:
                    if vg not in (vg_s2, vg_s3):
                        vg.remove([v.index])
                t_sp = C.clamp((z - 1.16) / 0.18, 0.0, 1.0)
                vg_s2.add([v.index], 1.0 - t_sp, "REPLACE")
                vg_s3.add([v.index], t_sp, "REPLACE")
        elif ax > 0.195:
            # Relax & soften short-sleeve drape over deltoid/bicep so supine left sleeve never pinches like a cap-sleeve
            w_sl = C.smoothstep(0.195, 0.255, ax)
            w_hem = C.smoothstep(0.245, 0.315, ax)
            v.co = v.co + v.normal * (0.0085 * w_sl) + Vector((0.006 * w_hem * (1.0 if x > 0.0 else -1.0), 0.0, -0.014 * w_hem))
    me.update()
    cs = shirt_obj.modifiers.get("Shirt_DeltoidSmooth") or shirt_obj.modifiers.new("Shirt_DeltoidSmooth", type="CORRECTIVE_SMOOTH")
    cs.factor, cs.iterations, cs.smooth_type = 0.48, 4, "LENGTH_WEIGHTED"
    sol = shirt_obj.modifiers.get("Shirt_CuffSolidify") or shirt_obj.modifiers.new("Shirt_CuffSolidify", type="SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = 0.0028, -0.45, True
    return shrunk


def _ring_band(bm: Any, z0: float, z1: float, rx_fn: Any, ry_f_fn: Any, ry_b_fn: Any, segs: int = 32, nz: int = 4, mat_idx: int = 0) -> None:
    rings = []
    for iz in range(nz + 1):
        u, z = iz / float(nz), C.lerp(z0, z1, iz / float(nz))
        rx, ryf, ryb = rx_fn(u), ry_f_fn(u), ry_b_fn(u)
        rings.append([bm.verts.new((rx * math.cos(2 * math.pi * i / segs), (ryf if math.sin(2 * math.pi * i / segs) < 0.0 else ryb) * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for iz in range(nz):
        r0, r1 = rings[iz], rings[iz + 1]
        for i in range(segs):
            inext = (i + 1) % segs; bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])).material_index = mat_idx


def _add_beveled_box(bm: Any, center: Vector, size: tuple[float, float, float], mat_idx: int = 0, bev: float = 0.005) -> None:
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bev, 0.25 * min(size)), segments=2, affect="EDGES", clamp_overlap=True)
    vmap = [bm.verts.new(v.co + center) for v in tmp.verts]
    for f in tmp.faces: bm.faces.new([vmap[v.index] for v in f.verts]).material_index = mat_idx
    tmp.free()


def _finalize_rigged_gear(name: str, bm: Any, mats: list[Any], body_obj: Any, arm: Any, col: Any, weights_fn: Any, solidify: float = 0.0) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_l = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            p = lp.vert.co
            u, v = ((p.y, p.z) if (ax >= ay and ax >= az) else ((p.x, p.z) if ay >= az else (p.x, p.y)))
            lp[uv_l].uv = (u * 4.0, v * 4.0)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(obj)
    vgs: dict[str, Any] = {}
    for v in me.vertices:
        for gn, wt in weights_fn(v.co).items():
            if wt > 0.005:
                vg = vgs.get(gn) or obj.vertex_groups.new(name=gn); vgs[gn] = vg; vg.add([v.index], min(1.0, wt), "REPLACE")
    if solidify > 0.0:
        sol = obj.modifiers.new("Gear_Wall", type="SOLIDIFY"); sol.thickness, sol.offset = solidify, 1.0
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def build_tactical_combat_gear(body_obj: Any, arm: Any, col: Any, mat_olive: Any, mat_coyote: Any, mat_dark: Any) -> list[Any]:
    """Build BDU collar, expanded Cordura plate carrier (clears shirt + wrap-around dark MOLLE) & slim tactical belt."""
    if body_obj is None or arm is None:
        return []
    out: list[Any] = []

    bm_col = bmesh.new()
    _ring_band(bm_col, 1.428, 1.505, lambda u: C.lerp(0.106, 0.080, u), lambda u: C.lerp(0.102, 0.080, u), lambda u: C.lerp(0.095, 0.076, u), segs=28, nz=3, mat_idx=0)
    out.append(_finalize_rigged_gear("Dummy_Gear_Collar", bm_col, [mat_olive], body_obj, arm, col,
                                     lambda p: {"DEF-spine.003": 1.0 - C.clamp((p.z - 1.44) / 0.06, 0.0, 0.7), "DEF-spine.004": C.clamp((p.z - 1.44) / 0.06, 0.0, 0.7)}, solidify=0.005))

    bm_rig = bmesh.new()
    # Expanded lower cummerbund stopping cleanly below armpits (z=1.115..1.318, rx=0.204..0.214 -> ZERO shirt clipping!)
    _ring_band(bm_rig, 1.115, 1.318, lambda u: C.lerp(0.204, 0.214, u), lambda u: C.lerp(0.196, 0.202, u), lambda u: C.lerp(0.142, 0.146, u), segs=36, nz=4, mat_idx=0)
    # 4 wrap-around rows of dark MOLLE PALS webbing loops + top/bottom edge trim on cummerbund
    for mz in (1.124, 1.168, 1.214, 1.260, 1.306):
        u_m = C.clamp((mz - 1.115) / 0.203, 0.0, 1.0)
        rx_m, ryf_m, ryb_m = C.lerp(0.210, 0.220, u_m), C.lerp(0.201, 0.207, u_m), C.lerp(0.147, 0.151, u_m)
        _ring_band(bm_rig, mz - 0.008, mz + 0.008, lambda _u, _r=rx_m: _r, lambda _u, _r=ryf_m: _r, lambda _u, _r=ryb_m: _r, segs=36, nz=1, mat_idx=1)
    # Front & back ballistic armor plate bags sitting proud of torso (|x|<=0.140 clears deltoids/armpits!)
    _add_beveled_box(bm_rig, Vector((0.0, -0.204, 1.278)), (0.276, 0.028, 0.292), mat_idx=0, bev=0.009)
    _add_beveled_box(bm_rig, Vector((0.0,  0.146, 1.282)), (0.264, 0.026, 0.284), mat_idx=0, bev=0.009)
    for s in (-1.0, 1.0):
        _add_beveled_box(bm_rig, Vector((s * 0.114, -0.106, 1.430)), (0.058, 0.172, 0.022), mat_idx=0, bev=0.005)
        _add_beveled_box(bm_rig, Vector((s * 0.114,  0.050, 1.428)), (0.058, 0.162, 0.022), mat_idx=0, bev=0.005)
        _add_beveled_box(bm_rig, Vector((s * 0.114, -0.208, 1.396)), (0.044, 0.018, 0.032), mat_idx=1, bev=0.003)
        for sy in (-0.115, -0.040, 0.035):
            _add_beveled_box(bm_rig, Vector((s * 0.214, sy, 1.216)), (0.014, 0.012, 0.194), mat_idx=1, bev=0.002)
    for mx in (-0.088, 0.0, 0.088):
        _add_beveled_box(bm_rig, Vector((mx, -0.230, 1.202)), (0.074, 0.042, 0.128), mat_idx=0, bev=0.006)
        _add_beveled_box(bm_rig, Vector((mx, -0.238, 1.254)), (0.070, 0.030, 0.034), mat_idx=1, bev=0.004)
        for pz in (1.164, 1.202):
            _add_beveled_box(bm_rig, Vector((mx, -0.252, pz)), (0.072, 0.008, 0.014), mat_idx=1, bev=0.002)
    _add_beveled_box(bm_rig, Vector((0.0, -0.222, 1.348)), (0.178, 0.022, 0.068), mat_idx=0, bev=0.005)
    for mz in (1.330, 1.366, 1.398):
        _add_beveled_box(bm_rig, Vector((0.0, -0.234, mz)), (0.184, 0.009, 0.013), mat_idx=1, bev=0.002)
    out.append(_finalize_rigged_gear("Dummy_Gear_ChestRig", bm_rig, [mat_coyote, mat_dark], body_obj, arm, col,
                                     lambda p: {"DEF-spine.002": 1.0 - C.clamp((p.z - 1.16) / 0.18, 0.0, 1.0), "DEF-spine.003": C.clamp((p.z - 1.16) / 0.18, 0.0, 1.0)}, solidify=0.005))

    # Slim 3.8cm tactical nylon webbing waist belt with matte Cobra buckle & dark stitched edge trim + belt keepers
    bm_belt = bmesh.new()
    _ring_band(bm_belt, 0.996, 1.034, lambda _u: 0.184, lambda _u: 0.165, lambda _u: 0.123, segs=36, nz=2, mat_idx=0)
    for bz in (0.996, 1.034):
        _ring_band(bm_belt, bz - 0.0022, bz + 0.0022, lambda _u: 0.1855, lambda _u: 0.1665, lambda _u: 0.1245, segs=36, nz=1, mat_idx=1)
    _add_beveled_box(bm_belt, Vector((0.0, -0.170, 1.015)), (0.056, 0.012, 0.043), mat_idx=1, bev=0.0025)
    _add_beveled_box(bm_belt, Vector((0.0, -0.175, 1.015)), (0.022, 0.006, 0.026), mat_idx=0, bev=0.0015)
    for ang_d in (-52.0, -118.0, 52.0, 118.0):
        a = math.radians(ang_d); ca, sa = math.cos(a), math.sin(a)
        _add_beveled_box(bm_belt, Vector((0.186 * sa, -(0.167 if ca > 0 else 0.125) * ca, 1.015)), (0.014, 0.014, 0.044), mat_idx=1, bev=0.002)
    out.append(_finalize_rigged_gear("Dummy_Gear_WaistBelt", bm_belt, [mat_coyote, mat_dark], body_obj, arm, col,
                                     lambda p: {"DEF-spine": 0.60, "DEF-spine.001": 0.40}, solidify=0.0028))
    return out
