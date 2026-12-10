"""hero_shotgun_vfx.py — Volumetric Primer Flash, Bore Propellant Plasma, Muzzle Shock Cone, Smoke & 9 Pellet Wakes."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import shotgun_contract as C
import studio_animation as SA

_BORE_SAFE_R = 0.00845       # Strictly < C.BORE_RADIUS (0.009265m) inside sapphire barrel
_SHELL_SAFE_R = 0.00855      # Strictly < ruby shell R_in (0.00935m)
_AMBER_RGB = (1.0, 0.40, 0.04)  # AgX molten amber-orange (ZERO pink/white blowout)


def _soft_cap(val: float, limit: float, margin: float = 0.0007) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 28, n_t: int = 26, flip_winding: bool = False,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local X."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u, x = i / float(n_u), x_fn(i / float(n_u))
        rings.append([
            bm.verts.new((
                x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
            )) for j in range(n_t)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (
                ((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole))
                if is_end else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j]))
            )
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _loft_open_lathe_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float], float],
    n_u: int = 20, n_t: int = 28,
) -> Any:
    """Feathered open-ended condensation/shock lathe along local X (ZERO solid caps, shadow-bypassed)."""
    bm = bmesh.new()
    rings = [
        [bm.verts.new((x_fn(i / float(n_u)), r_fn(i / float(n_u)) * math.cos(2.0 * math.pi * j / n_t),
                       r_fn(i / float(n_u)) * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)]
        for i in range(n_u + 1)
    ]
    for i in range(n_u):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_vapor_shader(name: str, local_root: Any, tint: tuple[float, float, float, float], opacity: float, em_str: float) -> Any:
    """Wispy feathered supersonic condensation/vapor shader (local-space Noise + Facing + Shadow Bypass)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 38.0, 6.0, 0.60
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Fade smoothly to 0 at both X=0 and X=1 ends of open lathe (zero sharp geometric rim)
    fade_l = nt.nodes.new("ShaderNodeMapRange"); fade_l.interpolation_type, fade_l.clamp = "SMOOTHSTEP", True
    fade_l.inputs["From Min"].default_value, fade_l.inputs["From Max"].default_value = 0.0, 0.22
    nt.links.new(sep.outputs["X"], fade_l.inputs["Value"])
    fade_r = nt.nodes.new("ShaderNodeMapRange"); fade_r.interpolation_type, fade_r.clamp = "SMOOTHSTEP", True
    fade_r.inputs["From Min"].default_value, fade_r.inputs["From Max"].default_value = 0.68, 1.0
    fade_r.inputs["To Min"].default_value, fade_r.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep.outputs["X"], fade_r.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    m_end = nt.nodes.new("ShaderNodeMath"); m_end.operation = "MULTIPLY"
    nt.links.new(fade_l.outputs["Result"], m_end.inputs[0]); nt.links.new(fade_r.outputs["Result"], m_end.inputs[1])
    m_edge = nt.nodes.new("ShaderNodeMath"); m_edge.operation = "MULTIPLY"
    nt.links.new(m_end.outputs["Value"], m_edge.inputs[0]); nt.links.new(lw.outputs["Facing"], m_edge.inputs[1])
    m_tex = nt.nodes.new("ShaderNodeMath"); m_tex.operation = "MULTIPLY"
    nt.links.new(m_edge.outputs["Value"], m_tex.inputs[0]); nt.links.new(ns.outputs["Fac"], m_tex.inputs[1])
    m_op = nt.nodes.new("ShaderNodeMath"); m_op.operation, m_op.use_clamp = "MULTIPLY", True
    m_op.inputs[1].default_value = float(opacity)
    nt.links.new(m_tex.outputs["Value"], m_op.inputs[0])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = 0.65
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = tint
        bsdf.inputs["Emission Strength"].default_value = float(em_str)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix1 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_op.outputs["Value"], mix1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    # Mandatory shadow bypass
    lp, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_sh.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_primer_and_bore_plasma(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Volumetric primer flash (f=156..200), expanding bore plasma behind wad (f=195..530) & bore smoke."""
    tf = C.TOTAL_FRAMES
    primer = _loft_closed_x(
        "VFX_Primer_Flash", _mat(mats, "blast_fire_vol"), col,
        lambda u: 0.024 * u,
        lambda u, th: _soft_cap(0.0080 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 8.0 * u)), _SHELL_SAFE_R),
        24, 24,
    )
    primer.location = (C.PRIMER_X + 0.0025, 0.0, 0.0)
    for f in sorted(set(range(155, 202, 2)) | {155, 156, 160, 174, 200}):
        pf = C.gas_cloud_state(float(f))["primer_flash"]
        sx = max(0.08, SA.lerp(0.18, 1.12, SA.smoothstep(155, 166, f)) * (1.0 - 0.72 * SA.smoothstep(182, 200, f)))
        syz = max(0.08, (0.28 + 0.80 * pf) * (1.0 - 0.70 * SA.smoothstep(186, 200, f)))
        _key(primer, f, rot=(0.18 * (f - 155), 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(primer, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(primer, [(156, 200)], total_frames=tf)

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.07))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12))
        w = 0.08 * math.sin(3.0 * th + 10.0 * u) + 0.04 * math.cos(4.0 * th - 12.0 * u)
        return _soft_cap(_BORE_SAFE_R * c0 * c1 * (0.86 + 0.14 * math.sin(math.pi * u)) * (1.0 + min(c0, c1) * w), _BORE_SAFE_R)

    plasma = _loft_closed_x("VFX_Propellant_Plasma", _mat(mats, "blast_fire_vol"), col, lambda u: -u, _bore_r, 32, 26, flip_winding=True)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Trail", _mat(mats, "blast_smoke_vol", "blast_fire_vol"), col, lambda u: -u, _bore_r, 30, 24, flip_winding=True)
    for obj, f0, f1, max_len, rad_mul, spin in (
        (plasma, 195, 530, 0.250, 0.96, 0.075),
        (smoke, 225, 575, 0.360, 0.98, -0.040),
    ):
        kfs = sorted(set(range(f0, f1 + 1, 4)) | {f0, 205, 255, 385, 515, f1})
        for f in kfs:
            st = C.gas_cloud_state(float(f))
            x1 = min(C.MUZZLE_X - 0.002, st["bore_fill_x1"] - 0.001)
            lx = max(0.012, min(x1 - st["bore_fill_x0"], max_len))
            rise = SA.smoothstep(f0, f0 + 18, f)
            fade = SA.smoothstep(f1 - 45, f1, f)
            syz = max(0.10, rad_mul * SA.lerp(0.45, 1.0, rise) * (1.0 - 0.72 * fade))
            _key(obj, f, loc=(x1, 0.0, 0.0), rot=(spin * (f - f0), 0.0, 0.0), scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
    return primer, plasma, smoke


def _build_muzzle_blast_and_shock(col: Any, mats: dict[str, Any], shock_mat: Any) -> tuple[Any, Any, Any]:
    """Muzzle crown flash (f=515..610), supersonic Mach shock cone (f=515..610) & billowing smoke wake."""
    tf = C.TOTAL_FRAMES
    crown = _loft_closed_x(
        "VFX_Muzzle_Crown_Flash", _mat(mats, "blast_fire_vol"), col,
        lambda u: 0.125 * u,
        lambda u, th: (0.008 + 0.044 * math.sin(math.pi * u)) * (1.0 + 0.30 * math.sin(5.0 * th + 6.0 * u) + 0.14 * math.cos(3.0 * th - 9.0 * u)),
        26, 28,
    )
    crown.location = (C.MUZZLE_X + 0.003, 0.0, 0.0)
    for f in sorted(set(range(514, 612, 2)) | {515, 522, 535, 565, 610}):
        env = SA.lerp(0.20, 1.22, SA.smoothstep(515, 528, f)) * (1.0 - 0.94 * SA.smoothstep(542, 610, f))
        s = max(0.06, env)
        _key(crown, f, rot=(0.14 * (f - 515), 0.0, 0.0), scale=(s * 1.15, s, s))
    SA.set_fcurve_interp(crown, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(crown, [(515, 610)], total_frames=tf)

    shock = _loft_open_lathe_x(
        "VFX_Supersonic_Shock_Cone", shock_mat, col,
        lambda u: 0.095 * u,
        lambda u: 0.011 + 0.068 * u + 0.010 * math.sin(math.pi * u),
        20, 36,
    )
    shock.location = (C.MUZZLE_X + 0.004, 0.0, 0.0)
    for f in sorted(set(range(515, 612, 3)) | {515, 524, 540, 565, 610}):
        u = SA.smoothstep(515, 608, f)
        sx = SA.lerp(0.25, 1.85, u)
        syz = SA.lerp(0.28, 1.75, u) * (1.0 - 0.45 * SA.smoothstep(565, 610, f))
        _key(shock, f, loc=(C.MUZZLE_X + 0.004 + 0.055 * u, 0.0, 0.0), rot=(0.06 * (f - 515), 0.0, 0.0), scale=(sx, max(0.08, syz), max(0.08, syz)))
    SA.set_fcurve_interp(shock, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(shock, [(515, 610)], total_frames=tf)

    smoke = _loft_closed_x(
        "VFX_Muzzle_Smoke_Wake", _mat(mats, "blast_smoke_vol", "blast_fire_vol"), col,
        lambda u: 0.110 * u,
        lambda u, th: (0.008 + 0.032 * math.sin(math.pi * u)) * (1.0 + 0.18 * math.sin(4.0 * th + 5.0 * u) + 0.11 * math.cos(3.0 * th - 7.0 * u)),
        28, 28,
    )
    for f in sorted(set(range(518, 701, 6)) | {518, 535, 558, 580, 605, 635, 665, 695}):
        rise = SA.smoothstep(518, 558, f)
        fade = 1.0 - 0.86 * SA.smoothstep(580, 660, f) - 0.14 * SA.smoothstep(660, 698, f)
        drift = SA.smoothstep(518, 665, f)
        sx = SA.lerp(0.28, 0.96, rise) * SA.lerp(0.32, 1.0, max(0.0, fade))
        syz = SA.lerp(0.30, 0.90, rise) * max(0.14, fade)
        _key(smoke, f, loc=(C.MUZZLE_X - 0.006 + 0.014 * drift, 0.004 * drift, 0.010 * drift),
             rot=(0.018 * (f - 518), 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(518, 695)], total_frames=tf)
    return crown, shock, smoke


def _build_pellet_vapor_wakes(col: Any, wake_mat: Any) -> list[Any]:
    """9 supersonic vapor wakes trailing behind the spreading 00-buckshot pellets (f=520..960)."""
    tf = C.TOTAL_FRAMES
    wakes: list[Any] = []
    kfs = sorted(set(range(520, tf + 1, 6)) | {520, 535, 565, 635, 760, 860, tf})
    for idx in range(C.PELLET_COUNT):
        obj = _loft_open_lathe_x(
            f"VFX_Pellet_Wake_{idx}", wake_mat, col,
            lambda u: -0.095 * u,
            lambda u: 0.0028 + 0.0034 * u,
            14, 16,
        )
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            ff = float(f)
            p_cur = Vector(C.pellet_pos(ff, idx))
            p_prv = Vector(C.pellet_pos(max(515.0, ff - 2.0), idx))
            vel = p_cur - p_prv
            dir_v = vel.normalized() if vel.length > 1e-6 else Vector((1.0, 0.0, 0.0))
            rot = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((rot.x, rot.y, rot.z), prev_e)
            tr = C.gas_cloud_state(ff)["pellet_trails"]
            lx = max(0.18, SA.lerp(0.22, 1.35, SA.smoothstep(520, 660, f)) * (0.45 + 0.55 * tr))
            syz = max(0.18, 0.35 + 0.65 * tr)
            _key(obj, f, loc=tuple(p_cur - dir_v * 0.004), rot=prev_e, scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(520, tf)], total_frames=tf)
        wakes.append(obj)
    return wakes


def _build_ignition_lights(col: Any) -> tuple[Any, Any]:
    """Focused 55W warm amber primer (f=156..245) & muzzle blast (f=515..615) POINT lights."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Primer_Ignition_Light", (-0.068, -0.015, 0.004), 0.010,
         ((1, 0.0), (154, 0.0), (158, 55.0), (185, 55.0), (215, 26.0), (245, 0.0), (tf, 0.0))),
        ("VFX_Muzzle_Blast_Light", (0.485, -0.026, 0.008), 0.022,
         ((1, 0.0), (513, 0.0), (518, 55.0), (546, 55.0), (576, 22.0), (615, 0.0), (tf, 0.0))),
    )
    lights: list[Any] = []
    for name, loc, soft_r, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = _AMBER_RGB, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        for f, pwr in keys:
            ld.energy = pwr
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return lights[0], lights[1]


