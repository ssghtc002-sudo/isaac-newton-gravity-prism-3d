"""p16_v5q4_cutaway_xray.py — S3-16 QA-R4 Watertight Beat 1C Cutaway & Beat 4B-5 X-Ray Coils/Tufts/Sparks (<= 300L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_gun_and_vfx as GVFX, p16_v5q2_polish as Q2P, p16_xray_coils as XRAY, studio_animation as SA  # noqa: E402

_SPARK870_SPECS: tuple[tuple[float, float, float, float, float, int, int], ...] = (
    (0.0072, 0.00042, 0.026, 0.56, 0.34, 0, 22), (0.0066, 0.00040, 0.022, 0.64, 0.14, 0, 24), (0.0068, 0.00040, 0.024, 0.52, -0.32, 0, 22), (0.0058, 0.00038, 0.020, 0.44, 0.44, 0, 20),
    (0.0060, 0.00038, 0.022, 0.46, -0.42, 0, 20), (0.0054, 0.00036, 0.028, 0.36, 0.50, 1, 20), (0.0056, 0.00036, 0.026, 0.38, -0.48, 1, 20), (0.0052, 0.00036, 0.018, 0.68, -0.06, 0, 24),
    (0.0050, 0.00034, 0.022, 0.48, 0.24, 2, 19), (0.0052, 0.00034, 0.020, 0.50, -0.20, 2, 19), (0.0046, 0.00033, 0.018, 0.30, 0.54, 2, 18), (0.0048, 0.00033, 0.019, 0.32, -0.52, 2, 18),
    (0.0044, 0.00032, 0.024, -0.18, 0.48, 3, 18), (0.0046, 0.00032, 0.024, -0.16, -0.46, 3, 18), (0.0042, 0.00031, 0.016, 0.60, 0.06, 3, 21), (0.0040, 0.00030, 0.026, 0.26, 0.42, 4, 18),
    (0.0042, 0.00030, 0.024, 0.28, -0.38, 4, 18), (0.0038, 0.00029, 0.016, -0.24, 0.34, 4, 17), (0.0040, 0.00030, 0.020, 0.62, 0.22, 5, 20), (0.0038, 0.00030, 0.019, 0.58, -0.22, 5, 20),
    (0.0036, 0.00028, 0.018, 0.42, 0.38, 6, 19), (0.0035, 0.00028, 0.019, 0.40, -0.36, 6, 19), (0.0034, 0.00027, 0.022, -0.20, -0.32, 6, 18), (0.0032, 0.00027, 0.020, 0.34, 0.14, 7, 18),
)


def _make_feathered_cotton_tuft_mat(name: str, ref_obj: Any, col_lo: tuple[float, float, float, float], col_hi: tuple[float, float, float, float], max_alpha: float = 0.25, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, clip_r: float = 0.0) -> bpy.types.Material:
    """Soft volumetric-style feathered backlit cotton-batting tuft shader (`|N.I|^2.2 * 3D noise`, `alpha <= 0.28`, shadow bypass)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tl, tr, geo, dot, ns, ns2, mx_tl, mx_a = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfTransparent", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    dot.operation = "DOT_PRODUCT"; nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 34.0, 7.0, 0.72
    ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value = 115.0, 5.0, 0.68
    tv = XRAY._tex_vec(nt, ref_obj, (14.0, 14.0, 14.0)); nt.links.new(tv, ns.inputs["Vector"]); nt.links.new(tv, ns2.inputs["Vector"])
    col_s = XRAY._mix_c(nt, ns.outputs["Fac"], col_lo, col_hi)
    nt.links.new(col_s, bs.inputs["Base Color"]); nt.links.new(col_s, tl.inputs["Color"])
    XRAY._set_bsdf(bs, Metallic=0.0, Roughness=0.96, **{"Diffuse Roughness": 0.92, "Sheen Weight": 0.42, "Specular IOR Level": 0.02, "Subsurface Weight": 0.18, "Emission Strength": 0.0})
    mx_tl.inputs["Fac"].default_value = 0.44
    nt.links.new(bs.outputs["BSDF"], mx_tl.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx_tl.inputs[2])
    # Feathered edge falloff: abs(N.I)^2.2 * multi-scale fibrous noise, strictly capped <= max_alpha (<= 0.28)!
    ani = XRAY._mn(nt, "POWER", XRAY._mn(nt, "MAXIMUM", XRAY._mn(nt, "ABSOLUTE", dot.outputs["Value"], True), 1e-4), 2.2, True)
    fib = XRAY._mn(nt, "MULTIPLY", XRAY._mr(nt, ns.outputs["Fac"], 0.28, 0.78, 0.15, 1.0), XRAY._mr(nt, ns2.outputs["Fac"], 0.22, 0.80, 0.42, 1.0), True)
    op = XRAY._mn(nt, "MULTIPLY", XRAY._mn(nt, "MULTIPLY", ani, fib, True), float(min(0.28, max_alpha)), True)
    nt.links.new(op, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_tl.outputs["Shader"], mx_a.inputs[2])
    fac = XRAY._mr(nt, XRAY._radial_yz(nt, lens_root, ap_keys), clip_r, clip_r + 0.0020, 1.0, 0.0) if (lens_root is not None and ap_keys is not None and clip_r > 0.0) else None
    XRAY._wire_fade(nt, mx_a.outputs["Shader"], out, fac=fac, cull_bf=True, shadow_bypass=True)
    return m


