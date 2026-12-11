"""hero_sniper_vfx.py — Chamber/Bore Propellant, Twin Muzzle Jets, Sparks & Mach Shock Shimmer (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

import sniper_contract as C
import studio_animation as SA

_BORE_SAFE_R = 0.00615   # Strictly inside 0.00634m rifling crest & 0.00680m crystal barrel bore
_CHAMBER_SAFE_R = 0.0088  # Snug inside cutaway steel receiver & casing neck
_RIBBON_NOMINAL_LEN = 0.300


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


def _loft_shell(
    name: str, mat: Any, col: Any, parent: Any,
    x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 36, n_t: int = 24, axis: str = "X", closed: bool = True,
) -> Any:
    """Build watertight volumetric envelope (`closed=True`) or open-lathe Mach wave (`closed=False`)."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    u_rng = range(1, n_u) if closed else range(0, n_u + 1)
    for i in u_rng:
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
    if closed:
        p0 = bm.verts.new((x_fn(0.0), 0.0, 0.0) if axis == "X" else (0.0, x_fn(0.0), 0.0))
        p1 = bm.verts.new((x_fn(1.0), 0.0, 0.0) if axis == "X" else (0.0, x_fn(1.0), 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((p0, rings[0][jn], rings[0][j]))
            bm.faces.new((rings[-1][j], rings[-1][jn], p1))
    return _finish_vfx_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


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
    """1. Chamber ignition burst + expanding bore propellant column (`f=38..690`) + 85W amber chamber light."""
    mat_vol = mats.get("propellant_vol")

    def _ch_r(u: float, th: float) -> float:
        env = max(0.0, math.sin(math.pi * u)) ** 0.72
        turb = 1.0 + 0.16 * math.sin(4.0 * th + 9.0 * u) + 0.09 * math.cos(3.0 * th - 7.0 * u)
        return _soft_cap(0.0080 * env * turb, _CHAMBER_SAFE_R)

    ch_burst = _loft_shell(
        "VFX_Chamber_Ignition_Burst", mat_vol, col, parent,
        lambda u: 0.052 * u - 0.014, _ch_r, n_u=30, n_t=24, axis="X",
    )
    ch_burst.location = (C.CHAMBER_X, 0.0, 0.0)
    for f in sorted(set(range(38, 141, 2)) | {38, 40, 44, 52, 64, 88, 110, 140}):
        glow = C.propellant_glow(float(f))
        fade = 1.0 - C.smoothstep(86.0, 140.0, float(f))
        s = max(0.06, (0.28 + 0.90 * glow) * fade)
        _key(ch_burst, f, rot=(0.14 * (f - 38), 0.0, 0.0), scale=(s * 1.08, s, s))
    SA.set_fcurve_interp(ch_burst, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(ch_burst, [(38, 140)], total_frames=C.TOTAL_FRAMES)

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.07))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10))
        wave = 1.0 + 0.12 * math.sin(3.0 * th + 16.0 * u) + 0.07 * math.cos(5.0 * th - 22.0 * u)
        return _soft_cap(0.00595 * c0 * c1 * wave, _BORE_SAFE_R)

    bore_plume = _loft_shell(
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

    ch_light = _make_point_light(
        "VFX_Chamber_Ignition_Light", (C.CHAMBER_X + 0.008, -0.012, 0.005), (1.0, 0.42, 0.04), 0.012,
        ((1, 0.0), (37, 0.0), (40, 85.0), (54, 82.0), (76, 36.0), (96, 10.0), (110, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent,
    )
    return ch_burst, bore_plume, ch_light


def _build_muzzle_brake_jets(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    """2. Supersonic flame-diamond twin side-port muzzle brake jets + incandescent powder sparks + 115W flash."""
    mat_vol, mat_spk = mats.get("propellant_vol"), mats.get("muzzle_sparks")
    jets: list[Any] = []
    f0, f1 = 660, 815
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {660, 672, 680, 685, 690, 710, 745, 790, 815})

    for port_i, px in enumerate((0.579, 0.603)):
        len_nom = 0.168 if port_i == 0 else 0.142
        rad_nom = 0.021 if port_i == 0 else 0.0175
        for side_s, tag in ((-1.0, "R"), (1.0, "L")):
            seed = 1.9 * port_i + (0.7 if side_s > 0.0 else 2.3)

            def _jet_r(u: float, th: float, _rn: float = rad_nom, _sd: float = seed) -> float:
                c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.08))
                c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.28))
                # Supersonic shock-diamond taper (tighter neck at port exit, feathered flame tongues outward)
                flare = (0.24 + 0.92 * (max(0.0, u) ** 0.62)) * (1.0 + 0.11 * math.sin(10.5 * u + _sd))
                turb = 1.0 + 0.22 * math.sin(3.0 * th + 12.0 * u + _sd) + 0.12 * math.cos(5.0 * th - 15.0 * u)
                return _rn * flare * c0 * c1 * turb

            jet = _loft_shell(
                f"VFX_Muzzle_SideJet_P{port_i + 1}_{tag}", mat_vol, col, parent,
                lambda u, _ln=len_nom, _ss=side_s: _ss * (_ln * u), _jet_r, n_u=36, n_t=26, axis="Y",
            )
            jet.location = (px, side_s * 0.0195, 0.0)
            yaw_z = side_s * math.radians(16.0)
            for f in kfs:
                amp = C.muzzle_jet_scale(float(f))
                s_len = max(0.04, 0.10 + 1.02 * (max(0.0, amp) ** 0.72))
                s_rad = max(0.04, 0.16 + 0.88 * amp)
                _key(jet, f, rot=(0.0, 0.10 * side_s * (f - f0), yaw_z), scale=(s_rad, s_len, s_rad))
            SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
            SA.keyframe_visibility(jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
            jets.append(jet)

    # Crisp forward crown flame jet trailing right behind bullet at muzzle exit
    def _fwd_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.08))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.26))
        return (0.0068 + 0.0145 * (max(0.0, u) ** 0.80)) * c0 * c1 * (1.0 + 0.18 * math.sin(4.0 * th + 10.0 * u))

    fwd_jet = _loft_shell(
        "VFX_Muzzle_Crown_Plume", mat_vol, col, parent,
        lambda u: 0.062 * u, _fwd_r, n_u=28, n_t=22, axis="X",
    )
    fwd_jet.location = (C.MUZZLE_BRAKE_END_X - 0.002, 0.0, 0.0)
    for f in kfs:
        amp = C.muzzle_jet_scale(float(f))
        s = max(0.04, 0.08 + 0.94 * amp)
        _key(fwd_jet, f, rot=(0.12 * (f - f0), 0.0, 0.0), scale=(s, s * 0.86, s * 0.86))
    SA.set_fcurve_interp(fwd_jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(fwd_jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    jets.append(fwd_jet)

    # Incandescent ballistic powder sparks erupting symmetrically out of the side ports (`f=666..765`)
    rng = random.Random(5050)
    for side_s, tag in ((-1.0, "R"), (1.0, "L")):
        bm_s = bmesh.new()
        for _ in range(10):
            dist = rng.uniform(0.022, 0.145)
            dx, dz = rng.uniform(-0.024, 0.018) - 0.24 * dist, rng.uniform(-0.018, 0.018)
            r_sp = rng.uniform(0.00045, 0.00095)
            m_sp = Matrix.Translation((dx, side_s * dist, dz)) @ Matrix.Diagonal((1.0, 3.8, 1.0, 1.0))
            bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=r_sp, matrix=m_sp)
        spk = _finish_vfx_mesh(f"VFX_Muzzle_Sparks_{tag}", bm_s, mat_spk, col, parent=parent, cast_shadow=False)
        spk.location = (0.591, side_s * 0.020, 0.0)
        for f in range(666, 766, 3):
            u = (f - 666) / 99.0
            sc = max(0.05, 0.18 + 1.15 * (max(0.0, u) ** 0.65))
            _key(spk, f, scale=(sc, sc, sc))
        SA.set_fcurve_interp(spk, interp="LINEAR", data_paths=("scale",))
        SA.keyframe_visibility(spk, [(666, 765)], total_frames=C.TOTAL_FRAMES)
        jets.append(spk)

    m_light = _make_point_light(
        "VFX_Muzzle_Flash_Light", (0.602, -0.036, 0.012), (1.0, 0.48, 0.05), 0.020,
        ((1, 0.0), (664, 0.0), (676, 78.0), (684, 115.0), (694, 90.0), (718, 34.0), (748, 6.0), (762, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent,
    )
    return jets, m_light


def _build_gyro_slipstream_ribbons(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """3. Three sleek helical supersonic air-vortex ribbons trailing the `.50` bullet (`f=682..960`)."""
    mat_rib = mats.get("slipstream_ribbon")
    ribbons: list[Any] = []
    n_u, n_sec, turns = 128, 10, 3.35
    f0, f1 = 682, C.TOTAL_FRAMES
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {682, 685, 695, 720, 748, 795, 860, 910, f1})

    for idx in range(3):
        bm = bmesh.new()
        phi0 = idx * (2.0 * math.pi / 3.0)
        rings: list[list[Any]] = []
        for i in range(1, n_u):
            u = i / float(n_u)
            x = -_RIBBON_NOMINAL_LEN * u
            rad = 0.0066 + 0.0118 * (u ** 0.78)
            th = phi0 - 2.0 * math.pi * turns * u
            ct, st = math.cos(th), math.sin(th)
            taper = math.sin(0.5 * math.pi * min(1.0, u / 0.10)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.34))
            w_rad, w_tan = max(0.00010, 0.00048 * taper), max(0.00022, 0.00165 * taper)
            cy, cz = rad * ct, rad * st
            ring = [bm.verts.new((x + 0.32 * w_tan * math.sin(2.0 * math.pi * j / n_sec),
                                  cy + w_rad * math.cos(2.0 * math.pi * j / n_sec) * ct - w_tan * math.sin(2.0 * math.pi * j / n_sec) * st,
                                  cz + w_rad * math.cos(2.0 * math.pi * j / n_sec) * st + w_tan * math.sin(2.0 * math.pi * j / n_sec) * ct))
                    for j in range(n_sec)]
            rings.append(ring)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_sec):
                jn = (j + 1) % n_sec
                bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
        p_head = bm.verts.new((0.0, 0.0066 * math.cos(phi0), 0.0066 * math.sin(phi0)))
        th_e = phi0 - 2.0 * math.pi * turns
        p_tail = bm.verts.new((-_RIBBON_NOMINAL_LEN, 0.0184 * math.cos(th_e), 0.0184 * math.sin(th_e)))
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            bm.faces.new((p_head, rings[0][j], rings[0][jn]))
            bm.faces.new((rings[-1][jn], rings[-1][j], p_tail))

        rib = _finish_vfx_mesh(f"VFX_Gyro_Slipstream_{idx + 1}", bm, mat_rib, col, parent=parent, cast_shadow=False)
        for f in kfs:
            bx, spin = C.bullet_pose(float(f))
            alpha = C.slipstream_alpha(float(f))
            clear_len = max(0.018, bx - C.MUZZLE_BRAKE_END_X + 0.006)
            sx = min(1.0, clear_len / _RIBBON_NOMINAL_LEN) * C.lerp(0.28, 1.00, alpha)
            syz = C.lerp(0.32, 1.00, alpha)
            _key(rib, f, loc=(bx - 0.016, 0.0, 0.0), rot=(spin * 1.15, 0.0, 0.0), scale=(max(0.04, sx), max(0.08, syz), max(0.08, syz)))
        SA.set_fcurve_interp(rib, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(rib, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        ribbons.append(rib)
    return ribbons


def _build_mach_shock_shimmer(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """4. Crisp open-lathe Mach ~2.5 supersonic bow-wave cone & trailing Mach pressure shimmer ring (`f=684..960`)."""
    mat_shk = mats.get("mach_shock_shimmer")
    f0, f1 = 684, C.TOTAL_FRAMES
    kfs = sorted(set(range(f0, f1 + 1, 3)) | {684, 692, 710, 745, 795, 860, 910, f1})

    # A. Supersonic Mach bow-wave cone sweeping cleanly from bullet ogive tip (+0.021m -> -0.040m)
    cone = _loft_shell(
        "VFX_Mach_Shock_Cone", mat_shk, col, parent,
        lambda u: 0.021 - 0.061 * u,
        lambda u, th: (0.0014 + 0.0265 * (max(0.0, u) ** 0.92)) * (1.0 + 0.022 * math.sin(6.0 * th + 14.0 * u)),
        n_u=32, n_t=36, axis="X", closed=False,
    )
    # B. Concentric trailing Mach shock shimmer ring around boat-tail (-0.014m -> -0.032m)
    ring = _loft_shell(
        "VFX_Mach_Shock_Ring", mat_shk, col, parent,
        lambda u: -0.013 - 0.018 * u,
        lambda u, th: (0.0105 + 0.0125 * math.sin(math.pi * u)) * (1.0 + 0.028 * math.cos(5.0 * th - 10.0 * u)),
        n_u=22, n_t=36, axis="X", closed=False,
    )
    for obj in (cone, ring):
        for f in kfs:
            bx, spin = C.bullet_pose(float(f))
            alpha = C.smoothstep(684.0, 742.0, float(f))
            sc = C.lerp(0.22, 1.00, alpha)
            _key(obj, f, loc=(bx, 0.0, 0.0), rot=(spin * 0.18, 0.0, 0.0), scale=(sc, sc, sc))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return [cone, ring]


def build_hero_sniper_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe chamber/bore plumes, twin muzzle jets, sparks, gyro ribbons & Mach shock shimmer."""
    parent = local_roots.get("hero")
    ch_burst, bore_plume, ch_light = _build_chamber_and_bore_plume(col, mats, parent)
    muzzle_jets, m_light = _build_muzzle_brake_jets(col, mats, parent)
    slipstreams = _build_gyro_slipstream_ribbons(col, mats, parent)
    mach_waves = _build_mach_shock_shimmer(col, mats, parent)
    return {
        "chamber_burst": ch_burst, "bore_plume": bore_plume, "ignition_light": ch_light,
        "muzzle_jets": muzzle_jets, "muzzle_light": m_light,
        "slipstream_ribbons": slipstreams, "mach_waves": mach_waves,
        "all_objects": [ch_burst, bore_plume, ch_light, *muzzle_jets, m_light, *slipstreams, *mach_waves],
    }
