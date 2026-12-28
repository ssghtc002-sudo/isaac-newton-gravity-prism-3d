"""p13_r3_polish.py — S3-13 QA-R3 Final Look-Dev, HUANG-Safe Hair/Brows, Belt, BVH Strap Refit & Backlit Smoke (<= 240L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p13_v4_fixes as FIX, p13_v4_upgrade as V4UP  # noqa: E402
import studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402


def _polish_barrel_and_muzzle(gun_info: dict[str, Any]) -> None:
    """Darken Glock barrel to brushed dark titanium/steel & clamp muzzle flash diffuse/spec spill (fixes f0004 white barrel)."""
    if (mb := bpy.data.materials.get("Mat_V37_GoldTiN_Barrel")) is not None:
        V5HS.upgrade_metal_pbr_v5(
            mb, "dlc_gunmetal", "RADIAL", "X", bevel_r=0.0004, oil_coat=0.0,
            f0_override=(0.11, 0.12, 0.14), f82_override=(0.44, 0.47, 0.52), edge_rgb=(0.28, 0.30, 0.34),
            r_range=(0.24, 0.34), aniso=0.52,
        )
    if (lmf := gun_info.get("muzzle_light") or bpy.data.objects.get("Light_P13_MuzzleFlash")) is not None and lmf.data:
        lmf.location = Vector((0.0, 0.062, 0.006))
        lmf.data.shadow_soft_size = 0.080
        for k, v in (("diffuse_factor", 0.04), ("specular_factor", 0.06)):
            if hasattr(lmf.data, k): setattr(lmf.data, k, v)
        if lmf.data.animation_data and lmf.data.animation_data.action:
            for fc in SA.iter_action_fcurves(lmf.data.animation_data.action, getattr(lmf.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points: kp.co.y = min(10.0, float(kp.co.y))


def _polish_hero_skin_eyes_hair(hero_flat: dict[str, Any]) -> dict[str, int]:
    """Non-waxy matte skin, neutral hairline, warm espresso eyes, visible 3D brows & HUANG-safe espresso hair (Mel>=0.66, Refl<=0.52)."""
    st = {"skin": 0, "eyes": 0, "brows": 0, "hair": 0}
    body, eyes = hero_flat.get("body"), hero_flat.get("eyes")
    for mat in ({m for m in body.data.materials if m and m.node_tree} if (body and body.data) else ()):
        low, nt = mat.name.lower(), mat.node_tree
        if any(t in low for t in ("nail", "brow", "lash", "eye", "teeth", "tongue", "lip")): continue
        if not any(t in low for t in (".body", ".ear", "skin")): continue
        if (hs := nt.nodes.get("Hero_AgX_HSV")) is not None:
            hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 1.06, 0.72
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None:
            rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.48, 0.56
        if (tzr := nt.nodes.get("V5_Skin_TZR")) is not None: tzr.inputs[3].default_value = 0.46
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None: cmr.inputs["To Max"].default_value = 0.06
        if (rst := nt.nodes.get("Hero_RootShadow_Tint")) is not None and not rst.inputs[7].is_linked:
            rst.inputs[7].default_value = (0.14, 0.11, 0.09, 1.0)
        if (rsf := nt.nodes.get("Hero_RootShadow_Fac")) is not None and not rsf.inputs[1].is_linked:
            rsf.inputs[1].default_value = 0.18
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            if not bs.inputs["Subsurface Weight"].is_linked: bs.inputs["Subsurface Weight"].default_value = 0.22
            if not bs.inputs["Subsurface Radius"].is_linked: bs.inputs["Subsurface Radius"].default_value = (0.62, 0.34, 0.22)
        st["skin"] += 1

    if (cap := hero_flat.get("scalp_cap")) is not None and cap.data:
        for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + list(cap.data.materials)) if m and m.node_tree}:
            if (sb := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                sb.inputs["Base Color"].default_value = (0.016, 0.012, 0.009, 1.0)

    for mat in ({m for m in eyes.data.materials if m and m.node_tree} if (eyes and eyes.data) else ()):
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP" and getattr(n, "node_tree", None)):
            for k, v in (("EyeWhiteColor", (0.93, 0.90, 0.87, 1.0)), ("PupilSize", 0.38), ("PupilColor", (0.0, 0.0, 0.0, 1.0)),
                         ("IrisMajorColor", (0.088, 0.042, 0.016, 1.0)), ("IrisMinorColor", (0.030, 0.014, 0.006, 1.0))):
                if (inp := nd.inputs.get(k)) is not None and not inp.is_linked: inp.default_value = v
            if (lt := nd.node_tree.nodes.get("V5_Eye_PupilLT")) is not None: lt.inputs[1].default_value = 0.38
            if (blk := nd.node_tree.nodes.get("V5_Eye_PupilBlk")) is not None: blk.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            st["eyes"] += 1

    if (brows := hero_flat.get("brows")) is not None and brows.type == "CURVES":
        if (ra := brows.data.attributes.get("radius")) is not None and len(ra.data) and not brows.get("_r3_brow_rad"):
            rad = np.empty(len(ra.data), np.float32); ra.data.foreach_get("value", rad)
            ra.data.foreach_set("value", np.clip(rad * np.float32(1.65), np.float32(2.4e-5), np.float32(1.95e-4)))
            brows.data.update_tag(); brows["_r3_brow_rad"] = True
        for m in (brows.data.materials or ()):
            if not (m and m.node_tree): continue
            nt = m.node_tree
            if (hp := next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None:
                for k, v in (("Melanin Redness", 0.10), ("Reflection", 0.38), ("Secondary Reflection", 0.35), ("Transmission", 0.14)):
                    if (sk := hp.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = v
            if (mm := nt.nodes.get("V5_Hair_MelMR")) is not None: mm.inputs["To Min"].default_value, mm.inputs["To Max"].default_value = 0.82, 0.90
            if (rm := nt.nodes.get("V5_Hair_RghMR")) is not None: rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = 0.42, 0.52
            if (df := nt.nodes.get("V5_Hair_Diff")) is not None: df.inputs["Color"].default_value = (0.016, 0.011, 0.008, 1.0)
            if (dm := nt.nodes.get("V5_Hair_DiffMix")) is not None:
                dm.inputs[0].default_value = 0.28
                if (oc := next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.target != "EEVEE"), None)) is not None:
                    for lk in list(oc.inputs["Surface"].links): nt.links.remove(lk)
                    nt.links.new(dm.outputs["Shader"], oc.inputs["Surface"])
            st["brows"] += 1

    # STRICT BLENDER 5.3 HUANG HAIR RULE: Melanin 0.68..0.78 (>=0.66), Roughness 0.30..0.38, Reflection <= 0.52, ZERO HairOnly kicker!
    for key in ("hair", "babyhair"):
        if (ob := hero_flat.get(key)) is None or ob.type != "CURVES": continue
        for m in (ob.data.materials or ()):
            if not (m and m.node_tree): continue
            nt = m.node_tree
            if (hp := next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None:
                for k, v in (("Melanin Redness", 0.14), ("Reflection", 0.48), ("Secondary Reflection", 0.46), ("Transmission", 0.24),
                             ("Random Color", 0.28), ("Random Roughness", 0.32)):
                    if (sk := hp.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = v
            if (mm := nt.nodes.get("V5_Hair_MelMR")) is not None: mm.inputs["To Min"].default_value, mm.inputs["To Max"].default_value = 0.68, 0.78
            if (rm := nt.nodes.get("V5_Hair_RghMR")) is not None: rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = 0.30, 0.38
            if (dm := nt.nodes.get("V5_Hair_DiffMix")) is not None: dm.inputs[0].default_value = 0.04
            st["hair"] += 1
    return st


def _tint_cloth_and_add_belt(col: Any, hero_flat: dict[str, Any], hero_wins: list[tuple[int, int]], tf: int) -> str:
    """Contrast deep slate-indigo shirt vs warm stone-khaki chinos + sculpted beveled waist belt bone-parented to spine05."""
    def _recolor(mat: Any, rgb: tuple[float, float, float]) -> None:
        if mat is None or not mat.node_tree: return
        nt, hit = mat.node_tree, False
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked and nd.inputs[0].links[0].from_node.type == "MAP_RANGE" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value = (rgb[0] * 0.48, rgb[1] * 0.48, rgb[2] * 0.48, 1.0)
                nd.inputs[7].default_value = (rgb[0] * 1.55, rgb[1] * 1.55, rgb[2] * 1.55, 1.0); hit = True
        if not hit and (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            bc = bs.inputs["Base Color"]
            if bc.is_linked:
                src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                hsv, mx = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
                hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.08, 1.15
                mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, (*rgb, 1.0)
                nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bc)
            else: bc.default_value = (*rgb, 1.0)
    if (sh := hero_flat.get("shirt")) is not None and sh.data and sh.data.materials: _recolor(sh.data.materials[0], (0.036, 0.058, 0.098))
    if (jn := hero_flat.get("jeans")) is not None and jn.data and jn.data.materials: _recolor(jn.data.materials[0], (0.115, 0.100, 0.078))
    if (rm := bpy.data.materials.get("Mat_P13_CollarRim_Dark")) is not None and rm.node_tree:
        if (rb := next((x for x in rm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None: rb.inputs["Base Color"].default_value = (0.022, 0.034, 0.058, 1.0)
    if (old_b := bpy.data.objects.get("Prop_P13_HeroWaistBelt")) is not None: bpy.data.objects.remove(old_b, do_unlink=True)
    rig, jeans = hero_flat.get("rig"), hero_flat.get("jeans")
    if rig is None or jeans is None or jeans.type != "MESH" or "spine05" not in rig.data.bones: return ""
    sp5 = rig.data.bones["spine05"]
    wpts = [v.co for v in jeans.data.vertices if 0.945 <= v.co.z <= 0.995]
    rx = (max(abs(p.x) for p in wpts) + 0.006) if wpts else 0.162
    yc = (0.5 * (min(p.y for p in wpts) + max(p.y for p in wpts))) if wpts else -0.010
    ry = (0.5 * (max(p.y for p in wpts) - min(p.y for p in wpts)) + 0.006) if wpts else 0.118
    zc = 0.968
    m_lth = bpy.data.materials.get("Mat_P13_WaistBeltLeather") or bpy.data.materials.new("Mat_P13_WaistBeltLeather")
    m_lth.use_nodes = True; ntl = m_lth.node_tree; ntl.nodes.clear()
    ol, bl = ntl.nodes.new("ShaderNodeOutputMaterial"), ntl.nodes.new("ShaderNodeBsdfPrincipled")
    bl.inputs["Base Color"].default_value, bl.inputs["Roughness"].default_value = (0.042, 0.024, 0.014, 1.0), 0.44
    if "Specular IOR Level" in bl.inputs: bl.inputs["Specular IOR Level"].default_value = 0.35
    ntl.links.new(bl.outputs["BSDF"], ol.inputs["Surface"])
    m_bkl = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.get("Mat_P13_BeltBuckle") or bpy.data.materials.new("Mat_P13_BeltBuckle"), "steel", "UV_MAP", "Z", bevel_r=0.0005, oil_coat=0.04, r_range=(0.18, 0.28), aniso=0.45)
    bm, n_s = bmesh.new(), 48
    prof = ((-0.004, -0.017), (0.004, -0.017), (0.005, -0.014), (0.005, 0.014), (0.004, 0.017), (-0.004, 0.017))
    rgs = [[bm.verts.new(((rx + dr) * math.cos(a), yc + (ry + dr) * math.sin(a), zc + dz)) for dr, dz in prof] for i in range(n_s) for a in (2.0 * math.pi * i / n_s,)]
    for i in range(n_s):
        i1 = (i + 1) % n_s
        for k in range(len(prof)):
            k1 = (k + 1) % len(prof)
            f = bm.faces.new((rgs[i][k], rgs[i1][k], rgs[i1][k1], rgs[i][k1])); f.material_index, f.smooth = 0, True
    prev = set(bm.faces); ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, yc - ry - 0.006, zc)) @ Matrix.Diagonal((0.046, 0.009, 0.040, 1.0)))
    bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in prev: f.material_index, f.smooth = 1, True
    bmesh.ops.transform(bm, matrix=sp5.matrix_local.inverted(), verts=bm.verts); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Prop_P13_HeroWaistBelt"); me.materials.append(m_lth); me.materials.append(m_bkl); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Prop_P13_HeroWaistBelt", me); ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", "spine05"
    ob.matrix_parent_inverse = Matrix.Identity(4); col.objects.link(ob); ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
    return ob.name


def _refit_straps_and_relock_left_hand(scene: Any, rig: Any, shirt: Any, hoist_root: Any, b6_seq: list[Any], tf: int) -> int:
    """Refit BVH continuous full-loop straps AFTER V5 Solidify & final Beat 6B arm IK, then re-lock left hand grip & final strap pass."""
    s_frs, refit_cnt = (1260, 1288, 1326, 1350, 1380, tf), 0
    keep_v = {rig, shirt, hoist_root, bpy.data.objects.get("V4_P13_CanvasStrap_L"), bpy.data.objects.get("V4_P13_CanvasStrap_R")}
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep_v and o.type in ("MESH", "CURVES") and not o.hide_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    def _refit_once() -> int:
        by_side: dict[str, list[Any]] = {"L": [], "R": []}; cnt = 0
        for fr in s_frs:
            scene.frame_set(fr); bpy.context.view_layer.update(); bvh_c = FIX._shirt_bvh(shirt)
            h_inv, r_mw = hoist_root.matrix_world.inverted(), rig.matrix_world.copy()
            for side, sgn in (("L", 1.0), ("R", -1.0)):
                by_side[side].append(FIX._sample_strap_rings(shirt, h_inv, r_mw, sgn, cached=bvh_c)[0])
        for side in ("L", "R"):
            st, p_vs = bpy.data.objects.get(f"V4_P13_CanvasStrap_{side}"), by_side[side]
            if st is None or st.type != "MESH" or not st.data.shape_keys or len(p_vs[0]) != len(st.data.vertices): continue
            kbs = st.data.shape_keys.key_blocks
            for idx, v in enumerate(p_vs[0]): st.data.vertices[idx].co = v; kbs["Basis"].data[idx].co = v
            for si, fr in enumerate(s_frs[1:]):
                if (sk := kbs.get(f"Fit_{fr}")) is not None:
                    for idx, v in enumerate(p_vs[si + 1]): sk.data[idx].co = v
            st.data.update(); cnt += 1
        return cnt
    try:
        _refit_once(); pq: dict[str, Quaternion] = {}
        for fr, r_back, (cl_l, cl_r) in b6_seq:
            scene.frame_set(fr); bpy.context.view_layer.update()
            r3 = rig.matrix_world.to_3x3()
            if (s_l := V4UP._eval_strap_grip("L", 16)) is not None:
                gl = s_l + r3 @ Vector((-0.008, -0.010, 0.0))
                V4UP._ik_to_grip(rig, "L", gl, tuple(gl + r3 @ Vector((0.24, 0.22, -0.14))), fr, pq, (cl_l, -1.6, -1.6), (tuple(r3 @ Vector((-0.92, -0.10, 0.32))), tuple(r3 @ Vector((-0.22, 0.96, 0.14)))))
            if not r_back and (s_r := V4UP._eval_strap_grip("R", 16)) is not None:
                gr = s_r + r3 @ Vector((0.008, -0.010, 0.0))
                V4UP._ik_to_grip(rig, "R", gr, tuple(gr + r3 @ Vector((-0.24, 0.22, -0.14))), fr, pq, (cl_r, 1.6, 1.6), (tuple(r3 @ Vector((0.92, -0.10, 0.32))), tuple(r3 @ Vector((0.22, 0.96, 0.14)))))
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
        refit_cnt = _refit_once()
    finally:
        for o, hv in saved_hv: o.hide_viewport = hv
    return refit_cnt


def _add_beat6b_smoke_wisps_and_lights(col: Any, zip_world: tuple[float, float, float], tf: int) -> dict[str, Any]:
    """Add feathered translucent curling backpack smoke wisps + backlit volumetric beam + Beat 6B boot/leg separation rim."""
    zw = Vector(zip_world)
    w_rt = bpy.data.objects.new("V4_P13_PackSmokeWispRoot", None); w_rt.location = zw; w_rt.hide_render = w_rt.hide_viewport = True; col.objects.link(w_rt)
    mat = bpy.data.materials.get("Mat_P13_PackSmokeWisp") or bpy.data.materials.new("Mat_P13_PackSmokeWisp")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, mp, nw, sc, add, nm, wn, bs, tr, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object, sc.operation, add.operation, sc.inputs["Scale"].default_value = w_rt, "SCALE", "ADD", 0.038
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 9.0, 3.5
    nm.inputs["Scale"].default_value, nm.inputs["Detail"].default_value, nm.inputs["Roughness"].default_value = 14.0, 5.5, 0.58
    for fr, zv in ((1266, 0.0), (tf, -1.15)): mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    for fr, wv in ((1264, 0.0), (1288, 0.24), (1326, 0.34), (tf, 0.36)): wn.outputs[0].default_value = wv; wn.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.80, 0.84, 0.90, 1.0), 0.94
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], nw.inputs["Vector"]), (nw.outputs["Color"], sc.inputs[0]), (mp.outputs["Vector"], add.inputs[0]), (sc.outputs["Vector"], add.inputs[1]), (add.outputs["Vector"], nm.inputs["Vector"])): nt.links.new(a, b)
    alf = FIX._mul(nt, FIX._mul(nt, FIX._ni_pow_and_bypass(nt, 2.3, None, out), FIX._mr(nt, nm.outputs["Fac"], 0.32, 0.76)), wn.outputs[0])
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx.inputs[2])
    FIX._ni_pow_and_bypass(nt, 2.3, mx.outputs["Shader"], out)
    wisps = []
    for i, (nm_o, oz, rx, ry, rz, ph) in enumerate((("V4_P13_PackSmokeWisp_A", 0.14, 0.068, 0.060, 0.19, 0.7), ("V4_P13_PackSmokeWisp_B", 0.28, 0.095, 0.080, 0.24, 2.5))):
        wo = FIX._make_plume_mesh(nm_o, oz, rx, ry, rz, 0.34, ph, mat, col, w_rt)
        wo.location = Vector((0.030 + 0.042 * i, 0.01 * i, 0.0)); wo.rotation_euler = Euler((0.0, math.radians(12.0 + 6.0 * i), 0.0), "XYZ")
        for fr, s in ((1266, 0.20), (1326, 1.00), (1380, 1.18), (tf, 1.32)): wo.scale = Vector((s, s, s)); wo.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(wo, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(wo, [(1266, tf)], total_frames=tf); wisps.append(wo.name)

    def _mk_light(nm: str, ltype: str, loc: Vector, tgt: Vector, en: float, vis_win: tuple[int, int], sz: float = 0.45, vol: bool = False) -> bpy.types.Object:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type=ltype); ld.energy = 0.0
        if ltype == "AREA": ld.shape, ld.size = "SQUARE", sz
        else: ld.shadow_soft_size, ld.spot_size, ld.spot_blend = sz, math.radians(48.0), 0.72
        lo = bpy.data.objects.new(nm, ld); lo.location = loc; lo.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_glossy = False
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = vol
        col.objects.link(lo)
        for fr, e in ((1, 0.0), (vis_win[0] - 1, 0.0), (vis_win[0], en), (vis_win[1], en)): ld.energy = e; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); SA.keyframe_visibility(lo, [vis_win], total_frames=tf); return lo

    l_smk = _mk_light("L_P13_PackSmoke_VolumetricBeam", "SPOT", zw + Vector((-0.42, 0.48, 0.34)), zw + Vector((0.06, 0.0, 0.14)), 52.0, (1258, tf), sz=0.08, vol=True)
    l_flr = _mk_light("L_P13_Beat6BFloorRim", "AREA", Vector((-1.15, 2.10, 0.92)), Vector((0.0, 1.56, 0.48)), 20.0, (1237, tf), sz=0.65, vol=False)
    return {"wisps": wisps, "smoke_beam": l_smk.name, "floor_rim": l_flr.name}


def apply_p13_r3_polish(scene: Any, col: Any, C: Any, ctx: dict[str, Any], pack_fx: dict[str, Any], hero_wins: list[tuple[int, int]]) -> dict[str, Any]:
    """Apply all QA-R3 surgical fixes after V5CHAR and before V5KIT lighting lock + PBR hygiene."""
    tf, hero_info, gun_info, lap_info = int(C.TOTAL_FRAMES), ctx["hero"], ctx["gun"], ctx["laptops"]
    hero_flat = {**(hero_info.get("parts") or {}), **hero_info}
    _polish_barrel_and_muzzle(gun_info)
    ch_st = _polish_hero_skin_eyes_hair(hero_flat)
    belt_nm = _tint_cloth_and_add_belt(col, hero_flat, hero_wins, tf)
    rig, shirt = hero_flat.get("rig"), hero_flat.get("shirt")
    hoist_root = lap_info.get("hoist_pack_root") or bpy.data.objects.get("P13_HoistPack_Root")
    refit = _refit_straps_and_relock_left_hand(scene, rig, shirt, hoist_root, pack_fx.get("b6_seq") or [], tf) if (rig and shirt and hoist_root) else 0
    smk_st = _add_beat6b_smoke_wisps_and_lights(col, pack_fx["zip_world"], tf)
    return {"char": ch_st, "belt": belt_nm, "straps_refit": refit, **smk_st}
