"""hero_vector_hardware.py — Hooded EOTech EXPS3 Optic, Fluted CRB Shroud, Glock .45 Mag & Super-V CNC Internals (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_vector_body as HB
import vector_contract as C

SLIDER_LOWER_LOCAL = (-0.018, 0.0, -0.008)


def _mat(mats: dict[str, Any], key: str, fallback: str = "vector_black_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _add_tube_x(
    bm: Any, x0: float, x1: float, r_in: float, r_out: float,
    segs: int = 44, mi: int = 0, cut_arc: tuple[float, float] | None = None,
) -> None:
    ch = min(0.00045, 0.22 * (r_out - r_in))
    prof = (
        (x0, r_in + ch, mi), (x0 + ch, r_in, mi), (x1 - ch, r_in, mi), (x1, r_in + ch, mi),
        (x1, r_out - ch, mi), (x1 - ch, r_out, mi), (x0 + ch, r_out, mi), (x0, r_out - ch, mi), (x0, r_in + ch, mi),
    )
    HB.revolve_x(bm, prof, segs=segs, arc=cut_arc)


def _build_eotech_exps3(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Authentic rounded-hood EOTech EXPS3 holographic sight with battery cylinder, emerald lens & red reticle."""
    bm = bmesh.new()
    # 0=black_steel, 1=polymer_black, 2=titanium, 3=eotech_optic_glass, 4=eotech_reticle_red
    # Sleek beveled QD Picatinny mount base + side throw lever + clamp cross-bolt
    HB.add_prism_y(bm, ((-0.044, 0.067), (0.036, 0.067), (0.042, 0.074), (0.034, 0.079), (-0.042, 0.079)), -0.0145, 0.0145, 0, 0.0014)
    HB.add_blocks(bm, (
        ((-0.014, -0.0175, 0.073), (0.028, 0.0045, 0.0065), 2),  # QD locking throw lever
        ((-0.038, 0.0, 0.083), (0.010, 0.024, 0.009), 1),        # Rear rubberized brightness button pad
    ), bev=0.0008)
    HB.add_cyl(bm, (-0.002, -0.016, 0.073), (-0.002, 0.016, 0.073), 0.0026, segs=18, mi=2)

    # Rounded inverted-U protective aluminum EOTech outer hood (12-segment arched top, ZERO blocky cube!)
    arch_pts: list[tuple[float, float]] = [(-0.0155, 0.078), (-0.0165, 0.094)]
    for k in range(11):
        ang = math.pi * (1.0 - k / 10.0)
        arch_pts.append((0.0158 * math.cos(ang), 0.098 + 0.0095 * math.sin(ang)))
    arch_pts.extend([(0.0165, 0.094), (0.0155, 0.078)])
    # Inner hood arch offset inward by 3.0mm to form a real hollow open-through optic tunnel!
    in_pts = [(y * 0.78, z - (0.0032 if z > 0.090 else 0.0)) for y, z in reversed(arch_pts[1:-1])]
    hood_ring_2d = arch_pts + in_pts
    hood_rings = [[(x, y, z) for y, z in hood_ring_2d] for x in (-0.036, -0.034, 0.010, 0.012)]
    HB.loft_rings(bm, hood_rings, mi=0, smooth=True, cap=False)
    # Close front & rear rim faces of the U-hood cleanly via beveled side/top bridge strips
    for xr in (-0.035, 0.011):
        for i in range(len(arch_pts) - 1):
            y0, z0 = arch_pts[i]
            y1, z1 = arch_pts[i + 1]
            HB.add_cyl(bm, (xr, y0, z0), (xr, y1, z1), 0.0017, segs=10, mi=0)

    # Iconic forward transverse CR123A battery compartment cylinder + knurled titanium battery cap
    HB.add_cyl(bm, (0.025, -0.017, 0.084), (0.025, 0.017, 0.084), 0.0095, segs=32, mi=1)
    HB.add_cyl(bm, (0.025, -0.0205, 0.084), (0.025, -0.016, 0.084), 0.0086, segs=24, mi=2)
    HB.add_cyl(bm, (0.025, 0.016, 0.084), (0.025, 0.0195, 0.084), 0.0086, segs=24, mi=2)
    # Side windage & elevation slotted turret dials on camera-facing flank
    for tz in (0.084, 0.094):
        HB.add_cyl(bm, (-0.010, -0.0195, tz), (-0.010, -0.0155, tz), 0.0034, segs=20, mi=2)

    # Deep recessed multi-coated emerald-ruby optical window + glowing 65-MOA red reticle ring & center dot
    HB.add_prism_y(bm, ((-0.002, 0.080), (0.002, 0.080), (0.005, 0.102), (0.001, 0.102)), -0.0115, 0.0115, 3, 0.0)
    # 65-MOA holographic red ring (16-segment emissive torus loop) + 1-MOA center dot floating inside optic
    r_ring, rx, rz = 0.0052, -0.005, 0.092
    for k in range(16):
        a0, a1 = 2.0 * math.pi * k / 16.0, 2.0 * math.pi * (k + 1) / 16.0
        HB.add_cyl(bm, (rx, r_ring * math.cos(a0), rz + r_ring * math.sin(a0)),
                   (rx, r_ring * math.cos(a1), rz + r_ring * math.sin(a1)), 0.00045, segs=8, mi=4)
    HB.add_cyl(bm, (rx - 0.0005, 0.0, rz), (rx + 0.0005, 0.0, rz), 0.0009, segs=12, mi=4)

    return HB.finish_bmesh(
        "Vector_EOTech_EXPS3", bm,
        (_mat(mats, "vector_black_steel"), _mat(mats, "vector_polymer_black"), _mat(mats, "vector_titanium"),
         _mat(mats, "eotech_optic_glass"), _mat(mats, "eotech_reticle_red")),
        col, parent=parent,
    )


