"""hero_sniper_vfx_extra.py — Primer Flash, Scorching Granular Powder, Rifling-Bite Sparks & Beat 4 Spinning Copper Glints."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix  # type: ignore[import-not-found]

import sniper_contract as C
import studio_animation as SA


def _finish(name: str, bm: Any, mat: Any, col: Any, parent: Any, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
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


def build_primer_and_powder_ignition(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Primer flash jet + 76 scorching extruded gunpowder grains inside cutaway `.50` brass casing + 150W flash light."""
    objs: list[Any] = []

    # 1. Blazing white-gold primer flash cone shooting forward from primer pocket (`X=-0.246 -> -0.224`, `f=32..60`)
    bm_pf = bmesh.new()
    n_u, n_t = 18, 20
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = 0.024 * u
        r = max(0.00015, (0.0014 + 0.0044 * (u ** 0.65)) * (max(0.0, math.sin(math.pi * u)) ** 0.55))
        rings.append([bm_pf.verts.new((x, r * math.cos(2.0 * math.pi * j / n_t), r * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)])
    for i in range(len(rings) - 1):
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm_pf.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    p0, p1 = bm_pf.verts.new((0.0, 0.0, 0.0)), bm_pf.verts.new((0.024, 0.0, 0.0))
    for j in range(n_t):
        jn = (j + 1) % n_t
        bm_pf.faces.new((p0, rings[0][jn], rings[0][j]))
        bm_pf.faces.new((rings[-1][j], rings[-1][jn], p1))
    p_flash = _finish("VFX_Primer_Flash", bm_pf, mats.get("mach_diamond_core"), col, parent)
    p_flash.location = (C.PRIMER_X + 0.002, 0.0, 0.0)
    for f in (32, 34, 38, 44, 52, 58, 64):
        amp = C.smoothstep(32.0, 36.0, float(f)) * (1.0 - C.smoothstep(44.0, 64.0, float(f)))
        s = max(0.05, 0.15 + 1.05 * amp)
        _key(p_flash, f, rot=(0.25 * (f - 32), 0.0, 0.0), scale=(s * 1.15, s, s))
    SA.set_fcurve_interp(p_flash, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(p_flash, [(32, 64)], total_frames=C.TOTAL_FRAMES)
    objs.append(p_flash)

    # 2. 76 extruded stick-powder pellets packed inside the cutaway `.50 BMG` brass casing (`X=-0.242..-0.184`)
    rng = random.Random(5012)
    bm_pw = bmesh.new()
    for _ in range(76):
        px = rng.uniform(-0.241, -0.185)
        # Keep tightly inside tapered casing interior (`r_max ~ 0.0074` near rear, narrowing near shoulder)
        r_lim = C.lerp(0.0072, 0.0046, C.smoothstep(-0.200, -0.184, px))
        rad = r_lim * math.sqrt(rng.uniform(0.02, 0.92))
        ang = rng.uniform(0.0, 2.0 * math.pi)
        py, pz = rad * math.cos(ang), rad * math.sin(ang)
        g_len = rng.uniform(0.0020, 0.0034)
        g_rad = rng.uniform(0.00042, 0.00062)
        rot_m = Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix().to_4x4()
        xf = Matrix.Translation((px, py, pz)) @ rot_m
        bmesh.ops.create_cone(bm_pw, cap_ends=True, segments=7, radius1=g_rad, radius2=g_rad, depth=g_len, matrix=xf)
    powder = _finish("VFX_Granular_Powder", bm_pw, mats.get("powder_grain_hot"), col, parent, cast_shadow=False)
    for f in (1, 38, 52, 74, 105, 138):
        burn = 1.0 - 0.86 * C.smoothstep(58.0, 138.0, float(f))
        _key(powder, f, scale=(1.0, max(0.12, burn), max(0.12, burn)))
    SA.set_fcurve_interp(powder, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(powder, [(1, 138)], total_frames=C.TOTAL_FRAMES)
    objs.append(powder)

    # 3. Dedicated crisp primer ignition flash light peaking right after `pin_strike=32` -> `shot_fire=38`
    ld = bpy.data.lights.new("VFX_Primer_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.54, 0.020), 0.008
    lobj = bpy.data.objects.new("VFX_Primer_Flash_Light", ld)
    lobj.location, lobj.parent = (C.PRIMER_X + 0.008, -0.010, 0.002), parent
    col.objects.link(lobj)
    for f, pwr in ((1, 0.0), (31, 0.0), (34, 110.0), (40, 105.0), (52, 42.0), (68, 12.0), (88, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld.energy = float(pwr)
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    objs.append(lobj)
    return objs


def build_rifling_bite_sparks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Micro-incandescent copper/steel friction glints right where spiral lands carve the bullet jacket (`f=230..580`)."""
    rng = random.Random(3801)
    bm = bmesh.new()
    for i in range(14):
        ang = (i / 14.0) * 2.0 * math.pi + rng.uniform(-0.18, 0.18)
        # Keep concentrated on the camera-facing & top/bottom land bite seams (`r=0.0064..0.0069m`)
        sx = rng.uniform(-0.016, 0.002)
        r = rng.uniform(0.00638, 0.00682)
        sy, sz = r * math.cos(ang), r * math.sin(ang)
        m = Matrix.Translation((sx, sy, sz)) @ Matrix.Diagonal((5.8, 1.0, 1.0, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.00014, 0.00026), matrix=m)
    sparks = _finish("VFX_Rifling_Bite_Sparks", bm, mats.get("muzzle_sparks"), col, parent, cast_shadow=False)
    for f in sorted(set(range(230, 581, 4)) | {230, 245, 380, 525, 580}):
        bx, spin = C.bullet_pose(float(f))
        env = C.smoothstep(230.0, 248.0, float(f)) * (1.0 - C.smoothstep(525.0, 580.0, float(f)))
        pulse = 0.78 + 0.28 * math.sin(0.55 * f)
        sc = max(0.05, env * pulse)
        _key(sparks, f, loc=(bx, 0.0, 0.0), rot=(spin * 0.85, 0.0, 0.0), scale=(sc, sc, sc))
    SA.set_fcurve_interp(sparks, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(sparks, [(230, 580)], total_frames=C.TOTAL_FRAMES)
    return sparks


def build_copper_glint_streaks(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Six sleek curved circumferential metallic copper glint arcs showing 150,000 RPM spin in Beat 4 (`f=686..960`)."""
    bm = bmesh.new()
    # Staggered circumferential motion-glint arcs hugging the bullet bearing shank & ogive shoulder
    arcs = (
        (-0.0145, 0.00695, 0.00, 1.18, 0.00065),
        (-0.0095, 0.00725, 1.15, 1.35, 0.00072),
        (-0.0045, 0.00710, 2.25, 1.25, 0.00068),
        ( 0.0005, 0.00685, 3.35, 1.12, 0.00060),
        ( 0.0048, 0.00595, 4.45, 0.98, 0.00052),
        (-0.0115, 0.00755, 5.35, 1.10, 0.00058),
    )
    n_seg = 22
    for x0, rad, a0, span, half_w in arcs:
        verts_l, verts_r = [], []
        for i in range(n_seg + 1):
            u = i / float(n_seg)
            ang = a0 + span * u
            taper = max(0.0, math.sin(math.pi * u)) ** 0.70
            # Slight helical pitch matching the bullet's 2.5-turn rifling twist
            x = x0 + 0.0018 * (u - 0.5)
            w = max(0.00004, half_w * taper)
            r_out = rad + 0.00028 * taper
            ct, st = math.cos(ang), math.sin(ang)
            verts_l.append(bm.verts.new((x - w, r_out * ct, r_out * st)))
            verts_r.append(bm.verts.new((x + w, r_out * ct, r_out * st)))
        for i in range(n_seg):
            bm.faces.new((verts_l[i], verts_r[i], verts_r[i + 1], verts_l[i + 1]))

    glints = _finish("VFX_Copper_Glint_Streaks", bm, mats.get("copper_glint_streak"), col, parent, cast_shadow=False)
    kfs = sorted(set(range(686, C.TOTAL_FRAMES + 1, 2)) | {686, 700, 735, 795, 860, 910, C.TOTAL_FRAMES})
    for f in kfs:
        bx, spin = C.bullet_pose(float(f))
        alpha = C.smoothstep(686.0, 736.0, float(f))
        sc = max(0.05, C.lerp(0.25, 1.00, alpha))
        _key(glints, f, loc=(bx, 0.0, 0.0), rot=(spin * 1.12, 0.0, 0.0), scale=(sc, sc, sc))
    SA.set_fcurve_interp(glints, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(glints, [(686, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return glints


def build_mach_shock_shimmer(col: Any, mats: dict[str, Any], parent: Any, loft_fn: Any) -> list[Any]:
    """Razor-sharp dual-layer Mach ~2.6 supersonic bow-wave cone & trailing shock shimmer ring (`f=684..960`)."""
    mat_shk = mats.get("mach_shock_shimmer")
    f0, f1 = 684, C.TOTAL_FRAMES
    kfs = sorted(set(range(f0, f1 + 1, 3)) | {684, 692, 710, 745, 795, 860, 910, f1})
    cone = loft_fn(
        "VFX_Mach_Shock_Cone", mat_shk, col, parent,
        lambda u: 0.0205 - 0.0645 * u,
        lambda u, th: (0.0011 + 0.0260 * (max(0.0, u) ** 0.94)) * (1.0 + 0.018 * math.sin(6.0 * th + 14.0 * u)),
        n_u=34, n_t=40, axis="X", closed=False,
    )
    inner = loft_fn(
        "VFX_Mach_Shock_Inner", mat_shk, col, parent,
        lambda u: 0.0070 - 0.0430 * u,
        lambda u, th: (0.0066 + 0.0155 * (max(0.0, u) ** 0.90)) * (1.0 + 0.020 * math.cos(5.0 * th - 12.0 * u)),
        n_u=26, n_t=36, axis="X", closed=False,
    )
    ring = loft_fn(
        "VFX_Mach_Shock_Ring", mat_shk, col, parent,
        lambda u: -0.0135 - 0.0185 * u,
        lambda u, th: (0.0102 + 0.0115 * math.sin(math.pi * u)) * (1.0 + 0.024 * math.cos(5.0 * th - 10.0 * u)),
        n_u=22, n_t=36, axis="X", closed=False,
    )
    for obj in (cone, inner, ring):
        for f in kfs:
            bx, spin = C.bullet_pose(float(f))
            sc = C.lerp(0.22, 1.00, C.smoothstep(684.0, 740.0, float(f)))
            _key(obj, f, loc=(bx, 0.0, 0.0), rot=(spin * 0.16, 0.0, 0.0), scale=(sc, sc, sc))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    return [cone, inner, ring]


def build_bore_pressure_streaks(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Six blazing turbulent molten amber-gold propellant pressure streaks + tracking bore firelight (`f=40..686`)."""
    bm = bmesh.new()
    n_u = 42
    for idx in range(6):
        phi0 = idx * (2.0 * math.pi / 6.0) + 0.22 * (idx % 2)
        r_base = 0.0024 + 0.0022 * ((idx % 3) / 2.0)
        vl, vr = [], []
        for i in range(n_u + 1):
            u = i / float(n_u)  # 0.0 tail -> 1.0 right at bullet base (X=0.0)
            x = -(1.0 - u)
            env = (max(0.0, math.sin(math.pi * max(0.02, min(0.98, u)))) ** 0.45) * (0.45 + 0.55 * u)
            ang = phi0 + 1.85 * u + 0.22 * math.sin(11.0 * u + idx * 1.7)
            r_c = min(0.0056, r_base + 0.0012 * math.sin(8.0 * u + idx))
            half_w = max(0.00025, 0.00165 * env)
            ct, st = math.cos(ang), math.sin(ang)
            cy, cz = r_c * ct, r_c * st
            vl.append(bm.verts.new((x, cy - half_w * st, cz + half_w * ct)))
            vr.append(bm.verts.new((x, cy + half_w * st, cz - half_w * ct)))
        for i in range(n_u):
            bm.faces.new((vl[i], vr[i], vr[i + 1], vl[i + 1]))

    streaks = _finish("VFX_Bore_Pressure_Streaks", bm, mats.get("bore_gas_streaks"), col, parent, cast_shadow=False)
    kfs = sorted(set(range(40, 687, 3)) | {40, 52, 165, 235, 245, 380, 525, 660, 680, 686})
    for f in kfs:
        bx, _ = C.bullet_pose(float(f))
        front_x = min(bx - 0.017, C.MUZZLE_BRAKE_START_X + 0.018)
        tail_x = max(C.CHAMBER_X - 0.006, front_x - 0.220)
        col_len = max(0.018, front_x - tail_x)
        syz = C.lerp(0.35, 1.00, C.smoothstep(40.0, 60.0, float(f))) * (1.0 - 0.88 * C.smoothstep(676.0, 686.0, float(f)))
        _key(streaks, f, loc=(front_x, 0.0, 0.0), rot=(0.11 * (f - 40), 0.0, 0.0), scale=(col_len, max(0.05, syz), max(0.05, syz)))
    SA.set_fcurve_interp(streaks, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(streaks, [(40, 686)], total_frames=C.TOTAL_FRAMES)

    # Tracking molten amber firelight illuminating bright CNC rifling lands & copper bullet base (`f=38..690`)
    ld = bpy.data.lights.new("VFX_Bore_Gas_Light", type="POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.52, 0.04), 0.008
    lobj = bpy.data.objects.new("VFX_Bore_Gas_Light", ld)
    lobj.parent = parent
    col.objects.link(lobj)
    for f in sorted(set(range(38, 691, 6)) | {1, 37, 38, 52, 235, 245, 380, 525, 665, 680, 690, C.TOTAL_FRAMES}):
        bx, _ = C.bullet_pose(float(f))
        lobj.location = (min(bx - 0.028, C.MUZZLE_BRAKE_START_X), -0.005, 0.002)
        lobj.keyframe_insert("location", frame=f)
        pwr = 0.0 if (f < 38 or f > 690) else 26.0 * C.smoothstep(38.0, 52.0, float(f)) * (1.0 - C.smoothstep(665.0, 690.0, float(f)))
        ld.energy = float(pwr)
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lobj, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return [streaks, lobj]


def build_muzzle_baffle_core_jets(col: Any, mats: dict[str, Any], parent: Any, loft_fn: Any) -> list[Any]:
    """Sharp symmetrical 42-48deg V-shaped amber-gold core tongues + annular crown core + subtle blast shock ring."""
    mat_core = mats.get("muzzle_jet_core") or mats.get("muzzle_plume_vol")
    mat_shk = mats.get("mach_shock_shimmer")
    objs: list[Any] = []
    f0, f1 = 662, 795
    kfs = sorted(set(range(f0, f1 + 1, 2)) | {662, 674, 680, 685, 692, 715, 755, 795})

    for port_i, (px, len_nom, rx_nom, rz_nom, sw_deg) in enumerate((
        (0.579, 0.088, 0.0068, 0.0185, 42.0), (0.603, 0.070, 0.0058, 0.0150, 48.0),
    )):
        for side_s, tag in ((-1.0, "R"), (1.0, "L")):
            seed = 2.1 * port_i + (0.9 if side_s > 0.0 else 3.1)

            def _core_r(u: float, th: float, _sd: float = seed) -> float:
                c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.04))
                flare = (0.28 + 0.72 * (max(0.0, u) ** 0.44)) * (max(0.0, 1.0 - u) ** 0.68)
                jagged = 1.0 + 0.30 * math.sin(5.0 * th + 13.0 * u + _sd) + 0.16 * math.cos(7.0 * th - 17.0 * u)
                return max(0.02, flare * c0 * jagged)

            jet = loft_fn(
                f"VFX_Muzzle_CoreJet_P{port_i + 1}_{tag}", mat_core, col, parent,
                lambda u, _ss=side_s: _ss * u, _core_r, n_u=36, n_t=26, axis="Y",
            )
            jet.location, jet.rotation_mode = (px, side_s * 0.0165, 0.0), "YXZ"
            yaw_z = side_s * math.radians(sw_deg)
            for f in kfs:
                amp = C.muzzle_jet_scale(float(f))
                s_len = len_nom * max(0.05, 0.10 + 1.00 * (max(0.0, amp) ** 0.72))
                s_env = max(0.05, 0.20 + 0.86 * amp)
                _key(jet, f, rot=(0.0, 0.0, yaw_z), scale=(rx_nom * s_env, s_len, rz_nom * s_env))
            SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
            SA.keyframe_visibility(jet, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
            objs.append(jet)

    # Open-centered fiery amber-gold crown core strictly behind >=84% of exiting .50 copper bullet
    def _crown_r(u: float, th: float) -> float:
        flare = 0.48 + 0.52 * math.sin(0.85 * math.pi * u)
        return max(0.44, flare * (1.0 + 0.22 * math.sin(6.0 * th + 11.0 * u)))

    crown = loft_fn("VFX_Muzzle_Crown_Core", mat_core, col, parent, lambda u: u, _crown_r, n_u=24, n_t=26, axis="Y", closed=False)
    crown_x0 = C.MUZZLE_BRAKE_END_X - 0.006
    crown.location = (crown_x0, 0.0, 0.0)
    for f in kfs:
        amp = C.muzzle_jet_scale(float(f))
        bx, _ = C.bullet_pose(float(f))
        max_x = min(C.MUZZLE_BRAKE_END_X + 0.018 * amp, (bx - 0.5 * C.CART50_BULLET_LEN) + 0.0075)
        s_len = max(0.0030, max_x - crown_x0)
        s_rad = 0.0145 * max(0.08, 0.22 + 0.82 * amp)
        _key(crown, f, rot=(0.0, 0.0, -0.5 * math.pi), scale=(s_rad, s_len, s_rad))
    SA.set_fcurve_interp(crown, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(crown, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    objs.append(crown)

    # Subtle open-lathe atmospheric muzzle blast shock ring framing the exiting bullet base
    ring = loft_fn(
        "VFX_Muzzle_Blast_Ring", mat_shk, col, parent,
        lambda u: 0.0032 * (u - 0.5),
        lambda u, th: (0.0105 + 0.0155 * math.sin(math.pi * u)) * (1.0 + 0.03 * math.sin(6.0 * th)),
        n_u=18, n_t=36, axis="X", closed=False,
    )
    ring.location = (C.MUZZLE_BRAKE_END_X + 0.0002, 0.0, 0.0)
    for f in sorted(set(range(676, 735, 2)) | {676, 680, 685, 695, 715, 734}):
        s_yz = C.lerp(0.42, 2.25, C.clamp((f - 676.0) / 58.0, 0.0, 1.0) ** 0.72)
        _key(ring, f, scale=(1.0, s_yz, s_yz))
    SA.set_fcurve_interp(ring, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(ring, [(676, 734)], total_frames=C.TOTAL_FRAMES)
    objs.append(ring)
    return objs
