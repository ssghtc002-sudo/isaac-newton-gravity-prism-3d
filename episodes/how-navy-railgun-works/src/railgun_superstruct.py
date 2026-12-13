"""railgun_superstruct.py — Detailed Naval Destroyer Superstructure, Bridge Windows, Railings & Conduits (<= 150 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]


def _link(col: Any, obj: Any, parent: Any) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, *, bw: float = 0.014, uvs: float = 0.24) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    m = Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bw > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        for lp in face.loops:
            p = lp.vert.co
            lp[uv_l].uv = ((p.x + cx) * uvs, (p.y + cy) * uvs) if abs(n.z) >= max(abs(n.x), abs(n.y)) else (((p.x + cx) * uvs, (p.z + cz) * uvs) if abs(n.y) >= abs(n.x) else ((p.y + cy) * uvs, (p.z + cz) * uvs))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, mat: Any, parent: Any) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=r, radius2=r, depth=max(1e-4, dv.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def build_naval_superstructure(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Build multi-tiered DDG destroyer superstructure with chamfered steel panels, recessed bridge windows, railings & conduits."""
    sup = bpy.data.objects.new("Env_Naval_Superstruct_Root", None)
    _link(col, sup, root)
    hg, gm, ch, gl = mats["destroyer_hull_grey"], mats["turret_gunmetal"], mats["piston_chrome"], mats["bridge_glass"]

    # Lower armored citadel + stepped upper bridge house (chamfered steel panel blocks with recessed seam grooves)
    for nm, b, mt, bw in (
        ("Env_Sup_LowerCore", (-13.30, -9.25, 3.85, 9.85, 0.0, 3.65), hg, 0.03),
        ("Env_Sup_UpperBridge", (-13.30, -9.55, 4.15, 9.85, 3.65, 6.25), hg, 0.03),
        ("Env_Sup_MastBase", (-13.00, -10.30, 5.20, 9.40, 6.25, 7.60), hg, 0.025),
        # Chamfered horizontal armored belt seams & bridge brow visor overhang
        ("Env_Sup_BeltMid", (-13.35, -9.18, 3.78, 9.90, 1.82, 1.96), gm, 0.012),
        ("Env_Sup_DeckLedge", (-13.35, -9.12, 3.68, 9.90, 3.56, 3.74), gm, 0.014),
        ("Env_Sup_BridgeVisor", (-13.35, -9.32, 3.92, 9.90, 5.56, 5.72), gm, 0.012),
        ("Env_Sup_RoofCoaming", (-13.35, -9.48, 4.08, 9.90, 6.22, 6.38), gm, 0.012),
        # SPY phased-array radar octagon housing on forward-facing face
        ("Env_Sup_RadarFrame", (-9.30, -9.14, 5.85, 7.65, 2.25, 3.35), gm, 0.015),
        ("Env_Sup_RadarArray", (-9.18, -9.08, 6.02, 7.48, 2.40, 3.20), mats["cap_bay_steel"], 0.010),
        # Recessed watertight naval steel door + doorframe on lower face
        ("Env_Sup_DoorFrame", (-9.32, -9.17, 4.30, 5.26, 0.14, 2.02), gm, 0.010),
        ("Env_Sup_DoorLeaf", (-9.26, -9.19, 4.40, 5.16, 0.22, 1.94), mats["cap_bay_steel"], 0.010),
    ):
        _box(col, nm, b, mt, sup, bw=bw)

    # Vertical chamfered armored hull panel seam ribs on both -Y and +X visible faces
    for idx, sx in enumerate((-12.40, -11.35, -10.30), start=1):
        _box(col, f"Env_Sup_PanelRibY_{idx}", (sx - 0.035, sx + 0.035, 3.80, 3.88, 0.05, 3.55), gm, sup, bw=0.006)
        _box(col, f"Env_Sup_PanelRibTop_{idx}", (sx - 0.035, sx + 0.035, 4.10, 4.18, 3.74, 6.20), gm, sup, bw=0.006)
    for idx, sy in enumerate((5.45, 7.15, 8.75), start=1):
        _box(col, f"Env_Sup_PanelRibX_{idx}", (-9.28, -9.20, sy - 0.035, sy + 0.035, 0.05, 3.55), gm, sup, bw=0.006)

    # Recessed dark glossy marine bridge windows (exposed glass proud of wall + 4-sided armored bezel mullions)
    for idx, wy in enumerate((4.55, 5.55, 6.55, 7.55, 8.55), start=1):
        _box(col, f"Env_Sup_WinGlassX_{idx}", (-9.555, -9.505, wy - 0.36, wy + 0.36, 4.72, 5.38), gl, sup, bw=0.002)
        for sfx, fb in (("T", (-9.56, -9.47, wy - 0.42, wy + 0.42, 5.38, 5.45)), ("B", (-9.56, -9.47, wy - 0.42, wy + 0.42, 4.65, 4.72)), ("L", (-9.56, -9.47, wy - 0.42, wy - 0.36, 4.72, 5.38)), ("R", (-9.56, -9.47, wy + 0.36, wy + 0.42, 4.72, 5.38))):
            _box(col, f"Env_Sup_WinFrameX_{idx}_{sfx}", fb, gm, sup, bw=0.006)
    for idx, wx in enumerate((-12.45, -11.35, -10.25), start=1):
        _box(col, f"Env_Sup_WinGlassY_{idx}", (wx - 0.38, wx + 0.38, 4.105, 4.155, 4.72, 5.38), gl, sup, bw=0.002)
        for sfx, fb in (("T", (wx - 0.44, wx + 0.44, 4.07, 4.16, 5.38, 5.45)), ("B", (wx - 0.44, wx + 0.44, 4.07, 4.16, 4.65, 4.72)), ("L", (wx - 0.44, wx - 0.38, 4.07, 4.16, 4.72, 5.38)), ("R", (wx + 0.38, wx + 0.44, 4.07, 4.16, 4.72, 5.38))):
            _box(col, f"Env_Sup_WinFrameY_{idx}_{sfx}", fb, gm, sup, bw=0.006)

    # Steel safety deck railings & stanchions along bridge wing ledge (Z=3.74..4.58) and far deck coaming (Z=0.72..1.52)
    for z_r in (4.16, 4.56):
        _cyl(col, f"Env_Sup_WingRailX_{int(z_r*100)}", (-9.18, 3.76, z_r), (-9.18, 9.75, z_r), 0.020, ch, sup)
        _cyl(col, f"Env_Sup_WingRailY_{int(z_r*100)}", (-13.25, 3.76, z_r), (-9.18, 3.76, z_r), 0.020, ch, sup)
    for idx, ry in enumerate((3.76, 4.95, 6.15, 7.35, 8.55, 9.75), start=1):
        _cyl(col, f"Env_Sup_WingPostX_{idx}", (-9.18, ry, 3.72), (-9.18, ry, 4.58), 0.022, gm, sup)
    for idx, rx in enumerate((-12.80, -11.60, -10.40), start=1):
        _cyl(col, f"Env_Sup_WingPostY_{idx}", (rx, 3.76, 3.72), (rx, 3.76, 4.58), 0.022, gm, sup)
    # Far foredeck coaming safety rails (X=-9.0..9.2, Y=8.85, Z=0.72..1.48)
    for z_r in (1.10, 1.46):
        _cyl(col, f"Env_Deck_FarRail_{int(z_r*100)}", (-9.00, 8.85, z_r), (9.20, 8.85, z_r), 0.020, ch, sup)
    for idx, rx in enumerate((-8.5, -5.5, -2.5, 0.5, 3.5, 6.5, 9.1), start=1):
        _cyl(col, f"Env_Deck_FarPost_{idx}", (rx, 8.85, 0.70), (rx, 8.85, 1.48), 0.022, gm, sup)

    # Vertical industrial conduit pipes + clamps + upper comms mast + X-band nav bar + whip antennas
    for idx, cy in enumerate((4.04, 4.16, 5.65, 5.77), start=1):
        _cyl(col, f"Env_Sup_Conduit_{idx}", (-9.20, cy, 0.02), (-9.20, cy, 3.56), 0.032, gm, sup)
    for idx, cx in enumerate((-9.72, -9.86, -11.95), start=1):
        _cyl(col, f"Env_Sup_ConduitY_{idx}", (cx, 3.80, 0.02), (cx, 3.80, 3.56), 0.030, gm, sup)
    _cyl(col, "Env_Sup_RadarMastMain", (-11.60, 7.20, 7.55), (-11.60, 7.20, 10.80), 0.085, gm, sup)
    _cyl(col, "Env_Sup_RadarYardarm", (-11.60, 5.55, 9.20), (-11.60, 8.85, 9.20), 0.042, gm, sup)
    _box(col, "Env_Sup_XBandRadarBar", (-11.72, -11.48, 6.20, 8.20, 9.95, 10.12), mats["deck_stripe_white"], sup, bw=0.010)
    # Port-side (-Y) SPY phased-array radar panel + spherical SATCOM radome on bridge roof!
    _box(col, "Env_Sup_RadarFramePort", (-12.55, -10.75, 3.74, 3.88, 2.25, 3.35), gm, sup, bw=0.015)
    _box(col, "Env_Sup_RadarArrayPort", (-12.38, -10.92, 3.69, 3.76, 2.40, 3.20), mats["cap_bay_steel"], sup, bw=0.010)
    _cyl(col, "Env_Sup_RadomeBase", (-10.45, 5.10, 6.24), (-10.45, 5.10, 6.68), 0.34, gm, sup)
    bm_r = bmesh.new()
    bmesh.ops.create_uvsphere(bm_r, u_segments=24, v_segments=16, radius=0.62)
    me_r = bpy.data.meshes.new("Env_Sup_SatcomRadome_Mesh")
    me_r.materials.append(mats["deck_stripe_white"])
    bm_r.to_mesh(me_r); bm_r.free()
    for p in me_r.polygons:
        p.use_smooth = True
    radome = bpy.data.objects.new("Env_Sup_SatcomRadome", me_r)
    radome.location = (-10.45, 5.10, 7.24)
    _link(col, radome, sup)
    # Naval steel ladder on -Y lower face (Z=0.10..3.68) + 3 tall whip comms antennas
    for lx in (-10.22, -9.84):
        _cyl(col, f"Env_Sup_LadderRail_{int(abs(lx)*100)}", (lx, 3.74, 0.10), (lx, 3.74, 3.68), 0.018, ch, sup)
    for ri in range(10):
        zr = 0.32 + 0.34 * ri
        _cyl(col, f"Env_Sup_LadderRung_{ri:02d}", (-10.22, 3.74, zr), (-9.84, 3.74, zr), 0.012, ch, sup)
    for idx, (ax, ay, z0, z1) in enumerate(((-9.70, 4.35, 6.24, 9.85), (-12.70, 4.45, 6.24, 10.40), (-11.60, 8.80, 9.20, 12.10)), start=1):
        _cyl(col, f"Env_Sup_WhipAntenna_{idx}", (ax, ay, z0), (ax, ay, z1), 0.014, ch, sup)
    # Armored deck cable conduits & junction boxes along far deck coaming (100% clear of turret & cutaway hatch!)
    for idx, (cy, cz) in enumerate(((2.15, 0.042), (2.32, 0.042), (3.40, 0.052)), start=1):
        _cyl(col, f"Env_Deck_CableConduit_{idx}", (-9.20, cy, cz), (7.60, cy, cz), 0.036, gm, sup)
    for idx, bx in enumerate((-7.80, -4.40, 0.40, 4.10), start=1):
        _box(col, f"Env_Deck_JunctionBox_{idx}", (bx - 0.22, bx + 0.22, 2.08, 2.42, 0.002, 0.16), mats["cap_bay_steel"], sup, bw=0.008)
    return sup


