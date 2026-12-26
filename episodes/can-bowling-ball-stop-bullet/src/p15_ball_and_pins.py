"""p15_ball_and_pins.py — USBC 15-lb Ball, Grounded Cradle, 3D 9mm Crater, Bright Cleave Halves & 7-10 Pin Strike (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p15_contract as C, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
_INTACT_VIS: list[tuple[int, int]] = [(1, 405), (555, 915), (1045, 1055)]
_CRACK_VIS: list[tuple[int, int]] = [(234, 401), (557, 913), (1045, 1055)]
_CRADLE_VIS: list[tuple[int, int]] = [(175, 558), (913, 1044)]  # Beat 1C + X-rays only (hidden when hero holds ball)
_PIN_CONTACT_F = 1306  # 8f before f1314 (exact ball-to-pin contact -> airborne 45-deg strike by f1314)
_PIN_BK_IDS: tuple[str, ...] = ("fef908a0-f6cf-4386-849c-dcda8a9f21a7", "5e6f2646-fc33-49b6-bb45-ff99e05c11f2")
_USBC_PIN_PROFILE: tuple[tuple[float, float], ...] = (
    (0.0000, 0.0260), (0.0030, 0.0286), (0.0190, 0.0365), (0.0445, 0.0496), (0.0762, 0.0584), (0.1143, 0.0605), (0.1460, 0.0580),
    (0.1778, 0.0498), (0.2095, 0.0372), (0.2350, 0.0262), (0.2410, 0.0246), (0.2550, 0.0228), (0.2650, 0.0234), (0.2790, 0.0258),
    (0.2985, 0.0296), (0.3175, 0.0318), (0.3365, 0.0324), (0.3550, 0.0300), (0.3680, 0.0235), (0.3765, 0.0135), (0.3802, 0.0055),
)
def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location, o.parent = "PLAIN_AXES", 0.04, loc, parent; col.objects.link(o); return o
def _bm_to_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), recalc: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    o = bpy.data.objects.new(name, mesh); o.location, o.parent = loc, parent; col.objects.link(o); return o
def _crack_dx(y: float, z: float) -> float:
    return 0.0026 * math.sin(y * 34.0 + z * 21.0 + 0.6) * math.cos(z * 29.0 - y * 15.0) + 0.0015 * math.sin(y * 78.0 - z * 63.0 + 1.4) + 0.0008 * math.cos(y * 125.0 + z * 110.0) - 0.0020 * math.exp(-((z / 0.011) ** 2.0)) * (0.65 + 0.35 * math.sin(y * 60.0))
def _core_rad_at(th: float) -> float:
    return 0.0545 + 0.0062 * math.cos(th - 0.40) + 0.0046 * math.cos(2.0 * th + 1.25) + 0.0022 * math.sin(3.0 * th)
def _sph_front(x: float, z: float, dr: float = 0.0) -> tuple[float, float, float]:
    r = float(C.BALL_RAD) + dr; return (x, -math.sqrt(max(1e-7, r * r - x * x - z * z)), z)
def _set_bsdf(bsdf: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
def _build_feathered_mat(name: str, rgba: tuple[float, ...], emissive: bool = False, strength: float = 1.0, alpha_max: float = 0.38, n_scale: float = 18.0, center_soft: bool = False) -> Any:
    """Soft noise-feathered AgX translucent puff/spark shader with shadow bypass (zero hard edges)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tr, mx, mxs, lp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLightPath"))
    tc, ns, lw, pw, ml, mr = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange"))
    lw.inputs["Blend"].default_value, pw.operation, pw.inputs[1].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ml.operation = (0.45 if center_soft else 0.35), "POWER", (2.6 if center_soft else 2.2), n_scale, 5.0, "MULTIPLY"
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.08, 0.85, 0.0, alpha_max
    fac_out = lw.outputs["Facing"]
    if center_soft:
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation, inv.use_clamp, inv.inputs[0].default_value = "SUBTRACT", True, 1.0
        nt.links.new(fac_out, inv.inputs[1]); fac_out = inv.outputs["Value"]
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (fac_out, pw.inputs[0]), (pw.outputs["Value"], ml.inputs[0]), (ns.outputs["Fac"], ml.inputs[1]), (ml.outputs["Value"], mr.inputs["Value"])): nt.links.new(a, b)
    sh = nt.nodes.new("ShaderNodeEmission" if emissive else "ShaderNodeBsdfPrincipled")
    if emissive: sh.inputs["Color"].default_value, sh.inputs["Strength"].default_value = rgba, strength; s_out = sh.outputs["Emission"]
    else: sh.inputs["Base Color"].default_value, sh.inputs["Roughness"].default_value = rgba, 0.92; s_out = sh.outputs["BSDF"]
    for a, b in ((mr.outputs["Result"], mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (s_out, mx.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mx.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat

def _build_materials() -> dict[str, Any]:
    """100% local-space PBR shaders: hyper-glossy cosmic pearl urethane, matte fractured cores, cradle & USBC pins."""
    def _proc(name: str, c0: tuple[float, ...], c1: tuple[float, ...] | None, metal: float, rough: float, scale: float = 24.0, det: float = 7.0, b_s: float = 0.14, b_d: float = 0.0006, coat: float = 0.0, coat_r: float = 0.05, spec: float = 0.45, r_var: tuple[float, float] | None = None, ao_str: float = 0.0, aniso: float = 0.0) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, ns, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, det, 0.68
        vec_s = tc.outputs["Object"]
        if aniso > 0.0: mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 7.5); nt.links.new(vec_s, mp.inputs["Vector"]); vec_s = mp.outputs["Vector"]
        nt.links.new(vec_s, ns.inputs["Vector"]); col_out: Any = None
        if c1 is not None: mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.clamp_factor = "RGBA", True; mx.inputs[6].default_value, mx.inputs[7].default_value = c0, c1; nt.links.new(ns.outputs["Fac"], mx.inputs[0]); col_out = mx.outputs[2]
        if ao_str > 0.0:
            ao, ma = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value, ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = 8, True, 0.028, "RGBA", "MULTIPLY", True, ao_str
            (nt.links.new(col_out, ma.inputs[6]) if col_out is not None else setattr(ma.inputs[6], "default_value", c0)); nt.links.new(ao.outputs["AO"], ma.inputs[7]); nt.links.new(ma.outputs[2], bsdf.inputs["Base Color"])
        else: (nt.links.new(col_out, bsdf.inputs["Base Color"]) if col_out is not None else setattr(bsdf.inputs["Base Color"], "default_value", c0))
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metal, rough
        if r_var is not None: mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.25, 0.75, r_var[0], r_var[1]; nt.links.new(ns.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_s, b_d; nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        _set_bsdf(bsdf, **{"Specular IOR Level": spec, "Coat Weight": coat, "Coat Roughness": coat_r, "Anisotropic": aniso}); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    cov = bpy.data.materials.new("Mat_P15_Coverstock"); cov.use_nodes = True; nt = cov.node_tree; nt.nodes.clear()
    out, bsdf, tc, nw, vs, va, ns, lw, mf, rmp, mr, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeLayerWeight", "ShaderNodeMix", "ShaderNodeValToRGB", "ShaderNodeMapRange", "ShaderNodeBump"))
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Distortion"].default_value, vs.operation, vs.inputs[3].default_value, va.operation = 3.4, 6.0, 1.8, "SCALE", 0.26, "ADD"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = 4.8, 8.0, 0.56, 2.8
    lw.inputs["Blend"].default_value, mf.data_type, mf.clamp_factor, mf.inputs[0].default_value = 0.28, "FLOAT", True, 0.22
    cr = rmp.color_ramp; cr.elements[0].position, cr.elements[0].color = 0.18, (0.004, 0.010, 0.056, 1.0); cr.elements[1].position, cr.elements[1].color = 0.42, (0.012, 0.068, 0.310, 1.0)
    cr.elements.new(0.60).color, cr.elements.new(0.76).color, cr.elements.new(0.90).color = (0.010, 0.220, 0.195, 1.0), (0.155, 0.024, 0.320, 1.0), (0.240, 0.460, 0.620, 1.0)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.2, 0.8, 0.072, 0.090
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, bsdf.inputs["Metallic"].default_value = 0.012, 0.00018, 0.34
    for a, b in ((tc.outputs["Object"], nw.inputs["Vector"]), (nw.outputs["Color"], vs.inputs[0]), (tc.outputs["Object"], va.inputs[0]), (vs.outputs["Vector"], va.inputs[1]), (va.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mf.inputs[2]), (lw.outputs["Facing"], mf.inputs[3]), (mf.outputs[0], rmp.inputs["Fac"]), (rmp.outputs["Color"], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.68, "Coat Weight": 1.0, "Coat Roughness": 0.035, "Coat IOR": 1.58})
    return {
        "coverstock": cov, "hole": _proc("Mat_P15_FingerHole", (0.011, 0.013, 0.019, 1.0), (0.020, 0.022, 0.030, 1.0), 0.0, 0.72, 65.0, 6.0, 0.18, 0.0004, spec=0.22),
        "filler": _proc("Mat_P15_FillerLayer", (0.66, 0.60, 0.50, 1.0), (0.52, 0.46, 0.36, 1.0), 0.0, 0.84, 62.0, 10.0, 0.68, 0.0022, coat=0.0, spec=0.22, r_var=(0.78, 0.90), ao_str=0.45),
        "core": _proc("Mat_P15_WeightCore", (0.50, 0.080, 0.058, 1.0), (0.36, 0.048, 0.036, 1.0), 0.0, 0.79, 52.0, 10.0, 0.78, 0.0025, coat=0.0, spec=0.24, r_var=(0.72, 0.86), ao_str=0.48),
        "crack_char": _proc("Mat_P15_CrackChar", (0.004, 0.005, 0.008, 1.0), (0.012, 0.014, 0.020, 1.0), 0.0, 0.90, 115.0, 8.0, 0.68, 0.0018, spec=0.10, ao_str=0.40),
        "crack_rim": _proc("Mat_P15_CrackRim", (0.014, 0.032, 0.084, 1.0), (0.042, 0.052, 0.072, 1.0), 0.0, 0.82, 96.0, 9.0, 0.68, 0.0018, coat=0.0, spec=0.20, r_var=(0.74, 0.88), ao_str=0.42),
        "cradle_steel": _proc("Mat_P15_CradleSteel", (0.055, 0.062, 0.072, 1.0), (0.095, 0.104, 0.118, 1.0), 0.88, 0.30, 72.0, 8.0, 0.10, 0.00022, spec=0.55, r_var=(0.26, 0.34), ao_str=0.48, aniso=0.54),
        "cradle_rubber": _proc("Mat_P15_CradleRubber", (0.014, 0.015, 0.018, 1.0), (0.024, 0.026, 0.030, 1.0), 0.0, 0.82, 130.0, 6.0, 0.24, 0.00045, spec=0.22, r_var=(0.76, 0.88), ao_str=0.42),
        "dust_puff": _build_feathered_mat("Mat_P15_UrethaneDust", (0.36, 0.44, 0.56, 1.0), False, 1.0, 0.13, 22.0, center_soft=True),
        "maple_dust": _proc("Mat_P15_MapleDust", (0.86, 0.76, 0.54, 1.0), (0.72, 0.60, 0.38, 1.0), 0.0, 0.72, 60.0, 6.0, 0.22, 0.0006, spec=0.30),
        "pin_spark": _build_feathered_mat("Mat_P15_PinSpark", (1.0, 0.74, 0.24, 1.0), True, 9.5, 0.88, 18.0),
        "pin_white": _proc("Mat_P15_PinWhite", (0.93, 0.91, 0.86, 1.0), (0.86, 0.84, 0.78, 1.0), 0.0, 0.17, 18.0, 5.0, 0.03, 0.0002, coat=0.78, coat_r=0.045, spec=0.52, r_var=(0.14, 0.22)),
        "pin_red": _proc("Mat_P15_PinRed", (0.64, 0.022, 0.018, 1.0), (0.48, 0.014, 0.012, 1.0), 0.0, 0.18, 22.0, 5.0, 0.02, 0.0002, coat=0.75, coat_r=0.045, spec=0.52),
    }

def _build_ballistic_cradle(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Grounded dark matte-charcoal machined-steel + rubber-ring ballistic pedestal (Z=0.000..1.142m, Beat 1C + X-ray)."""
    tf, segs, bm = int(C.TOTAL_FRAMES), 48, bmesh.new()
    def _lathe(prof: tuple[tuple[float, float], ...], mi: int, caps: bool = True) -> None:
        rgs = [[bm.verts.new((rad * math.cos(2.0 * math.pi * k / segs), rad * math.sin(2.0 * math.pi * k / segs), z)) for k in range(segs)] for z, rad in prof]
        for i in range(len(rgs) - 1):
            for k in range(segs): f = bm.faces.new((rgs[i][k], rgs[i][(k + 1) % segs], rgs[i + 1][(k + 1) % segs], rgs[i + 1][k])); f.material_index, f.smooth = mi, True
        if caps:
            vb, vt = bm.verts.new((0.0, 0.0, prof[0][0])), bm.verts.new((0.0, 0.0, prof[-1][0]))
            for k in range(segs):
                kn = (k + 1) % segs; bm.faces.new((vb, rgs[0][kn], rgs[0][k])).material_index = mi; bm.faces.new((vt, rgs[-1][k], rgs[-1][kn])).material_index = mi

    _lathe(((0.000, 0.218), (0.004, 0.222), (0.020, 0.222), (0.025, 0.214), (0.025, 0.095), (0.088, 0.046), (0.618, 0.042), (0.622, 0.052), (0.674, 0.052), (0.678, 0.032), (1.044, 0.032), (1.044, 0.148), (1.048, 0.154), (1.068, 0.154), (1.073, 0.146)), 0)
    cs_pts, leg_edges = ((-0.60, -1.00), (0.60, -1.00), (1.00, -0.56), (1.00, 0.56), (0.60, 1.00), (-0.60, 1.00), (-1.00, 0.56), (-1.00, -0.56)), set()
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0 + math.pi / 6.0; ca, sa = math.cos(a), math.sin(a)
        sec = [[bm.verts.new((cx - hw * sa * sx + (0.0105 * sy + (0.0018 if sy > 0.7 else 0.0)) * ca, cy + hw * ca * sx + (0.0105 * sy + (0.0018 if sy > 0.7 else 0.0)) * sa, cz)) for sx, sy in cs_pts]
               for (cx, cy, cz), hw in (((0.102 * ca, 0.102 * sa, 1.071), 0.0145), ((0.091 * ca, 0.091 * sa, 1.094), 0.0135), ((0.073 * ca, 0.073 * sa, 1.115), 0.0122), ((0.052 * ca, 0.052 * sa, 1.128), 0.0108))]
        for i in range(len(sec) - 1):
            for j in range(len(cs_pts)):
                f = bm.faces.new((sec[i][j], sec[i][(j + 1) % len(cs_pts)], sec[i + 1][(j + 1) % len(cs_pts)], sec[i + 1][j])); f.material_index, f.smooth = 0, True; leg_edges.update(f.edges)
        for cap_r in (list(reversed(sec[0])), sec[-1]): f = bm.faces.new(cap_r); f.material_index, f.smooth = 0, True; leg_edges.update(f.edges)
    bev = bmesh.ops.bevel(bm, geom=list(leg_edges), offset=0.0020, segments=2, profile=0.55, affect="EDGES", clamp_overlap=True)
    for f in bev.get("faces", ()): f.material_index, f.smooth = 0, True
    _lathe(((1.114, 0.042), (1.114, 0.060), (1.132, 0.060), (1.132, 0.044)), 0, caps=False)
    rmaj, rmin, zc, nt = 0.0475, 0.0092, 1.1325, 18
    t_rgs = [[bm.verts.new(((rmaj + rmin * math.cos(2.0 * math.pi * j / nt)) * math.cos(2.0 * math.pi * i / segs), (rmaj + rmin * math.cos(2.0 * math.pi * j / nt)) * math.sin(2.0 * math.pi * i / segs), zc + rmin * math.sin(2.0 * math.pi * j / nt))) for j in range(nt)] for i in range(segs)]
    for i in range(segs):
        for j in range(nt): f = bm.faces.new((t_rgs[i][j], t_rgs[(i + 1) % segs][j], t_rgs[(i + 1) % segs][(j + 1) % nt], t_rgs[i][(j + 1) % nt])); f.material_index, f.smooth = 1, True
    cradle = _bm_to_obj(bm, "P15_Ballistic_Cradle", col, [mats["cradle_steel"], mats["cradle_rubber"]], parent=root, loc=(0.0, float(C.Y_BALL_CENTER), 0.0))
    SA.keyframe_visibility(cradle, _CRADLE_VIS, total_frames=tf); return cradle

def _build_intact_ball(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Polar-Y 64-seg USBC ball with dense -Y impact rings, +Y finger holes & real 3D recessed Crater9mm shape key."""
    r, nu, bm = float(C.BALL_RAD), 64, bmesh.new()
    phis = [0.025, 0.052, 0.082, 0.115, 0.152, 0.195, 0.245, 0.305, 0.375] + [0.45 + (math.pi - 0.50) * (i / 38.0) for i in range(39)]
    vp0, vp1 = bm.verts.new((0.0, -r, 0.0)), bm.verts.new((0.0, r, 0.0))
    rgs = [[bm.verts.new((r * math.sin(p) * math.cos(2.0 * math.pi * k / nu), -r * math.cos(p), r * math.sin(p) * math.sin(2.0 * math.pi * k / nu))) for k in range(nu)] for p in phis]
    for k in range(nu):
        kn = (k + 1) % nu; bm.faces.new((vp0, rgs[0][kn], rgs[0][k])).smooth = True; bm.faces.new((vp1, rgs[-1][k], rgs[-1][kn])).smooth = True
    for i in range(len(rgs) - 1):
        for k in range(nu): bm.faces.new((rgs[i][k], rgs[i][(k + 1) % nu], rgs[i + 1][(k + 1) % nu], rgs[i + 1][k])).smooth = True
    ball = _bm_to_obj(bm, "P15_Ball_Intact", col, [mats["coverstock"], mats["hole"]], parent=parent, loc=C.BALL_CENTER_WORLD)
    bm_c = bmesh.new()
    for axis, r_in, r_lip in ((Vector((-0.145, 0.790, 0.595)).normalized(), 0.0106, 0.0128), (Vector((0.145, 0.790, 0.595)).normalized(), 0.0106, 0.0128), (Vector((0.000, 0.955, -0.296)).normalized(), 0.0122, 0.0146)):
        m_rot, segs = Vector((0.0, 0.0, 1.0)).rotation_difference(axis).to_matrix().to_4x4(), 28
        rings = [[bm_c.verts.new(m_rot @ Vector((rad * math.cos(2.0 * math.pi * k / segs), rad * math.sin(2.0 * math.pi * k / segs), zd))) for k in range(segs)]
                 for zd, rad in ((r - 0.040, 0.001), (r - 0.040, r_in), (r - 0.0024, r_in), (r + 0.0012, r_lip), (r + 0.010, r_lip))]
        for i in range(len(rings) - 1):
            for k in range(segs): bm_c.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k])).smooth = True
        bm_c.faces.new(list(reversed(rings[0]))).smooth = False; bm_c.faces.new(rings[-1]).smooth = False
    cutter = _bm_to_obj(bm_c, "_P15_HoleCutterTmp", col, [mats["hole"]], parent=ball)
    mod = ball.modifiers.new("FingerHoles", "BOOLEAN"); mod.operation, mod.object = "DIFFERENCE", cutter; bpy.context.view_layer.update()
    ev_mesh = bpy.data.meshes.new_from_object(ball.evaluated_get(bpy.context.evaluated_depsgraph_get())); ev_mesh.name = "P15_Ball_Intact_Mesh"
    old_m, cut_m = ball.data, cutter.data; ball.modifiers.remove(mod); ball.data = ev_mesh
    bpy.data.objects.remove(cutter, do_unlink=True); bpy.data.meshes.remove(cut_m, do_unlink=True); bpy.data.meshes.remove(old_m, do_unlink=True)
    ball.shape_key_add(name="Basis", from_mix=False); sk_c = ball.shape_key_add(name="Crater9mm", from_mix=False)
    for i, v in enumerate(ball.data.vertices):
        co = v.co.copy()
        if co.y < -0.06:
            rho, ang = math.hypot(co.x, co.z), math.atan2(co.z, co.x); jrim = 1.0 + 0.14 * math.sin(7.0 * ang + 0.4) + 0.09 * math.cos(11.0 * ang - 0.7)
            if rho < 0.0122 * jrim: co.y += 0.0290 * max(0.0, 1.0 - (rho / (0.0122 * jrim)) ** 2.2)
            elif rho < 0.044: co.y += 0.0020 * (max(0.0, math.cos(6.0 * ang + 0.35 * math.sin(3.0 * ang + rho * 45.0))) ** 12.0) * (1.0 - (rho - 0.011) / 0.034)
        sk_c.data[i].co = co
    tf, f_hit = int(C.TOTAL_FRAMES), int(C.EV["ball_hit_9mm"])
    for fr in sorted({1, f_hit - 1, *range(f_hit, f_hit + 30, 2), f_hit + 30, tf}):
        sk_c.value = float(C.shell_crack_weight_at(fr)); sk_c.keyframe_insert("value", frame=fr)
        imp = SA.recoil_impulse(float(fr - f_hit), peak_frame=4.0, settle_frames=26.0, back_overshoot=0.18)
        ball.location = (C.BALL_CENTER_WORLD[0], C.BALL_CENTER_WORLD[1] + 0.0032 * imp, C.BALL_CENTER_WORLD[2]); ball.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp((ball, ball.data.shape_keys), "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(ball, _INTACT_VIS, total_frames=tf); return ball

def _build_shard_mesh(name: str, mat: Any, seed: int, sx: float, sy: float, sz: float, mat2: Any = None) -> Any:
    """Irregular jagged angular fractured urethane/resin polyhedron (flat-shaded, ZERO smooth spheres)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for idx, v in enumerate(bm.verts):
        v.co = Vector((v.co.x * sx * (0.55 + 0.90 * _h01(seed * 31 + idx, 7)), v.co.y * sy * (0.45 + 0.95 * _h01(seed * 47 + idx, 13)), v.co.z * sz * (0.50 + 0.90 * _h01(seed * 61 + idx, 19))))
    mats = [mat, mat2] if mat2 is not None else [mat]
    for f in bm.faces: f.smooth, f.material_index = False, (1 if (mat2 is not None and f.calc_center_median().y > 0.0) else 0)
    me = bpy.data.meshes.new(name)
    for m in mats: me.materials.append(m)  # Blender 5.3: append BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free(); me.update(); return me

def _build_shell_crack_and_chips(col: Any, ball_intact: Any, root: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any], list[Any]]:
    """Dark recessed 3D fractured cobalt-urethane & charcoal crater + 18 large slow-mo cobalt shards + gossamer mist."""
    tf, f_hit, n_c, bm = int(C.TOTAL_FRAMES), int(C.EV["ball_hit_9mm"]), 28, bmesh.new()
    v_ctr = bm.verts.new(_sph_front(0.0, 0.0, -0.0255))
    rings_c = [[bm.verts.new(_sph_front(rb * (1.0 + jt * (_h01(k + int(rb * 1100), 11) - 0.5)) * math.cos(2.0 * math.pi * k / n_c), rb * (1.0 + jt * (_h01(k + int(rb * 1100), 17) - 0.5)) * math.sin(2.0 * math.pi * k / n_c), dr + dj * (_h01(k + int(rb * 700), 19) - 0.5))) for k in range(n_c)]
               for rb, dr, jt, dj in ((0.0046, -0.0235, 0.16, 0.0014), (0.0076, -0.0115, 0.24, 0.0020), (0.0102, -0.0026, 0.28, 0.0016), (0.0145, 0.0014, 0.30, 0.0012), (0.0192, -0.0004, 0.24, 0.0004))]
    for k in range(n_c):
        kn = (k + 1) % n_c; bm.faces.new((v_ctr, rings_c[0][kn], rings_c[0][k])).material_index = 0
        for ri, mi in ((0, 0), (1, 0), (2, 1), (3, 1)): f = bm.faces.new((rings_c[ri][k], rings_c[ri][kn], rings_c[ri + 1][kn], rings_c[ri + 1][k])); f.material_index, f.smooth = mi, False
    for fi in range(5):
        ang, r_max = 2.0 * math.pi * (fi + 0.34 * (_h01(fi, 23) - 0.5)) / 5.0 + 0.3, 0.021 + 0.008 * _h01(fi, 29)
        pts = [((0.010 + (r_max - 0.010) * (s / 4.0)) * math.cos(ang + 0.22 * (_h01(fi * 13 + s, 31) - 0.5) * (s / 4.0)), (0.010 + (r_max - 0.010) * (s / 4.0)) * math.sin(ang + 0.22 * (_h01(fi * 13 + s, 31) - 0.5) * (s / 4.0))) for s in range(5)]
        for s in range(4):
            (x0, z0), (x1, z1) = pts[s], pts[s + 1]; dx, dz = x1 - x0, z1 - z0; ln = max(1e-6, math.hypot(dx, dz)); nx, nz = -dz / ln, dx / ln
            w0, w1, d0, d1 = 0.0013 * (1.0 - 0.72 * (s / 4.0)), 0.0013 * (1.0 - 0.72 * ((s + 1) / 4.0)), -0.0018 * (1.0 - 0.65 * (s / 4.0)), -0.0018 * (1.0 - 0.65 * ((s + 1) / 4.0))
            vl0, vc0, vr0 = bm.verts.new(_sph_front(x0 + nx * w0, z0 + nz * w0, 0.0001)), bm.verts.new(_sph_front(x0, z0, d0)), bm.verts.new(_sph_front(x0 - nx * w0, z0 - nz * w0, 0.0001))
            vl1, vc1, vr1 = bm.verts.new(_sph_front(x1 + nx * w1, z1 + nz * w1, 0.0001)), bm.verts.new(_sph_front(x1, z1, d1)), bm.verts.new(_sph_front(x1 - nx * w1, z1 - nz * w1, 0.0001))
            for q in ((vl0, vl1, vc1, vc0), (vc0, vc1, vr1, vr0)): f = bm.faces.new(q); f.material_index, f.smooth = 0, False
    crack = _bm_to_obj(bm, "P15_Ball_ShellCrack", col, [mats["crack_char"], mats["crack_rim"]], parent=ball_intact)
    crack.shape_key_add(name="Basis", from_mix=False); sk = crack.shape_key_add(name="CrackOpen", from_mix=False); basis = crack.data.shape_keys.key_blocks["Basis"]
    for i, v in enumerate(crack.data.vertices): sk.data[i].co = v.co.copy(); basis.data[i].co = Vector(_sph_front(v.co.x * 0.05, v.co.z * 0.05, -0.0030))
    for fr in sorted({1, f_hit - 1, *range(f_hit, f_hit + 30, 2), f_hit + 30, tf}): sk.value = float(C.shell_crack_weight_at(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(crack.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(crack, _CRACK_VIS, total_frames=tf)
    chip_meshes = [_build_shard_mesh(f"P15_Chip9mmMesh_{k}", mats["coverstock"], k + 11, 0.0105, 0.0048, 0.0092, mats["crack_rim"]) for k in range(5)]
    chips, kfs_c = [], sorted({f_hit, *range(f_hit, 296, 3), 295})
    for i in range(18):
        ang, spd = 2.0 * math.pi * (i + 0.35 * (_h01(i, 53) - 0.5)) / 18.0, 0.09 + 0.18 * _h01(i, 59)
        vx, vy, vz = spd * math.cos(ang) * 0.92, -(0.09 + 0.25 * _h01(i, 61)), spd * math.sin(ang) * 0.92 + 0.11
        org, wv = (0.010 * math.cos(ang), float(C.Y_BALL_FRONT) - 0.008, float(C.Z_LINE) + 0.010 * math.sin(ang)), (16.0 * (_h01(i, 67) - 0.5), 20.0 * (_h01(i, 71) - 0.5), 14.0 * (_h01(i, 73) - 0.5))
        def _ctr(fr: float, org=org, vx=vx, vy=vy, vz=vz, wv=wv) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            t = max(0.0, (fr - float(f_hit)) / 60.0); return ((org[0] + vx * t, org[1] + vy * t, max(0.01, org[2] + vz * t - 0.36 * t * t)), (wv[0] * t, wv[1] * t, wv[2] * t))
        ch = bpy.data.objects.new(f"P15_Chip9mm_{i:02d}", chip_meshes[i % 5]); sc = 0.78 + 0.54 * _h01(i, 79); ch.scale, ch.parent = (sc, sc, sc), root; col.objects.link(ch)
        SA.animate_world_handoff(ch, _ctr, kfs_c, interp="BEZIER", vis_windows=[(f_hit, 295)], total_frames=tf); chips.append(ch)
    dust_bm = bmesh.new(); bmesh.ops.create_icosphere(dust_bm, subdivisions=2, radius=0.019)
    for f in dust_bm.faces: f.smooth = True
    dust_me = bpy.data.meshes.new("P15_UrethaneDustMesh"); dust_me.materials.append(mats["dust_puff"]); dust_bm.to_mesh(dust_me); dust_bm.free(); dusts = []
    for di in range(4):
        d = bpy.data.objects.new(f"P15_Dust9mm_{di}", dust_me); d.parent, d.visible_shadow = root, False; col.objects.link(d); ang = 2.0 * math.pi * di / 4.0 + 0.4
        for fr in (f_hit, f_hit + 8, f_hit + 24, 290):
            u = SA.clamp((fr - f_hit) / 56.0, 0.0, 1.0); sc = 0.25 + 0.95 * (u ** 0.72) * (1.0 - 0.35 * SA.smoothstep(0.65, 1.0, u))
            d.location, d.scale = (0.011 * u * math.cos(ang), float(C.Y_BALL_FRONT) - 0.008 - 0.036 * u, float(C.Z_LINE) + 0.011 * u * math.sin(ang) + 0.014 * u), (sc, sc * 0.72, sc)
            d.keyframe_insert("location", frame=fr); d.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(d, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(d, [(f_hit, 290)], total_frames=tf); dusts.append(d)
    return crack, sk, chips, dusts

def _build_half_mesh(side: int, name: str, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Watertight cleaved hemisphere with verified outward cut normals exposing Cover(0), Cream Filler(1) & Brick-Red Core(2)."""
    s, r_out, r_fil, nu, nv, bm = (-1.0 if side < 0 else 1.0), float(C.BALL_RAD), float(C.BALL_CORE_RAD), 24, 48, bmesh.new()
    v_pole, lat = bm.verts.new((s * r_out, 0.0, 0.0)), []
    for iu in range(1, nu + 1):
        phi = 0.5 * math.pi * (iu / float(nu)); sp, cp = math.sin(phi), math.cos(phi)
        lat.append([bm.verts.new((_crack_dx(r_out * sp * math.cos(2.0 * math.pi * iv / nv), r_out * sp * math.sin(2.0 * math.pi * iv / nv)) + s * 0.0004 if iu == nu else s * r_out * cp + _crack_dx(r_out * sp * math.cos(2.0 * math.pi * iv / nv), r_out * sp * math.sin(2.0 * math.pi * iv / nv)) * ((iu / float(nu)) ** 3.0), r_out * sp * math.cos(2.0 * math.pi * iv / nv), r_out * sp * math.sin(2.0 * math.pi * iv / nv))) for iv in range(nv)])
    for iv in range(nv):
        ivn = (iv + 1) % nv; f = bm.faces.new((v_pole, lat[0][iv], lat[0][ivn]) if s > 0 else (v_pole, lat[0][ivn], lat[0][iv])); f.material_index, f.smooth = 0, True
    for iu in range(nu - 1):
        for iv in range(nv):
            ivn = (iv + 1) % nv; q = (lat[iu][iv], lat[iu + 1][iv], lat[iu + 1][ivn], lat[iu][ivn]); f = bm.faces.new(q if s > 0 else list(reversed(q))); f.material_index, f.smooth = 0, True
    prev = lat[-1]
    for r_fn, amp, mi in ((lambda _t: r_fil, 0.0005, 0), (lambda t: 0.5 * (r_fil + _core_rad_at(t)), 0.0012, 1), (_core_rad_at, 0.0018, 1), (lambda t: 0.52 * _core_rad_at(t), 0.0020, 2)):
        cur = [bm.verts.new((_crack_dx(r_fn(2.0 * math.pi * iv / nv) * math.cos(2.0 * math.pi * iv / nv), r_fn(2.0 * math.pi * iv / nv) * math.sin(2.0 * math.pi * iv / nv)) + s * (0.0004 + amp * (_h01(iv + mi * 53, 97) - 0.35)), r_fn(2.0 * math.pi * iv / nv) * math.cos(2.0 * math.pi * iv / nv), r_fn(2.0 * math.pi * iv / nv) * math.sin(2.0 * math.pi * iv / nv))) for iv in range(nv)]
        for iv in range(nv):
            ivn = (iv + 1) % nv; q = (prev[iv], cur[iv], cur[ivn], prev[ivn]); f = bm.faces.new(q if s > 0 else list(reversed(q))); f.material_index, f.smooth = mi, False
        prev = cur
    v_c = bm.verts.new((_crack_dx(0.0, 0.0) + s * 0.0006, 0.0, 0.0))
    for iv in range(nv):
        ivn = (iv + 1) % nv; f = bm.faces.new((prev[iv], v_c, prev[ivn]) if s > 0 else (prev[ivn], v_c, prev[iv])); f.material_index, f.smooth = 2, False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces:
        if f.material_index in (1, 2) and (f.normal.x * (-s)) < 0.0: f.normal_flip()
    return _bm_to_obj(bm, name, col, [mats["coverstock"], mats["filler"], mats["core"]], parent=parent, loc=C.BALL_CENTER_WORLD, recalc=False)

def _build_cleave_halves_and_chunks(col: Any, root: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any]]:
    """Cleaved Left/Right halves angled upward & cam-ward to showcase cream filler + brick-red core (`f1056..1440`)."""
    tf, f_exp, f_land, f_pin = int(C.TOTAL_FRAMES), int(C.EV["ball_explode"]), int(C.EV["halves_land"]), int(C.EV["pins_hit"])
    kfs_h, halves = sorted({f_exp, *range(f_exp, f_land + 1, 2), f_land, *range(f_land, f_pin + 60, 3), f_pin, tf}), []
    for side, name in ((-1, "P15_Ball_Half_L"), (1, "P15_Ball_Half_R")):
        h, sf = _build_half_mesh(side, name, col, mats, root), float(side)
        def _htr(fr: float, sd: int = side, sf: float = sf) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            pos = C.ball_half_pos_at(sd, fr)
            if fr <= float(f_exp): return (pos, (0.0, 0.0, 0.0))
            if fr <= float(f_land):
                u = SA.clamp((fr - float(f_exp)) / float(f_land - f_exp), 0.0, 1.0)
                return (pos, (-2.2 * math.pi * (u ** 1.15), sf * (0.68 * math.sin(math.pi * min(1.0, u * 1.10)) + 0.44 * u), sf * (0.36 * SA.smoothstep(0.15, 1.0, u))))
            dy = max(0.0, pos[1] - 3.05)
            return (pos, (-2.2 * math.pi - (dy / float(C.BALL_RAD)), sf * (0.46 + 0.10 * math.sin(dy * 2.8) * math.exp(-0.18 * dy)), sf * (0.36 - 0.06 * SA.smoothstep(float(f_land), float(f_pin), fr))))
        SA.animate_world_handoff(h, _htr, kfs_h, interp="BEZIER", vis_windows=[(f_exp, tf)], total_frames=tf); halves.append(h)

    c_mats = (mats["coverstock"], mats["filler"], mats["core"])
    c_meshes = [_build_shard_mesh(f"P15_ChunkMesh_{k}", c_mats[k % 3], k + 37, 0.015, 0.012, 0.011, mats["filler"] if k % 3 == 0 else None) for k in range(6)]
    chunks, kfs_k = [], sorted({f_exp, *range(f_exp, 1211, 3), 1210})
    for i in range(18):
        ang = 2.0 * math.pi * (i + 0.35 * (_h01(i, 101) - 0.5)) / 18.0
        vx = (0.45 + 1.05 * _h01(i, 103)) * (1.0 if i % 2 == 0 else -1.0); vx = (0.72 - 0.25 * _h01(i, 107)) if vx > 0.72 else vx
        vy, vz = 1.65 + 3.20 * _h01(i, 109), 0.35 + 2.25 * math.sin(abs(ang) * 0.5) * (0.65 + 0.55 * _h01(i, 113))
        org, wv = (0.04 * math.cos(ang), float(C.Y_BALL_CENTER) + 0.04 * (_h01(i, 127) - 0.5), float(C.Z_LINE) + 0.04 * math.sin(ang)), (15.0 * (_h01(i, 131) - 0.5), 18.0 * (_h01(i, 137) - 0.5), 14.0 * (_h01(i, 139) - 0.5))
        def _ktr(fr: float, org=org, vx=vx, vy=vy, vz=vz, wv=wv) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            t = max(0.0, (fr - float(f_exp)) / 60.0); zr = org[2] + vz * t - 4.905 * t * t
            return ((org[0] + vx * t, org[1] + vy * t, (0.016 + abs(zr - 0.016) * 0.36) if zr < 0.016 else zr), (wv[0] * t, wv[1] * t, wv[2] * t))
        ck = bpy.data.objects.new(f"P15_CleaveChunk_{i:02d}", c_meshes[i % 6]); sc = 0.75 + 0.95 * _h01(i, 149); ck.scale, ck.parent = (sc, sc, sc), root; col.objects.link(ck)
        SA.animate_world_handoff(ck, _ktr, kfs_k, interp="BEZIER", vis_windows=[(f_exp, 1210)], total_frames=tf); chunks.append(ck)
    return halves[0], halves[1], chunks
def _build_usbc_pin_fallback(name: str, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Smooth 48-seg regulation USBC bowling pin lathe (H=0.381m, Z=0..0.381m) with twin crimson neck bands."""
    segs, bm = 48, bmesh.new()
    rings = [[bm.verts.new((rad * math.cos(2.0 * math.pi * k / segs), rad * math.sin(2.0 * math.pi * k / segs), z)) for k in range(segs)] for z, rad in _USBC_PIN_PROFILE]
    vb, vt = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, 0.0, float(C.PIN_HEIGHT)))
    for k in range(segs):
        kn = (k + 1) % segs; bm.faces.new((vb, rings[0][kn], rings[0][k])).smooth = False; bm.faces.new((vt, rings[-1][k], rings[-1][kn])).smooth = True
    for i in range(len(rings) - 1):
        zm = 0.5 * (_USBC_PIN_PROFILE[i][0] + _USBC_PIN_PROFILE[i + 1][0]); mi = 1 if ((0.240 <= zm <= 0.256) or (0.264 <= zm <= 0.280)) else 0
        for k in range(segs): f = bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k])); f.material_index, f.smooth = mi, True
    pin_root = _mk_empty(name, col, parent=parent); _bm_to_obj(bm, f"{name}_Mesh", col, [mats["pin_white"], mats["pin_red"]], parent=pin_root); return pin_root
def _load_or_build_pin7(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Load real BlendKit bowling pin (single upright check, exact H=0.381m, Z=0), else 48-seg USBC lathe."""
    for bk_id in _PIN_BK_IDS:
        try:
            pin = cc0_assets.load_blendkit_model(bk_id, root_name="P15_Pin_7", collection=col, target_max_dim_m=float(C.PIN_HEIGHT), ground_z0=True); bpy.context.view_layer.update()
            meshes = [o for o in pin.children_recursive if o.type == "MESH" and not o.hide_render]
            if not meshes: raise RuntimeError("empty")
            pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
            dx, dy, dz = max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts), max(p.z for p in pts) - min(p.z for p in pts)
            if dz > 0.15 and max(dx, dy) <= 0.58 * dz:
                sc_fix = float(C.PIN_HEIGHT) / dz; pin.scale = tuple(float(v) * sc_fix for v in pin.scale); bpy.context.view_layer.update()
                z_min = min((m.matrix_world @ Vector(c)).z for m in meshes for c in m.bound_box)
                for ch in [o for o in pin.children if o.parent == pin]: ch.location.z -= z_min / max(1e-6, pin.scale.z)
                for m in meshes:
                    if not m.data.materials: m.data.materials.append(mats["pin_white"])
                pin.parent = parent; return pin
            for o in [pin, *pin.children_recursive]: bpy.data.objects.remove(o, do_unlink=True)
        except Exception: continue
    return _build_usbc_pin_fallback("P15_Pin_7", col, mats, parent)
def _build_pins_and_sparks(col: Any, root: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any]]:
    """7-pin & 10-pin launching explosively at f1306 (8f pre-f1314) + bright maple-dust/impact spark bursts."""
    pin7 = _load_or_build_pin7(col, mats, root); pin10 = _mk_empty("P15_Pin_10", col, parent=root); pin10.scale = pin7.scale.copy()
    for ch in pin7.children_recursive:
        if ch.type == "MESH": dup = ch.copy(); dup.data = ch.data.copy(); dup.animation_data_clear(); dup.name = f"P15_Pin_10_{ch.name}"; col.objects.link(dup); dup.parent = pin10; dup.matrix_basis = ch.matrix_basis.copy()
    tf, f_c = int(C.TOTAL_FRAMES), int(_PIN_CONTACT_F); kfs_p = sorted({1, f_c - 1, *range(f_c, 1372, 2), 1372, 1406, tf})
    for pin, pos0, side in ((pin7, C.PIN7_POS, -1.0), (pin10, C.PIN10_POS, 1.0)):
        def _ptr(fr: float, p0: tuple[float, float, float] = pos0, s: float = side) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            if fr <= float(f_c): return (p0, (0.0, 0.0, 0.0))
            t = (fr - float(f_c)) / 60.0; dx, dy = s * 0.46 * (1.0 - math.exp(-t * 2.3)), 1.25 * (1.0 - math.exp(-t * 1.9))
            z = (0.39 * math.sin(math.pi * min(1.0, t / 0.66)) if t < 0.66 else 0.062 + 0.070 * abs(math.sin(math.pi * (t - 0.66) / 0.34)) * math.exp(-2.8 * (t - 0.66)))
            return ((p0[0] + dx, p0[1] + dy, max(0.062 * min(1.0, t * 6.0), z)), (-4.7 * t, s * 3.8 * t, s * 6.8 * t))
        SA.animate_world_handoff(pin, _ptr, kfs_p, interp="BEZIER", total_frames=tf)
    sp_me, md_me = _build_shard_mesh("P15_PinSparkMesh", mats["pin_spark"], 211, 0.0045, 0.022, 0.0045), _build_shard_mesh("P15_MapleSplinterMesh", mats["maple_dust"], 223, 0.0075, 0.011, 0.0050)
    sparks, kfs_s = [], sorted({f_c, *range(f_c, 1339, 3), 1338})
    for p_idx, (p0, side) in enumerate(((C.PIN7_POS, -1.0), (C.PIN10_POS, 1.0))):
        for j in range(14):
            is_sp, ang = (j < 8), 2.0 * math.pi * (j + 0.3 * (_h01(p_idx * 31 + j, 5) - 0.5)) / 14.0
            spd = (2.1 + 1.6 * _h01(j, 17 + p_idx)) if is_sp else (1.1 + 0.9 * _h01(j, 29 + p_idx))
            vx, vy, vz, org = side * (0.45 + 0.55 * _h01(j, 41)) + spd * 0.45 * math.cos(ang), 0.75 + spd * 0.55 * abs(math.sin(ang)), 0.85 + spd * 0.55 * abs(math.sin(ang * 0.7 + 0.4)), (p0[0], p0[1] - 0.05, 0.12 + 0.06 * _h01(j, 53))
            def _str(fr: float, org=org, vx=vx, vy=vy, vz=vz, ang=ang) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
                t = max(0.0, (fr - float(f_c)) / 60.0); return ((org[0] + vx * t, org[1] + vy * t, max(0.01, org[2] + vz * t - 4.905 * t * t)), (14.0 * t + ang, 10.0 * t, 12.0 * t))
            so = bpy.data.objects.new(f"P15_PinBurst_{p_idx}_{j:02d}", sp_me if is_sp else md_me); sc = 0.85 + 0.75 * _h01(j, 67)
            so.parent, so.visible_shadow, so.scale = root, (not is_sp), (sc, sc, sc); col.objects.link(so)
            SA.animate_world_handoff(so, _str, kfs_s, interp="BEZIER", vis_windows=[(f_c, 1338)], total_frames=tf); sparks.append(so)
    return pin7, pin10, sparks
