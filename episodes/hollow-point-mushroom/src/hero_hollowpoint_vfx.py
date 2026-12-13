"""hero_hollowpoint_vfx.py — Center-Mass Cloth Crater, Linear Mach Air-Wake, Hydraulic Wedge & Seam-Free Cavitation (<= 255 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import studio_animation as SA

_S = C.BULLET_RADIUS_M / 0.0074
_FLASH_LIGHT_POS = (0.175, -0.085, C.BORE_Z + 0.055)
_FLASH_RGB = (1.0, 0.50, 0.14)
_CAVITY_START_X = 0.068  # Strictly inside recoiled chest front (ZERO protrusion outside jacket!)
_CHEST_NORM = Vector((-0.680, -0.680, 0.240)).normalized()
_CHEST_ROT = tuple(_CHEST_NORM.to_track_quat("-X", "Z").to_euler("XYZ"))
# Tightly aligned to penetrating copper hollow-point nose on upper sternum chest front at f=260..262!
_IMPACT_POS = Vector((0.058, -0.002, C.BORE_Z + 0.002))


def _mat(mats: dict[str, Any], key: str, fallback: str = "cavity_wall_glass") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 32, n_t: int = 28, parent: Any = None) -> Any:
    bm = bmesh.new()
    rings = [
        [bm.verts.new((
            x_fn(i / float(n_u)),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
        )) for j in range(n_t)]
        for i in range(1, n_u)
    ]
    for i in range(len(rings) - 1):
        for j in range(n_t):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % n_t], rings[i + 1][(j + 1) % n_t], rings[i + 1][j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            bm.faces.new((ring[j], ring[(j + 1) % n_t], pole) if is_end else (pole, ring[(j + 1) % n_t], ring[j])).smooth = True
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _build_mach_air_wake(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Sleek linear supersonic Schlieren Mach air-wake cone trailing behind flying 9mm bullet (ZERO blunt glove!)."""
    tf, bm, n_u, n_t = C.TOTAL_FRAMES, bmesh.new(), 28, 40
    rings = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        x = C.lerp(0.010, -0.095, u)
        # Pure linear oblique Mach shock angle (zero parabolic finger bulb, tiny micro-shimmer only)
        r = 0.0092 + 0.044 * u + 0.00025 * math.sin(10.0 * math.pi * u) * u
        rings.append([bm.verts.new((x, r * math.cos(2.0 * math.pi * it / n_t), r * math.sin(2.0 * math.pi * it / n_t))) for it in range(n_t)])
    for iu in range(n_u):
        for it in range(n_t):
            bm.faces.new((rings[iu][it], rings[iu][(it + 1) % n_t], rings[iu + 1][(it + 1) % n_t], rings[iu + 1][it])).smooth = True
    wake = _finish_vfx_mesh("VFX_Bullet_Mach_Wake", bm, _mat(mats, "mach_wake"), col, parent=parent, cast_shadow=False)
    for f in sorted(set(range(34, 260, 4)) | {35, 115, 185, 258}):
        ff = float(f)
        s = max(0.05, C.smoothstep(35.0, 62.0, ff) * (1.0 - C.smoothstep(238.0, 258.0, ff)))
        _key(wake, f, loc=(C.bullet_x(ff), C.BORE_Y, C.BORE_Z), rot=(0.06 * ff, 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wake, [(35, 258)], total_frames=tf)
    return wake


def _build_impact_crater_and_fibers(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, list[Any]]:
    """Center-mass recessed matte black torn-cloth impact crater with sharp ripples + 32 torn fibers (ZERO grey disc!)."""
    tf, bm_d, nr, nt = C.TOTAL_FRAMES, bmesh.new(), 22, 48
    rings = []
    for ir in range(1, nr + 1):
        u = ir / float(nr)
        r_ring = 0.003 + 0.029 * u
        ring = []
        for it in range(nt):
            th = 2.0 * math.pi * it / nt
            crater = 0.024 * math.exp(-3.6 * u)
            ripple = -0.0062 * math.sin(4.5 * math.pi * u) * (1.0 - 0.85 * u)
            fold = 0.0044 * math.sin(11.0 * th + 0.35) * math.sin(math.pi * u) * (1.0 - 0.30 * u)
            ring.append(bm_d.verts.new((crater + ripple + fold, r_ring * math.cos(th), r_ring * math.sin(th))))
        rings.append(ring)
    for ir in range(len(rings) - 1):
        for it in range(nt):
            bm_d.faces.new((rings[ir][it], rings[ir][(it + 1) % nt], rings[ir + 1][(it + 1) % nt], rings[ir + 1][it])).smooth = True
    dent = _finish_vfx_mesh("VFX_Jacket_Impact_Dent", bm_d, _mat(mats, "impact_dent_fabric"), col, parent=parent, cast_shadow=False)
    for f in (259, 260, 262, 266, 274, 286, 294):
        amp, rt = C.impact_ripple_amp(float(f)), C.impact_ripple_t(float(f))
        s, p_c = C.lerp(0.78, 1.12, rt), _IMPACT_POS + Vector((0.012, 0.006, -0.003)) * C.smoothstep(260.0, 268.0, float(f))
        _key(dent, f, loc=tuple(p_c), rot=_CHEST_ROT, scale=(max(0.55, amp * 1.18), s, s))
    SA.set_fcurve_interp(dent, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(dent, [(260, 294)], total_frames=tf)

    m_fab, burst = _mat(mats, "fabric_fiber"), []
    n_t = Vector((0.0, 0.0, 1.0)).cross(_CHEST_NORM).normalized()
    n_b = _CHEST_NORM.cross(n_t).normalized()
    for i in range(32):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=1.0)
        sx = 0.0085 + 0.0055 * ((i * 3) % 5) / 4.0
        for v in bm_p.verts:
            v.co = Vector((v.co.x * sx, v.co.y * 0.0018 + 0.0012 * (v.co.x**2) * (1.0 if i % 2 == 0 else -1.0), v.co.z * 0.0009))
        po = _finish_vfx_mesh(f"VFX_Impact_Fiber_{i:02d}", bm_p, m_fab, col, parent=parent, cast_shadow=False)
        phi, spd, cone = (i * 2.39996) % (2.0 * math.pi), 0.22 + 0.26 * ((i * 7) % 11) / 10.0, 0.32 + 0.54 * ((i * 5) % 9) / 8.0
        v_dir = (_CHEST_NORM * math.cos(cone * 0.65) + (n_t * math.cos(phi) + n_b * math.sin(phi)) * math.sin(cone)).normalized() * spd
        for f in (260, 262, 268, 280, 298, 316):
            dt, drag = (f - 260) / 60.0, 1.0 - math.exp(-((f - 260) / 60.0) * 3.2)
            sc = max(0.22, (1.0 - (f - 260) / 56.0) ** 0.68)
            p = _IMPACT_POS + v_dir * (0.014 + drag * 0.25) + Vector((0.0, 0.0, -0.14 * dt * dt))
            _key(po, f, loc=tuple(p), rot=(phi + 4.5 * dt, 1.1 * dt, phi), scale=(sc, sc, sc))
        SA.set_fcurve_interp(po, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(po, [(260, 316)], total_frames=tf)
        burst.append(po)
    return dent, burst


def _build_impact_sparks(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """26 crisp molten white-gold sparks erupting cleanly from center-mass upper sternum (ZERO flat grey dust disc!)."""
    tf, m_spk, sparks = C.TOTAL_FRAMES, _mat(mats, "impact_spark"), []
    n_t = Vector((0.0, 0.0, 1.0)).cross(_CHEST_NORM).normalized()
    n_b = _CHEST_NORM.cross(n_t).normalized()
    for i in range(26):
        bm_s = bmesh.new()
        bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=1.0)
        slen = 0.0082 + 0.0058 * ((i * 3) % 5) / 4.0
        for v in bm_s.verts:
            v.co = Vector((v.co.x * slen, v.co.y * 0.00080, v.co.z * 0.00080))
        so = _finish_vfx_mesh(f"VFX_Impact_Spark_{i:02d}", bm_s, m_spk, col, parent=parent, cast_shadow=False)
        phi, spd, cone = (i * 2.39996 + 0.25) % (2.0 * math.pi), 0.62 + 0.56 * ((i * 5) % 7) / 6.0, 0.30 + 0.62 * ((i * 3) % 5) / 4.0
        v_dir = (_CHEST_NORM * math.cos(cone * 0.55) + (n_t * math.cos(phi) + n_b * math.sin(phi)) * math.sin(cone)).normalized() * spd
        rot_e = tuple(v_dir.normalized().to_track_quat("X", "Z").to_euler("XYZ"))
        for f in (260, 261, 262, 265, 270, 278):
            dt, sc = (f - 260) / 60.0, max(0.08, (1.0 - (f - 260) / 18.0) ** 0.80)
            p = _IMPACT_POS + v_dir * (0.006 + 0.46 * dt) + Vector((0.0, 0.0, -0.18 * dt * dt))
            _key(so, f, loc=tuple(p), rot=rot_e, scale=(sc, sc, sc))
        SA.set_fcurve_interp(so, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(so, [(260, 278)], total_frames=tf)
        sparks.append(so)
    return sparks


def _build_chest_impact_shock(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Center-mass visceral chest entry impact: recessed matte crater, 32 fibers, 26 crisp sparks (ZERO grey disc!)."""
    tf = C.TOTAL_FRAMES
    ld = bpy.data.lights.new("Light_Chest_Impact_Flash", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.58, 0.14), 0.022, 0.0
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.26
    light_obj = bpy.data.objects.new("Light_Chest_Impact_Flash", ld)
    light_obj.location, light_obj.parent = tuple(_IMPACT_POS + _CHEST_NORM * 0.065), parent
    col.objects.link(light_obj)
    for f in (1, 258, 260, 262, 266, 274, 290, 320, tf):
        ld.energy = 5.5 * C.impact_ripple_amp(float(f))
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    dent, burst = _build_impact_crater_and_fibers(col, mats, parent)
    sparks = _build_impact_sparks(col, mats, parent)
    return {"impact_rings": [], "impact_light": light_obj, "impact_dent": dent, "impact_burst": burst, "impact_dust": [], "impact_sparks": sparks}


def _build_hydraulic_wedge(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Translucent pressurized fluid wedge flooding the 2.25x scooped-out hollow nose + 6 micro skive jets."""
    tf, mat_hyd = C.TOTAL_FRAMES, _mat(mats, "hydraulic_jet_vol", "cavity_wall_glass")

    def _wedge_r(u: float, th: float) -> float:
        c0, c1 = math.sin(0.5 * math.pi * min(1.0, u / 0.14)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        belly = (0.0038 * _S) * (0.68 + 0.50 * math.sin(math.pi * (max(0.0, u) ** 0.82)))
        return max(0.0002, belly * c0 * c1 * (1.0 + min(c0, c1) * (0.10 * math.sin(6.0 * th + 8.0 * u))))

    wedge = _loft_closed_x("VFX_Hydraulic_Wedge", mat_hyd, col, lambda u: C.lerp(0.0020 * _S, 0.0145 * _S, u), _wedge_r, 28, 24, parent=parent)
    bm_s = bmesh.new()
    for idx in range(C.PETAL_COUNT):
        phi = math.radians(idx * (360.0 / C.PETAL_COUNT) + 45.0)
        cp, sp, n_l, n_c = math.cos(phi), math.sin(phi), 10, 8
        rings = [[
            bm_s.verts.new((
                (C.lerp(0.0075, 0.0030, il / float(n_l)) + 0.0011 * math.sin(math.pi * il / float(n_l)) * math.cos(2.0 * math.pi * ic / n_c)) * _S,
                (C.lerp(0.0026, 0.0090, il / float(n_l)) * cp - 0.0011 * math.sin(math.pi * il / float(n_l)) * math.sin(2.0 * math.pi * ic / n_c) * sp) * _S,
                (C.lerp(0.0026, 0.0090, il / float(n_l)) * sp + 0.0011 * math.sin(math.pi * il / float(n_l)) * math.sin(2.0 * math.pi * ic / n_c) * cp) * _S,
            )) for ic in range(n_c)
        ] for il in range(1, n_l)]
        for il in range(len(rings) - 1):
            for ic in range(n_c):
                bm_s.faces.new((rings[il][ic], rings[il][(ic + 1) % n_c], rings[il + 1][(ic + 1) % n_c], rings[il + 1][ic])).smooth = True
        for p_end, ring, is_end in (((0.0075 * _S, 0.0026 * _S * cp, 0.0026 * _S * sp), rings[0], False), ((0.0030 * _S, 0.0090 * _S * cp, 0.0090 * _S * sp), rings[-1], True)):
            pole = bm_s.verts.new(p_end)
            for ic in range(n_c):
                bm_s.faces.new((ring[ic], ring[(ic + 1) % n_c], pole) if is_end else (pole, ring[(ic + 1) % n_c], ring[ic])).smooth = True
    spray = _finish_vfx_mesh("VFX_Hydraulic_Spray_Crown", bm_s, mat_hyd, col, parent=parent, cast_shadow=False)

    for f in sorted(set(range(286, 721, 4)) | set(range(475, 665, 3)) | {286, 340, 390, 485, 560, 670, 720}):
        ff, bx, w, bloom = float(f), C.bullet_x(float(f)), C.hydraulic_wedge_t(float(f)), C.petal_bloom_t(float(f))
        sx, syz = max(0.08, C.lerp(0.18, 0.92, w) * (1.0 - 0.35 * bloom)), max(0.08, C.lerp(0.24, 0.90, w) * (1.0 + 0.62 * bloom))
        _key(wedge, f, loc=(bx, C.BORE_Y, C.BORE_Z), rot=(0.06 * (f - 260), 0.0, 0.0), scale=(sx, syz, syz))
        sp_env = w * C.smoothstep(320.0, 435.0, ff) * (1.0 - 0.85 * C.smoothstep(580.0, 700.0, ff))
        sp_r = max(0.05, (0.28 + 0.78 * bloom) * max(0.08, sp_env))
        _key(spray, f, loc=(bx, C.BORE_Y, C.BORE_Z), rot=(C.bullet_spin_rad(ff), 0.0, 0.0), scale=(max(0.08, sp_env), sp_r, sp_r))
    SA.set_fcurve_interp((wedge, spray), interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wedge, [(286, 720)], total_frames=tf)
    SA.keyframe_visibility(spray, [(320, 700)], total_frames=tf)
    return wedge, spray


def _build_stretch_cavity(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Seam-free dual-end-faded Fresnel cavitation cavity (`u in [0..1]`, ZERO cellophane cut-off or soap bubbles)."""
    tf, mat_cav = C.TOTAL_FRAMES, _mat(mats, "cavity_wall_glass")
    bm, coords, max_r = bmesh.new(), [], 1e-6
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        u = C.clamp(0.5 * (nx + 1.0), 0.0, 1.0)
        ei, eo = math.sin(0.5 * math.pi * min(1.0, u / 0.18)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.20))
        base_r = max(0.02, ei * eo * (0.26 + 1.74 * (max(0.0, u) ** 0.65) * (max(0.0, 1.0 - u) ** 0.40)))
        th = math.atan2(nz, ny)
        rip = 0.078 * math.sin(6.0 * th + 12.0 * u) + 0.052 * math.cos(4.0 * th - 18.0 * u) + 0.032 * math.sin(20.0 * u)
        r_raw = max(1e-4, base_r * (1.0 + min(ei, eo) * rip))
        max_r = max(max_r, r_raw)
        coords.append((v, u, r_raw, math.cos(th), math.sin(th)))
    for v, u, r_raw, ct, st in coords:
        v.co = Vector((u, (r_raw / max_r) * ct, (r_raw / max_r) * st))
    cavity = _finish_vfx_mesh("VFX_Stretch_Cavity", bm, mat_cav, col, parent=parent, cast_shadow=False)

    for f in sorted(set(range(370, tf + 1, 4)) | set(range(480, 700, 3)) | set(range(730, 825, 2)) | {370, 485, 540, 620, 670, 735, 755, 762, 768, 808, 860, tf}):
        ff = float(f)
        x_end = max(_CAVITY_START_X + 0.012, C.bullet_x(ff) - 0.002)
        cav_len = max(0.012, x_end - _CAVITY_START_X)
        base_cav = C.cavity_radius(ff)
        r_cav = max(0.014, min(0.050, base_cav * 0.76 + 0.012 * C.cavity_flash_intensity(ff)))
        _key(cavity, f, loc=(_CAVITY_START_X, C.BORE_Y, C.BORE_Z), rot=(0.014 * min(max(0.0, ff - 360.0), 500.0), 0.0, 0.0), scale=(cav_len, r_cav, r_cav))
    SA.set_fcurve_interp(cavity, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(cavity, [(370, 814)], total_frames=tf)
    return cavity


def _build_collapse_flash_light(col: Any, parent: Any) -> Any:
    """Subtle warm amber rim-bounce light peaking at collapse f=760 (ZERO bright-white torus shock rings!)."""
    tf = C.TOTAL_FRAMES
    ld = bpy.data.lights.new("VFX_Cavitation_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = _FLASH_RGB, 0.045, 0.0
    light_obj = bpy.data.objects.new("VFX_Cavitation_Flash_Light", ld)
    light_obj.location, light_obj.parent = _FLASH_LIGHT_POS, parent
    col.objects.link(light_obj)
    for f in sorted(set(range(746, 836, 4)) | {1, 745, 760, 762, 835, tf}):
        ld.energy = 4.2 * C.cavity_flash_intensity(float(f))
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return light_obj


def build_hero_hollowpoint_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble linear Mach air-wake, clean center-mass impact crater, hydraulic wedge & seam-free cavitation."""
    parent = local_roots.get("hero")
    mach_wake = _build_mach_air_wake(col, mats, parent)
    impact = _build_chest_impact_shock(col, mats, parent)
    wedge, spray = _build_hydraulic_wedge(col, mats, parent)
    cavity = _build_stretch_cavity(col, mats, parent)
    flash_light = _build_collapse_flash_light(col, parent)
    return {**impact, "mach_wake": mach_wake, "hydraulic_wedge": wedge, "hydraulic_spray": spray, "stretch_cavity": cavity, "collapse_shock_rings": [], "cavitation_flash_light": flash_light, "bubbles": []}
