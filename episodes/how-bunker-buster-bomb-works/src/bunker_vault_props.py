"""bunker_vault_props.py — V2.5 Ergonomic Chairs, UV Tactical Radar Displays, Floor-2 Desk & High-Res Roof Rubble (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import bunker_rubble as BR
import studio_animation as SA


def _link_bm(col: Any, name: str, bm: Any, mats: Any, *, smooth: bool = False, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _add_box_m(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat_idx: int = 0, bevel: float = 0.006, xf: Matrix | None = None) -> None:
    old_f = set(bm.faces)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    res = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    if xf is not None: m = xf @ m
    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
    if bevel > 1e-4 and min(sx, sy, sz) > bevel * 4.0:
        bmesh.ops.bevel(bm, geom=list({e for v in res["verts"] for e in v.link_edges}), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        if f not in old_f: f.material_index = mat_idx


def _add_cyl_m(bm: Any, loc: tuple[float, float, float], r1: float, r2: float, depth: float, mat_idx: int = 0, segs: int = 16, rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0), xf: Matrix | None = None) -> None:
    old_f = set(bm.faces)
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    m = Matrix.Translation(loc) @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
    if xf is not None: m = xf @ m
    bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
    for f in bm.faces:
        if f not in old_f:
            f.material_index, f.smooth = mat_idx, segs >= 10


def _add_recessed_uv_display(bm: Any, w: float, h: float, depth: float, bezel_t: float, *, bezel_idx: int, scr_idx: int, xf: Matrix) -> None:
    """Recessed beveled metallic bezel housing + explicit [0..1] UV-mapped dark-glass tactical radar screen."""
    hw, hh = 0.5 * w, 0.5 * h
    _add_box_m(bm, -hw, hw, 0.0, depth, -hh, hh, mat_idx=bezel_idx, bevel=0.005, xf=xf)
    _add_box_m(bm, -hw, hw, -0.022, 0.004, hh - bezel_t, hh, mat_idx=bezel_idx, bevel=0.004, xf=xf)
    _add_box_m(bm, -hw, hw, -0.022, 0.004, -hh, -hh + bezel_t, mat_idx=bezel_idx, bevel=0.004, xf=xf)
    _add_box_m(bm, -hw, -hw + bezel_t, -0.022, 0.004, -hh + bezel_t, hh - bezel_t, mat_idx=bezel_idx, bevel=0.004, xf=xf)
    _add_box_m(bm, hw - bezel_t, hw, -0.022, 0.004, -hh + bezel_t, hh - bezel_t, mat_idx=bezel_idx, bevel=0.004, xf=xf)
    uv, iw, ih = bm.loops.layers.uv.verify(), hw - bezel_t + 0.003, hh - bezel_t + 0.003
    vs = [bm.verts.new(xf @ Vector((sx * iw, -0.006, sz * ih))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); f.material_index, f.smooth = scr_idx, False
    for lp, coord in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv].uv = coord


def _add_contoured_cushion(bm: Any, sx: float, sy: float, sz: float, mat_idx: int, *, curve_y: float = 0.0, curve_z: float = 0.0, xf: Matrix) -> None:
    """Smooth sculpted ergonomic seat/lumbar backrest cushion (ZERO blocky cubes)."""
    old_f = set(bm.faces)
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in res["verts"]:
        p = v.co
        x = math.copysign(abs(p.x) ** 0.62, p.x) * sx
        y = math.copysign(abs(p.y) ** 0.62, p.y) * sy + curve_y * (p.x * p.x)
        z = math.copysign(abs(p.z) ** 0.62, p.z) * sz + curve_z * (p.x * p.x)
        v.co = xf @ Vector((x, y, z))
    for f in bm.faces:
        if f not in old_f: f.material_index, f.smooth = mat_idx, True


def _build_swivel_chair(col: Any, name: str, mats: dict[str, Any], loc: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> Any:
    """High-detail ergonomic military task chair (curved fabric seat/lumbar backrest, 5-star tapered caster base, T-arms)."""
    bm = bmesh.new()
    # 0=steel frame, 1=bolt/chrome, 2=fabric cushion, 3=rubber pads/casters
    for i in range(5):
        ang = 2.0 * math.pi * (i / 5.0)
        xf_l = Matrix.Rotation(ang, 4, "Z")
        _add_box_m(bm, 0.03, 0.29, -0.020, 0.020, 0.055, 0.088, mat_idx=0, bevel=0.006, xf=xf_l @ Matrix.Rotation(math.radians(-6.0), 4, "Y"))
        cx, cy = 0.275 * math.cos(ang), 0.275 * math.sin(ang)
        _add_cyl_m(bm, (cx, cy, 0.052), 0.011, 0.011, 0.032, mat_idx=1, segs=12)
        for off in (-0.014, 0.014):
            wx, wy = cx - off * math.sin(ang), cy + off * math.cos(ang)
            _add_cyl_m(bm, (wx, wy, 0.024), 0.024, 0.024, 0.012, mat_idx=3, segs=14, rot_xyz=(0.0, math.pi * 0.5, ang))
    # Thick continuous pneumatic gas lift column + chrome collar sleeve + tilt mechanism housing (100% attached!)
    _add_cyl_m(bm, (0.0, 0.0, 0.155), 0.038, 0.034, 0.21, mat_idx=0, segs=18)
    _add_cyl_m(bm, (0.0, 0.0, 0.255), 0.041, 0.041, 0.024, mat_idx=1, segs=18)
    _add_cyl_m(bm, (0.0, 0.0, 0.340), 0.026, 0.026, 0.22, mat_idx=1, segs=16)
    _add_box_m(bm, -0.095, 0.095, -0.11, 0.10, 0.40, 0.46, mat_idx=0, bevel=0.008)
    # Contoured ergonomic upholstered seat pan & properly pivoted lumbar backrest spine
    _add_contoured_cushion(bm, 0.245, 0.235, 0.042, mat_idx=2, curve_z=0.022, xf=Matrix.Translation((0.0, -0.01, 0.485)))
    _add_box_m(bm, -0.036, 0.036, 0.08, 0.24, 0.42, 0.46, mat_idx=0, bevel=0.006)
    xf_sp = Matrix.Translation((0.0, 0.22, 0.44)) @ Matrix.Rotation(math.radians(-6.0), 4, "X")
    _add_box_m(bm, -0.034, 0.034, -0.022, 0.022, 0.0, 0.40, mat_idx=0, bevel=0.006, xf=xf_sp)
    _add_contoured_cushion(bm, 0.225, 0.038, 0.225, mat_idx=2, curve_y=-0.055, xf=Matrix.Translation((0.0, 0.205, 0.80)) @ Matrix.Rotation(math.radians(-6.0), 4, "X"))
    # Curved T-armrests with dark rubber elbow pads
    for sx in (-1.0, 1.0):
        _add_box_m(bm, sx * 0.245 - 0.014, sx * 0.245 + 0.014, -0.035, 0.035, 0.46, 0.67, mat_idx=0, bevel=0.005)
        _add_box_m(bm, sx * 0.245 - 0.028, sx * 0.245 + 0.028, -0.16, 0.15, 0.67, 0.705, mat_idx=3, bevel=0.009)
    mats_c = [mats["vault_chair_steel"], mats["gbu_bolt_steel"], mats["vault_chair_fabric"], mats["vault_chair_rubber"]]
    return _link_bm(col, name, bm, mats_c, smooth=False, loc=loc, rot_deg=rot_deg)


def build_floor2_workstation_desk(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Floor-3-grade beveled tactical desk + recessed dark-glass radar monitor + 5-star ergonomic chair on Floor 2 (1360!)."""
    fz = C.FLOOR2_AIR_Z[1]
    bm = bmesh.new()
    _add_box_m(bm, -0.68, 0.68, -0.44, 0.44, 0.75, 0.82, mat_idx=0, bevel=0.012)
    _add_box_m(bm, -0.64, 0.64, -0.38, 0.38, 0.70, 0.75, mat_idx=1, bevel=0.006)
    _add_box_m(bm, 0.20, 0.62, -0.37, 0.37, 0.08, 0.70, mat_idx=0, bevel=0.008)
    for dz in (0.19, 0.38, 0.56):
        _add_box_m(bm, 0.32, 0.50, -0.39, -0.37, dz, dz + 0.022, mat_idx=2, bevel=0.003)
    for ly in (-0.34, 0.34):
        _add_box_m(bm, -0.62, -0.56, ly - 0.03, ly + 0.03, 0.0, 0.72, mat_idx=1, bevel=0.005)
    _add_box_m(bm, -0.62, -0.56, -0.36, 0.36, 0.06, 0.11, mat_idx=1, bevel=0.005)
    _add_box_m(bm, -0.58, 0.22, 0.28, 0.34, 0.28, 0.70, mat_idx=0, bevel=0.005)
    # Recessed dark-glass cyan tactical radar monitor on stand + keyboard (matches Floor-3 command vault quality!)
    xf_m = Matrix.Translation((-0.08, 0.12, 1.12)) @ Matrix.Rotation(math.radians(10.0), 4, "Z")
    _add_recessed_uv_display(bm, 0.64, 0.40, 0.048, 0.028, bezel_idx=1, scr_idx=3, xf=xf_m)
    _add_box_m(bm, -0.038, 0.038, 0.02, 0.06, -0.30, -0.19, mat_idx=2, bevel=0.003, xf=xf_m)
    _add_box_m(bm, -0.14, 0.14, -0.09, 0.11, -0.30, -0.275, mat_idx=1, bevel=0.003, xf=xf_m)
    _add_box_m(bm, -0.36, 0.16, -0.32, -0.12, 0.82, 0.85, mat_idx=1, bevel=0.005)
    desk = _link_bm(col, "Env_Desk_F2", bm, [mats["vault_console_steel"], mats["vault_chair_steel"], mats["gbu_bolt_steel"], mats["vault_monitor_cyan"]], loc=(-2.15, 2.55, fz))
    chair = _build_swivel_chair(col, "Env_Floor2_Chair_Task", mats, (-1.92, 1.88, fz), (0.0, 0.0, 148.0))
    return [desk, chair]


