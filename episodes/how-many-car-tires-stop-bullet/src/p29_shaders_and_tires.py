"""p29_shaders_and_tires.py — Photoreal Matte Vulcanized Rubber, 144-Seg Sculpted Tires, Solid CNC Cutaway & Blowout VFX (<= 340L)."""
from __future__ import annotations

import math, random
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # noqa: E402
import studio_wave4_shaders as W4SH  # noqa: E402


def rm_obj(name: str) -> None:
    if (ob := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(ob, do_unlink=True)


def bm_obj(
    col: Any, name: str, bm: Any, mats: Sequence[Any], *, smooth: bool = True,
    loc: Sequence[float] = (0.0, 0.0, 0.0), rot: Sequence[float] = (0.0, 0.0, 0.0), mb: bool = True,
) -> Any:
    rm_obj(name); me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location, ob.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"): ob.cycles.use_motion_blur = bool(mb)
    col.objects.link(ob); return ob


def add_box(bm: Any, loc: Sequence[float], sz: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*sz, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def make_pbr(name: str, rgb: Sequence[float], rough: float = 0.55, metal: float = 0.0, coat: float = 0.0, dr: float = 0.78, spec: float = 0.25) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = (*rgb[:3], 1.0), rough, metal
    for k, v in (("Coat Weight", coat), ("Coat Roughness", 0.14), ("Diffuse Roughness", dr), ("Specular IOR Level", spec)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return mat


def _make_matte_rubber(
    name: str, rgb: Sequence[float], *, r_lo: float = 0.74, r_hi: float = 0.86, spec: float = 0.22,
    pebble_sc: float = 280.0, bmp_str: float = 0.28, wave_weave: bool = False,
) -> Any:
    """True matte dark charcoal vulcanized rubber (NO glossy plastic, NO tan clay, Oren-Nayar 0.84 + AO + micro-grain)."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, None)
    n_wear, n_peb = W4SH._noise(nt, vec, 18.0, 5.0, 0.60), W4SH._noise(nt, vec, pebble_sc, 7.0, 0.65)
    v_gr = W4SH._voronoi(nt, vec, pebble_sc * 1.85).outputs["Distance"]
    base = W4SH._mix_rgb(nt, n_wear, W4SH._rgba(rgb, 0.76), W4SH._rgba(rgb, 1.18))
    if wave_weave:
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 34.0, 1.2, 4.0
        nt.links.new(vec, wv.inputs["Vector"])
        base = W4SH._mix_rgb(nt, wv.outputs["Factor"], W4SH._rgba(rgb, 0.72), W4SH._rgba(rgb, 1.16))
        h_src = W4SH._mix_flt(nt, 0.55, wv.outputs["Factor"], n_peb)
    else:
        h_src = W4SH._mix_flt(nt, 0.45, n_peb, v_gr)
    col_ao, _ = W4SH._ao_mul(nt, base, dist=0.024, ao_lo=0.34)
    nt.links.new(col_ao, bs.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, W4SH._mix_flt(nt, 0.40, n_wear, n_peb), 0.15, 0.85, r_lo, r_hi), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, h_src, bmp_str, 0.00055), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": spec, "Diffuse Roughness": 0.84, "Coat Weight": 0.0})
    return mat


def make_air_mist_plume_mat(name: str, ref_obj: Any, f_on: int, f_off: int) -> Any:
    """Feathered turbulent 32 PSI pressurized air-mist jet (|dot(N,I)|^2.1 * warped noise, peak alpha 0.36, zero hard cone)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, mp, sp, nw, vsc, vad, n1, geo, vdt, ab, pw, tr, bs, lp, mx1, mx_bf, mx_sh = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ",
                       "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise",
                       "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath",
                       "ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath",
                       "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader")
    )
    tc.object, vsc.operation, vsc.inputs["Scale"].default_value, vad.operation, vdt.operation = ref_obj, "SCALE", 0.065, "ADD", "DOT_PRODUCT"
    ab.operation, pw.operation, pw.inputs[1].default_value = "ABSOLUTE", "POWER", 2.1
    mp.inputs["Scale"].default_value = (1.8, 0.75, 1.8)
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 9.5, 5.0
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 16.0, 6.0, 0.68
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.88, 0.92, 0.97, 1.0), 0.94
    for k, v in (("Specular IOR Level", 0.02), ("Coat Weight", 0.0), ("Emission Color", (0.86, 0.91, 0.98, 1.0)), ("Emission Strength", 0.34)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(tc.outputs["Object"], sp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"]); nt.links.new(nw.outputs["Color"], vsc.inputs[0])
    nt.links.new(mp.outputs["Vector"], vad.inputs[0]); nt.links.new(vsc.outputs["Vector"], vad.inputs[1]); nt.links.new(vad.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(geo.outputs["Normal"], vdt.inputs[0]); nt.links.new(geo.outputs["Incoming"], vdt.inputs[1])
    nt.links.new(vdt.outputs["Value"], ab.inputs[0]); nt.links.new(ab.outputs["Value"], pw.inputs[0])
    ay = W4SH._math(nt, "ABSOLUTE", sp.outputs["Y"])
    ax_fade = W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, ay, 0.0, 0.038, 0.35, 1.0, True), W4SH._mr(nt, ay, 0.16, 0.56, 1.0, 0.0, True), True)
    dens = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "MULTIPLY", pw.outputs["Value"], W4SH._mr(nt, n1.outputs["Fac"], 0.32, 0.74, 0.0, 0.36, True), True), ax_fade, True)
    for a, b in ((dens, mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bs.outputs["BSDF"], mx1.inputs[2]),
                 (geo.outputs["Backfacing"], mx_bf.inputs["Fac"]), (mx1.outputs["Shader"], mx_bf.inputs[1]), (tr.outputs["BSDF"], mx_bf.inputs[2]),
                 (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_bf.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]),
                 (mx_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=f_on)
    mp.inputs["Location"].default_value = (0.0, 5.2, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=f_off)
    SA.set_fcurve_interp(nt, "LINEAR")
    return mat


