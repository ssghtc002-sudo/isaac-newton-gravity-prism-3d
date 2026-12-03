"""
tmw_env.py — Mode B Clinical Medical & Backlit Biological Macro Environment + Lighting
for `tattoo-macrophage-war` (`<= 320` lines, Blender 5.3.0 Cycles AgX).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Vector

import tmw_contract as C  # Ensures shared studio `src/` is on `sys.path`
import cc0_assets as cc0
import studio_animation as sa

STAGE1_WINDOWS: tuple[tuple[int, int], ...] = ((1, 600), C.SUBSHOTS["6B"])
STAGE2_WINDOWS: tuple[tuple[int, int], ...] = ((C.BEATS["B3"][0], C.SUBSHOTS["6A"][1]),)
_CAM_BG_LINEAR: tuple[float, float, float] = (0.22, 0.48, 0.62)


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _mesh_obj(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append material slots BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    return _link_obj(obj, col)


def _make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, rough: float = 0.45, trans: float = 0.0, ior: float = 1.42, sss: float = 0.0, coat: float = 0.0, alpha: float = 1.0, emit: tuple[float, float, float, float] | None = None, emit_str: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    props: dict[str, Any] = {"Base Color": rgba, "Metallic": metallic, "Roughness": rough, "IOR": ior, "Alpha": alpha}
    if trans > 0.0: props["Transmission Weight"] = trans
    if sss > 0.0: props.update({"Subsurface Weight": sss, "Subsurface Radius": (1.0, 0.36, 0.22)})
    if coat > 0.0: props.update({"Coat Weight": coat, "Coat Roughness": 0.12})
    if emit is not None and emit_str > 0.0: props.update({"Emission Color": emit, "Emission Strength": emit_str})
    for k, v in props.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if trans > 0.40 or alpha < 0.98 or emit_str > 0.45:
        lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _append_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            vset.update(bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True).get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_grid_faces(bm: bmesh.types.BMesh, grid: list[list[bmesh.types.BMVert]], flip: bool = False, mat_idx: int = 0) -> None:
    for ix in range(len(grid) - 1):
        for iy in range(len(grid[0]) - 1):
            q = (grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1])
            f = bm.faces.new(tuple(reversed(q)) if flip else q)
            f.material_index, f.smooth = mat_idx, True


def _ortho_frame(tang: Vector) -> tuple[Vector, Vector]:
    t = tang.normalized() if tang.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    b1 = t.cross(Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))).normalized()
    return b1, t.cross(b1).normalized()


def _bridge_rings(bm: bmesh.types.BMesh, rings: list[list[bmesh.types.BMVert]], loop: bool = False, mat_idx: int = 0) -> None:
    n_r, segs = len(rings), len(rings[0])
    for i in range(n_r if loop else n_r - 1):
        ra, rb = rings[i], rings[(i + 1) % n_r]
        for k in range(segs):
            nk = (k + 1) % segs
            f = bm.faces.new((ra[k], ra[nk], rb[nk], rb[k]))
            f.material_index, f.smooth = mat_idx, True


def _append_tube(bm: bmesh.types.BMesh, pts: list[Vector], radii: list[float], radial_segs: int = 12, cap_ends: bool = False, mat_idx: int = 0) -> None:
    rings, n_pts = [], len(pts)
    for i, (p, rad) in enumerate(zip(pts, radii)):
        u_ax, v_ax = _ortho_frame(pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)])
        rings.append([bm.verts.new(p + (u_ax * math.cos(2.0 * math.pi * k / radial_segs) + v_ax * math.sin(2.0 * math.pi * k / radial_segs)) * rad) for k in range(radial_segs)])
    _bridge_rings(bm, rings, loop=False, mat_idx=mat_idx)
    if cap_ends and rings:
        for ring in (list(reversed(rings[0])), rings[-1]):
            f = bm.faces.new(ring)
            f.material_index, f.smooth = mat_idx, True


def _append_valve_ring(bm: bmesh.types.BMesh, center: Vector, tang: Vector, r_in: float, r_out: float, depth: float, segs: int = 28, mat_idx: int = 0) -> None:
    t_ax = tang.normalized()
    u_ax, v_ax = _ortho_frame(t_ax)
    prof = ((r_out, -0.45 * depth), (r_in, 0.55 * depth), (r_in + 0.0014, 0.62 * depth), (r_out + 0.0008, -0.35 * depth))
    rings = [[bm.verts.new(center + t_ax * oz + (u_ax * math.cos(2.0 * math.pi * k / segs) + v_ax * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)] for rad, oz in prof]
    _bridge_rings(bm, rings, loop=True, mat_idx=mat_idx)


def _lymph_point(t: float) -> Vector:
    """Smooth curved lymphatic centerline passing through LYMPH_VESSEL_START (t=0) -> LYMPH_VESSEL_END (t=0.74)."""
    p0, p1 = Vector(C.LYMPH_VESSEL_START), Vector(C.LYMPH_VESSEL_END)
    base = p0.lerp(p1, float(t) / 0.74)
    w = math.sin(math.pi * sa.clamp(t, 0.0, 1.0))
    return Vector((base.x, base.y + 0.004 * math.sin(1.4 * math.pi * t), base.z - 0.003 * w * math.sin(2.0 * math.pi * t)))


def _build_world_hdri() -> bpy.types.World:
    hdri_id = C.ASSET_IDS.get("hdri_clinical", "hospital_room_2")
    try:
        return cc0.apply_hdri_world(asset_id=hdri_id, res="2k", strength=0.42, rot_z_deg=25.0, camera_bg_linear=(0.04, 0.16, 0.24), camera_bg_strength=0.85)
    except Exception as exc:  # noqa: BLE001
        print(f"[tmw_env] HDRI {hdri_id!r} offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("TMW_ClinicalFallbackWorld")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.04, 0.16, 0.24, 1.0), 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_stage1(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    cyc_mat = mats.get("studio_backdrop") or _make_mat("Mat_TMW_StudioBackdrop", (0.05, 0.22, 0.32, 1.0), rough=0.88)
    ped_mat = mats.get("clinical_pedestal") or _make_mat("Mat_TMW_ClinicalPedestal", (0.28, 0.34, 0.40, 1.0), metallic=0.32, rough=0.38, coat=0.10)

    # Smooth curved clinical powder-teal cyclorama at Y = +0.55..+0.95 (100% clear of camera & skin slab)
    bm_c, nx, nz = bmesh.new(), 24, 20
    def _cyc_pt(u: float, s: float) -> tuple[float, float, float]:
        if s <= 0.45:
            a = (s / 0.45) * 0.5 * math.pi
            return (1.65 * u, max(0.50, 0.55 + 0.40 * math.sin(a) - 0.05 * u * u), -0.098 + 0.40 * (1.0 - math.cos(a)))
        return (1.65 * u, max(0.50, 0.95 - 0.05 * u * u), 0.302 + 1.15 * ((s - 0.45) / 0.55))
    _add_grid_faces(bm_c, [[bm_c.verts.new(_cyc_pt(-1.0 + 2.0 * ix / (nx - 1), iz / (nz - 1))) for iz in range(nz)] for ix in range(nx)])
    cyclorama = _mesh_obj("Stage1_ClinicalCyclorama", bm_c, [cyc_mat], col)

    # Clean matte clinical anodized examination pedestal plate under the skin slab (Z = -0.088, Y >= -0.20)
    bm_p = bmesh.new()
    _append_box(bm_p, (0.0, 0.19, -0.088), (1.32, 0.78, 0.015), bev=0.0024, segs=3)
    _append_box(bm_p, (0.0, 0.20, -0.104), (1.44, 0.84, 0.018), bev=0.0020, segs=2)
    return {"cyclorama": cyclorama, "pedestal": _mesh_obj("Stage1_ExamPedestal", bm_p, [ped_mat], col)}


def _build_stage2_lymph_system(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    wall_mat = mats.get("lymph_vessel_wall") or _make_mat("Mat_TMW_LymphWall", (0.45, 0.80, 0.82, 1.0), rough=0.06, trans=0.88, ior=1.36, coat=0.72)
    drop_mat = mats.get("lymph_fluid_particle") or _make_mat("Mat_TMW_LymphParticle", (1.00, 0.82, 0.32, 1.0), rough=0.18, trans=0.35, emit=(1.00, 0.80, 0.28, 1.0), emit_str=2.2)

    ts = [i / 29.0 for i in range(30)]
    bm_v = bmesh.new()
    _append_tube(bm_v, [_lymph_point(t) for t in ts], [sa.lerp(0.038, 0.028, sa.smoothstep(0.0, 0.24, t)) + 0.0022 * math.sin(8.0 * math.pi * t) for t in ts], radial_segs=32, cap_ends=False)
    vessel = _mesh_obj("Stage2_LymphVesselWall", bm_v, [wall_mat], col)
    vessel.visible_shadow = False

    bm_vr = bmesh.new()
    for tv in (0.18, 0.40, 0.62, 0.84):
        _append_valve_ring(bm_vr, _lymph_point(tv), _lymph_point(min(1.0, tv + 0.02)) - _lymph_point(max(0.0, tv - 0.02)), r_in=0.0195, r_out=0.0282, depth=0.0085, segs=28)
    valves = _mesh_obj("Stage2_LymphValveRings", bm_vr, [wall_mat], col)
    valves.visible_shadow = False

    # 18 animated drifting pale-gold lymph droplets inside the capillary lumen
    droplets, f_start, f_end, f_sweep = [], C.BEATS["B3"][0], C.SUBSHOTS["6A"][1], C.EV["lymph_sweep_start"]
    s_frames = sorted(set([*range(f_start, f_sweep, 12), *range(f_sweep, f_end + 1, 6), f_end]))
    for idx in range(18):
        bm_d = bmesh.new()
        bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=0.0034 + 0.0022 * ((idx * 7) % 11) / 10.0)
        for f in bm_d.faces:
            f.material_index, f.smooth = 0, True
        drop = _mesh_obj(f"Stage2_LymphDroplet_{idx:02d}", bm_d, [drop_mat], col)
        drop.visible_shadow = False
        phase, rad_off, ang0 = idx / 18.0, 0.004 + 0.009 * ((idx * 5) % 7) / 6.0, idx * 2.39996
        prev_u, prev_f, wrap_frames = -1.0, f_start, []
        for f in s_frames:
            u = (phase + 0.62 * max(0.0, f - f_start) / float(f_sweep - f_start) + 0.95 * max(0.0, f - f_sweep) / float(f_end - f_sweep)) % 1.0
            if prev_u >= 0.0 and u < prev_u:
                wrap_frames.append(prev_f)
            u_ax, v_ax = _ortho_frame(_lymph_point(min(1.0, u + 0.02)) - _lymph_point(max(0.0, u - 0.02)))
            ang = ang0 + 2.2 * math.pi * u
            drop.location = _lymph_point(u) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rad_off
            env = sa.smoothstep(0.0, 0.08, u) * (1.0 - sa.smoothstep(0.90, 1.0, u))
            drop.scale = Vector((1.22 * env, 0.92 * env, 0.92 * env))
            drop.keyframe_insert("location", frame=f)
            drop.keyframe_insert("scale", frame=f)
            prev_u, prev_f = u, f
        if wrap_frames:
            sa.set_fcurve_interp(drop, "CONSTANT", frames=wrap_frames, data_paths=("location",))
        sa.keyframe_visibility(drop, STAGE2_WINDOWS, C.TOTAL_FRAMES)
        droplets.append(drop)
    return {"vessel": vessel, "valves": valves, "droplets": droplets}


def _build_stage2(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    sx = C.STAGE2_ORIGIN[0]
    cav_mat = mats.get("dermal_cavern_bg") or _make_mat("Mat_TMW_DermalCavernBG", (0.48, 0.16, 0.16, 1.0), rough=0.62, sss=0.30, emit=(0.56, 0.20, 0.18, 1.0), emit_str=0.08)
    col_mat = mats.get("collagen_fiber") or _make_mat("Mat_TMW_CollagenFiber", (0.86, 0.72, 0.58, 1.0), rough=0.34, sss=0.40, coat=0.32)
    roof_mat = _make_mat("Mat_TMW_TranslucentSkinRoof", (0.68, 0.36, 0.26, 1.0), rough=0.30, trans=0.62, ior=1.39, sss=0.30, coat=0.18, alpha=0.55)

    # Open-front backlit dermal alcove backdrop at Y = +0.42..+0.84 spanning Z in [-1.05, +1.35] (zero bottom seam!)
    bm_bg, nx, nz = bmesh.new(), 26, 22
    bg_grid = [[bm_bg.verts.new((sx + 1.35 * u, max(0.42, 0.84 - 0.34 * u * u - 0.08 * v * v + 0.012 * math.sin(3.5 * u + 2.4 * v) * math.cos(2.2 * v)), 0.15 + 1.20 * v)) for v in (-1.0 + 2.0 * iz / (nz - 1) for iz in range(nz))] for u in (-1.0 + 2.0 * ix / (nx - 1) for ix in range(nx))]
    _add_grid_faces(bm_bg, bg_grid)
    backdrop = _mesh_obj("Stage2_DermalCavernBackdrop", bm_bg, [cav_mat], col)

    # 16 delicate 3D woven collagen fiber arches behind Y >= +0.12 (center X=39.85..40.25, Y<=+0.08 wide open)
    bm_fib = bmesh.new()
    for i in range(6):
        z0, y0 = 0.215 + 0.022 * i, 0.145 + 0.028 * (i % 3) + 0.014 * i
        pts = [Vector((sx - 0.38 + 0.76 * (k / 18.0), y0 + 0.032 * math.sin(math.pi * k / 18.0 + i), z0 + 0.038 * math.sin(math.pi * k / 18.0) + 0.008 * math.cos(3.0 * math.pi * k / 18.0 + i))) for k in range(19)]
        _append_tube(bm_fib, pts, [0.0052 + 0.0012 * (i % 2)] * 19, radial_segs=10, cap_ends=True)
        z1, y1 = -0.050 + 0.016 * i, 0.135 + 0.026 * (i % 3) + 0.015 * i
        pts_lo = [Vector((sx - 0.36 + 0.72 * (k / 18.0), y1 + 0.028 * math.cos(math.pi * k / 18.0 + i), z1 - 0.024 * math.sin(math.pi * k / 18.0) + 0.007 * math.sin(3.0 * math.pi * k / 18.0 + i))) for k in range(19)]
        _append_tube(bm_fib, pts_lo, [0.0058 + 0.0014 * (i % 2)] * 19, radial_segs=10, cap_ends=True)
    for side in (-1.0, 1.0):
        for j in range(2):
            xb, yb = sx + side * (0.31 + 0.05 * j), 0.145 + 0.045 * j
            pts_s = [Vector((xb + side * 0.024 * math.sin(math.pi * k / 14.0), yb + 0.022 * math.sin(2.0 * math.pi * k / 14.0 + j), -0.05 + 0.34 * (k / 14.0))) for k in range(15)]
            _append_tube(bm_fib, pts_s, [0.0064] * 15, radial_segs=10, cap_ends=True)
    collagen = _mesh_obj("Stage2_CollagenArches", bm_fib, [col_mat], col)

    # Translucent Epidermal Roof Membrane at Z = SKIN_ROOF_Z (0.245), bottom >= 0.238 > 0.235 (clear of Z=0.115)
    bm_rf, rx, ry = bmesh.new(), 22, 12
    top_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.12 + 0.30 * v, C.SKIN_ROOF_Z + 0.0020 * math.sin(10.0 * u) * math.cos(6.0 * v) + 0.0055)) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    bot_g = [[bm_rf.verts.new(((sx - 0.35) + 0.70 * u, -0.12 + 0.30 * v, max(0.238, C.SKIN_ROOF_Z + 0.0020 * math.sin(10.0 * u) * math.cos(6.0 * v) - 0.0050))) for v in (iy / (ry - 1) for iy in range(ry))] for u in (ix / (rx - 1) for ix in range(rx))]
    _add_grid_faces(bm_rf, top_g, flip=False)
    _add_grid_faces(bm_rf, bot_g, flip=True)
    for b_line, t_line, rev in (([bot_g[i][0] for i in range(rx)], [top_g[i][0] for i in range(rx)], False), ([bot_g[i][ry - 1] for i in range(rx)], [top_g[i][ry - 1] for i in range(rx)], True), ([bot_g[0][j] for j in range(ry)], [top_g[0][j] for j in range(ry)], True), ([bot_g[rx - 1][j] for j in range(ry)], [top_g[rx - 1][j] for j in range(ry)], False)):
        for k in range(len(b_line) - 1):
            vs = (b_line[k], b_line[k + 1], t_line[k + 1], t_line[k])
            f = bm_rf.faces.new(tuple(reversed(vs)) if rev else vs)
            f.material_index, f.smooth = 0, True
    roof = _mesh_obj("Stage2_EpidermalRoof", bm_rf, [roof_mat], col)
    roof.visible_shadow = False
    return {"backdrop": backdrop, "collagen": collagen, "epidermal_roof": roof, **_build_stage2_lymph_system(col, mats)}


def create_area_light(col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 84.0, no_trans: bool = False, no_glossy: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "SQUARE", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location, obj.visible_camera = Vector(loc), False
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    obj.visible_transmission, obj.visible_glossy = (not no_trans), (not no_glossy)
    return _link_obj(obj, col)


def keyframe_light_windows(light_obj: bpy.types.Object, on_energy: float, windows: tuple[tuple[int, int], ...]) -> None:
    ld, frames = light_obj.data, {1, C.TOTAL_FRAMES}
    for f0, f1 in windows:
        frames.update(f for f in (f0 - 1, f0, f1, f1 + 1) if 1 <= f <= C.TOTAL_FRAMES)
    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in windows)
        ld.energy, light_obj.hide_render, light_obj.hide_viewport = float(on_energy if is_on else 0.0), not is_on, not is_on
        ld.keyframe_insert("energy", frame=f)
        light_obj.keyframe_insert("hide_render", frame=f)
        light_obj.keyframe_insert("hide_viewport", frame=f)
    sa.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    sa.set_fcurve_interp(light_obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))


def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    sx = C.STAGE2_ORIGIN[0]
    area_specs = (
        # Stage 1 Mode B Clinical Studio + Warm SSS Backlight (macro-calibrated wattage)
        ("s1_key", "S1_SurgicalKey_6000K", (-0.42, -0.45, 0.92), (0.0, -0.02, 0.11), 24.0, (0.98, 0.99, 1.00), 1.40, 82.0, False, False, STAGE1_WINDOWS),
        ("s1_fill", "S1_ClinicalFill_7500K", (0.68, -0.32, 0.42), (0.0, 0.0, 0.10), 11.0, (0.76, 0.90, 1.00), 1.10, 90.0, False, False, STAGE1_WINDOWS),
        ("s1_back", "S1_WarmSSSBack_3400K", (0.0, 0.35, 0.16), (0.0, 0.0, 0.10), 16.0, (1.00, 0.72, 0.48), 0.72, 72.0, True, True, STAGE1_WINDOWS),
        ("s1_cutaway_fill", "S1_CutawayFill_6500K", (-0.18, -0.52, 0.08), (0.0, -0.14, 0.09), 5.0, (0.92, 0.96, 1.00), 0.58, 85.0, False, True, STAGE1_WINDOWS),
        # Stage 2 Rich Backlit Biological Cavern Lighting Rig (X = +40.0)
        ("s2_key", "S2_ClinicalKey_5800K", (sx - 0.22, -0.42, 0.88), C.HERO_INK_POS, 20.0, (1.00, 0.96, 0.90), 1.25, 84.0, False, False, STAGE2_WINDOWS),
        ("s2_fill", "S2_CyanFill_7800K", (sx + 0.58, -0.34, 0.30), (sx + 0.04, 0.0, 0.11), 12.0, (0.58, 0.92, 1.00), 1.05, 92.0, False, False, STAGE2_WINDOWS),
        ("s2_back", "S2_RoseBackSSS_3200K", (sx + 0.02, 0.38, 0.14), (sx + 0.02, 0.0, 0.11), 24.0, (1.00, 0.52, 0.44), 0.95, 88.0, True, True, STAGE2_WINDOWS),
        ("s2_front", "S2_FrontBioFill_6400K", (sx - 0.04, -0.56, 0.04), (sx + 0.04, 0.02, 0.10), 5.5, (0.94, 0.96, 1.00), 0.65, 90.0, False, True, STAGE2_WINDOWS),
    )
    lights: dict[str, bpy.types.Object] = {}
    for key, name, loc, tgt, watts, color, size, spread, nt, ng, wins in area_specs:
        lights[key] = create_area_light(col, name, loc, tgt, watts, color, size, spread, no_trans=nt, no_glossy=ng)
        keyframe_light_windows(lights[key], watts, wins)

    # Keyframed 1064nm picosecond laser impact flash POINT light at HERO_INK_POS (Beat 5)
    ld = bpy.data.lights.new("S2_LaserImpactFlash", type="POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 0.0, (1.00, 0.14, 0.05), 0.022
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
    """Build Mode B clinical HDRI world, Stage 1 skin studio, Stage 2 dermal cavern & keyframed lights."""
    _ = local_roots
    return {"world": _build_world_hdri(), "stage1": _build_stage1(col, mats), "stage2": _build_stage2(col, mats), "lights": _build_lights(col)}
