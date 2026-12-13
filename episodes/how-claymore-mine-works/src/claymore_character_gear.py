"""claymore_character_gear.py — Tactical .mhclo Uniform, Micro-Ribbed Gloves, Forward Helmet & Skin (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import cc0_assets as cc0
import studio_rig_ik as RIK

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
MHCLO_DIR = ASSETS_DIR / "mhclo"
_DARK_SHEEN = (0.04, 0.05, 0.04, 1.0)


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def _load_img(nt: Any, path: Path, vec: Any, nc: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if nc else "sRGB"; tex.image = img
    nt.links.new(vec, tex.inputs["Vector"]); return tex

def _fetch_fabric_pbr() -> dict[str, Path]:
    for src, aid in (("ambientcg", "Fabric031"), ("polyhaven", "denim_fabric_06"), ("polyhaven", "rough_linen")):
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}

def make_fabric_mat(name: str, base_rgb: tuple[float, float, float, float], dark_rgb: tuple[float, float, float, float], rough: float, sheen_w: float = 0.24) -> Any:
    """Real 2K woven ripstop/canvas PBR (`Fabric031`/`denim_fabric_06`) + woodland camo mottling & crevice AO."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    mp.inputs["Scale"].default_value = (16.0, 16.0, 16.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    cm, mr, mx_c, ao, mx_ao = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix"))
    cm.inputs["Scale"].default_value, cm.inputs["Detail"].default_value, cm.inputs["Distortion"].default_value = 7.2, 4.0, 0.85
    mr.interpolation_type, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "SMOOTHSTEP", 0.40, 0.60
    mx_c.data_type, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", dark_rgb, base_rgb
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.06
    mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", 0.55
    nt.links.new(tc.outputs["Object"], cm.inputs["Vector"]); nt.links.new(cm.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], mx_c.inputs[0])
    maps, base_in, norm_in = _fetch_fabric_pbr(), mx_c.outputs[2], None
    if "albedo" in maps:
        ta, hsv, mx_p = _load_img(nt, maps["albedo"], mp.outputs["Vector"], False), nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.08, 1.12
        mx_p.data_type, mx_p.blend_type, mx_p.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(ta.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], mx_p.inputs[6]); nt.links.new(mx_c.outputs[2], mx_p.inputs[7]); base_in = mx_p.outputs[2]
    nt.links.new(base_in, mx_ao.inputs[6]); nt.links.new(ao.outputs["Color"], mx_ao.inputs[7]); nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    if "roughness" in maps:
        tr, rmr = _load_img(nt, maps["roughness"], mp.outputs["Vector"], True), nt.nodes.new("ShaderNodeMapRange")
        rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value = True, 0.15, 0.85
        rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = max(0.74, rough - 0.10), min(0.96, rough + 0.04)
        nt.links.new(tr.outputs["Color"], rmr.inputs["Value"]); nt.links.new(rmr.outputs["Result"], bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = rough
    if "normal" in maps:
        tn, nm = _load_img(nt, maps["normal"], mp.outputs["Vector"], True), nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", 0.65; nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_in = nm.outputs["Normal"]
    brk, bp = nt.nodes.new("ShaderNodeTexBrick"), nt.nodes.new("ShaderNodeBump")
    brk.offset, brk.squash, brk.inputs["Scale"].default_value, brk.inputs["Mortar Size"].default_value = 0.0, 1.0, 145.0, 0.05
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.12, 0.00035
    nt.links.new(tc.outputs["UV"], brk.inputs["Vector"]); nt.links.new(brk.outputs["Fac"], bp.inputs["Height"])
    if norm_in is not None: nt.links.new(norm_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.12), ("Specular Tint", (0.12, 0.14, 0.11, 1.0)), ("Sheen Weight", sheen_w), ("Sheen Roughness", 0.78), ("Sheen Tint", _DARK_SHEEN), ("Coat Weight", 0.0)))
    return mat

