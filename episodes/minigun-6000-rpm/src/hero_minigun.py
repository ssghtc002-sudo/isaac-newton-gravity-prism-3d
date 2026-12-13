"""hero_minigun.py — CNC-Machined M134 6-Barrel Rotary Cannon + Carved Inner Helical Cam Housing +
Machined Multi-Lug Bolts + Opaque Nameplate for `minigun-6000-rpm` (Blender 5.3.0, <= 240 lines).
"""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0, minigun_contract as C, studio_animation as sa  # noqa: E402
from hero_minigun_mesh import (  # noqa: E402, F401
    CAM_OFFSET_X, _add_bevel, _add_hex_bolt, _add_spur_gear_x, _bm_mesh, _bm_obj,
    _lathe_x, _set_box_mat, _sweep_tube, add_cnc_cutaway_shell, build_machined_bolt_bmesh,
)

CASING_MESH_NAME, BULLET_MESH_NAME = "M134_BK_Casing_Mesh", "M134_BK_Bullet_Mesh"


def _vis_windows(pred: Callable[[int], bool], total: int) -> list[tuple[int, int]]:
    wins, on, s = [], False, 1
    for fi in range(1, total + 1):
        w = pred(fi)
        if w != on:
            if w: s = fi
            else: wins.append((s, fi - 1))
            on = w
    if on: wins.append((s, total))
    return wins


