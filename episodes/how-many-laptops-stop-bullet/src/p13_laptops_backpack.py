"""p13_laptops_backpack.py — S3-13 Packs, 14" CNC Laptops, Dark Li-Po/PCB Bay & Seamless Shell #3 Dome (<= 350L)."""
from __future__ import annotations
import math, os, sys; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
BK_LAPTOP_ID = "e68dc9f3-b6cb-4088-9960-6ec8182c1871"
_NAVY_TINT, _TRIM_TINT, _LINE_TINT = (0.012, 0.018, 0.032, 1.0), (0.008, 0.012, 0.022, 1.0), (0.018, 0.025, 0.042, 1.0)
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location = "PLAIN_AXES", 0.04, loc; col.objects.link(o); o.parent = parent; return o
def _vis_tree(root: Any, windows: list[tuple[int, int]], tf: int) -> None:
    for o in [root, *root.children_recursive]: SA.keyframe_visibility(o, windows, total_frames=tf)
def _world_bbox(root: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in [root, *root.children_recursive] if o.type == "MESH" for c in o.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))) if pts else (Vector((-0.05, -0.05, -0.05)), Vector((0.05, 0.05, 0.05)))
def _bm_to_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    mesh = bpy.data.meshes.new(name); [mesh.materials.append(m) for m in mats]  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update(); o = bpy.data.objects.new(name, mesh); o.location, o.parent = loc, parent; col.objects.link(o); return o
def _add_box(bm: Any, sz: tuple[float, float, float], ctr: tuple[float, float, float], bw: float, segs: int, mi: int = 0) -> None:
    prev, ret = set(bm.faces), bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    if bw > 0.0: bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=bw, segments=segs, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in prev: f.material_index, f.smooth = mi, True