def build_ball_and_pins(scene: Any, col: Any) -> dict[str, Any]:
    """Build intact USBC ball, grounded cradle, 3D 9mm crater+chips+dust, bright cleave halves & 7-10 pin strike."""
    root, mats = _mk_empty("P15_BallPins_Root", col), _build_materials()
    cradle, ball_intact = _build_ballistic_cradle(col, root, mats), _build_intact_ball(col, root, mats)
    crack, crack_sk, chips_9mm, dust_9mm = _build_shell_crack_and_chips(col, ball_intact, root, mats)
    half_l, half_r, cleave_chunks = _build_cleave_halves_and_chunks(col, root, mats)
    pin_7, pin_10, pin_sparks = _build_pins_and_sparks(col, root, mats)
    return {"root": root, "cradle": cradle, "P15_Ballistic_Cradle": cradle, "intact_ball": ball_intact, "ball_intact": ball_intact, "P15_Ball_Intact": ball_intact, "shell_crack": crack, "shell_crack_sk": crack_sk, "chips_9mm": chips_9mm, "dust_9mm": dust_9mm, "ball_half_l": half_l, "ball_half_r": half_r, "P15_Ball_Half_L": half_l, "P15_Ball_Half_R": half_r, "cleave_chunks": cleave_chunks, "pin_7": pin_7, "pin_10": pin_10, "P15_Pin_7": pin_7, "P15_Pin_10": pin_10, "pins": [pin_7, pin_10], "pin_sparks": pin_sparks, "materials": mats}
