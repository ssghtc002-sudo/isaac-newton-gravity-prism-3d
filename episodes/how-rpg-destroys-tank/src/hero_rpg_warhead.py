"""hero_rpg_warhead.py — Double-Wall CNC Cutaway PG-7V: Crushed Striker, Receding Comp-B, Continuous Munroe Cone & Blasted Nose."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_DIR = Path(__file__).resolve().parents[1]
_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_DIR.parents[1] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_rpg_armor  # noqa: E402
import hero_rpg_flight as FL  # noqa: E402
import hero_rpg_tank_hull  # noqa: E402
import rpg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _build_half_lathe(
    profile: list[tuple[float, float, float]], phi0: float = 0.0, phi1: float = math.pi,
    segs: int = 56, outer_mi: int = 0, inner_mi: int = 1, cut_mi: int = 2,
) -> Any:
    """Solid 3-material CNC half-section lathe along +X (`outer_mi`, `inner_mi`, `cut_mi`) open toward `-Y` camera."""
    bm = bmesh.new()
    out_grid, in_grid = [], []
    for x, r_o, r_i in profile:
        ro_row, ri_row = [], []
        for s in range(segs + 1):
            ang = phi0 + (phi1 - phi0) * (s / segs)
            cy, cz = math.sin(ang), math.cos(ang)
            ro_row.append(bm.verts.new((x, r_o * cy, r_o * cz)))
            ri_row.append(bm.verts.new((x, max(0.0004, r_i) * cy, max(0.0004, r_i) * cz)))
        out_grid.append(ro_row)
        in_grid.append(ri_row)
    for i in range(len(profile) - 1):
        for s in range(segs):
            bm.faces.new((out_grid[i][s], out_grid[i][s + 1], out_grid[i + 1][s + 1], out_grid[i + 1][s])).material_index = outer_mi
            bm.faces.new((in_grid[i][s + 1], in_grid[i][s], in_grid[i + 1][s], in_grid[i + 1][s + 1])).material_index = inner_mi
        for s_edge, flip in ((0, False), (segs, True)):
            vs = (out_grid[i][s_edge], out_grid[i + 1][s_edge], in_grid[i + 1][s_edge], in_grid[i][s_edge])
            bm.faces.new(vs[::-1] if flip else vs).material_index = cut_mi
    for idx, flip in ((0, True), (len(profile) - 1, False)):
        for s in range(segs):
            vs = (out_grid[idx][s], out_grid[idx][s + 1], in_grid[idx][s + 1], in_grid[idx][s])
            bm.faces.new(vs[::-1] if flip else vs).material_index = cut_mi
    return bm


def _build_receding_rdx(col: Any, mat: Any, cut_root: Any) -> tuple[Any, list[tuple[float, Any]]]:
    """Granular Comp-B fill with 5 progressive burn-recede shape keys so unburned RDX NEVER bleeds through fire!"""
    n_x = 18
    rdx_prof: list[tuple[float, float, float]] = []
    for k in range(n_x + 1):
        u = k / n_x
        x = C.lerp(-0.184, -0.344, u)
        r_o = 0.0388 if x >= -0.295 else C.lerp(0.0388, 0.0255, C.clamp((-0.295 - x) / 0.049, 0.0, 1.0))
        if x >= C.CONE_APEX_LOCAL_X:
            uc = C.clamp((C.CONE_BASE_LOCAL_X - x) / max(1e-4, C.CONE_BASE_LOCAL_X - C.CONE_APEX_LOCAL_X), 0.0, 1.0)
            r_i = C.lerp(C.CONE_RADIUS_M, 0.0046, uc) + 0.0006
        else:
            r_i = 0.0046
        rdx_prof.append((x, r_o, min(r_o - 0.0012, r_i)))
    rdx_obj = FL.make_obj("PG7V_RDX_Charge", _build_half_lathe(rdx_prof, segs=64, outer_mi=0, inner_mi=0, cut_mi=0), [mat], col, cut_root)
    rdx_obj.shape_key_add(name="Basis", from_mix=False)
    burn_fronts = (-0.312, -0.278, -0.244, -0.212, -0.184)
    sk_burn: list[tuple[float, Any]] = []
    for idx, xf in enumerate(burn_fronts):
        sk = rdx_obj.shape_key_add(name=f"RDX_Burn_{idx}", from_mix=False)
        for v in sk.data:
            if v.co.x < xf:
                v.co.x = xf
                r_o_f = 0.0388 if xf >= -0.295 else C.lerp(0.0388, 0.0255, C.clamp((-0.295 - xf) / 0.049, 0.0, 1.0))
                uc_f = C.clamp((C.CONE_BASE_LOCAL_X - xf) / max(1e-4, C.CONE_BASE_LOCAL_X - C.CONE_APEX_LOCAL_X), 0.0, 1.0)
                r_i_f = (C.lerp(C.CONE_RADIUS_M, 0.0046, uc_f) + 0.0006) if xf >= C.CONE_APEX_LOCAL_X else 0.0046
                r_cur = max(1e-4, math.hypot(v.co.y, v.co.z))
                r_clamped = C.clamp(r_cur, r_i_f, r_o_f)
                v.co.y *= r_clamped / r_cur
                v.co.z *= r_clamped / r_cur
        sk_burn.append((xf, sk))
    return rdx_obj, sk_burn


def _build_continuous_munroe_cone(col: Any, mat: Any, cut_root: Any) -> tuple[Any, Any, Any]:
    """ONE unbroken 72-seg forged copper cone collapsing smoothly from rear apex into rightward Mach-25 spear (ZERO detached carrot!)."""
    cone_prof = [
        (C.lerp(C.CONE_BASE_LOCAL_X, C.CONE_APEX_LOCAL_X, k / 31.0), r, max(0.0012, r - 0.0024))
        for k in range(32) for r in (C.lerp(C.CONE_RADIUS_M, 0.0036, k / 31.0),)
    ]
    cone = FL.make_obj("PG7V_Copper_Cone", _build_half_lathe(cone_prof, segs=72, outer_mi=0, inner_mi=0, cut_mi=0), [mat], col, cut_root)
    cone.shape_key_add(name="Basis", from_mix=False)
    sk_mid = cone.shape_key_add(name="Mid_Collapse", from_mix=False)
    sk_inv = cone.shape_key_add(name="Inverted_Jet", from_mix=False)

    for v in sk_mid.data:
        u = C.clamp((C.CONE_BASE_LOCAL_X - v.co.x) / max(1e-4, C.CONE_BASE_LOCAL_X - C.CONE_APEX_LOCAL_X), 0.0, 1.0)
        r_orig = max(1e-4, math.hypot(v.co.y, v.co.z))
        is_in = r_orig < C.lerp(C.CONE_RADIUS_M, 0.0036, u) - 0.0009
        if u <= 0.42:
            t1 = u / 0.42
            v.co.x = C.lerp(-0.180, -0.228, t1 ** 0.90)
            r_t = C.lerp(0.0325, 0.0072, t1 ** 1.10)
        elif u <= 0.56:
            t2 = (u - 0.42) / 0.14
            v.co.x = C.lerp(-0.228, -0.244, math.sin(math.pi * t2))
            r_t = C.lerp(0.0072, 0.0068, t2) + 0.0022 * math.sin(math.pi * t2)
        else:
            t3 = (u - 0.56) / 0.44
            v.co.x = C.lerp(-0.228, -0.036, t3 ** 1.05)
            r_t = C.lerp(0.0068, 0.0018, t3 ** 0.85)
        sc = max(0.00075, r_t - (0.0010 if is_in else 0.0)) / r_orig
        v.co.y *= sc
        v.co.z *= sc

    for v in sk_inv.data:
        u = C.clamp((C.CONE_BASE_LOCAL_X - v.co.x) / max(1e-4, C.CONE_BASE_LOCAL_X - C.CONE_APEX_LOCAL_X), 0.0, 1.0)
        r_orig = max(1e-4, math.hypot(v.co.y, v.co.z))
        is_in = r_orig < C.lerp(C.CONE_RADIUS_M, 0.0036, u) - 0.0009
        v.co.x = C.lerp(-0.268, -0.012, u ** 1.05)
        r_t = C.lerp(0.0068, 0.0018, u ** 0.82)
        sc = max(0.00075, r_t - (0.0010 if is_in else 0.0)) / r_orig
        v.co.y *= sc
        v.co.z *= sc
    return cone, sk_mid, sk_inv


def _build_cutaway_warhead(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Double-wall CNC cutaway PG-7V: crushing striker, -25% piezo, receding Comp-B, unbroken Munroe cone & blasted nose."""
    cut_root = FL.link_obj(col, bpy.data.objects.new("PG7V_Cutaway_Root", None), root)
    cut_root.location = Vector((C.ARMOR_FRONT_X, 0.0, 0.0))
    open_f = int(C.EV["nose_impact"]) - 4
    blast_hide_f = int(C.EV["spear_formation"]) + 24
    handoff_f = int(C.EV["spear_formation"]) + 26

    shell_prof = [(-0.008, 0.0115, 0.0072), (-0.045, 0.0135, 0.0092), (-0.090, 0.0285, 0.0242), (-0.145, 0.0415, 0.0372), (-0.185, 0.0432, 0.0392), (-0.295, 0.0432, 0.0392), (-0.365, 0.0325, 0.0278), (-0.430, 0.0205, 0.0155), (-0.520, 0.0195, 0.0145)]
    casing = FL.make_obj("PG7V_CNC_Cutaway_Casing", _build_half_lathe(shell_prof, segs=64, outer_mi=0, inner_mi=1, cut_mi=2), [mats["olive_warhead"], mats["warhead_inner"], mats["warhead_cut"]], col, cut_root)
    inner_liner = FL.make_obj("PG7V_Inner_Standoff_Liner", _build_half_lathe([(-0.036, 0.0082, 0.0064), (-0.088, 0.0218, 0.0200), (-0.145, 0.0338, 0.0320), (-0.178, 0.0376, 0.0358)], segs=56, outer_mi=0, inner_mi=0, cut_mi=1), [mats["warhead_inner"], mats["warhead_cut"]], col, cut_root)

    bm_st = bmesh.new()
    prev_st = None
    for x_s, r_s in ((-0.013, 0.0096), (-0.009, 0.0094), (-0.005, 0.0086), (-0.002, 0.0074), (0.000, 0.0052)):
        ring = [bm_st.verts.new((x_s, r_s * math.cos(2.0 * math.pi * s / 32), r_s * math.sin(2.0 * math.pi * s / 32))) for s in range(32)]
        if prev_st is not None:
            for s in range(32):
                sn = (s + 1) % 32
                bm_st.faces.new((prev_st[s], prev_st[sn], ring[sn], ring[s]))
        prev_st = ring
    bm_st.faces.new(prev_st)
    striker = FL.make_obj("PG7V_Nose_Striker", bm_st, [mats["warhead_cut"]], col, cut_root)
    striker.shape_key_add(name="Basis", from_mix=False)
    sk_crush = striker.shape_key_add(name="Crushed", from_mix=False)
    for v in sk_crush.data:
        u_f = C.clamp((v.co.x + 0.013) / 0.013, 0.0, 1.0)
        v.co.x = C.lerp(-0.013, -0.0003, u_f ** 0.55)
        flare = 1.0 + 0.40 * (u_f ** 1.3)
        v.co.y *= flare
        v.co.z *= flare

    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bm_pz = bmesh.new()
    bmesh.ops.create_cone(bm_pz, cap_ends=True, cap_tris=False, segments=8, radius1=0.0074, radius2=0.0074, depth=0.016, matrix=rot_y90)
    piezo = FL.make_obj("PG7V_Piezo_Crystal", bm_pz, [mats["piezo_crystal"]], col, cut_root, smooth=False)
    piezo.location = Vector((C.PIEZO_LOCAL_X, 0.0, 0.0))

    bm_el = bmesh.new()
    for dx in (-0.0095, 0.0095):
        bmesh.ops.create_cone(bm_el, cap_ends=True, cap_tris=False, segments=28, radius1=0.0082, radius2=0.0082, depth=0.0028, matrix=Matrix.Translation((C.PIEZO_LOCAL_X + dx, 0.0, 0.0)) @ rot_y90)
    bmesh.ops.create_cone(bm_el, cap_ends=True, cap_tris=False, segments=32, radius1=0.0165, radius2=0.0145, depth=0.036, matrix=Matrix.Translation((C.TAIL_DETONATOR_LOCAL_X, 0.0, 0.0)) @ rot_y90)
    detonator = FL.make_obj("PG7V_Tail_Detonator", bm_el, [mats["gold_highlight"]], col, cut_root)

    wire_c = bpy.data.curves.new("PG7V_Electric_Wire_Curve", "CURVE")
    wire_c.dimensions, wire_c.bevel_depth, wire_c.bevel_resolution = "3D", 0.0016, 4
    wire_c.materials.append(mats["gold_highlight"])
    sp = wire_c.splines.new("POLY")
    w_pts = [(-0.028, -0.0020, 0.004), (-0.085, -0.0020, 0.020), (-0.165, -0.0020, 0.0345), (-0.280, -0.0020, 0.0355), (-0.335, -0.0020, 0.018), (C.TAIL_DETONATOR_LOCAL_X, -0.0020, 0.006)]
    sp.points.add(len(w_pts) - 1)
    for i, pt in enumerate(w_pts):
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    wire_obj = FL.link_obj(col, bpy.data.objects.new("PG7V_Electric_Wire", wire_c), cut_root)

    rdx_obj, sk_burn = _build_receding_rdx(col, mats["rdx_explosive"], cut_root)
    copper_cone, sk_mid, sk_inv = _build_continuous_munroe_cone(col, mats["copper_cone"], cut_root)
    debris = hero_rpg_tank_hull.build_blasted_warhead_debris(col, mats, cut_root)

    bm_sp = bmesh.new()
    prev_ring = None
    for x, r in ((0.000, 0.0014), (-0.014, 0.0026), (-0.055, 0.0038), (-0.145, 0.0044), (-0.235, 0.0052), (-0.285, 0.0068), (-0.325, 0.0056), (-0.350, 0.0022)):
        ring = [bm_sp.verts.new((x, r * math.cos(2.0 * math.pi * s / 48), r * math.sin(2.0 * math.pi * s / 48))) for s in range(48)]
        if prev_ring is not None:
            for s in range(48):
                sn = (s + 1) % 48
                bm_sp.faces.new((prev_ring[s], prev_ring[sn], ring[sn], ring[s]))
        prev_ring = ring
    bm_sp.faces.new(prev_ring)
    copper_spear = FL.make_obj("PG7V_Copper_Spear", bm_sp, [mats["copper_spear"]], col, root)

    for obj in (casing, inner_liner, striker, piezo, detonator, wire_obj):
        SA.keyframe_visibility(obj, [(open_f, blast_hide_f)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(rdx_obj, [(open_f, int(C.EV["spear_formation"]) + 10)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(copper_cone, [(open_f, handoff_f - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(copper_spear, [(handoff_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    burn_stages = [-0.344] + [xf for xf, _ in sk_burn]
    for f in range(open_f, C.TOTAL_FRAMES + 1, 4):
        pc = C.piezo_crush_progress(float(f))
        sk_crush.value = pc
        sk_crush.keyframe_insert("value", frame=f)
        piezo.scale = Vector((1.0 - 0.25 * pc, 1.0 + 0.12 * pc, 1.0 + 0.12 * pc))
        piezo.keyframe_insert("scale", frame=f)

        xf_cur = C.lerp(-0.344, -0.184, C.detonation_wave_progress(float(f)))
        for idx, (_, sk_b) in enumerate(sk_burn):
            x_prev, x_curr = burn_stages[idx], burn_stages[idx + 1]
            x_next = burn_stages[idx + 2] if idx + 2 < len(burn_stages) else None
            if xf_cur <= x_prev:
                wb = 0.0
            elif xf_cur <= x_curr:
                wb = (xf_cur - x_prev) / max(1e-5, x_curr - x_prev)
            elif x_next is not None and xf_cur < x_next:
                wb = 1.0 - (xf_cur - x_curr) / max(1e-5, x_next - x_curr)
            else:
                wb = 1.0 if x_next is None else 0.0
            sk_b.value = C.clamp(wb, 0.0, 1.0)
            sk_b.keyframe_insert("value", frame=f)

        inv = C.copper_cone_inversion(float(f))
        if inv <= 0.56:
            sk_mid.value, sk_inv.value = C.clamp(inv / 0.56, 0.0, 1.0), 0.0
        else:
            u2 = C.clamp((inv - 0.56) / 0.44, 0.0, 1.0)
            sk_mid.value, sk_inv.value = 1.0 - u2, u2
        sk_mid.keyframe_insert("value", frame=f)
        sk_inv.keyframe_insert("value", frame=f)

        tip_x = C.copper_spear_tip_x(float(f))
        copper_spear.location = Vector((tip_x, 0.0, 0.0))
        copper_spear.scale = Vector((C.clamp((tip_x - (C.ARMOR_FRONT_X + C.CONE_APEX_LOCAL_X)) / 0.31, 0.25, 1.52), 1.0, 1.0))
        copper_spear.keyframe_insert("location", frame=f)
        copper_spear.keyframe_insert("scale", frame=f)

    SA.set_fcurve_interp((striker.data.shape_keys, piezo, rdx_obj.data.shape_keys, copper_cone.data.shape_keys, copper_spear), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"cut_root": cut_root, "casing": casing, "inner_liner": inner_liner, "piezo": piezo, "wire": wire_obj, "cone": copper_cone, "spear": copper_spear, "debris": debris}


def build_warhead_and_armor(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble watertight PG-7V flight, 4 swept steel fins, double-wall CNC cutaway, unbroken copper cone & grounded RHA."""
    rocket_root = FL.link_obj(col, bpy.data.objects.new("PG7V_Rocket_Root", None), local_roots.get("rocket"))
    flight = FL.build_flight_rocket(col, mats, rocket_root)
    cutaway = _build_cutaway_warhead(col, mats, local_roots.get("cutaway"))
    armor = hero_rpg_armor.build_rha_armor_and_splash(col, mats, local_roots.get("armor"))
    return {"rocket_root": rocket_root, "flight": flight, "cutaway": cutaway, "armor": armor}
