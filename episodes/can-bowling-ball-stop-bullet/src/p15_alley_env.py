"""p15_alley_env.py — S3-15 Mode C/D Retro-Modern Bowling Alley, 4K HDRI, Oiled Maple Lane & Constant Lighting (<= 350 lines)."""
from __future__ import annotations

import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA, studio_compositor as SC  # noqa: E402

BALL_RETURN_BK_ID = "0c835f9e-6c96-44ad-9433-1e4c7bf416cc"
CEIL_Z, FOUL_Y = 3.40, 1.60


def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir(): return out
    toks = (("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")), ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic", "_metal")), ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower(): continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out

def resolve_pbr_maps(candidates: tuple[tuple[str, str], ...], drop_metallic: bool = True) -> dict[str, Path]:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid, src in candidates:
        res, bucket = ("2k", "textures_ph") if src == "ph" else ("2K-JPG", "textures_acg"); sub = f"{aid}_{res}"
        for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
            if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
    for aid, src in candidates:
        try:
            maps = cc0_assets.fetch_polyhaven_pbr(aid, res="2k") if src == "ph" else cc0_assets.fetch_ambientcg_pbr(aid, res="2K-JPG")
            if drop_metallic: maps.pop("metallic", None)
            if maps: return maps
        except Exception: continue
    return {}

def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.5, met: float = 0.0, sheen: float = 0.0, coat: float = 0.0, coat_rough: float = 0.10, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001, spec_ior: float = 0.45) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    for k, v in (("Specular IOR Level", spec_ior), ("Sheen Weight", sheen), ("Coat Weight", coat), ("Coat Roughness", coat_rough)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, n_scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def make_pbr_mat(name: str, candidates: tuple[tuple[str, str], ...], local_root: Any, scale: float = 1.0, box_blend: float = 0.22, normal_str: float = 0.45, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float | None = None, sheen: float = 0.0, coat: float = 0.0, coat_rough: float = 0.06, drop_metallic: bool = True, fallback_rgba: tuple[float, float, float, float] = (0.35, 0.25, 0.16, 1.0), fallback_rough: float = 0.50, fallback_met: float = 0.0) -> bpy.types.Material:
    maps = resolve_pbr_maps(candidates, drop_metallic=drop_metallic)
    if not maps:
        return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), met=fallback_met, sheen=sheen, coat=coat, coat_rough=coat_rough, n_scale=28.0, b_str=0.05, spec_ior=(0.42 if spec_ior is None else spec_ior))
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=box_blend, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0])
                cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type = "MINMAX"; cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = float(min_rough), float(max_rough)
                nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Sheen Weight", sheen), ("Coat Weight", coat), ("Coat Roughness", coat_rough)):
            if v is not None and k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
    return mat

