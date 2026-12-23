"""v37_gun_and_rewind.py — V37 Custom $2,500 Two-Tone Competition Glock Upgrade & Tritium Night Sights (<= 250 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402


def _load_gun_contract() -> tuple[int, list[tuple[int, int]]]:
    try:
        import v35_contract as C  # type: ignore[import-not-found]
        return int(getattr(C, "TOTAL_FRAMES", 1188)), list(getattr(C, "GUN_VIS_WINDOWS", ((1, 52), (295, 345), (464, 514))))
    except Exception:
        return 1188, [(1, 52), (295, 345), (464, 514)]


def _new_bsdf(name: str) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"; nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf


def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for key, val in kwargs.items():
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val


def _obj_vec(nt: Any, target_obj: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = target_obj
    return tc.outputs["Object"]


def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, val in enumerate((a, b, c)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            nd.inputs[i].default_value = float(val)
        else:
            nt.links.new(val, nd.inputs[i])
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, clamp: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = clamp
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = f0, f1
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, nd.inputs["Value"])
    return nd.outputs["Result"]


def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    """Blender 5.3 safe RGBA ShaderNodeMix (inputs[6],[7] -> outputs[2])."""
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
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
    nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, nd.inputs["Vector"])
    return nd


def _wire_ao(nt: Any, col: Any, bsdf: Any, dist: float, lo: float) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, dist
    if isinstance(col, tuple):
        ao.inputs["Color"].default_value = col
    else:
        nt.links.new(col, ao.inputs["Color"])
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, True), blend="MULTIPLY"), bsdf.inputs["Base Color"])


def _wire_bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(height, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def _assign_mat(obj: Any, mat: bpy.types.Material) -> None:
    """In-place slot replacement preserving Blender 5.3 face material indices."""
    if obj is None or getattr(obj, "data", None) is None:
        return
    if len(obj.data.materials) > 0:
        for idx in range(len(obj.data.materials)):
            obj.data.materials[idx] = mat
    else:
        obj.data.materials.append(mat)


def _make_pvd_slide_mat(target: Any) -> bpy.types.Material:
    """Midnight-Graphite / Titanium-Blue PVD slide (0.025, 0.032, 0.048), Met 0.95, Rough 0.22, noise-masked chrome bevels."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockSlide_PVD")
    vec, geom, mp = _obj_vec(nt, target), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 14.0, 14.0); nt.links.new(vec, mp.inputs["Vector"])
    ns_b, ns_o, ns_w = _noise(nt, mp.outputs["Vector"], 220.0, 7.0, 0.55), _noise(nt, vec, 48.0, 5.0, 0.52), _noise(nt, vec, 250.0, 6.0, 0.62)
    base = _mix_rgba(nt, ns_b.outputs["Fac"], (0.021, 0.027, 0.041, 1.0), (0.029, 0.037, 0.055, 1.0))
    # Noise-masked silver-chrome edge highlights (ZERO uniform white bands)
    pt_m = _mr(nt, geom.outputs["Pointiness"], 0.525, 0.575, 0.0, 1.0, True)
    brk = _mr(nt, ns_w.outputs["Fac"], 0.50, 0.84, 0.0, 1.0, True)
    edge_w = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", pt_m, brk, clamp=True), 0.56, clamp=True)
    _wire_ao(nt, _mix_rgba(nt, edge_w, base, (0.50, 0.54, 0.60, 1.0)), bsdf, dist=0.016, lo=0.44)
    _set_bsdf(bsdf, Metallic=0.95, Anisotropic=0.52)
    r_mix = _math(nt, "MULTIPLY_ADD", ns_b.outputs["Fac"], 0.55, _math(nt, "MULTIPLY", ns_o.outputs["Fac"], 0.45), clamp=True)
    nt.links.new(_mr(nt, r_mix, 0.20, 0.80, 0.19, 0.25, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, ns_b.outputs["Fac"], bsdf, 0.055, 0.00007)
    return mat


def _make_bronze_frame_mat(target: Any) -> bpy.types.Material:
    """Warm Burnt-Bronze / Desert-Tan stippled polymer frame (0.24, 0.14, 0.065), Met 0.05, Rough 0.52."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockFrame_Bronze")
    vec = _obj_vec(nt, target); ns = _noise(nt, vec, 210.0, 6.0, 0.55)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = 540.0, 0.22
    nt.links.new(vec, vor.inputs["Vector"])
    _wire_ao(nt, _mix_rgba(nt, ns.outputs["Fac"], (0.215, 0.125, 0.056, 1.0), (0.265, 0.155, 0.074, 1.0)), bsdf, dist=0.018, lo=0.40)
    _set_bsdf(bsdf, Metallic=0.05, IOR=1.49, **{"Specular IOR Level": 0.28, "Coat Weight": 0.0})
    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.48, 0.56, True), bsdf.inputs["Roughness"])
    stip = _math(nt, "MULTIPLY_ADD", vor.outputs["Distance"], 0.72, _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.28), clamp=True)
    _wire_bump(nt, stip, bsdf, 0.46, 0.00038)
    return mat


def _make_gold_tin_barrel_mat(target: Any) -> bpy.types.Material:
    """Gleaming Gold Titanium-Nitride (TiN) match barrel (0.88, 0.62, 0.16), Met 0.98, Rough 0.14."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockBarrel_GoldTiN")
    vec, mp = _obj_vec(nt, target), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 2.0, 2.0); nt.links.new(vec, mp.inputs["Vector"])
    ns = _noise(nt, mp.outputs["Vector"], 170.0, 6.0, 0.50)
    _wire_ao(nt, _mix_rgba(nt, ns.outputs["Fac"], (0.84, 0.58, 0.14, 1.0), (0.92, 0.66, 0.19, 1.0)), bsdf, dist=0.012, lo=0.56)
    _set_bsdf(bsdf, Metallic=0.98, Anisotropic=0.58, **{"Coat Weight": 0.10, "Coat Roughness": 0.08})
    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.11, 0.17, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.04, 0.00005)
    return mat


