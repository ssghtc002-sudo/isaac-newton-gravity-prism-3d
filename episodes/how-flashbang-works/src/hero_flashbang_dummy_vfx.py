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


def _load_mhclo_garment(mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any, normal_inflate_m: float = 0.0, tuck_crown: bool = False, shadow: bool = True, delete_out: set[int] | None = None) -> Any:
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
        if tuck_crown and p.z > 1.718:
            u = min(1.0, (p.z - 1.718) / 0.12); ctr = Vector((0.0, -0.028, 1.710)); rel = p - ctr
            p = ctr + Vector((rel.x * (1.0 - 0.12 * u), rel.y * (1.0 - 0.10 * u), rel.z * (1.0 - 0.14 * u)))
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
    drop_keys = ("suit", "afro", "hair", "dread", "wig", "shoes04", "mustache", "beard", "stubble", "goatee", "facial", "tongue")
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
        if body_obj.material_slots and body_obj.material_slots[0].material:
            mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
            nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.16, 0.495, 1.16, 0.84
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                _set_bsdf(bsdf, (("Roughness", 0.46), ("Specular IOR Level", 0.38), ("Coat Weight", 0.0), ("Subsurface Weight", 0.22), ("Subsurface Scale", 0.0045), ("Subsurface Radius", (1.0, 0.35, 0.20))))
                tc_p, ns_p, bp_p = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
                ns_p.inputs["Scale"].default_value, ns_p.inputs["Detail"].default_value = 480.0, 6.0
                bp_p.inputs["Strength"].default_value, bp_p.inputs["Distance"].default_value = 0.045, 0.00014
                nt.links.new(tc_p.outputs["Object"], ns_p.inputs["Vector"]); nt.links.new(ns_p.outputs["Fac"], bp_p.inputs["Height"]); nt.links.new(bp_p.outputs["Normal"], bsdf.inputs["Normal"])
        RIK.apply_underclothes_shrink(body_obj, strength=-0.018)
        # P0 FIX: Strictly exclude ALL head/neck/inner-mouth verts (z > 1.48) from UnderClothes_Shrink!
        uc_vg = body_obj.vertex_groups.get("UnderClothes_Shrink")
        if uc_vg is not None:
            head_neck_idx = [v.index for v in body_obj.data.vertices if v.co.z > 1.48]
            if head_neck_idx:
                uc_vg.remove(head_neck_idx)
    for obj in kept:
        low = obj.name.lower()
        if "eyelash" in low:
            obj.visible_shadow = False; CM.grade_dark_hair_mat(obj, (0.006, 0.004, 0.003, 1.0), 0.82, 0.05)
        elif "eyebrow" in low:
            obj.visible_shadow = False; CM.grade_dark_hair_mat(obj, (0.009, 0.0055, 0.0035, 1.0), 0.84, 0.05)
        elif "teeth" in low:
            # P0 FIX: Recess upper/lower teeth & gums +4mm deeper into mouth (+Y) so zero interior pokes past lip/nostril!
            for v in obj.data.vertices:
                v.co.y += 0.004
            obj.data.update()
            CM.grade_mat_hsv(obj, 0.42, 0.34, 0.52, 0.18)
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005); cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = CM.build_eye_mats(obj.name, cx, cy, cz, 0.0058, dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
    return kept


def _build_tear_meniscus(body_obj: Any, arm: Any, col: Any, mat: Any) -> Any:
    """0.8mm glossy lower-lid tear meniscus bead along right eye lower lid margin (bound to head bone)."""
    bm, n_u, n_v, r = bmesh.new(), 24, 8, 0.00040
    pts = [Vector((-0.0415 + 0.0230 * (i / n_u), -0.0218 - 0.0022 * math.sin(math.pi * i / n_u), 1.6980 - 0.0016 * math.sin(math.pi * i / n_u))) for i in range(n_u + 1)]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(n_u, i + 1)] - pts[max(0, i - 1)]).normalized()
        u_v = t.cross(Vector((0.0, 0.0, 1.0))).normalized(); v_v = t.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / n_v) + v_v * math.sin(2.0 * math.pi * k / n_v)) * r) for k in range(n_v)])
    for i in range(n_u):
        for k in range(n_v): nk = (k + 1) % n_v; bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    obj = _bm_to_obj("Dummy_EyeR_TearMeniscus", bm, mat, col, parent=arm, shadow=False)
    obj.matrix_parent_inverse, obj.matrix_local = body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    h_bn = next((b.name for b in arm.data.bones if b.name in ("DEF-spine.006", "ORG-spine.006", "head")), "DEF-spine.006")
    vg = obj.vertex_groups.new(name=h_bn); vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    SA.keyframe_visibility(obj, [(1034, 1110)], total_frames=C.TOTAL_FRAMES)
    return obj


