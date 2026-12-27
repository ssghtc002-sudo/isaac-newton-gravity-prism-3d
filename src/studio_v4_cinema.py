"""studio_v4_cinema.py — V4 Phantom-Flex Cinema, Optical Shimmer, Bounded Volumetrics & High-Fidelity Render Engine (Blender 5.3.0)."""
from __future__ import annotations

import math, random
from typing import Any
import bmesh, bpy
from mathutils import Euler, Matrix, Vector
import studio_animation as SA, studio_cinema_lookdev as V3LOOK, studio_compositor as SCOMP

_REWIND_TOKENS = ("rewindring", "rewindhoop", "rewindcyan", "rewindchevron", "rewindhalo", "rewindarc", "rewindstreak")
_SHOCK_TOKENS = ("shockring", "shock_ring", "shockwave_ring")
_FG_SLABS: dict[str, list[tuple[float, float, float, float, float]]] = {
    "bench_edge": [(-1.22, -0.76, -1.24, -0.78, 0.045)], "door_jamb": [(-1.24, -0.80, -1.16, 1.16, 0.055)],
    "pillar": [(-1.24, -0.80, -1.16, 1.16, 0.065)], "right_frame": [(0.80, 1.24, -1.16, 1.16, 0.055)],
    "shelf_edge": [(0.80, 1.24, -1.16, 1.16, 0.045)], "overhang": [(-1.20, 1.20, 0.86, 1.24, 0.055)],
    "dual_corners": [(-1.22, -0.76, -1.24, -0.78, 0.045), (0.78, 1.22, 0.84, 1.24, 0.045)],
}


def _norm_key(name: str) -> str: return name.lower().replace("-", "").replace(" ", "")

def _is_cyan_rgba(col: Any) -> bool:
    try: r, g, b = float(col[0]), float(col[1]), float(col[2])
    except Exception: return False
    return b >= 0.55 and g >= 0.40 and r <= 0.45 and (b - r) >= 0.25

def _new_mat(name: str) -> tuple[Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt

def _bm_to_obj(name: str, bm: Any, mat: Any, col: Any) -> Any:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    return ob

def _sv(nt: Any, dst: Any, src: Any) -> None:
    if hasattr(src, "node"): nt.links.new(src, dst)
    else: dst.default_value = float(src)

def _math(nt: Any, op: str, a: Any, b: Any | None = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp; _sv(nt, nd.inputs[0], a)
    if b is not None: _sv(nt, nd.inputs[1], b)
    return nd.outputs["Value"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = interp, True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    _sv(nt, nd.inputs["Value"], val); return nd.outputs["Result"]

def _mix_sh(nt: Any, fac: Any, s1: Any, s2: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMixShader"); _sv(nt, nd.inputs["Fac"], fac)
    nt.links.new(s1, nd.inputs[1]); nt.links.new(s2, nd.inputs[2]); return nd.outputs["Shader"]


def _has_cyan_emission(mat: Any) -> bool:
    """Return True if material emits bright cartoon cyan via Emission or Principled BSDF."""
    if not mat or not mat.use_nodes or not mat.node_tree: return False
    for node in mat.node_tree.nodes:
        if node.type == "EMISSION":
            c_in, s_in = node.inputs["Color"], node.inputs["Strength"]
            if not (s_in.is_linked or float(s_in.default_value) > 0.35): continue
            if not c_in.is_linked and _is_cyan_rgba(c_in.default_value): return True
            if c_in.is_linked:
                src = c_in.links[0].from_node
                if src.type == "MIX" and getattr(src, "data_type", "") == "RGBA" and (_is_cyan_rgba(src.inputs[6].default_value) or _is_cyan_rgba(src.inputs[7].default_value)): return True
        elif node.type == "BSDF_PRINCIPLED" and "Emission Color" in node.inputs and "Emission Strength" in node.inputs:
            es = node.inputs["Emission Strength"]
            if (es.is_linked or float(es.default_value) > 0.35) and _is_cyan_rgba(node.inputs["Emission Color"].default_value): return True
    return False


def _find_animated_value_node(nt: Any) -> Any | None:
    """Preserve any keyframed ShaderNodeValue fade envelope across Blender 5.3 Slotted Actions."""
    ad = getattr(nt, "animation_data", None)
    if ad is None or ad.action is None: return None
    paths = [getattr(fc, "data_path", "") for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))]
    return next((n for n in nt.nodes if n.bl_idname == "ShaderNodeValue" and any(f'nodes["{n.name}"]' in dp for dp in paths)), None)


def _build_optical_shimmer_nodes(mat: Any, ref_obj: Any = None) -> None:
    """Build ultra-subtle Phantom-Flex heat-shimmer / Mach compression wave (IOR 1.018, alpha <= 0.09, zero cyan)."""
    mat.use_nodes = True; nt = mat.node_tree
    fade_node = _find_animated_value_node(nt); fade_name = fade_node.name if fade_node is not None else ""
    for node in list(nt.nodes):
        if node.name != fade_name: nt.nodes.remove(node)
    fade_node = nt.nodes.get(fade_name) if fade_name else None
    out, tr, gl, em = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlass", "ShaderNodeEmission"))
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.99, 0.985, 0.975, 1.0), 0.035, 1.018
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.96, 0.90, 1.0), 0.32
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    if ref_obj is not None: tc.object = ref_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 20.0, 4.0, 0.55
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.055, 0.0015
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], gl.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.name, lw.inputs["Blend"].default_value = "V4_OpticalShimmer", 0.26
    glint_fac = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Fresnel"], 1e-4), 3.0, clamp=True), 0.16, clamp=True)
    body_sh = _mix_sh(nt, glint_fac, gl.outputs["BSDF"], em.outputs["Emission"])
    fres = _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.6, clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.58, 1.0), clamp=True), 0.085, clamp=True)
    if fade_node is not None: alpha = _math(nt, "MULTIPLY", alpha, fade_node.outputs[0], clamp=True)
    lp = nt.nodes.new("ShaderNodeLightPath"); lp.name = "V3_RewindFresnel"
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], _mix_sh(nt, alpha, tr.outputs["BSDF"], body_sh), tr.outputs["BSDF"]), out.inputs["Surface"])


