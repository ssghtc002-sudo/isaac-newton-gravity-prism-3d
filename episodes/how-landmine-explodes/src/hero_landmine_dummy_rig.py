"""hero_landmine_dummy_rig.py — MPFB2 Rigify Humanoid Crash-Test Dummy, .mhclo Wardrobe & Dark Eyes (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import landmine_contract as C
import studio_rig_ik as RIK

_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def purge_widgets_and_fk_limbs(arm: Any) -> int:
    """Purge all Rigify WGT widgets and force BOTH arms and legs to pure FK (`IK_FK=1.0`)."""
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True); removed += 1
    RIK.force_rigify_fk_arms(arm)
    leg_toks = ("thigh", "shin", "foot", "leg", "toe")
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in leg_toks):
                try: ad.drivers.remove(drv)
                except Exception: pass
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in leg_toks):
            for k, val in (("IK_FK", 1.0), ("FK_limb_follow", 0.0), ("IK_Stretch", 0.0)):
                if k in pb.keys(): pb[k] = val
            for con in pb.constraints:
                sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
                if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn):
                    con.influence, con.mute = 0.0, True
                elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn):
                    con.influence, con.mute = 1.0, False
    return removed


def _load_mhclo_garment(
    mhclo_path: Path, body_obj: Any, arm: Any, col: Any, name: str, mat: Any,
    normal_inflate_m: float = 0.0, tuck_crown: bool = False, trim_belly: bool = False, shadow: bool = True,
) -> Any:
    """Pure-Python `.mhclo` garment fitter with exact Rigify vertex-weight transfer."""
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
        if tuck_crown and p.z > 1.715:
            u = min(1.0, (p.z - 1.715) / 0.12); ctr = Vector((0.0, -0.028, 1.705)); rel = p - ctr
            p = ctr + Vector((rel.x * (1.0 - 0.14 * u), rel.y * (1.0 - 0.12 * u), rel.z * (1.0 - 0.16 * u)))
        if trim_belly and p.z < 1.15:
            w = C.clamp((1.15 - p.z) / 0.15, 0.0, 1.0)
            p.z -= 0.050 * w + 0.055 * (w * w)
        if trim_belly and p.z < 1.04:
            w_in = C.clamp((1.04 - p.z) / 0.07, 0.0, 1.0)
            rad_v = Vector((p.x, p.y + 0.015, 0.0))
            if rad_v.length > 1e-4:
                p.x -= (rad_v.x / rad_v.length) * (0.006 * w_in)
                p.y -= (rad_v.y / rad_v.length) * (0.006 * w_in)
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
        for v in me.vertices:
            inf = normal_inflate_m * (C.clamp((v.co.z - 1.02) / 0.05, 0.0, 1.0) if trim_belly else 1.0)
            v.co = v.co + v.normal * inf
        me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = arm, body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj)
    base_vgs, dst_vgs = {vg.index: vg.name for vg in body_obj.vertex_groups}, {}
    pelvis_vg = "DEF-spine" if "DEF-spine" in base_vgs.values() else None
    for i in range(min(len(me.vertices), len(mappings))):
        m = mappings[i]
        refs = ((m[0], 1.0),) if len(m) == 1 else ((m[0], max(0.0, m[3])), (m[1], max(0.0, m[4])), (m[2], max(0.0, m[5])))
        wsum = sum(w for _, w in refs) or 1.0; acc: dict[str, float] = {}
        for bvi, bw in refs:
            if bvi < n_base and bw > 0.0:
                for ge in base_vs[bvi].groups:
                    gn = base_vgs.get(ge.group)
                    if gn and not gn.startswith(("UnderClothes", "Delete")): acc[gn] = acc.get(gn, 0.0) + ge.weight * (bw / wsum)
        if trim_belly and pelvis_vg and fitted[i].z < 1.06:
            hb = 0.85 * C.clamp((1.06 - fitted[i].z) / 0.08, 0.0, 1.0)
            for gn in list(acc): acc[gn] *= (1.0 - hb)
            acc[pelvis_vg] = acc.get(pelvis_vg, 0.0) + hb
        for gn, wt in acc.items():
            if wt > 0.004:
                dvg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = dvg; dvg.add([i], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _build_woven_shirt_mat(name: str, tint: tuple[float, float, float, float]) -> Any:
    """Real 2K woven cotton PBR (`Fabric031` / `rough_linen`) normalized warm olive-khaki (Rough 0.92, Spec 0.08)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    maps: dict[str, Path] = {}
    for src, aid in (("ambientcg", "Fabric031"), ("polyhaven", "rough_linen")):
        try:
            maps = cc0.fetch_ambientcg_pbr(aid, res="2K-JPG") if src == "ambientcg" else cc0.fetch_polyhaven_pbr(aid, res="2k")
            if maps: break
        except Exception: continue
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.2, 4.2, 4.2); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    if "albedo" in maps:
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True)
        nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tx.outputs["Color"], bw.inputs["Color"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.08, 0.34
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.72, 1.24
        nt.links.new(bw.outputs["Val"], mr.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(mr.outputs["Result"], mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint
    norm_s = None
    if "normal" in maps:
        tn = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(maps["normal"]), check_existing=True); img.colorspace_settings.name = "Non-Color"; tn.image = img
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.72
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_s = nm.outputs["Normal"]
    nf = nt.nodes.new("ShaderNodeTexNoise"); nf.inputs["Scale"].default_value, nf.inputs["Detail"].default_value, nf.inputs["Roughness"].default_value = 16.0, 5.0, 0.58
    nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.38, 0.0022
    nt.links.new(nf.outputs["Fac"], bp.inputs["Height"])
    if norm_s is not None: nt.links.new(norm_s, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    _set_bsdf(bsdf, (("Roughness", 0.92), ("Specular IOR Level", 0.08), ("Specular Tint", (0.14, 0.13, 0.09, 1.0)),
                     ("Sheen Weight", 0.08), ("Sheen Roughness", 0.86), ("Sheen Tint", (0.14, 0.13, 0.09, 1.0)), ("Coat Weight", 0.0)))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_garment_mat(
    name: str, diff_path: Path | None, norm_path: Path | None, tint: tuple[float, float, float, float],
    rough: float = 0.86, alpha_clip: bool = False, bump_path: Path | None = None, bump_str: float = 0.36,
) -> Any:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    if diff_path and diff_path.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(diff_path), check_existing=True)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(tex.outputs["Color"], mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        if alpha_clip: nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = tint
    norm_sock = None
    if norm_path and norm_path.is_file():
        tn = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(norm_path), check_existing=True); img.colorspace_settings.name = "Non-Color"; tn.image = img
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.65
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); norm_sock = nm.outputs["Normal"]
    if not alpha_clip:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_fold = nt.nodes.new("ShaderNodeTexNoise"); n_fold.inputs["Scale"].default_value, n_fold.inputs["Detail"].default_value, n_fold.inputs["Roughness"].default_value = 18.0, 5.0, 0.58
        n_weave = nt.nodes.new("ShaderNodeTexNoise"); n_weave.inputs["Scale"].default_value, n_weave.inputs["Detail"].default_value, n_weave.inputs["Roughness"].default_value = 240.0, 7.0, 0.65
        nt.links.new(tc.outputs["Object"], n_fold.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n_weave.inputs["Vector"])
        m_fw = nt.nodes.new("ShaderNodeMix"); m_fw.data_type, m_fw.inputs[0].default_value = "FLOAT", 0.35
        nt.links.new(n_fold.outputs["Fac"], m_fw.inputs[2]); nt.links.new(n_weave.outputs["Fac"], m_fw.inputs[3])
        h_sock = m_fw.outputs[0]
        if bump_path and bump_path.is_file():
            tb = nt.nodes.new("ShaderNodeTexImage"); bi = bpy.data.images.load(str(bump_path), check_existing=True); bi.colorspace_settings.name = "Non-Color"; tb.image = bi
            mb = nt.nodes.new("ShaderNodeMix"); mb.data_type, mb.inputs[0].default_value = "FLOAT", 0.45
            nt.links.new(h_sock, mb.inputs[2]); nt.links.new(tb.outputs["Color"], mb.inputs[3]); h_sock = mb.outputs[0]
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(bump_str), 0.0020
        nt.links.new(h_sock, bp.inputs["Height"])
        if norm_sock is not None: nt.links.new(norm_sock, bp.inputs["Normal"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    elif norm_sock is not None:
        nt.links.new(norm_sock, bsdf.inputs["Normal"])
    sheen_w = 0.04 if alpha_clip else 0.10
    spec_ior = 0.09 if alpha_clip else 0.10
    _set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec_ior), ("Specular Tint", (0.14, 0.12, 0.10, 1.0)),
                     ("Sheen Weight", sheen_w), ("Sheen Roughness", 0.84), ("Sheen Tint", (0.12, 0.10, 0.08, 1.0)), ("Coat Weight", 0.0)))
    if alpha_clip:
        lp, tr, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        for a, b in ((lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (bsdf.outputs["BSDF"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    """Photoreal dark hazel iris + black pupil + warm ivory sclera (ZERO white zombie eyes!)."""
    def _rad(nt: Any) -> tuple[Any, Any]:
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
        if dual:
            ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
        dx, dy, dz = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
        for n, v, s in ((dx, abs(cx) if dual else cx, xs), (dy, cy, sep.outputs["Y"]), (dz, cz, sep.outputs["Z"])):
            n.operation, n.inputs[1].default_value = "SUBTRACT", v; nt.links.new(s, n.inputs[0])
        mx, mz, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
        for n, op in ((mx, "MULTIPLY"), (mz, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")): n.operation = op
        dv.inputs[1].default_value = max(1e-4, r_ir)
        for a, b in ((dx.outputs[0], mx.inputs[0]), (dx.outputs[0], mx.inputs[1]), (dz.outputs[0], mz.inputs[0]), (dz.outputs[0], mz.inputs[1]), (mx.outputs[0], add.inputs[0]), (mz.outputs[0], add.inputs[1]), (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0])):
            nt.links.new(a, b)
        return dv.outputs[0], dy.outputs[0]

    m_ir = bpy.data.materials.new(f"Mat_LMEyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx, ramp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB"))
    dn, _ = _rad(nt); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.34, (0.001, 0.001, 0.001, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.41, (0.080, 0.038, 0.014, 1.0)
    cr.elements.new(0.84).color = (0.010, 0.005, 0.002, 1.0)
    _set_bsdf(bsdf, (("Roughness", 0.22), ("Specular IOR Level", 0.38), ("Coat Weight", 0.0), ("Emission Color", (0.050, 0.024, 0.009, 1.0)), ("Emission Strength", 0.018)))
    for a, b in ((dn, ramp.inputs["Fac"]), (ramp.outputs["Color"], bsdf.inputs["Base Color"]), (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    m_sc = bpy.data.materials.new(f"Mat_LMEyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2 = _rad(nt2)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 1.04, 1.15, 1.0, 0.0
    lty, mulc, mulf = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.008
    mulc.operation, mulc.use_clamp, mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, "MULTIPLY", True, 0.16
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.20, 0.015
    _set_bsdf(bsdf2, (("Base Color", (0.93, 0.90, 0.86, 1.0)), ("Roughness", 0.16), ("Coat Weight", 0.45), ("Coat Roughness", 0.03), ("Emission Color", (0.93, 0.90, 0.86, 1.0)), ("Emission Strength", 0.022)))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def _grade_skin_eyes_and_shrink(meshes: list[Any], body_obj: Any) -> list[Any]:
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
                    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.15, 0.498, 1.00, 0.82
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                _set_bsdf(bsdf, (("Roughness", 0.66), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0), ("Subsurface Weight", 0.22), ("Subsurface Scale", 0.006), ("Subsurface Radius", (1.0, 0.35, 0.20))))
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
            dual = min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005
            cl = [p for p in s0 if p.x > 0.0] if dual else s0
            cx, cy, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.y for p in cl) + max(p.y for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
            m_ir, m_sc = _build_eye_mats(obj.name, cx, cy, cz, max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), dual)
            if len(me.materials) >= 2: me.materials[0], me.materials[1] = m_ir, m_sc
    return kept


def assemble_rigify_dummy(col: Any, mats: dict[str, Any], pivot: Any) -> dict[str, Any]:
    """Load Blendkit MPFB2 Rigify humanoid, purge widgets, grade skin/eyes & equip weathered olive tactical `.mhclo`."""
    actor_root = cc0.load_blendkit_model(C.ASSET_IDS["actor_blendkit_id"], root_name="Dummy_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.location, actor_root.rotation_euler = pivot, Vector((0.0, 0.0, -0.88)), Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
    bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify dummy import produced no armature!")
    purged, body_obj = purge_widgets_and_fk_limbs(arm), next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = _grade_skin_eyes_and_shrink(meshes, body_obj)

    m_shirt = _build_woven_shirt_mat("Mat_Dummy_TestTee", (0.17, 0.16, 0.10, 1.0))
    m_pants = _build_garment_mat("Mat_Dummy_CargoPants", _MHCLO_DIR / "pants_cargo" / "cargo_pants_diff.png", _MHCLO_DIR / "pants_cargo" / "cargo_pants_norm.png", (0.34, 0.36, 0.25, 1.0), rough=0.92, bump_str=0.42)
    m_hair = _build_garment_mat("Mat_Dummy_ShortHair", _MHCLO_DIR / "hair_short04" / "short04_diffuse.png", None, (0.072, 0.046, 0.026, 1.0), rough=0.62, alpha_clip=True)
    shirt = _load_mhclo_garment(_MHCLO_DIR / "shirt_tactical" / "toigo_basic_tucked_t-shirt.mhclo", body_obj, arm, col, "Dummy_MHCLO_Shirt", m_shirt, normal_inflate_m=0.0028, trim_belly=True)
    pants = _load_mhclo_garment(_MHCLO_DIR / "pants_cargo" / "cortu_cargo_pants.mhclo", body_obj, arm, col, "Dummy_MHCLO_CargoPants", m_pants, normal_inflate_m=0.0020)
    boots = _load_mhclo_garment(_MHCLO_DIR / "boots_combat" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Dummy_MHCLO_Boots", mats["boot_leather"], normal_inflate_m=0.0020)
    hair = _load_mhclo_garment(_MHCLO_DIR / "hair_short04" / "short04.mhclo", body_obj, arm, col, "Dummy_MHCLO_Hair", m_hair, tuck_crown=True, shadow=False)
    meshes.extend([shirt, pants, boots, hair])
    print(f"[DummyRig] Assembled MPFB2 Rigify humanoid ({len(meshes)} meshes, 2K woven olive-khaki cotton, purged {purged} WGTs).", flush=True)
    return {"actor_root": actor_root, "armature": arm, "body": body_obj, "meshes": meshes, "shirt": shirt, "pants": pants, "boots": boots}
