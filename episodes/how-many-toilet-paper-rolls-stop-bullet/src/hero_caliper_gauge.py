"""hero_caliper_gauge.py — Live Numeric Vernier Calipers, Raised Dual-Faced 16/26 Gantry Gates & Progress Strips (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_DIR = _EP_SRC.parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_tp_rolls as R  # noqa: E402
import studio_animation as SA  # noqa: E402
import tp_contract as C  # noqa: E402

Y_L1_RAIL, Y_L2_RAIL = C.Y_RAIL1_FRONT, C.Y_RAIL2_FRONT
Z_RAIL_BOT, Z_RAIL_TOP = C.Z_RAIL_BOT, -0.0580
DECK_TRACE_Z, HAIR_Z0, HAIR_Z1 = -0.05175, -0.0517, -0.0195
MAJOR_RAIL_NUMS: tuple[int, ...] = (5, 10, 15, 20, 25)


def _load_bold_font() -> Any:
    for fp in (_EP_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:  # noqa: BLE001
                continue
    return None


def _add_box(bm: bmesh.types.BMesh, ctr: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + ctr[0], v.co.y * dims[1] + ctr[1], v.co.z * dims[2] + ctr[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            vset.update(bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, affect="EDGES", clamp_overlap=True).get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_pointer(bm: bmesh.types.BMesh, hw: float, z_base: float, z_tip: float, yf: float, yb: float, mat_idx: int) -> None:
    vs = [bm.verts.new(p) for p in ((-hw, yf, z_base), (hw, yf, z_base), (0.0, yf, z_tip), (-hw, yb, z_base), (hw, yb, z_base), (0.0, yb, z_tip))]
    up = z_tip > z_base
    faces = ((vs[0], vs[1], vs[2]) if up else (vs[0], vs[2], vs[1]), (vs[3], vs[5], vs[4]) if up else (vs[3], vs[4], vs[5]),
             (vs[0], vs[3], vs[4], vs[1]) if up else (vs[0], vs[1], vs[4], vs[3]), (vs[1], vs[4], vs[5], vs[2]) if up else (vs[1], vs[2], vs[5], vs[4]),
             (vs[2], vs[5], vs[3], vs[0]) if up else (vs[2], vs[0], vs[3], vs[5]))
    for fv in faces:
        f = bm.faces.new(fv)
        f.material_index, f.smooth = mat_idx, False


def _keyframe_val(mat: bpy.types.Material, node_name: str, keys: list[tuple[int, float]]) -> None:
    nt = mat.node_tree
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"


def _make_live_cyan_gold_mat(name: str, f_on: int, f_lock: int, em_standby: float, em_cyan: float, em_gold: float, shadow_bypass: bool = False) -> bpy.types.Material:
    """AgX-safe dual-state shader: bright ice-cyan while moving -> blazing gold lock at `f_lock`."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, v_lk, v_em, cm = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMix")
    v_lk.name, v_em.name, cm.data_type, cm.clamp_factor = "GoldLock", "EmPower", "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = (0.06, 0.86, 1.00, 1.0), (1.00, 0.62, 0.05, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.20, 0.22
    for a, b in ((v_lk.outputs[0], cm.inputs[0]), (cm.outputs[2], bsdf.inputs["Base Color"]), (cm.outputs[2], bsdf.inputs["Emission Color"]), (v_em.outputs[0], bsdf.inputs["Emission Strength"])):
        nt.links.new(a, b)
    if shadow_bypass:
        lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _keyframe_val(mat, "GoldLock", [(1, 0.0), (f_lock - 1, 0.0), (f_lock + 6, 1.0), (C.TOTAL_FRAMES, 1.0)])
    _keyframe_val(mat, "EmPower", [(1, em_standby), (max(1, f_on - 1), em_standby), (f_on + 3, em_cyan), (f_lock - 1, em_cyan), (f_lock + 6, em_gold), (C.TOTAL_FRAMES, em_gold)])
    return mat


