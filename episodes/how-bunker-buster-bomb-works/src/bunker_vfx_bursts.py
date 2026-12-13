"""bunker_vfx_bursts.py — Shrapnel, Crater/Mid-Pen Shatter, Cascading Rubble, Wall Shock Arcs & Hinge Debris (<= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _set_mat_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...], interp: str = "BEZIER") -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node is None:
        return
    sock = node.outputs[0]
    for f, val in keys:
        sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(f))
    SA.set_fcurve_interp(mat.node_tree, interp=interp)


def _animate_ballistic_chunk(obj: Any, p0: Vector, vel: Vector, f0: int, f1: int, rot_rate: tuple[float, float, float], z_floor: float) -> None:
    """Keyframe ballistic concrete/rebar fragment with gravity & spin strictly over `[f0, f1]`."""
    steps = (0.0, 0.25, 0.50, 0.75, 1.0)
    dur_s = max(0.05, (f1 - f0) / float(C.FPS))
    for u in steps:
        fi = int(round(f0 + (f1 - f0) * u))
        t = dur_s * u
        pos = Vector((p0.x + vel.x * t, p0.y + vel.y * t, max(z_floor, p0.z + vel.z * t - 4.905 * t * t)))
        obj.location = pos
        obj.rotation_euler = Euler((rot_rate[0] * t, rot_rate[1] * t, rot_rate[2] * t), "XYZ")
        obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(obj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)


def build_mk82_shrapnel_and_crater_chunks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1A flying dark shrapnel & sparks (f=148) + Beat 2A jagged angular concrete crater-rim chunks (f=520)."""
    f_exp, f_imp = int(C.EV["normal_roof_explode"]), int(C.EV["concrete_impact"])
    rng = random.Random(23148)
    shrapnel: list[Any] = []
    cx, cz = C.NORMAL_BOMB_X, C.ROOF_SLAB_TOP_Z + 0.14
    for i in range(20):
        is_spark = i >= 12
        bm = bmesh.new()
        if is_spark:
            ln = rng.uniform(0.14, 0.34)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.008, radius2=0.002, depth=ln)
            mat_s = mats["rebar_shear_sparks"]
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.045, 0.105))
            for v in bm.verts:
                v.co.x *= rng.uniform(0.7, 1.8); v.co.y *= rng.uniform(0.35, 0.75); v.co.z *= rng.uniform(0.45, 1.2)
            mat_s = mats["charred_rubble"] if (i % 2 == 0) else mats["gbu_tail_steel"]
        obj = _link_bm(f"VFX_MK82_{'Spark' if is_spark else 'Shrapnel'}_{i:02d}", bm, mat_s, col, smooth=is_spark)
        ang = rng.uniform(-math.pi, math.pi)
        spd = rng.uniform(4.2, 9.5) if is_spark else rng.uniform(2.8, 7.2)
        p0 = Vector((cx + rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), cz + rng.uniform(0.02, 0.25)))
        vel = Vector((math.cos(ang) * spd, math.sin(ang) * spd * 0.55, rng.uniform(4.5, 9.8)))
        _animate_ballistic_chunk(obj, p0, vel, f_exp + (i % 3), 210, (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-12, 12)), C.ROOF_SLAB_TOP_Z + 0.04)
        shrapnel.append(obj)

    # Low jagged angular dark concrete chunks ringing the GBU-28 roof impact crater (strictly |X|>=0.26, Y>=0.08)
    crater_chunks: list[Any] = []
    for i in range(14):
        side = -1.0 if (i % 2 == 0) else 1.0
        bm_k = bmesh.new()
        bmesh.ops.create_icosphere(bm_k, subdivisions=1, radius=rng.uniform(0.055, 0.125))
        for v in bm_k.verts:
            v.co.x *= rng.uniform(0.85, 1.55); v.co.y *= rng.uniform(0.70, 1.25); v.co.z *= rng.uniform(0.42, 0.85)
        k_mat = mats["charred_rubble"] if (i % 3 == 0) else mats["cracked_concrete"]
        ck = _link_bm(f"VFX_RoofCrater_Chunk_{i:02d}", bm_k, k_mat, col, smooth=False)
        px = side * rng.uniform(0.28, 0.92) + rng.uniform(-0.08, 0.08)
        py = rng.uniform(0.10, 0.62)
        p0 = Vector((side * rng.uniform(0.25, 0.40), py * 0.6, C.ROOF_SLAB_TOP_Z + 0.06))
        if i < 6:
            # Ejecta blasting outward at f=455..560 (mid-air at f=520)
            vel = Vector((side * rng.uniform(1.0, 2.8), rng.uniform(0.15, 0.95), rng.uniform(2.0, 4.4)))
            _animate_ballistic_chunk(ck, p0, vel, f_imp + 35 + (i % 5) * 4, 648, (rng.uniform(-9, 9), rng.uniform(-11, 11), rng.uniform(-8, 8)), C.ROOF_SLAB_TOP_Z + 0.05)
        else:
            # Jagged settled rim collar chunks framing roof breach
            ck.location = Vector((px, py, C.ROOF_SLAB_TOP_Z + rng.uniform(0.03, 0.09)))
            ck.rotation_euler = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0.0, 6.28)), "XYZ")
            SA.keyframe_visibility(ck, ((f_imp + 4, 648),), total_frames=C.TOTAL_FRAMES)
        crater_chunks.append(ck)
    return {"mk82_shrapnel": shrapnel, "crater_chunks": crater_chunks}


