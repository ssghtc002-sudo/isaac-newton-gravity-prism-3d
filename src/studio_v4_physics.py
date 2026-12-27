"""studio_v4_physics.py — V4 Shared Bullet RigidBody, Voronoi Shatter, Soft Bulge & Volumetric FX Engine.

Crash-proof Blender 5.3.0 wrapper over `studio_physics.py` & `studio_animation.py` for Bullet-vs-X episodes.
Lazy-imports `bpy`/`bmesh`/`mathutils` so pure-Python contracts and linters can import this module cleanly.
"""
from __future__ import annotations

import inspect, math, random
from typing import Any, Sequence

Vec3 = tuple[float, float, float]


def _mod(name: str) -> Any:
    try: return __import__(name)
    except ImportError: return getattr(__import__(f"src.{name}", fromlist=[name]), name)

def _vec3(v: Sequence[float], fallback: Vec3 = (1.0, 0.0, 0.0)) -> Any:
    from mathutils import Vector  # type: ignore[import-not-found]
    vec = Vector((float(v[0]), float(v[1]), float(v[2])))
    return vec if vec.length > 1e-8 else Vector(fallback)

def _ortho(direction: Sequence[float]) -> tuple[Any, Any, Any]:
    from mathutils import Vector  # type: ignore[import-not-found]
    d = _vec3(direction).normalized()
    u = d.cross(Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    return d, u, d.cross(u).normalized()

def _ensure_linked(obj: Any, col: Any = None) -> Any:
    import bpy  # type: ignore[import-not-found]
    target = col or bpy.context.scene.collection
    if obj.name not in bpy.context.scene.objects:
        if obj.name not in target.objects: target.objects.link(obj)
        if target != bpy.context.scene.collection and target.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(target)
    return target

def _set_vis_window(obj: Any, f_start: int, f_end: int | None = None) -> None:
    import bpy  # type: ignore[import-not-found]
    f0 = max(1, int(f_start))
    tf = max(int(bpy.context.scene.frame_end or 1500), (int(f_end) + 1) if f_end is not None else (f0 + 1))
    _mod("studio_animation").keyframe_visibility(obj, [(f0, tf if f_end is None else max(f0, int(f_end)))], total_frames=tf)

def _safe_add_rb(obj: Any, body_type: str = "ACTIVE", mass: float = 1.0, shape: str = "CONVEX_HULL",
                 friction: float = 0.60, restitution: float = 0.22, margin: float = 0.001,
                 kin_until: int | None = None, col: Any = None) -> Any:
    import bpy  # type: ignore[import-not-found]
    _ensure_linked(obj, col); prev_vp = bool(obj.hide_viewport)
    obj.hide_viewport = False; bpy.context.view_layer.update()
    rb = _mod("studio_physics").add_rigidbody(
        obj, body_type=body_type, mass=max(1e-4, float(mass)), shape=shape,
        friction=float(friction), restitution=float(restitution), collision_margin=float(margin), kinematic_until_frame=kin_until,
    )
    if shape == "MESH" and hasattr(rb, "mesh_source"): rb.mesh_source = "FINAL"
    rb.linear_damping, rb.angular_damping = 0.04, 0.08
    if kin_until is not None and body_type == "ACTIVE":
        _mod("studio_animation").set_fcurve_interp(obj, interp="CONSTANT", data_paths=("rigid_body.kinematic",))
    obj.hide_viewport = prev_vp
    return rb

def _apply_kinematic_launch(obj: Any, loc0: Any, rot0: Any, vel: Any, ang_v: Any, fire_frame: int, fps: float = 60.0) -> None:
    from mathutils import Euler  # type: ignore[import-not-found]
    dt, f1 = 1.0 / max(1.0, float(fps)), max(1, int(fire_frame) - 1)
    f0 = max(1, f1 - 1); obj.rotation_mode = "XYZ"
    for fr in (sorted({1, f0}) if f1 > f0 else [1]):
        obj.location, obj.rotation_euler = loc0, Euler((rot0.x, rot0.y, rot0.z), "XYZ")
        obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("rotation_euler", frame=fr)
    if f1 > f0:
        obj.location = loc0 + vel * dt
        obj.rotation_euler = Euler((rot0.x + ang_v.x * dt, rot0.y + ang_v.y * dt, rot0.z + ang_v.z * dt), "XYZ")
        obj.keyframe_insert("location", frame=f1); obj.keyframe_insert("rotation_euler", frame=f1)
    _mod("studio_animation").set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler"))

def _finish_mesh(name: str, bm: Any, mat: Any = None) -> Any:
    import bpy  # type: ignore[import-not-found]
    for f in bm.faces: f.smooth = True
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh

def _node_math(nt: Any, op: str, a: Any, b: Any) -> Any:
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    nt.links.new(a, n.inputs[0]); nt.links.new(b, n.inputs[1]); return n.outputs["Value"]

def _node_map(nt: Any, src: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(src, mr.inputs["Value"]); return mr.outputs["Result"]


def ensure_passive_collider(obj: Any, friction: float = 0.65, restitution: float = 0.20, shape: str = "BOX") -> Any:
    """Safely attach a `PASSIVE` Bullet RigidBody to tables, floors, lanes, stands, or Empty hierarchies."""
    if obj is None: return None
    if obj.type == "MESH":
        return _safe_add_rb(obj, "PASSIVE", 1.0, shape, friction, restitution, margin=0.002)
    rbs = [ensure_passive_collider(c, friction, restitution, shape) for c in getattr(obj, "children_recursive", ()) if c.type == "MESH"]
    return rbs[0] if rbs else None


def spawn_voronoi_impact_burst(
    target_obj: Any, impact_pos: Sequence[float], impact_dir: Sequence[float], fire_frame: int,
    shard_count: int = 26, speed: float = 4.2, spread: float = 0.55, inner_mat: Any = None,
    bevel_width: float = 0.0007, mass: float = 0.08, seed: int = 42, col: Any = None, hide_original: bool = True,
) -> list[Any]:
    """Voronoi-fracture `target_obj` and launch beveled RigidBody shards with real Bullet momentum."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if target_obj is None: return []
    phys, sa, f_hit = _mod("studio_physics"), _mod("studio_animation"), max(3, int(fire_frame))
    f_end = max(1500, f_hit + 240, int(bpy.context.scene.frame_end or 0))
    phys.setup_rigidbody_world(frame_start=1, frame_end=f_end, substeps_per_frame=12, solver_iterations=24)
    shards = phys.shatter_mesh_voronoi(
        target_obj, shard_count=int(shard_count), bevel_width=float(bevel_width),
        inner_material=inner_mat, seed=int(seed), collection=col, hide_original_at_frame=(f_hit if hide_original else None),
    )
    bpy.context.view_layer.update()
    if hide_original: sa.set_fcurve_interp(target_obj, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
    imp_p = Vector((float(impact_pos[0]), float(impact_pos[1]), float(impact_pos[2])))
    imp_d, fps, rng = _vec3(impact_dir).normalized(), float(bpy.context.scene.render.fps or 60), random.Random(int(seed))
    vols = [max(1e-9, s.dimensions.x * s.dimensions.y * s.dimensions.z) for s in shards]
    avg_vol = sum(vols) / max(1, len(vols))
    for s, vol in zip(shards, vols):
        rad = s.location - imp_p
        r_dir = rad.normalized() if rad.length > 1e-5 else Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        jit = Vector((rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0)))
        v_dir = (imp_d + r_dir * float(spread) + jit * (0.42 * float(spread)) + Vector((0.0, 0.0, 0.16))).normalized()
        vel = v_dir * (float(speed) * rng.uniform(0.72, 1.28) * (0.80 + 0.40 / (1.0 + rad.length * 6.0)))
        ang_v = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0), rng.uniform(-16.0, 16.0)))
        _safe_add_rb(s, "ACTIVE", float(mass) * sa.clamp(vol / avg_vol, 0.35, 2.20), "CONVEX_HULL", 0.58, 0.26, 0.0008, f_hit, col)
        _apply_kinematic_launch(s, s.location.copy(), s.rotation_euler.copy(), vel, ang_v, f_hit, fps)
        if hide_original: sa.set_fcurve_interp(s, interp="CONSTANT", data_paths=("hide_viewport", "hide_render"))
        else: _set_vis_window(s, f_hit)
    return shards


def spawn_rigidbody_burst_items(
    mesh_template_or_fn: Any, origin: Sequence[float], direction: Sequence[float], fire_frame: int,
    count: int = 48, speed: float = 3.2, spread: float = 0.85, mass: float = 0.03,
    angular_vel: float = 12.0, restitution: float = 0.35, hide_before: bool = True,
    seed: int = 42, col: Any = None, name_prefix: str = "V4_RBItem",
) -> list[Any]:
    """Generic Bullet RigidBody burst for cards, pages, keycaps, cans, bowling pins, or a gold bar."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    n = max(0, int(count))
    if n == 0: return []
    f_hit, target_col = max(3, int(fire_frame)), (col or bpy.context.scene.collection)
    f_end = max(1500, f_hit + 240, int(bpy.context.scene.frame_end or 0))
    _mod("studio_physics").setup_rigidbody_world(frame_start=1, frame_end=f_end, substeps_per_frame=12, solver_iterations=24)
    orig, (d_hat, u_hat, v_hat) = Vector((float(origin[0]), float(origin[1]), float(origin[2]))), _ortho(direction)
    fps, rng, sp, w = float(bpy.context.scene.render.fps or 60), random.Random(int(seed)), float(spread), float(angular_vel)
    fallback = None
    if mesh_template_or_fn is None:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.024)
        bmesh.ops.scale(bm, vec=(1.2, 0.85, 0.28), verts=bm.verts[:])
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0012, segments=1, affect="EDGES", clamp_overlap=True)
        fallback = _finish_mesh(f"{name_prefix}_ChipMesh", bm)
    items: list[Any] = []
    for i in range(n):
        nm = f"{name_prefix}_{i:03d}"
        if callable(mesh_template_or_fn):
            np_ = len(inspect.signature(mesh_template_or_fn).parameters)
            res = mesh_template_or_fn(i, rng) if np_ >= 2 else (mesh_template_or_fn(i) if np_ == 1 else mesh_template_or_fn())
            obj = res if isinstance(res, bpy.types.Object) else bpy.data.objects.new(nm, res)
        elif isinstance(mesh_template_or_fn, bpy.types.Object):
            obj = bpy.data.objects.new(nm, mesh_template_or_fn.data); obj.scale = mesh_template_or_fn.scale.copy()
        else:
            obj = bpy.data.objects.new(nm, mesh_template_or_fn if isinstance(mesh_template_or_fn, bpy.types.Mesh) else fallback)
        _ensure_linked(obj, target_col)
        if n == 1:
            loc0, rot0 = orig.copy(), obj.rotation_euler.copy()
            d_i = d_hat if sp <= 1e-4 else (d_hat + (u_hat * rng.uniform(-1, 1) + v_hat * rng.uniform(-1, 1)) * (0.25 * sp)).normalized()
            vel = d_i * float(speed)
        else:
            r_off, ang = (0.008 + 0.036 * min(1.5, sp)) * math.sqrt((i + 0.5) / float(n)), i * 2.39996323
            loc0 = orig + (u_hat * math.cos(ang) + v_hat * math.sin(ang)) * r_off + d_hat * rng.uniform(-0.014, 0.024)
            ra = min(math.pi, math.pi * (0.25 + 0.75 * min(1.0, sp)))
            rot0 = Euler((rng.uniform(-ra, ra), rng.uniform(-ra, ra), rng.uniform(-ra, ra)), "XYZ")
            cr, phi = sp * rng.uniform(0.15, 1.0), rng.uniform(0.0, math.tau)
            d_i = (d_hat + (u_hat * math.cos(phi) + v_hat * math.sin(phi)) * cr + Vector((0.0, 0.0, 0.14 * min(1.0, sp)))).normalized()
            vel = d_i * (float(speed) * rng.uniform(0.65, 1.35))
        ang_v = Vector((rng.uniform(-w, w), rng.uniform(-w, w), rng.uniform(-w, w)))
        _safe_add_rb(obj, "ACTIVE", max(1e-4, float(mass)), "CONVEX_HULL", 0.52, float(restitution), 0.0008, f_hit, target_col)
        _apply_kinematic_launch(obj, loc0, rot0, vel, ang_v, f_hit, fps)
        if hide_before: _set_vis_window(obj, f_hit)
        items.append(obj)
    return items


