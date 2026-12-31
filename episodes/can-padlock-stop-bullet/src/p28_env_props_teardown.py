"""p28_env_props_teardown.py — S3-28 Animated Warehouse Doors, Zero-Z-Fight Hasp & 90deg Chains, Brass & Boron Locks (<= 340L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # noqa: E402
from studio_wave4_sets import (  # noqa: E402
    _add_box, _add_kelvin_light, _bm_finish, _make_env_pbr, build_shatter_debris_burst, build_wave4_room_shell,
)
from studio_wave4_shaders import build_aniso_metal_mat  # noqa: E402
from p28_cutaway_vfx import (  # noqa: E402
    add_cyl, add_tube_path, build_impact_crater_mesh, build_pancake_and_sparks, build_solid_cnc_cutaway,
    make_emit_mat, set_crisp_cnc_normals, u_shackle_pts,
)
from p28_qa4_fx import build_floor_brass_debris, make_brushed_boron_shackle_mat, make_gleaming_brass_key_mat  # noqa: E402


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))


def _add_stadium_link(bm: Any, center: Vector, tangent: Vector, normal: Vector, ls: float = 0.015, rb: float = 0.0095, wr: float = 0.0038, segs: int = 12, mi: int = 0) -> None:
    t = tangent.normalized(); n = (normal - t * normal.dot(t))
    n = n.normalized() if n.length > 1e-5 else (t.cross(Vector((0, 0, 1))) if abs(t.z) < 0.9 else t.cross(Vector((1, 0, 0)))).normalized()
    pts = [center + t * (sgn * 0.5 * ls) + t * (rb * math.cos(a0 + math.pi * j / 8.0)) + n * (rb * math.sin(a0 + math.pi * j / 8.0)) for sgn, a0 in ((1.0, -0.5 * math.pi), (-1.0, 0.5 * math.pi)) for j in range(9)]
    add_tube_path(bm, pts, wr, segs=segs, mi=mi, closed=True)


def _build_interlocking_chain(bm: Any, p_anchor: Vector, p_staple: Vector, sag: float = 0.024, pitch: float = 0.0252, mi: int = 0, offset: Vector | None = None) -> list[Vector]:
    n_s, off = 120, (offset or Vector((0.0, 0.0, 0.0)))
    raw = [p_anchor.lerp(p_staple, i / float(n_s)) - Vector((0.0, 0.0, sag * math.sin(math.pi * i / float(n_s)))) for i in range(n_s + 1)]
    arc = [0.0]
    for i in range(n_s): arc.append(arc[-1] + (raw[i + 1] - raw[i]).length)
    total_len = arc[-1]; n_links = max(4, int(round(total_len / pitch))); eff_pitch = total_len / float(n_links)
    centers: list[Vector] = []
    for k in range(n_links):
        sc = max(0.0, min(total_len, (k + 0.5) * eff_pitch))
        idx = next((i for i in range(n_s) if arc[i + 1] >= sc), n_s - 1)
        f = (sc - arc[idx]) / max(1e-6, arc[idx + 1] - arc[idx])
        c, tan = raw[idx].lerp(raw[idx + 1], f), (raw[min(n_s, idx + 1)] - raw[max(0, idx - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)); n0 = (up - tan * up.dot(tan)).normalized(); n1 = tan.cross(n0).normalized()
        _add_stadium_link(bm, c - off, tan, n0 if (k % 2 == 0) else n1, ls=0.015, rb=0.0095, wr=0.0038, segs=12, mi=mi)
        centers.append(c)
    return centers


def _build_warehouse_gate_set(scene: Any, env_col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    env = build_wave4_room_shell(
        scene, env_col, preset="industrial_workshop", room_bounds=C.ROOM_BOUNDS, bench_z=C.Z_BENCH,
        bench_rgb=(0.24, 0.18, 0.13), wall_rgb=(0.22, 0.24, 0.27), floor_rgb=(0.18, 0.19, 0.21),
        hdri_name="empty_workshop", hdri_str=0.72, key_kelvin=2800.0, rim_kelvin=6500.0,
        key_w=115.0, rim_w=68.0, key_pos=(-0.85, -0.82, 2.28), rim_pos=(1.55, -0.85, 2.12), target_pos=C.TARGET_POS,
    )
    for bk in ("bench_top", "bench_frame"):
        if env.get(bk) is not None: env[bk].location.y -= 1.32

    # Effective linear steel gate albedo (0.12, 0.14, 0.18) against metal_plate_02 mean ~ [0.33, 0.285, 0.241]
    m_gate = _make_env_pbr("Mat_P28_SteelGate", "metal_plate_02", (0.36, 0.49, 0.74), scale=1.15, rough_mult=0.92, diff_rough=0.70, weather=False, lift_tint=1.0, metallic=0.0)
    m_rail = _make_env_pbr("Mat_P28_SteelTrim", "metal_plate_02", (0.28, 0.34, 0.42), scale=1.40, rough_mult=0.88, weather=False, lift_tint=1.0, metallic=0.0)
    m_yellow = _make_env_pbr("Mat_P28_BollardYellow", "metal_plate_02", (0.36, 0.21, 0.015), scale=1.8, rough_mult=0.90, weather=False, lift_tint=1.0, metallic=0.0)
    m_bulb = make_emit_mat("Mat_P28_CageBulb", (1.0, 0.62, 0.24), 12.0)

    yg, z_st = C.Y_GATE, C.HASP_PIVOT_WORLD[2] + 0.003
    bm_g = bmesh.new()
    for ix in range(72):
        rx = -2.54 + ix * (5.08 / 71.0)
        if not (0.015 < rx < 1.285): _add_box(bm_g, (rx, yg + 0.012 + (0.009 if ix % 2 == 0 else -0.004), 1.40), (0.058, 0.016, 2.76), mi=0)
    for loc, sz, mi in (
        ((-1.30, yg + 0.024, 1.40), (2.60, 0.020, 2.82), 0), ((1.95, yg + 0.024, 1.40), (1.30, 0.020, 2.82), 0),
        ((-0.008, yg, 1.40), (0.012, 0.032, 2.78), 2), ((0.0, yg, 2.79), (5.20, 0.068, 0.085), 2),
        ((-1.30, yg - 0.002, 0.92), (2.60, 0.026, 0.055), 2), ((-1.30, yg - 0.002, 1.88), (2.60, 0.026, 0.055), 2),
        ((1.95, yg - 0.002, 0.92), (1.30, 0.026, 0.055), 2), ((1.95, yg - 0.002, 1.88), (1.30, 0.026, 0.055), 2),
        ((-1.36, yg + 0.006, 1.40), (0.12, 0.12, 2.80), 2), ((1.36, yg + 0.006, 1.40), (0.12, 0.12, 2.80), 2),
        ((-0.090, yg - 0.007, C.Z_LINE + 0.062), (0.110, 0.014, 0.096), 1), ((-0.34, yg - 0.007, C.Z_LINE + 0.105), (0.068, 0.014, 0.068), 1),
    ):
        _add_box(bm_g, loc, sz, mi=mi)
    add_cyl(bm_g, (-0.098, yg - 0.017, C.Z_LINE + 0.036), (-0.098, yg - 0.017, C.Z_LINE + 0.088), 0.007, 0.007, 16, mi=1)
    for bx in (-0.128, -0.054):
        for bz in (C.Z_LINE + 0.028, C.Z_LINE + 0.096): add_cyl(bm_g, (bx, yg - 0.014, bz), (bx, yg - 0.022, bz), 0.0068, 0.0065, 6, mi=1)
    for dx in (-0.020, 0.020):
        for dz in (-0.020, 0.020): add_cyl(bm_g, (-0.34 + dx, yg - 0.014, C.Z_LINE + 0.105 + dz), (-0.34 + dx, yg - 0.020, C.Z_LINE + 0.105 + dz), 0.0052, 0.0050, 6, mi=1)
    add_tube_path(bm_g, [Vector((-0.34, yg - 0.011 - 0.016 * math.sin(a), C.Z_LINE + 0.105 + 0.011 * math.cos(a))) for i in range(17) for a in (math.pi * i / 16.0,)], 0.0040, segs=16, mi=1, closed=False)
    bmesh.ops.bevel(bm_g, geom=[e for e in bm_g.edges if e.calc_length() > 0.05], offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    gate_ob = _bm_finish(env_col, "Env_P28_WarehouseGate", bm_g, [m_gate, mats["chain_steel"], m_rail], smooth=True); set_crisp_cnc_normals(gate_ob)

    # Animated Right Door Leaf + Bolted Plate + Zero-Z-Fight Bishop-Framed Eye-Staple!
    r_piv = Vector((1.30, yg, 0.0)); bm_r = bmesh.new()
    for ix in range(72):
        rx = -2.54 + ix * (5.08 / 71.0)
        if 0.015 < rx < 1.285: _add_box(bm_r, (rx - r_piv.x, 0.012 + (0.009 if ix % 2 == 0 else -0.004), 1.40), (0.058, 0.016, 2.76), mi=0)
    for loc, sz, mi in (
        ((0.65 - r_piv.x, 0.024, 1.40), (1.29, 0.020, 2.80), 0), ((0.008 - r_piv.x, 0.0, 1.40), (0.012, 0.032, 2.78), 2),
        ((0.65 - r_piv.x, -0.002, 0.92), (1.29, 0.026, 0.055), 2), ((0.65 - r_piv.x, -0.002, 1.88), (1.29, 0.026, 0.055), 2),
        ((0.044 - r_piv.x, -0.007, C.Z_LINE + 0.062), (0.105, 0.014, 0.096), 1), ((0.34 - r_piv.x, -0.007, C.Z_LINE + 0.105), (0.068, 0.014, 0.068), 1),
    ):
        _add_box(bm_r, loc, sz, mi=mi)
    for bx in (0.028, 0.072):
        for bz in (C.Z_LINE + 0.028, C.Z_LINE + 0.096): add_cyl(bm_r, (bx - r_piv.x, -0.014, bz), (bx - r_piv.x, -0.022, bz), 0.0068, 0.0065, 6, mi=1)
    for dx in (-0.020, 0.020):
        for dz in (-0.020, 0.020): add_cyl(bm_r, (0.34 + dx - r_piv.x, -0.014, C.Z_LINE + 0.105 + dz), (0.34 + dx - r_piv.x, -0.020, C.Z_LINE + 0.105 + dz), 0.0052, 0.0050, 6, mi=1)
    add_tube_path(bm_r, [Vector((0.34 - r_piv.x, -0.011 - 0.016 * math.sin(a), C.Z_LINE + 0.105 + 0.011 * math.cos(a))) for i in range(17) for a in (math.pi * i / 16.0,)], 0.0040, segs=16, mi=1, closed=False)
    st_pts = [Vector((-r_piv.x, -0.012, z_st + 0.0135))] + [Vector((-r_piv.x, 0.002 - yg - 0.0165 * math.sin(a), z_st + 0.0135 * math.cos(a))) for i in range(25) for a in (math.pi * i / 24.0,)] + [Vector((-r_piv.x, -0.012, z_st - 0.0135))]
    add_tube_path(bm_r, st_pts, 0.0040, segs=24, mi=1, closed=False)
    bmesh.ops.bevel(bm_r, geom=[e for e in bm_r.edges if e.calc_length() > 0.05], offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    r_door = _bm_finish(env_col, "Env_P28_RightDoorLeaf", bm_r, [m_gate, mats["chain_steel"], m_rail], smooth=True, loc=r_piv)
    r_door.rotation_mode = "XYZ"; set_crisp_cnc_normals(r_door)

    # Slotted Hinged Steel Hasp Strap (open rectangular slot >=2.2mm clear of eye-staple -> ZERO Z-fighting!)
    h_piv = Vector((-0.098, yg - 0.017, C.Z_LINE + 0.062)); bm_h = bmesh.new()
    for loc, sz in (((0.044, 0.0, 0.0), (0.088, 0.007, 0.046)), ((0.108, 0.0, +0.0215), (0.044, 0.007, 0.0055)), ((0.108, 0.0, -0.0215), (0.044, 0.007, 0.0055)), ((0.130, 0.0, 0.0), (0.012, 0.007, 0.048))):
        _add_box(bm_h, loc, sz, mi=0)
    bmesh.ops.bevel(bm_h, geom=[e for e in bm_h.edges if e.calc_length() > 0.006], offset=0.0008, segments=2, affect="EDGES", clamp_overlap=True)
    hasp_ob = _bm_finish(env_col, "Env_P28_HaspStrap", bm_h, [mats["chain_steel"]], smooth=True, loc=h_piv)
    hasp_ob.rotation_mode = "XYZ"; set_crisp_cnc_normals(hasp_ob)

    chain_centers, chains_ob = [], []
    for side, nm, par in ((-1.0, "Env_P28_ChainLeft", None), (1.0, "Env_P28_ChainRight", r_door)):
        anc = Vector((side * 0.34 - side * 0.008, yg - 0.022, C.Z_LINE + 0.105)); bm_c = bmesh.new()
        chain_centers.append(_build_interlocking_chain(bm_c, anc, Vector((side * 0.008, 0.018, z_st)), sag=0.024, pitch=0.0252, mi=0, offset=anc))
        cob = _bm_finish(env_col, nm, bm_c, [mats["chain_steel"]], smooth=True, loc=((anc - r_piv) if par is not None else anc))
        if par is not None: cob.parent = par
        cob.rotation_mode = "XYZ"; chains_ob.append((side, cob))

    kfs_door = sorted(set(range(188, 278, 4)) | set(range(366, 392, 3)) | set(range(748, 933, 6)) | set(range(1070, 1117, 4)) | {1, 188, 274, 367, 388, 410, 749, 1071, C.TOTAL_FRAMES})
    for fr in kfs_door:
        _kf(r_door, fr, rotation_euler=Euler((0.0, 0.0, math.radians(C.door_open_deg_at(fr))), "XYZ"))
        _kf(hasp_ob, fr, rotation_euler=Euler((0.0, 0.0, math.radians(C.hasp_open_deg_at(fr))), "XYZ"))
        for side, cob in chains_ob: _kf(cob, fr, rotation_euler=Euler((0.0, math.radians(C.chain_drop_deg_at(fr, side)), 0.0), "XYZ"))
    SA.set_fcurve_interp([r_door, hasp_ob] + [c for _, c in chains_ob], "BEZIER", handle_type="AUTO_CLAMPED")

    env["warehouse_gate"], env["right_door_leaf"], env["hasp_strap"] = gate_ob, r_door, hasp_ob
    env["chains"], env["chain_link_centers"] = [c for _, c in chains_ob], chain_centers

    for hk in ("baseboards", "crown_molding"):
        if env.get(hk) is not None: env[hk].hide_render = env[hk].hide_viewport = True

    door_fill = _add_kelvin_light(env_col, "L_P28_DoorLowFill", "AREA", (-0.15, -1.18, 0.78), (0.0, -0.04, 0.42), energy=62.0, kelvin=5600.0, sx=2.20, sy=1.35, spread_deg=102.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    for fr, en in ((1, 56.0), (274, 56.0), (275, 88.0), (367, 88.0), (368, 56.0), (1116, 56.0), (1117, 0.0), (C.TOTAL_FRAMES, 0.0)): _kf(door_fill.data, fr, energy=en)
    SA.set_fcurve_interp(door_fill.data, "CONSTANT", data_paths=("energy",)); env["lights"]["door_low_fill"] = door_fill

    bm_b = bmesh.new()
    add_cyl(bm_b, (-1.28, -0.22, 0.000), (-1.28, -0.22, 0.018), 0.115, 0.110, 32, mi=1)
    add_cyl(bm_b, (-1.28, -0.22, 0.018), (-1.28, -0.22, 0.88), 0.062, 0.062, 32, mi=0)
    add_cyl(bm_b, (-1.28, -0.22, 0.88), (-1.28, -0.22, 0.92), 0.062, 0.018, 32, mi=0)
    env["bollard"] = _bm_finish(env_col, "Env_P28_SafetyBollard", bm_b, [m_yellow, mats["boron"]], smooth=True)

    ll_lw = bpy.data.collections.get("LL_P28_LeftWallOnly") or bpy.data.collections.new("LL_P28_LeftWallOnly")
    for ob in (env.get("walls"), env.get("floor"), env.get("ceiling"), env.get("bollard"), gate_ob):
        if ob is not None and ob.name not in ll_lw.objects: ll_lw.objects.link(ob)
    lw_back = _add_kelvin_light(env_col, "L_P28_LeftWallBacklight", "AREA", (-0.42, -0.78, 1.82), (-2.60, -0.32, 1.24), energy=95.0, kelvin=4200.0, sx=2.80, sy=1.80, spread_deg=116.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    if hasattr(lw_back, "light_linking"): lw_back.light_linking.receiver_collection = ll_lw
    for fr, en in ((1, 52.0), (5, 130.0), (13, 95.0), (537, 95.0), (538, 52.0), (543, 110.0), (576, 165.0), (615, 115.0), (1116, 115.0), (1117, 0.0), (C.TOTAL_FRAMES, 0.0)): _kf(lw_back.data, fr, energy=en)
    SA.set_fcurve_interp(lw_back.data, "CONSTANT", data_paths=("energy",)); env["lights"]["left_wall_backlight"] = lw_back

    bm_l = bmesh.new(); px, py, pz = -0.58, -0.36, 2.42
    add_cyl(bm_l, (px, py, pz + 0.06), (px, py, 3.00), 0.007, 0.007, 16, mi=0)
    add_cyl(bm_l, (px, py, pz), (px, py, pz + 0.06), 0.155, 0.036, 28, mi=0)
    for k in range(6):
        a = math.tau * k / 6.0
        add_tube_path(bm_l, [Vector((px + r * math.cos(a), py + r * math.sin(a), pz - dz)) for r, dz in ((0.065, 0.0), (0.072, 0.065), (0.048, 0.118), (0.0, 0.125))], 0.0022, segs=8, mi=0)
    env["pendant"] = _bm_finish(env_col, "Env_P28_CagePendant", bm_l, [mats["boron"]], smooth=True)
    bm_blb = bmesh.new(); bmesh.ops.create_uvsphere(bm_blb, u_segments=20, v_segments=14, radius=0.032)
    blb = _bm_finish(env_col, "Env_P28_CageBulb", bm_blb, [m_bulb], smooth=True, loc=(px, py, pz - 0.050))
    blb.visible_shadow = False; env["pendant_bulb"] = blb
    return env


def _build_cheap_brass_lock(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    root = bpy.data.objects.new("P28_BrassLock_Root", None); root.location = Vector((0.0, 0.0, C.Z_LINE)); col.objects.link(root)
    bw, bd, bh = C.BRASS_DIMS; hw = 0.5 * bw

    bm_i = bmesh.new(); _add_box(bm_i, (0.0, 0.0, 0.0), (bw, bd, bh), mi=0)
    add_cyl(bm_i, (0.0, 0.0, -0.5 * bh - 0.0005), (0.0, 0.0, -0.5 * bh + 0.003), 0.0056, 0.0056, 28, mi=2)
    for sx in (-0.017, 0.017):
        for sz in (-0.012, 0.012): add_cyl(bm_i, (sx, -0.5 * bd - 0.0004, sz), (sx, 0.5 * bd + 0.0004, sz), 0.0018, 0.0018, 16, mi=1)
    bmesh.ops.bevel(bm_i, geom=[e for e in bm_i.edges if e.calc_length() > 0.005], offset=0.0014, segments=3, affect="EDGES", clamp_overlap=True)
    intact = _bm_finish(col, "P28_BrassIntactBody", bm_i, [mats["brass"], mats["shackle"], mats["brass_dark"]], smooth=True)
    intact.parent = root; set_crisp_cnc_normals(intact)
    SA.keyframe_visibility(intact, [(1, 111), (392, 410)], total_frames=C.STACK_DROP_FRAME)

    halves: list[Any] = []
    for side, tag in ((-1.0, "L"), (1.0, "R")):
        bm = bmesh.new(); ny, nz = 6, 7; grid = []
        for iz in range(nz):
            fz = (iz / float(nz - 1)) - 0.5; zp = fz * bh; row = []
            for iy in range(ny):
                fy = (iy / float(ny - 1)) - 0.5; yp = fy * bd
                jag = 0.0028 * math.sin(fz * 8.4 + fy * 3.1) + 0.0018 * math.cos(fy * 9.2 - fz * 5.3)
                hole = 0.0042 * max(0.0, 1.0 - math.hypot(yp / 0.0085, zp / 0.0085))
                xi = max(-0.006, min(0.006, jag)) + side * hole
                row.append((bm.verts.new((xi, yp, zp)), bm.verts.new((side * hw, yp, zp))))
            grid.append(row)
        for iz in range(nz - 1):
            for iy in range(ny - 1):
                a, b, c, d = grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy]
                f_in = bm.faces.new((a[0], b[0], c[0], d[0]) if side > 0 else (a[0], d[0], c[0], b[0])); f_in.material_index = 4
                f_out = bm.faces.new((a[1], d[1], c[1], b[1]) if side > 0 else (a[1], b[1], c[1], d[1])); f_out.material_index = 0
        for iz in range(nz - 1):
            for iy, rev in ((0, side < 0), (ny - 1, side > 0)):
                p0, p1 = grid[iz][iy], grid[iz + 1][iy]
                bm.faces.new((p0[0], p0[1], p1[1], p1[0]) if rev else (p0[0], p1[0], p1[1], p0[1])).material_index = 0
        for iy in range(ny - 1):
            for iz, rev in ((0, side > 0), (nz - 1, side < 0)):
                p0, p1 = grid[iz][iy], grid[iz][iy + 1]
                bm.faces.new((p0[0], p0[1], p1[1], p1[0]) if rev else (p0[0], p1[0], p1[1], p0[1])).material_index = 0
        add_cyl(bm, (side * 0.0038, 0.0, -0.5 * bh + 0.003), (side * 0.0038, 0.0, 0.005), 0.0044, 0.0044, 20, mi=2)
        for pi in range(4):
            zp = -0.012 + pi * 0.0048
            add_cyl(bm, (side * 0.0012, -0.002, zp), (side * 0.0052, 0.003, zp), 0.0012, 0.0012, 12, mi=3)
            add_cyl(bm, (side * 0.0008, 0.003, zp), (side * 0.0034, 0.007, zp + 0.0012), 0.0009, 0.0009, 10, mi=1)
        _add_box(bm, (side * 0.0050, 0.0, 0.012), (0.0065, 0.008, 0.0055), mi=1)
        ob = _bm_finish(col, f"P28_BrassHalf_{tag}", bm, [mats["brass"], mats["shackle"], mats["brass_dark"], mats["bronze"], mats["key_brass"]], smooth=False)
        ob.parent = root; ob.rotation_mode = "XYZ"; halves.append(ob)

    bm_s = bmesh.new()
    add_tube_path(bm_s, u_shackle_pts(0.026, 0.034, 0.0130, 0.5 * bh - 0.004, n_arc=36), 0.0035, segs=32, mi=0)
    shk = _bm_finish(col, "P28_BrassShackle", bm_s, [mats["shackle"]], smooth=True); shk.parent = root; shk.rotation_mode = "XYZ"

    kfs = sorted(set(range(112, 396, 3)) | {1, 111, 112, 120, 136, 188, 240, 274, 275, 320, 367, 368, 375, 384, 391, 392, 410})
    for fr in kfs:
        for side, ob in ((-1.0, halves[0]), (1.0, halves[1])):
            pos, rot = C.brass_half_kinematics(side, fr); _kf(ob, fr, location=Vector(pos), rotation_euler=Euler(rot, "XYZ"))
        sp, sr = C.brass_shackle_kinematics(fr); _kf(shk, fr, location=Vector(sp), rotation_euler=Euler(sr, "XYZ"))
    SA.set_fcurve_interp(halves + [shk], "BEZIER", handle_type="AUTO_CLAMPED")
    for ob in halves: SA.keyframe_visibility(ob, [(112, 391)], total_frames=C.STACK_DROP_FRAME)
    SA.keyframe_visibility(shk, [(1, 410)], total_frames=C.STACK_DROP_FRAME)

    shards = build_shatter_debris_burst(col, "P28_BrassShard", (0.0, -0.008, C.Z_LINE), 24, mat=mats["brass"], f_impact=C.EV["brass_lock_hit"], f_end=367, vel_dir=(0.0, 0.35, 0.25), spread=1.05, size_range=(0.0035, 0.0125), seed=2801)
    return {"root": root, "intact": intact, "halves": halves, "shackle": shk, "shards": shards, "floor_bits": build_floor_brass_debris(col, C, mats)}


def build_boron_padlock_mesh(col: Any, name: str, C: Any, mats: dict[str, Any], parent: Any, body_z_off: float = 0.0, shackle_pivot_heel: bool = False) -> tuple[Any, Any]:
    bw, bd, bh = C.BORON_DIMS; hx, hy, hz = 0.5 * bw, 0.5 * bd, 0.5 * bh; bm = bmesh.new(); n_pl = 10; ph = bh / float(n_pl)
    # 10-plate stacked laminated steel armor (exact visual match to P28_CutawayLaminatedPlates across f=575->576!)
    for i in range(n_pl):
        zp = body_z_off - hz + (i + 0.5) * ph
        _add_box(bm, (0.0, 0.0, zp), (bw, bd, ph - 0.00050), mi=0)
    _add_box(bm, (0.0, 0.0, body_z_off), (bw - 0.0024, bd - 0.0024, bh - 0.0012), mi=2)
    # Outboard shackle shrouds (x in [24.0..32.4]mm -> +1.5mm clear of shackle legs at 22.5mm & clear of chain!)
    for sx in (-0.0282, 0.0282):
        _add_box(bm, (sx, 0.0, body_z_off + hz + 0.0055), (0.0084, bd - 0.0032, 0.0110), mi=0)
        for ry in (-0.0095, 0.0095): add_cyl(bm, (sx * 0.90, ry, body_z_off - hz - 0.0004), (sx * 0.90, ry, body_z_off + hz + 0.0004), 0.0024, 0.0024, 20, mi=2)
    add_cyl(bm, (0.0, 0.0, body_z_off - hz - 0.0006), (0.0, 0.0, body_z_off - hz + 0.003), 0.0070, 0.0070, 32, mi=1)
    _add_box(bm, (0.0, 0.0, body_z_off - hz - 0.0009), (0.0020, 0.0076, 0.0012), mi=3)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_length() > 0.0030], offset=0.00055, segments=2, affect="EDGES", clamp_overlap=True)
    body = _bm_finish(col, name, bm, [mats["boron"], mats["brass"], mats["cut"], mats["keyslot"]], smooth=True)
    body.parent = parent; set_crisp_cnc_normals(body)

    span_x = 0.034; hx_s = 0.5 * span_x; bm_s = bmesh.new()
    raw_pts = u_shackle_pts(span_x, 0.029, 0.0170, body_z_off + hz - 0.008, n_arc=48, toe_z_off=(0.013 if shackle_pivot_heel else 0.0))
    piv_off = Vector((-hx_s, 0.0, body_z_off)) if shackle_pivot_heel else Vector((0.0, 0.0, 0.0))
    add_tube_path(bm_s, [p - piv_off for p in raw_pts], 0.0055, segs=64, mi=0)
    shk = _bm_finish(col, f"{name}_Shackle", bm_s, [mats["shackle"]], smooth=True, loc=piv_off)
    shk.parent = parent; shk.rotation_mode = "XYZ"
    return body, shk


def build_p28_env_props_teardown(scene: Any, env_col: Any, prop_col: Any, C: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    mats = {
        "brass": build_aniso_metal_mat("Mat_P28_CheapBrass", (0.64, 0.43, 0.11), rough=0.20, aniso=0.58),
        "brass_dark": build_aniso_metal_mat("Mat_P28_BrassBible", (0.36, 0.24, 0.065), rough=0.32, aniso=0.48),
        "boron": build_aniso_metal_mat("Mat_P28_BoronBlack", (0.095, 0.106, 0.122), rough=0.26, aniso=0.52),
        "chain_steel": build_aniso_metal_mat("Mat_P28_ChainSteel", (0.28, 0.30, 0.34), rough=0.30, aniso=0.45),
        "keyslot": build_aniso_metal_mat("Mat_P28_KeySlotDark", (0.012, 0.012, 0.014), rough=0.62, aniso=0.10),
        "shackle": make_brushed_boron_shackle_mat("Mat_P28_BoronShackle", (0.24, 0.26, 0.30), metallic=0.95, roughness=0.22),
        "key_brass": make_gleaming_brass_key_mat("Mat_P28_GleamingBrassKey"),
        "cut": make_brushed_boron_shackle_mat("Mat_P28_MachinedCut", (0.44, 0.47, 0.52), metallic=0.92, roughness=0.26),
        "steel_core": make_brushed_boron_shackle_mat("Mat_P28_CutawaySteelCore", (0.32, 0.34, 0.37), metallic=0.92, roughness=0.34),
        "bronze": build_aniso_metal_mat("Mat_P28_SpringBronze", (0.62, 0.34, 0.10), rough=0.22, aniso=0.50),
        "copper": build_aniso_metal_mat("Mat_P28_CopperPancake", (0.88, 0.48, 0.18), rough=0.16, aniso=0.48),
        "lead": build_aniso_metal_mat("Mat_P28_LeadCore", (0.16, 0.16, 0.18), rough=0.38, aniso=0.22),
    }
    env = _build_warehouse_gate_set(scene, env_col, C, mats)
    brass = _build_cheap_brass_lock(prop_col, C, mats)

    piv_z = C.HASP_PIVOT_WORLD[2]; body_off_z = C.Z_LINE - piv_z
    bg_root = bpy.data.objects.new("P28_BoronGate_Root", None)
    bg_root.location = Vector((0.0, 0.0, piv_z)); bg_root.rotation_mode = "XYZ"; prop_col.objects.link(bg_root)
    bg_body, bg_shk = build_boron_padlock_mesh(prop_col, "P28_BoronGateBody", C, mats, bg_root, body_z_off=body_off_z)
    bg_crater = build_impact_crater_mesh(prop_col, "P28_GateImpactCrater", mats, bg_root, y_face=-0.5 * C.BORON_DIMS[1]); bg_crater.location = Vector((0.0, 0.0, body_off_z))
    for fr in sorted(set(range(411, 514, 4)) | {411, 422, 506, 537, 933, 1072, 1116}):
        cl = C.boron_clamp_at(fr); _kf(bg_shk, fr, location=Vector((0.0, 0.0, 0.017 * (1.0 - cl))), rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ"))
    for fr in sorted(set(range(1070, 1117, 2)) | {411, 933, 1071, 1072, 1080, 1116}):
        rx, ry, rz = C.boron_recoil_angles_deg(fr); _kf(bg_root, fr, rotation_euler=Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ"))
        sc_c = max(0.01, C.smoothstep(1072.0, 1080.0, float(fr))); _kf(bg_crater, fr, scale=Vector((sc_c, sc_c, sc_c)))
    SA.set_fcurve_interp([bg_shk, bg_root, bg_crater], "BEZIER", handle_type="AUTO_CLAMPED")
    for ob in (bg_body, bg_shk): SA.keyframe_visibility(ob, [(411, 575), (933, 1116)], total_frames=C.STACK_DROP_FRAME)
    SA.keyframe_visibility(bg_crater, [(1072, 1116)], total_frames=C.STACK_DROP_FRAME)

    bh_root = bpy.data.objects.new("P28_BoronHeld_Root", None)
    bh_root.location = Vector(C.PADLOCK_HELD_POS); bh_root.rotation_mode = "XYZ"
    bh_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.PADLOCK_HELD_ROT_DEG), "XYZ"); prop_col.objects.link(bh_root)
    bh_body, bh_shk = build_boron_padlock_mesh(prop_col, "P28_BoronHeldBody", C, mats, bh_root, body_z_off=0.0, shackle_pivot_heel=True)
    bh_crater = build_impact_crater_mesh(prop_col, "P28_HeldImpactCrater", mats, bh_root, y_face=-0.5 * C.BORON_DIMS[1])

    bm_k = bmesh.new(); hz, ks = 0.5 * C.BORON_DIMS[2], 1.35
    _add_box(bm_k, (0.0, 0.0, -hz - 0.008 * ks), (0.0026 * ks, 0.0068 * ks, 0.017 * ks), mi=0)
    _add_box(bm_k, (0.0, 0.0, -hz - 0.0155 * ks), (0.0052 * ks, 0.0098 * ks, 0.0036 * ks), mi=0)
    _add_box(bm_k, (0.0, 0.0, -hz - 0.0285 * ks), (0.0240 * ks, 0.0038 * ks, 0.0225 * ks), mi=0)
    add_cyl(bm_k, (0.0, -0.0026 * ks, -hz - 0.0340 * ks), (0.0, 0.0026 * ks, -hz - 0.0340 * ks), 0.0036 * ks, 0.0036 * ks, 20, mi=1)
    bmesh.ops.bevel(bm_k, geom=[e for e in bm_k.edges if e.calc_length() > 0.002], offset=0.0009, segments=2, affect="EDGES", clamp_overlap=True)
    key_ob = _bm_finish(prop_col, "P28_BrassKey", bm_k, [mats["key_brass"], mats["brass_dark"]], smooth=True)
    key_ob.parent = bh_root; key_ob.rotation_mode = "XYZ"; set_crisp_cnc_normals(key_ob)

    for fr in sorted({1117, 1140, 1146, 1157, 1168, 1172, 1178, 1184, 1190, 1200, 1241, 1246, C.TOTAL_FRAMES}):
        kt, ul, us = C.smoothstep(1146.0, 1168.0, float(fr)), C.smoothstep(1172.0, 1182.0, float(fr)), C.smoothstep(1174.0, 1190.0, float(fr))
        _kf(key_ob, fr, rotation_euler=Euler((0.0, 0.0, math.radians(-35.0 + 90.0 * kt)), "XYZ"))
        _kf(bh_shk, fr, location=Vector((-0.017, 0.0, 0.023 * ul)), rotation_euler=Euler((0.0, 0.0, math.radians(62.0 * us)), "XYZ"))
    SA.set_fcurve_interp([key_ob, bh_shk], "BEZIER", handle_type="AUTO_CLAMPED")
    for ob in (bh_body, bh_shk, bh_crater, key_ob): SA.keyframe_visibility(ob, [(1117, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    return env, {
        "mats": mats, "brass": brass, "boron_gate_root": bg_root, "boron_held_root": bh_root,
        "boron_held_body": bh_body, "boron_held_shackle": bh_shk, "boron_held_key": key_ob,
        "cutaway": build_solid_cnc_cutaway(prop_col, C, mats), **build_pancake_and_sparks(prop_col, C, mats),
    }