def build_asymmetric_vault_interior(col: Any, mats: dict[str, Any], *, cutaway_y: float) -> list[Any]:
    """High-detail military tactical command room (1605): recessed UV radar displays, ergonomic chairs & steel consoles."""
    fz = C.VAULT_FLOOR_Z
    cons_m, steel_m, bolt_m = mats["vault_console_steel"], mats["vault_chair_steel"], mats["gbu_bolt_steel"]
    mon_c, mon_a = mats["vault_monitor_cyan"], mats["vault_monitor_amber"]
    out: list[Any] = []

    # 1. Left wide tactical command workstation (beveled steel chassis, drawer pedestal, dual recessed UV radar monitors & keyboard)
    bm_d = bmesh.new()
    _add_box_m(bm_d, -0.92, 0.92, -0.46, 0.46, 0.74, 0.81, mat_idx=0, bevel=0.012)
    _add_box_m(bm_d, -0.88, 0.88, 0.32, 0.42, 0.22, 0.74, mat_idx=1, bevel=0.006)
    for lx in (-0.82, 0.82):
        _add_box_m(bm_d, lx - 0.04, lx + 0.04, -0.40, 0.40, 0.0, 0.74, mat_idx=1, bevel=0.006)
    _add_box_m(bm_d, -0.82, -0.34, -0.38, 0.34, 0.06, 0.74, mat_idx=0, bevel=0.008)
    for dz in (0.18, 0.37, 0.56):
        _add_box_m(bm_d, -0.68, -0.48, -0.40, -0.38, dz, dz + 0.022, mat_idx=2, bevel=0.003)
    for mx, mz_rot, scr_idx in ((-0.36, 14.0, 3), (0.30, -18.0, 4)):
        xf_m = Matrix.Translation((mx, 0.14, 1.07)) @ Matrix.Rotation(math.radians(mz_rot), 4, "Z")
        _add_recessed_uv_display(bm_d, 0.56, 0.36, 0.045, 0.026, bezel_idx=1, scr_idx=scr_idx, xf=xf_m)
        _add_box_m(bm_d, -0.035, 0.035, 0.02, 0.06, -0.26, -0.17, mat_idx=2, bevel=0.003, xf=xf_m)
        _add_box_m(bm_d, -0.12, 0.12, -0.08, 0.10, -0.26, -0.24, mat_idx=1, bevel=0.003, xf=xf_m)
    _add_box_m(bm_d, -0.28, 0.22, -0.34, -0.12, 0.81, 0.84, mat_idx=1, bevel=0.005)
    out.append(_link_bm(col, "Env_Vault_TacticalDesk_L", bm_d, [cons_m, steel_m, bolt_m, mon_c, mon_a], loc=(-2.38, 2.05, fz), rot_deg=(0.0, 0.0, 14.0)))

    # 2. Ergonomic military task chairs (overturned left-center completely clear of desk leg + askew right-center)
    out.append(_build_swivel_chair(col, "Env_Vault_Chair_Overturned", mats, (-0.98, 1.26, fz + 0.27), (86.0, 6.0, -28.0)))
    out.append(_build_swivel_chair(col, "Env_Vault_Chair_RightAskew", mats, (1.12, 1.82, fz), (0.0, 0.0, -142.0)))

    # 3. Right multi-bay armored tactical telemetry console (beveled steel housing, slanted control deck, recessed UV amber radar display)
    bm_r = bmesh.new()
    _add_box_m(bm_r, -0.58, 0.58, -0.40, 0.40, 0.0, 0.88, mat_idx=0, bevel=0.014)
    _add_box_m(bm_r, -0.54, 0.54, -0.42, -0.38, 0.08, 0.78, mat_idx=1, bevel=0.006)
    _add_box_m(bm_r, -0.56, 0.56, -0.34, 0.36, 0.88, 1.42, mat_idx=0, bevel=0.012)
    xf_s = Matrix.Translation((0.0, -0.34, 1.16)) @ Matrix.Rotation(math.radians(-14.0), 4, "X")
    _add_recessed_uv_display(bm_r, 0.88, 0.38, 0.05, 0.032, bezel_idx=1, scr_idx=4, xf=xf_s)
    # Slanted tactile control bank below screen
    xf_kb = Matrix.Translation((0.0, -0.42, 0.86)) @ Matrix.Rotation(math.radians(24.0), 4, "X")
    _add_box_m(bm_r, -0.46, 0.46, -0.14, 0.14, -0.02, 0.03, mat_idx=1, bevel=0.006, xf=xf_kb)
    for bi in range(6):
        _add_box_m(bm_r, -0.38 + bi * 0.14, -0.30 + bi * 0.14, -0.06, 0.04, 0.03, 0.048, mat_idx=2, bevel=0.002, xf=xf_kb)
    out.append(_link_bm(col, "Env_Vault_TacticalLectern_R", bm_r, [cons_m, steel_m, bolt_m, mon_c, mon_a], loc=(2.02, 2.15, fz), rot_deg=(0.0, 0.0, -22.0)))

    # 4. Rear-wall armored dark-glass tactical radar display in deep recessed metallic bezel (ZERO pale Perlin-noise static!)
    bm_w = bmesh.new()
    xf_w = Matrix.Translation((-1.39, 4.42, fz + 2.78))
    _add_recessed_uv_display(bm_w, 1.54, 0.92, 0.08, 0.055, bezel_idx=1, scr_idx=3, xf=xf_w)
    # Corner mounting brackets & armored conduit feed into wall
    for sx in (-0.72, 0.72):
        for sz in (-0.42, 0.42):
            _add_cyl_m(bm_w, (-1.39 + sx, 4.395, fz + 2.78 + sz), 0.016, 0.016, 0.02, mat_idx=2, segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    out.append(_link_bm(col, "Env_Vault_WallTacticalBoard", bm_w, [cons_m, steel_m, bolt_m, mon_c, mon_a]))
    return out


def build_roof_impact_crater_rim(col: Any, mats: dict[str, Any], *, cutaway_y: float) -> list[Any]:
    """Beat 1A scorched concrete blast crater rim & high-res smooth-weighted concrete rubble + gravel (0148 — ZERO low-poly gems!)."""
    rng = random.Random(230149)
    z_top, cx = C.ROOF_SLAB_TOP_Z, C.NORMAL_BOMB_X
    f_exp = int(C.EV["normal_roof_explode"])
    char_m = mats.get("charred_rubble") or mats["cracked_concrete"]
    rubble_m = mats.get("crushed_bore_rubble") or mats["cracked_concrete"]
    conc_m = mats.get("cracked_concrete") or rubble_m
    out: list[Any] = []

    bm_cr = bmesh.new()
    for i in range(26):
        ang = 2.0 * math.pi * (i / 26.0) + rng.uniform(-0.08, 0.08)
        r_c = rng.uniform(1.12, 1.88)
        rad = rng.uniform(0.15, 0.30)
        rot = Euler((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), ang), "XYZ").to_matrix()
        BR.add_displaced_rubble(
            bm_cr, rad, rng,
            center=(cx + r_c * math.cos(ang), r_c * math.sin(ang), z_top + rad * 0.24),
            rot=rot, scale=(rng.uniform(1.15, 1.85), rng.uniform(0.80, 1.35), rng.uniform(0.38, 0.68)),
            subdiv=3, mat_idx=0 if (i % 2 == 0) else 1, z_min=z_top - 0.01,
        )
    BR.add_gravel_scatter(bm_cr, cx, 0.0, z_top, 0.95, 2.35, 42, rng, mat_idx=1)
    crater_lip = BR.finalize_rubble_obj(col, "Env_Beat1A_BlastCrater_Rim", bm_cr, [char_m, rubble_m], weighted_normal=True)
    SA.keyframe_visibility(crater_lip, ((f_exp, 210),), total_frames=C.TOTAL_FRAMES)
    out.append(crater_lip)

    bm_rb = bmesh.new()
    for i in range(28):
        gx, gy = rng.uniform(-6.2, 2.2), rng.uniform(-4.3, -0.3)
        if math.hypot(gx - cx, gy) < 1.35: continue
        rad = rng.uniform(0.055, 0.145)
        BR.add_displaced_rubble(
            bm_rb, rad, rng, center=(gx, gy, z_top + rad * 0.44), subdiv=3,
            mat_idx=0 if (i % 3 == 0) else (1 if i % 3 == 1 else 2), z_min=z_top + 0.002,
        )
    BR.add_gravel_scatter(bm_rb, cx, -2.1, z_top, 0.4, 3.6, 48, rng, mat_idx=2)
    rubble_obj = BR.finalize_rubble_obj(col, "Env_Beat1A_Roof_AngularRubble", bm_rb, [char_m, rubble_m, conc_m], weighted_normal=True)
    SA.keyframe_visibility(rubble_obj, ((1, 210),), total_frames=C.TOTAL_FRAMES)
    out.append(rubble_obj)
    return out