def _make_brushed_metal(name: str, rgb: Sequence[float], *, metal: float = 0.98, rough: float = 0.18, aniso: float = 0.55, ao_lo: float = 0.80) -> Any:
    """Clean brushed metallic shader (bright silver steel wires or lifted satin gunmetal rim without AO dark-crush)."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, None)
    gb = W4SH._gabor(nt, vec, scale=140.0, aniso=0.90)
    col = W4SH._mix_rgb(nt, gb, W4SH._rgba(rgb, 0.92), W4SH._rgba(rgb, 1.08))
    col_ao, _ = W4SH._ao_mul(nt, col, dist=0.014, ao_lo=ao_lo)
    nt.links.new(col_ao, bs.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, gb, 0.15, 0.85, max(0.08, rough - 0.04), min(0.65, rough + 0.05)), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, gb, 0.055, 0.00014), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": metal, "Anisotropic": aniso, "Specular IOR Level": 0.55, "Coat Weight": 0.0})
    return mat


def _make_walnut_bench_mat(name: str) -> Any:
    """Procedural 3D dark matte walnut/steel workbench grain (Rough 0.85..0.94, Spec 0.08 -> kills beige wash & sheen hotspot)."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, None)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 11.5, 4.0); nt.links.new(vec, mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "Y"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, wv.inputs["Detail Roughness"].default_value = 7.2, 6.2, 6.0, 0.64
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    n_mac, n_pore = W4SH._noise(nt, mp.outputs["Vector"], 14.0, 5.0, 0.60), W4SH._noise(nt, mp.outputs["Vector"], 88.0, 6.0, 0.66)
    gr = W4SH._mix_flt(nt, 0.35, wv.outputs["Factor"], n_mac)
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, gr, (0.014, 0.0095, 0.0070, 1.0), (0.030, 0.020, 0.014, 1.0)), dist=0.045, ao_lo=0.38)
    nt.links.new(col_ao, bs.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, W4SH._mix_flt(nt, 0.40, gr, n_pore), 0.15, 0.85, 0.85, 0.94), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, W4SH._mix_flt(nt, 0.42, wv.outputs["Factor"], n_pore), 0.34, 0.0011), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": 0.0, "IOR": 1.48, "Specular IOR Level": 0.08, "Diffuse Roughness": 0.90, "Coat Weight": 0.0}); return mat


