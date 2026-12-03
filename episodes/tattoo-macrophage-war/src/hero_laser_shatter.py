"""
hero_laser_shatter.py — Clinical Picosecond Laser Handpiece, 3-Layer 1064 nm Beam & Voronoi Shatter
Episode: `tattoo-macrophage-war` (Stage 2, X = +40 m, Blender 5.3.0 Cycles AgX, <= 325 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as sa, studio_physics as phys, studio_vfx as vfx, tmw_contract as C  # noqa: E402
from hero_macrophages import _bm_obj, _fin, _key_mat_val, _key_xform, _unit_dirs  # noqa: E402


def _lathe_bmesh(profile: Sequence[tuple[float, float]], segs: int = 40, cap_bot: bool = True, cap_top: bool = True) -> Any:
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs), z)) for k in range(segs)] for z, r in profile]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
    if cap_bot and profile[0][1] > 1e-6:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and profile[-1][1] > 1e-6:
        bm.faces.new(rings[-1])
    return bm


def _fallback_cyan_led_mat() -> Any:
    mat = bpy.data.materials.new("TMW_LaserStatusCyan_FB"); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Emission Color"].default_value = (0.04, 0.78, 0.96, 1.0), (0.08, 0.90, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value, bsdf.inputs["Roughness"].default_value = 6.5, 0.14
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _fallback_sapphire_mat() -> Any:
    mat = bpy.data.materials.new("TMW_LaserSapphireLens_FB"); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.72, 0.88, 1.0, 1.0), 0.03, 1.77
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_standoff_prongs(root: Any, mat_steel: Any, col: Any) -> Any:
    """Build 2 slender surgical stainless standoff spacer prongs flanking the beam exit."""
    bm, segs = bmesh.new(), 14
    for sx in (-1.0, 1.0):
        pts = [
            (sx * 0.0132, 0.0, -0.030, 0.0020), (sx * 0.0148, 0.0, -0.036, 0.0016),
            (sx * 0.0160, 0.0, -0.048, 0.0013), (sx * 0.0164, 0.0, -0.059, 0.0012),
            (sx * 0.0156, 0.0, -0.063, 0.0014), (sx * 0.0146, 0.0, -0.064, 0.0005),
        ]
        rings = [[bm.verts.new((x0 + rad * math.cos(math.tau * k / segs), y0 + rad * math.sin(math.tau * k / segs), z0)) for k in range(segs)] for x0, y0, z0, rad in pts]
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(segs):
                bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    prongs = _bm_obj("TMW_LaserStandoffProngs", bm, [mat_steel], col, smooth=True, shadow=True)
    prongs.parent = root
    return prongs


def _build_clinical_laser_handpiece(col: Any, mats: dict[str, Any]) -> Any:
    """Precision-machined dermatology picosecond laser handpiece at `C.LASER_NOZZLE_POS` (tip Z=-0.055)."""
    root = bpy.data.objects.new("TMW_LaserNozzleRoot", None); col.objects.link(root)
    body_mat, steel_mat = mats["laser_nozzle_body"], mats["needle_steel"]
    cyan_mat = mats.get("laser_status_cyan") or _fallback_cyan_led_mat()
    lens_mat = mats.get("pen_cartridge_clear") or _fallback_sapphire_mat()

    # 1. Stepped ergonomic matte titanium-white upper housing (40-seg smooth lathe + micro-chamfers)
    body_prof = [
        (-0.020, 0.0160), (-0.019, 0.0182), (-0.012, 0.0192), (-0.010, 0.0218), (0.018, 0.0226),
        (0.021, 0.0252), (0.024, 0.0256), (0.058, 0.0252), (0.062, 0.0234), (0.092, 0.0214), (0.095, 0.0196),
    ]
    _bm_obj("TMW_LaserHandpieceBody", _lathe_bmesh(body_prof, 40), [body_mat], col, smooth=True, shadow=True).parent = root

    # 2. Surgical stainless stepped nozzle cone + recessed aperture lip + 4 cooling fin rings
    tip_prof = [
        (-0.051, 0.0068), (-0.055, 0.0068), (-0.055, 0.0086), (-0.0535, 0.0098),
        (-0.044, 0.0122), (-0.034, 0.0138), (-0.032, 0.0156), (-0.025, 0.0160), (-0.024, 0.0148),
    ]
    _bm_obj("TMW_LaserNozzleTip", _lathe_bmesh(tip_prof, 40, cap_bot=False, cap_top=True), [steel_mat], col, smooth=True, shadow=True).parent = root

    fin_bm = bmesh.new()
    for zf in (-0.005, 0.002, 0.009, 0.016):
        f_prof = [(zf - 0.0018, 0.0222), (zf - 0.0014, 0.0242), (zf + 0.0014, 0.0242), (zf + 0.0018, 0.0222)]
        rings = [[fin_bm.verts.new((r * math.cos(math.tau * k / 40), r * math.sin(math.tau * k / 40), z)) for k in range(40)] for z, r in f_prof]
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(40):
                fin_bm.faces.new((r0[k], r0[(k + 1) % 40], r1[(k + 1) % 40], r1[k]))
    _bm_obj("TMW_LaserCoolingFins", fin_bm, [steel_mat], col, smooth=True, shadow=True).parent = root

    # 3. Glowing clinical cyan LED status ring encircling lower collar
    led_prof = [(-0.0245, 0.0162), (-0.0238, 0.0176), (-0.0204, 0.0176), (-0.0198, 0.0162)]
    _bm_obj("TMW_LaserStatusRing", _lathe_bmesh(led_prof, 40, cap_bot=False, cap_top=False), [cyan_mat], col, smooth=True, shadow=False).parent = root

    # 4. Recessed convex sapphire optical focusing lens (visible_shadow=False)
    lens_prof = [(-0.0532, 0.0004), (-0.0530, 0.0028), (-0.0522, 0.0052), (-0.0510, 0.0067), (-0.0496, 0.0067), (-0.0496, 0.0004)]
    _bm_obj("TMW_LaserSapphireLens", _lathe_bmesh(lens_prof, 32), [lens_mat], col, smooth=True, shadow=False).parent = root

    # 5. Twin surgical stainless standoff spacer prongs + recoil at EV["laser_fire"] = 1338
    _build_standoff_prongs(root, steel_mat, col)
    base_pos, f_fire = Vector(C.LASER_NOZZLE_POS), float(C.EV["laser_fire"])
    root.location = base_pos
    for fi in sorted(set(range(1201, 1531, 12)) | {1201, 1337, 1338, 1341, 1346, 1354, 1368, 1530}):
        _key_xform(root, fi, base_pos + Vector((0.0, 0.0, 0.0034 * sa.recoil_impulse(fi - f_fire, peak_frame=3.0, settle_frames=20.0, back_overshoot=0.14))))
    _fin((root, *root.children_recursive), [(1201, 1530)], ("location",))
    return root


def _build_3layer_laser_beam(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """3-layer concentric stripe-free 1064 nm beam from handpiece tip (Z=0.315) to HERO_INK_POS."""
    p_start, p_end = (40.0, 0.0, 0.315), C.HERO_INK_POS
    sheath_mat = mats["laser_beam_1064"]
    core_mat, halo_mat = mats.get("laser_core_white") or sheath_mat, mats.get("laser_halo_ruby") or sheath_mat
    caustic_mat = mats.get("laser_caustic_spot")

    core = vfx.build_straight_optical_ray("TMW_LaserBeamCore", p_start, p_end, radius_m=0.0018, mat=core_mat, collection=col)
    sheath = vfx.build_straight_optical_ray("TMW_LaserBeamSheath", p_start, p_end, radius_m=0.0046, mat=sheath_mat, collection=col)
    halo = vfx.build_straight_optical_ray("TMW_LaserBeamHalo", p_start, p_end, radius_m=0.0125, mat=halo_mat, collection=col)

    beam_len = float((Vector(p_end) - Vector(p_start)).length)
    b_kfs = sorted(set(range(1218, 1371, 2)) | {1, 1219, 1220, 1337, 1338, 1348, 1354, 1366, 1368, 1370, 1800})
    strength_pairs = [(fi, 18.0 * C.laser_pulse_intensity_at(fi)) for fi in b_kfs]

    seen_mats: set[int] = set()
    for m in (core_mat, sheath_mat, halo_mat, caustic_mat):
        if m is not None and id(m) not in seen_mats:
            seen_mats.add(id(m))
            _key_mat_val(m, "Laser_Strength", strength_pairs)

    for fi in b_kfs:
        amp = sa.clamp(C.laser_pulse_intensity_at(fi), 0.0, 1.0)
        rc, rs, rh = sa.lerp(0.35, 1.15, amp), sa.lerp(0.30, 1.12, amp), sa.lerp(0.26, 1.24, amp)
        _key_xform(core, fi, sc=(rc, rc, beam_len))
        _key_xform(sheath, fi, sc=(rs, rs, beam_len))
        _key_xform(halo, fi, sc=(rh, rh, beam_len))
    _fin((core, sheath, halo), [(1220, 1368)], ("scale",))
    return core, sheath, halo


def _make_smooth_speck(name: str, pos: Vector, rad: float, mat: Any, col: Any, seed: int) -> Any:
    bm, rng = bmesh.new(), random.Random(seed)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
    bmesh.ops.scale(bm, vec=(rng.uniform(0.84, 1.22), rng.uniform(0.80, 1.16), rng.uniform(0.82, 1.18)), verts=bm.verts[:])
    obj = _bm_obj(name, bm, [mat], col, smooth=True, shadow=False)
    obj.location = pos
    return obj


def _build_torus(name: str, mat: Any, col: Any, r_min: float = 0.052) -> Any:
    bm, maj_s, min_s = bmesh.new(), 48, 14
    rings = [[bm.verts.new(((1.0 + r_min * math.cos(math.tau * j / min_s)) * math.cos(math.tau * i / maj_s),
                            (1.0 + r_min * math.cos(math.tau * j / min_s)) * math.sin(math.tau * i / maj_s),
                            r_min * math.sin(math.tau * j / min_s))) for j in range(min_s)] for i in range(maj_s)]
    for i in range(maj_s):
        for j in range(min_s):
            bm.faces.new((rings[i][j], rings[(i + 1) % maj_s][j], rings[(i + 1) % maj_s][(j + 1) % min_s], rings[i][(j + 1) % min_s]))
    return _bm_obj(name, bm, [mat], col, smooth=True, shadow=False)


def _animate_fragment_cloud(objs: Sequence[Any], rng: random.Random, f_shat: int, hero_c: Vector, burst_range: tuple[float, float], end_scale: float) -> None:
    lv0, lv1 = Vector(C.LYMPH_VESSEL_START), Vector(C.LYMPH_VESSEL_END)
    s_kfs = sorted(set(range(f_shat, f_shat + 48, 3)) | set(range(f_shat + 48, 1717, 6)) | {f_shat, f_shat + 1, 1530, 1531, 1605, 1716})
    for idx, sh in enumerate(objs):
        p0, dv = sh.location.copy(), sh.location - hero_c
        dir_v = dv.normalized() if dv.length > 1e-5 else _unit_dirs(1, 500 + idx)[0]
        burst_d, swirl = rng.uniform(burst_range[0], burst_range[1]), Vector((rng.uniform(-0.011, 0.011), rng.uniform(-0.008, 0.008), rng.uniform(-0.010, 0.012)))
        om, stagger, lu_off = tuple(rng.uniform(-14.0, 14.0) for _ in range(3)), rng.uniform(0.0, 0.24), rng.uniform(-0.08, 0.14)
        m2_off, p_end = Vector((rng.uniform(-0.018, 0.018), rng.uniform(-0.012, 0.012), rng.uniform(-0.016, 0.016))), p0 + dir_v * burst_d + swirl
        sh.rotation_mode = "XYZ"
        for fi in s_kfs:
            prog = C.shatter_progress_at(fi)
            if fi <= 1530:
                e = sa.clamp(prog / 0.70, 0.0, 1.0)
                pos, sc, rmul = p0 + dir_v * (burst_d * e) + swirl * (e * e), sa.lerp(1.0, 0.72, e), e
            else:
                se = sa.smootherstep(stagger, 1.0, sa.clamp((prog - 0.70) / 0.30, 0.0, 1.0))
                vp = lv0.lerp(lv1, sa.clamp((fi - 1605.0) / 111.0 + lu_off, 0.0, 1.0)) + m2_off * 0.45
                tgt = (Vector(C.macrophage_m2_pos_at(fi)) + m2_off * sa.lerp(1.0, 0.55, se)).lerp(vp, sa.smoothstep(1600.0, 1716.0, float(fi)) * 0.58)
                pos, sc, rmul = p_end.lerp(tgt, se), sa.lerp(0.72, end_scale, se), 1.0 + 0.55 * se
            _key_xform(sh, fi, pos, Euler((om[0] * rmul, om[1] * rmul, om[2] * rmul), "XYZ"), (sc, sc, sc))
        _fin((sh,), [(f_shat, 1716)], ("location", "rotation_euler", "scale"))


def _build_shatter_dust_and_shockwaves(col: Any, mats: dict[str, Any], hero_boulder: Any) -> tuple[list[Any], list[Any], Any, Any]:
    """36 Voronoi beveled shards + 32 micro-dust specks + double concentric photoacoustic shockwaves."""
    ink_mat, rng = mats["tattoo_ink_boulder"], random.Random(42)
    f_shat, hero_c = C.EV["ink_shatter"], Vector(C.HERO_INK_POS)
    prev_hv = hero_boulder.hide_viewport
    hero_boulder.hide_viewport = False
    bpy.context.view_layer.update()
    shards = phys.shatter_mesh_voronoi(hero_boulder, shard_count=36, bevel_width=0.0007, inner_material=ink_mat, seed=42, collection=col)
    hero_boulder.hide_viewport = prev_hv
    for sh in shards:
        if sh.data and len(sh.data.polygons):
            sh.data.polygons.foreach_set("use_smooth", [True] * len(sh.data.polygons))
    while len(shards) < 36:
        d = _unit_dirs(1, 200 + len(shards))[0]
        shards.append(_make_smooth_speck(f"TMW_InkShard_Extra_{len(shards):02d}", hero_c + d * rng.uniform(0.006, 0.025), rng.uniform(0.0036, 0.0064), ink_mat, col, 300 + len(shards)))
    _animate_fragment_cloud(shards, rng, f_shat, hero_c, (0.016, 0.095), end_scale=0.40)

    dust_specks = [
        _make_smooth_speck(f"TMW_InkDustSpeck_{i:02d}", hero_c + d * rng.uniform(0.004, 0.028), rng.uniform(0.0016, 0.0032), ink_mat, col, 700 + i)
        for i, d in enumerate(_unit_dirs(32, 707))
    ]
    _animate_fragment_cloud(dust_specks, random.Random(707), f_shat, hero_c, (0.032, 0.128), end_scale=0.34)

    # Double concentric photoacoustic shockwave rings (Outer delayed by 4 frames, total 1348..1402)
    shock_in_mat = mats["shockwave_ring"]
    shock_out_mat = shock_in_mat.copy() if shock_in_mat is not None else None
    if shock_out_mat is not None:
        shock_out_mat.name = "TMW_ShockwaveRing_Outer_Mat"
    ring_in = _build_torus("TMW_ShockwaveRing_Inner", shock_in_mat, col, r_min=0.056)
    ring_out = _build_torus("TMW_ShockwaveRing_Outer", shock_out_mat or shock_in_mat, col, r_min=0.042)
    ring_in.location, ring_in.rotation_euler = hero_c, Euler((math.radians(74.0), math.radians(8.0), 0.0), "XYZ")
    ring_out.location, ring_out.rotation_euler = hero_c, Euler((math.radians(70.0), math.radians(-6.0), 0.0), "XYZ")

    for ring, mat, f0, f1, r_max, peak_s in (
        (ring_in, shock_in_mat, f_shat, f_shat + 50, 0.148, 13.0),
        (ring_out, shock_out_mat, f_shat + 4, f_shat + 54, 0.188, 10.5),
    ):
        dur, s_pairs = float(f1 - f0), [(f0 - 1, 0.0)]
        for fi in sorted(set(range(f0, f1 + 1, 2)) | {f0, f0 + 4, f1}):
            u = sa.clamp((fi - float(f0)) / dur, 0.0, 1.0)
            rad = sa.lerp(0.010, r_max, 1.0 - ((1.0 - u) ** 2.2))
            _key_xform(ring, fi, sc=(rad, rad, rad * sa.lerp(1.18, 0.42, u)))
            s_pairs.append((fi, peak_s * (1.0 - sa.smootherstep(0.06, 1.0, u))))
        _key_mat_val(mat, "Shock_Strength", s_pairs)
        _fin((ring,), [(f0, f1)], ("scale",))
    return shards, dust_specks, ring_in, ring_out


def build_laser_and_shatter(col: Any, mats: dict[str, Any], hero_boulder: Any, local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build clinical picosecond laser handpiece, 3-layer 1064 nm beam, Voronoi shatter & double shockwaves."""
    nozzle = _build_clinical_laser_handpiece(col, mats)
    core, sheath, halo = _build_3layer_laser_beam(col, mats)
    shards, dust_specks, ring_in, ring_out = _build_shatter_dust_and_shockwaves(col, mats, hero_boulder)
    if isinstance(local_roots, dict):
        for k, v in (("laser_nozzle", nozzle), ("laser_beam", core), ("shockwave_ring", ring_in)):
            local_roots.setdefault(k, v)
    return {
        "laser_nozzle_root": nozzle, "laser_beam_core": core, "laser_beam_sheath": sheath,
        "laser_beam_halo": halo, "ink_shards": shards, "ink_dust_specks": dust_specks,
        "shockwave_ring": ring_in, "shockwave_ring_inner": ring_in, "shockwave_ring_outer": ring_out,
    }