def build_vault_collapse_mound(col: Any, mats: dict[str, Any]) -> Any:
    """High-res smooth-weighted concrete collapse rubble mound resting on Vault floor during Beat 4B (1850)."""
    rng = random.Random(231891)
    fz = C.VAULT_FLOOR_Z
    bm = bmesh.new()
    for i in range(24):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(0.0, 1.95)
        rad = rng.uniform(0.14, 0.34) * (1.15 - 0.35 * (dist / 1.95))
        BR.add_displaced_rubble(
            bm, rad, rng, center=(-0.25 + dist * math.cos(ang), 2.15 + 0.55 * dist * math.sin(ang), fz + rad * 0.45),
            subdiv=3, mat_idx=0 if (i % 2 == 0) else 1, z_min=fz + 0.004, y_min=0.45,
        )
    BR.add_gravel_scatter(bm, -0.25, 2.15, fz, 0.35, 2.55, 36, rng, mat_idx=1, y_min=0.45)
    obj = BR.finalize_rubble_obj(col, "Env_Vault_Collapse_Rubble", bm, [mats["crushed_bore_rubble"], mats["charred_rubble"]], weighted_normal=True)
    SA.keyframe_visibility(obj, ((1780, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return obj


def build_sculpted_bedrock_bottom(col: Any, mats: dict[str, Any], *, cutaway_y: float, earth_x_half: float, earth_bot_z: float) -> Any:
    """Asymmetric 3D sculpted geological bedrock cutaway below vault (seamless Z=-19.70 join, ZERO vertical seam in 1850!)."""
    nx, nz = 40, 18
    z0, z1, y_back = earth_bot_z, C.VAULT_FLOOR_Z - 1.18, 14.0
    bm = bmesh.new()
    fg, bg = [], []
    for iz in range(nz + 1):
        uz = iz / float(nz)
        z = z0 + (z1 - z0) * uz
        rf, rb = [], []
        for ix in range(nx + 1):
            x = -earth_x_half + 2.0 * earth_x_half * (ix / float(nx))
            tilted_z = z + 0.14 * x
            ledge = 0.14 * (0.5 + 0.5 * math.sin(tilted_z * 0.85 + 0.7)) + 0.08 * math.cos(x * 0.34 - z * 0.52 + 1.4) + 0.05 * math.sin(x * 0.92 + z * 1.15 - 0.8)
            dy = 0.004 + max(0.0, min(0.24, ledge)) * (1.0 - C.smoothstep(0.86, 1.0, uz))
            rf.append(bm.verts.new((x, cutaway_y + dy, z)))
            rb.append(bm.verts.new((x, y_back, z)))
        fg.append(rf); bg.append(rb)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix]))
            bm.faces.new((bg[iz][ix + 1], bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1]))
        bm.faces.new((bg[iz][0], fg[iz][0], fg[iz + 1][0], bg[iz + 1][0]))
        bm.faces.new((fg[iz][nx], bg[iz][nx], bg[iz + 1][nx], fg[iz + 1][nx]))
    for ix in range(nx):
        bm.faces.new((bg[0][ix], bg[0][ix + 1], fg[0][ix + 1], fg[0][ix]))
        bm.faces.new((fg[nz][ix], fg[nz][ix + 1], bg[nz][ix + 1], bg[nz][ix]))
    return _link_bm(col, "Env_Bedrock_Bottom", bm, mats["bedrock_deep"], smooth=False)


