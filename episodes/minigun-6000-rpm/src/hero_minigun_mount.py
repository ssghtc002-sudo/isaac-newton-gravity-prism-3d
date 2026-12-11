"""hero_minigun_mount.py — Bolted Military Tripod, U-Yoke, Pintle Cradle, Linked Ammo Chute & AR500 Target
for Episode #2 `minigun-6000-rpm` (Blender 5.3.0 Cycles + AgX - Punchy, ZERO floating gap, <= 330 lines).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_minigun as hm  # noqa: E402
import minigun_contract as C  # noqa: E402
import studio_animation as sa  # noqa: E402


def _add_box(bm: Any, center: tuple[float, float, float], size: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0) -> None:
    rot_m = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
    mat = Matrix.Translation(center) @ rot_m @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def _add_cyl_between(bm: Any, p0: Vector, p1: Vector, r0: float, r1: float | None = None, segs: int = 24, mat_idx: int = 0) -> None:
    """Create a smooth tapered/cylindrical steel tube strictly connecting 3D points `p0 -> p1`."""
    d = p1 - p0
    length = d.length
    if length < 1e-5:
        return
    r1_v = r0 if r1 is None else r1
    quat = d.normalized().to_track_quat("Z", "X")
    xf = Matrix.Translation((p0 + p1) * 0.5) @ quat.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1_v, depth=length, matrix=xf)
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def _build_yoke_pintle_and_tripod(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Heavy CNC receiver saddle, U-yoke, trunnion axle, elevation lock pin, pintle hub & bolted 3-leg tripod."""
    bm = bmesh.new()
    px = C.MOUNT_PIVOT_X
    dz = C.DECK_Z

    # 1. Receiver Lower Mounting Saddle & Clamp Collars bolted directly onto rear (-0.132) & front (+0.074) flanges
    _add_box(bm, (-0.132, 0.0, -0.088), (0.022, 0.104, 0.048), mat_idx=0)
    _add_box(bm, (0.074, 0.0, -0.088), (0.024, 0.104, 0.048), mat_idx=0)
    for sy in (-0.044, 0.044):
        _add_box(bm, (-0.028, sy, -0.090), (0.228, 0.018, 0.042), mat_idx=0)
    # Forward trunnion lug block (physically bridges receiver saddle down into U-yoke!)
    _add_box(bm, (px + 0.012, 0.0, -0.108), (0.078, 0.086, 0.046), mat_idx=0)

    # 2. Heavy CNC U-Yoke Cheek Arms + Trunnion Axle Bolt + Elevation Quadrant + Lock Pin + Recoil Damper
    for sy in (-0.055, 0.055):
        _add_box(bm, (px + 0.012, sy, -0.168), (0.072, 0.020, 0.146), mat_idx=0)
        _add_box(bm, (px + 0.012, sy, -0.108), (0.056, 0.024, 0.052), mat_idx=0)
    # Heavy stainless-steel trunnion axle bolt passing through yoke cheeks & saddle lug
    _add_cyl_between(bm, Vector((px + 0.012, -0.076, -0.108)), Vector((px + 0.012, 0.076, -0.108)), 0.013, 0.013, 24, mat_idx=1)
    hm._add_hex_bolt(bm, Vector((px + 0.012, -0.076, -0.108)), Matrix.Rotation(math.pi * 0.5, 4, "X"), r=0.014, h=0.011, mat_idx=1)
    hm._add_hex_bolt(bm, Vector((px + 0.012, 0.076, -0.108)), Matrix.Rotation(-math.pi * 0.5, 4, "X"), r=0.014, h=0.011, mat_idx=1)

    # U-yoke cross-bridge & arcuate elevation sector plate + knurled T-handle elevation lock pin
    _add_box(bm, (px + 0.012, 0.0, -0.236), (0.094, 0.134, 0.038), mat_idx=0)
    _add_box(bm, (px - 0.022, -0.058, -0.172), (0.044, 0.012, 0.092), (0.0, 14.0, 0.0), mat_idx=0)
    _add_cyl_between(bm, Vector((px - 0.022, -0.056, -0.172)), Vector((px - 0.022, -0.092, -0.172)), 0.0065, 0.0065, 16, mat_idx=1)
    _add_cyl_between(bm, Vector((px - 0.022, -0.092, -0.194)), Vector((px - 0.022, -0.092, -0.150)), 0.0055, 0.0055, 16, mat_idx=1)

    # Diagonal hydraulic recoil damper piston connecting rear receiver saddle to U-yoke base
    _add_cyl_between(bm, Vector((-0.118, 0.0, -0.104)), Vector((-0.058, 0.0, -0.168)), 0.0135, 0.0135, 20, mat_idx=0)
    _add_cyl_between(bm, Vector((-0.062, 0.0, -0.164)), Vector((px - 0.018, 0.0, -0.228)), 0.0082, 0.0082, 18, mat_idx=1)

    # 3. Heavy Pintle Post, Traverse Bearing Hub & Azimuth Clamp Lever (Z = -0.238..-0.475)
    hub_x = px + 0.012
    _add_cyl_between(bm, Vector((hub_x, 0.0, -0.238)), Vector((hub_x, 0.0, -0.340)), 0.032, 0.032, 32, mat_idx=1)
    _add_cyl_between(bm, Vector((hub_x, 0.0, -0.312)), Vector((hub_x, 0.0, -0.388)), 0.062, 0.056, 32, mat_idx=0)
    _add_cyl_between(bm, Vector((hub_x, 0.0, -0.388)), Vector((hub_x, 0.0, -0.478)), 0.026, 0.024, 24, mat_idx=0)
    _add_cyl_between(bm, Vector((hub_x, 0.0, -0.456)), Vector((hub_x, 0.0, -0.484)), 0.044, 0.044, 24, mat_idx=0)
    # Azimuth traverse lock handle protruding cleanly to -Y side
    _add_cyl_between(bm, Vector((hub_x, -0.058, -0.342)), Vector((hub_x - 0.035, -0.106, -0.342)), 0.006, 0.006, 16, mat_idx=1)
    _add_cyl_between(bm, Vector((hub_x - 0.035, -0.106, -0.342)), Vector((hub_x - 0.045, -0.118, -0.342)), 0.011, 0.011, 16, mat_idx=0)

    # 4. Three Heavy Splayed Military Tripod Legs Anchored Solidly to Steel Deck (Z = DECK_Z = -0.560)
    leg_feet = (
        Vector((0.39, -0.32, dz)),
        Vector((0.42,  0.34, dz)),
        Vector((-0.44,  0.04, dz)),
    )
    rot_up = Matrix.Identity(4)
    for foot in leg_feet:
        top = Vector((hub_x, 0.0, -0.352)) + (Vector((foot.x - hub_x, foot.y, 0.0)).normalized() * 0.046)
        mid = top.lerp(foot + Vector((0.0, 0.0, 0.018)), 0.56)
        # Upper heavy outer tube, telescoping clamp collar & lower steel leg into footplate
        _add_cyl_between(bm, top, mid, 0.024, 0.022, 24, mat_idx=0)
        _add_cyl_between(bm, mid - (foot - top).normalized() * 0.018, mid + (foot - top).normalized() * 0.018, 0.029, 0.029, 24, mat_idx=1)
        _add_cyl_between(bm, mid, foot + Vector((0.0, 0.0, 0.012)), 0.018, 0.017, 24, mat_idx=0)
        # Diagonal spreader brace strut from lower central collar to leg midpoint
        _add_cyl_between(bm, Vector((hub_x, 0.0, -0.470)), mid, 0.0115, 0.0115, 16, mat_idx=0)
        # Heavy bolted deck anchor footplate (flush on DECK_Z = -0.560!) + 4 chrome hex anchor bolts
        yaw_deg = math.degrees(math.atan2(foot.y, foot.x - hub_x))
        _add_box(bm, (foot.x, foot.y, dz + 0.009), (0.135, 0.115, 0.018), (0.0, 0.0, yaw_deg), mat_idx=0)
        _add_box(bm, (foot.x, foot.y, dz + 0.024), (0.056, 0.052, 0.022), (0.0, 0.0, yaw_deg), mat_idx=0)
        for bx in (-0.048, 0.048):
            for by in (-0.038, 0.038):
                ca, sa_v = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
                bpos = Vector((foot.x + bx * ca - by * sa_v, foot.y + bx * sa_v + by * ca, dz + 0.018))
                hm._add_hex_bolt(bm, bpos, rot_up, r=0.0062, h=0.0065, mat_idx=1)

    tripod = hm._bm_obj("M134_Tripod_Mount", bm, [mats["tripod_steel"], mats["bolt_chrome"]], col, parent=root, smooth=True)
    hm._add_bevel(tripod, 0.0014, 2)
    return tripod