def make_leather_mat(name: str, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float], rough: float, vor_sc: float = 420.0, ribbed: bool = False) -> Any:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    vor, ns, mx, bp = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "F1", vor_sc, 130.0, 6.0
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", col_a, col_b
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = (0.48 if ribbed else 0.34), 0.00075
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    if ribbed:
        wv, mx_h = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeMix")
        wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, mx_h.data_type, mx_h.inputs[0].default_value = "BANDS", "Y", 280.0, "FLOAT", 0.45
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], mx_h.inputs[2]); nt.links.new(wv.outputs["Fac"], mx_h.inputs[3]); nt.links.new(mx_h.outputs[0], bp.inputs["Height"])
    else: nt.links.new(vor.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _set_bsdf(bsdf, (("Roughness", rough), ("Metallic", 0.0), ("Specular IOR Level", 0.22), ("Specular Tint", (0.14, 0.15, 0.13, 1.0)), ("Sheen Weight", 0.06), ("Sheen Tint", _DARK_SHEEN), ("Coat Weight", 0.0)))
    return mat


def load_mhclo_garment(mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any, normal_inflate_m: float = 0.0) -> Any:
    """Pure-Python zero-addon `.mhclo` fitter with exact Rigify vertex-weight transfer."""
    obj_file, scales, mappings, in_v = "", {}, [], False
    for raw in mhclo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"): continue
        toks = s.split()
        if not in_v:
            if toks[0] == "obj_file" and len(toks) >= 2: obj_file = toks[1]
            elif toks[0] in ("x_scale", "y_scale", "z_scale") and len(toks) >= 4: scales[toks[0]] = (int(toks[1]), int(toks[2]), float(toks[3]))
            elif toks[0] == "verts": in_v = True
        elif s.startswith("delete_verts"): break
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
    _sc = lambda k, ax: (abs(base_vs[scales[k][1]].co[ax] - base_vs[scales[k][0]].co[ax]) / abs(scales[k][2])) if (k in scales and scales[k][0] < n_base and scales[k][1] < n_base and abs(scales[k][2]) > 1e-6) else 0.104
    sx, sy, sz = _sc("x_scale", 0), _sc("y_scale", 2), _sc("z_scale", 1)
    fitted = []
    for i, rv in enumerate(raw_verts):
        m = mappings[i] if i < len(mappings) else ()
        if len(m) == 1 and m[0] < n_base: fitted.append(base_vs[m[0]].co.copy())
        elif len(m) == 9 and max(m[0], m[1], m[2]) < n_base: fitted.append(base_vs[m[0]].co * m[3] + base_vs[m[1]].co * m[4] + base_vs[m[2]].co * m[5] + Vector((m[6] * sx, -m[8] * sz, m[7] * sy)))
        else: fitted.append(Vector((rv[0] * sx, -rv[2] * sz, rv[1] * sy)))
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat)
    me.from_pydata([tuple(p) for p in fitted], [], [[vi for vi, _ in f] for f in faces])
    if uvs:
        uv_l, li = me.uv_layers.new(name="UVMap"), 0
        for f in faces:
            for _, ti in f:
                if li < len(uv_l.data) and 0 <= ti < len(uvs): uv_l.data[li].uv = uvs[ti]
                li += 1
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    if normal_inflate_m != 0.0:
        for v in me.vertices: v.co = v.co + v.normal * normal_inflate_m
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum, acc = sum(w for _, w in refs) or 1.0, {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def cinch_and_retract_jacket_cuffs(jacket_obj: Any, arm: Any) -> None:
    """Retract right BDU cuff >=22mm behind glove wrist, flare neatly outside gauntlet & strip hand weights."""
    if jacket_obj is None or jacket_obj.type != "MESH": return
    me, vgs = jacket_obj.data, {vg.index: vg.name.lower() for vg in jacket_obj.vertex_groups}
    for side in ("r", "l"):
        fa = arm.data.bones.get(f"DEF-forearm.{side.upper()}.001") or arm.data.bones.get(f"forearm_fk.{side.upper()}")
        if fa is None or (fa.tail_local - fa.head_local).length < 1e-4: continue
        p0, ax = fa.head_local.copy(), (fa.tail_local - fa.head_local)
        blen, u_dir = ax.length, ax.normalized()
        cuff_max = blen - (0.022 if side == "r" else 0.018)
        fa_vg = jacket_obj.vertex_groups.get(f"DEF-forearm.{side.upper()}.001")
        hand_vgs = [vg for vg in jacket_obj.vertex_groups if (f"hand.{side}" in vg.name.lower() or f"palm" in vg.name.lower())]
        arm_vs = [v for v in me.vertices if sum(g.weight for g in v.groups if (f"hand.{side}" in vgs.get(g.group, "") or f"forearm.{side}.001" in vgs.get(g.group, ""))) >= 0.15]
        max_proj = max(((v.co - p0).dot(u_dir) for v in arm_vs), default=blen)
        span_in = max(0.025, max_proj - blen * 0.25)
        span_out = max(0.020, cuff_max - blen * 0.25)
        for v in arm_vs:
            proj = (v.co - p0).dot(u_dir)
            if proj > blen * 0.25:
                t = min(1.0, (proj - blen * 0.25) / span_in)
                new_p = blen * 0.25 + t * span_out
                rad = v.co - (p0 + u_dir * proj)
                r_len = rad.length
                scale_r = (0.044 / r_len) if (0.001 < r_len < 0.044) else (min(1.0, 0.052 / r_len) if r_len > 0.052 else 1.0)
                v.co = p0 + u_dir * new_p + rad * scale_r
            hw = sum(g.weight for g in v.groups if any(h.index == g.group for h in hand_vgs))
            if hw > 0.001 and fa_vg is not None:
                for hv in hand_vgs: hv.remove([v.index])
                fa_vg.add([v.index], hw, "ADD")
    me.update()


def build_fitted_tactical_gloves(body_obj: Any, arm: Any, col: Any, glove_mat: Any) -> Any:
    """Extract anatomical hand + 8.8cm tapered gauntlet tucked cleanly inside retracted BDU sleeve cuff."""
    hand_toks = ("hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky")
    vg_map = {vg.index: vg.name for vg in body_obj.vertex_groups}
    hand_g = {vg.index for vg in body_obj.vertex_groups if any(t in vg.name.lower() for t in hand_toks)}
    fa_info: dict[str, tuple[Vector, Vector, float, set[int]]] = {}
    for side in ("L", "R"):
        fa = arm.data.bones.get(f"DEF-forearm.{side}.001")
        if fa is not None and (fa.tail_local - fa.head_local).length > 1e-4:
            ax = fa.tail_local - fa.head_local
            fa_info[side] = (fa.head_local.copy(), ax.normalized(), ax.length, {vg.index for vg in body_obj.vertex_groups if f"forearm.{side.lower()}" in vg.name.lower()})
    me_src, hand_vs = body_obj.data, set()
    for v in me_src.vertices:
        if sum(g.weight for g in v.groups if g.group in hand_g) >= 0.05: hand_vs.add(v.index); continue
        for p0, u_dir, blen, gset in fa_info.values():
            if sum(g.weight for g in v.groups if g.group in gset) >= 0.15 and (v.co - p0).dot(u_dir) >= blen - 0.088: hand_vs.add(v.index); break
    old_to_new, new_verts, new_faces = {}, [], []
    for p in me_src.polygons:
        if not all(vi in hand_vs for vi in p.vertices): continue
        f_idx = []
        for vi in p.vertices:
            if vi not in old_to_new: v = me_src.vertices[vi]; old_to_new[vi] = len(new_verts); new_verts.append(tuple(v.co + v.normal * 0.0028))
            f_idx.append(old_to_new[vi])
        new_faces.append(f_idx)
    me = bpy.data.meshes.new("Soldier_TacticalGloves_Mesh"); me.materials.append(glove_mat); me.from_pydata(new_verts, [], new_faces)
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts:
        side = "L" if v.co.x > 0.0 else "R"
        if side not in fa_info: continue
        p0, u_dir, blen, _ = fa_info[side]; proj = (v.co - p0).dot(u_dir)
        if proj < blen - 0.015:
            t_cuff = min(1.0, max(0.0, (blen - 0.015 - proj) / 0.073))
            v.co = p0 + u_dir * ((blen - 0.088) if v.is_boundary else proj) + (v.co - (p0 + u_dir * proj)) * (1.0 - 0.18 * t_cuff)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Soldier_TacticalGloves", me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy()
    col.objects.link(obj); dst_vgs: dict[str, Any] = {}
    for old_vi, new_vi in old_to_new.items():
        for ge in me_src.vertices[old_vi].groups:
            gn = vg_map.get(ge.group)
            if gn and not gn.startswith(("UnderClothes", "Delete")) and ge.weight > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([new_vi], min(1.0, ge.weight), "REPLACE")
    sol = obj.modifiers.new("GloveCuffSolidify", "SOLIDIFY"); sol.thickness, sol.offset, sol.use_rim = 0.0018, -1.0, True
    obj.modifiers.new("Armature", "ARMATURE").object = arm; return obj


def _build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    def _rad(nt: Any) -> tuple[Any, Any]:
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
        if dual:
            ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
        dx, dy, dz = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
        for n, v, s in ((dx, abs(cx) if dual else cx, xs), (dy, cy, sep.outputs["Y"]), (dz, cz, sep.outputs["Z"])):
            n.operation, n.inputs[1].default_value = "SUBTRACT", v; nt.links.new(s, n.inputs[0])
        mx, mz, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
        for n, op in ((mx, "MULTIPLY"), (mz, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")):
            n.operation = op
        dv.inputs[1].default_value = max(1e-4, r_ir)
        for a, b in ((dx.outputs[0], mx.inputs[0]), (dx.outputs[0], mx.inputs[1]), (dz.outputs[0], mz.inputs[0]), (dz.outputs[0], mz.inputs[1]), (mx.outputs[0], add.inputs[0]), (mz.outputs[0], add.inputs[1]), (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0])):
            nt.links.new(a, b)
        return dv.outputs[0], dy.outputs[0]

    m_ir = bpy.data.materials.new(f"Mat_SoldierEyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx, ramp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    dn, _ = _rad(nt); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.34, (0.001, 0.001, 0.001, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.41, (0.090, 0.046, 0.016, 1.0)
    cr.elements.new(0.84).color = (0.012, 0.006, 0.002, 1.0)
    _set_bsdf(bsdf, (("Roughness", 0.22), ("Specular IOR Level", 0.38), ("Coat Weight", 0.0), ("Emission Color", (0.055, 0.028, 0.010, 1.0)), ("Emission Strength", 0.018)))
    for a, b in ((dn, ramp.inputs["Fac"]), (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    m_sc = bpy.data.materials.new(f"Mat_SoldierEyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2 = _rad(nt2)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 1.04, 1.15, 1.0, 0.0
    lty, mulc, mulf = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.008
    mulc.operation, mulc.use_clamp, mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, "MULTIPLY", True, 0.16
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.20, 0.015
    _set_bsdf(bsdf2, (("Base Color", (0.94, 0.91, 0.88, 1.0)), ("Roughness", 0.16), ("Coat Weight", 0.45), ("Coat Roughness", 0.03), ("Emission Color", (0.94, 0.91, 0.88, 1.0)), ("Emission Strength", 0.022)))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
    kept: list[Any] = []
    for obj in list(meshes):
        if any(k in obj.name.lower() for k in ("suit", "afro", "hair", "dread", "wig", "shoes04")):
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
                    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.06, 0.500, 1.04, 0.98
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                _set_bsdf(bsdf, (("Roughness", 0.50), ("Specular IOR Level", 0.34), ("Coat Weight", 0.0), ("Subsurface Weight", 0.24), ("Subsurface Scale", 0.007), ("Subsurface Radius", (1.0, 0.35, 0.20))))
        RIK.apply_underclothes_shrink(body_obj, strength=-0.011)
    for obj in kept:
        low = obj.name.lower()
        if "eyelash" in low: obj.visible_shadow = False
        elif "default simple" in low:
            obj.visible_shadow = False
            for m in obj.modifiers:
                if m.type == "MASK": m.show_render = m.show_viewport = False
            me = obj.data; s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices]
            if not s0: continue
            dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005)
            cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = _build_eye_mats(obj.name, cx, cy, cz, max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
    return kept


def equip_tactical_helmet(arm: Any, col: Any, kevlar_mat: Any, hw_mat: Any) -> list[Any]:
    """Import `helmet_real.glb`, purge all stray chinstrap/rail spikes, align NVG mount strictly onto FOREHEAD."""
    hp = ASSETS_DIR / "helmet_real.glb"
    if not hp.is_file(): return []
    before, h_objs = set(bpy.data.objects.keys()), []
    bpy.ops.import_scene.gltf(filepath=str(hp))
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        if obj.type != "MESH": continue
        is_hw, mw = "hardware" in obj.name.lower(), obj.matrix_world.copy()
        bm = bmesh.new(); bm.from_mesh(obj.data)
        for v in bm.verts: v.co = mw @ v.co
        bm.verts.ensure_lookup_table(); visited: set[int] = set(); kill: list[Any] = []
        for v in bm.verts:
            if v.index in visited: continue
            st, comp = [v], []; visited.add(v.index)
            while st:
                cur = st.pop(); comp.append(cur)
                for e in cur.link_edges:
                    nb = e.other_vert(cur)
                    if nb.index not in visited: visited.add(nb.index); st.append(nb)
            if not ((len(comp) >= 120 or (len(comp) >= 18 and min(p.co.z for p in comp) >= -0.004)) if is_hw else len(comp) >= 500): kill.extend(comp)
        if kill: bmesh.ops.delete(bm, geom=kill, context="VERTS")
        for v in bm.verts: v.co = Vector((-v.co.y, v.co.z, -v.co.x))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(obj.data); bm.free(); obj.data.update()
        mat = hw_mat if is_hw else kevlar_mat
        if obj.data.materials: [obj.data.materials.__setitem__(i, mat) for i in range(len(obj.data.materials))]
        else: obj.data.materials.append(mat)
        obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
        obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
        obj.location, obj.rotation_euler, obj.scale = (0.0, -0.068, -0.008), Euler((math.radians(7.0), 0.0, 0.0), "XYZ"), (0.95, 0.95, 0.95)
        h_objs.append(obj)
    return h_objs
