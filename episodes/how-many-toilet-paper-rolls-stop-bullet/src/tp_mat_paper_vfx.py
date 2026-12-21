"""tp_mat_paper_vfx.py — Offline 2K PBR Paper, Spiral Kraft Core, .50 AE Ballistics & AgX VFX Materials (<= 335 lines)."""
from __future__ import annotations

import os, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR_DIR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import studio_animation as SA  # noqa: E402
import tp_contract as C  # noqa: E402


def unwrap_local_root(local_root: Any) -> Any:
    """Accept either a single Blender Object or a dict of local-space roots."""
    if isinstance(local_root, dict):
        return next((local_root[k] for k in ("bench", "hero", "stage1", "env") if local_root.get(k) is not None), next((v for v in local_root.values() if v is not None), None))
    return local_root


def scan_pbr_dir(folder: Path) -> dict[str, Path]:
    """Scan a local AmbientCG or Poly Haven PBR folder into canonical map keys without HTTP."""
    maps: dict[str, Path] = {}
    if not folder.is_dir():
        return maps
    rules = (("albedo", ("_color", "_albedo", "_diff_")), ("roughness", ("_roughness", "_rough_")), ("normal", ("_normalgl", "_nor_gl")), ("metallic", ("_metalness", "_metallic", "_metal_")), ("ao", ("_ambientocclusion", "_ao_")), ("arm", ("_arm_",)), ("displacement", ("_displacement", "_disp_")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"):
            continue
        low = fp.name.lower()
        for key, toks in rules:
            if any(t in low for t in toks):
                maps[key] = fp
                break
        else:
            if "_normaldx" in low and "normal" not in maps:
                maps["normal"] = fp
    return maps


def resolve_pbr_maps(asset_id: str, res: str = "2K-JPG", kind: str = "acg") -> dict[str, Path] | None:
    """Resolve staged episode PBRs or SageMaker/local CC0 cache 100% offline with graceful fallback."""
    roots = [Path(p) for p in (os.environ.get("STUDIO_CC0_CACHE", "").strip(),) if p] + [cc0.DEFAULT_CACHE_DIR, Path("/tmp/studio_cc0_cache")]
    sub = "textures_ph" if kind == "ph" else "textures_acg"
    cands: list[Path] = [_EP_PBR_DIR / f"{asset_id}_{res}", _EP_PBR_DIR / asset_id]
    for r in roots:
        cands.extend([r / sub / f"{asset_id}_{res}"] + ([r / sub / f"{asset_id}_2K-JPG", r / sub / f"{asset_id}_2K"] if kind == "acg" else [r / sub / f"{asset_id}_2k"]))
    for cand in cands:
        if (found := scan_pbr_dir(cand)):
            return found
    try:
        return cc0.fetch_polyhaven_pbr(asset_id, res=res) if kind == "ph" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception:  # noqa: BLE001
        return None


def add_shadow_bypass(nt: Any, shader_out: Any) -> Any:
    """Route `LightPath.Is Shadow Ray` to `Transparent BSDF` on optical/VFX/emissive shaders."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (shader_out, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(a, b)
    return mx.outputs["Shader"]


def _new_mat(name: str, empty: bool = False) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if empty:
        return mat, nt, out, None
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf

def _tc_obj(nt: Any, root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    return tc.outputs["Object"]

def _math(nt: Any, op: str, a: Any = None, b: Any = None, clamp: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    for i, v in ((0, a), (1, b)):
        if v is not None:
            if isinstance(v, (int, float)): nd.inputs[i].default_value = float(v)
            else: nt.links.new(v, nd.inputs[i])
    return nd.outputs["Value"]

def _map_range(nt: Any, val_sock: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend_type: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", blend_type
    for idx, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float, tuple)): mx.inputs[idx].default_value = v
        else: nt.links.new(v, mx.inputs[idx])
    return mx.outputs[2]

def _bump(nt: Any, height_sock: Any, strength: float, dist: float, prev_n: Any = None) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bmp.inputs["Height"])
    if prev_n is not None:
        nt.links.new(prev_n, bmp.inputs["Normal"])
    return bmp.outputs["Normal"]

def _box_tex(nt: Any, vec_sock: Any, fp: Path, non_color: bool, blend: float = 0.30) -> Any:
    tex, img = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image, tex.projection, tex.projection_blend = img, "BOX", blend
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex

def _wave(nt: Any, vec: Any, wtype: str, dir_s: str, scale: float, dist: float = 0.0, detail: float = 2.0) -> Any:
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = wtype
    setattr(w, "rings_direction" if wtype == "RINGS" else "bands_direction", dir_s)
    w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = scale, dist, detail
    nt.links.new(vec, w.inputs["Vector"])
    return w.outputs["Fac"]

def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.65) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, ns.inputs["Vector"])
    return ns


def _keyframe_val(nt: Any, node_name: str, key_name: str) -> None:
    if (nd := nt.nodes.get(node_name)) is None:
        return
    frames = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 12)) + [1, 610, 622, 634, 804, 845, 850, 918, 955, 1031, 1122, 1146, 1152, C.TOTAL_FRAMES]))
    for f in frames:
        nd.outputs[0].default_value = float(C.highlight_weights_at(float(f)).get(key_name, 0.0))
        nd.outputs[0].keyframe_insert("default_value", frame=int(f))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _build_tp_material(
    name: str, paper_maps: dict[str, Path] | None, terry_maps: dict[str, Path] | None,
    tint: tuple[float, float, float, float], sss: float, sheen: float,
    ring_scale: float, ring_bump: float, is_2ply: bool, is_cutaway: bool,
) -> bpy.types.Material:
    """AgX-controlled soft ivory quilted/embossed cellulose tissue (`0.76-0.82` albedo, perforation seams & spiral rings)."""
    mat, nt, _out, bsdf = _new_mat(name)
    obj_v, mp = _tc_obj(nt), nt.nodes.new("ShaderNodeMapping")
    s_tex = 9.5 if is_2ply else 12.5
    mp.inputs["Scale"].default_value = (s_tex, s_tex, s_tex)
    nt.links.new(obj_v, mp.inputs["Vector"])

    rings = _wave(nt, obj_v, "RINGS", "Z", ring_scale, 1.6 if is_cutaway else 0.9, 3.0)
    fib = _noise(nt, obj_v, 54.0, 8.0, 0.70).outputs["Fac"]
    crepe = _wave(nt, obj_v, "BANDS", "Z", 62.0, 2.4, 3.0)
    perf_mask = _math(nt, "MULTIPLY", _map_range(nt, _wave(nt, obj_v, "BANDS", "X", 13.5, 0.12, 1.0), 0.94, 0.995, 0.0, 1.0), _map_range(nt, _wave(nt, obj_v, "BANDS", "Z", 185.0, 0.08, 1.0), 0.35, 0.80, 0.0, 1.0))

    base_sock = _mix_rgba(nt, 1.0, _box_tex(nt, mp.outputs["Vector"], paper_maps["albedo"], False).outputs["Color"], tint, "MULTIPLY") if (paper_maps and "albedo" in paper_maps) else _mix_rgba(nt, 0.0, tint, tint)
    fib_ao = _mix_rgba(nt, _map_range(nt, fib, 0.25, 0.78, 0.0, 0.09), base_sock, (0.64, 0.62, 0.58, 1.0))
    groove = (0.72, 0.74, 0.78, 1.0) if is_2ply else (0.78, 0.75, 0.70, 1.0)
    ring_ao = _mix_rgba(nt, 0.18 if is_cutaway else 0.09, fib_ao, _mix_rgba(nt, rings, fib_ao, groove, "MULTIPLY"))
    col_out = _mix_rgba(nt, _math(nt, "MULTIPLY", perf_mask, 0.22), ring_ao, (0.56, 0.54, 0.50, 1.0))

    prev_n = _bump(nt, fib, 0.36 if is_2ply else 0.30, 0.0018)
    if paper_maps and (paper_maps.get("displacement") or paper_maps.get("roughness")):
        prev_n = _bump(nt, _box_tex(nt, mp.outputs["Vector"], paper_maps.get("displacement") or paper_maps["roughness"], True).outputs["Color"], 0.34 if is_2ply else 0.26, 0.0018 if is_2ply else 0.0012, prev_n)
    prev_n = _bump(nt, crepe, 0.16, 0.0007, prev_n)
    if not is_cutaway:
        prev_n = _bump(nt, perf_mask, 0.30, 0.0014, prev_n)
    if is_2ply:
        mpq, vor = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexVoronoi")
        mpq.inputs["Rotation"].default_value, mpq.inputs["Scale"].default_value = (0.0, 0.7854, 0.0), (26.0, 26.0, 26.0)
        vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "SMOOTH_F1", 2.8, 0.05
        nt.links.new(obj_v, mpq.inputs["Vector"])
        nt.links.new(mpq.outputs["Vector"], vor.inputs["Vector"])
        col_out = _mix_rgba(nt, _map_range(nt, vor.outputs["Distance"], 0.0, 0.65, 0.08, 0.0), col_out, (0.64, 0.65, 0.68, 1.0))
        prev_n = _bump(nt, vor.outputs["Distance"], 0.46, 0.0026, prev_n)
        if terry_maps and (terry_maps.get("displacement") or terry_maps.get("roughness")):
            prev_n = _bump(nt, _box_tex(nt, mp.outputs["Vector"], terry_maps.get("displacement") or terry_maps["roughness"], True).outputs["Color"], 0.26, 0.0015, prev_n)

    if not is_2ply or is_cutaway:
        hl_name, key_name = ("HL_1Ply", "single_ply") if not is_2ply else ("HL_2Ply_Air", "two_ply_air")
        hl = nt.nodes.new("ShaderNodeValue")
        hl.name, hl.outputs[0].default_value = hl_name, 0.0
        if not is_2ply and is_cutaway:
            ring_hl = _map_range(nt, rings, 0.30, 0.85, 0.14, 1.0)
            hl_ring = _math(nt, "MULTIPLY", hl.outputs[0], ring_hl, True)
            col_out = _mix_rgba(nt, _math(nt, "MULTIPLY", hl_ring, 0.42, True), col_out, (0.96, 0.56, 0.10, 1.0))
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.52, 0.08, 1.0)
            nt.links.new(_math(nt, "MULTIPLY", hl_ring, 0.65, False), bsdf.inputs["Emission Strength"])
        else:
            hl_col, hl_gain = ((1.0, 0.52, 0.08, 1.0), 0.40) if not is_2ply else ((0.12, 0.78, 1.0, 1.0), 0.95)
            bsdf.inputs["Emission Color"].default_value = hl_col
            nt.links.new(_math(nt, "MULTIPLY", hl.outputs[0], hl_gain, False), bsdf.inputs["Emission Strength"])
        _keyframe_val(nt, hl_name, key_name)
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, rings, ring_bump, 0.0018 if is_cutaway else 0.0009, prev_n), bsdf.inputs["Normal"])
    r0, r1 = (0.85, 0.92) if is_2ply else (0.84, 0.90)
    r_src = _box_tex(nt, mp.outputs["Vector"], paper_maps["roughness"], True).outputs["Color"] if (paper_maps and "roughness" in paper_maps) else fib
    nt.links.new(_map_range(nt, r_src, 0.0, 1.0, r0, r1), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    for k, val in (("Subsurface Weight", sss), ("Subsurface Scale", 0.006), ("Subsurface Radius", (1.0, 0.88, 0.76)), ("Sheen Weight", sheen), ("Sheen Roughness", 0.68)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = val
    return mat


def _build_air_pocket_glow() -> bpy.types.Material:
    """Translucent Fresnel-feathered ice-cyan 2-ply air-pocket glow with shadow bypass & HL_2Ply_Air."""
    mat, nt, out, _ = _new_mat("Mat_TP_AirPocketGlow", empty=True)
    tr, em, hl, lw = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeLayerWeight")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.12, 0.80, 1.0, 1.0), 2.8
    hl.name, hl.outputs[0].default_value, lw.inputs["Blend"].default_value = "HL_2Ply_Air", 0.0, 0.35
    mx = nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", hl.outputs[0], lw.outputs["Facing"]), 0.58), mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(a, b)
    nt.links.new(add_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    _keyframe_val(nt, "HL_2Ply_Air", "two_ply_air")
    return mat


def _build_kraft_and_plug(card_maps: dict[str, Path] | None, root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Smooth local-space spiral-wound brown kraft core (ZERO corrugated square blocks!) + cellulose brake plug."""
    kraft, knt, _ko, kb = _new_mat("Mat_TP_KraftCardboard")
    k_vec, kmp, smp = _tc_obj(knt, root), knt.nodes.new("ShaderNodeMapping"), knt.nodes.new("ShaderNodeMapping")
    kmp.inputs["Scale"].default_value, smp.inputs["Rotation"].default_value = (3.2, 3.2, 3.2), (0.0, 0.48, 0.0)
    knt.links.new(k_vec, kmp.inputs["Vector"])
    knt.links.new(k_vec, smp.inputs["Vector"])
    k_base = _mix_rgba(knt, 1.0, _box_tex(knt, kmp.outputs["Vector"], card_maps["albedo"], False, 0.35).outputs["Color"], (0.64, 0.48, 0.32, 1.0), "MULTIPLY") if (card_maps and "albedo" in card_maps) else _mix_rgba(knt, 0.0, (0.36, 0.24, 0.14, 1.0), (0.36, 0.24, 0.14, 1.0))
    seam = _map_range(knt, _wave(knt, smp.outputs["Vector"], "BANDS", "Z", 18.0, 0.6, 2.0), 0.91, 0.995, 0.0, 1.0)
    kns = _noise(knt, k_vec, 140.0, 6.0, 0.65).outputs["Fac"]
    knt.links.new(_mix_rgba(knt, _math(knt, "MULTIPLY", seam, 0.24), k_base, (0.18, 0.11, 0.06, 1.0)), kb.inputs["Base Color"])
    knt.links.new(_map_range(knt, kns, 0.2, 0.8, 0.74, 0.82), kb.inputs["Roughness"])
    kb.inputs["Specular IOR Level"].default_value = 0.22
    knt.links.new(_bump(knt, seam, 0.18, 0.0006, _bump(knt, kns, 0.16, 0.0005)), kb.inputs["Normal"])

    plug, nt, _out, bsdf = _new_mat("Mat_TP_BrakePlug")
    ns = _noise(nt, _tc_obj(nt, root), 42.0, 8.0, 0.72).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, _map_range(nt, ns, 0.48, 0.78, 0.0, 0.55), (0.78, 0.74, 0.66, 1.0), (0.44, 0.34, 0.24, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.86, 0.18
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.14
    nt.links.new(_bump(nt, ns, 0.45, 0.0022), bsdf.inputs["Normal"])
    return kraft, plug


def _build_ballistic_metal(name: str, color: tuple[float, float, float, float], metallic: float, rough: float, aniso: float, ns_scale: float) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_mat(name)
    ns = _noise(nt, _tc_obj(nt), ns_scale, 6.0, 0.55).outputs["Fac"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = color, metallic
    nt.links.new(_map_range(nt, ns, 0.0, 1.0, max(0.06, rough - 0.05), min(0.75, rough + 0.08)), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    nt.links.new(_bump(nt, ns, 0.12, 0.0005), bsdf.inputs["Normal"])
    return mat


def _build_muzzle_vfx(root: Any) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Pure wispy plasma Mat_VFX_MuzzleFireball (ZERO Principled, domain-warped Noise -> <0.44 holes, AgX molten fire)."""
    fb, nt, out, _ = _new_mat("Mat_VFX_MuzzleFireball", empty=True)
    mp, v_sc, v_add = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    mp.inputs["Scale"].default_value, v_sc.operation, v_sc.inputs["Scale"].default_value, v_add.operation = (0.90, 1.35, 1.35), "SCALE", 0.065, "ADD"
    nt.links.new(_tc_obj(nt, root), mp.inputs["Vector"])
    nw = _noise(nt, mp.outputs["Vector"], 14.0, 4.0, 0.62)
    for a, b in ((nw.outputs["Color"], v_sc.inputs[0]), (mp.outputs["Vector"], v_add.inputs[0]), (v_sc.outputs["Vector"], v_add.inputs[1])):
        nt.links.new(a, b)
    nf = _noise(nt, v_add.outputs["Vector"], 26.0, 7.0, 0.72)
    sharp_n = _map_range(nt, nf.outputs["Fac"], 0.44, 0.76, 0.0, 0.85)
    geo, dot_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot_v.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot_v.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot_v.inputs[1])
    edge_falloff = _math(nt, "POWER", _math(nt, "ABSOLUTE", dot_v.outputs["Value"], None, True), 2.6, True)
    alpha = _math(nt, "MULTIPLY", edge_falloff, sharp_n, True)
    heat_ramp = _map_range(nt, alpha, 0.04, 0.76, 0.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.00, (1.0, 0.22, 0.003, 1.0)
    ramp.color_ramp.elements.new(0.48).color = (1.0, 0.48, 0.015, 1.0)
    ramp.color_ramp.elements[-1].position, ramp.color_ramp.elements[-1].color = 0.92, (1.0, 0.72, 0.06, 1.0)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, heat_ramp, 0.0, 1.0, 4.2, 8.5), em.inputs["Strength"])
    for a, b in ((heat_ramp, ramp.inputs["Fac"]), (ramp.outputs["Color"], em.inputs["Color"]), (alpha, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(a, b)
    nt.links.new(add_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])

    spk, knt, kout, _ = _new_mat("Mat_VFX_MuzzleSpark", empty=True)
    kem = knt.nodes.new("ShaderNodeEmission")
    kem.inputs["Color"].default_value, kem.inputs["Strength"].default_value = (1.0, 0.56, 0.04, 1.0), 15.0
    knt.links.new(add_shadow_bypass(knt, kem.outputs["Emission"]), kout.inputs["Surface"])

    smk, snt, sout, _ = _new_mat("Mat_VFX_MuzzleSmoke", empty=True)
    slw, sns = snt.nodes.new("ShaderNodeLayerWeight"), _noise(snt, _tc_obj(snt, root), 10.0, 5.0, 0.55).outputs["Fac"]
    sfac = _math(snt, "MULTIPLY", _math(snt, "MULTIPLY", _math(snt, "POWER", _math(snt, "SUBTRACT", 1.0, slw.outputs["Facing"]), 2.2), sns), 0.14)
    sb, st, smx = snt.nodes.new("ShaderNodeBsdfPrincipled"), snt.nodes.new("ShaderNodeBsdfTransparent"), snt.nodes.new("ShaderNodeMixShader")
    sb.inputs["Base Color"].default_value, sb.inputs["Roughness"].default_value = (0.72, 0.70, 0.68, 1.0), 0.94
    for a, b in ((sfac, smx.inputs["Fac"]), (st.outputs["BSDF"], smx.inputs[1]), (sb.outputs["BSDF"], smx.inputs[2])):
        snt.links.new(a, b)
    snt.links.new(add_shadow_bypass(snt, smx.outputs["Shader"]), sout.inputs["Surface"])

    snw, nnt, nout, nb = _new_mat("Mat_VFX_SnowShred")
    nb.inputs["Base Color"].default_value, nb.inputs["Roughness"].default_value, nb.inputs["Specular IOR Level"].default_value = (0.84, 0.83, 0.80, 1.0), 0.86, 0.18
    if "Subsurface Weight" in nb.inputs:
        nb.inputs["Subsurface Weight"].default_value = 0.24
    ntr, nmx = nnt.nodes.new("ShaderNodeBsdfTranslucent"), nnt.nodes.new("ShaderNodeMixShader")
    ntr.inputs["Color"].default_value, nmx.inputs["Fac"].default_value = (0.94, 0.90, 0.84, 1.0), 0.24
    for a, b in ((nb.outputs["BSDF"], nmx.inputs[1]), (ntr.outputs["BSDF"], nmx.inputs[2]), (nmx.outputs["Shader"], nout.inputs["Surface"])):
        nnt.links.new(a, b)
    return fb, spk, smk, snw


def build_paper_vfx_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    """Build all 14 paper, cardboard, .50 AE projectile & AgX VFX materials (100% offline SageMaker safe)."""
    root = unwrap_local_root(local_root)
    p1, p3 = resolve_pbr_maps("Paper001", "2K-JPG", "acg"), resolve_pbr_maps("Paper003", "2K-JPG", "acg")
    terry, card = resolve_pbr_maps("terry_cloth", "2k", "ph"), resolve_pbr_maps("Cardboard002", "2K-JPG", "acg")
    kraft, plug = _build_kraft_and_plug(card, root)
    fireball, spark, smoke, snow = _build_muzzle_vfx(root)
    return {
        "tp_1ply_outer": _build_tp_material("Mat_TP_1Ply_Outer", p1, None, (0.77, 0.755, 0.725, 1.0), 0.15, 0.35, 92.0, 0.24, False, False),
        "tp_1ply_cutaway": _build_tp_material("Mat_TP_1Ply_Cutaway", p1, None, (0.76, 0.745, 0.715, 1.0), 0.15, 0.35, 118.0, 0.44, False, True),
        "tp_2ply_outer": _build_tp_material("Mat_TP_2Ply_Outer", p3, terry, (0.82, 0.810, 0.790, 1.0), 0.16, 0.40, 38.0, 0.26, True, False),
        "tp_2ply_cutaway": _build_tp_material("Mat_TP_2Ply_Cutaway", p3, terry, (0.80, 0.790, 0.770, 1.0), 0.16, 0.40, 44.0, 0.48, True, True),
        "air_pocket_glow": _build_air_pocket_glow(), "kraft_cardboard": kraft, "brake_plug_paper": plug,
        "copper_jacket": _build_ballistic_metal("Mat_50AE_CopperJacket", (0.86, 0.43, 0.22, 1.0), 0.96, 0.18, 0.55, 65.0),
        "lead_core": _build_ballistic_metal("Mat_50AE_LeadCore", (0.28, 0.29, 0.31, 1.0), 0.82, 0.46, 0.15, 90.0),
        "brass_casing": _build_ballistic_metal("Mat_50AE_BrassCasing", (0.90, 0.70, 0.28, 1.0), 0.97, 0.16, 0.52, 80.0),
        "muzzle_fireball": fireball, "muzzle_spark": spark, "muzzle_smoke": smoke, "snow_shred": snow,
    }
