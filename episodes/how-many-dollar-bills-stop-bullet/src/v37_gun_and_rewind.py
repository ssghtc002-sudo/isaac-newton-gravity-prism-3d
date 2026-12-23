"""v37_gun_and_rewind.py — Custom Smoked-DLC / Coyote-FDE / Gold-TiN Competition Glock 17 Upgrade (<= 300 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import v37_gun_details  # noqa: E402


def _load_gun_contract() -> tuple[int, list[tuple[int, int]]]:
    try:
        import v35_contract as C  # type: ignore[import-not-found]
        return int(getattr(C, "TOTAL_FRAMES", 1188)), list(getattr(C, "GUN_VIS_WINDOWS", ((1, 52), (295, 345), (464, 514))))
    except Exception:
        return 1188, [(1, 52), (295, 345), (464, 514)]


def _new_bsdf(name: str) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf


def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for key, val in kwargs.items():
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val


def _obj_vec(nt: Any, target_obj: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = target_obj
    return tc.outputs["Object"]


def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    for i, val in enumerate((a, b, c)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            nd.inputs[i].default_value = float(val)
        else:
            nt.links.new(val, nd.inputs[i])
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, clamp: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange")
    nd.clamp = clamp
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = f0, f1
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, nd.inputs["Value"])
    return nd.outputs["Result"]


def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    """Blender 5.3 safe RGBA ShaderNodeMix (inputs[6],[7] -> outputs[2])."""
    nd = nt.nodes.new("ShaderNodeMix")
    nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    if isinstance(fac, (int, float)):
        nd.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, nd.inputs[0])
    for idx, val in ((6, a), (7, b)):
        if isinstance(val, tuple):
            nd.inputs[idx].default_value = val
        else:
            nt.links.new(val, nd.inputs[idx])
    return nd.outputs[2]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value = scale
    nd.inputs["Detail"].default_value = detail
    nd.inputs["Roughness"].default_value = rough
    nt.links.new(vec, nd.inputs["Vector"])
    return nd


def _wire_ao(nt: Any, col: Any, bsdf: Any, dist: float, lo: float) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local, ao.inputs["Distance"].default_value = True, dist
    if isinstance(col, tuple):
        ao.inputs["Color"].default_value = col
    else:
        nt.links.new(col, ao.inputs["Color"])
    ao_mul = _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, True)
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], ao_mul, blend="MULTIPLY"), bsdf.inputs["Base Color"])


def _wire_bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(height, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def _assign_mat(obj: Any, mat: bpy.types.Material) -> None:
    """In-place slot replacement preserving Blender 5.3 face material indices."""
    if obj is None or getattr(obj, "data", None) is None:
        return
    if len(obj.data.materials) > 0:
        for idx in range(len(obj.data.materials)):
            obj.data.materials[idx] = mat
    else:
        obj.data.materials.append(mat)


def _make_dlc_slide_mat(target: Any) -> bpy.types.Material:
    """Smoked Gunmetal-Black DLC slide (0.016, 0.019, 0.023), Met 0.92, Rough 0.20..0.30, crisp bevel sheen."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockSlide_DLC")
    vec, geom, mp = _obj_vec(nt, target), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.2, 16.0, 16.0)
    nt.links.new(vec, mp.inputs["Vector"])
    ns_b = _noise(nt, mp.outputs["Vector"], 210.0, 7.0, 0.56)
    ns_o = _noise(nt, vec, 46.0, 5.0, 0.52)
    ns_w = _noise(nt, vec, 240.0, 6.0, 0.62)
    base = _mix_rgba(nt, ns_b.outputs["Fac"], (0.012, 0.015, 0.019, 1.0), (0.019, 0.022, 0.027, 1.0))
    # Crisp noise-masked gunmetal-silver chamfer highlight along CNC bevels (ZERO uniform white bands)
    pt_m = _mr(nt, geom.outputs["Pointiness"], 0.522, 0.572, 0.0, 1.0, True)
    brk = _mr(nt, ns_w.outputs["Fac"], 0.42, 0.80, 0.0, 1.0, True)
    edge_w = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", pt_m, brk, clamp=True), 0.55, clamp=True)
    _wire_ao(nt, _mix_rgba(nt, edge_w, base, (0.42, 0.45, 0.50, 1.0)), bsdf, dist=0.016, lo=0.34)
    _set_bsdf(bsdf, Metallic=0.92, Anisotropic=0.48)
    r_mix = _math(nt, "MULTIPLY_ADD", ns_b.outputs["Fac"], 0.55, _math(nt, "MULTIPLY", ns_o.outputs["Fac"], 0.45), clamp=True)
    nt.links.new(_mr(nt, r_mix, 0.18, 0.82, 0.20, 0.30, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, ns_b.outputs["Fac"], bsdf, 0.055, 0.00007)
    return mat


def _make_slide_recess_mat(target: Any) -> bpy.types.Material:
    """Ultra-dark CNC recess / lightning-cut cavity interior."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_SlideRecess_Dark")
    ns = _noise(nt, _obj_vec(nt, target), 280.0, 5.0, 0.55)
    _set_bsdf(bsdf, Metallic=0.55, Roughness=0.58, **{"Base Color": (0.003, 0.0035, 0.0042, 1.0)})
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.06, 0.00008)
    return mat


def _make_fde_frame_mat(target: Any) -> bpy.types.Material:
    """True tactical Coyote-Tan / FDE polymer (0.095..0.125), fine Voronoi-1050 hand-stipple & dark recessed border."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockFrame_FDE")
    vec = _obj_vec(nt, target)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    # Object-space stipple mask: grip panel (Z in -0.058..0.014, X<-0.038) + forward thumb index pad
    grip_z = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["Z"], 0.016, 0.010, 0.0, 1.0, True), _mr(nt, sep.outputs["Z"], -0.060, -0.054, 0.0, 1.0, True), clamp=True)
    grip_x = _mr(nt, sep.outputs["X"], -0.035, -0.042, 0.0, 1.0, True)
    grip_m = _math(nt, "MULTIPLY", grip_z, grip_x, clamp=True)
    pad_x = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.006, 0.011, 0.0, 1.0, True), _mr(nt, sep.outputs["X"], 0.036, 0.030, 0.0, 1.0, True), clamp=True)
    pad_m = _math(nt, "MULTIPLY", pad_x, _mr(nt, sep.outputs["Z"], 0.023, 0.028, 0.0, 1.0, True), clamp=True)
    stip_zone = _math(nt, "MAXIMUM", grip_m, pad_m, clamp=True)
    # Crisp darker recessed panel border along the exact stipple-panel perimeter
    b_ring = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", stip_zone, _math(nt, "SUBTRACT", 1.0, stip_zone, clamp=True), clamp=True), 4.0, clamp=True)
    border_m = _math(nt, "POWER", b_ring, 1.05, clamp=True)

    ns_fine = _noise(nt, vec, 320.0, 6.0, 0.58)
    ns_stip = _noise(nt, vec, 780.0, 7.0, 0.65)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1050.0
    nt.links.new(vec, vor.inputs["Vector"])
    pebble = _math(nt, "MULTIPLY_ADD", vor.outputs["Distance"], 0.74, _math(nt, "MULTIPLY", ns_stip.outputs["Fac"], 0.26), clamp=True)
    pit_contrast = _mr(nt, pebble, 0.16, 0.70, 0.0, 1.0, True)

    smooth_col = _mix_rgba(nt, ns_fine.outputs["Fac"], (0.052, 0.027, 0.011, 1.0), (0.072, 0.038, 0.016, 1.0))
    stip_col = _mix_rgba(nt, pit_contrast, (0.026, 0.013, 0.005, 1.0), (0.094, 0.050, 0.021, 1.0))
    col_panel = _mix_rgba(nt, stip_zone, smooth_col, stip_col)
    col_final = _mix_rgba(nt, _math(nt, "MULTIPLY", border_m, 0.92, clamp=True), col_panel, (0.014, 0.007, 0.0025, 1.0))
    _wire_ao(nt, col_final, bsdf, dist=0.018, lo=0.36)
    _set_bsdf(bsdf, Metallic=0.02, IOR=1.49, **{"Specular IOR Level": 0.28, "Coat Weight": 0.0})
    r_fac = _math(nt, "MULTIPLY_ADD", stip_zone, 0.45, _math(nt, "MULTIPLY", ns_fine.outputs["Fac"], 0.55), clamp=True)
    nt.links.new(_mr(nt, r_fac, 0.10, 0.90, 0.58, 0.70, True), bsdf.inputs["Roughness"])
    h_base = _math(nt, "MULTIPLY_ADD", stip_zone, pit_contrast, _math(nt, "MULTIPLY", ns_fine.outputs["Fac"], 0.20), clamp=True)
    h_bump = _math(nt, "SUBTRACT", h_base, _math(nt, "MULTIPLY", border_m, 0.75), clamp=True)
    _wire_bump(nt, h_bump, bsdf, 0.45, 0.00038)
    return mat


