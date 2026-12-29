"""studio_v6_headshot.py — Shared V6 Non-Gore Zack-D-Films Shocking Headshot Twist Engine (<= 240L)."""
from __future__ import annotations

import math, random
from typing import Any
import bpy, bmesh
from mathutils import Euler, Matrix, Vector


def _set_vis(obj: bpy.types.Object, f_on: int, f_off: int | None = None) -> None:
    obj.hide_render = True
    obj.hide_viewport = True
    obj.keyframe_insert("hide_render", frame=max(1, f_on - 1))
    obj.keyframe_insert("hide_viewport", frame=max(1, f_on - 1))
    obj.hide_render = False
    obj.hide_viewport = False
    obj.keyframe_insert("hide_render", frame=f_on)
    obj.keyframe_insert("hide_viewport", frame=f_on)
    if f_off is not None:
        obj.hide_render = True
        obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=f_off)
        obj.keyframe_insert("hide_viewport", frame=f_off)
    if obj.animation_data and obj.animation_data.action:
        try:
            from studio_animation import iter_action_fcurves
            for fc in iter_action_fcurves(obj.animation_data.action):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
        except Exception:
            pass


def _build_v6_copper_bullet(col: bpy.types.Collection, name: str, scale: float = 1.68) -> bpy.types.Object:
    bm = bmesh.new()
    prof = [
        (0.0000, 0.0044), (0.0004, 0.00451), (0.0024, 0.00451), (0.0028, 0.00415),
        (0.0034, 0.00415), (0.0038, 0.00451), (0.0056, 0.00451), (0.0060, 0.00415),
        (0.0066, 0.00415), (0.0070, 0.00451), (0.0088, 0.00451), (0.0092, 0.00415),
        (0.0098, 0.00415), (0.0102, 0.00451), (0.0114, 0.00445), (0.0130, 0.00385),
        (0.0145, 0.00255), (0.0155, 0.00090), (0.0160, 0.00005),
    ]
    segs = 48
    rings = [
        [bm.verts.new((r * scale * math.cos(2 * math.pi * i / segs), (y - 0.008) * scale, r * scale * math.sin(2 * math.pi * i / segs)))
         for i in range(segs)]
        for y, r in prof
    ]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.get("Mat_V6_HeroCopperBullet") or bpy.data.materials.new("Mat_V6_HeroCopperBullet")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.56, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.55
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _make_shock_mat(name: str, rgb: tuple[float, float, float], alpha: float, emit: float = 0.8) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = emit
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = alpha
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mx1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx1.inputs[1])
    nt.links.new(em.outputs["Emission"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"])
    nt.links.new(mx1.outputs["Shader"], mx2.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])
    return mat


def _spawn_can_explosion(col: bpy.types.Collection, origin: Vector, f_shot: int, f_end: int) -> list[bpy.types.Object]:
    """Hilarious non-gore exploding soda can burst right beside/above hero's head (S3-18)."""
    rng = random.Random(31806)
    objs: list[bpy.types.Object] = []
    m_can = bpy.data.materials.get("Mat_V6_ColaCanShard") or bpy.data.materials.new("Mat_V6_ColaCanShard")
    m_can.use_nodes = True
    bs = next(n for n in m_can.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (0.72, 0.03, 0.03, 1.0)
    bs.inputs["Metallic"].default_value = 0.85
    bs.inputs["Roughness"].default_value = 0.22
    m_cola = bpy.data.materials.get("Mat_V6_ColaBurstDrop") or bpy.data.materials.new("Mat_V6_ColaBurstDrop")
    m_cola.use_nodes = True
    bc = next(n for n in m_cola.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bc.inputs["Base Color"].default_value = (0.28, 0.09, 0.015, 1.0)
    bc.inputs["Roughness"].default_value = 0.05
    if "Transmission Weight" in bc.inputs:
        bc.inputs["Transmission Weight"].default_value = 0.82

    for i in range(14):
        bm = bmesh.new()
        w, h = rng.uniform(0.014, 0.028), rng.uniform(0.018, 0.036)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, 0.0018, h, 1.0)))
        me = bpy.data.meshes.new(f"V6_CanShard_{i:02d}_M")
        bm.to_mesh(me); bm.free(); me.materials.append(m_can)
        ob = bpy.data.objects.new(f"V6_CanShard_{i:02d}", me)
        col.objects.link(ob)
        ang, spd = (2.0 * math.pi * i / 14.0) + rng.uniform(-0.22, 0.22), rng.uniform(1.6, 3.6)
        vx, vy, vz = math.cos(ang) * spd, rng.uniform(-0.9, 0.9), rng.uniform(0.8, 3.1)
        _set_vis(ob, f_shot + 2)
        for fr in range(f_shot + 2, f_end + 1, 3):
            dt = (fr - (f_shot + 2)) / 60.0
            ob.location = origin + Vector((vx * dt, vy * dt, vz * dt - 4.9 * dt * dt))
            ob.rotation_euler = Euler((dt * 14.0 + i, dt * 11.0, dt * 9.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        objs.append(ob)

    for i in range(42):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.005, 0.014))
        me = bpy.data.meshes.new(f"V6_ColaDrop_{i:02d}_M")
        bm.to_mesh(me); bm.free(); me.materials.append(m_cola)
        ob = bpy.data.objects.new(f"V6_ColaDrop_{i:02d}", me)
        col.objects.link(ob)
        ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(1.4, 4.4)
        vx, vy, vz = math.cos(ang) * spd, rng.uniform(-1.1, 1.1), rng.uniform(1.2, 4.2)
        _set_vis(ob, f_shot + 2)
        for fr in range(f_shot + 2, f_end + 1, 3):
            dt = (fr - (f_shot + 2)) / 60.0
            ob.location = origin + Vector((vx * dt, vy * dt, vz * dt - 4.9 * dt * dt))
            ob.scale = (1.0, 1.0, 1.5)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        objs.append(ob)
    return objs


