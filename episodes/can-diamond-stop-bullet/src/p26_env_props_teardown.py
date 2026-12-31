"""p26_env_props_teardown.py — S3-26 Lit Luxury Jewel Museum Gallery, Sculpted Claw Pedestals & Plush Navy Velvet (<= 340L)."""
from __future__ import annotations

import math
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import p26_diamond_optics as OPT  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_sets as W4S  # type: ignore[import-not-found]
import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]


def _bm_obj(col: Any, name: str, bm: Any, mats: Sequence[Any], smooth: bool = True, loc: Sequence[float] = (0.0, 0.0, 0.0)) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    for f in bm.faces: f.smooth = bool(smooth)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob); return ob


def _add_box(bm: Any, loc: Sequence[float], size: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def _add_cyl(bm: Any, p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, segs: int = 28, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; ln = dv.length
    if ln < 1e-6: return
    m = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=ln, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def _add_lathe(bm: Any, profile_rz: Sequence[tuple[float, float]], cx: float, cy: float, segs: int = 44, mi: int = 0) -> None:
    rings = [[bm.verts.new((cx + r * math.cos(math.tau * i / segs), cy + r * math.sin(math.tau * i / segs), z)) for i in range(segs)] for r, z in profile_rz]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i])).material_index = mi
    for cap in (list(reversed(rings[0])), rings[-1]):
        if len(cap) >= 3: bm.faces.new(cap).material_index = mi


def _add_sculpted_claw_mount(
    bm: Any, cx: float, cy: float, z_base: float, z_gem: float, R: float, *,
    n_claws: int, claw_angles_deg: Sequence[float], mi_brass: int = 0, mi_dark: int = 1,
) -> None:
    """Smooth-beveled Tiffany/Cathedral stepped brushed-brass pedestal + curved tapered claws (ZERO prongs on +/-Y ray!)."""
    z_cul = z_gem - 0.862 * R; z_gal = z_cul - 0.0025; h = max(0.020, z_gal - z_base); rb = R * 1.12
    prof = [
        (rb * 1.02, z_base), (rb * 1.045, z_base + 0.0012), (rb * 1.045, z_base + 0.0032), (rb * 0.99, z_base + 0.0048),
        (rb * 0.93, z_base + 0.0066), (rb * 0.84, z_base + 0.0085), (rb * 0.72, z_base + 0.0110), (rb * 0.62, z_base + 0.0148),
        (rb * 0.44, z_base + h * 0.48), (rb * 0.40, z_base + h * 0.70), (rb * 0.50, z_base + h * 0.82), (rb * 0.57, z_base + h * 0.89),
        (rb * 0.68, z_gal - 0.0018), (rb * 0.72, z_gal + 0.0005), (rb * 0.70, z_gal + 0.0024), (rb * 0.63, z_gal + 0.0034), (rb * 0.46, z_gal + 0.0008),
    ]
    _add_lathe(bm, prof, cx, cy, segs=56, mi=mi_brass)
    _add_lathe(bm, [(rb * 0.87, z_base + 0.0072), (rb * 0.87, z_base + 0.0098), (rb * 0.76, z_base + 0.0102), (rb * 0.76, z_base + 0.0072)], cx, cy, segs=48, mi=mi_dark)
    r_tip = max(0.00085, R * 0.044)
    for deg in claw_angles_deg[:n_claws]:
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        pts = [
            (cx + rb * 0.56 * ca, cy + rb * 0.56 * sa, z_gal - 0.001), (cx + R * 0.76 * ca, cy + R * 0.76 * sa, z_cul + 0.28 * (z_gem - z_cul)),
            (cx + R * 0.98 * ca, cy + R * 0.98 * sa, z_cul + 0.68 * (z_gem - z_cul)), (cx + R * 1.045 * ca, cy + R * 1.045 * sa, z_gem - 0.0005),
            (cx + R * 1.020 * ca, cy + R * 1.020 * sa, z_gem + 0.095 * R), (cx + R * 0.895 * ca, cy + R * 0.895 * sa, z_gem + 0.145 * R),
        ]
        rads = (r_tip * 1.65, r_tip * 1.45, r_tip * 1.28, r_tip * 1.15, r_tip * 0.95, r_tip * 0.72)
        for pa, pb, ra, rb_c in zip(pts, pts[1:], rads, rads[1:]): _add_cyl(bm, pa, pb, ra, rb_c, segs=18, mi=mi_brass)
        vs = set(bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=r_tip * 0.86, matrix=Matrix.Translation(pts[-1]))["verts"])
        for f in bm.faces:
            if all(v in vs for v in f.verts): f.material_index = mi_brass


