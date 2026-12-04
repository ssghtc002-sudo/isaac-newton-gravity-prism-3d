"""
tmw_env.py — Mode B Clinical Medical & V2 Organic Backlit Dermal ECM Environment + Lighting
for `tattoo-macrophage-war` (`<= 330` lines, Blender 5.3.0 Cycles AgX).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh, bpy
from mathutils import Euler, Vector

import tmw_contract as C, cc0_assets as cc0, studio_animation as sa  # C adds studio `src/` to `sys.path`

STAGE1_WINDOWS: tuple[tuple[int, int], ...] = ((1, 600), C.SUBSHOTS["6B"])
STAGE2_WINDOWS: tuple[tuple[int, int], ...] = ((C.BEATS["B3"][0], C.SUBSHOTS["6A"][1]),)
_CAM_BG_LINEAR: tuple[float, float, float] = (0.22, 0.48, 0.62)


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects: col.objects.link(obj)
    return obj

def _mesh_obj(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list: mesh.materials.append(m)  # Blender 5.3: append slots BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); obj = bpy.data.objects.new(name, mesh); obj.location = Vector(loc)
    return _link_obj(obj, col)

def _new_nt(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _shadow_bypass(nt: bpy.types.NodeTree, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(shader_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

def _math_n(nt: bpy.types.NodeTree, op: str, a: Any, b: Any = None, cl: bool = True) -> Any:
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, cl
    (nt.links.new(a, n.inputs[0]) if hasattr(a, "node") else setattr(n.inputs[0], "default_value", float(a)))
    if b is not None: (nt.links.new(b, n.inputs[1]) if hasattr(b, "node") else setattr(n.inputs[1], "default_value", float(b)))
    return n.outputs["Value"]

def _map_r(nt: bpy.types.NodeTree, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = f0, f1, t0, t1
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]

def _mix_col(nt: bpy.types.NodeTree, fac: Any, ca: tuple[float, ...], cb: tuple[float, ...]) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "RGBA", True
    nt.links.new(fac, m.inputs[0]); m.inputs[6].default_value, m.inputs[7].default_value = ca, cb; return m.outputs[2]

def _make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.45, trans: float = 0.0, ior: float = 1.42, sss: float = 0.0, coat: float = 0.0, alpha: float = 1.0, emit: tuple[float, float, float, float] | None = None, emit_str: float = 0.0) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    props: dict[str, Any] = {"Base Color": rgba, "Metallic": metallic, "Roughness": rough, "IOR": ior, "Alpha": alpha}
    if trans > 0.0: props["Transmission Weight"] = trans
    if sss > 0.0: props.update({"Subsurface Weight": sss, "Subsurface Radius": (1.0, 0.36, 0.22)})
    if coat > 0.0: props.update({"Coat Weight": coat, "Coat Roughness": 0.12})
    if emit is not None and emit_str > 0.0: props.update({"Emission Color": emit, "Emission Strength": emit_str})
    for k, v in props.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if trans > 0.40 or alpha < 0.98 or emit_str > 0.45: _shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def _make_skin_roof_mat(s2_root: Any = None) -> bpy.types.Material:
    """Translucent warm-peach skin roof (`alpha 0.42` center -> `0.78` underside papillae & Fresnel)."""
    mat, nt, out = _new_nt("Mat_TMW_TranslucentSkinRoof")
    bsdf, tc, ns, geo, sep, lw, bmp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeBump", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    if s2_root is not None: tc.object = s2_root
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = 34.0, 5.0, 0.46
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    fres, under, slope = _math_n(nt, "POWER", lw.outputs["Facing"], 1.45), _map_r(nt, sep.outputs["Z"], -1.0, 0.25, 1.0, 0.0), _map_r(nt, _math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.62, 1.0, 1.0, 0.0)
    edge = _math_n(nt, "ADD", _math_n(nt, "ADD", _math_n(nt, "MULTIPLY", fres, 0.62), _math_n(nt, "MULTIPLY", under, 0.24)), _math_n(nt, "ADD", _math_n(nt, "MULTIPLY", slope, 0.34), _math_n(nt, "MULTIPLY", ns.outputs["Fac"], 0.12)))
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.0005
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(_mix_col(nt, edge, (0.76, 0.43, 0.30, 1.0), (0.95, 0.56, 0.32, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_mix_col(nt, fres, (0.96, 0.46, 0.26, 1.0), (1.00, 0.64, 0.30, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(_map_r(nt, edge, 0.0, 1.0, 0.18, 0.96), bsdf.inputs["Emission Strength"])
    for k, v in (("Roughness", 0.34), ("IOR", 1.39), ("Subsurface Weight", 0.45), ("Subsurface Scale", 0.012), ("Subsurface Radius", (1.0, 0.36, 0.18)), ("Coat Weight", 0.28), ("Coat Roughness", 0.14)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(_map_r(nt, edge, 0.0, 1.0, 0.42, 0.78), mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out); return mat

def _make_caustic_mat() -> bpy.types.Material:
    """Fallback soft radial ruby optical entry caustic (`Caustic_Strength`, shadow bypass)."""
    mat, nt, out = _new_nt("Mat_TMW_LaserEntryCaustic")
    em, tr, mx, tc, vm, vn = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeValue"))
    vm.operation, vn.name, vn.label, vn.outputs[0].default_value = "LENGTH", "Caustic_Strength", "Caustic_Strength", 1.0
    nt.links.new(tc.outputs["Object"], vm.inputs[0]); rad_w = _math_n(nt, "POWER", _map_r(nt, vm.outputs["Value"], 0.0, 0.022, 1.0, 0.0), 1.8)
    nt.links.new(_mix_col(nt, rad_w, (1.0, 0.02, 0.01, 1.0), (1.0, 0.34, 0.10, 1.0)), em.inputs["Color"])
    nt.links.new(_math_n(nt, "MULTIPLY", rad_w, vn.outputs[0], cl=False), em.inputs["Strength"]); nt.links.new(_math_n(nt, "MULTIPLY", rad_w, vn.outputs[0], cl=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _shadow_bypass(nt, mx.outputs["Shader"], out); return mat

def _append_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]; vset = set(verts)
    for v in verts: v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges: vset.update(bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True).get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts): f.material_index, f.smooth = mat_idx, (bev > 0.0)

def _add_grid_faces(bm: bmesh.types.BMesh, grid: list[list[bmesh.types.BMVert]], flip: bool = False, mat_idx: int = 0) -> None:
    for ix in range(len(grid) - 1):
        for iy in range(len(grid[0]) - 1):
            q = (grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1])
            f = bm.faces.new(tuple(reversed(q)) if flip else q); f.material_index, f.smooth = mat_idx, True

def _ortho_frame(tang: Vector) -> tuple[Vector, Vector]:
    t = tang.normalized() if tang.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    b1 = t.cross(Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))).normalized()
    return b1, t.cross(b1).normalized()

def _bridge_rings(bm: bmesh.types.BMesh, rings: list[list[bmesh.types.BMVert]], loop: bool = False, mat_idx: int = 0) -> None:
    n_r, segs = len(rings), len(rings[0])
    for i in range(n_r if loop else n_r - 1):
        ra, rb = rings[i], rings[(i + 1) % n_r]
        for k in range(segs):
            nk = (k + 1) % segs; f = bm.faces.new((ra[k], ra[nk], rb[nk], rb[k])); f.material_index, f.smooth = mat_idx, True

def _append_tube(bm: bmesh.types.BMesh, pts: list[Vector], radii: list[float], radial_segs: int = 12, cap_ends: bool = False, mat_idx: int = 0) -> None:
    rings, n_pts = [], len(pts)
    for i, (p, rad) in enumerate(zip(pts, radii)):
        u_ax, v_ax = _ortho_frame(pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)])
        rings.append([bm.verts.new(p + (u_ax * math.cos(math.tau * k / radial_segs) + v_ax * math.sin(math.tau * k / radial_segs)) * rad) for k in range(radial_segs)])
    _bridge_rings(bm, rings, loop=False, mat_idx=mat_idx)
    if cap_ends and rings:
        for ring in (list(reversed(rings[0])), rings[-1]):
            f = bm.faces.new(ring); f.material_index, f.smooth = mat_idx, True

def _append_valve_ring(bm: bmesh.types.BMesh, center: Vector, tang: Vector, r_in: float, r_out: float, depth: float, segs: int = 28, mat_idx: int = 0) -> None:
    t_ax = tang.normalized(); u_ax, v_ax = _ortho_frame(t_ax)
    prof = ((r_out, -0.45 * depth), (r_in, 0.55 * depth), (r_in + 0.0014, 0.62 * depth), (r_out + 0.0008, -0.35 * depth))
    _bridge_rings(bm, [[bm.verts.new(center + t_ax * oz + (u_ax * math.cos(math.tau * k / segs) + v_ax * math.sin(math.tau * k / segs)) * rad) for k in range(segs)] for rad, oz in prof], loop=True, mat_idx=mat_idx)

def _lymph_point(t: float) -> Vector:
    p0, p1 = Vector(C.LYMPH_VESSEL_START), Vector(C.LYMPH_VESSEL_END)
    base, w = p0.lerp(p1, float(t) / 0.74), math.sin(math.pi * sa.clamp(t, 0.0, 1.0))
    return Vector((base.x, base.y + 0.004 * math.sin(1.4 * math.pi * t), base.z - 0.003 * w * math.sin(2.0 * math.pi * t)))


def _build_world_hdri() -> bpy.types.World:
    hdri_id = C.ASSET_IDS.get("hdri_clinical", "hospital_room_2")
    try:
        return cc0.apply_hdri_world(asset_id=hdri_id, res="2k", strength=0.42, rot_z_deg=25.0, camera_bg_linear=(0.012, 0.110, 0.150), camera_bg_strength=0.85)  # V3: between #2a8aa0 / #164f5c
    except Exception as exc:  # noqa: BLE001
        print(f"[tmw_env] HDRI {hdri_id!r} offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("TMW_ClinicalFallbackWorld")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.012, 0.110, 0.150, 1.0), 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"]); return world


def _build_stage1(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    cyc_mat = mats.get("studio_backdrop") or _make_mat("Mat_TMW_StudioBackdrop", (0.016, 0.166, 0.229, 1.0), rough=0.88)
    ped_mat = mats.get("clinical_pedestal") or _make_mat("Mat_TMW_ClinicalPedestal", (0.28, 0.34, 0.40, 1.0), metallic=0.32, rough=0.38, coat=0.10)
    bm_c, bm_p, nx, nz = bmesh.new(), bmesh.new(), 24, 20
    def _cyc_pt(u: float, s: float) -> tuple[float, float, float]:
        if s <= 0.45:
            a = (s / 0.45) * 0.5 * math.pi
            return (1.65 * u, max(0.50, 0.55 + 0.40 * math.sin(a) - 0.05 * u * u), -0.098 + 0.40 * (1.0 - math.cos(a)))
        return (1.65 * u, max(0.50, 0.95 - 0.05 * u * u), 0.302 + 1.15 * ((s - 0.45) / 0.55))
    _add_grid_faces(bm_c, [[bm_c.verts.new(_cyc_pt(-1.0 + 2.0 * ix / (nx - 1), iz / (nz - 1))) for iz in range(nz)] for ix in range(nx)])
    _append_box(bm_p, (0.0, 0.19, -0.088), (1.32, 0.78, 0.015), bev=0.0024, segs=3)
    _append_box(bm_p, (0.0, 0.20, -0.104), (1.44, 0.84, 0.018), bev=0.0020, segs=2)
    return {"cyclorama": _mesh_obj("Stage1_ClinicalCyclorama", bm_c, [cyc_mat], col), "pedestal": _mesh_obj("Stage1_ExamPedestal", bm_p, [ped_mat], col)}


def _build_stage2_lymph_system(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    wall_mat = mats.get("lymph_vessel_wall") or _make_mat("Mat_TMW_LymphWall", (0.45, 0.80, 0.82, 1.0), rough=0.06, trans=0.88, ior=1.36, coat=0.72)
    drop_mat = mats.get("lymph_fluid_particle") or _make_mat("Mat_TMW_LymphParticle", (1.00, 0.82, 0.32, 1.0), rough=0.18, trans=0.35, emit=(1.00, 0.80, 0.28, 1.0), emit_str=2.2)
    ts, bm_v, bm_vr = [i / 29.0 for i in range(30)], bmesh.new(), bmesh.new()
    _append_tube(bm_v, [_lymph_point(t) for t in ts], [sa.lerp(0.038, 0.028, sa.smoothstep(0.0, 0.24, t)) + 0.0022 * math.sin(8.0 * math.pi * t) for t in ts], radial_segs=32)
    vessel = _mesh_obj("Stage2_LymphVesselWall", bm_v, [wall_mat], col); vessel.visible_shadow = False
    for tv in (0.18, 0.40, 0.62, 0.84):
        _append_valve_ring(bm_vr, _lymph_point(tv), _lymph_point(min(1.0, tv + 0.02)) - _lymph_point(max(0.0, tv - 0.02)), r_in=0.0195, r_out=0.0282, depth=0.0085, segs=28)
    valves = _mesh_obj("Stage2_LymphValveRings", bm_vr, [wall_mat], col); valves.visible_shadow = False
    droplets, f_start, f_end, f_sweep = [], C.BEATS["B3"][0], C.SUBSHOTS["6A"][1], C.EV["lymph_sweep_start"]
    s_frames = sorted(set([*range(f_start, f_sweep, 12), *range(f_sweep, f_end + 1, 6), f_end]))
    for idx in range(18):
        bm_d = bmesh.new(); bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=0.0034 + 0.0022 * ((idx * 7) % 11) / 10.0)
        for f in bm_d.faces: f.material_index, f.smooth = 0, True
        drop = _mesh_obj(f"Stage2_LymphDroplet_{idx:02d}", bm_d, [drop_mat], col); drop.visible_shadow = False
        phase, rad_off, ang0, prev_u, prev_f, wraps = idx / 18.0, 0.004 + 0.009 * ((idx * 5) % 7) / 6.0, idx * 2.39996, -1.0, f_start, []
        for f in s_frames:
            u = (phase + 0.62 * max(0.0, f - f_start) / float(f_sweep - f_start) + 0.95 * max(0.0, f - f_sweep) / float(f_end - f_sweep)) % 1.0
            if prev_u >= 0.0 and u < prev_u: wraps.append(prev_f)
            u_ax, v_ax = _ortho_frame(_lymph_point(min(1.0, u + 0.02)) - _lymph_point(max(0.0, u - 0.02)))
            ang, env = ang0 + 2.2 * math.pi * u, sa.smoothstep(0.0, 0.08, u) * (1.0 - sa.smoothstep(0.90, 1.0, u))
            drop.location = _lymph_point(u) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad_off
            drop.scale = Vector((1.22 * env, 0.92 * env, 0.92 * env))
            drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f); prev_u, prev_f = u, f
        if wraps: sa.set_fcurve_interp(drop, "CONSTANT", frames=wraps, data_paths=("location",))
        sa.keyframe_visibility(drop, STAGE2_WINDOWS, C.TOTAL_FRAMES); droplets.append(drop)
    return {"vessel": vessel, "valves": valves, "droplets": droplets}


def _build_stage2_ecm_and_particles(col: bpy.types.Collection, mats: dict[str, Any]) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """24 varied organic interwoven collagen/elastin fibers (Y=+0.13..+0.44) + 24 drifting micro-particles."""
    sx = C.STAGE2_ORIGIN[0]
    col_mat = mats.get("collagen_fiber") or _make_mat("Mat_TMW_CollagenFiber", (0.86, 0.72, 0.58, 1.0), rough=0.34, sss=0.40, coat=0.32)
    deep_mat = mats.get("collagen_fiber_deep") or _make_mat("Mat_TMW_CollagenDeepRose", (0.74, 0.44, 0.36, 1.0), rough=0.42, trans=0.32, sss=0.42, coat=0.14, alpha=0.68, emit=(0.64, 0.28, 0.22, 1.0), emit_str=0.12)
    part_mat = mats.get("interstitial_particle") or _make_mat("Mat_TMW_InterstitialParticle", (1.0, 0.80, 0.66, 1.0), rough=0.22, trans=0.45, alpha=0.62, emit=(1.0, 0.74, 0.58, 1.0), emit_str=0.85)
    bm_fib = bmesh.new()

    def _strand(p0: tuple[float, float, float], p1: tuple[float, float, float], yb: float, zb: float, wav: float, rb: float, mi: int, sd: float) -> None:
        pts = [Vector((sa.lerp(p0[0], p1[0], u) + wav * 0.65 * math.sin(2.4 * math.pi * u + sd), sa.clamp(sa.lerp(p0[1], p1[1], u) + yb * math.sin(math.pi * u) + wav * 0.55 * math.cos(3.0 * math.pi * u + sd), 0.13, 0.44), sa.lerp(p0[2], p1[2], u) + zb * math.sin(math.pi * u) + wav * math.sin(3.2 * math.pi * u + sd * 1.3))) for u in (k / 20.0 for k in range(21))]
        rads = [sa.clamp(rb * (0.76 + 0.28 * math.sin(math.pi * u) + 0.08 * math.sin(5.0 * math.pi * u + sd)), 0.0014, 0.0044) for u in (k / 20.0 for k in range(21))]
        _append_tube(bm_fib, pts, rads, radial_segs=9, cap_ends=True, mat_idx=mi)

    # 6 upper + 6 lower framing diagonals + 6 outer side bundles + 6 deep translucent rose-cream strands = 24
    r_up, r_lo, r_dp = (0.0036, 0.0019, 0.0042, 0.0026, 0.0015, 0.0031), (0.0040, 0.0017, 0.0034, 0.0024, 0.0016, 0.0029), (0.0028, 0.0015, 0.0034, 0.0018, 0.0024, 0.0016)
    for i in range(6):
        sgn, y0 = (1.0 if i % 2 == 0 else -1.0), 0.145 + 0.042 * i
        _strand((sx - 0.42, y0, 0.205 + 0.016 * i + 0.020 * sgn), (sx + 0.42, sa.clamp(y0 + 0.035 * sgn, 0.135, 0.42), 0.225 + 0.016 * i - 0.022 * sgn), 0.024 * sgn, 0.026 + 0.005 * (i % 3), 0.009, r_up[i], 0 if i < 3 else 1, 0.9 * i)
        _strand((sx - 0.40, 0.140 + 0.044 * i, -0.068 + 0.015 * i - 0.018 * sgn), (sx + 0.40, sa.clamp(0.140 + 0.044 * i - 0.032 * sgn, 0.135, 0.42), -0.056 + 0.015 * i + 0.018 * sgn), -0.022 * sgn, -(0.022 + 0.004 * (i % 3)), 0.008, r_lo[i], 0 if i < 3 else 1, 1.7 * i + 0.4)
        _strand((sx - 0.45, 0.30 + 0.022 * i, 0.01 + 0.045 * i if sgn > 0 else 0.26 - 0.042 * i), (sx + 0.45, 0.42 - 0.018 * i, 0.25 - 0.040 * i if sgn > 0 else -0.02 + 0.044 * i), 0.025 * sgn, 0.030 * sgn, 0.012, r_dp[i], 1, 2.3 * i + 1.1)
    for side in (-1.0, 1.0):
        for j, rb in enumerate((0.0042, 0.0018, 0.0030)):
            xb, dx, yb = sx + side * (0.26 + 0.055 * j), side * (0.065 if j % 2 == 0 else -0.045), 0.145 + 0.058 * j
            _strand((xb - dx, yb, -0.075 + 0.02 * j), (xb + dx, sa.clamp(yb + 0.045, 0.135, 0.38), 0.285 - 0.018 * j), 0.018 * side, 0.014 * (1 - j), 0.009, rb, 0 if j < 2 else 1, 3.1 * j + side)
    collagen = _mesh_obj("Stage2_CollagenArches", bm_fib, [col_mat, deep_mat], col); collagen.visible_shadow = False

    # 24 gently drifting interstitial micro-particles in mid-background (Y = +0.10..+0.32)
    particles, f0, f1 = [], C.BEATS["B3"][0], C.SUBSHOTS["6A"][1]
    p_frames = sorted(set([*range(f0, f1 + 1, 30), f1]))
    for idx in range(24):
        bm_p = bmesh.new(); bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=0.0012 + 0.0014 * ((idx * 7) % 13) / 12.0)
        for f in bm_p.faces: f.material_index, f.smooth = 0, True
        p = _mesh_obj(f"Stage2_InterstitialParticle_{idx:02d}", bm_p, [part_mat], col); p.visible_shadow = False
        x0, y0, z0, ph = sx + sa.lerp(-0.34, 0.34, ((idx * 11 + 3) % 24) / 23.0), sa.lerp(0.11, 0.30, ((idx * 7 + 5) % 24) / 23.0), sa.lerp(-0.02, 0.22, ((idx * 5 + 2) % 24) / 23.0), idx * 2.39996
        for f in p_frames:
            dt = float(f - f0)
            p.location = Vector((x0 + 0.009 * math.sin(0.012 * dt + ph), sa.clamp(y0 + 0.006 * math.cos(0.010 * dt + ph * 1.3), 0.10, 0.32), z0 + 0.011 * math.sin(0.011 * dt + ph * 1.7)))
            p.keyframe_insert("location", frame=f)
        sa.keyframe_visibility(p, STAGE2_WINDOWS, C.TOTAL_FRAMES); particles.append(p)
    return collagen, particles


def _build_stage2(col: bpy.types.Collection, mats: dict[str, Any], s2_root: Any = None) -> dict[str, Any]:
    sx = C.STAGE2_ORIGIN[0]
    cav_mat = mats.get("dermal_cavern_bg") or _make_mat("Mat_TMW_DermalCavernBG", (0.48, 0.16, 0.16, 1.0), rough=0.62, sss=0.30, emit=(0.56, 0.20, 0.18, 1.0), emit_str=0.08)
    roof_mat, caustic_mat = mats.get("translucent_skin_roof") or _make_skin_roof_mat(s2_root), mats.get("laser_caustic_spot") or _make_caustic_mat()

    # Open-front backlit dermal alcove backdrop at Y = +0.42..+0.84 spanning Z in [-1.05, +1.35] (zero bottom seam!)
    bm_bg, nx, nz = bmesh.new(), 26, 22
    _add_grid_faces(bm_bg, [[bm_bg.verts.new((sx + 1.35 * u, max(0.42, 0.84 - 0.34 * u * u - 0.08 * v * v + 0.012 * math.sin(3.5 * u + 2.4 * v) * math.cos(2.2 * v)), 0.15 + 1.20 * v)) for v in (-1.0 + 2.0 * iz / (nz - 1) for iz in range(nz))] for u in (-1.0 + 2.0 * ix / (nx - 1) for ix in range(nx))])
    backdrop = _mesh_obj("Stage2_DermalCavernBackdrop", bm_bg, [cav_mat], col)
    collagen, particles = _build_stage2_ecm_and_particles(col, mats)

    # Translucent Epidermal Roof at Z = SKIN_ROOF_Z (0.245), X=39.65..40.35, Y=-0.10..+0.18, bottom >= 0.236
    bm_rf, rx, ry = bmesh.new(), 32, 16
    top_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.10 + 0.28 * v, C.SKIN_ROOF_Z + 0.0004 * math.sin(6.0 * math.pi * u) * math.cos(3.0 * math.pi * v))) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    bot_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.10 + 0.28 * v, max(0.236, C.SKIN_ROOF_Z - 0.0064 + 0.0028 * math.sin(6.0 * math.pi * u + 0.7 * math.cos(3.0 * math.pi * v)) * math.cos(3.0 * math.pi * v) + 0.0010 * math.sin(10.0 * math.pi * u - 4.0 * math.pi * v)))) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    _add_grid_faces(bm_rf, top_g, flip=False); _add_grid_faces(bm_rf, bot_g, flip=True)
    for b_line, t_line, rev in (([bot_g[i][0] for i in range(rx)], [top_g[i][0] for i in range(rx)], False), ([bot_g[i][ry - 1] for i in range(rx)], [top_g[i][ry - 1] for i in range(rx)], True), ([bot_g[0][j] for j in range(ry)], [top_g[0][j] for j in range(ry)], True), ([bot_g[rx - 1][j] for j in range(ry)], [top_g[rx - 1][j] for j in range(ry)], False)):
        for k in range(len(b_line) - 1):
            vs = (b_line[k], b_line[k + 1], t_line[k + 1], t_line[k]); f = bm_rf.faces.new(tuple(reversed(vs)) if rev else vs); f.material_index, f.smooth = 0, True
    roof = _mesh_obj("Stage2_EpidermalRoof", bm_rf, [roof_mat], col); roof.visible_shadow = False

    # Flat circular Ruby Optical Entry Caustic Disc (r=0.022 m, Z=SKIN_ROOF_Z+0.001, visible 1220..1368)
    bm_ca = bmesh.new(); bmesh.ops.create_circle(bm_ca, cap_ends=True, cap_tris=True, segments=32, radius=0.022)
    for f in bm_ca.faces: f.material_index, f.smooth = 0, True
    caustic = _mesh_obj("Stage2_LaserEntryCaustic", bm_ca, [caustic_mat], col, loc=(C.HERO_INK_POS[0], C.HERO_INK_POS[1], C.SKIN_ROOF_Z + 0.001)); caustic.visible_shadow = False
    c_val = caustic_mat.node_tree.nodes.get("Caustic_Strength") if getattr(caustic_mat, "use_nodes", False) and caustic_mat.node_tree else None
    for fi in sorted(set([*range(1220, 1369, 4), 1220, 1337, 1338, 1348, 1354, 1366, 1368])):
        p_int = sa.clamp(C.laser_pulse_intensity_at(fi), 0.0, 1.0); sc = sa.lerp(0.35, 1.15, p_int)
        caustic.scale = Vector((sc, sc, 1.0)); caustic.keyframe_insert("scale", frame=fi)
        if c_val is not None: c_val.outputs[0].default_value = 12.0 * p_int; c_val.outputs[0].keyframe_insert("default_value", frame=fi)
    sa.set_fcurve_interp(caustic, "LINEAR", data_paths=("scale",))
    if c_val is not None: sa.set_fcurve_interp(caustic_mat.node_tree, "LINEAR")
    sa.keyframe_visibility(caustic, ((1220, 1368),), C.TOTAL_FRAMES)
    return {"backdrop": backdrop, "collagen": collagen, "interstitial_particles": particles, "epidermal_roof": roof, "laser_entry_caustic": caustic, **_build_stage2_lymph_system(col, mats)}


def create_area_light(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 84.0, no_trans: bool = False, no_glossy: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA"); ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "SQUARE", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc); obj.location, obj.visible_camera = Vector(loc), False
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    obj.visible_transmission, obj.visible_glossy = (not no_trans), (not no_glossy)
    return _link_obj(obj, col)

def keyframe_light_windows(light_obj: bpy.types.Object, on_energy: float, windows: tuple[tuple[int, int], ...]) -> None:
    ld, frames = light_obj.data, {1, C.TOTAL_FRAMES}
    for f0, f1 in windows: frames.update(f for f in (f0 - 1, f0, f1, f1 + 1) if 1 <= f <= C.TOTAL_FRAMES)
    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in windows)
        ld.energy, light_obj.hide_render, light_obj.hide_viewport = float(on_energy if is_on else 0.0), not is_on, not is_on
        ld.keyframe_insert("energy", frame=f); light_obj.keyframe_insert("hide_render", frame=f); light_obj.keyframe_insert("hide_viewport", frame=f)
    sa.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    sa.set_fcurve_interp(light_obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))

def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    sx = C.STAGE2_ORIGIN[0]
    area_specs = (
        ("s1_key", "S1_SurgicalKey_6000K", (-0.42, -0.45, 0.92), (0.0, -0.02, 0.11), 24.0, (0.98, 0.99, 1.00), 1.40, 82.0, False, False, STAGE1_WINDOWS),
        ("s1_fill", "S1_ClinicalFill_7500K", (0.68, -0.32, 0.42), (0.0, 0.0, 0.10), 11.0, (0.76, 0.90, 1.00), 1.10, 90.0, False, False, STAGE1_WINDOWS),
        ("s1_back", "S1_WarmSSSBack_3400K", (0.0, 0.35, 0.16), (0.0, 0.0, 0.10), 16.0, (1.00, 0.72, 0.48), 0.72, 72.0, True, True, STAGE1_WINDOWS),
        ("s1_cutaway_fill", "S1_CutawayFill_6500K", (-0.18, -0.52, 0.08), (0.0, -0.14, 0.09), 5.0, (0.92, 0.96, 1.00), 0.58, 85.0, False, True, STAGE1_WINDOWS),
        ("s2_key", "S2_ClinicalKey_5800K", (sx - 0.22, -0.42, 0.88), C.HERO_INK_POS, 20.0, (1.00, 0.96, 0.90), 1.25, 84.0, False, False, STAGE2_WINDOWS),
        ("s2_fill", "S2_CyanFill_7800K", (sx + 0.58, -0.34, 0.30), (sx + 0.04, 0.0, 0.11), 12.0, (0.58, 0.92, 1.00), 1.05, 92.0, False, False, STAGE2_WINDOWS),
        ("s2_back", "S2_RoseBackSSS_3200K", (sx + 0.02, 0.38, 0.14), (sx + 0.02, 0.0, 0.11), 24.0, (1.00, 0.52, 0.44), 0.95, 88.0, True, True, STAGE2_WINDOWS),
        ("s2_front", "S2_FrontBioFill_6400K", (sx - 0.04, -0.56, 0.04), (sx + 0.04, 0.02, 0.10), 5.5, (0.94, 0.96, 1.00), 0.65, 90.0, False, True, STAGE2_WINDOWS),
    )
    lights: dict[str, bpy.types.Object] = {}
    for key, name, loc, tgt, watts, color, size, spread, nt, ng, wins in area_specs:
        lights[key] = create_area_light(col, name, loc, tgt, watts, color, size, spread, no_trans=nt, no_glossy=ng)
        keyframe_light_windows(lights[key], watts, wins)
    ld = bpy.data.lights.new("S2_LaserImpactFlash", type="POINT"); ld.energy, ld.color, ld.shadow_soft_size = 0.0, (1.00, 0.14, 0.05), 0.022
    flash = _link_obj(bpy.data.objects.new("S2_LaserImpactFlash", ld), col)
    flash.location, flash.visible_camera = Vector((C.HERO_INK_POS[0], C.HERO_INK_POS[1] - 0.015, C.HERO_INK_POS[2])), False
    for f in sorted(set([1, 1218, *range(1220, 1320, 10), *range(1320, 1371, 2), C.EV["laser_fire"], C.EV["ink_shatter"], 1372, C.TOTAL_FRAMES])):
        ld.energy = float(28.0 * C.laser_pulse_intensity_at(f) * (1.28 if abs(f - C.EV["ink_shatter"]) <= 3 else 1.0))
        ld.keyframe_insert("energy", frame=f)
    sa.set_fcurve_interp(ld, "LINEAR", data_paths=("energy",))
    sa.keyframe_visibility(flash, ((1218, 1372),), C.TOTAL_FRAMES)
    lights["s2_laser_flash"] = flash
    return lights

def build_environment_and_lighting(col: bpy.types.Collection, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode B clinical HDRI world, Stage 1 skin studio, V2 Stage 2 dermal ECM cavern & lights."""
    s2_root = (local_roots or {}).get("stage2_root")
    return {"world": _build_world_hdri(), "stage1": _build_stage1(col, mats), "stage2": _build_stage2(col, mats, s2_root), "lights": _build_lights(col)}
