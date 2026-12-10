"""hero_ak47_vfx.py — High-Subdiv Wet Mud Burst, Bore/Gas-Tube Volumetric Plasma & 55W Ignition Lights (<= 320 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import ak47_contract as C
import studio_animation as SA

_BORE_SAFE_R = 0.00455      # Strictly < 0.0052m crystal bore r_in
_GASTUBE_SAFE_R = 0.00715   # Strictly < 0.0080m glass gas tube r_in
_IGNITION_RGB = (1.0, 0.38, 0.04)  # Warm amber-orange (ZERO milky white blowout)


def _soft_cap(val: float, limit: float, margin: float = 0.0008) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _mat(mats: dict[str, Any], key: str, fallback: str = "gas_plasma_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False, recalc_normals: bool = True) -> Any:
    """Finalize BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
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
    n_u: int = 32, n_t: int = 28, flip_winding: bool = False, cast_shadow: bool = False,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local X."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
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
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow, recalc_normals=True)


def _make_mud_clump_mesh(name: str, seed: int, mat: Any, col: Any, scale_xyz: tuple[float, float, float]) -> Any:
    """Smooth organic Subsurf(2) wet mud glob (unique multi-frequency lobes, zero faceted clay edges)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    p1, p2, p3 = seed * 1.37 + 0.5, seed * 2.13 + 1.1, seed * 0.89 + 2.3
    sx, sy, sz = scale_xyz
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        disp = (
            1.0 + 0.26 * math.sin(2.4 * nx + p1) * math.cos(2.1 * nz + p2)
            + 0.16 * math.cos(3.6 * ny - 2.8 * nx + p3)
            + 0.08 * math.sin(5.0 * nz + 3.8 * ny + p1 * 1.3)
        )
        v.co = Vector((nx * disp * sx, ny * disp * sy, nz * disp * sz))
    obj = _finish_mesh(name, bm, mat, col, cast_shadow=True, recalc_normals=True)
    sub = obj.modifiers.new("SmoothMud", "SUBSURF")
    sub.levels, sub.render_levels = 2, 2
    return obj


def _build_wet_mud_system(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any]]:
    """14 smooth Subsurf(2) wet mud clumps + 12 flying splatter droplets (f=520..620) + 4 smears."""
    mud_mat = _mat(mats, "wet_mud")
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    seed_count = len(C.mud_chunk_burst(1.0))
    chunks: list[Any] = []

    for idx in range(seed_count):
        c0 = C.mud_chunk_burst(1.0)[idx]
        obj = _make_mud_clump_mesh(f"VFX_Mud_Chunk_{idx:02d}", idx, mud_mat, col, (1.28, 0.72, 0.94))
        s = float(c0["scale"])
        obj.scale = (s, s, s)
        active_frames = [f for f in range(1, tf + 1) if C.mud_chunk_burst(float(f))[idx]["active"]]
        f_end = active_frames[-1] if active_frames else 735
        f_burst = next((f for f in range(1, f_end + 1) if C.mud_chunk_burst(float(f))[idx]["flying"]), 500)
        kfs = sorted(
            f for f in (
                set(range(1, min(f_end, 290) + 1, 30))
                | set(range(290, min(f_end, f_burst) + 1, 6))
                | set(range(max(1, f_burst - 4), f_end + 1, 2))
                | {1, 290, max(1, f_burst - 1), f_burst, f_end}
            ) if 1 <= f <= f_end
        )
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            st = C.mud_chunk_burst(float(f))[idx]
            prev_e = SA.unwrap_euler_xyz(st["rot_rad"], prev_e)
            _key(obj, f, loc=st["loc"], rot=prev_e)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(obj, [(1, f_end)], total_frames=tf)
        chunks.append(obj)

    for di in range(12):
        f0 = 520 + (di % 6) * 3
        f1 = min(632, f0 + 102)
        x0, z0 = -0.008 - 0.011 * di, 0.007 + 0.015 * ((di * 7) % 5) / 4.0
        vx = 0.065 * math.cos(di * 1.15) - 0.045
        vy, vz = -(0.165 + 0.012 * (di % 5)), 0.065 + 0.022 * ((di * 3) % 5)
        sc = 0.0022 + 0.00045 * (di % 5)
        dr = _make_mud_clump_mesh(f"VFX_Mud_Droplet_{di:02d}", 60 + di, mud_mat, col, (1.35, 0.85, 0.85))
        dr.scale = (sc, sc, sc)
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            t = (f - f0) / 100.0
            _key(dr, f, loc=(x0 + vx * t, -0.020 + vy * t, z0 + vz * t - 0.18 * t * t),
                 rot=(di + 9.0 * t, di * 0.6 - 11.0 * t, di * 0.4 + 7.5 * t))
        SA.set_fcurve_interp(dr, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(dr, [(f0, f1)], total_frames=tf)
        chunks.append(dr)

    smears: list[Any] = []
    for idx, (loc, sc) in enumerate((
        ((-0.052, -0.0185, -0.020), (0.018, 0.0038, 0.0075)),
        ((-0.145, -0.0185, -0.024), (0.022, 0.0040, 0.0085)),
        (( 0.095, -0.0155, -0.014), (0.016, 0.0036, 0.0068)),
        (( 0.165, -0.0148,  0.014), (0.014, 0.0034, 0.0062)),
    )):
        sm = _make_mud_clump_mesh(f"VFX_Mud_Smear_{idx:02d}", 30 + idx, mud_mat, col, (1.0, 1.0, 1.0))
        sm.scale, sm.location, sm.parent = sc, loc, parent
        smears.append(sm)
    return chunks, smears


def _build_bore_and_chamber_plumes(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Watertight bore plasma trail (f=28..260), bore smoke wake (f=32..395) & chamber burst (f=26..75)."""
    tf = C.TOTAL_FRAMES

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.08))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.16))
        base = SA.lerp(0.0036, _BORE_SAFE_R, SA.smoothstep(0.05, 0.65, u))
        rip = 0.085 * math.sin(3.0 * th + 10.0 * u) + 0.045 * math.cos(2.0 * th - 13.0 * u)
        return _soft_cap(base * c0 * c1 * (1.0 + min(c0, c1) * rip), _BORE_SAFE_R)

    plasma = _loft_closed_x("VFX_Bore_Plasma_Trail", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Wake", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True)

    for obj, f0, f1, max_len, rad_mul in ((plasma, 28, 260, 0.125, 0.92), (smoke, 32, 395, 0.195, 1.00)):
        kfs = sorted(set(range(f0, f1 + 1, 3)) | {f0, f0 + 4, 65, 235, min(f1, 258), f1})
        for f in kfs:
            tip_x = min(C.MUZZLE_X + 0.015, C.bullet_x(float(f)) - 0.010)
            len_x = max(0.010, min(tip_x - (C.CHAMBER_X - 0.008), max_len))
            rise = SA.smoothstep(f0, f0 + 18, f)
            fade = SA.smoothstep(f1 - 36, f1, f)
            syz = max(0.08, rad_mul * SA.lerp(0.45, 1.0, rise) * (1.0 - 0.78 * fade))
            _key(obj, f, loc=(tip_x, 0.0, 0.0), rot=(0.08 * (f - f0), 0.0, 0.0), scale=(len_x, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    chamber = _loft_closed_x(
        "VFX_Chamber_Ignition", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: 0.038 * u - 0.008,
        lambda u, th: _soft_cap(0.0062 * math.sin(math.pi * u) * (1.0 + 0.18 * math.sin(4.0 * th + 8.0 * u)), 0.0068),
        24, 24,
    )
    chamber.location = (C.CHAMBER_X + 0.002, 0.0, 0.0)
    for f in sorted(set(range(26, 76, 2)) | {26, 28, 34, 48, 75}):
        env = SA.lerp(0.22, 1.15, SA.smoothstep(26, 30, f)) * (1.0 - 0.92 * SA.smoothstep(40, 75, f))
        s = max(0.06, env * (1.0 + 0.04 * math.sin(0.9 * (f - 26))))
        _key(chamber, f, rot=(0.16 * (f - 26), 0.0, 0.0), scale=(s * 1.15, s, s))
    SA.set_fcurve_interp(chamber, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(chamber, [(26, 75)], total_frames=tf)
    return plasma, smoke, chamber


def _build_gas_port_and_tube_plumes(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Angled gas port upward jet (f=235..440), billowing gas-tube plumes & muzzle flash (f=376..435)."""
    tf = C.TOTAL_FRAMES
    p0, p1 = Vector((C.GAS_PORT_X - 0.004, 0.0, 0.002)), Vector((C.GAS_PORT_X + 0.003, 0.0, C.GAS_TUBE_Z))
    port_len = (p1 - p0).length
    port_rot = Vector((1.0, 0.0, 0.0)).rotation_difference((p1 - p0).normalized()).to_euler("XYZ")

    jet = _loft_closed_x(
        "VFX_Gas_Port_Jet", _mat(mats, "gas_plasma_vol"), col,
        lambda u: port_len * u,
        lambda u, th: _soft_cap(
            0.0028 * math.sin(0.5 * math.pi * min(1.0, u / 0.12)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
            * (0.85 + 0.35 * u) * (1.0 + 0.14 * math.sin(3.0 * th + 9.0 * u)),
            0.0030,
        ),
        24, 22,
    )
    jet.location = tuple(p0)
    for f in sorted(set(range(234, 446, 3)) | {234, 235, 250, 290, 340, 440, 445}):
        fill = C.gas_tube_fill(float(f))
        fade = 1.0 - SA.smoothstep(375, 445, f)
        sx = max(0.08, SA.lerp(0.15, 1.05, SA.smoothstep(234, 256, f)))
        syz = max(0.08, (0.35 + 0.72 * fill) * fade * (1.0 + 0.05 * math.sin(0.55 * f)))
        _key(jet, f, rot=(port_rot.x, port_rot.y, port_rot.z), scale=(sx, syz, syz))
    SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(jet, [(234, 445)], total_frames=tf)

    def _tube_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.09))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12))
        w = 0.11 * math.sin(3.0 * th + 9.0 * u) + 0.06 * math.cos(4.0 * th - 12.0 * u)
        return _soft_cap(_GASTUBE_SAFE_R * c0 * c1 * (0.78 + 0.26 * math.sin(math.pi * u)) * (1.0 + min(c0, c1) * w), _GASTUBE_SAFE_R)

    gt_plasma = _loft_closed_x("VFX_GasTube_Plasma", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True)
    gt_smoke = _loft_closed_x("VFX_GasTube_Smoke", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True)
    for obj, f0, f1, rad_mul, spin in ((gt_plasma, 238, 465, 0.88, 0.075), (gt_smoke, 248, 720, 1.00, -0.045)):
        obj.location = (C.GAS_PORT_X + 0.001, 0.0, C.GAS_TUBE_Z)
        kfs = sorted(set(range(f0, f1 + 1, 4)) | {f0, 268, 290, 340, 440, min(f1, 480), f1})
        for f in kfs:
            head_x = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f))
            gap_len = max(0.012, min(0.145, (C.GAS_PORT_X + 0.002) - (head_x + 0.001)))
            fill = C.gas_tube_fill(float(f))
            fade = 1.0 - 0.82 * SA.smoothstep(f1 - 75, f1, f)
            syz = max(0.10, rad_mul * (0.28 + 0.74 * fill) * fade * (1.0 + 0.03 * math.sin(0.32 * f)))
            _key(obj, f, rot=(spin * (f - f0), 0.0, 0.0), scale=(gap_len, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    muzzle = _loft_closed_x(
        "VFX_Muzzle_Flash", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: 0.095 * u,
        lambda u, th: (0.0055 + 0.024 * math.sin(math.pi * u)) * (1.0 + 0.28 * math.sin(4.0 * th + 6.0 * u)),
        24, 24,
    )
    muzzle.location = (C.MUZZLE_X + 0.004, 0.0, 0.0)
    for f in sorted(set(range(376, 436, 2)) | {376, 382, 396, 435}):
        env = SA.lerp(0.18, 1.15, SA.smoothstep(376, 384, f)) * (1.0 - 0.94 * SA.smoothstep(392, 435, f))
        s = max(0.05, env)
        _key(muzzle, f, rot=(0.22 * (f - 376), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(muzzle, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(muzzle, [(376, 435)], total_frames=tf)
    return jet, gt_plasma, gt_smoke, muzzle


def _build_ignition_lights(col: Any) -> tuple[Any, Any]:
    """Focused 55W warm amber-orange POINT lights inside chamber (f=28..75) & gas port (f=235..340)."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Chamber_Ignition_Light", (C.CHAMBER_X + 0.008, -0.010, 0.005), 0.012,
         ((1, 0.0), (26, 0.0), (28, 55.0), (40, 55.0), (54, 22.0), (75, 0.0), (tf, 0.0))),
        ("VFX_GasPort_Ignition_Light", (C.GAS_PORT_X - 0.004, -0.012, 0.020), 0.014,
         ((1, 0.0), (233, 0.0), (242, 55.0), (295, 55.0), (318, 20.0), (340, 0.0), (tf, 0.0))),
    )
    lights: list[Any] = []
    for name, loc, soft_r, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = _IGNITION_RGB, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        for f, pwr in keys:
            ld.energy = pwr
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return lights[0], lights[1]


def build_hero_ak47_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe wet mud burst chunks, bore/gas-port/gas-tube volumetric plumes & 55W ignition lights."""
    parent = local_roots.get("hero")
    mud_chunks, mud_smears = _build_wet_mud_system(col, mats, parent)
    bore_plasma, bore_smoke, chamber_flash = _build_bore_and_chamber_plumes(col, mats)
    port_jet, tube_plasma, tube_smoke, muzzle_flash = _build_gas_port_and_tube_plumes(col, mats)
    chamber_light, port_light = _build_ignition_lights(col)
    return {
        "mud_chunks": mud_chunks, "mud_smears": mud_smears,
        "bore_plasma": bore_plasma, "bore_smoke": bore_smoke, "chamber_flash": chamber_flash,
        "gas_port_jet": port_jet, "gas_tube_plasma": tube_plasma, "gas_tube_smoke": tube_smoke,
        "muzzle_flash": muzzle_flash, "chamber_light": chamber_light, "gas_port_light": port_light,
        "all_objects": [
            *mud_chunks, *mud_smears, bore_plasma, bore_smoke, chamber_flash,
            port_jet, tube_plasma, tube_smoke, muzzle_flash, chamber_light, port_light,
        ],
    }