def _mask_covered_body_verts(body_obj: Any, del_indices: set[int]) -> int:
    """Apply MASK modifier hiding covered torso/pelvis/legs (`delete_verts` + safe torso box), preserving head/neck/hands."""
    if body_obj is None or body_obj.type != "MESH": return 0
    vs, n_v = body_obj.data.vertices, len(body_obj.data.vertices)
    safe_idx = sorted(set(
        [vi for vi in del_indices if 0 <= vi < n_v and vs[vi].co.z < 1.48 and abs(vs[vi].co.x) < 0.52]
        + [v.index for v in vs if 0.78 < v.co.z < 1.38 and abs(v.co.x) < 0.22]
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
    """Assemble Rigify BDU character (expressive emotions + eye/ear impact visibility + grounded drop) + VFX."""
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
    meshes = _grade_skin_eyes_and_shrink(meshes, body_obj)
    HACT.animate_eye_bleach_sheen(meshes)
    del_verts: set[int] = set()
    jacket = _load_mhclo_garment(_MHCLO_DIR / "jacket_tactical" / "elvs_emt_uniform_jacket_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_BDUJacket", mats["bdu_fabric"], normal_inflate_m=0.0060, delete_out=del_verts)
    pants = _load_mhclo_garment(_MHCLO_DIR / "pants_tactical" / "elvs_emt_uniform_pants_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_BDUPants", mats["bdu_fabric"], normal_inflate_m=0.0030, delete_out=del_verts)
    for g_obj in (jacket, pants):
        cs = g_obj.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH"); cs.iterations = 6
        ss = g_obj.modifiers.new("Subsurf", "SUBSURF"); ss.levels, ss.render_levels = 1, 1
    boots = _load_mhclo_garment(_MHCLO_DIR / "boots_combat" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_CombatBoots", mats["boot_leather"], normal_inflate_m=0.0025, delete_out=del_verts)
    import flashbang_char_mats as CM
    hair = _load_mhclo_garment(_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Dummy_MHCLO_ShortHair", CM.build_short_hair_mat(_MHCLO_DIR), tuck_crown=True, shadow=False)
    ss_h = hair.modifiers.new("Subsurf", "SUBSURF"); ss_h.levels, ss_h.render_levels = 1, 2
    tear = _build_tear_meniscus(body_obj, arm, col, mats["cornea_glass"])
    n_masked = _mask_covered_body_verts(body_obj, del_verts)
    garments = [jacket, pants, boots, hair]; meshes.extend(garments)
    dz_fix = HACT.animate_character_acting(arm, pivot_root, [jacket, pants, boots, body_obj])
    char_vis = [(1, 1110), (1315, 1430), (1651, C.TOTAL_FRAMES)]
    for m in meshes: SA.keyframe_visibility(m, char_vis, total_frames=C.TOTAL_FRAMES)
    vfx = HVFX.build_vent_jets_waves_sparks(col, mats)
    print(f"[Dummy+VFX] Built expressive Rigify BDU character ({len(meshes)} meshes, masked {n_masked}, purged {purged} WGTs, mat_dz={dz_fix:+.3f}m) + VFX.", flush=True)
    return {"pivot_root": pivot_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "jacket": jacket, "pants": pants, "boots": boots, "hair": hair, "tear": tear, "garments": garments, "meshes": meshes, "vfx": vfx}