def _add_tuft_cloud(bm: Any, ctr: Vector, rx: float, ry: float, rz: float, ph: float, subdiv: int = 3, mi: int = 0) -> None:
    """Smooth multi-frequency organic cotton cloud lobe (high-res subdiv=3 -> zero jagged facets or stiff spikes!)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in res["verts"]:
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        w = 0.76 + 0.16 * math.sin(2.4 * x + 2.1 * y + ph) * math.cos(2.2 * z - 1.9 * x - ph) + 0.08 * math.sin(4.6 * y - 3.8 * z + ph)
        v.co = ctr + Vector((rx * x * w, ry * y * w, rz * z * w))
    for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, mi


def _add_smooth_bolster_roll(bm: Any, p0: Vector, p1: Vector, rx: float, ry: float, n_seg: int = 28, n_rg: int = 16, ph: float = 0.0, mi: int = 0) -> None:
    """Continuous smooth rounded plush cotton batting roll (capped & beveled, ready for Subsurf(2) -> zero facets!)."""
    dv = p1 - p0; ln = max(1e-5, dv.length); ax = dv / ln
    up = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    bn = ax.cross(up).normalized(); nm = bn.cross(ax).normalized()
    rgs = []
    for i in range(n_seg + 1):
        u = i / float(n_seg); ctr = p0.lerp(p1, u)
        end_t = math.sin(math.pi * max(0.03, min(0.97, u))) ** 0.22
        puff = (0.92 + 0.10 * math.sin(10.0 * math.pi * u + ph) + 0.05 * math.cos(17.0 * math.pi * u - ph)) * end_t
        rgs.append([bm.verts.new(ctr + nm * (rx * puff * math.cos(a)) + bn * (ry * puff * math.sin(a))) for k in range(n_rg) for a in (2.0 * math.pi * k / float(n_rg),)])
    for i in range(n_seg):
        for k in range(n_rg):
            f = bm.faces.new((rgs[i][k], rgs[i + 1][k], rgs[i + 1][(k + 1) % n_rg], rgs[i][(k + 1) % n_rg]))
            f.smooth, f.material_index = True, mi
    for cap in (tuple(reversed(rgs[0])), tuple(rgs[-1])):
        f = bm.faces.new(cap); f.smooth, f.material_index = True, mi


def _fix_beat1c_watertight_cutaway(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Fix 1 (P0): Seal 100% of Beat 1C right hollow void with solid foam/cotton block + perimeter encasement, Subsurf(2) bolsters & backlit cotton tufts."""
    root = xray.get("single_cutaway_root") or bpy.data.objects.get("Hero_P16_SingleCutawayRoot")
    if root is None: return {"b1c_q4": False}
    hx, ht = float(C.MATTRESS_HALF_X), 0.5 * float(C.MATTRESS_THICK)
    x_cut, z_lo, z_hi, y_back_in = -0.42, 0.34, 1.138, ht - 0.036
    f0, f1 = int(C.BEATS["1C_HOLLOW_SPRINGS"][0]), int(C.BEATS["1C_HOLLOW_SPRINGS"][1])
    m_cot = bpy.data.materials.get("Mat_P16_SingleCutaway_Cotton")
    m_cfm = bpy.data.materials.get("Mat_P16_SingleCutaway_ComfortFoam")
    m_flt = bpy.data.materials.get("Mat_P16_SingleCutaway_DarkFelt")

    # 1. Rebuild SingleCutaway_Batting cleanly flush to x=+hx-0.001 (0 gap, 0 vertical slivers, 0 jagged icosphere lumps!)
    if (bat_o := bpy.data.objects.get("Hero_P16_SingleCutaway_Batting")) is not None and bat_o.type == "MESH":
        bm_bt, yf_in = bmesh.new(), -ht + 0.001
        for mi, d0, d1 in ((0, 0.0, 0.022), (1, 0.022, 0.042), (2, 0.042, 0.052)):
            for bx in ((x_cut + d0, hx - 0.001, yf_in, y_back_in + 0.002, z_hi - d1, z_hi - d0),
                       (x_cut + d0, hx - 0.001, yf_in, y_back_in + 0.002, z_lo + d0, z_lo + d1),
                       (x_cut + d0, x_cut + d1, yf_in, y_back_in + 0.002, z_lo + d1 - 0.0005, z_hi - d1 + 0.0005)):
                XRAY._add_box(bm_bt, *bx, mi=mi)
        Q2P._replace_mesh_from_bm(bat_o, bm_bt, [m_cot, m_cfm, m_flt])
        SA.keyframe_visibility(bat_o, [(f0, f1)], total_frames=tf)

    # 2. Rebuild Cutaway_BackFill as WATERTIGHT 6-SIDED SOLID BLOCK + SOLID RIGHT PERIMETER FOAM ENCASEMENT WALL (0 hollow void!)
    if (bf_o := bpy.data.objects.get("Hero_P16_Cutaway_BackFill")) is not None and bf_o.type == "MESH":
        bm_f, nx, nz = bmesh.new(), 40, 26
        x_a, x_b, z_a, z_b, y_bk = x_cut + 0.048, hx - 0.001, z_lo + 0.048, z_hi - 0.048, y_back_in + 0.003
        fg, bg = [], []
        for iz in range(nz + 1):
            rf, rb, z = [], [], SA.lerp(z_a, z_b, iz / float(nz))
            for ix in range(nx + 1):
                x = SA.lerp(x_a, x_b, ix / float(nx))
                z_ch = 0.822 - 0.036 * SA.smoothstep(-0.24, 0.44, x)
                furrow = math.exp(-((z - z_ch) / 0.055) ** 2) * SA.smoothstep(-0.32, -0.14, x)
                # Gently step forward only past rightmost coil (x > 0.884) to seal right side cleanly; stay behind front coils across x <= 0.884
                y_fr = 0.024 + 0.022 * furrow + 0.004 * math.sin(14.0 * x + 11.0 * z) + 0.0025 * math.cos(23.0 * z - 17.0 * x)
                rf.append(bm_f.verts.new((x, max(-0.015, min(0.068, y_fr)), z)))
                rb.append(bm_f.verts.new((x, y_bk, z)))
            fg.append(rf); bg.append(rb)
        for iz in range(nz):
            for ix in range(nx):
                mi = 0 if (iz < 3 or iz > nz - 4 or ix < 2) else 1
                f1_ = bm_f.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix])); f1_.smooth, f1_.material_index = True, mi
                f2_ = bm_f.faces.new((bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1], bg[iz][ix + 1])); f2_.smooth, f2_.material_index = False, mi
        # Seal ALL 4 perimeter sides of the backing block so it is 100% solid watertight
        for ix in range(nx):
            bm_f.faces.new((bg[0][ix], bg[0][ix + 1], fg[0][ix + 1], fg[0][ix])).material_index = 0
            bm_f.faces.new((fg[nz][ix], fg[nz][ix + 1], bg[nz][ix + 1], bg[nz][ix])).material_index = 0
        for iz in range(nz):
            bm_f.faces.new((fg[iz][0], fg[iz + 1][0], bg[iz + 1][0], bg[iz][0])).material_index = 0
            bm_f.faces.new((bg[iz][nx], bg[iz + 1][nx], fg[iz + 1][nx], fg[iz][nx])).material_index = 1
        # Solid right-side perimeter foam encasement wall (x = 0.888..0.949, y = -0.138..+0.107, z = 0.341..1.137) sealing 100% of right chasm!
        for z0_s, z1_s, mi_s in ((z_lo + 0.001, z_lo + 0.068, 0), (z_lo + 0.068, z_hi - 0.068, 1), (z_hi - 0.068, z_hi - 0.001, 0)):
            XRAY._add_box(bm_f, 0.888, hx - 0.001, -ht + 0.002, y_bk, z0_s, z1_s, mi=mi_s)
        Q2P._replace_mesh_from_bm(bf_o, bm_f, [m_cot, m_cfm, m_flt])
        SA.keyframe_visibility(bf_o, [(f0, f1)], total_frames=tf)

    # 3. Smooth Subsurf(2) plush cotton bolsters along cutaway perimeter & coil troughs (ZERO polygonal facets!)
    bm_bl = bmesh.new()
    _add_smooth_bolster_roll(bm_bl, Vector((-0.365, -0.048, 1.074)), Vector((0.884, -0.048, 1.074)), 0.038, 0.022, 32, 16, 0.4, 0)
    _add_smooth_bolster_roll(bm_bl, Vector((-0.365, -0.048, 0.402)), Vector((0.884, -0.048, 0.402)), 0.038, 0.022, 32, 16, 1.7, 0)
    _add_smooth_bolster_roll(bm_bl, Vector((-0.358, -0.042, 0.410)), Vector((-0.358, -0.042, 1.066)), 0.024, 0.036, 24, 16, 2.5, 0)
    for cz, ph in ((0.560, 0.9), (0.740, 2.1), (0.916, 3.3)):
        _add_smooth_bolster_roll(bm_bl, Vector((-0.340, 0.010, cz)), Vector((0.876, 0.010, cz)), 0.024, 0.020, 28, 14, ph, 0)
    if (bl_o := bpy.data.objects.get("Hero_P16_Cutaway_SmoothBolsters")) is not None:
        Q2P._replace_mesh_from_bm(bl_o, bm_bl, [m_cot])
    else:
        bl_o = XRAY._finish_mesh("Hero_P16_Cutaway_SmoothBolsters", bm_bl, [m_cot], col, root, shadow=True, smooth=True)
    if not any(m.type == "SUBSURF" for m in bl_o.modifiers):
        ss = bl_o.modifiers.new("SubsurfBolster", "SUBSURF"); ss.levels, ss.render_levels = 2, 2
    SA.keyframe_visibility(bl_o, [(f0, f1)], total_frames=tf)

    # 4. Recess pocket sleeves cleanly behind front coil arches (zero floating right-side cylinders!) & keep soft translucent matte weave
    if (slv_o := bpy.data.objects.get("Hero_P16_Cutaway_CoilSleeves")) is not None and slv_o.type == "MESH":
        bm_s, xs, zs = bmesh.new(), [-0.28, -0.09, 0.10, 0.29, 0.48, 0.67, 0.84], [0.47, 0.65, 0.83, 1.00]
        for cx in xs:
            for cz in zs:
                rgs = [[bm_s.verts.new((cx + r * math.cos(a), SA.lerp(-0.024, 0.028, i / 6.0), cz + r * math.sin(a))) for k in range(20) for a in (2.0 * math.pi * k / 20.0,) for r in (0.043 * (0.96 + 0.04 * math.sin(2.0 * math.pi * i / 6.0)),)] for i in range(7)]
                for i in range(6): [setattr(bm_s.faces.new((rgs[i][k], rgs[i + 1][k], rgs[i + 1][(k + 1) % 20], rgs[i][(k + 1) % 20])), "smooth", True) for k in range(20)]
        Q2P._replace_mesh_from_bm(slv_o, bm_s)
        if (m_slv := bpy.data.materials.get("Mat_P16_Cutaway_PocketSleeve")) is not None and m_slv.use_nodes:
            for nd in m_slv.node_tree.nodes:
                if nd.type == "MIX_SHADER" and not nd.inputs["Fac"].is_linked and float(nd.inputs["Fac"].default_value) > 0.5:
                    nd.inputs["Fac"].default_value = 0.42
        SA.keyframe_visibility(slv_o, [(f0, f1)], total_frames=tf)

    # 5. Replace stiff opaque white broom-bristles on CutawayBulletWake with soft feathered backlit cotton tufts (alpha <= 0.25!)
    if (wk_o := bpy.data.objects.get("Hero_P16_CutawayBulletWake")) is not None and wk_o.type == "MESH" and (trk := bpy.data.objects.get("Hero_P16_CutawayBulletTrk")) is not None:
        m_tuft = _make_feathered_cotton_tuft_mat("Mat_P16_Cutaway_BacklitWisps", trk, (0.72, 0.66, 0.58, 1.0), (0.90, 0.86, 0.78, 1.0), max_alpha=0.25)
        bm_w = bmesh.new()
        for k in range(18):
            ang = 2.0 * math.pi * k / 18.0 + 0.35 * math.sin(k * 1.7)
            u = (k % 9) / 8.0; d_bk = 0.018 + 0.115 * u; rr = 0.008 + 0.026 * (u ** 0.75)
            sz = 0.010 + 0.012 * (1.0 - 0.35 * u)
            _add_tuft_cloud(bm_w, Vector((rr * math.cos(ang), -d_bk, rr * math.sin(ang))), sz * 0.95, sz * 1.55, sz * 0.90, k * 1.9, subdiv=3, mi=0)
        Q2P._replace_mesh_from_bm(wk_o, bm_w, [m_tuft]); wk_o.visible_shadow = False
        SA.keyframe_visibility(wk_o, [(f0, f1)], total_frames=tf)
    return {"b1c_q4_watertight": True}