def build_penetration_bursts(col: Any, gbu_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Molten nose friction trails + active f=520 MidPen burst + cascading room rubble across Floors 1-3."""
    f_imp, f_reb = int(C.EV["concrete_impact"]), int(C.EV["rebar_snap_crunch"])
    contact_windows = ((f_imp, 916), (1315, 1330), (1373, 1389))

    rng = random.Random(23455)
    bm_tr = bmesh.new()
    for i in range(16):
        ang = math.radians(10.0 + (160.0 * i / 15.0) + rng.uniform(-4.0, 4.0))
        r_b = rng.uniform(0.065, 0.145)
        r_t = r_b + rng.uniform(0.038, 0.062)
        z0 = rng.uniform(0.04, 0.22)
        length = rng.uniform(0.32, 0.62)
        p0 = Vector((r_b * math.cos(ang), r_b * math.sin(ang) - 0.01, z0))
        p1 = Vector((min(0.205, r_t) * math.cos(ang), min(0.205, r_t) * math.sin(ang) - 0.01, z0 + length))
        d = p1 - p0
        res = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=7, radius1=rng.uniform(0.005, 0.010), radius2=0.0018, depth=d.length)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        mid = 0.5 * (p0 + p1)
        for v in res["verts"]:
            v.co = (rot @ v.co) + mid
    trails = _link_bm("VFX_Molten_Nose_Trails", bm_tr, mats["molten_friction_trail"], col, parent=gbu_root, smooth=True)
    for w0, w1 in contact_windows:
        for fi in range(w0, w1 + 1, 5):
            ph = ((fi - w0) % 15) / 15.0
            trails.scale = (0.94 + 0.12 * ph, 0.94 + 0.12 * ph, 0.88 + 0.28 * ph)
            trails.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(trails, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(trails, contact_windows, total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["molten_friction_trail"], "Trail_Strength", (
        (1, 0.0), (f_imp, 18.0), (520, 24.0), (f_reb, 26.0), (916, 15.0), (1315, 22.0), (1330, 12.0), (1373, 24.0), (1390, 0.0),
    ))

    # Active f=495..565 MidPen burst around nose (f=520!) + cascading rubble at f=960, 1360, 1605
    burst_specs = (
        ("Roof", f_imp, f_imp + 68, 0.10, -0.10, 1.0, 10),
        ("MidPen", 495, 565, -0.82, -2.40, 0.55, 16),
        ("Rebar", f_reb, f_reb + 64, -1.75, -5.80, -0.35, 10),
        ("BedrockBreak", 912, 1020, -6.15, C.FLOOR1_AIR_Z[1] + 0.10, -0.65, 14),
        ("Floor1", 1312, 1420, -10.12, C.FLOOR2_AIR_Z[1] + 0.10, -0.70, 14),
        ("Floor2", 1373, 1648, -14.12, C.VAULT_FLOOR_Z + 0.12, -0.65, 14),
    )
    chunks: list[Any] = []
    for tag, f0, f1, z_org, z_flr, vz_bias, cnt in burst_specs:
        for i in range(cnt):
            side = -1.0 if (i % 2 == 0) else 1.0
            is_rebar = i >= (cnt - 3)
            bm_c = bmesh.new()
            if is_rebar:
                bmesh.ops.create_cone(bm_c, cap_ends=True, segments=6, radius1=0.016, radius2=0.013, depth=rng.uniform(0.16, 0.30))
                mat_c = mats["rebar_shear_sparks"] if (i == cnt - 1 and tag in ("MidPen", "Rebar")) else mats["rebar_steel"]
            else:
                bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=rng.uniform(0.055, 0.145))
                for v in bm_c.verts:
                    v.co.x *= rng.uniform(0.80, 1.60); v.co.y *= rng.uniform(0.65, 1.15); v.co.z *= rng.uniform(0.50, 1.15)
                mat_c = mats["charred_rubble"] if (i % 3 == 0) else mats["cracked_concrete"]
            obj = _link_bm(f"VFX_Pen_{tag}_{'Rebar' if is_rebar else 'Chunk'}_{i:02d}", bm_c, mat_c, col, smooth=is_rebar)
            p0 = Vector((side * rng.uniform(0.24, 0.44), rng.uniform(-0.14, 0.32), z_org + rng.uniform(-0.22, 0.22)))
            vx_s = rng.uniform(1.1, 3.6) if tag == "MidPen" else rng.uniform(0.9, 3.2)
            vel = Vector((side * vx_s, rng.uniform(-0.18, 0.65), vz_bias * rng.uniform(1.6, 4.2)))
            rot_r = (rng.uniform(-9.0, 9.0), rng.uniform(-11.0, 11.0), rng.uniform(-8.0, 8.0))
            stagger = (i % 6) * (3 if tag == "MidPen" else 4)
            _animate_ballistic_chunk(obj, p0, vel, f0 + stagger, f1, rot_r, z_flr)
            chunks.append(obj)
    return {"molten_trails": trails, "pen_chunks": chunks}


def build_hinge_fracture_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Jagged dark charred fracture chunks erupting from collapsing slab outer hinges (X=+-5.35m) & center V-seams."""
    rng = random.Random(231850)
    hinge_specs = (
        (-5.25, -13.60, 1768, +1.0), (5.25, -13.60, 1770, -1.0), (0.0, -13.75, 1772, 0.0),
        (-5.25, -9.60, 1796, +1.0), (5.25, -9.60, 1798, -1.0), (0.0, -9.75, 1800, 0.0),
    )
    out: list[Any] = []
    for hi, (hx, hz, f0, dir_x) in enumerate(hinge_specs):
        for k in range(4):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.14, 0.28))
            for v in bm.verts:
                v.co.x *= rng.uniform(0.85, 1.55); v.co.y *= rng.uniform(0.65, 1.15); v.co.z *= rng.uniform(0.55, 1.05)
            obj = _link_bm(f"VFX_HingeFracture_{hi}_{k}", bm, mats["charred_rubble"], col, smooth=False)
            p0 = Vector((hx + rng.uniform(-0.35, 0.35), rng.uniform(0.25, 1.35), hz + rng.uniform(-0.35, 0.20)))
            vx = (dir_x * rng.uniform(0.6, 2.2)) if dir_x != 0.0 else rng.uniform(-1.6, 1.6)
            vel = Vector((vx, rng.uniform(-0.15, 0.45), rng.uniform(-1.8, 0.6)))
            _animate_ballistic_chunk(obj, p0, vel, f0 + k * 8, C.TOTAL_FRAMES, (rng.uniform(-7, 7), rng.uniform(-9, 9), rng.uniform(-6, 6)), C.VAULT_FLOOR_Z + 0.25)
            out.append(obj)
    return out


