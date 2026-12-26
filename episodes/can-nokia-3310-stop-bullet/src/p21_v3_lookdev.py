"""p21_v3_lookdev.py — S3-21 V3 Photoreal Dressing, Dark Cast-Iron Vise + Steel Jaws & Glare-Free Look-Dev (<= 340L)."""
from __future__ import annotations

from collections import deque
import math
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets  # noqa: E402
import studio_cinema_lookdev as V3LOOK  # noqa: E402

V3_HERO_POS: tuple[float, float, float] = (-0.14, 0.16, 1.20)
V3_WORKSHOP_BOKEH_POINTS: list[tuple[float, float, float, float, tuple[float, float, float], float]] = []

_HAIR_GLOSSY_MUTE_LIGHTS: tuple[str, ...] = (
    "L_P21_BenchOverhead6000K", "L_P21_HeroSoftKey", "L_P21_WorkshopSoftFill", "L_P21_BackWallWarm3000K",
    "L_P21_LeftWallWarm3000K", "L_P21_ViceSteelFill6200K", "L_P21_HeroCoolRim6200K", "L_P21_SkylightRim6200K",
    "L_P21_Beat6AHairRim", "L_P21_HeroHairSheen",
)

def _find_principled(mat: Any) -> Any | None:
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None

def _place_grounded_ph_tool(aid: str, name: str, col: Any, parent: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], dim_m: float) -> Any | None:
    """Import cached PolyHaven 1k tool, apply rotation, center XY on `loc[:2]`, and ground world min_z flush onto `loc[2]`."""
    try:
        obj = cc0_assets.load_polyhaven_model(aid, res="1k", root_name=name, collection=col, target_max_dim_m=dim_m, ground_z0=True)
        obj.parent, obj.location, obj.rotation_euler = None, Vector((float(loc[0]), float(loc[1]), float(loc[2]))), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in (obj, *obj.children_recursive) if o.type == "MESH" and o.bound_box for c in o.bound_box]
        if pts:
            xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
            obj.location.x += float(loc[0]) - 0.5 * (min(xs) + max(xs))
            obj.location.y += float(loc[1]) - 0.5 * (min(ys) + max(ys))
            obj.location.z += float(loc[2]) - min(zs)
        if parent is not None: obj.parent = parent
        return obj
    except Exception:
        return None

def _add_bias_wash(name: str, col: Any, parent: Any, loc: tuple[float, float, float], tgt: tuple[float, float, float], sx: float, sy: float, energy: float) -> Any:
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", float(sx), float(sy), (0.14, 0.74, 1.0), float(energy)
    if hasattr(ld, "spread"): ld.spread = math.radians(72.0)
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
    ob = bpy.data.objects.new(name, ld); ob.location = Vector(loc)
    ob.rotation_euler = (Vector(tgt) - ob.location).to_track_quat("-Z", "Y").to_euler("XYZ")
    ob.visible_camera = ob.visible_glossy = False
    if hasattr(ob, "visible_transmission"): ob.visible_transmission = False
    if parent is not None: ob.parent = parent
    col.objects.link(ob); return ob

