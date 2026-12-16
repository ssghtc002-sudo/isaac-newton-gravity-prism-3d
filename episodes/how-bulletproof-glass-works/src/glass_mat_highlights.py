"""glass_mat_highlights.py — Per-Layer Sequential Highlight Pulses, Perimeter Edge Rims & Impact Stress Rings (<= 200 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import glass_mat_vfx as MV  # noqa: E402

# Sequential per-layer active impact pulse schedules synced +/- 1f to bullet_pose(f) & glass_contract.EV
LAYER_PULSE_SCHEDULES: dict[str, tuple[tuple[int, float], ...]] = {
    "L1_outer_glass": ((1, 0.0), (63, 0.0), (68, 1.00), (72, 1.00), (218, 0.96), (340, 0.62), (410, 0.18), (444, 0.10), (560, 0.04), (1560, 0.04)),
    "L2_pvb_1":       ((1, 0.0), (350, 0.0), (415, 0.88), (444, 1.00), (500, 0.78), (560, 0.22), (620, 0.10), (760, 0.04), (1560, 0.04)),
    "L3_mid_glass":   ((1, 0.0), (465, 0.0), (521, 0.88), (580, 1.00), (620, 1.00), (695, 0.70), (760, 0.16), (900, 0.06), (1560, 0.04)),
    "L4_pvb_2":       ((1, 0.0), (605, 0.0), (685, 0.68), (750, 0.96), (840, 1.00), (900, 0.92), (985, 0.42), (1080, 0.10), (1245, 0.05), (1560, 0.04)),
    "L5_inner_glass": ((1, 0.0), (682, 0.0), (725, 0.80), (790, 0.98), (855, 0.86), (900, 0.34), (980, 0.10), (1245, 0.06), (1450, 0.08), (1560, 0.06)),
    "L6_pvb_3":       ((1, 0.0), (785, 0.0), (860, 0.90), (900, 1.00), (960, 0.96), (1045, 0.40), (1140, 0.10), (1245, 0.06), (1560, 0.04)),
    "L7_polycarb":    ((1, 0.0), (940, 0.0), (1068, 0.85), (1169, 0.98), (1245, 1.00), (1276, 1.00), (1360, 0.82), (1450, 0.62), (1560, 0.55)),
}

# Material keys & active visibility windows for radial impact-plane stress rings
LAYER_RING_SPECS: tuple[tuple[str, str, str, int, int, int], ...] = (
    ("L1_outer_glass", "edge_l1", "ring_l1", 64,  456, 72),
    ("L2_pvb_1",       "edge_l2", "ring_l2", 360, 628, 444),
    ("L3_mid_glass",   "edge_l3", "ring_l3", 470, 770, 620),
    ("L4_pvb_2",       "edge_l4", "ring_l4", 620, 1080, 840),
    ("L5_inner_glass", "edge_l5", "ring_l5", 686, 985, 790),
    ("L6_pvb_3",       "edge_l6", "ring_l6", 790, 1140, 900),
    ("L7_polycarb",    "edge_l7", "ring_l7", 960, 1560, 1245),
)


def keyframe_val(mat: bpy.types.Material, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    nt = getattr(mat, "node_tree", None)
    nd = nt.nodes.get(node_name) if nt else None
    if nd is None:
        return
    for fi, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=fi)


def _radial_yz(nt: Any, root: Any) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, root), sep.inputs["Vector"])
    return MV.math_n(
        nt, "SQRT",
        MV.math_n(
            nt, "ADD",
            MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
            MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"]),
        ),
    )


def _build_edge_rim_mat(
    name: str, root: Any, idle_rgba: tuple[float, float, float, float],
    active_rgba: tuple[float, float, float, float], idle_em: float, boost_em: float,
    keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Razor-sharp glowing chamfered perimeter edge strip & CNC jaw marker shader (shadow-bypassed)."""
    mat, nt, out = MV.new_mat(name, principled=False)
    v_pulse = nt.nodes.new("ShaderNodeValue")
    v_pulse.name = v_pulse.label = f"{name}_Pulse"
    v_pulse.outputs[0].default_value = 0.0

    # Emphasize impact-center height (|Z| < 0.18) gently while keeping full perimeter crisp
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, root), sep.inputs["Vector"])
    z_abs = MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"])
    z_boost = MV.map_range(nt, z_abs, 0.00, 0.24, 1.18, 0.86, "SMOOTHSTEP")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    col_mix = MV.mix_n(nt, "RGBA", v_pulse.outputs[0], idle_rgba, active_rgba)

    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Roughness"].default_value = 0.08
    nt.links.new(col_mix, gs.inputs["Color"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_mix, em.inputs["Color"])
    base_str = MV.math_n(nt, "ADD", float(idle_em), MV.math_n(nt, "MULTIPLY", v_pulse.outputs[0], float(boost_em)))
    nt.links.new(MV.math_n(nt, "MULTIPLY", base_str, z_boost), em.inputs["Strength"])

    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.78, 0.96, "LINEAR"), mx.inputs["Fac"])
    nt.links.new(gs.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    keyframe_val(mat, f"{name}_Pulse", keys)
    return mat


def _build_stress_ring_mat(
    name: str, root: Any, ring_rgba: tuple[float, float, float, float],
    peak_em: float, max_alpha: float, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Concentric radial impact-plane stress wave ripple inside the active layer (zero opacity when idle)."""
    mat, nt, out = MV.new_mat(name, principled=False)
    v_pulse = nt.nodes.new("ShaderNodeValue")
    v_pulse.name = v_pulse.label = f"{name}_Pulse"
    v_pulse.outputs[0].default_value = 0.0

    r_rad = _radial_yz(nt, root)
    r_in = MV.map_range(nt, r_rad, 0.018, 0.036, 0.0, 1.0, "SMOOTHSTEP")
    r_out = MV.map_range(nt, r_rad, 0.085, 0.152, 1.0, 0.0, "SMOOTHSTEP")
    r_env = MV.math_n(nt, "MULTIPLY", r_in, r_out, True)

    # Crisp 3-band concentric shockwave ring pattern in local Y-Z plane
    wave_ang = MV.math_n(nt, "MULTIPLY", r_rad, 118.0)
    wave_raw = MV.map_range(nt, MV.math_n(nt, "SINE", wave_ang), 0.18, 0.96, 0.0, 1.0, "SMOOTHSTEP")
    ring_band = MV.math_n(nt, "POWER", wave_raw, 1.75, True)

    # Secondary main outer crest ring at r ~ 0.055..0.095 so it reads unmistakably even at 720p
    crest_in = MV.map_range(nt, r_rad, 0.032, 0.058, 0.0, 1.0, "SMOOTHSTEP")
    crest_out = MV.map_range(nt, r_rad, 0.064, 0.105, 1.0, 0.0, "SMOOTHSTEP")
    crest = MV.math_n(nt, "MULTIPLY", crest_in, crest_out, True)

    pat = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MULTIPLY", ring_band, r_env, True), MV.math_n(nt, "MULTIPLY", crest, 0.65, True), True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", pat, v_pulse.outputs[0], True), float(max_alpha), True)

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = ring_rgba
    nt.links.new(MV.math_n(nt, "MULTIPLY", v_pulse.outputs[0], float(peak_em)), em.inputs["Strength"])

    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    keyframe_val(mat, f"{name}_Pulse", keys)
    return mat


def build_highlight_materials(glass_root: Any, poly_root: Any) -> dict[str, bpy.types.Material]:
    """Build all 7 per-layer glowing perimeter edge-rim shaders & concentric impact-plane stress ring shaders."""
    mats: dict[str, bpy.types.Material] = {}
    glass_idle, glass_act, glass_ring = (0.28, 0.86, 1.00, 1.0), (0.50, 0.96, 1.00, 1.0), (0.34, 0.94, 1.00, 1.0)
    pvb_idle, pvb_act, pvb_ring = (1.00, 0.64, 0.12, 1.0), (1.00, 0.76, 0.22, 1.0), (1.00, 0.66, 0.14, 1.0)
    pc_idle, pc_act, pc_ring = (1.00, 0.54, 0.08, 1.0), (1.00, 0.70, 0.16, 1.0), (1.00, 0.58, 0.10, 1.0)

    specs = (
        ("L1_outer_glass", "edge_l1", "ring_l1", glass_root, glass_idle, glass_act, glass_ring, 1.25, 5.20, 5.4, 0.44),
        ("L2_pvb_1",       "edge_l2", "ring_l2", glass_root, pvb_idle,   pvb_act,   pvb_ring,   1.35, 5.30, 5.6, 0.46),
        ("L3_mid_glass",   "edge_l3", "ring_l3", glass_root, glass_idle, glass_act, glass_ring, 1.25, 5.20, 5.4, 0.44),
        ("L4_pvb_2",       "edge_l4", "ring_l4", glass_root, pvb_idle,   pvb_act,   pvb_ring,   1.35, 5.30, 5.6, 0.46),
        ("L5_inner_glass", "edge_l5", "ring_l5", glass_root, glass_idle, glass_act, glass_ring, 1.25, 5.20, 5.4, 0.44),
        ("L6_pvb_3",       "edge_l6", "ring_l6", glass_root, pvb_idle,   pvb_act,   pvb_ring,   1.35, 5.30, 5.6, 0.46),
        ("L7_polycarb",    "edge_l7", "ring_l7", poly_root,  pc_idle,    pc_act,    pc_ring,    1.40, 5.50, 5.8, 0.42),
    )
    for lname, ekey, rkey, root, c_idle, c_act, c_ring, em0, em_b, r_em, r_a in specs:
        keys = LAYER_PULSE_SCHEDULES[lname]
        mats[ekey] = _build_edge_rim_mat(f"Mat_BG_{ekey.upper()}", root, c_idle, c_act, em0, em_b, keys)
        mats[rkey] = _build_stress_ring_mat(f"Mat_BG_{rkey.upper()}", root, c_ring, r_em, r_a, keys)
    return mats
