"""crossbow_apple.py — Whole Glossy Deep-Red Apple -> Clean Aar-Paar Split Halves & Ruby Juice Burst (<= 200 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import studio_animation as SA


def _make_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_apple_materials() -> dict[str, Any]:
    """Deep rich glossy crimson apple skin (AgX calibrated — ZERO pink washout!), cream flesh, stem, leaf & juice."""
    def _pmat(name: str, col: tuple[float, float, float, float], rough: float, coat: float = 0.0, sss: float = 0.0, trans: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, 0.07
        if "Subsurface Weight" in bsdf.inputs and sss > 0.0:
            bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Transmission Weight" in bsdf.inputs and trans > 0.0:
            bsdf.inputs["Transmission Weight"].default_value = trans
        return mat

    skin = _pmat("Mat_Apple_Skin_Crimson", (0.28, 0.004, 0.004, 1.0), rough=0.18, coat=0.65, sss=0.02)
    nt = skin.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, ns, mx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 5.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.20, 0.002, 0.003, 1.0)
    mx.inputs[7].default_value = (0.48, 0.010, 0.006, 1.0)
    nt.links.new(ns.outputs["Fac"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    return {
        "skin": skin,
        "flesh": _pmat("Mat_Apple_Flesh_Cream", (0.90, 0.82, 0.56, 1.0), rough=0.38, coat=0.35, sss=0.16),
        "stem": _pmat("Mat_Apple_Stem_Wood", (0.11, 0.055, 0.020, 1.0), rough=0.78),
        "leaf": _pmat("Mat_Apple_Leaf_Green", (0.065, 0.24, 0.032, 1.0), rough=0.38, coat=0.20, sss=0.12),
        "juice": _pmat("Mat_Apple_Juice_Drop", (0.86, 0.60, 0.20, 1.0), rough=0.03, coat=0.60, trans=0.94),  # V40 pale-gold clear juice
    }


def _add_stem_and_leaf(bm: Any, rad: float) -> None:
    st_m = Matrix.Translation((0.0, 0.002, rad * 0.84)) @ Euler((math.radians(8.0), math.radians(-12.0), 0.0), "XYZ").to_matrix().to_4x4()
    res_s = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0030, radius2=0.0042, depth=0.028, matrix=st_m)
    for v in res_s["verts"]:
        for fc in v.link_faces: fc.material_index = 2
    lf_m = Matrix.Translation((0.018, 0.008, rad * 0.96)) @ Euler((math.radians(22.0), math.radians(-26.0), math.radians(18.0)), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.026, 0.013, 0.0020, 1.0))
    res_l = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=lf_m)
    for v in res_l["verts"]:
        for fc in v.link_faces: fc.material_index = 3


def _build_whole_apple(col: Any, amats: dict[str, Any], parent: Any, rad: float = 0.064) -> Any:
    """Single seamless plump Red Delicious apple balanced on volunteer's head before impact (`f <= 1411`)."""
    bm = bmesh.new()
    n_u, n_v = 36, 20
    rings: list[list[Any]] = []
    for iv in range(n_v + 1):
        theta = 0.06 + (iv / float(n_v)) * (math.pi - 0.12)
        st, ct = math.sin(theta), math.cos(theta)
        r_prof = rad * (1.06 * (st ** 0.86) * (1.0 + 0.10 * ct))
        z_prof = rad * (0.94 * ct - 0.15 * (ct ** 3) * (1.0 - st))
        row = []
        for iu in range(n_u):
            phi = (2.0 * math.pi * iu) / float(n_u)
            lobe = 1.0 + 0.035 * math.cos(5.0 * phi) * st
            row.append(bm.verts.new((r_prof * lobe * math.cos(phi), r_prof * lobe * math.sin(phi), z_prof)))
        rings.append(row)
    for iv in range(n_v):
        for iu in range(n_u):
            iu2 = (iu + 1) % n_u
            f = bm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iu2], rings[iv][iu2]))
            f.material_index = 0
    v_top, v_bot = bm.verts.new((0.0, 0.0, rad * 0.68)), bm.verts.new((0.0, 0.0, -rad * 0.72))
    for iu in range(n_u):
        iu2 = (iu + 1) % n_u
        f1 = bm.faces.new((v_top, rings[0][iu], rings[0][iu2])); f1.material_index = 0
        f2 = bm.faces.new((v_bot, rings[n_v][iu2], rings[n_v][iu])); f2.material_index = 0
    _add_stem_and_leaf(bm, rad)
    return _make_mesh(col, "Hero_Apple_Whole", bm, [amats["skin"], amats["flesh"], amats["stem"], amats["leaf"]], parent=parent, smooth=True)