def _make_crimson_trigger_mat(target: Any) -> bpy.types.Material:
    """Clean satin-anodized crimson competition trigger (0.48, 0.015, 0.012), Met 0.28, Rough 0.46 (zero blue mirror streaks)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V37_GlockTrigger_Crimson")
    ns = _noise(nt, _obj_vec(nt, target), 300.0, 6.0, 0.52)
    col = (0.48, 0.015, 0.012, 1.0)
    _set_bsdf(bsdf, Metallic=0.28, Roughness=0.46, Anisotropic=0.0,
              **{"Base Color": col, "Specular IOR Level": 0.32, "Coat Weight": 0.0})
    _wire_ao(nt, col, bsdf, dist=0.010, lo=0.58)
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.035, 0.00004)
    return mat


def _make_brand_silver_mat() -> bpy.types.Material:
    """Razor-crisp neutral matte-silver GOYAL S MO engraving (0.86, 0.88, 0.92), Emission 0.15 floor (zero neon bloom)."""
    mat, _nt, _out, bsdf = _new_bsdf("Mat_V37_BrandEngraved_Silver")
    col = (0.86, 0.88, 0.92, 1.0)
    _set_bsdf(bsdf, **{"Base Color": col, "Metallic": 0.22, "Roughness": 0.44, "Specular IOR Level": 0.34,
                       "Emission Color": col, "Emission Strength": 0.15})
    return mat


def _make_tritium_mat(name: str, rgb: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(strength)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def _compute_sight_positions(slide: bpy.types.Object) -> tuple[Vector, Vector, Vector]:
    """Align 1 front & 2 rear tritium sight dots strictly to the slide mesh's actual top sight posts / bounding box."""
    bb = [Vector(c) for c in slide.bound_box]
    x0, x1, y0, y1, z1 = min(p.x for p in bb), max(p.x for p in bb), min(p.y for p in bb), max(p.y for p in bb), max(p.z for p in bb)
    x_mid, y_mid = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    front_pos = Vector((x0 + 0.95 * (x1 - x0), y_mid, z1 - 0.0010))
    rear_l, rear_r = Vector((x0 + 0.055 * (x1 - x0), y_mid - 0.0034, z1 - 0.00065)), Vector((x0 + 0.055 * (x1 - x0), y_mid + 0.0034, z1 - 0.00065))
    verts = [v.co for v in getattr(slide.data, "vertices", ())]
    if verts:
        z_top = max(v.z for v in verts)
        f_pts = [v for v in verts if v.z >= z_top - 0.0042 and v.x > x_mid + 0.025]
        if f_pts:
            front_pos = Vector((0.5 * (min(v.x for v in f_pts) + max(v.x for v in f_pts)),
                                0.5 * (min(v.y for v in f_pts) + max(v.y for v in f_pts)), max(v.z for v in f_pts) - 0.00018))
        r_pts = [v for v in verts if v.z >= z_top - 0.0024 and v.x < x_mid - 0.025]
        if r_pts:
            rx, rz = 0.5 * (min(v.x for v in r_pts) + max(v.x for v in r_pts)), max(v.z for v in r_pts) - 0.00065
            r_neg, r_pos = [v.y for v in r_pts if v.y < y_mid - 0.0010], [v.y for v in r_pts if v.y > y_mid + 0.0010]
            yl = 0.5 * (min(r_neg) + max(r_neg)) if r_neg else (y_mid - 0.0034)
            yr = 0.5 * (min(r_pos) + max(r_pos)) if r_pos else (y_mid + 0.0034)
            rear_l, rear_r = Vector((rx, yl, rz)), Vector((rx, yr, rz))
    return front_pos, rear_l, rear_r


