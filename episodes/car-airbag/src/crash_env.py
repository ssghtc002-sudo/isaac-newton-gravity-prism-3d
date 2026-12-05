"""crash_env.py — Stage 1 Crash-Test Lab (Volvo S90) & Stage 2 Mode D Macro Chamber (Blender 5.3)."""
from __future__ import annotations
import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, cc0_assets, studio_animation as SA, studio_physics


def _fallback_mat(
    mats: dict[str, Any], key: str, rgba: tuple[float, float, float, float],
    rough: float = 0.45, metal: float = 0.0, emit: float = 0.0, trans: float = 0.0, ior: float = 1.49,
) -> Any:
    """Return `mats[key]` if present, else cache a clean Cycles BSDF (with glass shadow bypass)."""
    if mats.get(key) is not None:
        return mats[key]
    mat = bpy.data.materials.get(f"Env_{key}") or bpy.data.materials.new(f"Env_{key}")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    n_out, n_bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = rgba
    n_bsdf.inputs["Roughness"].default_value, n_bsdf.inputs["Metallic"].default_value, n_bsdf.inputs["IOR"].default_value = rough, metal, ior
    if emit > 0.0:
        n_bsdf.inputs["Emission Color"].default_value, n_bsdf.inputs["Emission Strength"].default_value = rgba, emit
    if trans > 0.5:
        n_bsdf.inputs["Transmission Weight"].default_value = trans
        lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
        nt.links.new(n_bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], n_out.inputs["Surface"])
    else:
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    mats[key] = mat
    return mat


def _bm_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), recalc_normals: bool = True) -> Any:
    """Append material BEFORE `bm.to_mesh(mesh)` (Blender 5.3 law) and link to `col`."""
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    return obj


def _box_bm(sx: float, sy: float, sz: float, bevel: float = 0.008) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    return bm


def _cone_bm(r1: float, r2: float, depth: float, segs: int = 20) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    return bm


def _area_light(name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], color: tuple[float, float, float], energy: float, sx: float, sy: float, col: Any, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, color, energy
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.parent = loc, parent
    d = Vector(tgt) - Vector(loc)
    if d.length > 1e-6:
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(lo, "visible_camera"):
        lo.visible_camera = False
    col.objects.link(lo)
    return lo


def _key_stage_energy(light_obj: Any, s1_val: float, s2_val: float, total_frames: int) -> None:
    ld = light_obj.data
    for f, v in ((1, s1_val), (300, s1_val), (301, s2_val), (870, s2_val), (871, s1_val), (total_frames, s1_val)):
        ld.energy = float(v); ld.keyframe_insert(data_path="energy", frame=f)
    SA.set_fcurve_interp(ld, interp="CONSTANT", data_paths=("energy",))


def _descendant_meshes(root: Any) -> list[Any]:
    out, stack = [], [root]
    while stack:
        cur = stack.pop(); stack.extend(list(cur.children))
        if cur.type == "MESH" and cur.data is not None:
            out.append(cur)
    return out


def _bbox_pts(meshes: list[Any]) -> list[Any]:
    return [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]


def _apply_hdri_and_keyframe(total_frames: int) -> Any:
    """Apply real 32-bit `.exr` HDRI (`kloppenheim_06_puresky`) with offline fallback; dim in Stage 2."""
    try:
        world = cc0_assets.apply_hdri_world(asset_id=C.ASSET_IDS["hdri_lab"], res="2k", strength=0.85)
    except Exception as exc:
        print(f"[crash_env] HDRI offline fallback ({exc})", flush=True)
        scene = bpy.context.scene
        world = scene.world or bpy.data.worlds.new("CrashLab_FallbackWorld")
        scene.world, world.use_nodes = world, True
        nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.14, 0.18, 0.24, 1.0), 0.85
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if world and world.use_nodes and world.node_tree:
        bg_node = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg_node is not None:
            for f, s in ((1, 0.85), (300, 0.85), (301, 0.12), (870, 0.12), (871, 0.85), (total_frames, 0.85)):
                bg_node.inputs["Strength"].default_value = s
                bg_node.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
            SA.set_fcurve_interp(world.node_tree, interp="CONSTANT")
    return world


