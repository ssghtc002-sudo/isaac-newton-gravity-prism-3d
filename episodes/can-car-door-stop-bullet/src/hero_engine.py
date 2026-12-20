"""hero_engine.py — Oily Cast-Iron V8 Block, Shaved Gouge, Solid Crossmember Catch Rail & Stamped X-Brace Hood (<= 290 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import hero_v8_detail as V8D  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_bm(
    name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), crisp_deg: float | None = 30.0,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    if crisp_deg is not None:
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(crisp_deg)
    return obj


def _add_box(bm: Any, loc: tuple[float, float, float], dim: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=dim, verts=res["verts"])
    if any(abs(a) > 1e-6 for a in rot):
        m = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=m, verts=res["verts"])
    bmesh.ops.translate(bm, vec=loc, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _add_cyl(
    bm: Any, loc: tuple[float, float, float], r1: float, r2: float, depth: float,
    segs: int = 28, axis: str = "Z", rot_extra: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0,
) -> None:
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=res["verts"])
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=res["verts"])
    if any(abs(a) > 1e-6 for a in rot_extra):
        m = Matrix.Rotation(rot_extra[2], 3, "Z") @ Matrix.Rotation(rot_extra[1], 3, "Y") @ Matrix.Rotation(rot_extra[0], 3, "X")
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=m, verts=res["verts"])
    bmesh.ops.translate(bm, vec=loc, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (len(f.verts) == 4)


def _build_recessed_impact_crater(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Tight realistic ~20mm concave bare-iron/copper impact crater + dark carbon scorch halo (`dia <= 23mm`)."""
    bm, n_seg = bmesh.new(), 36
    gx, gy, gz = C.ENGINE_HIT_X, C.ENGINE_HIT_Y, C.ENGINE_HIT_Z
    # Inner concave crater r=0..9.2mm (18.4mm dia), peened lip r=9.6mm, subtle carbon scorch halo out to r=11.0mm (22.0mm dia)
    prof = (
        (0.0004,  0.0032), (0.0032,  0.0028), (0.0062,  0.0014), (0.0084, -0.0004),
        (0.0094, -0.0011), (0.0100, -0.0006), (0.0106, -0.0003), (0.0110,  0.0001),
    )
    rings: list[list[Any]] = []
    for ir, (rad, dx) in enumerate(prof):
        row = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            jag = 1.0 + (0.045 * math.sin(5.0 * ang + 0.4) + 0.030 * math.cos(9.0 * ang - 0.8)) * (ir / 7.0)
            row.append(bm.verts.new(Vector((gx + dx, gy + math.cos(ang) * rad * jag, gz + math.sin(ang) * rad * jag))))
        rings.append(row)
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = (0 if ir < 5 else 1), True
    gouge = _finish_bm("Hero_V8_Impact_Gouge", bm, (mats["v8_gouge"], mats["door_scorch"]), col, parent, crisp_deg=44.0)
    for fi in (1, C.EV["engine_impact"] - 1, C.EV["engine_impact"], C.TOTAL_FRAMES):
        vis = fi >= C.EV["engine_impact"]
        gouge.hide_render = gouge.hide_viewport = not vis
        gouge.keyframe_insert("hide_render", frame=fi)
        gouge.keyframe_insert("hide_viewport", frame=fi)
    SA.set_fcurve_interp(gouge, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    return gouge


def _build_v8_cast_iron_block(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build detailed oily sand-cast iron 90-deg V8 block with casting ribs, freeze-plug rings, boss & oil pan bolts."""
    cx, cy, cz = C.ENGINE_BAY_X, 0.09, 0.94
    bm = bmesh.new()
    _add_box(bm, (cx + 0.04, cy, cz - 0.095), (0.42, 0.42, 0.155), mat_idx=0)
    for side in (-1.0, 1.0):
        ang = side * math.radians(42.0)
        bx, bz = cx + 0.04 + side * 0.120, cz + 0.032
        _add_box(bm, (bx, cy, bz), (0.175, 0.44, 0.215), (0.0, ang, 0.0), 0)
        for iy in range(4):
            py = cy - 0.145 + iy * 0.096
            _add_cyl(bm, (bx + side * 0.038, py, bz + 0.008), 0.046, 0.046, 0.165, 28, "Z", (0.0, ang, 0.0), 0)
            # Raised cast-iron freeze-plug boss ring + recessed brass core plug
            _add_cyl(bm, (bx + side * 0.092, py, bz - 0.024), 0.026, 0.025, 0.016, 24, "X", mat_idx=0)
            _add_cyl(bm, (bx + side * 0.098, py, bz - 0.024), 0.020, 0.019, 0.014, 24, "X", mat_idx=1)
            _add_box(bm, (bx + side * 0.088, py + 0.048, bz - 0.010), (0.022, 0.014, 0.155), mat_idx=0)
        for rz in (-0.064, -0.022, 0.022, 0.064):
            _add_box(bm, (bx + side * 0.090, cy, bz + rz), (0.018, 0.43, 0.013), mat_idx=0)
        _add_box(bm, (cx + 0.04 + side * 0.215, cy, cz - 0.125), (0.055, 0.095, 0.048), mat_idx=0)

    # Flush cast-iron left-flank impact boss pad whose outer face sits EXACTLY at X = ENGINE_HIT_X (2.040)!
    _add_box(bm, (C.ENGINE_HIT_X + 0.048, C.ENGINE_HIT_Y + 0.015, C.ENGINE_HIT_Z - 0.004), (0.096, 0.210, 0.126), mat_idx=0)
    for dy_b in (-0.078, 0.092):
        for dz_b in (-0.042, 0.042):
            _add_cyl(bm, (C.ENGINE_HIT_X - 0.002, C.ENGINE_HIT_Y + dy_b, C.ENGINE_HIT_Z + dz_b), 0.0058, 0.0058, 0.009, 6, "X", mat_idx=2)

    # Deep-sump ribbed steel oil pan + perimeter flange hex bolts + timing cover ribs
    _add_box(bm, (cx + 0.04, cy, cz - 0.195), (0.34, 0.40, 0.056), mat_idx=0)
    _add_box(bm, (cx + 0.04, cy + 0.06, cz - 0.232), (0.30, 0.22, 0.046), mat_idx=0)
    for iy in range(7):
        py = cy - 0.18 + iy * 0.060
        for side in (-1.0, 1.0):
            _add_cyl(bm, (cx + 0.04 + side * 0.175, py, cz - 0.170), 0.0055, 0.0055, 0.012, 6, "Z", mat_idx=2)
    _add_box(bm, (cx + 0.04, cy - 0.222, cz - 0.015), (0.30, 0.044, 0.31), mat_idx=0)
    for rz_t in (-0.09, -0.02, 0.05):
        _add_box(bm, (cx + 0.04, cy - 0.244, cz + rz_t), (0.26, 0.012, 0.012), mat_idx=0)
    for bx_o in (-0.125, 0.125):
        for bz_o in (-0.12, -0.04, 0.04, 0.11):
            _add_cyl(bm, (cx + 0.04 + bx_o, cy - 0.246, cz - 0.015 + bz_o), 0.0048, 0.0048, 0.008, 6, "Y", mat_idx=2)
    _add_cyl(bm, (cx + 0.04, cy + 0.255, cz - 0.055), 0.185, 0.168, 0.078, 32, "Y", mat_idx=0)

    block_obj = _finish_bm("Hero_V8_Cast_Iron_Block", bm, (mats["v8_cast_iron"], mats["v8_brass"], mats["v8_aluminum"]), col, parent, crisp_deg=30.0)
    bev = block_obj.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.0032, 2
    gouge = _build_recessed_impact_crater(col, mats, parent)
    return {"block": block_obj, "gouge": gouge}


def _build_stamped_inner_hood(cx: float, col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Sculpt realistic stamped crimson automotive inner hood X-bracing frame, weatherstrip seal & recessed pad."""
    # mat 0 = door_paint_hood (crimson outer & stamped inner frame), 1 = hood_liner (recessed center pad),
    # 2 = door_rubber (weatherstrip seal), 3 = door_primer_dark (recessed X-brace channels), 4 = v8_aluminum (striker latch)
    bm = bmesh.new()
    # Outer crimson hood skin + raised power-dome bulge
    _add_box(bm, (0.0, -0.44, 0.016), (1.02, 0.88, 0.012), mat_idx=0)
    _add_box(bm, (0.0, -0.42, 0.026), (0.38, 0.76, 0.014), mat_idx=0)
    # Recessed dark matte acoustic fiberglass bay inset inside inner hood frame
    _add_box(bm, (0.0, -0.44, 0.004), (0.94, 0.80, 0.008), mat_idx=1)
    # Stamped perimeter reinforcement box rails (all 4 sides framing the inner hood cleanly!)
    _add_box(bm, (0.0, -0.045, -0.008), (1.00, 0.082, 0.022), mat_idx=0)
    _add_box(bm, (0.0, -0.835, -0.008), (1.00, 0.082, 0.022), mat_idx=0)
    _add_box(bm, (-0.465, -0.440, -0.008), (0.082, 0.86, 0.022), mat_idx=0)
    _add_box(bm, ( 0.465, -0.440, -0.008), (0.082, 0.86, 0.022), mat_idx=0)
    # Stamped inner X-bracing diagonal structural ribs + center longitudinal spine (authentic automotive hood skeleton!)
    _add_box(bm, (0.0, -0.440, -0.012), (0.072, 0.96, 0.020), (0.0, 0.0,  math.radians(48.0)), mat_idx=3)
    _add_box(bm, (0.0, -0.440, -0.012), (0.072, 0.96, 0.020), (0.0, 0.0, -math.radians(48.0)), mat_idx=3)
    _add_box(bm, (0.0, -0.440, -0.010), (0.86, 0.058, 0.018), mat_idx=3)
    _add_box(bm, (0.0, -0.440, -0.013), (0.14, 0.14, 0.022), mat_idx=3)
    # Matte-black perimeter rubber weatherstrip cowl seal along rear & side edges
    _add_box(bm, (0.0, -0.012, -0.016), (0.98, 0.018, 0.016), mat_idx=2)
    _add_box(bm, (-0.496, -0.440, -0.014), (0.014, 0.85, 0.014), mat_idx=2)
    _add_box(bm, ( 0.496, -0.440, -0.014), (0.014, 0.85, 0.014), mat_idx=2)
    # Central steel hood-latch striker loop at leading edge
    _add_box(bm, (0.0, -0.828, -0.026), (0.048, 0.014, 0.024), mat_idx=4)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0032, segments=2, affect="EDGES")
    hood_obj = _finish_bm(
        "Hero_Car_Open_Hood", bm,
        (mats["door_paint_hood"], mats["hood_liner"], mats["door_rubber"], mats["door_primer_dark"], mats["v8_aluminum"]),
        col, parent, (cx + 0.04, 0.52, 1.54), crisp_deg=32.0,
    )
    hood_obj.rotation_euler = (math.radians(-54.0), 0.0, 0.0)

    bm_cl = bmesh.new()
    for rx, ry in ((-0.26, -0.22), (0.26, -0.22), (-0.26, -0.66), (0.26, -0.66), (0.0, -0.22), (0.0, -0.66)):
        _add_cyl(bm_cl, (rx, ry, -0.004), 0.010, 0.008, 0.006, 16, "Z", mat_idx=0)
    clips_obj = _finish_bm("Hero_Hood_Liner_Clips", bm_cl, (mats["hood_clip"],), col, hood_obj, crisp_deg=30.0)
    return {"hood": hood_obj, "hood_clips": clips_obj}


def _build_stand_hood_and_branding(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build welded steel engine stand with single solid flanged crossmember catch rail, stamped hood & brand plate."""
    cx = C.ENGINE_BAY_X
    x_l, x_r = cx - 0.380, cx + 0.460
    span_x, mid_x = (x_r - x_l) - 0.072, 0.5 * (x_l + x_r)
    bm_ch = bmesh.new()
    _add_box(bm_ch, (mid_x, 0.08, 0.020), (1.08, 1.06, 0.040), mat_idx=0)
    for lx in (x_l, x_r):
        for ly in (-0.340, 0.480):
            _add_box(bm_ch, (lx, ly, 0.350), (0.070, 0.070, 0.620), mat_idx=0)
            _add_box(bm_ch, (lx, ly, 0.048), (0.115, 0.115, 0.016), mat_idx=0)
    _add_box(bm_ch, (x_l, 0.070, 0.692), (0.072, 0.900, 0.064), mat_idx=0)
    _add_box(bm_ch, (x_r, 0.070, 0.692), (0.072, 0.900, 0.064), mat_idx=0)
    for cy_b in (-0.320, 0.090, 0.460):
        _add_box(bm_ch, (mid_x, cy_b, 0.692), (span_x, 0.072, 0.064), mat_idx=0)
    for side in (-1.0, 1.0):
        mx = cx + 0.04 + side * 0.215
        _add_box(bm_ch, (mx, 0.090, 0.768), (0.062, 0.088, 0.088), mat_idx=0)
        _add_cyl(bm_ch, (mx, 0.090, 0.818), 0.008, 0.008, 0.014, 6, "Z", mat_idx=1)

    # Single continuous solid flanged steel engine-bay crossmember catch rail integrated cleanly into front stand!
    ty, tz = C.COIN_REST_POS[1], C.ENGINE_TRAY_Z
    # Top flanged rail deck (top face strictly at ENGINE_TRAY_Z = 0.852) + recessed lower web & bolted front uprights
    _add_box(bm_ch, (mid_x, ty, tz - 0.008), (x_r - x_l + 0.072, 0.112, 0.016), mat_idx=0)
    _add_box(bm_ch, (mid_x, ty, tz - 0.028), (x_r - x_l + 0.056, 0.076, 0.026), mat_idx=0)
    _add_box(bm_ch, (mid_x, ty - 0.052, tz - 0.022), (x_r - x_l + 0.072, 0.012, 0.036), mat_idx=0)
    for lx in (x_l, x_r):
        # Twin gusseted steel side arms welding the front crossmember cleanly into both front stand columns
        _add_box(bm_ch, (lx, -0.420, 0.754), (0.056, 0.196, 0.048), (math.radians(-38.0), 0.0, 0.0), mat_idx=0)
        _add_box(bm_ch, (lx, -0.340, 0.768), (0.066, 0.066, 0.100), mat_idx=0)
        _add_cyl(bm_ch, (lx, ty, tz + 0.002), 0.0065, 0.0065, 0.008, 6, "Z", mat_idx=1)

    _add_box(bm_ch, (mid_x, 0.525, 1.132), (0.980, 0.048, 0.816), mat_idx=0)
    _add_box(bm_ch, (x_r + 0.020, 0.080, 0.960), (0.044, 0.880, 0.480), mat_idx=0)
    bmesh.ops.bevel(bm_ch, geom=list(bm_ch.edges), offset=0.0025, segments=2, affect="EDGES")
    chassis_obj = _finish_bm("Hero_Engine_Bay_Chassis", bm_ch, (mats["test_rig_steel"], mats["v8_aluminum"]), col, parent, crisp_deg=30.0)

    hood_parts = _build_stamped_inner_hood(cx, col, mats, parent)

    bm_pr = bmesh.new()
    _add_cyl(bm_pr, (x_r, 0.14, 1.56), 0.007, 0.007, 0.82, 16, "Z", (math.radians(24.0), 0.0, 0.0), 0)
    prop_rod = _finish_bm("Hero_Hood_Prop_Rod", bm_pr, (mats["v8_aluminum"],), col, parent, crisp_deg=30.0)

    bx, by, bz = C.ENGINE_BRAND_POS
    bm_p = bmesh.new()
    _add_box(bm_p, (0.0, 0.0, 0.0), (0.44, 0.014, 0.102), mat_idx=0)
    for dx in (-0.195, 0.195):
        for dz in (-0.034, 0.034):
            _add_cyl(bm_p, (dx, -0.008, dz), 0.0055, 0.0055, 0.008, 6, "Y", mat_idx=1)
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.002, segments=2, affect="EDGES")
    plate_obj = _finish_bm("Hero_Engine_Brand_Plate", bm_p, (mats["brand_plate"], mats["v8_aluminum"]), col, parent, (bx, by, bz), crisp_deg=30.0)

    txt_d = bpy.data.curves.new("Hero_Engine_Brand_Text", type="FONT")
    txt_d.body, txt_d.align_x, txt_d.align_y, txt_d.size, txt_d.extrude = C.ENGINE_BRAND_TEXT, "CENTER", "CENTER", 0.052, 0.0022
    txt_d.materials.append(mats["brand_text"])
    txt_o = bpy.data.objects.new("Hero_Engine_Brand_Text", txt_d)
    txt_o.location, txt_o.rotation_euler, txt_o.parent = (bx, by - 0.010, bz), (0.5 * math.pi, 0.0, 0.0), parent
    col.objects.link(txt_o)
    return {"chassis": chassis_obj, "hood": hood_parts["hood"], "hood_clips": hood_parts["hood_clips"], "prop_rod": prop_rod, "brand_plate": plate_obj, "brand_text": txt_o}


def build_hero_engine(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Station 2 Open-Hood Engine Bay, Oily Cast-Iron V8, Bare-Steel Gouge, Crossmember Rail & Stamped Hood."""
    e_root = roots["engine"]
    core = _build_v8_cast_iron_block(col, mats, e_root)
    top = V8D.build_v8_machined_top_end(C.ENGINE_BAY_X, 0.09, 0.94, col, mats, e_root)
    bay = _build_stand_hood_and_branding(col, mats, e_root)
    print("[HeroEngine] V6 Oily Cast-Iron V8, 30-Station Headers, Finned Covers, Crossmember Rail & X-Brace Hood built.", flush=True)
    return {"core": core, "top": top, "bay": bay}
