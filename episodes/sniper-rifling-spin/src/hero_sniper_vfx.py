"""hero_sniper_vfx.py — Chamber/Bore Propellant, Twin Muzzle Jets, Sparks & Mach Shock Shimmer (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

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
    specular_factor: float | None = None,
) -> Any:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.color, ldata.shadow_soft_size = color, soft_r
    if specular_factor is not None and hasattr(ldata, "specular_factor"):
        ldata.specular_factor = float(specular_factor)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location, lobj.parent = loc, parent
    col.objects.link(lobj)
    for f, pwr in keys:
        ldata.energy = float(pwr)
        ldata.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ldata, interp="LINEAR", data_paths=("energy",))
    return lobj


def _build_chamber_and_bore_plume(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, Any]:
    """1. Chamber ignition burst + expanding bore propellant column (`f=38..690`) + amber chamber light."""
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
        front_x = min(bx - 0.016, C.MUZZLE_BRAKE_START_X + 0.018)
        tail_x = max(C.CHAMBER_X - 0.006, front_x - 0.340)
        col_len = max(0.014, front_x - tail_x)
        syz = C.lerp(0.35, 1.00, C.smoothstep(38.0, 56.0, float(f)))
        syz *= 1.0 - 0.88 * C.smoothstep(676.0, 690.0, float(f))
        _key(bore_plume, f, loc=(front_x, 0.0, 0.0), rot=(0.085 * (f - 38), 0.0, 0.0), scale=(col_len, max(0.05, syz), max(0.05, syz)))
    SA.set_fcurve_interp(bore_plume, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(bore_plume, [(38, 690)], total_frames=C.TOTAL_FRAMES)

    ch_light = _make_point_light(
        "VFX_Chamber_Ignition_Light", (C.CHAMBER_X + 0.008, -0.012, 0.005), (1.0, 0.50, 0.015), 0.012,
        ((1, 0.0), (37, 0.0), (40, 74.0), (54, 68.0), (76, 32.0), (96, 9.0), (110, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent,
    )
    return ch_burst, bore_plume, ch_light


def _add_spark_streak(bm: Any, pos: tuple[float, float, float], direction: Vector, radius: float, length: float) -> None:
    """Create a slim velocity-stretched tapered diamond ember streak aligned with its ejection vector."""
    d_n = direction.normalized() if direction.length > 1e-6 else Vector((0.0, 1.0, 0.0))
    xf = Matrix.Translation(pos) @ d_n.to_track_quat("Z", "X").to_matrix().to_4x4()
    h = 0.5 * length
    v0 = bm.verts.new(xf @ Vector((0.0, 0.0, -h)))
    v1 = bm.verts.new(xf @ Vector((0.0, 0.0, h)))
    ring = [bm.verts.new(xf @ Vector((radius * math.cos(2.0 * math.pi * k / 5.0),
                                      radius * math.sin(2.0 * math.pi * k / 5.0), 0.0))) for k in range(5)]
    for k in range(5):
        kn = (k + 1) % 5
        bm.faces.new((v0, ring[kn], ring[k]))
        bm.faces.new((ring[k], ring[kn], v1))


def _build_muzzle_brake_jets(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    """2. Sharp symmetrical 42-48deg V-shaped side baffle flame jets + annular crown + 84 elongated spark streaks."""
    mat_plume = mats.get("muzzle_plume_vol") or mats.get("muzzle_jet_core")
    mat_spk = mats.get("muzzle_sparks")
    jets: list[Any] = []
    f0, f1 = 660, 805
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {660, 672, 680, 685, 690, 710, 745, 790, 805})

    for port_i, (px, len_nom, rx_nom, rz_nom, sw_deg) in enumerate((
        (0.579, 0.112, 0.0088, 0.0250, 42.0), (0.603, 0.088, 0.0074, 0.0200, 48.0),
    )):
        for side_s, tag in ((-1.0, "R"), (1.0, "L")):
            seed = 1.9 * port_i + (0.7 if side_s > 0.0 else 2.3)

            def _jet_r(u: float, th: float, _sd: float = seed) -> float:
                c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.04))
                flare = (0.24 + 0.76 * (max(0.0, u) ** 0.42)) * (max(0.0, 1.0 - u) ** 0.62)
                jagged = 1.0 + 0.28 * math.sin(5.0 * th + 12.0 * u + _sd) + 0.16 * math.cos(7.0 * th - 16.0 * u)
                return max(0.02, flare * c0 * jagged)

            jet = _loft_shell(
                f"VFX_Muzzle_SideJet_P{port_i + 1}_{tag}", mat_plume, col, parent,
                lambda u, _ss=side_s: _ss * u, _jet_r, n_u=38, n_t=26, axis="Y",
            )
            jet.location, jet.rotation_mode = (px, side_s * 0.0165, 0.0), "YXZ"
            yaw_z = side_s * math.radians(sw_deg)
            for f in kfs:
                amp = C.muzzle_jet_scale(float(f))
                s_len = len_nom * max(0.05, 0.10 + 0.98 * (max(0.0, amp) ** 0.72))
                s_env = max(0.05, 0.18 + 0.86 * amp)
                _key(jet, f, rot=(0.0, 0.0, yaw_z), scale=(rx_nom * s_env, s_len, rz_nom * s_env))
            SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
            SA.keyframe_visibility(jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
            jets.append(jet)

    # Open-centered annular fiery crown flaring off muzzle lip strictly behind >=82% of exiting .50 copper bullet
    def _fwd_r(u: float, th: float) -> float:
        flare = 0.46 + 0.54 * math.sin(0.85 * math.pi * u)
        return max(0.42, flare * (1.0 + 0.20 * math.sin(6.0 * th + 10.0 * u)))

    fwd_jet = _loft_shell("VFX_Muzzle_Crown_Plume", mat_plume, col, parent, lambda u: u, _fwd_r, n_u=24, n_t=26, axis="Y", closed=False)
    crown_x0 = C.MUZZLE_BRAKE_END_X - 0.006
    fwd_jet.location = (crown_x0, 0.0, 0.0)
    for f in kfs:
        amp = C.muzzle_jet_scale(float(f))
        bx, _ = C.bullet_pose(float(f))
        max_x = min(C.MUZZLE_BRAKE_END_X + 0.022 * amp, (bx - 0.5 * C.CART50_BULLET_LEN) + 0.0085)
        s_len = max(0.0032, max_x - crown_x0)
        s_rad = 0.0175 * max(0.08, 0.22 + 0.82 * amp)
        _key(fwd_jet, f, rot=(0.0, 0.0, -0.5 * math.pi), scale=(s_rad, s_len, s_rad))
    SA.set_fcurve_interp(fwd_jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(fwd_jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    jets.append(fwd_jet)

    # 84 fast elongated motion-blurred golden-amber spark streaks (30 per rear-angled side baffle fan + 24 forward cone)
    rng = random.Random(5054)
    for side_s, tag in ((-1.0, "R"), (1.0, "L")):
        bm_s = bmesh.new()
        for k_s in range(30):
            px_off = -0.012 if (k_s % 2 == 0) else 0.012
            dist = rng.uniform(0.022, 0.165)
            v_dir = Vector((rng.uniform(-1.25, -0.78), side_s, rng.uniform(-0.34, 0.34))).normalized()
            _add_spark_streak(bm_s, (px_off + v_dir.x * dist, v_dir.y * dist, v_dir.z * dist),
                              v_dir, rng.uniform(0.00024, 0.00046), rng.uniform(0.016, 0.036))
        spk = _finish_vfx_mesh(f"VFX_Muzzle_Sparks_{tag}", bm_s, mat_spk, col, parent=parent, cast_shadow=False)
        spk.location = (0.591, side_s * 0.018, 0.0)
        for f in range(664, 769, 2):
            u = (f - 664) / 104.0
            sc = max(0.08, 0.16 + 2.25 * (max(0.0, u) ** 0.72))
            _key(spk, f, scale=(sc, sc, sc))
        SA.set_fcurve_interp(spk, interp="LINEAR", data_paths=("scale",))
        SA.keyframe_visibility(spk, [(664, 768)], total_frames=C.TOTAL_FRAMES)
        jets.append(spk)

    bm_fc = bmesh.new()
    for k_f in range(24):
        az = (k_f / 24.0) * 2.0 * math.pi + rng.uniform(-0.18, 0.18)
        cone_r = rng.uniform(0.24, 0.58)
        v_dir = Vector((1.0, cone_r * math.cos(az), cone_r * math.sin(az))).normalized()
        dist = rng.uniform(0.022, 0.125)
        pos = (v_dir.x * dist, 0.0085 * math.cos(az) + v_dir.y * dist, 0.0085 * math.sin(az) + v_dir.z * dist)
        _add_spark_streak(bm_fc, pos, v_dir, rng.uniform(0.00022, 0.00042), rng.uniform(0.015, 0.032))
    fc_spk = _finish_vfx_mesh("VFX_Muzzle_Sparks_Crown", bm_fc, mat_spk, col, parent=parent, cast_shadow=False)
    fc_spk.location = (C.MUZZLE_BRAKE_END_X - 0.001, 0.0, 0.0)
    for f in range(668, 761, 2):
        sc = max(0.08, 0.18 + 2.25 * (max(0.0, (f - 668) / 92.0) ** 0.72))
        _key(fc_spk, f, scale=(sc, sc, sc))
    SA.set_fcurve_interp(fc_spk, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(fc_spk, [(668, 760)], total_frames=C.TOTAL_FRAMES)
    jets.append(fc_spk)

    m_light = _make_point_light(
        "VFX_Muzzle_Flash_Light", (0.640, -0.026, 0.010), (1.0, 0.50, 0.02), 0.024,
        ((1, 0.0), (664, 0.0), (676, 14.0), (684, 22.0), (694, 16.0), (718, 5.5), (748, 1.2), (764, 0.0), (C.TOTAL_FRAMES, 0.0)),
        col, parent=parent, specular_factor=0.20,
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


def build_hero_sniper_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe primer/powder ignition, blazing bore gas/streaks, 4-vent muzzle jets, 64 sparks & Beat 4 VFX."""
    import hero_sniper_vfx_extra as VX

    world_parent = local_roots.get("hero")
    rifle_parent = local_roots.get("rifle_recoil") or world_parent
    primer_powder = VX.build_primer_and_powder_ignition(col, mats, rifle_parent)
    ch_burst, bore_plume, ch_light = _build_chamber_and_bore_plume(col, mats, rifle_parent)
    bore_streaks = VX.build_bore_pressure_streaks(col, mats, rifle_parent)
    bite_sparks = VX.build_rifling_bite_sparks(col, mats, world_parent)
    muzzle_cores = VX.build_muzzle_baffle_core_jets(col, mats, rifle_parent, _loft_shell)
    muzzle_jets, m_light = _build_muzzle_brake_jets(col, mats, rifle_parent)
    slipstreams = _build_gyro_slipstream_ribbons(col, mats, world_parent)
    mach_waves = VX.build_mach_shock_shimmer(col, mats, world_parent, _loft_shell)
    copper_glints = VX.build_copper_glint_streaks(col, mats, world_parent)
    return {
        "primer_powder": primer_powder, "chamber_burst": ch_burst, "bore_plume": bore_plume,
        "bore_streaks": bore_streaks, "ignition_light": ch_light, "rifling_bite_sparks": bite_sparks,
        "muzzle_cores": muzzle_cores, "muzzle_jets": muzzle_jets, "muzzle_light": m_light,
        "slipstream_ribbons": slipstreams, "mach_waves": mach_waves, "copper_glints": copper_glints,
        "all_objects": [
            *primer_powder, ch_burst, bore_plume, *bore_streaks, ch_light, bite_sparks,
            *muzzle_cores, *muzzle_jets, m_light, *slipstreams, *mach_waves, copper_glints,
        ],
    }