def build_shocking_headshot_twist(
    scene: bpy.types.Scene,
    col: bpy.types.Collection,
    hero_rig: bpy.types.Object | None,
    head_fallback: tuple[float, float, float],
    f_shot: int,
    f_end: int,
    cam: bpy.types.Object | None = None,
    extra_can_obj: bpy.types.Object | None = None,
) -> dict[str, Any]:
    """100% zero-gore Zack-D-Films supersonic aar-paar headshot finale + head-snap shock acting."""
    cam = cam or scene.camera
    scene.frame_set(max(1, int(f_shot)))
    bpy.context.view_layer.update()
    if hero_rig and "head" in hero_rig.pose.bones:
        hb = hero_rig.pose.bones["head"]
        head_pos = hero_rig.matrix_world @ (hb.head.lerp(hb.tail, 0.52))
    else:
        head_pos = Vector(head_fallback)

    if cam:
        cm = cam.matrix_world.to_3x3()
        c_right = (cm @ Vector((1.0, 0.0, 0.0))).normalized()
        c_fwd = (cm @ Vector((0.0, 0.0, -1.0))).normalized()
        c_up = (cm @ Vector((0.0, 1.0, 0.0))).normalized()
        t_dir = (c_right * 0.90 + c_fwd * 0.36 - c_up * 0.08).normalized()
    else:
        t_dir = Vector((0.92, 0.38, -0.06)).normalized()

    bullet = _build_v6_copper_bullet(col, "V6_Headshot_Bullet", scale=1.95)
    if hasattr(bullet, "cycles"):
        bullet.cycles.use_motion_blur = False
    rot_q = Vector((0.0, 1.0, 0.0)).rotation_difference(t_dir)
    bullet.rotation_mode = "QUATERNION"
    _set_vis(bullet, f_shot, f_end + 1)
    for k_i, (fr, dist) in enumerate([
        (f_shot, -0.32), (f_shot + 2, -0.14), (f_shot + 4, 0.00),
        (f_shot + 6, +0.16), (f_shot + 10, +0.26), (f_shot + 18, +0.46), (f_end, +1.15),
    ]):
        fr_c = min(f_end, int(fr))
        bullet.location = head_pos + t_dir * dist
        bullet.rotation_quaternion = rot_q @ Euler((0.0, k_i * 1.6, 0.0), "XYZ").to_quaternion()
        bullet.keyframe_insert("location", frame=fr_c)
        bullet.keyframe_insert("rotation_quaternion", frame=fr_c)

    # Dedicated subtle warm glint following the exiting bullet so copper ridges sparkle cleanly
    bl_d = bpy.data.lights.new("L_V6_HeadBulletRim", type="POINT")
    bl_d.color = (1.0, 0.86, 0.62); bl_d.shadow_soft_size = 0.03; bl_d.energy = 6.0
    bl_o = bpy.data.objects.new("L_V6_HeadBulletRim", bl_d)
    col.objects.link(bl_o); bl_o.parent = bullet; bl_o.location = Vector((0.0, -0.02, 0.07))
    _set_vis(bl_o, f_shot, min(f_end + 1, f_shot + 24))

    m_ring = _make_shock_mat("Mat_V6_HeadShockRing", (1.0, 0.94, 0.82), alpha=0.20, emit=1.15)
    m_puff = _make_shock_mat("Mat_V6_HeadWispyPuff", (0.94, 0.91, 0.86), alpha=0.11, emit=0.25)

    for tag, side_d, fr_s in (("Entry", -0.068, f_shot + 3), ("Exit", +0.074, f_shot + 5)):
        for r_i in range(2):
            bm_r = bmesh.new()
            bmesh.ops.create_cone(bm_r, cap_ends=False, segments=48, radius1=0.018, radius2=0.022, depth=0.0025)
            me_r = bpy.data.meshes.new(f"V6_HeadShock_{tag}_{r_i}_M")
            bm_r.to_mesh(me_r); bm_r.free(); me_r.materials.append(m_ring)
            ob_r = bpy.data.objects.new(f"V6_HeadShock_{tag}_{r_i}", me_r)
            col.objects.link(ob_r)
            ob_r.location = head_pos + t_dir * (side_d + (0.024 * (r_i + 1) if side_d > 0 else -0.014))
            ob_r.rotation_mode = "QUATERNION"
            ob_r.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(t_dir)
            _set_vis(ob_r, fr_s + r_i * 2, min(f_end + 1, fr_s + 16))
            for fr_r, sc in ((fr_s + r_i * 2, 0.40), (fr_s + r_i * 2 + 6, 2.2), (fr_s + r_i * 2 + 14, 3.8)):
                ob_r.scale = (sc, sc, 1.0)
                ob_r.keyframe_insert("scale", frame=min(f_end, fr_r))

    # Organic dissipating wispy supersonic vapor puffs (ZERO rigid pipe/cylinder!)
    rng_p = random.Random(int(f_shot) + 909)
    for p_i in range(6):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=3, radius=rng_p.uniform(0.014, 0.024))
        for v in bm_p.verts:
            v.co.x *= rng_p.uniform(0.82, 1.22); v.co.y *= rng_p.uniform(0.82, 1.22); v.co.z *= rng_p.uniform(0.75, 1.15)
        me_p = bpy.data.meshes.new(f"V6_HeadVaporPuff_{p_i}_M")
        bm_p.to_mesh(me_p); bm_p.free(); me_p.materials.append(m_puff)
        for p in me_p.polygons: p.use_smooth = True
        ob_p = bpy.data.objects.new(f"V6_HeadVaporPuff_{p_i}", me_p)
        col.objects.link(ob_p)
        base_d = (-0.085 - 0.03 * p_i) if p_i < 2 else (0.095 + 0.045 * (p_i - 2))
        f_on = f_shot + (3 if p_i < 2 else 5) + (p_i % 2)
        f_off = min(f_end + 1, f_on + (28 if p_i >= 2 else 18))
        _set_vis(ob_p, f_on, f_off)
        for fr_p, dt_p, sc_p in ((f_on, 0.0, 0.55), (f_on + 8, 0.04, 1.45), (min(f_end, f_off - 1), 0.11, 2.35)):
            drift = t_dir * (dt_p * (1.2 if p_i >= 2 else -0.4)) + Vector((0.0, 0.0, dt_p * 0.75))
            ob_p.location = head_pos + t_dir * base_d + drift
            ob_p.scale = (sc_p, sc_p, sc_p * 0.85)
            ob_p.keyframe_insert("location", frame=min(f_end, fr_p))
            ob_p.keyframe_insert("scale", frame=min(f_end, fr_p))

    ld = bpy.data.lights.new("L_V6_HeadshotFlash", type="POINT")
    ld.color = (1.0, 0.68, 0.28); ld.shadow_soft_size = 0.08
    lo = bpy.data.objects.new("L_V6_HeadshotFlash", ld)
    col.objects.link(lo)
    lo.location = head_pos - t_dir * 0.65 + Vector((0.0, -0.20, 0.05))
    for fr_l, e_l in ((f_shot - 1, 0.0), (f_shot + 1, 140.0), (f_shot + 3, 45.0), (f_shot + 6, 0.0)):
        ld.energy = e_l; ld.keyframe_insert("energy", frame=max(1, fr_l))

    if hero_rig and "head" in hero_rig.pose.bones:
        pb_h = hero_rig.pose.bones["head"]
        ad_r = hero_rig.animation_data
        if ad_r and ad_r.action:
            try:
                from studio_animation import iter_action_fcurves
                for fc in iter_action_fcurves(ad_r.action):
                    if 'pose.bones["head"].rotation_' in fc.data_path:
                        for kp in list(fc.keyframe_points):
                            if kp.co.x > f_shot + 2.5:
                                fc.keyframe_points.remove(kp)
            except Exception:
                pass
        if pb_h.rotation_mode == "QUATERNION":
            base_q = pb_h.rotation_quaternion.copy()
            pb_h.keyframe_insert("rotation_quaternion", frame=f_shot + 2)
            pb_h.rotation_quaternion = base_q @ Euler((-0.32, 0.22, -0.16), "XYZ").to_quaternion()
            pb_h.keyframe_insert("rotation_quaternion", frame=f_shot + 9)
            pb_h.rotation_quaternion = base_q @ Euler((-0.20, 0.16, -0.10), "XYZ").to_quaternion()
            pb_h.keyframe_insert("rotation_quaternion", frame=min(f_end, f_shot + 24))
            pb_h.keyframe_insert("rotation_quaternion", frame=f_end)
        else:
            base_e = pb_h.rotation_euler.copy()
            pb_h.keyframe_insert("rotation_euler", frame=f_shot + 2)
            pb_h.rotation_euler = Euler((base_e.x - 0.32, base_e.y + 0.22, base_e.z - 0.16), pb_h.rotation_mode)
            pb_h.keyframe_insert("rotation_euler", frame=f_shot + 9)
            pb_h.rotation_euler = Euler((base_e.x - 0.20, base_e.y + 0.16, base_e.z - 0.10), pb_h.rotation_mode)
            pb_h.keyframe_insert("rotation_euler", frame=min(f_end, f_shot + 24))
            pb_h.keyframe_insert("rotation_euler", frame=f_end)

        for tag_m, side_d in (("Entry", -0.078), ("Exit", +0.082)):
            ob_m = bpy.data.objects.get(f"V6_Head{tag_m}Mark")
            if ob_m:
                for fr_t in (f_shot + 3, f_shot + 9, min(f_end, f_shot + 24), f_end):
                    scene.frame_set(fr_t)
                    bpy.context.view_layer.update()
                    hp_t = hero_rig.matrix_world @ (pb_h.head.lerp(pb_h.tail, 0.52))
                    ob_m.location = hp_t + t_dir * side_d
                    ob_m.keyframe_insert("location", frame=fr_t)

        for ob_s in bpy.data.objects:
            if ob_s.type == "MESH" and ob_s.data and getattr(ob_s.data, "shape_keys", None):
                kbs = ob_s.data.shape_keys.key_blocks
                for sk_key, val in (("EyeWide", 0.85), ("BrowInnerUp", 0.70), ("JawOpen", 0.38)):
                    for kb in kbs:
                        if sk_key.lower() in kb.name.lower():
                            kb.keyframe_insert("value", frame=f_shot + 1)
                            kb.value = val
                            kb.keyframe_insert("value", frame=f_shot + 6)
                            kb.keyframe_insert("value", frame=f_end)
                            break
        scene.frame_set(max(1, int(f_shot)))

    exploded = 0
    if extra_can_obj is not None:
        can_pos = extra_can_obj.matrix_world.translation.copy()
        extra_can_obj.hide_render = False; extra_can_obj.keyframe_insert("hide_render", frame=f_shot + 1)
        extra_can_obj.hide_render = True; extra_can_obj.hide_viewport = True
        extra_can_obj.keyframe_insert("hide_render", frame=f_shot + 2)
        extra_can_obj.keyframe_insert("hide_viewport", frame=f_shot + 2)
        exploded = len(_spawn_can_explosion(col, can_pos, f_shot, f_end))

    return {
        "head_pos": tuple(round(v, 4) for v in head_pos),
        "travel_dir": tuple(round(v, 4) for v in t_dir),
        "bullet": bullet.name, "f_shot": f_shot, "f_end": f_end, "can_burst_objs": exploded,
    }
