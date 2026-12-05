"""crash_env.py — Stage 1 Enclosed IIHS Crash-Test Lab (Volvo S90 Cutaway) & Stage 2 Engineering Bench (Blender 5.3)."""
from __future__ import annotations
import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import car_airbag_contract as C, cc0_assets, studio_animation as SA, studio_physics, studio_vfx

def _fallback_mat(mats: dict[str, Any], key: str, rgba: tuple[float, float, float, float], rough: float = 0.45, metal: float = 0.0, emit: float = 0.0, trans: float = 0.0, ior: float = 1.49) -> Any:
    """Return `mats[key]` if present, else cache a clean Cycles BSDF (with glass shadow bypass)."""
    if mats.get(key) is not None: return mats[key]
    mat = bpy.data.materials.get(f"Env_{key}") or bpy.data.materials.new(f"Env_{key}")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["IOR"].default_value = rough, metal, ior
    if emit > 0.0: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    if trans > 0.5:
        bsdf.inputs["Transmission Weight"].default_value = trans
        lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        for s, d in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(s, d)
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats[key] = mat; return mat

def _bm_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), recalc_normals: bool = True, smooth: bool = True) -> Any:
    """Append material BEFORE `bm.to_mesh(mesh)` (Blender 5.3 law) and link to `col`."""
    if recalc_normals: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free()
    if smooth and len(mesh.polygons): mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.parent = loc, parent; col.objects.link(obj); return obj

def _add_box(bm: Any, loc: tuple[float, float, float], dims: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*dims, 1.0)))

def _box_bm(sx: float, sy: float, sz: float, bevel: float = 0.008) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    return bm

def _cone_bm(r1: float, r2: float, depth: float, segs: int = 20) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth); return bm

def _area_light(name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], color: tuple[float, float, float], energy: float, sx: float, sy: float, col: Any, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, color, energy
    lo = bpy.data.objects.new(name, ld); lo.location, lo.parent = loc, parent
    if (d := Vector(tgt) - Vector(loc)).length > 1e-6: lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(lo, "visible_camera"): lo.visible_camera = False
    col.objects.link(lo); return lo

def _key_energy(light_obj: Any, pairs: tuple[tuple[int, float], ...], const_frames: tuple[int, ...] | None = None) -> None:
    ld = light_obj.data
    for f, v in pairs: ld.energy = float(v); ld.keyframe_insert(data_path="energy", frame=f)
    if const_frames is None: SA.set_fcurve_interp(ld, interp="CONSTANT", data_paths=("energy",))
    else: SA.set_fcurve_interp(ld, interp="CONSTANT", frames=const_frames, data_paths=("energy",))

def _key_stage_energy(light_obj: Any, s1_val: float, s2_val: float, total_frames: int) -> None:
    b1e, b2s, b3e, b4s = C.BEATS["B1"][1], C.BEATS["B2"][0], C.BEATS["B3"][1], C.BEATS["B4"][0]
    _key_energy(light_obj, ((1, s1_val), (b1e, s1_val), (b2s, s2_val), (b3e, s2_val), (b4s, s1_val), (total_frames, s1_val)))

def _descendants(root: Any) -> list[Any]:
    out, stack = [], list(root.children)
    while stack: cur = stack.pop(); out.append(cur); stack.extend(list(cur.children))
    return out

def _bbox_pts(meshes: list[Any]) -> list[Any]:
    return [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]

def _apply_hdri_and_keyframe(total_frames: int) -> Any:
    """Apply 32-bit `.exr` HDRI at `0.22` on Stage 1 (crisp paint/glass speculars) & `0.10` Stage 2."""
    try:
        world = cc0_assets.apply_hdri_world(asset_id=C.ASSET_IDS["hdri_lab"], res="2k", strength=0.22)
    except Exception as exc:
        print(f"[crash_env] HDRI offline fallback ({exc})", flush=True)
        scene = bpy.context.scene
        world = scene.world or bpy.data.worlds.new("CrashLab_FallbackWorld")
        scene.world, world.use_nodes = world, True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.10, 0.13, 0.18, 1.0), 0.22
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if world and world.use_nodes and world.node_tree:
        if (bg_node := next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)) is not None:
            b1e, b2s, b3e, b4s = C.BEATS["B1"][1], C.BEATS["B2"][0], C.BEATS["B3"][1], C.BEATS["B4"][0]
            for f, s in ((1, 0.22), (b1e, 0.22), (b2s, 0.08), (b3e, 0.08), (b4s, 0.22), (total_frames, 0.22)):
                bg_node.inputs["Strength"].default_value = s; bg_node.inputs["Strength"].keyframe_insert(data_path="default_value", frame=f)
            SA.set_fcurve_interp(world.node_tree, interp="CONSTANT")
    return world

