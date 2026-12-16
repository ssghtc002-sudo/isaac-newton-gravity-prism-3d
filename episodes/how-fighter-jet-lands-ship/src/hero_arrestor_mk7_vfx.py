"""hero_arrestor_mk7_vfx.py — Wires #1-#4 (0.000mm Wire #3 Lock), Accurate Below-Deck Routing & Cutaway Mk 7 (Ep #17, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import cc0_assets as cc0
import hero_arrestor_mk7_cyl as MK7C
import hero_arrestor_vfx as HVFX
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
WIRE_RAD = 0.028
SHEAVE_YS = (-0.88, -0.68, -0.48, -0.28, 0.28, 0.48, 0.68, 0.88)
_make_obj = MK7C.make_obj


def _make_unit_tube_x(col: Any, name: str, radius: float, segs: int, mat: Any, parent: Any = None) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=1.0, matrix=Matrix.Translation((0.5, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    return _make_obj(col, name, bm, [mat], parent, smooth=True)


def _orient_unit_x(obj: Any, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> float:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    dist = max(1e-4, math.sqrt(dx * dx + dy * dy + dz * dz))
    obj.location, obj.scale = Vector(p0), (dist, 1.0, 1.0)
    obj.rotation_euler = Euler((0.0, -math.atan2(dz, math.hypot(dx, dy)), math.atan2(dy, dx)), "XYZ")
    return dist


def _dup_glb(col: Any, src_root: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], scale: float | tuple[float, float, float], parent: Any = None) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.12
    if parent is not None: dup.parent = parent
    dup.location, dup.scale = Vector(loc), (scale if isinstance(scale, tuple) else (scale, scale, scale))
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(dup)
    for ch in src_root.children:
        cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", dup; col.objects.link(cp)
    return dup


def _rebind_glb_mat(root: Any, mat: Any) -> None:
    for ch in root.children:
        if ch.type == "MESH":
            for p in ch.data.polygons: p.use_smooth = True
            if ch.data.materials:
                for i in range(len(ch.data.materials)): ch.data.materials[i] = mat
            else:
                ch.data.materials.append(mat)


def _build_curved_jaw_wrap(col: Any, mat: Any) -> Any:
    """Sculpted curved braided-steel cable wrap arc seated tightly inside forged J-hook C-throat (zero collar glitch)."""
    bm = bmesh.new()
    n_u, segs, r_w, rings = 17, 20, WIRE_RAD * 1.04, []
    for iu in range(n_u):
        t = -1.0 + 2.0 * iu / (n_u - 1)
        y, x = 0.14 * t, -0.022 * (t * t)
        tx, ty = -0.044 * t, 0.14
        tl = math.hypot(tx, ty)
        nx, ny = ty / tl, -tx / tl
        rv = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)
            rv.append(bm.verts.new((x + r_w * ca * nx, y + r_w * ca * ny, r_w * sa)))
        rings.append(rv)
    for iu in range(n_u - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[iu][j], rings[iu + 1][j], rings[iu + 1][jn], rings[iu][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _make_obj(col, "Hero_Wire3_JawWrap", bm, [mat], smooth=True)


def _build_wires_and_fairleads(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Wires #1-#4, deck fairleads, overhead deflector sheaves & clean vertical drops into Mk 7 bank (ZERO pipe-slicing cross-wires!)."""
    fl_tpl = cc0.import_3d_asset(ASSETS_DIR / "mk7_fairlead_pulley_cad.glb", root_name="Hero_Fairlead_W1_Port", collection=col, ground_z0=False)
    _rebind_glb_mat(fl_tpl, mats["mk7_sheave_castiron"])
    fl_tpl.location, fl_tpl.scale = Vector((C.WIRE_X[0], C.WIRE_HALF_SPAN_Y, 0.052)), (1.42, 1.42, 1.42)
    wire3_fairleads: list[Any] = []
    bm_fh = bmesh.new()
    for idx, wx in enumerate(C.WIRE_X, start=1):
        z_wire = 0.064 if idx == 1 else C.WIRE_Z
        for s_nm, sy in (("Port", C.WIRE_HALF_SPAN_Y), ("Stbd", -C.WIRE_HALF_SPAN_Y)):
            fl = fl_tpl if (idx == 1 and s_nm == "Port") else _dup_glb(col, fl_tpl, f"Hero_Fairlead_W{idx}_{s_nm}", (wx, sy, 0.052 if idx == 1 else 0.032), (0.0, 0.0, 0.0), 1.42 if idx == 1 else 1.25)
            if idx == 3: wire3_fairleads.append(fl)
            bmesh.ops.create_cube(bm_fh, size=1.0, matrix=Matrix.Translation((wx, sy + (0.28 if sy > 0 else -0.28), 0.055)) @ Matrix.Diagonal((0.52, 0.56, 0.11, 1.0)))
        if idx != 3:
            _orient_unit_x(_make_unit_tube_x(col, f"Hero_ArrestingWire_{idx}", WIRE_RAD, 20, mats["arresting_wire_steel"]), (wx, -C.WIRE_HALF_SPAN_Y - 0.12, z_wire), (wx, C.WIRE_HALF_SPAN_Y + 0.12, z_wire))
        for sy in (-8.5, -4.2, 4.2, 8.5):
            bm_s = bmesh.new(); bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((wx, sy, 0.5 * (z_wire - 0.008))) @ Matrix.Diagonal((0.20, 0.07, z_wire - 0.008, 1.0)))
            _make_obj(col, f"Hero_WireLeaf_W{idx}_{sy:+.0f}", bm_s, [mats["tailhook_forged_steel"]], smooth=False)
    bmesh.ops.recalc_face_normals(bm_fh, faces=bm_fh.faces)
    _make_obj(col, "Hero_DeckFairlead_Housings", bm_fh, [mats["mk7_sheave_castiron"]], smooth=False)

    # Accurate Mk 7 purchase-cable routing: deck fairlead -> under-deck conduit -> overhead deflector sheave (X=25.58) -> vertical drop onto outer anchor sheave!
    drop_sheaves: list[Any] = []
    feed_pulses: list[Any] = []
    bm_br = bmesh.new()
    x_def, z_shv = 25.58, C.MK7_Z + 0.37
    for s_nm, sy_edge, sy_shv in (("Port", C.WIRE_HALF_SPAN_Y, 0.88), ("Stbd", -C.WIRE_HALF_SPAN_Y, -0.88)):
        p_deck = (C.WIRE3_X, sy_edge, -0.08)
        p_ovhd = (x_def, sy_shv, -0.86)
        p_mk7 = (C.MK7_ANCHOR_SHEAVE_X, sy_shv, z_shv)
        _orient_unit_x(_make_unit_tube_x(col, f"Hero_Mk7_UnderDeckCable_{s_nm}", 0.022, 16, mats["arresting_wire_steel"]), p_deck, p_ovhd)
        _orient_unit_x(_make_unit_tube_x(col, f"Hero_Mk7_VertFeedCable_{s_nm}", 0.022, 18, mats["arresting_wire_steel"]), p_ovhd, p_mk7)
        fp = _make_unit_tube_x(col, f"VFX_Mk7_FeedPulse_{s_nm}", 0.036, 16, mats["wire_tension_glow"])
        _orient_unit_x(fp, p_mk7, p_ovhd)
        fp.visible_shadow = False; feed_pulses.append(fp)
        y_wall = 5.02 if sy_shv > 0 else -5.42
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((x_def, 0.5 * (sy_shv + y_wall), -0.66)) @ Matrix.Diagonal((0.26, abs(y_wall - sy_shv), 0.24, 1.0)))
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((x_def, sy_shv, -0.88)) @ Matrix.Diagonal((0.34, 0.24, 0.44, 1.0)))
        drop_sheaves.append(_dup_glb(col, fl_tpl, f"Hero_Mk7_DeflectorSheave_{s_nm}", (x_def, sy_shv, -1.04), (90.0, 0.0, 90.0), 0.90))
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    _make_obj(col, "Hero_Mk7_DeflectorBrackets", bm_br, [mats["mk7_sheave_castiron"]], smooth=False)

    w3_port = _make_unit_tube_x(col, "Hero_Wire3_Port", WIRE_RAD, 24, mats["arresting_wire_steel"])
    w3_stbd = _make_unit_tube_x(col, "Hero_Wire3_Stbd", WIRE_RAD, 24, mats["arresting_wire_steel"])
    w3_glow_p = _make_unit_tube_x(col, "VFX_Wire3_TensionPulse_Port", 0.044, 20, mats["wire_tension_glow"])
    w3_glow_s = _make_unit_tube_x(col, "VFX_Wire3_TensionPulse_Stbd", 0.044, 20, mats["wire_tension_glow"])
    w3_glow_p.visible_shadow = w3_glow_s.visible_shadow = False
    w3_wrap = _build_curved_jaw_wrap(col, mats["arresting_wire_steel"])

    if (n := mats["wire_tension_glow"].node_tree.nodes.get("Wire_Heat_Glow")) is not None:
        for fi, val in ((1, 0.0), (1187, 0.0), (1192, 5.4), (1212, 7.2), (1320, 8.8), (1440, 7.0), (1584, 5.8), (1728, 3.2), (1729, 0.0), (C.TOTAL_FRAMES, 0.0)):
            n.outputs[0].default_value = val; n.outputs[0].keyframe_insert("default_value", frame=fi)
    SA.keyframe_visibility(w3_wrap, [(1188, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for g_obj in (w3_glow_p, w3_glow_s):
        SA.keyframe_visibility(g_obj, [(1188, 1728)], total_frames=C.TOTAL_FRAMES)
    for fp_obj in feed_pulses:
        SA.keyframe_visibility(fp_obj, [(1405, 1728)], total_frames=C.TOTAL_FRAMES)
    return {"w3_port": w3_port, "w3_stbd": w3_stbd, "w3_glow_p": w3_glow_p, "w3_glow_s": w3_glow_s, "w3_wrap": w3_wrap, "w3_fairleads": wire3_fairleads, "drop_sheaves": drop_sheaves}


def _build_mk7_engine(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Below-Deck Mk 7 Mod 3 Arresting Engine: beveled cutaway cylinder, CRCV bypass valve, cyan/gold fluid, ram & spinning multi-sheave bank."""
    barrel = MK7C.build_cutaway_cylinder(col, mats)
    MK7C.build_crcv_valve_assembly(col, mats)
    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")

    fluid = _make_unit_tube_x(col, "Hero_Mk7_HydraulicFluid", 0.344, 36, mats["hydraulic_fluid"])
    fluid.location, fluid.visible_shadow = Vector((18.08, 0.0, C.MK7_Z)), False

    ram_root = bpy.data.objects.new("Hero_Mk7_PistonCrosshead_Root", None)
    ram_root.empty_display_type, ram_root.empty_display_size = "PLAIN_AXES", 0.20
    ram_root.location = Vector((C.MK7_PISTON_START_X, 0.0, C.MK7_Z))
    col.objects.link(ram_root)

    ch_dx = C.MK7_CROSSHEAD_START_X - C.MK7_PISTON_START_X
    rod_len = ch_dx - 0.31
    bm_p = bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=40, radius1=0.352, radius2=0.352, depth=0.32, matrix=rot_y90)
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=32, radius1=0.115, radius2=0.115, depth=rod_len, matrix=Matrix.Translation((0.16 + 0.5 * rod_len, 0.0, 0.0)) @ rot_y90)
    _make_obj(col, "Hero_Mk7_ChromePistonRam", bm_p, [mats["oleo_chrome"]], ram_root)

    hl_p_mat = mats["gold_highlight"].copy(); hl_p_mat.name = "Mat_Highlight_Mk7Piston"
    bm_s = bmesh.new()
    for ox in (-0.10, 0.10):
        bmesh.ops.create_cone(bm_s, cap_ends=True, segments=36, radius1=0.357, radius2=0.357, depth=0.07, matrix=Matrix.Translation((ox, 0.0, 0.0)) @ rot_y90)
    bmesh.ops.bevel(bm_s, geom=[e for e in bm_s.edges if e.calc_face_angle(0.0) > math.radians(45.0)], offset=0.006, segments=2, affect="EDGES", clamp_overlap=True)
    _make_obj(col, "Hero_Mk7_PistonHighlightSeals", bm_s, [hl_p_mat], ram_root)
    if (n := hl_p_mat.node_tree.nodes.get("Highlight_Glow")) is not None:
        SA.animate_highlight_pulse(n, 1445, 1567, 1720, peak_val=2.8, base_val=0.35)

    rot_x90 = Matrix.Rotation(math.pi * 0.5, 4, "X")
    axle_segs = ((-1.08, -0.972), (-0.788, -0.772), (-0.588, -0.572), (-0.388, -0.372), (-0.188, -0.166), (0.166, 0.188), (0.372, 0.388), (0.572, 0.588), (0.772, 0.788), (0.972, 1.08))
    for label, par, bx in (("Anchor", None, C.MK7_ANCHOR_SHEAVE_X), ("Crosshead", ram_root, ch_dx)):
        bz = C.MK7_Z if par is None else 0.0
        bm_f = bmesh.new()
        for ya, yb in axle_segs:
            bmesh.ops.create_cone(bm_f, cap_ends=True, segments=24, radius1=0.095, radius2=0.095, depth=yb - ya, matrix=Matrix.Translation((bx, 0.5 * (ya + yb), bz)) @ rot_x90)
        for cy, hy in ((-1.035, 0.045), (1.035, 0.045), (-0.165, 0.0225), (0.165, 0.0225)):
            MK7C.add_pillow_block(bm_f, bx, cy, bz, hy, rot_x90)
        if par is not None:
            bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((bx, 0.0, bz)) @ Matrix.Diagonal((0.24, 0.24, 0.24, 1.0)))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        _make_obj(col, f"Hero_Mk7_{label}Frame", bm_f, [mats["mk7_sheave_castiron"], mats["mk7_cutaway_bevel"]], par)

    sh_sc = (0.80, 0.68, 0.80)
    sh_tpl = cc0.import_3d_asset(ASSETS_DIR / "mk7_sheave_pulley_castiron.glb", root_name="Hero_Mk7_Sheave_Fixed_0", collection=col, ground_z0=False)
    _rebind_glb_mat(sh_tpl, mats["mk7_sheave_castiron"])
    sh_tpl.location, sh_tpl.scale = Vector((C.MK7_ANCHOR_SHEAVE_X, SHEAVE_YS[0], C.MK7_Z)), sh_sc

    sheaves: list[Any] = [sh_tpl]
    for i, sy in enumerate(SHEAVE_YS):
        if i > 0:
            sheaves.append(_dup_glb(col, sh_tpl, f"Hero_Mk7_Sheave_Fixed_{i}", (C.MK7_ANCHOR_SHEAVE_X, sy, C.MK7_Z), (0.0, 0.0, 0.0), sh_sc))
        sheaves.append(_dup_glb(col, sh_tpl, f"Hero_Mk7_Sheave_Move_{i}", (ch_dx, sy, 0.0), (0.0, 0.0, 0.0), sh_sc, ram_root))
    MK7C.add_sheave_motion_accents(col, sheaves, mats)

    # Continuous helical reeving across fixed anchor & moving crosshead multi-sheave banks + top tension pulses!
    reeve_specs: list[tuple[Any, float, float, float]] = []
    for bank in ((0, 1, 2, 3), (4, 5, 6, 7)):
        for k_idx, i in enumerate(bank):
            sy0 = SHEAVE_YS[i]
            sy_next = SHEAVE_YS[bank[min(len(bank) - 1, k_idx + 1)]]
            for s_tag, dz, ya, yb in (("Top", 0.37, sy0, sy0), ("Bot", -0.37, sy0, sy_next)):
                rc = _make_unit_tube_x(col, f"Hero_Mk7_ReeveCable_{i}_{s_tag}", 0.020, 12, mats["arresting_wire_steel"])
                reeve_specs.append((rc, ya, yb, C.MK7_Z + dz))
            if i in (0, 3, 4, 7):
                rp = _make_unit_tube_x(col, f"VFX_Mk7_ReevePulse_{i}", 0.031, 12, mats["wire_tension_glow"])
                rp.visible_shadow = False
                SA.keyframe_visibility(rp, [(1405, 1728)], total_frames=C.TOTAL_FRAMES)
                reeve_specs.append((rp, sy0, sy0, C.MK7_Z + 0.37))
    arrows = HVFX.build_hydraulic_pressure_arrows(col, mats)
    return {"barrel": barrel, "fluid": fluid, "ram_root": ram_root, "sheaves": sheaves, "reeve_specs": reeve_specs, "arrows": arrows}


def _animate_all(wires: dict[str, Any], mk7: dict[str, Any], vfx: dict[str, Any], mats: dict[str, Any]) -> None:
    kfs = SA.collect_adaptive_keyframes(total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=((194, 240), (1184, 1260), (1410, 1520), (1558, 1600), (1700, 1745), (1828, 1890)))
    hyd_val = mats["hydraulic_fluid"].node_tree.nodes.get("Hydraulic_Glow")
    pulse_ph = mats["wire_tension_glow"].node_tree.nodes.get("Wire_Pulse_Phase")

    for fi in kfs:
        ff = float(fi)
        raw_apex = C.tailhook_world_tip(ff) if ff >= 1188.0 else (C.WIRE3_X, 0.0, C.WIRE_Z)
        apex = (raw_apex[0], raw_apex[1], max(C.WIRE_Z, raw_apex[2]))
        for obj, pt0 in (
            (wires["w3_port"], (C.WIRE3_X, C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_stbd"], (C.WIRE3_X, -C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_glow_p"], (C.WIRE3_X, C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_glow_s"], (C.WIRE3_X, -C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
        ):
            _orient_unit_x(obj, pt0, apex)
            for prop in ("location", "rotation_euler", "scale"): obj.keyframe_insert(prop, frame=fi)
        wires["w3_wrap"].location = Vector(apex); wires["w3_wrap"].keyframe_insert("location", frame=fi)

        px, cx, rot_y = C.mk7_piston_x(ff), C.mk7_crosshead_x(ff), C.sheave_rotation_rad(ff)
        mk7["ram_root"].location = Vector((px, 0.0, C.MK7_Z)); mk7["ram_root"].keyframe_insert("location", frame=fi)
        mk7["fluid"].scale = (max(0.25, px - 0.17 - 18.08), 1.0, 1.0); mk7["fluid"].keyframe_insert("scale", frame=fi)
        for rc, ya, yb, zc in mk7["reeve_specs"]:
            _orient_unit_x(rc, (C.MK7_ANCHOR_SHEAVE_X, ya, zc), (cx, yb, zc))
            for prop in ("location", "rotation_euler", "scale"): rc.keyframe_insert(prop, frame=fi)
        for sh in mk7["sheaves"]:
            sh.rotation_euler = Euler((0.0, rot_y, 0.0), "XYZ"); sh.keyframe_insert("rotation_euler", frame=fi)
        for fl in wires["w3_fairleads"]:
            fl.rotation_euler = Euler((0.0, 0.0, rot_y), "XYZ"); fl.keyframe_insert("rotation_euler", frame=fi)
        for ds in wires["drop_sheaves"]:
            ds.rotation_euler = Euler((math.pi * 0.5, rot_y, math.pi * 0.5), "XYZ"); ds.keyframe_insert("rotation_euler", frame=fi)
        if hyd_val is not None:
            hyd_val.outputs[0].default_value = 1.25 + 2.15 * (C.hydraulic_pressure_psi(ff) / 4200.0)
            hyd_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if pulse_ph is not None and ff >= 1188.0:
            pulse_ph.outputs[0].default_value = 0.34 * (ff - 1188.0)
            pulse_ph.outputs[0].keyframe_insert("default_value", frame=fi)

    HVFX.animate_deck_vfx(vfx, mats)
    HVFX.animate_xray_and_hyd_arrows(mk7["arrows"], mats)


def build_hero_mk7_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Wires #1-#4, Accurate Below-Deck Deflector Routing, Glass-Cutaway Mk 7 Engine & Deck VFX."""
    _ = local_roots
    wires, mk7, vfx = _build_wires_and_fairleads(col, mats), _build_mk7_engine(col, mats), HVFX.build_deck_vfx(col, mats)
    _animate_all(wires, mk7, vfx, mats)
    print(f"[HeroMk7VFX] Wires #1-#4 + kinetic tension pulses + CRCV bypass + {len(mk7['sheaves'])} accented sheaves + {len(mk7['arrows'])} chevrons ready.", flush=True)
    return {"wires": wires, "mk7": mk7, "vfx": vfx}
