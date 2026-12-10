"""hero_sniper_vfx.py — Chamber/Bore Propellant Plume, Twin Muzzle Brake Jets & Gyro Slipstream (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import sniper_contract as C
import studio_animation as SA

_BORE_SAFE_R = 0.00615   # Strictly inside 0.00638m rifling crest & 0.00680m crystal barrel bore
_CHAMBER_SAFE_R = 0.0088  # Snug inside cutaway steel receiver & casing neck
_RIBBON_NOMINAL_LEN = 0.320


def _soft_cap(val: float, limit: float, margin: float = 0.0005) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _finish_vfx_mesh(
    name: str, bm: Any, mat: Any, col: Any, parent: Any = None, cast_shadow: bool = False,
) -> Any:
    """Finalize BMesh appending material(s) BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow, obj.rotation_mode = parent, bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, f: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=f)


def _loft_watertight_shell(
    name: str, mat: Any, col: Any, parent: Any,
    x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 36, n_t: int = 24, axis: str = "X", cast_shadow: bool = False,
) -> Any:
    """Build a watertight manifold displaced volumetric envelope along local `+X` or `+Y`."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        ax_v = x_fn(u)
        ring: list[Any] = []
        for j in range(n_t):
            th = 2.0 * math.pi * j / float(n_t)
            r = max(1e-5, r_fn(u, th))
            c, s = r * math.cos(th), r * math.sin(th)
            ring.append(bm.verts.new((ax_v, c, s) if axis == "X" else (c, ax_v, s)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    p0 = bm.verts.new((x_fn(0.0), 0.0, 0.0) if axis == "X" else (0.0, x_fn(0.0), 0.0))
    p1 = bm.verts.new((x_fn(1.0), 0.0, 0.0) if axis == "X" else (0.0, x_fn(1.0), 0.0))
    for j in range(n_t):
        jn = (j + 1) % n_t
        bm.faces.new((p0, rings[0][jn], rings[0][j]))
        bm.faces.new((rings[-1][j], rings[-1][jn], p1))
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=cast_shadow)


def _make_point_light(
    name: str, loc: tuple[float, float, float], color: tuple[float, float, float],
    soft_r: float, keys: tuple[tuple[int, float], ...], col: Any, parent: Any = None,
) -> Any:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.color, ldata.shadow_soft_size = color, soft_r
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location, lobj.parent = loc, parent
    col.objects.link(lobj)
    for f, pwr in keys:
        ldata.energy = float(pwr)
        ldata.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ldata, interp="LINEAR", data_paths=("energy",))
    return lobj


def _build_chamber_and_bore_plume(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, Any]:
    """1. Chamber ignition burst + expanding bore propellant column (`f=38..690`) + 55W amber chamber light."""
    mat_vol = mats.get("propellant_vol")

    # A. Compact high-energy chamber burst (`X=-0.195..-0.145`, f=38..140)
    def _ch_r(u: float, th: float) -> float:
        env = max(0.0, math.sin(math.pi * u)) ** 0.72
        turb = 1.0 + 0.14 * math.sin(4.0 * th + 9.0 * u) + 0.08 * math.cos(3.0 * th - 7.0 * u)
        return _soft_cap(0.0080 * env * turb, _CHAMBER_SAFE_R)

    ch_burst = _loft_watertight_shell(
        "VFX_Chamber_Ignition_Burst", mat_vol, col, parent,
        lambda u: 0.052 * u - 0.014, _ch_r, n_u=28, n_t=24, axis="X",
    )
    ch_burst.location = (C.CHAMBER_X, 0.0, 0.0)
    for f in sorted(set(range(38, 141, 2)) | {38, 40, 44, 52, 64, 88, 110, 140}):
        glow = C.propellant_glow(float(f))
        fade = 1.0 - C.smoothstep(86.0, 140.0, float(f))
        s = max(0.06, (0.28 + 0.88 * glow) * fade)
        _key(ch_burst, f, rot=(0.14 * (f - 38), 0.0, 0.0), scale=(s * 1.08, s, s))
    SA.set_fcurve_interp(ch_burst, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(ch_burst, [(38, 140)], total_frames=C.TOTAL_FRAMES)

    # B. Expanding volumetric propellant column trailing bullet down crystal sapphire barrel (`f=38..690`)
    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.07))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10))
        wave = 1.0 + 0.11 * math.sin(3.0 * th + 16.0 * u) + 0.06 * math.cos(5.0 * th - 22.0 * u)
        return _soft_cap(0.00595 * c0 * c1 * wave, _BORE_SAFE_R)

    bore_plume = _loft_watertight_shell(
        "VFX_Bore_Propellant_Plume", mat_vol, col, parent,
        lambda u: -u, _bore_r, n_u=48, n_t=26, axis="X",
    )
    kfs = sorted(set(range(38, 691, 3)) | {38, 42, 52, 110, 165, 235, 245, 380, 525, 660, 680, 685, 690})
    for f in kfs:
        bx, _ = C.bullet_pose(float(f))
        front_x = min(bx - 0.020, C.MUZZLE_BRAKE_START_X + 0.015)
        tail_x = max(C.CHAMBER_X - 0.006, front_x - 0.340)
        col_len = max(0.014, front_x - tail_x)
        glow = C.propellant_glow(float(f))
        syz = C.lerp(0.32, 1.00, C.smoothstep(38.0, 56.0, float(f)))
        syz *= C.lerp(1.00, 0.72, C.smoothstep(540.0, 680.0, float(f)))
        syz *= 1.0 - 0.85 * C.smoothstep(676.0, 690.0, float(f))
        syz = max(0.05, syz * (0.94 + 0.08 * glow))
        _key(bore_plume, f, loc=(front_x, 0.0, 0.0), rot=(0.075 * (f - 38), 0.0, 0.0), scale=(col_len, syz, syz))
    SA.set_fcurve_interp(bore_plume, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(bore_plume, [(38, 690)], total_frames=C.TOTAL_FRAMES)

    # C. Focused 55W amber chamber ignition point light (`f=38..110`)
    ch_light = _make_point_light(
        "VFX_Chamber_Ignition_Light", (C.CHAMBER_X + 0.008, -0.011, 0.004), (1.0, 0.40, 0.04), 0.010,
        ((1, 0.0), (37, 0.0), (40, 55.0), (54, 55.0), (76, 26.0), (96, 8.0), (110, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent,
    )
    return ch_burst, bore_plume, ch_light


def _build_muzzle_brake_jets(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    """2. Symmetrical twin side-port muzzle brake gas jets (`f=660..815`, peak `680..695`) + 60W muzzle flash."""
    mat_vol = mats.get("propellant_vol")
    jets: list[Any] = []
    f0, f1 = 660, 815
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {660, 672, 680, 685, 690, 710, 745, 790, 815})

    # 4 symmetrical side-port jets (rear & front baffles x left/+Y & right/-Y), swept -14 deg aft
    for port_i, px in enumerate((0.579, 0.603)):
        len_nom = 0.148 if port_i == 0 else 0.126
        rad_nom = 0.022 if port_i == 0 else 0.019
        for side_s, tag in ((-1.0, "R"), (1.0, "L")):
            seed = 1.9 * port_i + (0.7 if side_s > 0.0 else 2.3)

            def _jet_r(u: float, th: float, _rn: float = rad_nom, _sd: float = seed) -> float:
                c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.10))
                c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.24))
                flare = 0.34 + 0.96 * (u ** 0.72)
                turb = 1.0 + 0.17 * math.sin(3.0 * th + 10.0 * u + _sd) + 0.10 * math.cos(5.0 * th - 13.0 * u)
                return _rn * flare * c0 * c1 * turb

            jet = _loft_watertight_shell(
                f"VFX_Muzzle_SideJet_P{port_i + 1}_{tag}", mat_vol, col, parent,
                lambda u, _ln=len_nom, _ss=side_s: _ss * (_ln * u), _jet_r, n_u=32, n_t=24, axis="Y",
            )
            jet.location = (px, side_s * 0.0205, 0.0)
            yaw_z = side_s * math.radians(14.0)  # Sweeps jet slightly backward (-X) like a real tank brake
            for f in kfs:
                amp = C.muzzle_jet_scale(float(f))
                s_len = max(0.04, 0.12 + 0.96 * (amp ** 0.75))
                s_rad = max(0.04, 0.18 + 0.88 * amp)
                _key(jet, f, rot=(0.0, 0.09 * side_s * (f - f0), yaw_z), scale=(s_rad, s_len, s_rad))
            SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
            SA.keyframe_visibility(jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
            jets.append(jet)

    # Forward crown flash plume (`X=+0.620..+0.685`) emerging right behind bullet at muzzle exit
    def _fwd_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.10))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        return (0.0075 + 0.0165 * (u ** 0.85)) * c0 * c1 * (1.0 + 0.15 * math.sin(4.0 * th + 9.0 * u))

    fwd_jet = _loft_watertight_shell(
        "VFX_Muzzle_Crown_Plume", mat_vol, col, parent,
        lambda u: 0.068 * u, _fwd_r, n_u=26, n_t=22, axis="X",
    )
    fwd_jet.location = (C.MUZZLE_BRAKE_END_X - 0.002, 0.0, 0.0)
    for f in kfs:
        amp = C.muzzle_jet_scale(float(f))
        s = max(0.04, 0.10 + 0.92 * amp)
        _key(fwd_jet, f, rot=(0.11 * (f - f0), 0.0, 0.0), scale=(s, s * 0.90, s * 0.90))
    SA.set_fcurve_interp(fwd_jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(fwd_jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    jets.append(fwd_jet)

    # Focused 60W amber muzzle flash point light (`f=668..755`)
    m_light = _make_point_light(
        "VFX_Muzzle_Flash_Light", (0.605, -0.032, 0.010), (1.0, 0.46, 0.06), 0.018,
        ((1, 0.0), (666, 0.0), (678, 48.0), (684, 60.0), (694, 52.0), (718, 22.0), (748, 4.0), (760, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent,
    )
    return jets, m_light


def _build_gyro_slipstream_ribbons(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """3. Three sleek helical gyroscopic aerodynamic slipstream ribbons trailing the `.50` bullet (`f=682..960`)."""
    mat_rib = mats.get("slipstream_ribbon")
    ribbons: list[Any] = []
    n_u, n_sec = 120, 10
    turns = 3.25
    f0, f1 = 682, C.TOTAL_FRAMES
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {682, 685, 695, 720, 748, 795, 860, 910, f1})

    for idx in range(3):
        bm = bmesh.new()
        phi0 = idx * (2.0 * math.pi / 3.0)
        rings: list[list[Any]] = []
        for i in range(1, n_u):
            u = i / float(n_u)  # 0 = bullet boat-tail -> 1 = far wake tail
            x = -_RIBBON_NOMINAL_LEN * u
            # Helical path expands gently from bullet radius (6.8mm) to supersonic wake (19.5mm)
            rad = 0.0068 + 0.0128 * (u ** 0.78)
            th = phi0 - 2.0 * math.pi * turns * u
            ct, st = math.cos(th), math.sin(th)
            # Sleek flattened airfoil cross-section: wide tangentially, thin radially -> soft Facing glow
            taper = math.sin(0.5 * math.pi * min(1.0, u / 0.12)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.30))
            w_rad = max(0.00012, 0.00075 * taper)
            w_tan = max(0.00028, 0.00245 * taper)
            cy, cz = rad * ct, rad * st
            # Radial normal (ct, st) and tangential vector (-st, ct)
            ring: list[Any] = []
            for j in range(n_sec):
                a = 2.0 * math.pi * j / float(n_sec)
                dr, dt = w_rad * math.cos(a), w_tan * math.sin(a)
                ring.append(bm.verts.new((x + 0.35 * dt, cy + dr * ct - dt * st, cz + dr * st + dt * ct)))
            rings.append(ring)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_sec):
                jn = (j + 1) % n_sec
                bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
        # Cap sharp aerodynamic nose & wake tip
        p_head = bm.verts.new((0.0, 0.0068 * math.cos(phi0), 0.0068 * math.sin(phi0)))
        th_e = phi0 - 2.0 * math.pi * turns
        p_tail = bm.verts.new((-_RIBBON_NOMINAL_LEN, 0.0196 * math.cos(th_e), 0.0196 * math.sin(th_e)))
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            bm.faces.new((p_head, rings[0][j], rings[0][jn]))
            bm.faces.new((rings[-1][jn], rings[-1][j], p_tail))

        rib = _finish_vfx_mesh(f"VFX_Gyro_Slipstream_{idx + 1}", bm, mat_rib, col, parent=parent, cast_shadow=False)
        for f in kfs:
            bx, spin = C.bullet_pose(float(f))
            alpha = C.slipstream_alpha(float(f))
            # Clamp wake length so helical ribbons never poke backward into the solid muzzle brake
            clear_len = max(0.018, bx - C.MUZZLE_BRAKE_END_X + 0.006)
            sx = min(1.0, clear_len / _RIBBON_NOMINAL_LEN) * C.lerp(0.28, 1.00, alpha)
            syz = C.lerp(0.32, 1.00, alpha)
            # Spin continuously around +X in lockstep with bullet's 150,000 RPM gyroscopic twist
            _key(rib, f, loc=(bx - 0.016, 0.0, 0.0), rot=(spin * 1.15, 0.0, 0.0), scale=(max(0.04, sx), max(0.08, syz), max(0.08, syz)))
        SA.set_fcurve_interp(rib, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(rib, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        ribbons.append(rib)
    return ribbons


def build_hero_sniper_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe chamber/bore propellant plumes, twin muzzle brake jets & gyro slipstream ribbons."""
    parent = local_roots.get("hero")
    ch_burst, bore_plume, ch_light = _build_chamber_and_bore_plume(col, mats, parent)
    muzzle_jets, m_light = _build_muzzle_brake_jets(col, mats, parent)
    slipstreams = _build_gyro_slipstream_ribbons(col, mats, parent)
    return {
        "chamber_burst": ch_burst, "bore_plume": bore_plume, "ignition_light": ch_light,
        "muzzle_jets": muzzle_jets, "muzzle_light": m_light, "slipstream_ribbons": slipstreams,
        "all_objects": [ch_burst, bore_plume, ch_light, *muzzle_jets, m_light, *slipstreams],
    }