def _bake_mirror_mods(m_obj: Any) -> bool:
    """Bake MIRROR/ARRAY modifiers into `m_obj.data` so `-X` driver door/mirror/glass faces exist for removal."""
    mods = [m for m in m_obj.modifiers if m.type in ("MIRROR", "ARRAY") and m.show_render]
    if not mods: return False
    saved = [(m, m.show_viewport) for m in m_obj.modifiers]
    try:
        for m in m_obj.modifiers: m.show_viewport = m in mods
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        m_obj.data = bpy.data.meshes.new_from_object(m_obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        for m in mods: m_obj.modifiers.remove(m)
        return True
    except Exception: return False
    finally:
        for m, prev in saved:
            if m.name in m_obj.modifiers: m.show_viewport = prev

def _open_sedan_sightlines(sedan_root: Any) -> None:
    """Aggressively strip Volvo S90 driver door, glass & side-view mirror (`x<-0.56, -0.95<y<1.15, 0.55<z<1.38`)."""
    bpy.context.view_layer.update()
    hide_tokens = ("steer", "windshield", "windscreen", "door_fl", "door_l", "glass_fl", "mirror_l", "wing_mirror_l", "side_mirror_l")
    n_hid, n_del, n_baked = 0, 0, 0
    for obj in _descendants(sedan_root):
        low = obj.name.lower()
        if any(t in low for t in hide_tokens):
            obj.hide_viewport = obj.hide_render = True; n_hid += 1; continue
        if obj.type not in ("MESH", "CURVE", "SURFACE"): continue
        has_mir = obj.type == "MESH" and any(m.type in ("MIRROR", "ARRAY") for m in obj.modifiers)
        ws = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        xs, ys, zs = [v.x for v in ws], [v.y for v in ws], [v.z for v in ws]
        if not has_mir and ((max(xs) < -0.56 and min(ys) > -1.05 and max(ys) < 1.25 and min(zs) > 0.50 and max(zs) < 1.44) or ("mirror" in low and 0.5 * (min(xs) + max(xs)) < -0.56)):
            obj.hide_viewport = obj.hide_render = True; n_hid += 1; continue
        if obj.type != "MESH" or obj.data is None or (not has_mir and (min(xs) > 0.72 or max(ys) < -1.05 or min(ys) > 1.20 or max(zs) < 0.52)): continue
        if has_mir and _bake_mirror_mods(obj): n_baked += 1
        if obj.data.users > 1: obj.data = obj.data.copy()
        mw, bm = obj.matrix_world, bmesh.new(); bm.from_mesh(obj.data)
        to_del = [
            f for f in bm.faces for w in (mw @ f.calc_center_median(),)
            if (w.x < -0.56 and -0.95 < w.y < 1.15 and 0.55 < w.z < 1.24)
            or (-0.62 <= w.x <= -0.14 and -0.38 <= w.y <= 0.36 and 0.84 <= w.z <= 1.24)
            or (-0.58 <= w.x <= 0.58 and -0.98 <= w.y <= -0.46 and 0.94 <= w.z <= 1.24)
            or any((v.x < -0.76 and -0.94 < v.y < 1.14 and 0.57 < v.z < 1.23) for v in (mw @ vt.co for vt in f.verts))
        ]
        if to_del:
            n_del += len(to_del); bmesh.ops.delete(bm, geom=to_del, context="FACES")
            if loose := [v for v in bm.verts if not v.link_faces]: bmesh.ops.delete(bm, geom=loose, context="VERTS")
            if len(bm.faces) == 0: obj.hide_viewport = obj.hide_render = True; n_hid += 1
            else: bm.to_mesh(obj.data); obj.data.update()
        bm.free()
    print(f"[crash_env] Volvo S90 driver cutaway: hid={n_hid} objs, deleted={n_del} faces, baked_mirror={n_baked}", flush=True)

def _build_sedan(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> Any:
    """Load Blendkit Volvo S90 facing `-Y`, bumper at `Y=-2.20`, open driver cutaway; offline fallback."""
    try:
        sedan = cc0_assets.load_blendkit_model(C.ASSET_IDS["blendkit_sedan"], root_name="Volvo_S90_Sedan", collection=col, target_max_dim_m=4.95, ground_z0=True)
        sedan.parent = s1_root; bpy.context.view_layer.update()
        if meshes := [o for o in _descendants(sedan) if o.type == "MESH" and o.data is not None]:
            pts = _bbox_pts(meshes)
            if (max(p.x for p in pts) - min(p.x for p in pts)) > (max(p.y for p in pts) - min(p.y for p in pts)):
                sedan.rotation_euler.z = math.radians(90.0); bpy.context.view_layer.update(); pts = _bbox_pts(meshes)
            max_z, mid_y = max(p.z for p in pts), 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
            if (roof_ys := [p.y for p in pts if p.z > 0.78 * max_z]) and (sum(roof_ys) / len(roof_ys)) < mid_y:
                sedan.rotation_euler.z += math.pi; bpy.context.view_layer.update(); pts = _bbox_pts(meshes)
            sedan.location.x -= 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
            sedan.location.y += (-2.20 - min(p.y for p in pts))
        else: sedan.location = (0.0, 0.275, 0.0)
        _open_sedan_sightlines(sedan)
    except Exception as exc:
        print(f"[crash_env] Volvo S90 fallback chassis ({exc})", flush=True)
        sedan = bpy.data.objects.new("Volvo_S90_Fallback", None); sedan.parent = s1_root; col.objects.link(sedan)
        m_body = _fallback_mat(mats, "Volvo_Paint", (0.09, 0.13, 0.18, 1.0), rough=0.24, metal=0.62)
        m_dash = _fallback_mat(mats, "Dash_Plastic", (0.04, 0.042, 0.048, 1.0), rough=0.46)
        m_seat = _fallback_mat(mats, "Seat_Leather", (0.09, 0.085, 0.085, 1.0), rough=0.54)
        for nm, sc, loc, mat in (("Chassis_Floor", (1.76, 3.60, 0.12), (0.0, 0.10, 0.22), m_dash), ("Chassis_Hood", (1.72, 1.38, 0.26), (0.0, -1.50, 0.72), m_body),
                                 ("Chassis_Bumper", (1.78, 0.24, 0.36), (0.0, -2.08, 0.44), m_body), ("Chassis_Dash", (1.58, 0.44, 0.32), (0.0, -0.60, 0.84), m_dash),
                                 ("Chassis_DriverSill", (0.12, 1.90, 0.34), (-0.82, 0.05, 0.38), m_body), ("Chassis_PassSide", (0.12, 2.20, 0.82), (0.82, 0.15, 0.72), m_body),
                                 ("Chassis_SeatBack", (0.50, 0.12, 0.72), (C.DRIVER_POS[0], C.DRIVER_POS[1] + 0.28, 0.74), m_seat)):
            _bm_obj(nm, _box_bm(*sc, bevel=0.018), mat, col, parent=sedan, loc=loc)
    base_y, f_imp, f_pre, f_lp0 = float(sedan.location.y), C.EV["bumper_impact"], C.EV["pretensioner_fire"], C.SUBSHOTS["6B_loop_return"][0]
    for f, dy, rx in ((1, 0.0, 0.0), (f_imp - 1, 0.0, 0.0), (f_imp + 11, -0.016, 0.012), (f_imp + 33, -0.006, 0.005), (f_pre, -0.008, 0.003), (f_lp0 - 1, -0.008, 0.003), (total_frames, 0.0, 0.0)):
        sedan.location.y, sedan.rotation_euler.x = base_y + dy, rx
        sedan.keyframe_insert(data_path="location", index=1, frame=f); sedan.keyframe_insert(data_path="rotation_euler", index=0, frame=f)
    # Translucent cyan Fresnel X-Ray cutaway over front hood/fender ONLY during 1C_sensor_dive (f=211..330)!
    xmask = bpy.data.objects.new("XRay_Hood_Mask", None); xmask.parent, xmask.location = s1_root, (-0.38, -1.18, 0.78); col.objects.link(xmask)
    c0, c1 = C.SUBSHOTS["1C_sensor_dive"]
    for obj in _descendants(sedan):
        if obj.type == "MESH" and obj.data and not obj.hide_render and min((obj.matrix_world @ Vector(c)).y for c in obj.bound_box) < -0.45:
            for mat in studio_vfx.inject_spatial_xray(obj, xmask, radius_m=1.28, feather_m=0.20, rim_color=(0.18, 0.88, 1.0), rim_strength=2.2):
                if (vn := mat.node_tree.nodes.get("XRayEnable")) is not None:
                    for fk, ev in ((1, 0.0), (c0 - 1, 0.0), (c0, 1.0), (c1, 1.0), (c1 + 1, 0.0), (total_frames, 0.0)):
                        vn.outputs[0].default_value = ev; vn.outputs[0].keyframe_insert("default_value", frame=fk)
                    SA.set_fcurve_interp(mat.node_tree, interp="CONSTANT")
    return sedan

def _build_lab_hall(col: Any, mats: dict[str, Any], s1_root: Any) -> dict[str, Any]:
    """Enclosed IIHS concrete crash-test bay (`X:-5.5..5.5, Y:-6..6.5, Z:0..4.2`), trusses, grid & strobes."""
    m_wall = _fallback_mat(mats, "Lab_Hazard_Wall", (0.055, 0.062, 0.072, 1.0), rough=0.82)
    m_steel = _fallback_mat(mats, "Lab_Metal", (0.075, 0.082, 0.095, 1.0), rough=0.34, metal=0.88)
    m_ceil = _fallback_mat(mats, "Lab_Ceiling", (0.008, 0.0085, 0.010, 1.0), rough=0.78)
    m_led = _fallback_mat(mats, "LED_Troffer_5600K", (0.94, 0.98, 1.0, 1.0), rough=0.16, emit=11.5)
    m_amb = _fallback_mat(mats, "Lab_Amber_Beacon", (1.0, 0.44, 0.08, 1.0), rough=0.18, emit=12.0)
    m_wht = _fallback_mat(mats, "Track_Paint_White", (0.76, 0.78, 0.80, 1.0), rough=0.56)
    m_yel = _fallback_mat(mats, "Track_Paint_Yellow", (0.88, 0.58, 0.02, 1.0), rough=0.52)
    bm_g = bmesh.new(); bmesh.ops.create_grid(bm_g, x_segments=6, y_segments=6, size=6.6)
    ground = _bm_obj("CrashLab_Asphalt_Ground", bm_g, _fallback_mat(mats, "Asphalt_Track", (0.09, 0.10, 0.11, 1.0), rough=0.58), col, parent=s1_root, loc=(0.0, 0.25, 0.0))
    bm_w, bm_t, bm_yl, bm_wh = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for loc, dims in (((-5.62, 0.25, 2.10), (0.24, 12.74, 4.24)), ((5.62, 0.25, 2.10), (0.24, 12.74, 4.24)), ((0.0, -6.12, 2.10), (11.48, 0.24, 4.24)), ((0.0, 6.62, 2.10), (11.48, 0.24, 4.24))):
        _add_box(bm_w, loc, dims)
    walls = _bm_obj("IIHS_Lab_Walls", bm_w, m_wall, col, parent=s1_root, smooth=False)
    ceiling = _bm_obj("IIHS_Lab_Ceiling", _box_bm(11.48, 12.74, 0.18, bevel=0.0), m_ceil, col, parent=s1_root, loc=(0.0, 0.25, 4.29), smooth=False)
    for ty in (-4.5, -2.25, 0.0, 2.25, 4.5):
        _add_box(bm_t, (0.0, ty, 3.76), (11.0, 0.10, 0.10)); _add_box(bm_t, (0.0, ty, 4.14), (11.0, 0.10, 0.10))
        for vx in (-5.42, -2.70, 0.0, 2.70, 5.42): _add_box(bm_t, (vx, ty, 3.95), (0.07, 0.07, 0.38))
        for dx, ang in ((-4.05, 0.14), (-1.35, -0.14), (1.35, 0.14), (4.05, -0.14)): _add_box(bm_t, (dx, ty, 3.95), (2.74, 0.05, 0.05), (0.0, ang, 0.0))
    for px in (-2.70, 0.0, 2.70): _add_box(bm_t, (px, 0.25, 3.95), (0.08, 12.2, 0.08))
    for sx in (-5.42, 5.42):
        for cy in (-4.5, -1.5, 1.5, 4.5): _add_box(bm_t, (sx, cy, 2.08), (0.18, 0.22, 4.16))
    trusses = _bm_obj("IIHS_Roof_Trusses", bm_t, m_steel, col, parent=s1_root, smooth=False)
    for lx in (-1.35, 1.35): _add_box(bm_yl, (lx, 0.20, 0.003), (0.09, 11.2, 0.004))
    _add_box(bm_yl, (0.0, -3.85, 0.003), (0.06, 3.20, 0.004)); _add_box(bm_yl, (0.0, 4.30, 0.003), (0.06, 3.00, 0.004))
    for gy in (-4.5, -3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5, 4.5):
        _add_box(bm_wh, (0.0, gy, 0.003), (5.8, 0.055, 0.004))
        for tx in (-2.15, 2.15): _add_box(bm_wh, (tx, gy + 0.5, 0.003), (0.36, 0.04, 0.004))
    _bm_obj("CrashTrack_YellowLines", bm_yl, m_yel, col, parent=s1_root, smooth=False)
    _bm_obj("CrashTrack_WhiteGrid", bm_wh, m_wht, col, parent=s1_root, smooth=False)
    for idx, ty in enumerate((-3.0, -1.0, 1.0, 3.0)):
        _bm_obj(f"StrobeBank_Frame_{idx}", _box_bm(2.7, 0.58, 0.10, bevel=0.01), m_steel, col, parent=s1_root, loc=(0.0, ty, 3.64))
        _bm_obj(f"StrobeBank_Panel_{idx}", _box_bm(2.5, 0.44, 0.02, bevel=0.003), m_led, col, parent=s1_root, loc=(0.0, ty, 3.58))
    for idx, ay in enumerate((-2.20, 2.35)):
        _bm_obj(f"AmberWall_Sconce_{idx}", _box_bm(0.14, 0.42, 0.18, bevel=0.01), m_steel, col, parent=s1_root, loc=(5.40, ay, 2.62))
        _bm_obj(f"AmberWall_Lens_{idx}", _box_bm(0.04, 0.34, 0.10, bevel=0.003), m_amb, col, parent=s1_root, loc=(5.32, ay, 2.62))
    # Diegetic 3D Crash-Lab Brand Sign ("GOYAL S MO // CRASH LAB") on far east wall above hazard stripe
    _bm_obj("GoyalSMo_LabSign_Plate", _box_bm(0.06, 2.45, 0.36, bevel=0.012), m_steel, col, parent=s1_root, loc=(5.42, 0.05, 2.18))
    tc = bpy.data.curves.new("GoyalSMo_LabSign_TextCurve", "FONT")
    tc.body, tc.align_x, tc.align_y, tc.size, tc.extrude = "GOYAL S MO  //  CRASH LAB", "CENTER", "CENTER", 0.145, 0.008
    tc.materials.append(_fallback_mat(mats, "Brand_Lab_Text", (0.94, 0.96, 1.0, 1.0), rough=0.22, emit=1.6))
    tobj = bpy.data.objects.new("GoyalSMo_LabSign_Text", tc)
    tobj.parent, tobj.location, tobj.rotation_euler = s1_root, (5.38, 0.05, 2.18), (math.radians(90.0), 0.0, math.radians(-90.0))
    col.objects.link(tobj)
    return {"ground": ground, "walls": walls, "ceiling": ceiling, "trusses": trusses}

def _build_barrier_and_lamp(col: Any, mats: dict[str, Any], s1_root: Any) -> tuple[Any, Any]:
    """Load Poly Haven `concrete_road_barrier` (`Y=-2.65`) & `street_lamp_01` (scaled inside `4.2m` bay)."""
    try:
        barrier = cc0_assets.load_polyhaven_model(C.ASSET_IDS["polyhaven_barrier"], res="2k", root_name="PH_Concrete_Barrier", collection=col, target_max_dim_m=2.05, ground_z0=True)
        barrier.parent = s1_root; bpy.context.view_layer.update()
        if ms := [o for o in _descendants(barrier) if o.type == "MESH" and o.data is not None]:
            pts = _bbox_pts(ms)
            if (max(p.x for p in pts) - min(p.x for p in pts)) < (max(p.y for p in pts) - min(p.y for p in pts)): barrier.rotation_euler = (0.0, 0.0, math.radians(90.0))
        barrier.location = (0.14, -2.65, 0.0)
    except Exception as exc:
        print(f"[crash_env] Concrete barrier fallback ({exc})", flush=True)
        barrier = _bm_obj("Concrete_Barrier_Fallback", _box_bm(2.05, 0.62, 0.84, bevel=0.03), _fallback_mat(mats, "Concrete_Barrier", (0.42, 0.42, 0.40, 1.0), rough=0.84), col, parent=s1_root, loc=(0.14, -2.65, 0.42))
    try:
        lamp = cc0_assets.load_polyhaven_model(C.ASSET_IDS["polyhaven_lamp"], res="2k", root_name="PH_Street_Lamp", collection=col, target_max_dim_m=3.65, ground_z0=True)
        lamp.parent, lamp.location, lamp.rotation_euler = s1_root, (3.45, -2.25, 0.0), (0.0, 0.0, math.radians(-115.0))
    except Exception as exc:
        print(f"[crash_env] Street lamp fallback ({exc})", flush=True)
        lamp = _bm_obj("CrashLab_LampMast", _cone_bm(0.065, 0.042, 3.60, 16), _fallback_mat(mats, "Lab_Metal", (0.28, 0.30, 0.34, 1.0), rough=0.35, metal=0.88), col, parent=s1_root, loc=(3.45, -2.25, 1.80))
    return barrier, lamp

def _build_windshield_and_shards(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> tuple[Any, list[Any]]:
    """Voronoi shattered headlight glass (`f=85..300`) — fake floating flat windshield slab removed in V4."""
    m_glass = _fallback_mat(mats, "Windshield_Crack", (0.86, 0.93, 0.96, 1.0), rough=0.06, trans=0.92, ior=1.51)
    ws = None
    lens = _bm_obj("Headlight_Lens_Intact", _box_bm(0.22, 0.045, 0.10, bevel=0.004), m_glass, col, parent=s1_root, loc=(-0.62, -2.05, 0.68))
    bpy.context.view_layer.update(); f_hit = C.EV["bumper_impact"]
    shards = studio_physics.shatter_mesh_voronoi(lens, shard_count=26, bevel_width=0.0008, inner_material=m_glass, seed=42, collection=col, hide_original_at_frame=f_hit)
    SA.set_fcurve_interp(lens, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
    rng = random.Random(107)
    for sh in shards:
        sh.parent, p0 = s1_root, Vector(sh.location)
        vel, ang = Vector((rng.uniform(-0.85, -0.10), rng.uniform(-1.35, -0.35), rng.uniform(0.35, 1.55))), Vector((rng.uniform(-8.0, 8.0), rng.uniform(-8.0, 8.0), rng.uniform(-8.0, 8.0)))
        for f in (f_hit, f_hit + 12, f_hit + 35, f_hit + 75, f_hit + 135, C.BEATS["B1"][1]):
            t = (f - f_hit) / float(C.FPS) * 0.35
            sh.location, sh.rotation_euler = (p0.x + vel.x * t, p0.y + vel.y * t, max(0.02, p0.z + vel.z * t - 4.9 * t * t)), Euler((ang.x * t, ang.y * t, ang.z * t), "XYZ")
            sh.keyframe_insert(data_path="location", frame=f); sh.keyframe_insert(data_path="rotation_euler", frame=f)
        for dp in ("hide_viewport", "hide_render"): setattr(sh, dp, True); sh.keyframe_insert(data_path=dp, frame=C.BEATS["B1"][1] + 1); sh.keyframe_insert(data_path=dp, frame=total_frames)
        SA.set_fcurve_interp(sh, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
    return ws, shards

def _build_pretensioner_and_fiducials(col: Any, mats: dict[str, Any], s1_root: Any, total_frames: int) -> tuple[dict[str, Any], list[Any]]:
    """`0.012s` Seatbelt Pretensioner at `C.PRETENSIONER_POS` + yellow/black crash-test fiducials."""
    m_steel = _fallback_mat(mats, "Inflator_Steel", (0.58, 0.60, 0.64, 1.0), rough=0.22, metal=0.94)
    m_glow = _fallback_mat(mats, "Squib_Glow", (1.0, 0.36, 0.04, 1.0), rough=0.20, emit=14.0)
    m_fid = _fallback_mat(mats, "Crash_Fiducial", (0.95, 0.78, 0.05, 1.0), rough=0.42)
    p_root = bpy.data.objects.new("Pretensioner_Root", None); p_root.location, p_root.parent = C.PRETENSIONER_POS, s1_root; col.objects.link(p_root)
    bm_c = bmesh.new(); bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=0.018)
    housing = _bm_obj("Pretensioner_Housing", _cone_bm(0.024, 0.024, 0.14, 20), m_steel, col, parent=p_root)
    piston = _bm_obj("Pretensioner_Piston", _cone_bm(0.014, 0.014, 0.09, 16), m_steel, col, parent=p_root, loc=(0.0, 0.0, 0.03))
    charge = _bm_obj("Pretensioner_Charge", bm_c, m_glow, col, parent=p_root, loc=(0.0, 0.0, 0.055))
    f_fire = C.EV["pretensioner_fire"]
    for f, dz in ((1, 0.03), (f_fire - 1, 0.03), (f_fire + 10, -0.045), (total_frames, -0.045)): piston.location.z = dz; piston.keyframe_insert(data_path="location", index=2, frame=f)
    SA.keyframe_visibility(charge, [(f_fire, f_fire + 24)], total_frames=total_frames)
    for f, sc in ((f_fire, 0.4), (f_fire + 5, 1.45), (f_fire + 24, 0.25)): charge.scale = (sc, sc, sc); charge.keyframe_insert(data_path="scale", frame=f)
    fiducials = []
    for nm, loc, rot in (("Fiducial_Barrier", (0.52, -2.33, 0.56), (math.radians(90.0), 0.0, 0.0)),
                         ("Fiducial_Barrier_L", (-0.64, -2.33, 0.56), (math.radians(90.0), 0.0, 0.0))):
        fobj = _bm_obj(nm, _cone_bm(0.055, 0.055, 0.004, 24), m_fid, col, parent=s1_root, loc=loc); fobj.rotation_euler = rot; fiducials.append(fobj)
    return {"root": p_root, "housing": housing, "piston": piston, "charge": charge}, fiducials

def _build_stage2_chamber(col: Any, mats: dict[str, Any], s2_root: Any, total_frames: int) -> tuple[Any, Any, list[Any]]:
    """Stage 2 `(40,0,0)` machined dark brushed steel test bench (`Z=0.904`) + cool-teal rim & combustion bounce."""
    m_bg = _fallback_mat(mats, "Stage2_Backdrop", (0.014, 0.018, 0.028, 1.0), rough=0.34, metal=0.52)
    m_bench = _fallback_mat(mats, "Lab_Metal", (0.085, 0.095, 0.11, 1.0), rough=0.28, metal=0.90)
    m_bolt = _fallback_mat(mats, "Canister_Steel", (0.56, 0.59, 0.63, 1.0), rough=0.20, metal=0.95)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=2.40)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    backdrop = _bm_obj("Stage2_ModeD_Chamber", bm, m_bg, col, parent=s2_root, loc=(0.0, 0.0, 1.00), recalc_normals=False)
    bench = _bm_obj("Stage2_Steel_TestBench", _box_bm(2.40, 1.90, 0.06, bevel=0.004), m_bench, col, parent=s2_root, loc=(0.0, 0.0, 0.874))
    bm_tr = bmesh.new()
    for ry in (-0.32, -0.18, 0.18, 0.32): _add_box(bm_tr, (0.0, ry, 0.9055), (1.80, 0.018, 0.003))
    _bm_obj("Stage2_Bench_TSlots", bm_tr, m_bench, col, parent=s2_root, smooth=False)
    _bm_obj("Stage2_Fixture_Collar", _cone_bm(0.152, 0.146, 0.006, 48), m_bolt, col, parent=s2_root, loc=(0.0, 0.0, 0.907))
    for i in range(4):
        a = (i + 0.5) * math.pi * 0.5
        _bm_obj(f"Stage2_Fixture_Bolt_{i}", _cone_bm(0.009, 0.009, 0.008, 6), m_bolt, col, parent=s2_root, loc=(0.134 * math.cos(a), 0.134 * math.sin(a), 0.912), smooth=False)
    c_loc = (0.0, 0.0, 1.00)
    l_rim = _area_light("Light_S2_TealRim", (0.45, 0.35, 1.25), c_loc, (0.45, 0.85, 1.0), 0.0, 0.48, 0.32, col, s2_root)
    l_key = _area_light("Light_S2_CoolKey_6500K", (-0.56, -0.52, 1.50), c_loc, (0.84, 0.92, 1.0), 0.0, 0.62, 0.42, col, s2_root)
    l_cmb = _area_light("Light_S2_CombustBounce", (0.0, -0.25, 1.05), c_loc, (1.0, 0.42, 0.10), 0.0, 0.24, 0.18, col, s2_root)
    l_cyn = _area_light("Light_S2_CyanSurge", (0.0, -0.20, 0.96), (0.0, 0.0, 1.03), (0.30, 0.88, 1.0), 0.0, 0.32, 0.24, col, s2_root)
    _key_stage_energy(l_rim, 0.0, 18.0, total_frames); _key_stage_energy(l_key, 0.0, 11.0, total_frames)
    b1e, b2s, b3e, b4s = C.BEATS["B1"][1], C.BEATS["B2"][0], C.BEATS["B3"][1], C.BEATS["B4"][0]
    f_sq, f_pb, f_n2 = C.EV["squib_spark"], C.EV["rehook_pellet_burn"], C.EV["nitrogen_surge"]
    _key_energy(l_cmb, ((1, 0.0), (b1e, 0.0), (f_sq - 1, 0.0), (f_sq + 15, 11.0), (f_pb, 14.0), (f_n2 + 80, 14.0), (b3e, 5.0), (b4s, 0.0), (total_frames, 0.0)), (1, b1e, b3e, b4s, total_frames))
    _key_energy(l_cyn, ((1, 0.0), (b1e, 0.0), (b2s, 1.5), (f_n2 - 2, 1.5), (f_n2 + 8, 10.0), (b3e, 8.0), (b4s, 0.0), (total_frames, 0.0)), (1, b1e, b2s, b3e, b4s, total_frames))
    return backdrop, bench, [l_rim, l_key, l_cmb, l_cyn]

def build_environment(col: Any, mats: dict[str, Any], roots: dict[str, Any], total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Assemble Enclosed IIHS Crash-Test Lab + Open-Cutaway Volvo S90 + Stage 2 Engineering Test Bench."""
    s1, s2 = roots["stage1"], roots["stage2"]
    world, hall = _apply_hdri_and_keyframe(total_frames), _build_lab_hall(col, mats, s1)
    s1_lights = [
        _area_light("Light_S1_StrobeBank_Front", (0.0, -1.65, 3.45), (0.0, -1.55, 0.75), (0.90, 0.96, 1.0), 420.0, 2.6, 1.1, col, s1),
        _area_light("Light_S1_StrobeBank_Mid", (-0.25, 0.25, 3.45), (-0.35, 0.15, 1.05), (0.90, 0.96, 1.0), 460.0, 2.6, 1.1, col, s1),
        _area_light("Light_S1_CockpitKey", (-1.65, -0.35, 1.48), (-0.38, 0.12, 1.14), (1.0, 0.96, 0.91), 180.0, 0.75, 0.55, col, s1),
        _area_light("Light_S1_CockpitRim", (1.35, 1.15, 1.85), (-0.38, 0.10, 1.12), (0.68, 0.88, 1.0), 240.0, 1.2, 0.65, col, s1),
        _area_light("Light_S1_DashBounce", (-0.38, -0.45, 0.95), (-0.38, 0.22, 1.16), (1.0, 0.62, 0.26), 18.0, 0.42, 0.18, col, s1),
        _area_light("Light_S1_AmberWall_Front", (3.90, -2.20, 2.55), (5.45, -1.20, 1.10), (1.0, 0.52, 0.12), 420.0, 1.1, 0.65, col, s1),
        _area_light("Light_S1_AmberWall_Rear", (3.90, 2.35, 2.55), (5.45, 1.60, 1.10), (1.0, 0.52, 0.12), 380.0, 1.1, 0.65, col, s1),
        _area_light("Light_S1_BumperAccent", (-1.65, -3.15, 1.85), C.BUMPER_MEMS, (0.95, 0.97, 1.0), 210.0, 1.1, 0.65, col, s1),
    ]
    for lo in s1_lights:
        _key_stage_energy(lo, float(lo.data.energy), 0.0, total_frames)
    # Optical cyan-white rewind strobe pulse at EV["rewind_flash"] (replaces deleted hula-hoop!)
    fr = C.EV["rewind_flash"]
    l_rew = _area_light("Light_S1_RewindStrobe", (-1.10, -0.10, 1.85), (-0.38, 0.02, 1.07), (0.65, 0.94, 1.0), 0.0, 1.4, 0.9, col, s1)
    _key_energy(l_rew, ((1, 0.0), (fr - 7, 0.0), (fr, 520.0), (fr + 7, 0.0), (total_frames, 0.0)), (1, fr - 7, fr + 7, total_frames))
    s1_lights.append(l_rew)
    sedan, (barrier, lamp) = _build_sedan(col, mats, s1, total_frames), _build_barrier_and_lamp(col, mats, s1)
    (windshield, shards), (pretensioner, fiducials) = _build_windshield_and_shards(col, mats, s1, total_frames), _build_pretensioner_and_fiducials(col, mats, s1, total_frames)
    s2_backdrop, s2_bench, s2_lights = _build_stage2_chamber(col, mats, s2, total_frames)
    return {"world": world, "ground": hall["ground"], "lab_hall": hall, "sedan_root": sedan, "barrier_root": barrier, "lamp_root": lamp,
            "windshield": windshield, "headlight_shards": shards, "pretensioner": pretensioner, "fiducials": fiducials,
            "stage1_lights": s1_lights, "stage2_lights": s2_lights, "stage2_backdrop": s2_backdrop, "stage2_bench": s2_bench}