def replace_cyan_rewind_rings_with_optical_shimmer(scene: Any) -> dict[str, Any]:
    """Convert cartoon cyan rewind rings/hoops and cyan shock rings into Phantom-Flex optical heat-shimmer waves."""
    targets: dict[str, tuple[Any, Any]] = {}; touched_objs: list[str] = []
    for obj in (list(scene.objects) if scene is not None else list(bpy.data.objects)):
        if obj.type != "MESH" or not obj.data: continue
        ok = _norm_key(obj.name)
        is_rw = any(t in ok for t in _REWIND_TOKENS) or ("rewind" in ok and any(k in ok for k in ("ring", "hoop", "arc", "halo")))
        is_sh = any(t in ok for t in _SHOCK_TOKENS)
        if not (is_rw or is_sh): continue
        matched = False
        for mat in obj.data.materials:
            if mat is not None and (is_rw or _has_cyan_emission(mat)): targets.setdefault(mat.name, (mat, obj)); matched = True
        if matched: obj.visible_shadow = False; touched_objs.append(obj.name)
    for mat in bpy.data.materials:
        if mat.name in targets: continue
        mk = _norm_key(mat.name)
        is_rw = any(t in mk for t in _REWIND_TOKENS) or ("rewind" in mk and any(k in mk for k in ("ring", "hoop", "arc", "halo")))
        if is_rw or (any(t in mk for t in _SHOCK_TOKENS) and _has_cyan_emission(mat)): targets[mat.name] = (mat, None)
    for mat, ref_obj in targets.values(): _build_optical_shimmer_nodes(mat, ref_obj=ref_obj)
    return {"materials_replaced": list(targets.keys()), "objects_touched": touched_objs, "count": len(targets)}


def _sample_camera_positions(scene: Any) -> list[Vector]:
    """Collect static + animated camera positions across timeline without mutating frame_current."""
    cam = getattr(scene, "camera", None)
    if cam is None: return []
    pts = [cam.matrix_world.translation.copy()]; ad = getattr(cam, "animation_data", None)
    if ad and ad.action:
        lfc = {fc.array_index: fc for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if getattr(fc, "data_path", "") == "location"}
        if len(lfc) == 3:
            f0, f1 = int(scene.frame_start), max(int(scene.frame_start) + 1, int(scene.frame_end))
            pts.extend(Vector((lfc[0].evaluate(fr), lfc[1].evaluate(fr), lfc[2].evaluate(fr))) for fr in (f0 + (f1 - f0) * (i / 24.0) for i in range(25)))
    return pts