def _make_plush_velvet_mat(name: str, rgb: Sequence[float], sheen_rgb: Sequence[float], ref: Any) -> Any:
    """Plush dark royal-navy/crimson velvet with multi-scale micro-pile bump (Rough 0.86, Sheen 0.55, Spec=0.012)."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, ref)
    n_pile, n_nap, n_mac = W4SH._noise(nt, vec, 980.0, 6.0, 0.72), W4SH._noise(nt, vec, 220.0, 5.0, 0.65), W4SH._noise(nt, vec, 26.0, 4.0, 0.55)
    h_mix = W4SH._mix_flt(nt, 0.42, n_pile, n_nap)
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.35, n_mac, h_mix), W4SH._rgba(rgb, 0.72), W4SH._rgba(rgb, 1.32)), dist=0.036, ao_lo=0.35)
    nt.links.new(col_ao, bs.inputs["Base Color"]); nt.links.new(W4SH._mr(nt, h_mix, 0.16, 0.84, 0.84, 0.93), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, h_mix, 0.44, 0.00072), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": 0.0, "Diffuse Roughness": 0.88, "Specular IOR Level": 0.012, "Sheen Weight": 0.55, "Sheen Roughness": 0.44, "Sheen Tint": W4SH._rgba(sheen_rgb)})
    return mat


def _make_nero_marble_mat(name: str, ref: Any) -> Any:
    """Luxury Nero Marquina dark veined marble with delicate razor-thin champagne veins (ZERO chunky zebra stripes!)."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, ref)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 2.4, 11.5, 8.0
    nt.links.new(vec, wv.inputs["Vector"])
    # Razor-thin delicate mineral veins (0.93..0.995) instead of thick 0.82 zebra bands!
    vein_hi = W4SH._mr(nt, wv.outputs["Factor"], 0.935, 0.995, 0.0, 0.48, smooth=True)
    n_m = W4SH._noise(nt, vec, 22.0, 6.0, 0.60)
    vein = W4SH._math(nt, "MULTIPLY", vein_hi, W4SH._mr(nt, n_m, 0.32, 0.78, 0.25, 1.0), clamp=True)
    base = W4SH._mix_rgb(nt, vein, W4SH._mix_rgb(nt, n_m, (0.015, 0.017, 0.022), (0.028, 0.031, 0.039)), (0.24, 0.21, 0.17))
    col_ao, _ = W4SH._ao_mul(nt, base, dist=0.04, ao_lo=0.50); nt.links.new(col_ao, bs.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_m, 0.20, 0.80, 0.16, 0.28), bs.inputs["Roughness"])
    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.0016, wear_scale=20.0)
    nt.links.new(W4SH._bump(nt, n_m, 0.04, 0.00022, normal=bev_n), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": 0.0, "IOR": 1.54, "Diffuse Roughness": 0.62, "Coat Weight": 0.34, "Coat Roughness": 0.05})
    return mat


def _make_gallery_stone_mat(name: str, ref: Any) -> Any:
    """Warm architectural dark limestone/travertine for fluted museum columns & gallery wall paneling."""
    mat, nt, _out, bs, vec = W4SH._new_mat(name, ref)
    n_mac, n_mic = W4SH._noise(nt, vec, 6.5, 5.0, 0.58), W4SH._noise(nt, vec, 55.0, 6.0, 0.65)
    base = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.40, n_mac, n_mic), (0.072, 0.066, 0.060), (0.118, 0.108, 0.096))
    col_ao, _ = W4SH._ao_mul(nt, base, dist=0.26, ao_lo=0.46); nt.links.new(col_ao, bs.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_mic, 0.20, 0.80, 0.66, 0.84), bs.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, n_mic, 0.14, 0.0012), bs.inputs["Normal"])
    W4SH._set(bs, **{"Metallic": 0.0, "Diffuse Roughness": 0.82, "Specular IOR Level": 0.24})
    return mat