def _open_sedan_sightlines(sedan_root: Any) -> None:
    """Guarantee 100% unobstructed camera sightlines (`1B/4A/4B/5/6A`) on imported Volvo S90."""
    bpy.context.view_layer.update()
    hide_tokens = ("steer", "windshield", "windscreen", "door_fl", "door_l", "glass_fl", "mirror_l")
    for m_obj in _descendant_meshes(sedan_root):
        if any(t in m_obj.name.lower() for t in hide_tokens):
            m_obj.hide_viewport = m_obj.hide_render = True; continue
        mw = m_obj.matrix_world
        ws = [mw @ Vector(c) for c in m_obj.bound_box]
        if max(v.x for v in ws) < -1.55 or min(v.x for v in ws) > 0.75 or max(v.y for v in ws) < -1.05 or min(v.y for v in ws) > 0.92 or max(v.z for v in ws) < 0.74:
            continue
        bm = bmesh.new(); bm.from_mesh(m_obj.data)
        to_del = [
            f for f in bm.faces for w in (mw @ f.calc_center_median(),)
            if (w.x < -0.55 and -0.96 <= w.y <= 0.86 and 0.74 <= w.z <= 1.65)
            or (-0.62 <= w.x <= -0.14 and -0.38 <= w.y <= 0.36 and 0.84 <= w.z <= 1.48)
            or (-0.70 <= w.x <= 0.70 and -0.98 <= w.y <= -0.46 and 0.92 <= w.z <= 1.48)
        ]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES"); bm.to_mesh(m_obj.data); m_obj.data.update()
        bm.free()


