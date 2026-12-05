"""hero_inflator.py — Cinema V2 Stage 1 MEMS Sensor, Stage 2 Macro Inflator Cutaway & 3D Odometer."""
from __future__ import annotations
import math
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, studio_animation as anim, studio_physics as phys

_ODOM_HANDLER_NAME, _ODOM_TEXT_NAMES = "car_airbag_odometer_update", ("Odometer_Text_Stage1", "Odometer_Text_Stage2")
# key -> (rgba, metallic, rough, emit, emit_col, alpha, shadow_bypass)
_MAT_SPECS: dict[str, tuple[Any, ...]] = {
    "Canister_Steel": ((0.58, 0.62, 0.67, 1.0), 0.95, 0.22, 0.0, None, 1.0, False), "Canister_CutCap": ((0.76, 0.79, 0.84, 1.0), 0.96, 0.16, 0.0, None, 1.0, False),
    "Hub_Chrome": ((0.84, 0.87, 0.91, 1.0), 0.98, 0.11, 0.0, None, 1.0, False), "Squib_Copper": ((0.88, 0.46, 0.20, 1.0), 0.96, 0.18, 0.0, None, 1.0, False),
    "Squib_Ceramic": ((0.86, 0.84, 0.80, 1.0), 0.0, 0.24, 0.0, None, 1.0, False), "Squib_Spark": ((1.0, 0.64, 0.18, 1.0), 0.0, 0.10, 18.0, (1.0, 0.56, 0.14, 1.0), 1.0, True),
    "Propellant_Pellet": ((0.09, 0.09, 0.095, 1.0), 0.04, 0.82, 0.0, None, 1.0, False), "Nitrogen_Gas": ((0.22, 0.86, 1.0, 1.0), 0.0, 0.15, 16.0, (0.20, 0.88, 1.0, 1.0), 0.72, True),
    "Airbag_Nylon": ((0.80, 0.78, 0.73, 1.0), 0.0, 0.80, 0.0, None, 1.0, False), "Nylon_Band": ((0.11, 0.12, 0.14, 1.0), 0.05, 0.68, 0.0, None, 1.0, False),
    "Workbench_Matte": ((0.042, 0.046, 0.054, 1.0), 0.36, 0.62, 0.0, None, 1.0, False), "Odometer_Metal": ((0.10, 0.12, 0.15, 1.0), 0.90, 0.28, 0.0, None, 1.0, False),
    "Odometer_Screen": ((0.008, 0.011, 0.016, 1.0), 0.04, 0.22, 0.0, None, 1.0, False), "Odometer_Glow": ((1.0, 0.80, 0.26, 1.0), 0.0, 0.15, 3.6, (1.0, 0.76, 0.22, 1.0), 1.0, False),
    "MEMS_PCB": ((0.04, 0.24, 0.10, 1.0), 0.08, 0.34, 0.0, None, 1.0, False), "MEMS_IC": ((0.03, 0.03, 0.035, 1.0), 0.10, 0.42, 0.0, None, 1.0, False),
    "MEMS_Gold": ((0.95, 0.76, 0.28, 1.0), 1.0, 0.16, 0.0, None, 1.0, False), "Wire_Harness": ((0.045, 0.050, 0.055, 1.0), 0.15, 0.58, 0.0, None, 1.0, False),
    "MEMS_Pulse": ((1.0, 0.78, 0.22, 1.0), 0.0, 0.10, 18.0, (1.0, 0.72, 0.14, 1.0), 0.92, True),
}

def _mat(mats: dict[str, Any], key: str) -> Any:
    if (m := mats.get(key)) is not None: return m
    if (ex := bpy.data.materials.get(f"Mat_{key}")) is not None: return ex
    rgba, met, rough, emit, ecol, alpha, bypass = _MAT_SPECS[key]
    mat = bpy.data.materials.new(f"Mat_{key}"); mat.use_nodes = True; nt = mat.node_tree
    bsdf, out = nt.nodes.get("Principled BSDF"), nt.nodes.get("Material Output")
    if bsdf:
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgba, met, rough
        if alpha < 0.999 and "Alpha" in bsdf.inputs: bsdf.inputs["Alpha"].default_value = alpha
        if emit > 0.0 and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = ecol or rgba, emit
    if bypass and bsdf and out:
        lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        for s, d in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(s, d)
    mats[key] = mat; return mat

def _key_pairs(owner: Any, prop: str, pairs: tuple[tuple[int, Any], ...]) -> None:
    for f, val in pairs: setattr(owner, prop, val); owner.keyframe_insert(prop, frame=f)

