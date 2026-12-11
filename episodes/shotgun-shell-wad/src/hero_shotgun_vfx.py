"""hero_shotgun_vfx.py — Primer Flash, Bore Plasma, Crisp Muzzle Starburst, Open-Torus Blast Ring, 36 Embers & Pellet Streaks (<= 330 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import shotgun_contract as C
import studio_animation as SA

_BORE_SAFE_R, _SHELL_SAFE_R, _EMBER_COUNT = 0.00845, 0.00855, 36
_AMBER_RGB = (1.0, 0.42, 0.035)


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
    bm.to_mesh(mesh); bm.free(); mesh.update()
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
    n_u: int = 26, n_t: int = 26, flip_winding: bool = False,
) -> Any:
    bm = bmesh.new()
    rings = [
        [bm.verts.new((x_fn(i / float(n_u)),
                       max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                       max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t)))
         for j in range(n_t)]
        for i in range(1, n_u)
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole)) if is_end
                   else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j])))
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _loft_open_lathe_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float], float],
    n_u: int = 12, n_t: int = 14,
) -> Any:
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


def _loft_open_torus_x(
    name: str, mat: Any, col: Any, r_major: float, r_minor: float, n_maj: int = 44, n_min: int = 18,
) -> Any:
    """Tight open-torus annular Mach blast ring centered on X axis (frames exiting wad cleanly)."""
    bm, rings = bmesh.new(), []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / float(n_maj)
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(n_min):
            ph = -0.82 * math.pi + 1.64 * math.pi * j / float(n_min - 1)
            rr = r_major + r_minor * math.cos(ph)
            ring.append(bm.verts.new((r_minor * 0.72 * math.sin(ph), rr * ct, rr * st)))
        rings.append(ring)
    for i in range(n_maj):
        r0, r1 = rings[i], rings[(i + 1) % n_maj]
        for j in range(n_min - 1):
            bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1])).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_vapor_shader(
    name: str, local_root: Any, tint: tuple[float, float, float, float], opacity: float, em_str: float,
    ring_mode: bool = False,
) -> Any:
    """Feathered delicate vapor/ring shader (local-space 3D Noise + Facing + mandatory Shadow Bypass)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = (
        (54.0, 7.0, 0.62) if ring_mode else (46.0, 6.0, 0.58)
    )
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    fade_l = nt.nodes.new("ShaderNodeMapRange"); fade_l.interpolation_type, fade_l.clamp = "SMOOTHSTEP", True
    fade_l.inputs["From Min"].default_value, fade_l.inputs["From Max"].default_value = (0.04, 0.32) if ring_mode else (0.0, 0.28)
    nt.links.new(sep.outputs["X"], fade_l.inputs["Value"])
    fade_r = nt.nodes.new("ShaderNodeMapRange"); fade_r.interpolation_type, fade_r.clamp = "SMOOTHSTEP", True
    fade_r.inputs["From Min"].default_value, fade_r.inputs["From Max"].default_value = (0.68, 0.96) if ring_mode else (0.58, 1.0)
    fade_r.inputs["To Min"].default_value, fade_r.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep.outputs["X"], fade_r.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42 if ring_mode else 0.34
    inv_f = nt.nodes.new("ShaderNodeMath"); inv_f.operation, inv_f.use_clamp = "SUBTRACT", True
    inv_f.inputs[0].default_value = 1.0; nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])
    soft_f = nt.nodes.new("ShaderNodeMath"); soft_f.operation, soft_f.use_clamp = "POWER", True
    soft_f.inputs[1].default_value = 1.35 if ring_mode else 1.15; nt.links.new(inv_f.outputs["Value"], soft_f.inputs[0])

    def _mul(a: Any, b: Any = None, bv: float | None = None, cl: bool = False) -> Any:
        m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = "MULTIPLY", cl
        nt.links.new(a, m.inputs[0])
        if b is not None:
            nt.links.new(b, m.inputs[1])
        elif bv is not None:
            m.inputs[1].default_value = bv
        return m.outputs["Value"]

    m_op = _mul(_mul(_mul(fade_l.outputs["Result"], fade_r.outputs["Result"]), soft_f.outputs["Value"]), ns.outputs["Fac"])
    m_op = _mul(m_op, bv=float(opacity), cl=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = tint, 0.68
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = tint, float(em_str)
    tr, mix1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_op, mix1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    lp, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_sh.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_primer_and_bore_plasma(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Volumetric primer flash (f=156..200), expanding bore plasma behind wad (f=195..526) & bore smoke."""
    tf = C.TOTAL_FRAMES
    primer = _loft_closed_x(
        "VFX_Primer_Flash", _mat(mats, "blast_fire_vol"), col, lambda u: 0.024 * u,
        lambda u, th: _soft_cap(0.0080 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 8.0 * u)), _SHELL_SAFE_R), 24, 24,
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
        c0, c1 = math.sin(0.5 * math.pi * min(1.0, u / 0.07)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12))
        w = 0.08 * math.sin(3.0 * th + 10.0 * u) + 0.04 * math.cos(4.0 * th - 12.0 * u)
        return _soft_cap(_BORE_SAFE_R * c0 * c1 * (0.86 + 0.14 * math.sin(math.pi * u)) * (1.0 + min(c0, c1) * w), _BORE_SAFE_R)

    plasma = _loft_closed_x("VFX_Propellant_Plasma", _mat(mats, "blast_fire_vol"), col, lambda u: -u, _bore_r, 32, 26, flip_winding=True)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Trail", _mat(mats, "blast_smoke_vol", "blast_fire_vol"), col, lambda u: -u, _bore_r, 30, 24, flip_winding=True)
    for obj, f0, f1, max_len, rad_mul, spin in ((plasma, 195, 526, 0.250, 0.96, 0.075), (smoke, 225, 565, 0.340, 0.96, -0.040)):
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 205, 255, 385, 515, f1}):
            st = C.gas_cloud_state(float(f))
            x1 = min(C.MUZZLE_X - 0.002, st["bore_fill_x1"] - 0.001)
            lx = max(0.012, min(x1 - st["bore_fill_x0"], max_len))
            syz = max(0.10, rad_mul * SA.lerp(0.45, 1.0, SA.smoothstep(f0, f0 + 18, f)) * (1.0 - 0.72 * SA.smoothstep(f1 - 38, f1, f)))
            _key(obj, f, loc=(x1, 0.0, 0.0), rot=(spin * (f - f0), 0.0, 0.0), scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
    return primer, plasma, smoke


def _build_muzzle_starburst_and_ring(col: Any, mats: dict[str, Any], ring_mat: Any) -> tuple[Any, Any, Any]:
    """Crisp radial AgX amber-gold muzzle starburst, tight feathered open-torus blast ring & subtle lip smoke."""
    tf = C.TOTAL_FRAMES
    def _star_r(u: float, th: float) -> float:
        env = max(0.0, math.sin(math.pi * u)) ** 0.75
        jets = 1.0 + 0.56 * math.sin(7.0 * th + 2.4 * u) + 0.28 * math.cos(5.0 * th - 4.0 * u) + 0.16 * math.sin(11.0 * th)
        return max(0.0015, (0.007 + 0.025 * env) * max(0.28, jets))

    star = _loft_closed_x("VFX_Muzzle_Starburst", _mat(mats, "muzzle_starburst", "blast_fire_vol"), col,
                          lambda u: 0.044 * (max(0.0, u) ** 1.15), _star_r, 24, 48)
    star.location = (C.MUZZLE_X + 0.001, 0.0, 0.0)
    for f in sorted(set(range(514, 568, 2)) | {515, 520, 528, 542, 566}):
        s = max(0.04, SA.lerp(0.22, 1.08, SA.smoothstep(514, 522, f)) * (0.12 + 0.88 * (1.0 - SA.smoothstep(528, 566, f))))
        _key(star, f, rot=(0.11 * (f - 515), 0.0, 0.0), scale=(s * 0.92, s * 1.12, s * 1.12))
    SA.set_fcurve_interp(star, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(star, [(515, 566)], total_frames=tf)

    ring = _loft_open_torus_x("VFX_Muzzle_Blast_Ring", ring_mat, col, r_major=0.022, r_minor=0.0046, n_maj=44, n_min=18)
    for f in sorted(set(range(515, 580, 3)) | {515, 524, 538, 558, 578}):
        u = SA.smoothstep(515, 578, f)
        rad_s = SA.lerp(0.75, 2.75, u)
        thick_s = SA.lerp(0.85, 1.35, SA.smoothstep(515, 542, f)) * (1.0 - 0.82 * SA.smoothstep(546, 578, f))
        _key(ring, f, loc=(C.MUZZLE_X + 0.006 + 0.042 * u, 0.0, 0.0),
             rot=(0.05 * (f - 515), 0.0, 0.0), scale=(max(0.08, thick_s), rad_s, rad_s))
    SA.set_fcurve_interp(ring, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(ring, [(515, 578)], total_frames=tf)

    smoke = _loft_closed_x(
        "VFX_Muzzle_Smoke_Wake", _mat(mats, "blast_smoke_vol"), col, lambda u: 0.055 * u,
        lambda u, th: (0.006 + 0.015 * math.sin(math.pi * u)) * (1.0 + 0.20 * math.sin(4.0 * th + 5.0 * u)), 20, 22,
    )
    for f in sorted(set(range(518, 650, 8)) | {518, 540, 575, 615, 648}):
        drift = SA.smoothstep(518, 648, f)
        s = max(0.08, SA.lerp(0.25, 0.92, SA.smoothstep(518, 548, f)) * (0.15 + 0.85 * (1.0 - SA.smoothstep(565, 648, f))))
        _key(smoke, f, loc=(C.MUZZLE_X - 0.003 + 0.012 * drift, 0.003 * drift, 0.008 * drift),
             rot=(0.02 * (f - 518), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(518, 648)], total_frames=tf)
    return star, ring, smoke


def _build_muzzle_ember_sparks(col: Any, mats: dict[str, Any]) -> list[Any]:
    """36 incandescent ballistic micro-ember sparks bursting cleanly around the muzzle exit (f=515..648)."""
    tf, rng, e_mat, sparks = C.TOTAL_FRAMES, random.Random(120042), _mat(mats, "ember_spark", "muzzle_starburst"), []
    for idx in range(_EMBER_COUNT):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= 0.0034; v.co.y *= 0.00055; v.co.z *= 0.00055
        sp = _finish_mesh(f"VFX_Ember_Spark_{idx:02d}", bm, e_mat, col, cast_shadow=False)
        phi, cone, spd = (2.0 * math.pi * idx / float(_EMBER_COUNT)) + rng.uniform(-0.12, 0.12), math.radians(rng.uniform(14.0, 48.0)), rng.uniform(0.11, 0.34)
        vx, vy, vz = spd * math.cos(cone), spd * math.sin(cone) * math.cos(phi), spd * math.sin(cone) * math.sin(phi)
        r0, f_end, sz_base = rng.uniform(0.006, 0.011), rng.randint(572, 648), rng.uniform(0.65, 1.35)
        rot_e = Vector((1.0, 0.0, 0.0)).rotation_difference(Vector((vx, vy, vz)).normalized()).to_euler("XYZ")
        for f in sorted({515, 520, 530, 545, 565, min(f_end, 595), f_end}):
            u = SA.clamp((f - 515.0) / max(1.0, float(f_end - 515)), 0.0, 1.0)
            drag = 1.0 - (1.0 - u) * (1.0 - u)
            sc = max(0.05, sz_base * SA.smoothstep(514, 519, f) * (1.0 - 0.90 * SA.smoothstep(515 + 0.45 * (f_end - 515), f_end, f)))
            _key(sp, f, loc=(C.MUZZLE_X + 0.002 + vx * drag, r0 * math.cos(phi) + vy * drag, r0 * math.sin(phi) + vz * drag - 0.018 * (u * u)),
                 rot=(rot_e.x, rot_e.y, rot_e.z), scale=(sc * (1.2 - 0.5 * u), sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(sp, [(515, f_end)], total_frames=tf)
        sparks.append(sp)
    return sparks


def _build_pellet_vapor_wakes(col: Any, wake_mat: Any) -> list[Any]:
    """9 subtle, delicate supersonic vapor streaks trailing the gleaming 00-buckshot pellets (f=522..960)."""
    tf, wakes = C.TOTAL_FRAMES, []
    kfs = sorted(set(range(522, tf + 1, 8)) | {522, 540, 570, 635, 760, 860, tf})
    for idx in range(C.PELLET_COUNT):
        obj = _loft_open_lathe_x(f"VFX_Pellet_Wake_{idx}", wake_mat, col, lambda u: -0.040 * u, lambda u: 0.0011 + 0.0010 * u, 12, 14)
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            ff = float(f)
            p_cur, p_prv = Vector(C.pellet_pos(ff, idx)), Vector(C.pellet_pos(max(515.0, ff - 2.0), idx))
            vel = p_cur - p_prv
            dir_v = vel.normalized() if vel.length > 1e-6 else Vector((1.0, 0.0, 0.0))
            rot = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((rot.x, rot.y, rot.z), prev_e)
            tr = C.gas_cloud_state(ff)["pellet_trails"]
            lx = max(0.18, SA.lerp(0.25, 1.05, SA.smoothstep(522, 660, f)) * (0.40 + 0.60 * tr))
            syz = max(0.18, 0.45 + 0.55 * tr)
            _key(obj, f, loc=tuple(p_cur - dir_v * 0.0045), rot=prev_e, scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(522, tf)], total_frames=tf)
        wakes.append(obj)
    return wakes


def _build_ignition_lights(col: Any) -> tuple[Any, Any]:
    """Focused warm amber primer (f=156..245) & crisp muzzle flash (f=515..575) POINT lights."""
    tf, lights = C.TOTAL_FRAMES, []
    specs = (
        ("VFX_Primer_Ignition_Light", (-0.068, -0.015, 0.004), 0.010,
         ((1, 0.0), (154, 0.0), (158, 55.0), (185, 55.0), (215, 26.0), (245, 0.0), (tf, 0.0))),
        ("VFX_Muzzle_Blast_Light", (0.478, -0.022, 0.008), 0.018,
         ((1, 0.0), (513, 0.0), (517, 62.0), (534, 52.0), (552, 18.0), (575, 0.0), (tf, 0.0))),
    )
    for name, loc, soft_r, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.shadow_soft_size = _AMBER_RGB, soft_r
        lo = bpy.data.objects.new(name, ld); lo.location = loc; col.objects.link(lo)
        for f, pwr in keys:
            ld.energy = pwr; ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",)); lights.append(lo)
    return lights[0], lights[1]


def build_hero_shotgun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build primer flash, bore plasma, radial AgX starburst, open-torus blast ring, 36 embers & pellet streaks."""
    hero_root = local_roots.get("hero")
    ring_mat = _build_vapor_shader("Mat_Shotgun_Mach_Blast_Ring", hero_root, (0.97, 0.91, 0.80, 1.0), 0.24, 0.30, ring_mode=True)
    wake_mat = _build_vapor_shader("Mat_Shotgun_Pellet_Wake", hero_root, (0.94, 0.92, 0.88, 1.0), 0.085, 0.14, ring_mode=False)
    primer, bore_plasma, bore_smoke = _build_primer_and_bore_plasma(col, mats)
    starburst, blast_ring, muzzle_smoke = _build_muzzle_starburst_and_ring(col, mats, ring_mat)
    embers = _build_muzzle_ember_sparks(col, mats)
    pellet_wakes = _build_pellet_vapor_wakes(col, wake_mat)
    primer_light, muzzle_light = _build_ignition_lights(col)
    return {
        "primer_flash": primer, "propellant_plasma": bore_plasma, "bore_smoke": bore_smoke,
        "muzzle_starburst": starburst, "blast_ring": blast_ring, "muzzle_smoke": muzzle_smoke,
        "ember_sparks": embers, "pellet_wakes": pellet_wakes,
        "primer_light": primer_light, "muzzle_light": muzzle_light,
        "all_objects": [primer, bore_plasma, bore_smoke, starburst, blast_ring, muzzle_smoke, *embers, *pellet_wakes, primer_light, muzzle_light],
    }
