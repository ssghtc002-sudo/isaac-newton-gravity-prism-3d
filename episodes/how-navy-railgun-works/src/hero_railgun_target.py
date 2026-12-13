"""hero_railgun_target.py — Triple 100mm RHA Steel Armor Plates, Beveled I-Beam Stands & 90 Molten Spall/Slag Debris (S2-25, <= 350 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA

_FONT_PATH = Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, *, smooth: bool = False, shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    return _link(col, obj, parent)


def _add_beveled_cube(bm: Any, sx: float, sy: float, sz: float, center: tuple[float, float, float], bevel_w: float = 0.005) -> None:
    sub = bmesh.new()
    m = Matrix.Scale(sx, 4, (1, 0, 0)) @ Matrix.Scale(sy, 4, (0, 1, 0)) @ Matrix.Scale(sz, 4, (0, 0, 1))
    bmesh.ops.create_cube(sub, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel_w, segments=2, affect="EDGES")
    bmesh.ops.translate(sub, vec=Vector(center), verts=sub.verts)
    vmap = [bm.verts.new(v.co) for v in sub.verts]
    for f in sub.faces:
        bm.faces.new([vmap[v.index] for v in f.verts])
    sub.free()


def _make_ibeam_leg(col: Any, name: str, tx: float, ly: float, mat: Any, parent: Any) -> Any:
    """Welded beveled dark industrial I-beam target stand leg with footplate & side gussets."""
    bm = bmesh.new()
    _add_beveled_cube(bm, 0.28, 0.24, 0.04, (0.0, 0.0, 0.18), 0.004)
    _add_beveled_cube(bm, 0.16, 0.032, 0.80, (0.0, -0.072, 0.595), 0.004)
    _add_beveled_cube(bm, 0.16, 0.032, 0.80, (0.0, 0.072, 0.595), 0.004)
    _add_beveled_cube(bm, 0.036, 0.13, 0.80, (0.0, 0.0, 0.595), 0.003)
    _add_beveled_cube(bm, 0.18, 0.20, 0.04, (0.0, 0.0, 0.975), 0.004)
    _add_beveled_cube(bm, 0.22, 0.026, 0.20, (0.0, 0.0, 0.295), 0.003)
    obj = _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=True)
    obj.location = (tx, ly, 0.0)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return obj


def _add_exit_spall_petals(bm: Any, x_face: float, hr: float, rng: random.Random) -> None:
    """Add 9 jagged bent dark charred-steel exit petals (ZERO yellow starburst spikes; molten mat 2 ONLY on recessed inner root)."""
    n_petals = 9
    for i in range(n_petals):
        a0 = 2.0 * math.pi * i / n_petals + rng.uniform(-0.14, 0.14)
        da = rng.uniform(0.22, 0.30)
        p_len = rng.uniform(0.036, 0.082)
        r_base, r_mid, r_tip, th = hr * 1.03, hr * rng.uniform(1.22, 1.40), hr * rng.uniform(1.36, 1.58), 0.014
        b0 = bm.verts.new((x_face, r_base * math.cos(a0 - da), r_base * math.sin(a0 - da)))
        b1 = bm.verts.new((x_face, r_base * math.cos(a0 + da), r_base * math.sin(a0 + da)))
        m0 = bm.verts.new((x_face + p_len * 0.58, r_mid * math.cos(a0 - da * 0.88), r_mid * math.sin(a0 - da * 0.88)))
        m1 = bm.verts.new((x_face + p_len * 0.58, r_mid * math.cos(a0 + da * 0.88), r_mid * math.sin(a0 + da * 0.88)))
        # Blunt torn steel tab tips (2 vertices instead of pointy cartoon triangle spike!)
        t0 = bm.verts.new((x_face + p_len * rng.uniform(0.86, 1.05), r_tip * math.cos(a0 - da * 0.58), r_tip * math.sin(a0 - da * 0.58)))
        t1 = bm.verts.new((x_face + p_len * rng.uniform(0.86, 1.05), r_tip * math.cos(a0 + da * 0.58), r_tip * math.sin(a0 + da * 0.58)))
        o0 = bm.verts.new((x_face - 0.004, (r_base + th) * math.cos(a0 - da), (r_base + th) * math.sin(a0 - da)))
        o1 = bm.verts.new((x_face - 0.004, (r_base + th) * math.cos(a0 + da), (r_base + th) * math.sin(a0 + da)))
        om0 = bm.verts.new((x_face + p_len * 0.48, (r_mid + th) * math.cos(a0 - da * 0.88), (r_mid + th) * math.sin(a0 - da * 0.88)))
        om1 = bm.verts.new((x_face + p_len * 0.48, (r_mid + th) * math.cos(a0 + da * 0.88), (r_mid + th) * math.sin(a0 + da * 0.88)))
        ot0 = bm.verts.new((x_face + p_len * 0.82, (r_tip + th * 0.7) * math.cos(a0 - da * 0.58), (r_tip + th * 0.7) * math.sin(a0 - da * 0.58)))
        ot1 = bm.verts.new((x_face + p_len * 0.82, (r_tip + th * 0.7) * math.cos(a0 + da * 0.58), (r_tip + th * 0.7) * math.sin(a0 + da * 0.58)))
        # ALL outer/bent petal faces & jagged tips -> dark charred steel (1); ONLY recessed base inner shear -> molten (2)!
        for verts, mi in (
            ((b0, b1, m1, m0), 2), ((m0, m1, t1, t0), 1),
            ((o1, o0, om0, om1), 1), ((om1, om0, ot0, ot1), 1),
            ((b0, m0, om0, o0), 1), ((b1, o1, om1, m1), 1),
            ((m0, t0, ot0, om0), 1), ((m1, om1, ot1, t1), 1), ((t0, t1, ot1, ot0), 1),
        ):
            try:
                f = bm.faces.new(verts)
                f.material_index = mi
            except ValueError:
                pass


def _make_rha_plate(col: Any, name: str, tx: float, mats: dict[str, Any], parent: Any, *, breached: bool) -> Any:
    """Solid 100mm RHA steel plate; breached features tight scorched entry rim, jagged charred exit petals & recessed molten bore."""
    bm, hx, hy, hz, hr, segs = bmesh.new(), 0.050, 0.85, 1.10, 0.102, 28
    if not breached:
        m = Matrix.Scale(2 * hx, 4, (1, 0, 0)) @ Matrix.Scale(2 * hy, 4, (0, 1, 0)) @ Matrix.Scale(2 * hz, 4, (0, 0, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES")
    else:
        rng = random.Random(int(round(tx * 100)))
        spec = (
            (-hx, hr * 1.24, 0.04, 0.000), (-hx - 0.012, hr * 1.08, 0.06, 0.004), (-hx * 0.72, hr * 0.96, 0.03, 0.000),
            (hx * 0.72, hr * 1.00, 0.03, 0.000), (hx + 0.022, hr * 1.15, 0.10, 0.008), (hx, hr * 1.38, 0.06, 0.000),
        )
        rings = []
        for xs, ri, rj, xj in spec:
            ring = []
            for j in range(segs):
                a = 2.0 * math.pi * j / segs
                rr = ri * (1.0 + rng.uniform(-rj, rj))
                ring.append(bm.verts.new((xs + rng.uniform(-xj, xj), rr * math.cos(a), rr * math.sin(a))))
            rings.append(ring)
        of = [bm.verts.new((-hx, max(-hy, min(hy, 1.56 * math.cos(2 * math.pi * j / segs))), max(-hz, min(hz, 1.56 * math.sin(2 * math.pi * j / segs))))) for j in range(segs)]
        ob = [bm.verts.new((hx, v.co.y, v.co.z)) for v in of]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((of[j], of[jn], rings[0][jn], rings[0][j]))
            bm.faces.new((rings[-1][j], rings[-1][jn], ob[jn], ob[j]))
            bm.faces.new((ob[j], ob[jn], of[jn], of[j]))
            for k in range(len(rings) - 1):
                f = bm.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))
                # Tight dark charred entry/exit lips (1); recessed inner penetration bore ONLY -> molten rim (2)!
                f.material_index = 2 if k == 2 else 1
        _add_exit_spall_petals(bm, hx, hr, rng)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mlist = [mats["rha_armor_breached"], mats["rha_charred_steel"], mats["armor_melted_rim"]] if breached else [mats["rha_armor_plate"]]
    obj = _finish_mesh(col, name, bm, mlist, parent, smooth=False, shadow=True)
    obj.location = (tx, 0.0, C.BARREL_Z)
    return obj


def _make_plate_stencil(col: Any, label: str, tx: float, mat: Any, parent: Any) -> Any:
    """Physical non-emissive naval stencil (`A-1`, `A-2`, `A-3`) on visible upper-near face of each RHA plate."""
    fc = bpy.data.curves.new(f"Hero_ArmorStencil_{label}_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = label, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.22, 0.0025, 0.0005
    if _FONT_PATH.is_file():
        fc.font = bpy.data.fonts.load(str(_FONT_PATH), check_existing=True)
    obj = bpy.data.objects.new(f"Hero_ArmorStencil_{label}", fc)
    obj.data.materials.append(mat)
    obj.location = (tx + 0.054, -0.56, C.BARREL_Z + 0.78)
    obj.rotation_euler = Euler((math.pi * 0.5, 0.0, math.pi * 0.5), "XYZ")
    return _link(col, obj, parent)


def _make_slag_jet(col: Any, name: str, x0: float, length: float, r0: float, r1: float, seed: int, mat: Any, parent: Any, *, u_max: float = 1.0) -> Any:
    """Expanding conical hypervelocity spall/plasma burst along +X with turbulent molten edges."""
    rng = random.Random(seed)
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, segs, rings_n, rings = bmesh.new(), 24, 14, []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        base_r = C.lerp(r0, r1, u ** 0.85)
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            wob = 1.0 + 0.24 * (0.55 * math.sin(3.0 * a + u * 8.5 + p1) + 0.45 * math.cos(5.0 * a - u * 12.0 + p2)) * math.sin(math.pi * u)
            rr = max(0.012, base_r * wob)
            ring.append(bm.verts.new((length * u, rr * math.cos(a), rr * math.sin(a))))
        rings.append(ring)
    for i in range(rings_n):
        u0, u1 = (i / rings_n) * u_max, ((i + 1) / rings_n) * u_max
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    obj = _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)
    obj.location = (x0, 0.0, C.BARREL_Z)
    return obj


def _make_slag_chunk(col: Any, name: str, rng: random.Random, mats: dict[str, Any], parent: Any) -> Any:
    """Multi-material sheared RHA steel shrapnel: dark charred steel body (mat 0) + molten sheared rim ONLY (mat 1)."""
    bm = bmesh.new()
    sx, sy, sz = rng.uniform(0.014, 0.032), rng.uniform(0.030, 0.068), rng.uniform(0.022, 0.052)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        j = rng.uniform(0.74, 1.24)
        v.co = Vector((v.co.x * sx * j, v.co.y * sy * j, v.co.z * sz * j))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 0 if abs(f.normal.x) >= 0.36 else 1
    return _finish_mesh(col, name, bm, [mats["rha_charred_steel"], mats["armor_melted_rim"]], parent, smooth=False, shadow=False)


def _make_spark_streak(col: Any, name: str, length: float, width: float, mat: Any, parent: Any) -> Any:
    bm = bmesh.new()
    m = Matrix.Scale(length, 4, (1, 0, 0)) @ Matrix.Scale(width, 4, (0, 1, 0)) @ Matrix.Scale(width, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return _finish_mesh(col, name, bm, [mat], parent, smooth=False, shadow=False)


def _add_point_light(col: Any, name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = rgb, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_glossy = False
    obj.visible_camera = False
    return _link(col, obj, parent)


def build_triple_armor_target(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """3x 100mm RHA plates (A-1/A-2/A-3), jagged charred exit petals, conical hypervelocity spall bursts & 2x Plate-3 sparks."""
    t_root = bpy.data.objects.new("Hero_ArmorTarget_Root", None)
    _link(col, t_root, root)
    intact_list, breached_list, spark_groups, jet_objs = [], [], [], []
    leg_mat = mats["rha_armor_plate"]

    # Expanding conical hypervelocity spall/plasma bursts (`r0=0.08 -> r1=0.34`, molten orange-gold edges, ZERO white marshmallow!)
    specs = (
        (C.TARGET_PLATE_XS[0], "armor_plate1_punch", 0.68, 0.32, 0.85, 42, 10),
        (C.TARGET_PLATE_XS[1], "armor_plate2_punch", 0.68, 0.34, 0.85, 42, 10),
        (C.TARGET_PLATE_XS[2], "armor_plate3_punch", 0.56, 0.34, 1.00, 84, 16),
    )
    for idx, (tx, pkey, j_len, j_r1, u_max, n_sparks, n_chunks) in enumerate(specs, start=1):
        fp = C.EV[pkey]
        f_swap = min(fp, next((f for f in range(1600, C.TOTAL_FRAMES) if C.projectile_kinematics(float(f))["dart_x"] + 0.69 >= tx - 0.055), fp))
        for side, ly in (("L", -0.66), ("R", 0.66)):
            _make_ibeam_leg(col, f"Hero_ArmorLeg_{idx}_{side}", tx, ly, leg_mat, t_root)
        _make_plate_stencil(col, f"A-{idx}", tx, mats["stencil_brand"], t_root)
        p_int = _make_rha_plate(col, f"Hero_ArmorPlate_{idx}_Intact", tx, mats, t_root, breached=False)
        p_brk = _make_rha_plate(col, f"Hero_ArmorPlate_{idx}_Breached", tx, mats, t_root, breached=True)
        SA.keyframe_visibility(p_int, ((1, f_swap - 1),), total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(p_brk, ((f_swap, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
        intact_list.append(p_int); breached_list.append(p_brk)

        # Conical molten orange-gold hypervelocity spall/plasma burst + slender needle heart (ZERO uniform white marshmallow!)
        j_out = _make_slag_jet(col, f"VFX_ArmorJet_{idx}_Outer", tx + 0.02, j_len, 0.080, j_r1, 800 + idx, mats["armor_spall_plume"], t_root, u_max=u_max)
        j_cor = _make_slag_jet(col, f"VFX_ArmorJet_{idx}_Core", tx + 0.02, j_len * 0.56, 0.026, 0.072, 810 + idx, mats["mach7_plasma_core"], t_root, u_max=1.0)
        SA.keyframe_visibility(j_out, ((f_swap, min(C.TOTAL_FRAMES, fp + 115)),), total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(j_cor, ((f_swap, min(C.TOTAL_FRAMES, fp + 88)),), total_frames=C.TOTAL_FRAMES)
        jet_objs.extend((j_out, j_cor))

        rng, sp_objs = random.Random(900 + idx * 37), []
        for si in range(n_sparks):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            tier = si % 3
            spd = rng.uniform(2.8, 6.4) if tier == 0 else (rng.uniform(5.6, 11.2) if tier == 1 else rng.uniform(9.2, 17.5))
            fwd = rng.uniform(0.45, 1.0) if si >= (10 if idx == 3 else 8) else rng.uniform(-0.85, -0.25)
            spread = rng.uniform(0.24, 0.72 if idx == 3 else 0.64)
            vx, vy, vz = fwd * spd, math.cos(ang) * spd * spread, math.sin(ang) * spd * spread + rng.uniform(0.1, 2.3)
            s_len = rng.uniform(0.04, 0.11) if tier == 0 else (rng.uniform(0.10, 0.22) if tier == 1 else rng.uniform(0.18, 0.36))
            s_rad = rng.uniform(0.003, 0.006) if tier == 0 else rng.uniform(0.005, 0.011)
            sp = _make_spark_streak(col, f"VFX_ArmorSpall_{idx}_{si:02d}", s_len, s_rad, mats["armor_spall_sparks"], t_root)
            f0 = f_swap + (si % 16)
            for df in (0, 6, 16, 32, 58, 92, 118):
                fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
                sp.location = (tx + (0.075 if fwd > 0 else -0.075) + vx * dt, vy * dt, max(0.05, C.BARREL_Z + vz * dt - 4.9 * dt * dt))
                sp.rotation_euler = Vector((vx, vy, vz - 9.8 * dt)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
                sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
            SA.keyframe_visibility(sp, ((f0, min(C.TOTAL_FRAMES, f0 + 116)),), total_frames=C.TOTAL_FRAMES)
            sp_objs.append(sp)

        for ci in range(n_chunks):
            ang, spd = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(2.6, 9.2)
            fwd = rng.uniform(0.50, 0.98) if ci >= 2 else rng.uniform(-0.68, -0.25)
            vx, vy, vz = fwd * spd, math.cos(ang) * spd * 0.50, math.sin(ang) * spd * 0.50 + rng.uniform(0.4, 2.2)
            sl = _make_slag_chunk(col, f"VFX_ArmorSlag_{idx}_{ci:02d}", rng, mats, t_root)
            f0 = f_swap + (ci % 10)
            rx0, ry0, rz0 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
            wx, wy, wz = rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0)
            for df in (0, 8, 20, 42, 74, 110):
                fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
                sl.location = (tx + (0.08 if fwd > 0 else -0.08) + vx * dt, vy * dt, max(0.06, C.BARREL_Z + vz * dt - 4.9 * dt * dt))
                sl.rotation_euler = Euler((rx0 + wx * dt, ry0 + wy * dt, rz0 + wz * dt), "XYZ")
                sl.keyframe_insert("location", frame=fi); sl.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(sl, "LINEAR", data_paths=("location", "rotation_euler"))
            SA.keyframe_visibility(sl, ((f0, min(C.TOTAL_FRAMES, f0 + 108)),), total_frames=C.TOTAL_FRAMES)
            sp_objs.append(sl)
        spark_groups.append(sp_objs)

        lt_a = _add_point_light(col, f"VFX_ArmorFlash_{idx}", (tx, 0.0, C.BARREL_Z), (1.0, 0.46, 0.06), 0.025, t_root)
        for fi, e in ((1, 0.0), (f_swap - 2, 0.0), (f_swap + 2, 42.0), (fp + 2, 45.0), (fp + 24, 18.0), (fp + 78, 0.0)):
            lt_a.data.energy = e; lt_a.data.keyframe_insert("energy", frame=min(C.TOTAL_FRAMES, fi))
    return {"target_root": t_root, "plates_intact": intact_list, "plates_breached": breached_list, "spall_sparks": spark_groups, "armor_jets": jet_objs}