def _mesh_from_bm(
    name: str, bm: Any, col: Any, mat: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True, extra_mats: tuple[Any, ...] = (),
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(f"{name}_Mesh"); mesh.materials.append(mat)  # Blender 5.3: append BEFORE bm.to_mesh()
    for em in extra_mats:
        if em is not None and em.name not in mesh.materials: mesh.materials.append(em)
    bm.to_mesh(mesh); bm.free()
    if smooth and len(mesh.polygons): mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.location, obj.rotation_euler, obj.visible_shadow = parent, loc, rot, shadow
    col.objects.link(obj); return obj

def _box(name: str, dims: tuple[float, float, float], col: Any, mat: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), bev: float = 0.0) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dims, 1.0)))
    if bev > 0.0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    return _mesh_from_bm(name, bm, col, mat, parent, loc, smooth=False)

def _curve_obj(name: str, pts: list[tuple[float, float, float]], col: Any, mat: Any, depth: float = 0.003, parent: Any = None, radii: list[float] | None = None, shadow: bool = True) -> Any:
    cd = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.use_fill_caps = "3D", depth, 4, True
    sp = cd.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if radii is not None: sp.points[i].radius = radii[i]
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts)); cd.materials.append(mat)
    obj = bpy.data.objects.new(name, cd); obj.parent, obj.visible_shadow = parent, shadow; col.objects.link(obj); return obj

def _revolve(profile_rz: list[tuple[float, float]], segs: int = 64) -> Any:
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(i * math.tau / segs), r * math.sin(i * math.tau / segs), z)) for i in range(segs)] for r, z in profile_rz]
    for k, r0 in enumerate(rings):
        r1 = rings[(k + 1) % len(rings)]
        for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    return bm

def _add_hex_bolt(bm: Any, x: float, y: float, z0: float, rh: float, hh: float, rw: float, hw: float) -> None:
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rw, radius2=rw * 0.96, depth=hw, matrix=Matrix.Translation((x, y, z0 + hw * 0.5)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rh, radius2=rh * 0.94, depth=hh, matrix=Matrix.Translation((x, y, z0 + hw + hh * 0.5)))

