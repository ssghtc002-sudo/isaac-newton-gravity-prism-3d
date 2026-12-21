"""hero_depth_caliper.py — V8 Live CNC Vernier Depth Caliper, 25-Bill Sub-Ticks, Progress Bar & L-Shaped Cutaway Optical Guide (<= 330 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dollars_contract as C  # noqa: E402
import dollars_materials as DMAT  # noqa: E402
import hero_clamp_and_bills as HCB_CLAMP  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

RAIL_FRONT_Y = -C.CLAMP_Y_HALF - 0.0022     # -0.1542m brushed-steel measuring rail front face
CALIPER_FRONT_Y = -C.CLAMP_Y_HALF - 0.0048  # -0.1568m vernier slider plane (clear of rail & fill bar)
HAIRLINE_Z0, HAIRLINE_Z1 = -0.0520, -0.0250  # Front-plane hairline (f<=258 locked)
CUT_HAIRLINE_Y = C.Y_CUT - 0.0012           # -0.0092m flush against cutaway bill face (f>=259)
CUT_HAIRLINE_Z0 = -C.BILL_HALF_H + 0.0002   # -0.0648m seamless 90-deg join with DeckTrace on steel platen
DECK_TRACE_Y0 = -C.CLAMP_Y_HALF - 0.0030    # -0.1550m starts cleanly inside caliper carriage
DECK_TRACE_Z = -C.BILL_HALF_H + 0.00045     # -0.06455m flush above -0.0650m lower steel platen (0 Z-fighting)


def caliper_x_at(f: float) -> float:
    """Live depth X: parked at 0.0000m for f<=84, 1:1 with bullet nose through 600, dead-stop at 0.30000m for f>=1326."""
    ff = float(f)
    if ff <= float(C.EV["front_impact"]):
        return C.STACK_X0
    if ff >= float(C.EV["bullet_dead_stop"]):
        return C.X_SCALE_600
    raw = C.clamp(C.bullet_nose_x(ff), C.STACK_X0, C.X_SCALE_600)
    return C.lerp(C.STACK_X0, raw, C.smoothstep(float(C.EV["front_impact"]), 90.0, ff)) if ff < 90.0 else raw


def _caliper_keyframes() -> list[int]:
    return sorted(set(
        list(range(1, C.TOTAL_FRAMES + 1, 2)) + list(range(78, 96)) + list(range(1316, 1345))
        + [int(f) for f in C.QA_HERO_FRAMES] + [C.TOTAL_FRAMES]
    ))


def _add_pointer_prism(
    bm: bmesh.types.BMesh, hw: float, z_base: float, z_tip: float, y_front: float, y_back: float, mat_idx: int,
) -> None:
    """Crisp CNC-beveled triangular pointer dart centered on X=0 (outward normals for up & down orientations)."""
    vs = [bm.verts.new(p) for p in (
        (-hw, y_front, z_base), (hw, y_front, z_base), (0.0, y_front, z_tip),
        (-hw, y_back, z_base), (hw, y_back, z_base), (0.0, y_back, z_tip),
    )]
    up = z_tip > z_base
    faces = (
        (vs[0], vs[1], vs[2]) if up else (vs[0], vs[2], vs[1]),
        (vs[3], vs[5], vs[4]) if up else (vs[3], vs[4], vs[5]),
        (vs[0], vs[3], vs[4], vs[1]) if up else (vs[0], vs[1], vs[4], vs[3]),
        (vs[1], vs[4], vs[5], vs[2]) if up else (vs[1], vs[2], vs[5], vs[4]),
        (vs[2], vs[5], vs[3], vs[0]) if up else (vs[2], vs[0], vs[3], vs[5]),
    )
    vset = set(vs)
    for fv in faces:
        f = bm.faces.new(fv)
        f.material_index, f.smooth = mat_idx, False
    edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
    if edges:
        vset.update(bmesh.ops.bevel(bm, geom=edges, offset=0.00018, segments=1, affect="EDGES", clamp_overlap=True).get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, False


def _make_live_emissive_mat(
    name: str, col_cyan: tuple[float, float, float, float], col_gold: tuple[float, float, float, float],
    em_standby: float, em_cyan: float, em_gold: float,
) -> bpy.types.Material:
    """AgX-safe dual-state gauge shader: electric cyan while penetrating -> molten amber-gold lock at f=1326..1334."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    v_lock, v_em = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_lock.name, v_lock.label, v_lock.outputs[0].default_value = "Lock600", "Lock600", 0.0
    v_em.name, v_em.label, v_em.outputs[0].default_value = "EmPower", "EmPower", em_standby

    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = col_cyan, col_gold
    nt.links.new(v_lock.outputs[0], cm.inputs[0])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(cm.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(v_em.outputs[0], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.25, 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    DMAT._keyframe_node_val(mat, "Lock600", [(1, 0.0), (1325, 0.0), (1334, 1.0), (C.TOTAL_FRAMES, 1.0)])
    DMAT._keyframe_node_val(
        mat, "EmPower",
        [(1, em_standby), (83, em_standby), (90, em_cyan), (1325, em_cyan), (1334, em_gold), (C.TOTAL_FRAMES, em_gold)],
    )
    return mat


def _make_hairline_mat(
    name: str, slider_obj: bpy.types.Object, z0: float, z1: float, a0: float, a1: float, em_c: float = 2.4, em_g: float = 3.6,
) -> bpy.types.Material:
    """Feathered local-space optical guide shader (shadow-bypass, cyan->gold lock at f=1326..1334)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, lp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath")
    tc, sep, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    tc.object, mr.clamp = slider_obj, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = z0, z1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a0, a1
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    v_lock, v_em = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_lock.name, v_lock.label, v_lock.outputs[0].default_value = "Lock600", "Lock600", 0.0
    v_em.name, v_em.label, v_em.outputs[0].default_value = "EmPower", "EmPower", em_c
    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = (0.08, 0.80, 1.00, 1.0), (1.00, 0.58, 0.05, 1.0)
    nt.links.new(v_lock.outputs[0], cm.inputs[0])

    tr, em = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(cm.outputs[2], em.inputs["Color"])
    nt.links.new(v_em.outputs[0], em.inputs["Strength"])
    mx_vis, mx_sh = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mx_vis.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mx_vis.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    nt.links.new(mx_vis.outputs["Shader"], mx_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])

    DMAT._keyframe_node_val(mat, "Lock600", [(1, 0.0), (1325, 0.0), (1334, 1.0), (C.TOTAL_FRAMES, 1.0)])
    DMAT._keyframe_node_val(mat, "EmPower", [(1, em_c), (1325, em_c), (1334, em_g), (C.TOTAL_FRAMES, em_g)])
    return mat


def build_depth_caliper(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 25-bill sub-ticks, recessed live progress bar, CNC vernier slider & L-shaped cutaway optical guide."""
    clamp_root = local_roots["clamp"]
    mat_slot = DMAT._make_simple_pbr("Mat_DepthGauge_Slot", (0.014, 0.017, 0.021, 1.0), 0.84, 0.44)
    mat_fill = _make_live_emissive_mat(
        "Mat_DepthGauge_LiveFill", (0.08, 0.78, 1.00, 1.0), (1.00, 0.56, 0.04, 1.0), 2.6, 2.6, 4.2,
    )
    mat_ptr = _make_live_emissive_mat(
        "Mat_DepthGauge_Pointer", (0.10, 0.84, 1.00, 1.0), (1.00, 0.60, 0.05, 1.0), 0.35, 3.2, 5.0,
    )
    mats["depth_slot"], mats["depth_fill"], mats["depth_pointer"] = mat_slot, mat_fill, mat_ptr

    # 1. Fine 25-bill sub-ticks (0 + 25, 75..675 complementing existing 50 & 100 graduations)
    bm_st = bmesh.new()
    HCB_CLAMP.add_box(bm_st, (C.STACK_X0, RAIL_FRONT_Y, -0.0734), (0.0012, 0.0010, 0.0058), 0.0, 1, 0)
    for b_num in range(25, 700, 50):
        HCB_CLAMP.add_box(bm_st, (C.scale_mark_x(b_num), RAIL_FRONT_Y, -0.0720), (0.00065, 0.0010, 0.0030), 0.0, 1, 0)
    subticks = HCB_CLAMP.finish_mesh("Hero_DepthScale_SubTicks", bm_st, [mats["scale_etch"]], col, clamp_root)

    # 2. Recessed dark milled channel along upper rim of steel measuring rail (Z = -0.0703..-0.0671)
    bm_sl = bmesh.new()
    slot_len = C.STACK_LEN_X + 0.0050
    HCB_CLAMP.add_box(bm_sl, (C.STACK_CX, RAIL_FRONT_Y - 0.0004, -0.0687), (slot_len, 0.0008, 0.0032), 0.0, 1, 0)
    HCB_CLAMP.add_box(bm_sl, (C.STACK_CX, RAIL_FRONT_Y - 0.0007, -0.06685), (slot_len + 0.003, 0.0014, 0.00065), 0.00015, 1, 1)
    HCB_CLAMP.add_box(bm_sl, (C.STACK_CX, RAIL_FRONT_Y - 0.0007, -0.07050), (slot_len + 0.003, 0.0014, 0.00065), 0.00015, 1, 1)
    for ex in (C.STACK_X0 - 0.0032, C.STACK_X1 + 0.0032):
        HCB_CLAMP.add_box(bm_sl, (ex, RAIL_FRONT_Y - 0.0007, -0.0687), (0.0016, 0.0014, 0.0042), 0.0002, 1, 1)
    slot_obj = HCB_CLAMP.finish_mesh("Hero_DepthGauge_Slot", bm_sl, [mat_slot, mats["clamp_gunmetal"]], col, clamp_root)

    # 3. Live glowing progress fill bar anchored at X = STACK_X0
    bm_fb = bmesh.new()
    HCB_CLAMP.add_box(bm_fb, (0.5, RAIL_FRONT_Y - 0.00095, -0.0687), (1.0, 0.0006, 0.0018), 0.0, 1, 0)
    fill_obj = HCB_CLAMP.finish_mesh("Hero_DepthGauge_FillBar", bm_fb, [mat_fill], col, clamp_root)
    fill_obj.location = Vector((C.STACK_X0, 0.0, 0.0))

    # 4. Sliding CNC-beveled vernier caliper carriage, knurled thumb-lock & dual luminous pointer needles
    bm_s = bmesh.new()
    HCB_CLAMP.add_box(bm_s, (0.0, -C.CLAMP_Y_HALF + 0.0002, -0.0631), (0.0096, 0.0112, 0.0070), bev=0.0007, segs=2, mat_idx=0)
    HCB_CLAMP.add_box(bm_s, (0.0, CALIPER_FRONT_Y + 0.0002, -0.0686), (0.0092, 0.0018, 0.0046), bev=0.0004, segs=2, mat_idx=0)
    for sx in (-0.0049, 0.0049):
        HCB_CLAMP.add_box(bm_s, (sx, -C.CLAMP_Y_HALF - 0.0004, -0.0631), (0.0010, 0.0096, 0.0054), bev=0.0002, segs=1, mat_idx=1)
    HCB_CLAMP.add_box(bm_s, (0.0, CALIPER_FRONT_Y - 0.0007, -0.0652), (0.0032, 0.0005, 0.0108), 0.0, 1, 3)

    ky = -C.CLAMP_Y_HALF + 0.0008
    HCB_CLAMP.add_cyl(bm_s, (0.0, ky, -0.0596), (0.0, ky, -0.0578), 0.0031, 0.0026, 20, 0)
    HCB_CLAMP.add_cyl(bm_s, (0.0, ky, -0.0578), (0.0, ky, -0.0562), 0.0017, 0.0017, 16, 1)
    HCB_CLAMP.add_cyl(bm_s, (0.0, ky, -0.0562), (0.0, ky, -0.0532), 0.0036, 0.0035, 24, 1)
    for k in range(12):
        a = (2.0 * math.pi * k) / 12.0
        HCB_CLAMP.add_box(bm_s, (0.00355 * math.cos(a), ky + 0.00355 * math.sin(a), -0.0547), (0.00045, 0.00045, 0.0024), 0.0, 1, 1)

    _add_pointer_prism(bm_s, 0.0023, -0.0706, -0.0778, CALIPER_FRONT_Y - 0.0011, CALIPER_FRONT_Y + 0.0008, mat_idx=2)
    _add_pointer_prism(bm_s, 0.0023, -0.0598, -0.0522, CALIPER_FRONT_Y - 0.0011, CALIPER_FRONT_Y + 0.0006, mat_idx=2)
    HCB_CLAMP.add_box(bm_s, (0.0, CALIPER_FRONT_Y - 0.0009, -0.0652), (0.0009, 0.0006, 0.0110), 0.0, 1, 2)
    slider_obj = HCB_CLAMP.finish_mesh(
        "Hero_DepthGauge_Slider", bm_s, [mats["clamp_gunmetal"], mats["clamp_steel"], mat_ptr, mat_slot], col, clamp_root,
    )

    # 5a. Locked f<=258 front-plane hairline (zero regression on locked 0098/0175!)
    mat_hair_front = _make_hairline_mat("Mat_DepthGauge_Hairline_Front", slider_obj, HAIRLINE_Z0, HAIRLINE_Z1, 0.46, 0.14)
    bm_hf = bmesh.new()
    HCB_CLAMP.add_box(bm_hf, (0.0, CALIPER_FRONT_Y - 0.0002, 0.5 * (HAIRLINE_Z0 + HAIRLINE_Z1)), (0.0007, 0.0004, HAIRLINE_Z1 - HAIRLINE_Z0), 0.0, 1, 0)
    hair_front = HCB_CLAMP.finish_mesh("Hero_DepthGauge_Hairline_Front", bm_hf, [mat_hair_front], col, slider_obj)
    hair_front.visible_shadow = False

    # 5b. V8 L-shaped optical guide for cutaway beats (f>=259): DeckTrace across platen + flush cutaway-plane Hairline!
    mat_deck = _make_hairline_mat("Mat_DepthGauge_DeckTrace", slider_obj, DECK_TRACE_Z - 0.005, DECK_TRACE_Z + 0.005, 0.62, 0.62, 2.8, 4.0)
    mat_hair = _make_hairline_mat("Mat_DepthGauge_Hairline", slider_obj, CUT_HAIRLINE_Z0, HAIRLINE_Z1, 0.56, 0.18, 2.6, 3.8)
    mats["depth_hairline"], mats["depth_decktrace"] = mat_hair, mat_deck

    bm_dt = bmesh.new()
    dt_len = CUT_HAIRLINE_Y - DECK_TRACE_Y0 + 0.0002
    HCB_CLAMP.add_box(bm_dt, (0.0, 0.5 * (DECK_TRACE_Y0 + CUT_HAIRLINE_Y) + 0.0001, DECK_TRACE_Z), (0.0008, dt_len, 0.0006), 0.0, 1, 0)
    deck_obj = HCB_CLAMP.finish_mesh("Hero_DepthGauge_DeckTrace", bm_dt, [mat_deck], col, slider_obj)
    deck_obj.visible_shadow = False

    bm_h = bmesh.new()
    HCB_CLAMP.add_box(bm_h, (0.0, CUT_HAIRLINE_Y, 0.5 * (CUT_HAIRLINE_Z0 + HAIRLINE_Z1)), (0.0008, 0.0004, HAIRLINE_Z1 - CUT_HAIRLINE_Z0), 0.0, 1, 0)
    hair_obj = HCB_CLAMP.finish_mesh("Hero_DepthGauge_Hairline", bm_h, [mat_hair], col, slider_obj)
    hair_obj.visible_shadow = False

    for fr in _caliper_keyframes():
        cx = caliper_x_at(float(fr))
        slider_obj.location = Vector((cx, 0.0, 0.0))
        slider_obj.keyframe_insert("location", frame=fr)
        fill_obj.scale = Vector((max(0.001, cx - C.STACK_X0), 1.0, 1.0))
        fill_obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(slider_obj, "BEZIER")
    SA.set_fcurve_interp(fill_obj, "BEZIER")
    f_imp, f_cut = C.EV["front_impact"] + 1, C.EV["cutaway_open"]
    SA.keyframe_visibility(fill_obj, [(f_imp, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hair_front, [(f_imp, f_cut - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(deck_obj, [(f_cut, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hair_obj, [(f_cut, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {
        "subticks": subticks, "slot": slot_obj, "fill_bar": fill_obj,
        "slider": slider_obj, "hairline": hair_obj, "deck_trace": deck_obj, "hairline_front": hair_front,
    }


def audit_depth_caliper(built: dict[str, Any]) -> list[str]:
    """Verify V8 caliper sync, 0-parallax Beat 2B (740/890), lifted Beat 3B (1340) & L-shaped cutaway hairline (1020/1465)."""
    cal = built.get("caliper")
    if not cal:
        return ["missing_depth_caliper"]
    errs: list[str] = []
    scene, cam = built["scene"], built["camera"]
    slider, fill_bar, hair, deck = cal["slider"], cal["fill_bar"], cal["hairline"], cal["deck_trace"]
    sh_mm, sw_mm = 36.0, 36.0 * (float(C.RES_X) / float(C.RES_Y))

    xs_stop = {}
    for fr in (1326, 1339, 1340, 1341):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        xs_stop[fr] = float(slider.matrix_world.translation.x)
    vel_1340 = abs(xs_stop[1341] - xs_stop[1339])
    err_600_mm = abs(xs_stop[1340] - C.X_SCALE_600) * 1000.0
    print(f"  [V8 CALIPER LOCK] x1326={xs_stop[1326]:.5f}m x1340={xs_stop[1340]:.5f}m (err={err_600_mm:.3f}mm) vel_1339_1341={vel_1340:.6f}m", flush=True)
    if err_600_mm > 0.05 or vel_1340 > 1e-6:
        errs.append(f"caliper_lock_fail(err={err_600_mm:.3f}mm,vel={vel_1340:.6f}m)")

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        sx, fx, bx, exp_x = float(slider.matrix_world.translation.x), float(fill_bar.scale.x), C.bullet_nose_x(float(f)), caliper_x_at(float(f))
        pose = C.camera_pose_at(float(f))
        loc, tgt, lens, roll = tuple(cam.matrix_world.translation), pose["tgt"], float(cam.data.lens), float(pose["roll_deg"])
        nx, ny, nd = QA.project_world_to_ndc((sx, CALIPER_FRONT_Y, -0.0645), loc, tgt, lens, roll, sh_mm, sw_mm)
        bnx, bny, _ = QA.project_world_to_ndc((bx, 0.0, 0.0), loc, tgt, lens, roll, sh_mm, sw_mm)
        print(f"  [V8 CALIPER f={f:4d}] slider_x={sx:+.5f}m nose_x={bx:+.5f}m fill={fx:.4f}m sld=({nx:+.3f},{ny:+.3f}) bul=({bnx:+.3f},{bny:+.3f}) dx={abs(bnx-nx):.4f}", flush=True)
        if f <= C.EV["front_impact"] and abs(sx - C.STACK_X0) > 1e-5:
            errs.append(f"caliper_not_parked_f{f}:{sx:.5f}")
        if abs(sx - exp_x) > 0.00015:
            errs.append(f"caliper_drift_f{f}(got={sx:.5f},exp={exp_x:.5f})")
        if f in (290, 415, 515, 740, 890, 1020, 1340, 1465) and (nd < 0.10 or abs(nx) > 0.92 or not (-0.90 <= ny <= 0.85)):
            errs.append(f"caliper_ndc_clip_f{f}(x={nx:+.3f},y={ny:+.3f})")
        if f in (740, 890):
            if abs(bnx - nx) > 0.025 or abs(nx) > 0.12:
                errs.append(f"beat2b_parallax_f{f}(dx={abs(bnx-nx):.4f},nx_sld={nx:+.3f})")
        if f == 1340:
            s6b_y = QA.project_world_to_ndc((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0851), loc, tgt, lens, roll, sh_mm, sw_mm)[1]
            b_rx = QA.project_world_to_ndc((0.2327, C.BRAND_POS[1], -0.1256), loc, tgt, lens, roll, sh_mm, sw_mm)[0]
            print(f"  [V8 BEAT3B f=1340] bulY={bny:+.3f} (in +0.14..+0.28) | scale600_botY={s6b_y:+.3f} (>=-0.44, sub@-0.562) | brandTxtRx={b_rx:+.3f} (<=-1.00)", flush=True)
            if not (0.14 <= bny <= 0.28) or s6b_y < -0.44 or b_rx > -1.00:
                errs.append(f"beat3b_f1340_frame(bulY={bny:+.3f},s6b={s6b_y:+.3f},bRx={b_rx:+.3f})")
        if f in (1020, 1465):
            htx, hty, _ = QA.project_world_to_ndc((sx, CUT_HAIRLINE_Y, HAIRLINE_Z1), loc, tgt, lens, roll, sh_mm, sw_mm)
            cnx, _, _ = QA.project_world_to_ndc((bx, C.Y_CUT, 0.0), loc, tgt, lens, roll, sh_mm, sw_mm)
            dx_cut, dx_ax = abs(htx - cnx), abs(htx - bnx)
            print(f"  [V8 L-GUIDE f={f:4d}] hair_top=({htx:+.4f},{hty:+.4f}) cut_nose_x={cnx:+.4f} dx_cut={dx_cut:.4f} (<=0.004) dx_axis={dx_ax:.4f}", flush=True)
            if dx_cut > 0.004:
                errs.append(f"lguide_hairline_parallax_f{f}(dx_cut={dx_cut:.4f}>0.004)")
        b_vec = Vector((bx, 0.0, 0.0)) - cam.matrix_world.translation
        if b_vec.length > 0.05:
            hit, _hl, _hn, _hi, hobj, _hm = scene.ray_cast(dg, cam.matrix_world.translation, b_vec.normalized(), distance=b_vec.length - 0.015)
            if hit and hobj in (hair, deck):
                errs.append(f"hairline_occludes_bullet_f{f}")
    return errs
