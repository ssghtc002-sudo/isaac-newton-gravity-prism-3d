"""p25_env_materials.py — S3-25 Sunlit Backyard Range, Pale-Pine Cradles, Rotated Botanical Rind & Deep Ruby Flesh (<= 305L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_wave4_sets as W4S  # noqa: E402
import studio_wave4_shaders as W4SH  # noqa: E402


def _new_principled(
    name: str, rgb: Sequence[float], *, rough: float = 0.5, coat: float = 0.0, coat_r: float = 0.1,
    sss: float = 0.0, sss_sc: float = 0.008, sss_rad: tuple[float, float, float] = (1.0, 0.2, 0.15),
    bump_sc: float = 0.0, bump_str: float = 0.15, ref_obj: Any = None,
) -> Any:
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(
        bsdf,
        **{
            "Base Color": (*rgb[:3], 1.0), "Metallic": 0.0, "Roughness": float(rough),
            "Diffuse Roughness": min(0.88, max(0.32, float(rough) + 0.15)),
            "Coat Weight": float(coat), "Coat Roughness": float(coat_r),
            "Subsurface Weight": float(sss), "Subsurface Scale": float(sss_sc), "Subsurface Radius": sss_rad,
        },
    )
    if bump_sc > 0.0:
        nt.links.new(W4SH._bump(nt, W4SH._noise(nt, vec, bump_sc, 5.5, 0.62), bump_str, 0.0008), bsdf.inputs["Normal"])
    return mat


def _clamp_pbr_roughness(mat: Any, r_lo: float, r_hi: float, *, spec: float = 0.24, diff_r: float = 0.84) -> Any:
    """Force matte rough-sawn roughness range [r_lo, r_hi] and zero glossy plastic glare on PBR materials."""
    if mat is None or not getattr(mat, "node_tree", None):
        return mat
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat
    rg = bsdf.inputs["Roughness"]
    if rg.is_linked:
        src = rg.links[0].from_socket
        nt.links.remove(rg.links[0])
        nt.links.new(W4SH._mr(nt, src, 0.0, 1.0, float(r_lo), float(r_hi), smooth=True), rg)
    else:
        rg.default_value = 0.5 * (float(r_lo) + float(r_hi))
    W4SH._set(bsdf, **{"Coat Weight": 0.0, "Specular IOR Level": float(spec), "Diffuse Roughness": float(diff_r)})
    return mat


def _upgrade_sunlit_sky_world(world: Any, *, strength: float = 1.18, rot_z_deg: float = 152.0) -> None:
    """Rotate sunlit partly-cloudy sky behind +Y hero & guard lower hemisphere (z<0.015) against puresky black void."""
    if world is None or not getattr(world, "node_tree", None):
        return
    nt = world.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    mp = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    if out is None or bg is None:
        return
    bg.inputs["Strength"].default_value = float(strength)
    if mp is not None:
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(float(rot_z_deg)))
    sep, bg_h, mx = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader")
    bg_h.inputs["Color"].default_value, bg_h.inputs["Strength"].default_value = (0.42, 0.62, 0.86, 1.0), float(strength) * 0.92
    mr = W4SH._mr(nt, sep.outputs["Z"], -0.025, 0.022, 1.0, 0.0, smooth=True)
    for a, b in (
        (tc.outputs["Generated"], sep.inputs["Vector"]),
        (mr, mx.inputs["Fac"]),
        (bg.outputs["Background"], mx.inputs[1]),
        (bg_h.outputs["Background"], mx.inputs[2]),
        (mx.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)


def build_rind_color_nodes(nt: Any, vec: Any) -> tuple[Any, Any, Any, Any]:
    """Shared local-space variegated dark-green rind network with UV pole rotated OFF bore axis (ZERO beach-ball starburst!)."""
    mp = nt.nodes.new("ShaderNodeMapping")
    # Rotate stripe pole 38 deg pitch + 46 deg yaw off Y bore axis so front face displays lush organic sweeping stripes!
    mp.inputs["Rotation"].default_value = (math.radians(38.0), math.radians(14.0), math.radians(46.0))
    nt.links.new(vec, mp.inputs["Vector"])
    rvec = mp.outputs["Vector"]

    sep_r = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(rvec, sep_r.inputs["Vector"])
    nt.links.new(vec, sep_o.inputs["Vector"])

    n_warp = W4SH._noise(nt, vec, 9.5, 5.0, 0.64)
    n_jagg = W4SH._noise(nt, vec, 26.0, 6.0, 0.68)
    n_mott = W4SH._noise(nt, vec, 54.0, 6.0, 0.64)
    n_dimp = W4SH._noise(nt, vec, 105.0, 5.0, 0.58)

    # Organic variegated stripes around rotated pole + natural pole-tip damping so no pinched pinwheel anywhere
    ang = W4SH._math(nt, "ARCTAN2", sep_r.outputs["Z"], sep_r.outputs["X"])
    ang_w = W4SH._math(nt, "ADD", W4SH._math(nt, "MULTIPLY", ang, 5.0), W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, n_warp, 0.2, 0.8, -1.0, 1.0), 1.85))
    ang_w2 = W4SH._math(nt, "ADD", ang_w, W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, n_jagg, 0.2, 0.8, -1.0, 1.0), 0.92))
    wave = W4SH._mr(nt, W4SH._math(nt, "SINE", ang_w2), -1.0, 1.0, 0.0, 1.0)
    # Soften stripe pinch near rotated pole (|rvec.y| > 0.085)
    pole_fade = W4SH._mr(nt, W4SH._math(nt, "ABSOLUTE", sep_r.outputs["Y"]), 0.080, 0.118, 1.0, 0.25, smooth=True)
    stripe_raw = W4SH._mr(nt, W4SH._mix_flt(nt, 0.26, wave, n_jagg), 0.36, 0.64, 0.0, 1.0, smooth=True)
    stripe = W4SH._math(nt, "MULTIPLY", stripe_raw, pole_fade, clamp=True)

    # Rich ripe Crimson Sweet botanical palette (deep forest green + mottled sage stripes — ZERO pastel mint!)
    dark_g = W4SH._mix_rgb(nt, n_mott, (0.009, 0.056, 0.010), (0.022, 0.106, 0.019))
    light_g = W4SH._mix_rgb(nt, n_mott, (0.056, 0.148, 0.026), (0.095, 0.205, 0.042))
    rind_col = W4SH._mix_rgb(nt, stripe, dark_g, light_g)
    # Subtle natural warm field-spot on underside (-Z)
    gspot = W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, sep_o.outputs["Z"], -0.106, -0.078, 0.36, 0.0, smooth=True), n_warp, clamp=True)
    col_final = W4SH._mix_rgb(nt, gspot, rind_col, (0.24, 0.26, 0.10))
    return col_final, n_mott, n_warp, n_dimp


def _build_botanical_rind_mat(name: str) -> Any:
    """Photoreal dark-green variegated striped watermelon rind with rotated UV pole (ZERO 12-wedge starburst!)."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj=None)
    rind_col, n_mott, n_warp, n_dimp = build_rind_color_nodes(nt, vec)
    col_ao, _ = W4SH._ao_mul(nt, rind_col, dist=0.018, ao_lo=0.50)

    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_mott, 0.18, 0.82, 0.30, 0.45), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._mr(nt, n_warp, 0.20, 0.80, 0.12, 0.24), bsdf.inputs["Coat Roughness"])
    nt.links.new(W4SH._bump(nt, W4SH._mix_flt(nt, 0.45, n_dimp, n_mott), 0.15, 0.00050), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(
        bsdf,
        **{
            "Metallic": 0.0, "IOR": 1.44, "Diffuse Roughness": 0.38, "Specular IOR Level": 0.44,
            "Subsurface Weight": 0.07, "Subsurface Scale": 0.003, "Subsurface Radius": (0.28, 0.82, 0.20),
            "Coat Weight": 0.34, "Coat IOR": 1.44,
        },
    )
    return mat


def _build_ruby_flesh_mat(name: str, *, deep_cav: bool = False) -> Any:
    """Deep rich wet ruby-crimson fibrous SSS watermelon flesh (#6B0A10, Coat 0.82, Rough 0.12 — ZERO pastel salmon foam!)."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj=None)
    n_fib = W4SH._noise(nt, vec, 58.0, 6.0, 0.68)
    v_cell = W4SH._voronoi(nt, vec, 780.0).outputs["Distance"]  # Crisp ~1.2mm sugar crystal micro-grain (ZERO 4mm golf balls!)
    n_mac = W4SH._noise(nt, vec, 22.0, 5.0, 0.58)
    pat = W4SH._mix_flt(nt, 0.38, v_cell, n_fib)

    # Exact linear #6B0A10 ruby-crimson (0.085..0.148 R, ultra-deep crimson lumen 0.030..0.066 R)
    c0, c1 = ((0.030, 0.0008, 0.0014), (0.066, 0.0016, 0.0028)) if deep_cav else ((0.085, 0.0020, 0.0036), (0.148, 0.0032, 0.0055))
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.40, n_mac, pat), c0, c1), dist=0.022 if deep_cav else 0.015, ao_lo=0.34 if deep_cav else 0.48)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_fib, 0.20, 0.80, 0.08 if deep_cav else 0.12, 0.14 if deep_cav else 0.21), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._mr(nt, v_cell, 0.10, 0.85, 0.03 if deep_cav else 0.05, 0.06 if deep_cav else 0.10), bsdf.inputs["Coat Roughness"])
    nt.links.new(W4SH._bump(nt, pat, 0.34 if deep_cav else 0.26, 0.00048), bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(W4SH._bump(nt, n_mac, 0.08, 0.00035), bsdf.inputs["Coat Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(
        bsdf,
        **{
            "Metallic": 0.0, "IOR": 1.34, "Diffuse Roughness": 0.32, "Specular IOR Level": 0.46,
            "Subsurface Weight": 0.16 if deep_cav else 0.28, "Subsurface Scale": 0.005 if deep_cav else 0.0065,
            "Subsurface Radius": (0.95, 0.035, 0.030), "Subsurface IOR": 1.34, "Subsurface Anisotropy": 0.62,
            "Coat Weight": 0.96 if deep_cav else 0.82, "Coat IOR": 1.34,
        },
    )
    return mat


def _build_ruby_juice_mat(name: str) -> Any:
    """Glistening translucent Beer-Lambert deep crimson juice liquid for radial spray droplets."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj=None)
    W4SH._set(
        bsdf,
        **{
            "Base Color": (0.72, 0.025, 0.028, 1.0), "Metallic": 0.0, "IOR": 1.333,
            "Transmission Weight": 0.92, "Roughness": 0.022, "Specular IOR Level": 0.60,
            "Coat Weight": 0.45, "Coat Roughness": 0.014,
        },
    )
    nt.links.new(W4SH._bump(nt, W4SH._noise(nt, vec, 48.0, 4.0, 0.52), 0.04, 0.00025), bsdf.inputs["Normal"])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.38, 0.005, 0.008, 1.0), 28.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    W4SH._shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.78, 0.12, 0.12), max_trans_depth=6)
    return mat