def add_soft_impact_bulge(
    obj: Any, center_world: Sequence[float], normal_world: Sequence[float], radius: float, depth: float,
    start_frame: int, peak_frame: int, settle_frame: int | None = None, residual: float = 0.35,
) -> Any:
    """Add organic Gaussian + micro-wrinkle Shape Key bulge/dent with elastic rebound & residual set."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    if obj is None or obj.type != "MESH": return None
    bpy.context.view_layer.update()
    if obj.data.shape_keys is None: obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="V4_ImpactBulge", from_mix=False)
    sk.slider_min, sk.slider_max, sk.value = -0.5, 1.5, 0.0
    mw, inv3 = obj.matrix_world.copy(), obj.matrix_world.inverted().to_3x3()
    c_w, (n_w, t_u, t_v) = Vector((float(center_world[0]), float(center_world[1]), float(center_world[2]))), _ortho(normal_world)
    rad, dep, ref_pts = max(1e-5, float(radius)), float(depth), obj.data.shape_keys.reference_key.data
    for idx in range(len(ref_pts)):
        co_l = ref_pts[idx].co; dv = (mw @ co_l) - c_w; u = dv.length / rad
        if u < 1.35:
            uw = min(1.0, u / 1.35)
            main_w = math.exp(-2.6 * u * u) * 0.5 * (1.0 + math.cos(math.pi * uw))
            th = math.atan2(dv.dot(t_v), dv.dot(t_u))
            rip = 0.14 * math.sin(math.pi * uw) * math.exp(-1.4 * u * u) * (0.65 * math.cos(5.0 * th + 3.2 * u) + 0.35 * math.sin(9.0 * th - 4.0 * u))
            sk.data[idx].co = co_l + (inv3 @ (n_w * (dep * (main_w + rip))))
    f0, fp = max(1, int(start_frame)), max(int(start_frame) + 1, int(peak_frame))
    fs, res = (int(settle_frame) if settle_frame is not None else fp + max(12, int((fp - f0) * 2.5))), float(residual)
    keys = ([(1, 0.0)] if f0 > 1 else []) + [(f0, 0.0), (fp, 1.0)]
    if fs - fp >= 6:
        keys += [(fp + int((fs - fp) * 0.45), max(0.0, res - 0.12 * (1.0 - res))), (fp + int((fs - fp) * 0.75), res + 0.05 * (1.0 - res))]
    for fr, val in keys + [(fs, res)]:
        sk.value = val; sk.keyframe_insert("value", frame=fr)
    return sk


def spawn_volumetric_smoke_plume(
    name: str, origin: Sequence[float], direction: Sequence[float], start_frame: int, peak_frame: int, fade_frame: int,
    scale_end: float = 0.38, color: tuple[float, float, float] = (0.76, 0.78, 0.82), density: float = 3.2,
    emission_hot: float = 0.0, col: Any = None,
) -> Any:
    """Spawn multi-lobe Cycles `Principled Volume` smoke/fire plume driven by local 3D noise + radial falloff."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    f0, fp, f1 = max(1, int(start_frame)), max(int(start_frame) + 1, int(peak_frame)), max(int(peak_frame) + 1, int(fade_frame))
    mat = bpy.data.materials.new(f"{name}_VolMat"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, vol = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (float(color[0]), float(color[1]), float(color[2]), 1.0), 0.42
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        p = v.co.normalized()
        lb = 0.86 + 0.10 * math.sin(3.0 * p.x + 2.1 * p.z) * math.cos(2.7 * p.y) + 0.06 * math.cos(4.2 * p.y - 3.0 * p.x)
        v.co = Vector((p.x * lb * 0.94, p.y * lb * 0.94, p.z * lb * 1.12))
    obj = bpy.data.objects.new(name, _finish_mesh(f"{name}_Mesh", bm, mat)); _ensure_linked(obj, col)
    tc, vlen, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapping")
    tc.object, vlen.operation = obj, "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0]); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    for fr, dz in ((f0, 0.0), (f1, -1.4)):
        mp.inputs["Location"].default_value = (0.0, 0.0, dz); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = 2.4, 6.0, 0.62, 1.35
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    rad_s, noi_s = _node_map(nt, vlen.outputs["Value"], 0.12, 0.72, 1.0, 0.0), _node_map(nt, ns.outputs["Fac"], 0.26, 0.76, 0.0, 1.0)
    shape_s = _node_math(nt, "MULTIPLY", rad_s, noi_s)
    v_dn = nt.nodes.new("ShaderNodeValue"); v_dn.name = "V4_PlumeDensity"
    for fr, val in ((max(1, f0 - 1), 0.0), (f0, 0.35 * float(density)), (fp, float(density)), (f1, 0.0)):
        v_dn.outputs[0].default_value = val; v_dn.outputs[0].keyframe_insert("default_value", frame=fr)
    nt.links.new(_node_math(nt, "MULTIPLY", shape_s, v_dn.outputs[0]), vol.inputs["Density"])
    if float(emission_hot) > 1e-4:
        vol.inputs["Emission Color"].default_value = (1.0, 0.76, 0.38, 1.0) if emission_hot >= 8.0 else (1.0, 0.56, 0.14, 1.0)
        v_em = nt.nodes.new("ShaderNodeValue"); v_em.name = "V4_PlumeEmission"; f_hot = max(f0 + 1, int(f0 + 0.35 * (fp - f0)))
        for fr, val in ((max(1, f0 - 1), 0.0), (f_hot, float(emission_hot)), (max(f_hot + 1, int(fp + 0.45 * (f1 - fp))), 0.0)):
            v_em.outputs[0].default_value = val; v_em.outputs[0].keyframe_insert("default_value", frame=fr)
        nt.links.new(_node_math(nt, "MULTIPLY", _node_math(nt, "MULTIPLY", shape_s, rad_s), v_em.outputs[0]), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    orig, d_hat, s_end = Vector((float(origin[0]), float(origin[1]), float(origin[2]))), _vec3(direction).normalized(), max(0.04, float(scale_end))
    obj.rotation_mode, obj.rotation_quaternion = "QUATERNION", d_hat.to_track_quat("Z", "Y")
    for fr, sc, dr in ((f0, max(0.03, 0.14 * s_end), 0.0), (fp, 0.78 * s_end, 0.55 * s_end), (f1, s_end, 1.10 * s_end)):
        obj.location, obj.scale = orig + d_hat * dr + Vector((0.0, 0.0, 0.16 * dr)), (sc, sc, sc)
        obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("scale", frame=fr)
    _set_vis_window(obj, f0, f1); cyc = getattr(bpy.context.scene, "cycles", None)
    if cyc is not None and hasattr(cyc, "volume_bounces") and cyc.volume_bounces == 0: cyc.volume_bounces = 1
    return obj

def _build_liquid_mat(name: str, color: Sequence[float], is_mist: bool = False) -> Any:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    c, lf = (float(color[0]), float(color[1]), float(color[2])), (2.4 if is_mist else 1.85)
    bsdf.inputs["Base Color"].default_value = (min(1.0, c[0] * lf + 0.06), min(1.0, c[1] * lf + 0.04), min(1.0, c[2] * lf + 0.02), 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.11 if is_mist else 0.025), 1.333
    for k, v in (("Transmission Weight", 0.90 if is_mist else 0.95), ("Coat Weight", 0.45), ("Coat Roughness", 0.02)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.94, 0.88, 0.80, 1.0); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    if not is_mist:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value, va.inputs["Density"].default_value = (*c, 1.0), 26.0
        nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat

def spawn_liquid_spray_burst(
    name: str, origin: Sequence[float], direction: Sequence[float], start_frame: int, count: int = 42,
    color: tuple[float, float, float] = (0.14, 0.045, 0.012), speed: float = 3.6, col: Any = None,
) -> list[Any]:
    """Spawn stretched refracting liquid teardrop ribbons & backlit mist on ballistic parabolic arcs."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    n, f0, fps = max(1, int(count)), max(1, int(start_frame)), float(bpy.context.scene.render.fps or 60)
    dur_f, target_col = max(24, int(round(1.5 * fps))), (col or bpy.context.scene.collection)
    bm_r = bmesh.new(); bmesh.ops.create_uvsphere(bm_r, u_segments=12, v_segments=8, radius=0.008)
    for v in bm_r.verts:
        zn = v.co.z / 0.008; tp = 0.25 + 0.75 * max(0.0, (zn + 1.0) * 0.5)
        v.co = Vector((v.co.x * tp, v.co.y * tp, v.co.z * (3.6 if zn < 0.0 else 1.5)))
    mesh_r = _finish_mesh(f"{name}_RibbonMesh", bm_r, _build_liquid_mat(f"{name}_LiquidMat", color, False))
    bm_m = bmesh.new(); bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=0.0042)
    mesh_m = _finish_mesh(f"{name}_MistMesh", bm_m, _build_liquid_mat(f"{name}_MistMat", color, True))
    orig, (d_hat, u_hat, v_hat) = Vector((float(origin[0]), float(origin[1]), float(origin[2]))), _ortho(direction)
    rng, n_rib, drops = random.Random(sum(ord(ch) for ch in name) + f0 * 31), max(1, int(round(n * 0.60))), []
    for i in range(n):
        is_m = i >= n_rib
        obj = bpy.data.objects.new(f"{name}_{'Mist' if is_m else 'Drop'}_{i:02d}", mesh_m if is_m else mesh_r)
        _ensure_linked(obj, target_col); obj.rotation_mode = "QUATERNION"
        if is_m: obj.visible_shadow = False
        f_em = f0 + rng.randint(0, 4); f_end = max(f_em + 10, f0 + int(dur_f * rng.uniform(0.65, 1.05)))
        cone, phi = (rng.uniform(0.28, 1.05) if is_m else rng.uniform(0.08, 0.58)), rng.uniform(0.0, math.tau)
        v_dir = (d_hat + (u_hat * math.cos(phi) + v_hat * math.sin(phi)) * cone + Vector((0.0, 0.0, rng.uniform(0.05, 0.35)))).normalized()
        v0 = v_dir * (float(speed) * (rng.uniform(0.45, 1.10) if is_m else rng.uniform(0.75, 1.35)))
        drag, sb, p0, prev_q = (1.8 if is_m else 0.45), rng.uniform(0.65, 1.45), orig + (u_hat * math.cos(phi) + v_hat * math.sin(phi)) * rng.uniform(0.002, 0.014), None
        for fr in sorted(set(range(f_em, f_end + 1, 3)) | {f_em, f_em + 1, f_end}):
            t = (fr - f_em) / fps; ed = math.exp(-drag * t)
            p = p0 + v0 * ((1.0 - ed) / drag) + Vector((0.0, 0.0, -4.905 * t * t))
            vt = v0 * ed + Vector((0.0, 0.0, -9.81 * t))
            q = vt.normalized().to_track_quat("Z", "Y") if vt.length > 1e-4 else d_hat.to_track_quat("Z", "Y")
            if prev_q is not None and prev_q.dot(q) < 0.0: q = -q
            prev_q = q; fs_ = 1.0 - max(0.0, (fr - (f_end - 8)) / 8.0); st = (1.0 + 0.32 * min(6.0, vt.length)) if not is_m else 1.0
            obj.location, obj.rotation_quaternion, obj.scale = p, q, (sb * fs_, sb * fs_, sb * fs_ * st)
            for dp in ("location", "rotation_quaternion", "scale"): obj.keyframe_insert(dp, frame=fr)
        _set_vis_window(obj, f_em, f_end); drops.append(obj)
    return drops

def bake_v4_physics(scene: Any = None, frame_start: int = 1, frame_end: int = 1500) -> None:
    """Deterministically bake all V4 Bullet RigidBody & Cloth caches (`substeps=12, solver=24`)."""
    import bpy  # type: ignore[import-not-found]
    sc = scene or bpy.context.scene; f0, f1 = max(1, int(frame_start)), max(int(frame_start), int(frame_end))
    _mod("studio_physics").setup_rigidbody_world(frame_start=f0, frame_end=f1, substeps_per_frame=12, solver_iterations=24)
    if getattr(sc, "cycles", None) is not None and hasattr(sc.cycles, "transparent_max_bounces"):
        sc.cycles.transparent_max_bounces = max(18, int(sc.cycles.transparent_max_bounces))
    _mod("studio_physics").bake_all_simulations(frame_start=f0, frame_end=f1)
    sc.frame_set(f0); bpy.context.view_layer.update()