def _make_gold_tin_mat(
    target: Any, name: str, c0: tuple[float, ...], c1: tuple[float, ...],
    r0: float, r1: float, met: float = 0.96, clip_slide: Any = None,
) -> bpy.types.Material:
    """Warm brushed Gold TiN or deep dark-bronze flute valley; optional slide-local port-window clip."""
    mat, nt, out, bsdf = _new_bsdf(name)
    vec, mp = _obj_vec(nt, target), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 2.2, 2.2)
    nt.links.new(vec, mp.inputs["Vector"])
    ns = _noise(nt, mp.outputs["Vector"], 175.0, 6.0, 0.50)
    _wire_ao(nt, _mix_rgba(nt, ns.outputs["Fac"], c0, c1), bsdf, dist=0.012, lo=0.50)
    _set_bsdf(bsdf, Metallic=met, Anisotropic=0.55, **{"Coat Weight": 0.08, "Coat Roughness": 0.09})
    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.20, 0.80, r0, r1, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.045, 0.00005)
    if clip_slide is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(_obj_vec(nt, clip_slide), sep.inputs["Vector"])
        x_un = _math(nt, "SUBTRACT", sep.outputs["X"], _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", sep.outputs["Z"], 0.0444), 0.229167))
        m_x = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", x_un, 0.01045), _math(nt, "LESS_THAN", x_un, 0.03455))
        m_z = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", sep.outputs["Z"], 0.04565), _math(nt, "LESS_THAN", sep.outputs["Z"], 0.05275))
        tr_s, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_math(nt, "MULTIPLY", m_x, m_z, clamp=True), mx.inputs["Fac"])
        nt.links.new(tr_s.outputs["BSDF"], mx.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_brand_gold_mat(target: Any) -> bpy.types.Material:
    """Warm brushed satin-gold GOYAL S MO + crest (0.94, 0.72, 0.26), Met 0.90, Rough 0.26, Emission 0.08."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_Brand_SatinGold")
    ns = _noise(nt, _obj_vec(nt, target), 240.0, 5.0, 0.52)
    col = (0.94, 0.72, 0.26, 1.0)
    _set_bsdf(bsdf, Metallic=0.90, Roughness=0.26, **{"Base Color": col, "Emission Color": col, "Emission Strength": 0.08})
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.03, 0.00004)
    return mat


def _make_black_hw_mat(target: Any) -> bpy.types.Material:
    """Crisp dark matte-black anodized aluminum / blued steel (sights, trigger, baseplate, pins)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_BlackHardware_Steel")
    ns = _noise(nt, _obj_vec(nt, target), 260.0, 6.0, 0.55)
    base = _mix_rgba(nt, ns.outputs["Fac"], (0.007, 0.008, 0.010, 1.0), (0.012, 0.013, 0.016, 1.0))
    _wire_ao(nt, base, bsdf, dist=0.012, lo=0.42)
    _set_bsdf(bsdf, Metallic=0.25, Roughness=0.52, **{"Specular IOR Level": 0.24, "Coat Weight": 0.0})
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.05, 0.00006)
    return mat


