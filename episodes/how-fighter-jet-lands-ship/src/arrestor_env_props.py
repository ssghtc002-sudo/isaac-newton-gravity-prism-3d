"""arrestor_env_props.py — Detailed Nimitz Island Superstructure & Grounded Parked F-14 Gear (Ep #17, <= 210 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0

VEC3 = tuple[float, float, float]
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
FONT_CANDIDATES = (
    Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
)


def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0), 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def _add_cyl(bm: Any, r0: float, r1: float, length: float, segs: int, loc: VEC3, rot_deg: VEC3 = (0.0, 0.0, 0.0)) -> None:
    m = Matrix.Translation(loc) @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=m)


def _finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me); col.objects.link(obj); obj.parent = parent
    return obj


def _load_bold_font() -> Any:
    for fp in FONT_CANDIDATES:
        if fp.is_file():
            try: return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception: continue  # noqa: BLE001
    return None


def _add_window_strip(bm_frame: Any, bm_glass: Any, bm_dark_room: Any, axis: str, pos: float, a0: float, a1: float, z0: float, z1: float, n_panes: int) -> None:
    """Add dark interior room backing, recessed reflective bridge glass (0.20m behind mullions) & gunmetal mullions."""
    t_f, t_g = 0.34, 0.14  # Glass sits strictly 0.20m behind crisp outer gunmetal mullions!
    if axis == "Y":  # Port -Y facing wall at Y=pos
        _add_box(bm_dark_room, a0 - 0.10, a1 + 0.10, pos + 0.04, pos + 0.65, z0 - 0.08, z1 + 0.08)
        _add_box(bm_frame, a0 - 0.18, a1 + 0.18, pos - t_f, pos + 0.14, z0 - 0.14, z0)
        _add_box(bm_frame, a0 - 0.18, a1 + 0.18, pos - t_f, pos + 0.14, z1, z1 + 0.14)
        _add_box(bm_glass, a0, a1, pos - t_g, pos - t_g + 0.05, z0, z1)
        for i in range(n_panes + 1):
            mx = a0 + (a1 - a0) * (i / n_panes)
            _add_box(bm_frame, mx - 0.065, mx + 0.065, pos - t_f - 0.02, pos + 0.10, z0 - 0.08, z1 + 0.08)
    else:  # Aft -X facing wall at X=pos
        _add_box(bm_dark_room, pos + 0.04, pos + 0.65, a0 - 0.10, a1 + 0.10, z0 - 0.08, z1 + 0.08)
        _add_box(bm_frame, pos - t_f, pos + 0.14, a0 - 0.18, a1 + 0.18, z0 - 0.14, z0)
        _add_box(bm_frame, pos - t_f, pos + 0.14, a0 - 0.18, a1 + 0.18, z1, z1 + 0.14)
        _add_box(bm_glass, pos - t_g, pos - t_g + 0.05, a0, a1, z0, z1)
        for i in range(n_panes + 1):
            my = a0 + (a1 - a0) * (i / n_panes)
            _add_box(bm_frame, pos - t_f - 0.02, pos + 0.10, my - 0.065, my + 0.065, z0 - 0.08, z1 + 0.08)


def _add_catwalk(bm: Any, x0: float, x1: float, y_wall: float, z_deck: float, width: float = 1.05, wrap_aft: bool = True, y_aft_hi: float = 2.0) -> None:
    """Add steel catwalk ledge, toe kick-plate, dense stanchions & triple fine horizontal safety railings."""
    y_out, x_lo = y_wall - width, x0 - (width if wrap_aft else 0.0)
    _add_box(bm, x_lo, x1, y_out, y_wall + 0.15, z_deck - 0.14, z_deck)
    _add_box(bm, x_lo, x1, y_out - 0.03, y_out + 0.03, z_deck, z_deck + 0.14)
    for rz in (z_deck + 0.40, z_deck + 0.74, z_deck + 1.06):
        _add_box(bm, x_lo, x1, y_out - 0.032, y_out + 0.032, rz - 0.024, rz + 0.024)
    n_st = max(6, int((x1 - x0) / 1.5))
    for i in range(n_st + 1):
        sx = x0 + (x1 - x0) * (i / n_st)
        _add_box(bm, sx - 0.028, sx + 0.028, y_out - 0.028, y_out + 0.028, z_deck, z_deck + 1.08)
    if wrap_aft:
        x_out = x0 - width
        _add_box(bm, x_out, x0 + 0.15, y_out, y_aft_hi, z_deck - 0.14, z_deck)
        for rz in (z_deck + 0.40, z_deck + 0.74, z_deck + 1.06):
            _add_box(bm, x_out - 0.032, x_out + 0.032, y_out, y_aft_hi, rz - 0.024, rz + 0.024)
        n_sy = max(4, int((y_aft_hi - y_out) / 1.5))
        for i in range(n_sy + 1):
            sy = y_out + (y_aft_hi - y_out) * (i / n_sy)
            _add_box(bm, x_out - 0.028, x_out + 0.028, sy - 0.028, sy + 0.028, z_deck, z_deck + 1.08)


def dress_nimitz_island(col: Any, island_loc: VEC3, mats: dict[str, Any], scale_fac: float = 1.05 / 0.78) -> list[Any]:
    """Attach recessed dark reflective bridge windows, fine catwalks, '68' hull numbers, radomes & lattice mast."""
    root = bpy.data.objects.new("Env_Island_NavalDetails", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.5
    root.location, root.scale = Vector(island_loc), (scale_fac, scale_fac, scale_fac)
    col.objects.link(root)

    bm_dark, bm_glass, bm_room, bm_white = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 1. Recessed dark tinted reflective Navigation Bridge, Flag Bridge & Pri-Fly windows (0.20m behind mullions)
    _add_window_strip(bm_dark, bm_glass, bm_room, "Y", -7.12, -9.6, 12.2, 11.2, 12.75, 12)
    _add_window_strip(bm_dark, bm_glass, bm_room, "X", -10.22, -6.9, -1.2, 11.2, 12.75, 5)
    _add_window_strip(bm_dark, bm_glass, bm_room, "Y", -4.70, 6.0, 12.8, 14.0, 15.30, 6)
    _add_window_strip(bm_dark, bm_glass, bm_room, "Y", -4.70, -6.9, 8.2, 16.4, 17.85, 9)
    _add_window_strip(bm_dark, bm_glass, bm_room, "X", -7.35, -4.5, 2.8, 16.4, 17.85, 6)

    # 2. Catwalk galleries & fine triple handrails wrapping port (-Y) & aft (-X) superstructure faces
    _add_catwalk(bm_dark, -12.6, 11.8, -4.68, 7.85, width=0.95, wrap_aft=True, y_aft_hi=3.2)
    _add_catwalk(bm_dark, -10.1, 12.6, -7.11, 10.65, width=0.95, wrap_aft=True, y_aft_hi=2.6)
    _add_catwalk(bm_dark, -7.2, 8.6, -4.68, 15.95, width=0.90, wrap_aft=True, y_aft_hi=3.0)

    # 3. Twin white SATCOM radomes on dark steel pedestals
    for rx, ry, rz, rad in ((-8.6, -2.4, 14.4, 1.12), (3.4, -1.2, 23.3, 1.18)):
        _add_cyl(bm_dark, rad * 0.62, rad * 0.72, 1.35, 16, (rx, ry, rz - 1.15))
        bmesh.ops.create_uvsphere(bm_white, u_segments=24, v_segments=16, radius=rad, matrix=Matrix.Translation((rx, ry, rz)))

    # 4. Mast yardarms, lattice bracing, SPS-48 planar array, SPS-49 dish & slender whip/dipole antennas
    for yz, span_y in ((24.4, 7.8), (27.4, 5.6), (29.2, 3.6)):
        _add_box(bm_dark, -1.32, -0.98, -span_y * 0.5, span_y * 0.5, yz - 0.11, yz + 0.11)
        _add_box(bm_dark, -3.2, 1.6, -0.14, 0.14, yz - 0.11, yz + 0.11)
    for dy_l in (-0.85, 0.85):
        _add_cyl(bm_dark, 0.08, 0.05, 8.5, 10, (-1.15, dy_l, 25.0))
    m_arr = Matrix.Translation((-0.6, -1.2, 26.0)) @ Euler((0.0, math.radians(-18.0), math.radians(-35.0)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cube(bm_dark, size=1.0, matrix=m_arr @ Matrix.Diagonal((0.32, 3.4, 2.2, 1.0)))
    _add_cyl(bm_dark, 0.18, 0.18, 2.2, 12, (-1.1, 0.5, 29.8))
    m_dish = Matrix.Translation((-1.1, 0.5, 30.8)) @ Euler((0.0, math.radians(12.0), math.radians(-28.0)), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cube(bm_dark, size=1.0, matrix=m_dish @ Matrix.Diagonal((0.28, 4.4, 1.35, 1.0)))
    for wx, wy, wz0, wh in ((-9.8, -6.8, 12.8, 9.8), (11.5, -6.8, 12.8, 9.0), (-6.8, -4.6, 18.0, 9.8), (7.6, -4.6, 18.0, 9.4), (-1.1, -3.6, 24.4, 5.8), (-1.1, 3.6, 24.4, 5.8), (-1.1, 0.5, 31.2, 5.0)):
        _add_cyl(bm_dark, 0.042, 0.016, wh, 8, (wx, wy, wz0 + 0.5 * wh))

    parts = [
        root,
        _finish_bm(col, "Env_Island_Details_DarkSteel", bm_dark, mats["jet_airframe_dark"], root, smooth=False),
        _finish_bm(col, "Env_Island_Details_BridgeGlass", bm_glass, mats.get("carrier_bridge_glass", mats["jet_canopy_glass"]), root, smooth=False),
        _finish_bm(col, "Env_Island_Details_ControlRoom", bm_room, mats.get("jet_nozzle_soot", mats["jet_tire_rubber"]), root, smooth=False),
        _finish_bm(col, "Env_Island_Details_Radomes", bm_white, mats["deck_paint_white"], root, smooth=True),
    ]
    # 5. Bold White 3D Hull Number "68" on BOTH Port (-Y) broadside and Aft (-X) face
    bfont = _load_bold_font()
    for nm, loc, rot_deg, sz in (
        ("Env_Island_HullNumber_68_Port", (0.8, -4.82, 5.4), (90.0, 0.0, 0.0), 4.8),
        ("Env_Island_HullNumber_68_Aft", (-10.35, -3.5, 9.4), (90.0, 0.0, -90.0), 3.1),
    ):
        fc = bpy.data.curves.new(nm, type="FONT")
        fc.body, fc.align_x, fc.align_y = "68", "CENTER", "CENTER"
        fc.size, fc.extrude, fc.bevel_depth = sz, 0.14, 0.02
        if bfont is not None: fc.font = bfont
        fc.materials.append(mats["deck_paint_white"])
        t_obj = bpy.data.objects.new(nm, fc)
        t_obj.parent, t_obj.location = root, Vector(loc)
        t_obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
        col.objects.link(t_obj); parts.append(t_obj)
    return parts


def add_parked_f14_gear_and_chocks(col: Any, f14_list: list[Any], mats: dict[str, Any], f14_z_lift: float) -> tuple[list[Any], list[Any]]:
    """Add grounded 3-point landing gear under each parked F-14 (`Z=DECK_Z`) & flush yellow wheel chocks."""
    bpy.context.view_layer.update()
    gear_objs: list[Any] = []
    chock_specs: list[tuple[str, VEC3, float]] = []
    z_deck_l = -f14_z_lift
    for idx, f14 in enumerate(f14_list, start=1):
        bm_st, bm_ch, bm_tr, bm_hb = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
        r_m, z_am = 0.44, z_deck_l + 0.44
        for sx in (-2.42, 2.42):
            _add_cyl(bm_st, 0.095, 0.11, 1.05, 16, (sx, -1.55, z_am + 0.92))
            _add_cyl(bm_ch, 0.068, 0.068, 0.62, 16, (sx, -1.55, z_am + 0.30))
            _add_cyl(bm_st, 0.055, 0.055, 1.15, 12, (sx * 0.88, -1.00, z_am + 0.65), (42.0, 0.0, 0.0))
            _add_cyl(bm_tr, r_m, r_m, 0.36, 24, (sx, -1.55, z_am), (0.0, 90.0, 0.0))
            _add_cyl(bm_hb, r_m * 0.52, r_m * 0.52, 0.38, 18, (sx, -1.55, z_am), (0.0, 90.0, 0.0))
        r_n, z_an = 0.28, z_deck_l + 0.28
        _add_cyl(bm_st, 0.085, 0.095, 1.05, 16, (0.0, 5.25, z_an + 0.88))
        _add_cyl(bm_ch, 0.060, 0.060, 0.54, 16, (0.0, 5.25, z_an + 0.26))
        _add_cyl(bm_st, 0.048, 0.048, 0.96, 12, (0.0, 5.65, z_an + 0.62), (-36.0, 0.0, 0.0))
        _add_cyl(bm_st, 0.045, 0.045, 0.56, 12, (0.0, 5.25, z_an), (0.0, 90.0, 0.0))
        for nx in (-0.22, 0.22):
            _add_cyl(bm_tr, r_n, r_n, 0.20, 20, (nx, 5.25, z_an), (0.0, 90.0, 0.0))
            _add_cyl(bm_hb, r_n * 0.52, r_n * 0.52, 0.22, 16, (nx, 5.25, z_an), (0.0, 90.0, 0.0))
        gear_objs.extend([
            _finish_bm(col, f"Env_F14_{idx:02d}_GearStruts", bm_st, mats["jet_airframe_dark"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearChrome", bm_ch, mats["oleo_chrome"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearTires", bm_tr, mats["jet_tire_rubber"], f14, smooth=True),
            _finish_bm(col, f"Env_F14_{idx:02d}_GearHubs", bm_hb, mats["jet_wheel_hub"], f14, smooth=True),
        ])
        mw, rot_z = f14.matrix_world, math.degrees(f14.rotation_euler.z)
        for tag, lx, ly in (("MainL_F", 2.42, -1.55 + r_m + 0.16), ("MainR_F", -2.42, -1.55 + r_m + 0.16), ("Nose_F", 0.0, 5.25 + r_n + 0.16)):
            wp = mw @ Vector((lx, ly, z_deck_l))
            chock_specs.append((f"Env_WheelChock_F14_{idx:02d}_{tag}", (wp.x, wp.y, 0.0), rot_z))
    chock_objs: list[Any] = []
    cpath = ASSETS_DIR / "aircraft_wheel_chock.glb"
    if cpath.is_file() and chock_specs:
        nm0, loc0, rz0 = chock_specs[0]
        base = cc0.import_3d_asset(cpath, root_name=nm0, collection=col, ground_z0=True)
        base.location, base.scale, base.rotation_euler = Vector(loc0), (1.05, 1.05, 1.05), Euler((0.0, 0.0, math.radians(rz0)), "XYZ")
        stack = [base]
        while stack:
            cur = stack.pop(); stack.extend(cur.children)
            if cur.type == "MESH" and cur.data is not None:
                if cur.data.materials:
                    for i in range(len(cur.data.materials)): cur.data.materials[i] = mats["wheel_chock_yellow"]
                else:
                    cur.data.materials.append(mats["wheel_chock_yellow"])
        chock_objs.append(base)
        for nm, loc, rz in chock_specs[1:]:
            dup = bpy.data.objects.new(nm, None)
            dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.12
            dup.location, dup.scale, dup.rotation_euler = Vector(loc), (1.05, 1.05, 1.05), Euler((0.0, 0.0, math.radians(rz)), "XYZ")
            col.objects.link(dup)
            for ch in base.children:
                cp = ch.copy(); cp.name, cp.parent = f"{nm}_{ch.name}", dup; col.objects.link(cp)
            chock_objs.append(dup)
    return gear_objs, chock_objs


def build_carrier_freeboard_and_catwalk(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build solid vertical Port/Starboard/Stern armored freeboard walls, island sponson, ribs & recessed catwalk."""
    bm_hull, bm_cat, bm_boot = bmesh.new(), bmesh.new(), bmesh.new()
    x0, x1, y_port, y_stbd, z_top, z_sea = -32.0, 245.0, -14.8, 54.5, -0.36, -18.5
    # 1. Port vertical armored freeboard wall + sloped flare + structural buttress ribs + waterline boot
    _add_box(bm_hull, x0, x1, y_port - 0.18, y_port + 0.60, -4.00, z_top)
    _add_box(bm_hull, x0 + 3.2, x1, y_port + 0.60, y_port + 2.45, -7.40, -3.60)
    _add_box(bm_hull, x0 + 3.6, x1, y_port + 1.80, y_port + 3.20, z_sea, -7.00)
    _add_box(bm_boot, x0 + 3.4, x1, y_port + 1.68, y_port + 3.25, z_sea - 0.20, z_sea + 2.60)
    for bx in range(-28, 242, 10):
        _add_box(bm_hull, float(bx) - 0.38, float(bx) + 0.38, y_port - 0.14, y_port + 2.60, -7.40, z_top)
    # 2. Starboard vertical armored freeboard wall + MASSIVE solid steel Island Sponson (zero horizon gap under island!)
    _add_box(bm_hull, x0, x1, y_stbd - 1.40, y_stbd + 0.25, z_sea, z_top)
    _add_box(bm_hull, 150.0, 196.0, 29.5, y_stbd + 0.25, z_sea, z_top)  # Solid armored island foundation sponson to sea!
    _add_box(bm_boot, x0, x1, y_stbd - 1.45, y_stbd + 0.30, z_sea - 0.20, z_sea + 2.60)
    for bx in range(-20, 242, 12):
        _add_box(bm_hull, float(bx) - 0.42, float(bx) + 0.42, y_stbd - 1.60, y_stbd + 0.32, -8.50, z_top)
    # 3. Stern overhang transom, deep vertical girders, fantail ledge & forward bow bulkhead
    _add_box(bm_hull, x0, x0 + 3.80, y_port, y_stbd, -4.40, z_top)
    _add_box(bm_hull, x0 + 3.60, x0 + 5.20, y_port + 1.80, y_stbd, z_sea, -4.20)
    _add_box(bm_hull, x1 - 2.40, x1, y_port, y_stbd, z_sea, z_top)
    _add_box(bm_boot, x0 + 3.45, x0 + 5.25, y_port + 1.68, y_stbd, z_sea - 0.20, z_sea + 2.60)
    _add_box(bm_cat, x0 + 1.20, x0 + 3.70, y_port + 1.80, y_stbd - 1.5, -5.65, -5.20)
    for gy in range(-12, 54, 5):
        _add_box(bm_hull, x0 + 0.25, x0 + 3.90, float(gy) - 0.24, float(gy) + 0.24, -6.20, z_top)
    # 4. Recessed Port & Stern deck-edge catwalk gallery + angled safety-netting outriggers & multi-strand wire rails
    _add_box(bm_cat, x0 - 1.30, x1, y_port - 1.40, y_port, -1.16, -0.96)
    _add_box(bm_cat, x0 - 1.30, x0, y_port - 1.40, y_stbd, -1.16, -0.96)
    for rz in (-0.58, -0.22):
        _add_box(bm_cat, x0 - 1.30, x1, y_port - 1.45, y_port - 1.35, rz - 0.03, rz + 0.03)
        _add_box(bm_cat, x0 - 1.35, x0 - 1.25, y_port - 1.40, y_stbd, rz - 0.03, rz + 0.03)
    for nx in range(-32, 244, 5):
        fx = float(nx)
        _add_box(bm_cat, fx - 0.05, fx + 0.05, y_port - 1.42, y_port - 1.32, -1.16, -0.14)
        m_arm = Matrix.Translation((fx, y_port - 2.08, -0.56)) @ Euler((math.radians(-22.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_cat, size=1.0, matrix=m_arm @ Matrix.Diagonal((0.06, 1.48, 0.05, 1.0)))
    for dy_n, dz_n in ((1.74, -0.44), (2.16, -0.28), (2.58, -0.12)):
        _add_box(bm_cat, x0 - 1.30, x1, y_port - dy_n - 0.024, y_port - dy_n + 0.024, dz_n - 0.024, dz_n + 0.024)
    for ny in range(-14, 54, 5):
        _add_box(bm_cat, x0 - 1.36, x0 - 1.26, float(ny) - 0.05, float(ny) + 0.05, -1.16, -0.14)
    return [
        _finish_bm(col, "Env_Carrier_FreeboardHull", bm_hull, mats.get("carrier_hull_grey"), None, smooth=False),
        _finish_bm(col, "Env_Carrier_DeckEdgeCatwalk", bm_cat, mats.get("catwalk_treadplate"), None, smooth=False),
        _finish_bm(col, "Env_Carrier_WaterlineBoot", bm_boot, mats.get("jet_tire_rubber"), None, smooth=False),
    ]


def build_deck_padeyes(col: Any, mats: dict[str, Any]) -> Any:
    """Build recessed circular US Navy flight-deck tie-down padeyes (star/cross pockets flush at Z=0.001..0.002m)."""
    bm = bmesh.new()
    for px in range(-24, 174, 6):
        fx = float(px)
        for py in (-9.6, -6.0, -2.4, 2.4, 6.0, 9.6):
            _add_cyl(bm, 0.115, 0.115, 0.0022, 12, (fx, py, 0.0012))
            _add_box(bm, fx - 0.095, fx + 0.095, py - 0.018, py + 0.018, 0.0018, 0.0032)
    return _finish_bm(col, "Env_Deck_TieDown_Padeyes", bm, mats.get("padeye_steel", mats["jet_airframe_dark"]), None, smooth=False)


def build_mk7_connected_piping(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build floor-cradled accumulators & flanged manifold pipes routed cleanly into aft end-cap X=17.58/+Y (ZERO cutaway crossing)."""
    bm_p, bm_f, bm_b = bmesh.new(), bmesh.new(), bmesh.new()
    for tz in (-4.95, -3.85):
        _add_cyl(bm_p, 0.36, 0.36, 5.6, 28, (21.5, 2.65, tz), (0.0, 90.0, 0.0))
        for ex in (18.7, 24.3):
            _add_cyl(bm_f, 0.40, 0.40, 0.14, 24, (ex, 2.65, tz), (0.0, 90.0, 0.0))
    for cx in (19.6, 23.4):
        _add_box(bm_f, cx - 0.16, cx + 0.16, 2.15, 3.15, -6.20, -3.85)
    # Aft manifold strictly along +Y at aft end-cap X=17.58 (ZERO pipes crossing cutaway bore X=18.06..24.50!)
    for px, py0, py1, pz in ((17.58, 0.36, 5.05, -3.85), (24.65, 0.40, 5.05, -4.95)):
        _add_cyl(bm_p, 0.095, 0.095, py1 - py0, 20, (px, 0.5 * (py0 + py1), pz), (90.0, 0.0, 0.0))
        for fy in (0.75, 1.45, 2.10, 3.25, 4.65):
            _add_cyl(bm_f, 0.145, 0.145, 0.08, 18, (px, fy, pz), (90.0, 0.0, 0.0))
    _add_cyl(bm_p, 0.095, 0.095, 0.44, 18, (17.58, 0.18, -4.12), (90.0, 0.0, 0.0))  # Aft end-cap elbow
    _add_cyl(bm_p, 0.095, 0.095, 0.36, 18, (17.58, 0.36, -3.98))                    # Aft end-cap riser
    _add_cyl(bm_p, 0.090, 0.090, 1.18, 18, (18.14, 2.65, -3.85), (0.0, 90.0, 0.0))  # Aft manifold -> accumulator stub
    _add_cyl(bm_p, 0.095, 0.095, 0.48, 18, (24.65, 0.20, -4.95), (90.0, 0.0, 0.0))  # Fwd gland return stub
    _add_cyl(bm_p, 0.095, 0.095, 0.46, 18, (24.65, 0.0, -4.74))                     # Fwd gland drop
    for rx in (18.75, 24.30):
        _add_cyl(bm_p, 0.085, 0.085, 1.18, 18, (rx, 2.65, -4.40))
    _add_cyl(bm_p, 0.075, 0.075, 6.40, 18, (21.5, 1.95, -3.85), (0.0, 90.0, 0.0))
    for gx in (19.4, 23.6):
        _add_cyl(bm_b, 0.042, 0.042, 0.42, 14, (gx, 1.95, -3.64))
    return [
        _finish_bm(col, "Env_Mk7_ConnectedManifoldPipes", bm_p, mats["mk7_navy_machinery"], None, smooth=True),
        _finish_bm(col, "Env_Mk7_PipeFlangesAndCradles", bm_f, mats["mk7_sheave_castiron"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_GaugeRiserStalks", bm_b, mats["mk7_brass_valve"], None, smooth=True),
    ]


def build_mk7_floor_and_girders(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build steel I-beam cross-girders framing deck cutaway (X=12.2..38.4, Y=-5.6..5.2) & right-floor catwalk/hazard/conduits."""
    bm_st, bm_gr, bm_yl, bm_bk = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 1. Steel I-beam perimeter coaming & transverse cross-girders directly beneath cutaway edge (Z=-0.82..-0.40)
    def _ibeam_x(xa: float, xb: float, yc: float) -> None:
        _add_box(bm_st, xa, xb, yc - 0.18, yc + 0.18, -0.47, -0.40)
        _add_box(bm_st, xa, xb, yc - 0.05, yc + 0.05, -0.75, -0.47)
        _add_box(bm_st, xa, xb, yc - 0.18, yc + 0.18, -0.82, -0.75)
    def _ibeam_y(xc: float, ya: float, yb: float) -> None:
        _add_box(bm_st, xc - 0.18, xc + 0.18, ya, yb, -0.47, -0.40)
        _add_box(bm_st, xc - 0.05, xc + 0.05, ya, yb, -0.75, -0.47)
        _add_box(bm_st, xc - 0.18, xc + 0.18, ya, yb, -0.82, -0.75)
    for yc in (-5.60, 5.20): _ibeam_x(12.02, 38.58, yc)
    for xc in (12.20, 14.35, 36.10, 38.40): _ibeam_y(xc, -5.60, 5.20)
    for xc in (18.8, 22.8, 27.6, 31.8):
        _ibeam_y(xc, 4.10, 5.20); _ibeam_y(xc, -5.60, -4.50)
    # 2. Right-floor (Y=-5.8..-1.2) steel catwalk grating, yellow/black hazard striping, cable conduits & floor stiffener ribs
    z_f = -6.20
    for sy in (-3.84, -1.66): _add_box(bm_gr, 12.8, 37.4, sy - 0.05, sy + 0.05, z_f, z_f + 0.15)
    for gx in range(13, 38):
        fx = float(gx)
        _add_box(bm_gr, fx - 0.04, fx + 0.04, -3.82, -1.68, z_f + 0.06, z_f + 0.13)
        _add_box(bm_gr, fx + 0.46, fx + 0.54, -3.82, -1.68, z_f + 0.06, z_f + 0.13)
    for cy in (-3.45, -2.75, -2.05): _add_box(bm_gr, 12.8, 37.4, cy - 0.025, cy + 0.025, z_f + 0.03, z_f + 0.11)
    for idx, hx in enumerate(range(13, 37)):
        bm_tgt = bm_yl if (idx % 2 == 0) else bm_bk
        _add_box(bm_tgt, float(hx), float(hx) + 0.96, -1.32, -1.08, z_f, z_f + 0.045)
        _add_box(bm_tgt, float(hx), float(hx) + 0.96, -4.12, -3.88, z_f, z_f + 0.045)
    for cy, rad in ((-4.52, 0.065), (-4.78, 0.055), (-5.02, 0.060)):
        _add_cyl(bm_st, rad, rad, 25.6, 14, (25.2, cy, z_f + rad + 0.02), (0.0, 90.0, 0.0))
    for rx in range(13, 38, 3):
        fx = float(rx)
        _add_box(bm_st, fx - 0.09, fx + 0.09, -5.80, -1.15, z_f, z_f + 0.085)
        _add_box(bm_gr, fx - 0.08, fx + 0.08, -5.16, -4.38, z_f, z_f + 0.165)
    return [
        _finish_bm(col, "Env_Mk7_CutawayIBeamsAndConduits", bm_st, mats["bulkhead_steel"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_RightFloor_CatwalkGrating", bm_gr, mats["catwalk_treadplate"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_FloorHazard_Yellow", bm_yl, mats["wheel_chock_yellow"], None, smooth=False),
        _finish_bm(col, "Env_Mk7_FloorHazard_Black", bm_bk, mats["jet_tire_rubber"], None, smooth=False),
    ]

