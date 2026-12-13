"""hero_mudplug_operator.py — Startled Remote-Lanyard Test Operator Behind Ballistic Shield (S2-30, <= 340 lines).

Imports real sculpted `range_dummy.glb`, applies 2K Poly Haven matte fleece & ripstop cargo PBR, AgX warm skin
micro-roughness, crisp dark iris/pupil contrast, closed neck-collar bridge, clean hands/boots & level gaze at rifle.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import mudplug_contract as C
import mudplug_mat_vfx as MV
import mudplug_materials as MM
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
OPERATOR_YAW_DEG = 52.0  # Dynamic 3/4 Beat-4B angle facing rifle (+X) and -Y camera cleanly

_BONE_SPECS: tuple[tuple[str, str | None, tuple[float, float, float], tuple[float, float, float]], ...] = (
    ("pelvis", None, (0.0, -0.055, -0.02), (0.0, -0.055, 0.16)),
    ("chest", "pelvis", (0.0, -0.055, 0.16), (0.0, -0.045, 0.48)),
    ("neck", "chest", (0.0, -0.045, 0.48), (0.0, -0.055, 0.56)),
    ("head", "neck", (0.0, -0.055, 0.56), (0.0, -0.055, 0.76)),
    ("jaw", "head", (0.0, -0.065, 0.618), (0.0, -0.125, 0.560)),
    ("shoulder.L", "chest", (0.055, -0.035, 0.435), (0.175, -0.035, 0.425)),
    ("upper_arm.L", "shoulder.L", (0.175, -0.035, 0.425), (0.255, -0.115, 0.145)),
    ("forearm.L", "upper_arm.L", (0.255, -0.115, 0.145), (0.308, -0.340, 0.045)),
    ("shoulder.R", "chest", (-0.055, -0.035, 0.435), (-0.175, -0.035, 0.425)),
    ("upper_arm.R", "shoulder.R", (-0.175, -0.035, 0.425), (-0.255, -0.135, 0.180)),
    ("forearm.R", "upper_arm.R", (-0.255, -0.135, 0.180), (-0.300, -0.410, 0.115)),
)


def _build_skin_mat(op_root: Any) -> Any:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Op_WarmSkin", principled=True)
    ov = MV.obj_vec(nt, op_root)
    n_lo, n_pore = MV.noise(nt, ov, 65.0, detail=6.0, rough=0.62).outputs["Fac"], MV.noise(nt, ov, 480.0, detail=8.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n_lo, (0.28, 0.148, 0.092, 1.0), (0.35, 0.195, 0.126, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n_pore, 0.20, 0.82, 0.38, 0.52), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.42),
                       (("Subsurface Weight",), 0.28), (("Subsurface Scale",), 0.012)))
    if "Subsurface Radius" in bsdf.inputs: bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
    MV.add_bump(nt, n_pore, bsdf, 0.09, 0.0003)
    return mat


def _build_eye_iris_mat() -> Any:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Op_ScleraIris", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    dx, dz = MV.math_n(nt, "SUBTRACT", sep.outputs["X"], v1=0.5), MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=0.5)
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dz, dz)))
    front = MV.map_range(nt, sep.outputs["Y"], 0.32, 0.22, 0.0, 1.0, "SMOOTHSTEP")
    iris_m = MV.math_n(nt, "MULTIPLY", front, MV.map_range(nt, rad, 0.27, 0.23, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    pupil_m = MV.math_n(nt, "MULTIPLY", front, MV.map_range(nt, rad, 0.135, 0.105, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    c_ir = MV.mix_n(nt, "RGBA", iris_m, (0.95, 0.92, 0.89, 1.0), (0.042, 0.024, 0.012, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", pupil_m, (0.004, 0.004, 0.005, 1.0), (0.004, 0.004, 0.005, 1.0), a_sock=c_ir), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.10), (("Specular IOR Level", "Specular"), 0.58),
                       (("Coat Weight", "Clearcoat"), 0.45), (("Coat Roughness", "Clearcoat Roughness"), 0.04)))
    nt.links.new(MV.mix_n(nt, "RGBA", iris_m, (0.95, 0.92, 0.89, 1.0), (0.03, 0.018, 0.010, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=pupil_m, clamp=True), v1=0.025), bsdf.inputs["Emission Strength"])
    return mat


def _build_cloth_pbr(name: str, asset_id: str, scale: float, tint: tuple[float, float, float, float], rough_m: float, sheen: float, op_root: Any) -> Any:
    maps = MM._load_pbr_maps(asset_id, strip_keys=("metallic",))
    mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25,
                                 normal_strength=0.68, roughness_mult=rough_m, tint_rgba=tint, coord_object=op_root)
    MV.set_bsdf(MM._find_bsdf(mat), ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.18),
                                     (("Sheen Weight", "Sheen"), sheen), (("Sheen Roughness",), 0.68), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_operator_materials(op_root: Any, base_mats: dict[str, Any]) -> dict[str, Any]:
    def _mat(name: str, rgba: tuple[float, float, float, float], rough: float, spec: float = 0.32, bump_s: float = 0.0, sc: float = 200.0) -> Any:
        mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
        MV.set_bsdf(bsdf, ((("Base Color",), rgba), (("Metallic",), 0.0), (("Roughness",), rough), (("Specular IOR Level", "Specular"), spec)))
        if bump_s > 0.0: MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, op_root), sc, detail=7.0, rough=0.65).outputs["Fac"], bsdf, bump_s, 0.0005)
        return mat

    return {
        "skin": _build_skin_mat(op_root), "eyes": _build_eye_iris_mat(),
        "teeth": _mat("Mat_Op_Teeth", (0.84, 0.80, 0.72, 1.0), 0.28, 0.45),
        "hair": _mat("Mat_Op_DarkMatteHair", (0.018, 0.012, 0.008, 1.0), 0.64, 0.26, bump_s=0.20, sc=380.0),
        "shirt": _build_cloth_pbr("Mat_Op_CharcoalOliveFleece", "terry_cloth", 14.0, (0.072, 0.088, 0.068, 1.0), 1.18, 0.46, op_root),
        "pants": _build_cloth_pbr("Mat_Op_NavySlateRipstop", "denim_fabric_06", 16.0, (0.048, 0.058, 0.082, 1.0), 1.14, 0.36, op_root),
        "boots": _mat("Mat_Op_RangeBoots", (0.040, 0.034, 0.028, 1.0), 0.56, 0.34, bump_s=0.24, sc=210.0),
        "frame": _mat("Mat_Op_GlassesFrame", (0.022, 0.024, 0.028, 1.0), 0.34, 0.46),
        "lens": base_mats["ballistic_shield_glass"],
    }


def _assign_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type != "MESH" or obj.data is None: return
    if len(obj.data.materials) == 0: obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)): obj.data.materials[i] = mat
    for p in obj.data.polygons: p.use_smooth = True


def _split_safety_glasses(glasses_obj: Any, m_frame: Any, m_lens: Any) -> None:
    bm = bmesh.new(); bm.from_mesh(glasses_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.faces.ensure_lookup_table()
    vis, islands = set(), []
    for f in bm.faces:
        if f.index in vis: continue
        st, isl = [f], []; vis.add(f.index)
        while st:
            cf = st.pop(); isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis: vis.add(nf.index); st.append(nf)
        islands.append(isl)
    for isl in islands:
        pts = [v.co for f in isl for v in f.verts]
        x0, x1, y0, y1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        mi = 1 if (55 <= len(isl) <= 180 and abs(x0) < 0.072 and abs(x1) < 0.072 and (y1 - y0) < 0.026 and (z1 - z0) > 0.022 and y1 < -0.100) else 0
        for f in isl: f.material_index, f.smooth = mi, True
    me = bpy.data.meshes.new(f"{glasses_obj.name}_SplitMesh")
    me.materials.append(m_frame); me.materials.append(m_lens)
    bm.to_mesh(me); bm.free(); me.update()
    old = glasses_obj.data; glasses_obj.data = me; bpy.data.meshes.remove(old)
    glasses_obj.visible_shadow = False


def _add_neck_collar_bridge(col: Any, bust_rig: Any, skin_mat: Any) -> Any:
    """Solid skin neck-base cylinder closing hollow collar gap between Dummy_Shirt and Dummy_Body neck."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.062, radius2=0.050, depth=0.115)
    for v in bm.verts: v.co = Vector((v.co.x, v.co.y - 0.058, v.co.z + 0.478))
    me = bpy.data.meshes.new("Hero_Operator_NeckBridge_Mesh")
    me.materials.append(skin_mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("Hero_Operator_NeckBridge", me)
    ob.rotation_mode, ob.parent = "XYZ", bust_rig; col.objects.link(ob)
    return ob


def _seg_dist(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    return (p - (a + ab * C.clamp((p - a).dot(ab) / max(1e-8, ab.length_squared), 0.0, 1.0))).length


def _create_and_bind_armature(col: Any, bust_rig: Any, by_role: dict[str, list[Any]]) -> Any:
    arm_data = bpy.data.armatures.new("Hero_Operator_ArmatureData")
    arm_obj = bpy.data.objects.new("Hero_Operator_Armature", arm_data)
    arm_obj.rotation_mode, arm_obj.parent = "XYZ", bust_rig; col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj; bpy.ops.object.mode_set(mode="EDIT")
    ebs: dict[str, Any] = {}
    for nm, par, head, tail in _BONE_SPECS:
        eb = arm_data.edit_bones.new(nm)
        eb.head, eb.tail, eb.use_connect = Vector(head), Vector(tail), False
        if par is not None: eb.parent = ebs[par]
        ebs[nm] = eb
    bpy.ops.object.mode_set(mode="OBJECT")

    for key, bname in (("pants", "pelvis"), ("boots", "pelvis"), ("hair", "head"), ("glasses", "head"), ("eye", "head"), ("brow", "head"), ("lash", "head")):
        for ob in by_role.get(key, ()):
            ob.vertex_groups.new(name=bname).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
            ob.modifiers.new("OpRig", "ARMATURE").object = arm_obj
    for ob in by_role.get("teeth", ()):
        vh, vj = ob.vertex_groups.new(name="head"), ob.vertex_groups.new(name="jaw")
        for v in ob.data.vertices: (vh if v.co.z >= 0.598 else vj).add([v.index], 1.0, "REPLACE")
        ob.modifiers.new("OpRig", "ARMATURE").object = arm_obj

    segs = {nm: (Vector(h), Vector(t)) for nm, _, h, t in _BONE_SPECS}
    for role in ("body", "shirt"):
        for ob in by_role.get(role, ()):
            vgs = {nm: ob.vertex_groups.new(name=nm) for nm, _, _, _ in _BONE_SPECS}
            for v in ob.data.vertices:
                p = v.co; x, y, z, ax = p.x, p.y, p.z, abs(p.x)
                ws: dict[str, float] = {}
                if z <= -0.04: ws["pelvis"] = 1.0
                else:
                    side = "L" if x >= 0.0 else "R"
                    arm_g = max(C.smoothstep(0.180, 0.215, ax), C.smoothstep(0.155, 0.200, ax) * C.smoothstep(0.34, 0.42, z))
                    u_c = C.smoothstep(-0.02, 0.28, z)
                    sh_g = C.smoothstep(0.095, 0.155, ax) * C.smoothstep(0.34, 0.42, z)
                    torso = 1.0 - arm_g
                    u_n = C.smoothstep(0.45, 0.51, z) * C.smoothstep(0.145, 0.115, ax)
                    u_h = C.smoothstep(0.52, 0.57, z) * C.smoothstep(0.145, 0.115, ax)
                    jw = C.smoothstep(0.608, 0.594, z) * C.smoothstep(-0.068, -0.088, y) * C.smoothstep(0.056, 0.036, ax) * C.smoothstep(0.545, 0.562, z)
                    ws["pelvis"], ws["chest"] = torso * (1.0 - u_c) * (1.0 - sh_g), torso * u_c * (1.0 - u_n) * (1.0 - 0.65 * sh_g)
                    ws["neck"], ws["head"], ws["jaw"] = torso * u_n * (1.0 - u_h), torso * u_h * (1.0 - jw), torso * u_h * jw
                    ws[f"shoulder.{side}"] = torso * u_c * 0.65 * sh_g + arm_g * math.exp(-((_seg_dist(p, *segs[f"shoulder.{side}"]) / 0.072) ** 2))
                    ws[f"upper_arm.{side}"] = arm_g * math.exp(-((_seg_dist(p, *segs[f"upper_arm.{side}"]) / 0.068) ** 2))
                    ws[f"forearm.{side}"] = arm_g * math.exp(-((_seg_dist(p, *segs[f"forearm.{side}"]) / 0.068) ** 2))
                tot = sum(w for w in ws.values() if w > 1e-4) or 1.0
                for nm, w in ws.items():
                    if w > 1e-4: vgs[nm].add([v.index], w / tot, "REPLACE")
            ob.modifiers.new("OpRig", "ARMATURE").object = arm_obj
    return arm_obj


def _animate_startled_jump(op_root: Any, arm_obj: Any, brows: list[Any]) -> None:
    """Comedic startled hop with smooth -6 deg chest lean & level 0 deg gaze locked straight on shredded rifle!"""
    f_st = C.EV["shooter_jump_startle"]
    poses = {
        "chest": ((-1.0, 0.0, 0.0), (-6.0, -1.5, 4.0), (-3.0, -0.5, 2.0)),
        "neck": ((0.0, 0.0, 0.0), (3.0, 0.5, -2.0), (1.5, 0.0, -1.0)),
        "head": ((0.0, 0.0, -2.0), (3.0, 1.0, -3.0), (1.5, 0.5, -2.0)),  # -6+3+3 = 0 deg level rifle gaze!
        "jaw": ((0.5, 0.0, 0.0), (7.5, 0.0, 0.0), (4.0, 0.0, 0.0)),
        "shoulder.L": ((0.0, 2.0, 1.0), (-4.0, -7.0, -4.0), (-1.0, -3.0, -2.0)),
        "shoulder.R": ((0.0, -2.0, -1.0), (-4.0, 7.0, 4.0), (-1.0, 3.0, 2.0)),
        "upper_arm.L": ((-8.0, 12.0, -6.0), (-22.0, 16.0, -12.0), (-14.0, 12.0, -8.0)),
        "upper_arm.R": ((-12.0, -12.0, 6.0), (-22.0, -16.0, 12.0), (-14.0, -12.0, 8.0)),
        "forearm.L": ((-18.0, 0.0, -10.0), (-42.0, 4.0, -12.0), (-24.0, 0.0, -10.0)),
        "forearm.R": ((-22.0, 0.0, 10.0), (-42.0, -4.0, 12.0), (-24.0, 0.0, 10.0)),
    }
    rest_m = {nm: arm_obj.pose.bones[nm].bone.matrix_local.to_3x3() for nm in poses}
    for nm in poses: arm_obj.pose.bones[nm].rotation_mode = "XYZ"
    keys = ((1, 0.0, 0.0), (f_st - 12, 0.0, 0.0), (f_st, 0.12, 0.0), (f_st + 8, 0.72, 0.0),
            (f_st + 16, 1.00, 0.0), (f_st + 28, 0.94, 0.06), (f_st + 46, 0.56, 0.44),
            (f_st + 72, 0.20, 0.80), (C.TOTAL_FRAMES, 0.08, 0.92))
    ox, oy, oz = C.OPERATOR_POS
    for fi, wp, wr in keys:
        w0 = max(0.0, 1.0 - wp - wr)
        jmp = C.ballistic_state(float(fi))["shooter_jump"]
        op_root.location = Vector((ox - 0.14 * C.smoothstep(float(f_st), float(f_st + 26), float(fi)), oy, oz + 0.085 * jmp))
        op_root.keyframe_insert("location", frame=fi)
        for nm, (p0, pp, pr) in poses.items():
            rc = Euler(tuple(math.radians(w0 * p0[i] + wp * pp[i] + wr * pr[i]) for i in range(3)), "XYZ").to_matrix()
            pb = arm_obj.pose.bones[nm]
            pb.rotation_euler = (rest_m[nm].inverted() @ rc @ rest_m[nm]).to_euler("XYZ")
            pb.keyframe_insert("rotation_euler", frame=fi)
        for br in brows:
            br.location = Vector((0.0, 0.0, 0.0042 * wp + 0.0016 * wr)); br.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(op_root, interp="BEZIER"); SA.set_fcurve_interp(arm_obj, interp="BEZIER")
    for br in brows: SA.set_fcurve_interp(br, interp="BEZIER", data_paths=("location",))


def build_remote_operator(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Import real sculpted `range_dummy.glb` behind ballistic safety shield & animate Beat 4B startled jump."""
    op_root = bpy.data.objects.new("Hero_Operator_Root", None)
    op_root.rotation_mode, op_root.location = "XYZ", Vector(C.OPERATOR_POS)
    op_root.rotation_euler = Euler((0.0, 0.0, math.radians(OPERATOR_YAW_DEG)), "XYZ")
    col.objects.link(op_root); op_root.parent = local_roots.get("env")
    bust_rig = bpy.data.objects.new("Hero_Operator_BustRig", None)
    bust_rig.rotation_mode, bust_rig.location, bust_rig.parent = "XYZ", Vector((0.0, 0.0, 0.95)), op_root
    col.objects.link(bust_rig)

    op_mats = _build_operator_materials(op_root, mats)
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS_DIR / "range_dummy.glb"))
    imported = [o for o in bpy.data.objects if o not in pre]
    bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()

    baked = []
    for o in imported:
        if o.type == "MESH":
            ev = o.evaluated_get(deps)
            me = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
            me.transform(Matrix.Translation((0.0, 0.0, -0.95)) @ ev.matrix_world); me.update()
            baked.append((o, me))
    for o in list(imported):
        if o.type != "MESH" and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)

    rules = (("eye", "eyes", False), ("brow", "hair", False), ("lash", "hair", False), ("hair", "hair", True),
             ("glasses", "lens", False), ("shirt", "shirt", True), ("pants", "pants", True),
             ("boots", "boots", True), ("teeth", "teeth", False), ("body", "skin", True))
    parts, by_role = [], {}
    for o, me in baked:
        old = o.data; o.modifiers.clear(); o.parent = None; o.matrix_world = Matrix.Identity(4)
        o.rotation_mode, o.data, o.name = "XYZ", me, f"Hero_Operator_{o.name}"
        if old and old.users == 0: bpy.data.meshes.remove(old)
        for co in list(o.users_collection): co.objects.unlink(o)
        col.objects.link(o)
        low, mkey, shd = o.name.lower(), "skin", True
        for tok, mk, sh in rules:
            if tok in low: mkey, shd = mk, sh; by_role.setdefault(tok, []).append(o); break
        if "glasses" in low: _split_safety_glasses(o, op_mats["frame"], op_mats["lens"])
        else: _assign_mat(o, op_mats[mkey]); o.visible_shadow = shd

        def _disp(nm: str, idxs: list[int], st: float) -> None:
            if idxs:
                o.vertex_groups.new(name=nm).add(idxs, 1.0, "REPLACE")
                m = o.modifiers.new(nm, "DISPLACE"); m.vertex_group, m.strength, m.mid_level = nm, st, 0.0

        if "shirt" in low:
            vg_s = o.vertex_groups.new(name="ShirtHemClear")
            for v in o.data.vertices:
                w = 0.0 if (v.co.z > 0.42 and abs(v.co.x) < 0.12) else (1.0 if v.co.z < 0.14 else 0.65)
                if w > 0.01: vg_s.add([v.index], w, "REPLACE")
            m = o.modifiers.new("ShirtClearPants", "DISPLACE"); m.vertex_group, m.strength, m.mid_level = "ShirtHemClear", 0.010, 0.0
        elif "pants" in low:
            for v in o.data.vertices:
                if v.co.z > -0.09: v.co.x, v.co.y = v.co.x * 0.82, -0.055 + (v.co.y + 0.055) * 0.82
            o.data.update(); _disp("PantsCuffFlare", [v.index for v in o.data.vertices if v.co.z < -0.68], 0.012)
        elif "boots" in low:
            _disp("BootShaftShrink", [v.index for v in o.data.vertices if v.co.z > -0.80], -0.010)
        elif "body" in low:
            bm_b = bmesh.new(); bm_b.from_mesh(o.data)
            foot_f = [f for f in bm_b.faces if f.calc_center_median().z < -0.78]
            if foot_f: bmesh.ops.delete(bm_b, geom=foot_f, context="FACES"); bm_b.to_mesh(o.data); o.data.update()
            bm_b.free()
            _disp("UnderClothes_Shrink", [v.index for v in o.data.vertices if -0.78 <= v.co.z < 0.06 or (0.06 <= v.co.z < 0.41 and abs(v.co.x) < 0.25)], -0.012)
        o.parent = bust_rig; parts.append(o)

    neck_bridge = _add_neck_collar_bridge(col, bust_rig, op_mats["skin"])
    by_role.setdefault("body", []).append(neck_bridge); parts.append(neck_bridge)
    arm_obj = _create_and_bind_armature(col, bust_rig, by_role)
    _animate_startled_jump(op_root, arm_obj, by_role.get("brow", []))
    print(f"[Hero_MudPlug_Operator] Clean sculpted operator ({len(parts)} parts, yaw={OPERATOR_YAW_DEG}deg) rigged behind shield", flush=True)
    return {"root": op_root, "bust_rig": bust_rig, "armature": arm_obj, "parts": parts}