def _add_oct_slab(bm: Any, hx: float, hy: float, c: float, z0: float, z1: float, ox: float = 0.0) -> None:
    pts = [(hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c), (-hx + c, -hy)]
    bot, top = [bm.verts.new((px + ox, py, z0)) for px, py in pts], [bm.verts.new((px + ox, py, z1)) for px, py in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(8): bm.faces.new((bot[i], bot[(i + 1) % 8], top[(i + 1) % 8], top[i]))

def _inject_pellet_radial_burn(m_pellet: Any, c_root: Any) -> None:
    """Multiply `Propellant_Pellet` emission by a `c_root`-local radial molten wave (`f=455..720`)."""
    if not m_pellet or not m_pellet.use_nodes: return
    nt = m_pellet.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    if nt.nodes.get("Pellet_Radial_Front") or not bsdf or "Emission Strength" not in bsdf.inputs: return
    tc, sep, comb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    tc.object = c_root; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "LENGTH"; nt.links.new(comb.outputs["Vector"], vm.inputs[0])
    rf = nt.nodes.new("ShaderNodeValue"); rf.name = "Pellet_Radial_Front"
    f_sq, f_pb, f_n2, b3e = C.EV["squib_spark"], C.EV["rehook_pellet_burn"], C.EV["nitrogen_surge"], C.BEATS["B3"][1]
    _key_pairs(rf.outputs[0], "default_value", ((1, 0.006), (f_sq + 12, 0.008), (f_sq + 48, 0.026), (f_sq + 105, 0.043), (f_pb + 38, 0.064), (f_n2 + 80, 0.075), (b3e + 5, 0.075)))
    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    nt.links.new(rf.outputs[0], sub.inputs[0]); nt.links.new(vm.outputs["Value"], sub.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.006, 0.012; nt.links.new(sub.outputs["Value"], mr.inputs["Value"])
    em_in, mul = bsdf.inputs["Emission Strength"], nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    if em_in.is_linked:
        orig = em_in.links[0].from_socket
        for lk in list(em_in.links): nt.links.remove(lk)
        nt.links.new(orig, mul.inputs[0])
    else:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.04, 1.0)
        amp = nt.nodes.new("ShaderNodeValue"); amp.name = "Pellet_Radial_Amp"
        _key_pairs(amp.outputs[0], "default_value", ((C.BEATS["B2"][0], 0.0), (f_sq + 14, 0.0), (f_sq + 80, 8.5), (f_n2, 13.5), (f_n2 + 80, 8.5), (b3e - 30, 1.2), (b3e + 1, 0.0)))
        nt.links.new(amp.outputs[0], mul.inputs[0])
    nt.links.new(mr.outputs["Result"], mul.inputs[1]); nt.links.new(mul.outputs["Value"], em_in)

def _detect_stage2_bench_z(root_s2: Any, c_world_z: float) -> float | None:
    if root_s2 is None: return None
    bpy.context.view_layer.update()
    tops = [max((ob.matrix_world @ Vector(c)).z for c in ob.bound_box) for ob in root_s2.children_recursive if ob.type == "MESH" and ob.data is not None and not any(t in ob.name.lower() for t in ("chamber", "backdrop", "dome", "canister"))]
    valid = [z for z in tops if 0.72 <= z <= c_world_z - 0.028]
    return (max(valid) - c_world_z) if valid else None

def _build_stage1_mems(col: Any, mats: dict[str, Any], root_s1: Any, total_frames: int) -> dict[str, Any]:
    mems = bpy.data.objects.new("MEMS_Sensor_Root", None)
    mems.parent, mems.location, mems.rotation_euler = root_s1, C.BUMPER_MEMS, (math.radians(-18.0), 0.0, math.radians(-22.0)); col.objects.link(mems)
    _box("MEMS_Housing", (0.068, 0.050, 0.014), col, _mat(mats, "Canister_Steel"), mems, (0.0, 0.0, -0.008), 0.0018)
    _box("MEMS_PCB_Board", (0.058, 0.042, 0.0024), col, _mat(mats, "MEMS_PCB"), mems, (0.0, 0.0, 0.001))
    _box("MEMS_QFN_Chip", (0.015, 0.015, 0.0032), col, _mat(mats, "MEMS_IC"), mems, (0.0, 0.0, 0.0038), 0.0004)
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        for j in range(4): bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * 0.013, -0.006 + j * 0.004, 0.0026)) @ Matrix.Diagonal((0.010, 0.0016, 0.0008, 1.0)))
    _mesh_from_bm("MEMS_Gold_Traces", bm, col, _mat(mats, "MEMS_Gold"), mems, smooth=False)
    p0, p1 = Vector(C.BUMPER_MEMS), Vector(C.WHEEL_HUB); axis = (p1 - p0).normalized()
    u_vec = axis.cross(Vector((0.0, 0.0, 1.0))).normalized(); v_vec = u_vec.cross(axis).normalized()
    c0, c1 = C.BEATS["B2"][0], C.BEATS["B2"][1]; c_span = float(c1 - c0)
    harness = _curve_obj("MEMS_Wire_Harness", [tuple(Vector(C.mems_pulse_pos_at(c0 + c_span * i / 24.0)) - Vector((0.0, C.car_offset_y_at(c0 + c_span * i / 24.0), 0.0))) for i in range(25)], col, _mat(mats, "Wire_Harness"), 0.0055, root_s1)
    _curve_obj("MEMS_Wire_Braid", [tuple(Vector(C.mems_pulse_pos_at(c0 + c_span * i / 48.0)) - Vector((0.0, C.car_offset_y_at(c0 + c_span * i / 48.0), 0.0)) + 0.0062 * (math.cos(i * 0.9) * u_vec + math.sin(i * 0.9) * v_vec)) for i in range(49)], col, _mat(mats, "MEMS_Gold"), 0.0018, root_s1)
    m_pulse = _mat(mats, "MEMS_Pulse")
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.028)
    orb = _mesh_from_bm("MEMS_Pulse_Orb", bm, col, m_pulse, None, C.BUMPER_MEMS, shadow=False)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.004, radius2=0.022, depth=0.22)
    streak = _mesh_from_bm("MEMS_Pulse_Streak", bm, col, m_pulse, orb, (0.0, 0.0, -0.068), shadow=False)
    qd = axis.to_track_quat("Z", "Y").to_euler("XYZ")
    anim.animate_world_handoff(orb, lambda f: (C.mems_pulse_pos_at(f), (qd.x, qd.y, qd.z)), list(range(c0, c1 + 1, 2)) + [c1], "LINEAR", [(c0, c1)], total_frames)
    anim.keyframe_visibility(streak, [(c0, c1)], total_frames=total_frames)
    _key_pairs(orb, "scale", ((c0, (0.7,) * 3), (c0 + 12, (1.35,) * 3), ((c0 + c1) // 2, (1.15,) * 3), (c1 - 5, (1.40,) * 3), (c1, (0.8,) * 3)))
    return {"mems_root": mems, "harness": harness, "pulse_orb": orb, "pulse_streak": streak}

def _build_canister_base_and_bench(col: Any, mats: dict[str, Any], root_s2: Any, c_root: Any) -> tuple[Any, float]:
    """Bolted `r=0.115m` steel hub mounting flange + 4 hex bolts + wire conduit port seated flush on workbench."""
    m_steel, m_chrome, m_copper = _mat(mats, "Canister_Steel"), _mat(mats, "Hub_Chrome"), _mat(mats, "Squib_Copper")
    m_dark, m_wire = _mat(mats, "Odometer_Metal"), _mat(mats, "Wire_Harness")
    bench_z = _detect_stage2_bench_z(root_s2, C.CANISTER_ORIGIN[2])
    if bench_z is None:
        bench_z = -0.058
        _box("Stage2_Machined_Workbench", (1.60, 1.60, 0.072), col, _mat(mats, "Workbench_Matte"), c_root, (0.0, 0.0, bench_z - 0.036), 0.004)
    z_fl_bot, z_fl_top = max(bench_z, -0.058), min(-0.034, max(bench_z, -0.058) + 0.015)
    f_prof = [(0.014, z_fl_bot), (0.113, z_fl_bot), (0.115, z_fl_bot + 0.002), (0.115, z_fl_top - 0.002), (0.113, z_fl_top), (0.091, z_fl_top), (0.091, -0.028), (0.014, -0.028)]
    flange = _mesh_from_bm("Canister_Hub_Flange", _revolve(f_prof, 64), col, m_steel, c_root)
    if bench_z < z_fl_bot - 0.002:
        _mesh_from_bm("Canister_Fixture_Riser", _revolve([(0.016, bench_z), (0.118, bench_z), (0.118, z_fl_bot), (0.016, z_fl_bot)], 48), col, m_dark, c_root)
    bm_b = bmesh.new()
    for deg in (-140.0, -40.0, 40.0, 140.0):
        _add_hex_bolt(bm_b, 0.102 * math.cos(math.radians(deg)), 0.102 * math.sin(math.radians(deg)), z_fl_top, 0.0080, 0.0068, 0.0112, 0.0018)
    _mesh_from_bm("Canister_Flange_Bolts", bm_b, col, m_chrome, c_root, smooth=False)
    ang_p = math.radians(-162.0); cp, sp, zm = math.cos(ang_p), math.sin(ang_p), 0.5 * (z_fl_bot + z_fl_top)
    _mesh_from_bm("Canister_Conduit_Port", _revolve([(0.006, 0.0), (0.011, 0.0), (0.011, 0.011), (0.009, 0.013), (0.009, 0.022), (0.006, 0.022)], 12), col, m_copper, c_root, (0.108 * cp, 0.108 * sp, zm), (0.0, math.pi * 0.5, ang_p), smooth=False)
    _curve_obj("Canister_Conduit_Cable", [(0.128 * cp, 0.128 * sp, zm), (0.155 * cp, 0.155 * sp, zm - 0.002), (0.205 * cp, 0.190 * sp, z_fl_bot + 0.005), (0.310 * cp, 0.250 * sp, z_fl_bot + 0.005)], col, m_wire, 0.0052, c_root)
    _curve_obj("Canister_Odom_StandArm", [(0.0, 0.098, z_fl_top), (0.0, 0.110, 0.046), (0.0, 0.088, 0.126), (0.0, 0.008, 0.130)], col, m_dark, 0.0052, c_root)
    return flange, z_fl_bot

def _build_retainer_and_nylon_bundle(col: Any, mats: dict[str, Any], c_root: Any, cutter: Any, total_frames: int) -> tuple[Any, Any]:
    """Upper machined diffuser retaining ring + hex bolts cradling a sharp-creased accordion Nylon-66 pack."""
    m_steel, m_cap, m_chrome = _mat(mats, "Canister_Steel"), _mat(mats, "Canister_CutCap"), _mat(mats, "Hub_Chrome")
    r_prof = [(0.044, 0.028), (0.089, 0.028), (0.089, 0.0345), (0.067, 0.0345), (0.066, 0.0375), (0.056, 0.0375), (0.055, 0.0325), (0.044, 0.0325)]
    ring = _mesh_from_bm("Canister_Diffuser_Ring", _revolve(r_prof, 64), col, m_steel, c_root, extra_mats=(m_cap,))
    phys.add_live_boolean_cutaway(ring, cutter, inner_cap_material=m_cap, bevel_cut_m=0.0008)
    bm_rb = bmesh.new()
    for deg in (-164.0, -16.0, 20.0, 56.0, 90.0, 124.0, 160.0):
        _add_hex_bolt(bm_rb, 0.078 * math.cos(math.radians(deg)), 0.078 * math.sin(math.radians(deg)), 0.0345, 0.0052, 0.0044, 0.0074, 0.0012)
    _mesh_from_bm("Canister_Retainer_Bolts", bm_rb, col, m_chrome, c_root, smooth=False)
    # Sculpted S-pleated ruffled woven Nylon-66 cloth cushion (replaces flat stacked tiles!)
    bm = bmesh.new()
    for k in range(5):
        z0, z1, ox, sc = k * 0.0056, k * 0.0056 + 0.0050, (0.0022 if k % 2 == 0 else -0.0022), 1.0 - 0.022 * k
        _add_oct_slab(bm, 0.046 * sc, 0.039 * sc, 0.014, z0, z1, ox)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        r_xy = math.hypot(v.co.x, v.co.y)
        ruffle = 0.0014 * math.sin(v.co.x * 160.0 + v.co.z * 320.0) * math.cos(v.co.y * 140.0)
        puff = 0.0020 * math.sin(r_xy * 65.0)
        v.co.z += ruffle + puff
        v.co.x *= 1.0 + 0.04 * math.sin(v.co.z * 520.0)
    collar = _mesh_from_bm("Airbag_Folded_Collar", bm, col, _mat(mats, "Airbag_Nylon"), c_root, (0.0, 0.0, 0.0325), smooth=True)
    b2s, f_n2, b3e = C.BEATS["B2"][0], C.EV["nitrogen_surge"], C.BEATS["B3"][1]
    _key_pairs(collar, "scale", ((b2s, (1.0, 1.0, 1.0)), (f_n2, (1.0, 1.0, 1.0)), (f_n2 + 55, (1.07, 1.07, 1.32)), (f_n2 + 80, (1.10, 1.10, 1.46)), (b3e - 70, (1.15, 1.15, 1.68)), (b3e, (1.18, 1.18, 1.80))))
    bm_st = bmesh.new()
    for sx in (-0.022, 0.022):
        bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((sx, 0.0, 0.0285)) @ Matrix.Diagonal((0.006, 0.080, 0.0014, 1.0)))
        for sy in (-0.0398, 0.0398): bmesh.ops.create_cube(bm_st, size=1.0, matrix=Matrix.Translation((sx, sy, 0.0145)) @ Matrix.Diagonal((0.006, 0.0014, 0.028, 1.0)))
    anim.keyframe_visibility(_mesh_from_bm("Airbag_Pack_TearBands", bm_st, col, _mat(mats, "Nylon_Band"), collar, smooth=False), [(b2s, f_n2 + 18)], total_frames=total_frames)
    return ring, collar

def _build_squib_and_pellets(col: Any, mats: dict[str, Any], c_root: Any, z_fl_bot: float, total_frames: int) -> tuple[Any, list[Any], list[Any]]:
    """Precision copper/ceramic squib, 2 twisted leads, compact 2800K spiky spark + 28 embers & 48 beveled tablets."""
    m_copper, m_cer, m_gold = _mat(mats, "Squib_Copper"), _mat(mats, "Squib_Ceramic"), _mat(mats, "MEMS_Gold")
    m_spark, m_pellet = _mat(mats, "Squib_Spark"), _mat(mats, "Propellant_Pellet")
    sq_prof = [(0.002, -0.022), (0.011, -0.022), (0.011, -0.012), (0.0092, -0.011), (0.0092, -0.004), (0.0108, -0.003), (0.0108, 0.0075), (0.0086, 0.010), (0.0042, 0.010), (0.0036, 0.0065), (0.0015, 0.0065)]
    squib = _mesh_from_bm("Squib_Igniter_Body", _revolve(sq_prof, 32), col, m_copper, c_root)
    _mesh_from_bm("Squib_Ceramic_Collar", _revolve([(0.0091, -0.0112), (0.0105, -0.0112), (0.0105, -0.0038), (0.0091, -0.0038)], 32), col, m_cer, c_root)
    for phase, nm, ml in ((0.0, "L", m_gold), (math.pi, "R", m_copper)):
        _curve_obj(f"Squib_TwistedLead_{nm}", [(0.0036 * math.cos(phase + 3.2 * math.tau * i / 20), 0.0036 * math.sin(phase + 3.2 * math.tau * i / 20), z_fl_bot + (-0.020 - z_fl_bot) * (i / 20)) for i in range(21)], col, ml, 0.0014, c_root)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.0096)
    for v in bm.verts:
        n = v.co.normalized()
        v.co *= 0.60 + 0.62 * abs(math.sin(5.2 * n.x + 3.1 * n.y) * math.cos(6.4 * n.y - 4.3 * n.z) * math.sin(7.1 * n.z + 2.4 * n.x))
    sc_obj = _mesh_from_bm("Squib_Spark_Core", bm, col, m_spark, c_root, (0.0, 0.0, 0.010), shadow=False)
    tex = bpy.data.textures.new("SquibSparkDispTex", "CLOUDS"); tex.noise_scale = 0.014
    dp = sc_obj.modifiers.new("SparkDisp", "DISPLACE"); dp.texture, dp.strength, dp.texture_coords, dp.texture_coords_object = tex, 0.0036, "OBJECT", c_root
    b2s, f_sq, f_pb, f_n2, b3e = C.BEATS["B2"][0], C.EV["squib_spark"], C.EV["rehook_pellet_burn"], C.EV["nitrogen_surge"], C.BEATS["B3"][1]
    _key_pairs(sc_obj, "scale", ((f_sq - 2, (0.25,) * 3), (f_sq, (1.18, 1.18, 1.24)), (f_sq + 6, (0.94, 0.94, 1.02)), (f_sq + 75, (1.06, 1.06, 1.12)), (f_pb, (0.42,) * 3)))
    anim.keyframe_visibility(sc_obj, [(f_sq - 2, f_pb + 2)], total_frames=total_frames)
    ld = bpy.data.lights.new("Squib_2800K_Light", "POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.66, 0.28), 0.006
    lo = bpy.data.objects.new("Squib_2800K_Light", ld); lo.parent, lo.location = c_root, (0.0, -0.008, 0.012); col.objects.link(lo)
    _key_pairs(ld, "energy", ((1, 0.0), (f_sq - 2, 0.0), (f_sq, 105.0), (f_sq + 7, 48.0), (f_sq + 50, 52.0), (f_n2 + 10, 26.0), (f_n2 + 120, 18.0), (b3e - 5, 6.0), (b3e + 1, 0.0)))
    sparks: list[Any] = []; org = Vector((0.0, 0.0, 0.010))
    for i in range(28):
        ang = math.radians(-162.0 + 144.0 * (i / 17.0)) if i < 18 else (i - 18) * (math.tau / 10.0) + 0.25
        el = math.radians(10.0 + 48.0 * ((i * 7) % 11) / 10.0)
        vd = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el))).normalized()
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.00012, radius2=0.00085, depth=0.014 + 0.006 * (i % 3))
        so = _mesh_from_bm(f"Squib_Ember_{i:02d}", bm, col, m_spark, c_root, shadow=False); so.rotation_euler = vd.to_track_quat("Z", "Y").to_euler("XYZ")
        f0, f1 = (f_sq - 2 if i < 18 else f_sq + 2 + (i - 18) * 5), (f_sq + 32 if i < 18 else f_sq + 36 + (i - 18) * 5) + (i % 4) * 5
        _key_pairs(so, "location", ((f0, org + vd * 0.006), (f0 + 3, org + vd * (0.019 + 0.022 * ((i * 5) % 9) / 8.0)), (f1, org + vd * (0.056 + 0.016 * (i % 3)))))
        anim.keyframe_visibility(so, [(f0, f1)], total_frames=total_frames); sparks.append(so)
    bm_p = _revolve([(0.0004, -0.0030), (0.0044, -0.0030), (0.0055, -0.0019), (0.0055, 0.0019), (0.0044, 0.0030), (0.0020, 0.0027), (0.0004, 0.0027)], 20)
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces[:])
    pm = bpy.data.meshes.new("Propellant_Pellet_SharedMesh"); pm.materials.append(m_pellet); bm_p.to_mesh(pm); bm_p.free()
    pm.polygons.foreach_set("use_smooth", [False] * len(pm.polygons)); _inject_pellet_radial_burn(m_pellet, c_root)
    pellets: list[Any] = []
    for rr, cnt, zs, fi, fb in ((0.0225, 8, (-0.0180, -0.0119), f_sq + 15, f_pb + 24), (0.0360, 10, (-0.0180, -0.0119), f_sq + 45, f_n2 + 35), (0.0490, 12, (-0.0180,), f_sq + 75, f_n2 + 85)):
        for li, z0 in enumerate(zs):
            for k in range(cnt):
                th = (k + 0.38 * li) * (math.tau / cnt); base = Vector((rr * math.cos(th), rr * math.sin(th), z0))
                po = bpy.data.objects.new(f"Pellet_{len(pellets):02d}", pm); po.parent, po.location = c_root, base
                po.rotation_euler = (math.radians(((k * 7 + li * 3) % 7 - 3) * 1.4), math.radians(((k * 5 + li * 4) % 7 - 3) * 1.4), th)
                col.objects.link(po); df = fi + (k % 4) * 4; steps = (df, df + 18, df + 44, df + 78, fb)
                _key_pairs(po, "location", ((b2s, base), (df - 2, base), *((fc, base + Vector(((0.0016 if si % 2 == 0 else -0.0016) * math.cos(th), (0.0016 if si % 2 == 0 else -0.0016) * math.sin(th), 0.0018 * si))) for si, fc in enumerate(steps))))
                _key_pairs(po, "scale", ((b2s, (1.0,) * 3), (df - 2, (1.0,) * 3), *((fc, (sc,) * 3) for fc, sc in zip(steps, (1.08, 1.03, 0.90, 0.74, 0.56)))))
                pellets.append(po)
    return squib, sparks, pellets

