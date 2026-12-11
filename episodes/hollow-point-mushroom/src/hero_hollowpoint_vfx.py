"""hero_hollowpoint_vfx.py — Chest-Impact Shock Rings, Hydraulic Wedge, X-Ray Stretch Cavity & Kinetic Energy Shockwaves (<= 315 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import studio_animation as SA

_FLASH_POS = (0.150, C.BORE_Y, C.BORE_Z)
_FLASH_LIGHT_POS = (0.150, -0.025, C.BORE_Z + 0.010)
_FLASH_RGB = (1.0, 0.54, 0.10)  # AgX-safe molten amber-gold energy dump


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


def _make_torus_x(name: str, r_min: float, mat: Any, col: Any, parent: Any, ax_scale: float = 0.60) -> Any:
    bm, n_t, n_c = bmesh.new(), 48, 12
    rings = [[
        bm.verts.new((
            ax_scale * r_min * math.sin(2.0 * math.pi * j / n_c),
            (1.0 + r_min * math.cos(2.0 * math.pi * j / n_c)) * math.cos(2.0 * math.pi * i / n_t),
            (1.0 + r_min * math.cos(2.0 * math.pi * j / n_c)) * math.sin(2.0 * math.pi * i / n_t),
        )) for j in range(n_c)
    ] for i in range(n_t)]
    for i in range(n_t):
        r0, r1 = rings[i], rings[(i + 1) % n_t]
        for j in range(n_c):
            jn = (j + 1) % n_c
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _loft_closed_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 34, n_t: int = 32, parent: Any = None) -> Any:
    bm = bmesh.new()
    rings = [[
        bm.verts.new((
            x_fn(i / float(n_u)),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
        )) for j in range(n_t)
    ] for i in range(1, n_u)]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _build_chest_impact_shock(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    """Explosive white-gold kinetic chest-impact shock rings + 65W warm impact flash @ f=260."""
    tf = C.TOTAL_FRAMES
    mat_imp = _mat(mats, "impact_shock_ring", "cavitation_flash")
    rings = [_make_torus_x(f"VFX_Chest_Impact_Ring_{i}", 0.16 - 0.02 * i, mat_imp, col, parent, ax_scale=0.55) for i in range(3)]
    for ro in rings:
        ro.location = (C.CHEST_ENTRY_X + 0.005, C.BORE_Y, C.BORE_Z)

    ld = bpy.data.lights.new("Light_Chest_Impact_Flash", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.72, 0.28), 0.045, 0.0
    light_obj = bpy.data.objects.new("Light_Chest_Impact_Flash", ld)
    light_obj.location, light_obj.parent = (C.CHEST_ENTRY_X - 0.08, -0.10, C.BORE_Z + 0.02), parent
    col.objects.link(light_obj)

    imp_node = mat_imp.node_tree.nodes.get("ImpactStrength") if (mat_imp and mat_imp.use_nodes and mat_imp.node_tree) else None
    kfs = sorted(set(range(258, 346, 2)) | {258, 260, 262, 265, 272, 290, 345})
    for f in kfs:
        ff = float(f)
        amp = C.impact_ripple_amp(ff)
        rt = C.impact_ripple_t(ff)
        ld.energy = 68.0 * amp
        ld.keyframe_insert("energy", frame=f)
        if imp_node is not None:
            imp_node.outputs[0].default_value = 16.0 * amp
            imp_node.outputs[0].keyframe_insert("default_value", frame=f)
        for idx, ro in enumerate(rings):
            u = C.clamp((rt - 0.10 * idx) / max(0.25, 1.0 - 0.10 * idx), 0.0, 1.0)
            r_cur = C.lerp(0.036, 0.175 - 0.022 * idx, u)
            sx = max(0.004, 0.058 * amp * (1.0 - 0.40 * u))
            _key(ro, f, rot=(0.08 * (f - 260), 0.0, math.radians(-18.0)), scale=(sx, r_cur, r_cur))
    for f0 in (1, 257, 346, tf):
        ld.energy = 0.0
        ld.keyframe_insert("energy", frame=f0)
        if imp_node is not None:
            imp_node.outputs[0].default_value = 0.0
            imp_node.outputs[0].keyframe_insert("default_value", frame=f0)
    SA.set_fcurve_interp(rings, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    if imp_node is not None and mat_imp.node_tree is not None:
        SA.set_fcurve_interp(mat_imp.node_tree, interp="LINEAR")
    for ro in rings:
        SA.keyframe_visibility(ro, [(259, 344)], total_frames=tf)
    return rings, light_obj


def _build_hydraulic_wedge(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Pressurized glowing amber-cyan hydraulic fluid wedge packing hollow nose + 6 radial skive jets."""
    tf = C.TOTAL_FRAMES
    mat_hyd = _mat(mats, "hydraulic_jet_vol", "cavity_wall_glass")

    def _wedge_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.14))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        belly = 0.0046 * (0.68 + 0.56 * math.sin(math.pi * (max(0.0, u) ** 0.82)))
        rip = 0.12 * math.sin(6.0 * th + 8.0 * u) + 0.07 * math.cos(3.0 * th - 11.0 * u)
        return max(0.0002, belly * c0 * c1 * (1.0 + min(c0, c1) * rip))

    wedge = _loft_closed_x("VFX_Hydraulic_Wedge", mat_hyd, col, lambda u: C.lerp(0.0020, 0.0175, u), _wedge_r, 34, 32, parent=parent)

    bm_s = bmesh.new()
    for idx in range(C.PETAL_COUNT):
        phi = math.radians(idx * (360.0 / C.PETAL_COUNT) + 45.0)
        cp, sp = math.cos(phi), math.sin(phi)
        n_l, n_c = 12, 12
        rings = [[
            bm_s.verts.new((
                C.lerp(0.0085, 0.0032, il / float(n_l)) + 0.0016 * math.sin(math.pi * il / float(n_l)) * math.cos(2.0 * math.pi * ic / n_c),
                C.lerp(0.0028, 0.0110, il / float(n_l)) * cp - 0.0016 * math.sin(math.pi * il / float(n_l)) * math.sin(2.0 * math.pi * ic / n_c) * sp,
                C.lerp(0.0028, 0.0110, il / float(n_l)) * sp + 0.0016 * math.sin(math.pi * il / float(n_l)) * math.sin(2.0 * math.pi * ic / n_c) * cp,
            )) for ic in range(n_c)
        ] for il in range(1, n_l)]
        for il in range(len(rings) - 1):
            r0, r1 = rings[il], rings[il + 1]
            for ic in range(n_c):
                icn = (ic + 1) % n_c
                bm_s.faces.new((r0[ic], r0[icn], r1[icn], r1[ic])).smooth = True
        for p_end, ring, is_end in (((0.0085, 0.0028 * cp, 0.0028 * sp), rings[0], False), ((0.0032, 0.0110 * cp, 0.0110 * sp), rings[-1], True)):
            pole = bm_s.verts.new(p_end)
            for ic in range(n_c):
                icn = (ic + 1) % n_c
                bm_s.faces.new((ring[ic], ring[icn], pole) if is_end else (pole, ring[icn], ring[ic])).smooth = True
    spray = _finish_vfx_mesh("VFX_Hydraulic_Spray_Crown", bm_s, mat_hyd, col, parent=parent, cast_shadow=False)

    kfs = sorted(set(range(260, 741, 4)) | set(range(260, 410, 2)) | set(range(475, 680, 3)) | {260, 340, 390, 485, 560, 670, 740})
    for f in kfs:
        ff, bx, w, bloom = float(f), C.bullet_x(float(f)), C.hydraulic_wedge_t(float(f)), C.petal_bloom_t(float(f))
        sx = max(0.08, C.lerp(0.18, 1.08, w) * (1.0 - 0.30 * bloom))
        syz = max(0.08, C.lerp(0.24, 1.04, w) * (1.0 + 0.90 * bloom))
        _key(wedge, f, loc=(bx, C.BORE_Y, C.BORE_Z), rot=(0.06 * (f - 260), 0.0, 0.0), scale=(sx, syz, syz))
        sp_env = w * C.smoothstep(320.0, 435.0, ff) * (1.0 - 0.85 * C.smoothstep(585.0, 715.0, ff))
        sp_r = max(0.05, (0.32 + 0.98 * bloom) * max(0.08, sp_env))
        _key(spray, f, loc=(bx, C.BORE_Y, C.BORE_Z), rot=(C.bullet_spin_rad(ff), 0.0, 0.0), scale=(max(0.08, sp_env), sp_r, sp_r))

    SA.set_fcurve_interp((wedge, spray), interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wedge, [(286, 740)], total_frames=tf)
    SA.keyframe_visibility(spray, [(320, 715)], total_frames=tf)
    return wedge, spray