def _build_ammo_can_and_feed_chute(
    col: Any, mats: dict[str, Any], root: Any, casing_mesh: Any, bullet_mesh: Any,
) -> dict[str, Any]:
    """Grounded military M134 ammo canister on steel deck + articulated flex-steel chute + 22 linked brass rounds."""
    dz = C.DECK_Z
    bm_can = bmesh.new()
    # Heavy 4,000-round olive-drab steel ammo canister sitting flush on Z = DECK_Z (-0.560)
    cx, cy = -0.20, 0.25
    _add_box(bm_can, (cx, cy, dz + 0.138), (0.34, 0.24, 0.276), (0.0, 0.0, -12.0), mat_idx=0)
    _add_box(bm_can, (cx, cy, dz + 0.282), (0.355, 0.254, 0.024), (0.0, 0.0, -12.0), mat_idx=0)
    # Embossed side stiffening ribs & top feed throat adapter collar
    for rz in (dz + 0.075, dz + 0.155, dz + 0.225):
        _add_box(bm_can, (cx, cy, rz), (0.348, 0.248, 0.014), (0.0, 0.0, -12.0), mat_idx=0)
    _add_box(bm_can, (-0.125, 0.175, dz + 0.305), (0.105, 0.068, 0.036), (16.0, -10.0, -12.0), mat_idx=1)
    # Chrome lid clasps facing -Y
    for lx in (-0.28, -0.10):
        _add_box(bm_can, (lx, cy - 0.126, dz + 0.255), (0.022, 0.012, 0.044), (0.0, 0.0, -12.0), mat_idx=2)
    can_obj = hm._bm_obj("M134_AmmoCanister", bm_can, [mats["ammo_olive"], mats["tripod_steel"], mats["bolt_chrome"]], col, parent=root, smooth=False)
    hm._add_bevel(can_obj, 0.0022, 2)

    # Articulated flex-steel linked ammo feed chute curving cleanly from ammo canister UP into M134 delinker!
    n_links = 22
    p_top = Vector((-0.066, 0.002, -0.092))
    p_bot = Vector((-0.122, 0.172, dz + 0.305))
    bm_chute = bmesh.new()
    pts_left, pts_right = [], []
    belt_pts: list[tuple[Vector, float]] = []
    for k in range(n_links):
        u = k / float(n_links - 1)
        # Smooth catenary feed curve directly connecting delinker to ammo canister throat
        x = sa.lerp(p_top.x, p_bot.x, u) - 0.014 * math.sin(math.pi * u)
        y = sa.lerp(p_top.y, p_bot.y, u ** 1.15) + 0.022 * math.sin(math.pi * u)
        z = sa.lerp(p_top.z, p_bot.z, u) - 0.024 * math.sin(math.pi * u)
        pos = Vector((x, y, z))
        roll = 0.28 * math.sin(math.pi * u)
        belt_pts.append((pos, roll))
        # Twin side flex-steel chute guide rails framing the brass cartridges cleanly
        pts_left.append(pos + Vector((-0.044, 0.0, 0.0)))
        pts_right.append(pos + Vector((0.044, 0.0, 0.0)))
        if k % 2 == 0:
            _add_box(bm_chute, (x, y + 0.010, z), (0.094, 0.006, 0.013), (math.degrees(roll), 0.0, 0.0), mat_idx=0)
    hm._sweep_tube(bm_chute, pts_left, 0.0052, segs=12, mat_idx=0, closed=False)
    hm._sweep_tube(bm_chute, pts_right, 0.0052, segs=12, mat_idx=0, closed=False)
    chute_obj = hm._bm_obj("M134_AmmoFeedChute", bm_chute, [mats["tripod_steel"]], col, parent=root, smooth=True)

    # Disintegrating M13 belt link mesh + 22 real Blendkit 7.62mm brass cartridges pulsing into delinker
    bm_lk = bmesh.new()
    hm._lathe_x(bm_lk, [(-0.022, 0.0061), (-0.022, 0.0074), (0.006, 0.0074), (0.006, 0.0061), (-0.022, 0.0061)], segs=20, mat_idx=0, cap0=False, cap1=False)
    link_mesh = hm._bm_mesh("M134_BeltLink_Mesh", bm_lk, [mats["motor_black"]], smooth=True)

    belt_root = bpy.data.objects.new("M134_AmmoBelt_Root", None)
    belt_root.parent = root
    col.objects.link(belt_root)
    belt_objs: list[Any] = []
    for k, (pos, roll) in enumerate(belt_pts):
        for tag, mesh in (("Casing", casing_mesh), ("Bullet", bullet_mesh), ("Link", link_mesh)):
            o = bpy.data.objects.new(f"M134_Belt_{tag}_{k:02d}", mesh)
            o.parent, o.location, o.rotation_mode, o.rotation_euler = belt_root, pos, "XYZ", Euler((roll, 0.0, 0.0), "XYZ")
            col.objects.link(o)
            belt_objs.append(o)
    for fi in range(1, C.TOTAL_FRAMES + 1, 4):
        ang = C.rotor_angle_rad(fi)
        belt_root.location = Vector((0.0, 0.0014 * math.sin(6.0 * ang), 0.0018 * math.cos(6.0 * ang)))
        belt_root.keyframe_insert("location", frame=fi)
    return {"ammo_can": can_obj, "feed_chute": chute_obj, "belt_root": belt_root, "belt_objs": belt_objs}