def _enhance_maple_lane_mat(mat: bpy.types.Material, local_root: Any) -> bpy.types.Material:
    """Layer crisp local-space 39-board maple wood grain, plank seams, 0.14..0.24 wear breakup & 0.95/0.06 lacquer clearcoat."""
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    tc, sep, mul_b, fl_b, fr_b, inv_f, mn_e, wn, mp_g, ns_g, mp_w, ns_w = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexWhiteNoise", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapping", "ShaderNodeTexNoise"))
    mr_s, mr_sd, mx_bg, cr, mx_sm, mx_wr, mr_r, bmp = (nt.nodes.new(t) for t in ("ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeValToRGB", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
    tc.object, mul_b.operation, mul_b.inputs[1].default_value, fl_b.operation, fr_b.operation = local_root, "MULTIPLY", 37.0, "FLOOR", "FRACT"
    inv_f.operation, inv_f.inputs[0].default_value, mn_e.operation, wn.noise_dimensions = "SUBTRACT", 1.0, "MINIMUM", "1D"
    mp_g.inputs["Scale"].default_value, ns_g.inputs["Scale"].default_value, ns_g.inputs["Detail"].default_value, ns_g.inputs["Roughness"].default_value, ns_g.inputs["Distortion"].default_value = (26.0, 1.65, 8.0), 4.2, 8.0, 0.62, 0.65
    mp_w.inputs["Scale"].default_value, ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value, ns_w.inputs["Roughness"].default_value = (2.8, 0.22, 1.0), 3.2, 6.0, 0.58
    mr_s.clamp, mr_s.inputs["From Min"].default_value, mr_s.inputs["From Max"].default_value, mr_s.inputs["To Min"].default_value, mr_s.inputs["To Max"].default_value = True, 0.0, 0.055, 0.0, 1.0
    mr_sd.clamp, mr_sd.inputs["From Min"].default_value, mr_sd.inputs["From Max"].default_value, mr_sd.inputs["To Min"].default_value, mr_sd.inputs["To Max"].default_value = True, 0.0, 1.0, 0.64, 1.0
    mx_bg.data_type, mx_bg.clamp_factor, mx_bg.inputs[0].default_value = "FLOAT", True, 0.55
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.16, (0.42, 0.23, 0.082, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.56, (0.68, 0.43, 0.175, 1.0); cr.color_ramp.elements.new(0.88).color = (0.85, 0.60, 0.280, 1.0)
    mx_sm.data_type, mx_sm.blend_type, mx_sm.clamp_factor, mx_sm.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    mx_wr.data_type, mx_wr.clamp_factor, mx_wr.inputs[0].default_value = "FLOAT", True, 0.30
    mr_r.clamp, mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, 0.22, 0.78, 0.14, 0.24
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.075, 0.00038
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], mul_b.inputs[0]), (mul_b.outputs["Value"], fl_b.inputs[0]), (mul_b.outputs["Value"], fr_b.inputs[0]), (fl_b.outputs["Value"], wn.inputs["W"]), (fr_b.outputs["Value"], inv_f.inputs[1]), (fr_b.outputs["Value"], mn_e.inputs[0]), (inv_f.outputs["Value"], mn_e.inputs[1]), (mn_e.outputs["Value"], mr_s.inputs["Value"]), (mr_s.outputs["Result"], mr_sd.inputs["Value"]), (tc.outputs["Object"], mp_g.inputs["Vector"]), (mp_g.outputs["Vector"], ns_g.inputs["Vector"]), (tc.outputs["Object"], mp_w.inputs["Vector"]), (mp_w.outputs["Vector"], ns_w.inputs["Vector"]), (wn.outputs["Value"], mx_bg.inputs[2]), (ns_g.outputs["Fac"], mx_bg.inputs[3]), (mx_bg.outputs[0], cr.inputs["Fac"]), (cr.outputs["Color"], mx_sm.inputs[6]), (mr_sd.outputs["Result"], mx_sm.inputs[7]), (ns_w.outputs["Fac"], mx_wr.inputs[2]), (ns_g.outputs["Fac"], mx_wr.inputs[3]), (mx_wr.outputs[0], mr_r.inputs["Value"])): nt.links.new(a, b)
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0]); mb = nt.nodes.new("ShaderNodeMix"); mb.data_type, mb.clamp_factor, mb.inputs[0].default_value = "RGBA", True, 0.62
        nt.links.new(src, mb.inputs[6]); nt.links.new(mx_sm.outputs[2], mb.inputs[7]); nt.links.new(mb.outputs[2], bc)
    else: nt.links.new(mx_sm.outputs[2], bc)
    for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    hb = nt.nodes.new("ShaderNodeMix"); hb.data_type, hb.clamp_factor, hb.inputs[0].default_value = "FLOAT", True, 0.45
    nt.links.new(mr_s.outputs["Result"], hb.inputs[2]); nt.links.new(ns_g.outputs["Fac"], hb.inputs[3]); nt.links.new(hb.outputs[0], bmp.inputs["Height"])
    nrm = bsdf.inputs["Normal"]
    if nrm.is_linked: prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)
    for k, v in (("Specular IOR Level", 0.56), ("Coat Weight", 0.95), ("Coat Roughness", 0.06), ("Coat IOR", 1.54)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    return mat

def _make_emissive_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); return mat

