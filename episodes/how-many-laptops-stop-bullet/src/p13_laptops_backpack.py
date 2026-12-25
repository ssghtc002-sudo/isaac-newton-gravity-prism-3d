"""p13_laptops_backpack.py — S3-13 BlendKit Backpack, 14" CNC Aluminum Laptops, Li-Po Cutaway & Shell #3 Dome."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

BK_BACKPACK_IDS = ("639cf1dc-24e8-46db-a181-6082910b72c2", "fa971768-8e7e-49dd-93e5-c225b578899e")
BK_LAPTOP_ID = "e68dc9f3-b6cb-4088-9960-6ec8182c1871"
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location = "PLAIN_AXES", 0.05, loc
    col.objects.link(o)
    if parent is not None: o.parent = parent
    return o
def _vis_tree(root: Any, windows: list[tuple[int, int]], tf: int) -> None:
    for o in [root, *root.children_recursive]: SA.keyframe_visibility(o, windows, total_frames=tf)
def _strip_stray(root: Any) -> None:
    bpy.context.view_layer.update()
    for o in list(root.children_recursive):
        if o.type in ("CAMERA", "LIGHT") or (o.type == "MESH" and max(o.dimensions.x, o.dimensions.y, o.dimensions.z) > 18.0):
            bpy.data.objects.remove(o, do_unlink=True)
def _world_bbox(root: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mn, mx, ok = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9)), False
    for o in [root, *root.children_recursive]:
        if o.type == "MESH":
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c); ok = True
                mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
                mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
    return (mn, mx) if ok else (Vector((-0.05, -0.05, -0.05)), Vector((0.05, 0.05, 0.05)))
def _bm_to_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    """Blender 5.3 safe: append mesh.materials BEFORE bm.to_mesh(mesh)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats: mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
    o = bpy.data.objects.new(name, mesh); o.location = loc; col.objects.link(o)
    if parent is not None: o.parent = parent
    return o
