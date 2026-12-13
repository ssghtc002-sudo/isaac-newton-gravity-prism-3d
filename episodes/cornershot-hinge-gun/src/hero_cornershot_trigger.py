"""hero_cornershot_trigger.py — Full 4-Stage Precision Internal Trigger Chain for Episode #7 `cornershot-hinge-gun` (<= 280 lines).

Stages:
  1. Sculpted Rear Match Trigger, Pivot Pin & Torsion Spring (`hl_rear_trigger`)
  2. Rear Bell-Crank Rocker Lever, Sliding Brass Transfer Rod, Bushings & Compressing Return Spring (`hl_rear_rod`)
  3. Central Toothed Hinge Pivot Cam & 6-Link Articulated Steel Hinge Chain curving through 60° bend (`hl_hinge_chain`)
  4. Front Push-Bar, Front Trigger Reversing Rocker, Internal Glock Trigger Bar, Cruciform Sear & Chrome Striker (`hl_front_trig`)
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import cornershot_contract as C
import hero_cornershot_chassis as HC
import studio_animation as SA

_CHAIN_COUNT = 6
_CHAIN_ARC_R = 0.0218
_CHAIN_Z = -0.024
_CHAIN_PHI_START = math.radians(-152.0)
_CHAIN_PHI_BASE_END = math.radians(-28.0)


def _add_helix_spring(
    bm: Any,
    axis: str,
    a0: float,
    a1: float,
    c0: float,
    c1: float,
    coil_r: float,
    wire_r: float,
    turns: float = 6.5,
    steps_per_turn: int = 12,
    segs: int = 8,
    mi: int = 0,
) -> None:
    """Build a crisp 3D helical spring along `X` or `Y` inside `bm` (zero alpha cards)."""
    n_pts = max(16, int(round(turns * steps_per_turn)))
    pts: list[tuple[float, float, float]] = []
    for i in range(n_pts + 1):
        u = i / float(n_pts)
        a = a0 + (a1 - a0) * u
        th = 2.0 * math.pi * turns * u
        if axis == "X":
            pts.append((a, c0 + coil_r * math.cos(th), c1 + coil_r * math.sin(th)))
        else:
            pts.append((c0 + coil_r * math.cos(th), a, c1 + coil_r * math.sin(th)))
    HC.add_cable_tube(bm, tuple(pts), wire_r, segs=segs, mi=mi)


def build_rear_trigger_assembly(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build Stage 1: Sculpted curved rear trigger blade, upper clevis tang, pivot pin & torsion spring."""
    m_trig = HC.mat_or(mats, "hl_rear_trigger", "linkage_chrome")
    trig_rig = HC.make_empty("CS_Rear_Trigger_Rig", C.REAR_TRIGGER_POS, col, parent=root)

    bm_t = bmesh.new()
    # Sculpted curved ergonomic trigger blade (sweeps below pivot Z=0..-0.036)
    blade_pts = (
        (0.0020, -0.0020), (0.0036, -0.0080), (0.0052, -0.0150), (0.0058, -0.0220),
        (0.0044, -0.0285), (0.0014, -0.0338), (-0.0024, -0.0365),
    )
    hw, ht, rings = 0.0042, 0.0032, []
    for i, (px, pz) in enumerate(blade_pts):
        p0, p1 = blade_pts[max(0, i - 1)], blade_pts[min(len(blade_pts) - 1, i + 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        ln = max(1e-6, math.hypot(tx, tz))
        nx, nz = -tz / ln, tx / ln
        rings.append([
            bm_t.verts.new((px + nx * ht, -hw, pz + nz * ht)),
            bm_t.verts.new((px + nx * ht, hw, pz + nz * ht)),
            bm_t.verts.new((px - nx * ht, hw, pz - nz * ht)),
            bm_t.verts.new((px - nx * ht, -hw, pz - nz * ht)),
        ])
    for i in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            f = bm_t.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index, f.smooth = 0, True
    bm_t.faces.new(list(reversed(rings[0]))).material_index = 0
    bm_t.faces.new(rings[-1]).material_index = 0

    # Upper trigger clevis tang (engages rear bell-crank lever above pivot) + boss ring
    HC.add_blocks(bm_t, (((0.0045, -0.002, 0.0105), (0.0105, 0.010, 0.018), 0),), bev=0.0011)
    HC.add_cyl(bm_t, "Y", -0.0072, 0.0072, 0.0, 0.0, 0.0036, 0.0068, segs=24, mi=0)
    HC.add_cyl(bm_t, "Y", -0.0110, 0.0040, 0.0065, 0.0165, 0.0, 0.0028, segs=18, mi=0)
    rear_trig = HC.finish_bmesh("CS_Rear_Trigger", bm_t, m_trig, col, parent=trig_rig)

    # Transverse stainless pivot pin + coiled torsion return spring
    bm_p = bmesh.new()
    px, py, pz = C.REAR_TRIGGER_POS
    HC.add_cyl(bm_p, "Y", -0.023, 0.023, px, pz, 0.0, 0.0034, segs=24, mi=0)
    _add_helix_spring(bm_p, "Y", -0.013, -0.007, px, pz, coil_r=0.0072, wire_r=0.0010, turns=3.2, mi=0)
    rear_pin = HC.finish_bmesh("CS_Rear_Trigger_PinSpring", bm_p, m_trig, col, parent=root)
    return {"rear_trig_rig": trig_rig, "rear_trigger": rear_trig, "rear_trig_pin": rear_pin}


def build_trigger_chain(col: Any, mats: dict[str, Any], root: Any, front_pivot: Any, slide_rig: Any) -> dict[str, Any]:
    """Build Stages 2-4: Bell-crank, brass rod, 6-link 60° hinge chain, front push-bar, rocker, sear & striker."""
    m_rod = HC.mat_or(mats, "hl_rear_rod", "linkage_chrome")
    m_chain = HC.mat_or(mats, "hl_hinge_chain", "linkage_chrome")
    m_front = HC.mat_or(mats, "hl_front_trig", "linkage_chrome")

    # ── Stage 2: Rear Bell-Crank Lever, Sliding Brass Transfer Rod & Return Spring ──
    bc_rig = HC.make_empty("CS_Rear_BellCrank_Rig", (-0.144, -0.010, -0.018), col, parent=root)
    bm_bc = bmesh.new()
    HC.add_cyl(bm_bc, "Y", -0.0065, 0.0065, 0.0, 0.0, 0.0, 0.0064, segs=24, mi=0)
    HC.add_blocks(bm_bc, (
        ((-0.0055, 0.000,  0.0035), (0.0130, 0.0075, 0.0075), 0),
        (( 0.0020, -0.002, -0.0050), (0.0085, 0.0080, 0.0140), 0),
    ), bev=0.0010)
    HC.add_cyl(bm_bc, "Y", -0.012, 0.014, 0.0, 0.0, 0.0, 0.0032, segs=20, mi=0)
    rear_bc = HC.finish_bmesh("CS_Rear_BellCrank", bm_bc, m_rod, col, parent=bc_rig)

    bm_rp = bmesh.new()
    HC.add_cyl(bm_rp, "X", -0.144, -0.022, -0.012, _CHAIN_Z, 0.0, 0.0044, segs=28, mi=0)
    HC.add_blocks(bm_rp, (
        ((-0.143, -0.012, _CHAIN_Z), (0.011, 0.011, 0.011), 0),
        ((-0.098, -0.012, _CHAIN_Z), (0.006, 0.011, 0.011), 0),
        ((-0.023, -0.012, _CHAIN_Z), (0.012, 0.011, 0.011), 0),
    ), bev=0.0011)
    HC.add_cyl(bm_rp, "Z", _CHAIN_Z - 0.0075, _CHAIN_Z + 0.0075, -0.022, -0.012, 0.0, 0.0030, segs=18, mi=0)
    rear_rod = HC.finish_bmesh("CS_Rear_Pushrod", bm_rp, m_rod, col, parent=root)

    bm_gb = bmesh.new()
    for bx in (-0.108, -0.048):
        HC.add_cyl(bm_gb, "X", bx - 0.005, bx + 0.005, -0.012, _CHAIN_Z, 0.0048, 0.0086, segs=24, mi=0)
    rear_guides = HC.finish_bmesh("CS_Rear_Rod_Bushings", bm_gb, m_rod, col, parent=root)

    spr_rig = HC.make_empty("CS_Rear_Rod_Spring_Rig", (-0.052, -0.012, _CHAIN_Z), col, parent=root)
    bm_sp = bmesh.new()
    _add_helix_spring(bm_sp, "X", -0.044, 0.0, 0.0, 0.0, coil_r=0.0066, wire_r=0.0011, turns=6.5, mi=0)
    rear_spring = HC.finish_bmesh("CS_Rear_Rod_Spring", bm_sp, m_rod, col, parent=spr_rig)

    # ── Stage 3: Central Toothed Hinge Pivot Cam & 6-Link Articulated Steel Hinge Chain ──
    cam_rig = HC.make_empty("CS_Hinge_BellCrank_Rig", (0.0, 0.0, _CHAIN_Z), col, parent=root)
    bm_cam = bmesh.new()
    HC.add_cyl(bm_cam, "Z", -0.0075, 0.0075, 0.0, 0.0, 0.0095, 0.0176, segs=44, mi=0)
    HC.add_cyl(bm_cam, "Z", -0.0110, 0.0110, 0.0, 0.0, 0.0075, 0.0122, segs=36, mi=0)
    for k in range(12):
        th = 2.0 * math.pi * k / 12.0
        tx, ty = 0.0185 * math.cos(th), 0.0185 * math.sin(th)
        HC.add_cyl(bm_cam, "Z", -0.0062, 0.0062, tx, ty, 0.0, 0.0024, segs=12, mi=0)
    bell_crank = HC.finish_bmesh("CS_Hinge_BellCrank", bm_cam, m_chain, col, parent=cam_rig)

    chain_links: list[Any] = []
    for idx in range(_CHAIN_COUNT):
        bm_lk = bmesh.new()
        HC.add_blocks(bm_lk, (
            ((0.0, 0.0,  0.0048), (0.0145, 0.0056, 0.0024), 0),
            ((0.0, 0.0, -0.0048), (0.0145, 0.0056, 0.0024), 0),
            ((0.0, 0.0,  0.0000), (0.0085, 0.0044, 0.0076), 0),
        ), bev=0.0007)
        for sx in (-0.0052, 0.0052):
            HC.add_cyl(bm_lk, "Z", -0.0078, 0.0078, sx, 0.0, 0.0, 0.0023, segs=16, mi=0)
        chain_links.append(HC.finish_bmesh(f"CS_Hinge_Chain_Link_{idx}", bm_lk, m_chain, col, parent=root))

    # ── Stage 4: Front Transfer Push-Bar, Reversing Trigger Rocker, Glock Sear & Chrome Striker ──
    bm_fp = bmesh.new()
    HC.add_cyl(bm_fp, "X", 0.022, 0.194, -0.012, _CHAIN_Z, 0.0, 0.0042, segs=24, mi=0)
    HC.add_blocks(bm_fp, (
        ((0.023, -0.012, _CHAIN_Z), (0.012, 0.011, 0.011), 0),
        ((0.193, -0.011, -0.032), (0.0095, 0.0095, 0.022), 0),
        ((0.192, -0.009, -0.039), (0.0110, 0.0105, 0.008), 0),
    ), bev=0.0010)
    HC.add_cyl(bm_fp, "Z", _CHAIN_Z - 0.0075, _CHAIN_Z + 0.0075, 0.022, -0.012, 0.0, 0.0029, segs=18, mi=0)
    front_rod = HC.finish_bmesh("CS_Front_Linkage_Bar", bm_fp, m_front, col, parent=front_pivot)

    bm_fg = bmesh.new()
    HC.add_cyl(bm_fg, "X", 0.068, 0.078, -0.012, _CHAIN_Z, 0.0046, 0.0082, segs=24, mi=0)
    _add_helix_spring(bm_fg, "X", 0.078, 0.118, -0.012, _CHAIN_Z, coil_r=0.0064, wire_r=0.0010, turns=6.0, mi=0)
    front_guide = HC.finish_bmesh("CS_Front_Rod_GuideSpring", bm_fg, m_front, col, parent=front_pivot)

    rocker_rig = HC.make_empty("CS_Front_Trig_Rocker_Rig", (0.194, -0.008, -0.044), col, parent=front_pivot)
    bm_rk = bmesh.new()
    HC.add_cyl(bm_rk, "Y", -0.0085, 0.0085, 0.0, 0.0, 0.0, 0.0046, segs=20, mi=0)
    HC.add_blocks(bm_rk, (
        (( 0.000, 0.000,  0.0055), (0.0085, 0.0080, 0.0120), 0),
        ((-0.006, 0.004, -0.0105), (0.0170, 0.0095, 0.0110), 0),
    ), bev=0.0010)
    front_rocker = HC.finish_bmesh("CS_Front_Trig_Rocker", bm_rk, m_front, col, parent=rocker_rig)

    # Internal Glock Trigger Bar + Cruciform Sear (nested cleanly inside Glock frame)
    bm_sr = bmesh.new()
    HC.add_blocks(bm_sr, (
        ((0.126, -0.0065, -0.025), (0.094, 0.0036, 0.0065), 0),
        ((0.172, -0.0035, -0.031), (0.008, 0.0080, 0.0140), 0),
        ((0.082,  0.0000, -0.017), (0.013, 0.0145, 0.0085), 0),
    ), bev=0.0008)
    glock_sear = HC.finish_bmesh("CS_Glock_TriggerBar_Sear", bm_sr, m_front, col, parent=front_pivot)

    # Internal Chrome Striker + Helical Striker Spring (inside Glock slide behind barrel breech)
    bm_st = bmesh.new()
    HC.add_cyl(bm_st, "X", 0.072, 0.156, 0.0, -0.001, 0.0, 0.0034, segs=24, mi=0)
    HC.add_cyl(bm_st, "X", 0.146, 0.160, 0.0, -0.001, 0.0, 0.0016, segs=18, mi=0)
    HC.add_blocks(bm_st, (
        ((0.084, 0.0, -0.0085), (0.0085, 0.0055, 0.0115), 0),
        ((0.130, 0.0, -0.0010), (0.0050, 0.0092, 0.0092), 0),
    ), bev=0.0007)
    _add_helix_spring(bm_st, "X", 0.090, 0.129, 0.0, -0.001, coil_r=0.0050, wire_r=0.0009, turns=6.5, mi=0)
    glock_striker = HC.finish_bmesh("CS_Glock_Striker_Assembly", bm_st, m_front, col, parent=slide_rig)

    # Keep internal Glock sear & striker visible cleanly across Beat 3 X-ray (zero bleed in Beats 1/2/4)
    for obj in (glock_sear, glock_striker):
        SA.keyframe_visibility(obj, [(472, 748)], total_frames=C.TOTAL_FRAMES)

    return {
        "rear_bc_rig": bc_rig, "rear_bc": rear_bc, "rear_rod": rear_rod,
        "rear_guides": rear_guides, "rear_spring_rig": spr_rig, "rear_spring": rear_spring,
        "cam_rig": cam_rig, "bell_crank": bell_crank, "chain_links": chain_links,
        "front_rod": front_rod, "front_guide": front_guide, "front_rocker_rig": rocker_rig,
        "front_rocker": front_rocker, "glock_sear": glock_sear, "glock_striker": glock_striker,
    }


def animate_trigger_chain(
    kfs: list[int],
    rear: dict[str, Any],
    chain: dict[str, Any],
    glock: dict[str, Any],
) -> None:
    """Keyframe all 4 precision trigger-chain stages analytically across the 60° hinge bend."""
    for f in kfs:
        ff = float(f)
        h_rad = math.radians(C.hinge_angle_deg(ff))
        rt, lk, ft = C.rear_trigger_t(ff), C.linkage_stroke(ff), C.front_trigger_t(ff)

        rear["rear_trig_rig"].rotation_euler = (0.0, math.radians(26.0) * rt, 0.0)
        rear["rear_trig_rig"].keyframe_insert("rotation_euler", frame=f)

        chain["rear_bc_rig"].rotation_euler = (0.0, -math.radians(22.0) * lk, 0.0)
        chain["rear_bc_rig"].keyframe_insert("rotation_euler", frame=f)

        chain["rear_rod"].location = (0.013 * lk, 0.0, 0.0)
        chain["rear_rod"].keyframe_insert("location", frame=f)

        chain["rear_spring_rig"].scale = (1.0 - 0.28 * lk, 1.0, 1.0)
        chain["rear_spring_rig"].keyframe_insert("scale", frame=f)

        chain["cam_rig"].rotation_euler = (0.0, 0.0, 0.5 * h_rad + math.radians(34.0) * lk)
        chain["cam_rig"].keyframe_insert("rotation_euler", frame=f)

        phi_end = _CHAIN_PHI_BASE_END + h_rad
        arc_span = phi_end - _CHAIN_PHI_START
        for idx, lk_obj in enumerate(chain["chain_links"]):
            u = (idx + 0.5) / float(_CHAIN_COUNT)
            phi = _CHAIN_PHI_START + u * arc_span + math.radians(20.0) * lk
            phi = max(_CHAIN_PHI_START - 0.08, min(phi_end + 0.08, phi))
            lk_obj.location = Vector((_CHAIN_ARC_R * math.cos(phi), _CHAIN_ARC_R * math.sin(phi), _CHAIN_Z))
            lk_obj.rotation_euler = (0.0, 0.0, phi + math.pi * 0.5)
            lk_obj.keyframe_insert("location", frame=f)
            lk_obj.keyframe_insert("rotation_euler", frame=f)

        chain["front_rod"].location = (0.012 * lk, 0.0, 0.0)
        chain["front_rod"].keyframe_insert("location", frame=f)

        chain["front_rocker_rig"].rotation_euler = (0.0, math.radians(24.0) * ft, 0.0)
        chain["front_rocker_rig"].keyframe_insert("rotation_euler", frame=f)

        glock["trigger_rig"].rotation_euler = (0.0, math.radians(26.0) * ft, 0.0)
        glock["trigger_rig"].keyframe_insert("rotation_euler", frame=f)

        chain["glock_sear"].location = (-0.0085 * ft, 0.0, -0.0055 * C.sear_drop_t(ff))
        chain["glock_sear"].keyframe_insert("location", frame=f)

        chain["glock_striker"].location = (C.striker_offset_m(ff), 0.0, 0.0)
        chain["glock_striker"].keyframe_insert("location", frame=f)

    interp_targets = (
        (rear["rear_trig_rig"], ("rotation_euler",)),
        (chain["rear_bc_rig"], ("rotation_euler",)),
        (chain["rear_rod"], ("location",)),
        (chain["rear_spring_rig"], ("scale",)),
        (chain["cam_rig"], ("rotation_euler",)),
        *((o, ("location", "rotation_euler")) for o in chain["chain_links"]),
        (chain["front_rod"], ("location",)),
        (chain["front_rocker_rig"], ("rotation_euler",)),
        (glock["trigger_rig"], ("rotation_euler",)),
        (chain["glock_sear"], ("location",)),
        (chain["glock_striker"], ("location",)),
    )
    for obj, paths in interp_targets:
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
