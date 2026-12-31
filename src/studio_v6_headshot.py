"""studio_v6_headshot.py — Shared V7 Photoreal Non-Gore 3D Bullet-Hole Headshot Twist Engine (<= 340L)."""
from __future__ import annotations

import math, random
from typing import Any
import bpy, bmesh
from mathutils import Euler, Matrix, Vector
from studio_v7_headhole import (
    apply_closeup_and_shake, build_headhole_tube, clear_fcurves_from, compute_forehead_raycast,
    create_hole_axis, find_hero_head_meshes, key_vis_const, set_const_fcurves, splice_headhole_shaders,
)


def _rm_old(name: str) -> None:
    if (ob := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(ob, do_unlink=True)


def _build_v7_copper_bullet(col: bpy.types.Collection, name: str, scale: float = 1.95) -> bpy.types.Object:
    _rm_old(name); bm = bmesh.new(); segs = 72
    prof = [(0.0, 0.0044), (0.0004, 0.00451), (0.0024, 0.00451), (0.0028, 0.00415), (0.0034, 0.00415), (0.0038, 0.00451), (0.0056, 0.00451), (0.0060, 0.00415), (0.0066, 0.00415), (0.0070, 0.00451), (0.0088, 0.00451), (0.0092, 0.00415), (0.0098, 0.00415), (0.0102, 0.00451), (0.0114, 0.00445), (0.0130, 0.00385), (0.0145, 0.00255), (0.0155, 0.00090), (0.0160, 0.00005)]
    rings = [[bm.verts.new((r * scale * math.cos(2 * math.pi * i / segs), (y - 0.008) * scale, r * scale * math.sin(2 * math.pi * i / segs))) for i in range(segs)] for y, r in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mat = bpy.data.materials.get("Mat_V6_HeroCopperBullet") or bpy.data.materials.new("Mat_V6_HeroCopperBullet")
    if not getattr(mat, "node_tree", None): mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.95, 0.57, 0.23, 1.0), 0.98, 0.14
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.55
    mesh.materials.append(mat); bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh); col.objects.link(obj)
    return obj