def _build_alley_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    return {
        "maple_lane": _enhance_maple_lane_mat(make_pbr_mat("Mat_P15_OiledMapleLane", (("wood_floor", "ph"), ("Wood089", "acg"), ("Wood051", "acg"), ("wood_table_001", "ph")), local_root, scale=0.82, box_blend=0.16, normal_str=0.24, rough_mult=0.58, min_rough=0.14, max_rough=0.24, spec_ior=0.56, coat=0.95, coat_rough=0.06, tint=(1.00, 0.80, 0.52, 1.0), fallback_rgba=(0.60, 0.39, 0.18, 1.0), fallback_rough=0.19), local_root),
        "deck_wood": make_pbr_mat("Mat_P15_DarkDeckWood", (("wood_table_001", "ph"), ("Wood096", "acg"), ("brown_planks_03", "ph")), local_root, scale=0.72, box_blend=0.22, normal_str=0.42, rough_mult=0.84, min_rough=0.34, max_rough=0.58, spec_ior=0.44, coat=0.20, coat_rough=0.18, tint=(0.48, 0.34, 0.22, 1.0), fallback_rgba=(0.24, 0.16, 0.10, 1.0), fallback_rough=0.46),
        "wall_wood": make_pbr_mat("Mat_P15_AcousticTimber", (("wood_plank_wall", "ph"), ("Wood096", "acg"), ("wood_table_001", "ph")), local_root, scale=0.68, box_blend=0.24, normal_str=0.50, rough_mult=0.90, min_rough=0.42, max_rough=0.68, spec_ior=0.36, coat=0.12, coat_rough=0.24, tint=(0.62, 0.40, 0.22, 1.0), fallback_rgba=(0.34, 0.21, 0.11, 1.0), fallback_rough=0.56),
        "wall_acoustic": make_pbr_mat("Mat_P15_AcousticWall", (("Concrete034", "acg"), ("concrete_wall_006", "ph")), local_root, scale=0.58, box_blend=0.25, normal_str=0.34, rough_mult=0.98, min_rough=0.64, max_rough=0.86, spec_ior=0.28, tint=(0.24, 0.28, 0.38, 1.0), fallback_rgba=(0.14, 0.17, 0.24, 1.0), fallback_rough=0.76),
        "steel": make_pbr_mat("Mat_P15_AlleySteel", (("Metal032", "acg"), ("Metal048B", "acg")), local_root, scale=1.35, box_blend=0.16, normal_str=0.20, rough_mult=0.74, min_rough=0.22, max_rough=0.38, spec_ior=0.54, drop_metallic=False, tint=(0.44, 0.48, 0.56, 1.0), fallback_rgba=(0.18, 0.20, 0.25, 1.0), fallback_rough=0.30, fallback_met=0.86),
        "ball_return_navy": make_bsdf_mat("Mat_P15_BallReturnNavy", local_root, (0.032, 0.062, 0.145, 1.0), rough=0.22, met=0.72, coat=0.78, coat_rough=0.06, n_scale=90.0, b_str=0.015, b_dist=0.0003, spec_ior=0.54),
        "chrome": make_bsdf_mat("Mat_P15_BrushedChrome", local_root, (0.76, 0.79, 0.84, 1.0), rough=0.16, met=0.96, n_scale=120.0, b_str=0.015, b_dist=0.0002, spec_ior=0.58),
        "gutter_black": make_bsdf_mat("Mat_P15_GutterMatteBlack", local_root, (0.022, 0.025, 0.032, 1.0), rough=0.46, met=0.08, n_scale=65.0, b_str=0.04, b_dist=0.0005, spec_ior=0.40),
        "inlay_dark": make_bsdf_mat("Mat_P15_LaneInlay", local_root, (0.032, 0.018, 0.011, 1.0), rough=0.22, coat=0.65, coat_rough=0.06, spec_ior=0.50),
        "sweep_curtain": make_bsdf_mat("Mat_P15_SweepCurtain", local_root, (0.085, 0.105, 0.165, 1.0), rough=0.78, sheen=0.42, n_scale=42.0, b_str=0.05, b_dist=0.001, spec_ior=0.26),
        "pendant_shade": make_bsdf_mat("Mat_P15_PendantShade", local_root, (0.035, 0.040, 0.054, 1.0), rough=0.26, met=0.45, coat=0.50, coat_rough=0.08),
        "brass": make_bsdf_mat("Mat_P15_RetroBrass", local_root, (0.86, 0.64, 0.30, 1.0), rough=0.24, met=0.94, n_scale=110.0, b_str=0.02, b_dist=0.0002),
        "bulb_3200k": _make_emissive_mat("Mat_P15_Bulb3200K", (1.00, 0.72, 0.36, 1.0), 6.2),
        "sconce_3200k": _make_emissive_mat("Mat_P15_Sconce3200K", (1.00, 0.50, 0.14, 1.0), 1.15),
        "cove_warm": _make_emissive_mat("Mat_P15_CoveWarm", (1.00, 0.50, 0.14, 1.0), 0.70),
        "neon_cyan": _make_emissive_mat("Mat_P15_NeonCyan", (0.08, 0.86, 1.00, 1.0), 5.4),
        "neon_magenta": _make_emissive_mat("Mat_P15_NeonMagenta", (1.00, 0.16, 0.64, 1.0), 5.4),
        "masking_glow": _make_emissive_mat("Mat_P15_MaskingAccent", (1.00, 0.68, 0.30, 1.0), 4.6),
        "screen_glow": _make_emissive_mat("Mat_P15_ScoringScreen", (0.20, 0.76, 0.96, 1.0), 3.6),
    }