def _make_sight_dot(name: str, loc: Vector, radius: float, scale_xyz: tuple[float, float, float],
                    mat: bpy.types.Material, col: Any, slide: bpy.types.Object, vis_windows: list[tuple[int, int]], tf: int) -> bpy.types.Object:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=radius)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale_xyz[0], v.co.y * scale_xyz[1], v.co.z * scale_xyz[2]))
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)  # append BEFORE bm.to_mesh (Blender 5.3)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.location, obj.visible_shadow = slide, loc.copy(), False
    col.objects.link(obj); SA.keyframe_visibility(obj, vis_windows, total_frames=tf)
    return obj


def upgrade_v37_tactical_gun(col: Any, gun: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Upgrade Glock 17 into a $2,500 Custom Two-Tone Competition Glock with 3 glowing tritium night sights."""
    tf, vis_wins = _load_gun_contract()
    slide, frame, barrel, trigger, brand = gun.get("slide"), gun.get("frame"), gun.get("barrel"), gun.get("trigger"), gun.get("brand")
    gun_root = gun.get("gun_root") or local_root
    m_slide = _make_pvd_slide_mat(slide or gun_root or local_root)
    m_frame = _make_bronze_frame_mat(gun_root or frame or local_root)
    m_barrel = _make_gold_tin_barrel_mat(barrel or gun_root or local_root)
    m_trigger = _make_crimson_trigger_mat(trigger or gun_root or local_root)
    m_brand = _make_brand_silver_mat()
    for obj, mat in ((slide, m_slide), (frame, m_frame), (barrel, m_barrel), (trigger, m_trigger), (brand, m_brand)):
        _assign_mat(obj, mat)
    m_front = _make_tritium_mat("Mat_V37_TritiumFront_Lime", (0.18, 1.0, 0.12), 4.5)
    m_rear = _make_tritium_mat("Mat_V37_TritiumRear_Amber", (1.0, 0.35, 0.04), 3.0)
    sight_dots: list[bpy.types.Object] = []
    if slide is not None:
        fp, rl, rr = _compute_sight_positions(slide)
        sight_dots = [
            _make_sight_dot("Hero_V37_TritiumFrontDot", fp, 0.00125, (1.35, 1.0, 1.0), m_front, col, slide, vis_wins, tf),
            _make_sight_dot("Hero_V37_TritiumRearDot_L", rl, 0.00112, (1.15, 1.0, 1.0), m_rear, col, slide, vis_wins, tf),
            _make_sight_dot("Hero_V37_TritiumRearDot_R", rr, 0.00112, (1.15, 1.0, 1.0), m_rear, col, slide, vis_wins, tf),
        ]
    return {
        "materials": {"slide": m_slide, "frame": m_frame, "barrel": m_barrel, "trigger": m_trigger,
                      "brand": m_brand, "tritium_front": m_front, "tritium_rear": m_rear},
        "sight_dots": sight_dots,
        "front_sight": sight_dots[0] if sight_dots else None,
        "rear_sights": sight_dots[1:] if len(sight_dots) == 3 else [],
    }