def add_atmospheric_dust_motes(
    scene: Any, center: tuple[float, float, float], bounds: tuple[float, float, float] = (1.4, 1.4, 1.0),
    count: int = 90, seed: int = 42, color: tuple[float, float, float] = (1.0, 0.94, 0.84),
    emission: float = 0.8, col: Any = None, total_frames: int | None = None,
) -> dict[str, Any]:
    """Spawn 3 lightweight merged loop-periodic 3D dust-mote strata (0.6-2.2mm specks; >=0.25m clear of camera)."""
    target_col, rng = col or scene.collection, random.Random(int(seed))
    ctr, bnd, cam_pts = Vector(center), Vector(bounds), _sample_camera_positions(scene)
    max_drift, min_safe = 0.032, 0.297
    root = bpy.data.objects.new(f"V4_DustMotes_Root_{int(seed)}", None)
    root.empty_display_type, root.empty_display_size, root.location = "PLAIN_AXES", 0.08, ctr
    target_col.objects.link(root)

    mat, nt = _new_mat(f"Mat_V4_DustMotes_{int(seed)}")
    out, bsdf, em, tr, lp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*color[:3], 1.0), 0.68
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = 0.22
    tc, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
    tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = root, 14.0, 3.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); em.inputs["Color"].default_value = (*color[:3], 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.35, 1.15), float(emission)), em.inputs["Strength"])
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], _mix_sh(nt, 0.42, bsdf.outputs["BSDF"], em.outputs["Emission"]), tr.outputs["BSDF"]), out.inputs["Surface"])

    bms, placed, min_clear = [bmesh.new() for _ in range(3)], 0, 999.0
    for idx in range(max(1, int(count))):
        rel = None
        for _ in range(28):
            cand = Vector((rng.uniform(-0.5, 0.5) * bnd.x, rng.uniform(-0.5, 0.5) * bnd.y, rng.uniform(-0.5, 0.5) * bnd.z))
            d_cam = min(((ctr + cand - cp).length for cp in cam_pts), default=999.0)
            if d_cam >= min_safe: rel, min_clear = cand, min(min_clear, d_cam - max_drift); break
        if rel is None: continue
        ret = bmesh.ops.create_icosphere(bms[idx % 3], subdivisions=1, radius=rng.uniform(0.00030, 0.00110))
        rot_m = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ").to_matrix()
        sx, sy, sz = 1.0, rng.uniform(0.55, 0.92), rng.uniform(0.32, 0.72)
        for v in ret["verts"]:
            v.co = (rot_m @ Vector((v.co.x * sx * rng.uniform(0.75, 1.25), v.co.y * sy * rng.uniform(0.75, 1.25), v.co.z * sz * rng.uniform(0.75, 1.25)))) + rel
        placed += 1

    f0, f1 = int(scene.frame_start), max(int(scene.frame_start) + 1, int(scene.frame_end))
    span = max(1, int(total_frames) if total_frames else (f1 - f0 + 1))
    kfs, layers = sorted(set(range(f0, f1 + 1, max(12, span // 24))) | {f0, f1}), []
    for li, bm in enumerate(bms):
        ob = _bm_to_obj(f"V4_DustMotes_{int(seed)}_L{li}", bm, mat, target_col)
        ob.parent, ob.visible_shadow, ob.visible_diffuse = root, False, False
        ph = 2.1 * li + 0.37 * int(seed)
        for fr in kfs:
            tau = 2.0 * math.pi * (fr - 1) / float(span)
            ob.location = Vector((0.018 * math.sin(tau + ph) + 0.008 * math.cos(2.0 * tau + 1.3 * ph), 0.015 * math.cos(tau + 0.7 * ph) + 0.007 * math.sin(2.0 * tau + ph), 0.014 * math.sin(tau + 1.7 * ph) + 0.005 * math.cos(3.0 * tau + 0.4 * ph)))
            ob.rotation_euler = Euler((0.03 * math.sin(tau + ph), 0.02 * math.cos(tau + ph), 0.04 * math.sin(2.0 * tau + ph)), "XYZ")
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); layers.append(ob)
    return {"root": root, "layers": layers, "count": placed, "material": mat, "min_cam_clearance_m": round(min_clear, 4)}


add_ambient_floating_dust = add_atmospheric_dust_motes


def add_bounded_light_shaft_volume(
    scene: Any, name: str, location: tuple[float, float, float], scale: tuple[float, float, float],
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0), density: float = 0.008,
    color: tuple[float, float, float] = (1.0, 0.94, 0.86), anisotropy: float = 0.72,
    col: Any = None, beam_light_names: set[str] | list[str] | tuple[str, ...] | None = None,
) -> Any:
    """Create a bounded soft-feathered Principled Volume box with Blender 5.3 biased volume lock & light scatter gating."""
    target_col = col or scene.collection
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    mat, nt = _new_mat(f"Mat_{name}")
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    ob = _bm_to_obj(name, bm, mat, target_col)
    ob.location, ob.scale, ob.rotation_euler, ob.display_type = Vector(location), Vector(scale), Euler(rotation, "XYZ"), "WIRE"
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    ob.visible_camera = ob.visible_transmission = True
    out, pv = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value, pv.inputs["Anisotropy"].default_value, pv.inputs["Emission Strength"].default_value = (*color[:3], 1.0), float(anisotropy), 0.0
    tc, v_sc, v_len, ns = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise"))
    tc.object, v_sc.operation, v_sc.inputs["Scale"].default_value, v_len.operation = ob, "SCALE", 2.0, "LENGTH"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 2.0, 3.0, 0.55
    nt.links.new(tc.outputs["Object"], v_sc.inputs[0]); nt.links.new(v_sc.outputs["Vector"], v_len.inputs[0]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    falloff = _math(nt, "SUBTRACT", 1.0, _mr(nt, v_len.outputs["Value"], 0.18, 0.95, 0.0, 1.0, interp="SMOOTHERSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", falloff, _mr(nt, ns.outputs["Fac"], 0.25, 0.78, 0.65, 1.15)), float(density)), pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    c = scene.cycles
    if hasattr(c, "volume_biased"): c.volume_biased = True
    c.volume_step_rate, c.volume_max_steps, c.volume_bounces = 2.2, 64, 0
    lights = [lo for lo in scene.objects if lo.type == "LIGHT"]
    if beam_light_names is not None:
        allowed = set(beam_light_names)
    else:
        non_b = ("fill", "rim", "bounce", "eye", "catch", "accent", "spec", "muzzle", "v3_cinema", "v4_rembrandt")
        b_tok = ("sun", "spot", "beam", "shaft", "moon", "window", "pendant", "lamp", "gobo")
        allowed = {lo.name for lo in lights if not any(k in lo.name.lower() for k in non_b) and (lo.data.type in ("SUN", "SPOT") or any(k in lo.name.lower() for k in b_tok))}
        if not allowed and lights: allowed = {max(lights, key=lambda o: float(getattr(o.data, "energy", 0.0))).name}
    for lo in lights:
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = lo.name in allowed
    return ob


def add_foreground_depth_frame(
    cam_obj: Any, col: Any = None, name: str = "V5_FG_BokehFrame", side: str = "left", dist: float = 0.42,
    mat: Any = None, active_ranges: list[tuple[int, int]] | None = None,
    prop_type: str | None = None, color: tuple[float, float, float] = (0.04, 0.035, 0.03),
) -> Any:
    """Create a camera-parented beveled bokeh frame (|NDC X| >= 0.78, visible_shadow=False, CONSTANT active_ranges hide)."""
    scene = bpy.context.scene
    if isinstance(cam_obj, bpy.types.Scene):  # Backwards-compat: (scene, cam_obj, prop_type=...)
        scene, cam_obj, col = cam_obj, col, None
        if isinstance(name, str) and name in _FG_SLABS: prop_type, name = name, f"V5_FG_{name}"
    target_col, cd = col or scene.collection, cam_obj.data
    rx, ry = max(1, int(scene.render.resolution_x)), max(1, int(scene.render.resolution_y))
    aspect, lens = rx / float(ry), max(10.0, float(cd.lens))
    if cd.sensor_fit == "VERTICAL" or (cd.sensor_fit == "AUTO" and ry > rx):
        hsy = float(cd.sensor_height if cd.sensor_fit == "VERTICAL" else cd.sensor_width) * 0.5; hsx = hsy * aspect
    else:
        hsx = float(cd.sensor_width) * 0.5; hsy = hsx / aspect
    d = max(0.24, float(dist)); hw, hh = d * (hsx / lens), d * (hsy / lens)
    slab_key = prop_type or {"left": "door_jamb", "right": "right_frame", "top": "overhang", "bottom_left": "bench_edge", "dual": "dual_corners"}.get(str(side).lower(), str(side))
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    nt = bsdf = None
    if mat is None:
        mat, nt = _new_mat(f"Mat_{name}")
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*color[:3], 1.0), 0.54
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.24
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bm = bmesh.new()
    for nx0, nx1, ny0, ny1, dz in _FG_SLABS.get(slab_key, _FG_SLABS["door_jamb"]):
        xf = Matrix.Translation((0.5 * (nx0 + nx1) * hw, 0.5 * (ny0 + ny1) * hh, -d)) @ Matrix.Diagonal((abs(nx1 - nx0) * hw, abs(ny1 - ny0) * hh, dz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=2, affect="EDGES")
    for f in bm.faces: f.smooth = True
    ob = _bm_to_obj(name, bm, mat, target_col)
    ob.parent, ob.matrix_parent_inverse = cam_obj, Matrix.Identity(4)
    ob.location, ob.rotation_euler, ob.scale = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    if nt is not None and bsdf is not None:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = ob, 34.0, 5.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.0015
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if active_ranges is not None:
        f_start = int(scene.frame_start)
        ob.hide_viewport = ob.hide_render = True
        ob.keyframe_insert("hide_viewport", frame=f_start); ob.keyframe_insert("hide_render", frame=f_start)
        for rf0, rf1 in sorted(active_ranges):
            ob.hide_viewport = ob.hide_render = False
            ob.keyframe_insert("hide_viewport", frame=int(rf0)); ob.keyframe_insert("hide_render", frame=int(rf0))
            ob.hide_viewport = ob.hide_render = True
            ob.keyframe_insert("hide_viewport", frame=int(rf1) + 1); ob.keyframe_insert("hide_render", frame=int(rf1) + 1)
        SA.set_fcurve_interp(ob, "CONSTANT")
    return ob


def apply_cycles53_optix_lock(scene: Any, spp: int = 36, native_720: bool = False) -> Any:
    """Apply V5 Blender 5.3 Cycles OptiX speed, anti-boil, OIDN HIGH, biased volume & curve-thickness lock."""
    scene.render.engine, scene.render.use_persistent_data = "CYCLES", True
    if native_720:
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 720, 1280, 100
    c = scene.cycles
    c.device, c.samples, c.use_animated_seed, c.use_adaptive_sampling = "GPU", max(1, int(spp)), True, True
    c.adaptive_threshold, c.adaptive_min_samples = 0.015, max(8, int(spp) // 4)
    if hasattr(c, "use_light_tree"): c.use_light_tree = True
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    if hasattr(c, "denoising_input_passes"): c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(c, "denoising_quality"): c.denoising_quality = "HIGH"
    if hasattr(c, "denoising_use_gpu"): c.denoising_use_gpu = True
    c.blur_glossy, c.sample_clamp_direct, c.sample_clamp_indirect = 0.75, 12.0, 8.0
    if hasattr(c, "volume_biased"): c.volume_biased = True
    c.volume_step_rate, c.volume_max_steps, c.volume_bounces = 2.2, 64, 0
    c.transparent_max_bounces = max(28, int(getattr(c, "transparent_max_bounces", 28)))
    c.transmission_bounces, c.glossy_bounces = 8, 5
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", 1.30
    if hasattr(scene, "cycles_curves"): scene.cycles_curves.shape = "THICK"
    return c


def apply_v4_cinema_polish(
    scene: Any, preset: str = "study_noir", samples: int = 40, adaptive_threshold: float = 0.015, **v3_kwargs: Any,
) -> dict[str, Any]:
    """Master V5-upgraded Phantom-Flex polish: Cycles 5.3 OptiX lock, V5 AgX compositor (no overwrite), Kelvin rims & shimmer."""
    shimmer, was_locked = replace_cyan_rewind_rings_with_optical_shimmer(scene), bool(scene.get("_v5_comp_locked"))
    scene["_v5_comp_locked"] = True
    v3_res = getattr(V3LOOK, "apply_v3_hollywood_lookdev", V3LOOK.apply_v3_cinema_lookdev)(scene, preset=preset, **v3_kwargs)
    c = apply_cycles53_optix_lock(scene, spp=int(samples), native_720=False)
    c.adaptive_threshold, c.max_bounces, c.diffuse_bounces = float(adaptive_threshold), 10, 4
    cfg = V3LOOK._PRESETS.get(preset, V3LOOK._PRESETS["study_noir"])
    if not was_locked:
        SCOMP.setup_agx_compositor(
            scene=scene, mode="cinema", look=str(cfg.get("look", "AgX - Punchy")),
            glare_threshold=max(1.42, float(cfg["glare_thr"])), glare_size=0.58, glare_strength=min(0.24, float(cfg["glare_str"])),
            dispersion=0.0, vignette_factor=min(0.18, max(0.12, float(cfg["vig"]) * 0.85)),
            shadow_lift_rgba=cfg["lift"], highlight_gain_rgba=cfg["gain"],
        )
    bounces = (int(c.max_bounces), int(c.diffuse_bounces), int(c.glossy_bounces), int(c.transmission_bounces), int(c.volume_bounces), int(c.transparent_max_bounces))
    return {"preset": preset, "samples": int(c.samples), "adaptive_threshold": float(c.adaptive_threshold), "bounces": bounces, "v3": v3_res, "shimmer": shimmer}