def _se(a: float, p: float) -> tuple[float, float]: ca, sa = math.cos(a), math.sin(a); return (math.copysign(abs(ca) ** p, ca), math.copysign(abs(sa) ** p, sa))
def _build_materials(env_root: Any) -> dict[str, Any]:
    """Local-space Blender 5.3 PBR materials bound to TexCoord(object=env_root).Object."""
    def _pbr(name: str, rgba: tuple[float, ...], metal: float, rough: float, aniso: float = 0.0, sc: tuple[float, ...] = (40.0, 40.0, 40.0), b_str: float = 0.08, b_dst: float = 0.0004, coat: float = 0.0, spec: float = 0.50, ao_d: float = 0.0, ao_s: float = 0.0, bev_r: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, mp, ns, mr, bm = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
        tc.object, mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = env_root, sc, 3.2, 7.5, 0.62
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.25, 0.78, max(0.04, rough - 0.035), min(0.98, rough + 0.045)
        bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value, bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = b_str, b_dst, rgba, metal
        for k, v in (("Anisotropic", aniso), ("Coat Weight", coat), ("Specular IOR Level", spec)):
            if k in bsdf.inputs and (k == "Specular IOR Level" or v > 0.0): bsdf.inputs[k].default_value = v
        if ao_d > 0.0 and ao_s > 0.0:
            ao, amx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
            ao.samples, ao.inputs["Distance"].default_value, amx.data_type, amx.blend_type, amx.clamp_factor, amx.inputs[0].default_value, amx.inputs[6].default_value = 8, ao_d, "RGBA", "MULTIPLY", True, ao_s, rgba
            nt.links.new(ao.outputs["Color"], amx.inputs[7]); nt.links.new(amx.outputs[2], bsdf.inputs["Base Color"])
        if bev_r > 0.0:
            bv = nt.nodes.new("ShaderNodeBevel"); bv.samples, bv.inputs["Radius"].default_value = 4, bev_r; nt.links.new(bv.outputs["Normal"], bm.inputs["Normal"])
        for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"]), (ns.outputs["Fac"], bm.inputs["Height"]), (bm.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
        return mat
    def _nylon(name: str, tint: tuple[float, float, float, float], sheen: float = 0.38, hi_tint: tuple[float, float, float, float] | None = None, sh_tint: tuple[float, float, float, float] = (0.045, 0.080, 0.165, 1.0)) -> Any:
        """Crisp 1680D ballistic woven nylon (Voronoi+Wave cross-weave + macro Noise breakup, R=0.82, Sheen=0.38, AO seams)."""
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, vor, wav, ns, wmix, cmix, bmix, ao, aomx, rmr, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
        bsdf.inputs["Metallic"].default_value, vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = 0.0, "F1", 265.0, 0.04
        wav.wave_type, wav.bands_direction, wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value, wav.inputs["Detail"].default_value = "BANDS", "DIAGONAL", 88.0, 0.38, 2.0
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, wmix.data_type, wmix.clamp_factor, wmix.inputs[0].default_value = 18.0, 5.0, 0.65, "FLOAT", True, 0.44
        cmix.data_type, cmix.clamp_factor, cmix.inputs[6].default_value, cmix.inputs[7].default_value = "RGBA", True, tint, hi_tint or (min(1.0, tint[0] * 2.1 + 0.005), min(1.0, tint[1] * 1.95 + 0.008), min(1.0, tint[2] * 1.85 + 0.015), 1.0)
        bmix.data_type, bmix.blend_type, bmix.clamp_factor, bmix.inputs[0].default_value, ao.samples, ao.inputs["Distance"].default_value = "RGBA", "MULTIPLY", True, 0.34, 8, 0.095
        aomx.data_type, aomx.blend_type, aomx.clamp_factor, aomx.clamp_result, aomx.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 0.72
        rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = True, 0.15, 0.85, 0.77, 0.87, 0.44, 0.0014
        for k, v in (("Sheen Weight", sheen), ("Sheen Roughness", 0.68), ("Specular IOR Level", 0.14)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        if "Sheen Tint" in bsdf.inputs: st = bsdf.inputs["Sheen Tint"]; st.default_value = sh_tint if hasattr(st.default_value, "__len__") else 0.25
        for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], wav.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (vor.outputs["Distance"], wmix.inputs[2]), (wav.outputs["Fac"], wmix.inputs[3]), (wmix.outputs[0], cmix.inputs[0]), (cmix.outputs[2], bmix.inputs[6]), (ns.outputs["Fac"], bmix.inputs[7]), (bmix.outputs[2], aomx.inputs[6]), (ao.outputs["Color"], aomx.inputs[7]), (aomx.outputs[2], bsdf.inputs["Base Color"]), (wmix.outputs[0], rmr.inputs["Value"]), (rmr.outputs["Result"], bsdf.inputs["Roughness"]), (wmix.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
        return mat
    def _pcb_mat() -> Any:
        mat = bpy.data.materials.new("Mat_P13_PCB_Green"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, w1, w2, ns, mx_w, mr, m_msk, mul, mc, bm = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeBump"))
        tc.object, w1.bands_direction, w2.bands_direction, w1.inputs["Scale"].default_value, w2.inputs["Scale"].default_value, w1.inputs["Distortion"].default_value, w2.inputs["Distortion"].default_value, mx_w.operation, mul.operation, mul.use_clamp = env_root, "X", "Z", 140.0, 120.0, 0.25, 0.25, "MAXIMUM", "MULTIPLY", True
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 28.0, 5.0
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, m_msk.clamp, m_msk.inputs["From Min"].default_value, m_msk.inputs["From Max"].default_value = True, 0.962, 0.992, True, 0.48, 0.72
        mc.data_type, mc.inputs[6].default_value, mc.inputs[7].default_value = "RGBA", (0.010, 0.038, 0.020, 1.0), (0.058, 0.046, 0.018, 1.0)
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = 0.0, 0.56, 0.08, 0.00018
        for k, v in (("Coat Weight", 0.06), ("Coat Roughness", 0.36), ("Emission Strength", 0.0)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        for a, b in ((tc.outputs["Object"], w1.inputs["Vector"]), (tc.outputs["Object"], w2.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (w1.outputs["Fac"], mx_w.inputs[0]), (w2.outputs["Fac"], mx_w.inputs[1]), (mx_w.outputs["Value"], mr.inputs["Value"]), (ns.outputs["Fac"], m_msk.inputs["Value"]), (mr.outputs["Result"], mul.inputs[0]), (m_msk.outputs["Result"], mul.inputs[1]), (mul.outputs["Value"], mc.inputs[0]), (mul.outputs["Value"], bm.inputs["Height"]), (mc.outputs[2], bsdf.inputs["Base Color"]), (bm.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
        return mat
    def _crack_glass() -> Any:
        mat = bpy.data.materials.new("Mat_P13_CrackedDarkGlass"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, vor, bm = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeBump"))
        tc.object, vor.feature, vor.inputs["Scale"].default_value, bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = env_root, "DISTANCE_TO_EDGE", 180.0, (0.022, 0.036, 0.046, 1.0), 0.14, 0.06, 0.55, 0.0008
        for k, v in (("Coat Weight", 0.95), ("Coat Roughness", 0.04), ("Specular IOR Level", 0.85)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (vor.outputs["Distance"], bm.inputs["Height"]), (bm.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
        return mat
    def _feathered_ember(name: str = "Mat_P13_LiPo_EmberGlow", em_s: float = 7.5, fac0: float = 0.0) -> tuple[Any, Any]:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, lw, inv, pw, tc, ns, mr, m_al, m_sc, em, tr, mx1, lp, mx2 = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
        lw.inputs["Blend"].default_value, inv.operation, inv.use_clamp, inv.inputs[0].default_value, pw.operation, pw.inputs[1].default_value, tc.object = 0.50, "SUBTRACT", True, 1.0, "POWER", 2.6, env_root
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 18.0, 6.0, 0.65, True, 0.25, 0.80
        m_al.operation, m_sc.operation, m_sc.use_clamp, m_sc.inputs[1].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = "MULTIPLY", "MULTIPLY", True, fac0, (1.0, 0.16, 0.001, 1.0), em_s
        for a, b in ((lw.outputs["Facing"], inv.inputs[1]), (inv.outputs["Value"], pw.inputs[0]), (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]), (pw.outputs["Value"], m_al.inputs[0]), (mr.outputs["Result"], m_al.inputs[1]), (m_al.outputs["Value"], m_sc.inputs[0]), (m_sc.outputs["Value"], mx1.inputs[0]), (tr.outputs["BSDF"], mx1.inputs[1]), (em.outputs["Emission"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs[0]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        return mat, m_sc.inputs[1]
    vp = bpy.data.materials.new("Mat_P13_VoidBlackPit"); vp.use_nodes = True; nt_v = vp.node_tree; nt_v.nodes.clear(); df_v = nt_v.nodes.new("ShaderNodeBsdfDiffuse"); df_v.inputs["Color"].default_value, df_v.inputs["Roughness"].default_value = (0.002, 0.002, 0.002, 1.0), 1.0; nt_v.links.new(df_v.outputs["BSDF"], nt_v.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    em_mat, em_fac = _feathered_ember()
    return {
        "alu": _pbr("Mat_P13_CNC_Aluminum", (0.79, 0.81, 0.85, 1.0), 0.96, 0.19, 0.62, (18.0, 260.0, 260.0), 0.045, 0.00012, ao_d=0.042, ao_s=0.28, bev_r=0.0014),
        "alu_petal": _pbr("Mat_P13_DarkBrushedAlu", (0.13, 0.145, 0.17, 1.0), 0.94, 0.26, 0.56, (18.0, 240.0, 240.0), 0.06, 0.00016, ao_d=0.045, ao_s=0.35, bev_r=0.0012),
        "alu_tear": _pbr("Mat_P13_TornAluminum", (0.58, 0.62, 0.68, 1.0), 0.96, 0.22, 0.45, (180.0, 180.0, 180.0), 0.22, 0.00028),
        "dark": _pbr("Mat_P13_DarkAnodized", (0.028, 0.031, 0.038, 1.0), 0.72, 0.34, 0.32, (90.0, 90.0, 90.0), 0.06, 0.00020, ao_d=0.04, ao_s=0.25, bev_r=0.0010),
        "label": _pbr("Mat_P13_BattLabelBlk", (0.014, 0.016, 0.020, 1.0), 0.0, 0.58, sc=(60.0, 60.0, 60.0), b_str=0.04), "rubber": _pbr("Mat_P13_RubberFoot", (0.018, 0.020, 0.024, 1.0), 0.0, 0.78, sc=(120.0, 120.0, 120.0), b_str=0.15, b_dst=0.0004),
        "lipo": _pbr("Mat_P13_LiPo_Foil", (0.024, 0.026, 0.031, 1.0), 0.0, 0.50, 0.0, (36.0, 36.0, 36.0), 0.14, 0.00032, coat=0.05, spec=0.55), "kapton": _pbr("Mat_P13_KaptonTape", (0.016, 0.018, 0.022, 1.0), 0.0, 0.62, coat=0.0, spec=0.16, b_str=0.05), "pcb": _pcb_mat(), "crack_glass": _crack_glass(),
        "copper": _pbr("Mat_P13_CopperPipe", (0.76, 0.30, 0.12, 1.0), 0.96, 0.18, 0.52, (140.0, 20.0, 20.0), 0.08), "stencil": _pbr("Mat_P13_StencilInk", (0.045, 0.050, 0.060, 1.0), 0.08, 0.56, b_str=0.03),
        "slug_cu": _pbr("Mat_P13_SlugCopper", (0.12, 0.048, 0.018, 1.0), 0.35, 0.66, 0.15, (110.0, 110.0, 110.0), 0.32, 0.00045, spec=0.20), "slug_ld": _pbr("Mat_P13_SlugLead", (0.022, 0.022, 0.026, 1.0), 0.35, 0.66, 0.12, (160.0, 160.0, 160.0), 0.36, 0.00050, spec=0.20),
        "pack_s1": _nylon("Mat_P13_BallisticNylon_S1", (0.014, 0.026, 0.056, 1.0), 0.38, (0.032, 0.056, 0.108, 1.0)), "pack": _nylon("Mat_P13_BallisticNylon", (0.145, 0.115, 0.068, 1.0), 0.36, (0.215, 0.175, 0.112, 1.0), (0.22, 0.18, 0.12, 1.0)),
        "pack_trim": _nylon("Mat_P13_PackTrim", (0.014, 0.016, 0.020, 1.0), 0.36, (0.026, 0.030, 0.036, 1.0), (0.05, 0.06, 0.08, 1.0)), "stitch": _pbr("Mat_P13_CorduraStitch", (0.18, 0.15, 0.10, 1.0), 0.0, 0.86, sc=(220.0, 220.0, 220.0), b_str=0.14, b_dst=0.0003, spec=0.12),
        "lining": _nylon("Mat_P13_PackLining", _LINE_TINT, 0.38), "zipper": _pbr("Mat_P13_YKK_Zipper", (0.66, 0.70, 0.76, 1.0), 0.96, 0.19, 0.58, (160.0, 160.0, 160.0), 0.05, 0.00015, bev_r=0.0008),
        "scorch": _pbr("Mat_P13_ScorchedMetal", (0.006, 0.005, 0.005, 1.0), 0.08, 0.88, sc=(150.0, 150.0, 150.0), b_str=0.38, b_dst=0.0009), "char_slit": _pbr("Mat_P13_CharredSlit", (0.004, 0.004, 0.006, 1.0), 0.0, 0.96, sc=(180.0, 180.0, 180.0), b_str=0.34, b_dst=0.0008, spec=0.04), "void_pit": vp, "ember": em_mat, "ember_fac": em_fac,
    }
def _load_laptop_template(col: Any, C: Any, mats: dict[str, Any]) -> Any:
    w_x, thk_y, h_z = 2.0 * C.LAPTOP_HALF_X, C.LAPTOP_THICK, 2.0 * C.LAPTOP_HALF_Z; outer, loaded = _mk_empty("P13_Laptop_Template", col), False
    try:
        raw = cc0_assets.load_blendkit_model(BK_LAPTOP_ID, root_name="P13_BK_Laptop_Raw", collection=col, target_max_dim_m=None, ground_z0=False); bpy.context.view_layer.update()
        for o in list(raw.children_recursive):
            if o.type in ("CAMERA", "LIGHT") or (o.type == "MESH" and max(o.dimensions.x, o.dimensions.y, o.dimensions.z) > 18.0): bpy.data.objects.remove(o, do_unlink=True)
        meshes = [o for o in raw.children_recursive if o.type == "MESH"]
        for m in meshes:
            if "screen" in m.name.lower() or "lid" in m.name.lower(): m.rotation_mode = "XYZ"; m.rotation_euler.x += math.radians(96.5)
        scaler = _mk_empty("P13_BK_Laptop_Scale", col, parent=outer); raw.parent, raw.rotation_mode, raw.rotation_euler = scaler, "XYZ", Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        mn, mx = _world_bbox(scaler); d = mx - mn
        if d.x > 0.05 and d.z > 0.05 and d.y > 0.004:
            scaler.scale = (w_x / d.x, thk_y / d.y, h_z / d.z); mn, mx = _world_bbox(scaler); scaler.location -= 0.5 * (mn + mx); bpy.context.view_layer.update()
            for m in meshes:
                m.data.transform(m.matrix_world); m.parent, m.matrix_basis = outer, Matrix.Identity(4)
                for sl in m.material_slots: sl.material = mats["dark"] if any(k in (sl.material.name.lower() if sl.material else "") for k in ("screen", "key", "rubber", "black", "glass")) else mats["alu"]
            for dead in [scaler, raw, *[o for o in raw.children_recursive if o.type != "MESH"]]:
                if dead.name in bpy.data.objects: bpy.data.objects.remove(dead, do_unlink=True)
            loaded = True
    except Exception: loaded = False
    if not loaded:
        bm = bmesh.new(); _add_box(bm, (w_x, thk_y * 0.62, h_z), (0.0, thk_y * 0.19, 0.0), 0.0026, 3, 0); _add_box(bm, (w_x * 0.996, thk_y * 0.34, h_z * 0.996), (0.0, -thk_y * 0.32, 0.0), 0.0020, 3, 0); _bm_to_obj(bm, "P13_CNC_Body_FB", col, [mats["alu"]], parent=outer)
    bm_det = bmesh.new(); _add_box(bm_det, (w_x * 0.72, 0.005, 0.006), (0.0, 0.0, -C.LAPTOP_HALF_Z + 0.004), 0.001, 2, 0)
    for dz_p in (-0.052, -0.036, 0.044): _add_box(bm_det, (0.002, 0.0045, 0.0095), (C.LAPTOP_HALF_X - 0.0004, 0.002, dz_p), 0.0008, 2, 0)
    _bm_to_obj(bm_det, "P13_Laptop_MachinedDetails", col, [mats["dark"], mats["rubber"]], parent=outer); return outer
def _clone_laptop(src: Any, name: str, col: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    dst = _mk_empty(name, col, loc=loc, parent=parent)
    for o in src.children_recursive:
        if o.type == "MESH": dup = o.copy(); dup.data = o.data.copy(); dup.animation_data_clear(); dup.name = f"{name}_{o.name}"; col.objects.link(dup); dup.parent, dup.matrix_basis = dst, Matrix.Identity(4)
    return dst
def _add_zip_pull(bm: Any, ctr: tuple[float, float, float], rot_x: float, rot_z: float, mi: int) -> None:
    m = Matrix.Translation(ctr) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_x, 4, "X")
    for loc, sz in (((0.0, 0.0, 0.0), (0.011, 0.009, 0.006)), ((0.0, -0.006, -0.014), (0.0085, 0.0032, 0.023))):
        prev = set(bm.faces); ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Translation(loc) @ Matrix.Diagonal((*sz, 1.0)))
        bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
        for f in bm.faces:
            if f not in prev: f.material_index, f.smooth = mi, True
def _build_unzipped_backpack(col: Any, C: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Tall closed-front dark-navy pack (Z=0.94..1.18m, conceals bottom 80% of laptops; +Y clear for Beat 1C)."""
    root = _mk_empty("P13_Shot1_Backpack", col, loc=(0.0, 0.775, C.Z_DESK), parent=parent); bm, n_s = bmesh.new(), 56
    _lh = lambda sx, sy: (0.240 - 0.156 * SA.smoothstep(0.08, 0.56, sy) * (1.0 - 0.25 * SA.smoothstep(0.76, 0.98, abs(sx)))) if sy > 0.0 else (0.240 - 0.056 * SA.smoothstep(0.18, 0.85, -sy) * (1.0 - 0.45 * SA.smoothstep(0.70, 0.96, abs(sx))) - 0.008 * SA.smoothstep(0.45, 0.92, -sy) * (1.0 - SA.smoothstep(0.28, 0.72, abs(sx))))
    prof = ((0.000, 0.174, 0.076, 0), (0.014, 0.192, 0.090, 0), (0.18, 0.196, 0.093, 0), (0.50, 0.195, 0.092, 0), (0.82, 0.190, 0.090, 0), (0.95, 0.193, 0.092, 1), (1.00, 0.184, 0.085, 1), (0.94, 0.174, 0.077, 2), (0.50, 0.173, 0.076, 2), (0.12, 0.171, 0.074, 2))
    rings = [[bm.verts.new((rx * sx, ry * sy, fz if fz <= 0.015 else (0.020 + (_lh(sx, sy) - 0.020) * fz))) for k in range(n_s) for sx, sy in (_se(2 * math.pi * k / n_s, 0.52),)] for fz, rx, ry, _ in prof]
    c_bot, c_in = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, 0.0, C.Z_LAPTOP_BASE - C.Z_DESK))
    for k in range(n_s):
        kn = (k + 1) % n_s
        for f, mi in ((bm.faces.new((c_bot, rings[0][kn], rings[0][k])), 0), (bm.faces.new((c_in, rings[-1][k], rings[-1][kn])), 2)): f.material_index, f.smooth = mi, True
    for i in range(len(rings) - 1):
        for k in range(n_s): kn = (k + 1) % n_s; f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = prof[i + 1][3], True
    _add_box(bm, (0.305, 0.036, 0.122), (0.0, -0.100, 0.074), 0.010, 3, 0); _add_box(bm, (0.236, 0.006, 0.0085), (0.0, -0.1155, 0.108), 0.002, 2, 1)
    for sx in (-1.0, 1.0): _add_box(bm, (0.016, 0.116, 0.118), (sx * 0.195, -0.004, 0.082), 0.007, 2, 1)
    shell = _bm_to_obj(bm, "P13_Shot1_PackShell", col, [mats["pack_s1"], mats["pack_trim"], mats["lining"]], parent=root); sub = shell.modifiers.new("Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 2
    bm_z = bmesh.new(); _add_box(bm_z, (0.224, 0.0032, 0.0028), (0.0, -0.1172, 0.108), 0.0007, 2, 0); _add_zip_pull(bm_z, (0.145, -0.094, 0.198), 0.20, -0.20, 0); _add_zip_pull(bm_z, (0.191, -0.015, 0.232), 0.18, -1.45, 0); _add_zip_pull(bm_z, (0.092, -0.1185, 0.108), 0.12, 0.0, 0); _bm_to_obj(bm_z, "P13_Shot1_ZipperPulls", col, [mats["zipper"]], parent=root)
    bm_h, ns_h, z_h, y_h = bmesh.new(), 24, C.Z_LINE - C.Z_DESK, -0.093; ch = bm_h.verts.new((0.0, y_h + 0.005, z_h))
    r0 = [bm_h.verts.new((0.0062 * (1.0 + 0.10 * math.sin(11 * a)) * math.cos(a), y_h + 0.004, z_h + 0.0062 * (1.0 + 0.10 * math.sin(11 * a)) * math.sin(a))) for k in range(ns_h) for a in (2 * math.pi * k / ns_h,)]
    r1 = [bm_h.verts.new((0.0125 * (1.0 + 0.08 * math.cos(13 * a)) * math.cos(a), y_h - 0.0022, z_h + 0.0125 * (1.0 + 0.08 * math.cos(13 * a)) * math.sin(a))) for k in range(ns_h) for a in (2 * math.pi * k / ns_h,)]
    for k in range(ns_h):
        for f, mi in ((bm_h.faces.new((ch, r0[(k + 1) % ns_h], r0[k])), 0), (bm_h.faces.new((r0[k], r0[(k + 1) % ns_h], r1[(k + 1) % ns_h], r1[k])), 1)): f.material_index, f.smooth = mi, True
    ho = _bm_to_obj(bm_h, "P13_Shot1_PackEntryHole", col, [mats["scorch"], mats["pack_trim"]], parent=root); f_h, f_rw = int(C.EV["lap1_hit"]), int(C.EV["rewind_start"])
    for fr, sc in ((1, 0.001), (f_h - 2, 0.001), (f_h, 0.92), (f_h + 3, 1.0), (f_rw + 24, 1.0), (f_rw + 36, 0.001)): ho.scale = (sc, sc, sc); ho.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ho, "BEZIER", handle_type="AUTO_CLAMPED"); return root
def _build_lipo_pcb_cutaway(lap2: Any, col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """188x100mm CNC +Y window on Laptop #2: dark emerald PCB + SMDs, copper heatpipe, charcoal Li-Po & recessed <=2mm dark bevel."""
    dz_l, wx, hz = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), 0.094, 0.050; zc = dz_l - 0.004
    for o in list(lap2.children_recursive):
        if o.type != "MESH" or "MachinedDetails" in o.name or "screen" in o.name.lower(): continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        for co_p, no_p in (((-wx, 0.0, 0.0), (1.0, 0.0, 0.0)), ((wx, 0.0, 0.0), (-1.0, 0.0, 0.0)), ((0.0, 0.0, zc - hz), (0.0, 0.0, 1.0)), ((0.0, 0.0, zc + hz), (0.0, 0.0, -1.0))):
            hi_f = [f for f in bm.faces if f.calc_center_median().y > 0.0042]
            if hi_f: bmesh.ops.bisect_plane(bm, geom=list(hi_f) + list({e for f in hi_f for e in f.edges}) + list({v for f in hi_f for v in f.verts}), plane_co=co_p, plane_no=no_p, use_snap_center=False, clear_inner=False, clear_outer=False)
        kill = [f for f in bm.faces if f.calc_center_median().y > 0.0042 and abs(f.calc_center_median().x) < wx - 0.0004 and (zc - hz + 0.0004) < f.calc_center_median().z < (zc + hz - 0.0004)]
        if kill: bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(o.data); o.data.update(); bm.free()
    bm_b = bmesh.new()
    _add_box(bm_b, (2 * wx + 0.004, 0.0022, 2 * hz + 0.004), (0.0, 0.0004, zc), 0.0005, 1, 0); _add_box(bm_b, (2 * wx - 0.004, 0.0028, 0.028), (0.0, 0.0036, zc + 0.036), 0.0004, 1, 1)
    _add_box(bm_b, (0.168, 0.0040, 0.0076), (0.0, 0.0060, zc + 0.043), 0.0016, 2, 2); _add_box(bm_b, (0.026, 0.0038, 0.015), (-0.058, 0.0054, zc + 0.037), 0.0012, 2, 2)
    for ix, sx, sz in ((-0.074, 0.011, 0.009), (-0.024, 0.018, 0.012), (0.006, 0.014, 0.011), (0.034, 0.016, 0.012), (0.062, 0.012, 0.009), (0.080, 0.009, 0.008)): _add_box(bm_b, (sx, 0.0024, sz), (ix, 0.0054, zc + 0.033), 0.0004, 1, 0)
    for bx, bw in ((-0.060, 0.056), (0.0, 0.057), (0.060, 0.056)): _add_box(bm_b, (bw, 0.0056, 0.066), (bx, 0.0046, zc - 0.014), 0.0016, 3, 3)
    for kx in (-0.090, -0.030, 0.030, 0.090): _add_box(bm_b, (0.0022, 0.0044, 0.064), (kx, 0.0038, zc - 0.014), 0.0003, 1, 4)
    _add_box(bm_b, (0.182, 0.0044, 0.0024), (0.0, 0.0038, zc + 0.020), 0.0003, 1, 4); _add_box(bm_b, (0.042, 0.0010, 0.022), (-0.060, 0.0074, zc - 0.026), 0.0003, 1, 6)
    for fx, fz, fw, fh in ((0.0, zc + hz + 0.0008, 2 * wx + 0.0036, 0.0018), (0.0, zc - hz - 0.0008, 2 * wx + 0.0036, 0.0018), (-wx - 0.0008, zc, 0.0018, 2 * hz + 0.0036), (wx + 0.0008, zc, 0.0018, 2 * hz + 0.0036)): _add_box(bm_b, (fw, 0.0034, fh), (fx, 0.0044, fz), 0.0004, 2, 0)
    bay_o = _bm_to_obj(bm_b, "P13_Lap2_LiPo_PCB_Bay", col, [mats["dark"], mats["pcb"], mats["copper"], mats["lipo"], mats["kapton"], mats["alu"], mats["label"]], parent=lap2)
    bm_sl, ns_e = bmesh.new(), 28; c_sl = bm_sl.verts.new((0.0, 0.00705, dz_l)); _jag = lambda a: 1.0 + 0.24 * math.sin(5 * a + 0.4) + 0.16 * math.cos(9 * a - 0.5) + 0.10 * math.sin(13 * a)
    r_in_s = [bm_sl.verts.new((0.0038 * _jag(a) * math.cos(a), 0.00772, dz_l + 0.0128 * _jag(a) * math.sin(a))) for k in range(ns_e) for a in (2 * math.pi * k / float(ns_e),)]
    r_out_s = [bm_sl.verts.new((0.0072 * _jag(a + 0.2) * math.cos(a), 0.00786, dz_l + 0.0170 * _jag(a + 0.2) * math.sin(a))) for k in range(ns_e) for a in (2 * math.pi * k / float(ns_e),)]
    for k in range(ns_e):
        kn = (k + 1) % ns_e
        for f, mi in ((bm_sl.faces.new((c_sl, r_in_s[k], r_in_s[kn])), 2), (bm_sl.faces.new((r_in_s[k], r_in_s[kn], r_out_s[kn], r_out_s[k])), 1)): f.material_index, f.smooth = mi, True
    for ang in (0.35, 1.48, 3.42, 4.68):
        rows = [(bm_sl.verts.new((rr * math.cos(ang - da), yy, dz_l + rr * 1.45 * math.sin(ang - da))), bm_sl.verts.new((rr * math.cos(ang + da), yy, dz_l + rr * 1.45 * math.sin(ang + da)))) for yy, rr, da in ((0.00778, 0.0044, 0.26), (0.00855, 0.0072, 0.22), (0.00830, 0.0096, 0.12))]
        for i in range(len(rows) - 1): f = bm_sl.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0])); f.material_index, f.smooth = (1 if i == 0 else 0), True
    sl_o = _bm_to_obj(bm_sl, "P13_LiPo_SliceTear", col, [mats["lipo"], mats["scorch"], mats["void_pit"]], parent=lap2); sl_o.modifiers.new("FoilThk", "SOLIDIFY").thickness = 0.00018
    f_sl, f_rw = int(C.EV["battery_slice"]), int(C.EV["rewind_start"])
    for fr, sc in ((1, 0.001), (f_sl - 3, 0.001), (f_sl, 0.88), (f_sl + 6, 1.0), (f_rw, 1.0), (f_rw + 18, 0.001)): sl_o.scale = (sc, sc, sc); sl_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sl_o, "BEZIER", handle_type="AUTO_CLAMPED"); bm_em = bmesh.new(); bmesh.ops.create_uvsphere(bm_em, u_segments=28, v_segments=16, radius=1.0, matrix=Matrix.Translation((0.0, 0.00740, dz_l)) @ Matrix.Diagonal((0.0034, 0.00028, 0.0110, 1.0)))
    for f in bm_em.faces: f.material_index, f.smooth = 0, True
    em_o = _bm_to_obj(bm_em, "P13_LiPo_EmberGlow", col, [mats["ember"]], parent=lap2); em_o.visible_shadow = False
    for fr, val in ((1, 0.0), (f_sl + 8, 0.0), (450, 0.72), (int(C.EV["short_spark"]) + 6, 0.86), (int(C.EV["fire_jet"]) + 16, 0.94), (f_rw, 0.48), (f_rw + 20, 0.0)): mats["ember_fac"].default_value = val; mats["ember_fac"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(mats["ember"].node_tree, "BEZIER", handle_type="AUTO_CLAMPED"); return {"bay": bay_o, "slice": sl_o, "ember": em_o}
def _build_entry_spall(name: str, parent: Any, col: Any, dz_l: float, f_hit: int, f_r0: int, f_r1: int, mats: dict[str, Any], both_sides: bool = True, hero_crater: bool = False) -> Any:
    """48-seg smooth layered torn-aluminum entry crater with green/gold PCB & cracked dark glass depth (zero black void)."""
    bm, n_s, y_f, y_b = bmesh.new(), (48 if hero_crater else 32), (-0.0026 if hero_crater else -0.0024), 0.0067
    spec = ((0.0062, -0.00035, 5, 0.10), (0.0082, -0.00105, 2, 0.14), (0.0098, -0.00245, 2, 0.15), (0.0130, -0.00180, 3, 0.12), (0.0170, -0.00045, 0, 0.08), (0.0212, 0.00015, 0, 0.04)) if hero_crater else ((0.0044, 0.0052, 1, 0.05), (0.0062, 0.0018, 1, 0.08), (0.0080, -0.0016, 3, 0.10), (0.0104, -0.0018, 2, 0.09), (0.0142, -0.0004, 4, 0.05), (0.0205, 0.0001, 0, 0.0))
    rings = [[bm.verts.new((rr * j * math.cos(a), y_f + dy * j, rr * j * math.sin(a))) for k in range(n_s) for a in (2 * math.pi * k / n_s,) for j in (1.0 + jag * (0.45 * math.sin(11 * a + 0.3) + 0.35 * math.cos(17 * a - 0.6) + 0.20 * math.sin(23 * a)),)] for rr, dy, _, jag in spec]
    c_bore = bm.verts.new((0.0, y_f + (-0.00012 if hero_crater else 0.0062), 0.0))
    for k in range(n_s): f = bm.faces.new((c_bore, rings[0][(k + 1) % n_s], rings[0][k])); f.material_index, f.smooth = (4 if hero_crater else 1), True
    for i in range(len(rings) - 1):
        for k in range(n_s): kn = (k + 1) % n_s; f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = spec[i][2], True
    if hero_crater:
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12.0 + 0.04, 2 * math.pi * (k + 1.0) / 12.0 - 0.04; am = 0.5 * (a0 + a1)
            pts = ((0.0092 * math.cos(a0), y_f - 0.0012, 0.0092 * math.sin(a0)), (0.0092 * math.cos(a1), y_f - 0.0012, 0.0092 * math.sin(a1)), (0.0124 * math.cos(a1 - 0.05), y_f - 0.0031, 0.0124 * math.sin(a1 - 0.05)), (0.0134 * math.cos(am), y_f - 0.0039, 0.0134 * math.sin(am)), (0.0124 * math.cos(a0 + 0.05), y_f - 0.0031, 0.0124 * math.sin(a0 + 0.05)))
            vf = [bm.verts.new(p) for p in pts]; f1 = bm.faces.new((vf[0], vf[1], vf[2], vf[4])); f2 = bm.faces.new((vf[4], vf[2], vf[3])); f1.material_index = f2.material_index = (2 if k % 3 != 0 else 3); f1.smooth = f2.smooth = True
        for k in range(6):
            a0, a1 = 2 * math.pi * k / 6.0 + 0.12, 2 * math.pi * k / 6.0 + 0.52; am = 0.5 * (a0 + a1)
            vs = [bm.verts.new(p) for p in ((0.0078 * math.cos(a0), y_f - 0.0010, 0.0078 * math.sin(a0)), (0.0078 * math.cos(a1), y_f - 0.0010, 0.0078 * math.sin(a1)), (0.0040 * math.cos(am), y_f - (0.0016 if k % 2 == 0 else 0.0007), 0.0040 * math.sin(am)))]
            fg = bm.faces.new(vs); fg.material_index, fg.smooth = 5, False
    if both_sides:
        r_ex = [bm.verts.new((0.0068 * math.cos(2 * math.pi * k / 16), y_b + 0.0028, 0.0068 * math.sin(2 * math.pi * k / 16))) for k in range(16)]; c_ex = bm.verts.new((0.0, y_b - 0.0015, 0.0))
        for k in range(16): f = bm.faces.new((c_ex, r_ex[k], r_ex[(k + 1) % 16])); f.material_index, f.smooth = 1, True
    o = _bm_to_obj(bm, name, col, [mats["alu"], mats["scorch"], mats["alu_tear"], mats["alu_petal"], mats["pcb" if hero_crater else "char_slit"], mats["crack_glass"]], parent=parent, loc=(0.0, 0.0, dz_l))
    for fr, sc in ([(1, 0.001), (f_hit - 1, 0.001), (f_hit, 0.36 if hero_crater else 0.72), (f_hit + 2, 1.0)] + ([(f_r0, 1.0), (f_r1, 0.001)] if f_r0 > f_hit else [])): o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); return o
def _build_shell3_dome_and_slug(lap3: Any, col: Any, C: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Seamless Space-Grey dome (1027..1236, 100% locked 1094) + local apex 6-petal rupture & copper slug (1095+, zero backplate pop)."""
    dz_l, y_p, r_h, r_max = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), 0.00705, 0.0132, 0.050
    _dh = lambda dx, dz: (0.0148 / (1.0 + (math.hypot(dx, dz) / 0.024) ** 2.5)) * ((1.0 - min(1.0, math.hypot(dx, dz) / r_max) ** 2) ** 2.4)
    _set_planar_uv = lambda bm_: (uv_l := bm_.loops.layers.uv.verify(), [[setattr(lp[uv_l], "uv", ((lp.vert.co.x + 0.16) / 0.32, (lp.vert.co.z + 0.12) / 0.24)) for lp in f.loops] for f in bm_.faces])
    xs = [-0.152, -0.110, -0.072, -0.048] + [-0.040 + 0.080 * i / 24.0 for i in range(25)] + [0.048, 0.072, 0.110, 0.152]
    zs = [-0.106, -0.070, -0.036, dz_l - 0.048] + [dz_l - 0.040 + 0.080 * i / 24.0 for i in range(25)] + [dz_l + 0.048, 0.084, 0.104]
    bm_a = bmesh.new(); grid = [[bm_a.verts.new((x, y_p - (0.0005 if (ix in (0, len(xs) - 1) or iz in (0, len(zs) - 1)) else 0.0), z)) for ix, x in enumerate(xs)] for iz, z in enumerate(zs)]
    for iz in range(len(zs) - 1):
        for ix in range(len(xs) - 1): bm_a.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])).smooth = True
    _set_planar_uv(bm_a); dome = _bm_to_obj(bm_a, "P13_Shell3_SolidDomePlate", col, [mats["alu"]], parent=lap3); sub_d = dome.modifiers.new("Sub", "SUBSURF"); sub_d.levels, sub_d.render_levels = 2, 2
    dome.shape_key_add(name="Basis", from_mix=False); sk_d = dome.shape_key_add(name="ExitCraterDome", from_mix=False)
    for i, v in enumerate(dome.data.vertices): sk_d.data[i].co = Vector((v.co.x, v.co.y + _dh(v.co.x, v.co.z - dz_l), v.co.z))
    f_h, f_end = int(C.EV["shell3_hit"]), int(C.PACK_HOIST_FRAME) - 1
    for fr in sorted({1, int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), f_h - 2, *range(f_h, 1099), f_end}): sk_d.value = float(C.shell3_dent_at(fr)); sk_d.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(dome.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    bm_b, n_s = bmesh.new(), 48
    c_plug = bm_b.verts.new((0.0, y_p + 0.0150, dz_l)); plug_r = [bm_b.verts.new((0.0136 * math.cos(2 * math.pi * k / n_s), y_p + _dh(0.0136 * math.cos(2 * math.pi * k / n_s), 0.0136 * math.sin(2 * math.pi * k / n_s)) + 0.0004, dz_l + 0.0136 * math.sin(2 * math.pi * k / n_s))) for k in range(n_s)]
    for k in range(n_s): f = bm_b.faces.new((c_plug, plug_r[k], plug_r[(k + 1) % n_s])); f.material_index, f.smooth = 1, True
    p_raw: list[tuple[Any, Vector]] = []
    for k in range(6):
        a0, a1 = 2 * math.pi * k / 6.0 + 0.04, 2 * math.pi * (k + 1.0) / 6.0 - 0.04; am, jg = 0.5 * (a0 + a1), 1.0 + 0.08 * (1 if k % 2 == 0 else -1)
        b0, b1 = Vector((r_h * math.cos(a0), y_p + _dh(r_h * math.cos(a0), r_h * math.sin(a0)), dz_l + r_h * math.sin(a0))), Vector((r_h * math.cos(a1), y_p + _dh(r_h * math.cos(a1), r_h * math.sin(a1)), dz_l + r_h * math.sin(a1)))
        m0c, m1c = Vector((0.0155 * math.cos(a0 + 0.05), y_p + 0.0148, dz_l + 0.0155 * math.sin(a0 + 0.05))), Vector((0.0155 * math.cos(a1 - 0.05), y_p + 0.0148, dz_l + 0.0155 * math.sin(a1 - 0.05)))
        m0o, m1o = Vector((0.0185 * math.cos(a0 + 0.06), y_p + 0.0176, dz_l + 0.0185 * math.sin(a0 + 0.06))), Vector((0.0185 * math.cos(a1 - 0.06), y_p + 0.0176, dz_l + 0.0185 * math.sin(a1 - 0.06)))
        t0c, t1c = Vector((0.0172 * math.cos(a0 + 0.14), y_p + 0.0182, dz_l + 0.0172 * math.sin(a0 + 0.14))), Vector((0.0172 * math.cos(a1 - 0.14), y_p + 0.0182, dz_l + 0.0172 * math.sin(a1 - 0.14)))
        t0o, t1o = Vector((0.0242 * jg * math.cos(a0 + 0.13), y_p + 0.0216 * jg, dz_l + 0.0242 * jg * math.sin(a0 + 0.13))), Vector((0.0234 * (2.0 - jg) * math.cos(a1 - 0.13), y_p + 0.0222 * (2.0 - jg), dz_l + 0.0234 * (2.0 - jg) * math.sin(a1 - 0.13)))
        ind = Vector((-math.cos(am), -0.42, -math.sin(am))).normalized() * 0.0024; vf, vb = [bm_b.verts.new(p) for p in (b0, b1, m1c, t1c, t0c, m0c)], [bm_b.verts.new(p + ind) for p in (b0, b1, m1c, t1c, t0c, m0c)]
        for f, mi in ((bm_b.faces.new((vf[0], vf[1], vf[2], vf[5])), 0), (bm_b.faces.new((vf[5], vf[2], vf[3], vf[4])), 0), (bm_b.faces.new((vb[5], vb[2], vb[1], vb[0])), 1), (bm_b.faces.new((vb[4], vb[3], vb[2], vb[5])), 1)): f.material_index, f.smooth = mi, True
        for i in range(6): j = (i + 1) % 6; f = bm_b.faces.new((vf[i], vf[j], vb[j], vb[i])); f.material_index, f.smooth = 2, True
        for vo, vi_, po in ((vf[2], vb[2], m1o), (vf[3], vb[3], t1o), (vf[4], vb[4], t0o), (vf[5], vb[5], m0o)): p_raw.extend([(vo, po), (vi_, po + ind)])
    bm_b.verts.index_update(); p_verts = [(v.index, po) for v, po in p_raw]; _set_planar_uv(bm_b)
    star = _bm_to_obj(bm_b, "P13_Shell3_StarCrackPlate", col, [mats["alu"], mats["scorch"], mats["alu_tear"], mats["alu_petal"]], parent=lap3)
    sub_st = star.modifiers.new("Sub", "SUBSURF"); sub_st.levels, sub_st.render_levels, sub_st.boundary_smooth = 2, 2, "PRESERVE_CORNERS"
    star.shape_key_add(name="Basis", from_mix=False); sk_s = star.shape_key_add(name="StarOpen", from_mix=False)
    for vi, po in p_verts: sk_s.data[vi].co = po
    for fr, val in ((1095, 0.45), (1096, 0.80), (1098, 1.0), (f_end, 1.0)): sk_s.value = val; sk_s.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(star.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    bm_sl, ns_u, ns_v = bmesh.new(), 48, 12; c_bk = bm_sl.verts.new((0.0, -0.0085, 0.0)); bk_r = [bm_sl.verts.new((0.0124 * math.cos(2 * math.pi * k / ns_u), -0.0080, 0.0124 * math.sin(2 * math.pi * k / ns_u))) for k in range(ns_u)]
    for k in range(ns_u): f = bm_sl.faces.new((c_bk, bk_r[k], bk_r[(k + 1) % ns_u])); f.material_index, f.smooth = 2, True
    sr = [[bm_sl.verts.new((rr * (1.0 + 0.065 * math.cos(5 * a) + 0.030 * math.sin(8 * a)) * math.cos(a), yy, rr * (1.0 + 0.065 * math.cos(5 * a) + 0.030 * math.sin(8 * a)) * math.sin(a))) for k in range(ns_u) for a in (2 * math.pi * k / ns_u,)] for iv in range(1, ns_v + 1) for th in (0.5 * math.pi * iv / float(ns_v),) for rr in (0.0122 * (max(0.0, math.sin(th)) ** 0.48),) for yy in (0.0062 * (max(0.0, math.cos(th)) ** 1.55),)]
    c_sl = bm_sl.verts.new((0.0, 0.0060, 0.0))
    for k in range(ns_u): kn = (k + 1) % ns_u; f = bm_sl.faces.new((c_sl, sr[0][k], sr[0][kn])); f.material_index, f.smooth = 0, True; f2 = bm_sl.faces.new((sr[-1][k], bk_r[k], bk_r[kn], sr[-1][kn])); f2.material_index, f2.smooth = 0, True
    for iv in range(ns_v - 1):
        for k in range(ns_u): kn = (k + 1) % ns_u; f = bm_sl.faces.new((sr[iv][k], sr[iv + 1][k], sr[iv + 1][kn], sr[iv][kn])); f.material_index, f.smooth = (1 if (iv <= 1 and k % 3 == 0) else 0), True
    slug_o = _bm_to_obj(bm_sl, "P13_Shell3_TrappedPancakeSlug", col, [mats["slug_cu"], mats["slug_ld"], mats["scorch"]], parent=lap3, loc=(0.0, y_p + 0.0168, dz_l))
    sub_sl = slug_o.modifiers.new("Sub", "SUBSURF"); sub_sl.levels, sub_sl.render_levels = 1, 2
    for fr, yy, sc in ((1095, y_p + 0.0128, 0.86), (1096, y_p + 0.0154, 0.96), (1098, y_p + 0.0172, 1.02), (f_end, y_p + 0.0172, 1.02)): slug_o.location, slug_o.scale = (0.0, yy, dz_l), (sc, sc, sc); slug_o.keyframe_insert("location", frame=fr); slug_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(slug_o, "BEZIER", handle_type="AUTO_CLAMPED"); return dome, sk_d, star, slug_o
def _build_closed_backpack_and_straps(col: Any, mats: dict[str, Any], parent: Any, C: Any, tf: int) -> tuple[Any, list[Any]]:
    """Structured heavy 3-laptop coyote-tan pack (visibly bulky 3/4 silhouette) + legacy strap placeholder."""
    bp = _mk_empty("P13_Hoist_Backpack", col, loc=(0.0, 0.052, -0.20), parent=parent); bm, n_s = bmesh.new(), 48
    prof = ((0.000, 0.150, 0.088, 0.0), (0.020, 0.178, 0.112, 0.008), (0.075, 0.184, 0.116, 0.014), (0.175, 0.182, 0.114, 0.012), (0.285, 0.174, 0.106, 0.006), (0.370, 0.154, 0.090, 0.000), (0.412, 0.114, 0.064, -0.006), (0.428, 0.064, 0.034, -0.010))
    rings = [[bm.verts.new((rx * sx, yc + ry * sy, z)) for k in range(n_s) for sx, sy in (_se(2 * math.pi * k / n_s, 0.50),)] for z, rx, ry, yc in prof]
    cb, ct = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, -0.010, 0.432))
    for k in range(n_s): kn = (k + 1) % n_s; bm.faces.new((cb, rings[0][kn], rings[0][k])).smooth = bm.faces.new((ct, rings[-1][k], rings[-1][kn])).smooth = True
    for i in range(len(rings) - 1):
        for k in range(n_s): kn = (k + 1) % n_s; bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).smooth = True
    _add_box(bm, (0.256, 0.044, 0.185), (0.0, 0.118, 0.120), 0.010, 3, 0); _add_box(bm, (0.206, 0.008, 0.0085), (0.0, 0.138, 0.182), 0.002, 2, 1); _add_box(bm, (0.212, 0.004, 0.004), (0.0, 0.140, 0.191), 0.001, 1, 2); _add_box(bm, (0.098, 0.016, 0.026), (0.0, -0.006, 0.440), 0.005, 2, 1)
    for sx in (-1.0, 1.0): _add_box(bm, (0.016, 0.034, 0.068), (sx * 0.162, -0.022, 0.148), 0.005, 2, 1)
    shell = _bm_to_obj(bm, "P13_Hoist_PackShell", col, [mats["pack"], mats["pack_trim"], mats["stitch"]], parent=bp); sub = shell.modifiers.new("Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 2
    bm_z = bmesh.new(); _add_box(bm_z, (0.196, 0.0036, 0.0028), (0.0, 0.141, 0.182), 0.0007, 2, 0); _add_zip_pull(bm_z, (0.086, 0.143, 0.182), -0.15, math.pi, 0); _add_zip_pull(bm_z, (0.132, 0.066, 0.360), -0.2, math.pi * 0.75, 0); _bm_to_obj(bm_z, "P13_Hoist_ZipperPulls", col, [mats["zipper"]], parent=bp)
    def _strap_pts(raw_pts: tuple[tuple[float, float, float], ...], sgn: float) -> list[Vector]:
        ctrl, ctr_h, out = [Vector(p) for p in raw_pts], Vector((sgn * 0.088, -0.165, 0.258)), []
        pts = [ctrl[0]] + [0.5 * ((2 * ctrl[i]) + (-ctrl[max(0, i - 1)] + ctrl[i + 1]) * t + (2 * ctrl[max(0, i - 1)] - 5 * ctrl[i] + 4 * ctrl[i + 1] - ctrl[min(len(ctrl) - 1, i + 2)]) * t * t + (-ctrl[max(0, i - 1)] + 3 * ctrl[i] - 3 * ctrl[i + 1] + ctrl[min(len(ctrl) - 1, i + 2)]) * t * t * t) for i in range(len(ctrl) - 1) for t in (0.25, 0.50, 0.75, 1.0)]
        for idx, pt in enumerate(pts):
            u, tan = idx / float(len(pts) - 1), (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
            rad = pt - ctr_h; nrm = (rad - tan * rad.dot(tan)); nrm = nrm.normalized() if nrm.length > 1e-4 else Vector((0.0, -1.0, 0.0)); lat = tan.cross(nrm).normalized()
            w_h, t_h = (0.020 if u < 0.76 else SA.lerp(0.020, 0.014, (u - 0.76) / 0.24)), (0.0044 if u < 0.76 else SA.lerp(0.0044, 0.0032, (u - 0.76) / 0.24))
            out.extend([pt + lat * (w_h * sx) + nrm * (t_h * sy) for k in range(16) for sx, sy in (_se(2 * math.pi * k / 16.0, 0.45),)])
        return out
    straps, f_bc = [], int(C.EV["back_crick"])
    specs = (("L", 1.0, ((0.092, -0.056, 0.348), (0.126, -0.124, 0.399), (0.135, -0.180, 0.416), (0.144, -0.251, 0.375), (0.148, -0.288, 0.297), (0.148, -0.291, 0.215), (0.172, -0.262, 0.142), (0.188, -0.155, 0.122), (0.148, -0.048, 0.115)),
              ((0.092, -0.056, 0.348), (0.123, -0.129, 0.390), (0.130, -0.178, 0.397), (0.145, -0.234, 0.364), (0.143, -0.268, 0.289), (0.145, -0.278, 0.219), (0.164, -0.256, 0.142), (0.188, -0.155, 0.122), (0.148, -0.048, 0.115)),
              ((0.092, -0.056, 0.348), (0.126, -0.126, 0.396), (0.132, -0.179, 0.403), (0.145, -0.235, 0.365), (0.144, -0.262, 0.289), (0.143, -0.270, 0.218), (0.161, -0.251, 0.143), (0.194, -0.156, 0.122), (0.148, -0.048, 0.115))),
             ("R", -1.0, ((-0.092, -0.056, 0.345), (-0.124, -0.126, 0.381), (-0.133, -0.184, 0.409), (-0.143, -0.266, 0.377), (-0.147, -0.293, 0.296), (-0.141, -0.283, 0.219), (-0.154, -0.252, 0.142), (-0.167, -0.157, 0.120), (-0.148, -0.048, 0.110)),
              ((-0.092, -0.056, 0.345), (-0.122, -0.128, 0.377), (-0.127, -0.184, 0.389), (-0.143, -0.242, 0.360), (-0.143, -0.270, 0.289), (-0.142, -0.278, 0.215), (-0.152, -0.248, 0.136), (-0.172, -0.155, 0.118), (-0.148, -0.048, 0.110)),
              ((-0.092, -0.056, 0.345), (-0.122, -0.127, 0.378), (-0.126, -0.183, 0.389), (-0.141, -0.238, 0.359), (-0.144, -0.261, 0.291), (-0.137, -0.267, 0.219), (-0.139, -0.238, 0.134), (-0.164, -0.154, 0.119), (-0.148, -0.048, 0.110))))
    for side, sgn, p1290, p1326, p1440 in specs:
        v0, v1, v2 = _strap_pts(p1290, sgn), _strap_pts(p1326, sgn), _strap_pts(p1440, sgn); bm_st, n_r = bmesh.new(), len(v0) // 16; sr = [[bm_st.verts.new(v0[ri * 16 + k]) for k in range(16)] for ri in range(n_r)]
        for i in range(n_r - 1):
            for k in range(16): kn = (k + 1) % 16; f = bm_st.faces.new((sr[i][k], sr[i][kn], sr[i + 1][kn], sr[i + 1][k])); f.material_index, f.smooth = (1 if k in (0, 7) else 0), True
        for end_ring, flip in ((sr[0], True), (sr[-1], False)): bm_st.faces.new(list(reversed(end_ring)) if flip else end_ring).smooth = True
        st_o, off1, off2 = _bm_to_obj(bm_st, f"P13_ShoulderStrap_{side}", col, [mats["pack"], mats["stitch"]], parent=bp), Vector(p1326[4]) - Vector(p1290[4]), Vector(p1440[4]) - Vector(p1290[4])
        st_o.shape_key_add(name="Basis", from_mix=False); sk1, sk2 = st_o.shape_key_add(name="Fit1326", from_mix=False), st_o.shape_key_add(name="Fit1440", from_mix=False)
        for i in range(len(v0)): sk1.data[i].co, sk2.data[i].co = v1[i] - off1, v2[i] - off2
        for fr, loc, w1, w2 in ((1, Vector(), 0.0, 0.0), (int(C.PACK_HOIST_FRAME), Vector(), 0.0, 0.0), (1290, Vector(), 0.0, 0.0), (f_bc, off1, 1.0, 0.0), (1386, 0.5 * (off1 + off2), 0.45, 0.55), (tf, off2, 0.0, 1.0)):
            st_o.location, sk1.value, sk2.value = loc, w1, w2; st_o.keyframe_insert("location", frame=fr); sk1.keyframe_insert("value", frame=fr); sk2.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(st_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(st_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); straps.append(st_o)
    return bp, straps
def build_laptops_and_backpack(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Assemble Shot 1 tall dark-navy pack + 2 laptops/Li-Po, Beat 3..6A 3-laptop stack + dome/slug, Beat 6B hoist."""
    tf, mats = int(C.TOTAL_FRAMES), _build_materials(env_root)
    dz_l, z_lap_c, tpl = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z, _load_laptop_template(col, C, mats)
    shot1_root = _mk_empty("P13_Shot1_Root", col); bp_s1 = _build_unzipped_backpack(col, C, mats, shot1_root)
    lap1_s1, lap2_s1 = _clone_laptop(tpl, "P13_Shot1_Laptop1", col, shot1_root, (0.0, C.Y_LAP1_SHOT1, z_lap_c)), _clone_laptop(tpl, "P13_Shot1_Laptop2", col, shot1_root, (0.0, C.Y_LAP2_SHOT1, z_lap_c))
    tear1 = _build_entry_spall("P13_Lap1_Tear", lap1_s1, col, dz_l, int(C.EV["lap1_hit"]), int(C.EV["rewind_start"]) + 32, int(C.EV["rewind_start"]) + 42, mats, both_sides=True, hero_crater=True)
    tear2 = _build_entry_spall("P13_Lap2_Tear", lap2_s1, col, dz_l, int(C.EV["lap2_hit"]), int(C.EV["rewind_start"]) + 16, int(C.EV["rewind_start"]) + 28, mats, both_sides=False)
    lipo = _build_lipo_pcb_cutaway(lap2_s1, col, C, mats); _vis_tree(shot1_root, [(1, int(C.BEATS["2B_REWIND_TRACK"][1]))], tf); SA.keyframe_visibility(lipo["ember"], [(int(C.EV["battery_slice"]) + 8, int(C.EV["rewind_start"]) + 22)], total_frames=tf)
    stack_root = _mk_empty("P13_Stack_Root", col); h_b, y_m, dp = C.Z_LAPTOP_BASE - C.Z_DESK, 0.5 * (C.Y_STACK_FRONT + C.Y_STACK_BACK), (C.Y_STACK_BACK - C.Y_STACK_FRONT) + 0.036
    bm_cr = bmesh.new(); _add_box(bm_cr, (0.352, dp, h_b), (0.0, y_m, C.Z_DESK + 0.5 * h_b), 0.0022, 2, 0)
    for sy in (C.Y_STACK_FRONT - 0.011, C.Y_STACK_BACK + 0.011): _add_box(bm_cr, (0.344, 0.010, 0.022), (0.0, sy, C.Z_LAPTOP_BASE + 0.011), 0.0018, 2, 0)
    for sx in (-0.165, 0.165): _add_box(bm_cr, (0.010, dp * 0.94, 0.026), (sx, y_m, C.Z_LAPTOP_BASE + 0.013), 0.0018, 2, 0); _add_box(bm_cr, (0.014, 0.018, 0.014), (sx * 1.07, C.Y_STACK_FRONT - 0.011, C.Z_LAPTOP_BASE + 0.012), 0.002, 2, 1)
    cradle = _bm_to_obj(bm_cr, "P13_MachinedBenchCradle", col, [mats["dark"], mats["alu"]], parent=stack_root)
    f_st0, f_st1, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.PACK_HOIST_FRAME) - 1, int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
    kfs_st = sorted({1, f_st0, *range(f_st0, int(C.EV["stack_lock"]) + 4, 2), int(C.EV["stack_lock"]) + 6, f_st1}); stack_laps, stencils = [], []
    for i in range(int(C.N_LAPTOPS_STACK)):
        lap = _clone_laptop(tpl, f"P13_Stack_Laptop{i + 1}", col, stack_root, C.stack_laptop_pos_at(i, f_st0))
        fd = bpy.data.curves.new(f"P13_Stencil_{i + 1}", type="FONT"); fd.body, fd.size, fd.extrude, fd.align_x, fd.align_y = f"#{i + 1}", 0.0125, 0.00035, "CENTER", "CENTER"; fd.materials.append(mats["stencil"])
        st = bpy.data.objects.new(f"P13_TopStencil_{i + 1}", fd); st.location = (0.095 - 0.028 * i, 0.0, C.LAPTOP_HALF_Z + 0.0004); col.objects.link(st); st.parent = lap; stencils.append(st)
        SA.animate_world_handoff(lap, lambda fr, idx=i: C.stack_laptop_pos_at(idx, fr), kfs_st, interp="BEZIER", total_frames=tf); stack_laps.append(lap)
    _vis_tree(tpl, [], tf); _build_entry_spall("P13_Stack_Lap1_Entry", stack_laps[0], col, dz_l, int(C.EV["stack_entry"]), 0, 0, mats, both_sides=True); _build_entry_spall("P13_Stack_Lap2_Entry", stack_laps[1], col, dz_l, int(C.EV["shell2_hit"]), 0, 0, mats, both_sides=True)
    dent_obj, dent_sk, star_obj, slug_obj = _build_shell3_dome_and_slug(stack_laps[2], col, C, mats); _vis_tree(stack_root, [(f_st0, f_xr0 - 1), (f_xr1 + 1, f_st1)], tf)
    SA.keyframe_visibility(dent_obj, [(f_st0, f_xr0 - 1), (f_xr1 + 1, f_st1)], total_frames=tf); SA.keyframe_visibility(star_obj, [(1095, f_st1)], total_frames=tf); SA.keyframe_visibility(slug_obj, [(1095, f_st1)], total_frames=tf)
    hoist_root = _mk_empty("P13_HoistPack_Root", col); bp_h, straps = _build_closed_backpack_and_straps(col, mats, hoist_root, C, tf); p0, p1 = (-0.016, 1.335, 0.945), (-0.010, 1.352, 1.045)
    def _hoist_traj(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        u, f_bc = SA.smoothstep(float(C.PACK_HOIST_FRAME), 1290.0, fr), float(C.EV["back_crick"]); arc, slump = math.sin(math.pi * u), SA.smoothstep(f_bc, float(tf), fr); sway = 0.002 * math.sin(0.08 * max(0.0, fr - f_bc)) * slump
        return ((SA.lerp(p0[0], p1[0], u) - 0.006 * arc - 0.008 * slump, SA.lerp(p0[1], p1[1], u) - 0.028 * slump, SA.lerp(p0[2], p1[2], u) + 0.006 * arc - 0.0415 * slump + sway), (math.radians(1.2 * arc + 1.2 * slump), math.radians(-1.0 * arc), math.radians(1.0 * arc + 1.2 * slump)))
    SA.animate_world_handoff(hoist_root, _hoist_traj, sorted({1, int(C.PACK_HOIST_FRAME), *range(int(C.PACK_HOIST_FRAME), tf + 1, 6), int(C.EV["back_crick"]), 1290, 1356, 1386, 1416, tf}), interp="BEZIER", total_frames=tf); _vis_tree(hoist_root, [(int(C.PACK_HOIST_FRAME), tf)], tf)
    return {"shot1_root": shot1_root, "backpack_shot1": bp_s1, "shot1_laptops": [lap1_s1, lap2_s1], "lipo_bay": lipo["bay"], "lipo_slice": lipo["slice"], "shot1_tears": [tear1, tear2], "stack_root": stack_root, "cradle": cradle, "stack_laptops": stack_laps, "stencils": stencils, "shell3_dent_obj": dent_obj, "shell3_dent_sk": dent_sk, "shell3_split_obj": star_obj, "shell3_slug_obj": slug_obj, "hoist_pack_root": hoist_root, "hoist_backpack": bp_h, "hoist_straps": straps, "materials": mats}