def _make_displaced_cavity_mesh(name: str, subdiv: int, mat: Any, col: Any, parent: Any, phase: float = 0.0) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    coords: list[tuple[Any, float, float, float, float]] = []
    max_r = 1e-6
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        u = C.clamp(0.5 * (nx + 1.0), 0.0, 1.0)
        env_in = math.sin(0.5 * math.pi * min(1.0, u / 0.14))
        env_out = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.18))
        belly = (max(0.0, u) ** 0.72) * (max(0.0, 1.0 - u) ** 0.42)
        base_r = max(0.02, env_in * env_out * (0.20 + 1.72 * belly))
        th = math.atan2(nz, ny)
        rip = (
            0.095 * math.sin(5.0 * th + 12.0 * u + phase) + 0.060 * math.cos(3.0 * th - 16.0 * u + 1.3 * phase)
            + 0.038 * math.sin(8.0 * th + 9.0 * u - 0.7 * phase) + 0.025 * math.cos(14.0 * u + phase)
        )
        r_raw = max(1e-4, base_r * (1.0 + min(env_in, env_out) * rip))
        max_r = max(max_r, r_raw)
        coords.append((v, u, r_raw, math.cos(th), math.sin(th)))
    for v, u, r_raw, ct, st in coords:
        rn = r_raw / max_r
        v.co = Vector((u, rn * ct, rn * st))
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _build_stretch_cavity(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Pulsing `subdiv=4` translucent cavitation stretch cavity strictly bounded inside X-ray torso."""
    tf, mat_cav = C.TOTAL_FRAMES, _mat(mats, "cavity_wall_glass")
    cavity = _make_displaced_cavity_mesh("VFX_Stretch_Cavity", 4, mat_cav, col, parent, phase=0.0)
    veil = _make_displaced_cavity_mesh("VFX_Cavity_Shock_Veil", 3, mat_cav, col, parent, phase=2.15)
    x_start = C.CHEST_ENTRY_X + 0.010
    kfs = sorted(set(range(286, tf + 1, 4)) | set(range(480, 700, 3)) | set(range(730, 825, 1)) | {286, 485, 670, 735, 755, 760, 768, 808, 860, tf})
    for f in kfs:
        ff = float(f)
        cav_len = max(0.012, (C.bullet_x(ff) + 0.004) - x_start)
        r_cav = max(0.003, min(0.078, C.cavity_radius(ff)))
        swirl = 0.014 * min(max(0.0, ff - 260.0), 600.0)
        _key(cavity, f, loc=(x_start, C.BORE_Y, C.BORE_Z), rot=(swirl, 0.0, 0.0), scale=(cav_len, r_cav, r_cav))
        if 460 <= f <= 825:
            v_env = C.smoothstep(460.0, 520.0, ff) * (1.0 - C.smoothstep(778.0, 825.0, ff))
            r_v = max(0.002, r_cav * C.lerp(0.55, 0.85, v_env))
            _key(veil, f, loc=(x_start + 0.008, C.BORE_Y, C.BORE_Z), rot=(-1.35 * swirl, 0.0, 0.0), scale=(max(0.008, cav_len - 0.012), r_v, r_v))
    SA.set_fcurve_interp((cavity, veil), interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(cavity, [(286, tf)], total_frames=tf)
    SA.keyframe_visibility(veil, [(460, 825)], total_frames=tf)
    return cavity, veil


def _build_energy_dump_shockwaves(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, list[Any], Any]:
    """Massive concentric amber-gold kinetic energy-transfer shockwaves + collapse flash + 95W light @ f=760."""
    tf, mat_fl = C.TOTAL_FRAMES, _mat(mats, "cavitation_flash", "cavity_wall_glass")
    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=4, radius=1.0)
    for v in bm_c.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        disp = 1.0 + 0.22 * math.sin(4.2 * nx + 3.1 * ny) * math.cos(3.7 * nz) + 0.12 * math.cos(7.5 * ny - 6.2 * nz)
        v.co = Vector((nx * disp * 0.028, ny * disp * 0.019, nz * disp * 0.019))
    flash_core = _finish_vfx_mesh("VFX_Cavitation_Flash", bm_c, mat_fl, col, parent=parent, cast_shadow=False)
    flash_core.location = _FLASH_POS

    shock_rings = [_make_torus_x(f"VFX_Energy_Shock_Ring_{i}", 0.10 - 0.015 * i, mat_fl, col, parent, ax_scale=0.65) for i in range(3)]
    for sr in shock_rings:
        sr.location = _FLASH_POS

    ld = bpy.data.lights.new("VFX_Cavitation_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = _FLASH_RGB, 0.022, 0.0
    light_obj = bpy.data.objects.new("VFX_Cavitation_Flash_Light", ld)
    light_obj.location, light_obj.parent = _FLASH_LIGHT_POS, parent
    col.objects.link(light_obj)

    flash_node = mat_fl.node_tree.nodes.get("FlashStrength") if (mat_fl and mat_fl.use_nodes and mat_fl.node_tree) else None
    for f in range(744, 818):
        ff, inten = float(f), C.cavity_flash_intensity(float(f))
        s = max(0.03, inten * (1.0 + 0.08 * math.sin(1.4 * (f - 746))))
        _key(flash_core, f, rot=(0.18 * (f - 746), 0.0, 0.0), scale=(s, s, s))
        for idx, sr in enumerate(shock_rings):
            u_r = C.clamp((ff - (752.0 + 6.0 * idx)) / 44.0, 0.0, 1.0)
            r_ring = C.lerp(0.010, 0.105 - 0.012 * idx, u_r ** 0.72)
            _key(sr, f, scale=(max(0.001, 0.022 * max(0.15, inten) * (1.0 - 0.65 * u_r)), r_ring, r_ring))
        ld.energy = 95.0 * inten
        ld.keyframe_insert("energy", frame=f)
        if flash_node is not None:
            flash_node.outputs[0].default_value = 18.0 * inten
            flash_node.outputs[0].keyframe_insert("default_value", frame=f)
    for f_zero in (1, 743, 818, tf):
        ld.energy = 0.0
        ld.keyframe_insert("energy", frame=f_zero)
        if flash_node is not None:
            flash_node.outputs[0].default_value = 0.0
            flash_node.outputs[0].keyframe_insert("default_value", frame=f_zero)

    SA.set_fcurve_interp([flash_core, *shock_rings], interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    if flash_node is not None and mat_fl.node_tree is not None:
        SA.set_fcurve_interp(mat_fl.node_tree, interp="LINEAR")
    SA.keyframe_visibility(flash_core, [(746, 798)], total_frames=tf)
    for sr in shock_rings:
        SA.keyframe_visibility(sr, [(752, 816)], total_frames=tf)
    return flash_core, shock_rings, light_obj


def _build_bubble_wake(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    tf, mat_bub = C.TOTAL_FRAMES, _mat(mats, "cavity_wall_glass")
    n_hero = len(C.CAVITY_BUBBLES)
    all_specs = list(C.CAVITY_BUBBLES) + [
        (f_sp + 10.0, x - 0.007, y * -0.65 + 0.003 * math.sin(i * 1.9), C.BORE_Z + (z - C.BORE_Z) * -0.60, r_max * 0.45)
        for i, (f_sp, x, y, z, r_max) in enumerate(C.CAVITY_BUBBLES)
    ]
    bubbles: list[Any] = []
    for idx, (f_sp, bx, by, bz, r_max) in enumerate(all_specs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3 if idx < n_hero else 2, radius=1.0)
        p1, p2 = idx * 1.43 + 0.4, idx * 2.17 + 0.9
        for v in bm.verts:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            wob = 1.0 + 0.08 * math.sin(3.2 * nx + p1) * math.cos(2.8 * ny + p2)
            v.co = Vector((nx * wob * 1.12, ny * wob, nz * wob * 0.92))
        name = f"VFX_Cavity_Bubble_{idx:02d}" if idx < n_hero else f"VFX_Micro_Bubble_{idx - n_hero:02d}"
        bo = _finish_vfx_mesh(name, bm, mat_bub, col, parent=parent, cast_shadow=False)
        f0 = max(288, int(round(f_sp)))
        for f in sorted(f for f in {f0, f0 + 4, f0 + 10, f0 + 18, f0 + 36, 760, 770, 810, 860, tf} if f0 <= f <= tf):
            dt = float(f - f0)
            r_cur = max(0.0002, r_max * C.smoothstep(0.0, 14.0, dt) * (1.0 - 0.22 * C.cavity_flash_intensity(float(f))))
            _key(bo, f, loc=(bx, by, bz + 0.0028 * C.clamp(dt / 550.0, 0.0, 1.0)), scale=(r_cur, r_cur, r_cur))
        SA.set_fcurve_interp(bo, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(bo, [(f0, tf)], total_frames=tf)
        bubbles.append(bo)
    return bubbles


def build_hero_hollowpoint_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble chest-impact shock rings, hydraulic wedge, X-ray stretch cavity, energy shockwaves & bubbles."""
    parent = local_roots.get("hero")
    impact_rings, impact_light = _build_chest_impact_shock(col, mats, parent)
    wedge, spray = _build_hydraulic_wedge(col, mats, parent)
    cavity, veil = _build_stretch_cavity(col, mats, parent)
    flash_core, shock_rings, flash_light = _build_energy_dump_shockwaves(col, mats, parent)
    bubbles = _build_bubble_wake(col, mats, parent)
    return {
        "impact_rings": impact_rings, "impact_light": impact_light,
        "hydraulic_wedge": wedge, "hydraulic_spray": spray, "stretch_cavity": cavity, "cavity_veil": veil,
        "cavitation_flash": flash_core, "collapse_shock_rings": shock_rings, "cavitation_flash_light": flash_light,
        "bubbles": bubbles,
    }
