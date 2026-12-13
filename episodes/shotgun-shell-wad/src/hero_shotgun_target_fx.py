"""hero_shotgun_target_fx.py — Target Buzzcut, 3D Eyebrows, Beat-4 Lights, Vest-Locked Sparks/Wisps & Dirt Clumps."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import shotgun_contract as C
import studio_animation as SA


def _set_vals(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def purge_hair_and_paint_buzzcut(meshes: list[Any], body_obj: Any) -> list[Any]:
    """Delete banana-peel hair meshes & paint feathered dark buzzcut ScalpBuzzMask."""
    kept, removed = [], []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("afro", "hair", "dread", "wig")):
            removed.append(obj.name); md = obj.data if obj.type == "MESH" else None
            obj.hide_render = obj.hide_viewport = True; bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
            continue
        kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        me = body_obj.data
        attr = me.attributes.get("ScalpBuzzMask") or me.attributes.new(name="ScalpBuzzMask", type="FLOAT", domain="POINT")
        vals = [0.0] * len(me.vertices)
        for i, v in enumerate(me.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            if z >= 1.635 and y >= -0.140:
                u_y = C.clamp((y + 0.118) / 0.142, 0.0, 1.0)
                z_line = 1.750 - 0.072 * u_y + 0.008 * ((abs(x) / 0.085) ** 2)
                vals[i] = C.smoothstep(z_line - 0.018, z_line + 0.018, z) * C.smoothstep(-0.140, -0.106, y)
        attr.data.foreach_set("value", vals); me.update()
    print(f"[TargetFX] Purged hair meshes {removed} (remaining hair=0); painted ScalpBuzzMask.", flush=True)
    return kept


def build_sculpted_eyebrows(arm: Any, col: Any, meshes: list[Any]) -> list[Any]:
    """Build 2 fitted 3D dark eyebrows flush on brow ridges & animate shock lift + wide-eyed dazed settle at f=935."""
    pb = arm.pose.bones.get("DEF-spine.006")
    if pb is None:
        return []
    for o in meshes:
        if "eyebrow" in o.name.lower():
            o.hide_render = o.hide_viewport = True
    human = next((o for o in meshes if o.name.lower() == "human"), None)
    deps, bone_inv, brow_pts = bpy.context.evaluated_depsgraph_get(), (arm.matrix_world @ pb.matrix).inverted(), []
    if human is not None and human.type == "MESH":
        eo = human.evaluated_get(deps); me, mw = eo.to_mesh(), eo.matrix_world
        brow_pts = [bp for v in me.vertices for bp in (bone_inv @ (mw @ v.co),) if 0.036 <= bp.y <= 0.074 and bp.z >= 0.055 and abs(bp.x) <= 0.072]
        eo.to_mesh_clear()

    mat_eb = bpy.data.materials.new("Mat_Target_Eyebrows_3D"); mat_eb.use_nodes = True
    _set_vals(mat_eb.node_tree.nodes["Principled BSDF"], (("Base Color", (0.005, 0.004, 0.003, 1.0)), ("Roughness", 0.78), ("Specular IOR Level", 0.08)))
    tail_off, created = Vector((0.0, pb.bone.length, 0.0)), []
    for side_sign, tag in ((1.0, "L"), (-1.0, "R")):
        bm, rings = bmesh.new(), []
        for i in range(11):
            u = i / 10.0
            x = side_sign * C.lerp(0.0145, 0.0505, u)
            y = 0.0495 + 0.0056 * math.sin(math.pi * (u ** 0.76)) - 0.0024 * (u ** 2.0)
            near = [p for p in brow_pts if abs(p.x - x) <= 0.0075 and abs(p.y - y) <= 0.0075] or sorted(brow_pts, key=lambda p: (p.x - x) ** 2 + (p.y - y) ** 2)[:6]
            z = (sum(sorted((p.z for p in near), reverse=True)[:3]) / max(1, min(3, len(near))) if near else 0.111) + 0.0004
            pt = Vector((x, y, z)) - tail_off
            taper = (max(0.0, math.sin(math.pi * (0.08 + 0.88 * u))) ** 0.72) * (1.0 - 0.42 * (u ** 1.8))
            hr, dr, yaw = max(0.0005, 0.0036 * taper), max(0.0004, 0.0015 * taper), side_sign * (0.14 + 0.56 * (u ** 1.25))
            fwd = Vector((math.sin(yaw), 0.0, math.cos(yaw))).normalized()
            rings.append([bm.verts.new(pt + fwd * (dr * math.cos(2.0 * math.pi * k / 8)) + Vector((0.0, hr * math.sin(2.0 * math.pi * k / 8), 0.0))) for k in range(8)])
        for i in range(len(rings) - 1):
            for k in range(8):
                bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k])).smooth = True
        eb = _finish_vfx_mesh(f"Target_Eyebrow_{tag}", bm, mat_eb, col, cast_shadow=False)
        eb.parent, eb.parent_type, eb.parent_bone, eb.matrix_parent_inverse = arm, "BONE", "DEF-spine.006", Matrix.Identity(4)
        for f, dy in ((691, 0.0), (775, 0.0), (795, 0.0065), (822, 0.0095), (875, 0.0080), (925, 0.0055 if tag == "L" else 0.0015), (960, 0.0048 if tag == "L" else 0.0010)):
            eb.location = (0.0, dy, 0.0); eb.keyframe_insert("location", frame=f)
        SA.set_fcurve_interp(eb, interp="LINEAR", data_paths=("location",))
        SA.keyframe_visibility(eb, [(691, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        created.append(eb)
    return created


def build_target_lights(col: Any) -> dict[str, Any]:
    """Build Beat-4 target face catchlight, soft matte key & cool rim (0W on f<=695, ZERO waxy skin glare)."""
    lights = []
    for name, loc, tgt, pwr, rgb, sz, dif_f, spc_f in (
        ("Light_Target_EyeCatch", (1.28, -1.65, 0.56), (1.82, 0.04, 0.28), 54.0, (1.0, 0.96, 0.90), 0.42, 0.14, 1.65),
        ("Light_Target_Key", (1.10, -2.15, 1.48), (2.25, 0.04, -0.45), 235.0, (1.0, 0.91, 0.77), 1.85, 0.95, 0.24),
        ("Light_Target_Rim", (2.80, 1.95, 1.38), (2.25, 0.04, -0.35), 210.0, (0.64, 0.82, 1.0), 1.55, 0.85, 0.42),
    ):
        ld = bpy.data.lights.new(name, type="AREA"); ld.color, ld.shape, ld.size = rgb, "DISK", sz
        if hasattr(ld, "diffuse_factor"):
            ld.diffuse_factor = dif_f
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = spc_f
        lo = bpy.data.objects.new(name, ld); lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "visible_camera"):
            lo.visible_camera = False
        col.objects.link(lo)
        for f, e in ((1, 0.0), (695, 0.0), (745, pwr), (960, pwr)):
            ld.energy = e; ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return {"lights": lights}


def _make_gossamer_wisp_mat(
    name: str, rgba: tuple[float, float, float, float], max_alpha: float = 0.14, edge_pow: float = 2.6,
) -> Any:
    """Feathered low-density wisp (`pow(abs(dot(N,I)), edge_pow) * 3D Noise`, shadow-bypassed, ZERO solid balls)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tr = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent")
    lp, geom, tc, ns = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
    dot_n, abs_n, pow_n, mr_n = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
    mul1, mul2, mx_vis, mx_sh = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    _set_vals(bsdf, (("Base Color", rgba), ("Roughness", 0.96), ("Specular IOR Level", 0.0), ("Coat Weight", 0.0)))
    dot_n.operation, abs_n.operation, abs_n.use_clamp = "DOT_PRODUCT", "ABSOLUTE", True
    pow_n.operation, pow_n.use_clamp, pow_n.inputs[1].default_value = "POWER", True, float(edge_pow)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 4.4, 5.0, 0.64
    mr_n.interpolation_type, mr_n.clamp = "SMOOTHSTEP", True
    mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = 0.24, 0.74
    mul1.operation, mul1.use_clamp, mul2.operation, mul2.use_clamp = "MULTIPLY", True, "MULTIPLY", True
    mul2.inputs[1].default_value = min(0.38, float(max_alpha))
    for a, b in (
        (geom.outputs["Normal"], dot_n.inputs[0]), (geom.outputs["Incoming"], dot_n.inputs[1]),
        (dot_n.outputs["Value"], abs_n.inputs[0]), (abs_n.outputs["Value"], pow_n.inputs[0]),
        (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_n.inputs["Value"]),
        (pow_n.outputs["Value"], mul1.inputs[0]), (mr_n.outputs["Result"], mul1.inputs[1]),
        (mul1.outputs["Value"], mul2.inputs[0]), (mul2.outputs["Value"], mx_vis.inputs["Fac"]),
        (tr.outputs["BSDF"], mx_vis.inputs[1]), (bsdf.outputs["BSDF"], mx_vis.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_vis.outputs["Shader"], mx_sh.inputs[1]),
        (tr.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def _make_molten_needle_mat(name: str) -> Any:
    """AgX molten amber-gold `(1.0, 0.52, 0.04)` razor-needle emission shader with shadow bypass."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tr = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent")
    lp, mx_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    _set_vals(bsdf, (("Base Color", (1.0, 0.58, 0.05, 1.0)), ("Emission Color", (1.0, 0.52, 0.04, 1.0)), ("Emission Strength", 58.0), ("Roughness", 0.25)))
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx_sh.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def eval_vest_front_frame(vest_obj: Any, frame: int) -> tuple[Vector, Vector, Vector, Vector]:
    """Evaluate exact world-space front-center surface, outward normal & tangent axes of deformed Tactical_PlateCarrier_Vest."""
    bpy.context.scene.frame_set(int(frame)); bpy.context.view_layer.update()
    ev = vest_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mw, rot = ev.matrix_world, ev.matrix_world.to_3x3()
    me = ev.to_mesh(); l_pts = [v.co.copy() for v in me.vertices]
    core = [p for p in l_pts if abs(p.x) <= 0.105 and 1.16 <= p.z <= 1.44]
    min_y = min(p.y for p in core) if core else min(p.y for p in l_pts)
    front_local = [p for p in core if p.y <= min_y + 0.045]
    lc = (sum(front_local, Vector()) / float(len(front_local))) if front_local else Vector((0.0, min_y, 1.30))
    lc.y = min_y + 0.003
    n_sum = Vector((0.0, 0.0, 0.0))
    for poly in me.polygons:
        c = poly.center
        if abs(c.x) <= 0.105 and 1.18 <= c.z <= 1.42 and c.y <= min_y + 0.045 and poly.normal.y < -0.35:
            n_sum += poly.normal
    ev.to_mesh_clear()
    n_fwd = (rot @ (n_sum.normalized() if n_sum.length > 1e-4 else Vector((0.0, -1.0, 0.0)))).normalized()
    up_ref = (rot @ Vector((0.0, 0.0, 1.0))).normalized()
    t_right = up_ref.cross(n_fwd)
    t_right = t_right.normalized() if t_right.length > 1e-4 else (rot @ Vector((1.0, 0.0, 0.0))).normalized()
    t_up = n_fwd.cross(t_right).normalized()
    return (mw @ lc), n_fwd, t_right, t_up


def _sync_pellets_to_vest_hits(vest_hits: list[tuple[int, Vector, Vector]]) -> None:
    """Update Beat-4 (`f>=740` ONLY; `f<=700` bit-for-bit untouched!) pellet keyframes to impact exact vest points."""
    tf = C.TOTAL_FRAMES
    for idx, (hf, p_hit, n_fwd) in enumerate(vest_hits):
        pel = bpy.data.objects.get(f"Pellet_{idx}")
        if pel is None:
            continue
        p740 = Vector(C.pellet_pos(740.0, idx))
        rest = Vector((p_hit.x + 0.28 + 0.14 * ((idx % 3) - 1), p_hit.y - 0.24 + 0.16 * (idx // 3), C.FLOOR_Z + 0.008))
        ad = getattr(pel, "animation_data", None)
        if ad is not None and ad.action is not None:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                if fc.data_path == "location":
                    for ki in range(len(fc.keyframe_points) - 1, -1, -1):
                        if fc.keyframe_points[ki].co.x > 740.5:
                            fc.keyframe_points.remove(fc.keyframe_points[ki], fast=True)
                    fc.update()
        kfs = sorted(set(range(744, min(tf, hf + 72), 4)) | {hf - 4, hf - 1, hf, hf + 3, hf + 10, hf + 24, hf + 45, min(tf, hf + 68), tf})
        for f in kfs:
            if f <= 740:
                continue
            ff = float(f)
            if ff <= float(hf):
                u = C.clamp((ff - 740.0) / max(1.0, float(hf - 740)), 0.0, 1.0)
                pel.location = p740.lerp(p_hit, 0.78 * u + 0.22 * (u * u))
            else:
                tb = C.clamp((ff - float(hf)) / 68.0, 0.0, 1.0)
                pos = p_hit.lerp(rest, tb) + n_fwd * (0.20 * math.sin(math.pi * min(1.0, tb * 1.4)) * (1.0 - tb))
                pos.z = max(C.FLOOR_Z + 0.008, p_hit.z * (1.0 - tb * tb) + rest.z * (tb * tb) + (0.14 + 0.03 * (idx % 3)) * math.sin(math.pi * tb))
                pel.location = pos
            pel.keyframe_insert("location", frame=f)
        SA.set_fcurve_interp(pel, interp="LINEAR", data_paths=("location",))


def build_impact_and_flop_vfx(col: Any, mats: dict[str, Any], vest_obj: Any = None) -> dict[str, Any]:
    """Build chest-locked razor-thin molten amber needles & translucent Kevlar dust puff ON vest + floor flop VFX."""
    del mats
    tf, rng = C.TOTAL_FRAMES, random.Random(42822)
    mat_chest_wisp = _make_gossamer_wisp_mat("Mat_Target_ChestWisp", (0.32, 0.28, 0.24, 1.0), max_alpha=0.075, edge_pow=3.2)
    mat_floor_wisp = _make_gossamer_wisp_mat("Mat_Target_FloorWisp", (0.34, 0.25, 0.17, 1.0), max_alpha=0.14, edge_pow=2.6)
    mat_clump = bpy.data.materials.new("Mat_Target_DirtClump"); mat_clump.use_nodes = True
    _set_vals(mat_clump.node_tree.nodes["Principled BSDF"], (("Base Color", (0.045, 0.030, 0.018, 1.0)), ("Roughness", 0.94), ("Specular IOR Level", 0.08)))
    mat_spk = _make_molten_needle_mat("Mat_Target_ImpactSpark")

    hit_pattern: tuple[tuple[int, float, float], ...] = (
        (821, -0.052,  0.004), (822,  0.042,  0.048), (823,  0.044, -0.046),
        (821, -0.038,  0.048), (821,  0.052,  0.004), (822, -0.042, -0.046),
        (820, -0.046,  0.026), (820,  0.046,  0.028), (821, -0.004, -0.052),
    )
    frame_cache: dict[int, tuple[Vector, Vector, Vector, Vector]] = {}

    def _get_vf(fr: int) -> tuple[Vector, Vector, Vector, Vector]:
        if fr not in frame_cache:
            frame_cache[fr] = eval_vest_front_frame(vest_obj, fr) if vest_obj is not None else (
                Vector(C.target_local_to_world(float(fr), (0.0, -0.19, 0.34))), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))
            )
        return frame_cache[fr]

    v822_ctr, v822_n, _, _ = _get_vf(822)
    wisps, sparks, clumps, vest_hits = [], [], [], []
    for idx, (hf, du, dv) in enumerate(hit_pattern):
        f_ctr, n_fwd, t_right, t_up = _get_vf(hf)
        p_hit = f_ctr + t_right * du + t_up * dv - n_fwd * 0.002
        vest_hits.append((hf, p_hit, n_fwd))
        p_822 = v822_ctr + t_right * du + t_up * dv + v822_n * 0.004
        if idx in (0, 1, 2):
            bm_w = bmesh.new(); bmesh.ops.create_icosphere(bm_w, subdivisions=3, radius=rng.uniform(0.030, 0.044))
            for v in bm_w.verts:
                v.co *= 1.0 + 0.32 * math.sin(v.co.x * 38.0 + idx * 1.7) * math.cos(v.co.z * 34.0 - idx)
            wisp = _finish_vfx_mesh(f"Target_Gossamer_ChestWisp_{idx}", bm_w, mat_chest_wisp, col)
            for f in sorted({hf, 822, min(tf, hf + 10), min(tf, hf + 24)}):
                u = C.clamp((f - hf) / 24.0, 0.0, 1.0)
                wisp.location = (p_822 + v822_n * 0.014) if f == 822 else (p_hit + n_fwd * (0.062 * u) + t_up * (0.032 * u))
                sc = max(0.08, C.lerp(0.55, 1.20, math.sqrt(max(0.05, u))) * (1.0 - 0.78 * C.smoothstep(0.42, 1.0, u)))
                wisp.scale = (sc * 1.15, sc * 0.85, sc * 0.92)
                wisp.keyframe_insert("location", frame=f); wisp.keyframe_insert("scale", frame=f)
            SA.set_fcurve_interp(wisp, interp="LINEAR", data_paths=("location", "scale"))
            SA.keyframe_visibility(wisp, [(hf, min(tf, hf + 24))], total_frames=tf)
            wisps.append(wisp)
        for k in range(6):
            hl, rad = rng.uniform(0.030, 0.078), rng.uniform(0.00055, 0.00075)
            bm_s = bmesh.new()
            v_tail, v_tip = bm_s.verts.new((-hl, 0.0, 0.0)), bm_s.verts.new((hl, 0.0, 0.0))
            r_mid = [bm_s.verts.new((0.0, rad * math.cos(2.0 * math.pi * m / 6), rad * math.sin(2.0 * math.pi * m / 6))) for m in range(6)]
            for m in range(6):
                mn = (m + 1) % 6
                bm_s.faces.new((v_tail, r_mid[mn], r_mid[m]))
                bm_s.faces.new((v_tip, r_mid[m], r_mid[mn]))
            sp = _finish_vfx_mesh(f"Target_Impact_Spark_{idx}_{k}", bm_s, mat_spk, col)
            ang, elev, spd = rng.uniform(-1.32, 1.32), rng.uniform(-0.85, 0.95), rng.uniform(0.14, 0.34)
            v_dir = (n_fwd * (0.80 * math.cos(elev) * math.cos(ang)) + t_right * (math.cos(elev) * math.sin(ang)) + t_up * math.sin(elev)).normalized()
            vel, rot_e = v_dir * spd, Vector((1.0, 0.0, 0.0)).rotation_difference(v_dir).to_euler("XYZ")
            f_end = min(tf, hf + rng.randint(12, 18))
            for f in sorted({hf, max(hf, 822), hf + 6, f_end}):
                u = C.clamp((f - hf) / max(1.0, float(f_end - hf)), 0.0, 1.0)
                base_p = p_822 if f == 822 else p_hit
                sp.location = base_p + vel * u + Vector((0.0, 0.0, -0.06 * u * u))
                sp.rotation_euler, sc = rot_e, max(0.08, 1.0 - 0.82 * u)
                sp.scale = (sc, sc * 0.92, sc * 0.92)
                for dp in ("location", "rotation_euler", "scale"):
                    sp.keyframe_insert(dp, frame=f)
            SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
            SA.keyframe_visibility(sp, [(hf, f_end)], total_frames=tf)
            sparks.append(sp)

    _sync_pellets_to_vest_hits(vest_hits)

    for k in range(6):
        th = 2.0 * math.pi * k / 6.0 + 0.35
        bm_fw = bmesh.new(); bmesh.ops.create_icosphere(bm_fw, subdivisions=3, radius=0.14)
        for v in bm_fw.verts:
            v.co *= 1.0 + 0.24 * math.sin(v.co.x * 24.0 + k) * math.cos(v.co.y * 22.0)
        fw = _finish_vfx_mesh(f"Target_Gossamer_FloorWisp_{k:02d}", bm_fw, mat_floor_wisp, col)
        base = Vector((2.76 + 0.44 * math.cos(th), 0.06 + 0.26 * math.sin(th), C.FLOOR_Z + 0.09))
        for f in (915, 924, 935, 948, 960):
            u = C.clamp((f - 915.0) / 45.0, 0.0, 1.0)
            fw.location = base + Vector((0.36 * u * math.cos(th), 0.24 * u * math.sin(th), 0.14 * u))
            sc = max(0.08, C.lerp(0.45, 2.0, math.sqrt(u)) * (1.0 - 0.65 * C.smoothstep(0.45, 1.0, u)))
            fw.scale = (sc * 1.35, sc * 1.15, sc * 0.48)
            fw.keyframe_insert("location", frame=f); fw.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(fw, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(fw, [(915, tf)], total_frames=tf)
        wisps.append(fw)

    for k in range(48):
        th, rad = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.0025, 0.0055)
        bm_c = bmesh.new(); bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=rad)
        for v in bm_c.verts:
            v.co.x *= rng.uniform(0.65, 1.45); v.co.y *= rng.uniform(0.65, 1.45); v.co.z *= rng.uniform(0.55, 1.25)
        cl = _finish_vfx_mesh(f"Target_Dirt_Clump_{k:02d}", bm_c, mat_clump, col)
        p0 = Vector((2.74 + rng.uniform(-0.42, 0.42), 0.06 + rng.uniform(-0.22, 0.22), C.FLOOR_Z + 0.015))
        spd_h, vz0, f0 = rng.uniform(0.35, 0.95), rng.uniform(0.55, 1.45), 915 + rng.randint(0, 6)
        vx, vy = math.cos(th) * spd_h, math.sin(th) * spd_h
        for f in sorted({f0, f0 + 7, f0 + 15, f0 + 25, min(tf, f0 + 38)}):
            t_s = max(0.0, (f - f0) / float(C.FPS))
            cl.location = Vector((p0.x + vx * t_s, p0.y + vy * t_s, max(C.FLOOR_Z + rad, p0.z + vz0 * t_s - 2.6 * t_s * t_s)))
            cl.rotation_euler = (t_s * 7.0 + k, t_s * 5.0, t_s * 6.0)
            cl.keyframe_insert("location", frame=f); cl.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(cl, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(cl, [(f0, tf)], total_frames=tf)
        clumps.append(cl)
    return {"wisps": wisps, "sparks": sparks, "dirt_clumps": clumps}
