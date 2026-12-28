"""studio_zdf_blueprint.py — Reusable `@zackdfilms` Option A Blueprint Studio & Heavy Cordite Gunsmoke VFX (<= 295 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_REPO_SRC = Path(__file__).resolve().parent
if str(_REPO_SRC) not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

import studio_animation as SA  # noqa: E402


def _math(nt: Any, op: str, a: Any = None, b: Any = None, c: Any = None, clamp: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    for i, v in ((0, a), (1, b), (2, c)):
        if v is not None:
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = float(v)
            else:
                nt.links.new(v, nd.inputs[i])
    return nd.outputs["Value"]


def _mr(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    if smooth:
        mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MIX", True
    for idx, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float, tuple)):
            mx.inputs[idx].default_value = v
        else:
            nt.links.new(v, mx.inputs[idx])
    return mx.outputs[2]


def _shadow_bypass(nt: Any, sh_out: Any) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (sh_out, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(a, b)
    return mx.outputs["Shader"]


def _grid_axis_mask(nt: Any, coord_sock: Any, spacing: float, half_line: float) -> Any:
    """Anti-aliased white grid line mask along one spatial coordinate axis."""
    scaled = _math(nt, "DIVIDE", coord_sock, float(spacing), clamp=False)
    frac = _math(nt, "FRACT", scaled, clamp=False)
    dist = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", frac, 0.5, clamp=False), clamp=False)
    edge = 0.5 - (float(half_line) / float(spacing))
    return _mr(nt, dist, edge - 0.008, edge + 0.004, 0.0, 1.0, smooth=True)


def make_blueprint_grid_mat(
    name: str = "Mat_ZDF_BlueprintStudio",
    root: Any = None,
    z_floor: float = 0.0,
    radial_center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    halo_radius: float = 3.2,
    major_m: float = 0.40,
    minor_m: float = 0.10,
    line_alpha: float = 0.52,
    bg_center: tuple[float, float, float] = (0.022, 0.255, 0.580),
    bg_edge: tuple[float, float, float] = (0.005, 0.068, 0.205),
) -> bpy.types.Material:
    """Option A `@zackdfilms` rich cobalt/teal-blue blueprint studio with crisp white major+minor perspective grid lines."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    vec = tc.outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    # Smooth overhead radial studio spotlight gradient (bright cobalt-blue center -> deep royal navy-blue edges)
    vdist = nt.nodes.new("ShaderNodeVectorMath")
    vdist.operation, vdist.inputs[1].default_value = "DISTANCE", radial_center
    nt.links.new(vec, vdist.inputs[0])
    rad_glow = _mr(nt, vdist.outputs["Value"], 0.0, halo_radius, 1.0, 0.0, smooth=True)
    blue_base = _mix_rgba(nt, rad_glow, (*bg_edge, 1.0), (*bg_center, 1.0))

    # Crisp ultra-thin perspective white technical grid on floor (XY) and infinity back wall (XZ) fading smoothly into distance
    gx_maj = _grid_axis_mask(nt, sep.outputs["X"], major_m, 0.0028)
    gy_maj = _grid_axis_mask(nt, sep.outputs["Y"], major_m, 0.0028)
    gz_maj = _grid_axis_mask(nt, sep.outputs["Z"], major_m, 0.0028)
    gx_min = _grid_axis_mask(nt, sep.outputs["X"], minor_m, 0.00095)
    gy_min = _grid_axis_mask(nt, sep.outputs["Y"], minor_m, 0.00095)
    gz_min = _grid_axis_mask(nt, sep.outputs["Z"], minor_m, 0.00095)

    # Blend floor grid (Z near z_floor -> use X+Y) vs vertical back wall grid (higher Z -> use X+Z)
    is_wall = _mr(nt, sep.outputs["Z"], z_floor + 0.06, z_floor + 0.55, 0.0, 1.0, smooth=True)
    yz_maj = _math(nt, "MULTIPLY_ADD", _math(nt, "SUBTRACT", gz_maj, gy_maj, clamp=False), is_wall, gy_maj)
    yz_min = _math(nt, "MULTIPLY_ADD", _math(nt, "SUBTRACT", gz_min, gy_min, clamp=False), is_wall, gy_min)
    maj_m = _math(nt, "MAXIMUM", gx_maj, yz_maj)
    min_m = _math(nt, "MAXIMUM", gx_min, yz_min)
    raw_grid = _math(nt, "MAXIMUM", maj_m, _math(nt, "MULTIPLY", min_m, 0.36))
    dist_fade = _mr(nt, vdist.outputs["Value"], 0.25, max(2.2, halo_radius * 2.4), 1.0, 0.14, smooth=True)
    grid_fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", raw_grid, line_alpha), dist_fade)

    col_final = _mix_rgba(nt, grid_fac, blue_base, (0.92, 0.97, 1.00, 1.0))
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    # Crisp luminous white blueprint hairlines without bloom bleed under AgX - Punchy
    em_str = _math(nt, "MULTIPLY_ADD", grid_fac, 1.05, _math(nt, "MULTIPLY", rad_glow, 0.12))
    nt.links.new(col_final, bsdf.inputs["Emission Color"])
    nt.links.new(em_str, bsdf.inputs["Emission Strength"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_blueprint_cyclorama(
    name: str,
    col: Any,
    mat: Any,
    parent: Any = None,
    z_floor: float = -0.051,
    x_span: tuple[float, float] = (-10.0, 18.0),
    y_back: float = 2.60,
    r_cove: float = 2.20,
    z_top: float = 11.0,
) -> bpy.types.Object:
    """Seamless single-piece curved studio floor + infinity cove back wall (ZERO intersecting wall seams)."""
    bm = bmesh.new()
    y0 = -6.0
    prof: list[tuple[float, float]] = [(y0 + (y_back - y0) * (i / 14.0), z_floor) for i in range(14)]
    for i in range(19):
        th = 0.5 * math.pi * (i / 18.0)
        prof.append((y_back + r_cove * math.sin(th), z_floor + r_cove * (1.0 - math.cos(th))))
    z_c = z_floor + r_cove
    for i in range(1, 17):
        prof.append((y_back + r_cove, z_c + (z_top - z_c) * (i / 16.0)))
    xs = [x_span[0] + (x_span[1] - x_span[0]) * (ix / 64.0) for ix in range(65)]
    grid = [[bm.verts.new((x, y, z)) for x in xs] for y, z in prof]
    for iy in range(len(prof) - 1):
        for ix in range(len(xs) - 1):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_cordite_smoke_mat(name: str, root: Any, n_scale: float = 22.0, tint: tuple[float, ...] = (0.76, 0.81, 0.88)) -> bpy.types.Material:
    """AgX-safe feathered billowing cordite smoke (`|N·I|^2.2 * warped_noise` -> Transparent + Principled, shadow_bypass ON)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    nw, ns = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = n_scale * 0.48, 4.0, 0.60
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_scale, 7.0, 0.68
    vsc, vad = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    vsc.operation, vsc.inputs["Scale"].default_value, vad.operation = "SCALE", 0.24, "ADD"
    nt.links.new(tc.outputs["Object"], nw.inputs["Vector"])
    nt.links.new(nw.outputs["Color"], vsc.inputs[0])
    nt.links.new(tc.outputs["Object"], vad.inputs[0])
    nt.links.new(vsc.outputs["Vector"], vad.inputs[1])
    nt.links.new(vad.outputs["Vector"], ns.inputs["Vector"])

    geo, dot_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot_v.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot_v.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot_v.inputs[1])
    facing = _math(nt, "POWER", _math(nt, "ABSOLUTE", dot_v.outputs["Value"]), 2.35)
    turb = _mr(nt, ns.outputs["Fac"], 0.34, 0.84, 0.0, 1.0, smooth=True)

    v_op = nt.nodes.new("ShaderNodeValue")
    v_op.name, v_op.outputs[0].default_value = "SmokeOpacity", 0.56
    v_ht = nt.nodes.new("ShaderNodeValue")
    v_ht.name, v_ht.outputs[0].default_value = "SmokeFlashGlow", 0.0
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", facing, turb), v_op.outputs[0])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, turb, (tint[0] * 0.24, tint[1] * 0.27, tint[2] * 0.32, 1.0), (*tint, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.96, 0.01
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.44, 0.05, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", v_ht.outputs[0], turb), bsdf.inputs["Emission Strength"])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((alpha, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(a, b)
    nt.links.new(_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def _kf_val(mat: bpy.types.Material, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))


def _make_puff_obj(name: str, rad: float, seed: int, mat: Any, col: Any, parent: Any, segs: int = 24, rings: int = 16) -> bpy.types.Object:
    rng, bm = random.Random(seed), bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=rad)
    for v in bm.verts:
        p = v.co.normalized()
        w = 1.0 + 0.24 * math.sin(p.x * 4.3 + seed) * math.cos(p.y * 3.7 - seed * 0.4) + 0.14 * math.sin(p.z * 5.9 + p.x * 2.1)
        v.co *= w
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
    col.objects.link(obj)
    return obj


def build_muzzle_smoke_plume(
    name_prefix: str,
    col: Any,
    muzzle_world: tuple[float, float, float],
    f_fire: int,
    f_end: int,
    total_frames: int,
    scale: float = 1.0,
    seed: int = 42,
) -> dict[str, Any]:
    """Build curling multi-puff grey-white cordite muzzle smoke plume + expanding supersonic smoke ring."""
    rng = random.Random(seed)
    root = bpy.data.objects.new(f"{name_prefix}_Root", None)
    root.location = Vector(muzzle_world)
    col.objects.link(root)

    # 1. Expanding curling toroidal smoke ring right off the muzzle (+X)
    bm_r = bmesh.new()
    n_u, n_v, r_maj, r_min = 36, 16, 0.022 * scale, 0.0085 * scale
    verts = [[bm_r.verts.new((math.cos(2 * math.pi * j / n_v) * r_min * (1.0 + 0.18 * math.sin(3 * i)),
                               (r_maj + math.sin(2 * math.pi * j / n_v) * r_min) * math.cos(2 * math.pi * i / n_u),
                               (r_maj + math.sin(2 * math.pi * j / n_v) * r_min) * math.sin(2 * math.pi * i / n_u)))
              for j in range(n_v)] for i in range(n_u)]
    for i in range(n_u):
        ni = (i + 1) % n_u
        for j in range(n_v):
            nj = (j + 1) % n_v
            bm_r.faces.new((verts[i][j], verts[ni][j], verts[ni][nj], verts[i][nj])).smooth = True
    m_ring = _make_cordite_smoke_mat(f"Mat_{name_prefix}_Ring", root, 26.0, (0.82, 0.86, 0.92))
    rmesh = bpy.data.meshes.new(f"{name_prefix}_Ring_Mesh")
    rmesh.materials.append(m_ring)
    bm_r.to_mesh(rmesh)
    bm_r.free()
    ring_obj = bpy.data.objects.new(f"{name_prefix}_Ring", rmesh)
    ring_obj.parent = root
    ring_obj.visible_shadow = ring_obj.visible_diffuse = ring_obj.visible_glossy = False
    col.objects.link(ring_obj)

    puffs: list[bpy.types.Object] = []
    # 2. 18 layered multi-tone Phantom-Flex cordite smoke wisps (charcoal inner core -> cool slate -> translucent white curl)
    for k in range(18):
        tone = 0.28 + 0.56 * (k / 17.0)
        m_p = _make_cordite_smoke_mat(
            f"Mat_{name_prefix}_Puff_{k:02d}", root, 19.0 + (k % 5) * 3.8,
            (min(0.90, tone * 0.96), min(0.92, tone * 0.99), min(0.95, tone * 1.04)),
        )
        puff = _make_puff_obj(f"{name_prefix}_Puff_{k:02d}", 0.022 * scale * rng.uniform(0.75, 1.38), seed + k * 23, m_p, col, root)
        vx = scale * rng.uniform(0.20, 0.88) * (0.55 + 0.055 * k)
        vy, vz = scale * rng.uniform(-0.18, 0.18), scale * rng.uniform(0.04, 0.28)
        r0 = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), "XYZ")
        f_a = f_fire + (k // 6)
        for fr in (f_a, f_a + 2, f_a + 8, f_a + 18, f_a + 32, f_end):
            if fr > f_end:
                continue
            dt = max(0.0, (fr - f_a) / 60.0)
            drag = (1.0 - math.exp(-3.6 * dt)) / 3.6
            puff.location = Vector((0.018 * scale + vx * drag, vy * drag, vz * drag + 0.014 * scale * dt))
            s = (0.32 + 2.05 * (drag / 0.278)) * (0.85 + 0.18 * (k % 4))
            puff.scale = Vector((s * 1.45, s * 0.84, s * 0.96))
            puff.rotation_euler = Euler((r0.x + dt * 2.5, r0.y + dt * 1.7, r0.z - dt * 2.1), "XYZ")
            for ch in ("location", "scale", "rotation_euler"):
                puff.keyframe_insert(ch, frame=fr)
        SA.set_fcurve_interp(puff, "BEZIER")
        pk_op = 0.62 if k < 7 else (0.48 if k < 13 else 0.36)
        _kf_val(m_p, "SmokeOpacity", [(f_a, 0.0), (f_a + 2, pk_op), (f_a + 12, pk_op * 0.85), (f_a + 26, pk_op * 0.50), (f_end, 0.0)])
        _kf_val(m_p, "SmokeFlashGlow", [(f_a, 0.0), (f_a + 1, 2.8 if k < 5 else 0.85), (f_a + 4, 0.42), (f_a + 8, 0.0)])
        SA.keyframe_visibility(puff, [(f_a, f_end)], total_frames=total_frames)
        puffs.append(puff)

    for fr, dx, s_r, s_x in ((f_fire, 0.018, 0.55, 0.65), (f_fire + 3, 0.052, 1.45, 0.90), (f_fire + 10, 0.098, 2.35, 1.15), (f_fire + 24, 0.155, 3.25, 1.35), (f_end, 0.210, 3.85, 1.50)):
        if fr > f_end:
            continue
        ring_obj.location = Vector((dx * scale, 0.0, 0.008 * scale * max(0, fr - f_fire) / 20.0))
        ring_obj.scale = Vector((s_x, s_r, s_r))
        ring_obj.keyframe_insert("location", frame=fr)
        ring_obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ring_obj, "BEZIER")
    _kf_val(m_ring, "SmokeOpacity", [(f_fire, 0.0), (f_fire + 2, 0.68), (f_fire + 12, 0.48), (f_end, 0.0)])
    _kf_val(m_ring, "SmokeFlashGlow", [(f_fire, 1.4), (f_fire + 3, 0.25), (f_fire + 7, 0.0)])
    SA.keyframe_visibility(ring_obj, [(f_fire, f_end)], total_frames=total_frames)
    return {"root": root, "ring": ring_obj, "puffs": puffs}
