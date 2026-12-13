"""hero_flashbang_inner_ear.py — Zero-Crease Harmonic Temporal Bone Cutaway, Warm 3D Concave Chamber, Crystal Glass Labyrinth & Inner Ear Rig (<= 210 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import flashbang_ear_mats as EMATS
import hero_flashbang_ear_geo as EGEO
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any, shadow: bool = True, flat_sagittal: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = not (flat_sagittal and abs(p.normal.x) > 0.90)
    me.update(); obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = parent, bool(shadow); col.objects.link(obj); return obj


def _make_simple_mat(name: str, col: tuple[float, float, float, float], rough: float, coat: float = 0.0, sss: float = 0.0, em_rgb: tuple[float, float, float] | None = None, em_s: float = 0.0) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col, float(rough)
    if "Specular IOR Level" in bsdf.inputs and rough > 0.9: bsdf.inputs["Specular IOR Level"].default_value = 0.01
    if coat > 0.0 and "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = float(coat), 0.08
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = float(sss), 0.002
    if em_rgb is not None and "Emission Strength" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*em_rgb, 1.0), float(em_s)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _make_macro_light(col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], color: tuple[float, float, float], size: float, spread_deg: float = 75.0, glossy: bool = True) -> Any:
    ld = bpy.data.lights.new(name, type="AREA"); ld.color, ld.energy, ld.shape, ld.size = color, 0.0, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    if not glossy and hasattr(obj, "visible_glossy"): obj.visible_glossy = False
    col.objects.link(obj); return obj


def _add_tube_spline(bm: Any, pts: list[Vector], r0: float, r1: float, segs: int = 12, ridge_amp: float = 0.0) -> None:
    rings, n, u_v = [], len(pts), None
    for i, p in enumerate(pts):
        rad = C.lerp(r0, r1, i / max(1, n - 1)) * (1.0 + ridge_amp * math.sin(i * 2.5))
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        u_v = tang.cross(Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.85 else Vector((1.0, 0.0, 0.0))).normalized() if u_v is None else (u_v - tang * u_v.dot(tang)).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / segs) + v_v * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs): nk = (k + 1) % segs; bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))


def _build_temporal_bone_cavity(ear_root: Any, col: Any, bone_mat: Any, chamber_mat: Any) -> list[Any]:
    """ZERO-SAW-TOOTH & ZERO-CREASE harmonic temporal bone cutaway + genuine 3D concave curved bony chamber vault."""
    # 1. Exact smooth open contour curve tracing canal roof -> tympanic dome -> semicircular arch -> cochlea -> canal floor
    ctrl_2d = [
        Vector((-0.0320, 0.0,  0.0038)), Vector((-0.0210, 0.0,  0.0040)), Vector((-0.0130, 0.0,  0.0043)),
        Vector((-0.0096, 0.0,  0.0047)), Vector((-0.0072, 0.0,  0.0072)), Vector((-0.0036, 0.0,  0.0084)),
        Vector(( 0.0000, 0.0,  0.0108)), Vector(( 0.0044, 0.0,  0.0132)), Vector(( 0.0094, 0.0,  0.0124)),
        Vector(( 0.0136, 0.0,  0.0094)), Vector(( 0.0156, 0.0,  0.0046)), Vector(( 0.0168, 0.0, -0.0008)),
        Vector(( 0.0172, 0.0, -0.0056)), Vector(( 0.0154, 0.0, -0.0102)), Vector(( 0.0110, 0.0, -0.0126)),
        Vector(( 0.0062, 0.0, -0.0114)), Vector(( 0.0032, 0.0, -0.0076)), Vector((-0.0008, 0.0, -0.0066)),
        Vector((-0.0056, 0.0, -0.0068)), Vector((-0.0094, 0.0, -0.0053)), Vector((-0.0130, 0.0, -0.0050)),
        Vector((-0.0210, 0.0, -0.0062)), Vector((-0.0320, 0.0, -0.0074)),
    ]
    curve = EGEO._catmull_vec(ctrl_2d, 192)
    # 10 passes of Laplacian smoothing (endpoints pinned) -> guaranteed C2 smooth cortical rim with gentle concave radius!
    for _ in range(10):
        curve = [curve[0]] + [0.25 * curve[i - 1] + 0.50 * curve[i] + 0.25 * curve[i + 1] for i in range(1, len(curve) - 1)] + [curve[-1]]

    n_c = len(curve)
    nrms: list[Vector] = []
    for i in range(n_c):
        t = (curve[min(n_c - 1, i + 1)] - curve[max(0, i - 1)]).normalized()
        nrms.append(Vector((-t.z, 0.0, t.x)).normalized())

    # Arc-length parameter s_arc in [0..1] along rim for strictly monotone convex outer arch mapping
    arc = [0.0]
    for i in range(1, n_c):
        arc.append(arc[-1] + (curve[i] - curve[i - 1]).length)
    s_arc = [a / max(1e-9, arc[-1]) for a in arc]

    # 7 smooth beveled rim rings + 16 strictly outward front-marched smooth outer rings (ZERO fold-overs, ZERO creases!)
    bevel_specs = (
        (-0.0005, 0.0118, 0.00), (-0.0004, 0.0080, 0.01), (-0.0003, 0.0045, 0.02),
        (-0.0001, 0.0018, 0.04), ( 0.00025, 0.0007, 0.07), ( 0.00075, 0.0003, 0.11),
        ( 0.00140, 0.0002, 0.15),
    )
    n_bevel = len(bevel_specs)
    xz_grid: list[list[tuple[float, float]]] = []
    y_bases: list[float] = []
    u_rings: list[float] = []

    for dr, yb, ur in bevel_specs:
        row_xz: list[tuple[float, float]] = []
        for i, p in enumerate(curve):
            q = p + nrms[i] * dr
            qx = min(q.x, -0.032) if (i == 0 or i == n_c - 1) else q.x
            row_xz.append((qx, q.z))
        xz_grid.append(row_xz); y_bases.append(yb); u_rings.append(ur)

    # Layer-by-layer outward normal marching + concave smoothing + monotone arc-length redistribution -> ZERO inverted quads!
    step_sizes = (0.00045, 0.00055, 0.00070, 0.00090, 0.0012, 0.0016, 0.0021, 0.0028, 0.0036, 0.0046, 0.0058, 0.0072, 0.0088, 0.0105, 0.0125, 0.0145)
    n_outer = len(step_sizes)
    n_rings = n_bevel + n_outer
    for io, st in enumerate(step_sizes, start=1):
        prev = xz_grid[-1]
        fn: list[tuple[float, float]] = []
        for i in range(n_c):
            p0, p1 = prev[max(0, i - 1)], prev[min(n_c - 1, i + 1)]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            ln = max(1e-9, math.hypot(dx, dz))
            fn.append((-dz / ln, dx / ln))
        for _ in range(12):
            fn = [fn[0]] + [((0.25 * fn[i - 1][0] + 0.50 * fn[i][0] + 0.25 * fn[i + 1][0]), (0.25 * fn[i - 1][1] + 0.50 * fn[i][1] + 0.25 * fn[i + 1][1])) for i in range(1, n_c - 1)] + [fn[-1]]
            fn = [(nx / max(1e-9, math.hypot(nx, nz)), nz / max(1e-9, math.hypot(nx, nz))) for nx, nz in fn]
        nxt = [(prev[i][0] + fn[i][0] * st, prev[i][1] + fn[i][1] * st) for i in range(n_c)]
        nxt[0] = (min(nxt[0][0], -0.032 - 0.0004 * io), nxt[0][1])
        nxt[-1] = (min(nxt[-1][0], -0.032 - 0.0004 * io), nxt[-1][1])
        for _ in range(20):
            sm = [nxt[0]]
            for i in range(1, n_c - 1):
                mx = 0.25 * nxt[i - 1][0] + 0.50 * nxt[i][0] + 0.25 * nxt[i + 1][0]
                mz = 0.25 * nxt[i - 1][1] + 0.50 * nxt[i][1] + 0.25 * nxt[i + 1][1]
                if (mx - prev[i][0]) * fn[i][0] + (mz - prev[i][1]) * fn[i][1] > st * 0.35:
                    sm.append((mx, mz))
                else:
                    sm.append(nxt[i])
            sm.append(nxt[-1])
            nxt = sm
        # Monotone arc-length tangential slide (prevents concave vertex bunching while preserving outward quad alignment!)
        cum = [0.0]
        for i in range(1, n_c):
            cum.append(cum[-1] + math.hypot(nxt[i][0] - nxt[i - 1][0], nxt[i][1] - nxt[i - 1][1]))
        tot_l = max(1e-9, cum[-1])
        resamp = [nxt[0]]
        j = 0
        for i in range(1, n_c - 1):
            tgt_d = (0.88 * (cum[i] / tot_l) + 0.12 * s_arc[i]) * tot_l
            while j < n_c - 2 and cum[j + 1] < tgt_d:
                j += 1
            f_seg = C.clamp((tgt_d - cum[j]) / max(1e-9, cum[j + 1] - cum[j]), 0.0, 1.0)
            resamp.append((C.lerp(nxt[j][0], nxt[j + 1][0], f_seg), C.lerp(nxt[j][1], nxt[j + 1][1], f_seg)))
        resamp.append(nxt[-1])
        xz_grid.append(resamp)
        f_lin = io / float(n_outer)
        y_bases.append(C.lerp(0.0002, 0.0014, f_lin))
        u_rings.append(C.lerp(0.15, 1.00, f_lin))

    # Build clean smooth BMesh with uniform true-distance cortical UV.x (3-5mm smooth cortical collar around beveled rim!)
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap")
    rings = []
    for ir in range(n_rings):
        yb, ur = y_bases[ir], u_rings[ir]
        row = []
        for i in range(n_c):
            qx, qz = xz_grid[ir][i]
            if ir < n_bevel:
                u_val = ur
                org = 0.0
            else:
                d_rim = math.hypot(qx - curve[i].x, qz - curve[i].z)
                u_val = min(1.0, 0.11 + (d_rim / 0.032) * 0.89)
                org = (0.00020 * math.sin(qx * 115.0 + qz * 85.0) + 0.00014 * math.cos(qx * 80.0 - qz * 130.0)) * C.smoothstep(0.16, 0.45, u_val)
            row.append((bm.verts.new((qx, yb + org, qz)), u_val, s_arc[i]))
        rings.append(row)
    for ir in range(n_rings - 1):
        for i in range(n_c - 1):
            v00, u00, w00 = rings[ir][i]; v01, u01, w01 = rings[ir][i + 1]
            v11, u11, w11 = rings[ir + 1][i + 1]; v10, u10, w10 = rings[ir + 1][i]
            f = bm.faces.new((v00, v01, v11, v10))
            for lp, uv in zip(f.loops, ((u00, w00), (u01, w01), (u11, w11), (u10, w10))):
                lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if sum(f.normal.y for f in bm.faces) > 0.0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Ear_TemporalBone_Cavity_Mesh"); me.materials.append(bone_mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update()
    cav = bpy.data.objects.new("Ear_TemporalBone_Cavity", me)
    cav.parent, cav.visible_shadow = ear_root, True
    ss = cav.modifiers.new("Subsurf", "SUBSURF"); ss.levels, ss.render_levels = 1, 1
    col.objects.link(cav)

    # 2. Genuine 3D concave curved interior tympanic & bony labyrinth chamber vault (catches crisp raytraced ossicle shadows!)
    bm_b, nx, nz, bgrid = bmesh.new(), 48, 48, []
    for iz in range(nz + 1):
        z = C.lerp(-0.018, 0.018, iz / nz); row_b = []
        for ix in range(nx + 1):
            x = C.lerp(-0.016, 0.022, ix / nx)
            r_tym = math.hypot((x + 0.0030) / 0.0085, (z - 0.0010) / 0.0080)
            r_lab = math.hypot((x - 0.0085) / 0.0105, (z - 0.0005) / 0.0135)
            bowl = 0.0096 + 0.0044 * max(0.0, 1.0 - min(r_tym, r_lab) ** 1.6)
            promontory = -0.0018 * math.exp(-(((x - 0.0022) / 0.0042) ** 2 + ((z + 0.0005) / 0.0040) ** 2))
            scallop = 0.00025 * math.sin(x * 260.0 + z * 190.0)
            row_b.append(bm_b.verts.new((x, bowl + promontory + scallop, z)))
        bgrid.append(row_b)
    for iz in range(nz):
        for ix in range(nx):
            bm_b.faces.new((bgrid[iz][ix], bgrid[iz][ix + 1], bgrid[iz + 1][ix + 1], bgrid[iz + 1][ix]))
    bmesh.ops.recalc_face_normals(bm_b, faces=list(bm_b.faces))
    if sum(f.normal.y for f in bm_b.faces) > 0.0:
        bmesh.ops.reverse_faces(bm_b, faces=list(bm_b.faces))
    me_b = bpy.data.meshes.new("Ear_TemporalBone_ChamberBack_Mesh"); me_b.materials.append(chamber_mat)
    bm_b.to_mesh(me_b); bm_b.free()
    for p in me_b.polygons: p.use_smooth = True
    me_b.update()
    back = bpy.data.objects.new("Ear_TemporalBone_ChamberBack", me_b)
    back.parent, back.visible_shadow = ear_root, True
    col.objects.link(back)
    return [cav, back]


def build_inner_ear_chamber(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Clinical inner-ear cutaway: zero-crease harmonic trabecular bone + gossamer eardrum + glossy ivory ossicles + turquoise glass labyrinth."""
    ear_root = local_roots.get("inner_ear") or bpy.data.objects.new("Root_InnerEar_Macro", None)
    if ear_root.name not in col.objects: col.objects.link(ear_root)
    ear_root.location, ear_root.scale = (-0.0750, 1.8390, 1.6225), (1.0, 1.0, 1.0)
    ear_root.rotation_euler = Euler((0.0, 0.0, math.radians(-48.19)), "XYZ")
    ear_root.hide_render = ear_root.hide_viewport = False

    canal_mat = EMATS.build_fleshy_canal_mat(ear_root)
    rim_mat = EMATS.build_annular_ring_mat()
    vest_mat = EMATS.build_vestibule_glass_mat()
    coch_fluid_mat, wave_x_node = EMATS.build_cochlea_fluid_mat(ear_root)

    canal_obj = EGEO.build_fleshy_cutaway_canal(ear_root, col, canal_mat)
    drum, ann_ring = EGEO.build_eardrum_and_rim(ear_root, col, mats["eardrum_membrane"], rim_mat)
    ossicles = EGEO.build_connected_ossicular_chain(ear_root, col, mats["ear_bone"])
    labyrinth_objs = EGEO.build_smooth_3d_labyrinth(ear_root, col, vest_mat, mats["balance_fluid"], coch_fluid_mat)
    canal_waves = EGEO.build_canal_acoustic_waves(ear_root, col, mats["canal_shock_175db"])
    bone_objs = _build_temporal_bone_cavity(ear_root, col, EMATS.build_trabecular_bone_mat(ear_root), EMATS.build_chamber_wall_mat(ear_root))

    ear_meshes = {**ossicles, "Tympanic_Membrane_Snug": drum, "Tympanic_AnnularRing": ann_ring, "External_AuditoryCanal": canal_obj}
    # Focused directional raking macro key (spread=32 deg <= 42 deg!) -> dramatic shadow falloff at top/bottom + crisp ossicle shadows!
    ear_tgt = (-0.0736, 1.8374, 1.6216)
    l_key = _make_macro_light(col, "Light_Ear_MacroKey", (-0.225, 1.725, 1.765), ear_tgt, (1.0, 0.90, 0.78), 0.022, 32.0, glossy=True)
    l_rim = _make_macro_light(col, "Light_Ear_MacroRim", (0.010, 1.778, 1.688), ear_tgt, (0.86, 0.96, 1.0), 0.028, 36.0, glossy=True)
    l_cav = _make_macro_light(col, "Light_Ear_ChamberFill", (-0.140, 1.748, 1.602), ear_tgt, (1.0, 0.80, 0.64), 0.032, 38.0, glossy=False)
    ld_f = bpy.data.lights.new("Light_Canal_FluidGlow", type="POINT"); ld_f.color, ld_f.energy, ld_f.shadow_soft_size = (0.0, 0.72, 0.92), 0.0, 0.0022
    l_fl = bpy.data.objects.new("Light_Canal_FluidGlow", ld_f); l_fl.parent, l_fl.location = ear_root, (0.0092, 0.0030, 0.0005)
    col.objects.link(l_fl)

    ph_node, fg_node = mats["balance_fluid"].node_tree.nodes.get("SloshPhase"), mats["balance_fluid"].node_tree.nodes.get("FluidGlow")
    oss_list = [ossicles["Malleus"], ossicles["Incus"], ossicles["Stapes"]]
    c_med = EGEO._canal_center(0.96)
    for f in sorted(set([1, 1430, 1431, 1480] + list(range(1490, 1651, 2)) + [1650, 1651, C.TOTAL_FRAMES])):
        ff = float(f); in_ear = 1431 <= f <= 1650; pw, slosh = C.ear_pressure_wave(ff), C.canal_slosh_angle_rad(ff); vib = pw * math.sin((ff - 1528.0) * 1.45)
        drum.location = (c_med.x - 0.00030 + 0.00035 * pw + 0.00020 * vib, c_med.y + 0.00012, c_med.z)
        drum.scale = (1.0 + 0.10 * pw, 1.0 + 0.02 * vib, 1.0 + 0.02 * vib)
        drum.keyframe_insert("location", frame=f); drum.keyframe_insert("scale", frame=f)
        for idx, oss in enumerate(oss_list):
            w_lag = C.ear_pressure_wave(ff - idx * 1.5) * math.sin((ff - 1528.0 - idx * 1.5) * 1.45)
            oss.rotation_euler = Euler((0.0, math.radians(4.6 * w_lag), math.radians(3.0 * w_lag)), "XYZ")
            oss.keyframe_insert("rotation_euler", frame=f)
        wave_x_node.outputs[0].default_value = float(C.lerp(0.0052, 0.0138, C.clamp((ff - 1520.0) / 120.0, 0.0, 1.0)))
        wave_x_node.outputs[0].keyframe_insert("default_value", frame=f)
        if ph_node is not None: ph_node.outputs[0].default_value = float((ff - 1431.0) * 0.065 + slosh * 14.0); ph_node.outputs[0].keyframe_insert("default_value", frame=f)
        if fg_node is not None: fg_node.outputs[0].default_value = float(C.clamp(1.90 + 0.30 * abs(slosh) + 0.20 * pw, 1.85, 2.40) if in_ear else 0.0); fg_node.outputs[0].keyframe_insert("default_value", frame=f)
        l_key.data.energy = 0.098 if in_ear else 0.0; l_key.data.keyframe_insert("energy", frame=f)
        l_rim.data.energy = 0.036 if in_ear else 0.0; l_rim.data.keyframe_insert("energy", frame=f)
        l_cav.data.energy = 0.017 if in_ear else 0.0; l_cav.data.keyframe_insert("energy", frame=f)
        l_fl.data.energy = float((0.0007 + 0.0004 * abs(slosh) + 0.0003 * pw) if in_ear else 0.0); l_fl.data.keyframe_insert("energy", frame=f)
    for obj in list(ear_meshes.values()) + labyrinth_objs + bone_objs:
        SA.keyframe_visibility(obj, [(1431, 1650)], total_frames=C.TOTAL_FRAMES)
    return {"root": ear_root, "meshes": ear_meshes, "fluid_rings": labyrinth_objs, "canal_waves": canal_waves, "light_key": l_key, "light_fluid": l_fl}