def _make_sights_matte_black_mat(target: Any) -> bpy.types.Material:
    """Dedicated jet matte-black steel for suppressor sights (zero specular blowout)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_Sights_MatteBlack")
    ns = _noise(nt, _obj_vec(nt, target), 340.0, 6.0, 0.60)
    col = (0.0015, 0.0018, 0.0022, 1.0)
    _set_bsdf(bsdf, Metallic=0.0, Roughness=0.88, **{"Base Color": col, "Specular IOR Level": 0.02, "Coat Weight": 0.0})
    _wire_ao(nt, col, bsdf, dist=0.010, lo=0.50)
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.04, 0.00005)
    return mat


def _make_crimson_blade_mat(target: Any) -> bpy.types.Material:
    """Satin crimson-red center trigger safety blade (0.55, 0.016, 0.012), Met 0.28, Rough 0.42."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_TriggerSafety_Crimson")
    ns = _noise(nt, _obj_vec(nt, target), 300.0, 6.0, 0.52)
    col = (0.55, 0.016, 0.012, 1.0)
    _set_bsdf(bsdf, Metallic=0.28, Roughness=0.42, Anisotropic=0.0,
              **{"Base Color": col, "Specular IOR Level": 0.34, "Coat Weight": 0.0})
    _wire_ao(nt, col, bsdf, dist=0.008, lo=0.58)
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.03, 0.00004)
    return mat