def _add_box(bm: Any, sz: tuple[float, float, float], ctr: tuple[float, float, float], bw: float, segs: int, mi: int = 0) -> None:
    prev = set(bm.faces)
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    if bw > 0.0: bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=bw, segments=segs, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in prev: f.material_index, f.smooth = mi, True
def _wire_xray_slice(mat: Any, env_root: Any, C: Any) -> Any:
    """Clone mat & slice +X side transparent strictly during Beat 4B_XRAY_FLATTEN (zero portal occlusion)."""
    m = mat.copy(); m.name = f"{mat.name}_XRaySlice"; nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    surf = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
    f0, f1 = int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
    v_x = nt.nodes.new("ShaderNodeValue"); v_x.name = "XRaySlice"
    for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0), (int(C.TOTAL_FRAMES), 0.0)):
        v_x.outputs[0].default_value = val; v_x.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "CONSTANT")
    tc, sep, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    tc.object, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = env_root, True, -0.026, -0.016
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    geom, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    m1, m2, m3 = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    for nd, op in ((m1, "MAXIMUM"), (m2, "MAXIMUM"), (m3, "MULTIPLY")): nd.operation, nd.use_clamp = op, True
    nt.links.new(geom.outputs["Backfacing"], m1.inputs[0]); nt.links.new(lp.outputs["Is Shadow Ray"], m1.inputs[1])
    nt.links.new(mr.outputs["Result"], m2.inputs[0]); nt.links.new(m1.outputs["Value"], m2.inputs[1])
    nt.links.new(v_x.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs["Value"], m3.inputs[1])
    nt.links.new(m3.outputs["Value"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return m
def _build_materials(env_root: Any, C: Any) -> dict[str, Any]:
    """Local-space Blender 5.3 PBR materials bound to TexCoord(object=env_root).Object."""
    def _pbr(name: str, rgba: tuple[float, ...], metal: float, rough: float, aniso: float = 0.0, sc: tuple[float, ...] = (40.0, 40.0, 40.0), b_str: float = 0.08, b_dst: float = 0.0004, sheen: float = 0.0, coat: float = 0.0, em: tuple[float, ...] | None = None) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, mp, ns = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise"))
        tc.object, mp.inputs["Scale"].default_value = env_root, sc
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.2, 7.0, 0.62
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        mr, bm = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeBump")
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.25, 0.78
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = max(0.04, rough - 0.04), min(0.98, rough + 0.05)
        bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = b_str, b_dst
        nt.links.new(ns.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(ns.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = rgba, metal
        for k, v in (("Anisotropic", aniso), ("Sheen Weight", sheen), ("Coat Weight", coat)):
            if k in bsdf.inputs and v > 0.0: bsdf.inputs[k].default_value = v
        if em is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em, 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    m = {
        "alu": _pbr("Mat_P13_CNC_Aluminum", (0.76, 0.78, 0.81, 1.0), 0.94, 0.20, 0.55, (210.0, 14.0, 18.0), 0.14, 0.00018),
        "dark": _pbr("Mat_P13_DarkAnodized", (0.032, 0.035, 0.040, 1.0), 0.74, 0.36, 0.30, (80.0, 80.0, 80.0), 0.10, 0.0003),
        "rubber": _pbr("Mat_P13_RubberFoot", (0.018, 0.019, 0.022, 1.0), 0.0, 0.78, 0.0, (120.0, 120.0, 120.0), 0.15, 0.0004),
        "lipo": _pbr("Mat_P13_LiPo_Foil", (0.78, 0.80, 0.84, 1.0), 0.92, 0.24, 0.35, (26.0, 26.0, 26.0), 0.22, 0.0006),
        "kapton": _pbr("Mat_P13_KaptonTape", (0.78, 0.44, 0.02, 1.0), 0.08, 0.20, coat=0.65, b_str=0.04),
        "pcb": _pbr("Mat_P13_PCB_Green", (0.014, 0.21, 0.058, 1.0), 0.14, 0.30, sc=(90.0, 90.0, 90.0), b_str=0.12, b_dst=0.00025, coat=0.40),
        "copper": _pbr("Mat_P13_CopperPipe", (0.84, 0.42, 0.19, 1.0), 0.96, 0.18, 0.45, (140.0, 20.0, 20.0), 0.08),
        "pack": _pbr("Mat_P13_BallisticNylon", (0.068, 0.082, 0.108, 1.0), 0.0, 0.86, sc=(160.0, 160.0, 160.0), b_str=0.28, b_dst=0.0006, sheen=0.48),
        "lining": _pbr("Mat_P13_PackLining", (0.14, 0.15, 0.17, 1.0), 0.0, 0.88, sc=(110.0, 110.0, 110.0), b_str=0.20, b_dst=0.0005, sheen=0.42),
        "zipper": _pbr("Mat_P13_YKK_Zipper", (0.58, 0.60, 0.63, 1.0), 0.92, 0.26, b_str=0.10),
        "stencil": _pbr("Mat_P13_StencilInk", (0.045, 0.050, 0.060, 1.0), 0.08, 0.56, b_str=0.03),
        "scorch": _pbr("Mat_P13_ScorchedMetal", (0.075, 0.058, 0.048, 1.0), 0.72, 0.42, sc=(150.0, 150.0, 150.0), b_str=0.35, b_dst=0.0009),
        "ember": _pbr("Mat_P13_LiPo_Ember", (0.18, 0.06, 0.02, 1.0), 0.35, 0.48, em=(1.0, 0.34, 0.02, 1.0)),
    }
    for k in ("alu", "dark", "rubber"): m[f"stack_{k}"] = _wire_xray_slice(m[k], env_root, C)
    return m
def _load_laptop_template(col: Any, C: Any, mats: dict[str, Any]) -> Any:
    """Load BlendKit 14\" aluminum laptop, close lid, bake exact 312x221x18mm vertical mesh (zero TRS shear loss)."""
    w_x, thk_y, h_z = 2.0 * C.LAPTOP_HALF_X, C.LAPTOP_THICK, 2.0 * C.LAPTOP_HALF_Z
    outer, loaded = _mk_empty("P13_Laptop_Template", col), False
    try:
        raw = cc0_assets.load_blendkit_model(BK_LAPTOP_ID, root_name="P13_BK_Laptop_Raw", collection=col, target_max_dim_m=None, ground_z0=False)
        _strip_stray(raw)
        meshes = [o for o in raw.children_recursive if o.type == "MESH"]
        for m in meshes:
            if "screen" in m.name.lower() or "lid" in m.name.lower():
                m.rotation_mode = "XYZ"; m.rotation_euler.x += math.radians(96.5)
        scaler = _mk_empty("P13_BK_Laptop_Scale", col, parent=outer)
        raw.parent = scaler; raw.rotation_mode = "XYZ"; raw.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        mn, mx = _world_bbox(scaler); d = mx - mn
        if d.x > 0.05 and d.z > 0.05 and d.y > 0.004:
            scaler.scale = (w_x / d.x, thk_y / d.y, h_z / d.z)
            mn, mx = _world_bbox(scaler); scaler.location -= 0.5 * (mn + mx)
            bpy.context.view_layer.update()
            for m in meshes:
                m.data.transform(m.matrix_world); m.parent = outer; m.matrix_basis = Matrix.Identity(4)
                for sl in m.material_slots:
                    nm = sl.material.name.lower() if sl.material else ""
                    sl.material = mats["dark"] if any(k in nm for k in ("screen", "key", "rubber", "black", "glass")) else mats["alu"]
            for dead in [scaler, raw, *[o for o in raw.children_recursive if o.type != "MESH"]]:
                if dead.name in bpy.data.objects: bpy.data.objects.remove(dead, do_unlink=True)
            loaded = True
    except Exception:
        loaded = False
    if not loaded:
        bm = bmesh.new()
        _add_box(bm, (w_x, thk_y * 0.62, h_z), (0.0, -thk_y * 0.19, 0.0), 0.0026, 3, 0)
        _add_box(bm, (w_x * 0.996, thk_y * 0.34, h_z * 0.996), (0.0, thk_y * 0.32, 0.0), 0.0020, 3, 0)
        _bm_to_obj(bm, "P13_CNC_Body_FB", col, [mats["alu"]], parent=outer)

    bm_det = bmesh.new()
    _add_box(bm_det, (w_x * 0.72, 0.005, 0.006), (0.0, 0.0, -C.LAPTOP_HALF_Z + 0.004), 0.001, 2, 0)
    for dz_p in (-0.052, -0.036, 0.044): _add_box(bm_det, (0.002, 0.0045, 0.0095), (C.LAPTOP_HALF_X - 0.0004, -0.002, dz_p), 0.0008, 2, 0)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0): _add_box(bm_det, (0.016, 0.0020, 0.016), (sx * (C.LAPTOP_HALF_X - 0.026), -0.5 * thk_y - 0.0006, sz * (C.LAPTOP_HALF_Z - 0.022)), 0.0008, 2, 1)
    _bm_to_obj(bm_det, "P13_Laptop_MachinedDetails", col, [mats["dark"], mats["rubber"]], parent=outer)
    return outer
def _clone_laptop(src: Any, name: str, col: Any, parent: Any, loc: tuple[float, float, float], remap: dict[Any, Any] | None = None) -> Any:
    dst = _mk_empty(name, col, loc=loc, parent=parent)
    for o in src.children_recursive:
        if o.type != "MESH": continue
        dup = o.copy(); dup.data = o.data.copy(); dup.animation_data_clear(); dup.name = f"{name}_{o.name}"
        if remap:
            for sl in dup.material_slots:
                if sl.material in remap: sl.material = remap[sl.material]
        col.objects.link(dup); dup.parent = dst; dup.matrix_basis = Matrix.Identity(4)
    return dst
def _load_backpack(name: str, col: Any, mats: dict[str, Any], dims: tuple[float, float, float], rot_z_deg: float = 0.0) -> Any:
    """Load BlendKit fabric backpack (fallback plush subdivided bag) grounded with origin at bottom-center."""
    outer, inner = _mk_empty(name, col), None
    for uid in BK_BACKPACK_IDS:
        try:
            r = cc0_assets.load_blendkit_model(uid, root_name=f"{name}_Inner", collection=col, target_max_dim_m=None, ground_z0=True)
            _strip_stray(r)
            if any(o.type == "MESH" for o in r.children_recursive): inner = r; break
        except Exception: continue
    if inner is None:
        inner = _mk_empty(f"{name}_Inner", col); bm = bmesh.new()
        _add_box(bm, (0.34, 0.18, 0.36), (0.0, 0.0, 0.18), 0.035, 3, 0); _add_box(bm, (0.26, 0.06, 0.20), (0.0, -0.10, 0.12), 0.018, 2, 0)
        obj = _bm_to_obj(bm, f"{name}_PlushMesh", col, [mats["pack"]], parent=inner)
        sub = obj.modifiers.new("Subsurf", "SUBSURF"); sub.levels = sub.render_levels = 2
    scaler = _mk_empty(f"{name}_Scale", col, parent=outer)
    inner.parent = scaler; inner.rotation_mode = "XYZ"; inner.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    mn, mx = _world_bbox(scaler); d = mx - mn
    scaler.scale = (dims[0] / max(d.x, 1e-4), dims[1] / max(d.y, 1e-4), dims[2] / max(d.z, 1e-4))
    mn, mx = _world_bbox(scaler); scaler.location = (-0.5 * (mn.x + mx.x), -0.5 * (mn.y + mx.y), -mn.z)
    return outer
def _trim_unzipped_backpack(pack_root: Any, col: Any, C: Any, mats: dict[str, Any]) -> None:
    """Trim upper-front unzipped opening on Shot 1 backpack (clear view of Laptops #1/#2 + Li-Po), add flap & zipper."""
    bpy.context.view_layer.update()
    for o in list(pack_root.children_recursive):
        if o.type != "MESH": continue
        mw = o.matrix_world.copy(); bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if (w := mw @ f.calc_center_median()).z > C.Z_DESK + 0.088 and w.y < C.Y_LAP2_SHOT1 + 0.036]
        if kill: bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(o.data); o.data.update()
        bm.free(); sol = o.modifiers.new("PackWall", "SOLIDIFY"); sol.thickness, sol.offset = 0.006, -1.0
    bm_ex = bmesh.new()
    _add_box(bm_ex, (0.34, 0.165, C.Z_LAPTOP_BASE - C.Z_DESK), (0.0, 0.778, 0.5 * (C.Z_DESK + C.Z_LAPTOP_BASE)), 0.004, 2, 0)
    _add_box(bm_ex, (0.32, 0.145, 0.016), (0.0, C.Y_PACK_FRONT - 0.072, C.Z_DESK + 0.008), 0.006, 2, 1)
    for i in range(28): _add_box(bm_ex, (0.0045, 0.005, 0.005), (-0.155 + 0.310 * (i / 27.0), C.Y_PACK_FRONT - 0.003, C.Z_DESK + 0.088), 0.0006, 1, 2)
    _add_box(bm_ex, (0.012, 0.018, 0.006), (0.156, C.Y_PACK_FRONT - 0.008, C.Z_DESK + 0.088), 0.001, 2, 2)
    _bm_to_obj(bm_ex, "P13_Shot1_UnzippedFlap_Zipper", col, [mats["lining"], mats["pack"], mats["zipper"]], parent=pack_root.parent)
def _build_lipo_pcb_cutaway(lap2: Any, col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Open cleanly beveled CNC bay on Laptop #2 exposing silver Li-Po (Y_BATT2_SHOT1), green PCB & rewindable slice."""
    dz_line, y_bl = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), C.Y_BATT2_SHOT1 - C.Y_LAP2_SHOT1
    for o in list(lap2.children_recursive):
        if o.type != "MESH" or "MachinedDetails" in o.name: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if -0.104 < (p := f.calc_center_median()).x < 0.140 and -0.074 < p.z < 0.074 and p.y < 0.002]
        if kill: bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(o.data); o.data.update()
        bm.free()
    bm_bay = bmesh.new()
    _add_box(bm_bay, (0.250, 0.003, 0.156), (0.018, 0.0085, 0.0), 0.001, 1, 0)
    _add_box(bm_bay, (0.236, 0.0025, 0.052), (0.014, 0.001, 0.048), 0.0005, 1, 1)
    for ix, iz, sx, sz in ((-0.05, 0.050, 0.024, 0.024), (0.01, 0.054, 0.018, 0.016), (0.06, 0.046, 0.022, 0.020), (0.10, 0.050, 0.014, 0.014)):
        _add_box(bm_bay, (sx, 0.003, sz), (ix, -0.0015, iz), 0.0004, 1, 0)
    _add_box(bm_bay, (0.190, 0.0045, 0.0085), (0.005, -0.0025, 0.064), 0.0018, 2, 2)
    for bx, bw in ((-0.066, 0.062), (0.002, 0.068), (0.072, 0.064)): _add_box(bm_bay, (bw, 0.0095, 0.094), (bx, y_bl - 0.005, -0.018), 0.0028, 3, 3)
    for kx in (-0.032, 0.036, 0.104): _add_box(bm_bay, (0.009, 0.0108, 0.092), (kx, y_bl - 0.005, -0.018), 0.0006, 1, 4)
    for fx, fz, fw, fh in ((0.018, 0.078, 0.258, 0.007), (0.018, -0.078, 0.258, 0.007), (-0.108, 0.0, 0.007, 0.164), (0.144, 0.0, 0.007, 0.164)):
        _add_box(bm_bay, (fw, 0.0195, fh), (fx, 0.0, fz), 0.0014, 2, 5)
    bay_o = _bm_to_obj(bm_bay, "P13_Lap2_LiPo_PCB_Bay", col, [mats["dark"], mats["pcb"], mats["copper"], mats["lipo"], mats["kapton"], mats["alu"]], parent=lap2)

    bm_sl = bmesh.new()
    for deg in range(0, 360, 45):
        a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
        bm_sl.faces.new([bm_sl.verts.new(p) for p in ((0.005 * ca, 0.002, dz_line + 0.005 * sa), (0.015 * ca - 0.004 * sa, -0.005, dz_line + 0.015 * sa + 0.004 * ca), (0.022 * ca, -0.012, dz_line + 0.022 * sa), (0.015 * ca + 0.004 * sa, -0.005, dz_line + 0.015 * sa - 0.004 * ca))]).material_index = 0
    _add_box(bm_sl, (0.016, 0.011, 0.016), (0.005, 0.002, dz_line), 0.003, 2, 1)
    sl_o = _bm_to_obj(bm_sl, "P13_LiPo_SliceTear", col, [mats["lipo"], mats["ember"]], parent=lap2)
    for fr, sc in ((1, 0.001), (C.EV["battery_slice"] - 1, 0.001), (C.EV["battery_slice"] + 12, 1.0), (C.EV["rewind_start"], 1.0), (C.EV["rewind_start"] + 18, 0.001)):
        sl_o.scale = (sc, sc, sc); sl_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sl_o, "BEZIER", handle_type="AUTO_CLAMPED")
    bsdf_em = next(n for n in mats["ember"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for fr, val in ((1, 0.0), (C.EV["short_spark"] - 2, 0.0), (C.EV["short_spark"] + 8, 9.0), (C.EV["fire_jet"] + 16, 13.0), (C.EV["rewind_start"], 11.0), (C.EV["rewind_start"] + 22, 0.0)):
        bsdf_em.inputs["Emission Strength"].default_value = val; bsdf_em.inputs["Emission Strength"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(mats["ember"].node_tree, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"bay": bay_o, "slice": sl_o}
def _build_puncture_petal(name: str, parent: Any, col: Any, dz_line: float, f_hit: int, f_r0: int, f_r1: int, m_alu: Any, m_sc: Any) -> Any:
    bm = bmesh.new()
    for k in range(8):
        a0, a1 = 2.0 * math.pi * k / 8.0, 2.0 * math.pi * (k + 0.78) / 8.0; am = 0.5 * (a0 + a1)
        bm.faces.new([bm.verts.new(p) for p in ((0.0046 * math.cos(a0), -0.0095, dz_line + 0.0046 * math.sin(a0)), (0.0046 * math.cos(a1), -0.0095, dz_line + 0.0046 * math.sin(a1)), (0.0115 * math.cos(am), -0.0145, dz_line + 0.0115 * math.sin(am)))]).material_index = 0
        bm.faces.new([bm.verts.new(p) for p in ((0.0048 * math.cos(a0), 0.0095, dz_line + 0.0048 * math.sin(a0)), (0.0135 * math.cos(am), 0.0165, dz_line + 0.0135 * math.sin(am)), (0.0048 * math.cos(a1), 0.0095, dz_line + 0.0048 * math.sin(a1)))]).material_index = 0
    _add_box(bm, (0.011, 0.019, 0.011), (0.0, 0.0, dz_line), 0.002, 2, 1)
    o = _bm_to_obj(bm, name, col, [m_alu, m_sc], parent=parent)
    for fr, sc in ([(1, 0.001), (f_hit - 1, 0.001), (f_hit + 8, 1.0)] + ([(f_r0, 1.0), (f_r1, 0.001)] if f_r0 > f_hit else [])):
        o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED")
    return o
def _build_shell3_crater_dome(lap3: Any, col: Any, C: Any, mat_alu: Any) -> tuple[Any, Any]:
    """Smooth 48-seg concentric brushed-aluminum exit crater dome on Laptop #3 back face (Y_STACK_BACK)."""
    dz_line, y_back, n_seg, n_ring, r_max = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), C.Y_STACK_BACK - C.laptop_stack_y(2), 48, 16, 0.044
    bm = bmesh.new(); ctr = bm.verts.new((0.0, y_back, dz_line))
    rings = [[bm.verts.new((r_max * ((ir / float(n_ring)) ** 1.15) * math.cos(2.0 * math.pi * s / n_seg), y_back, dz_line + r_max * ((ir / float(n_ring)) ** 1.15) * math.sin(2.0 * math.pi * s / n_seg))) for s in range(n_seg)] for ir in range(1, n_ring + 1)]
    for s in range(n_seg): bm.faces.new((ctr, rings[0][s], rings[0][(s + 1) % n_seg])).smooth = True
    for ir in range(n_ring - 1):
        for s in range(n_seg): bm.faces.new((rings[ir][s], rings[ir + 1][s], rings[ir + 1][(s + 1) % n_seg], rings[ir][(s + 1) % n_seg])).smooth = True
    o = _bm_to_obj(bm, "P13_Shell3_ExitCraterDome", col, [mat_alu], parent=lap3)
    o.shape_key_add(name="Basis", from_mix=False); sk = o.shape_key_add(name="ExitCraterDome", from_mix=False)
    for i, v in enumerate(o.data.vertices):
        r = math.hypot(v.co.x, v.co.z - dz_line); u = min(1.0, r / r_max)
        sk.data[i].co = Vector((v.co.x, v.co.y + C.SHELL3_DENT_MAX_M * (math.exp(-((r / 0.0175) ** 2.15)) * (1.0 - SA.smoothstep(0.72, 1.0, u)) + 0.06 * math.exp(-(((r - 0.016) / 0.005) ** 2.0))), v.co.z))
    for fr in sorted({1, C.BEATS["3_THREE_LAPTOP_STACK"][0], C.EV["shell3_hit"] - 2, *range(C.EV["shell3_hit"], C.EV["bullet_stop"] + 3), C.PACK_HOIST_FRAME - 1}):
        sk.value = float(C.shell3_dent_at(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    return o, sk
def build_laptops_and_backpack(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Assemble Shot 1 unzipped backpack + 2 laptops/Li-Po, Beat 3..6A 3-laptop stack + Shell #3 dome, Beat 6B hoist."""
    tf, mats = int(C.TOTAL_FRAMES), _build_materials(env_root, C)
    dz_line, z_lap_c = C.Z_LINE - (C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z), C.Z_LAPTOP_BASE + C.LAPTOP_HALF_Z
    tpl = _load_laptop_template(col, C, mats)

    # 1) SHOT 1 (f=1..706): Unzipped BlendKit backpack + 2 vertical closed laptops + Li-Po & PCB cutaway
    shot1_root = _mk_empty("P13_Shot1_Root", col)
    bp_s1 = _load_backpack("P13_Shot1_Backpack", col, mats, dims=(0.370, 0.215, 0.290), rot_z_deg=0.0)
    bp_s1.parent, bp_s1.location = shot1_root, (0.0, 0.785, C.Z_DESK)
    _trim_unzipped_backpack(bp_s1, col, C, mats)
    lap1_s1 = _clone_laptop(tpl, "P13_Shot1_Laptop1", col, shot1_root, (0.0, C.Y_LAP1_SHOT1, z_lap_c))
    lap2_s1 = _clone_laptop(tpl, "P13_Shot1_Laptop2", col, shot1_root, (0.0, C.Y_LAP2_SHOT1, z_lap_c))
    tear1 = _build_puncture_petal("P13_Lap1_Tear", lap1_s1, col, dz_line, C.EV["lap1_hit"], C.EV["rewind_start"] + 26, C.EV["rewind_start"] + 38, mats["alu"], mats["scorch"])
    tear2 = _build_puncture_petal("P13_Lap2_Tear", lap2_s1, col, dz_line, C.EV["lap2_hit"], C.EV["rewind_start"] + 16, C.EV["rewind_start"] + 28, mats["alu"], mats["scorch"])
    lipo = _build_lipo_pcb_cutaway(lap2_s1, col, C, mats)
    _vis_tree(shot1_root, [(1, int(C.BEATS["2B_REWIND_TRACK"][1]))], tf)

    # 2) BEAT 3..6A (stack_visible_at: f=707..1247): Machined cradle + 3 sliding CNC laptops + #1/#2/#3 + Shell #3 dome
    stack_root = _mk_empty("P13_Stack_Root", col)
    h_b, y_m, dp = C.Z_LAPTOP_BASE - C.Z_DESK, 0.5 * (C.Y_STACK_FRONT + C.Y_STACK_BACK), (C.Y_STACK_BACK - C.Y_STACK_FRONT) + 0.036
    bm_cr = bmesh.new(); _add_box(bm_cr, (0.352, dp, h_b), (0.0, y_m, C.Z_DESK + 0.5 * h_b), 0.0022, 2, 0)
    for sy in (C.Y_STACK_FRONT - 0.011, C.Y_STACK_BACK + 0.011): _add_box(bm_cr, (0.344, 0.010, 0.022), (0.0, sy, C.Z_LAPTOP_BASE + 0.011), 0.0018, 2, 0)
    for sx in (-0.165, 0.165):
        _add_box(bm_cr, (0.010, dp * 0.94, 0.026), (sx, y_m, C.Z_LAPTOP_BASE + 0.013), 0.0018, 2, 0)
        _add_box(bm_cr, (0.014, 0.018, 0.014), (sx * 1.07, C.Y_STACK_FRONT - 0.011, C.Z_LAPTOP_BASE + 0.012), 0.002, 2, 1)
    cradle = _bm_to_obj(bm_cr, "P13_MachinedBenchCradle", col, [mats["dark"], mats["alu"]], parent=stack_root)

    s_remap = {mats["alu"]: mats["stack_alu"], mats["dark"]: mats["stack_dark"], mats["rubber"]: mats["stack_rubber"]}
    f_st0, f_st1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.PACK_HOIST_FRAME) - 1
    kfs_st = sorted({1, f_st0, *range(f_st0, C.EV["stack_lock"] + 4, 2), C.EV["stack_lock"] + 6, f_st1})
    stack_laps, stencils = [], []
    for i in range(int(C.N_LAPTOPS_STACK)):
        lap = _clone_laptop(tpl, f"P13_Stack_Laptop{i + 1}", col, stack_root, C.stack_laptop_pos_at(i, f_st0), remap=s_remap)
        fd = bpy.data.curves.new(f"P13_Stencil_{i + 1}", type="FONT")
        fd.body, fd.size, fd.extrude, fd.align_x, fd.align_y = f"#{i + 1}", 0.0125, 0.00035, "CENTER", "CENTER"; fd.materials.append(mats["stencil"])
        st = bpy.data.objects.new(f"P13_TopStencil_{i + 1}", fd); st.location = (0.095 - 0.028 * i, 0.0, C.LAPTOP_HALF_Z + 0.0004); col.objects.link(st); st.parent = lap; stencils.append(st)
        SA.animate_world_handoff(lap, lambda fr, idx=i: C.stack_laptop_pos_at(idx, fr), kfs_st, interp="BEZIER", total_frames=tf)
        stack_laps.append(lap)
    _vis_tree(tpl, [], tf)
    _build_puncture_petal("P13_Stack_Lap1_Entry", stack_laps[0], col, dz_line, C.EV["stack_entry"], 0, 0, mats["stack_alu"], mats["scorch"])
    _build_puncture_petal("P13_Stack_Lap2_Entry", stack_laps[1], col, dz_line, C.EV["shell2_hit"], 0, 0, mats["stack_alu"], mats["scorch"])
    dent_obj, dent_sk = _build_shell3_crater_dome(stack_laps[2], col, C, mats["stack_alu"])
    _vis_tree(stack_root, [(f_st0, f_st1)], tf)

    # 3) BEAT 6B (f >= PACK_HOIST_FRAME=1248): 3-laptop backpack hoists onto hero's back with visible shoulder straps
    hoist_root = _mk_empty("P13_HoistPack_Root", col)
    bp_h = _load_backpack("P13_Hoist_Backpack", col, mats, dims=(0.355, 0.235, 0.425), rot_z_deg=180.0)
    bp_h.parent, bp_h.location = hoist_root, (0.0, 0.0, -0.21)
    straps: list[Any] = []
    for side, sx in (("L", -0.112), ("R", 0.112)):
        cv = bpy.data.curves.new(f"P13_Strap_{side}", type="CURVE")
        cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.extrude = "3D", 0.006, 3, 0.016; cv.materials.append(mats["pack"])
        sp = cv.splines.new("NURBS")
        pts = ((sx, -0.05, 0.34), (sx * 1.05, -0.14, 0.39), (sx * 1.02, -0.22, 0.34), (sx * 0.98, -0.23, 0.19), (sx * 1.02, -0.16, 0.08), (sx * 1.04, -0.06, 0.05))
        sp.points.add(len(pts) - 1); sp.use_endpoint_u = True
        for pn, co in zip(sp.points, pts): pn.co = (*co, 1.0)
        so = bpy.data.objects.new(f"P13_ShoulderStrap_{side}", cv); col.objects.link(so); so.parent = bp_h; straps.append(so)

    p0, p1 = (0.0, C.Y_STACK_FRONT + 0.06, C.Z_DESK + 0.21), (C.HERO_CHEST_WORLD[0], C.HERO_CHEST_WORLD[1] + 0.14, C.HERO_CHEST_WORLD[2] + 0.02)
    def _hoist_traj(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        u, f_bc = float(C.pack_hoist_at(fr)), float(C.EV["back_crick"])
        arc, wince = math.sin(math.pi * u), SA.smoothstep(f_bc, f_bc + 34.0, fr)
        return ((SA.lerp(p0[0], p1[0], u) + 0.25 * arc, SA.lerp(p0[1], p1[1], u), SA.lerp(p0[2], p1[2], u) + 0.14 * arc - 0.018 * wince),
                (math.radians(-14.0 * arc + 5.0 * wince), math.radians(10.0 * arc), math.radians(-28.0 * arc)))

    SA.animate_world_handoff(hoist_root, _hoist_traj, sorted({1, C.PACK_HOIST_FRAME, *range(C.PACK_HOIST_FRAME, C.EV["back_crick"] + 40, 3), tf}), interp="BEZIER", total_frames=tf)
    _vis_tree(hoist_root, [(int(C.PACK_HOIST_FRAME), tf)], tf)
    return {
        "shot1_root": shot1_root, "backpack_shot1": bp_s1, "shot1_laptops": [lap1_s1, lap2_s1],
        "lipo_bay": lipo["bay"], "lipo_slice": lipo["slice"], "shot1_tears": [tear1, tear2],
        "stack_root": stack_root, "cradle": cradle, "stack_laptops": stack_laps, "stencils": stencils,
        "shell3_dent_obj": dent_obj, "shell3_dent_sk": dent_sk,
        "hoist_pack_root": hoist_root, "hoist_backpack": bp_h, "hoist_straps": straps, "materials": mats,
    }
