"""studio_vfx.py — Reusable Blender 5.3 VFX, Deformer, Cutaway & Shader Primitives.

Pure-Python importable with lazy `bpy` / `bmesh` / `mathutils` ONLY inside Blender
functions so contracts and unit tests can import `compute_modulo_wrap_frames` cleanly.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Sequence

Vec3 = tuple[float, float, float]


def _import_studio_animation() -> Any:
    try:
        import studio_animation  # type: ignore[import-not-found]
        return studio_animation
    except ImportError:
        from . import studio_animation  # type: ignore[no-redef]
        return studio_animation

def _finish_bmesh_object(name: str, bm: Any, mat: Any = None, collection: Any = None) -> Any:
    import bpy  # type: ignore[import-not-found]
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj

# ── 1. Modulo-Scroll Environment Tiling (Zero Backward Motion-Blur Streaks) ─

def compute_modulo_wrap_frames(
    initial_pos: float, loop_span_m: float, speed_m_per_f: float,
    frame_start: int = 1, frame_end: int = 1800, origin_m: float = 0.0,
) -> tuple[list[float], set[int]]:
    """Compute per-frame modulo positions in `[origin_m, origin_m+span)` and wrap pre-frames (`f-1`)."""
    span = abs(float(loop_span_m))
    if span <= 1e-12:
        raise ValueError("loop_span_m must be non-zero")
    f0, f1 = int(frame_start), int(frame_end)
    if f1 < f0:
        raise ValueError("frame_end must be >= frame_start")
    init, speed, orig = float(initial_pos), float(speed_m_per_f), float(origin_m)
    positions, wrap_pre, prev_cycle = [], set(), None
    for f in range(f0, f1 + 1):
        raw = (init - orig) + float(f - f0) * speed
        cycle = math.floor(raw / span)
        rem = raw - float(cycle) * span
        if rem >= span:
            rem, cycle = rem - span, cycle + 1
        elif rem < 0.0:
            rem, cycle = rem + span, cycle - 1
        positions.append(orig + rem)
        if prev_cycle is not None and cycle != prev_cycle:
            wrap_pre.add(f - 1)
        prev_cycle = cycle
    return positions, wrap_pre

def animate_modulo_scroll_tiles(
    tiles: Sequence[Any], axis_idx: int, loop_span_m: float, speed_m_per_f: float,
    frame_start: int = 1, frame_end: int = 1800,
) -> int:
    """Scroll `tiles` modulo `loop_span_m` along `axis_idx`; `CONSTANT` ONLY on wrap pre-frames."""
    if axis_idx not in (0, 1, 2):
        raise ValueError("axis_idx must be 0 (X), 1 (Y), or 2 (Z)")
    if not tiles:
        return 0
    sa = _import_studio_animation()
    f0, f1 = int(frame_start), int(frame_end)
    origin_m = min(float(t.location[axis_idx]) for t in tiles)
    total_wraps = 0
    for tile in tiles:
        positions, wrap_pre = compute_modulo_wrap_frames(
            float(tile.location[axis_idx]), loop_span_m, speed_m_per_f, f0, f1, origin_m=origin_m
        )
        key_frames = {f0, f1} | wrap_pre | {wf + 1 for wf in wrap_pre if wf + 1 <= f1}
        for f in sorted(key_frames):
            tile.location[axis_idx] = positions[f - f0]
            tile.keyframe_insert("location", index=axis_idx, frame=f)
        ad = getattr(tile, "animation_data", None)
        if ad is not None and ad.action is not None:
            for fc in sa.iter_action_fcurves(ad.action):
                if fc.data_path == "location" and fc.array_index == axis_idx:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT" if int(round(kp.co.x)) in wrap_pre else "LINEAR"
        total_wraps += len(wrap_pre)
    return total_wraps


# ── 2. Dual-Path Ring-Lofted Shape-Key Tube (Sutures, Ropes, Cables, Tendons) ─

def _loft_ring_coords(pts: Sequence[Sequence[float]], radius_m: float, segs: int, ref_normal: Any = None) -> tuple[list[Any], Any]:
    from mathutils import Vector  # type: ignore[import-not-found]
    vs = [Vector((float(p[0]), float(p[1]), float(p[2]))) for p in pts]
    n = len(vs)
    tans = [((vs[1] - vs[0]) if i == 0 else ((vs[-1] - vs[-2]) if i == n - 1 else (vs[i + 1] - vs[i - 1]))) for i in range(n)]
    tans = [t.normalized() if t.length > 1e-10 else Vector((0.0, 0.0, 1.0)) for t in tans]
    t0 = tans[0]
    seed = ref_normal if ref_normal is not None else (Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0)))
    proj = seed - t0 * seed.dot(t0)
    if proj.length <= 1e-8:
        alt = Vector((0.0, 1.0, 0.0)) if abs(t0.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        proj = alt - t0 * alt.dot(t0)
    norm = first_norm = proj.normalized()
    verts, r = [], float(radius_m)
    for i, p in enumerate(vs):
        ti = tans[i]
        if i > 0:
            pn = norm - ti * norm.dot(ti)
            if pn.length > 1e-10:
                norm = pn.normalized()
        bn = ti.cross(norm).normalized()
        for k in range(segs):
            ang = 2.0 * math.pi * float(k) / float(segs)
            verts.append(p + (norm * math.cos(ang) + bn * math.sin(ang)) * r)
    return verts, first_norm

def build_dual_path_shapekey_tube(
    name: str, pts_open: Sequence[Sequence[float]], pts_closed: Sequence[Sequence[float]],
    radius_m: float = 0.002, segs: int = 10, mat: Any = None, collection: Any = None,
) -> Any:
    """Build single-topology lofted tube (`pts_open`) with `'Tight'` shape key (`pts_closed`)."""
    import bmesh  # type: ignore[import-not-found]
    if len(pts_open) < 2 or len(pts_open) != len(pts_closed):
        raise ValueError("pts_open and pts_closed must have equal length >= 2")
    s, n_rings = max(3, int(segs)), len(pts_open)
    open_verts, first_norm = _loft_ring_coords(pts_open, radius_m, s)
    closed_verts, _ = _loft_ring_coords(pts_closed, radius_m, s, ref_normal=first_norm)
    bm = bmesh.new()
    bverts = [bm.verts.new(co) for co in open_verts]
    for i in range(n_rings - 1):
        r0, r1 = i * s, (i + 1) * s
        for k in range(s):
            kn = (k + 1) % s
            bm.faces.new((bverts[r0 + k], bverts[r0 + kn], bverts[r1 + kn], bverts[r1 + k])).smooth = True
    bm.faces.new([bverts[k] for k in range(s - 1, -1, -1)])
    bm.faces.new([bverts[(n_rings - 1) * s + k] for k in range(s)])
    obj = _finish_bmesh_object(name, bm, mat=mat, collection=collection)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_tight = obj.shape_key_add(name="Tight", from_mix=False)
    sk_tight.value = 0.0
    for idx, co in enumerate(closed_verts):
        sk_tight.data[idx].co = co
    return obj


# ── 3. Exact Destructive-Interference Wave Superposition Mesh ───────────────

def build_wave_superposition_mesh(
    name: str, length_m: float = 0.60, width_m: float = 0.06, segs: int = 96,
    amp_m: float = 0.025, freq_cycles: float = 4.0, mat: Any = None, collection: Any = None,
) -> Any:
    """Build ribbon with `'Wave_Incident'` (`+A sin`) and `'Wave_Cancel'` (`-A sin`) shape keys."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    n, half_l, half_w = max(4, int(segs)), 0.5 * float(length_m), 0.5 * float(width_m)
    bm, u_vals, cols = bmesh.new(), [], []
    for i in range(n + 1):
        u = float(i) / float(n)
        x = -half_l + float(length_m) * u
        cols.append((bm.verts.new((x, -half_w, 0.0)), bm.verts.new((x, half_w, 0.0))))
        u_vals.extend((u, u))
    for i in range(n):
        bm.faces.new((cols[i][0], cols[i + 1][0], cols[i + 1][1], cols[i][1])).smooth = True
    obj = _finish_bmesh_object(name, bm, mat=mat, collection=collection)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_inc = obj.shape_key_add(name="Wave_Incident", from_mix=False)
    sk_can = obj.shape_key_add(name="Wave_Cancel", from_mix=False)
    sk_inc.value, sk_can.value = 1.0, 0.0
    amp, freq = float(amp_m), float(freq_cycles)
    for idx, v in enumerate(obj.data.vertices):
        dz = amp * math.sin(2.0 * math.pi * freq * u_vals[idx])
        sk_inc.data[idx].co = Vector((v.co.x, v.co.y, v.co.z + dz))
        sk_can.data[idx].co = Vector((v.co.x, v.co.y, v.co.z - dz))
    return obj