def make_tire_materials() -> dict[str, Any]:
    """Build all photoreal dark charcoal vulcanized tire, bright brushed-silver steel wire, satin gunmetal rim & spark shaders."""
    m_rub = _make_matte_rubber("Mat_P29_VulcanizedRubber", (0.010, 0.011, 0.0125), r_lo=0.72, r_hi=0.85, spec=0.18, pebble_sc=280.0, bmp_str=0.34)
    m_cut = _make_matte_rubber("Mat_P29_CutRubberFace", (0.010, 0.011, 0.012), r_lo=0.80, r_hi=0.90, spec=0.18, pebble_sc=200.0, bmp_str=0.34)
    m_lin = _make_matte_rubber("Mat_P29_InnerLiner", (0.016, 0.017, 0.019), r_lo=0.82, r_hi=0.90, spec=0.17, pebble_sc=240.0, bmp_str=0.26, wave_weave=True)
    m_ply = _make_matte_rubber("Mat_P29_CarcassPly", (0.036, 0.034, 0.032), r_lo=0.76, r_hi=0.86, spec=0.20, pebble_sc=320.0, bmp_str=0.36, wave_weave=True)
    m_hole = _make_matte_rubber("Mat_P29_TornBore", (0.005, 0.005, 0.006), r_lo=0.86, r_hi=0.94, spec=0.12, pebble_sc=160.0, bmp_str=0.42)
    m_bench = _make_walnut_bench_mat("Mat_P29_GlockBenchMat")
    m_wire = _make_brushed_metal("Mat_P29_BraidedSteelWire", (0.68, 0.72, 0.76), metal=0.98, rough=0.18, aniso=0.55, ao_lo=0.88)
    m_bead = W4SH.build_aniso_metal_mat("Mat_P29_BeadCopperWire", (0.62, 0.44, 0.22), rough=0.22, aniso=0.55, radial_axis="X")
    m_alloy = _make_brushed_metal("Mat_P29_AlloyRim", (0.18, 0.195, 0.215), metal=0.88, rough=0.24, aniso=0.50, ao_lo=0.76)
    m_chrome = W4SH.build_aniso_metal_mat("Mat_P29_ChromeLug", (0.78, 0.80, 0.84), rough=0.12, aniso=0.40, radial_axis="Y")
    m_iron = W4SH.build_aniso_metal_mat("Mat_P29_CastIron", (0.18, 0.19, 0.20), rough=0.34, aniso=0.45, radial_axis="Y")
    m_steel = W4SH.build_aniso_metal_mat("Mat_P29_ShopSteel", (0.048, 0.052, 0.058), rough=0.38, aniso=0.42)
    m_brass = W4SH.build_aniso_metal_mat("Mat_P29_Brass", (0.64, 0.44, 0.14), rough=0.22, aniso=0.45)
    m_cal = make_pbr("Mat_P29_CaliperRed", (0.28, 0.018, 0.015), rough=0.30, coat=0.35, dr=0.45, spec=0.40)
    m_spk = bpy.data.materials.get("Mat_P29_WireSpark") or bpy.data.materials.new("Mat_P29_WireSpark")
    m_spk.use_nodes = True; nt_s = m_spk.node_tree; nt_s.nodes.clear()
    o_s, e_s = nt_s.nodes.new("ShaderNodeOutputMaterial"), nt_s.nodes.new("ShaderNodeEmission")
    e_s.inputs["Color"].default_value, e_s.inputs["Strength"].default_value = (1.0, 0.44, 0.025, 1.0), 10.5
    nt_s.links.new(e_s.outputs["Emission"], o_s.inputs["Surface"])
    return {
        "rubber": m_rub, "cut": m_cut, "liner": m_lin, "ply": m_ply, "hole": m_hole, "bench": m_bench,
        "wire": m_wire, "bead": m_bead, "alloy": m_alloy, "chrome": m_chrome,
        "iron": m_iron, "steel": m_steel, "brass": m_brass, "caliper": m_cal, "spark": m_spk,
    }


def _block_lug(th: float, x0: float) -> float:
    """Crisp flat-topped molded automotive tire tread lug blocks + diagonal shoulder sipes (NOT wavy clay!)."""
    s = math.sin(36.0 * th + 8.0 * x0)
    blk = max(0.0, min(1.0, (s - 0.05) * 4.5))  # Sharp square-shoulder rubber tread block!
    sipe = 1.0 - 0.35 * max(0.0, min(1.0, (math.cos(72.0 * th - 14.0 * x0) - 0.82) * 8.0))
    return 0.0052 * blk * sipe