def _build_apple_half(col: Any, name: str, side_sign: float, amats: dict[str, Any], parent: Any, rad: float = 0.064) -> Any:
    """Cleanly split top (`+Z`) or bottom (`-Z`) apple hemisphere exposing cream flesh right around the horizontal bolt!"""
    bm = bmesh.new()
    n_u, n_v = 32, 12
    # Horizontal split plane at Z=0 so bolt flying along +X visibly cleaves top half UP & bottom half DOWN/BACK!
    t0, t1 = (0.06, 0.5 * math.pi) if side_sign > 0 else (0.5 * math.pi, math.pi - 0.06)
    rings: list[list[Any]] = []
    for iv in range(n_v + 1):
        theta = t0 + (iv / float(n_v)) * (t1 - t0)
        st, ct = math.sin(theta), math.cos(theta)
        r_prof = rad * (1.06 * (st ** 0.86) * (1.0 + 0.10 * ct))
        z_prof = rad * (0.94 * ct - 0.15 * (ct ** 3) * (1.0 - st))
        row = []
        for iu in range(n_u):
            phi = (2.0 * math.pi * iu) / float(n_u)
            lobe = 1.0 + 0.035 * math.cos(5.0 * phi) * st
            row.append(bm.verts.new((r_prof * lobe * math.cos(phi), r_prof * lobe * math.sin(phi), z_prof)))
        rings.append(row)
    for iv in range(n_v):
        for iu in range(n_u):
            iu2 = (iu + 1) % n_u
            f = bm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iu2], rings[iv][iu2]))
            f.material_index = 0
    # Outer pole cap (top dimple for +Z half, bottom calyx for -Z half)
    v_pole = bm.verts.new((0.0, 0.0, rad * 0.68 if side_sign > 0 else -rad * 0.72))
    pole_ring = rings[0] if side_sign > 0 else rings[n_v]
    for iu in range(n_u):
        iu2 = (iu + 1) % n_u
        fp = bm.faces.new((v_pole, pole_ring[iu], pole_ring[iu2]) if side_sign > 0 else (v_pole, pole_ring[iu2], pole_ring[iu]))
        fp.material_index = 0
    # Crisp cream flesh equatorial cut face at Z=0
    eq_ring = rings[n_v] if side_sign > 0 else rings[0]
    v_ctr = bm.verts.new((0.0, 0.0, 0.0))
    for iu in range(n_u):
        iu2 = (iu + 1) % n_u
        fc = bm.faces.new((v_ctr, eq_ring[iu2], eq_ring[iu]) if side_sign > 0 else (v_ctr, eq_ring[iu], eq_ring[iu2]))
        fc.material_index = 1
    if side_sign > 0:
        _add_stem_and_leaf(bm, rad)
    return _make_mesh(col, name, bm, [amats["skin"], amats["flesh"], amats["stem"], amats["leaf"]], parent=parent, smooth=True)


