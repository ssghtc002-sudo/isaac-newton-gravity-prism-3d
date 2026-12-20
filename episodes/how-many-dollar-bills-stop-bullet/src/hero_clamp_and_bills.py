"""hero_clamp_and_bills.py — Steel Clamp, Live 100..700 Scale, GOYAL S MO, Right-Reading $1 Brick & $100 Straps & Charred Entry Crater (<= 305 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dollars_contract as C  # noqa: E402
import hero_cutaway_bills as HCB  # noqa: E402
import studio_animation as SA  # noqa: E402


def finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def add_box(bm: bmesh.types.BMesh, ctr: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + ctr[0], v.co.y * dims[1] + ctr[1], v.co.z * dims[2] + ctr[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def add_cyl(bm: bmesh.types.BMesh, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 24, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def uv_box_bill_brick(bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat_front: int, mat_edge: int) -> None:
    """Create UV-mapped $1 brick with strictly LEFT-TO-RIGHT front face (`1.0 - U` on `-X`) & outward normals."""
    uv_layer = bm.loops.layers.uv.verify()
    pts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    vs = [bm.verts.new(p) for p in pts]
    u0, u1 = (x0 - C.STACK_X0) / C.STACK_LEN_X, (x1 - C.STACK_X0) / C.STACK_LEN_X
    vy0, vy1 = (y0 + C.BILL_HALF_W) / C.BILL_W_Y, (y1 + C.BILL_HALF_W) / C.BILL_W_Y
    vz0, vz1 = (z0 + C.BILL_HALF_H) / C.BILL_H_Z, (z1 + C.BILL_HALF_H) / C.BILL_H_Z

    face_specs = (
        ((vs[0], vs[4], vs[7], vs[3]), mat_front, ((1.0 - vy0, vz0), (1.0 - vy0, vz1), (1.0 - vy1, vz1), (1.0 - vy1, vz0))),
        ((vs[1], vs[2], vs[6], vs[5]), mat_front, ((vy0, vz0), (vy1, vz0), (vy1, vz1), (vy0, vz1))),
        ((vs[0], vs[1], vs[5], vs[4]), mat_edge,  ((u0, vz0), (u1, vz0), (u1, vz1), (u0, vz1))),
        ((vs[3], vs[7], vs[6], vs[2]), mat_edge,  ((u0, vz0), (u0, vz1), (u1, vz1), (u1, vz0))),
        ((vs[4], vs[5], vs[6], vs[7]), mat_edge,  ((u0, vy0), (u1, vy0), (u1, vy1), (u0, vy1))),
        ((vs[0], vs[3], vs[2], vs[1]), mat_edge,  ((u0, vy0), (u0, vy1), (u1, vy1), (u1, vy0))),
    )
    for f_vs, mi, uvs in face_specs:
        f = bm.faces.new(f_vs)
        f.material_index, f.smooth = mi, False
        for lp, uv in zip(f.loops, uvs):
            lp[uv_layer].uv = uv


def _add_uv_quad_box(
    bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mat_idx: int, axis_run: str = "Z",
) -> None:
    """Thin UV-mapped strap panel with 100% RIGHT-HANDED positive `(dP/dU x dP/dV) . N > 0` UVs on EVERY face (ZERO mirrored $100!)."""
    uv_l = bm.loops.layers.uv.verify()
    pts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    vs = [bm.verts.new(p) for p in pts]
    w_x = max(1e-4, x1 - x0)
    u_z = max(0.25, (z1 - z0) / (4.0 * w_x))
    u_y = max(0.25, (y1 - y0) / (4.0 * w_x))

    # Kraft-paper neutral edge UVs for 1.5mm cut rim faces (still strictly right-handed!)
    edge_my = ((0.02, 0.52), (0.02, 0.48), (0.06, 0.48), (0.06, 0.52))
    edge_py = ((0.02, 0.48), (0.06, 0.48), (0.06, 0.52), (0.02, 0.52))
    edge_pz = ((0.02, 0.52), (0.02, 0.48), (0.06, 0.48), (0.06, 0.52))
    edge_mz = ((0.06, 0.52), (0.02, 0.52), (0.02, 0.48), (0.06, 0.48))
    edge_mx = ((0.06, 0.48), (0.06, 0.52), (0.02, 0.52), (0.02, 0.48))
    edge_px = ((0.02, 0.48), (0.06, 0.48), (0.06, 0.52), (0.02, 0.52))

    if axis_run == "Z":
        # Vertical -Y face (N=(0,-1,0)): dP/dU=+Z, dP/dV=-X -> (+Z)x(-X)=(0,-1,0)=+N (RIGHT-READING!)
        uv_my = ((0.0, 1.0), (0.0, 0.0), (u_z, 0.0), (u_z, 1.0))
        # Vertical +Y face (N=(0,+1,0)): dP/dU=+Z, dP/dV=+X -> (+Z)x(+X)=(0,+1,0)=+N (RIGHT-READING!)
        uv_py = ((0.0, 0.0), (u_z, 0.0), (u_z, 1.0), (0.0, 1.0))
        uv_pz, uv_mz = edge_pz, edge_mz
    else:
        # Horizontal +Z face (N=(0,0,+1)): dP/dU=+Y, dP/dV=-X -> (+Y)x(-X)=(0,0,+1)=+N (RIGHT-READING!)
        uv_pz = ((0.0, 1.0), (0.0, 0.0), (u_y, 0.0), (u_y, 1.0))
        # Horizontal -Z face (N=(0,0,-1)): dP/dU=-Y, dP/dV=-X -> (-Y)x(-X)=(0,0,-1)=+N (RIGHT-READING!)
        uv_mz = ((u_y, 1.0), (0.0, 1.0), (0.0, 0.0), (u_y, 0.0))
        uv_my, uv_py = edge_my, edge_py

    specs = (
        ((vs[0], vs[1], vs[5], vs[4]), uv_my),
        ((vs[3], vs[7], vs[6], vs[2]), uv_py),
        ((vs[4], vs[5], vs[6], vs[7]), uv_pz),
        ((vs[0], vs[3], vs[2], vs[1]), uv_mz),
        ((vs[0], vs[4], vs[7], vs[3]), edge_mx),
        ((vs[1], vs[2], vs[6], vs[5]), edge_px),
    )
    for f_vs, uvs in specs:
        f = bm.faces.new(f_vs)
        f.material_index, f.smooth = mat_idx, False
        for lp, uv in zip(f.loops, uvs):
            lp[uv_l].uv = uv


def add_printed_currency_straps(bm: bmesh.types.BMesh, y0: float, y1: float, mat_idx: int, cutaway: bool = False) -> None:
    """Wrap right-reading ABA `$100` straps around every 100-bill bundle; cutaway shows ONLY razor-thin 1.5mm top/bottom rim."""
    sw = 0.025
    th = 0.0015
    z0, z1 = -C.BILL_HALF_H, C.BILL_HALF_H
    for s_i in range(C.N_STRAPS):
        sx = C.STACK_X0 + (s_i + 0.5) * (C.STACK_LEN_X / C.N_STRAPS)
        xa, xb = sx - 0.5 * sw, sx + 0.5 * sw
        # Top, bottom & rear (+Y) bands hugging the stack (on cutaway, flush cleanly at y0=Y_CUT with ZERO vertical patch!)
        y_front = y0 if cutaway else (y0 - th)
        _add_uv_quad_box(bm, xa, xb, y_front, y1 + th, z1, z1 + th, mat_idx, axis_run="Y")
        _add_uv_quad_box(bm, xa, xb, y_front, y1 + th, z0 - th, z0, mat_idx, axis_run="Y")
        _add_uv_quad_box(bm, xa, xb, y1, y1 + th, z0 - th, z1 + th, mat_idx, axis_run="Z")
        if not cutaway:
            _add_uv_quad_box(bm, xa, xb, y0 - th, y0, z0 - th, z1 + th, mat_idx, axis_run="Z")


def _build_compression_clamp(col: Any, mats: dict[str, Any], clamp_root: Any) -> dict[str, Any]:
    """Heavy brushed-steel ballistic clamp, bolted `GOYAL S MO` stencil & live-progress neutral 100..700 steel scale."""
    bm = bmesh.new()
    cx, lx = C.STACK_CX, C.CLAMP_X1 - C.CLAMP_X0
    wy = 2.0 * C.CLAMP_Y_HALF

    add_box(bm, (cx, 0.0, -0.1100), (lx, wy, 0.0900), bev=0.0040, segs=3, mat_idx=0)
    add_box(bm, (cx, 0.0,  0.0815), (lx, wy, 0.0330), bev=0.0035, segs=3, mat_idx=0)
    add_box(bm, (cx, -C.CLAMP_Y_HALF - 0.0008, -0.0775), (C.STACK_LEN_X + 0.022, 0.0028, 0.0190), bev=0.0005, segs=2, mat_idx=2)

    for b_num in range(50, 701, 100):
        tx = C.scale_mark_x(b_num)
        add_box(bm, (tx, -C.CLAMP_Y_HALF - 0.0022, -0.0705 - 0.0021), (0.0009, 0.0010, 0.0042), 0.0, 1, 3)

    for rx in (C.CLAMP_X0 + 0.012, C.CLAMP_X1 - 0.012):
        for ry in (-C.CLAMP_Y_HALF + 0.014, C.CLAMP_Y_HALF - 0.014):
            add_cyl(bm, (rx, ry, C.CLAMP_Z_BOT + 0.010), (rx, ry, C.CLAMP_Z_TOP + 0.022), 0.0072, 0.0072, 18, 1)
            add_cyl(bm, (rx, ry, C.CLAMP_Z_TOP), (rx, ry, C.CLAMP_Z_TOP + 0.013), 0.0135, 0.0135, 6, 1)
            add_cyl(bm, (rx, ry, C.CLAMP_Z_TOP - 0.001), (rx, ry, C.CLAMP_Z_TOP + 0.002), 0.0155, 0.0155, 20, 0)

    for sx in (0.095, 0.255):
        add_cyl(bm, (sx, 0.0, C.CLAMP_Z_TOP), (sx, 0.0, C.CLAMP_Z_TOP + 0.016), 0.028, 0.024, 28, 1)
        add_cyl(bm, (sx, 0.0, C.CLAMP_Z_TOP + 0.014), (sx, 0.0, C.CLAMP_WHEEL_TOP_Z - 0.012), 0.0125, 0.0125, 24, 1)
        add_cyl(bm, (sx, 0.0, C.CLAMP_WHEEL_TOP_Z - 0.016), (sx, 0.0, C.CLAMP_WHEEL_TOP_Z), 0.044, 0.044, 32, 0)
        add_cyl(bm, (sx, 0.0, C.CLAMP_WHEEL_TOP_Z - 0.018), (sx, 0.0, C.CLAMP_WHEEL_TOP_Z + 0.002), 0.016, 0.014, 20, 1)

    bx, by, bz = C.BRAND_POS
    add_box(bm, (bx, by + 0.0022, bz), (2.0 * C.BRAND_PLATE_HALF_X, 0.0055, 2.0 * C.BRAND_PLATE_HALF_Z), bev=0.0012, segs=2, mat_idx=4)
    for mx in (-0.085, 0.085):
        add_cyl(bm, (bx + mx, by - 0.0018, bz), (bx + mx, by + 0.0030, bz), 0.0034, 0.0034, 6, 0)

    clamp_obj = finish_mesh(
        "Hero_SteelClamp", bm,
        [mats["clamp_steel"], mats["clamp_gunmetal"], mats["scale_rail"], mats["scale_etch"], mats["brand_plate"]],
        col, clamp_root,
    )

    scale_nums: list[bpy.types.Object] = []
    for b_num in range(100, 701, 100):
        tx = C.scale_mark_x(b_num)
        m_mark = mats[f"scale_{b_num}"]
        bm_tk = bmesh.new()
        add_box(bm_tk, (tx, -C.CLAMP_Y_HALF - 0.0022, -0.0705 - 0.0036), (0.0016, 0.0011, 0.0072), 0.0, 1, 0)
        finish_mesh(f"Hero_ScaleTick_{b_num}", bm_tk, [m_mark], col, clamp_root)

        fc = bpy.data.curves.new(f"ScaleNum_{b_num}", type="FONT")
        fc.body, fc.align_x, fc.align_y = str(b_num), "CENTER", "CENTER"
        fc.size, fc.extrude, fc.bevel_depth = 0.0080, 0.00038, 0.00008
        n_obj = bpy.data.objects.new(f"Hero_ScaleEtch_{b_num}", fc)
        n_obj.location = Vector((tx, -C.CLAMP_Y_HALF - 0.0026, -0.0825))
        n_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ")
        n_obj.data.materials.append(m_mark)
        n_obj.parent = clamp_root
        col.objects.link(n_obj)
        scale_nums.append(n_obj)

    fb = bpy.data.curves.new("Brand_Stencil_Curve", type="FONT")
    fb.body, fb.align_x, fb.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fb.size, fb.extrude, fb.bevel_depth = 0.0182, 0.0014, 0.00028
    fb.space_character, fb.space_word = 1.04, 1.50
    brand_obj = bpy.data.objects.new("Hero_Brand_Stencil", fb)
    brand_obj.location = Vector((bx, by - 0.0014, bz))
    brand_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ")
    brand_obj.data.materials.append(mats["brand_stencil"])
    brand_obj.parent = clamp_root
    col.objects.link(brand_obj)
    return {"clamp": clamp_obj, "brand": brand_obj, "scale_nums": scale_nums}


def _build_entry_crater_and_scorch(col: Any, mats: dict[str, Any], bills_root: Any, cutaway: bool) -> list[bpy.types.Object]:
    """Outward-flared charred jagged torn petals + crisp dark gunpowder/friction charcoal-brown scorch rim on Bill #1."""
    rng = random.Random(8404 if cutaway else 8403)
    bm_p = bmesh.new()
    uv_l = bm_p.loops.layers.uv.verify()
    n_pet = 16
    for k in range(n_pet):
        a0 = (2.0 * math.pi * k) / n_pet
        a1 = (2.0 * math.pi * (k + 0.86)) / n_pet
        am = 0.5 * (a0 + a1)
        if cutaway and math.cos(am) < -0.22:
            continue
        r_base = 0.0108
        r_tip = rng.uniform(0.0175, 0.0255)
        flare_x = -rng.uniform(0.0065, 0.0140)
        v0 = bm_p.verts.new((-0.0005, r_base * math.cos(a0), r_base * math.sin(a0)))
        v1 = bm_p.verts.new((-0.0005, r_base * math.cos(a1), r_base * math.sin(a1)))
        v2 = bm_p.verts.new((flare_x * 0.62, r_tip * 0.82 * math.cos(a1), r_tip * 0.82 * math.sin(a1)))
        v3 = bm_p.verts.new((flare_x, r_tip * math.cos(am + rng.uniform(-0.10, 0.10)), r_tip * math.sin(am + rng.uniform(-0.10, 0.10))))
        v4 = bm_p.verts.new((flare_x * 0.62, r_tip * 0.82 * math.cos(a0), r_tip * 0.82 * math.sin(a0)))
        f = bm_p.faces.new((v0, v1, v2, v3, v4))
        # Mostly dark charred torn inner paper (cavity_fray) alternating with dark inked bill scraps
        f.material_index = 1 if (k % 3 != 0) else 0
        u0, vv0 = 0.42 + 0.14 * math.cos(am), 0.42 + 0.14 * math.sin(am)
        for lp, uv in zip(f.loops, ((u0, vv0), (u0 + 0.06, vv0), (u0 + 0.06, vv0 + 0.06), (u0 + 0.03, vv0 + 0.09), (u0, vv0 + 0.06))):
            lp[uv_l].uv = uv
    tag = "Cut" if cutaway else "Full"
    m_fray = mats["cavity_fray"] if cutaway else mats["entry_crater_fray"]
    crater = finish_mesh(f"Hero_Front_EntryCrater_{tag}", bm_p, [mats["confetti_shred"], m_fray], col, bills_root)

    bm_s = bmesh.new()
    y_lo = C.Y_CUT if cutaway else -0.031
    vs_s = [
        bm_s.verts.new((-0.0004, y_lo, -0.031)),
        bm_s.verts.new((-0.0004, y_lo,  0.031)),
        bm_s.verts.new((-0.0004, 0.031,  0.031)),
        bm_s.verts.new((-0.0004, 0.031, -0.031)),
    ]
    bm_s.faces.new(vs_s)
    scorch = finish_mesh(f"Hero_Front_EntryScorch_{tag}", bm_s, [mats["entry_scorch"]], col, bills_root)
    scorch.visible_shadow = False

    win = [(C.EV["cutaway_open"], C.TOTAL_FRAMES)] if cutaway else [(C.EV["front_impact"], C.EV["cutaway_open"] - 1)]
    SA.keyframe_visibility(crater, win, total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(scorch, win, total_frames=C.TOTAL_FRAMES)
    return [crater, scorch]


def _build_intact_bill_brick(col: Any, mats: dict[str, Any], bills_root: Any) -> list[bpy.types.Object]:
    """Intact 700-bill brick (`f=1..258`) with left-to-right `$1` face, right-reading `$100` straps & charred entry crater."""
    bm = bmesh.new()
    uv_box_bill_brick(bm, C.STACK_X0, C.STACK_X1, -C.BILL_HALF_W, C.BILL_HALF_W, -C.BILL_HALF_H, C.BILL_HALF_H, 0, 1)
    add_printed_currency_straps(bm, -C.BILL_HALF_W, C.BILL_HALF_W, 2, cutaway=False)
    intact = finish_mesh("Hero_BillBrick_Intact", bm, [mats["bill_front"], mats["bill_edge"], mats["bill_strap"]], col, bills_root)
    SA.keyframe_visibility(intact, [(1, C.EV["cutaway_open"] - 1)], total_frames=C.TOTAL_FRAMES)
    return [intact, *_build_entry_crater_and_scorch(col, mats, bills_root, cutaway=False)]


def build_hero_clamp_and_bills(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble heavy steel clamp, live 100..700 scale, `GOYAL S MO`, intact brick & progressive cutaway brick."""
    clamp_info = _build_compression_clamp(col, mats, local_roots["clamp"])
    intact_objs = _build_intact_bill_brick(col, mats, local_roots["bills"])
    cut_entry = _build_entry_crater_and_scorch(col, mats, local_roots["bills"], cutaway=True)
    cutaway_info = HCB.build_progressive_cutaway_bills(col, mats, local_roots["bills"])
    cutaway_info["cut_entry"] = cut_entry
    return {"clamp": clamp_info, "intact": intact_objs, "cutaway": cutaway_info}