def _build_stage2_canister(col: Any, mats: dict[str, Any], root_s2: Any, total_frames: int) -> dict[str, Any]:
    m_steel, m_cap, m_gas = _mat(mats, "Canister_Steel"), _mat(mats, "Canister_CutCap"), _mat(mats, "Nitrogen_Gas")
    # Mount steel inflator canister scaled 0.56x literally INSIDE the real steering wheel hub (ZERO Stage 2!)
    c_root = bpy.data.objects.new("Inflator_Canister_Root", None)
    c_root.parent, c_root.location = root_s2, C.CANISTER_ORIGIN
    c_root.rotation_euler = (math.radians(-70.0), 0.0, math.radians(180.0))
    c_root.scale = (0.56, 0.56, 0.56); col.objects.link(c_root)
    flange, z_fl_bot = _build_canister_base_and_bench(col, mats, root_s2, c_root)
    prof = [(0.012, -0.028), (0.088, -0.028), (0.088, 0.008), (0.097, 0.008), (0.097, 0.016), (0.088, 0.016), (0.088, 0.028), (0.044, 0.028), (0.042, 0.021), (0.070, 0.021), (0.072, 0.018), (0.072, -0.018), (0.069, -0.021), (0.012, -0.021)]
    housing = _mesh_from_bm("Canister_Housing", _revolve(prof, 64), col, m_steel, c_root, extra_mats=(m_cap,))
    bm = bmesh.new(); a0, a1, ro, zh = math.radians(-150.0), math.radians(-30.0), 0.14, 0.046
    wpts = [(0.0, 0.003), (ro * math.cos(a0), ro * math.sin(a0)), (0.0, -ro * 1.15), (ro * math.cos(a1), ro * math.sin(a1))]
    bot, top = [bm.verts.new((x, y, -zh)) for x, y in wpts], [bm.verts.new((x, y, zh)) for x, y in wpts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(4): bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    cutter = _mesh_from_bm("Canister_CutWedge", bm, col, m_cap, c_root, smooth=False, shadow=False)
    phys.add_live_boolean_cutaway(housing, cutter, inner_cap_material=m_cap, bevel_cut_m=0.0010)
    filt = _mesh_from_bm("Canister_Filter_Ring", _revolve([(0.059, -0.020), (0.062, -0.020), (0.062, 0.020), (0.059, 0.020)], 48), col, m_steel, c_root, extra_mats=(m_cap,))
    wf = filt.modifiers.new("FilterGrid", "WIREFRAME"); wf.thickness, wf.use_replace = 0.0016, True
    phys.add_live_boolean_cutaway(filt, cutter, inner_cap_material=m_cap, bevel_cut_m=0.0)
    ring, collar = _build_retainer_and_nylon_bundle(col, mats, c_root, cutter, total_frames)
    squib, sparks, pellets = _build_squib_and_pellets(col, mats, c_root, z_fl_bot, total_frames)
    gas_jets: list[Any] = []; f_n2, b3e = C.EV["nitrogen_surge"], C.BEATS["B3"][1]
    for i in range(16):
        th = math.radians(-32.0 + i * (244.0 / 15.0)); ct, st = math.cos(th), math.sin(th)
        pts = [(0.036 * ct, 0.036 * st, 0.002), (0.062 * ct, 0.062 * st, 0.011), (0.078 * ct, 0.078 * st, 0.025), (0.058 * ct, 0.058 * st, 0.048), (0.034 * ct, 0.034 * st, 0.072)]
        jet = _curve_obj(f"N2_GasJet_{i:02d}", pts, col, m_gas, 0.0040, c_root, [0.55, 0.90, 1.15, 1.25, 0.55], False)
        f0 = f_n2 + (i % 4) * 4
        _key_pairs(jet.data, "bevel_factor_end", ((f0, 0.0), (f0 + 40, 1.0)))
        _key_pairs(jet.data, "bevel_depth", ((f_n2, 0.0036), (f_n2 + 65, 0.0052), (f_n2 + 140, 0.0044), (b3e - 15, 0.0054)))
        anim.keyframe_visibility(jet, [(f0, b3e)], total_frames=total_frames); gas_jets.append(jet)
    return {"canister_root": c_root, "housing": housing, "flange": flange, "retainer_ring": ring, "squib": squib, "pellets": pellets, "gas_jets": gas_jets, "collar": collar, "sparks": sparks}

def _build_odometer_unit(tag: str, col: Any, mats: dict[str, Any], parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], size_wh: tuple[float, float], foot_h: float, font_data: Any) -> dict[str, Any]:
    m_metal, m_scr, m_glow = _mat(mats, "Odometer_Metal"), _mat(mats, "Odometer_Screen"), _mat(mats, "Odometer_Glow")
    w, h = size_wh; root = bpy.data.objects.new(f"Odometer_Root_{tag}", None)
    root.parent, root.location, root.rotation_euler = parent, loc, tuple(math.radians(a) for a in rot_deg); col.objects.link(root)
    bezel = _box(f"Odometer_Bezel_{tag}", (w, 0.011, h), col, m_metal, root, bev=0.0014)
    _box(f"Odometer_Screen_{tag}", (w * 0.88, 0.002, h * 0.72), col, m_scr, root, (0.0, -0.0052, 0.0))
    if foot_h > 0.0: _box(f"Odometer_Foot_{tag}", (w * 0.42, 0.010, foot_h), col, m_metal, root, (0.0, 0.002, -(h + foot_h) * 0.5))
    fd = bpy.data.curves.new(f"Odometer_Text_{tag}_Curve", "FONT")
    fd.body, fd.align_x, fd.align_y, fd.size, fd.extrude = f"{C.sim_ms_at(1):04.1f} ms", "CENTER", "CENTER", h * 0.55, 0.0004
    if font_data is not None: fd.font = font_data
    fd.materials.append(m_glow); t_obj = bpy.data.objects.new(f"Odometer_Text_{tag}", fd)
    t_obj.parent, t_obj.visible_shadow, t_obj.location, t_obj.rotation_euler = root, False, (0.0, -0.0066, 0.0), (math.radians(90.0), 0.0, 0.0)
    col.objects.link(t_obj)
    # Diegetic "GOYAL S MO" micro-header engraved cleanly atop the odometer bezel
    bd = bpy.data.curves.new(f"Odometer_Brand_{tag}_Curve", "FONT")
    bd.body, bd.align_x, bd.align_y, bd.size, bd.extrude = "GOYAL S MO", "CENTER", "CENTER", h * 0.20, 0.0002
    if font_data is not None: bd.font = font_data
    bd.materials.append(m_glow); b_obj = bpy.data.objects.new(f"Odometer_Brand_{tag}", bd)
    b_obj.parent, b_obj.visible_shadow, b_obj.location, b_obj.rotation_euler = root, False, (0.0, -0.0062, h * 0.56), (math.radians(90.0), 0.0, 0.0)
    col.objects.link(b_obj); return {"root": root, "bezel": bezel, "text": t_obj, "brand": b_obj}