def _add_wall_rebound_arc(bm: Any, side_x: float, x_wall: float, y_c: float, z_lo: float, z_hi: float, bow: float, thick: float, segs: int = 24) -> None:
    """Bowed glowing shock-reflection ribbon arc pressed against interior concrete wall `X = side_x * x_wall`."""
    rings = []
    for i in range(segs + 1):
        u = i / float(segs)
        z = C.lerp(z_lo, z_hi, u)
        curve = math.sin(u * math.pi)
        xc = side_x * (x_wall - bow * curve)
        w = thick * (0.35 + 0.65 * curve)
        rings.append((
            bm.verts.new((xc - side_x * w, y_c - 0.28 * curve, z)),
            bm.verts.new((xc + side_x * w * 0.35, y_c + 0.42 * curve, z)),
        ))
    for i in range(segs):
        a0, b0 = rings[i]
        a1, b1 = rings[i + 1]
        f = bm.faces.new((a0, b0, b1, a1)); f.smooth = True


def build_vault_blast_extras_and_console_rip(col: Any, env: dict[str, Any], mats: dict[str, Any], make_blob: Any) -> dict[str, Any]:
    """Asymmetric wall-clamped fire-tongues, luminous X=+-5.3m rebounding shock arcs, -65% flash light & console rip."""
    f_det, f_bnc, f_col = int(C.EV["vault_detonation"]), int(C.EV["wall_shock_bounce"]), int(C.EV["bunker_collapse"])
    vx, vy, vz = C.VAULT_DETONATION_POS

    # 1. Organic asymmetrical fire-tongues strictly wall-clamped (`|world X| <= 5.25m` at max scale sx=1.56)
    tongues = make_blob(
        "VFX_Vault_Fire_Tongues", mats["vault_detonation_fireball"], col, (vx, vy + 0.42, vz + 0.10), subdiv=4,
        lobes=(
            (-2.65, 0.14, -0.45, 0.88), (2.25, 0.22, -0.18, 0.96),
            (-1.95, 0.28, 0.92, 0.82), (2.75, 0.16, 0.64, 0.72),
            (-0.35, 0.24, 2.25, 0.70), (0.28, 0.26, 3.45, 0.56),
        ),
        disp_amp=0.24, x_abs_max=3.32,
    )
    for fi, sx, sy, sz in ((f_det, 0.14, 0.14, 0.14), (f_det + 16, 1.02, 0.84, 0.95), (f_bnc, 1.44, 1.02, 1.36), (f_col, 1.52, 1.10, 1.58), (C.TOTAL_FRAMES, 1.56, 1.14, 1.72)):
        tongues.scale = (sx, sy, sz); tongues.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(tongues, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(tongues, ((f_det, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    # 2. Luminous twin bowed amber-gold shock arcs rebounding off interior concrete walls at X = +-5.3m
    bm_rb = bmesh.new()
    _add_wall_rebound_arc(bm_rb, -1.0, 5.28, 0.10, -2.00, 2.05, bow=0.95, thick=0.22)
    _add_wall_rebound_arc(bm_rb, +1.0, 5.28, 0.10, -1.90, 2.15, bow=1.10, thick=0.24)
    _add_wall_rebound_arc(bm_rb, -1.0, 4.45, 0.05, -1.65, 1.75, bow=0.72, thick=0.14)
    _add_wall_rebound_arc(bm_rb, +1.0, 4.35, 0.05, -1.55, 1.85, bow=0.80, thick=0.15)
    rebound = _link_bm("VFX_Wall_Shock_Rebound", bm_rb, mats["wall_shock_bounce"], col, loc=(vx, vy + 0.28, vz), smooth=True)
    for fi, sx, sz in ((f_bnc - 14, 0.98, 0.85), (f_bnc, 1.00, 1.00), (f_bnc + 34, 0.86, 1.04), (1850, 0.96, 1.02), (1910, 0.78, 0.90)):
        rebound.scale = (sx, 1.0, sz); rebound.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(rebound, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(rebound, ((f_bnc - 14, 1915),), total_frames=C.TOTAL_FRAMES)

    # Reduced ~65% at f=1850 so fireballs keep deep volcanic soot contrast instead of washing out
    ld_b = bpy.data.lights.new("Light_Vault_WallBounce_Flash", type="POINT")
    ld_b.color, ld_b.shadow_soft_size = (1.0, 0.54, 0.12), 1.10
    lb_obj = bpy.data.objects.new("Light_Vault_WallBounce_Flash", ld_b); lb_obj.location = Vector((vx, vy + 0.55, vz + 0.15)); col.objects.link(lb_obj)
    for fi, en in ((1, 0.0), (f_bnc - 10, 0.0), (f_bnc, 36000.0), (f_bnc + 16, 16000.0), (f_col, 19000.0), (1920, 5200.0), (C.TOTAL_FRAMES, 2200.0)):
        ld_b.energy = en; ld_b.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_b, interp="BEZIER", data_paths=("energy",))

    # 3. Rip Floor-3 command consoles, server racks & ammo crates outward on f=1652..1755 -> rebound inward f=1760..1900
    rip_plan = {
        "Env_Console_F3_L": ((-1.95, -0.35, 0.72), (-1.45, -0.15, -0.78), (-42.0, -135.0, 38.0), (-26.0, -172.0, 52.0)),
        "Env_Console_F3_R": ((2.15, -0.35, 0.76), (1.65, -0.15, -0.78), (38.0, 142.0, -34.0), (24.0, 178.0, -48.0)),
        "Env_ServerRack_Vault_L": ((-1.40, 0.25, 0.22), (-1.05, 0.18, 0.02), (14.0, -68.0, 18.0), (22.0, -84.0, 26.0)),
        "Env_ServerRack_Vault_R": ((1.75, 0.25, 0.22), (1.35, 0.18, 0.02), (-14.0, 68.0, -18.0), (-22.0, 84.0, -26.0)),
        "Env_AmmoCrate_F3_A": ((1.15, -0.25, 0.65), (1.55, -0.10, 0.05), (52.0, 118.0, -45.0), (74.0, 165.0, -65.0)),
    }
    ripped: list[Any] = []
    for grp in ("command_consoles", "server_racks", "ammo_crates"):
        for obj in env["props"].get(grp, []):
            spec = rip_plan.get(obj.name)
            if spec is None:
                continue
            d_out, d_in, r_out, r_in = spec
            p0, e0 = obj.location.copy(), obj.rotation_euler.copy()
            pts = (
                (1, p0, e0), (f_det + 1, p0, e0),
                (f_det + 42, p0 + Vector(d_out) * 0.75, Euler((e0.x + math.radians(r_out[0] * 0.65), e0.y + math.radians(r_out[1] * 0.65), e0.z + math.radians(r_out[2] * 0.65)), "XYZ")),
                (f_bnc, p0 + Vector(d_out), Euler((e0.x + math.radians(r_out[0]), e0.y + math.radians(r_out[1]), e0.z + math.radians(r_out[2])), "XYZ")),
                (1865, p0 + Vector(d_in), Euler((e0.x + math.radians(r_in[0]), e0.y + math.radians(r_in[1]), e0.z + math.radians(r_in[2])), "XYZ")),
            )
            for fi, loc_k, rot_k in pts:
                obj.location, obj.rotation_euler = loc_k, rot_k
                obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
            SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))
            ripped.append(obj)

    rng2 = random.Random(231650)
    shards: list[Any] = []
    for i in range(16):
        side = -1.0 if (i % 2 == 0) else 1.0
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0)
        sx, sy, sz = rng2.uniform(0.14, 0.34), rng2.uniform(0.03, 0.08), rng2.uniform(0.10, 0.24)
        for v in bm_s.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        mat_s = mats["rebar_shear_sparks"] if (i % 4 == 0) else mats["gbu_tail_steel"]
        sh = _link_bm(f"VFX_Vault_ConsoleDebris_{i:02d}", bm_s, mat_s, col, smooth=False)
        p0 = Vector((side * rng2.uniform(1.1, 2.2), rng2.uniform(1.2, 2.4), C.VAULT_FLOOR_Z + rng2.uniform(0.6, 1.5)))
        vel = Vector((side * rng2.uniform(1.8, 4.4), rng2.uniform(-0.8, 0.8), rng2.uniform(2.2, 5.6)))
        _animate_ballistic_chunk(sh, p0, vel, f_det + 2 + (i % 5), 1960, (rng2.uniform(-12, 12), rng2.uniform(-12, 12), rng2.uniform(-10, 10)), C.VAULT_FLOOR_Z + 0.12)
        shards.append(sh)
    return {"fire_tongues": tongues, "rebound_shock": rebound, "wall_bounce_light": lb_obj, "ripped_props": ripped, "console_shards": shards}