def build_apple_and_splash(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Whole deep-red apple (`f=1..1411`) -> clean horizontal AAR-PAAR bolt cleave (`f=1412..1504`) -> clear at `f=1520`!"""
    amats = _build_apple_materials()
    root = bpy.data.objects.new("Hero_Apple_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.05
    root.location = Vector(C.TARGET_POS)
    col.objects.link(root)

    f_hit, f_peak = C.EV["target_bullseye_hit"], C.EV["apple_aarpaar_peak"]
    whole = _build_whole_apple(col, amats, root)
    SA.keyframe_visibility(whole, ((1, f_hit - 1),), total_frames=C.TOTAL_FRAMES)

    half_top = _build_apple_half(col, "Hero_Apple_Half_Top", +1.0, amats, root)
    half_bot = _build_apple_half(col, "Hero_Apple_Half_Bot", -1.0, amats, root)
    for h_obj in (half_top, half_bot):
        SA.keyframe_visibility(h_obj, ((f_hit, 1506),), total_frames=C.TOTAL_FRAMES)
        h_obj.rotation_mode = "XYZ"

    # Keyframe EVERY 2nd frame from f_hit (1412) through 1506 (includes exact EVEN hero frame f=1442!)
    for f in range(f_hit, 1508, 2):
        u_s = C.smoothstep(float(f_hit), float(f_peak + 8), float(f))
        u_out = C.smoothstep(float(f_peak + 4), 1504.0, float(f))
        # Top half pops upward & forward-right (+Z, +X) clearing the piercing bolt cleanly at f=1442!
        half_top.location = Vector((0.025 * u_s + 0.42 * u_out, -0.015 * u_s - 0.14 * u_out, 0.042 * u_s + 0.36 * u_out))
        half_top.rotation_euler = Euler((0.28 * u_s + 1.8 * u_out, -0.45 * u_s - 2.4 * u_out, 0.15 * u_s), "XYZ")
        # Bottom half peels downward-forward-back (+X, -Z) below the bolt at f=1442, then tumbles away off-screen!
        half_bot.location = Vector((0.032 * u_s + 0.50 * u_out, 0.025 * u_s + 0.20 * u_out, -0.036 * u_s - 0.58 * u_out))
        half_bot.rotation_euler = Euler((-0.32 * u_s - 2.0 * u_out, 0.50 * u_s + 2.6 * u_out, -0.20 * u_s), "XYZ")
        half_top.keyframe_insert("location", frame=f); half_top.keyframe_insert("rotation_euler", frame=f)
        half_bot.keyframe_insert("location", frame=f); half_bot.keyframe_insert("rotation_euler", frame=f)

    # V40: staggered short-lived pale-gold juice spray streaks (velocity-aligned, real 9.81 m/s^2) + few cream flesh bits
    drops: list[Any] = []
    for i in range(48):
        bm_d = bmesh.new()
        is_flesh = (i % 8 == 0)
        r_d = (0.0028 if is_flesh else 0.0017) + 0.0020 * ((i * 7 % 11) / 10.0)
        stretch = (1.25, 0.95, 0.80) if is_flesh else (2.6, 0.84, 0.84)
        bmesh.ops.create_icosphere(bm_d, subdivisions=1 if is_flesh else 2, radius=r_d, matrix=Matrix.Diagonal((*stretch, 1.0)))
        d_obj = _make_mesh(col, f"VFX_Apple_JuiceDrop_{i:02d}", bm_d, [amats["flesh"] if is_flesh else amats["juice"]], parent=root, smooth=True)
        exit_side = (i % 4 != 0)
        ang = 2.399963 * i  # golden-angle cone distribution
        spd_r = 0.22 + 0.50 * (((i * 19) % 13) / 12.0)
        vx = (0.70 + 1.10 * (((i * 13) % 17) / 16.0)) if exit_side else -(0.30 + 0.35 * (((i * 5) % 7) / 6.0))
        vel = Vector((vx, math.cos(ang) * spd_r, math.sin(ang) * spd_r + 0.18))
        org = Vector((0.050 if exit_side else -0.050, 0.0, 0.004 * math.sin(ang)))
        birth = f_hit + 2 + (i * 37) % 38
        life = 12 + (i % 7) * 2
        d_obj.rotation_mode = "QUATERNION"
        d_obj.rotation_quaternion = vel.to_track_quat("X", "Z")
        SA.keyframe_visibility(d_obj, ((birth, birth + life),), total_frames=C.TOTAL_FRAMES)
        for k in range(0, life + 1, 3 if life > 6 else 1):
            dt = k / float(C.FPS)
            d_obj.location = org + vel * dt + Vector((0.0, 0.0, -4.905 * dt * dt))
            d_obj.keyframe_insert("location", frame=birth + k)
        drops.append(d_obj)
    return {"root": root, "whole": whole, "half_top": half_top, "half_bot": half_bot, "drops": drops}