def _make_hairline_mat(name: str, slider_obj: bpy.types.Object, z0: float, z1: float, a0: float, a1: float, f_lock: int) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, lp, tc, sep, mr = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    tc.object, mr.clamp = slider_obj, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = z0, z1, a0, a1
    v_lk, v_em, cm = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMix")
    v_lk.name, v_em.name, cm.data_type, cm.clamp_factor = "GoldLock", "EmPower", "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = (0.08, 0.84, 1.00, 1.0), (1.00, 0.60, 0.04, 1.0)
    tr, em, mx_v, mx_s = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr.inputs["Value"]), (v_lk.outputs[0], cm.inputs[0]),
                 (cm.outputs[2], em.inputs["Color"]), (v_em.outputs[0], em.inputs["Strength"]), (mr.outputs["Result"], mx_v.inputs["Fac"]),
                 (tr.outputs["BSDF"], mx_v.inputs[1]), (em.outputs["Emission"], mx_v.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]),
                 (mx_v.outputs["Shader"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    _keyframe_val(mat, "GoldLock", [(1, 0.0), (f_lock - 1, 0.0), (f_lock + 6, 1.0), (C.TOTAL_FRAMES, 1.0)])
    _keyframe_val(mat, "EmPower", [(1, 2.8), (f_lock - 1, 2.8), (f_lock + 6, 4.4), (C.TOTAL_FRAMES, 4.4)])
    return mat


def _add_3d_number(
    name: str, text: str, loc: tuple[float, float, float], size: float, mat: Any, col: Any, parent: Any,
    font_ref: Any = None, rot_euler: tuple[float, float, float] = (0.5 * math.pi, 0.0, 0.0), extrude: float = 0.0014,
) -> bpy.types.Object:
    fc = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y, fc.size, fc.extrude, fc.bevel_depth = text, "CENTER", "CENTER", size, extrude, min(0.00045, extrude * 0.30)
    if font_ref is not None:
        fc.font = font_ref
    obj = bpy.data.objects.new(name, fc)
    obj.location, obj.rotation_euler, obj.parent = Vector(loc), Euler(rot_euler, "XYZ"), parent
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _build_live_roll_counter(lane: int, slider_obj: bpy.types.Object, m_num: Any, col: Any, font_ref: Any, f_impact: int, f_lock: int, max_n: int) -> list[bpy.types.Object]:
    """Bold glowing extruded live roll numerals `1..16` / `1..26` swapped cleanly via CONSTANT visibility."""
    fn = C.bullet1_state_at if lane == 1 else C.bullet2_state_at
    windows: dict[int, list[tuple[int, int]]] = {n: [] for n in range(1, max_n + 1)}
    cur_n, win_start = 0, f_impact
    for fr in range(f_impact, C.TOTAL_FRAMES + 1):
        st = fn(float(fr))
        n = max_n if fr >= f_lock else max(1, min(max_n, int(math.ceil(max(0.01, float(st["roll_count"]))))))
        if n != cur_n:
            if cur_n > 0:
                windows[cur_n].append((win_start, fr - 1))
            cur_n, win_start = n, fr
    if cur_n > 0:
        windows[cur_n].append((win_start, C.TOTAL_FRAMES))

    # L1: apron readout pod at Y=-0.1912 (clears tp_env ribs at -0.1845!), Z=-0.104; L2: channel pod at Y=+0.1365, Z=-0.079
    loc, size, rot = ((0.0, -0.1912, -0.1040), 0.0195, (0.5 * math.pi, 0.0, 0.0)) if lane == 1 else ((0.0, 0.1365, -0.0790), 0.0165, (0.42 * math.pi, 0.0, 0.0))
    out: list[bpy.types.Object] = []
    for n, wins in windows.items():
        if wins:
            obj = _add_3d_number(f"Hero_LiveNum_L{lane}_{n:02d}", str(n), loc, size, m_num, col, slider_obj, font_ref, rot, 0.0016)
            obj.visible_shadow = False
            SA.keyframe_visibility(obj, wins, C.TOTAL_FRAMES)
            out.append(obj)
    return out


def _build_lane_caliper(lane: int, y_front: float, x_end: float, col: Any, root: Any, mp: dict[str, Any], font_ref: Any) -> dict[str, Any]:
    tag, yl = f"L{lane}", (C.Y_LANE1 if lane == 1 else C.Y_LANE2)
    z_mid, h_rail, z_slot, z_num = 0.5 * (Z_RAIL_BOT + Z_RAIL_TOP), Z_RAIL_TOP - Z_RAIL_BOT, Z_RAIL_TOP - 0.0052, Z_RAIL_BOT + 0.0068
    f_imp = int(C.EV["shot1_impact"] if lane == 1 else C.EV["shot2_impact"])
    f_on, f_lock, f_cut = f_imp, int(C.EV["lane1_stop_16"] if lane == 1 else C.EV["lane2_stop_26"]), (R.LANE1_CUT_START if lane == 1 else f_imp)

    m_fill = _make_live_cyan_gold_mat(f"Mat_CalFill_{tag}", f_on, f_lock, 0.4, 3.2, 4.8, True)
    m_ptr = _make_live_cyan_gold_mat(f"Mat_CalPtr_{tag}", f_on, f_lock, 0.4, 3.8, 5.4, True)
    m_num = _make_live_cyan_gold_mat(f"Mat_CalLiveNum_{tag}", f_imp, f_lock, 0.0, 4.4, 5.8, True)

    bm_r = bmesh.new()
    _add_box(bm_r, (0.5 * (x_end - 0.02), y_front + 0.0055, z_mid), (x_end + 0.04, 0.0110, h_rail), 0.0010, 2, 1)
    _add_box(bm_r, (0.5 * (x_end - 0.02), y_front + 0.0040, Z_RAIL_TOP - 0.0009), (x_end + 0.04, 0.0102, 0.0018), 0.0003, 1, 0)
    _add_box(bm_r, (0.5 * x_end, y_front - 0.0005, z_slot), (x_end + 0.01, 0.0012, 0.0032), 0.0, 1, 3)
    for r_num in range(1, 29):
        tx = C.LANE1_STOP_X if (r_num == 16 and lane == 1) else (C.LANE2_STOP_X if r_num == 26 else C.roll_center_x(1 if (lane == 1 and r_num <= 18) else 2, r_num - 1))
        if tx <= x_end + 0.01:
            is_maj = r_num in MAJOR_RAIL_NUMS
            th_tk = 0.0068 if is_maj else 0.0038
            _add_box(bm_r, (tx, y_front - 0.0011, z_slot - 0.0024 - 0.5 * th_tk), (0.0024 if is_maj else 0.0013, 0.0014, th_tk), 0.0, 1, 2)
    rail_obj = R.finish_mesh(f"Hero_GaugeRail_{tag}", bm_r, [mp["steel"], mp["gunmetal"], mp["silver"], mp["slot"]], col, root)

    nums = [
        _add_3d_number(f"Hero_RailNum_{tag}_{rn}", str(rn), (C.roll_center_x(1 if (lane == 1 and rn <= 18) else 2, rn - 1), y_front - 0.0018, z_num), 0.0094, mp["silver"], col, root, font_ref, extrude=0.0010)
        for rn in MAJOR_RAIL_NUMS if C.roll_center_x(1 if (lane == 1 and rn <= 18) else 2, rn - 1) <= x_end + 0.01
    ]

    bm_fb = bmesh.new()
    _add_box(bm_fb, (0.5, y_front - 0.0012, z_slot), (1.0, 0.0009, 0.0022), 0.0, 1, 0)
    # Sleek top-deck glowing lane distance progress strip (divider warm-gold for L1 16; rear-rail cyan->gold for L2 26!)
    _add_box(bm_fb, (0.5, 0.0890 if lane == 1 else 0.3520, -0.0188 if lane == 1 else -0.0166), (1.0, 0.0140 if lane == 1 else 0.0180, 0.0018), 0.0, 1, 0)
    fill_obj = R.finish_mesh(f"Hero_GaugeFill_{tag}", bm_fb, [m_fill], col, root)
    fill_obj.visible_shadow = False

    bm_s, y_cal = bmesh.new(), y_front - 0.0028
    _add_box(bm_s, (0.0, y_front + 0.0020, Z_RAIL_TOP + 0.0020), (0.0160, 0.0145, 0.0056), 0.0008, 2, 0)
    _add_box(bm_s, (0.0, y_cal, z_slot), (0.0140, 0.0024, 0.0056), 0.0005, 2, 0)
    if lane == 1:
        _add_pointer(bm_s, 0.0034, Z_RAIL_TOP + 0.0046, Z_RAIL_TOP + 0.0108, y_cal - 0.0016, y_cal + 0.0008, 2)
        _add_pointer(bm_s, 0.0038, -0.0595, -0.0720, y_cal - 0.0016, y_cal + 0.0008, 2)
        _add_box(bm_s, (0.0, -0.139, -0.0830), (0.0080, 0.104, 0.0032), 0.0005, 1, 0)
        _add_box(bm_s, (0.0, -0.1882, -0.1040), (0.0440, 0.0052, 0.0265), 0.0012, 2, 0)
        _add_box(bm_s, (0.0, -0.1894, -0.0912), (0.0448, 0.0030, 0.0018), 0.0003, 1, 2)
    slider_obj = R.finish_mesh(f"Hero_VernierSlider_{tag}", bm_s, [mp["gunmetal"], mp["steel"], m_ptr], col, root)
    if lane == 2:
        bm_gp = bmesh.new()
        _add_pointer(bm_gp, 0.0034, Z_RAIL_TOP + 0.0046, Z_RAIL_TOP + 0.0108, y_cal - 0.0016, y_cal + 0.0008, 2)
        _add_pointer(bm_gp, 0.0036, -0.0550, -0.0655, y_cal - 0.0016, y_cal + 0.0008, 2)
        _add_box(bm_gp, (0.0, 0.153, -0.0858), (0.0100, 0.032, 0.0036), 0.0005, 1, 0)
        _add_box(bm_gp, (0.0, 0.141, -0.0790), (0.0380, 0.0080, 0.0175), 0.0010, 2, 0)
        gp_obj = R.finish_mesh("Hero_SliderGlowPod_L2", bm_gp, [mp["gunmetal"], mp["steel"], m_ptr], col, slider_obj)
        SA.keyframe_visibility(gp_obj, [(1, 894), (f_imp, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    live_nums = _build_live_roll_counter(lane, slider_obj, m_num, col, font_ref, f_imp, f_lock, 16 if lane == 1 else 26)

    cut_y = yl - 0.0012
    m_deck = _make_hairline_mat(f"Mat_DeckTrace_{tag}", slider_obj, DECK_TRACE_Z - 0.012, DECK_TRACE_Z + 0.012, 0.66, 0.66, f_lock)
    m_hair = _make_hairline_mat(f"Mat_Hairline_{tag}", slider_obj, HAIR_Z0, HAIR_Z1, 0.60, 0.16, f_lock)
    bm_dt = bmesh.new()
    if lane == 1:
        _add_box(bm_dt, (0.0, y_front, -0.0500), (0.0012, 0.0006, 0.0150), 0.0, 1, 0)
        _add_box(bm_dt, (0.0, 0.5 * (y_front - 0.058), -0.0426), (0.0012, abs(-0.058 - y_front), 0.0005), 0.0, 1, 0)
        _add_box(bm_dt, (0.0, -0.058, 0.5 * (-0.0426 + DECK_TRACE_Z)), (0.0012, 0.0005, abs(-0.0426 - DECK_TRACE_Z)), 0.0, 1, 0)
        _add_box(bm_dt, (0.0, 0.5 * (-0.058 + cut_y), DECK_TRACE_Z), (0.0012, abs(cut_y - (-0.058)), 0.0005), 0.0, 1, 0)
    else:
        _add_box(bm_dt, (0.0, y_front, 0.5 * (Z_RAIL_TOP + DECK_TRACE_Z)), (0.0012, 0.0006, abs(DECK_TRACE_Z - Z_RAIL_TOP)), 0.0, 1, 0)
        _add_box(bm_dt, (0.0, 0.5 * (y_front + cut_y), DECK_TRACE_Z), (0.0012, abs(cut_y - y_front), 0.0005), 0.0, 1, 0)
    deck_obj = R.finish_mesh(f"Hero_DeckTrace_{tag}", bm_dt, [m_deck], col, slider_obj); deck_obj.visible_shadow = False

    bm_h = bmesh.new()
    _add_box(bm_h, (0.0, cut_y, 0.5 * (HAIR_Z0 + HAIR_Z1)), (0.0012, 0.0005, HAIR_Z1 - HAIR_Z0), 0.0, 1, 0)
    hair_obj = R.finish_mesh(f"Hero_Hairline_{tag}", bm_h, [m_hair], col, slider_obj); hair_obj.visible_shadow = False

    kfs = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 3)) + list(range(max(1, f_on - 2), min(C.TOTAL_FRAMES, f_on + 8))) + list(range(max(1, f_lock - 6), min(C.TOTAL_FRAMES, f_lock + 10))) + [int(f) for f in C.QA_HERO_FRAMES] + [C.TOTAL_FRAMES]))
    key_x = "lane1_x" if lane == 1 else "lane2_x"
    for fr in kfs:
        cx = max(0.0, float(C.caliper_state_at(float(fr))[key_x]))
        slider_obj.location, fill_obj.scale = Vector((cx, 0.0, 0.0)), Vector((max(0.0015, cx), 1.0, 1.0))
        slider_obj.keyframe_insert("location", frame=fr); fill_obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(slider_obj, "BEZIER"); SA.set_fcurve_interp(fill_obj, "BEZIER")
    SA.keyframe_visibility(fill_obj, [(f_on, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(deck_obj, [(f_cut, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(hair_obj, [(f_cut, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return {"rail": rail_obj, "nums": nums + live_nums, "fill": fill_obj, "slider": slider_obj, "deck_trace": deck_obj, "hairline": hair_obj}


def _build_gantry_header(bm: bmesh.types.BMesh, gx: float, mat_bezel: int, mat_gold: int, mat_gun: int, mat_post: int, span_l1: bool) -> None:
    """Sleek 14mm thin-profile dual-faced (`-Y` & `-X`) dark-anodized plaque + 4mm satin-gold bezel, clean post (`Z<=0.084m`)."""
    z0, z1, wx, wy, th, b = 0.0840, 0.1660, 0.1320, 0.1180, 0.0140, 0.0040
    zm, zh, y_f = 0.5 * (z0 + z1), z1 - z0, 0.3560
    x_s, y_s = gx - 0.5 * wx + 0.5 * th, y_f + 0.5 * th + 0.5 * (wy - th)

    # Rear gantry support post terminates cleanly at underside of housing (Z = +0.084m <= +0.160m, ZERO protrusion above top!)
    _add_box(bm, (gx, 0.368, 0.0320), (0.0240, 0.0220, 0.1040), 0.0018, 2, mat_post)
    _add_box(bm, (gx, 0.368, -0.0155), (0.0480, 0.0400, 0.0056), 0.0010, 2, mat_gold)
    _add_box(bm, (gx - 0.024, 0.368, 0.0810), (0.0680, 0.0240, 0.0060), 0.0010, 2, mat_gun)

    # Front `-Y` thin-profile plaque (14mm thick): dark anodized charcoal recessed face + 4mm non-emissive satin-gold perimeter
    _add_box(bm, (gx, y_f + 0.0008, zm), (wx - 2.0 * b, th - 0.0016, zh - 2.0 * b), 0.0006, 1, mat_bezel)
    _add_box(bm, (gx, y_f, z1 - 0.5 * b), (wx, th, b), 0.0008, 2, mat_gold)
    _add_box(bm, (gx, y_f, z0 + 0.5 * b), (wx, th, b), 0.0008, 2, mat_gold)
    _add_box(bm, (gx - 0.5 * wx + 0.5 * b, y_f, zm), (b, th, zh - 2.0 * b), 0.0008, 2, mat_gold)
    _add_box(bm, (gx + 0.5 * wx - 0.5 * b, y_f, zm), (b, th, zh - 2.0 * b), 0.0008, 2, mat_gold)

    # Side `-X` thin-profile wing (14mm thick, flush corner behind front left bezel for diagonal crane `1416`)
    _add_box(bm, (x_s + 0.0008, y_s + 0.0035, zm), (th - 0.0016, wy - 0.0070 - b, zh - 2.0 * b), 0.0006, 1, mat_bezel)
    _add_box(bm, (x_s, y_s + 0.0035, z1 - 0.5 * b), (th, wy - 0.0070, b), 0.0008, 2, mat_gold)
    _add_box(bm, (x_s, y_s + 0.0035, z0 + 0.5 * b), (th, wy - 0.0070, b), 0.0008, 2, mat_gold)
    _add_box(bm, (x_s, y_s + 0.5 * wy - 0.5 * b, zm), (th, b, zh - 2.0 * b), 0.0008, 2, mat_gold)

    # Lane 1 -> Lane 2 dark anodized gunmetal transverse bridge bar (Z=+0.062m, cleanly BELOW plaque!) + 3mm satin-gold stripe
    if span_l1:
        _add_box(bm, (gx, 0.2285, 0.0620), (0.0160, 0.2790, 0.0090), 0.0012, 2, mat_gun)
        _add_box(bm, (gx, 0.0890, 0.0200), (0.0160, 0.0160, 0.0780), 0.0012, 2, mat_gun)
        _add_box(bm, (gx, 0.2285, 0.0668), (0.0030, 0.2700, 0.0010), 0.0, 1, mat_gold)
        _add_box(bm, (gx - 0.0082, 0.2285, 0.0620), (0.0010, 0.2700, 0.0030), 0.0, 1, mat_gold)


def _build_stop_gates(col: Any, root: Any, mp: dict[str, Any], font_ref: Any) -> tuple[bpy.types.Object, bpy.types.Object, list[bpy.types.Object]]:
    m_bez, m_gold, m_gun, m_crim, m_dig = mp["brand_bezel"], mp["gold_anodized"], mp["gunmetal"], mp["crimson"], mp["digit_gold"]
    zd, z_hdr, x16, x26 = -0.0520, 0.1250, C.LANE1_STOP_X, C.LANE2_STOP_X

    bm16 = bmesh.new()
    _add_box(bm16, (x16, 0.000, zd + 0.0006), (0.0100, 0.124, 0.0012), 0.0, 1, 1)
    _add_box(bm16, (x16, 0.262, zd + 0.0006), (0.0100, 0.136, 0.0012), 0.0, 1, 1)
    _add_box(bm16, (x16, 0.089, -0.0172), (0.0180, 0.050, 0.0052), 0.0010, 2, 1)
    _add_box(bm16, (x16, 0.154, -0.0845), (0.0120, 0.080, 0.0056), 0.0009, 2, 1)
    _build_gantry_header(bm16, x16, 0, 1, 2, 2, True)
    gate16 = R.finish_mesh("Hero_Gold16_TransverseGate", bm16, [m_bez, m_gold, m_gun], col, root)

    bm26 = bmesh.new()
    _add_box(bm26, (x26, 0.262, zd + 0.0006), (0.0100, 0.136, 0.0012), 0.0, 1, 1)
    _add_box(bm26, (x26, 0.198, zd + 0.0026), (0.0180, 0.014, 0.0052), 0.0008, 2, 3)
    _build_gantry_header(bm26, x26, 0, 1, 2, 3, False)
    gate26 = R.finish_mesh("Hero_Gold26_StopGate", bm26, [m_bez, m_gold, m_gun, m_crim], col, root)

    # Bold extruded amber-gold 58mm digits proud +3.5mm outside recessed dark faces (`-Y` at 0.3506m, `-X` at gx-0.0644m)
    yf_num, ys_num = 0.3491, 0.4185
    badges = [
        _add_3d_number("Hero_GateBadge_16_Front", "16", (x16, yf_num, z_hdr), 0.058, m_dig, col, root, font_ref, (0.5 * math.pi, 0.0, 0.0), 0.0020),
        _add_3d_number("Hero_GateBadge_16_Side", "16", (x16 - 0.0659, ys_num, z_hdr), 0.058, m_dig, col, root, font_ref, (0.5 * math.pi, 0.0, -0.5 * math.pi), 0.0020),
        _add_3d_number("Hero_GateBadge_26_Front", "26", (x26, yf_num, z_hdr), 0.058, m_dig, col, root, font_ref, (0.5 * math.pi, 0.0, 0.0), 0.0020),
        _add_3d_number("Hero_GateBadge_26_Side", "26", (x26 - 0.0659, ys_num, z_hdr), 0.058, m_dig, col, root, font_ref, (0.5 * math.pi, 0.0, -0.5 * math.pi), 0.0020),
    ]
    for b_obj in badges:
        b_obj.visible_shadow = False
    return gate16, gate26, badges


def build_caliper_and_gates(scene: bpy.types.Scene, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Twin-Lane Live-Numeric Vernier Calipers, Glowing Lane Distance Strips & High-Contrast 16/26 Gantry Gates."""
    col = R.get_or_create_collection(scene, "Hero_Caliper_Gates")
    root = bpy.data.objects.new("Hero_Caliper_Gates_Root", None)
    col.objects.link(root)
    font_ref = _load_bold_font()

    mp = {
        "steel": R.get_mat(mats, ("stainless_rail", "brushed_steel", "steel"), "Mat_RailSteel_FB", (0.76, 0.78, 0.82, 1.0), 0.22, 0.94),
        "silver": R.get_mat(mats, ("brand_silver", "stainless_rail"), "Mat_RailTicks_SatinSilver", (0.86, 0.88, 0.92, 1.0), 0.22, 0.92),
        "gunmetal": R.get_mat(mats, ("gunmetal_bench", "fixture_steel", "gunmetal"), "Mat_RailGunmetal_FB", (0.055, 0.062, 0.074, 1.0), 0.32, 0.88),
        "brand_bezel": R.get_mat(mats, ("brand_bezel",), "Mat_GantryPanel_DarkBezel", (0.025, 0.028, 0.032, 1.0), 0.65, 0.22),
        "gold_anodized": R.get_mat(mats, ("gold_anodized",), "Mat_GateBezel_SatinGold", (0.78, 0.54, 0.14, 1.0), 0.24, 0.95),
        "digit_gold": R.get_mat(mats, ("gate_digit_gold", "gold_glow"), "Mat_GateDigitGold_FB", (0.95, 0.68, 0.12, 1.0), 0.20, 0.20),
        "slot": R.get_mat(mats, ("caliper_slot",), "Mat_CalSlot_Dark", (0.012, 0.015, 0.019, 1.0), 0.45, 0.85),
        "crimson": R.get_mat(mats, ("crimson_accent", "crimson"), "Mat_Gate26_Crimson", (0.60, 0.045, 0.045, 1.0), 0.26, 0.86),
    }
    mats["gold_16"], mats["gold_26"] = mp["digit_gold"], mp["digit_gold"]

    l1 = _build_lane_caliper(1, Y_L1_RAIL, 2.04, col, root, mp, font_ref)
    l2 = _build_lane_caliper(2, Y_L2_RAIL, C.LANE2_X1, col, root, mp, font_ref)
    gate16, gate26, badges = _build_stop_gates(col, root, mp, font_ref)
    return {
        "collection": col, "root": root, "lane1": l1, "lane2": l2,
        "rail_lane1": l1["rail"], "rail_lane2": l2["rail"],
        "slider_l1": l1["slider"], "slider_l2": l2["slider"],
        "fill_l1": l1["fill"], "fill_l2": l2["fill"],
        "hairline_l1": l1["hairline"], "deck_trace_l1": l1["deck_trace"],
        "hairline_l2": l2["hairline"], "deck_trace_l2": l2["deck_trace"],
        "gate_16": gate16, "gate_26": gate26, "gate_badges": badges,
        "numbers": l1["nums"] + l2["nums"] + badges,
    }