def build_capbay_hv_details(
    col: Any, mats: dict[str, Any], bay: Any, cap_xs: tuple[float, ...], floor_z: float,
) -> list[Any]:
    """Add ceramic HV shed insulators, copper clamps, curved braided jumpers & cyan capacitor ribs behind glass (`f=354`)."""
    cer, bf, br = mats["ceramic_insulator"], mats["copper_busbar_feed"], mats["copper_busbar_return"]
    ch, gm, glow = mats["piston_chrome"], mats["turret_gunmetal"], mats["capacitor_charge_glow"]
    objs: list[Any] = []
    for idx, cx in enumerate(cap_xs, start=1):
        # 1. Ribbed stacked ceramic HV shed insulators on each standoff post & module tap
        for tag, zy_list in (("Low", (-1.85, -1.82, -1.79)), ("Mid", (-1.62, -1.52, -1.42, -1.32))):
            for si, zs in enumerate(zy_list):
                objs.append(_cyl(col, f"Env_CapBay_CerShed_{idx}_{tag}_{si}", (cx, 0.41, zs - 0.014), (cx, 0.41, zs + 0.014), 0.088, cer, bay))
        for tag, zt in (("TapF", -1.19), ("TapR", -1.73)):
            for si, ys in enumerate((0.52, 0.58, 0.64)):
                objs.append(_cyl(col, f"Env_CapBay_TapIns_{idx}_{tag}_{si}", (cx, ys - 0.012, zt), (cx, ys + 0.012, zt), 0.056, cer, bay))
        # 2. Heavy bolted copper clamps gripping Feed & Return manifolds at each tap
        for tag, zc, cm in (("Feed", -1.19, bf), ("Ret", -1.73, br)):
            objs.append(_box(col, f"Env_CapBay_CuClamp_{idx}_{tag}", (cx - 0.072, cx + 0.072, 0.342, 0.478, zc - 0.068, zc + 0.068), cm, bay, bw=0.005, uvs=0.80))
            for bx_o in (-0.048, 0.048):
                objs.append(_cyl(col, f"Env_CapBay_ClampBolt_{idx}_{tag}_{int(bx_o*100)}", (cx + bx_o, 0.326, zc), (cx + bx_o, 0.346, zc), 0.012, ch, bay))
        # 3. Curved braided copper flexible jumpers arcing from module terminals to Feed/Return copper manifolds
        for tag, z0, z1, y0, y1, cm in (
            ("JmpF", -1.19, -0.96, 0.41, 0.74, bf),
            ("JmpR", -1.73, -1.96, 0.41, 0.74, br),
        ):
            bm = bmesh.new()
            steps, segs, rings = 10, 10, []
            for s in range(steps + 1):
                t = s / steps
                arc = math.sin(math.pi * t)
                ctr = Vector((cx + 0.06 * arc, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + (0.065 if tag == "JmpF" else -0.065) * arc))
                rings.append([bm.verts.new(ctr + Vector((0.022 * math.cos(2 * math.pi * k / segs), 0.0, 0.022 * math.sin(2 * math.pi * k / segs)))) for k in range(segs)])
            for s in range(steps):
                for k in range(segs):
                    kn = (k + 1) % segs
                    bm.faces.new((rings[s][k], rings[s + 1][k], rings[s + 1][kn], rings[s][kn]))
            me = bpy.data.meshes.new(f"Env_CapBay_{tag}_{idx}_Mesh")
            me.materials.append(cm)
            bm.to_mesh(me); bm.free()
            for p in me.polygons:
                p.use_smooth = True
            objs.append(_link(col, bpy.data.objects.new(f"Env_CapBay_{tag}_{idx}", me), bay))
        # 4. Crisp glowing cyan vertical capacitor bank ribs nested behind armored viewing glass (`Y=0.98`)
        for ri, dx_r in enumerate((-0.24, -0.08, 0.08, 0.24)):
            objs.append(_box(col, f"Env_CapBay_CyanRib_{idx}_{ri}", (cx + dx_r - 0.022, cx + dx_r + 0.022, 0.94, 0.99, floor_z + 0.26, -0.52), glow, bay, bw=0.002))
        objs.append(_box(col, f"Env_CapBay_BusTieBar_{idx}", (cx - 0.34, cx + 0.34, 0.72, 0.78, -1.50, -1.42), gm, bay, bw=0.004))
    return objs