def build_hero_shotgun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build volumetric primer flash, propellant plasma, muzzle blast, shock cone, smoke & 9 pellet wakes."""
    hero_root = local_roots.get("hero")
    shock_mat = _build_vapor_shader("Mat_Shotgun_Supersonic_Shock", hero_root, (0.94, 0.88, 0.78, 1.0), 0.34, 0.45)
    wake_mat = _build_vapor_shader("Mat_Shotgun_Pellet_Wake", hero_root, (0.95, 0.90, 0.82, 1.0), 0.24, 0.28)
    primer, bore_plasma, bore_smoke = _build_primer_and_bore_plasma(col, mats)
    crown, shock, muzzle_smoke = _build_muzzle_blast_and_shock(col, mats, shock_mat)
    pellet_wakes = _build_pellet_vapor_wakes(col, wake_mat)
    primer_light, muzzle_light = _build_ignition_lights(col)
    return {
        "primer_flash": primer, "propellant_plasma": bore_plasma, "bore_smoke": bore_smoke,
        "muzzle_flash": crown, "shock_cone": shock, "muzzle_smoke": muzzle_smoke,
        "pellet_wakes": pellet_wakes, "primer_light": primer_light, "muzzle_light": muzzle_light,
        "all_objects": [primer, bore_plasma, bore_smoke, crown, shock, muzzle_smoke, *pellet_wakes, primer_light, muzzle_light],
    }