def _register_odometer_handler() -> None:
    handlers = bpy.app.handlers.frame_change_post
    handlers[:] = [h for h in handlers if getattr(h, "__name__", "") != _ODOM_HANDLER_NAME]
    @bpy.app.handlers.persistent
    def car_airbag_odometer_update(scene: Any, _depsgraph: Any = None) -> None:
        label = f"{C.sim_ms_at(scene.frame_current):04.1f} ms"
        for nm in _ODOM_TEXT_NAMES:
            if (ob := bpy.data.objects.get(nm)) is not None and ob.type == "FONT" and ob.data.body != label: ob.data.body = label
    handlers.append(car_airbag_odometer_update)

def build_hero_inflator(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Build in-car MEMS pulse, IN-HUB steering-wheel cutaway inflator & dashboard odometer (Single Scene!)."""
    root_car = roots.get("car", roots.get("stage1"))
    s1, s2 = _build_stage1_mems(col, mats, root_car, total_frames), _build_stage2_canister(col, mats, root_car, total_frames)
    font_data = None
    for p in (Path(__file__).resolve().parent.parent / "subtitles/fonts/DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try: font_data = bpy.data.fonts.load(str(p), check_existing=True); break
            except Exception: pass
    od1 = _build_odometer_unit("Stage1", col, mats, root_car, (-0.38, -0.26, 1.24), (2.0, 0.0, -56.0), (0.078, 0.026), 0.038, font_data)
    _register_odometer_handler()
    return {**s1, **s2, "odometers": {"stage1": od1}}