def build_sculpted_radial_tire(
    col: Any, name: str, M: dict[str, Any], C: Any, *, half_section: bool = False,
    loc: Sequence[float] = (0.0, 0.0, 0.0), rot: Sequence[float] = (0.0, 0.0, 0.0), add_deflate_sk: bool = False,
) -> Any:
    """144-seg 225/55R17 radial tire (axle=+X): crisp stepped tread blocks, 4 rain grooves, sidewall ribs & multi-layer CNC cutaway."""
    ro, rr, hw, wt, sw = float(C.TIRE_RAD), float(C.TIRE_RIM_RAD), 0.5 * float(C.TIRE_WIDTH), float(C.TIRE_TREAD_T), float(C.TIRE_SIDEWALL_T)
    n_ang = 144
    prof_full = (
        (-hw + 0.006, rr, False, 0), (-hw - 0.004, rr + 0.014, False, 0), (-hw - 0.003, rr + 0.036, False, 0),
        (-hw - 0.005, rr + 0.068, False, 0), (-hw - 0.001, ro - 0.030, False, 0), (-hw + 0.013, ro - 0.005, True, 0),
        (-0.084, ro, True, 0), (-0.070, ro - 0.0095, False, 0), (-0.058, ro, True, 0), (-0.030, ro, True, 0),
        (-0.022, ro - 0.0095, False, 0), (-0.014, ro, True, 0), (0.014, ro, True, 0), (0.022, ro - 0.0095, False, 0),
        (0.030, ro, True, 0), (0.058, ro, True, 0), (0.070, ro - 0.0095, False, 0), (0.084, ro, True, 0),
        (hw - 0.013, ro - 0.005, True, 0), (hw + 0.001, ro - 0.030, False, 0), (hw + 0.005, rr + 0.068, False, 0),
        (hw + 0.003, rr + 0.036, False, 0), (hw + 0.004, rr + 0.014, False, 0), (hw - 0.006, rr, False, 0),
        (hw - 0.006 - sw, rr + 0.012, False, 2), (hw - sw, rr + 0.062, False, 2), (hw - 0.018, ro - wt, False, 2),
        (0.0, ro - wt, False, 2), (-hw + 0.018, ro - wt, False, 2), (-hw + sw, rr + 0.062, False, 2), (-hw + 0.006 + sw, rr + 0.012, False, 2),
    )
    # Half-section cutaway profile: outer rubber (0) -> thick CNC cut tread face (1) -> distinct carcass ply band (3) -> dark woven liner (2)
    prof_half = (
        (-hw + 0.006, rr, False, 0), (-hw - 0.004, rr + 0.014, False, 0), (-hw - 0.003, rr + 0.036, False, 0),
        (-hw - 0.005, rr + 0.068, False, 0), (-hw - 0.001, ro - 0.030, False, 0), (-hw + 0.013, ro - 0.005, True, 0),
        (-0.084, ro, True, 0), (-0.070, ro - 0.0095, False, 0), (-0.058, ro, True, 0), (-0.030, ro, True, 0),
        (-0.022, ro - 0.0095, False, 0), (-0.014, ro, True, 0),
        (0.002, ro, True, 1), (0.002, ro - wt + 0.0055, False, 1), (0.002, ro - wt + 0.0025, False, 3), (0.002, ro - wt, False, 3),
        (-hw + 0.018, ro - wt, False, 2), (-hw + sw, rr + 0.062, False, 2), (-hw + 0.006 + sw, rr + 0.012, False, 2),
    )
    prof = prof_half if half_section else prof_full
    mats = [M["rubber"], M["cut"], M["liner"], M["ply"], M["bead"], M["alloy"]]
    n_p, bm, rings = len(prof), bmesh.new(), []
    for ai in range(n_ang):
        th = math.tau * ai / float(n_ang); ct, st = math.cos(th), math.sin(th)
        ring = []
        for x0, r0, is_tr, _mi in prof:
            lug = _block_lug(th, x0) if is_tr else 0.0
            rib = 0.0022 * max(0.0, math.cos(60.0 * th)) if (not is_tr and rr + 0.012 < r0 < rr + 0.075 and abs(x0) > hw - 0.008) else 0.0
            rv = r0 + lug + rib; ring.append(bm.verts.new((x0, rv * ct, rv * st)))
        rings.append(ring)
    for ai in range(n_ang):
        an = (ai + 1) % n_ang
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            f = bm.faces.new((rings[ai][pi], rings[an][pi], rings[an][pn], rings[ai][pn]))
            mi0, mi1 = prof[pi][3], prof[pn][3]
            if half_section and mi0 == 1 and mi1 == 1: f.material_index = 1
            elif half_section and mi0 == 3 and mi1 == 3: f.material_index = 3
            elif mi0 == 2 and mi1 == 2: f.material_index = 2
            else: f.material_index = 0
    if half_section:
        # Solid CNC-halved steel bead wire bundle (mi=4) + halved dark machined wheel barrel/disc backing (mi=5) -> ZERO 85% black void!
        for br_x, br_r in ((-hw + 0.008, rr + 0.008), (-hw + 0.014, rr + 0.014)):
            b_rg = [[bm.verts.new((br_x + 0.004 * math.cos(b), (br_r + 0.004 * math.sin(b)) * math.cos(math.tau * a / 72), (br_r + 0.004 * math.sin(b)) * math.sin(math.tau * a / 72))) for b in (0.0, 1.57, 3.14, 4.71)] for a in range(72)]
            for a in range(72):
                an = (a + 1) % 72
                for j in range(4):
                    bm.faces.new((b_rg[a][j], b_rg[an][j], b_rg[an][(j + 1) % 4], b_rg[a][(j + 1) % 4])).material_index = 4
        # Halved alloy wheel barrel + spoke web inside -X half of cutaway tire (depth -hw+0.01..-0.012, radius rr)
        rm_m = Matrix.Translation((-0.5 * hw - 0.006, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
        prev_f = set(bm.faces)
        bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=rr + 0.002, radius2=rr + 0.002, depth=hw - 0.016, matrix=rm_m)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=rr - 0.008, radius2=rr - 0.008, depth=0.016, matrix=Matrix.Translation((-hw + 0.028, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.056, radius2=0.056, depth=0.068, matrix=Matrix.Translation((-hw + 0.054, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
        for si in range(5):
            ang = math.tau * si / 5.0
            add_box(bm, (-hw + 0.044, 0.130 * math.cos(ang), 0.130 * math.sin(ang)), (0.022, 0.155, 0.028), (ang, 0.0, 0.0), mi=5)
        for f in bm.faces:
            if f not in prev_f: f.material_index = 5
    ob = bm_obj(col, name, bm, mats, smooth=True, loc=loc, rot=rot, mb=True)
    if add_deflate_sk:
        ob.shape_key_add(name="Basis", from_mix=False); sk = ob.shape_key_add(name="Deflate", from_mix=False)
        for i, v in enumerate(ob.data.vertices):
            vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
            r_rad, th = math.hypot(vy, vz), math.atan2(vz, vy)
            w_rim = SA.smoothstep(rr + 0.010, rr + 0.048, r_rad)  # Lock rubber bead tightly onto alloy rim!
            flap = math.exp(-(math.hypot(vy, vz - 0.270) / 0.048) ** 2.0) * (0.028 if vx > 0.0 else -0.024)
            sag_z = -0.056 * w_rim * (max(0.0, (vz + 0.28) / 0.62) ** 1.15)
            bulge_x = (0.034 if vx > 0.0 else -0.034) * w_rim * max(0.0, 1.0 - (vz + 0.34) / 0.42)
            wrinkle = 0.0085 * w_rim * math.sin(14.0 * th) * max(0.0, 1.0 - abs(vz) / 0.34) * (1.0 if abs(vx) > hw * 0.60 else 0.0)
            sk.data[i].co = Vector((vx + flap + bulge_x + wrinkle, vy, vz + sag_z))
    return ob


def add_curved_saddle_arc(bm: Any, center: Sequence[float], r_in: float, thick: float, width: float, deg_max: float = 28.0, segs: int = 20, axis: str = "Y") -> None:
    """Extrude a single smooth continuous curved steel tire cradle arc (ZERO jagged prong blocks!)."""
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    hw, r_out, rings = 0.5 * float(width), float(r_in) + float(thick), []
    for i in range(segs + 1):
        ang = math.radians(-deg_max + 2.0 * deg_max * (i / float(segs)))
        sa, ca = math.sin(ang), math.cos(ang)
        if axis == "Y":
            pts = ((cx + r_in * sa, cy - hw, cz - r_in * ca), (cx + r_in * sa, cy + hw, cz - r_in * ca),
                   (cx + r_out * sa, cy + hw, cz - r_out * ca), (cx + r_out * sa, cy - hw, cz - r_out * ca))
        else:
            pts = ((cx - hw, cy + r_in * sa, cz - r_in * ca), (cx + hw, cy + r_in * sa, cz - r_in * ca),
                   (cx + hw, cy + r_out * sa, cz - r_out * ca), (cx - hw, cy + r_out * sa, cz - r_out * ca))
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(segs):
        for j in range(4):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])


def build_act1_wheel_stand_and_blowout(col: Any, C: Any, M: dict[str, Any]) -> tuple[list[Any], Any]:
    """Build machined satin gunmetal 5-spoke rim, rotor, clean smooth-saddle stand, torn holes & turbulent air-mist plumes."""
    hub, rr, hw, rx90 = Vector(C.ACT1_TIRE_HUB), float(C.TIRE_RIM_RAD), 0.100, Matrix.Rotation(0.5 * math.pi, 4, "X")
    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=False, segments=64, radius1=rr, radius2=rr, depth=2.0 * hw, matrix=rx90)
    bmesh.ops.create_cone(bm_r, cap_ends=False, segments=64, radius1=rr - 0.014, radius2=rr - 0.014, depth=2.0 * hw - 0.010, matrix=rx90)
    bmesh.ops.create_cone(bm_r, cap_ends=True, segments=36, radius1=0.056, radius2=0.050, depth=0.068, matrix=Matrix.Translation((0.0, -0.018, 0.0)) @ rx90)
    for si in range(5):
        a = math.tau * si / 5.0
        for off in (-0.013, 0.013):
            add_box(bm_r, (0.128 * math.cos(a) - off * math.sin(a), -0.044, 0.128 * math.sin(a) + off * math.cos(a)), (0.162, 0.020, 0.016), (0.0, -a, 0.0), mi=0)
        prev_f = set(bm_r.faces)
        bmesh.ops.create_cone(bm_r, cap_ends=True, segments=6, radius1=0.0095, radius2=0.0085, depth=0.026, matrix=Matrix.Translation((0.036 * math.cos(a + 0.31), -0.044, 0.036 * math.sin(a + 0.31))) @ rx90)
        for f in bm_r.faces:
            if f not in prev_f: f.material_index = 1
    rim_ob = bm_obj(col, "Prop_P29_AlloyRim", bm_r, [M["alloy"], M["chrome"]], smooth=True, loc=hub, mb=False)

    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=True, segments=64, radius1=0.168, radius2=0.168, depth=0.024, matrix=Matrix.Translation((0.0, 0.022, 0.0)) @ rx90)
    prev_c = set(bm_b.faces)
    add_box(bm_b, (0.140, 0.018, 0.045), (0.062, 0.056, 0.115), (0.0, -0.25, 0.0), mi=1)
    for f in bm_b.faces:
        if f not in prev_c: f.material_index = 1
    rotor_ob = bm_obj(col, "Prop_P29_BrakeRotor", bm_b, [M["iron"], M["caliper"]], smooth=True, loc=hub, mb=False)

    bm_v = bmesh.new()
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=12, radius1=0.004, radius2=0.003, depth=0.028, matrix=Matrix.Translation((0.186, -0.072, 0.0)) @ rx90)
    valve_ob = bm_obj(col, "Prop_P29_ValveStem", bm_v, [M["brass"]], smooth=True, loc=hub, mb=False)

    # Clean Smooth Continuous Curved-Saddle Wheel Stand (ZERO jagged prong blocks, ZERO stray protruding gusset tab!)
    bm_s = bmesh.new()
    add_box(bm_s, (0.0, hub.y + 0.06, 0.014), (0.56, 0.56, 0.028))  # Grounded heavy steel base plate at Z=0.0
    add_box(bm_s, (0.0, hub.y + 0.25, 0.44), (0.080, 0.074, 0.86))   # Rear mast strictly behind rear sidewall
    bmesh.ops.create_cone(bm_s, cap_ends=True, segments=28, radius1=0.036, radius2=0.034, depth=0.28, matrix=Matrix.Translation((0.0, hub.y + 0.12, hub.z)) @ rx90)
    add_curved_saddle_arc(bm_s, (0.0, hub.y, hub.z), r_in=0.343, thick=0.016, width=0.232, deg_max=26.0, segs=24, axis="Y")
    for sx in (-0.145, 0.145):
        add_box(bm_s, (sx, hub.y, 0.265), (0.044, 0.048, 0.49))  # Clean vertical legs meeting saddle bottom flush!
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
    stand_ob = bm_obj(col, "Prop_P29_Act1WheelStand", bm_s, [M["steel"]], smooth=False, mb=False)

    # Real Torn Black Rubber Puncture Holes (Front f112 & Rear f152) + Strong Turbulent Feathered Air-Mist Jets
    hole_objs = []
    for tag, y_pos, sgn, f_on in (("Front", C.Y_SIDEWALL_FRONT - 0.003, -1.0, 112), ("Rear", C.Y_SIDEWALL_REAR + 0.003, 1.0, 152)):
        bm_h = bmesh.new(); segs = 28
        r_in = [bm_h.verts.new((0.0075 * math.cos(math.tau * i / segs), -sgn * 0.014, 0.0075 * math.sin(math.tau * i / segs))) for i in range(segs)]
        r_mid = [bm_h.verts.new(((0.0085 + 0.0025 * math.sin(5 * i)) * math.cos(math.tau * i / segs), sgn * 0.003, (0.0085 + 0.0025 * math.sin(5 * i)) * math.sin(math.tau * i / segs))) for i in range(segs)]
        r_out = [bm_h.verts.new(((0.0165 + 0.0045 * math.cos(7 * i)) * math.cos(math.tau * i / segs), sgn * (0.008 + 0.004 * max(0.0, math.sin(6 * i))), (0.0165 + 0.0045 * math.cos(7 * i)) * math.sin(math.tau * i / segs))) for i in range(segs)]
        bm_h.faces.new(r_in if sgn < 0 else list(reversed(r_in))).material_index = 0
        for i in range(segs):
            inxt = (i + 1) % segs
            bm_h.faces.new((r_in[i], r_in[inxt], r_mid[inxt], r_mid[i])).material_index = 0
            bm_h.faces.new((r_mid[i], r_mid[inxt], r_out[inxt], r_out[i])).material_index = 1
        ho = bm_obj(col, f"Hero_P29_Act1Hole_{tag}", bm_h, [M["hole"], M["cut"]], smooth=True, loc=(0.0, y_pos, C.Z_LINE), mb=False)
        SA.keyframe_visibility(ho, [(f_on, 391)], total_frames=C.STACK_DROP_FRAME); hole_objs.append(ho)

    plume_root = bpy.data.objects.new("VFX_P29_BlowoutRoot", None); plume_root.location = Vector((0.0, C.ACT1_TIRE_HUB[1], C.Z_LINE)); col.objects.link(plume_root)
    m_plume = make_air_mist_plume_mat("Mat_P29_AirBlowoutPlume", plume_root, 112, 392)
    for tag, y_off, sgn, f_on in (("FrontJet", -0.116, -1.0, 112), ("RearBlast", 0.116, 1.0, 132)):
        for si, (rm, ln, ph) in enumerate(((0.044, 0.30, 0.4), (0.078, 0.48, 2.3), (0.114, 0.62, 4.1))):
            bm_p = bmesh.new(); bmesh.ops.create_uvsphere(bm_p, u_segments=28, v_segments=20, radius=1.0)
            for v in bm_p.verts:
                ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z)
                u01 = max(0.0, 0.5 * (uy + 1.0)); ang = math.atan2(uz, ux)
                billow = (0.18 + 0.82 * (u01 ** 0.56)) * (1.0 - 0.30 * (u01 ** 2.3))
                turb = 1.0 + 0.28 * math.sin(3.0 * ang + 5.6 * u01 + ph) + 0.18 * math.cos(5.0 * ang - 6.8 * u01 + ph)
                v.co = Vector((rm * ux * billow * turb, sgn * (0.004 + ln * u01), rm * uz * billow * turb))
            ob_p = bm_obj(col, f"VFX_P29_Blowout_{tag}_{si}", bm_p, [m_plume], smooth=True, loc=(0.0, C.ACT1_TIRE_HUB[1] + y_off, C.Z_LINE), mb=True)
            ob_p.visible_shadow = ob_p.visible_glossy = False
            for fr, sc in ((f_on, 0.16), (f_on + 8, 1.18), (180, 1.48), (275, 1.38), (347, 1.15), (382, 0.14), (392, 0.02)):
                ob_p.scale = Vector((sc, sc * 1.12, sc)); ob_p.keyframe_insert("scale", frame=fr)
            SA.set_fcurve_interp(ob_p, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ob_p, [(f_on, 392)], total_frames=C.STACK_DROP_FRAME)
    return [rim_ob, rotor_ob, valve_ob, stand_ob] + hole_objs, plume_root
