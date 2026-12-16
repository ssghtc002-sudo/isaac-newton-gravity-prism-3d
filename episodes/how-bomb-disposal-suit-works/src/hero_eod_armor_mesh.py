"""hero_eod_armor_mesh.py — Continuous Overlapping EOD-9 Ballistic Suit, Zero-Clip Arms/Hips & Flush Webbing (<= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_eod_blast_vfx as BV
import hero_eod_gear_parts as GP
import hero_eod_suit_parts as SP


def _build_arm_assembly(col: Any, up: Any, pivot_z: float, mats: dict[str, Any], sy: float) -> tuple[Any, Any, list[Any], tuple[float, float, float]]:
    """Articulated 2-joint EOD-9 arm with flush deltoid pauldron, SUBSURF sleeves & forearm-aligned zero-clip glove."""
    tag = "R" if sy < 0 else "L"
    sh_w = Vector((0.020, sy * 0.252, 1.402))
    el_w = Vector((0.072, sy * 0.278, 1.128))
    wr_w = Vector((0.214, sy * 0.236, 0.988))

    arm_piv = bpy.data.objects.new(f"EOD_Arm_Pivot_{tag}", None)
    arm_piv.parent, arm_piv.location = up, Vector((sh_w.x, sh_w.y, sh_w.z - pivot_z))
    col.objects.link(arm_piv)
    el_piv = bpy.data.objects.new(f"EOD_Forearm_Pivot_{tag}", None)
    el_piv.parent, el_piv.location = arm_piv, el_w - sh_w
    col.objects.link(el_piv)

    bm_u_nom, bm_u_pld, bm_u_pad, bm_u_web, bm_u_hw = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    u_el = tuple(el_w - sh_w)
    u_ax = (u_el[0], u_el[1], u_el[2])
    bmesh.ops.create_uvsphere(bm_u_nom, u_segments=22, v_segments=14, radius=1.0, matrix=Matrix.Translation((0.0, -sy * 0.015, 0.005)) @ Matrix.Diagonal((0.102, 0.100, 0.096, 1.0)))
    SP.add_tapered_seg(bm_u_nom, (0.0, 0.0, 0.010), u_el, (0.092, 0.088), (0.078, 0.076), segs=24, rings=9, bulge=0.04, flat_fac=0.06, baffle_grooves=3)
    bmesh.ops.create_uvsphere(bm_u_nom, u_segments=20, v_segments=12, radius=0.080, matrix=Matrix.Translation(el_w - sh_w))
    # Outer pauldron built as separate mesh so EOD_ArmUpper_Nomex X-ray silhouette stays 100% seamless (ZERO horizontal seam!)
    SP.add_sculpted_pauldron(bm_u_pld, sy, r_in=0.094, z_top=0.072, z_bot=-0.105, thick=0.013, u_el=u_el)
    SP.add_sculpted_pauldron(bm_u_pad, sy, r_in=0.089, z_top=-0.042, z_bot=-0.195, thick=0.010, u_el=u_el)
    ua_arc = (-170.0, -10.0) if sy < 0 else (10.0, 170.0)
    SP.add_strap_and_dring(bm_u_web, bm_u_hw, tuple((el_w - sh_w) * 0.56), u_ax, 0.083, 0.081, 0.024, sy, pad_arc_deg=ua_arc, pad_bump=0.014)

    bm_f_nom, bm_f_pad, bm_f_web, bm_f_hw, bm_glv = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    f_wr = tuple(wr_w - el_w)
    f_ax = (f_wr[0], f_wr[1], f_wr[2])
    SP.add_tapered_seg(bm_f_nom, (0.0, 0.0, 0.0), f_wr, (0.076, 0.074), (0.046, 0.044), segs=24, rings=9, bulge=0.05, flat_fac=0.06, baffle_grooves=3)
    fa0, fa1 = (-135.0, -15.0) if sy < 0 else (15.0, 135.0)
    SP.add_outward_armor_shell(bm_f_pad, tuple((wr_w - el_w) * 0.36), f_ax, 0.066, 0.064, 0.105, fa0, fa1, thick=0.009, u_segs=14, v_segs=5, taper_bot=0.90)
    SP.add_strap_and_dring(bm_f_web, bm_f_hw, tuple((wr_w - el_w) * 0.42), f_ax, 0.064, 0.062, 0.021, sy, pad_arc_deg=(fa0, fa1), pad_bump=0.011)
    SP.add_aligned_glove(bm_glv, f_wr, sy)

    for b in (bm_u_nom, bm_u_pld, bm_u_pad, bm_u_web, bm_u_hw, bm_f_nom, bm_f_pad, bm_f_web, bm_f_hw, bm_glv):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    objs = [
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_ArmUpper_Nomex_{tag}", bm_u_nom, [mats["nomex_olive"]], arm_piv), 1),
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_ArmUpper_Pauldron_Outer_{tag}", bm_u_pld, [mats["nomex_olive"]], arm_piv), 1),
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_ArmUpper_Pauldron_{tag}", bm_u_pad, [mats["tactical_pad"]], arm_piv), 1),
        BV.mesh_from_bm(col, f"EOD_ArmUpper_Webbing_{tag}", bm_u_web, [mats["nomex_webbing"]], arm_piv),
        BV.mesh_from_bm(col, f"EOD_ArmUpper_DRings_{tag}", bm_u_hw, [mats["parkerized_steel"]], arm_piv),
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_Forearm_Nomex_{tag}", bm_f_nom, [mats["nomex_olive"]], el_piv), 1),
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_Forearm_Pad_{tag}", bm_f_pad, [mats["tactical_pad"]], el_piv), 1),
        BV.mesh_from_bm(col, f"EOD_Forearm_Webbing_{tag}", bm_f_web, [mats["nomex_webbing"]], el_piv),
        BV.mesh_from_bm(col, f"EOD_Forearm_DRings_{tag}", bm_f_hw, [mats["parkerized_steel"]], el_piv),
        SP.add_subsurf(BV.mesh_from_bm(col, f"EOD_Arm_Glove_{tag}", bm_glv, [mats["mannequin_body"]], el_piv), 1),
    ]
    glv_obj = objs[-1]
    glv_obj.shape_key_add(name="Basis")
    sk_curl = glv_obj.shape_key_add(name="Beat4_Grip_Curl")
    wr_v = Vector(f_wr)
    f_d = wr_v.normalized()
    p_in = (Vector((0.0, -sy, 0.0)) - f_d * (-sy * f_d.y)).normalized()
    dorsal = f_d.cross(p_in).normalized()
    if dorsal.x < 0.0:
        dorsal = -dorsal
    if sy < 0.0:
        # LOCKED Beat 4 right glove on waist belt — DO NOT MODIFY!
        knuckle_pt = wr_v + f_d * 0.082
        for i, v in enumerate(glv_obj.data.vertices):
            rel = v.co - knuckle_pt
            along = rel.dot(f_d)
            if along > 0.0:
                w = min(1.0, along / 0.068)
                sk_curl.data[i].co = v.co + p_in * (0.022 * w * w) - f_d * (0.010 * w * w)
    else:
        # Weighty semi-closed Beat 4 left tactical gloved fist: fingers curled flush into palm, thumb tucked neatly forward/inward, zero hollow C-hook or protruding nub!
        for i, v in enumerate(glv_obj.data.vertices):
            rel = v.co - wr_v
            a, p, b = rel.dot(f_d), rel.dot(p_in), rel.dot(dorsal)
            na, np_, nb = a, p, b
            if 0.014 < a < 0.092:
                w_p = math.sin(math.pi * max(0.0, min(1.0, (a - 0.014) / 0.078)))
                if np_ < -0.014:
                    np_ = -0.014 + (np_ + 0.014) * 0.42
                else:
                    np_ += 0.004 * w_p
                if nb > 0.025 and np_ < -0.008:
                    nb = 0.025 + (nb - 0.025) * 0.42
            is_thumb = (0.018 < a < 0.096 and p > 0.018 and b > 0.002)
            if is_thumb:
                wt = max(0.0, min(1.0, (a - 0.018) / 0.042)) * max(0.0, min(1.0, (p - 0.018) / 0.016))
                np_ -= 0.021 * wt
                nb -= 0.011 * wt
                na += 0.008 * wt
            elif a > 0.078:
                da, dp = a - 0.078, p - 0.006
                t = min(1.0, math.hypot(da, dp) / 0.062)
                ang = math.radians(94.0) * (t ** 0.84)
                ca, sa = math.cos(ang), math.sin(ang)
                rad_s = 1.0 - 0.24 * t
                na = 0.078 + (da * ca - dp * sa) * rad_s
                np_ = 0.006 + (da * sa + dp * ca) * rad_s
                if np_ > 0.026:
                    np_ = 0.026 + (np_ - 0.026) * 0.42
                nb = nb * (1.0 - 0.14 * t)
            sk_curl.data[i].co = wr_v + f_d * na + p_in * np_ + dorsal * nb
        objs.append(GP.build_beat4_left_tactical_fist(col, el_piv, f_wr, sy, mats))
    return arm_piv, el_piv, objs, f_wr


def _recess_pt_behind_chest_plate(p: Vector) -> Vector:
    """Smoothly recess torso strictly INSIDE chest plate footprint & deep cutaway cavity (ZERO vertical chest crease!)."""
    import eod_contract as C

    ang = math.radians(C.CHEST_PLATE_ANGLE_DEG)
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy, dz = p.x - C.TECH_CHEST_POS[0], p.y - C.TECH_CHEST_POS[1], p.z - C.TECH_CHEST_POS[2]
    lx, lz = ca * dx + sa * dz, -sa * dx + ca * dz
    if abs(dy) < 0.096 and -0.114 < lz < 0.056 and lx > -0.152:
        lx = -0.152
    elif abs(dy) < 0.144 and -0.154 < lz < 0.154 and lx > -0.026:
        wy = 1.0 - C.smoothstep(0.116, 0.144, abs(dy))
        wz = C.smoothstep(-0.154, -0.130, lz) * (1.0 - C.smoothstep(0.130, 0.154, lz))
        lx = C.lerp(lx, -0.026, wy * wz)
    else:
        return p
    return Vector((C.TECH_CHEST_POS[0] + ca * lx - sa * lz, p.y, C.TECH_CHEST_POS[2] + sa * lx + ca * lz))


def build_sculpted_eod9_armor(
    col: Any, suit_root: Any, mats: dict[str, Any], upper_pivot: Any = None, pivot_z: float = 0.86,
) -> tuple[list[Any], list[tuple[Any, Any]], list[Any], list[Any], list[Any]]:
    """Build Med-Eng EOD-10 suit: quilted baffles, tapered waist harness, flat webbed straps + buckles & contoured pads."""
    objs, crouch_objs = [], []
    up = upper_pivot if upper_pivot is not None else suit_root
    dz = -pivot_z if upper_pivot is not None else 0.0

    objs.append(SP.build_scooped_blast_collar(col, up, dz, mats["nomex_olive"]))

    # Contoured quilted ballistic torso tapering naturally into hips (ZERO blocky hip bulge or vertical chest crease!)
    bm_t = bmesh.new()
    SP.add_tapered_seg(bm_t, (-0.008, 0.0, 0.82), (0.016, 0.0, 1.45), (0.148, 0.198), (0.168, 0.232), segs=44, rings=24, bulge=0.055, flat_fac=0.04, baffle_grooves=5)
    for v in bm_t.verts:
        v.co = _recess_pt_behind_chest_plate(v.co)
    bmesh.ops.recalc_face_normals(bm_t, faces=list(bm_t.faces))
    objs.append(SP.add_subsurf(BV.mesh_from_bm(col, "EOD_Torso_Backpack", bm_t, [mats["nomex_olive"]], up, (0.0, 0.0, dz)), 1))

    # Detailed Med-Eng EOD-10 rear blower/cooling backpack + dual flexible cooling hoses (visible in 0210/0372!)
    objs.extend(GP.build_rear_cooling_backpack(col, up, dz, mats))

    arm_pivots: list[tuple[Any, Any]] = []
    for sy in (-1.0, 1.0):
        apiv, epiv, aobjs, _ = _build_arm_assembly(col, up, pivot_z, mats, sy)
        arm_pivots.append((apiv, epiv))
        objs.extend(aobjs)

    # Continuous ballistic trousers with contoured hip/thigh armor panels & sculpted hardshell tactical knee pads
    bm_legs, bm_leg_plt, bm_leg_web, bm_leg_hw = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    bm_boot, bm_sole = bmesh.new(), bmesh.new()
    SP.add_tapered_seg(bm_legs, (-0.006, 0.0, 0.76), (-0.002, 0.0, 0.94), (0.142, 0.194), (0.148, 0.198), segs=32, rings=8, bulge=0.04, flat_fac=0.04)
    for sy in (-1.0, 1.0):
        st = 0.045 if sy < 0.0 else -0.045
        p_hip, p_kn, p_ank = (-0.006, sy * 0.116, 0.895), (0.048 + st * 0.5, sy * 0.124, 0.495), (st, sy * 0.128, 0.168)
        bmesh.ops.create_uvsphere(bm_legs, u_segments=22, v_segments=14, radius=1.0, matrix=Matrix.Translation((-0.006, sy * 0.114, 0.845)) @ Matrix.Diagonal((0.120, 0.116, 0.122, 1.0)))
        SP.add_tapered_seg(bm_legs, p_hip, p_kn, (0.120, 0.116), (0.102, 0.102), segs=26, rings=10, bulge=0.04, flat_fac=0.05, baffle_grooves=3)
        bmesh.ops.create_uvsphere(bm_legs, u_segments=20, v_segments=12, radius=0.102, matrix=Matrix.Translation(p_kn))
        SP.add_tapered_seg(bm_legs, p_kn, p_ank, (0.102, 0.102), (0.082, 0.084), segs=26, rings=10, bulge=0.04, flat_fac=0.05, baffle_grooves=3)
        th_ax = (p_kn[0] - p_hip[0], p_kn[1] - p_hip[1], p_kn[2] - p_hip[2])
        sh_ax = (p_ank[0] - p_kn[0], p_ank[1] - p_kn[1], p_ank[2] - p_kn[2])
        th_mid, sh_mid = tuple(0.5 * (p_hip[j] + p_kn[j]) for j in range(3)), tuple(0.5 * (p_kn[j] + p_ank[j]) for j in range(3))
        SP.add_outward_armor_shell(bm_leg_plt, th_mid, th_ax, 0.112, 0.110, 0.235, -74.0, 74.0, thick=0.011, u_segs=16, v_segs=6)
        SP.add_outward_armor_shell(bm_leg_plt, sh_mid, sh_ax, 0.092, 0.092, 0.210, -68.0, 68.0, thick=0.010, u_segs=16, v_segs=6)
        # Sculpted dual-layer tactical hardshell knee pad + securing straps
        SP.add_outward_armor_shell(bm_boot, (0.050 + st * 0.5, sy * 0.124, 0.498), (0.0, 0.0, 1.0), 0.104, 0.102, 0.132, -62.0, 62.0, thick=0.013, u_segs=16, v_segs=6)
        SP.add_outward_armor_shell(bm_sole, (0.054 + st * 0.5, sy * 0.124, 0.498), (0.0, 0.0, 1.0), 0.112, 0.108, 0.088, -42.0, 42.0, thick=0.008, u_segs=12, v_segs=4)
        # Outer-lateral matte polymer leg strap buckles (ZERO shiny inner-thigh/crotch buckle glint!)
        leg_b_ang = -72.0 if sy > 0 else 72.0
        SP.add_strap_and_dring(bm_leg_web, bm_leg_hw, (th_mid[0], th_mid[1], th_mid[2] + 0.028), th_ax, 0.111, 0.109, 0.025, sy, pad_arc_deg=(-74.0, 74.0), pad_bump=0.012, buckle_ang_deg=leg_b_ang)
        SP.add_strap_and_dring(bm_leg_web, bm_leg_hw, (sh_mid[0], sh_mid[1], sh_mid[2] + 0.024), sh_ax, 0.090, 0.090, 0.023, sy, pad_arc_deg=(-68.0, 68.0), pad_bump=0.012, buckle_ang_deg=leg_b_ang)
        SP.add_sculpted_boot(bm_boot, bm_sole, sy)

    for b in (bm_legs, bm_leg_plt, bm_leg_web, bm_leg_hw, bm_boot, bm_sole):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    leg_group = [
        SP.add_subsurf(BV.mesh_from_bm(col, "EOD_Padded_Limbs", bm_legs, [mats["nomex_olive"]], suit_root), 1),
        BV.mesh_from_bm(col, "EOD_Leg_Armor_Panels", bm_leg_plt, [mats["tactical_pad"]], suit_root, smooth=True),
        BV.mesh_from_bm(col, "EOD_Leg_Webbing", bm_leg_web, [mats["nomex_webbing"]], suit_root, smooth=False),
        BV.mesh_from_bm(col, "EOD_Leg_DRings", bm_leg_hw, [mats["mannequin_body"]], suit_root, smooth=False),
        BV.mesh_from_bm(col, "EOD_Tactical_Boots_Gloves", bm_boot, [mats["mannequin_body"]], suit_root),
        BV.mesh_from_bm(col, "EOD_Boot_Lug_Soles", bm_sole, [mats["rubber_track"]], suit_root),
    ]
    for obj in leg_group:
        obj.shape_key_add(name="Basis")
        sk_cr, sk_st, sk_af = obj.shape_key_add(name="Impact_Crouch"), obj.shape_key_add(name="Approach_Stride"), obj.shape_key_add(name="Heroic_Aftermath")
        for i, v in enumerate(obj.data.vertices):
            x, y, z = v.co.x, v.co.y, v.co.z
            side = -1.0 if y < 0.0 else 1.0
            leg_w = min(1.0, max(0.0, (0.72 - z) / 0.28))
            hip_w = min(1.0, max(0.0, (z - 0.56) / 0.30))
            u_z = min(1.0, max(0.0, (z - 0.14) / 0.72))
            stag_cr = (-side) * 0.118 * leg_w
            knee_cr = 0.092 * math.sin(math.pi * u_z) + 0.072 * (hip_w ** 1.15)
            rear_tuck = 0.036 * hip_w * max(0.0, -x / 0.16)
            drop_cr = -0.105 * (u_z ** 1.05)
            sk_cr.data[i].co = Vector((x + stag_cr + knee_cr + rear_tuck, y + side * 0.008 * leg_w, max(0.0, z + drop_cr) if z < 0.06 else z + drop_cr))
            # Athletic weighty forward tactical knee-bend stride (0210)
            stride_x = (-side) * 0.190 * leg_w + 0.044 * u_z
            knee_st = 0.068 * math.sin(math.pi * u_z) * (1.0 if side < 0 else 0.45)
            y_inline = y * (0.90 if z > 0.22 else 0.94)
            heel_lift = 0.064 * min(1.0, max(0.0, (0.14 - x) / 0.22)) * min(1.0, max(0.0, (0.36 - z) / 0.22)) if (side > 0.0 and z < 0.36) else 0.0
            sk_st.data[i].co = Vector((x + stride_x + knee_st, y_inline, max(0.0, z - 0.038 * (u_z ** 1.1) + heel_lift)))
            # Wide athletic heroic aftermath stance (1812): left leg (+Y) forward/out, right leg (-Y) back/out -> huge daylight gap!
            st_af = min(1.0, max(0.0, (0.86 - z) / 0.46))
            af_x = (side * 0.155 * st_af) + (0.056 if side > 0 else 0.032) * math.sin(math.pi * u_z) + 0.014 * hip_w
            af_y = y + side * 0.072 * st_af
            af_z = z - 0.046 * (u_z ** 1.05)
            sk_af.data[i].co = Vector((x + af_x, af_y, max(0.0, af_z) if z < 0.06 else af_z))
        crouch_objs.append(obj)
    objs.extend(leg_group)

    # Layered quilted groin blast shield + bilateral upper-thigh ballistic protector flaps + abdomen armor overlay
    bm_g = bmesh.new()
    SP.add_outward_armor_shell(bm_g, (0.006, 0.0, 0.815), (0.0, 0.0, 1.0), 0.152, 0.194, 0.215, -42.0, 42.0, thick=0.016, u_segs=16, v_segs=6, taper_bot=0.72)
    SP.add_outward_armor_shell(bm_g, (0.008, 0.0, 0.728), (0.0, 0.0, 1.0), 0.154, 0.190, 0.088, -32.0, 32.0, thick=0.013, u_segs=14, v_segs=4, taper_bot=0.66)
    SP.add_outward_armor_shell(bm_g, (0.002, 0.0, 1.055), (0.0, 0.0, 1.0), 0.160, 0.212, 0.145, -58.0, 58.0, thick=0.012, u_segs=18, v_segs=5, taper_bot=0.92)
    for sy in (-1.0, 1.0):
        a0_f, a1_f = (-86.0, -34.0) if sy < 0 else (34.0, 86.0)
        SP.add_outward_armor_shell(bm_g, (0.002, 0.0, 0.855), (0.0, 0.0, 1.0), 0.155, 0.200, 0.185, a0_f, a1_f, thick=0.013, u_segs=12, v_segs=5, taper_bot=0.84)
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Groin_Blast_Guard", bm_g, [mats["tactical_pad"]], up, (0.0, 0.0, dz)))

    bm_bal = bmesh.new()
    SP.add_tapered_seg(bm_bal, (0.008, 0.0, 1.47), (0.012, 0.0, 1.60), (0.068, 0.066), (0.064, 0.062), segs=20, rings=4, bulge=0.02)
    bmesh.ops.create_uvsphere(bm_bal, u_segments=24, v_segments=16, radius=1.0, matrix=Matrix.Translation((0.004, 0.0, 1.654)) @ Matrix.Diagonal((0.086, 0.078, 0.100, 1.0)))
    for sy in (-1.0, 1.0):
        bmesh.ops.create_cone(bm_bal, cap_ends=True, segments=16, radius1=0.036, radius2=0.030, depth=0.024, matrix=Matrix.Translation((0.004, sy * 0.086, 1.648)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    bmesh.ops.recalc_face_normals(bm_bal, faces=list(bm_bal.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Balaclava_Head", bm_bal, [mats["helmet_liner"]], up, (0.0, 0.0, dz)))

    # Crisp flat contoured nylon MOLLE/PALS straps + heavy waist harness/belt + quick-release metal buckles
    bm_w, bm_hw = bmesh.new(), bmesh.new()
    for sy in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.122, sy * 0.126, 1.412)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.078, 0.034, 0.007, 1.0)))
        for wz in (1.175, 1.245, 1.315, 1.375):
            SP.add_outward_armor_shell(bm_w, (0.004, 0.0, wz), (0.0, 0.0, 1.0), 0.171, 0.231, 0.024, 38.0 if sy > 0 else -128.0, 128.0 if sy > 0 else -38.0, thick=0.0055, u_segs=14, v_segs=2, taper_bot=1.0)
            a_bk = math.radians(74.0 if sy > 0 else -74.0)
            bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((0.004 + 0.178 * math.cos(a_bk), 0.238 * math.sin(a_bk), wz)) @ Matrix.Rotation(a_bk, 4, "Z") @ Matrix.Diagonal((0.008, 0.032, 0.030, 1.0)))
    # Front abdomen & groin horizontal MOLLE PALS webbing rails
    for mz, rad_x, rad_y, span_a in ((1.032, 0.173, 0.224, 48.0), (1.084, 0.174, 0.225, 48.0), (0.835, 0.169, 0.210, 34.0)):
        SP.add_outward_armor_shell(bm_w, (0.004, 0.0, mz), (0.0, 0.0, 1.0), rad_x, rad_y, 0.022, -span_a, span_a, thick=0.0048, u_segs=14, v_segs=2, taper_bot=1.0)
    # Heavy contoured tactical waist belt + central cobra buckle + twin hip MOLLE pouches + rear harness belt
    SP.add_outward_armor_shell(bm_w, (-0.002, 0.0, 0.965), (0.0, 0.0, 1.0), 0.158, 0.210, 0.056, -180.0, 180.0, thick=0.008, u_segs=36, v_segs=2, taper_bot=1.0)
    bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((0.165, 0.0, 0.965)) @ Matrix.Diagonal((0.014, 0.072, 0.062, 1.0)))
    for sy in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0.095, sy * 0.188, 0.965)) @ Matrix.Rotation(math.radians(sy * 36.0), 4, "Z") @ Matrix.Diagonal((0.042, 0.088, 0.092, 1.0)))
    bmesh.ops.bevel(bm_w, geom=list(bm_w.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.bevel(bm_hw, geom=list(bm_hw.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    for b in (bm_w, bm_hw):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Webbing_Straps", bm_w, [mats["nomex_webbing"]], up, (0.0, 0.0, dz), smooth=False))
    objs.append(BV.mesh_from_bm(col, "EOD_Side_Harness_Buckles", bm_hw, [mats["parkerized_steel"]], up, (0.0, 0.0, dz), smooth=False))

    buckles: list[Any] = []
    for idx, sy in enumerate((-1.0, 1.0)):
        bm_b = bmesh.new()
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Diagonal((0.010, 0.038, 0.030, 1.0)))
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
        bk = BV.mesh_from_bm(col, f"EOD_Chest_Buckle_{idx}", bm_b, [mats["parkerized_steel"]], up, (0.172, sy * 0.126, 1.418 + dz), (0.0, -16.0, 0.0), smooth=False)
        buckles.append(bk)
        objs.append(bk)
    return objs, arm_pivots, buckles, crouch_objs, []