def _spawn_f870_molten_sparks(col: Any, C: Any, tf: int) -> int:
    """Fix 4b (P1): Add 24 crisp molten orange-gold streak sparks & specular glint at f860..892 so f0870 bursts with sparks!"""
    f_tumb = int(C.EV["tumble_90"])  # 864
    f_st, f_ce = f_tumb - 4, f_tumb + 28  # 860..892 (peak right at f0870!)
    # Clear any prior Q4 sparks if re-run
    for o in list(bpy.data.objects):
        if o.name.startswith(("VFX_P16_CoilSpark870_", "VFX_P16_CoilSparkRoot870", "L_P16_CoilSpark870Glint")):
            bpy.data.objects.remove(o, do_unlink=True)
    c_root = GVFX._empty("VFX_P16_CoilSparkRoot870", C.bullet_pos_at(float(f_tumb)), col)
    # Track bullet slowly from f860..872 so sparks stay anchored right inside the X-ray lens window at f0870!
    for fr in (f_st, f_tumb, 870, f_ce):
        p = C.bullet_pos_at(float(min(870, fr)))
        c_root.location = Vector((0.0, p[1], p[2])); c_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(c_root, "BEZIER", handle_type="AUTO_CLAMPED")

    m_sp, nt = GVFX._new_mat("Mat_P16_CoilSpark870")
    out, tc, sp, em, tr, mx, wv = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
    GVFX._kf_val(wv, [(1, 0.0), (f_st - 1, 0.0), (f_st + 2, 1.0), (874, 1.0), (884, 0.55), (f_ce, 0.0)], nt)
    # Saturated molten amber-orange -> bright gold tip under AgX Punchy (zero white clipping!)
    nt.links.new(GVFX._mix(nt, "RGBA", sp.outputs["X"], (1.0, 0.14, 0.001, 1.0), (1.0, 0.52, 0.018, 1.0)), em.inputs["Color"])
    nt.links.new(GVFX._math(nt, "MULTIPLY", GVFX._mr(nt, sp.outputs["X"], 0.0, 1.0, 6.5, 14.0), wv.outputs[0]), em.inputs["Strength"])
    fade = GVFX._math(nt, "MULTIPLY", GVFX._mr(nt, sp.outputs["X"], 0.0, 0.25, 0.0, 1.0), GVFX._mr(nt, sp.outputs["X"], 0.78, 1.0, 1.0, 0.0), cl=True)
    nt.links.new(GVFX._math(nt, "MULTIPLY", fade, wv.outputs[0], cl=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); GVFX._out_bp(nt, out, mx.outputs["Shader"], False)

    origin, drag, fps = Vector((0.0075, 0.0030, 0.0042)), 5.8, float(C.FPS)
    for k, (ln, rs, vx, vy, vz, dly, life) in enumerate(_SPARK870_SPECS):
        bm = bmesh.new()
        GVFX._loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.06 * rs), (-0.1, 0.48 * rs), (0.28, rs), (0.44, 0.72 * rs), (0.5, 0.06 * rs))], bm.loops.layers.uv.verify())
        sp_o = GVFX._finish_fx(f"VFX_P16_CoilSpark870_{k:02d}", bm, m_sp, col, c_root, blur=True)
        vel, fa, fb = Vector((vx, vy, vz)), f_st + dly, min(f_ce, f_st + dly + life)
        offs = sorted(set(list(range(0, min(6, fb - fa + 1))) + list(range(4, fb - fa + 1, 2)) + [fb - fa]))
        for off in offs:
            t, u = off / fps, off / float(max(1, fb - fa)); ed = (1.0 - math.exp(-drag * t)) / drag
            p = origin + vel * ed + Vector((0.0, 0.0, -0.45 * t * t))
            p.x = min(0.0155, max(0.0045, p.x))  # Keep cleanly IN FRONT of coils & INSIDE X-ray lens glass (x=0.021)
            v_now = vel * math.exp(-drag * t) + Vector((0.0, 0.0, -0.90 * t))
            rmax, r_yz = max(0.005, 0.0365 - 0.50 * ln), math.hypot(p.y, p.z)
            if r_yz > rmax: p = Vector((p.x, p.y * (rmax / r_yz), p.z * (rmax / r_yz)))
            sc = (0.90 + 0.28 * SA.smoothstep(0.0, 0.12, u)) * (1.0 - 0.72 * SA.smoothstep(0.58, 1.0, u))
            GVFX._kf(sp_o, fa + off, location=p, rotation_euler=v_now.normalized().to_track_quat("Y", "Z").to_euler("XYZ"), scale=Vector((sc, sc * (1.15 - 0.25 * u), sc)))
        SA.set_fcurve_interp(sp_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp_o, [(fa, fb)], total_frames=tf)

    gl = GVFX._pt_light("L_P16_CoilSpark870Glint", col, c_root, (0.014, 0.005, 0.006), (1.0, 0.30, 0.008), 0.014, [(1, 0.0), (f_st - 1, 0.0), (f_st + 2, 1.8), (870, 2.2), (878, 1.2), (886, 0.0), (tf, 0.0)], [(f_st, 886)], tf, "BEZIER", glossy=True)
    gl.visible_diffuse = False
    if hasattr(gl, "visible_volume_scatter"): gl.visible_volume_scatter = False
    if hasattr(gl.data, "diffuse_factor"): gl.data.diffuse_factor = 0.0
    return len(_SPARK870_SPECS)