def _build_sedan(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> Any:
    """Load Blendkit Volvo S90 facing `-Y`, bumper at `Y=-2.20`, open driver side; offline fallback."""
    try:
        sedan = cc0_assets.load_blendkit_model(C.ASSET_IDS["blendkit_sedan"], root_name="Volvo_S90_Sedan", collection=col, target_max_dim_m=4.95, ground_z0=True)
        sedan.parent = s1_root; bpy.context.view_layer.update()
        meshes = _descendant_meshes(sedan)
        if meshes:
            pts = _bbox_pts(meshes)
            if (max(p.x for p in pts) - min(p.x for p in pts)) > (max(p.y for p in pts) - min(p.y for p in pts)):
                sedan.rotation_euler.z = math.radians(90.0); bpy.context.view_layer.update(); pts = _bbox_pts(meshes)
            max_z, mid_y = max(p.z for p in pts), 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
            roof_ys = [p.y for p in pts if p.z > 0.78 * max_z]
            if roof_ys and (sum(roof_ys) / len(roof_ys)) < mid_y:
                sedan.rotation_euler.z += math.pi; bpy.context.view_layer.update(); pts = _bbox_pts(meshes)
            sedan.location.y += (-2.20 - min(p.y for p in pts))
        else:
            sedan.location = (0.0, 0.275, 0.0)
        _open_sedan_sightlines(sedan)
    except Exception as exc:
        print(f"[crash_env] Volvo S90 fallback chassis ({exc})", flush=True)
        sedan = bpy.data.objects.new("Volvo_S90_Fallback", None); sedan.parent = s1_root; col.objects.link(sedan)
        m_body = _fallback_mat(mats, "Car_Paint", (0.09, 0.13, 0.18, 1.0), rough=0.24, metal=0.62)
        m_dash = _fallback_mat(mats, "Dash_Plastic", (0.06, 0.06, 0.07, 1.0), rough=0.46)
        m_seat = _fallback_mat(mats, "Seat_Leather", (0.10, 0.09, 0.09, 1.0), rough=0.54)
        for nm, sc, loc, mat in (
            ("Chassis_Floor", (1.76, 3.60, 0.12), (0.0, 0.10, 0.22), m_dash), ("Chassis_Hood", (1.72, 1.38, 0.26), (0.0, -1.50, 0.72), m_body),
            ("Chassis_Bumper", (1.78, 0.24, 0.36), (0.0, -2.08, 0.44), m_body), ("Chassis_Dash", (1.58, 0.44, 0.32), (0.0, -0.60, 0.84), m_dash),
            ("Chassis_DriverSill", (0.12, 1.90, 0.44), (-0.82, 0.05, 0.48), m_body), ("Chassis_PassSide", (0.12, 2.20, 0.82), (0.82, 0.15, 0.72), m_body),
            ("Chassis_SeatBack", (0.50, 0.12, 0.72), (C.DRIVER_POS[0], C.DRIVER_POS[1] + 0.28, 0.74), m_seat),
        ):
            _bm_obj(nm, _box_bm(*sc, bevel=0.018), mat, col, parent=sedan, loc=loc)
    base_y = float(sedan.location.y)
    for f, dy, rx in ((1, 0.0, 0.0), (84, 0.0, 0.0), (96, -0.016, 0.012), (118, -0.006, 0.005), (145, -0.008, 0.003), (1735, -0.008, 0.003), (total_frames, 0.0, 0.0)):
        sedan.location.y, sedan.rotation_euler.x = base_y + dy, rx
        sedan.keyframe_insert(data_path="location", index=1, frame=f); sedan.keyframe_insert(data_path="rotation_euler", index=0, frame=f)
    return sedan


def _build_barrier_and_lamp(col: Any, mats: dict[str, Any], s1_root: Any) -> tuple[Any, Any]:
    """Load Poly Haven `concrete_road_barrier` (`Y=-2.65`) & `street_lamp_01` with fallbacks."""
    try:
        barrier = cc0_assets.load_polyhaven_model(C.ASSET_IDS["polyhaven_barrier"], res="2k", root_name="PH_Concrete_Barrier", collection=col, target_max_dim_m=2.05, ground_z0=True)
        barrier.parent = s1_root; bpy.context.view_layer.update()
        ms = _descendant_meshes(barrier)
        if ms:
            pts = _bbox_pts(ms)
            if (max(p.x for p in pts) - min(p.x for p in pts)) < (max(p.y for p in pts) - min(p.y for p in pts)):
                barrier.rotation_euler = (0.0, 0.0, math.radians(90.0))
        barrier.location = (0.14, -2.65, 0.0)
    except Exception as exc:
        print(f"[crash_env] Concrete barrier fallback ({exc})", flush=True)
        m_conc = _fallback_mat(mats, "Concrete_Barrier", (0.42, 0.42, 0.40, 1.0), rough=0.84)
        barrier = _bm_obj("Concrete_Barrier_Fallback", _box_bm(2.05, 0.62, 0.84, bevel=0.03), m_conc, col, parent=s1_root, loc=(0.14, -2.65, 0.42))
    try:
        lamp = cc0_assets.load_polyhaven_model(C.ASSET_IDS["polyhaven_lamp"], res="2k", root_name="PH_Street_Lamp", collection=col, target_max_dim_m=4.60, ground_z0=True)
        lamp.parent, lamp.location, lamp.rotation_euler = s1_root, (2.85, -1.60, 0.0), (0.0, 0.0, math.radians(-90.0))
    except Exception as exc:
        print(f"[crash_env] Street lamp fallback ({exc})", flush=True)
        m_pole = _fallback_mat(mats, "Inflator_Steel", (0.34, 0.36, 0.39, 1.0), rough=0.35, metal=0.88)
        lamp = _bm_obj("CrashLab_LampMast", _cone_bm(0.07, 0.045, 4.4, 16), m_pole, col, parent=s1_root, loc=(2.85, -1.60, 2.20))
    return barrier, lamp


def _build_windshield_and_shards(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> tuple[Any, list[Any]]:
    """Laminated windshield (`Y=-0.78, Z=1.18`) + Voronoi shattered headlight glass (`f=85..300`)."""
    m_glass = _fallback_mat(mats, "Windshield_Crack", (0.86, 0.93, 0.96, 1.0), rough=0.06, trans=0.92, ior=1.51)
    ws = _bm_obj("Laminated_Windshield", _box_bm(1.36, 0.72, 0.008, bevel=0.002), m_glass, col, parent=s1_root, loc=(0.0, -0.78, 1.18))
    ws.rotation_euler = (math.radians(36.0), 0.0, 0.0)
    lens = _bm_obj("Headlight_Lens_Intact", _box_bm(0.22, 0.045, 0.10, bevel=0.004), m_glass, col, parent=s1_root, loc=(-0.62, -2.05, 0.68))
    bpy.context.view_layer.update()
    f_hit = C.EV["bumper_impact"]
    shards = studio_physics.shatter_mesh_voronoi(lens, shard_count=26, bevel_width=0.0008, inner_material=m_glass, seed=42, collection=col, hide_original_at_frame=f_hit)
    SA.set_fcurve_interp(lens, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
    rng = random.Random(107)
    for sh in shards:
        sh.parent, p0 = s1_root, Vector(sh.location)
        vel = Vector((rng.uniform(-0.85, -0.10), rng.uniform(-1.35, -0.35), rng.uniform(0.35, 1.55)))
        ang = Vector((rng.uniform(-8.0, 8.0), rng.uniform(-8.0, 8.0), rng.uniform(-8.0, 8.0)))
        for f in (f_hit, f_hit + 12, f_hit + 35, f_hit + 75, f_hit + 135, 300):
            t = (f - f_hit) / float(C.FPS) * 0.35
            sh.location = (p0.x + vel.x * t, p0.y + vel.y * t, max(0.02, p0.z + vel.z * t - 4.9 * t * t))
            sh.rotation_euler = Euler((ang.x * t, ang.y * t, ang.z * t), "XYZ")
            sh.keyframe_insert(data_path="location", frame=f); sh.keyframe_insert(data_path="rotation_euler", frame=f)
        for dp in ("hide_viewport", "hide_render"):
            setattr(sh, dp, True); sh.keyframe_insert(data_path=dp, frame=301); sh.keyframe_insert(data_path=dp, frame=total_frames)
        SA.set_fcurve_interp(sh, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
    return ws, shards


def _build_pretensioner_and_fiducials(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> tuple[dict[str, Any], list[Any]]:
    """`0.012s` Seatbelt Pretensioner at `C.PRETENSIONER_POS` + yellow/black crash-test fiducials."""
    m_steel = _fallback_mat(mats, "Inflator_Steel", (0.58, 0.60, 0.64, 1.0), rough=0.22, metal=0.94)
    m_glow = _fallback_mat(mats, "Squib_Glow", (1.0, 0.36, 0.04, 1.0), rough=0.20, emit=14.0)
    m_fid = _fallback_mat(mats, "Crash_Fiducial", (0.95, 0.78, 0.05, 1.0), rough=0.42)
    p_root = bpy.data.objects.new("Pretensioner_Root", None)
    p_root.location, p_root.parent = C.PRETENSIONER_POS, s1_root; col.objects.link(p_root)
    bm_c = bmesh.new(); bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=0.018)
    housing = _bm_obj("Pretensioner_Housing", _cone_bm(0.024, 0.024, 0.14, 20), m_steel, col, parent=p_root)
    piston = _bm_obj("Pretensioner_Piston", _cone_bm(0.014, 0.014, 0.09, 16), m_steel, col, parent=p_root, loc=(0.0, 0.0, 0.03))
    charge = _bm_obj("Pretensioner_Charge", bm_c, m_glow, col, parent=p_root, loc=(0.0, 0.0, 0.055))
    f_fire = C.EV["pretensioner_fire"]
    for f, dz in ((1, 0.03), (f_fire - 1, 0.03), (f_fire + 10, -0.045), (total_frames, -0.045)):
        piston.location.z = dz; piston.keyframe_insert(data_path="location", index=2, frame=f)
    SA.keyframe_visibility(charge, [(f_fire, f_fire + 24)], total_frames=total_frames)
    for f, sc in ((f_fire, 0.4), (f_fire + 5, 1.45), (f_fire + 24, 0.25)):
        charge.scale = (sc, sc, sc); charge.keyframe_insert(data_path="scale", frame=f)
    fiducials: list[Any] = []
    for nm, loc, rot in (
        ("Fiducial_Hood", (-0.56, -1.52, 0.89), (0.0, 0.0, 0.0)), ("Fiducial_Fender", (-0.88, -1.28, 0.82), (0.0, math.radians(-90.0), 0.0)),
        ("Fiducial_BPillar", (-0.82, 0.62, 0.70), (0.0, math.radians(-90.0), 0.0)), ("Fiducial_Barrier", (0.58, -2.28, 0.56), (math.radians(90.0), 0.0, 0.0)),
    ):
        fobj = _bm_obj(nm, _cone_bm(0.055, 0.055, 0.004, 24), m_fid, col, parent=s1_root, loc=loc)
        fobj.rotation_euler = rot; fiducials.append(fobj)
    return {"root": p_root, "housing": housing, "piston": piston, "charge": charge}, fiducials


def _build_stage2_chamber(col: Any, mats: dict[str, Any], s2_root: Any, total_frames: int) -> tuple[Any, list[Any]]:
    """Stage 2 `(40,0,0)` Mode D curved anodized backdrop + `2200K` rim / `6500K` steel key lights."""
    m_bg = _fallback_mat(mats, "Stage2_Backdrop", (0.015, 0.020, 0.032, 1.0), rough=0.34, metal=0.52)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=2.40)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    backdrop = _bm_obj("Stage2_ModeD_Chamber", bm, m_bg, col, parent=s2_root, loc=(0.0, 0.0, 1.00), recalc_normals=False)
    c_loc = (0.0, 0.0, 1.00)
    l_rim = _area_light("Light_S2_WarmRim_2200K", (0.52, 0.46, 1.24), c_loc, (1.0, 0.50, 0.16), 0.0, 0.42, 0.28, col, s2_root)
    l_key = _area_light("Light_S2_CoolKey_6500K", (-0.58, -0.56, 1.48), c_loc, (0.82, 0.91, 1.0), 0.0, 0.64, 0.45, col, s2_root)
    l_cyan = _area_light("Light_S2_CyanSurge", (0.0, -0.22, 0.76), c_loc, (0.30, 0.88, 1.0), 0.0, 0.34, 0.34, col, s2_root)
    _key_stage_energy(l_rim, 0.0, 38.0, total_frames); _key_stage_energy(l_key, 0.0, 54.0, total_frames)
    for f, v in ((1, 0.0), (300, 0.0), (301, 5.0), (638, 5.0), (645, 28.0), (870, 22.0), (871, 0.0), (total_frames, 0.0)):
        l_cyan.data.energy = v; l_cyan.data.keyframe_insert(data_path="energy", frame=f)
    SA.set_fcurve_interp(l_cyan.data, interp="CONSTANT", frames=(1, 300, 301, 870, 871, total_frames), data_paths=("energy",))
    return backdrop, [l_rim, l_key, l_cyan]


def build_environment(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Assemble Stage 1 Crash-Test Lab + Volvo S90 + Stage 2 Mode D Chamber + 32-bit `.exr` HDRI."""
    s1, s2 = roots["stage1"], roots["stage2"]
    world = _apply_hdri_and_keyframe(total_frames)
    bm_g = bmesh.new(); bmesh.ops.create_grid(bm_g, x_segments=4, y_segments=4, size=14.0)
    ground = _bm_obj("CrashLab_Asphalt_Ground", bm_g, _fallback_mat(mats, "Asphalt_Track", (0.10, 0.11, 0.12, 1.0), rough=0.58), col, parent=s1)
    m_led = _fallback_mat(mats, "LED_Troffer_5600K", (0.96, 0.98, 1.0, 1.0), rough=0.18, emit=11.0)
    m_truss = _fallback_mat(mats, "Ceiling_Frame", (0.04, 0.04, 0.05, 1.0), rough=0.55, metal=0.65)
    for idx, ty in enumerate((-1.8, 0.0, 1.8)):
        _bm_obj(f"Troffer_Frame_{idx}", _box_bm(2.4, 0.52, 0.09, bevel=0.01), m_truss, col, parent=s1, loc=(0.0, ty, 3.68))
        _bm_obj(f"Troffer_Panel_{idx}", _box_bm(2.2, 0.38, 0.02, bevel=0.003), m_led, col, parent=s1, loc=(0.0, ty, 3.62))
    s1_lights = [
        _area_light("Light_S1_OverheadKey", (-0.35, -0.30, 3.15), (-0.38, 0.0, 1.05), (0.96, 0.98, 1.0), 760.0, 2.6, 1.4, col, s1),
        _area_light("Light_S1_DriverSideFill", (-2.45, -0.55, 1.68), (-0.38, 0.14, 1.12), (0.94, 0.97, 1.0), 290.0, 1.2, 0.9, col, s1),
        _area_light("Light_S1_CoolRim", (1.45, 1.25, 1.88), (-0.38, 0.05, 1.08), (0.84, 0.92, 1.0), 320.0, 1.5, 0.8, col, s1),
        _area_light("Light_S1_BumperAccent", (-1.65, -3.20, 1.90), C.BUMPER_MEMS, (1.0, 0.95, 0.88), 260.0, 1.4, 0.8, col, s1),
    ]
    for lo in s1_lights:
        _key_stage_energy(lo, float(lo.data.energy), 0.0, total_frames)
    sedan = _build_sedan(col, mats, s1, total_frames)
    barrier, lamp = _build_barrier_and_lamp(col, mats, s1)
    windshield, shards = _build_windshield_and_shards(col, mats, s1, total_frames)
    pretensioner, fiducials = _build_pretensioner_and_fiducials(col, mats, s1, total_frames)
    s2_backdrop, s2_lights = _build_stage2_chamber(col, mats, s2, total_frames)
    return {
        "world": world, "ground": ground, "sedan_root": sedan, "barrier_root": barrier, "lamp_root": lamp,
        "windshield": windshield, "headlight_shards": shards, "pretensioner": pretensioner,
        "fiducials": fiducials, "stage1_lights": s1_lights, "stage2_lights": s2_lights, "stage2_backdrop": s2_backdrop,
    }
