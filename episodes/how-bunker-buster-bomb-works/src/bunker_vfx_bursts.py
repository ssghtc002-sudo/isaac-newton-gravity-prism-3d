"""bunker_vfx_bursts.py — Fine Ember Sparks, Sculpted Angular Rubble, Cascading Floor Debris & 3-Level Blast Rip (<= 335 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import bunker_rubble as BR
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None: me.materials.append(mat)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _set_mat_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...], interp: str = "BEZIER") -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None: return
    node = mat.node_tree.nodes.get(node_name)
    if node is None: return
    sock = node.outputs[0]
    for f, val in keys:
        sock.default_value = float(val); sock.keyframe_insert("default_value", frame=int(f))
    SA.set_fcurve_interp(mat.node_tree, interp=interp)


def _make_rubble_chunk_obj(name: str, rad: float, rng: random.Random, mat: Any, col: Any, *, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    """Create a high-res (`subdiv=3`) smooth-weighted displaced concrete rubble chunk (ZERO low-poly flat gems!)."""
    bm = bmesh.new()
    BR.add_displaced_rubble(bm, rad, rng, subdiv=3, mat_idx=0)
    return BR.finalize_rubble_obj(col, name, bm, mat, loc=loc, weighted_normal=True)


def _animate_ballistic_chunk(obj: Any, p0: Vector, vel: Vector, f0: int, f1: int, rot_rate: tuple[float, float, float], z_floor: float, align_vel: bool = False) -> None:
    steps = (0.0, 0.20, 0.45, 0.72, 1.0)
    dur_s = max(0.05, (f1 - f0) / float(C.FPS))
    for u in steps:
        fi = int(round(f0 + (f1 - f0) * u))
        t = dur_s * u
        pos = Vector((p0.x + vel.x * t, p0.y + vel.y * t, max(z_floor, p0.z + vel.z * t - 4.905 * t * t)))
        obj.location = pos
        if align_vel:
            v_cur = Vector((vel.x, vel.y, vel.z - 9.81 * t))
            obj.rotation_euler = v_cur.normalized().to_track_quat("Z", "Y").to_euler("XYZ") if v_cur.length > 1e-4 else Euler((0.0, 0.0, 0.0), "XYZ")
        else:
            obj.rotation_euler = Euler((rot_rate[0] * t, rot_rate[1] * t, rot_rate[2] * t), "XYZ")
        obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(obj, interp="BEZIER", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(obj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)


def build_mk82_shrapnel_and_crater_chunks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1A fine glowing embers & high-res smooth-weighted concrete rubble (0148) + roof crater rim rubble (0520)."""
    f_exp, f_imp = int(C.EV["normal_roof_explode"]), int(C.EV["concrete_impact"])
    rng = random.Random(23149)
    shrapnel: list[Any] = []
    cx, cz = C.NORMAL_BOMB_X, C.ROOF_SLAB_TOP_Z + 0.16
    for i in range(50):
        is_spark = i >= 22
        if is_spark:
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0052, radius2=0.0014, depth=rng.uniform(0.07, 0.19))
            obj = _link_bm(f"VFX_MK82_Spark_{i:02d}", bm, mats["rebar_shear_sparks"], col, smooth=True)
        else:
            mat_s = mats["charred_rubble"] if (i % 3 == 0) else (mats["crushed_bore_rubble"] if i % 3 == 1 else mats["cracked_concrete"])
            obj = _make_rubble_chunk_obj(f"VFX_MK82_Rubble_{i:02d}", rng.uniform(0.065, 0.155), rng, mat_s, col)
        ang = rng.uniform(-math.pi, math.pi)
        spd = rng.uniform(5.2, 12.2) if is_spark else rng.uniform(2.8, 7.6)
        p0 = Vector((cx + rng.uniform(-0.65, 0.65), rng.uniform(-0.48, 0.48), cz + rng.uniform(0.12, 0.68)))
        vel = Vector((math.cos(ang) * spd, math.sin(ang) * spd * 0.42, rng.uniform(4.4, 10.6) if is_spark else rng.uniform(3.4, 8.2)))
        _animate_ballistic_chunk(obj, p0, vel, f_exp + (i % 4), 210, (rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(-10, 10)), C.ROOF_SLAB_TOP_Z + 0.05, align_vel=is_spark)
        shrapnel.append(obj)

    crater_chunks: list[Any] = []
    bm_cr = bmesh.new()
    for i in range(20):
        side = -1.0 if (i % 2 == 0) else 1.0
        rad = rng.uniform(0.052, 0.115)
        BR.add_displaced_rubble(
            bm_cr, rad, rng, center=(side * rng.uniform(0.38, 1.08), rng.uniform(0.14, 0.72), C.ROOF_SLAB_TOP_Z + rad * 0.42),
            subdiv=3, mat_idx=0 if (i % 2 == 0) else 1, z_min=C.ROOF_SLAB_TOP_Z + 0.002,
        )
    BR.add_gravel_scatter(bm_cr, 0.0, 0.35, C.ROOF_SLAB_TOP_Z, 0.42, 1.28, 36, rng, mat_idx=1, y_min=0.08)
    ck = BR.finalize_rubble_obj(col, "VFX_RoofCrater_RubbleHeap", bm_cr, [mats["crushed_bore_rubble"], mats["cracked_concrete"]], weighted_normal=True)
    SA.keyframe_visibility(ck, ((f_imp + 4, 648),), total_frames=C.TOTAL_FRAMES)
    crater_chunks.append(ck)
    return {"mk82_shrapnel": shrapnel, "crater_chunks": crater_chunks}