def _make_shock_mat(name: str, rgb: tuple[float, float, float], alpha: float, emit: float = 0.8) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not getattr(mat, "node_tree", None): mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, tr, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), emit
    lw, mul, lp = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeLightPath")
    lw.inputs["Blend"].default_value, mul.operation, mul.inputs[1].default_value = 0.35, "MULTIPLY", alpha
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lw.outputs["Facing"], mul.inputs[0]), (mul.outputs["Value"], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (em.outputs["Emission"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat


def _make_wisp_mat(name: str, rgb: tuple[float, float, float], alpha: float) -> bpy.types.Material:
    """Feathered Fresnel + 3D Noise shadow-bypassed wispy smoke shader (ZERO opaque boulders!)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not getattr(mat, "node_tree", None): mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, tr, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*rgb, 1.0), 0.92
    if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*rgb, 1.0), 0.14
    lw, inv, pw = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    lw.inputs["Blend"].default_value, inv.operation, inv.inputs[0].default_value, pw.operation, pw.inputs[1].default_value = 0.50, "SUBTRACT", 1.0, "POWER", 2.2
    tc, ns, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, mr.clamp = 4.2, 4.0, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.34, 0.78
    m1, m2, lp = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeLightPath")
    m1.operation = m2.operation = "MULTIPLY"; m2.inputs[1].default_value = alpha
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lw.outputs["Facing"], inv.inputs[1]), (inv.outputs["Value"], pw.inputs[0]), (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]), (pw.outputs["Value"], m1.inputs[0]), (mr.outputs["Result"], m1.inputs[1]), (m1.outputs["Value"], m2.inputs[0]), (m2.outputs["Value"], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bsdf.outputs["BSDF"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat


def _spawn_impact_sparks(col: bpy.types.Collection, p_entry: Vector, p_exit: Vector, t_dir: Vector, f_impact: int, f_end: int) -> list[bpy.types.Object]:
    """18 needle-thin asymmetric glowing amber micro-sparks bursting from entry (10, off by f+6) & exit (8)."""
    mat = bpy.data.materials.get("Mat_V7_HeadImpactSpark") or bpy.data.materials.new("Mat_V7_HeadImpactSpark")
    if not getattr(mat, "node_tree", None): mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.50, 0.04, 1.0), 13.5
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    rng = random.Random(int(f_impact) + 707)
    u_ref = Vector((0.0, 0.0, 1.0)) if abs(t_dir.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    b1 = t_dir.cross(u_ref).normalized(); b2 = t_dir.cross(b1).normalized(); sparks: list[bpy.types.Object] = []
    for i in range(18):
        is_exit = (i >= 10); nm = f"V7_HeadSpark_{i:02d}"; _rm_old(nm); bm = bmesh.new()
        lh, rm = rng.uniform(0.0055, 0.0135), rng.uniform(0.0006, 0.0012) * 0.45
        vt, vb = bm.verts.new((0, 0, lh)), bm.verts.new((0, 0, -lh))
        rg = [bm.verts.new((rm * math.cos(2 * math.pi * k / 6), rm * math.sin(2 * math.pi * k / 6), 0.0)) for k in range(6)]
        for k in range(6): bm.faces.new((rg[k], rg[(k + 1) % 6], vt)); bm.faces.new((rg[(k + 1) % 6], rg[k], vb))
        me = bpy.data.meshes.new(nm + "_M"); me.materials.append(mat); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.visible_shadow = False; col.objects.link(ob)
        cl_a = rng.choice((0.28, 1.95, 4.35) if not is_exit else (0.65, 2.70, 5.10))
        ang = (cl_a + rng.gauss(0.0, 0.42)) if rng.random() < 0.65 else rng.uniform(0.0, 2.0 * math.pi)
        ax_dir = t_dir if is_exit else -t_dir
        rad_v = (b1 * math.cos(ang) + b2 * math.sin(ang)).normalized()
        vel = (rad_v * rng.uniform(0.32, 1.05) + ax_dir * rng.uniform(0.20, 0.88)).normalized() * (rng.uniform(2.0, 4.5) if is_exit else rng.uniform(1.4, 3.8))
        orig = ((p_exit + t_dir * 0.008) if is_exit else (p_entry - t_dir * 0.005)) + rad_v * rng.uniform(0.001, 0.006)
        f0 = min(f_end, f_impact + (2 if is_exit else rng.choice((0, 0, 0, 1))))
        life = rng.randint(10, 16) if is_exit else rng.randint(3, 6)
        f1 = min(f_end + 1, f0 + life) if is_exit else min(f_end + 1, f_impact + 6, f0 + life)
        key_vis_const(ob, f0, f1); ob.rotation_mode = "QUATERNION"; step = 2 if is_exit else 1
        for fr in sorted(set(range(f0, min(f_end, f1 - 1) + 1, step)) | {min(f_end, max(f0, f1 - 1))}):
            dt = (fr - f0) / 60.0; drag = 1.0 - 0.35 * min(1.0, dt * 3.0)
            ob.location = orig + vel * (dt * drag) + Vector((0.0, 0.0, -4.9 * dt * dt))
            vc = vel * drag + Vector((0.0, 0.0, -9.8 * dt))
            ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vc.normalized() if vc.length > 1e-4 else ax_dir)
            sc = max(0.15, 1.0 - (fr - f0) / float(life)); ob.scale = (sc, sc, sc * (1.25 - 0.5 * (1.0 - sc)))
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_quaternion", frame=fr); ob.keyframe_insert("scale", frame=fr)
        sparks.append(ob)
    return sparks


def _spawn_hole_smoke_wisps(col: bpy.types.Collection, axis_obj: bpy.types.Object, info: dict[str, Any], f_impact: int, f_end: int) -> list[bpy.types.Object]:
    """3 delicate curling warm wispy smoke puffs drifting gently UP out of forehead hole `p_entry`."""
    mat = _make_wisp_mat("Mat_V7_HoleSmokeWisp", (0.92, 0.88, 0.82), alpha=0.16)
    up_loc = (info["world_mat"].to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    side_loc = up_loc.cross(Vector((0.0, 0.0, -1.0)))
    side_loc = side_loc.normalized() if side_loc.length > 1e-4 else Vector((1.0, 0.0, 0.0))
    z_en, wisps, rng = float(info["z_entry"]), [], random.Random(int(f_impact) + 331)
    for i, (delay, rise_m, sc1) in enumerate(((4, 0.088, 1.45), (12, 0.072, 1.32), (22, 0.052, 1.18))):
        nm = f"V7_HoleSmoke_{i}"; _rm_old(nm); bm = bmesh.new()
        for l_i, off in enumerate((Vector((0, 0, 0)), Vector((0.005, 0.003, 0.005)), Vector((-0.004, 0.005, -0.004)))):
            for v in bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rng.uniform(0.009, 0.013) * (1.0 - 0.15 * l_i))["verts"]:
                v.co = Vector((v.co.x * rng.uniform(0.8, 1.25), v.co.y * rng.uniform(0.8, 1.25), v.co.z * rng.uniform(0.85, 1.30))) + off
        me = bpy.data.meshes.new(nm + "_M"); me.materials.append(mat); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(nm, me); ob.visible_shadow = False; col.objects.link(ob); ob.parent = axis_obj
        f0 = min(f_end, f_impact + delay); key_vis_const(ob, f0, f_end + 1); span = max(8, f_end - f0)
        for step in range(6):
            u = step / 5.0; fr = min(f_end, int(round(f0 + span * u)))
            ob.location = Vector((0.0, 0.0, z_en - 0.005 - 0.022 * (u ** 0.7))) + up_loc * (rise_m * u) + side_loc * (math.sin(u * math.pi * 1.8 + i * 2.1) * 0.011 * u)
            sc = 0.36 + (sc1 - 0.36) * (u ** 0.75); ob.scale = (sc, sc * 0.92, sc * 1.15)
            ob.rotation_euler = Euler((u * 1.1 + i, u * 0.8, u * 1.4 - i), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        wisps.append(ob)
    return wisps


def _spawn_can_explosion(col: bpy.types.Collection, origin: Vector, f_shot: int, f_end: int) -> list[bpy.types.Object]:
    """Non-gore exploding soda can burst beside/above hero's head (S3-18)."""
    rng, objs = random.Random(31806), []
    m_can = bpy.data.materials.get("Mat_V6_ColaCanShard") or bpy.data.materials.new("Mat_V6_ColaCanShard")
    if not getattr(m_can, "node_tree", None): m_can.use_nodes = True
    bs = next(n for n in m_can.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.72, 0.03, 0.03, 1.0), 0.85, 0.22
    m_cola = bpy.data.materials.get("Mat_V6_ColaBurstDrop") or bpy.data.materials.new("Mat_V6_ColaBurstDrop")
    if not getattr(m_cola, "node_tree", None): m_cola.use_nodes = True
    bc = next(n for n in m_cola.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bc.inputs["Base Color"].default_value, bc.inputs["Roughness"].default_value = (0.28, 0.09, 0.015, 1.0), 0.05
    if "Transmission Weight" in bc.inputs: bc.inputs["Transmission Weight"].default_value = 0.82
    for i in range(14):
        nm = f"V6_CanShard_{i:02d}"; _rm_old(nm); bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((rng.uniform(0.014, 0.028), 0.0018, rng.uniform(0.018, 0.036), 1.0)))
        me = bpy.data.meshes.new(nm + "_M"); me.materials.append(m_can); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); col.objects.link(ob); key_vis_const(ob, f_shot + 2)
        ang, spd = (2.0 * math.pi * i / 14.0) + rng.uniform(-0.22, 0.22), rng.uniform(1.6, 3.6)
        vx, vy, vz = math.cos(ang) * spd, rng.uniform(-0.9, 0.9), rng.uniform(0.8, 3.1)
        for fr in range(f_shot + 2, f_end + 1, 3):
            dt = (fr - (f_shot + 2)) / 60.0
            ob.location, ob.rotation_euler = origin + Vector((vx * dt, vy * dt, vz * dt - 4.9 * dt * dt)), Euler((dt * 14.0 + i, dt * 11.0, dt * 9.0), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        objs.append(ob)
    for i in range(42):
        nm = f"V6_ColaDrop_{i:02d}"; _rm_old(nm); bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.005, 0.014))
        me = bpy.data.meshes.new(nm + "_M"); me.materials.append(m_cola); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); col.objects.link(ob); key_vis_const(ob, f_shot + 2)
        ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(1.4, 4.4)
        vx, vy, vz = math.cos(ang) * spd, rng.uniform(-1.1, 1.1), rng.uniform(1.2, 4.2)
        for fr in range(f_shot + 2, f_end + 1, 3):
            dt = (fr - (f_shot + 2)) / 60.0
            ob.location, ob.scale = origin + Vector((vx * dt, vy * dt, vz * dt - 4.9 * dt * dt)), (1.0, 1.0, 1.5)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
        objs.append(ob)
    return objs