def ensure_cartridge_meshes(mats: dict[str, Any]) -> tuple[Any, Any]:
    """Load & bake real Blendkit 7.62mm brass casing + copper bullet meshes pointing `+X`."""
    c_mesh, b_mesh = bpy.data.meshes.get(CASING_MESH_NAME), bpy.data.meshes.get(BULLET_MESH_NAME)
    if c_mesh is not None and b_mesh is not None: return c_mesh, b_mesh
    try:
        aid = C.ASSET_IDS.get("ammo_blendkit_id", "833be23b-62ea-4ebb-8659-e3a642166907")
        tmp_root = cc0.load_blendkit_model(aid, root_name="_Tmp_BK_Ammo", target_max_dim_m=0.071, ground_z0=False)
        bpy.context.view_layer.update()
        rot_x, kids = Matrix.Rotation(math.pi * 0.5, 4, "Y"), list(tmp_root.children_recursive)
        for obj in kids:
            if obj.type != "MESH": continue
            nm = obj.name.lower()
            is_b, is_c = any(k in nm for k in ("bullet", "tip", "proj")), any(k in nm for k in ("cas", "shell", "brass"))
            if not (is_b or is_c): continue
            bm = bmesh.new(); bm.from_mesh(obj.data)
            bmesh.ops.transform(bm, matrix=rot_x @ obj.matrix_world, verts=bm.verts[:])
            for f in bm.faces: f.material_index, f.smooth = 0, True
            if is_c and c_mesh is None: c_mesh = _bm_mesh(CASING_MESH_NAME, bm, [mats["brass_casing"]], smooth=True)
            elif is_b and b_mesh is None: b_mesh = _bm_mesh(BULLET_MESH_NAME, bm, [mats["copper_bullet"]], smooth=True)
            else: bm.free()
        for obj in kids + [tmp_root]:
            if obj.name in bpy.data.objects: bpy.data.objects.remove(obj, do_unlink=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[hero_minigun] Blendkit cartridge fallback: {exc}", flush=True)
    if c_mesh is None:
        bm = bmesh.new(); _lathe_x(bm, [(-0.0355, 0.0056), (-0.0335, 0.0059), (-0.0320, 0.0051), (-0.0305, 0.0059), (0.0040, 0.0054), (0.0105, 0.0043), (0.0163, 0.0042)], segs=32)
        c_mesh = _bm_mesh(CASING_MESH_NAME, bm, [mats["brass_casing"]], smooth=True)
    if b_mesh is None:
        bm = bmesh.new()
        _lathe_x(bm, [(0.0145, 0.0038), (0.0220, 0.0039)] + [(sa.lerp(0.0220, 0.0352, i / 8.0), max(0.0004, 0.0039 * (max(0.0, 1.0 - (i / 8.0) ** 1.65) ** 0.6))) for i in range(1, 9)], segs=32)
        b_mesh = _bm_mesh(BULLET_MESH_NAME, bm, [mats["copper_bullet"]], smooth=True)
    return c_mesh, b_mesh


def _build_motor_gears_and_housing(col: Any, mats: dict[str, Any], root: Any, rot_kfs: list[int]) -> dict[str, Any]:
    """28V finned motor + copper coils + spur pinion + 190-deg CNC cutaway housing with carved inner cam groove."""
    bm_m = bmesh.new()
    m_prof: list[tuple[float, float]] = [(-0.282, 0.024), (-0.280, 0.044), (-0.272, 0.050)]
    for k in range(6):
        x0 = -0.268 + k * 0.0082
        m_prof.extend([(x0, 0.0485), (x0 + 0.0012, 0.0545), (x0 + 0.0038, 0.0545), (x0 + 0.0050, 0.0485)])
    m_prof.extend([(-0.218, 0.0485), (-0.214, 0.0460)])
    _lathe_x(bm_m, m_prof, segs=48, mat_idx=0); _lathe_x(bm_m, [(-0.214, 0.0435), (-0.184, 0.0435)], segs=48, mat_idx=2)
    for k in range(4):
        a = math.radians(25.0 + k * 90.0)
        _lathe_x(bm_m, [(-0.218, 0.0042), (-0.180, 0.0042)], segs=12, mat_idx=0, y0=0.050 * math.cos(a), z0=0.050 * math.sin(a))
    _set_box_mat(bm_m, Matrix.Translation((-0.258, 0.036, -0.044)) @ Matrix.Diagonal((0.036, 0.028, 0.024, 1.0)), 0)
    for dy, dz in ((0.007, -0.004), (-0.007, 0.004)):
        _sweep_tube(bm_m, [Vector((-0.262 + dy * 0.3, 0.042 + dy, -0.054 + dz)), Vector((-0.272, 0.068 + dy, -0.125)), Vector((-0.255, 0.120 + dy, -0.215)), Vector((-0.220, 0.190 + dy, -0.310))], 0.0052, segs=16, mat_idx=0)
    motor = _bm_obj("M134_DriveMotor", bm_m, [mats["motor_black"], mats["bolt_chrome"], mats["copper_coil"]], col, parent=root)
    _add_bevel(motor, 0.0010, 2)

    bm_p = bmesh.new()
    _add_spur_gear_x(bm_p, -0.172, -0.148, r_root=0.0145, r_tip=0.0205, teeth=12, mat_idx=0)
    _lathe_x(bm_p, [(-0.184, 0.0075), (-0.142, 0.0075)], segs=20, mat_idx=1)
    pinion = _bm_obj("M134_DrivePinionGear", bm_p, [mats["gear_steel"], mats["bolt_chrome"]], col, parent=root, smooth=False)
    pinion.location, pinion.rotation_mode = Vector((0.0, -0.024, 0.048)), "XYZ"
    for fi in rot_kfs:
        pinion.rotation_euler = Euler((-2.0 * C.rotor_angle_rad(fi) + 0.13, 0.0, 0.0), "XYZ"); pinion.keyframe_insert("rotation_euler", frame=fi)

    bm_g = bmesh.new()
    _lathe_x(bm_g, [(-0.185, 0.046), (-0.178, 0.058), (-0.174, 0.058), (-0.174, 0.046)], segs=48, mat_idx=0)
    _lathe_x(bm_g, [(-0.144, 0.046), (-0.140, 0.0725), (-0.126, 0.0725), (-0.125, 0.0620)], segs=48, mat_idx=0)
    _lathe_x(bm_g, [(0.070, 0.050), (0.070, 0.0725), (0.082, 0.0725), (0.084, 0.0700), (0.084, 0.0520), (0.080, 0.0500), (0.070, 0.050)], segs=48, mat_idx=0, cap0=False, cap1=False)
    _set_box_mat(bm_g, Matrix.Translation((-0.160, -0.024, 0.068)) @ Matrix.Diagonal((0.044, 0.028, 0.012, 1.0)), 0)
    for ang_deg in (-36.0, 36.0):
        a = math.radians(ang_deg)
        _lathe_x(bm_g, [(-0.128, 0.0046), (0.072, 0.0046)], segs=16, mat_idx=0, y0=0.0745 * math.cos(a), z0=0.0745 * math.sin(a))
    rx_neg, rx_pos = Matrix.Rotation(-math.pi * 0.5, 4, "Y"), Matrix.Rotation(math.pi * 0.5, 4, "Y")
    for k in range(12):
        a = math.tau * k / 12
        _add_hex_bolt(bm_g, Vector((-0.140, 0.066 * math.cos(a), 0.066 * math.sin(a))), rx_neg, r=0.0032, h=0.0032, mat_idx=1)
        _add_hex_bolt(bm_g, Vector((0.084, 0.065 * math.cos(a), 0.065 * math.sin(a))), rx_pos, r=0.0032, h=0.0032, mat_idx=1)
    for k in range(6):
        a = math.tau * k / 6
        _add_hex_bolt(bm_g, Vector((-0.282, 0.036 * math.cos(a), 0.036 * math.sin(a))), rx_neg, r=0.0030, h=0.0030, mat_idx=1)
    gearbox = _bm_obj("M134_HousingFlanges", bm_g, [mats["gunmetal_steel"], mats["bolt_chrome"]], col, parent=root)
    _add_bevel(gearbox, 0.0010, 2)

    bm_dc = bmesh.new()
    _set_box_mat(bm_dc, Matrix.Translation((-0.065, 0.0, -0.082)) @ Matrix.Diagonal((0.098, 0.056, 0.036, 1.0)), 0)
    delinker_chute = _bm_obj("M134_DelinkerChute", bm_dc, [mats["gunmetal_steel"]], col, parent=root, smooth=True)
    _add_bevel(delinker_chute, 0.0022, 3)

    # 192-deg solid CNC cutaway housing with bold recessed helical S-curve cam groove & warm amber-gold trace!
    bm_cut = bmesh.new()
    add_cnc_cutaway_shell(bm_cut, a0_deg=-96.0, a1_deg=96.0, segs=64)
    cutaway = _bm_obj(
        "M134_CNC_CutawayHousing", bm_cut,
        [mats["gunmetal_steel"], mats["housing_interior_dark"], mats["cut_section_steel"], mats["cam_track_gold"], mats["cam_groove_floor"]],
        col, parent=root, smooth=False,
    )
    _add_bevel(cutaway, 0.0007, 2)
    return {"motor": motor, "pinion": pinion, "gearbox": gearbox, "delinker_chute": delinker_chute, "cutaway": cutaway}


def _bolt_pulse_at(f: int, barrel_idx: int) -> float:
    if not (240 <= f <= 740): return 0.0
    best = 0.0
    for sf in C.SLOW_SHOTS:
        if sf - 14 <= f <= sf + 26:
            dist = abs(((C.barrel_angle_rad(sf, barrel_idx) - C.FIRING_ANGLE_RAD + math.pi) % math.tau) - math.pi)
            if dist < 0.35:
                best = max(best, sa.smoothstep(float(sf - 14), float(sf), float(f)) * (1.0 - sa.smoothstep(float(sf + 6), float(sf + 26), float(f))))
    return best


def _build_rotor_and_bolts(col: Any, mats: dict[str, Any], root: Any, casing_mesh: Any, bullet_mesh: Any, rot_kfs: list[int]) -> dict[str, Any]:
    """Spinning Rotor_Empty + 24T gear + skeletonized dark rotor + 6 dark fluted barrels + 6 machined bolts + 6 rounds."""
    rotor = bpy.data.objects.new("Rotor_Empty", None)
    rotor.empty_display_type, rotor.empty_display_size, rotor.rotation_mode = "ARROWS", 0.06, "XYZ"
    rotor.parent = root; col.objects.link(rotor)
    for fi in rot_kfs:
        rotor.rotation_euler = Euler((C.rotor_angle_rad(fi), 0.0, 0.0), "XYZ"); rotor.keyframe_insert("rotation_euler", frame=fi)

    bm_rg = bmesh.new()
    _add_spur_gear_x(bm_rg, -0.172, -0.148, r_root=0.0325, r_tip=0.0390, teeth=24, mat_idx=0)
    main_gear = _bm_obj("M134_MainRotorGear", bm_rg, [mats["gear_steel"]], col, parent=rotor, smooth=False)

    bm_d = bmesh.new()
    _lathe_x(bm_d, [(-0.180, 0.015), (-0.145, 0.016), (-0.125, 0.0155), (0.066, 0.0155)], segs=48, mat_idx=2)
    _lathe_x(bm_d, [(0.066, 0.0155), (0.068, 0.049), (0.082, 0.049), (0.084, 0.025)], segs=48, mat_idx=0)
    for i in range(C.BARREL_COUNT):
        ang = -i * (math.pi / 3.0) + math.pi / 6.0
        _set_box_mat(bm_d, Matrix.Translation((-0.028, 0.0205 * math.cos(ang), 0.0205 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((0.186, 0.0095, 0.0038, 1.0)), 2)
    for x_disc, thick in ((C.CLAMP_DISC_XS[0], 0.015), (C.CLAMP_DISC_XS[1], 0.020)):
        x0, x1 = x_disc - 0.5 * thick, x_disc + 0.5 * thick
        _lathe_x(bm_d, [(x0, 0.049), (x0, C.CLAMP_DISC_R), (x1, C.CLAMP_DISC_R), (x1, 0.049), (x0, 0.049)], segs=48, mat_idx=0, cap0=False, cap1=False)
        _lathe_x(bm_d, [(x0, 0.012), (x0, 0.024), (x1, 0.024), (x1, 0.012), (x0, 0.012)], segs=32, mat_idx=0, cap0=False, cap1=False)
        for i in range(C.BARREL_COUNT):
            a_b, a_s = -i * (math.pi / 3.0), -i * (math.pi / 3.0) + math.pi / 6.0
            _lathe_x(bm_d, [(x0, 0.0114), (x0, 0.0165), (x1, 0.0165), (x1, 0.0114), (x0, 0.0114)], segs=32, mat_idx=0, cap0=False, cap1=False, y0=C.R_BARREL * math.cos(a_b), z0=C.R_BARREL * math.sin(a_b))
            _set_box_mat(bm_d, Matrix.Translation((x_disc, 0.036 * math.cos(a_s), 0.036 * math.sin(a_s))) @ Matrix.Rotation(a_s, 4, "X") @ Matrix.Diagonal((thick * 0.86, 0.027, 0.0065, 1.0)), 0)
            _add_hex_bolt(bm_d, Vector((x_disc, C.CLAMP_DISC_R * math.cos(a_s), C.CLAMP_DISC_R * math.sin(a_s))), Matrix.Rotation(a_s - math.pi * 0.5, 4, "X"), r=0.0026, h=0.0028, mat_idx=1)
    drum = _bm_obj("M134_RotorDrum_Clamps", bm_d, [mats["gunmetal_steel"], mats["bolt_chrome"], mats["housing_interior_dark"]], col, parent=rotor)

    dense_wins = [(1, 215), (735, C.TOTAL_FRAMES)] + [(max(1, sf - 4), min(C.TOTAL_FRAMES, sf + 6)) for sf in C.SLOW_SHOTS]
    barrels, heat_kfs = [], sa.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=dense_wins)
    b_prof = [(C.BARREL_START_X, 0.0128), (0.125, 0.0128), (0.132, 0.0115), (0.150, 0.0114), (0.340, 0.0110), (0.575, 0.0104), (0.622, 0.0104), (0.626, 0.0118), (0.638, 0.0118), (C.BARREL_END_X, 0.0102), (C.BARREL_END_X, C.BARREL_BORE_R), (0.618, C.BARREL_BORE_R)]
    for i in range(C.BARREL_COUNT):
        ang, bm_b = -i * (math.pi / 3.0), bmesh.new()
        _lathe_x(bm_b, b_prof, segs=32, mat_idx=0, flute_n=8, flute_amp=0.0011, flute_x=(0.148, 0.576))
        mat_i = mats[f"barrel_thermal_{i}"]
        b_obj = _bm_obj(f"M134_Barrel_{i}", bm_b, [mat_i], col, parent=rotor)
        b_obj.location = Vector((0.0, C.R_BARREL * math.cos(ang), C.R_BARREL * math.sin(ang))); barrels.append(b_obj)
        nt = getattr(mat_i, "node_tree", None)
        if nt is not None:
            for n in nt.nodes:
                if n.type == "TEX_COORD": n.object = b_obj
            h_node = nt.nodes.get("BarrelHeat") or next((n for n in nt.nodes if getattr(n, "label", "") == "BarrelHeat"), None)
            if h_node is not None and h_node.outputs:
                sock = h_node.outputs[0]
                for fi in heat_kfs: sock.default_value = float(C.barrel_heat(fi, i)); sock.keyframe_insert("default_value", frame=fi)

    bolts, bolt_kfs = [], sa.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=2, dense_windows=[(1, 215), (735, C.TOTAL_FRAMES)])
    for i in range(C.BARREL_COUNT):
        ang, bmat_i = -i * (math.pi / 3.0), mats[f"bolt_chrome_{i}"]
        bolt_obj = _bm_obj(f"M134_Bolt_{i}", build_machined_bolt_bmesh(), [bmat_i, mats["cam_roller_gold"], mats["housing_interior_dark"]], col, parent=rotor, smooth=False)
        _add_bevel(bolt_obj, 0.0006, 2)
        bolt_obj.rotation_mode, bolt_obj.rotation_euler = "XYZ", Euler((ang, 0.0, 0.0), "XYZ")
        yb, zb = C.R_BARREL * math.cos(ang), C.R_BARREL * math.sin(ang)
        for fi in bolt_kfs: bolt_obj.location = Vector((C.bolt_cam_x(C.barrel_angle_rad(fi, i)), yb, zb)); bolt_obj.keyframe_insert("location", frame=fi)
        p_node = bmat_i.node_tree.nodes.get("BoltPulse") if getattr(bmat_i, "node_tree", None) else None
        if p_node is not None and p_node.outputs:
            for fi in heat_kfs: p_node.outputs[0].default_value = float(_bolt_pulse_at(fi, i)); p_node.outputs[0].keyframe_insert("default_value", frame=fi)
        bolts.append(bolt_obj)
        c_obj, b_obj = bpy.data.objects.new(f"M134_ChamberCasing_{i}", casing_mesh), bpy.data.objects.new(f"M134_ChamberBullet_{i}", bullet_mesh)
        for o in (c_obj, b_obj): o.parent, o.location, o.scale = bolt_obj, Vector((0.0525, 0.0, 0.0)), Vector((1.0, 1.15, 1.15)); col.objects.link(o)
        sa.keyframe_visibility(c_obj, _vis_windows(lambda f, _i=i: not (224.0 <= math.degrees(C.barrel_angle_rad(f, _i)) % 360.0 <= 244.0), C.TOTAL_FRAMES), C.TOTAL_FRAMES)
        sa.keyframe_visibility(b_obj, _vis_windows(lambda f, _i=i: not (92.5 <= math.degrees(C.barrel_angle_rad(f, _i)) % 360.0 <= 244.0), C.TOTAL_FRAMES), C.TOTAL_FRAMES)
    return {"rotor": rotor, "main_gear": main_gear, "drum": drum, "barrels": barrels, "bolts": bolts}


def _build_opaque_cnc_nameplate(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    px, py, pz = C.BRANDING_PLATE_POS
    bm_p = bmesh.new()
    _set_box_mat(bm_p, Matrix.Translation((px, py + 0.005, pz)) @ Matrix.Diagonal((0.172, 0.010, 0.030, 1.0)), 0)
    for lx in (-0.104, 0.048): _set_box_mat(bm_p, Matrix.Translation((lx, py + 0.022, pz + 0.008)) @ Matrix.Diagonal((0.020, 0.038, 0.022, 1.0)), 0)
    rx_cam = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for dx in (-0.076, 0.076):
        for dz in (-0.009, 0.009): _add_hex_bolt(bm_p, Vector((px + dx, py - 0.0002, pz + dz)), rx_cam, r=0.0020, h=0.0018, mat_idx=1)
    plate = _bm_obj("M134_BrandPlate", bm_p, [mats["anodized_plate"], mats["bolt_chrome"]], col, parent=root, smooth=False)
    _add_bevel(plate, 0.0012, 3)
    fc = bpy.data.curves.new(name="M134_BrandText_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y, fc.space_character = C.BRANDING_TEXT, "CENTER", "CENTER", 1.04
    fc.size, fc.extrude, fc.bevel_depth, fc.bevel_resolution = 0.0124, 0.0011, 0.00022, 2
    fc.materials.append(mats["brand_white"])
    txt_obj = bpy.data.objects.new("M134_BrandText", fc)
    txt_obj.parent, txt_obj.location, txt_obj.rotation_mode, txt_obj.rotation_euler = root, Vector((px, py - 0.0009, pz)), "XYZ", Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(txt_obj); return {"brand_plate": plate, "brand_text": txt_obj}


def build_hero_minigun(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble the complete CNC-machined M134 Gatling rotary cannon hero asset."""
    del local_roots
    root = bpy.data.objects.new("M134_Hero_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.08; col.objects.link(root)
    casing_mesh, bullet_mesh = ensure_cartridge_meshes(mats)
    rot_kfs = sa.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=2, dense_windows=[(1, 220), (735, C.TOTAL_FRAMES)])
    return {"root": root, "casing_mesh": casing_mesh, "bullet_mesh": bullet_mesh, **_build_motor_gears_and_housing(col, mats, root, rot_kfs), **_build_rotor_and_bolts(col, mats, root, casing_mesh, bullet_mesh, rot_kfs), **_build_opaque_cnc_nameplate(col, mats, root)}