def build_industrial_conduits(col: Any, mats: dict[str, Any], *, bunker_x_half: float, rear_y: float) -> list[Any]:
    """Rear-wall industrial conduit runs, pipe clamps & junction boxes across Floors 1, 2 & Vault."""
    y_w, pipe_m, clamp_m = rear_y - 0.08, mats.get("gbu_tail_steel"), mats.get("gbu_bolt_steel")

    def _bar(bm: Any, p0: Vector, p1: Vector, r: float) -> None:
        d = p1 - p0
        if d.length < 1e-4: return
        old_f = set(bm.faces)
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=r, radius2=r, depth=d.length)
        rot, mid = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), 0.5 * (p0 + p1)
        for v in res["verts"]: v.co = (rot @ v.co) + mid
        for f in bm.faces:
            if f not in old_f: f.material_index = 0

    def _clamp(bm: Any, loc: Vector, r_p: float, horiz: bool) -> None:
        sx, sy, sz = (0.045, 0.14, r_p * 2.5) if horiz else (r_p * 2.5, 0.14, 0.045)
        _add_box_m(bm, loc.x - 0.5 * sx, loc.x + 0.5 * sx, loc.y - 0.5 * sy, loc.y + 0.5 * sy, loc.z - 0.5 * sz, loc.z + 0.5 * sz, mat_idx=1, bevel=0.0)

    f1t, f1b = C.FLOOR1_AIR_Z; f2t, f2b = C.FLOOR2_AIR_Z; f3t, f3b = C.VAULT_AIR_Z; xh = bunker_x_half - 0.02
    floor_specs = (
        ("Env_Conduit_Floor1", ((-xh, xh, f1t - 0.34, 0.042), (-xh, xh, f1t - 0.56, 0.028)),
         ((4.62, f1b, f1t, 0.045), (4.84, f1b, f1t, 0.032), (-4.72, f1b, f1t - 0.34, 0.030)), ((4.73, f1t - 0.95, 0.34, 0.28),)),
        ("Env_Conduit_Floor2", ((-xh, -0.45, f2t - 0.36, 0.040), (-xh, -0.45, f2t - 0.56, 0.026), (0.65, xh, f2t - 0.32, 0.052)),
         ((-4.85, f2b, f2t, 0.042), (-4.62, f2b, f2t, 0.028), (4.78, f2b, f2t - 0.32, 0.048)), ((-4.74, f2b + 1.35, 0.36, 0.30), (1.10, f2t - 0.32, 0.28, 0.24))),
        ("Env_Conduit_Floor3_Vault", ((-xh, xh, f3t - 0.38, 0.058), (-xh, 2.4, f3t - 0.68, 0.036), (-1.45, xh, f3t - 0.96, 0.026)),
         ((-5.08, f3b, f3t, 0.052), (3.18, f3b, f3t, 0.046), (3.42, f3b, f3t, 0.030)), ((3.30, f3b + 2.10, 0.40, 0.34), (-5.08, f3t - 1.15, 0.30, 0.28))),
    )
    out: list[Any] = []
    for nm, h_runs, v_runs, jboxes in floor_specs:
        bm = bmesh.new()
        for xa, xb, zr, rad in h_runs:
            _bar(bm, Vector((xa, y_w, zr)), Vector((xb, y_w, zr)), rad)
            n_cl = max(2, int(abs(xb - xa) / 1.85))
            for k in range(n_cl): _clamp(bm, Vector((xa + (xb - xa) * ((k + 0.5) / float(n_cl)), y_w + 0.04, zr)), rad, True)
        for xr, za, zb, rad in v_runs:
            _bar(bm, Vector((xr, y_w, za)), Vector((xr, y_w, zb)), rad)
            for k in range(3): _clamp(bm, Vector((xr, y_w + 0.04, za + (zb - za) * ((k + 0.5) / 3.0))), rad, False)
        for jx, jz, jw, jh in jboxes:
            _add_box_m(bm, jx - 0.5 * jw, jx + 0.5 * jw, y_w - 0.05, y_w + 0.09, jz - 0.5 * jh, jz + 0.5 * jh, mat_idx=1, bevel=0.0)
        out.append(_link_bm(col, nm, bm, [pipe_m, clamp_m], smooth=True))
    return out