def build_shocking_headshot_twist(
    scene: bpy.types.Scene, col: bpy.types.Collection, hero_rig: bpy.types.Object | None,
    head_fallback: tuple[float, float, float], f_shot: int, f_end: int,
    cam: bpy.types.Object | None = None, extra_can_obj: bpy.types.Object | None = None,
    keep_prop_below_m: float = 0.0, **kwargs: Any,
) -> dict[str, Any]:
    """V7 Photoreal non-gore supersonic headshot with actual see-through 3D circular bullet hole & auto close-up."""
    cam = cam or scene.camera
    f_shot, f_end = max(2, int(f_shot)), max(int(f_shot) + 6, int(f_end))
    f_impact = min(f_end, f_shot + 3)
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))

    body_obj, skin_mats, scalp_mats, hair_mats = find_hero_head_meshes(hero_rig)
    info = compute_forehead_raycast(scene, hero_rig, body_obj, head_fallback, f_shot, cam)
    p_en, p_ex, mid, t_dir = info["p_entry"], info["p_exit"], info["mid"], info["t_dir"]

    axis_obj = create_hole_axis(col, hero_rig, info)
    patched_mats = splice_headhole_shaders(skin_mats, scalp_mats, hair_mats, axis_obj, f_impact, f_end, float(kwargs.get("hole_radius_m", 0.0092)))
    tube_obj = build_headhole_tube(col, axis_obj, info, f_impact, f_end)

    eff_below = float(keep_prop_below_m) if keep_prop_below_m > 0.0 else (0.055 if extra_can_obj is not None else 0.0)
    cam_info = apply_closeup_and_shake(scene, cam, info, f_shot, f_impact, f_end, keep_prop_below_m=eff_below, force_closeup=bool(kwargs.get("force_closeup", False)))

    # Stage 1 & 3: Spinning 1.95x 3-groove copper Hero Bullet streaking into p_entry and cleanly exiting off-frame by f_impact+12
    bullet = _build_v7_copper_bullet(col, "V6_Headshot_Bullet", scale=1.95)
    if hasattr(bullet, "cycles"): bullet.cycles.use_motion_blur = False
    rot_q = Vector((0.0, 1.0, 0.0)).rotation_difference(t_dir)
    f_bul_off = min(f_end + 1, f_impact + 12)
    bullet.rotation_mode = "QUATERNION"; key_vis_const(bullet, f_shot, f_bul_off)
    for k_i, (fr, pos) in enumerate([
        (f_shot, p_en - t_dir * 0.34), (f_shot + 1, p_en - t_dir * 0.19), (f_shot + 2, p_en - t_dir * 0.055),
        (f_impact, p_en + t_dir * 0.035), (f_impact + 1, mid), (f_impact + 2, p_ex + t_dir * 0.030),
        (f_impact + 3, p_ex + t_dir * 0.16), (f_impact + 5, p_ex + t_dir * 0.42),
        (f_impact + 8, p_ex + t_dir * 0.95), (f_impact + 12, p_ex + t_dir * 2.10),
    ]):
        fc = int(fr)
        bullet.location = pos; bullet.rotation_quaternion = rot_q @ Euler((0.0, k_i * 1.85, 0.0), "XYZ").to_quaternion()
        bullet.keyframe_insert("location", frame=fc); bullet.keyframe_insert("rotation_quaternion", frame=fc)

    _rm_old("L_V6_HeadBulletRim")
    bl_d = bpy.data.lights.new("L_V6_HeadBulletRim", type="POINT")
    bl_d.color, bl_d.shadow_soft_size, bl_d.energy = (1.0, 0.86, 0.62), 0.03, 8.0
    bl_o = bpy.data.objects.new("L_V6_HeadBulletRim", bl_d); col.objects.link(bl_o)
    bl_o.parent, bl_o.location = bullet, Vector((0.0, -0.02, 0.07))
    key_vis_const(bl_o, f_shot, f_bul_off)

    # Stage 2: 2.4W subtle warm kinetic glint (zero face whiteout) + 18 fine sparks + Mach shock rings + brief exit vapor
    _rm_old("L_V6_HeadshotFlash")
    ld = bpy.data.lights.new("L_V6_HeadshotFlash", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.68, 0.26), 0.06
    lo = bpy.data.objects.new("L_V6_HeadshotFlash", ld); lo.visible_glossy = False; col.objects.link(lo)
    lo.location = p_en - t_dir * 0.18 + info["head_up"] * 0.03
    for fr_l, e_l in ((1, 0.0), (f_impact - 1, 0.0), (f_impact, 2.4), (f_impact + 1, 1.3), (f_impact + 3, 0.4), (f_impact + 6, 0.0)):
        ld.energy = e_l; ld.keyframe_insert("energy", frame=max(1, min(f_end, fr_l)))
    set_const_fcurves(ld, ("energy",), {1})

    sparks = _spawn_impact_sparks(col, p_en, p_ex, t_dir, f_impact, f_end)
    m_ring = _make_shock_mat("Mat_V6_HeadShockRing", (1.0, 0.94, 0.82), alpha=0.16, emit=0.95)
    m_exit = _make_wisp_mat("Mat_V6_HeadWispyPuff", (0.94, 0.91, 0.86), alpha=0.06)
    for tag, origin_p, fr_s in (("Entry", p_en - t_dir * 0.008, f_impact), ("Exit", p_ex + t_dir * 0.016, f_impact + 2)):
        for r_i in range(2):
            nm = f"V6_HeadShock_{tag}_{r_i}"; _rm_old(nm); bm_r = bmesh.new()
            bmesh.ops.create_cone(bm_r, cap_ends=False, segments=64, radius1=0.016, radius2=0.021, depth=0.0024)
            me_r = bpy.data.meshes.new(nm + "_M"); me_r.materials.append(m_ring); bm_r.to_mesh(me_r); bm_r.free()
            ob_r = bpy.data.objects.new(nm, me_r); ob_r.visible_shadow = False; col.objects.link(ob_r)
            ob_r.location = origin_p + t_dir * (0.020 * r_i if tag == "Exit" else -0.012 * r_i)
            ob_r.rotation_mode = "QUATERNION"; ob_r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(t_dir)
            key_vis_const(ob_r, min(f_end, fr_s + r_i * 2), min(f_end + 1, fr_s + 11))
            for fr_r, sc in ((fr_s + r_i * 2, 0.42), (fr_s + r_i * 2 + 4, 2.0), (fr_s + r_i * 2 + 9, 3.2)):
                ob_r.scale = (sc, sc, 1.0); ob_r.keyframe_insert("scale", frame=min(f_end, fr_r))

    rng_p = random.Random(int(f_impact) + 909)
    for p_i in range(4):
        nm = f"V6_HeadVaporPuff_{p_i}"; _rm_old(nm); bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=3, radius=rng_p.uniform(0.010, 0.015))
        for v in bm_p.verts:
            v.co.x *= rng_p.uniform(0.82, 1.22); v.co.y *= rng_p.uniform(0.82, 1.22); v.co.z *= rng_p.uniform(0.78, 1.18)
        me_p = bpy.data.meshes.new(nm + "_M"); me_p.materials.append(m_exit); bm_p.to_mesh(me_p); bm_p.free()
        for p in me_p.polygons: p.use_smooth = True
        ob_p = bpy.data.objects.new(nm, me_p); ob_p.visible_shadow = False; col.objects.link(ob_p)
        f_on = min(f_end, f_impact + 2 + p_i); f_off = min(f_end + 1, f_on + 6); key_vis_const(ob_p, f_on, f_off)
        for fr_p, dt_p, sc_p in ((f_on, 0.0, 0.40), (f_on + 3, 0.04, 0.85), (min(f_end, f_off - 1), 0.08, 1.15)):
            ob_p.location = p_ex + t_dir * (0.015 + 0.025 * p_i + dt_p * 1.15) + Vector((0, 0, dt_p * 0.30))
            ob_p.scale = (sc_p, sc_p, sc_p * 0.88); ob_p.keyframe_insert("location", frame=min(f_end, fr_p)); ob_p.keyframe_insert("scale", frame=min(f_end, fr_p))

    # Stage 4: 3 delicate curling warm wispy smoke puffs drifting UP out of forehead hole + head-snap & FACS shock
    smoke_wisps = _spawn_hole_smoke_wisps(col, axis_obj, info, f_impact, f_end)
    if hero_rig and hero_rig.pose and "head" in hero_rig.pose.bones:
        scene.frame_set(max(1, f_shot)); bpy.context.view_layer.update()
        pb_h = hero_rig.pose.bones["head"]
        clear_fcurves_from(hero_rig, f_impact, ('pose.bones["head"].rotation_quaternion', 'pose.bones["head"].rotation_euler'))
        if pb_h.rotation_mode == "QUATERNION":
            base_q = pb_h.rotation_quaternion.copy()
            pb_h.keyframe_insert("rotation_quaternion", frame=f_impact - 1)
            for fr_h, eu in ((f_impact + 6, (-0.28, 0.18, -0.12)), (min(f_end, f_impact + 21), (-0.18, 0.14, -0.08)), (f_end, (-0.17, 0.13, -0.08))):
                q = (base_q @ Euler(eu, "XYZ").to_quaternion()).normalized()
                pb_h.rotation_quaternion = (-q if q.dot(base_q) < 0.0 else q); pb_h.keyframe_insert("rotation_quaternion", frame=min(f_end, fr_h))
        else:
            base_e = pb_h.rotation_euler.copy()
            pb_h.keyframe_insert("rotation_euler", frame=f_impact - 1)
            for fr_h, (dx, dy, dz) in ((f_impact + 6, (-0.28, 0.18, -0.12)), (min(f_end, f_impact + 21), (-0.18, 0.14, -0.08)), (f_end, (-0.17, 0.13, -0.08))):
                pb_h.rotation_euler = Euler((base_e.x + dx, base_e.y + dy, base_e.z + dz), pb_h.rotation_mode)
                pb_h.keyframe_insert("rotation_euler", frame=min(f_end, fr_h))
        if (pb_j := hero_rig.pose.bones.get("jaw")) is not None and (bd_j := hero_rig.data.bones.get("jaw")) is not None:
            clear_fcurves_from(hero_rig, f_impact, ('pose.bones["jaw"].rotation_quaternion', 'pose.bones["jaw"].rotation_euler'))
            mr_j = bd_j.matrix_local.to_3x3()
            if pb_j.rotation_mode == "QUATERNION":
                q0_j = pb_j.rotation_quaternion.copy(); pb_j.keyframe_insert("rotation_quaternion", frame=f_impact - 1)
                for fr_j, deg in ((f_impact + 5, 11.0), (min(f_end, f_impact + 20), 8.5), (f_end, 8.0)):
                    qj = (mr_j.inverted() @ Euler((math.radians(deg), 0.0, 0.0), "XYZ").to_matrix() @ mr_j).to_quaternion().normalized()
                    pb_j.rotation_quaternion = (-qj if qj.dot(q0_j) < 0.0 else qj); pb_j.keyframe_insert("rotation_quaternion", frame=min(f_end, fr_j))
            else:
                e0_j = pb_j.rotation_euler.copy(); pb_j.keyframe_insert("rotation_euler", frame=f_impact - 1)
                for fr_j, deg in ((f_impact + 5, 11.0), (min(f_end, f_impact + 20), 8.5), (f_end, 8.0)):
                    pb_j.rotation_euler = Euler((e0_j.x + math.radians(deg), e0_j.y, e0_j.z), pb_j.rotation_mode); pb_j.keyframe_insert("rotation_euler", frame=min(f_end, fr_j))
        for ob_s in bpy.data.objects:
            if ob_s.type == "MESH" and ob_s.data and getattr(ob_s.data, "shape_keys", None):
                kbs = ob_s.data.shape_keys.key_blocks
                for sk_key, val in (("eyewide", 0.85), ("browup_inner", 0.78), ("browinnerup", 0.78), ("jawopen", 0.52), ("nostrilflare", 0.45)):
                    for kb in kbs:
                        if sk_key in kb.name.lower():
                            kb.keyframe_insert("value", frame=f_impact - 1); kb.value = val
                            kb.keyframe_insert("value", frame=min(f_end, f_impact + 4)); kb.keyframe_insert("value", frame=f_end)
        scene.frame_set(max(1, f_shot)); bpy.context.view_layer.update()

    exploded = 0
    if extra_can_obj is not None:
        can_pos = extra_can_obj.matrix_world.translation.copy()
        extra_can_obj.hide_render = False; extra_can_obj.keyframe_insert("hide_render", frame=f_shot + 1)
        extra_can_obj.hide_render = extra_can_obj.hide_viewport = True
        extra_can_obj.keyframe_insert("hide_render", frame=f_shot + 2); extra_can_obj.keyframe_insert("hide_viewport", frame=f_shot + 2)
        set_const_fcurves(extra_can_obj, ("hide_render", "hide_viewport"))
        exploded = len(_spawn_can_explosion(col, can_pos, f_shot, f_end))

    return {
        "head_pos": tuple(round(v, 4) for v in mid), "p_entry": tuple(round(v, 4) for v in p_en),
        "p_exit": tuple(round(v, 4) for v in p_ex), "thickness_mm": round(info["thickness_mm"], 2),
        "ray_hit": info["ray_hit"], "travel_dir": tuple(round(v, 4) for v in t_dir),
        "bullet": bullet.name, "hole_axis": axis_obj.name, "hole_tube": tube_obj.name,
        "patched_mats": patched_mats, "sparks": len(sparks), "smoke_wisps": len(smoke_wisps),
        "camera": cam_info, "f_shot": f_shot, "f_impact": f_impact, "f_end": f_end, "can_burst_objs": exploded,
    }