# ── 4. Razor-Straight Optical Ray & Endpoint Keyframing ─────────────────────

def _orient_ray_segment(ray_obj: Any, p0: Sequence[float], p1: Sequence[float], prev_q: Any = None) -> Any:
    from mathutils import Quaternion, Vector  # type: ignore[import-not-found]
    v0, v1 = Vector((float(p0[0]), float(p0[1]), float(p0[2]))), Vector((float(p1[0]), float(p1[1]), float(p1[2])))
    delta = v1 - v0
    dist = float(delta.length)
    ray_obj.location, ray_obj.rotation_mode = (v0 + v1) * 0.5, "QUATERNION"
    if dist > 1e-8:
        q = delta.normalized().to_track_quat("Z", "Y")
        if prev_q is not None and prev_q.dot(q) < 0.0:
            q = -q
        ray_obj.rotation_quaternion, ray_obj.scale = q, (1.0, 1.0, dist)
        return q
    q = prev_q.copy() if prev_q is not None else Quaternion((1.0, 0.0, 0.0, 0.0))
    ray_obj.rotation_quaternion, ray_obj.scale = q, (1.0, 1.0, 0.0)
    return q

def build_straight_optical_ray(
    name: str, p_start: Sequence[float], p_end: Sequence[float],
    radius_m: float = 0.0018, mat: Any = None, collection: Any = None,
) -> Any:
    """Build open-ended unit-Z optical ray (`visible_shadow=False`) oriented `p_start -> p_end`."""
    import bmesh  # type: ignore[import-not-found]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=16, radius1=float(radius_m), radius2=float(radius_m), depth=1.0)
    for f in bm.faces:
        f.smooth = True
    obj = _finish_bmesh_object(name, bm, mat=mat, collection=collection)
    obj.visible_shadow = False
    _orient_ray_segment(obj, p_start, p_end)
    return obj

