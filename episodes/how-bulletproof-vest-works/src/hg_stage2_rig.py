"""
hg_stage2_rig.py — Stage 2 ballistic vest layer rig orchestrator (Cordura, Kevlar,
Trauma Foam, and Beat 3 labels) for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

from typing import Any

import bpy
from mathutils import Vector

import vest_contract as C
from hg_labels import _build_beat3_layer_labels
from hg_utils import _set_visibility_window
from hg_vest_details import _build_l1_vest_carrier_details
from hg_vest_foam import _build_sculpted_trauma_foam_panel
from hg_vest_panels import _build_deformable_grid_panel, _build_tearable_panel
from hg_vest_strands import (
    _build_frayed_strands,
    _build_kevlar_net_overlay_cords,
    _build_kevlar_perimeter_binding,
)


def build_stage2_vest_layers(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Build all 6 animated 3D bulletproof vest layers + `POLICE` carrier vest front + Kevlar
    perimeter binding frames + 3D cellular SKYDEX trauma pad + frayed fiber tufts + Beat 3 labels:
      - Stage 2 active `s2_0..s2_1` (`295..1206`: Beat 3, Beat 4, Beat 5 — zero Beat 5->6 gap!).
      - Smooth `explode_factor_at(f)` from unified closed `POLICE` jacket (`f=295..306`) ->
        fully exploded 6-layer cutaway (`f=392`).
      - ZERO OCCLUSION visibility cuts:
        * `L1` (+ collar, shoulder buckle straps, 3 lower MOLLE pouches, `POLICE` Velcro patch,
          Beat 3 entry rip mark `295..582`), `L2, L3` (+ bindings & strands):
          visible `s2_0..b4b_1` (`295..854`), hidden on `4C_mushroom_cu` (`855..954`) & `5A/5B` (`955..1206`).
        * `L4` (+ perimeter binding): visible through `4C_mushroom_cu` (`295..954`), hidden on `5A/5B` (`955..1206`).
        * `L5` (+ 3D braided overlay cords) & `L6` (3D cellular SKYDEX trauma pad): visible `295..1206`.
    """
    ox, oy, oz = C.STAGE2_ORIGIN
    s2_0 = int(C.BEATS["beat3_layers_labels"][0])       # 295
    b3_1 = int(C.BEATS["beat3_layers_labels"][1])       # 582
    b4_0 = int(C.BEATS["beat4_tear_mushroom"][0])       # 583
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])           # 854
    b4c_0, b4c_1 = C.SUB_SHOTS["4C_mushroom_cu"]        # 855, 954
    b5_0 = int(C.BEATS["beat5_net_stop"][0])            # 955
    s2_1 = int(C.BEATS["beat5_net_stop"][1])            # 1206

    f_split_start = int(C.EV["layers_split_start"])     # 306
    f_split_full = int(C.EV["layers_split_full"])       # 392
    f_settle_impact = int(C.EV["layers_settle_impact"]) # 582
    f_settle_end = f_settle_impact + 4                  # 586

    layers: list[bpy.types.Object] = []
    strands_list: list[bpy.types.Object | None] = []
    l1_details: list[bpy.types.Object] = []
    kevlar_bindings: list[bpy.types.Object] = []
    net_cords: bpy.types.Object | None = None

    # Dense 2-frame sampling through closed hold (`295..306`) & 3D jacket open-up (`306..392`)!
    sep_frames = sorted(
        set(range(s2_0, f_split_full + 4, 2))
        | set(range(f_split_full, f_settle_end + 4, 4))
        | {
            s2_0, f_split_start, 330, int(C.EV["labels_appear"]), f_split_full,
            int(C.SUB_SHOTS["3A_layers_open"][1]), f_settle_impact - 42,
            int(C.EV["labels_hide"]), b3_1, b4_0, f_settle_end, b4b_1, b4c_1, s2_1,
        }
        | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    )

    for idx, spec in enumerate(C.LAYER_SPECS):
        key = spec["key"]
        mat = mats[spec["kind"]]
        w_y, h_z, thick = float(spec["width_y"]), float(spec["height_z"]), float(spec["thickness"])

        if idx in (0, 1, 2):
            panel = _build_tearable_panel(key, mat, w_y, h_z, thick, col)
            strand_mat = mats["nylon"] if idx == 0 else mats["kevlar_strand"]
            strands = _build_frayed_strands(f"{key}_FrayedStrands", strand_mat, 22 if idx > 0 else 16, idx + 11, col)
            strands.parent = panel
            strands.location = Vector((0.0, 0.0, 0.0))
            strands_list.append(strands)
            if idx == 0:
                # Layer 1: Same black `POLICE` carrier vest (collar, straps, 3 MOLLE pouches, POLICE patch, Beat 3 rip)
                l1_details = _build_l1_vest_carrier_details(panel, mats, col)
            else:
                # Layers 2-3: Stitched golden/dark perimeter binding frame matching parent panel visibility
                kb = _build_kevlar_perimeter_binding(panel, key, w_y, h_z, thick, mats, col)
                _set_visibility_window(kb, s2_0, b4b_1)
                kevlar_bindings.append(kb)
        elif idx == 3:
            # Layer 4: Kevlar 3 — hero mushroom impact crater pocket + perimeter binding
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=48,
                shape_name="Dent_Impact", max_depth_x=0.030, cone_radius=0.068, pull_inward=0.11, col=col,
            )
            kb4 = _build_kevlar_perimeter_binding(panel, key, w_y, h_z, thick, mats, col)
            _set_visibility_window(kb4, s2_0, b4c_1)
            kevlar_bindings.append(kb4)
            strands_list.append(None)
        elif idx == 4:
            # Layer 5: Dense Kevlar Catch Mesh — deep 4.6cm trampoline net cone
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=52,
                shape_name="Net_Stretch", max_depth_x=0.046, cone_radius=0.092, pull_inward=0.18, col=col,
            )
            net_cords = _build_kevlar_net_overlay_cords(panel, mats["kevlar_strand"], w_y, h_z, col)
            strands_list.append(None)
        else:
            # Layer 6: Sculpted ~7x9 3D Cellular Honeycomb SKYDEX-Style Trauma Pad!
            panel = _build_sculpted_trauma_foam_panel(
                key, mat, w_y, h_z, thick, grid_n=52,
                shape_name="Foam_Cushion", max_depth_x=0.022, cone_radius=0.076, pull_inward=0.04, col=col,
            )
            strands_list.append(None)

        layers.append(panel)

        # Animate X separation synced cleanly to `C.layer_world_x_at` across s2_0..s2_1
        for f in sep_frames:
            lx = C.layer_world_x_at(idx, float(f))
            panel.location = Vector((lx, oy, oz))
            panel.keyframe_insert("location", frame=f)

        # Zero-occlusion per-layer visibility windows!
        if idx in (0, 1, 2):
            # Visible Beat 3 + 4A/4B (s2_0..b4b_1); HIDDEN on 4C_mushroom_cu (b4c_0..b4c_1) & 5A/5B (b5_0..s2_1)!
            _set_visibility_window(panel, s2_0, b4b_1)
            if strands_list[idx] is not None:
                _set_visibility_window(strands_list[idx], b4_0, b4b_1)
        elif idx == 3:
            # Layer 4 visible Beat 3 + 4A/4B/4C (s2_0..b4c_1); HIDDEN on 5A/5B (b5_0..s2_1) for clear net cone!
            _set_visibility_window(panel, s2_0, b4c_1)
        else:
            # Layers 5 & 6 visible across all of Stage 2 (s2_0..s2_1)
            _set_visibility_window(panel, s2_0, s2_1)

    if net_cords is not None:
        _set_visibility_window(net_cords, s2_0, s2_1)

    # Animate Shape Keys synced cleanly to `C.stage2_bullet_state_at` across s2_0..s2_1
    s2_ev_frames = {
        int(v) for v in C.EV.values() if s2_0 <= int(v) <= s2_1
    } | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    anim_frames = sorted(
        set(range(b3_1, s2_1 + 1, 4))
        | {
            s2_0, b3_1, b4_0, int(C.SUB_SHOTS["4A_tear_l1_l2"][1]),
            b4b_1, b4c_0, b4c_1, b5_0, int(C.SUB_SHOTS["5A_net_stretch"][1]), s2_1,
        }
        | s2_ev_frames
    )
    for f in anim_frames:
        st = C.stage2_bullet_state_at(float(f))

        for i, key_name in ((0, "tear_l1"), (1, "tear_l2"), (2, "tear_l3")):
            val = st[key_name]
            sk = layers[i].data.shape_keys.key_blocks["Tear"]
            sk.value = val
            sk.keyframe_insert("value", frame=f)
            if strands_list[i] is not None:
                sc = max(0.001, val)
                strands_list[i].scale = Vector((sc, sc, sc))
                strands_list[i].keyframe_insert("scale", frame=f)

        sk4 = layers[3].data.shape_keys.key_blocks["Dent_Impact"]
        sk4.value = st["dent_l4"]
        sk4.keyframe_insert("value", frame=f)

        sk5 = layers[4].data.shape_keys.key_blocks["Net_Stretch"]
        sk5.value = st["net_stretch"]
        sk5.keyframe_insert("value", frame=f)
        if net_cords is not None:
            sk5c = net_cords.data.shape_keys.key_blocks["Net_Stretch"]
            sk5c.value = st["net_stretch"]
            sk5c.keyframe_insert("value", frame=f)

        sk6 = layers[5].data.shape_keys.key_blocks["Foam_Cushion"]
        sk6.value = st["foam_dent"]
        sk6.keyframe_insert("value", frame=f)

    # Beat 3 crisp 3D labels above the 6 separated vest layers (`EV["labels_appear"]..EV["labels_hide"]` ONLY!)
    labels = _build_beat3_layer_labels(col, mats)

    return {
        "layers": layers,
        "strands": strands_list,
        "l1_details": l1_details,
        "kevlar_bindings": kevlar_bindings,
        "net_cords": net_cords,
        "labels": labels,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Beat 6 Heroic Pluck & Throw World-Space Handoff (`attach_beat6_heroic_slug_handoff`)
# ─────────────────────────────────────────────────────────────────────────────