def _build_fine_aerosol_mat(name: str) -> Any:
    """Ultra-delicate translucent crimson hydraulic spray mist (alpha<=0.12, feathered edges, ZERO solid blobs!)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, tc, ns, geo, vdt, bsdf, tr, mx1, lp, mx2 = (
        n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry",
            "ShaderNodeVectorMath", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent",
            "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader",
        )
    )
    vdt.operation = "DOT_PRODUCT"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 16.0, 5.0, 0.66
    W4SH._set(bsdf, **{"Base Color": (0.20, 0.006, 0.009, 1.0), "Roughness": 0.64, "Subsurface Weight": 0.15, "Emission Strength": 0.0})
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (geo.outputs["Normal"], vdt.inputs[0]), (geo.outputs["Incoming"], vdt.inputs[1])):
        nt.links.new(a, b)
    edge = W4SH._math(nt, "POWER", W4SH._math(nt, "MAXIMUM", W4SH._math(nt, "ABSOLUTE", vdt.outputs["Value"], clamp=True), 1e-4), 2.8, clamp=True)
    fac = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "MULTIPLY", edge, W4SH._mr(nt, ns.outputs["Fac"], 0.46, 0.84, 0.0, 1.0, smooth=True), clamp=True), 0.12, clamp=True)
    for a, b in (
        (fac, mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bsdf.outputs["BSDF"], mx1.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def build_p25_materials() -> dict[str, Any]:
    """Build complete botanical & hydraulic material suite for S3-25 Watermelons."""
    return {
        "rind": _build_botanical_rind_mat("Mat_P25_MelonRind"),
        "pith": _new_principled("Mat_P25_MelonPith", (0.34, 0.39, 0.24), rough=0.56, coat=0.16, coat_r=0.22, sss=0.15, sss_sc=0.005, sss_rad=(0.55, 0.72, 0.32), bump_sc=110.0, bump_str=0.16),
        "flesh": _build_ruby_flesh_mat("Mat_P25_MelonFlesh", deep_cav=False),
        "cav": _build_ruby_flesh_mat("Mat_P25_CavFlesh", deep_cav=True),
        "seed": _new_principled("Mat_P25_MelonSeed", (0.014, 0.009, 0.007), rough=0.14, coat=0.72, coat_r=0.05),
        "stem": _new_principled("Mat_P25_MelonStem", (0.13, 0.11, 0.048), rough=0.82, bump_sc=72.0, bump_str=0.30),
        "juice": _build_ruby_juice_mat("Mat_P25_RubyJuice"),
        "aerosol": _build_fine_aerosol_mat("Mat_P25_FineAerosol"),
    }


def build_p25_range_env(scene: Any, env_col: Any, C: Any) -> dict[str, Any]:
    """Build sunlit backyard range, matte timber bench, distinct pale-pine chock cradles & open HDRI sky behind fence."""
    # Delete any legacy Play-Doh sphere-cluster trees so clean photoreal HDRI sky & horizon shine behind cedar fence!
    for bad_nm in ("Env_P25_TreeRow", "Env_P25_OrganicFoliage"):
        if (old := bpy.data.objects.get(bad_nm)) is not None:
            bpy.data.objects.remove(old, do_unlink=True)

    env = W4S.build_wave4_room_shell(
        scene, env_col, preset="melon_range",
        room_bounds=(C.ROOM_X_MIN, C.ROOM_X_MAX, C.ROOM_Y_MIN, C.ROOM_Y_MAX, C.ROOM_Z_MIN, C.ROOM_Z_MAX),
        bench_z=C.Z_TABLE, bench_rgb=(0.30, 0.21, 0.13), wall_rgb=(0.46, 0.33, 0.20), floor_rgb=(0.24, 0.32, 0.14),
        hdri_name="kloofendal_48d_partly_cloudy_puresky", hdri_str=1.18, key_kelvin=4500.0, rim_kelvin=6800.0,
        key_w=155.0, rim_w=74.0, key_pos=(-3.80, -2.40, 4.40), rim_pos=(2.60, 2.20, 2.40),
        target_pos=(0.0, 0.70, C.Z_LINE), is_outdoor=True,
    )
    _upgrade_sunlit_sky_world(env["world"], strength=1.18, rot_z_deg=152.0)

    # Consistent golden-afternoon cross-key daylight with calm non-waxy hero fill
    lights = env.get("lights", {})
    if (sun := lights.get("sun")) is not None:
        sun.data.energy = 4.5
        sun.data.angle = math.radians(1.2)
    if (hkey := lights.get("hero_base_key")) is not None:
        hkey.location = Vector((-1.05, 0.45, 2.05))
        hkey.rotation_euler = (Vector((0.0, C.HERO_POS[1] - 0.12, 1.54)) - hkey.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        hkey.data.energy = 22.0
    lights["hero_sky_fill"] = W4S._add_kelvin_light(
        env_col, "L_P25_HeroSkyFill", "AREA", (1.25, 0.65, 2.25), (0.0, C.HERO_POS[1] - 0.10, 1.55),
        energy=9.0, kelvin=6200.0, sx=1.40, sy=1.10, spread_deg=68.0, glossy=False, spec_fac=0.0,
    )

    # Matte weathered rough-sawn walnut timber bench + distinct lighter pale-pine chock cradles (clear across 5-melon row!)
    m_timber = _clamp_pbr_roughness(W4S._make_env_pbr("Mat_P25_RoughTimber", "weathered_planks", (0.29, 0.20, 0.12), scale=0.85, diff_rough=0.84, lift_tint=1.40), 0.74, 0.86, spec=0.22)
    m_cradle = _clamp_pbr_roughness(W4S._make_env_pbr("Mat_P25_CradleWood", "brown_planks_03", (0.54, 0.42, 0.26), scale=1.35, diff_rough=0.80, lift_tint=1.75), 0.72, 0.84, spec=0.22)
    m_steel = W4S._make_env_pbr("Mat_P25_BenchSteel", "metal_plate_02", (0.045, 0.048, 0.054), scale=1.4, rough_mult=1.20, weather=False, lift_tint=1.0, metallic=0.90)
    env["bench_top"], env["bench_frame"] = W4S._build_heavy_bench(env_col, 0.0, C.BENCH_Y0, C.BENCH_Y1, C.BENCH_W, C.Z_TABLE, m_timber, m_steel, True)

    # Persistent pale-pine V-chock rails (sx=+-0.062m, 27mm H, tilted 28 deg -> snug tangent cradle for R=105mm!) + wide cleats
    bm_c = bmesh.new()
    for sx in (-0.062, 0.062):
        W4S._add_box(bm_c, (sx, 0.658, C.Z_TABLE + 0.0135), (0.022, 1.352, 0.027), rot=(0.0, math.radians(-28.0 if sx > 0 else 28.0), 0.0))
    for cy_bar in (-0.014, 0.262, 0.526, 0.790, 1.054, 1.330):
        W4S._add_box(bm_c, (0.0, cy_bar, C.Z_TABLE + 0.0050), (0.174, 0.020, 0.010))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0020, segments=2, affect="EDGES", clamp_overlap=True)
    env["cradle"] = W4S._bm_finish(env_col, "Env_P25_MelonCradle", bm_c, [m_cradle], smooth=False)

    # Expanded 68m sunlit rolling grassy meadow with gentle natural horizon (ZERO Play-Doh sphere trees!)
    m_gnd = _clamp_pbr_roughness(W4S._make_env_pbr("Mat_P25_SunlitMeadow", "aerial_grass_rock", (0.28, 0.36, 0.16), scale=0.18, diff_rough=0.88, lift_tint=1.65), 0.80, 0.94, spec=0.14)
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=36, y_segments=36, size=68.0)
    for v in bm_g.verts:
        d = math.hypot(v.co.x, v.co.y - 0.5)
        berm = 0.24 * max(0.0, min(1.0, (v.co.y - 14.0) / 18.0)) ** 1.4
        v.co.z = 0.0 if d < 3.2 else (0.045 * math.sin(0.24 * v.co.x) * math.cos(0.22 * v.co.y) + berm)
    env["ground"] = W4S._bm_finish(env_col, "Env_W4_RangeGround", bm_g, [m_gnd], smooth=True)

    # Warm sunlit weathered cedar range fence — posts offset clear of hero head sightline; bright sky shines behind!
    m_fnc = _clamp_pbr_roughness(W4S._make_env_pbr("Mat_P25_WeatheredFence", "weathered_planks", (0.50, 0.36, 0.22), scale=0.65, diff_rough=0.84, lift_tint=1.90), 0.78, 0.88, spec=0.20)
    bm_f = bmesh.new()
    for px in (-7.0, -4.6, 0.95, 3.4, 5.8):
        W4S._add_box(bm_f, (px, 8.4, 0.62), (0.115, 0.115, 1.24))
    for rz in (0.42, 0.84, 1.16):
        W4S._add_box(bm_f, (0.0, 8.33, rz), (14.4, 0.038, 0.105))
    for sx in (-7.1, 6.1):
        for py in (-1.6, 1.6, 4.8, 8.4):
            W4S._add_box(bm_f, (sx, py, 0.62), (0.115, 0.115, 1.24))
        for rz in (0.48, 1.06):
            W4S._add_box(bm_f, (sx, 3.4, rz), (0.038, 10.4, 0.105))
    bmesh.ops.bevel(bm_f, geom=list(bm_f.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    env["fence"] = W4S._bm_finish(env_col, "Env_W4_RangeFence", bm_f, [m_fnc], smooth=False)

    m_grav = _clamp_pbr_roughness(W4S._make_env_pbr("Mat_P25_RangeGravel", "Gravel043", (0.32, 0.30, 0.26), scale=0.45, diff_rough=0.90, lift_tint=1.35), 0.84, 0.95, spec=0.16)
    bm_gr = bmesh.new()
    W4S._add_box(bm_gr, (0.0, 0.50, 0.002), (3.4, 4.6, 0.008))
    bmesh.ops.bevel(bm_gr, geom=list(bm_gr.edges), offset=0.002, segments=1, affect="EDGES", clamp_overlap=True)
    env["gravel"] = W4S._bm_finish(env_col, "Env_P25_GravelApron", bm_gr, [m_grav], smooth=False)
    env["foliage"] = None
    return env