def _build_ar500_steel_target(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Angled armored AR500 ballistic steel target plate + heavy bolted A-frame stand + glowing molten gouge."""
    tx, dz = C.TARGET_X, C.DECK_Z
    tilt_deg = -18.0
    bm_t = bmesh.new()
    # 28mm thick angled AR500 armor plate centered on firing line Z = R_BARREL (0.038m)
    _add_box(bm_t, (tx, 0.0, 0.020), (0.028, 0.34, 0.44), (0.0, tilt_deg, 0.0), mat_idx=0)
    # Heavy perimeter bolted armor frame bars & steel backing stiffener plate
    _add_box(bm_t, (tx + 0.026, 0.0, 0.020), (0.022, 0.24, 0.34), (0.0, tilt_deg, 0.0), mat_idx=1)
    # A-frame ballistic stand legs descending solidly onto bolted floor skids at Z = DECK_Z (-0.560)
    for sy in (-0.135, 0.135):
        _add_cyl_between(bm_t, Vector((tx + 0.04, sy, 0.14)), Vector((tx - 0.12, sy, dz + 0.015)), 0.020, 0.020, 20, mat_idx=1)
        _add_cyl_between(bm_t, Vector((tx + 0.04, sy, 0.14)), Vector((tx + 0.26, sy, dz + 0.015)), 0.020, 0.020, 20, mat_idx=1)
        _add_box(bm_t, (tx + 0.07, sy, dz + 0.012), (0.46, 0.075, 0.024), mat_idx=1)
        for bx in (tx - 0.12, tx + 0.25):
            hm._add_hex_bolt(bm_t, Vector((bx, sy, dz + 0.024)), Matrix.Identity(4), r=0.006, h=0.006, mat_idx=2)
    _add_cyl_between(bm_t, Vector((tx + 0.12, -0.14, -0.26)), Vector((tx + 0.12, 0.14, -0.26)), 0.016, 0.016, 16, mat_idx=1)
    target_obj = hm._bm_obj("M134_AR500_Target", bm_t, [mats["ar500_steel"], mats["tripod_steel"], mats["bolt_chrome"]], col, parent=root, smooth=False)
    hm._add_bevel(target_obj, 0.0020, 2)

    # Sculpted glowing molten impact gouge cluster seated flush on the front (-X) face of AR500 steel plate
    bm_g = bmesh.new()
    gouge_offsets = (
        (0.0, 0.0, 0.0, 0.036), (-0.004, -0.028, 0.022, 0.020), (0.005, 0.030, -0.018, 0.022),
        (-0.003, 0.016, 0.032, 0.016), (0.004, -0.022, -0.026, 0.018),
    )
    rot_tilt = Euler((0.0, math.radians(tilt_deg), 0.0), "XYZ").to_matrix().to_4x4()
    for dx, dy, dz_o, rad in gouge_offsets:
        m_pos = Matrix.Translation((tx - 0.013, 0.0, C.R_BARREL)) @ rot_tilt @ Matrix.Translation((dx, dy, dz_o)) @ Matrix.Diagonal((0.35, 1.0, 1.0, 1.0))
        bmesh.ops.create_icosphere(bm_g, subdivisions=3, radius=rad, matrix=m_pos)
    for f in bm_g.faces:
        f.material_index, f.smooth = 0, True
    gouge_obj = hm._bm_obj("M134_TargetMoltenGouge", bm_g, [mats["molten_gouge"]], col, parent=root, smooth=True, shadow=False)

    # Animate GougeHeat shader value node in sync with Beat 1 & Beat 4 rapid-fire impacts
    nt = getattr(mats["molten_gouge"], "node_tree", None)
    g_node = (nt.nodes.get("GougeHeat") or next((n for n in nt.nodes if getattr(n, "label", "") == "GougeHeat"), None)) if nt else None
    if g_node is not None and g_node.outputs:
        sock = g_node.outputs[0]
        for fi in sa.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=5, dense_windows=[(1, 220), (735, C.TOTAL_FRAMES)]):
            sock.default_value = float(C.target_gouge_heat(fi))
            sock.keyframe_insert("default_value", frame=fi)
    return {"target": target_obj, "target_gouge": gouge_obj}


def build_minigun_mount_and_target(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any],
) -> dict[str, Any]:
    """Assemble bolted military tripod, U-yoke, pintle cradle, grounded ammo feed chute & AR500 steel target."""
    del local_roots
    root = hero_info["root"]
    tripod = _build_yoke_pintle_and_tripod(col, mats, root)
    ammo = _build_ammo_can_and_feed_chute(col, mats, root, hero_info["casing_mesh"], hero_info["bullet_mesh"])
    target = _build_ar500_steel_target(col, mats, root)
    return {"tripod": tripod, **ammo, **target}