def add_v3_workshop_dressing(col: Any, env_root: Any, C: Any) -> dict[str, Any]:
    """Add cool teal-cyan under-shelf LED bias bars + washes + dense cached PolyHaven pegboard, shelf & bench tools."""
    z_bench, rx0, ry1 = float(getattr(C, "Z_BENCH", 0.880)), float(getattr(C, "ROOM_X_MIN", -2.40)), float(getattr(C, "ROOM_Y_MAX", 2.20))
    bars: list[Any] = []
    for name, p0, p1, energy in (
        ("V3_P21_UnderShelfLED_Back", (-1.56, ry1 - 0.075, 2.162), (1.16, ry1 - 0.075, 2.162), 14.0),
        ("V3_P21_UnderShelfLED_Left", (rx0 + 0.070, -1.68, 2.162), (rx0 + 0.070, 1.16, 2.162), 14.0),
    ):
        bar = V3LOOK.add_cinema_accent_bar(name, p0, p1, radius=0.010, rgb=(0.14, 0.74, 1.0), energy=energy)
        if env_root is not None: bar.parent = env_root
        if col is not None and col not in bar.users_collection: col.objects.link(bar)
        bar.visible_glossy = False
        if hasattr(bar, "visible_transmission"): bar.visible_transmission = False
        bars.append(bar)
    wash_b = _add_bias_wash("L_P21_V3_BackShelfBiasWash", col, env_root, (-0.36, ry1 - 0.18, 2.13), (-0.36, ry1 - 0.04, 1.50), 2.30, 0.16, 14.0)
    wash_l = _add_bias_wash("L_P21_V3_LeftShelfBiasWash", col, env_root, (rx0 + 0.18, -0.35, 2.13), (rx0 + 0.04, -0.35, 1.50), 2.30, 0.16, 10.0)
    py_b, px_l = ry1 - 0.056, rx0 + 0.056
    tool_specs = (
        ("metal_toolbox", "Env_P21_V3_BenchToolbox", (-0.76, -0.78, z_bench), (0.0, 0.0, 14.0), 0.32), ("oil_tin", "Env_P21_V3_BenchOilTin", (-0.80, -0.26, z_bench), (0.0, 0.0, -28.0), 0.17),
        ("adjustable_wrench", "Env_P21_V3_BenchWrench", (-0.67, -0.45, z_bench), (90.0, 0.0, 56.0), 0.23), ("flathead_screwdriver", "Env_P21_V3_BenchDriver", (-0.78, 0.02, z_bench), (90.0, 0.0, 118.0), 0.22),
        ("metal_toolbox", "Env_P21_V3_ShelfToolbox", (-1.12, ry1 - 0.15, 2.22), (0.0, 0.0, -6.0), 0.28), ("oil_tin", "Env_P21_V3_ShelfOilTin", (0.56, ry1 - 0.15, 2.22), (0.0, 0.0, 24.0), 0.18),
        ("adjustable_wrench", "Env_P21_V3_CounterWrench", (-0.18, ry1 - 0.22, 0.88), (90.0, 0.0, 32.0), 0.26), ("flathead_screwdriver", "Env_P21_V3_CounterDriver", (0.18, ry1 - 0.22, 0.88), (90.0, 0.0, -38.0), 0.25),
        ("metal_toolbox", "Env_P21_V3_ShelfL_Box1", (-1.78, 1.85, 1.405), (0.0, 0.0, 12.0), 0.34), ("oil_tin", "Env_P21_V3_ShelfL_Oil1", (-1.48, 1.84, 1.405), (0.0, 0.0, -18.0), 0.19),
        ("oil_tin", "Env_P21_V3_ShelfL_Oil2", (-1.60, 1.84, 0.974), (0.0, 0.0, 22.0), 0.20), ("adjustable_wrench", "Env_P21_V3_ShelfL_Wr1", (-1.92, 1.84, 0.974), (90.0, 0.0, 16.0), 0.26),
        ("flathead_screwdriver", "Env_P21_V3_BackPeg_DrvL", (-0.88, py_b, 1.76), (0.0, 0.0, 0.0), 0.24), ("combination_wrench", "Env_P21_V3_BackPeg_WrA", (-0.86, py_b, 1.24), (90.0, 0.0, 0.0), 0.24),
        ("flathead_screwdriver", "Env_P21_V3_BackPeg_DrvM", (-0.58, py_b, 1.76), (0.0, 0.0, 0.0), 0.25), ("combination_wrench", "Env_P21_V3_BackPeg_WrB", (-0.26, py_b, 1.28), (90.0, 0.0, 0.0), 0.26),
        ("cross_pein_hammer", "Env_P21_V3_BackPeg_HamM", (-0.08, py_b, 1.66), (0.0, 0.0, 0.0), 0.31), ("adjustable_wrench", "Env_P21_V3_BackPeg_AdjR", (0.12, py_b, 1.26), (0.0, 0.0, 0.0), 0.27),
        ("flathead_screwdriver", "Env_P21_V3_BackPeg_DrvR", (0.42, py_b, 1.78), (0.0, 0.0, 0.0), 0.24), ("pipe_wrench", "Env_P21_V3_BackPeg_PipeR", (0.98, py_b, 1.44), (0.0, 0.0, 0.0), 0.34),
        ("combination_wrench", "Env_P21_V3_LeftPeg_Wr1", (px_l, -1.52, 1.68), (90.0, 0.0, 90.0), 0.27), ("flathead_screwdriver", "Env_P21_V3_LeftPeg_Drv1", (px_l, -1.08, 1.26), (0.0, 0.0, 90.0), 0.25),
        ("combination_wrench", "Env_P21_V3_LeftPeg_Wr2", (px_l, -0.74, 1.76), (90.0, 0.0, 90.0), 0.25), ("adjustable_wrench", "Env_P21_V3_LeftPeg_Adj1", (px_l, -0.38, 1.26), (0.0, 0.0, 90.0), 0.27),
        ("flathead_screwdriver", "Env_P21_V3_LeftPeg_Drv2", (px_l, -0.02, 1.74), (0.0, 0.0, 90.0), 0.26), ("pipe_wrench", "Env_P21_V3_LeftPeg_Pipe2", (px_l, 0.30, 1.24), (0.0, 0.0, 90.0), 0.32),
        ("cross_pein_hammer", "Env_P21_V3_LeftPeg_Ham2", (px_l, 0.68, 1.56), (0.0, 0.0, 90.0), 0.32), ("combination_wrench", "Env_P21_V3_LeftPeg_Wr3", (px_l, 0.94, 1.32), (90.0, 0.0, 90.0), 0.26),
    )
    tools = [ob for aid, nm, loc, rot, dm in tool_specs if (ob := _place_grounded_ph_tool(aid, nm, col, env_root, loc, rot, dm)) is not None]
    return {"led_bars": bars, "bias_wash": wash_b, "bias_wash_left": wash_l, "tools": tools}