def _box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, bevel_segs: int = 2) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in list(bm.faces):
        f.smooth = bevel > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _build_curved_gutter(name: str, side: int, y0: float, y1: float, x_in: float, x_out: float, mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm = bmesh.new()
    xc, rx, depth, thick, segs = side * 0.5 * (x_in + x_out), 0.5 * (x_out - x_in), 0.095, 0.018, 24
    prof = [(xc - rx * math.cos(math.pi * i / segs), -depth * math.sin(math.pi * i / segs)) for i in range(segs + 1)] + [(xc - (rx + thick) * math.cos(math.pi * i / segs), -(depth + thick) * math.sin(math.pi * i / segs)) for i in range(segs, -1, -1)]
    r0, r1, n = [bm.verts.new((px, y0, pz)) for px, pz in prof], [bm.verts.new((px, y1, pz)) for px, pz in prof], len(prof)
    for i in range(n):
        bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i])).smooth = True
    bm.faces.new(tuple(reversed(r0))); bm.faces.new(tuple(r1))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _build_lane_inlays(lane_hw: float, mat: bpy.types.Material, col: Any, parent: Any) -> list[bpy.types.Object]:
    objs = [_box_mesh("Env_P15_FoulLine", -lane_hw, lane_hw, FOUL_Y - 0.014, FOUL_Y + 0.014, -0.0005, 0.0006, [mat], col, parent)]
    me = bpy.data.meshes.new("Mesh_Env_P15_LaneArrows"); me.materials.append(mat); bm = bmesh.new()
    for i in range(-3, 4):
        cx, yt, hw, ln = i * 0.130, 4.32 - abs(i) * 0.18, 0.017, 0.26
        pts = ((cx, yt + ln), (cx - hw, yt), (cx + hw, yt))
        vb, vt = [bm.verts.new((px, py, -0.0004)) for px, py in pts], [bm.verts.new((px, py, 0.0005)) for px, py in pts]
        bm.faces.new((vt[0], vt[1], vt[2])); bm.faces.new((vb[2], vb[1], vb[0]))
        for k in range(3):
            bm.faces.new((vb[k], vb[(k + 1) % 3], vt[(k + 1) % 3], vt[k]))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.011, radius2=0.011, depth=0.0010, matrix=Matrix.Translation((cx, 2.08, 0.0001)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    arrows = bpy.data.objects.new("Env_P15_LaneArrows", me); arrows.parent = parent; col.objects.link(arrows); objs.append(arrows); return objs

def _build_alley_pendant(name: str, pos: tuple[float, float, float], mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for mk in ("steel", "pendant_shade", "brass", "bulb_3200k"):
        me.materials.append(mats[mk])
    bm, rod_h = bmesh.new(), max(0.12, CEIL_Z - pos[2] - 0.16)
    for r1, r2, h, zc, mi in ((0.072, 0.064, 0.028, CEIL_Z - pos[2] - 0.014, 0), (0.011, 0.011, rod_h, 0.16 + 0.5 * rod_h, 0), (0.042, 0.030, 0.065, 0.145, 2), (0.245, 0.068, 0.155, 0.052, 1), (0.252, 0.245, 0.016, -0.018, 2), (0.228, 0.056, 0.132, 0.044, 3)):
        for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation((0.0, 0.0, zc)))["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = mi, True
    for v in bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=0.052, matrix=Matrix.Translation((0.0, 0.0, 0.016)))["verts"]:
        for f in v.link_faces:
            f.material_index, f.smooth = 3, True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.parent = Vector(pos), parent; col.objects.link(obj); return obj

def _build_scoring_monitor(name: str, x: float, y: float, z: float, w: float, h: float, mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    hw, hh = 0.5 * w, 0.5 * h
    return [_box_mesh(f"{name}_Frame", x - hw, x + hw, y - 0.045, y + 0.045, z - hh, z + hh, [mats["steel"]], col, parent, bevel=0.008), _box_mesh(f"{name}_Screen", x - hw + 0.028, x + hw - 0.028, y - 0.050, y - 0.044, z - hh + 0.028, z + hh - 0.028, [mats["screen_glow"]], col, parent), _box_mesh(f"{name}_Header", x - hw + 0.028, x + hw - 0.028, y - 0.052, y - 0.046, z + hh - 0.068, z + hh - 0.032, [mats["masking_glow"]], col, parent), _box_mesh(f"{name}_Stem", x - 0.018, x + 0.018, y - 0.018, y + 0.018, z + hh, CEIL_Z, [mats["steel"]], col, parent)]

def _strip_and_place_prop(root: bpy.types.Object, loc: tuple[float, float, float], mats: dict[str, Any], parent: Any) -> None:
    bpy.context.view_layer.update()
    for ob in list(root.children_recursive):
        if ob.type in ("CAMERA", "LIGHT", "LIGHT_PROBE") or (ob.type == "MESH" and (ob.display_type in ("BOUNDS", "WIRE") or (len(ob.data.polygons) <= 12 and not ob.data.materials))):
            for ch in list(ob.children):
                mw = ch.matrix_world.copy(); ch.parent = root; ch.matrix_parent_inverse = root.matrix_world.inverted(); ch.matrix_world = mw
            bpy.data.objects.remove(ob, do_unlink=True)
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    for m in meshes:
        for p in m.data.polygons: p.use_smooth = True
        nm_l = m.name.lower()
        if "machine" in nm_l: mod = m.modifiers.new("SmoothHood", "SUBSURF"); mod.levels, mod.render_levels = 1, 2
        if not m.data.materials: m.data.materials.append(mats["ball_return_navy"])
        for slot in m.material_slots:
            mn = (slot.material.name if slot.material else "").lower()
            slot.material = mats["chrome"] if ("metal" in mn or "rack" in nm_l) else (mats["gutter_black"] if any(k in mn or k in nm_l for k in ("black", "rubber", "leather", "joint")) else mats["ball_return_navy"])
    if meshes:
        bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        if (max(p.x for p in pts) - min(p.x for p in pts)) > (max(p.y for p in pts) - min(p.y for p in pts)) * 1.10: root.rotation_euler = (0.0, 0.0, math.radians(90.0))
        bpy.context.view_layer.update(); pts2 = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        root.location += Vector((loc[0] - 0.5 * (min(p.x for p in pts2) + max(p.x for p in pts2)), loc[1] - 0.5 * (min(p.y for p in pts2) + max(p.y for p in pts2)), loc[2] - min(p.z for p in pts2)))
    else: root.location = Vector(loc)
    root.parent = parent

def _load_ball_returns(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    props: list[bpy.types.Object] = []
    for nm, loc in (("Env_P15_BallReturnLeft", (-1.48, 2.95, 0.0)), ("Env_P15_BallReturnRight", (1.48, 2.95, 0.0))):
        try:
            ob = cc0_assets.load_blendkit_model(BALL_RETURN_BK_ID, root_name=nm, collection=col, target_max_dim_m=1.45, ground_z0=True)
            _strip_and_place_prop(ob, loc, mats, parent); props.append(ob)
        except Exception:
            x, y, z = loc; props.append(_box_mesh(f"{nm}_Fallback", x - 0.24, x + 0.24, y - 0.58, y + 0.58, z, z + 0.62, [mats["ball_return_navy"]], col, parent, bevel=0.05, bevel_segs=3))
    return props

def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 80.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.52
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    for attr, val in (("diffuse_factor", diff_fac), ("specular_factor", spec_fac)):
        if hasattr(ld, attr): setattr(ld, attr, float(val))
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _setup_alley_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for aid in ("brown_photostudio_02", "studio_small_09"):
        fn = f"hdris/{aid}_4k.exr"
        exr_ov = next((p for p in (env_cache / fn, Path("/tmp/studio_cc0_cache") / fn, Path("/mnt/studio_cache/cc0") / fn) if p.is_file()), None)
        try:
            world = cc0_assets.apply_hdri_world(asset_id=aid, res="4k", strength=0.58, rot_z_deg=110.0, camera_bg_linear=(0.022, 0.026, 0.042), camera_bg_strength=0.55, exr_path_override=exr_ov)
            if scene is not None: scene.world = world
            return world
        except Exception: continue
    world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P15_BowlingAlley")
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.08, 0.10, 0.16, 1.0), 0.58
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def build_alley_environment(scene: Any, col: Any, C: Any = None) -> dict[str, Any]:
    """Build S3-15 Mode C/D Retro-Modern Bowling Alley + 0.58 4K HDRI + Ball Returns + Sculpted Directional Lighting + LL_P15_EyesOnly."""
    if C is None: import p15_contract as C  # noqa: E402
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.42, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.50, glare_size=0.45, glare_strength=0.16, dispersion=0.0, vignette_factor=0.08)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P15_AlleyRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True
    col.objects.link(env_root)
    x0, x1, y0, y1 = float(C.ALLEY_X_MIN), float(C.ALLEY_X_MAX), float(C.ALLEY_Y_MIN), float(C.ALLEY_Y_MAX)
    lh, go, z_line, y_pin = float(C.LANE_HALF_W), float(C.GUTTER_OUTER_X), float(C.Z_LINE), float(C.Y_PIN_DECK)
    eye_tgt, ball_c = tuple(C.HERO_EYES_WORLD), tuple(C.BALL_CENTER_WORLD)
    world, mats = _setup_alley_hdri(scene), _build_alley_materials(env_root)
    lane_objs = [_box_mesh("Env_P15_OiledMapleLane", -lh, lh, y0, y1, -0.045, 0.0, [mats["maple_lane"]], col, env_root, bevel=0.002), _build_curved_gutter("Env_P15_GutterLeft", -1, y0, y1, lh, go, mats["gutter_black"], col, env_root), _build_curved_gutter("Env_P15_GutterRight", 1, y0, y1, lh, go, mats["gutter_black"], col, env_root)] + _build_lane_inlays(lh, mats["inlay_dark"], col, env_root)
    arch_specs = [
        ("DeckLeft", x0, -go, y0, y1, -0.045, 0.0, "deck_wood", 0.0), ("DeckRight", go, x1, y0, y1, -0.045, 0.0, "deck_wood", 0.0), ("NeighborLaneL", x0 + 0.14, -1.20, y0, y1, -0.004, 0.002, "maple_lane", 0.0), ("NeighborLaneR", 1.20, x1 - 0.14, y0, y1, -0.004, 0.002, "maple_lane", 0.0),
        ("GutterCapL", -go - 0.055, -go, y0, 8.65, 0.0, 0.062, "gutter_black", 0.004), ("GutterCapR", go, go + 0.055, y0, 8.65, 0.0, 0.062, "gutter_black", 0.004), ("NeonStripL", -go - 0.036, -go - 0.018, y0 + 0.10, 8.58, 0.058, 0.066, "neon_cyan", 0.0), ("NeonStripR", go + 0.018, go + 0.036, y0 + 0.10, 8.58, 0.058, 0.066, "neon_magenta", 0.0),
        ("OuterNeonL", -1.19, -1.172, y0 + 0.20, 8.58, 0.002, 0.014, "neon_magenta", 0.0), ("OuterNeonR", 1.172, 1.19, y0 + 0.20, 8.58, 0.002, 0.014, "neon_cyan", 0.0), ("WallLeftLow", x0 - 0.10, x0, y0, y1, -0.02, 1.42, "wall_wood", 0.0), ("WallLeftHigh", x0 - 0.10, x0, y0, y1, 1.42, CEIL_Z + 0.04, "wall_acoustic", 0.0),
        ("WallRightLow", x1, x1 + 0.10, y0, y1, -0.02, 1.42, "wall_wood", 0.0), ("WallRightHigh", x1, x1 + 0.10, y0, y1, 1.42, CEIL_Z + 0.04, "wall_acoustic", 0.0), ("TrimRailL", x0, x0 + 0.032, y0, y1, 1.38, 1.43, "brass", 0.003), ("TrimRailR", x1 - 0.032, x1, y0, y1, 1.38, 1.43, "brass", 0.003),
        ("WallCoveL", x0 + 0.004, x0 + 0.018, y0 + 0.15, 8.60, 1.432, 1.448, "cove_warm", 0.0), ("WallCoveR", x1 - 0.018, x1 - 0.004, y0 + 0.15, 8.60, 1.432, 1.448, "cove_warm", 0.0), ("WallFront", x0 - 0.10, x1 + 0.10, y0 - 0.12, y0, -0.02, CEIL_Z + 0.04, "wall_acoustic", 0.0), ("WallRearPit", x0 - 0.10, x1 + 0.10, y1, y1 + 0.12, -0.10, CEIL_Z + 0.04, "sweep_curtain", 0.0),
        ("CeilingSlab", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, CEIL_Z, CEIL_Z + 0.08, "wall_wood", 0.0), ("TrackRail", -0.045, 0.045, y0 + 0.20, 8.60, CEIL_Z - 0.18, CEIL_Z - 0.13, "steel", 0.003), ("MaskingUnit", x0, x1, 8.65, y1, 0.94, CEIL_Z, "steel", 0.010), ("MaskingBrassLip", x0 + 0.05, x1 - 0.05, 8.625, 8.68, 0.92, 0.965, "brass", 0.004),
        ("MaskingTrimL", -0.59, -0.54, 8.625, 8.656, 0.95, 3.22, "brass", 0.003), ("MaskingTrimR", 0.54, 0.59, 8.625, 8.656, 0.95, 3.22, "brass", 0.003), ("MaskingBadge", -0.32, 0.32, 8.634, 8.654, 1.34, 1.56, "screen_glow", 0.0), ("MaskingGlowLow", -1.45, 1.45, 8.636, 8.654, 1.16, 1.22, "masking_glow", 0.0),
        ("MaskingGlowMid", -1.65, 1.65, 8.636, 8.654, 2.96, 3.00, "neon_cyan", 0.0), ("MaskingGlowHigh", -1.45, 1.45, 8.636, 8.654, 3.16, 3.20, "masking_glow", 0.0), ("PitCoveGlow", -0.82, 0.82, 8.70, 8.76, 0.88, 0.92, "bulb_3200k", 0.0), ("SweepCurtain", -1.10, 1.10, 9.36, 9.56, 0.0, 0.96, "sweep_curtain", 0.0),
        ("KickbackL", -go - 0.085, -go, 7.60, y1, 0.0, 0.94, "deck_wood", 0.004), ("KickbackR", go, go + 0.085, 7.60, y1, 0.0, 0.94, "deck_wood", 0.004), ("KickGlowL", -go - 0.004, -go + 0.008, 7.65, 8.65, 0.08, 0.11, "neon_cyan", 0.0), ("KickGlowR", go - 0.008, go + 0.004, 7.65, 8.65, 0.08, 0.11, "neon_magenta", 0.0),
    ]
    for i, yp in enumerate((-2.50, -1.35, -0.15, 1.35, 2.75, 4.15, 5.55, 6.85)):
        arch_specs.extend([(f"PilasterL{i}", x0, x0 + 0.09, yp - 0.055, yp + 0.055, 0.0, CEIL_Z, "wall_wood", 0.003), (f"PilasterR{i}", x1 - 0.09, x1, yp - 0.055, yp + 0.055, 0.0, CEIL_Z, "wall_wood", 0.003), (f"SconceL{i}", x0 + 0.085, x0 + 0.110, yp - 0.024, yp + 0.024, 2.48, 2.84, "sconce_3200k", 0.002), (f"SconceR{i}", x1 - 0.110, x1 - 0.085, yp - 0.024, yp + 0.024, 2.48, 2.84, "sconce_3200k", 0.002)])
    for i, yb in enumerate((-2.4, -0.8, 0.8, 2.4, 4.0, 5.6, 7.2, 8.2)):
        arch_specs.extend([(f"CeilBaffle{i}", x0, x1, yb - 0.055, yb + 0.055, CEIL_Z - 0.16, CEIL_Z, "wall_wood", 0.003), (f"CeilCove{i}", x0 + 0.18, x1 - 0.18, yb - 0.018, yb + 0.018, CEIL_Z - 0.175, CEIL_Z - 0.158, "cove_warm", 0.0)])
    room_objs = [_box_mesh(f"Env_P15_{tg}", ax0, ax1, ay0, ay1, az0, az1, [mats[mk]], col, env_root, bevel=bv) for tg, ax0, ax1, ay0, ay1, az0, az1, mk, bv in arch_specs]
    for ob in room_objs:
        if ob.name in ("Env_P15_CeilingSlab", "Env_P15_WallFront"): ob.visible_shadow = False  # Let 0.58 4K HDRI fill interior naturally
        if any(k in ob.name for k in ("CeilCove", "WallCove", "Sconce")): ob.visible_glossy = False
    for i, (mx, my, mz, mw, mh) in enumerate(((-1.42, 1.55, 2.42, 0.62, 0.36), (1.42, 1.55, 2.42, 0.62, 0.36), (-1.32, 5.45, 2.84, 0.66, 0.38), (1.32, 5.45, 2.84, 0.66, 0.38))):
        mons = _build_scoring_monitor(f"Env_P15_ScoreMon{i}", mx, my, mz, mw, mh, mats, col, env_root)
        for mo in mons:
            if mo.name.endswith(("_Screen", "_Header")): mo.visible_glossy = False
        room_objs.extend(mons)
    pendant_objs = [_build_alley_pendant(f"Env_P15_Pendant{i}", (0.0, yp, 2.74), mats, col, env_root) for i, yp in enumerate((-1.70, 2.40, 4.80, 6.80, 8.10))]
    for po in pendant_objs: po.visible_glossy = False
    prop_objs = _load_ball_returns(mats, col, env_root)
    light_specs = (
        ("hero_key", "L_P15_HeroKey3800K", "AREA", (1.52, 0.62, 2.26), eye_tgt, 18.0, (1.00, 0.82, 0.62), dict(size=0.46, size_y=0.34, spread_deg=42.0, vis_glossy=False, vis_trans=False)),
        ("hero_rim", "L_P15_HeroRim", "SPOT", (-1.02, 1.98, 2.12), (0.0, 1.15, 1.56), 28.0, (0.44, 0.82, 1.00), dict(size=0.16, spread_deg=34.0, vis_glossy=True, diff_fac=0.32, spec_fac=1.10, vis_trans=False)),
        ("hero_magenta_rim", "L_P15_HeroMagentaRim", "SPOT", (1.05, 2.10, 2.02), (0.0, 1.15, 1.52), 18.0, (1.00, 0.88, 0.72), dict(size=0.18, spread_deg=36.0, vis_glossy=True, diff_fac=0.22, spec_fac=0.95, vis_trans=False)),
        ("weapon_key", "L_P15_WeaponKey3800K", "AREA", (0.76, -1.96, 1.66), (0.0, -1.52, z_line), 10.0, (1.00, 0.78, 0.54), dict(size=0.42, size_y=0.28, spread_deg=44.0, vis_glossy=False, diff_fac=0.20, vis_trans=False)),
        ("weapon_rim", "L_P15_WeaponRim", "SPOT", (-0.62, -1.05, 1.88), (0.0, -1.52, z_line), 58.0, (0.76, 0.88, 1.00), dict(size=0.12, spread_deg=44.0, vis_glossy=True, diff_fac=0.15, spec_fac=1.45, vis_trans=False)),
        ("ball_key", "L_P15_BallKey", "AREA", (0.84, 0.08, 2.04), ball_c, 26.0, (1.00, 0.78, 0.52), dict(size=0.72, size_y=0.52, spread_deg=34.0, vis_glossy=False, vis_trans=False)),
        ("macro_fill", "L_P15_MacroFill", "AREA", (1.42, -0.45, 1.15), (0.0, 0.40, 1.18), 6.0, (0.76, 0.84, 0.98), dict(size=1.25, size_y=0.75, spread_deg=72.0, vis_glossy=False, vis_trans=False)),
        ("wall_wash_front", "L_P15_WallWashFront", "AREA", (-0.65, -1.10, 2.48), (-2.38, -1.10, 1.48), 72.0, (1.00, 0.74, 0.44), dict(size=2.20, size_y=0.70, spread_deg=76.0, vis_glossy=False, vis_trans=False)),
        ("wall_wash_mid", "L_P15_WallWashMid", "AREA", (-0.65, 2.20, 2.48), (-2.38, 2.20, 1.52), 115.0, (1.00, 0.76, 0.48), dict(size=2.60, size_y=0.75, spread_deg=82.0, vis_glossy=False, vis_trans=False)),
        ("wall_wash_right", "L_P15_WallWashRight", "AREA", (0.58, 3.60, 2.48), (2.38, 3.60, 1.52), 130.0, (1.00, 0.76, 0.48), dict(size=3.00, size_y=0.80, spread_deg=90.0, vis_glossy=False, vis_trans=False)),
        ("ceil_track_fill", "L_P15_CeilTrackFill", "AREA", (0.0, 3.40, 2.42), (0.0, 5.40, 3.32), 135.0, (1.00, 0.78, 0.52), dict(size=2.40, size_y=1.40, spread_deg=110.0, vis_glossy=False, vis_trans=False)),
        ("lane_pendant_1", "L_P15_LaneChase1", "AREA", (0.0, 2.55, 2.46), (0.0, 3.45, 0.14), 190.0, (1.00, 0.78, 0.48), dict(size=0.95, size_y=1.60, spread_deg=96.0, vis_glossy=False, vis_trans=False)),
        ("lane_pendant_2", "L_P15_LaneChase2", "AREA", (0.0, 4.65, 2.46), (0.0, 5.65, 0.14), 230.0, (1.00, 0.80, 0.52), dict(size=0.95, size_y=1.80, spread_deg=96.0, vis_glossy=False, vis_trans=False)),
        ("lane_chase_3", "L_P15_LaneChase3", "AREA", (0.0, 6.55, 2.44), (0.0, 7.55, 0.18), 215.0, (1.00, 0.82, 0.56), dict(size=0.95, size_y=1.50, spread_deg=94.0, vis_glossy=False, vis_trans=False)),
        ("pindeck_spot", "L_P15_PinDeckSpot", "SPOT", (0.0, y_pin - 0.95, 2.42), (0.0, y_pin, 0.22), 420.0, (1.00, 0.90, 0.76), dict(size=0.22, spread_deg=72.0, vis_glossy=True, vis_trans=False)),
        ("pindeck_rim", "L_P15_PinDeckRim", "AREA", (0.0, y_pin + 0.75, 1.12), (0.0, y_pin - 0.05, 0.24), 185.0, (0.68, 0.88, 1.00), dict(size=1.40, size_y=0.30, spread_deg=82.0, vis_glossy=False, vis_trans=False)),
        ("masking_wash", "L_P15_MaskingWash", "AREA", (0.0, 7.15, 2.72), (0.0, 8.65, 1.88), 195.0, (1.00, 0.78, 0.52), dict(size=1.90, size_y=0.45, spread_deg=108.0, vis_glossy=False, vis_trans=False)),
        ("eye_catchlight", "L_P15_EyeCatchlight", "AREA", (eye_tgt[0] - 0.22, eye_tgt[1] - 0.62, eye_tgt[2] + 0.28), eye_tgt, 155.0, (0.98, 0.99, 1.00), dict(size=0.032, size_y=0.032, spread_deg=42.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)),
        ("hero_wrap_fill", "L_P15_HeroWrapFill", "AREA", (-1.18, 0.24, 1.88), eye_tgt, 8.0, (1.00, 0.90, 0.78), dict(size=0.90, size_y=0.72, spread_deg=68.0, vis_glossy=False, vis_trans=False)),
        ("hero_left_rim", "L_P15_HeroLeftShoulderRim", "SPOT", (-1.12, 1.56, 1.76), (-0.20, 1.12, 1.38), 24.0, (0.72, 0.88, 1.00), dict(size=0.22, spread_deg=42.0, vis_glossy=True, diff_fac=0.28, spec_fac=0.90, vis_trans=False)),
    )
    l_map = {k: _add_light(nm, col, lt, loc, tgt, en, clr, **kw) for k, nm, lt, loc, tgt, en, clr, kw in light_specs}
    l_eye, eye_ll_col, hero_ll, tf, f6c = l_map["eye_catchlight"], bpy.data.collections.get("LL_P15_EyesOnly") or bpy.data.collections.new("LL_P15_EyesOnly"), bpy.data.collections.get("P15_Hero_Acting"), int(C.TOTAL_FRAMES), int(C.BEATS.get("6C_DEADPAN_PAYOFF", C.BEATS["6B_SHOCK_HEADSHOT"])[0])
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = eye_ll_col
    for hk in (("hero_rim", "hero_magenta_rim", "hero_wrap_fill", "hero_left_rim") if hero_ll is not None else ()): (setattr(l_map[hk].light_linking, "receiver_collection", hero_ll) if hasattr(l_map[hk], "light_linking") else None)
    for lk in ("hero_wrap_fill", "hero_left_rim"): SA.keyframe_visibility(l_map[lk], [(f6c, tf)], total_frames=tf)
    hk_o, hk_d = l_map["hero_key"], l_map["hero_key"].data; sp_k = (["spread"] if hasattr(hk_d, "spread") else [])
    for fr, en, sx, sy, sp, loc in ((1, 18.0, 0.46, 0.34, 42.0, (1.52, 0.62, 2.26)), (f6c, 14.0, 0.85, 0.68, 62.0, (1.28, 0.34, 2.16))):
        hk_d.energy, hk_d.size, hk_d.size_y, hk_o.location, hk_o.rotation_euler = en, sx, sy, Vector(loc), (Vector(eye_tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); (setattr(hk_d, "spread", math.radians(sp)) if sp_k else None); [hk_d.keyframe_insert(a, frame=fr) for a in ("energy", "size", "size_y", *sp_k)]; hk_o.keyframe_insert("location", frame=fr); hk_o.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp([hk_o, hk_d], "CONSTANT")
    return {"env_root": env_root, "local_root": env_root, "world": world, "materials": mats, "lane_objs": lane_objs, "room_objs": room_objs, "pendant_objs": pendant_objs, "prop_objs": prop_objs, "lights": list(l_map.values()), "light_map": l_map, "eye_catchlight": l_eye, "eye_ll_col": eye_ll_col}
