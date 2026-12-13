"""hero_landmine_vfx.py — Primer/Detonator Micro-Sparks, Lift Jet/Smoke, Angular Clods & 3D Airburst (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_landmine_vfx_climax as VCLIM
import landmine_contract as C
import studio_animation as SA


def _set_smooth(obj: Any, smooth: bool = True) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [smooth] * len(obj.data.polygons))
        obj.data.update()


def _organic_puff(name: str, radius: float, subdiv: int, amp: float, seed: float, col: Any, mat: Any, loc: tuple[float, float, float] = (0, 0, 0), flatten_z: float = 1.0, smooth: bool = True, freq_mul: float = 1.0) -> Any:
    bm, fm = bmesh.new(), float(freq_mul); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in bm.verts:
        p = v.co.normalized()
        n1 = math.sin(p.x * 5.2 * fm + seed) * math.cos(p.y * 4.7 * fm - seed * 0.7) * math.sin(p.z * 5.8 * fm + seed * 1.3)
        n2 = math.sin(p.x * 11.4 * fm - seed * 1.1) * math.cos(p.z * 10.2 * fm + seed * 0.5)
        disp = 1.0 + amp * (0.70 * n1 + 0.30 * n2)
        v.co = Vector((v.co.x * disp, v.co.y * disp, v.co.z * disp * flatten_z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, False; col.objects.link(obj); _set_smooth(obj, smooth=smooth); return obj


def _open_shock_ring(name: str, r_in: float, r_out: float, h_mid: float, segs: int, col: Any, mat: Any, loc: tuple[float, float, float]) -> Any:
    bm, dr, hz = bmesh.new(), r_out - r_in, 0.5 * h_mid
    prof = [(r_in + dr * math.cos(math.radians(-90.0 + 22.5 * k)), hz * math.sin(math.radians(-90.0 + 22.5 * k))) for k in range(9)]
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for r, z in prof] for i in range(segs)]
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(len(prof) - 1): bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, False; col.objects.link(obj); _set_smooth(obj, True); return obj


def _point_flash(name: str, col: Any, loc: tuple[float, float, float], color: tuple[float, float, float], radius: float, keys: list[tuple[int, float]]) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.shadow_soft_size = color, radius
    lo = bpy.data.objects.new(name, ld); lo.location = loc; col.objects.link(lo)
    for fi, energy in keys: ld.energy = float(energy); ld.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld, interp="BEZIER", handle_type="AUTO_CLAMPED"); return lo


def _anim_pulse_obj(obj: Any, f0: int, f_peak: int, f1: int, s_min: float, s_peak: float, s_end: float, spin_z: float = 0.0, loc_fn: Any = None, scale_z_mul: float = 1.0) -> None:
    for fi in sorted(set([f0, (f0 + f_peak) // 2, f_peak, (f_peak + f1) // 2, f1])):
        u = C.smoothstep(float(f0), float(f_peak), float(fi)) if fi <= f_peak else C.smoothstep(float(f_peak), float(f1), float(fi))
        sc = C.lerp(s_min, s_peak, u) if fi <= f_peak else C.lerp(s_peak, s_end, u)
        obj.scale = Vector((sc, sc, sc * scale_z_mul)); obj.keyframe_insert("scale", frame=fi)
        if abs(spin_z) > 1e-4:
            obj.rotation_euler = Euler((0.0, 0.0, spin_z * ((fi - f0) / max(1.0, float(f1 - f0)))), "XYZ"); obj.keyframe_insert("rotation_euler", frame=fi)
        if loc_fn is not None: obj.location = Vector(loc_fn(float(fi))); obj.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)


def _hash01(seed: float) -> float: return math.sin(seed * 12.9898 + 78.233) * 43758.5453 % 1.0


def _build_asymmetric_ember_streaks(
    prefix: str, count: int, origin: tuple[float, float, float], f0: int, f_peak: int, f1: int,
    col: Any, mat: Any, travel_m: float = 0.036,
) -> list[Any]:
    """Asymmetric hairline micro-ember streaks bursting organically (ZERO symmetric stick asterisks)."""
    out, (ox, oy, oz) = [], origin
    for i in range(count):
        h1, h2, h3, h4 = _hash01(i * 1.7 + f0), _hash01(i * 3.1 + 9.2), _hash01(i * 5.3 + 2.4), _hash01(i * 7.9 + 4.1)
        cluster = -0.55 if (i % 5 == 0) else (0.72 if (i % 4 == 1) else 0.0)
        ang, elev = math.radians(-155.0 + 310.0 * h1) + cluster * 0.42, math.radians(-42.0 + 96.0 * h2)
        rad_r, streak_len = C.lerp(0.00028, 0.00050, h3), C.lerp(0.0018, 0.0055, h4)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad_r, radius2=rad_r * 0.22, depth=streak_len)
        me = bpy.data.meshes.new(f"{prefix}_{i:02d}"); me.materials.append(mat); bm.to_mesh(me); bm.free()
        sp = bpy.data.objects.new(f"{prefix}_{i:02d}", me); sp.visible_shadow = False; col.objects.link(sp)
        vdir = Vector((math.cos(ang) * math.cos(elev), -0.32 - 0.62 * abs(math.sin(ang * 0.8 + h1)), math.sin(elev))).normalized()
        sp.rotation_euler = vdir.to_track_quat("Z", "Y").to_euler("XYZ")
        speed, stagger = travel_m * C.lerp(0.38, 1.18, h3), int(round((h2 - 0.35) * 2.0))
        fa, fp, fb = max(1, f0 + stagger), max(f0 + 1, f_peak + stagger), f1
        for fi in sorted(set((fa, fp, fb))):
            u = C.clamp((fi - fa) / max(1.0, float(fb - fa)), 0.0, 1.0)
            dist = 0.007 + speed * (u ** 0.72)
            sp.location = Vector((ox + vdir.x * dist, oy + vdir.y * dist, oz + vdir.z * dist - 0.0045 * u * u))
            sp.scale = Vector((1.0, 1.0, max(0.15, 1.25 - 0.92 * u) if fi >= fp else 0.78))
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sp, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(sp, [(fa, fb)], total_frames=C.TOTAL_FRAMES)
        out.append(sp)
    return out


def _build_angular_soil_clods(col: Any, mats: dict[str, Any]) -> list[Any]:
    """64 varied angular matte-brown dirt clods clustered tight around launch plume (stencil-clear at f=651!)."""
    clods: list[Any] = []
    f0, f1 = C.EV["lifting_charge_fire"] + 22, C.EV["dirt_burst"] + 135
    kfs = list(range(f0, f1 + 1, 5))
    for i in range(64):
        is_fine = i >= 44
        h1, h2, h3 = _hash01(i * 2.3 + 11.0), _hash01(i * 4.7 + 3.1), _hash01(i * 7.1 + 9.4)
        ang = math.radians(-38.0 + 256.0 * h1)
        speed_r = (0.10 + 0.28 * h2) if not is_fine else (0.14 + 0.32 * h2)
        vz0 = (1.40 + 1.35 * h3) if not is_fine else (1.75 + 1.30 * h3)
        r_clod = C.lerp(0.0038, 0.0072, h1) if is_fine else C.lerp(0.0075, 0.0175, h2)
        sx, sy, sz = C.lerp(0.68, 1.38, h1), C.lerp(0.62, 1.30, h2), C.lerp(0.55, 1.18, h3)
        clod = _make_clod_obj(f"SoilChunk_{i:02d}", r_clod, 2, sx, sy, sz, i, mats["soil_clod_dark"] if (i % 4 != 0) else mats["soil_cut"], col, shadow=not is_fine, angular=True)
        for fi in kfs:
            t = max(0.0, (fi - f0) / float(C.FPS))
            r_xy = 0.046 + speed_r * t
            clod.location = Vector((r_xy * math.cos(ang), r_xy * math.sin(ang), max(r_clod * 0.5, 0.010 + vz0 * t - 4.90 * t * t)))
            clod.rotation_euler = Euler((t * (5.2 + i * 0.34), t * (4.1 + i * 0.27), ang), "XYZ")
            clod.keyframe_insert("location", frame=fi); clod.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(clod, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(clod, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        clods.append(clod)
    return clods


def _make_clod_obj(name: str, r: float, subdiv: int, sx: float, sy: float, sz: float, seed_i: int, mat: Any, col: Any, shadow: bool = True, angular: bool = False) -> Any:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    for v in bm.verts:
        p = v.co.normalized()
        n1 = math.sin(p.x * 4.4 + seed_i * 1.9) * math.cos(p.y * 4.1 - seed_i * 0.8) * math.sin(p.z * 4.8 + seed_i * 1.3)
        n2 = abs(math.sin(p.x * 8.6 - seed_i * 1.5)) * math.cos(p.z * 7.8 + seed_i * 0.7) if angular else math.sin(p.x * 9.2 - seed_i * 1.5) * math.cos(p.z * 8.8 + seed_i * 0.7)
        d = 1.0 + (0.34 if angular else 0.26) * n1 + (0.18 if angular else 0.11) * n2
        v.co = Vector((v.co.x * sx * d, v.co.y * sy * d, v.co.z * sz * d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mc = bpy.data.meshes.new(name); mc.materials.append(mat); bm.to_mesh(mc); bm.free()
    obj = bpy.data.objects.new(name, mc); _set_smooth(obj, not angular); obj.visible_shadow = shadow; col.objects.link(obj)
    return obj


def _build_tapered_flame_plume(name: str, height: float, r_max: float, seed: float, col: Any, mat: Any, loc: tuple[float, float, float]) -> Any:
    """Smooth rounded volumetric flame plume domain pinching softly at bottom & top (ZERO jagged spikes!)."""
    bm, n_z, n_seg, rings = bmesh.new(), 20, 28, []
    for iz in range(n_z + 1):
        u, z = iz / float(n_z), (iz / float(n_z)) * height
        r_base = max(0.004, r_max * (max(0.0, math.sin(math.pi * (u ** 0.82))) ** 0.78) * (1.0 - 0.14 * u))
        wx, wy = 0.008 * u * math.sin(u * 3.8 + seed), 0.006 * u * math.cos(u * 3.2 - seed)
        rings.append([bm.verts.new((max(0.003, r_base * (1.0 + 0.14 * math.sin(3.0 * (2.0 * math.pi * iseg / n_seg) + u * 4.2 + seed) * math.sin(math.pi * u))) * math.cos(2.0 * math.pi * iseg / n_seg) + wx,
                                    max(0.003, r_base * (1.0 + 0.14 * math.sin(3.0 * (2.0 * math.pi * iseg / n_seg) + u * 4.2 + seed) * math.sin(math.pi * u))) * math.sin(2.0 * math.pi * iseg / n_seg) + wy, z)) for iseg in range(n_seg)])
    for iz in range(n_z):
        r0, r1 = rings[iz], rings[iz + 1]
        for iseg in range(n_seg): bm.faces.new((r0[iseg], r0[(iseg + 1) % n_seg], r1[(iseg + 1) % n_seg], r1[iseg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); me.materials.append(mat); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = Vector(loc), False; col.objects.link(obj); _set_smooth(obj, True)
    return obj


def _build_lift_jet_and_smoke(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Bore-contained lift jet + 36 fine-gauge irregular molten embers (0.5-1.5mm) + soft dark-grey smoke."""
    out, f_fire = [], C.EV["lifting_charge_fire"]
    _anim_val(mats["lift_charge"], "Lift_Charge_Strength", [(f_fire - 1, 0.0), (f_fire + 8, 0.95), (651, 0.85), (676, 0.42), (695, 0.0)])
    _anim_val(mats["lift_smoke"], "Lift_Smoke_Strength", [(f_fire + 2, 0.0), (632, 0.88), (665, 0.78), (768, 0.0)])
    for nm, h_p, r_p, sd, p_loc, smul in (("VFX_LiftChargeJet", 0.36, 0.048, 1.4, (0.0, 0.004, C.LIFT_CHARGE_Z + 0.01), 1.00), ("VFX_LiftTongue_A", 0.30, 0.036, 4.9, (-0.015, 0.008, -0.02), 0.96), ("VFX_LiftTongue_B", 0.32, 0.036, 8.3, (0.015, 0.008, -0.02), 0.96)):
        jet = _build_tapered_flame_plume(nm, h_p, r_p, sd, col, mats["lift_charge"], p_loc)
        for fi, sx, sz in ((f_fire - 1, 0.24, 0.18), (f_fire + 12, 0.96, 0.96), (651, 0.98 * smul, 1.02 * smul), (675, 0.65, 0.78), (695, 0.14, 0.20)):
            jet.scale = Vector((sx, sx, sz)); jet.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(jet, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(jet, [(f_fire, 695)], total_frames=C.TOTAL_FRAMES); out.append(jet)
    for i in range(36):
        h1, h2, h3, h4, h5 = _hash01(i * 2.1 + 598.0), _hash01(i * 3.7 + 11.4), _hash01(i * 5.9 + 3.2), _hash01(i * 8.3 + 6.7), _hash01(i * 11.3 + 1.9)
        swirl = (0.38 if i % 3 == 0 else (-0.42 if i % 4 == 1 else 0.0))
        ang, elev = math.radians(-165.0 + 330.0 * h1) + swirl, math.radians(26.0 + 60.0 * h2)
        vdir = Vector((math.cos(ang) * math.cos(elev), math.sin(ang) * math.cos(elev), math.sin(elev))).normalized()
        rad1 = C.lerp(0.00026, 0.00072, h3)  # 0.52-1.44 mm fine-gauge metallic ember
        elen = C.lerp(0.0045, 0.0210, h4 * h4)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=rad1, radius2=rad1 * C.lerp(0.18, 0.55, h5), depth=elen)
        for v in bm.verts: v.co.x += rad1 * 0.45 * math.sin(v.co.z * 180.0 + i)
        me = bpy.data.meshes.new(f"VFX_LiftEmber_{i:02d}"); me.materials.append(mats["lift_ember"]); bm.to_mesh(me); bm.free()
        sp = bpy.data.objects.new(f"VFX_LiftEmber_{i:02d}", me); sp.visible_shadow = False; sp.rotation_euler = vdir.to_track_quat("Z", "Y").to_euler("XYZ"); col.objects.link(sp)
        fa, fb, spd = 602 + int(h5 * 40), 662 + int(h2 * 30), C.lerp(0.32, 0.96, h3)
        ox0, oy0 = 0.042 * (h1 - 0.5) * 1.4, 0.020 * (h2 - 0.35)
        for fi in sorted(set((fa, (fa + fb) // 2, 651, fb))):
            u = C.clamp((fi - fa) / max(1.0, float(fb - fa)), 0.0, 1.0)
            curl_x = 0.028 * math.sin(u * 5.2 + i * 1.7) * u
            sp.location = Vector((ox0 + vdir.x * spd * u + curl_x, oy0 + vdir.y * spd * u, -0.02 + vdir.z * spd * u - 0.14 * u * u))
            sp.scale = Vector((1.0, 1.0, max(0.28, 1.15 - 0.72 * u)))
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sp, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp, [(fa, fb)], total_frames=C.TOTAL_FRAMES)
    for idx, (ox, oy, z0, z1, r0, sd) in enumerate(((-0.12, 0.11, -0.02, 0.38, 0.12, 4.4), (0.12, 0.12, -0.01, 0.44, 0.13, 8.1), (0.00, 0.16, -0.04, 0.30, 0.12, 12.7), (-0.06, 0.13, 0.06, 0.42, 0.11, 16.3))):
        smk = _organic_puff(f"VFX_LiftSmoke_{idx}", r0, 3, 0.18, sd, col, mats["lift_smoke"], (ox, oy, z0), flatten_z=1.06, freq_mul=0.72)
        _anim_pulse_obj(smk, f_fire + 4, 653 + idx * 7, 768, 0.36, 1.48 + 0.16 * idx, 1.98, spin_z=0.9 * (1 if idx % 2 == 0 else -1), loc_fn=lambda ff, _ox=ox, _oy=oy, _z0=z0, _z1=z1: (_ox * (1.0 + 1.6 * C.smoothstep(600.0, 750.0, ff)), _oy, C.lerp(_z0, _z1, C.smoothstep(600.0, 750.0, ff))))
        out.append(smk)
    return out


def _make_jagged_shrapnel_mesh(name: str, length: float, width: float, idx: int, outer_mat: Any, rim_mat: Any) -> Any:
    """Sharp elongated steel fragmentation splinter aligned along +Z flight axis (dark charred body + molten sheared rim)."""
    bm, hl, hw, ht = bmesh.new(), 0.5 * length, 0.5 * width, 0.24 * width
    pts = [(0.0, hl), (hw * 0.72, hl * 0.35), (hw, -hl * 0.18), (hw * 0.55, -hl), (-hw * 0.45, -hl * 0.85), (-hw * 0.92, -hl * 0.10), (-hw * 0.62, hl * 0.48)]
    top_v = [bm.verts.new((x * (0.85 + 0.3 * _hash01(idx * 3.1 + k)), ht + 0.0007 * math.sin(k + idx), z)) for k, (x, z) in enumerate(pts)]
    bot_v = [bm.verts.new((x * 0.78, -ht, z * 0.94)) for k, (x, z) in enumerate(pts)]
    bm.faces.new(top_v).material_index = 0; bm.faces.new(list(reversed(bot_v))).material_index = 0
    for k in range(len(pts)):
        kn = (k + 1) % len(pts); bm.faces.new((bot_v[k], bot_v[kn], top_v[kn], top_v[k])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); me.materials.append(outer_mat); me.materials.append(rim_mat); bm.to_mesh(me); bm.free()
    return me


def _anim_val(mat: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes and mat.node_tree) else None
    if nd is None: return
    for fi, val in keys: nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=fi)
    SA.set_fcurve_interp(mat.node_tree, interp="BEZIER", handle_type="AUTO_CLAMPED")


def _build_airburst_climax(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Multi-shell AgX incandescent amber-orange core wrapped in billowing charcoal soot + grounded blast base & radial sparks."""
    f0, f_hit, f_end, f_smk, z_apex = C.EV["airburst_boom"], C.EV["blast_torso_hit"], 1365, 1425, C.CANISTER_APEX_Z
    air_root = local_roots.get("airburst") or bpy.data.objects.new("Airburst_Root", None)
    if air_root.name not in col.objects: col.objects.link(air_root)
    air_root.location = Vector((0.20, 0.0, z_apex))

    core_specs = ((0.06, -0.02, 0.02, 0.21, 0.96, 1.15, 2.7, (1.10, 0.94, 0.98)), (0.28, -0.01, 0.03, 0.19, 0.92, 1.22, 7.3, (1.16, 0.92, 0.92)))
    lobe_specs = (
        ( 0.02, -0.02,  0.00, 0.33, 0.96, 0.98,  4.1, (1.10, 0.98, 0.98)),
        ( 0.38,  0.00,  0.02, 0.30, 0.90, 1.08,  9.7, (1.20, 0.90, 0.92)),
        ( 0.54,  0.02, -0.02, 0.25, 0.88, 1.14, 33.4, (1.16, 0.86, 0.88)),
        (-0.26,  0.02,  0.04, 0.30, 0.94, 1.02, 14.3, (1.12, 0.96, 0.96)),
        ( 0.12,  0.04,  0.22, 0.27, 1.06, 1.10, 19.1, (0.98, 0.94, 1.10)),
        ( 0.18, -0.04, -0.18, 0.25, 0.90, 1.12, 23.5, (1.06, 0.92, 0.92)),
    )
    cores = [_organic_puff(f"Airburst_CoreLobe_{k}", r_l, 4, 0.24, sd, col, mats["airburst_core"], (dx, dy, z_apex + dz), flatten_z=fz, freq_mul=fm)
             for k, (dx, dy, dz, r_l, fz, fm, sd, _) in enumerate(core_specs)]
    lobes = [_organic_puff(f"Airburst_FireLobe_{k}", r_l, 4, 0.27, sd, col, mats["airburst_fire"], (dx, dy, z_apex + dz), flatten_z=fz, freq_mul=fm)
             for k, (dx, dy, dz, r_l, fz, fm, sd, _) in enumerate(lobe_specs)]
    smoke_specs = (
        (-0.34, -0.08,  0.24, 0.36, 0.94), ( 0.08, -0.06,  0.42, 0.40, 0.92), ( 0.44, -0.04,  0.26, 0.34, 0.94),
        (-0.18,  0.22,  0.48, 0.44, 0.96), ( 0.32,  0.26,  0.46, 0.42, 0.94),
        ( 0.02, -0.05, -0.58, 0.34, 0.62), (-0.22,  0.06, -0.54, 0.32, 0.66),  # Grounded dirt/soot blast base!
    )
    smokes = [_organic_puff(f"Airburst_VolcanicSmoke_{k}", r_s, 4, 0.25, 13.0 + k * 5.3, col, mats["airburst_smoke"], (dx, dy, z_apex + dz), flatten_z=fz, freq_mul=0.88)
              for k, (dx, dy, dz, r_s, fz) in enumerate(smoke_specs)]
    ring = _open_shock_ring("Airburst_ShockRing", 0.88, 1.00, 0.14, 64, col, mats["shock_ring"], (0.14, 0.0, z_apex))
    _anim_val(mats["airburst_core"], "Airburst_Core_Strength", [(f0 - 1, 0.0), (f0 + 4, 0.98), (f_hit + 18, 0.94), (1305, 0.34), (f_end, 0.0)])
    _anim_val(mats["airburst_fire"], "Airburst_Fire_Strength", [(f0 - 1, 0.0), (f0 + 4, 0.96), (f_hit + 18, 0.92), (1320, 0.40), (f_end, 0.0)])
    _anim_val(mats["airburst_smoke"], "Airburst_Smoke_Strength", [(f0 - 1, 0.0), (f0 + 6, 1.00), (1345, 0.86), (f_smk, 0.0)])
    _anim_val(mats["shock_ring"], "Shock_Ring_Strength", [(f0 - 1, 0.0), (f0 + 3, 1.15), (f_hit + 14, 1.02), (1285, 0.42), (f_end, 0.0)])

    kfs = list(range(f0, f_end + 1, 4)) + ([f_end] if (f_end - f0) % 4 != 0 else [])
    for fi in kfs:
        rad, u = C.airburst_radius_m(float(fi)), C.clamp((fi - f0) / float(max(1, f_end - f0)), 0.0, 1.0)
        sc_b = max(0.12, 0.36 + 1.68 * math.sin(min(1.0, u * 2.05) * math.pi * 0.5) * (1.0 - 0.34 * u))
        for k, (lb, (_, _, _, _, _, _, _, sm)) in enumerate(zip((*cores, *lobes), (*core_specs, *lobe_specs))):
            lb.scale = Vector((sc_b * sm[0], sc_b * sm[1], sc_b * sm[2]))
            lb.rotation_euler = Euler((0.14 * u * (1 if k % 2 == 0 else -1), 0.12 * u, (0.58 if k % 2 == 0 else -0.48) * u), "XYZ")
            lb.keyframe_insert("scale", frame=fi); lb.keyframe_insert("rotation_euler", frame=fi)
        r_shock = max(0.32, 0.44 + rad * 0.78)
        ring.scale = Vector((r_shock, r_shock, 0.85 + 0.30 * u)); ring.keyframe_insert("scale", frame=fi)
    for fi in list(range(f0, f_smk + 1, 8)) + [f_smk]:
        us = C.clamp((fi - f0) / float(max(1, f_smk - f0)), 0.0, 1.0)
        for k, smk in enumerate(smokes):
            sc_s = max(0.20, 0.52 + (1.88 + 0.14 * (k % 3)) * (us ** 0.46))
            smk.scale, smk.rotation_euler = Vector((sc_s * 1.08, sc_s, sc_s * 0.90)), Euler((0.14 * us, 0.0, (0.44 if k % 2 == 0 else -0.44) * us), "XYZ")
            smk.keyframe_insert("scale", frame=fi); smk.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp((*cores, *lobes, ring, *smokes), interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (*cores, *lobes, ring): SA.keyframe_visibility(obj, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)
    for smk in smokes: SA.keyframe_visibility(smk, [(f0, f_smk)], total_frames=C.TOTAL_FRAMES)

    frags: list[Any] = []
    for i in range(30):
        ang = 2.0 * math.pi * i / 30.0 + 0.14 * math.sin(i * 3.7)
        elev, spd_mul = math.radians(-18.0 + 36.0 * ((i * 5) % 9) / 8.0), C.lerp(0.62, 1.48, ((i * 3) % 7) / 6.0)
        vdir = Vector((math.cos(ang) * math.cos(elev), math.sin(ang) * math.cos(elev), math.sin(elev))).normalized()
        me = _make_jagged_shrapnel_mesh(f"Airburst_Frag_{i:02d}", C.lerp(0.020, 0.036, ((i * 5) % 7) / 6.0), C.lerp(0.0042, 0.0080, ((i * 3) % 5) / 4.0), i, mats["shrapnel_char"], mats["shrapnel_rim"])
        sh = bpy.data.objects.new(f"Airburst_Frag_{i:02d}", me); _set_smooth(sh, False); col.objects.link(sh)
        base_q = vdir.to_track_quat("Z", "Y")
        for fi in kfs:
            r_cur = 0.12 + C.airburst_radius_m(float(fi)) * spd_mul
            sh.location = Vector((0.14 + vdir.x * r_cur, vdir.y * r_cur, max(0.03, z_apex + vdir.z * r_cur)))
            sh.rotation_euler = (base_q @ Euler((0.0, 0.0, 0.42 * (fi - f0)), "XYZ").to_quaternion()).to_euler("XYZ")
            sh.keyframe_insert("location", frame=fi); sh.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sh, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(sh, [(f0, f_end)], total_frames=C.TOTAL_FRAMES); frags.append(sh)

    for i in range(44):
        h1, h2, h3 = _hash01(i * 2.9 + 17.0), _hash01(i * 5.1 + 4.3), _hash01(i * 7.7 + 1.9)
        ang, elev = 2.0 * math.pi * (i + 0.35 * h1) / 44.0, math.radians(-22.0 + 44.0 * h2)
        vdir = Vector((math.cos(ang) * math.cos(elev), math.sin(ang) * math.cos(elev), math.sin(elev))).normalized()
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=C.lerp(0.0005, 0.0010, h3), radius2=0.00015, depth=C.lerp(0.042, 0.098, h1))
        me_st = bpy.data.meshes.new(f"Airburst_Needle_{i:02d}"); me_st.materials.append(mats["airburst_spark"]); bm.to_mesh(me_st); bm.free()
        st = bpy.data.objects.new(f"Airburst_Needle_{i:02d}", me_st); st.visible_shadow = False; st.rotation_euler = vdir.to_track_quat("Z", "Y").to_euler("XYZ"); col.objects.link(st)
        spd_n = C.lerp(0.46, 1.02, h2)
        for fi in kfs:
            r_cur, u = 0.24 + C.airburst_radius_m(float(fi)) * spd_n, C.clamp((fi - f0) / float(max(1, f_end - f0)), 0.0, 1.0)
            st.location, st.scale = Vector((0.14 + vdir.x * r_cur, vdir.y * r_cur, max(0.04, z_apex + vdir.z * r_cur - 0.16 * u * u))), Vector((1.0, 1.0, max(0.20, 1.15 - 0.72 * u)))
            st.keyframe_insert("location", frame=fi); st.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(st, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(st, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)

    tdust = _organic_puff("VFX_TorsoBlastDust", 0.14, 3, 0.28, 17.3, col, mats["dirt_dust"], (0.86, 0.24, 0.98), flatten_z=0.78, freq_mul=0.68)
    _anim_pulse_obj(tdust, f_hit - 2, f_hit + 18, f_hit + 108, 0.22, 1.35, 1.85, spin_z=0.8, loc_fn=lambda ff: (C.lerp(0.86, 1.68, C.smoothstep(float(f_hit - 2), float(f_hit + 108), ff)), 0.24, C.lerp(0.96, 1.15, C.smoothstep(float(f_hit - 2), float(f_hit + 108), ff))))
    _build_asymmetric_ember_streaks("VFX_TorsoHitEmber", 18, (0.88, 0.04, 1.02), f_hit - 1, f_hit + 6, f_hit + 28, col, mats["spark_amber"], 0.42)
    bridge = VCLIM.build_crater_to_airburst_bridge(col, mats, _organic_puff, _make_clod_obj)
    blast_light = _point_flash("Light_AirburstFlash", col, (0.30, -0.22, z_apex), (1.0, 0.40, 0.04), 0.42, [(f0 - 1, 0.0), (f0, 760.0), (f_hit + 12, 500.0), (f0 + 82, 160.0), (f_end, 0.0)])
    return {"core": cores[0], "lobes": lobes, "smokes": smokes, "bridge": bridge, "shock_ring": ring, "frags": frags, "light": blast_light}


def build_landmine_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble ignition cores, bore-contained lift jet + fine embers, feathered fireball/soot, bridge & aftermath."""
    p_spark = _organic_puff("VFX_PrimerSpark", 0.0050, 3, 0.24, 1.2, col, mats["primer_spark"], (0.0, -0.008, -0.102))
    _anim_pulse_obj(p_spark, 360, 363, 382, 0.18, 1.05, 0.08, spin_z=1.4)
    _build_asymmetric_ember_streaks("VFX_PrimerEmber", 20, (0.0, -0.008, -0.102), 361, 364, 378, col, mats["spark_amber"], 0.036)
    _point_flash("Light_PrimerSpark", col, (0.0, -0.025, -0.102), (1.0, 0.68, 0.12), 0.020, [(360, 0.0), (363, 2.8), (374, 0.8), (386, 0.0)])
    lift_objs = _build_lift_jet_and_smoke(col, mats)
    _point_flash("Light_LiftFlash", col, (0.0, -0.010, 0.12), (1.0, 0.48, 0.08), 0.030, [(592, 0.0), (602, 34.0), (651, 16.0), (695, 0.0)])
    soil_ring = _open_shock_ring("VFX_SoilBurstDust", 0.06, 0.22, 0.12, 36, col, mats["dirt_dust"], (0.0, 0.0, 0.04))
    _anim_pulse_obj(soil_ring, C.EV["dirt_burst"] - 6, C.EV["dirt_burst"] + 28, C.EV["dirt_burst"] + 115, 0.25, 2.45, 3.20)
    clods = _build_angular_soil_clods(col, mats)
    t_spark = _organic_puff("VFX_TetherSpark", 0.008, 3, 0.30, 6.2, col, mats["spark_amber"], (0.0, -0.010, C.CANISTER_APEX_Z - 0.072))
    _anim_pulse_obj(t_spark, C.EV["tether_yank"] - 1, C.EV["tether_yank"] + 5, C.EV["tether_yank"] + 20, 0.15, 1.15, 0.06, spin_z=2.0)
    d_pos = (0.0, -0.008, C.CANISTER_APEX_Z - 0.064)
    d_spark = _organic_puff("VFX_DetonatorClick", 0.0046, 3, 0.24, 7.8, col, mats["primer_spark"], d_pos)
    _anim_pulse_obj(d_spark, 1112, 1115, 1130, 0.18, 1.00, 0.08, spin_z=1.5)
    _build_asymmetric_ember_streaks("VFX_DetEmber", 20, d_pos, 1113, 1116, 1128, col, mats["spark_amber"], 0.038)
    _point_flash("Light_DetonatorSpark", col, (0.0, -0.025, C.CANISTER_APEX_Z - 0.064), (1.0, 0.68, 0.12), 0.020, [(1111, 0.0), (1115, 2.4), (1126, 0.6), (1134, 0.0)])
    airburst = _build_airburst_climax(col, mats, local_roots)
    VCLIM.build_impact_aftermath_fx(col, mats, _organic_puff, _make_clod_obj, _anim_pulse_obj)
    return {"primer_spark": p_spark, "lift_plume": lift_objs[0], "soil_clods": clods, "airburst": airburst, "dummy_dust": ()}