def _make_sconce_alabaster_mat(name: str) -> Any:
    """Warm 2800K glowing museum wall sconce alabaster shade (gorgeous golden background bokeh orbs!)."""
    mat, nt, _out, bs, _vec = W4SH._new_mat(name)
    W4SH._set(bs, **{"Base Color": (1.0, 0.86, 0.62, 1.0), "Roughness": 0.35, "Emission Color": (1.0, 0.72, 0.36, 1.0), "Emission Strength": 6.5})
    return mat


def _make_case_glass_mat(name: str) -> Any:
    mat, nt, _o, _bs, _v = W4SH._new_mat(name); nt.nodes.clear()
    out, tr, gl, lw, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0), (0.98, 0.99, 1.0, 1.0)
    gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = 0.015, 0.14
    nt.links.new(lw.outputs["Fresnel"], mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    W4SH._shadow_tir_bypass(nt, out, mx.outputs["Shader"], (0.98, 0.99, 1.0), max_trans_depth=4); return mat


def _build_vault_spot_and_lights(col: Any, C: Any) -> dict[str, Any]:
    """Calibrated ~65% reduced museum lighting: tight 18deg plinth spot, gentle Rembrandt face key, warm 2800K sconces."""
    if (old := bpy.data.objects.get("L_P26_MuseumSpot")) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    sd = bpy.data.lights.new("L_P26_MuseumSpot_Data", type="SPOT")
    sd.energy, sd.spot_size, sd.spot_blend, sd.shadow_soft_size = 44.0, math.radians(18.0), 0.42, 0.045
    for k, v in (("use_temperature", True), ("temperature", 3000.0), ("color", (1.0, 1.0, 1.0))):
        if hasattr(sd, k):
            setattr(sd, k, v)
    for fr, ev in ((1, 44.0), (576, 44.0), (577, 14.0), (972, 14.0), (973, 44.0), (int(C.TOTAL_FRAMES), 44.0)):
        sd.energy = ev; sd.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(sd, "CONSTANT", data_paths=("energy",))
    so = bpy.data.objects.new("L_P26_MuseumSpot", sd); so.location = Vector((0.02, 0.24, 2.68))
    so.rotation_euler = (Vector((0.0, 0.25, C.Z_VELVET_TOP)) - so.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(so)
    return {
        "museum_spot": so,
        "hero_face": W4S._add_kelvin_light(col, "L_P26_HeroFaceKey", "AREA", (-0.96, 0.16, 2.12), C.HERO_EYES_WORLD, energy=12.0, kelvin=3300.0, sx=0.52, sy=0.42, spread_deg=34.0, glossy=False, spec_fac=0.0),
        "security_rim": W4S._add_kelvin_light(col, "L_P26_SecurityRim", "AREA", (1.05, 1.72, 2.18), C.HERO_EYES_WORLD, energy=18.0, kelvin=6800.0, sx=0.34, sy=0.86, spread_deg=34.0, glossy=True, spec_fac=0.85),
    }


def _build_lit_museum_gallery_and_bokeh(
    col: Any, C: Any, m_obs: Any, m_stone: Any, m_brass: Any, m_vel: Any, m_crim: Any, m_glass: Any, m_dia: Any, m_sconce: Any,
) -> tuple[list[Any], list[Any]]:
    """Lit warm 2800K museum gallery depth on BOTH +Y back wall AND -X side wall (zero cutaway black void!)."""
    out: list[Any] = []; bokeh_gems: list[Any] = []
    # 1. Grounded Nero Marquina Glock Ballistic Pedestal
    bm_g = bmesh.new()
    _add_box(bm_g, (0.0, -1.33, C.Z_BENCH - 0.032), (0.72, 0.58, 0.064), mi=0)
    _add_box(bm_g, (0.0, -1.33, 0.5 * (C.Z_BENCH - 0.064)), (0.64, 0.50, C.Z_BENCH - 0.064), mi=0)
    _add_box(bm_g, (0.0, -1.33, 0.045), (0.66, 0.52, 0.090), mi=1)
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(_bm_obj(col, "Env_P26_GunPedestal", bm_g, [m_obs, m_brass]))

    # 2. Fluted Warm Limestone Columns & Brass-Trimmed Gallery Paneling (+Y back wall AND -X cutaway backdrop!)
    bm_arch = bmesh.new()
    for sx, py in ((-1.52, -0.34), (-1.52, 0.68), (-1.52, 2.02), (1.52, 0.68), (1.52, 2.02)):
        _add_cyl(bm_arch, (sx, py, 0.14), (sx, py, 2.86), 0.155, 0.148, 24, mi=0)
        for k in range(12):
            a = math.tau * k / 12.0
            _add_cyl(bm_arch, (sx + 0.152 * math.cos(a), py + 0.152 * math.sin(a), 0.18), (sx + 0.146 * math.cos(a), py + 0.146 * math.sin(a), 2.82), 0.014, 0.013, 8, mi=0)
        _add_box(bm_arch, (sx, py, 0.08), (0.38, 0.38, 0.16), mi=1); _add_box(bm_arch, (sx, py, 2.92), (0.38, 0.38, 0.16), mi=1)
    # +Y back wall wainscoting & brass frames + -X side gallery wall wainscoting & frames
    _add_box(bm_arch, (0.0, 2.36, 0.48), (4.60, 0.04, 0.96), mi=0); _add_box(bm_arch, (0.0, 2.34, 0.98), (4.60, 0.06, 0.036), mi=1)
    _add_box(bm_arch, (-2.36, 0.25, 0.48), (0.04, 4.40, 0.96), mi=0); _add_box(bm_arch, (-2.34, 0.25, 0.98), (0.06, 4.40, 0.036), mi=1)
    for px in (-1.35, -0.45, 0.45, 1.35):
        _add_box(bm_arch, (px, 2.36, 1.88), (0.76, 0.024, 1.24), mi=0)
        for lx, lz, sw, sh in ((px, 2.50, 0.78, 0.022), (px, 1.26, 0.78, 0.022), (px - 0.38, 1.88, 0.022, 1.26), (px + 0.38, 1.88, 0.022, 1.26)):
            _add_box(bm_arch, (lx, 2.345, lz), (sw, 0.025, sh), mi=1)
    for py in (-0.65, 0.25, 1.15):
        _add_box(bm_arch, (-2.36, py, 1.84), (0.024, 0.76, 1.24), mi=0)
        for ly, lz, sw, sh in ((py, 2.46, 0.78, 0.022), (py, 1.22, 0.78, 0.022), (py - 0.38, 1.84, 0.022, 1.26), (py + 0.38, 1.84, 0.022, 1.26)):
            _add_box(bm_arch, (-2.345, ly, lz), (0.025, sw, sh), mi=1)
    bmesh.ops.bevel(bm_arch, geom=list(bm_arch.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(_bm_obj(col, "Env_P26_GalleryColumns", bm_arch, [m_stone, m_brass]))

    # 3. Warm 2800K Alabaster & Brass Sconces: +Y back wall (shifted OFF hero hairline!) + -X gallery wall (cutaway depth!)
    bm_sc = bmesh.new()
    for idx, (sx, sy, sz) in enumerate(((-1.18, 2.30, 1.92), (-0.62, 2.30, 1.92), (0.44, 2.30, 1.92), (1.12, 2.30, 1.92))):
        _add_box(bm_sc, (sx, sy + 0.04, sz), (0.075, 0.025, 0.24), mi=0)
        _add_cyl(bm_sc, (sx, sy, sz - 0.10), (sx, sy, sz + 0.10), 0.032, 0.038, 20, mi=1)
        _add_cyl(bm_sc, (sx, sy, sz - 0.115), (sx, sy, sz - 0.095), 0.038, 0.036, 20, mi=0)
        _add_cyl(bm_sc, (sx, sy, sz + 0.095), (sx, sy, sz + 0.115), 0.040, 0.042, 20, mi=0)
        W4S._add_kelvin_light(col, f"L_P26_SconcePool_{idx}", "AREA", (sx, sy - 0.08, sz), (sx, 2.39, sz - 0.15), energy=15.0, kelvin=2750.0, sx=0.14, sy=0.28, spread_deg=110.0, glossy=False, spec_fac=0.0)
    for idx, (sx, sy, sz) in enumerate(((-2.30, -0.65, 1.84), (-2.30, 0.25, 1.84), (-2.30, 1.15, 1.84))):
        _add_box(bm_sc, (sx - 0.04, sy, sz), (0.025, 0.075, 0.24), mi=0)
        _add_cyl(bm_sc, (sx, sy, sz - 0.10), (sx, sy, sz + 0.10), 0.032, 0.038, 20, mi=1)
        _add_cyl(bm_sc, (sx, sy, sz - 0.115), (sx, sy, sz - 0.095), 0.038, 0.036, 20, mi=0)
        _add_cyl(bm_sc, (sx, sy, sz + 0.095), (sx, sy, sz + 0.115), 0.040, 0.042, 20, mi=0)
        W4S._add_kelvin_light(col, f"L_P26_SideSconcePool_{idx}", "AREA", (sx + 0.10, sy, sz), (-2.39, sy, sz - 0.10), energy=22.0, kelvin=2750.0, sx=0.28, sy=0.18, spread_deg=115.0, glossy=False, spec_fac=0.0)
    W4S._add_kelvin_light(col, "L_P26_SideWallWash", "AREA", (-1.15, 0.25, 2.08), (-2.38, 0.25, 1.72), energy=52.0, kelvin=2800.0, sx=2.60, sy=1.10, spread_deg=115.0, glossy=False, spec_fac=0.0)
    out.append(_bm_obj(col, "Env_P26_WallSconces", bm_sc, [m_brass, m_sconce]))

    # 4. Backlit Glass Museum Showcase Vitrines (flanking background in soft bokeh!)
    for idx, sx in enumerate((-0.96, 0.96)):
        bm_c, bm_gl = bmesh.new(), bmesh.new()
        _add_box(bm_c, (sx, 1.76, 0.56), (0.44, 0.44, 1.12), mi=0); _add_box(bm_c, (sx, 1.76, 1.135), (0.46, 0.46, 0.030), mi=1)
        _add_box(bm_c, (sx, 1.76, 1.175), (0.34, 0.34, 0.050), mi=2); _add_box(bm_c, (sx, 1.76, 1.90), (0.46, 0.46, 0.032), mi=1)
        for cx in (-0.21, 0.21):
            for cy in (-0.21, 0.21):
                _add_cyl(bm_c, (sx + cx, 1.76 + cy, 1.15), (sx + cx, 1.76 + cy, 1.89), 0.008, 0.008, 14, mi=1)
        _add_sculpted_claw_mount(bm_c, sx, 1.76, 1.20, 1.29, 0.022, n_claws=4, claw_angles_deg=(45, 135, 225, 315), mi_brass=1, mi_dark=1)
        bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0018, segments=1, affect="EDGES", clamp_overlap=True)
        out.append(_bm_obj(col, f"Env_P26_DisplayCase_{idx}", bm_c, [m_obs, m_brass, m_vel]))
        for loc, sz in (((sx, 1.55, 1.52), (0.41, 0.006, 0.72)), ((sx, 1.97, 1.52), (0.41, 0.006, 0.72)),
                        ((sx - 0.205, 1.76, 1.52), (0.006, 0.41, 0.72)), ((sx + 0.205, 1.76, 1.52), (0.006, 0.41, 0.72))):
            _add_box(bm_gl, loc, sz, mi=0)
        out.append(_bm_obj(col, f"Env_P26_DisplayGlass_{idx}", bm_gl, [m_glass], smooth=False))
        decoy = OPT._bm_finish(col, f"Env_P26_BokehGem_{idx}", OPT.build_diamond_bm(0.024, micro_bevel=False), [m_dia], smooth=False, loc=(sx, 1.76, 1.29))
        out.append(decoy); bokeh_gems.append(decoy)
        W4S._add_kelvin_light(col, f"L_P26_CaseSpot_{idx}", "AREA", (sx, 1.76, 1.86), (sx, 1.76, 1.22), energy=26.0, kelvin=2900.0, sx=0.24, sy=0.24, spread_deg=60.0, glossy=True)

    # 5. Turned Brass Stanchions + Catenary Crimson Velvet Ropes
    bm_st, bm_rp, st_ys = bmesh.new(), bmesh.new(), (-0.28, 0.72, 1.62)
    for sx in (-0.98, 0.98):
        for py in st_ys:
            _add_cyl(bm_st, (sx, py, 0.0), (sx, py, 0.024), 0.14, 0.12, 24, mi=0)
            _add_cyl(bm_st, (sx, py, 0.024), (sx, py, 0.92), 0.018, 0.016, 20, mi=0)
            bmesh.ops.create_uvsphere(bm_st, u_segments=18, v_segments=10, radius=0.030, matrix=Matrix.Translation((sx, py, 0.94)))
        for ya, yb in zip(st_ys, st_ys[1:]):
            pts = [Vector((sx, ya + (yb - ya) * (k / 16.0), 0.88 - 0.18 * math.sin(math.pi * k / 16.0))) for k in range(17)]
            for pa, pb in zip(pts, pts[1:]):
                _add_cyl(bm_rp, pa, pb, 0.014, 0.014, 14, mi=0)
    out.extend((_bm_obj(col, "Env_P26_Stanchions", bm_st, [m_brass]), _bm_obj(col, "Env_P26_VelvetRopes", bm_rp, [m_crim])))
    return out, bokeh_gems


def _build_hero_plinth_and_mounts(col: Any, C: Any, m_obs: Any, m_brass: Any, m_dark_b: Any, m_vel: Any) -> dict[str, Any]:
    """Sleek Nero Marquina marble pedestal + plush royal-navy velvet cushion + 100% consistent sculpted cathedral claw mounts."""
    zt = float(C.Z_VELVET_TOP)  # 1.525m (compact, sleek, ZERO hero torso occlusion!)
    bm_p = bmesh.new()
    # Sleek architectural marble shaft (0.18x0.26m instead of giant 0.30x0.38m tombstone!) + stepped brass plinth trims
    _add_box(bm_p, (0.0, 0.25, 0.5 * (C.Z_BENCH + (zt - 0.044))), (0.18, 0.26, (zt - 0.044) - C.Z_BENCH), mi=0)
    _add_box(bm_p, (0.0, 0.25, C.Z_BENCH + 0.012), (0.215, 0.295, 0.024), mi=1)
    _add_box(bm_p, (0.0, 0.25, zt - 0.042), (0.220, 0.310, 0.016), mi=1)
    _add_box(bm_p, (0.0, 0.25, zt - 0.028), (0.205, 0.295, 0.014), mi=2)
    # Plush bevelled dark royal-navy velvet museum cushion (soft chamfered pillow crown at zt=1.525!)
    _add_box(bm_p, (0.0, 0.25, zt - 0.012), (0.210, 0.300, 0.024), mi=3)
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.0045, segments=3, affect="EDGES", clamp_overlap=True)
    # Consistent sculpted 4-claw brushed-brass pedestal for Diamond #1 (claws at 45/135/225/315deg — strictly OFF +/-Y bullet ray!)
    _add_sculpted_claw_mount(bm_p, 0.0, C.Y_DIAMOND_1, zt - 0.001, C.DIAMOND1_POS[2], C.DIAMOND1_RAD, n_claws=4, claw_angles_deg=(45.0, 135.0, 225.0, 315.0), mi_brass=1, mi_dark=2)
    plinth = _bm_obj(col, "Prop_P26_VelvetPlinth", bm_p, [m_obs, m_brass, m_dark_b, m_vel])

    # Identical architectural sculpted 6-claw brushed-brass pedestal for Diamond #2 (0/58/122/180/238/302deg — ZERO +/-Y clip!)
    z_base_rel = (zt - 0.001) - C.DIAMOND2_POS[2]
    bm_b = bmesh.new()
    _add_sculpted_claw_mount(bm_b, 0.0, 0.0, z_base_rel, 0.0, C.DIAMOND2_RAD, n_claws=6, claw_angles_deg=(0.0, 58.0, 122.0, 180.0, 238.0, 302.0), mi_brass=0, mi_dark=1)
    bezel2 = _bm_obj(col, "Prop_P26_BrassBezel2", bm_b, [m_brass, m_dark_b], loc=C.DIAMOND2_POS)
    for fr in sorted(set(range(438, 466, 2)) | {1, 438, 454, 464, 520, C.TOTAL_FRAMES}):
        bezel2.location = Vector(C.diamond2_pos_at(float(fr))); bezel2.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(bezel2, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bezel2, [(438, 576), (973, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    # Smooth-beveled cathedral brass pedestal for cutaway (5 side/rear claws ONLY — omits front +X 0deg claw, ZERO flat chop!)
    bm_bc = bmesh.new()
    _add_sculpted_claw_mount(bm_bc, 0.0, 0.0, z_base_rel, 0.0, C.DIAMOND2_RAD, n_claws=5, claw_angles_deg=(58.0, 122.0, 180.0, 238.0, 302.0), mi_brass=0, mi_dark=1)
    bezel2_cut = _bm_obj(col, "Prop_P26_BrassBezel2_Cut", bm_bc, [m_brass, m_dark_b], loc=C.DIAMOND2_POS)
    SA.keyframe_visibility(bezel2_cut, [(577, 972)], total_frames=C.STACK_DROP_FRAME)

    anchor = bpy.data.objects.new("Prop_P26_PlinthAnchor", None); anchor.location = Vector((0.0, 0.28, zt + 0.02)); col.objects.link(anchor)
    return {"plinth": plinth, "bezel2": bezel2, "bezel2_cut": bezel2_cut, "plinth_top_anchor": anchor}


def build_p26_env_props_teardown(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Assemble S3-26 Lit Luxury Jewel Museum Gallery, Sculpted Claw Pedestals, Dispersive Diamonds, {111} Wedges & Shards."""
    tcol = col or scene.collection
    room = W4S.build_wave4_room_shell(
        scene, tcol, preset="diamond_vault", room_bounds=C.ROOM_BOUNDS, bench_z=C.Z_BENCH,
        bench_rgb=(0.018, 0.019, 0.025), wall_rgb=(0.095, 0.090, 0.102), floor_rgb=(0.042, 0.044, 0.052),
        hdri_name="studio_small_09", hdri_str=0.28, key_kelvin=3000.0, rim_kelvin=6800.0,
        key_w=24.0, rim_w=16.0, key_pos=(-0.95, -0.55, 2.35), rim_pos=(1.15, 1.35, 2.25), target_pos=(0.0, 0.25, 1.54), is_outdoor=False,
    )
    lights = _build_vault_spot_and_lights(tcol, C)
    ref_root = bpy.data.objects.new("Ref_P26_MaterialOrigin", None); ref_root.location = Vector((0.0, 0.25, C.Z_BENCH)); tcol.objects.link(ref_root)

    m_vel = _make_plush_velvet_mat("Mat_P26_RoyalVelvet", (0.0032, 0.0072, 0.024), (0.015, 0.032, 0.088), ref_root)
    m_crim = _make_plush_velvet_mat("Mat_P26_CrimsonVelvet", (0.14, 0.007, 0.014), (0.18, 0.035, 0.052), ref_root)
    m_obs = _make_nero_marble_mat("Mat_P26_NeroMarble", ref_root)
    m_stone = _make_gallery_stone_mat("Mat_P26_GalleryStone", ref_root)
    m_brass = W4SH.build_aniso_metal_mat("Mat_P26_BrushedBrass", (0.64, 0.45, 0.15), rough=0.20, aniso=0.55, ref_obj=ref_root)
    m_dark_b = W4SH.build_aniso_metal_mat("Mat_P26_AntiqueBrass", (0.28, 0.19, 0.065), rough=0.32, aniso=0.45, ref_obj=ref_root)
    m_glass = _make_case_glass_mat("Mat_P26_CaseGlass")
    m_sconce = _make_sconce_alabaster_mat("Mat_P26_SconceAlabaster")
    m_dia = OPT.build_p26_diamond_mat("Mat_P26_HeroDiamond", ref_obj=ref_root, abbe=34.0)
    m_cleave = OPT.build_p26_cleavage_facet_mat("Mat_P26_Cleavage111", ref_obj=ref_root)
    m_dust = OPT.build_p26_crystal_dust_mat("Mat_P26_CrystalDust", ref_obj=ref_root)

    bg_objs, bokeh_gems = _build_lit_museum_gallery_and_bokeh(tcol, C, m_obs, m_stone, m_brass, m_vel, m_crim, m_glass, m_dia, m_sconce)
    plinth_res = _build_hero_plinth_and_mounts(tcol, C, m_obs, m_brass, m_dark_b, m_vel)

    # Hero Diamonds (internal non-emissive crack strictly hidden until exact contact f=132+ — NEVER milky at f=128!)
    d1, d1_cl = OPT.build_hero_diamond_with_crack(tcol, "Prop_P26_Diamond1", C.DIAMOND1_RAD, m_dia, m_cleave, C.DIAMOND1_POS)
    SA.keyframe_visibility(d1, [(1, 145), (398, 576), (973, 984)], total_frames=C.STACK_DROP_FRAME)
    SA.keyframe_visibility(d1_cl, [(132, 145)], total_frames=C.STACK_DROP_FRAME)

    d2, d2_cl = OPT.build_hero_diamond_with_crack(tcol, "Prop_P26_Diamond2", C.DIAMOND2_RAD, m_dia, m_cleave, C.DIAMOND2_POS)
    for fr in sorted(set(range(438, 466, 2)) | {1, 438, 454, 464, 520, 973, 1000}):
        d2.location = Vector(C.diamond2_pos_at(float(fr))); d2.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(d2, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(d2, [(438, 576), (973, 1000)], total_frames=C.STACK_DROP_FRAME)
    SA.keyframe_visibility(d2_cl, [(998, 1000)], total_frames=C.STACK_DROP_FRAME)

    cutaway_objs = OPT.build_p26_cleavage_cutaway(tcol, C, m_dia, m_cleave)
    rw_shards = OPT.build_rewind_octahedral_shards(tcol, C, m_dia)
    zt = float(C.Z_VELVET_TOP)
    sh1 = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_D1Shard", C.DIAMOND1_POS, 38, mat=m_dia, f_impact=146, f_end=367, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=0.92, size_range=(0.0038, 0.0130), seed=261)
    gl1 = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_D1Dust", C.DIAMOND1_POS, 20, mat=m_dust, f_impact=146, f_end=367, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=1.08, size_range=(0.0016, 0.0042), speed_range=(0.35, 1.45), seed=262)
    cut_d1 = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_CutD1Chip", C.DIAMOND1_POS, 18, mat=m_dia, f_impact=606, f_end=762, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=0.80, size_range=(0.0030, 0.0095), seed=263)
    cut_d2_en = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_CutD2Entry", C.ray_pt(C.Y_D2_FRONT), 10, mat=m_dia, f_impact=768, f_end=972, vel_dir=(0.0, -0.82, 0.55), z_plinth=zt, spread=0.75, size_range=(0.0018, 0.0052), speed_range=(0.22, 0.72), seed=267)
    cut_d2_ex = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_CutD2Exit", C.ray_pt(C.Y_D2_BACK), 18, mat=m_dia, f_impact=885, f_end=972, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=0.88, size_range=(0.0024, 0.0072), speed_range=(0.28, 1.05), seed=268)
    cl_d1 = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_ClimaxD1", C.DIAMOND1_POS, 30, mat=m_dia, f_impact=985, f_end=C.STACK_DROP_FRAME, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=0.88, size_range=(0.0042, 0.0145), seed=264)
    cl_d2 = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_ClimaxD2", C.DIAMOND2_POS, 48, mat=m_dia, f_impact=1001, f_end=C.STACK_DROP_FRAME, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=0.98, size_range=(0.0052, 0.0175), seed=265)
    cl_gl = OPT.build_octahedral_crystal_burst(tcol, "VFX_P26_ClimaxDust", C.DIAMOND2_POS, 28, mat=m_dust, f_impact=1001, f_end=C.STACK_DROP_FRAME, vel_dir=C.ACT1_MUZZLE_DIR, z_plinth=zt, spread=1.12, size_range=(0.0020, 0.0050), speed_range=(0.30, 1.35), seed=266)

    all_diamond_objs = [d1, d1_cl, d2, d2_cl, *bokeh_gems, *cutaway_objs, *rw_shards, *sh1, *gl1, *cut_d1, *cut_d2_en, *cut_d2_ex, *cl_d1, *cl_d2, *cl_gl]
    sparkles = OPT.build_p26_sparkle_softboxes(tcol, C, all_diamond_objs)

    return {
        "room": room, "lights": lights, "sparkles": sparkles, "bg_objs": bg_objs,
        "plinth": plinth_res["plinth"], "bezel2": plinth_res["bezel2"], "bezel2_cut": plinth_res["bezel2_cut"],
        "keep_props": [plinth_res["plinth_top_anchor"]], "diamonds": [d1, d2], "cutaway": cutaway_objs,
        "m_dia": m_dia, "ll_diamond": sparkles["collection"],
        "debris_count": len(sh1) + len(gl1) + len(rw_shards) + len(cut_d1) + len(cut_d2_en) + len(cut_d2_ex) + len(cl_d1) + len(cl_d2) + len(cl_gl),
    }
