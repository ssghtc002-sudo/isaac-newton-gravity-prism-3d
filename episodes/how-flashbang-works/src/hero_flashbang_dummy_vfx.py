"""hero_flashbang_dummy_vfx.py — Rigify .mhclo BDU Dummy, Comedic Drop, Vent Jets, 175dB Waves & Sparks (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import flashbang_contract as C
import studio_animation as SA
import studio_rig_ik as RIK

ACTOR_BLENDKIT_ID = "a748124d-1a85-41f8-859f-77b2f457ac05"
_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v


def _bm_to_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update(); obj = bpy.data.objects.new(name, me); obj.visible_shadow = bool(shadow)
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj


def _purge_widgets_and_fk_legs(arm: Any) -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True); removed += 1
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in ("thigh", "shin", "foot", "toe")):
                try: ad.drivers.remove(drv)
                except Exception: pass
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in ("thigh", "shin", "foot", "leg", "toe")):
            if "IK_FK" in pb.keys(): pb["IK_FK"] = 1.0
            if "IK_Stretch" in pb.keys(): pb["IK_Stretch"] = 0.0
            for con in pb.constraints:
                sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
                if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn): con.influence, con.mute = 0.0, True
                elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn): con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any, normal_inflate_m: float = 0.0, radial_head_offset_m: float = 0.0, shadow: bool = True, delete_out: set[int] | None = None) -> Any:
    """Pure-Python zero-addon `.mhclo` fitter with exact Rigify vertex-weight transfer & `delete_verts` parsing."""
    obj_file, scales, mappings, in_v, in_del = "", {}, [], False, False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"): continue
        toks = s.split()
        if in_del:
            if delete_out is not None:
                i_t = 0
                while i_t < len(toks):
                    if i_t + 2 < len(toks) and toks[i_t + 1] == "-" and toks[i_t].isdigit() and toks[i_t + 2].isdigit():
                        delete_out.update(range(int(toks[i_t]), int(toks[i_t + 2]) + 1)); i_t += 3
                    elif toks[i_t].isdigit():
                        delete_out.add(int(toks[i_t])); i_t += 1
                    else:
                        i_t += 1
            continue
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4: scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): in_del = True
        elif len(toks) == 1: mappings.append((int(toks[0]),))
        elif len(toks) >= 9: mappings.append((int(toks[0]), int(toks[1]), int(toks[2]), float(toks[3]), float(toks[4]), float(toks[5]), float(toks[6]), float(toks[7]), float(toks[8])))
    raw_verts, uvs, faces = [], [], []
    for raw in (mhclo_path.parent / obj_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if s.startswith("v "): p = s.split(); raw_verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif s.startswith("vt "): p = s.split(); uvs.append((float(p[1]), float(p[2])))
        elif s.startswith("f "):
            face = [(int(t[0]) - 1, int(t[1]) - 1 if (len(t) > 1 and t[1]) else -1) for t in (tok.split("/") for tok in s.split()[1:])]
            if len(face) >= 3: faces.append(face)
    base_vs, n_base = body_obj.data.vertices, len(body_obj.data.vertices)
    def _sc(k: str, ax: int) -> float:
        if k in scales:
            va, vb, ref = scales[k]
            if va < n_base and vb < n_base and abs(ref) > 1e-6: return abs(base_vs[vb].co[ax] - base_vs[va].co[ax]) / abs(ref)
        return 0.104
    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted: list[Vector] = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: p = base_vs[m[0]].co.copy()
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base: p = base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy))
        else: p = Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy))
        if radial_head_offset_m > 0.0 and p.z > 1.640:
            ctr = Vector((0.0, 0.016, 1.705)); rel = p - ctr
            if rel.length > 1e-4:
                u = C.smoothstep(1.645, 1.710, p.z)
                p = p + rel.normalized() * (radial_head_offset_m * (0.35 + 0.65 * u))
        fitted.append(p)
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_l, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_l.data) and 0 <= ti < len(uvs): uv_l.data[li].uv = uvs[ti]
                li += 1
    for poly in me.polygons: poly.use_smooth = True
    me.update()
    if normal_inflate_m != 0.0:
        for v in me.vertices: v.co = v.co + v.normal * normal_inflate_m
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum = sum(w for _, w in refs) or 1.0; acc: dict[str, float] = {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete", "Mask_")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
    import flashbang_char_mats as CM

    kept: list[Any] = []
    drop_keys = ("suit", "afro", "hair", "dread", "wig", "shoes04", "mustache", "beard", "stubble", "goatee", "facial")
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in drop_keys):
            md = obj.data if obj.type == "MESH" else None; bpy.data.objects.remove(obj, do_unlink=True)
            if md is not None and md.users == 0: bpy.data.meshes.remove(md)
        else: kept.append(obj)
    if body_obj is not None and body_obj.type == "MESH":
        for mod in list(body_obj.modifiers):
            if mod.type == "MASK" and ("suit" in mod.name.lower() or "shoes" in mod.name.lower()): body_obj.modifiers.remove(mod)
        while len(body_obj.data.materials) > 1: body_obj.data.materials.pop()
        for p in body_obj.data.polygons: p.material_index = 0
        body_obj.data.update()
        CM.grade_matte_skin_mat(body_obj)
        RIK.apply_underclothes_shrink(body_obj, strength=-0.018)
        uc_vg = body_obj.vertex_groups.get("UnderClothes_Shrink")
        if uc_vg is not None:
            head_neck_idx = [v.index for v in body_obj.data.vertices if v.co.z > 1.48]
            if head_neck_idx:
                uc_vg.remove(head_neck_idx)
        ss_b = body_obj.modifiers.get("Subsurf") or body_obj.modifiers.new("Subsurf", "SUBSURF")
        ss_b.levels, ss_b.render_levels = 2, 2
    eye_r_info: tuple[float, float, float, float] | None = None
    for obj in kept:
        low = obj.name.lower()
        if "lash" in low:
            obj.visible_shadow = False; CM.rebuild_dark_lash_brow_mat(obj, (0.012, 0.009, 0.007, 1.0), is_brow=False)
        elif "brow" in low:
            obj.visible_shadow = False
            for v in obj.data.vertices: v.co.y -= 0.0007
            obj.data.update(); CM.rebuild_dark_lash_brow_mat(obj, (0.010, 0.007, 0.005, 1.0), is_brow=True)
        elif "teeth" in low:
            obj.data.update(); CM.grade_mat_hsv(obj, 0.42, 0.34, 0.52, 0.18)
        elif "tongue" in low:
            for v in obj.data.vertices: v.co.y += 0.0038; v.co.z -= 0.0022
            obj.data.update(); CM.grade_mat_hsv(obj, -1.0, 0.1, 0.28, 0.12)
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005); cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            for v in me.vertices:
                ec = Vector((abs(cx) if v.co.x >= 0.0 else -abs(cx), cy, cz)) if dual else Vector((cx, cy, cz))
                v.co = ec + (v.co - ec) * 1.105 + Vector((0.0, -0.0018, 0.0))
            me.update()
            if body_obj is not None and eye_r_info is None:
                xf_eb = body_obj.matrix_world.inverted() @ obj.matrix_world
                mw_e = obj.matrix_world
                w_pts = [mw_e @ v.co for v in me.vertices]
                w_cx = sum(p.x for p in w_pts) / max(1, len(w_pts))
                if dual or w_cx < 0.0:
                    bl_vs = [xf_eb @ v.co for v in me.vertices if (not dual or (mw_e @ v.co).x < 0.0)]
                    if bl_vs:
                        ec_bl = sum(bl_vs, Vector((0.0, 0.0, 0.0))) / float(len(bl_vs))
                        r_eye = max(0.0120, max((p - ec_bl).length for p in bl_vs))
                        eye_r_info = (float(ec_bl.x), float(ec_bl.y), float(ec_bl.z), float(r_eye))
            m_ir, m_sc = CM.build_eye_mats(obj.name, cx, cy - 0.0018, cz, 0.0058, dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
            ss_e = obj.modifiers.get("Subsurf") or obj.modifiers.new("Subsurf", "SUBSURF")
            ss_e.levels, ss_e.render_levels = 1, 2
    return kept, eye_r_info


def _build_tear_meniscus(body_obj: Any, arm: Any, col: Any, mat: Any, eye_r_info: tuple[float, float, float, float] | None = None) -> list[Any]:
    """Pure crystal-clear 0.35mm lower-lid tear meniscus (tucked inside X=350..690) + deeply recessed wet crimson-pink caruncle (ZERO ConjunctivaSeal overlap!)."""
    _ = mat
    h_bn = next((b.name for b in arm.data.bones if b.name in ("DEF-spine.006", "ORG-spine.006", "head")), "DEF-spine.006")
    ex, ey, ez, _ = eye_r_info if eye_r_info is not None else (-0.0303, -0.1315, 1.7034, 0.0160)

    def _bind_head(o: Any) -> Any:
        o.matrix_parent_inverse, o.matrix_local = body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
        vg = o.vertex_groups.new(name=h_bn); vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        o.modifiers.new("Armature", "ARMATURE").object = arm
        SA.keyframe_visibility(o, [(1034, 1110)], total_frames=C.TOTAL_FRAMES)
        return o

    # Pure crystal-clear water shader: MixShader(Transparent, Glossy Rough=0.02, Fresnel IOR=1.333) + shadow_bypass (ZERO milky body!)
    m_w = bpy.data.materials.new("Mat_FB_TearWater"); m_w.use_nodes = True; ntw = m_w.node_tree; ntw.nodes.clear()
    ow, trw, glw, frw, mlw, lpw, mx1, mx2 = (ntw.nodes.new(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel",
        "ShaderNodeMath", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader",
    ))
    trw.inputs["Color"].default_value, glw.inputs["Color"].default_value, glw.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), 0.02
    frw.inputs["IOR"].default_value, mlw.operation, mlw.inputs[1].default_value, mlw.use_clamp = 1.333, "MULTIPLY", 0.72, True
    for a, b in (
        (frw.outputs["Fac"], mlw.inputs[0]), (mlw.outputs[0], mx1.inputs["Fac"]),
        (trw.outputs["BSDF"], mx1.inputs[1]), (glw.outputs["BSDF"], mx1.inputs[2]),
        (lpw.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (trw.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], ow.inputs["Surface"]),
    ):
        ntw.links.new(a, b)

    # Short 0.35mm tear meniscus tucked strictly INSIDE lower lid-to-sclera crease (X=385..685, ZERO outer corner protrusion!)
    bm, n_u, n_v, r = bmesh.new(), 28, 12, 0.00035
    pts = [
        Vector((
            ex - 0.0068 + 0.0138 * (i / n_u),
            ey - 0.0074 - 0.0044 * math.sin(math.pi * (i / n_u)),
            ez - 0.0031 - 0.0003 * math.sin(math.pi * (i / n_u)),
        ))
        for i in range(n_u + 1)
    ]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(n_u, i + 1)] - pts[max(0, i - 1)]).normalized()
        u_v = t.cross(Vector((0.0, 0.0, 1.0))).normalized(); v_v = t.cross(u_v).normalized()
        rt = r * (0.35 + 0.65 * math.sin(math.pi * (i / n_u)))
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / n_v) + v_v * math.sin(2.0 * math.pi * k / n_v)) * rt) for k in range(n_v)])
    for i in range(n_u):
        for k in range(n_v): nk = (k + 1) % n_v; bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    tear_o = _bind_head(_bm_to_obj("Dummy_EyeR_TearMeniscus", bm, m_w, col, parent=arm, shadow=False))

    # Deeply recessed (+Y inside medial socket behind lid skin) organic wet crimson-pink mucosal caruncle
    m_car = bpy.data.materials.new("Mat_FB_EyeCaruncle"); m_car.use_nodes = True; nt = m_car.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, (("Base Color", (0.34, 0.08, 0.075, 1.0)), ("Roughness", 0.14), ("Specular IOR Level", 0.42), ("Coat Weight", 1.0), ("Coat Roughness", 0.04), ("Subsurface Weight", 0.45), ("Subsurface Scale", 0.0012), ("Subsurface Radius", (1.0, 0.28, 0.22)), ("Emission Strength", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm_c = bmesh.new()
    bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.00135)
    for v in bm_c.verts:
        lobe = 1.0 + 0.14 * math.sin(v.co.x * 2600.0 + v.co.z * 2100.0) + 0.10 * math.cos(v.co.z * 3400.0)
        v.co = Vector((ex + 0.0094 + v.co.x * 1.05 * lobe, ey - 0.0034 + v.co.y * 0.72 * lobe, ez - 0.0007 + v.co.z * 0.82 * lobe))
    car_o = _bind_head(_bm_to_obj("Dummy_EyeR_Caruncle", bm_c, m_car, col, parent=arm, shadow=False))
    return [tear_o, car_o]


def _mask_covered_body_verts(body_obj: Any, del_indices: set[int]) -> int:
    """Apply MASK modifier hiding covered torso/pelvis/legs (`delete_verts` + safe torso/shin box), preserving head/neck/hands."""
    if body_obj is None or body_obj.type != "MESH": return 0
    vs, n_v = body_obj.data.vertices, len(body_obj.data.vertices)
    safe_idx = sorted(set(
        [vi for vi in del_indices if 0 <= vi < n_v and vs[vi].co.z < 1.48 and abs(vs[vi].co.x) < 0.52]
        + [v.index for v in vs if 0.10 < v.co.z < 1.38 and abs(v.co.x) < 0.26]
    ))
    if not safe_idx: return 0
    vg = body_obj.vertex_groups.get("Mask_CoveredBDU") or body_obj.vertex_groups.new(name="Mask_CoveredBDU")
    vg.add(safe_idx, 1.0, "REPLACE")
    mod = body_obj.modifiers.get("Mask_CoveredBDU") or body_obj.modifiers.new("Mask_CoveredBDU", "MASK")
    mod.vertex_group, mod.invert_vertex_group = vg.name, True
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
    if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx: body_obj.modifiers.move(cur_idx, arm_idx)
    return len(safe_idx)


def build_hero_flashbang_dummy_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Rigify BDU soldier (matte pore skin, dark lashes/brows, dark OD helmet, tactical chest rig, sculpted boots) + VFX."""
    import flashbang_char_hair as HHAIR
    import flashbang_tactical_gear as TGEAR
    import hero_flashbang_acting as HACT
    import hero_flashbang_vfx as HVFX

    pivot_root = local_roots.get("dummy") or bpy.data.objects.new("Dummy_Pivot_Root", None)
    if pivot_root.name not in col.objects: col.objects.link(pivot_root)
    pivot_root.location, pivot_root.rotation_mode, pivot_root.hide_render, pivot_root.hide_viewport = C.DUMMY_STAND_POS, "XYZ", False, False
    actor_root = cc0.load_blendkit_model(ACTOR_BLENDKIT_ID, root_name="Dummy_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.location, actor_root.rotation_euler = pivot_root, (0.0, 0.0, 0.0), Euler((0.0, 0.0, 0.0), "XYZ"); bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None: raise RuntimeError("Blendkit Rigify actor import produced no armature!")
    purged, body_obj = _purge_widgets_and_fk_legs(arm), next((o for o in meshes if o.name.lower() == "human"), None)
    meshes, eye_r_info = _grade_skin_eyes_and_shrink(meshes, body_obj)
    hair_3d = HHAIR.build_3d_brows_and_lashes(meshes, body_obj, arm, col)
    meshes = [m for m in meshes if "brow" not in m.name.lower() and "lash" not in m.name.lower()] + hair_3d
    HACT.animate_eye_bleach_sheen(meshes)
    del_verts: set[int] = set()
    jacket = _load_mhclo_garment(_MHCLO_DIR / "jacket_tactical" / "elvs_emt_uniform_jacket_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_BDUJacket", mats["bdu_fabric"], normal_inflate_m=0.0022, delete_out=del_verts)
    pants = _load_mhclo_garment(_MHCLO_DIR / "pants_tactical" / "elvs_emt_uniform_pants_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_BDUPants", mats["bdu_fabric"], normal_inflate_m=0.0022, delete_out=del_verts)
    for g_obj in (jacket, pants):
        cs = g_obj.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH"); cs.iterations = 6
        ss = g_obj.modifiers.new("Subsurf", "SUBSURF"); ss.levels, ss.render_levels = 1, 1
    boots = _load_mhclo_garment(_MHCLO_DIR / "boots_combat" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_CombatBoots", mats["boot_leather"], normal_inflate_m=0.0025, delete_out=del_verts)
    boot_hw = TGEAR.upgrade_tactical_combat_boots(boots, body_obj, arm, col, pants_obj=pants)
    helmet_objs = TGEAR.equip_tactical_helmet(arm, col)
    rig_objs = TGEAR.build_tactical_chest_rig(arm, col, jacket_obj=jacket, body_obj=body_obj)
    tear = _build_tear_meniscus(body_obj, arm, col, mats["cornea_glass"], eye_r_info=eye_r_info)
    n_masked = _mask_covered_body_verts(body_obj, del_verts)
    garments = [jacket, pants, boots, *([boot_hw] if boot_hw else []), *helmet_objs, *rig_objs]
    meshes.extend([o for o in garments if o not in helmet_objs and o not in rig_objs])
    dz_fix = HACT.animate_character_acting(arm, pivot_root, [boots, boot_hw, pants])
    char_vis = [(1, 1110), (1315, 1430), (1651, C.TOTAL_FRAMES)]
    for m in meshes: SA.keyframe_visibility(m, char_vis, total_frames=C.TOTAL_FRAMES)
    vfx = HVFX.build_vent_jets_waves_sparks(col, mats)
    print(f"[Dummy+VFX] Built Rigify BDU soldier + 3D brows/lashes ({len(hair_3d)}) + OD helmet ({len(helmet_objs)}) + chest rig ({len(rig_objs)}) + sculpted boots (masked {n_masked}, purged {purged} WGTs, ground_dz={dz_fix:+.3f}m).", flush=True)
    return {"pivot_root": pivot_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": jacket, "pants": pants, "boots": boots, "boot_hw": boot_hw, "helmet": helmet_objs, "rig": rig_objs, "tear": tear, "hair_3d": hair_3d, "garments": garments, "meshes": meshes, "vfx": vfx}
