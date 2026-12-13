"""railgun_superstruct.py — Weathered Navy Haze-Grey DDG Stealth Superstructure, Lattice Mast, Stiffened Parapet & Bolted Deck Pipe Manifold (<= 260 lines)."""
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


def _box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, *, bw: float = 0.012, uvs: float = 0.28) -> Any:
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
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return _link(col, obj, parent)


def _cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, mat: Any, parent: Any, *, segs: int = 14) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=max(1e-4, dv.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _make_tumblehome_block(
    col: Any, name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    taper_x: float, taper_y: float, mat: Any, parent: Any,
) -> Any:
    """Sloped stealth DDG superstructure block with beveled steel armor edges."""
    bm = bmesh.new()
    bot = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))]
    top = [
        bm.verts.new((x0 + taper_x, y0 + taper_y, z1)), bm.verts.new((x1 - taper_x, y0 + taper_y, z1)),
        bm.verts.new((x1 - taper_x, y1 - taper_y, z1)), bm.verts.new((x0 + taper_x, y1 - taper_y, z1)),
    ]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        jn = (i + 1) % 4
        bm.faces.new((bot[i], bot[jn], top[jn], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.025, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
    return _link(col, obj, parent)


def _make_octagonal_spy_panel(col: Any, name: str, ctr: tuple[float, float, float], axis: str, rad: float, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Authentic chamfered octagonal AN/SPY-1D phased-array radar panel + armored mounting frame."""
    cx, cy, cz = ctr
    out = []
    for tag, r_scale, thick, mat in (("Frame", 1.0, 0.09, mats["turret_gunmetal"]), ("Face", 0.86, 0.13, mats["cap_bay_steel"])):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=rad * r_scale, radius2=rad * r_scale * 0.94, depth=thick)
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y") if axis == "+X" else Matrix.Rotation(math.pi * 0.5, 4, "X")
        bmesh.ops.transform(bm, matrix=rot @ Matrix.Rotation(math.pi / 8.0, 4, "Z"), verts=bm.verts)
        me = bpy.data.meshes.new(f"{name}_{tag}_Mesh")
        me.materials.append(mat)
        bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new(f"{name}_{tag}", me)
        obj.location = (cx, cy, cz)
        out.append(_link(col, obj, parent))
    return out


def _build_lattice_stealth_mast(col: Any, mats: dict[str, Any], sup: Any) -> None:
    """Open-truss 4-leg tapered naval lattice stealth mast with X-bracing, radar yards, SATCOM dome & whip antennas."""
    hg, gm, ch, wh = mats["destroyer_hull_grey"], mats["turret_gunmetal"], mats["piston_chrome"], mats["deck_stripe_white"]
    mx, my = -16.40, 8.05
    tiers = ((6.20, 0.92), (7.65, 0.72), (9.10, 0.52), (10.55, 0.34), (11.85, 0.18))
    # 4 tapered corner legs + horizontal ring frames + diagonal X-bracing struts
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for ti in range(len(tiers) - 1):
        z0, h0 = tiers[ti]
        z1, h1 = tiers[ti + 1]
        p0 = [(mx + sx * h0, my + sy * h0, z0) for sx, sy in corners]
        p1 = [(mx + sx * h1, my + sy * h1, z1) for sx, sy in corners]
        for ci in range(4):
            cn = (ci + 1) % 4
            _cyl(col, f"Env_Sup_MastLeg_{ti}_{ci}", p0[ci], p1[ci], 0.048 - 0.006 * ti, gm, sup, segs=10)
            _cyl(col, f"Env_Sup_MastRing_{ti}_{ci}", p1[ci], p1[cn], 0.030, hg, sup, segs=8)
            _cyl(col, f"Env_Sup_MastX1_{ti}_{ci}", p0[ci], p1[cn], 0.022, gm, sup, segs=8)
            _cyl(col, f"Env_Sup_MastX2_{ti}_{ci}", p0[cn], p1[ci], 0.022, gm, sup, segs=8)
    # Top stealth sensor pole, yardarm, rotating X-band nav radar bar & SATCOM radome
    _cyl(col, "Env_Sup_MastSpire", (mx, my, 11.80), (mx, my, 13.40), 0.042, gm, sup, segs=12)
    _cyl(col, "Env_Sup_MastYard", (mx, my - 1.55, 9.85), (mx, my + 1.55, 9.85), 0.034, gm, sup, segs=10)
    _box(col, "Env_Sup_XBandRadar", (mx - 0.14, mx + 0.14, my - 1.15, my + 1.15, 10.62, 10.80), wh, sup, bw=0.010)
    _box(col, "Env_Sup_MastPlat", (mx - 0.62, mx + 0.62, my - 0.62, my + 0.62, 9.05, 9.16), gm, sup, bw=0.008)
    _cyl(col, "Env_Sup_RadomePed", (-15.35, 6.95, 6.20), (-15.35, 6.95, 6.62), 0.28, gm, sup, segs=16)
    bm_r = bmesh.new()
    bmesh.ops.create_uvsphere(bm_r, u_segments=24, v_segments=16, radius=0.56)
    me_r = bpy.data.meshes.new("Env_Sup_SatcomRadome_Mesh")
    me_r.materials.append(wh)
    bm_r.to_mesh(me_r); bm_r.free()
    for p in me_r.polygons:
        p.use_smooth = True
    radome = bpy.data.objects.new("Env_Sup_SatcomRadome", me_r)
    radome.location = (-15.35, 6.95, 7.12)
    _link(col, radome, sup)
    for idx, (ax, ay, z0, z1) in enumerate(((-14.95, 6.35, 6.20, 9.95), (-18.10, 6.45, 6.20, 10.60), (mx, my + 1.50, 9.85, 12.80)), start=1):
        _cyl(col, f"Env_Sup_WhipAnt_{idx}", (ax, ay, z0), (ax, ay, z1), 0.014, ch, sup, segs=8)


def _build_deck_pipe_manifold(col: Any, mats: dict[str, Any], sup: Any) -> None:
    """Terminate all foreground deck cable/cooling conduits (`X=7.60`) cleanly into a bolted naval deck manifold (`f=1380`)."""
    gm, fr, ch, st = mats["turret_gunmetal"], mats["cap_module_frame"], mats["piston_chrome"], mats["cap_bay_steel"]
    pipe_specs = ((2.15, 0.042, 0.036), (2.32, 0.042, 0.036), (3.40, 0.052, 0.042))
    for idx, (cy, cz, pr) in enumerate(pipe_specs, start=1):
        _cyl(col, f"Env_Deck_CableConduit_{idx}", (-14.50, cy, cz), (7.52, cy, cz), pr, gm, sup, segs=16)
        # Bolted steel pipe flange collar where each conduit enters the deck termination manifold
        _cyl(col, f"Env_Deck_PipeFlange_{idx}", (7.44, cy, cz), (7.54, cy, cz), pr * 1.85, fr, sup, segs=16)
        for bi in range(4):
            a = bi * 0.5 * math.pi + 0.25 * math.pi
            _cyl(col, f"Env_Deck_PipeFlangeBolt_{idx}_{bi}", (7.42, cy + pr * 1.45 * math.cos(a), cz + pr * 1.45 * math.sin(a)), (7.54, cy + pr * 1.45 * math.cos(a), cz + pr * 1.45 * math.sin(a)), 0.008, ch, sup, segs=6)
        # Periodic deck pipe saddle clamps securing conduits flush to deck
        for sx in (-6.0, -2.0, 2.0, 5.2, 6.8):
            _box(col, f"Env_Deck_PipeClamp_{idx}_{int(sx*10)}", (sx - 0.05, sx + 0.05, cy - pr - 0.025, cy + pr + 0.025, 0.0, cz + pr + 0.014), fr, sup, bw=0.004)
    # Bolted naval steel deck penetration manifold housing at X=7.50..8.18 (Y=1.96..3.62)
    _box(col, "Env_Deck_ManifoldBase", (7.46, 8.24, 1.92, 3.66, 0.0, 0.032), fr, sup, bw=0.005)
    _box(col, "Env_Deck_ManifoldBody", (7.52, 8.14, 2.00, 3.58, 0.030, 0.285), st, sup, bw=0.010)
    _box(col, "Env_Deck_ManifoldLid", (7.49, 8.17, 1.97, 3.61, 0.282, 0.325), gm, sup, bw=0.008)
    _box(col, "Env_Deck_ManifoldHazard", (7.51, 7.54, 2.52, 3.16, 0.14, 0.24), mats["hv_hazard_stripe"], sup, bw=0.002)
    # Top shutoff valve stems + wheels + 8 deck anchor hex bolts
    for vi, vy in enumerate((2.24, 3.40)):
        _cyl(col, f"Env_Deck_ManifoldStem_{vi}", (7.83, vy, 0.32), (7.83, vy, 0.44), 0.018, ch, sup, segs=12)
        _cyl(col, f"Env_Deck_ManifoldWheel_{vi}", (7.83, vy, 0.43), (7.83, vy, 0.455), 0.095, mats["destroyer_hull_red"], sup, segs=18)
    for bx in (7.54, 8.16):
        for by in (2.00, 2.55, 3.10, 3.58):
            _cyl(col, f"Env_Deck_ManifoldBolt_{int(bx*10)}_{int(by*10)}", (bx, by, 0.030), (bx, by, 0.056), 0.016, ch, sup, segs=6)
    for idx, bx in enumerate((-7.80, -4.40, 0.40, 4.10), start=1):
        _box(col, f"Env_Deck_JunctionBox_{idx}", (bx - 0.22, bx + 0.22, 2.08, 2.42, 0.002, 0.16), st, sup, bw=0.008)


def build_naval_superstructure(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Build sloped Navy haze-grey steel DDG stealth superstructure (`X=-18.8..-14.6`), SPY panels, lattice mast & bolted deck manifold."""
    sup = bpy.data.objects.new("Env_Naval_Superstruct_Root", None)
    _link(col, sup, root)
    hg, gm, ch, gl = mats["destroyer_hull_grey"], mats["turret_gunmetal"], mats["piston_chrome"], mats["bridge_glass"]

    # Sloped stealth tumblehome deckhouse + upper bridge house (pushed cleanly aft of f=1266 barrel while heroic in f=0054!)
    _make_tumblehome_block(col, "Env_Sup_LowerCore", -18.80, -14.60, 6.00, 10.40, 0.0, 3.65, 0.22, 0.22, hg, sup)
    _make_tumblehome_block(col, "Env_Sup_UpperBridge", -18.50, -14.85, 6.24, 10.16, 3.65, 6.20, 0.18, 0.18, hg, sup)
    for nm, b, mt, bw in (
        ("Env_Sup_BeltMid", (-18.76, -14.64, 5.98, 10.42, 1.82, 1.94), gm, 0.010),
        ("Env_Sup_DeckLedge", (-18.68, -14.70, 5.92, 10.44, 3.58, 3.74), gm, 0.012),
        ("Env_Sup_BridgeVisor", (-18.52, -14.74, 6.08, 10.30, 5.56, 5.72), gm, 0.012),
        ("Env_Sup_RoofCoaming", (-18.42, -14.92, 6.32, 10.10, 6.18, 6.32), gm, 0.010),
        ("Env_Sup_DoorFrame", (-14.76, -14.62, 6.45, 7.38, 0.14, 2.02), gm, 0.010),
        ("Env_Sup_DoorLeaf", (-14.70, -14.64, 6.54, 7.29, 0.22, 1.94), mats["cap_bay_steel"], 0.008),
    ):
        _box(col, nm, b, mt, sup, bw=bw)

    # Welded steel hull plate vertical seam ribs + riveted armor plate accents
    for idx, sx in enumerate((-17.90, -16.80, -15.70), start=1):
        _box(col, f"Env_Sup_PanelRibY_{idx}", (sx - 0.035, sx + 0.035, 6.02, 6.12, 0.08, 3.55), gm, sup, bw=0.005)
        _box(col, f"Env_Sup_PanelRibTop_{idx}", (sx - 0.035, sx + 0.035, 6.26, 6.36, 3.75, 6.15), gm, sup, bw=0.005)
    for idx, sy in enumerate((7.55, 8.95), start=1):
        _box(col, f"Env_Sup_PanelRibX_{idx}", (-14.76, -14.66, sy - 0.035, sy + 0.035, 0.08, 3.55), gm, sup, bw=0.005)

    # Octagonal AN/SPY-1D phased-array radar panels on forward (+X) and port (-Y) faces
    _make_octagonal_spy_panel(col, "Env_Sup_SPY_Fwd", (-14.70, 8.45, 2.72), "+X", 0.72, mats, sup)
    _make_octagonal_spy_panel(col, "Env_Sup_SPY_Port", (-16.75, 6.08, 2.72), "-Y", 0.72, mats, sup)

    # Recessed marine bridge window band with crisp vertical armored mullions
    for idx, wy in enumerate((6.80, 7.65, 8.50, 9.35), start=1):
        _box(col, f"Env_Sup_WinGlassX_{idx}", (-14.98, -14.91, wy - 0.34, wy + 0.34, 4.74, 5.42), gl, sup, bw=0.002)
        for sfx, fb in (("T", (-14.99, -14.87, wy - 0.40, wy + 0.40, 5.42, 5.49)), ("B", (-14.99, -14.87, wy - 0.40, wy + 0.40, 4.67, 4.74)), ("L", (-14.99, -14.87, wy - 0.40, wy - 0.34, 4.74, 5.42)), ("R", (-14.99, -14.87, wy + 0.34, wy + 0.40, 4.74, 5.42))):
            _box(col, f"Env_Sup_WinFrameX_{idx}_{sfx}", fb, gm, sup, bw=0.005)
    for idx, wx in enumerate((-17.75, -16.70, -15.65), start=1):
        _box(col, f"Env_Sup_WinGlassY_{idx}", (wx - 0.38, wx + 0.38, 6.26, 6.33, 4.74, 5.42), gl, sup, bw=0.002)
        for sfx, fb in (("T", (wx - 0.44, wx + 0.44, 6.22, 6.34, 5.42, 5.49)), ("B", (wx - 0.44, wx + 0.44, 6.22, 6.34, 4.67, 4.74)), ("L", (wx - 0.44, wx - 0.38, 6.22, 6.34, 4.74, 5.42)), ("R", (wx + 0.38, wx + 0.44, 6.22, 6.34, 4.74, 5.42))):
            _box(col, f"Env_Sup_WinFrameY_{idx}_{sfx}", fb, gm, sup, bw=0.005)

    # Bridge wing safety railings + stiffened far-deck steel parapet knees & safety rails
    for z_r in (4.16, 4.56):
        _cyl(col, f"Env_Sup_WingRailX_{int(z_r*100)}", (-14.72, 5.96, z_r), (-14.72, 10.35, z_r), 0.020, ch, sup)
        _cyl(col, f"Env_Sup_WingRailY_{int(z_r*100)}", (-18.60, 5.96, z_r), (-14.72, 5.96, z_r), 0.020, ch, sup)
    for idx, ry in enumerate((5.96, 7.10, 8.20, 9.30, 10.35), start=1):
        _cyl(col, f"Env_Sup_WingPostX_{idx}", (-14.72, ry, 3.72), (-14.72, ry, 4.58), 0.022, gm, sup)
    for z_r in (1.10, 1.46):
        _cyl(col, f"Env_Deck_FarRail_{int(z_r*100)}", (-14.50, 8.85, z_r), (9.20, 8.85, z_r), 0.020, ch, sup)
    for idx, rx in enumerate((-13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 9.1), start=1):
        _cyl(col, f"Env_Deck_FarPost_{idx}", (rx, 8.85, 0.70), (rx, 8.85, 1.48), 0.022, gm, sup)
    # Welded steel interior stiffener knees & top cap along far-deck steel parapet (replaces concrete curb look!)
    _box(col, "Env_Deck_FarCoamingCap", (-19.0, 9.45, 8.54, 9.16, 0.70, 0.76), gm, sup, bw=0.008)
    for ki, kx in enumerate(range(-14, 10, 2)):
        _box(col, f"Env_Deck_ParapetKnee_{ki:02d}", (kx - 0.035, kx + 0.035, 8.32, 8.62, 0.0, 0.68), gm, sup, bw=0.005)

    _build_lattice_stealth_mast(col, mats, sup)
    _build_deck_pipe_manifold(col, mats, sup)
    return sup
