"""hero_inflator.py — Stage 1 MEMS Sensor, Stage 2 Pyrotechnic Canister Cutaway & 3D Odometer."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import car_airbag_contract as C
import studio_animation as anim
import studio_physics as phys

_ODOM_HANDLER_NAME = "car_airbag_odometer_update"
_ODOM_TEXT_NAMES = ("Odometer_Text_Stage1", "Odometer_Text_Stage2")
# key -> (rgba, metallic, rough, emit, emit_col, alpha, shadow_bypass)
_MAT_SPECS: dict[str, tuple[Any, ...]] = {
    "Canister_Steel": ((0.64, 0.68, 0.72, 1.0), 0.94, 0.22, 0.0, None, 1.0, False),
    "Canister_CutCap": ((0.78, 0.80, 0.84, 1.0), 0.96, 0.16, 0.0, None, 1.0, False),
    "Squib_Copper": ((0.86, 0.44, 0.22, 1.0), 0.96, 0.20, 0.0, None, 1.0, False),
    "Squib_Spark": ((1.0, 0.68, 0.22, 1.0), 0.0, 0.10, 24.0, (1.0, 0.56, 0.14, 1.0), 1.0, True),
    "Propellant_Pellet": ((0.28, 0.24, 0.22, 1.0), 0.05, 0.72, 0.0, None, 1.0, False),
    "Cornstarch_Powder": ((0.86, 0.85, 0.82, 1.0), 0.0, 0.85, 0.0, None, 0.34, True),
    "Nitrogen_Gas": ((0.22, 0.86, 1.0, 1.0), 0.0, 0.15, 7.5, (0.20, 0.88, 1.0, 1.0), 0.62, True),
    "Airbag_Nylon": ((0.86, 0.85, 0.82, 1.0), 0.0, 0.78, 0.0, None, 1.0, False),
    "Odometer_Metal": ((0.12, 0.14, 0.17, 1.0), 0.88, 0.28, 0.0, None, 1.0, False),
    "Odometer_Screen": ((0.012, 0.016, 0.022, 1.0), 0.05, 0.18, 0.0, None, 1.0, False),
    "Odometer_Glow": ((1.0, 0.82, 0.30, 1.0), 0.0, 0.15, 3.6, (1.0, 0.78, 0.24, 1.0), 1.0, False),
    "MEMS_PCB": ((0.04, 0.24, 0.10, 1.0), 0.08, 0.34, 0.0, None, 1.0, False),
    "MEMS_IC": ((0.03, 0.03, 0.035, 1.0), 0.10, 0.42, 0.0, None, 1.0, False),
    "MEMS_Gold": ((0.95, 0.76, 0.28, 1.0), 1.0, 0.16, 0.0, None, 1.0, False),
    "Wire_Harness": ((0.05, 0.055, 0.06, 1.0), 0.15, 0.58, 0.0, None, 1.0, False),
    "MEMS_Pulse": ((1.0, 0.78, 0.22, 1.0), 0.0, 0.10, 18.0, (1.0, 0.72, 0.14, 1.0), 0.92, True),
}


def _mat(mats: dict[str, Any], key: str) -> Any:
    if (m := mats.get(key)) is not None: return m
    if (ex := bpy.data.materials.get(f"Mat_{key}")) is not None: return ex
    rgba, met, rough, emit, ecol, alpha, bypass = _MAT_SPECS[key]
    mat = bpy.data.materials.new(f"Mat_{key}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf, out = nt.nodes.get("Principled BSDF"), nt.nodes.get("Material Output")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = met, rough
        if alpha < 0.999 and "Alpha" in bsdf.inputs: bsdf.inputs["Alpha"].default_value = alpha
        if emit > 0.0 and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = ecol or rgba, emit
    if bypass and bsdf and out:
        lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(src, dst)
    mats[key] = mat
    return mat


def _key_pairs(owner: Any, prop: str, pairs: tuple[tuple[int, Any], ...]) -> None:
    for f, val in pairs:
        setattr(owner, prop, val)
        owner.keyframe_insert(prop, frame=f)


def _mesh_from_bm(
    name: str, bm: Any, col: Any, mat: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True, extra_mats: tuple[Any, ...] = (),
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    for em in extra_mats:
        if em is not None and em.name not in mesh.materials: mesh.materials.append(em)
    bm.to_mesh(mesh); bm.free()
    if smooth and len(mesh.polygons): mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.location, obj.rotation_euler, obj.visible_shadow = parent, loc, rot, shadow
    col.objects.link(obj)
    return obj


def _box(name: str, dims: tuple[float, float, float], col: Any, mat: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), bev: float = 0.0) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dims, 1.0)))
    if bev > 0.0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    return _mesh_from_bm(name, bm, col, mat, parent, loc, smooth=False)


def _curve_obj(name: str, pts: list[tuple[float, float, float]], col: Any, mat: Any, depth: float = 0.003, parent: Any = None, radii: list[float] | None = None, shadow: bool = True) -> Any:
    cd = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.use_fill_caps = "3D", depth, 4, True
    sp = cd.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if radii is not None: sp.points[i].radius = radii[i]
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
    cd.materials.append(mat)
    obj = bpy.data.objects.new(name, cd)
    obj.parent, obj.visible_shadow = parent, shadow
    col.objects.link(obj)
    return obj


def _revolve(profile_rz: list[tuple[float, float]], segs: int = 64) -> Any:
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(i * math.tau / segs), r * math.sin(i * math.tau / segs), z)) for i in range(segs)] for r, z in profile_rz]
    for k, r0 in enumerate(rings):
        r1 = rings[(k + 1) % len(rings)]
        for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    return bm


def _build_stage1_mems(col: Any, mats: dict[str, Any], root_s1: Any, total_frames: int) -> dict[str, Any]:
    mems = bpy.data.objects.new("MEMS_Sensor_Root", None)
    mems.parent, mems.location, mems.rotation_euler = root_s1, C.BUMPER_MEMS, (math.radians(-18.0), 0.0, math.radians(-22.0))
    col.objects.link(mems)
    _box("MEMS_Housing", (0.068, 0.050, 0.014), col, _mat(mats, "Canister_Steel"), mems, (0.0, 0.0, -0.008), 0.0018)
    _box("MEMS_PCB_Board", (0.058, 0.042, 0.0024), col, _mat(mats, "MEMS_PCB"), mems, (0.0, 0.0, 0.001))
    _box("MEMS_QFN_Chip", (0.015, 0.015, 0.0032), col, _mat(mats, "MEMS_IC"), mems, (0.0, 0.0, 0.0038), 0.0004)
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        for j in range(4):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * 0.013, -0.006 + j * 0.004, 0.0026)) @ Matrix.Diagonal((0.010, 0.0016, 0.0008, 1.0)))
    _mesh_from_bm("MEMS_Gold_Traces", bm, col, _mat(mats, "MEMS_Gold"), mems, smooth=False)

    p0, p1 = Vector(C.BUMPER_MEMS), Vector(C.WHEEL_HUB)
    axis = (p1 - p0).normalized()
    u_vec = axis.cross(Vector((0.0, 0.0, 1.0))).normalized()
    v_vec = u_vec.cross(axis).normalized()
    harness = _curve_obj("MEMS_Wire_Harness", [tuple(p0.lerp(p1, i / 24)) for i in range(25)], col, _mat(mats, "Wire_Harness"), 0.0048, root_s1)
    _curve_obj("MEMS_Wire_Braid", [tuple(p0.lerp(p1, i / 48) + 0.0056 * (math.cos(i * 0.9) * u_vec + math.sin(i * 0.9) * v_vec)) for i in range(49)], col, _mat(mats, "MEMS_Gold"), 0.0013, root_s1)

    m_pulse = _mat(mats, "MEMS_Pulse")
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.016)
    orb = _mesh_from_bm("MEMS_Pulse_Orb", bm, col, m_pulse, None, C.BUMPER_MEMS, shadow=False)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.002, radius2=0.013, depth=0.115)
    streak = _mesh_from_bm("MEMS_Pulse_Streak", bm, col, m_pulse, orb, (0.0, 0.0, -0.058), shadow=False)
    qd = axis.to_track_quat("Z", "Y").to_euler("XYZ")
    anim.animate_world_handoff(orb, lambda f: (C.mems_pulse_pos_at(f), (qd.x, qd.y, qd.z)), list(range(193, 301, 2)) + [300], "LINEAR", [(193, 300)], total_frames)
    anim.keyframe_visibility(streak, [(193, 300)], total_frames=total_frames)
    _key_pairs(orb, "scale", ((193, (0.7,) * 3), (205, (1.25,) * 3), (250, (1.05,) * 3), (295, (1.35,) * 3), (300, (0.8,) * 3)))
    return {"mems_root": mems, "harness": harness, "pulse_orb": orb, "pulse_streak": streak}


def _build_stage2_canister(col: Any, mats: dict[str, Any], root_s2: Any, total_frames: int) -> dict[str, Any]:
    m_steel, m_cap, m_copper = _mat(mats, "Canister_Steel"), _mat(mats, "Canister_CutCap"), _mat(mats, "Squib_Copper")
    m_spark, m_pellet, m_smoke = _mat(mats, "Squib_Spark"), _mat(mats, "Propellant_Pellet"), _mat(mats, "Cornstarch_Powder")
    m_gas, m_bag, m_dark = _mat(mats, "Nitrogen_Gas"), _mat(mats, "Airbag_Nylon"), _mat(mats, "Odometer_Metal")

    s2_loc = Vector(root_s2.location) if root_s2 else Vector((0.0, 0.0, 0.0))
    c_root = bpy.data.objects.new("Inflator_Canister_Root", None)
    c_root.parent, c_root.location = root_s2, tuple(Vector(C.CANISTER_ORIGIN) - s2_loc)
    col.objects.link(c_root)

    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.115, radius2=0.098, depth=0.068)
    _mesh_from_bm("Canister_Pedestal", bm, col, m_dark, c_root, (0.0, 0.0, -0.062))
    _curve_obj("Canister_Odom_StandArm", [(0.0, 0.092, -0.040), (0.0, 0.104, 0.045), (0.0, 0.088, 0.126), (0.0, 0.012, 0.130)], col, m_dark, 0.0055, c_root)

    # Heavy-walled machined steel housing (r=0.088m, h=0.056m) + EXACT -Y wedge cutaway + perforated filter ring
    prof = [(0.012, -0.028), (0.088, -0.028), (0.088, 0.008), (0.098, 0.008), (0.098, 0.016), (0.088, 0.016),
            (0.088, 0.028), (0.032, 0.028), (0.030, 0.021), (0.070, 0.021), (0.072, 0.018), (0.072, -0.018), (0.069, -0.021), (0.012, -0.021)]
    housing = _mesh_from_bm("Canister_Housing", _revolve(prof, 64), col, m_steel, c_root, extra_mats=(m_cap,))
    bm = bmesh.new()
    a0, a1, ro, zh = math.radians(-150.0), math.radians(-30.0), 0.14, 0.048
    wpts = [(0.0, 0.003), (ro * math.cos(a0), ro * math.sin(a0)), (0.0, -ro * 1.15), (ro * math.cos(a1), ro * math.sin(a1))]
    bot, top = [bm.verts.new((x, y, -zh)) for x, y in wpts], [bm.verts.new((x, y, zh)) for x, y in wpts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(4): bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    cutter = _mesh_from_bm("Canister_CutWedge", bm, col, m_cap, c_root, smooth=False, shadow=False)
    phys.add_live_boolean_cutaway(housing, cutter, inner_cap_material=m_cap, bevel_cut_m=0.0010)
    filt = _mesh_from_bm("Canister_Filter_Ring", _revolve([(0.059, -0.020), (0.062, -0.020), (0.062, 0.020), (0.059, 0.020)], 48), col, m_steel, c_root, extra_mats=(m_cap,))
    wf = filt.modifiers.new("FilterGrid", "WIREFRAME"); wf.thickness, wf.use_replace = 0.0016, True
    phys.add_live_boolean_cutaway(filt, cutter, inner_cap_material=m_cap, bevel_cut_m=0.0)

    # Center electric squib igniter + 2 copper leads + 2200K flash light + 18 flying spark streaks
    squib = _mesh_from_bm("Squib_Igniter_Body", _revolve([(0.002, -0.024), (0.011, -0.024), (0.011, 0.006), (0.008, 0.010), (0.002, 0.010)], 24), col, m_copper, c_root)
    for sx, nm in ((-0.0045, "L"), (0.0045, "R")):
        _curve_obj(f"Squib_Lead_{nm}", [(sx, 0.0, -0.062), (sx, 0.0, -0.020), (sx * 0.6, 0.0, -0.002)], col, m_copper, 0.0016, c_root)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.009)
    sc_obj = _mesh_from_bm("Squib_Spark_Core", bm, col, m_spark, c_root, (0.0, 0.0, 0.005), shadow=False)
    _key_pairs(sc_obj, "scale", ((301, (0.15,) * 3), (438, (0.18,) * 3), (440, (1.95,) * 3), (446, (1.35,) * 3), (560, (1.6,) * 3), (740, (1.15,) * 3), (870, (0.45,) * 3)))
    ld = bpy.data.lights.new("Squib_2200K_Light", "POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.56, 0.22), 0.008
    lo = bpy.data.objects.new("Squib_2200K_Light", ld); lo.parent, lo.location = c_root, (0.0, -0.008, 0.006); col.objects.link(lo)
    _key_pairs(ld, "energy", ((1, 0.0), (438, 0.0), (440, 145.0), (447, 52.0), (485, 88.0), (650, 96.0), (860, 24.0), (871, 0.0)))
    sparks: list[Any] = []
    for i in range(18):
        ang, el = i * (math.tau / 18.0) + (i % 3) * 0.11, -0.25 + 0.65 * ((i * 7) % 11) / 10.0
        vd = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el))).normalized()
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0002, radius2=0.0012, depth=0.016)
        so = _mesh_from_bm(f"Squib_Spark_{i:02d}", bm, col, m_spark, c_root, shadow=False)
        so.rotation_euler = vd.to_track_quat("Z", "Y").to_euler("XYZ")
        f0, f1 = 440 + (i % 6) * 2, 476 + (i % 6) * 6
        _key_pairs(so, "location", ((f0, vd * 0.006), (f1, vd * (0.048 + 0.018 * (i % 3)))))
        anim.keyframe_visibility(so, [(f0, f1)], total_frames=total_frames); sparks.append(so)

    # 48 stacked solid propellant pellets in 2 concentric rings (20 inner + 28 outer)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0060, radius2=0.0058, depth=0.0080)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0008, segments=2, affect="EDGES", clamp_overlap=True)
    pm = bpy.data.meshes.new("Propellant_Pellet_SharedMesh"); pm.materials.append(m_pellet); bm.to_mesh(pm); bm.free()
    pm.polygons.foreach_set("use_smooth", [True] * len(pm.polygons))
    pellets: list[Any] = []
    for rr, cnt, fi, fb in ((0.026, 10, 455, 590), (0.046, 14, 485, 720)):
        for li, z0 in enumerate((-0.011, 0.001)):
            for k in range(cnt):
                th = (k + 0.35 * li) * (math.tau / cnt)
                base = Vector((rr * math.cos(th), rr * math.sin(th), z0))
                po = bpy.data.objects.new(f"Pellet_{len(pellets):02d}", pm); po.parent, po.location = c_root, base; col.objects.link(po)
                df = fi + (k % 5) * 4; steps = (df, df + 16, df + 38, df + 72, fb)
                _key_pairs(po, "location", ((301, base), (df - 2, base), *((fc, base + Vector(((0.0022 if si % 2 == 0 else -0.0022) * math.cos(th), (0.0022 if si % 2 == 0 else -0.0022) * math.sin(th), 0.0028 * si))) for si, fc in enumerate(steps))))
                _key_pairs(po, "scale", ((301, (1.0,) * 3), (df - 2, (1.0,) * 3), *((fc, (sc,) * 3) for fc, sc in zip(steps, (1.12, 1.06, 0.90, 0.72, 0.48)))))
                pellets.append(po)
    if m_pellet.use_nodes and (pb := m_pellet.node_tree.nodes.get("Principled BSDF")) and "Emission Strength" in pb.inputs:
        pb.inputs["Emission Color"].default_value = (1.0, 0.34, 0.05, 1.0)
        _key_pairs(pb.inputs["Emission Strength"], "default_value", ((301, 0.0), (452, 0.0), (505, 5.5), (640, 7.2), (760, 2.0), (871, 0.0)))

    # 3-layer displaced flame core + backlit volume smoke dome (bound to local root_s2)
    tex = bpy.data.textures.new("FlameDisplaceTex", "CLOUDS"); tex.noise_scale = 0.035
    for nm, rad, ml, fs, fp, fe, sm in (("Flame_Core_Inner", 0.026, m_spark, 444, 580, 820, 1.35), ("Flame_Core_Outer", 0.046, m_spark, 470, 640, 860, 1.28), ("Chamber_Smoke_Dome", 0.062, m_smoke, 465, 700, 870, 1.38)):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
        fl = _mesh_from_bm(nm, bm, col, ml, c_root, (0.0, 0.0, 0.006), shadow=False)
        dp = fl.modifiers.new("FlameDisp", "DISPLACE"); dp.texture, dp.strength, dp.texture_coords, dp.texture_coords_object = tex, rad * 0.28, "OBJECT", root_s2
        _key_pairs(fl, "scale", ((fs, (0.05, 0.05, 0.06)), (fp, (sm, sm, sm * 1.15)), (fe, (sm * 0.82, sm * 0.82, sm * 0.94))))
        anim.keyframe_visibility(fl, [(fs, 870)], total_frames=total_frames)

    # 16 radial cyan N2 nitrogen gas jet splines roaring through diffuser ports into folded nylon-66 collar
    gas_jets: list[Any] = []
    for i in range(16):
        ct, st = math.cos(i * math.tau / 16.0), math.sin(i * math.tau / 16.0)
        pts = [(0.038 * ct, 0.038 * st, 0.004), (0.064 * ct, 0.064 * st, 0.012), (0.084 * ct, 0.084 * st, 0.024), (0.062 * ct, 0.062 * st, 0.048), (0.036 * ct, 0.036 * st, 0.076)]
        jet = _curve_obj(f"N2_GasJet_{i:02d}", pts, col, m_gas, 0.0028, c_root, [0.45, 0.75, 1.0, 1.2, 0.55], False)
        f0 = 640 + (i % 4) * 4
        _key_pairs(jet.data, "bevel_factor_end", ((f0, 0.0), (f0 + 42, 1.0)))
        _key_pairs(jet.data, "bevel_depth", ((640, 0.0024), (700, 0.0036), (780, 0.0028), (850, 0.0038)))
        anim.keyframe_visibility(jet, [(f0, 870)], total_frames=total_frames); gas_jets.append(jet)

    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.044)
    for v in bm.verts:
        pl = 1.0 + 0.14 * math.sin(8.0 * math.atan2(v.co.y, v.co.x)) + 0.08 * math.cos(5.0 * v.co.z / 0.044)
        v.co.x, v.co.y, v.co.z = v.co.x * 1.15 * pl, v.co.y * 1.15 * pl, max(0.0, (v.co.z + 0.044) * 0.46)
    collar = _mesh_from_bm("Airbag_Folded_Collar", bm, col, m_bag, c_root, (0.0, 0.0, 0.028))
    _key_pairs(collar, "scale", ((301, (1.0, 1.0, 0.85)), (640, (1.0, 1.0, 0.85)), (730, (1.28, 1.28, 1.24)), (870, (1.42, 1.42, 1.48))))
    return {"canister_root": c_root, "housing": housing, "squib": squib, "pellets": pellets, "gas_jets": gas_jets, "collar": collar, "sparks": sparks}


def _build_odometer_unit(tag: str, col: Any, mats: dict[str, Any], parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], size_wh: tuple[float, float], foot_h: float, font_data: Any) -> dict[str, Any]:
    m_metal, m_scr, m_glow = _mat(mats, "Odometer_Metal"), _mat(mats, "Odometer_Screen"), _mat(mats, "Odometer_Glow")
    w, h = size_wh
    root = bpy.data.objects.new(f"Odometer_Root_{tag}", None)
    root.parent, root.location, root.rotation_euler = parent, loc, tuple(math.radians(a) for a in rot_deg)
    col.objects.link(root)
    bezel = _box(f"Odometer_Bezel_{tag}", (w, 0.011, h), col, m_metal, root, bev=0.0014)
    _box(f"Odometer_Screen_{tag}", (w * 0.88, 0.002, h * 0.72), col, m_scr, root, (0.0, -0.0052, 0.0))
    if foot_h > 0.0: _box(f"Odometer_Foot_{tag}", (w * 0.42, 0.010, foot_h), col, m_metal, root, (0.0, 0.002, -(h + foot_h) * 0.5))
    fd = bpy.data.curves.new(f"Odometer_Text_{tag}_Curve", "FONT")
    fd.body, fd.align_x, fd.align_y, fd.size, fd.extrude = f"{C.sim_ms_at(1):04.1f} ms", "CENTER", "CENTER", h * 0.54, 0.0004
    if font_data is not None: fd.font = font_data
    fd.materials.append(m_glow)
    t_obj = bpy.data.objects.new(f"Odometer_Text_{tag}", fd)
    t_obj.parent, t_obj.visible_shadow, t_obj.location, t_obj.rotation_euler = root, False, (0.0, -0.0066, 0.0), (math.radians(90.0), 0.0, 0.0)
    col.objects.link(t_obj)
    return {"root": root, "bezel": bezel, "text": t_obj}


def _register_odometer_handler() -> None:
    handlers = bpy.app.handlers.frame_change_post
    handlers[:] = [h for h in handlers if getattr(h, "__name__", "") != _ODOM_HANDLER_NAME]

    @bpy.app.handlers.persistent
    def car_airbag_odometer_update(scene: Any, _depsgraph: Any = None) -> None:
        label = f"{C.sim_ms_at(scene.frame_current):04.1f} ms"
        for nm in _ODOM_TEXT_NAMES:
            if (ob := bpy.data.objects.get(nm)) is not None and ob.type == "FONT" and ob.data.body != label:
                ob.data.body = label

    handlers.append(car_airbag_odometer_update)


def build_hero_inflator(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Build Stage 1 MEMS pulse, Stage 2 pyrotechnic cutaway canister, and dual diegetic odometers."""
    root_s1, root_s2 = roots.get("stage1"), roots.get("stage2")
    s1, s2 = _build_stage1_mems(col, mats, root_s1, total_frames), _build_stage2_canister(col, mats, root_s2, total_frames)
    font_data = None
    for p in (Path(__file__).resolve().parent.parent / "subtitles/fonts/DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try: font_data = bpy.data.fonts.load(str(p), check_existing=True); break
            except Exception: pass
    s2_off = tuple(Vector((40.0, 0.0, 1.13)) - (Vector(root_s2.location) if root_s2 else Vector((0.0, 0.0, 0.0))))
    od1 = _build_odometer_unit("Stage1", col, mats, root_s1, (-0.38, -0.26, 1.24), (2.0, 0.0, -56.0), (0.078, 0.026), 0.038, font_data)
    od2 = _build_odometer_unit("Stage2", col, mats, root_s2, s2_off, (-16.0, 0.0, 0.0), (0.056, 0.019), 0.0, font_data)
    _register_odometer_handler()
    return {**s1, **s2, "odometers": {"stage1": od1, "stage2": od2}}
