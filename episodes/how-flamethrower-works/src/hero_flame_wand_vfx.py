"""hero_flame_wand_vfx.py — Valve Diegetic Glow & Chamber Gel, Barrel Amber Gel Slug + Chevrons, Pilot Torch & Ignition Bloom (<= 255 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import flamethrower_contract as C
import studio_animation as SA


def _smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_torus_halo(name: str, r_maj: float, r_min: float, mat: Any, col: Any, parent: Any, axis: str = "X") -> Any:
    bm, su, sv = bmesh.new(), 36, 12
    grid = []
    for iu in range(su):
        au = math.tau * iu / float(su)
        row = []
        for iv in range(sv):
            av = math.tau * iv / float(sv)
            rr = r_maj + r_min * math.cos(av)
            x, y, z = (r_min * math.sin(av), rr * math.cos(au), rr * math.sin(au)) if axis == "X" else (rr * math.cos(au), r_min * math.sin(av), rr * math.sin(au))
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iu in range(su):
        inext = (iu + 1) % su
        for iv in range(sv):
            ivn = (iv + 1) % sv
            bm.faces.new((grid[iu][iv], grid[inext][iv], grid[inext][ivn], grid[iu][ivn]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name); me.materials.append(mat)
    bm.to_mesh(me); bm.free(); _smooth(me)
    obj = _link(col, bpy.data.objects.new(name, me), parent)
    obj.visible_shadow = False
    return obj


def _make_chevron_x(name: str, length: float, half_h: float, thick: float, mat: Any, col: Any, parent: Any) -> Any:
    """Right-pointing (+X) 3D glowing velocity chevron facing -Y camera along the cutaway wand barrel."""
    bm = bmesh.new()
    tw = 0.34 * length
    pts = [(-0.5 * length, -half_h), (0.5 * length, 0.0), (-0.5 * length, half_h),
           (-0.5 * length - tw * 0.55, half_h - tw * 0.55), (0.5 * length - tw, 0.0), (-0.5 * length - tw * 0.55, -half_h + tw * 0.55)]
    vf = [bm.verts.new((x, -0.5 * thick, z)) for x, z in pts]
    vb = [bm.verts.new((x, +0.5 * thick, z)) for x, z in pts]
    for a, b, c, d in ((0, 1, 4, 5), (1, 2, 3, 4)):
        bm.faces.new((vf[a], vf[b], vf[c], vf[d])); bm.faces.new((vb[d], vb[c], vb[b], vb[a]))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name); me.materials.append(mat)
    bm.to_mesh(me); bm.free(); _smooth(me)
    obj = _link(col, bpy.data.objects.new(name, me), parent)
    obj.visible_shadow = False
    return obj


def build_valve_diegetic_highlights(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Sequential glowing amber-gold diegetic trace (trigger -> rocker -> retracting poppet) + chamber honey-amber gel."""
    items: list[Any] = []
    # Pressurized translucent honey-amber napalm waiting inside rear valve chamber behind the poppet valve (visible at f=72!)
    bm_g = bmesh.new()
    bmesh.ops.create_cone(bm_g, cap_ends=True, segments=48, radius1=0.0138, radius2=0.0138, depth=0.104,
                          matrix=Matrix.Translation((0.100, 0.0, C.WAND_Z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    mg = bpy.data.meshes.new("Wand_ValveChamberGel"); mg.materials.append(mats["gel_fuel"])
    bm_g.to_mesh(mg); bm_g.free(); _smooth(mg)
    c_gel = _link(col, bpy.data.objects.new("Wand_ValveChamberGel", mg), parent)
    c_gel.visible_shadow = False
    items.append(c_gel)

    # 3 sequential glowing amber-gold diegetic trace rings: (0) trigger pivot, (1) brass rocker linkage, (2) poppet valve seat
    specs = (
        ("Wand_Diegetic_Trigger", (0.128, -0.008, C.WAND_Z - 0.056), 0.0115, 0.0014, "Y", 22, 138),
        ("Wand_Diegetic_Rocker",  (0.126, -0.009, C.WAND_Z - 0.015), 0.0155, 0.0014, "Y", 36, 144),
        ("Wand_Diegetic_Poppet",  (0.168,  0.000, C.WAND_Z),         0.0158, 0.0015, "X", 48, 150),
    )
    for nm, loc, rmaj, rmin, ax, f0, f1 in specs:
        h = _make_torus_halo(nm, rmaj, rmin, mats["diegetic_amber"], col, parent, axis=ax)
        h.location = loc
        SA.keyframe_visibility(h, [(f0, f1), (955, 1005)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(f0, f1 + 1, 6)) | {f0, 72, f1, 955, 975, 1005}):
            tp = C.trigger_pull_ratio(float(fi))
            vo = C.valve_open_ratio(float(fi))
            pulse = 0.88 + 0.18 * math.sin(fi * 0.25)
            sc = max(0.25, (0.65 + 0.45 * max(tp, vo)) * pulse)
            dx = (-0.036 * vo) if ax == "X" else (-0.014 * max(vo, 0.35 * tp) if "Rocker" in nm else 0.0)
            h.location = (loc[0] + dx, loc[1], loc[2]); h.scale = (sc, sc, sc)
            h.keyframe_insert("location", frame=fi); h.keyframe_insert("scale", frame=fi)
        items.append(h)

    # Subtle glowing flow arrow tracing trigger -> rocker -> poppet inside the macro valve cutaway (f=32..145)
    for ci, (cx, cz, rot_y) in enumerate(((0.128, C.WAND_Z - 0.036, -90.0), (0.145, C.WAND_Z - 0.012, -25.0))):
        ar = _make_chevron_x(f"Wand_ValveArrow_{ci}", 0.012, 0.0055, 0.0016, mats["diegetic_amber"], col, parent)
        ar.location, ar.rotation_euler = (cx, -0.014, cz), (0.0, math.radians(rot_y), 0.0)
        SA.keyframe_visibility(ar, [(34, 145), (955, 1005)], total_frames=C.TOTAL_FRAMES)
        items.append(ar)

    # Warm internal valve-chamber amber fill so translucent chamber gel & brass rocker gleam at f=72
    ld = bpy.data.lights.new("Light_Valve_GelFill", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.56, 0.08), 0.035, 3.2
    vl = _link(col, bpy.data.objects.new("Light_Valve_GelFill", ld), None)
    vl.location = (0.115, -0.075, C.WAND_Z + 0.030)
    for fi, en in ((1, 3.2), (72, 3.8), (150, 1.4), (210, 0.0), (950, 0.0), (975, 2.8), (1040, 0.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fi)
    items.append(vl)
    return items


def build_barrel_gel_stream(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Deep translucent amber-honey undulating viscous gel rope + stretched ligaments + irregular glossy droplets + chevrons."""
    gel_m = mats.get("wand_barrel_gel", mats.get("barrel_gel_fuel", mats["gel_fuel"]))
    mesh = bpy.data.meshes.new("Wand_BarrelGelRope"); mesh.materials.append(gel_m)
    bm = bmesh.new(); rings, segs, r_base, grid = 88, 48, 0.5 * C.BARREL_ID_M - 0.0005, []
    for ri in range(rings + 1):
        u = ri / float(rings); row = []
        # Undulating centerline & viscous hydraulic pulses (kills rigid wooden pencil!)
        cy_u = 0.0014 * math.sin(u * 22.0 + 0.4) * (0.35 + 0.65 * u)
        cz_u = 0.0012 * math.cos(u * 18.0 - 0.7) * (0.35 + 0.65 * u)
        for s in range(segs):
            ang = math.tau * s / float(segs)
            if u < 0.84:
                pulse = 0.88 + 0.14 * math.sin(u * 26.0) + 0.06 * math.cos(u * 48.0 + ang * 2.0)
                x_v = u
            else:
                t = (u - 0.84) / 0.16
                # Bulbous torn viscous liquid nose with asymmetric stretched lobes (ZERO rigid pencil cone!)
                lobe = 1.0 + 0.28 * math.sin(ang * 2.0 + 0.6) * t + 0.18 * math.cos(ang * 3.0 - 0.9) * t
                bulb = max(0.0, 1.0 - (t ** 2.4)) ** 0.45
                pulse = max(0.02, bulb * lobe * (1.02 + 0.14 * math.sin(math.pi * t)))
                x_v = 0.84 + 0.16 * t + 0.022 * math.sin(ang * 2.0 + 0.5) * (t ** 1.4) * (1.0 - 0.35 * t)
            rip = 1.0 + 0.11 * math.sin(u * 38.0 + ang * 2.0) * math.cos(u * 19.0 - ang * 3.0)
            rr = r_base * pulse * rip
            row.append(bm.verts.new((x_v, cy_u + rr * math.cos(ang), cz_u + rr * math.sin(ang))))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs; bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    obj = _link(col, bpy.data.objects.new("Wand_BarrelGelRope", mesh), parent)
    obj.location, obj.visible_shadow = (C.VALVE_X, 0.0, C.WAND_Z), False
    SA.keyframe_visibility(obj, [(C.EV["gel_surge_start"], 1645)], total_frames=C.TOTAL_FRAMES)

    # Organic stretched translucent amber ligaments + 5 discrete glossy amber droplets shearing forward ahead of rushing nose
    dm = bpy.data.meshes.new("Wand_BarrelGelDrops"); dm.materials.append(gel_m)
    bm_d = bmesh.new()
    for li, (y0, z0, dy, dz, length, r0) in enumerate((
        (-0.0025,  0.0032, -0.0022,  0.0018, 0.052, 0.0034),
        ( 0.0028, -0.0024,  0.0018, -0.0026, 0.062, 0.0029),
        (-0.0008, -0.0040,  0.0026,  0.0016, 0.042, 0.0024),
    )):
        l_rings, l_segs, l_grid = 14, 16, []
        for ri in range(l_rings + 1):
            u = ri / float(l_rings)
            cx_l, cy_l, cz_l = -0.008 + u * length, y0 + dy * (u ** 1.25) + 0.0010 * math.sin(u * 8.5 + li), z0 + dz * (u ** 1.25) + 0.0010 * math.cos(u * 7.5 - li)
            rad = r0 * max(0.16, (1.0 - 0.68 * math.sin(math.pi * u)) * (1.0 - 0.30 * u) + 0.46 * (u ** 2.8) * (1.0 - u) * 3.0)
            l_grid.append([bm_d.verts.new((cx_l, cy_l + rad * math.cos(math.tau * s / l_segs), cz_l + rad * math.sin(math.tau * s / l_segs))) for s in range(l_segs)])
        for ri in range(l_rings):
            for si in range(l_segs):
                sn = (si + 1) % l_segs; bm_d.faces.new((l_grid[ri][si], l_grid[ri + 1][si], l_grid[ri + 1][sn], l_grid[ri][sn]))
        bm_d.faces.new(l_grid[0][::-1]); bm_d.faces.new(l_grid[-1])
    for idx, (dx, dy, dz, dr, sx, sy, sz) in enumerate((
        (0.056, -0.0038,  0.0036, 0.0028, 1.65, 0.86, 1.02), (0.074,  0.0036, -0.0035, 0.0024, 1.85, 0.78, 0.90),
        (0.044,  0.0022,  0.0046, 0.0021, 1.32, 1.06, 0.86), (0.092, -0.0026, -0.0018, 0.0018, 1.50, 0.88, 0.84),
        (0.066, -0.0012, -0.0044, 0.0020, 1.90, 0.76, 0.84),
    )):
        res = bmesh.ops.create_icosphere(bm_d, subdivisions=3, radius=dr)
        for v in res["verts"]:
            p = v.co
            w = 1.0 + 0.22 * math.sin(p.x * 720.0 + idx * 2.1) * math.cos(p.y * 660.0 - idx) + 0.14 * math.sin(p.z * 880.0 + idx)
            v.co = Vector((dx + p.x * sx * w, dy + p.y * sy * w, dz + p.z * sz * w))
    bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.to_mesh(dm); bm_d.free(); _smooth(dm)
    drops = _link(col, bpy.data.objects.new("Wand_BarrelGelDrops", dm), parent); drops.visible_shadow = False
    SA.keyframe_visibility(drops, [(C.EV["gel_surge_start"] + 4, 1112)], total_frames=C.TOTAL_FRAMES)

    # 4 crisp glowing amber velocity chevrons gliding forward along cutaway barrel (no glossy/transmission glare on gel!)
    chevs = []
    for ci in range(4):
        ch = _make_chevron_x(f"Wand_BarrelChevron_{ci:02d}", 0.022, 0.0085, 0.0018, mats["diegetic_amber"], col, parent)
        for _vis in ("visible_diffuse", "visible_glossy", "visible_transmission"):
            if hasattr(ch, _vis): setattr(ch, _vis, False)
        SA.keyframe_visibility(ch, [(975, 1112)], total_frames=C.TOTAL_FRAMES)
        chevs.append(ch)

    for fi in sorted(set(range(972, 1125, 3)) | set(range(1125, 1650, 25)) | {1, 975, 1040, 1110, 1170, 1645, C.TOTAL_FRAMES}):
        gx = C.barrel_gel_front_x(float(fi))
        obj.scale = (max(0.015, gx - C.VALVE_X), 1.0, 1.0); obj.keyframe_insert("scale", frame=fi)
        obj.rotation_euler = (0.05 * max(0.0, fi - 975.0), 0.0, 0.0); obj.keyframe_insert("rotation_euler", frame=fi)
        drops.location = (min(C.MUZZLE_X - 0.095, gx), 0.0, C.WAND_Z); drops.keyframe_insert("location", frame=fi)
        if 975 <= fi <= 1112:
            for ci, ch in enumerate(chevs):
                cyc = ((fi - 975 + ci * 12) % 48) / 48.0
                ch.location = (C.lerp(C.BARREL_X0 + 0.04, min(C.MUZZLE_X - 0.08, gx + 0.025), cyc), -0.016, C.WAND_Z + 0.002)
                sc = 0.72 + 0.34 * math.sin(math.pi * cyc)
                ch.scale = (sc, 1.0, sc); ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)
    return obj


def _make_pilot_cone(name: str, length_c: float, r_max: float, dz_end: float, mat: Any, col: Any, parent: Any) -> Any:
    """Slender tapered Bunsen/acetylene pilot flame cone with UV.y=0..1 for feathered Fresnel + tip fade."""
    fm = bpy.data.meshes.new(name); fm.materials.append(mat)
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap"); rings, segs, grid = 22, 28, []
    for ri in range(rings + 1):
        u = ri / float(rings)
        r_p = max(0.0004, r_max * (max(0.0, math.sin(math.pi * (u ** 0.56))) ** 0.68) * (1.0 - 0.55 * u))
        grid.append([bm.verts.new((u * length_c, r_p * math.cos(math.tau * s / segs), dz_end * u + r_p * math.sin(math.tau * s / segs))) for s in range(segs)])
    for ri in range(rings):
        u0, u1 = ri / float(rings), (ri + 1) / float(rings)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
            for lp, uv in zip(f.loops, ((si / segs, u0), (si / segs, u1), (sn / segs, u1), (sn / segs, u0))): lp[uv_layer].uv = uv
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(fm); bm.free(); _smooth(fm)
    obj = _link(col, bpy.data.objects.new(name, fm), parent); obj.visible_shadow = False
    return obj


def build_muzzle_flare_collar(col: Any, mats: dict[str, Any], parent: Any, shroud: Any) -> dict[str, Any]:
    """Metallic spark shroud, dual-layer electric blue-cyan Bunsen pilot torch + translucent halo, tight amber ignition flash & nozzle firelight."""
    fx, fy, fz, xf_x = C.FLARE_IGNITER_POS[0], C.FLARE_IGNITER_POS[1], C.FLARE_IGNITER_POS[2], Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bm_i, mi = bmesh.new(), bpy.data.meshes.new("Wand_SparkIgniterShroud")
    mi.materials.append(mats["wand_gunmetal"]); mi.materials.append(mats["brass_valve"]); mi.materials.append(mats["tank_cut"])
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=28, radius1=0.0125, radius2=0.0095, depth=0.018, matrix=Matrix.Translation((C.MUZZLE_X + 0.014, 0.0, C.WAND_Z)) @ xf_x)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=24, radius1=0.0082, radius2=0.0074, depth=0.056,
                          matrix=Matrix.Translation((C.MUZZLE_X - 0.008, -0.002, C.WAND_Z + 0.025)) @ Matrix.Rotation(math.radians(10.0), 4, "Y") @ xf_x)
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((C.MUZZLE_X - 0.016, -0.002, C.WAND_Z + 0.018)) @ Matrix.Diagonal((0.026, 0.012, 0.016, 1.0)))
    old_f = set(bm_i.faces)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=6, radius1=0.0105, radius2=0.0105, depth=0.012, matrix=Matrix.Translation((C.MUZZLE_X - 0.032, -0.002, C.WAND_Z + 0.028)) @ xf_x)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=24, radius1=0.0068, radius2=0.0056, depth=0.014, matrix=Matrix.Translation((C.MUZZLE_X + 0.018, -0.002, C.WAND_Z + 0.020)) @ Matrix.Rotation(math.radians(16.0), 4, "Y") @ xf_x)
    for f in bm_i.faces:
        if f not in old_f: f.material_index = 1
    old_f = set(bm_i.faces)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=16, radius1=0.0020, radius2=0.0014, depth=0.016, matrix=Matrix.Translation((C.MUZZLE_X + 0.026, -0.002, C.WAND_Z + 0.016)) @ Matrix.Rotation(math.radians(24.0), 4, "Y") @ xf_x)
    for f in bm_i.faces:
        if f not in old_f: f.material_index = 2
    bmesh.ops.recalc_face_normals(bm_i, faces=list(bm_i.faces)); bm_i.to_mesh(mi); bm_i.free(); _smooth(mi)
    _link(col, bpy.data.objects.new("Wand_SparkIgniterShroud", mi), parent)

    # Dual-layer Bunsen pilot flame cleanly seated at electrode port: razor-sharp electric cyan-blue core + cobalt outer cone
    pilot_loc = (C.MUZZLE_X + 0.025, -0.002, C.WAND_Z + 0.015)
    flare_obj = _make_pilot_cone("Wand_MuzzleFlareCore", 0.095, 0.0095, -0.017, mats["flare_ring"], col, parent)
    pilot_halo = _make_pilot_cone("Wand_PilotHalo", 0.126, 0.0185, -0.021, mats.get("pilot_halo", mats["flare_ring"]), col, parent)
    for po in (flare_obj, pilot_halo):
        po.location = pilot_loc
        SA.keyframe_visibility(po, [(1106, 1655)], total_frames=C.TOTAL_FRAMES)

    # Rich warm molten orange firelight illuminating machined nozzle & front heatshield at f=1170
    ld = bpy.data.lights.new("Wand_FlareLight", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.34, 0.015), 0.11
    flare_light = _link(col, bpy.data.objects.new("Wand_FlareLight", ld), None); flare_light.location = (fx + 0.18, fy - 0.22, fz + 0.04)
    for fi in sorted(set(range(1104, 1280, 2)) | set(range(1280, 1660, 12)) | {1, 1110, 1127, 1170, 1655, C.TOTAL_FRAMES}):
        inten = C.flare_ignition_intensity(float(fi)); s = max(0.05, 0.92 + 0.18 * inten)
        jet_on = C.smoothstep(1124.0, 1136.0, float(fi)) * (1.0 - C.smoothstep(1605.0, 1648.0, float(fi)))
        flare_obj.scale = (s * 1.08, s, s); flare_obj.keyframe_insert("scale", frame=fi)
        pilot_halo.scale = (s * 1.10, s, s); pilot_halo.keyframe_insert("scale", frame=fi)
        ld.energy = 26.0 * inten + 78.0 * jet_on; ld.keyframe_insert("energy", frame=fi)
    return {"shroud": shroud, "flare_core": flare_obj, "pilot_halo": pilot_halo, "ignition_bloom": None, "flare_light": flare_light}
