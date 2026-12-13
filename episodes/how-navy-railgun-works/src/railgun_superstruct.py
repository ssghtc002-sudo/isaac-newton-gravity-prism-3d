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

    # Vertical industrial conduit pipes + clamps + upper comms mast
    for idx, cy in enumerate((4.04, 4.16, 5.65, 5.77), start=1):
        _cyl(col, f"Env_Sup_Conduit_{idx}", (-9.20, cy, 0.02), (-9.20, cy, 3.56), 0.032, gm, sup)
    for idx, cx in enumerate((-9.72, -9.86, -11.95), start=1):
        _cyl(col, f"Env_Sup_ConduitY_{idx}", (cx, 3.80, 0.02), (cx, 3.80, 3.56), 0.030, gm, sup)
    _cyl(col, "Env_Sup_RadarMastMain", (-11.60, 7.20, 7.55), (-11.60, 7.20, 10.60), 0.085, gm, sup)
    _cyl(col, "Env_Sup_RadarYardarm", (-11.60, 5.80, 9.20), (-11.60, 8.60, 9.20), 0.042, gm, sup)
    return sup