def animate_ray_endpoints(
    ray_obj: Any, start_fn: Callable[[float], Sequence[float]],
    end_fn: Callable[[float], Sequence[float]], frames: Sequence[int], interp: str = "LINEAR",
) -> Any:
    """Keyframe `ray_obj` midpoint, `to_track_quat('Z','Y')` rotation, and `scale.z = dist`."""
    sa = _import_studio_animation()
    prev_q = None
    for f in frames:
        fi = int(f)
        prev_q = _orient_ray_segment(ray_obj, start_fn(float(fi)), end_fn(float(fi)), prev_q)
        for dp in ("location", "rotation_quaternion", "scale"):
            ray_obj.keyframe_insert(dp, frame=fi)
    sa.set_fcurve_interp(ray_obj, interp=interp, frames=frames, data_paths=("location", "rotation_quaternion", "scale"))
    return ray_obj


# ── 5–7. Blender 5.3 Cutaway, Shockwave & Dispersion Glass Shaders ──────────

def _new_mat(name: str) -> tuple[Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _bind(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)):
        sock.default_value = float(src)
    elif src is not None:
        nt.links.new(src, sock)

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, clamp
    _bind(nt, n.inputs[0], a); _bind(nt, n.inputs[1], b)
    return n.outputs["Value"]

def _map_range(nt: Any, val: Any, f0: Any, f1: Any, t0: float = 0.0, t1: float = 1.0) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    _bind(nt, mr.inputs["Value"], val); _bind(nt, mr.inputs["From Min"], f0); _bind(nt, mr.inputs["From Max"], f1)
    return mr.outputs["Result"]

def _wrap_shadow_bypass(nt: Any, surface_sock: Any, out_node: Any, mask_sock: Any = None) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    fac = lp.outputs["Is Shadow Ray"] if mask_sock is None else _math(nt, "MULTIPLY", mask_sock, lp.outputs["Is Shadow Ray"], True)
    nt.links.new(fac, mix.inputs["Fac"]); nt.links.new(surface_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2]); nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])