def build_optics_barrel_mag(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Full-length CNC Picatinny rail, EOTech EXPS3, fluted .45 barrel + chamfered CRB shroud & Glock .45 mag."""
    optic = _build_eotech_exps3(col, mats, parent)

    bm = bmesh.new()
    # 0=black_steel, 1=titanium, 2=polymer_black
    # Low-profile full-length machined Picatinny top rail with center relief channel & 25 beveled slots
    HB.add_prism_y(bm, ((-0.140, 0.060), (0.106, 0.060), (0.106, 0.0648), (-0.140, 0.0648)), -0.0102, 0.0102, 0, 0.0007)
    HB.add_blocks(bm, tuple(((((-0.134 + i * 0.0098), 0.0, 0.0665), (0.0048, 0.0206, 0.0030), 0) for i in range(25))), bev=0.0004, segs=1)
    # Compact low-profile folded front/rear BUIS backup iron sights (sleek & chamfered, NOT tall blocks!)
    HB.add_blocks(bm, (
        ((-0.128, 0.0, 0.071), (0.022, 0.019, 0.0075), 0),
        (( 0.096, 0.0, 0.071), (0.020, 0.018, 0.0075), 0),
    ), bev=0.0012)

    # Low-bore-axis heavy match-fluted .45 ACP barrel (breech cutaway faces -Y camera; ends at MUZZLE_X=+0.245m)
    _add_tube_x(bm, -0.002, C.BARREL_START_X + 0.006, C.BORE_RADIUS_M, 0.0098, segs=36, mi=0, cut_arc=(math.radians(-110.0), math.radians(110.0)))
    _add_tube_x(bm, C.BARREL_START_X, C.MUZZLE_X - 0.026, C.BORE_RADIUS_M, 0.0096, segs=44, mi=0)
    # Machined titanium barrel collar + 8 precision match flutes along barrel
    _add_tube_x(bm, 0.104, 0.120, 0.0096, 0.0132, segs=36, mi=1)
    for k in range(8):
        th = k * (math.pi / 4.0)
        HB.add_cyl(bm, (0.050, 0.0097 * math.cos(th), 0.0097 * math.sin(th)),
                   (0.214, 0.0097 * math.cos(th), 0.0097 * math.sin(th)), 0.0010, segs=10, mi=1)
    # 3-Chamber CNC Tactical Compensator / Crowned Muzzle Brake (X=+0.218..+0.245m)
    _add_tube_x(bm, C.MUZZLE_X - 0.028, C.MUZZLE_X, C.BORE_RADIUS_M + 0.0005, 0.0124, segs=44, mi=0)
    for bx in (C.MUZZLE_X - 0.022, C.MUZZLE_X - 0.013, C.MUZZLE_X - 0.004):
        _add_tube_x(bm, bx - 0.0024, bx + 0.0024, 0.0108, 0.0138, segs=40, mi=1)

    # Sleek Chamfered Octagonal-Rectangular KRISS Vector CRB Shroud (X=+0.114..+0.218m) with M-LOK cooling slots
    shroud_stations = ((0.114, 0.0175, 0.0190), (0.120, 0.0168, 0.0185), (0.212, 0.0168, 0.0185), (0.218, 0.0155, 0.0170))
    for sign_z in (-1.0, 1.0):
        rings_sh = []
        for x, wy, hz in shroud_stations:
            ch = 0.0052
            rings_sh.append([
                (x, -wy + ch, sign_z * hz), (x, wy - ch, sign_z * hz),
                (x, wy, sign_z * (hz - ch)), (x, wy, sign_z * 0.0085),
                (x, -wy, sign_z * 0.0085), (x, -wy, sign_z * (hz - ch)),
            ])
        HB.loft_rings(bm, rings_sh, mi=0, smooth=False, cap=True)
    # Machined M-LOK side cooling ribs & stepped shroud end-collar
    for sx in (0.118, 0.141, 0.165, 0.189, 0.213):
        HB.add_blocks(bm, (
            ((sx, -0.0160, 0.0), (0.0085, 0.0038, 0.021), 0),
            ((sx,  0.0160, 0.0), (0.0085, 0.0038, 0.021), 0),
        ), bev=0.0008)
    # Forward cylindrical tactical flashlight / recoil-rod plug cap above barrel
    HB.add_cyl(bm, (0.106, 0.0, 0.036), (0.126, 0.0, 0.036), 0.0096, segs=32, mi=0)
    HB.add_cyl(bm, (0.124, 0.0, 0.036), (0.129, 0.0, 0.036), 0.0082, segs=28, mi=1)
    steel_hw = HB.finish_bmesh(
        "Vector_Rail_Barrel_Shroud", bm,
        (_mat(mats, "vector_black_steel"), _mat(mats, "vector_titanium"), _mat(mats, "vector_polymer_black")),
        col, parent=parent,
    )

    # Contoured 14-deg Extended Glock-Style .45 ACP Magazine + KRISS MagEx2 Sleeve & Brass Witness Holes!
    bm_m, mt, mb = bmesh.new(), Vector(C.MAG_TOP_POS), Vector(C.MAG_BOT_POS)
    mag_len = (mb - mt).length
    mag_xf = Matrix.Translation(mt) @ Matrix.Rotation(math.radians(-C.MAG_CANT_DEG), 4, "Y")
    # 0=polymer_black, 1=fde_polymer, 2=brass_casing, 3=copper_bullet, 4=black_steel
    HB.add_blocks(bm_m, (
        ((0.0, 0.0, -0.48 * mag_len), (0.031, 0.023, mag_len * 0.96), 0),          # Inner Glock mag body
        ((0.0, 0.0, -0.78 * mag_len), (0.0355, 0.0268, mag_len * 0.42), 1),        # KRISS MagEx2 FDE extension sleeve
        ((0.0, 0.0, -mag_len + 0.007), (0.0385, 0.0285, 0.014), 0),                # Flared beveled bumper floorplate
        ((0.0, 0.0, -0.014), (0.034, 0.025, 0.022), 4),                            # Steel feed-lip collar
    ), bev=0.0018, xform=mag_xf)
    # Horizontal tactile grip ribs on MagEx2 sleeve + 4 circular witness holes showing gleaming brass .45 rounds!
    for k in range(5):
        HB.add_blocks(bm_m, (((0.0, 0.0, -0.62 * mag_len - k * 0.012), (0.0372, 0.0278, 0.0038), 0),), bev=0.0006, xform=mag_xf)
    for k in range(4):
        wz = -0.34 * mag_len - k * 0.016
        HB.add_cyl(bm_m, (0.0, -0.0122, wz), (0.0, -0.0114, wz), 0.0030, segs=18, mi=4)
        p_w = mag_xf @ Vector((0.0, -0.0120, wz))
        HB.add_cyl(bm_m, (p_w.x, p_w.y - 0.0008, p_w.z), (p_w.x, p_w.y + 0.0006, p_w.z), 0.0022, segs=18, mi=2)
    # 4 exposed top brass/copper .45 ACP rounds feeding into chamber inside cutaway
    r45 = ((-0.011, 0.0, 2), (-0.011, 0.0059, 2), (0.011, 0.0059, 2), (0.011, 0.0057, 3), (0.017, 0.0054, 3), (0.021, 0.0036, 3), (0.023, 0.0, 3))
    for k in range(4):
        HB.revolve_x(bm_m, r45, segs=32, xform=Matrix.Translation(mt + Vector((0.0036 * k, -0.005, -0.0125 * (k + 1)))) @ Matrix.Rotation(math.radians(-6.0), 4, "Y"))
    mag_obj = HB.finish_bmesh("Vector_Extended_Mag45", bm_m, (
        _mat(mats, "vector_polymer_black"), _mat(mats, "vector_fde_polymer"),
        _mat(mats, "brass_casing"), _mat(mats, "copper_bullet"), _mat(mats, "vector_black_steel"),
    ), col, parent=parent)
    return {"optic": optic, "steel_hardware": steel_hw, "magazine": mag_obj}


def build_superv_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """CNC 24K gold V-cam guide rails, delayed-blowback bolt, forged slider, fluted tungsten CW & 22-coil spring."""
    # 1. V-shaped 24K TiN Gold cam guide rails + twin polished stainless vertical guide rods + floor buffer
    bm_c = bmesh.new()
    HB.add_blocks(bm_c, (
        ((-0.044, 0.006, 0.0155), (0.102, 0.008, 0.0042), 0), ((-0.044, 0.006, -0.0145), (0.098, 0.008, 0.0042), 0),
        ((C.CW_X, 0.008, -0.088), (0.044, 0.005, 0.132), 1),
        ((C.CW_X, 0.0, C.SPRING_FLOOR_Z + 0.002), (0.036, 0.024, 0.005), 2),  # Recoil shock buffer pad
    ), bev=0.0006)
    for poly in (
        ((-0.010, -0.012), (-0.056, -0.012), (-0.062, -0.019), (-0.010, -0.019)),
        ((-0.056, -0.013), (-0.071, -0.026), (-0.064, -0.033), (-0.050, -0.020)),
        ((-0.071, -0.026), (-0.055, -0.052), (-0.048, -0.046), (-0.064, -0.024)),
        ((-0.055, -0.048), (-0.048, -0.048), (-0.048, -0.148), (-0.055, -0.148)),
        ((-0.020, -0.026), (-0.013, -0.026), (-0.013, -0.148), (-0.020, -0.148)),
    ):
        HB.add_prism_y(bm_c, poly, 0.004, 0.011, 0, 0.0007)
    HB.add_cyl(bm_c, (C.SLIDER_PIVOT_POS[0], -0.015, C.SLIDER_PIVOT_POS[2]), (C.SLIDER_PIVOT_POS[0], 0.012, C.SLIDER_PIVOT_POS[2]), 0.0048, segs=32, mi=0)
    for gx in (C.CW_X - 0.017, C.CW_X + 0.017):
        HB.add_cyl(bm_c, (gx, 0.002, C.SPRING_FLOOR_Z), (gx, 0.002, -0.016), 0.0025, segs=24, mi=2)
    HB.add_cyl(bm_c, (C.CW_X, 0.0, C.SPRING_FLOOR_Z), (C.CW_X, 0.0, -0.060), 0.0038, segs=28, mi=2)
    cam_rails = HB.finish_bmesh(
        "Vector_SuperV_Cam_Rails", bm_c,
        (_mat(mats, "superv_track_rail", "superv_cam_gold"), _mat(mats, "vector_black_steel"), _mat(mats, "superv_track_rail", "vector_titanium")),
        col, parent=parent,
    )

    # 2. Horizontal Delayed-Blowback Bolt with extractor claw, machined relief flutes & gold cam roller
    bm_b = bmesh.new()
    HB.add_prism_y(bm_b, ((-0.021, -0.011), (0.016, -0.011), (0.016, 0.012), (-0.014, 0.012), (-0.021, 0.005)), -0.012, 0.012, 0, 0.0012)
    HB.add_blocks(bm_b, (
        (( 0.006, -0.0120, 0.003), (0.015, 0.0035, 0.0045), 1),   # Extractor claw
        ((-0.008, -0.0118, -0.004), (0.018, 0.0032, 0.0050), 1),  # Bolt cam lug
        ((-0.004, -0.0122, 0.007), (0.022, 0.0020, 0.0030), 2),   # Titanium flute highlight
    ), bev=0.0005)
    HB.add_cyl(bm_b, (-0.010, -0.0145, -0.007), (-0.010, 0.0145, -0.007), 0.0034, segs=24, mi=1)
    bolt = HB.finish_bmesh("Vector_SuperV_Bolt", bm_b, (_mat(mats, "superv_bolt_steel", "vector_black_steel"), _mat(mats, "superv_cam_gold"), _mat(mats, "vector_titanium")), col, parent=parent)

    # 3. Forged Articulated Pivoting V-Cam Slider Arm hinged at SLIDER_PIVOT_POS (-0.046, 0, -0.022)
    bm_sl = bmesh.new()
    HB.add_prism_y(bm_sl, ((-0.0060, 0.025), (0.0060, 0.025), (0.0072, -0.004), (-0.0072, -0.004)), -0.011, 0.005, 0, 0.0010)
    HB.add_prism_y(bm_sl, ((0.004, 0.002), (0.002, -0.008), (-0.021, -0.012), (-0.022, -0.003)), -0.011, 0.005, 0, 0.0010)
    HB.add_cyl(bm_sl, (0.0, -0.0135, 0.0), (0.0, 0.008, 0.0), 0.0070, segs=32, mi=0)
    HB.add_cyl(bm_sl, (0.0, -0.0142, 0.0), (0.0, 0.0085, 0.0), 0.0036, segs=24, mi=1)
    HB.add_cyl(bm_sl, (0.0, -0.0135, 0.022), (0.0, 0.008, 0.022), 0.0034, segs=24, mi=1)
    HB.add_cyl(bm_sl, (SLIDER_LOWER_LOCAL[0], -0.0135, SLIDER_LOWER_LOCAL[2]), (SLIDER_LOWER_LOCAL[0], 0.008, SLIDER_LOWER_LOCAL[2]), 0.0032, segs=24, mi=1)
    slider = HB.finish_bmesh("Vector_SuperV_Slider_Arm", bm_sl, (_mat(mats, "superv_cam_gold"), _mat(mats, "vector_black_steel")), col, parent=parent)
    slider.location = C.SLIDER_PIVOT_POS

    # 4. Push-Link connecting slider lower lobe to counterweight top clevis
    bm_lk = bmesh.new()
    HB.add_prism_y(bm_lk, ((0.0, -0.0038), (1.0, -0.0038), (1.0, 0.0038), (0.0, 0.0038)), -0.006, 0.004, 0, 0.0007)
    push_link = HB.finish_bmesh("Vector_SuperV_Push_Link", bm_lk, _mat(mats, "superv_cam_gold"), col, parent=parent)

    # 5. Heavy CNC-Fluted Tungsten-Steel Counterweight Block with bronze guide shoes & gold anvil cap
    bm_cw, w_x, h_z, w_y = bmesh.new(), 0.0168, C.CW_HALF_H, C.CW_HALF_W
    cw_poly = ((-w_x, -h_z + 0.0035), (-w_x + 0.0035, -h_z), (w_x - 0.0035, -h_z), (w_x, -h_z + 0.0035),
               (w_x, h_z - 0.0035), (w_x - 0.0035, h_z), (-w_x + 0.0035, h_z), (-w_x, h_z - 0.0035))
    HB.add_prism_y(bm_cw, cw_poly, -w_y, w_y, 0, 0.0016)
    HB.add_blocks(bm_cw, (
        ((-w_x - 0.001, 0.002, 0.0), (0.0062, 0.0095, 0.025), 1), ((w_x + 0.001, 0.002, 0.0), (0.0062, 0.0095, 0.025), 1),
        ((0.0, -w_y - 0.0008, 0.0065), (0.023, 0.0026, 0.0042), 1), ((0.0, -w_y - 0.0008, -0.0065), (0.023, 0.0026, 0.0042), 1),
        ((0.0, 0.0, -h_z - 0.001), (0.026, 0.022, 0.0035), 1),  # Gold bottom spring anvil cap
    ), bev=0.0005)
    HB.add_cyl(bm_cw, (0.0, -w_y - 0.0024, 0.011), (0.0, w_y + 0.001, 0.011), 0.0034, segs=24, mi=1)
    cw = HB.finish_bmesh("Vector_SuperV_Counterweight", bm_cw, (_mat(mats, "tungsten_counterweight"), _mat(mats, "superv_cam_gold")), col, parent=parent)

    # 6. 22-Coil 3D Helical Vertical Recoil Spring anchored at (CW_X, 0, SPRING_FLOOR_Z=-0.156m)
    coils, pts_per, segs, cr, wr, l0 = 22, 12, 10, 0.0082, 0.00130, C.SPRING_REST_LEN
    bm_sp, n_steps, rings = bmesh.new(), coils * pts_per, []
    for i in range(n_steps + 1):
        u, th = i / float(n_steps), 2.0 * math.pi * coils * (i / float(n_steps))
        rad = Vector((math.cos(th), math.sin(th), 0.0))
        tang = Vector((-2.0 * math.pi * coils * cr * math.sin(th), 2.0 * math.pi * coils * cr * math.cos(th), l0)).normalized()
        bn, c = tang.cross(rad).normalized(), Vector((cr * math.cos(th), cr * math.sin(th), l0 * u))
        rings.append([bm_sp.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm_sp.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    bm_sp.faces.new(list(reversed(rings[0])))
    bm_sp.faces.new(rings[-1])
    spring = HB.finish_bmesh("Vector_SuperV_Recoil_Spring", bm_sp, _mat(mats, "spring_steel"), col, parent=parent)
    spring.location = (C.CW_X, 0.0, C.SPRING_FLOOR_Z)
    return {"cam_rails": cam_rails, "bolt": bolt, "slider": slider, "push_link": push_link, "counterweight": cw, "spring": spring}