def _fix_xray_coils_foam_tufts(col: Any, xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Fix 4a/4c (P1): Soft backlit cotton tufts (0 bristles/detached sticks), visible coils in 0960/1080/1158 & deep 1080->1158 wrap billow."""
    f0, f1, zl = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]), float(C.Z_LINE)
    yf, yb, lens_root, stack_root = float(C.Y_STACK_FRONT), float(C.Y_STACK_BACK), xray.get("lens_root"), xray.get("stack_root")
    f_cc, f_stp = int(C.EV["coil_clip"]), int(C.EV["bullet_stop"])
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [f_cc, int(C.EV["foam_wrap_start"]), f_stp] + list(range(1165, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, clip_r = [(fr, XRAY._ap_scale(C, float(fr))) for fr in ap_frs], float(C.XRAY_LENS_RAD) + 0.002

    # 1. Keep M3 continuous steel coils & M3CatchCoil cleanly IN FRONT of the recessed foam backing (0 severed metal stubs!)
    if (pa := bpy.data.objects.get("Hero_P16_XRay_PocketCoilArray")) is not None and pa.type == "MESH":
        bm_pa = bmesh.new()
        for row_y0, row_y1, x_sh, turns in ((yf + 0.006, 0.728, -0.0065, 11.5), (0.716, yb - 0.004, -0.0055, 9.5)):
            for cz_off in (-0.044, -0.024, 0.024, 0.044): XRAY._sweep_helix(bm_pa, x_sh, zl + cz_off, row_y0, row_y1, lambda u: 0.0094, 0.00145, turns, n_st=210, n_rg=10, ph0=cz_off * 32.0)
            for cz_off in (-0.034, 0.001, 0.035): XRAY._sweep_helix(bm_pa, x_sh - 0.0072, zl + cz_off, row_y0, row_y1, lambda u: 0.0080, 0.00120, turns, n_st=180, n_rg=10, ph0=1.4 + cz_off * 24.0)
        Q2P._replace_mesh_from_bm(pa, bm_pa)
    if (m3c := bpy.data.objects.get("V4_P16_M3CatchCoil")) is not None and m3c.type == "MESH":
        y_c, bm_c = float(C.Y_BULLET_STOP) + 0.010, bmesh.new()
        XRAY._sweep_helix(bm_c, -0.0082, zl + 0.002, y_c - 0.078, y_c + 0.078, lambda u: 0.0094, 0.00140, 9.5, n_st=192, n_rg=10, ph0=0.4)
        Q2P._replace_mesh_from_bm(m3c, bm_c)
        m3c.shape_key_add(name="Basis", from_mix=False); sk_t = m3c.shape_key_add(name="CoilTwang", from_mix=False)
        for idx, v in enumerate(m3c.data.vertices):
            w = math.exp(-((v.co.y - y_c) / 0.016) ** 2); sk_t.data[idx].co = Vector((v.co.x - 0.0014 * w, v.co.y + 0.0058 * w, v.co.z + 0.0035 * w))
        for fr in sorted(set([918, f_stp - 2] + list(range(f_stp, 1175, 2)) + [1175])):
            dt = float(fr - f_stp); sk_t.value = 0.0 if dt < 0.0 else max(-0.45, min(1.0, 0.85 * math.exp(-dt * 0.09) * math.sin(dt * 0.95) + 0.35 * SA.smoothstep(0.0, 3.0, dt))); sk_t.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(m3c.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    # 2. Recess FoamWrap backing plane 12-18mm BEHIND front coils (X~-0.0175 vs coils [-0.0163..+0.0054] -> continuous coils at 0960/1080!)
    if (fw := bpy.data.objects.get("Hero_P16_XRay_FoamWrap")) is not None and fw.type == "MESH":
        f_wrap, ny, nz, lim, x_back = int(C.EV["foam_wrap_start"]), 68, 68, 0.064, -0.0255
        ax = lambda n: [lim * math.copysign(0.32 * abs(s) + 0.68 * (abs(s) ** 1.55), s) for i in range(n + 1) for s in (-1.0 + 2.0 * i / float(n),)]
        ys, zs = ax(ny), ax(nz)
        def _fco(y: float, z: float, wrapped: bool) -> Vector:
            d = XRAY._slug_2d_sdf(y, z); org = 0.00024 * math.sin(92.0 * y + 74.0 * z) * math.cos(82.0 * z - 64.0 * y)
            lip = SA.smoothstep(-0.0012, 0.0052, d)
            in_wake = SA.smoothstep(-0.0010, -0.0160, y) * math.exp(-(((z - 0.0004) / 0.0095) ** 2.0))
            corridor = 1.0 - SA.smoothstep(0.0115, 0.0185, abs(z))  # Keep coil bands |z|>=0.018 strictly recessed at -0.0175!
            ang = math.atan2(z, y + 0.001)
            fw_b = SA.smoothstep(-0.0030, 0.0160, y) * math.exp(-((max(0.0, d) / 0.022) ** 2.0)) * corridor
            collar = (math.exp(-(((d - 0.0046) / 0.0050) ** 2.0)) * (0.0155 + 0.0036 * math.sin(10.0 * ang) + 0.0018 * math.cos(18.0 * ang)) + math.exp(-(((d - 0.0115) / 0.0055) ** 2.0)) * 0.0065 * (0.5 + 0.5 * math.cos(14.0 * ang))) * corridor if wrapped else 0.0
            x_recess = -0.0175 + 0.0014 * corridor + org  # Strictly behind front coil helix [-0.0163..+0.0054]!
            x_base = x_recess + (0.0095 if wrapped else 0.0006) * fw_b + collar
            x_surf = SA.lerp((-0.0155 if wrapped else -0.0205) + 0.12 * org, SA.lerp(x_base, -0.0135 if wrapped else -0.0200, in_wake * (0.35 if wrapped else 0.78)), lip)
            return Vector((x_surf, y, z))
        bm = bmesh.new(); fg = [[bm.verts.new(_fco(ys[iy], zs[iz], False)) for iy in range(ny + 1)] for iz in range(nz + 1)]; bg = [[bm.verts.new((x_back, ys[iy], zs[iz])) for iy in range(ny + 1)] for iz in range(nz + 1)]
        for iz in range(nz): [setattr(bm.faces.new(q), "smooth", True) for iy in range(ny) for q in ((fg[iz][iy], fg[iz][iy + 1], fg[iz + 1][iy + 1], fg[iz + 1][iy]), (bg[iz][iy], bg[iz + 1][iy], bg[iz + 1][iy + 1], bg[iz][iy + 1]))]
        for iy in range(ny): bm.faces.new((bg[0][iy], bg[0][iy + 1], fg[0][iy + 1], fg[0][iy])).smooth = False; bm.faces.new((fg[nz][iy], fg[nz][iy + 1], bg[nz][iy + 1], bg[nz][iy])).smooth = False
        for iz in range(nz): bm.faces.new((fg[iz][0], fg[iz + 1][0], bg[iz + 1][0], bg[iz][0])).smooth = False; bm.faces.new((bg[iz][ny], bg[iz + 1][ny], fg[iz + 1][ny], fg[iz][ny])).smooth = False
        Q2P._replace_mesh_from_bm(fw, bm)
        fw.shape_key_add(name="Basis", from_mix=False); sk_w = fw.shape_key_add(name="FoamWrapStop", from_mix=False)
        for iz in range(nz + 1): [setattr(sk_w.data[iz * (ny + 1) + iy], "co", _fco(ys[iy], zs[iz], True)) for iy in range(ny + 1)]
        for k in range((ny + 1) * (nz + 1), len(fw.data.vertices)): sk_w.data[k].co = fw.data.vertices[k].co.copy()
        for fr, vl in ((f0, 0.0), (f_wrap, 0.0), (960, 0.02), (1020, 0.06), (1080, 0.14), (1120, 0.68), (f_stp, 1.0), (1158, 0.98), (1174, 0.96)):
            sk_w.value = vl; sk_w.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(fw.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    # Keep porous honey memory foam rich & solid behind continuous coils (zero washed-out ghosting!)
    if (mf := bpy.data.materials.get("Mat_P16_XRay_MemoryFoam")) is not None and mf.use_nodes and lens_root is not None:
        nt_f = mf.node_tree
        if (tr_nd := nt_f.nodes.get("V5_TranslucentMix")) is not None:
            tr_nd.inputs["Fac"].default_value = 0.14

    # 3. Feathered backlit cotton tufts pulled cleanly forward around bullet shoulder at f1080 & billowing snugly at f1158!
    if lens_root is not None and stack_root is not None:
        m_fb = _make_feathered_cotton_tuft_mat("Mat_P16_XRay_TornFibers", stack_root, (0.64, 0.56, 0.45, 1.0), (0.86, 0.79, 0.69, 1.0), max_alpha=0.26, lens_root=lens_root, ap_keys=ap_keys, clip_r=clip_r)
        if (fb_o := bpy.data.objects.get("Hero_P16_XRay_TornFibers")) is not None and fb_o.type == "MESH":
            bm_f, billow_co = bmesh.new(), []
            for k in range(16):
                u = (k % 8) / 7.0; ang = -1.25 + 2.50 * (k / 15.0)
                y0 = -0.0012 - 0.0155 * (u ** 0.92); z0 = (0.0042 + 0.0092 * u) * math.sin(ang)
                x0 = 0.0018 + 0.0020 * math.cos(k * 1.7)
                rx, ry, rz = 0.0026 + 0.0013 * (k % 3) * 0.5, 0.0046 + 0.0028 * u, 0.0034 + 0.0020 * u
                res = bmesh.ops.create_icosphere(bm_f, subdivisions=3, radius=1.0)
                for v in res["verts"]:
                    vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
                    w = 0.76 + 0.16 * math.sin(2.5 * vx + 2.0 * vy + k) * math.cos(2.3 * vz - 1.8 * vx - k)
                    c0 = Vector((x0 + rx * vx * w, y0 + ry * vy * w, z0 + rz * vz * w))
                    c1 = Vector((x0 + 0.0022 + rx * 1.15 * vx * w, 0.0012 + 0.56 * y0 + ry * 0.94 * vy * w, z0 * 1.24 + rz * 1.28 * vz * w))
                    v.co = c0; billow_co.append(c1)
                for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, 0
            Q2P._replace_mesh_from_bm(fb_o, bm_f, [m_fb]); fb_o.visible_shadow = False
            fb_o.shape_key_add(name="Basis", from_mix=False); sk_b = fb_o.shape_key_add(name="StopBillow", from_mix=False)
            for idx, co in enumerate(billow_co[: len(fb_o.data.vertices)]): sk_b.data[idx].co = co
            for fr, vl in ((765, 0.0), (960, 0.18), (1080, 0.44), (1120, 0.74), (f_stp, 0.98), (1158, 1.0), (1174, 1.0)): sk_b.value = vl; sk_b.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(fb_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
            fb_o.animation_data_clear()
            for fr, sc in ((760, 0.25), (786, 0.62), (864, 0.95), (924, 1.00), (1080, 1.08), (f_stp, 1.18), (1158, 1.22), (1174, 1.20)):
                fb_o.scale = Vector((sc, sc, sc)); fb_o.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(fb_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fb_o, [(765, 1174)], total_frames=tf)

        # Rebuild XRayShredBatting with ONLY tiny organic honey-foam crumbs nestled near the bullet (ZERO detached floating white sticks!)
        if (sh := bpy.data.objects.get("V4_P16_XRayShredBatting")) is not None and sh.type == "MESH":
            m_fm = bpy.data.materials.get("Mat_P16_XRay_MemoryFoam") or m_fb
            bm_s = bmesh.new()
            for k in range(12):
                y_b = -0.005 - 0.015 * ((k * 7) % 9) / 8.0; z_b = -0.008 + 0.016 * ((k * 5) % 7) / 6.0; x_b = 0.0022 + 0.0012 * math.cos(k * 2.1)
                sz = 0.00055 + 0.00040 * ((k * 3) % 4) / 3.0
                _add_tuft_cloud(bm_s, Vector((x_b, y_b, z_b)), sz * 0.65, sz * 1.15, sz * 0.85, k * 2.3, subdiv=2, mi=0)
            Q2P._replace_mesh_from_bm(sh, bm_s, [m_fm]); sh.visible_shadow = False
            sh.animation_data_clear()
            for fr, dy, sc in ((885, 0.0, 0.55), (924, 0.0, 0.90), (1080, -0.002, 1.05), (f_stp, 0.002, 0.92), (1158, 0.003, 0.88), (1174, 0.003, 0.88)):
                sh.location, sh.scale = Vector((0.0, dy, 0.0)), Vector((sc, sc, sc)); sh.keyframe_insert("location", frame=fr); sh.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(885, 1174)], total_frames=tf)

    return {"xray_q4_coils_tufts": True, "sparks_870": _spawn_f870_molten_sparks(col, C, tf)}


def apply_p16_v5q4_cutaway_xray(scene: Any, col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Master QA-R4 pass for Fix 1 (Beat 1C watertight cutaway) & Fix 4 (Beat 4B-5 X-ray sparks, coils, cotton tufts & foam billow)."""
    _ = (scene, gun); tf = int(C.TOTAL_FRAMES)
    return {**_fix_beat1c_watertight_cutaway(col, xray, C, tf), **_fix_xray_coils_foam_tufts(col, xray, C, tf)}