def build_penetration_bursts(col: Any, gbu_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Molten nose friction trails + high-res smooth-weighted floor rubble heaps + cascading debris (0960, 1360, 1605)."""
    f_imp, f_reb = int(C.EV["concrete_impact"]), int(C.EV["rebar_snap_crunch"])
    contact_windows = ((f_imp, 916), (1315, 1330), (1373, 1389))

    rng = random.Random(23457)
    bm_tr = bmesh.new()
    for i in range(16):
        ang = math.radians(10.0 + (160.0 * i / 15.0) + rng.uniform(-4.0, 4.0))
        r_b, r_t = rng.uniform(0.065, 0.145), rng.uniform(0.11, 0.198)
        z0, length = rng.uniform(0.04, 0.22), rng.uniform(0.28, 0.54)
        p0 = Vector((r_b * math.cos(ang), r_b * math.sin(ang) - 0.01, z0))
        p1 = Vector((min(0.205, r_t) * math.cos(ang), min(0.205, r_t) * math.sin(ang) - 0.01, z0 + length))
        d = p1 - p0
        res = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=7, radius1=rng.uniform(0.0045, 0.0085), radius2=0.0016, depth=d.length)
        rot, mid = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), 0.5 * (p0 + p1)
        for v in res["verts"]: v.co = (rot @ v.co) + mid
    trails = _link_bm("VFX_Molten_Nose_Trails", bm_tr, mats["molten_friction_trail"], col, parent=gbu_root, smooth=True)
    for w0, w1 in contact_windows:
        for fi in range(w0, w1 + 1, 5):
            ph = ((fi - w0) % 15) / 15.0
            trails.scale = (0.94 + 0.12 * ph, 0.94 + 0.12 * ph, 0.88 + 0.26 * ph)
            trails.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(trails, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(trails, contact_windows, total_frames=C.TOTAL_FRAMES)
    _set_mat_val(mats["molten_friction_trail"], "Trail_Strength", (
        (1, 0.0), (f_imp, 12.0), (520, 15.0), (f_reb, 16.0), (916, 10.0), (1315, 14.0), (1330, 8.0), (1373, 15.0), (1390, 0.0),
    ))

    # 1. Grounded high-res smooth-weighted rubble heaps + fine gravel scatter on Floors 1, 2 & Vault
    floor_piles = (
        ("BedrockBreak", 924, 1649, C.FLOOR1_AIR_Z[1], 24, "bedrock_strata"),
        ("Floor1", 1322, 1649, C.FLOOR2_AIR_Z[1], 22, "crushed_bore_rubble"),
        ("Floor2", 1384, 1649, C.VAULT_FLOOR_Z, 26, "crushed_bore_rubble"),
    )
    chunks: list[Any] = []
    for tag, f0, f1, z_flr, cnt, mat_key in floor_piles:
        bm_heap = bmesh.new()
        for i in range(cnt):
            side = -1.0 if (i % 2 == 0) else 1.0
            rad = rng.uniform(0.065, 0.165)
            px = side * rng.uniform(0.08, 1.08) + rng.uniform(-0.16, 0.16)
            py = rng.uniform(0.32, 1.55)
            BR.add_displaced_rubble(bm_heap, rad, rng, center=(px, py, z_flr + rad * 0.42), subdiv=3, mat_idx=0 if (i % 2 == 0) else 1, z_min=z_flr + 0.002, y_min=0.22)
        BR.add_gravel_scatter(bm_heap, 0.0, 0.90, z_flr, 0.10, 1.48, 46, rng, mat_idx=1, y_min=0.20)
        heap_obj = BR.finalize_rubble_obj(col, f"VFX_Pen_{tag}_RubbleHeap", bm_heap, [mats[mat_key], mats["cracked_concrete"]], weighted_normal=True)
        SA.keyframe_visibility(heap_obj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
        chunks.append(heap_obj)
        for ri in range(3):
            bm_r = bmesh.new()
            bmesh.ops.create_cone(bm_r, cap_ends=True, segments=8, radius1=0.016, radius2=0.013, depth=rng.uniform(0.24, 0.40))
            robj = _link_bm(f"VFX_Pen_{tag}_Rebar_{ri:02d}", bm_r, mats["rebar_steel"], col, smooth=True)
            robj.location = Vector((rng.uniform(-0.95, 0.95), rng.uniform(0.38, 1.35), z_flr + 0.018))
            robj.rotation_euler = Euler((math.radians(rng.uniform(84, 96)), math.radians(rng.uniform(-12, 12)), rng.uniform(0, 6.28)), "XYZ")
            SA.keyframe_visibility(robj, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
            chunks.append(robj)

    # 2. Active mid-air CASCADING high-res displaced concrete debris pouring from ceiling breaches (0960, 1360, 1605)
    cascades = (
        ("CascadeF1", 918, 1025, C.BEDROCK_BOT_Z - 0.08, C.FLOOR1_AIR_Z[1] + 0.08, 26, "bedrock_strata"),
        ("CascadeF2", 1318, 1415, C.FLOOR1_SLAB_Z[1] - 0.08, C.FLOOR2_AIR_Z[1] + 0.08, 22, "crushed_bore_rubble"),
        ("CascadeF3", 1378, 1625, C.FLOOR2_SLAB_Z[1] - 0.08, C.VAULT_FLOOR_Z + 0.10, 18, "cracked_concrete"),
    )
    for tag, f_start, f_end, z_hi, z_lo, cnt, mkey in cascades:
        for i in range(cnt):
            side = -1.0 if (i % 3 != 0) else 1.0
            mat_f = mats[mkey] if (i % 2 == 0) else mats["cracked_concrete"]
            obj = _make_rubble_chunk_obj(f"VFX_{tag}_Fall_{i:02d}", rng.uniform(0.055, 0.135), rng, mat_f, col)
            fi0 = f_start + (i * 2) % 38
            p0 = Vector((side * rng.uniform(0.28, 0.88), rng.uniform(0.32, 1.38), z_hi - rng.uniform(0.0, 0.35)))
            vel = Vector((side * rng.uniform(0.35, 1.65), rng.uniform(-0.12, 0.45), -rng.uniform(0.8, 3.2)))
            _animate_ballistic_chunk(obj, p0, vel, fi0, min(f_end, fi0 + 68), (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-8, 8)), z_lo)
            chunks.append(obj)
    return {"molten_trails": trails, "pen_chunks": chunks}


def build_hinge_fracture_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """High-res displaced concrete fracture blocks erupting from collapsing slab break zones (1850)."""
    rng = random.Random(231850)
    hinge_specs = (
        (-5.05, -13.60, 1768, +1.0), (5.05, -13.60, 1770, -1.0), (0.0, -13.75, 1772, 0.0),
        (-5.05, -9.60, 1796, +1.0), (5.05, -9.60, 1798, -1.0), (0.0, -9.75, 1800, 0.0),
    )
    out: list[Any] = []
    for hi, (hx, hz, f0, dir_x) in enumerate(hinge_specs):
        for k in range(5):
            obj = _make_rubble_chunk_obj(f"VFX_HingeFracture_{hi}_{k}", rng.uniform(0.16, 0.34), rng, mats["cracked_concrete"], col)
            p0 = Vector((hx + rng.uniform(-0.36, 0.36), rng.uniform(0.28, 1.45), hz + rng.uniform(-0.35, 0.20)))
            vx = (dir_x * rng.uniform(0.6, 2.4)) if dir_x != 0.0 else rng.uniform(-1.8, 1.8)
            vel = Vector((vx, rng.uniform(-0.10, 0.45), rng.uniform(-1.8, 0.8)))
            _animate_ballistic_chunk(obj, p0, vel, f0 + k * 7, C.TOTAL_FRAMES, (rng.uniform(-7, 7), rng.uniform(-9, 9), rng.uniform(-6, 6)), C.VAULT_FLOOR_Z + 0.25)
            out.append(obj)
    return out


def build_vault_blast_extras_and_console_rip(col: Any, env: dict[str, Any], mats: dict[str, Any], make_blob: Any) -> dict[str, Any]:
    """All-3-level billowing overpressure smoke, warm amber vault flash, console rip & sweeping interior sparks (1850)."""
    import bunker_vfx_vent as VV
    f_det, f_bnc = int(C.EV["vault_detonation"]), int(C.EV["wall_shock_bounce"])
    vx, vy, vz = C.VAULT_DETONATION_POS

    soot_tongues = VV._make_vol_ellipsoid("VFX_Vault_Fire_Tongues", mats["vault_smoke_mantle"], col, (vx, vy + 1.45, -10.80), 4.85, 2.15, 4.95)
    for fi, sx, sy, sz in ((f_det, 0.20, 0.20, 0.20), (f_det + 18, 0.85, 0.85, 0.82), (f_bnc, 1.05, 0.96, 1.02), (1850, 1.15, 1.02, 1.16), (C.TOTAL_FRAMES, 1.24, 1.08, 1.28)):
        soot_tongues.scale = (sx, sy, sz); soot_tongues.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(soot_tongues, interp="BEZIER", data_paths=("scale",))
    SA.keyframe_visibility(soot_tongues, ((f_det, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    ld_b = bpy.data.lights.new("Light_Vault_WallBounce_Flash", type="POINT")
    ld_b.color, ld_b.shadow_soft_size = (1.0, 0.34, 0.022), 1.45
    lb_obj = bpy.data.objects.new("Light_Vault_WallBounce_Flash", ld_b)
    lb_obj.location = Vector((vx, vy - 0.35, vz + 0.55))
    col.objects.link(lb_obj)
    for fi, en in ((1, 0.0), (f_det - 1, 0.0), (f_det + 8, 9000.0), (f_bnc, 7800.0), (1850, 7000.0), (1950, 3800.0), (C.TOTAL_FRAMES, 2200.0)):
        ld_b.energy = en; ld_b.keyframe_insert("energy", frame=fi)
    SA.set_fcurve_interp(ld_b, interp="BEZIER", data_paths=("energy",))

    rip_plan = {
        "Env_Vault_TacticalDesk_L": ((-1.45, -0.20, 0.55), (-1.10, -0.10, -0.15), (-28.0, -78.0, 28.0), (-20.0, -118.0, 42.0)),
        "Env_Vault_TacticalLectern_R": ((1.45, -0.20, 0.55), (1.15, -0.10, -0.15), (28.0, 84.0, -24.0), (18.0, 125.0, -38.0)),
        "Env_Vault_Chair_Overturned": ((-1.35, -0.18, 0.95), (-0.90, 0.0, 0.15), (120.0, -155.0, 85.0), (185.0, -210.0, 130.0)),
        "Env_Vault_Chair_RightAskew": ((1.45, -0.15, 0.90), (1.05, 0.05, 0.10), (-95.0, 145.0, -75.0), (-155.0, 195.0, -115.0)),
        "Env_ServerRack_Vault_L": ((-1.20, 0.22, 0.20), (-0.90, 0.16, 0.02), (12.0, -58.0, 16.0), (18.0, -74.0, 22.0)),
        "Env_ServerRack_Vault_R": ((1.35, 0.22, 0.20), (1.05, 0.16, 0.02), (-12.0, 58.0, -16.0), (-18.0, 74.0, -22.0)),
        "Env_AmmoCrate_F3_A": ((1.10, -0.22, 0.55), (1.45, -0.10, 0.05), (48.0, 108.0, -40.0), (68.0, 150.0, -60.0)),
    }
    ripped: list[Any] = []
    all_targets = list(env["structure"].get("vault_furn", [])) + [o for grp in ("command_consoles", "server_racks", "ammo_crates") for o in env["props"].get(grp, [])]
    for obj in all_targets:
        spec = rip_plan.get(obj.name)
        if spec is None: continue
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

    rng2, shards = random.Random(231652), []
    for i in range(42):
        is_sp = (i % 3 != 2)
        side = -1.0 if (i % 2 == 0) else 1.0
        if is_sp:
            bm_s = bmesh.new()
            bmesh.ops.create_cone(bm_s, cap_ends=True, segments=6, radius1=0.015, radius2=0.003, depth=rng2.uniform(0.18, 0.52))
            sh = _link_bm(f"VFX_Vault_ConsoleDebris_{i:02d}", bm_s, mats["rebar_shear_sparks"], col, smooth=True)
        else:
            sh = _make_rubble_chunk_obj(f"VFX_Vault_ConsoleDebris_{i:02d}", rng2.uniform(0.11, 0.22), rng2, mats["gbu_tail_steel"], col)
        lvl_z = (C.VAULT_FLOOR_Z + rng2.uniform(0.6, 2.8)) if i < 20 else (C.FLOOR2_AIR_Z[1] + rng2.uniform(0.5, 2.4) if i < 32 else C.FLOOR1_AIR_Z[1] + rng2.uniform(0.4, 2.2))
        p0 = Vector((side * rng2.uniform(0.5, 2.6), rng2.uniform(0.5, 2.2), lvl_z))
        vel = Vector((side * rng2.uniform(2.0, 5.2), rng2.uniform(-0.5, 0.8), rng2.uniform(1.8, 6.2)))
        f_st = (f_det + 4 + (i % 6) * 4) if i < 20 else (f_bnc + 10 + (i % 8) * 6)
        _animate_ballistic_chunk(sh, p0, vel, f_st, 1980, (rng2.uniform(-12, 12), rng2.uniform(-12, 12), rng2.uniform(-10, 10)), C.VAULT_FLOOR_Z + 0.14, align_vel=is_sp)
        shards.append(sh)
    return {"fire_tongues": soot_tongues, "wall_bounce_light": lb_obj, "ripped_props": ripped, "console_shards": shards}
