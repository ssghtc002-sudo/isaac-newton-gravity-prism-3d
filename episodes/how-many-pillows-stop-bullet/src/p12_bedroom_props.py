"""p12_bedroom_props.py — S3-12 Queen Bed, Animated Duvet, Nightstand, Lamp, 5:55 Digital Alarm Clock & Pillow Closet (<= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p12_bedroom_env as ENV  # noqa: E402

_SEG_ON_5 = ("a", "f", "g", "c", "d")


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))
    return t * t * (3.0 - 2.0 * t)


def _make_lampshade_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat = ENV.make_pbr_mat(name, "rough_linen", local_root, scale=3.2, box_proj=True, normal_str=0.35, rough_mult=1.08, tint=(1.00, 0.76, 0.50, 1.0), sat=0.55, val=1.18, sheen=0.40, drop_metallic=True, fallback_rgba=(0.82, 0.74, 0.62, 1.0))
    nt = mat.node_tree
    bsdf, out = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None), next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return mat
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = 0.65
    tc, sep, m_sub, m_abs, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
    tc.object = local_root; m_sub.operation, m_sub.inputs[1].default_value, m_abs.operation, mr.clamp = "SUBTRACT", 0.95, "ABSOLUTE", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 0.14, 3.8, 1.45
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Z"], m_sub.inputs[0])
    nt.links.new(m_sub.outputs["Value"], m_abs.inputs[0]); nt.links.new(m_abs.outputs["Value"], mr.inputs["Value"])
    em, add_s, lp, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value = (1.00, 0.54, 0.18, 1.0); nt.links.new(mr.outputs["Result"], em.inputs["Strength"])
    nt.links.new(bsdf.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(add_s.outputs["Shader"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_emissive_bypass_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, em, lp, tr, mx = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, strength
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_clock_acrylic_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, lp, tr, gl, lw = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeLayerWeight")
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value = (0.76, 0.76, 0.78, 1.0), (0.90, 0.92, 0.95, 1.0)
    gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = 0.025, 0.16
    nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat


def _make_vdi_plastic_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.014, 0.014, 0.016, 1.0), 0.38, 1.49
    tc, ns, vor, mix_f, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeBump")
    tc.object = local_root; vor.feature, mix_f.data_type, mix_f.inputs[0].default_value = "SMOOTH_F1", "FLOAT", 0.45
    ns.inputs["Scale"].default_value, vor.inputs["Scale"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 180.0, 260.0, 0.10, 0.0004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mix_f.inputs[2]); nt.links.new(vor.outputs["Distance"], mix_f.inputs[3])
    nt.links.new(mix_f.outputs[0], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def _build_prop_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    duv_ok = bool(ENV.resolve_pbr_maps("Fabric030", source="acg", res="2K-JPG", drop_metallic=True))
    duv_id, duv_src, duv_res, duv_tint = ("Fabric030", "acg", "2K-JPG", (0.34, 0.50, 0.84, 1.0)) if duv_ok else ("fabric_pattern_05", "ph", "2k", (0.14, 0.20, 0.36, 1.0))
    return {
        "walnut": ENV.make_pbr_mat("Mat_P12_FurnitureWalnut", "oak_veneer_01", local_root, scale=1.35, box_proj=False, normal_str=0.22, rough_mult=0.72, tint=(0.34, 0.30, 0.32, 1.0), coat=0.12, fallback_rgba=(0.11, 0.062, 0.032, 1.0)),
        "sheet": ENV.make_pbr_mat("Mat_P12_CreamFittedSheet", "cotton_jersey", local_root, scale=2.6, box_proj=True, normal_str=0.38, rough_mult=1.05, tint=(0.98, 0.96, 0.90, 1.0), sat=0.32, val=1.18, sheen=0.46, drop_metallic=True, fallback_rgba=(0.56, 0.52, 0.45, 1.0)),
        "pillow_spare": ENV.make_pbr_mat("Mat_P12_SparePillowCotton", "cotton_jersey", local_root, scale=2.8, box_proj=True, normal_str=0.34, rough_mult=1.08, tint=(1.00, 0.99, 0.96, 1.0), sat=0.16, val=1.28, sheen=0.48, drop_metallic=True, fallback_rgba=(0.68, 0.66, 0.62, 1.0)),
        "duvet": ENV.make_pbr_mat("Mat_P12_NavyCharcoalDuvet", duv_id, local_root, source=duv_src, res=duv_res, scale=2.4, box_proj=True, normal_str=0.48, rough_mult=1.08, tint=duv_tint, sheen=0.54, drop_metallic=True, fallback_rgba=(0.036, 0.052, 0.088, 1.0)),
        "duvet_cuff": ENV.make_pbr_mat("Mat_P12_DuvetCuffSlate", duv_id, local_root, source=duv_src, res=duv_res, scale=2.4, box_proj=True, normal_str=0.42, rough_mult=1.06, tint=(0.55, 0.64, 0.78, 1.0), sheen=0.50, drop_metallic=True, fallback_rgba=(0.075, 0.092, 0.125, 1.0)),
        "brass": ENV.make_bsdf_mat("Mat_P12_PropBrass", local_root, (0.78, 0.58, 0.28, 1.0), rough=0.20, met=0.95, n_scale=110.0, b_str=0.02, b_dist=0.0002),
        "shade": _make_lampshade_mat("Mat_P12_LinenLampShade", local_root),
        "bulb": _make_emissive_bypass_mat("Mat_P12_LampBulb", (1.00, 0.64, 0.24, 1.0), 12.0),
        "clock_body": _make_vdi_plastic_mat("Mat_P12_ClockBlackPolymer", local_root),
        "clock_trim": ENV.make_bsdf_mat("Mat_P12_ClockGunmetalTrim", local_root, (0.09, 0.095, 0.105, 1.0), rough=0.24, met=0.88, n_scale=80.0, b_str=0.015, b_dist=0.0002),
        "clock_face": ENV.make_bsdf_mat("Mat_P12_ClockCavityBack", local_root, (0.005, 0.005, 0.006, 1.0), rough=0.88),
        "led_on": _make_emissive_bypass_mat("Mat_P12_ClockRedLED", (1.00, 0.04, 0.015, 1.0), 14.0),
        "led_off": ENV.make_bsdf_mat("Mat_P12_ClockGhostLED", local_root, (0.022, 0.004, 0.004, 1.0), rough=0.45),
        "acrylic": _make_clock_acrylic_mat("Mat_P12_ClockAcrylicCover"),
    }


def _build_queen_bed(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    objs = [
        ENV.box_mesh("Prop_P12_BedRailL", -0.78, -0.73, -0.25, 1.74, 0.16, 0.30, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
        ENV.box_mesh("Prop_P12_BedRailR", 0.73, 0.78, -0.25, 1.74, 0.16, 0.30, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
        ENV.box_mesh("Prop_P12_BedFootboard", -0.78, 0.78, -0.25, -0.20, 0.16, 0.36, [mats["walnut"]], col, parent, bevel=0.004, plank_uv=True),
        ENV.box_mesh("Prop_P12_BedDeck", -0.73, 0.73, -0.20, 1.72, 0.23, 0.26, [mats["walnut"]], col, parent, plank_uv=True),
        ENV.box_mesh("Prop_P12_HeadboardPostL", -0.785, -0.725, 1.725, 1.795, 0.00, 1.38, [mats["walnut"]], col, parent, bevel=0.0035, plank_uv=True),
        ENV.box_mesh("Prop_P12_HeadboardPostR", 0.725, 0.785, 1.725, 1.795, 0.00, 1.38, [mats["walnut"]], col, parent, bevel=0.0035, plank_uv=True),
        ENV.box_mesh("Prop_P12_HeadboardTop", -0.785, 0.785, 1.725, 1.795, 1.31, 1.38, [mats["walnut"]], col, parent, bevel=0.004, plank_uv=True),
        ENV.box_mesh("Prop_P12_HeadboardMid", -0.73, 0.73, 1.732, 1.788, 0.55, 0.62, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
        ENV.box_mesh("Prop_P12_BedLegFL", -0.76, -0.70, -0.23, -0.17, 0.00, 0.18, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
        ENV.box_mesh("Prop_P12_BedLegFR", 0.70, 0.76, -0.23, -0.17, 0.00, 0.18, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
    ]
    for i in range(13):
        xc = -0.66 + i * (1.32 / 12.0)
        objs.append(ENV.box_mesh(f"Prop_P12_HeadboardSlat_{i:02d}", xc - 0.036, xc + 0.036, 1.742, 1.778, 0.615, 1.315, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True))
    me_m = bpy.data.meshes.new("Mesh_Prop_P12_Mattress"); me_m.materials.append(mats["sheet"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.755, 0.410)) @ Matrix.Diagonal((1.49, 1.92, 0.296, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.068, segments=6, affect="EDGES", clamp_overlap=True)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=3, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > 0.46:
            nx, ny = max(-1.0, min(1.0, v.co.x / 0.745)), max(-1.0, min(1.0, (v.co.y - 0.755) / 0.96))
            v.co.z = min(0.560, v.co.z + 0.016 * max(0.0, 1.0 - nx * nx) * max(0.0, 1.0 - ny * ny) + 0.0022 * math.sin(v.co.x * 26.0) * math.sin(v.co.y * 26.0))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_m); bm.free(); o_mat = bpy.data.objects.new("Prop_P12_Mattress", me_m); o_mat.parent = parent; col.objects.link(o_mat); objs.append(o_mat)
    return objs


def _duvet_point(u: float, v: float, pulled: float) -> tuple[float, float, float]:
    au, su = abs(u), (1.0 if u >= 0.0 else -1.0)
    if au <= 0.74:
        x, side_drop = (u / 0.74) * 0.755, 0.0
    else:
        st = (au - 0.74) / 0.26
        x = su * (0.755 + 0.046 * math.sin(0.5 * math.pi * st) + 0.010 * math.sin(v * 14.0 + su))
        side_drop = 0.31 * (st ** 1.15) * (1.0 - 0.36 * pulled * _smoothstep(0.42, 1.0, v))
    if v < 0.14:
        ft = (0.14 - v) / 0.14
        return (x, -0.24 - 0.042 * math.sin(0.5 * math.pi * ft), max(0.24, 0.565 - 0.26 * (ft ** 1.2) - side_drop * 0.65))
    tv = (v - 0.14) / 0.86
    w_pull, c_env = _smoothstep(0.28, 1.0, tv) * pulled, math.exp(-((x / 0.44) ** 2))
    leg_hump = 0.215 * max(math.exp(-(((x + 0.165) / 0.18) ** 2)), math.exp(-(((x - 0.165) / 0.18) ** 2))) * _smoothstep(0.05, 0.32, tv) * (0.85 + 0.15 * tv)
    y_rest = -0.24 + 1.29 * tv  # exact rest top lip Y = +1.05
    z_rest = 0.568 + leg_hump + 0.030 * _smoothstep(0.84, 1.0, tv) * c_env + 0.0075 * math.sin(x * 22.0) * math.sin(tv * 18.0) * (1.0 - 0.5 * _smoothstep(0.74, 1.0, au)) - side_drop
    # Finale pull-up arches cleanly forward of hero chest (ZERO clipping) & tucks to chin/nose (Y=+1.14, Z=1.21, below eyes Z=1.25)
    chest_arch = -0.056 * math.sin(math.pi * _smoothstep(0.32, 0.96, tv)) * c_env * pulled
    y_up = y_rest + 0.098 * (w_pull ** 1.25) * (0.45 + 0.55 * c_env) + chest_arch
    pinch = 0.016 * (math.exp(-(((x + 0.19) / 0.09) ** 2)) + math.exp(-(((x - 0.19) / 0.09) ** 2))) * _smoothstep(0.72, 1.0, tv) * pulled
    z_up = z_rest + 0.414 * (w_pull ** 1.15) * (0.24 + 0.76 * c_env) + pinch
    return (x, y_up, max(0.24, z_up))


def _build_animated_duvet(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new("Mesh_Prop_P12_Duvet")
    me.materials.append(mats["duvet"]); me.materials.append(mats["duvet_cuff"])
    bm, nu, nv = bmesh.new(), 44, 38
    grid = [[bm.verts.new(_duvet_point(-1.0 + 2.0 * iu / (nu - 1), iv / (nv - 1), 0.0)) for iv in range(nv)] for iu in range(nu)]
    for iu in range(nu - 1):
        for iv in range(nv - 1):
            f = bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]))
            f.smooth, f.material_index = True, (1 if iv >= nv - 4 else 0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Prop_P12_Duvet", me); obj.parent = parent; col.objects.link(obj)
    obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name="PulledUp", from_mix=False)
    idx = 0
    for iu in range(nu):
        u = -1.0 + 2.0 * iu / (nu - 1)
        for iv in range(nv): kb.data[idx].co = Vector(_duvet_point(u, iv / (nv - 1), 1.0)); idx += 1
    sol = obj.modifiers.new("DuvetThickness", "SOLIDIFY"); sol.thickness, sol.offset, sol.use_rim = 0.018, 1.0, True
    ev = getattr(C, "EV", {}) if C is not None else {}
    f0, f1 = int(ev.get("blanket_pull", 1230)), max(int(ev.get("eyes_close", 1280)), 1285)
    tf = int(getattr(C, "TOTAL_FRAMES", 1350)) if C is not None else 1350
    pull_fn = getattr(C, "blanket_pull_at", None) if C is not None else None
    for fr in sorted({1, max(1, f0 - 1), *range(f0, f1 + 1, 2), f1, min(tf, f1 + 1), tf}):
        kb.value = max(0.0, min(1.0, float(pull_fn(fr)) if callable(pull_fn) else _smoothstep(float(f0), float(f1), float(fr))))
        kb.keyframe_insert("value", frame=fr)
    return obj


def _build_nightstand_and_lamp(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    objs = [
        ENV.box_mesh("Prop_P12_NightstandTop", -1.205, -0.795, 1.255, 1.685, 0.556, 0.580, [mats["walnut"]], col, parent, bevel=0.003, plank_uv=True),
        ENV.box_mesh("Prop_P12_NightstandBody", -1.19, -0.81, 1.275, 1.67, 0.16, 0.558, [mats["walnut"]], col, parent, bevel=0.0025, plank_uv=True),
        ENV.box_mesh("Prop_P12_NightstandDrawerTop", -1.175, -0.825, 1.260, 1.278, 0.368, 0.542, [mats["walnut"]], col, parent, bevel=0.0025, plank_uv=True),
        ENV.box_mesh("Prop_P12_NightstandDrawerBot", -1.175, -0.825, 1.260, 1.278, 0.178, 0.354, [mats["walnut"]], col, parent, bevel=0.0025, plank_uv=True),
    ]
    me_hw = bpy.data.meshes.new("Mesh_Prop_P12_NightstandHW"); me_hw.materials.append(mats["walnut"]); me_hw.materials.append(mats["brass"]); bm = bmesh.new()
    for lx, ly in ((-1.15, 1.31), (-0.85, 1.31), (-1.15, 1.63), (-0.85, 1.63)):
        ENV.add_lathe(bm, ((0.011, 0.0), (0.012, 0.025)), 18, lx, ly, 0.0, 1); ENV.add_lathe(bm, ((0.012, 0.025), (0.018, 0.165)), 18, lx, ly, 0.0, 0)
    for kz in (0.455, 0.266):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=22, radius1=0.0055, radius2=0.0055, depth=0.016, matrix=Matrix.Translation((-1.00, 1.252, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=26, radius1=0.012, radius2=0.013, depth=0.009, matrix=Matrix.Translation((-1.00, 1.242, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces:
        if f.calc_center_median().y < 1.26: f.material_index = 1
        f.smooth = True
    bm.to_mesh(me_hw); bm.free(); o_hw = bpy.data.objects.new("Prop_P12_NightstandHW", me_hw); o_hw.parent = parent; col.objects.link(o_hw); objs.append(o_hw)
    # Bedside Table Lamp at (-1.04, 1.55, 0.58..1.08)
    lx, ly, lz = -1.04, 1.55, 0.580
    me_lb = bpy.data.meshes.new("Mesh_Prop_P12_LampBase"); me_lb.materials.append(mats["brass"]); me_lb.materials.append(mats["bulb"]); bm = bmesh.new()
    ENV.add_lathe(bm, ((0.072, 0.0), (0.074, 0.010), (0.068, 0.022), (0.042, 0.036), (0.024, 0.060), (0.028, 0.145), (0.014, 0.220), (0.011, 0.295), (0.018, 0.305), (0.018, 0.330)), 44, lx, ly, lz, 0)
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.028, matrix=Matrix.Translation((lx, ly, lz + 0.375)))
    for f in bm.faces:
        if f.calc_center_median().z > lz + 0.340: f.material_index = 1
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_lb); bm.free()
    o_lb = bpy.data.objects.new("Prop_P12_LampBase", me_lb); o_lb.parent = parent; col.objects.link(o_lb); objs.append(o_lb)
    me_sh = bpy.data.meshes.new("Mesh_Prop_P12_LampShade"); me_sh.materials.append(mats["shade"]); me_sh.materials.append(mats["brass"]); bm = bmesh.new()
    ENV.add_lathe(bm, ((0.132, 0.240), (0.128, 0.305), (0.123, 0.370), (0.118, 0.435), (0.115, 0.500)), 64, lx, ly, lz, 0, cap_bot=False, cap_top=False)
    bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028)
    ENV.add_lathe(bm, ((0.134, 0.238), (0.134, 0.244), (0.130, 0.244), (0.130, 0.238)), 64, lx, ly, lz, 1, cap_bot=False, cap_top=False)
    ENV.add_lathe(bm, ((0.117, 0.496), (0.117, 0.502), (0.113, 0.502), (0.113, 0.496)), 64, lx, ly, lz, 1, cap_bot=False, cap_top=False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_sh); bm.free()
    o_sh = bpy.data.objects.new("Prop_P12_LampShade", me_sh); o_sh.parent = parent; col.objects.link(o_sh); objs.append(o_sh)
    return objs


def _add_hex_seg(bm: Any, cx: float, cz: float, length: float, thick: float, horiz: bool, y_tilt: Matrix, mat_idx: int) -> None:
    hl, ht, pt = 0.5 * length, 0.5 * thick, 0.48 * thick
    pts2 = ((-hl, 0.0), (-hl + pt, -ht), (hl - pt, -ht), (hl, 0.0), (hl - pt, ht), (-hl + pt, ht))
    if not horiz: pts2 = [(q, p) for p, q in pts2]
    vb = [bm.verts.new(y_tilt @ Vector((cx + px, 0.0, cz + pz))) for px, pz in pts2]
    vf = [bm.verts.new(y_tilt @ Vector((cx + px, -0.0018, cz + pz))) for px, pz in pts2]
    for fvs in (list(reversed(vb)), vf): bm.faces.new(fvs).material_index = mat_idx
    for i in range(6): j = (i + 1) % 6; bm.faces.new((vb[i], vb[j], vf[j], vf[i])).material_index = mat_idx


def _build_alarm_clock_555(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> list[bpy.types.Object]:
    """Hero Prop: angled matte-black clock at CLOCK_POS facing (+0.45, -0.89, 0) with physical 3D glowing red 5:55 LEDs."""
    cpos = tuple(getattr(C, "CLOCK_POS", (-0.92, 1.40, 0.58))) if C is not None else (-0.92, 1.40, 0.58)
    root = bpy.data.objects.new("Prop_P12_AlarmClockRoot", None)
    root.location, root.rotation_euler, root.parent = Vector(cpos), (0.0, 0.0, math.atan2(0.45, 0.89)), parent; col.objects.link(root)
    me_b = bpy.data.meshes.new("Mesh_Prop_P12_ClockBody")
    me_b.materials.append(mats["clock_body"]); me_b.materials.append(mats["clock_trim"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.043)) @ Matrix.Diagonal((0.158, 0.066, 0.080, 1.0)))
    for v in bm.verts:
        if v.co.y < 0.0 and v.co.z > 0.02: v.co.y += 0.0138  # 10-deg angled display rake
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0044, segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = (abs(f.normal.x) < 0.92 and abs(f.normal.y) < 0.92 and abs(f.normal.z) < 0.92)
    bm.to_mesh(me_b); bm.free(); o_body = bpy.data.objects.new("Prop_P12_ClockBody", me_b); o_body.parent = root; col.objects.link(o_body)
    objs = [
        root, o_body,
        ENV.box_mesh("Prop_P12_ClockSnooze", -0.029, 0.029, -0.008, 0.015, 0.081, 0.087, [mats["clock_trim"]], col, root, bevel=0.0015),
        ENV.box_mesh("Prop_P12_ClockBtnL", -0.054, -0.039, -0.004, 0.010, 0.081, 0.0855, [mats["clock_trim"]], col, root, bevel=0.001),
        ENV.box_mesh("Prop_P12_ClockBtnR1", 0.039, 0.050, -0.004, 0.010, 0.081, 0.0855, [mats["clock_trim"]], col, root, bevel=0.001),
        ENV.box_mesh("Prop_P12_ClockBtnR2", 0.056, 0.066, -0.004, 0.010, 0.081, 0.0855, [mats["clock_trim"]], col, root, bevel=0.001),
    ]
    tilt_m = Matrix.Translation((0.0, -0.0272, 0.044)) @ Matrix.Rotation(math.radians(-9.8), 4, "X")
    me_led = bpy.data.meshes.new("Mesh_Prop_P12_Clock555LEDs")
    me_led.materials.append(mats["clock_face"]); me_led.materials.append(mats["led_on"]); me_led.materials.append(mats["led_off"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=tilt_m @ Matrix.Translation((0.0, 0.0012, 0.0)) @ Matrix.Diagonal((0.146, 0.002, 0.064, 1.0)))
    for f in bm.faces: f.material_index = 0
    sw, sh, st = 0.0205, 0.0200, 0.0044
    sdef = {"a": (0.0, sh, sw, True), "g": (0.0, 0.0, sw, True), "d": (0.0, -sh, sw, True), "f": (-0.5 * sw, 0.5 * sh, sh - 0.001, False), "b": (0.5 * sw, 0.5 * sh, sh - 0.001, False), "e": (-0.5 * sw, -0.5 * sh, sh - 0.001, False), "c": (0.5 * sw, -0.5 * sh, sh - 0.001, False)}
    for dx in (-0.041, 0.009, 0.043):
        for sk, (ox, oz, sl, hz) in sdef.items(): _add_hex_seg(bm, dx + ox, oz, sl, st, hz, tilt_m, 1 if sk in _SEG_ON_5 else 2)
    for dot_x, dot_z, rad in ((-0.016, 0.009, 0.0027), (-0.016, -0.009, 0.0027), (-0.062, 0.0175, 0.0021)):
        dv = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad, radius2=rad * 0.85, depth=0.0020, matrix=tilt_m @ Matrix.Translation((dot_x, -0.0010, dot_z)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))["verts"])
        for f in bm.faces:
            if any(v in dv for v in f.verts): f.material_index = 1; f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_led); bm.free()
    o_led = bpy.data.objects.new("Prop_P12_Clock555LEDs", me_led); o_led.parent = root; col.objects.link(o_led); objs.append(o_led)
    me_ac = bpy.data.meshes.new("Mesh_Prop_P12_ClockAcrylic"); me_ac.materials.append(mats["acrylic"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=tilt_m @ Matrix.Translation((0.0, -0.0034, 0.0)) @ Matrix.Diagonal((0.148, 0.0018, 0.066, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0006, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); bm.to_mesh(me_ac); bm.free(); o_ac = bpy.data.objects.new("Prop_P12_ClockAcrylic", me_ac); o_ac.parent = root; col.objects.link(o_ac); objs.append(o_ac)
    return objs


def _build_spare_pillow(name: str, loc: tuple[float, float, float], yaw_deg: float, mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts:
        px, py, pz = v.co.x, v.co.y, v.co.z; sq = 1.0 + 0.24 * (1.0 - pz * pz)
        v.co = Vector((px * 0.145 * sq, py * 0.195 * sq, pz * (0.042 + 0.028 * max(0.0, 1.0 - 0.65 * (px * px + py * py))) + 0.004 * math.sin(px * 7.0) * math.cos(py * 5.0)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.parent = Vector(loc), (0.0, 0.0, math.radians(yaw_deg)), parent; col.objects.link(obj); return obj


def _build_pillow_closet(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    """Warm walnut wardrobe flush to +Y back wall on hero's left (X in [1.18, 1.86], Y in [1.82, 2.36], Z=0..1.85, 100% camera ray-clear)."""
    x0, x1, y0, y1, z1 = 1.18, 1.86, 1.82, 2.36, 1.85
    xc = 0.5 * (x0 + x1)
    objs = [
        ENV.box_mesh("Prop_P12_ClosetPlinth", x0, x1, y0 + 0.015, y1, 0.00, 0.09, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetCrown", x0 - 0.018, x1 + 0.018, y0 - 0.018, y1 + 0.010, z1 - 0.05, z1, [mats["walnut"]], col, parent, bevel=0.0035, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetSideL", x0, x0 + 0.026, y0, y1, 0.09, z1 - 0.05, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetSideR", x1 - 0.026, x1, y0, y1, 0.09, z1 - 0.05, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetBack", x0, x1, y1 - 0.022, y1, 0.09, z1 - 0.05, [mats["walnut"]], col, parent, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetDoorL", x0 + 0.012, xc - 0.003, y0 - 0.022, y0, 0.095, z1 - 0.055, [mats["walnut"]], col, parent, bevel=0.0025, plank_uv=True),
        ENV.box_mesh("Prop_P12_ClosetPullL", xc - 0.032, xc - 0.020, y0 - 0.044, y0 - 0.020, 0.88, 1.04, [mats["brass"]], col, parent, bevel=0.002),
    ]
    for si, sz in enumerate((0.46, 0.90, 1.34)):
        objs.append(ENV.box_mesh(f"Prop_P12_ClosetShelf_{si}", x0 + 0.024, x1 - 0.024, y0 + 0.015, y1 - 0.020, sz - 0.022, sz, [mats["walnut"]], col, parent, bevel=0.0015, plank_uv=True))
        for pi, (px, dz, yaw) in enumerate(((xc + 0.10, 0.064, -7.0), (xc + 0.08, 0.175, 5.0))):
            objs.append(_build_spare_pillow(f"Prop_P12_SparePillow_S{si}_{pi}", (px, 0.5 * (y0 + y1), sz + dz), yaw, mats["pillow_spare"], col, parent))
    piv = bpy.data.objects.new("Prop_P12_ClosetDoorRHinge", None); piv.location, piv.rotation_euler, piv.parent = Vector((x1 - 0.012, y0, 0.0)), (0.0, 0.0, math.radians(44.0)), parent; col.objects.link(piv)
    objs.append(ENV.box_mesh("Prop_P12_ClosetDoorR", -(0.5 * (x1 - x0) - 0.015), 0.0, -0.022, 0.0, 0.095, z1 - 0.055, [mats["walnut"]], col, piv, bevel=0.0025, plank_uv=True))
    objs.append(ENV.box_mesh("Prop_P12_ClosetPullR", -(0.5 * (x1 - x0) - 0.034), -(0.5 * (x1 - x0) - 0.022), -0.044, -0.020, 0.88, 1.04, [mats["brass"]], col, piv, bevel=0.002))
    return objs


def build_bedroom_props(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble Queen Bed, Animated Navy-Charcoal Duvet, Nightstand, Lamp, 5:55 Digital Alarm Clock & Pillow Closet."""
    root = bpy.data.objects.new("Prop_P12_BedroomPropsRoot", None)
    root.empty_display_type, root.empty_display_size, root.hide_render, root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(root)
    mats = _build_prop_materials(root)
    return {
        "props_root": root, "materials": mats, "bed": _build_queen_bed(mats, col, root),
        "duvet": _build_animated_duvet(mats, col, root, C), "nightstand_and_lamp": _build_nightstand_and_lamp(mats, col, root),
        "alarm_clock": _build_alarm_clock_555(mats, col, root, C), "pillow_closet": _build_pillow_closet(mats, col, root),
    }