def _make_tritium_mat(name: str, rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(strength)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def _style_brand_engraving(brand: Any, slide: Any, m_brand: bpy.types.Material) -> None:
    """Mount warm satin-gold GOYAL S MO cleanly below the ejection port right next to the miniature shield crest."""
    if brand is None:
        return
    _assign_mat(brand, m_brand)
    fc = getattr(brand, "data", None)
    if fc is not None and hasattr(fc, "size"):
        fc.size, fc.extrude, fc.bevel_depth = 0.0049, 0.00018, 0.00004
        fc.space_character, fc.space_word = 1.12, 1.24
    bx, bz, slide_y = -0.0138, 0.0436, -0.00928
    if slide is not None:
        hit, h_loc, _hn, _fi = slide.ray_cast(Vector((bx, -0.050, bz)), Vector((0.0, 1.0, 0.0)))
        if hit:
            slide_y = float(h_loc.y)
    brand.location = Vector((bx, slide_y - 0.00012, bz))


def upgrade_v37_tactical_gun(col: Any, gun: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Upgrade Glock 17 into the custom Smoked-DLC / Coyote-FDE / Gold-TiN tactical competition build."""
    tf, vis_wins = _load_gun_contract()
    slide, frame, barrel, trigger, brand = gun.get("slide"), gun.get("frame"), gun.get("barrel"), gun.get("trigger"), gun.get("brand")
    gun_root = gun.get("gun_root") or local_root
    bar_root = barrel or gun_root or local_root

    m_slide = _make_dlc_slide_mat(slide or gun_root or local_root)
    m_recess = _make_slide_recess_mat(slide or gun_root or local_root)
    m_frame = _make_fde_frame_mat(frame or gun_root or local_root)
    m_gold_tin = _make_gold_tin_mat(bar_root, "Mat_V37_GoldTiN_Barrel", (0.86, 0.62, 0.17, 1.0), (0.96, 0.72, 0.23, 1.0), 0.13, 0.19, met=0.96)
    m_gold_flute = _make_gold_tin_mat(bar_root, "Mat_V37_GoldTiN_FluteDark", (0.055, 0.030, 0.006, 1.0), (0.095, 0.052, 0.012, 1.0), 0.42, 0.52, met=0.84)
    m_spiral_gold = _make_gold_tin_mat(bar_root, "Mat_V37_GoldTiN_SpiralRidge", (0.88, 0.64, 0.18, 1.0), (0.98, 0.74, 0.24, 1.0), 0.12, 0.18, met=0.96, clip_slide=slide)
    m_spiral_flute = _make_gold_tin_mat(bar_root, "Mat_V37_GoldTiN_SpiralValley", (0.048, 0.025, 0.005, 1.0), (0.088, 0.046, 0.010, 1.0), 0.42, 0.52, met=0.84, clip_slide=slide)
    m_brand_gold = _make_brand_gold_mat(slide or gun_root or local_root)
    m_black_hw = _make_black_hw_mat(frame or gun_root or local_root)
    m_sights_matte = _make_sights_matte_black_mat(slide or gun_root or local_root)
    m_crimson_blade = _make_crimson_blade_mat(trigger or gun_root or local_root)
    m_trit_front = _make_tritium_mat("Mat_V37_TritiumFront_Green", (0.28, 1.0, 0.24), 4.2)
    m_trit_rear = _make_tritium_mat("Mat_V37_TritiumRear_WhiteGreen", (0.82, 1.0, 0.86), 3.0)

    for obj, mat in ((slide, m_slide), (frame, m_frame), (barrel, m_gold_tin), (trigger, m_black_hw)):
        _assign_mat(obj, mat)
    for obj in (slide, barrel, frame, trigger, brand):
        if obj is not None and hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"):
            obj.cycles.use_motion_blur = False
    _style_brand_engraving(brand, slide, m_brand_gold)

    mats_pack = {
        "slide": m_slide, "recess": m_recess, "frame": m_frame,
        "gold_tin": m_gold_tin, "gold_flute": m_gold_flute, "barrel": m_gold_tin,
        "spiral_gold": m_spiral_gold, "spiral_flute": m_spiral_flute,
        "brand_gold": m_brand_gold, "brand": m_brand_gold,
        "black_hw": m_black_hw, "sights_matte": m_sights_matte, "trigger": m_black_hw, "crimson_blade": m_crimson_blade,
        "tritium_front": m_trit_front, "tritium_rear": m_trit_rear,
    }
    vis_fn = lambda obj: SA.keyframe_visibility(obj, vis_wins, total_frames=tf)
    details = v37_gun_details.build_v37_gun_details(col, gun, mats_pack, vis_fn)
    sight_dots = details.get("sight_dots", [])
    return {
        "materials": mats_pack,
        "details": details,
        "sight_dots": sight_dots,
        "front_sight": sight_dots[0] if sight_dots else None,
        "rear_sights": sight_dots[1:] if len(sight_dots) == 3 else [],
    }
