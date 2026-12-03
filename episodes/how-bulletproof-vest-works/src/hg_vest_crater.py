"""
hg_vest_crater.py — V7.2 High-Detail 3D Ballistic Vest Impact Crater flush on Officer's POLICE Chest
(`how-bulletproof-vest-works`): feathered matte scorch ring (r=0.044m), 10 outward-curling torn
Cordura petals around a 2.0 cm rip hole, bright exposed golden woven Kevlar core & frayed tufts.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

import vest_contract as C
from hg_utils import _iter_action_fcurves, _set_fcurve_interpolation, _set_vis_constant
from mat_helpers import _mix_rgba, _new_mat, _set_bsdf, _wrap_shadow_bypass

# Flush placement offset on outer POLICE vest: +0.022m along TARGET_FWD_XY & +0.018m vertical lift
CRATER_FWD_OFFSET_M: float = 0.022
CRATER_Z_LIFT_M: float = 0.018
CRATER_SCORCH_RADIUS_M: float = 0.044


def _build_scorch_material(name: str = "Mat_Vest_Crater_Scorch") -> bpy.types.Material:
    """Dark matte carbonized ballistic scorch ring (r=0.044m) with organic local-space radial feather."""
    mat, nt, bsdf, out = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 82.0, 7.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = _mix_rgba(nt, noise.outputs["Fac"], (0.004, 0.004, 0.005, 1.0), (0.020, 0.019, 0.022, 1.0))
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.90)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.06)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.14)

    # Organic noise-perturbed radial feather fading smoothly to 0.0 by r=0.044m
    n_jit = nt.nodes.new("ShaderNodeMapRange")
    n_jit.clamp = True
    n_jit.inputs["From Min"].default_value, n_jit.inputs["From Max"].default_value = 0.0, 1.0
    n_jit.inputs["To Min"].default_value, n_jit.inputs["To Max"].default_value = -0.0045, 0.0045
    nt.links.new(noise.outputs["Fac"], n_jit.inputs["Value"])

    r_eff = nt.nodes.new("ShaderNodeMath")
    r_eff.operation = "ADD"
    nt.links.new(vlen.outputs["Value"], r_eff.inputs[0])
    nt.links.new(n_jit.outputs["Result"], r_eff.inputs[1])

    mr_rad = nt.nodes.new("ShaderNodeMapRange")
    mr_rad.interpolation_type, mr_rad.clamp = "SMOOTHSTEP", True
    mr_rad.inputs["From Min"].default_value = 0.024
    mr_rad.inputs["From Max"].default_value = CRATER_SCORCH_RADIUS_M
    mr_rad.inputs["To Min"].default_value, mr_rad.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(r_eff.outputs["Value"], mr_rad.inputs["Value"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr_rad.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    _wrap_shadow_bypass(nt, mix_sh.outputs["Shader"], out, loc=(640, 60))
    return mat


def _fallback_fabric_mat(name: str, rgba: tuple[float, float, float, float], rough: float, sheen: float) -> bpy.types.Material:
    mat, _nt, bsdf, _out = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", rgba)
    _set_bsdf(bsdf, "Roughness", rough)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), sheen)
    return mat


def _finish_mesh(bm: bmesh.types.BMesh, name: str, mat: bpy.types.Material, smooth: bool = True) -> bpy.types.Mesh:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return mesh


def _create_scorch_ring_mesh(mat: bpy.types.Material) -> bpy.types.Mesh:
    """Feathered matte blackened ballistic scorch ring (r=0.044m) flush on outer POLICE vest (+Z outward)."""
    bm, n_seg = bmesh.new(), 36
    v_ctr = bm.verts.new((0.0, 0.0, -0.0036))
    ring_specs = (
        (0.0055, -0.0030),
        (0.0108, -0.0014),
        (0.0172, 0.0024),
        (0.0255, 0.0028),
        (0.0348, 0.0010),
        (CRATER_SCORCH_RADIUS_M, -0.0016),
    )
    rings = []
    for r_val, z_val in ring_specs:
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            rr = r_val * (1.0 + 0.065 * math.sin(5.0 * ang + r_val * 75.0) + 0.038 * math.cos(9.0 * ang))
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), z_val)))
        rings.append(ring)
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((v_ctr, rings[0][i], rings[0][ni]))
        for rk in range(len(rings) - 1):
            bm.faces.new((rings[rk][i], rings[rk + 1][i], rings[rk + 1][ni], rings[rk][ni]))
    return _finish_mesh(bm, "Vest_Crater_Scorch_Ring", mat, smooth=True)


def _create_rip_petals_mesh(mat: bpy.types.Material) -> bpy.types.Mesh:
    """10 bold (1.35x) jagged outward-curling torn black Cordura nylon petals around a 2.0 cm rip hole."""
    bm, n_petals, r_entry = bmesh.new(), 10, 0.0102
    for i in range(n_petals):
        a0 = 2.0 * math.pi * (i / n_petals) + 0.08 * math.sin(i * 2.7)
        hw = (math.pi / n_petals) * (0.84 + 0.22 * math.sin(i * 3.1))
        a_l, a_r, a_tip = a0 - hw, a0 + hw, a0 + 0.14 * hw * math.cos(i * 4.3)
        r_mid = r_entry + 0.0092 + 0.0030 * math.sin(i * 2.1)
        r_tip = r_entry + 0.0172 + 0.0058 * (0.5 + 0.5 * math.cos(i * 3.7))
        z_mid = 0.0068 + 0.0024 * math.sin(i * 1.9)
        z_tip = 0.0146 + 0.0056 * (0.5 + 0.5 * math.sin(i * 2.9 + 0.6))
        am_l, am_r = a_l * 0.65 + a_tip * 0.35, a_r * 0.65 + a_tip * 0.35
        v_f = [
            bm.verts.new((r_entry * math.cos(a_l), r_entry * math.sin(a_l), 0.0002)),
            bm.verts.new((r_entry * math.cos(a_r), r_entry * math.sin(a_r), 0.0002)),
            bm.verts.new((r_mid * math.cos(am_l), r_mid * math.sin(am_l), z_mid)),
            bm.verts.new((r_mid * math.cos(am_r), r_mid * math.sin(am_r), z_mid)),
            bm.verts.new((r_tip * math.cos(a_tip), r_tip * math.sin(a_tip), z_tip)),
        ]
        bm.faces.new((v_f[0], v_f[1], v_f[3], v_f[2]))
        bm.faces.new((v_f[2], v_f[3], v_f[4]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0019)
    return _finish_mesh(bm, "Vest_Crater_Rip_Petals", mat, smooth=True)


def _create_kevlar_core_and_tufts(
    kev_mat: bpy.types.Material,
    strand_mat: bpy.types.Material,
) -> tuple[bpy.types.Mesh, bpy.types.Mesh]:
    """Bright exposed golden woven Kevlar core filling the 2.0 cm rip + 34 frayed 3D aramid fiber tufts."""
    bm_c, n_seg = bmesh.new(), 28
    v0 = bm_c.verts.new((0.0, 0.0, -0.0008))
    r1 = [
        bm_c.verts.new((0.0096 * math.cos(2 * math.pi * i / n_seg), 0.0096 * math.sin(2 * math.pi * i / n_seg), 0.0008))
        for i in range(n_seg)
    ]
    r2 = [
        bm_c.verts.new((0.0168 * math.cos(2 * math.pi * i / n_seg), 0.0168 * math.sin(2 * math.pi * i / n_seg), 0.0018))
        for i in range(n_seg)
    ]
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm_c.faces.new((v0, r1[i], r1[ni]))
        bm_c.faces.new((r1[i], r2[i], r2[ni], r1[ni]))
    core_mesh = _finish_mesh(bm_c, "Vest_Crater_Kevlar_Core", kev_mat, smooth=False)

    bm_t, n_tufts = bmesh.new(), 34
    for i in range(n_tufts):
        ang = 2.0 * math.pi * (i / n_tufts) + 0.16 * math.sin(i * 4.7)
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        tan_dir = Vector((-math.sin(ang), math.cos(ang), 0.0))
        r0 = 0.0062 + 0.0048 * ((i * 7) % 5) / 4.0
        length = 0.0145 + 0.0135 * (0.5 + 0.5 * math.sin(i * 2.9))
        curl_z = 0.0072 + 0.0086 * (0.5 + 0.5 * math.cos(i * 3.3))
        sway = 0.0038 * math.sin(i * 5.1)
        s_perp = tan_dir * (0.00088 + 0.00032 * (i % 2))
        p0 = rad_dir * r0 + Vector((0.0, 0.0, 0.0004))
        p1 = p0 + rad_dir * (0.52 * length) + tan_dir * (0.4 * sway) + Vector((0.0, 0.0, 0.50 * curl_z))
        p2 = p0 + rad_dir * length + tan_dir * sway + Vector((0.0, 0.0, curl_z))
        vb0, vb1 = bm_t.verts.new(p0 - s_perp), bm_t.verts.new(p0 + s_perp)
        vm0, vm1 = bm_t.verts.new(p1 - s_perp * 0.72), bm_t.verts.new(p1 + s_perp * 0.72)
        vt = bm_t.verts.new(p2)
        bm_t.faces.new((vb0, vb1, vm1, vm0))
        bm_t.faces.new((vm0, vm1, vt))
    bmesh.ops.solidify(bm_t, geom=list(bm_t.faces), thickness=0.00075)
    tuft_mesh = _finish_mesh(bm_t, "Vest_Crater_Kevlar_Tufts", strand_mat, smooth=False)
    return core_mesh, tuft_mesh


def build_officer_vest_crater(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> dict[str, Any]:
    """Build & animate the V7.2 3D Ballistic Vest Impact Crater flush on Officer's outer POLICE chest."""
    f_hit = int(C.EV["vest_chest_hit"])          # 255
    b2_1 = int(C.BEATS["beat2_bullet_hit"][1])   # 294
    b5_1 = int(C.BEATS["beat5_net_stop"][1])     # 1206
    b6_0 = int(C.BEATS["beat6_hero_throw"][0])   # 1207
    b6_1 = int(C.TOTAL_FRAMES)                   # 1590

    fwd = Vector((C.TARGET_FWD_XY[0], C.TARGET_FWD_XY[1], 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    left = up.cross(fwd).normalized()  # left x up == fwd (right-handed det=+1)
    base_pos = Vector(C.TARGET_CHEST_HIT) + fwd * CRATER_FWD_OFFSET_M + Vector((0.0, 0.0, CRATER_Z_LIFT_M))

    root = bpy.data.objects.new("Officer_Vest_Crater_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.04
    root.rotation_mode = "XYZ"
    root.rotation_euler = Matrix((left, up, fwd)).transposed().to_euler("XYZ")
    col.objects.link(root)

    loc_frames = sorted(
        set(range(f_hit, b2_1 + 1, 2))
        | {f_hit, 258, 261, b2_1, b5_1, b6_0, b6_1}
        | set(range(b6_0, b6_0 + 82, 2))
        | set(range(b6_0 + 82, b6_1 + 1, 6))
        | set(range(int(C.EV["belly_blast"]) - 2, int(C.EV["belly_blast"]) + 52, 2))
        | {qf for qf in C.QA_KEY_FRAMES if qf >= f_hit}
    )
    for f in loc_frames:
        eff_f = float(b6_0) if f == b5_1 else float(f)
        rec = C.target_body_recoil_at(eff_f)
        root.location = base_pos + Vector((rec[0], rec[1], rec[2]))
        root.keyframe_insert("location", frame=f)

    for f, sc in ((f_hit, 0.14), (f_hit + 2, 0.72), (f_hit + 3, 0.92), (f_hit + 6, 1.0), (b2_1, 1.0), (b5_1, 1.0), (b6_0, 1.0), (b6_1, 1.0)):
        root.scale = Vector((sc, sc, sc))
        root.keyframe_insert("scale", frame=f)
    _set_fcurve_interpolation(root, ("location",), "LINEAR")
    if root.animation_data and root.animation_data.action:
        for fc in _iter_action_fcurves(root.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in (b2_1, b5_1):
                    kp.interpolation = "CONSTANT"

    scorch_mat = _build_scorch_material()
    petal_mat = mats.get("nylon") or _fallback_fabric_mat("Mat_Vest_Crater_Cordura", (0.020, 0.022, 0.026, 1.0), 0.84, 0.35)
    kev_mat = mats.get("kevlar_1") or _fallback_fabric_mat("Mat_Vest_Crater_Kevlar", (0.72, 0.50, 0.06, 1.0), 0.58, 0.45)
    strand_mat = mats.get("kevlar_strand") or kev_mat

    core_mesh, tuft_mesh = _create_kevlar_core_and_tufts(kev_mat, strand_mat)
    objs: dict[str, bpy.types.Object] = {}
    for key, name, mesh in (
        ("scorch", "Vest_Crater_Scorch_Ring", _create_scorch_ring_mesh(scorch_mat)),
        ("petals", "Vest_Crater_Rip_Petals", _create_rip_petals_mesh(petal_mat)),
        ("kevlar_core", "Vest_Crater_Kevlar_Core", core_mesh),
        ("kevlar_tufts", "Vest_Crater_Kevlar_Tufts", tuft_mesh),
    ):
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.parent = root
        obj.visible_shadow = False
        _set_vis_constant(obj, True, 1)
        _set_vis_constant(obj, False, f_hit)
        _set_vis_constant(obj, True, b2_1 + 1)
        _set_vis_constant(obj, False, b6_0)
        objs[key] = obj

    return {"root": root, **objs}


def sync_crater_beat6_anchor(
    crater_root: bpy.types.Object | None,
    lodged_base: Vector | None,
) -> None:
    """Snap Beat 6 crater location keyframes 0.000mm dead-center behind the lodged copper slug."""
    if crater_root is None or lodged_base is None:
        return
    b5_1 = int(C.BEATS["beat5_net_stop"][1])
    b6_0 = int(C.BEATS["beat6_hero_throw"][0])
    b6_1 = int(C.TOTAL_FRAMES)
    fwd_norm = Vector((C.TARGET_FWD_XY[0], C.TARGET_FWD_XY[1], 0.0)).normalized()
    crater_b6_base = Vector(lodged_base) - fwd_norm * 0.008
    frames = sorted(
        {b5_1, b6_0, b6_1}
        | set(range(b6_0, b6_0 + 82, 2))
        | set(range(b6_0 + 82, b6_1 + 1, 6))
        | set(range(int(C.EV["belly_blast"]) - 2, int(C.EV["belly_blast"]) + 52, 2))
        | {qf for qf in C.QA_KEY_FRAMES if qf >= b6_0}
    )
    for f in frames:
        eff_f = float(b6_0) if f == b5_1 else float(f)
        rec = C.target_body_recoil_at(eff_f)
        crater_root.location = crater_b6_base + Vector((rec[0], rec[1], rec[2]))
        crater_root.keyframe_insert("location", frame=f)
    if crater_root.animation_data and crater_root.animation_data.action:
        for fc in _iter_action_fcurves(crater_root.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == b5_1:
                    kp.interpolation = "CONSTANT"