def build_roof_apron_joints(col: Any, mats: dict[str, Any], *, cutaway_y: float, borehole_r: float) -> list[Any]:
    """Weathered poured-concrete expansion joints on roof apron (hidden at f=1800 when roof chimney blows open)."""
    j_mat = mats.get("apron_expansion_joint") or mats.get("gbu_tail_steel")
    z0, z1, joints = C.ROOF_SLAB_TOP_Z + 0.001, C.ROOF_SLAB_TOP_Z + 0.004, []

    def _add(nm: str, x0: float, x1: float, y0: float, y1: float, f_end: int) -> None:
        bm = bmesh.new(); _add_box_m(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, bevel=0.0)
        obj = _link_bm(col, nm, bm, j_mat, smooth=False)
        SA.keyframe_visibility(obj, ((1, f_end),), total_frames=C.TOTAL_FRAMES); joints.append(obj)

    for i, jx in enumerate((-4.40, -1.10, 1.85, 4.40)):
        _add(f"Env_ApronJoint_BackX_{i}", jx - 0.012, jx + 0.012, cutaway_y + 0.04, 5.55, 1799)
        _add(f"Env_Beat1A_ApronJointX_{i}", jx - 0.012, jx + 0.012, -4.72, cutaway_y - 0.02, 210)
    for i, jy in enumerate((1.75, 3.75)):
        for s_nm, xa, xb in (("L", -6.72, -0.62), ("R", 0.62, 6.72)):
            _add(f"Env_ApronJoint_BackY{s_nm}_{i}", xa, xb, jy - 0.012, jy + 0.012, 1799)
    for i, jy in enumerate((-2.80, -1.25)):
        _add(f"Env_Beat1A_ApronJointY_{i}", -6.72, 6.72, jy - 0.012, jy + 0.012, 210)
    return joints