def _splice_local_pebble_bump(nt: Any, bsdf: Any, tag: str, scale: float, strength: float, dist: float, ref_obj: Any = None) -> None:
    """Append local-space fine procedural noise bump onto Principled Normal while preserving existing Normal maps."""
    if nt.nodes.get(tag): return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if ref_obj is not None: tc.object = ref_obj
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.name = tag
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = float(scale), 6.5, 0.64
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = f"{tag}_Bump"
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nrm = bsdf.inputs["Normal"]
    if nrm.is_linked:
        prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)

def _upgrade_nokia_shell_mat(mat: Any, is_bezel: bool) -> bool:
    """Add molded polycarbonate pebble grain (Scale=360, Strength=0.05) + Fresnel clearcoat edge specular."""
    bsdf = _find_principled(mat)
    if bsdf is None: return False
    nt = mat.node_tree
    _splice_local_pebble_bump(nt, bsdf, "V3_NokiaPolycarbGrain", scale=360.0, strength=0.05, dist=0.00025)
    V3LOOK._splice_ao_base(nt, bsdf, dist=0.012, strength=0.20)
    if "Coat Weight" in bsdf.inputs and not nt.nodes.get("V3_NokiaEdgeCoatLW"):
        lw, mr = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMapRange")
        lw.name, lw.inputs["Blend"].default_value, mr.name, mr.clamp = "V3_NokiaEdgeCoatLW", 0.22, "V3_NokiaEdgeCoatMR", True
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = (0.28 if is_bezel else 0.14), (0.52 if is_bezel else 0.36)
        nt.links.new(lw.outputs["Fresnel"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs: bsdf.inputs["Coat Roughness"].default_value = 0.055 if is_bezel else 0.075
    if "Coat IOR" in bsdf.inputs: bsdf.inputs["Coat IOR"].default_value = 1.50
    return True


def _rebuild_cast_iron_mat(mat: Any, env_root: Any, nor_img: Any | None = None) -> bool:
    """Deep dark charcoal raw/painted cast-iron ((0.018..0.026), AO crevices (0.008..0.012), worn max 0.052, Met=0.38, Rough=0.54..0.66, Spec=0.30)."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, geo, ns, ns_f, ao = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeNewGeometry", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 34.0, 8.0, 0.68
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 280.0, 8.0, 0.72
    ao.name, ao.samples, ao.inputs["Distance"].default_value = "V3_CreviceAO", 8, 0.06
    mr_p, mr_e, mr_r = (nt.nodes.new("ShaderNodeMapRange") for _ in range(3))
    for mr, a, b, c, d in ((mr_p, 0.495, 0.545, 0.0, 1.0), (mr_e, 0.30, 0.76, 0.30, 1.0), (mr_r, 0.24, 0.76, 0.54, 0.66)):
        mr.clamp = True; mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b, c, d
    m_mul, m_body, m_wear = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    m_mul.operation, m_body.operation, m_wear.operation, m_wear.use_clamp = "MULTIPLY", "MULTIPLY", "ADD", True
    m_body.inputs[1].default_value = 0.14
    mx_b, mx_ao = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
    mx_b.data_type, mx_b.clamp_factor = "RGBA", True
    mx_b.inputs[6].default_value, mx_b.inputs[7].default_value = (0.018, 0.021, 0.026, 1.0), (0.042, 0.046, 0.052, 1.0)
    mx_ao.name, mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor = "V3_CreviceAOMix", "RGBA", "MIX", True
    mx_ao.inputs[6].default_value = (0.008, 0.010, 0.012, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = "V3_ViseCastBump"
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.0012
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (tc.outputs["Object"], ns_f.inputs["Vector"]),
        (geo.outputs["Pointiness"], mr_p.inputs["Value"]), (ns.outputs["Fac"], mr_e.inputs["Value"]),
        (mr_p.outputs["Result"], m_mul.inputs[0]), (mr_e.outputs["Result"], m_mul.inputs[1]),
        (ns.outputs["Fac"], m_body.inputs[0]), (m_mul.outputs["Value"], m_wear.inputs[0]), (m_body.outputs["Value"], m_wear.inputs[1]),
        (m_wear.outputs["Value"], mx_b.inputs[0]), (ao.outputs["AO"], mx_ao.inputs[0]), (mx_b.outputs[2], mx_ao.inputs[7]),
        (mx_ao.outputs[2], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]),
        (ns_f.outputs["Fac"], bmp.inputs["Height"]),
    ): nt.links.new(a, b)
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = (0.018, 0.021, 0.026, 1.0), 0.60, 0.38
    for k, v in (("Specular IOR Level", 0.30), ("Anisotropic", 0.08), ("Coat Weight", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if nor_img is not None:
        tx, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        tx.image, nm.inputs["Strength"].default_value = nor_img, 0.80
        try: nor_img.colorspace_settings.name = "Non-Color"
        except Exception: pass
        nt.links.new(tc.outputs["UV"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return True

def _build_vise_jaw_steel_mat(env_root: Any, nor_img: Any | None = None) -> Any:
    """Bright contrasting brushed bare machined steel ((0.48,0.50,0.54), Metallic=0.96, Rough=0.20, Aniso=0.55)."""
    mat = bpy.data.materials.get("Mat_P21_ViceJawSteel") or bpy.data.materials.new("Mat_P21_ViceJawSteel")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc, wv, ao, mx_ao, mr_r, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 240.0, 1.4, 5.0
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.025
    mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.20
    mx_ao.inputs[6].default_value = (0.48, 0.50, 0.54, 1.0)
    mr_r.clamp, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, 0.18, 0.22
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.10, 0.00028
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(ao.outputs["Color"], mx_ao.inputs[7])
    nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"]); nt.links.new(wv.outputs["Fac"], mr_r.inputs["Value"]); nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = (0.48, 0.50, 0.54, 1.0), 0.20, 0.96
    for k, v in (("Specular IOR Level", 0.64), ("Anisotropic", 0.55), ("Coat Weight", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    if nor_img is not None:
        tx, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        tx.image, nm.inputs["Strength"].default_value = nor_img, 0.30
        nt.links.new(tc.outputs["UV"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def _assign_vise_jaw_steel(jaw_mat: Any) -> int:
    """Assign brushed machined steel to jaws, screw dial, handle bar & beveled hex bolts, isolating steel jaws as children."""
    assigned = 0
    for nm, pred in (
        ("bench_vice_bar", lambda x0, x1, y0, y1, z0, z1: True),
        ("bench_vice_dial", lambda x0, x1, y0, y1, z0, z1: True),
        ("bench_vice_frame", lambda x0, x1, y0, y1, z0, z1: z0 >= 0.173 and y1 <= -0.085),
        ("bench_vice_clamp", lambda x0, x1, y0, y1, z0, z1: z0 >= 0.155 and y0 >= -0.144 and y1 <= -0.114),
    ):
        ob = bpy.data.objects.get(nm)
        if ob is None or ob.type != "MESH" or not ob.data: continue
        if ob.data.materials.find(jaw_mat.name) < 0: ob.data.materials.append(jaw_mat)
        mi = ob.data.materials.find(jaw_mat.name)
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        vis: set[int] = set(); bolts: list[tuple[float, float, float]] = []; bolt_v: list[Any] = []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                for e in cur.link_edges:
                    if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
            xs, ys, zs = [u.co.x for u in comp], [u.co.y for u in comp], [u.co.z for u in comp]
            x0, x1, y0, y1, z0, z1 = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
            if nm == "bench_vice_frame" and len(comp) <= 40 and z0 >= 0.188 and y0 >= -0.098 and y1 <= -0.082 and (x1 - x0) < 0.018:
                bolts.append((0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)); bolt_v.extend(comp); continue
            if pred(x0, x1, y0, y1, z0, z1):
                cset = set(comp)
                for f in {fc for u in comp for fc in u.link_faces}:
                    if all(fv in cset for fv in f.verts): f.material_index, f.smooth = mi, True; assigned += 1
        if bolt_v:
            bmesh.ops.delete(bm, geom=bolt_v, context="VERTS")
            for bi, (bx, by, bz) in enumerate(bolts):
                wv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.0063, radius2=0.0060, depth=0.0018, matrix=Matrix.Translation((bx, by, bz + 0.0014)))["verts"]
                hv = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0054, radius2=0.0054, depth=0.0058, matrix=Matrix.Translation((bx, by, bz + 0.0050)) @ Matrix.Rotation(math.radians(-10.0 + 19.0 * bi), 4, "Z"))["verts"]
                bev = bmesh.ops.bevel(bm, geom=list({e for u in hv for e in u.link_edges}), offset=0.00085, segments=3, profile=0.68, affect="EDGES", clamp_overlap=True)
                bm.faces.ensure_lookup_table()
                for f in {fc for u in (*wv, *hv, *bev["verts"]) if u.is_valid for fc in u.link_faces}:
                    f.material_index, f.smooth = mi, True; assigned += 1
        bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update()
        if nm in ("bench_vice_frame", "bench_vice_clamp"):
            s_me = bpy.data.meshes.new(f"Mesh_{nm}_steel"); s_me.materials.append(jaw_mat)
            for md, ks in ((s_me, True), (ob.data, False)):
                b2 = bmesh.new(); b2.from_mesh(ob.data)
                if (df := [f for f in b2.faces if (f.material_index == mi) != ks]): bmesh.ops.delete(b2, geom=df, context="FACES")
                if ks: [setattr(f, "material_index", 0) for f in b2.faces]
                b2.normal_update(); b2.to_mesh(md); b2.free(); md.update()
            if (old_s := bpy.data.objects.get(f"{nm}_steel")) is not None: bpy.data.objects.remove(old_s, do_unlink=True)
            s_ob = bpy.data.objects.new(f"{nm}_steel", s_me); s_ob.parent = ob
            (ob.users_collection[0] if ob.users_collection else bpy.context.scene.collection).objects.link(s_ob)
            if mi < len(ob.data.materials): ob.data.materials.pop(index=mi)
    return assigned

def _add_vise_spec_rig(env_root: Any) -> int:
    """Light-link calibrated glossy reflection cards strictly to bare brushed steel parts (zero wash on cast-iron body)."""
    col = (env_root.users_collection[0] if env_root and env_root.users_collection else None) or bpy.context.scene.collection
    ll_v = bpy.data.collections.get("LL_P21_ViseMetal") or bpy.data.collections.new("LL_P21_ViseMetal")
    for vo in list(ll_v.objects): ll_v.objects.unlink(vo)
    for nm in ("bench_vice_frame_steel", "bench_vice_clamp_steel", "bench_vice_dial", "bench_vice_bar"):
        if (vo := bpy.data.objects.get(nm)) is not None and vo.type == "MESH": ll_v.objects.link(vo)
    specs = (
        ("L_P21_ViseSpec_CoolTop", (-0.56, -0.34, 1.62), (0.0, 0.0, 1.07), 0.48, 0.22, (0.78, 0.90, 1.00), 95.0, 58.0),
        ("L_P21_ViseSpec_WarmKey", (0.68, -0.38, 1.44), (0.0, 0.0, 1.07), 0.34, 0.20, (1.00, 0.80, 0.54), 72.0, 54.0),
        ("L_P21_ViseSpec_BackRim", (-0.48, 0.66, 1.64), (0.0, 0.0, 1.07), 0.46, 0.20, (0.76, 0.89, 1.00), 88.0, 60.0),
    )
    for lnm, loc, tgt, sx, sy, rgb, en, sp in specs:
        if (old := bpy.data.objects.get(lnm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(lnm, "AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, rgb, en
        if hasattr(ld, "spread"): ld.spread = math.radians(sp)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
        if hasattr(ld, "specular_factor"): ld.specular_factor = 1.15
        ob = bpy.data.objects.new(lnm, ld); ob.location, ob.visible_camera, ob.visible_diffuse, ob.visible_glossy = Vector(loc), False, False, True
        ob.rotation_euler = (Vector(tgt) - ob.location).to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(ob, "visible_transmission"): ob.visible_transmission = False
        if hasattr(ob, "light_linking"): ob.light_linking.receiver_collection = ll_v
        if env_root is not None: ob.parent = env_root
        col.objects.link(ob)
    return len(specs)

def upgrade_nokia_and_vise_shaders(env_root: Any) -> dict[str, int]:
    """Upgrade Nokia 3310 shell & rebuild vise with dark charcoal cast-iron + brushed steel jaws/hex bolts + steel-only spec rig."""
    counts = {"nokia_shell": 0, "vise_cast_iron": 0, "vise_jaw_faces": 0, "vise_spec_lights": 0}
    vm = bpy.data.materials.get("bench_vice_01")
    nor_img = next((nd.image for nd in vm.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and "nor" in nd.image.name.lower()), None) if (vm and vm.use_nodes and vm.node_tree) else None
    for mat in bpy.data.materials:
        mn = mat.name.lower()
        if any(k in mn for k in ("nokia3310_bk", "nokia_navypolycarb", "nokia_silverbezel")):
            if _upgrade_nokia_shell_mat(mat, is_bezel=("silverbezel" in mn)): counts["nokia_shell"] += 1
        elif any(k in mn for k in ("bench_vice_01", "mat_p21_viceriseriron", "mat_p21_vicecastironfallback")):
            if _rebuild_cast_iron_mat(mat, env_root, nor_img=(nor_img if "bench_vice_01" in mn else None)): counts["vise_cast_iron"] += 1
    counts["vise_jaw_faces"] = _assign_vise_jaw_steel(_build_vise_jaw_steel_mat(env_root, nor_img=nor_img))
    counts["vise_spec_lights"] = _add_vise_spec_rig(env_root)
    return counts

def _strip_v3_false_match(mat: Any, bump_tag: str, restore_kv: tuple[tuple[str, float], ...]) -> bool:
    """Undo accidental V3 hero substring matches (e.g. 'HeroBoot'->boot, 'BackToolTop'->top) cleanly."""
    if (bsdf := _find_principled(mat)) is None or not mat.node_tree: return False
    nt, changed = mat.node_tree, False
    if (ao_mix := nt.nodes.get("V3_CreviceAOMix")) is not None:
        bc, in6 = bsdf.inputs["Base Color"], ao_mix.inputs[6]
        src = in6.links[0].from_socket if in6.is_linked else None
        for lk in list(bc.links): nt.links.remove(lk)
        if src is not None: nt.links.new(src, bc)
        else: bc.default_value = tuple(in6.default_value)
        for nm in ("V3_CreviceAO", "V3_CreviceAOMix"):
            if (nd := nt.nodes.get(nm)) is not None: nt.nodes.remove(nd)
        changed = True
    if (tag_nd := nt.nodes.get(bump_tag)) is not None:
        nrm = bsdf.inputs["Normal"]
        if nrm.is_linked and nrm.links[0].from_node.type == "BUMP":
            bmp = nrm.links[0].from_node; prev = bmp.inputs["Normal"].links[0].from_socket if bmp.inputs["Normal"].is_linked else None
            nt.links.remove(nrm.links[0])
            if prev is not None: nt.links.new(prev, nrm)
            nt.nodes.remove(bmp)
        if tag_nd.name in nt.nodes: nt.nodes.remove(tag_nd)
        changed = True
    if changed:
        for k, v in restore_kv:
            if k in bsdf.inputs and not bsdf.inputs[k].is_linked: bsdf.inputs[k].default_value = float(v)
    return changed

def finalize_v3_cinema_lights(v3_res: dict[str, Any], scene: Any) -> dict[str, Any]:
    """Mute crown glare on room lights while preserving woven cotton shirt (Rough=0.84, Sheen=0.38, Bump=0.18) & espresso hair."""
    cleaned: list[str] = []
    for mat in bpy.data.materials:
        mn = mat.name.lower()
        if "nokia_lcd" in mn and _strip_v3_false_match(mat, "V3_LeatherBump", (("Roughness", 0.22), ("Coat Weight", 0.85), ("Coat Roughness", 0.035))): cleaned.append(mat.name)
        elif "butcherblockoak" in mn and _strip_v3_false_match(mat, "V3_ShirtBump", (("Sheen Weight", 0.0),)): cleaned.append(mat.name)
        elif any(k in mn for k in ("overshirt", "shirt")) and mat.use_nodes and mat.node_tree:
            nt, bsdf = mat.node_tree, _find_principled(mat)
            if (ao_m := nt.nodes.get("V3_CreviceAOMix")) is not None: ao_m.inputs[0].default_value = 0.14
            if bsdf is not None:
                for k, v in (("Roughness", 0.84), ("Sheen Weight", 0.38), ("Sheen Roughness", 0.72)):
                    if k in bsdf.inputs and not bsdf.inputs[k].is_linked: bsdf.inputs[k].default_value = v
                if bsdf.inputs["Normal"].is_linked and bsdf.inputs["Normal"].links[0].from_node.type == "BUMP" and nt.nodes.get("V3_ShirtBump"):
                    bmp = bsdf.inputs["Normal"].links[0].from_node; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.18, 0.0018
        elif any(k in mn for k in ("hair_espresso", "babyhair_espresso")) and mat.use_nodes and mat.node_tree:
            for hn in mat.node_tree.nodes:
                if hn.type == "BSDF_HAIR_PRINCIPLED":
                    for k, val in (("Reflection", 0.28), ("Secondary Reflection", 0.22), ("Transmission", 0.12), ("Coat", 0.0), ("IOR", 1.26)):
                        if (sk := hn.inputs.get(k) or next((i for i in hn.inputs if i.name == k or i.identifier == k), None)) is not None and not sk.is_linked: sk.default_value = float(val)
    rim, acc = v3_res.get("rim") or bpy.data.objects.get("V3_CinemaCoolRim"), v3_res.get("accent") or bpy.data.objects.get("V3_CinemaWarmAccent")
    for lo, spec_cap in ((rim, 0.0), (acc, 0.06)):
        if lo is not None and lo.type == "LIGHT":
            lo.visible_camera = lo.visible_glossy = False
            if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
            if hasattr(lo.data, "specular_factor"): lo.data.specular_factor = float(spec_cap)
    for nm in _HAIR_GLOSSY_MUTE_LIGHTS:
        if (lo := bpy.data.objects.get(nm)) is not None and lo.type == "LIGHT":
            lo.visible_glossy = False
            if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
            if hasattr(lo.data, "specular_factor"): lo.data.specular_factor = 0.0
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(24, int(getattr(scene.cycles, "transparent_max_bounces", 24)))
    return {"rim_spec": float(getattr(rim.data, "specular_factor", -1.0)) if rim else -1.0, "rim_glossy": bool(rim.visible_glossy) if rim else False, "acc_glossy": bool(acc.visible_glossy) if acc else False, "sanitized_mats": cleaned}
