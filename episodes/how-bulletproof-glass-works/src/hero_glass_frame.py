"""hero_glass_frame.py — Heavy Bolted CNC Steel Ballistics Test Frame & In-World Branding (<= 300 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import glass_contract as C  # noqa: E402


def _create_box(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat: Any,
    col: Any,
    parent: Any,
    bevel_w: float = 0.0028,
    bevel_segs: int = 3,
) -> Any:
    """Create a CNC-chamfered solid box mesh (material appended BEFORE `to_mesh` for Blender 5.3)."""
    bm = bmesh.new()
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel_w > 1e-5:
        eff_w = min(bevel_w, 0.28 * min(sx, sy, sz))
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=eff_w,
            segments=bevel_segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    for face in bm.faces:
        face.smooth = False
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_hex_bolts(col: Any, parent: Any, mat: Any) -> Any:
    """Build CNC socket-head hex clamping bolts & washers along top rail and exposed plinth flanges."""
    bm = bmesh.new()
    bolt_specs: list[tuple[float, float, float, tuple[float, float, float]]] = []
    for bx in (0.018, 0.095, 0.175, 0.255, 0.302):
        bolt_specs.append((bx, 0.042, C.PANEL_HALF_Z + C.FRAME_RAIL_H + 0.0005, (0.0, 0.0, 0.0)))
        bolt_specs.append((bx, 0.340, C.PANEL_HALF_Z + C.FRAME_RAIL_H + 0.0005, (0.0, 0.0, 0.0)))
    # Exposed outer baseplate flange anchor bolts (100% clear of Frame_Bot_Rail, zero buried underside bolts)
    for bx in (-0.044, 0.346):
        for by in (0.055, 0.430):
            bolt_specs.append((bx, by, -C.PANEL_HALF_Z - C.FRAME_RAIL_H, (0.0, 0.0, 0.0)))

    for bx, by, bz, rot in bolt_specs:
        m_loc = Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(rot[0], 4, "X")
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=20,
            radius1=0.0115, radius2=0.0115, depth=0.0032,
            matrix=m_loc @ Matrix.Translation((0.0, 0.0, 0.0016)),
        )
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=0.0084, radius2=0.0080, depth=0.0092,
            matrix=m_loc @ Matrix.Translation((0.0, 0.0, 0.0076)),
        )

    mesh = bpy.data.meshes.new("Frame_Hex_Bolts")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Frame_Hex_Bolts", mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_engraved_text(
    name: str,
    text_str: str,
    pos: tuple[float, float, float],
    size: float,
    mat: Any,
    col: Any,
    parent: Any,
) -> Any:
    """Create physical 3D CNC-engraved lettering flush on the steel rail (ZERO floating plaques)."""
    curve = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve.body = text_str
    curve.size = float(size)
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_character = 1.08
    curve.extrude = 0.0014
    curve.bevel_depth = 0.00035
    curve.bevel_resolution = 2
    font_candidates = (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        _EP_SRC.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
    )
    for fp in font_candidates:
        if fp.is_file():
            try:
                curve.font = bpy.data.fonts.load(str(fp), check_existing=True)
                break
            except Exception:
                pass
    if mat is not None:
        curve.materials.append(mat)
    obj = bpy.data.objects.new(name, curve)
    obj.location = pos
    obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _override_tree_material(root: Any, mat: Any) -> int:
    """Assign `mat` to all mesh descendants of an imported real asset root."""
    if root is None or mat is None:
        return 0
    count = 0
    stack = [root]
    while stack:
        cur = stack.pop()
        if cur.type == "MESH" and cur.data is not None:
            if len(cur.data.materials) == 0:
                cur.data.materials.append(mat)
            else:
                for i in range(len(cur.data.materials)):
                    cur.data.materials[i] = mat
            for poly in cur.data.polygons:
                poly.use_smooth = True
            count += 1
        stack.extend(cur.children)
    return count


def _import_clamps(col: Any, parent: Any, steel_mat: Any) -> list[Any]:
    """Mount real staged `heavy_c_clamp.stl` & `steel_pipe_clamp.glb` clear of glass stack (`|Z| > 0.240`)."""
    imported_roots: list[Any] = []
    c_clamp_path = _EP_ASSETS / "heavy_c_clamp.stl"
    if c_clamp_path.is_file():
        clamp_specs = (
            ("Heavy_CClamp_TopRear", (0.282, 0.305, C.PANEL_HALF_Z + 0.046), (0.0, math.radians(-18.0), math.radians(15.0))),
            ("Heavy_CClamp_TopFront", (0.042, 0.295, C.PANEL_HALF_Z + 0.040), (0.0, math.radians(14.0), math.radians(-12.0))),
            ("Heavy_CClamp_BotRear", (0.282, 0.310, -C.PANEL_HALF_Z - 0.040), (math.pi, math.radians(-14.0), math.radians(12.0))),
        )
        for cname, loc, rot in clamp_specs:
            try:
                c_root = cc0_assets.import_3d_asset(
                    c_clamp_path,
                    root_name=cname,
                    collection=col,
                    target_max_dim_m=0.148,
                    ground_z0=False,
                )
                c_root.location = loc
                c_root.rotation_euler = rot
                c_root.parent = parent
                _override_tree_material(c_root, steel_mat)
                imported_roots.append(c_root)
            except Exception as exc:
                print(f"[hero_glass_frame] warn: clamp import skipped ({exc})", flush=True)

    pipe_clamp_path = _EP_ASSETS / "steel_pipe_clamp.glb"
    if pipe_clamp_path.is_file():
        for idx, (cx, cz) in enumerate(((-0.002, 0.135), (0.304, -0.135))):
            try:
                p_root = cc0_assets.import_3d_asset(
                    pipe_clamp_path,
                    root_name=f"Steel_Pipe_Clamp_{idx + 1}",
                    collection=col,
                    target_max_dim_m=0.072,
                    ground_z0=False,
                )
                p_root.location = (cx, C.PANEL_Y1 + 0.044, cz)
                p_root.rotation_euler = (0.0, 0.0, math.radians(90.0))
                p_root.parent = parent
                _override_tree_material(p_root, steel_mat)
                imported_roots.append(p_root)
            except Exception as exc:
                print(f"[hero_glass_frame] warn: pipe clamp import skipped ({exc})", flush=True)

    return imported_roots


def _build_layer_markers(col: Any, root: Any, mats: dict[str, Any]) -> list[Any]:
    """Build CNC spacer divider fins & synchronized glowing per-layer status bars on top/bottom clamping jaws."""
    fin_mat = mats.get("spacer_fin") or mats.get("stencil_brand") or mats.get("steel_frame")
    pz = C.PANEL_HALF_Z
    markers: list[Any] = []

    # 1. Satin-silver CNC divider fins physically bracketing every ply interface on top & bottom jaws
    bm_fins = bmesh.new()
    x_divs = (0.0000, 0.0720, 0.0880, 0.1600, 0.1760, 0.2400, 0.2560, 0.3000)
    for xd in x_divs:
        for sign in (1.0, -1.0):
            cz = sign * (pz + 0.0056)
            m_loc = Matrix.Translation((xd, 0.0060, cz)) @ Matrix.Diagonal((0.0022, 0.0220, 0.0102, 1.0))
            bmesh.ops.create_cube(bm_fins, size=1.0, matrix=m_loc)
    # Precision vertical scale tick fins on the two vertical corner posts
    for rx in (0.0185, 0.2835):
        for tz in (-0.20, -0.12, -0.04, 0.04, 0.12, 0.20):
            m_tick = Matrix.Translation((rx, C.PANEL_Y1 + 0.0040, tz)) @ Matrix.Diagonal((0.0040, 0.0065, 0.0032, 1.0))
            bmesh.ops.create_cube(bm_fins, size=1.0, matrix=m_tick)
    bmesh.ops.bevel(bm_fins, geom=list(bm_fins.edges), offset=0.00045, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm_fins.faces:
        f.smooth = False
    fin_mesh = bpy.data.meshes.new("Frame_Layer_Spacer_Fins")
    if fin_mat is not None:
        fin_mesh.materials.append(fin_mat)
    bm_fins.to_mesh(fin_mesh)
    bm_fins.free()
    fin_obj = bpy.data.objects.new("Frame_Layer_Spacer_Fins", fin_mesh)
    fin_obj.parent = root
    col.objects.link(fin_obj)
    markers.append(fin_obj)

    # 2. Color-coded glowing CNC jaw status bars per layer (clear of Brand_Top_Plate Z>=0.251 & Brand_Bot_Stamp Z=-0.2685)
    for idx, (lname, _ltype, x0, x1) in enumerate(C.LAYERS, start=1):
        emat = mats.get(f"edge_l{idx}") or fin_mat
        xa, xb = x0 + 0.0020, x1 - 0.0020
        for sign, tag in ((1.0, "Top"), (-1.0, "Bot")):
            za, zb = sign * (pz + 0.0022), sign * (pz + 0.0090)
            bar = _create_box(
                f"Frame_LayerBar_{tag}_L{idx}", xa, xb, -0.0048, -0.0004,
                min(za, zb), max(za, zb), emat, col, root, bevel_w=0.0006, bevel_segs=2,
            )
            markers.append(bar)
    return markers


def build_hero_frame(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble heavy CNC steel ballistics test frame, EPDM gaskets, layer spacer markers, clamps & physical branding."""
    root = local_roots.get("frame") or local_roots.get("hero")
    steel = mats.get("steel_frame")
    rubber = mats.get("rubber_clamp")
    brand_mat = mats.get("stencil_brand")

    x0, x1 = C.FRAME_X0, C.FRAME_X1
    y0, y1 = C.PANEL_Y0, C.PANEL_Y1 + 0.025
    pz, rh = C.PANEL_HALF_Z, C.FRAME_RAIL_H
    parts: list[Any] = []

    # 1. Top & bottom heavy CNC clamping rails (Y=0 cutaway face completely unobstructed!)
    parts.append(_create_box("Frame_Top_Rail", x0, x1, y0, y1 + 0.035, pz + 0.004, pz + rh, steel, col, root, 0.0032))
    parts.append(_create_box("Frame_Bot_Rail", x0, x1, y0, y1 + 0.035, -pz - rh, -pz - 0.004, steel, col, root, 0.0032))

    # Recessed jaw lips gripping top & bottom of glass stack (clear of rear polycarbonate bulge zone |Z| < 0.228)
    for sign, tag in ((1.0, "Top"), (-1.0, "Bot")):
        za, zb = sign * (pz - 0.012), sign * (pz + 0.008)
        zlo, zhi = min(za, zb), max(za, zb)
        parts.append(_create_box(f"Frame_{tag}_Lip_Front", x0, -0.003, y0, y1, zlo, zhi, steel, col, root, 0.0018))
        parts.append(_create_box(f"Frame_{tag}_Lip_Rear", C.GLASS_X1 + 0.003, x1, y0, y1, zlo, zhi, steel, col, root, 0.0018))

    # 2. Two slim rear vertical corner posts at Y > PANEL_Y1, leaving center X=[+0.018..+0.284] 100% OPEN to teal studio!
    parts.append(_create_box("Frame_Rear_Post_Front", -0.022, 0.018, C.PANEL_Y1 + 0.005, C.PANEL_Y1 + 0.048, -pz - rh, pz + rh, steel, col, root, 0.0030))
    parts.append(_create_box("Frame_Rear_Post_Back", 0.284, 0.324, C.PANEL_Y1 + 0.005, C.PANEL_Y1 + 0.048, -pz - rh, pz + rh, steel, col, root, 0.0030))
    parts.append(_create_box("Frame_Base_Plinth", x0 - 0.040, x1 + 0.042, y0 - 0.004, C.PANEL_Y1 + 0.088, -pz - rh - 0.042, -pz - rh, steel, col, root, 0.0035))

    for tag, rx in (("Front", -0.002), ("Back", 0.304)):
        bm_rod = bmesh.new()
        bmesh.ops.create_cone(bm_rod, cap_ends=True, cap_tris=False, segments=24, radius1=0.011, radius2=0.011, depth=(pz + rh) * 2.0)
        for f in bm_rod.faces:
            f.smooth = True
        rod_mesh = bpy.data.meshes.new(f"Frame_Rear_TieRod_{tag}")
        if steel is not None:
            rod_mesh.materials.append(steel)
        bm_rod.to_mesh(rod_mesh)
        bm_rod.free()
        rod_obj = bpy.data.objects.new(f"Frame_Rear_TieRod_{tag}", rod_mesh)
        rod_obj.location = (rx, C.PANEL_Y1 + 0.056, 0.0)
        rod_obj.parent = root
        col.objects.link(rod_obj)
        parts.append(rod_obj)

    # 3. Dark EPDM rubber clamping gaskets isolating glass edges from steel jaws
    parts.append(_create_box("Rubber_Gasket_Top", C.GLASS_X0 - 0.003, C.GLASS_X1 + 0.003, y0 + 0.001, C.PANEL_Y1, pz, pz + 0.0045, rubber, col, root, 0.0010, 2))
    parts.append(_create_box("Rubber_Gasket_Bot", C.GLASS_X0 - 0.003, C.GLASS_X1 + 0.003, y0 + 0.001, C.PANEL_Y1, -pz - 0.0045, -pz, rubber, col, root, 0.0010, 2))
    parts.append(_create_box("Rubber_Gasket_Rear_F", C.GLASS_X0 - 0.002, 0.018, C.PANEL_Y1, C.PANEL_Y1 + 0.0052, -pz, pz, rubber, col, root, 0.0010, 2))
    parts.append(_create_box("Rubber_Gasket_Rear_B", 0.284, C.GLASS_X1 + 0.002, C.PANEL_Y1, C.PANEL_Y1 + 0.0052, -pz, pz, rubber, col, root, 0.0010, 2))
    for sign, tag in ((1.0, "Top"), (-1.0, "Bot")):
        za, zb = sign * (pz - 0.011), sign * (pz + 0.001)
        zlo, zhi = min(za, zb), max(za, zb)
        parts.append(_create_box(f"Rubber_Lip_{tag}_F", -0.0035, 0.0002, y0 + 0.001, C.PANEL_Y1, zlo, zhi, rubber, col, root, 0.0008, 2))
        parts.append(_create_box(f"Rubber_Lip_{tag}_R", C.GLASS_X1 - 0.0002, C.GLASS_X1 + 0.0035, y0 + 0.001, C.PANEL_Y1, zlo, zhi, rubber, col, root, 0.0008, 2))

    # 4. Machined hex bolts, CNC layer spacer fins & synchronized per-layer glowing jaw bars + real staged clamps
    bolts = _build_hex_bolts(col, root, steel)
    layer_markers = _build_layer_markers(col, root, mats)
    clamps = _import_clamps(col, root, steel)

    # 5. Recessed milled nameplate strip + physical 3D CNC branding on top & bottom rails (100% clear of layer bars!)
    parts.append(_create_box("Brand_Top_Plate", -0.012, 0.312, -0.0052, 0.0005, pz + 0.011, pz + 0.046, rubber, col, root, 0.0006, 2))
    brand_top = _build_engraved_text("Brand_Top_Engraving", C.FRAME_BRAND_TEXT, (C.FRAME_BRAND_POS[0], -0.0058, C.FRAME_BRAND_POS[2]), 0.0118, brand_mat, col, root)
    brand_bot = _build_engraved_text("Brand_Bot_Stamp", C.CLAMP_STAMP_TEXT, (C.CLAMP_STAMP_POS[0], -0.0022, C.CLAMP_STAMP_POS[2]), 0.0138, brand_mat, col, root)

    return {
        "root": root, "parts": parts, "bolts": bolts, "layer_markers": layer_markers,
        "clamps": clamps, "brand_top": brand_top, "brand_bot": brand_bot,
    }