def inject_spatial_xray(
    obj: Any, mask_empty: Any, radius_m: float = 0.14, feather_m: float = 0.025,
    rim_color: tuple[float, float, float] = (0.14, 0.85, 1.0), rim_strength: float = 1.8,
) -> list[Any]:
    """Non-destructively wrap `obj` materials with a local sphere-masked hollow Fresnel X-ray."""
    patched: list[Any] = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        if mat.users > 1:
            mat = slot.material = mat.copy()
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
        if out is None:
            continue
        orig_sock = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])
        tc, vlen = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
        tc.object, vlen.operation = mask_empty, "LENGTH"
        nt.links.new(tc.outputs["Object"], vlen.inputs[0])
        vr = nt.nodes.new("ShaderNodeValue"); vr.name = "XRayRadius"; vr.outputs[0].default_value = float(radius_m)
        von = nt.nodes.new("ShaderNodeValue"); von.name = "XRayEnable"; von.outputs[0].default_value = 1.0
        r_out = _math(nt, "MAXIMUM", vr.outputs[0], 1e-4)
        r_in = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", r_out, float(feather_m)), 0.0)
        mask = _math(nt, "MULTIPLY", _map_range(nt, vlen.outputs["Value"], r_in, r_out, 1.0, 0.0), von.outputs[0], True)
        lp, geom = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeNewGeometry")
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        cam_front = _math(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], _math(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True), True)
        rim_s = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", cam_front, _math(nt, "POWER", lw.outputs["Facing"], 3.6, True), True), float(rim_strength))
        tr_x = nt.nodes.new("ShaderNodeBsdfTransparent"); tr_x.inputs["Color"].default_value = (0.96, 0.99, 1.0, 1.0)
        em_x = nt.nodes.new("ShaderNodeEmission"); em_x.inputs["Color"].default_value = (*rim_color, 1.0)
        nt.links.new(rim_s, em_x.inputs["Strength"])
        add_x, mix_x = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tr_x.outputs["BSDF"], add_x.inputs[0]); nt.links.new(em_x.outputs["Emission"], add_x.inputs[1])
        nt.links.new(mask, mix_x.inputs["Fac"]); nt.links.new(orig_sock, mix_x.inputs[1]); nt.links.new(add_x.outputs["Shader"], mix_x.inputs[2])
        _wrap_shadow_bypass(nt, mix_x.outputs["Shader"], out, mask_sock=mask)
        patched.append(mat)
    return patched

def build_axial_shockwave_mat(
    name: str, local_root: Any, axis: str = "Z",
    base_rgb: tuple[float, float, float] = (0.12, 0.78, 1.0),
    hot_rgb: tuple[float, float, float] = (1.0, 0.28, 0.08), peak_emission: float = 1.85,
) -> Any:
    """Build local-space axial shockwave heatmap with keyframeable `WavePos` & `WaveWidth`."""
    ax = axis.upper()
    if ax not in ("X", "Y", "Z"):
        raise ValueError("axis must be 'X', 'Y', or 'Z'")
    mat, nt, out = _new_mat(name)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    tc.object = local_root; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    vp = nt.nodes.new("ShaderNodeValue"); vp.name = "WavePos"; vp.outputs[0].default_value = 0.0
    vw = nt.nodes.new("ShaderNodeValue"); vw.name = "WaveWidth"; vw.outputs[0].default_value = 0.08
    band = _map_range(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs[ax], vp.outputs[0])), 0.0, _math(nt, "MAXIMUM", vw.outputs[0], 1e-4), 1.0, 0.0)
    mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"; mix_c.clamp_factor = True
    mix_c.inputs[6].default_value, mix_c.inputs[7].default_value = (*base_rgb, 1.0), (*hot_rgb, 1.0)
    nt.links.new(band, mix_c.inputs[0])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.30
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"]); nt.links.new(mix_c.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", band, min(float(peak_emission), 1.95)), bsdf.inputs["Emission Strength"])
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def build_tir_dispersion_glass_mat(
    name: str, ior: float = 1.45, dispersion: float = 0.06,
    roughness: float = 0.03, tint_rgb: tuple[float, float, float] = (0.95, 0.98, 1.0),
) -> Any:
    """Build Blender 5.3 Principled dispersion glass with `Is Shadow Ray` transparent bypass."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = float(roughness), float(ior)
    for k, v in (("Transmission Weight", 1.0), ("Coat Weight", 0.25), ("Coat Roughness", 0.02), ("Dispersion", float(dispersion))):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if "Transmission Weight" not in bsdf.inputs and "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 1.0
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat
