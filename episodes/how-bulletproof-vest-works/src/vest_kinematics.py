"""
vest_kinematics.py — Pure-Python Deterministic Math & Trajectory Helpers
Episode: `how-bulletproof-vest-works` V5 30s Cinema Master — "How a Bulletproof Vest Works"

Imported & re-exported by `vest_contract.py` so every consumer of `vest_contract` gets
100% identical kinematics with zero `bpy` dependency and zero circular-import issues.
"""
from __future__ import annotations


def _vc():
    import vest_contract as c

    return c


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def beat_span(name: str) -> tuple[float, float]:
    c = _vc()
    f0, f1 = c.BEATS[name]
    return ((f0 - 1) / c.FPS, f1 / c.FPS)


def ev_s(name: str) -> float:
    c = _vc()
    return (c.EV[name] - 1) / c.FPS


def glock_recoil_at(f: float) -> dict[str, float]:
    """Deterministic Glock slide blowback (m), muzzle kick pitch (deg), and recoil X kick (m)."""
    ev = _vc().EV
    if f < ev["gunshot"]:
        return {"slide_dx": 0.0, "pitch_deg": 0.0, "kick_dx": 0.0}
    if f <= ev["slide_max_back"]:
        u = smoothstep(ev["gunshot"], ev["slide_max_back"], f)
        return {"slide_dx": -0.032 * u, "pitch_deg": 9.5 * u, "kick_dx": -0.018 * u}
    if f <= ev["slide_return"] + 16:
        u_slide = 1.0 - smoothstep(ev["slide_max_back"], ev["slide_return"], f)
        u_kick = 1.0 - smoothstep(ev["slide_max_back"], ev["slide_return"] + 16, f)
        return {"slide_dx": -0.032 * u_slide, "pitch_deg": 9.5 * u_kick, "kick_dx": -0.018 * u_kick}
    return {"slide_dx": 0.0, "pitch_deg": 0.0, "kick_dx": 0.0}


def shell_casing_world_at(f: float) -> tuple[float, float, float, float, float, float]:
    """Ejecting 9mm brass casing world pos (x,y,z) + tumble Euler deg (rx,ry,rz)."""
    c = _vc()
    f0 = float(c.EV["shell_eject_start"])
    f_1a_end = float(c.SUB_SHOTS["1A_gun_aim_fire"][1])  # 54
    port = c.GUN_EJECT_PORT
    if f < f0:
        return (*port, 0.0, 0.0, 0.0)
    if f <= f_1a_end:
        dt = (f - f0) / c.FPS
    else:
        dt = (f_1a_end - f0) / c.FPS + ((f - f_1a_end) / c.FPS) * 0.16
    x = port[0] - 0.14 * dt
    y = port[1] - 0.24 * dt
    z = port[2] + 0.56 * dt - 1.65 * dt * dt
    rx = 22.0 + 980.0 * dt
    ry = -15.0 + 740.0 * dt
    rz = 35.0 + 620.0 * dt
    return (x, y, z, rx, ry, rz)


def stage1_bullet_world_at(f: float) -> tuple[float, float, float, float]:
    """
    Stage 1 bold 2.85x spinning 9mm bullet trajectory (V5 30s timing):
      - f=33..54: Exits P320 muzzle cleanly
      - f=55..144: Flies across open air toward Officer's chest
      - f=145..255: Spinning macro flight rushing straight into TARGET_CHEST_HIT!
      - f=255..294: DIRECT HIT embedded right against Officer's black vest chest!
    """
    c = _vc()
    ev = c.EV
    muzzle = c.GUN_MUZZLE_POS
    chest = c.TARGET_CHEST_HIT
    f_1a_end = float(c.SUB_SHOTS["1A_gun_aim_fire"][1])       # 54
    f_b1_end = float(c.BEATS["beat1_shoot_wide"][1])          # 144
    f_b2_end = float(c.BEATS["beat2_bullet_hit"][1])          # 294
    f_hit = float(ev["vest_chest_hit"])                       # 255
    if f < ev["gunshot"]:
        return (muzzle[0] - 0.04, muzzle[1], muzzle[2], 0.0)
    if f <= f_1a_end:
        u = smoothstep(float(ev["gunshot"]), f_1a_end, f)
        x = lerp(muzzle[0], -0.15, u)
    elif f <= f_b1_end:
        u = (f - f_1a_end) / max(1.0, f_b1_end - f_1a_end)
        x = lerp(-0.15, 0.06, u)
    elif f <= f_hit:
        u = (f - f_b1_end) / max(1.0, f_hit - f_b1_end)
        x = lerp(0.06, chest[0] + 0.008, u)
    else:
        # Driven slightly into outer vest surface during freeze/recoil on Beat 2B!
        u = smoothstep(f_hit, f_b2_end, f)
        x = lerp(chest[0] + 0.008, chest[0] + 0.024, u)
    spin_deg = (min(f, f_hit + 10.0) - float(ev["gunshot"])) * 32.0
    u_z = smoothstep(float(ev["gunshot"]), 152.0, f)
    z = lerp(muzzle[2], chest[2], u_z)
    return (x, chest[1], z, spin_deg)


def explode_factor_at(f: float) -> float:
    """
    Layer separation factor [0.0..1.0] (V5 30s timing):
      - 295..306: closed (0.0)
      - 306..385: smoothly opens to 1.0 (full 3D exploded showcase with labels)
      - 385..540: holds wide open at 1.0 for label inspection
      - 540..584: settles smoothly to 0.78 (wide clear cutaway spacing for tearing & net stop!)
      - 584..1260: holds steady at 0.78 throughout Beat 4 & Beat 5
    """
    ev = _vc().EV
    f_settle_end = float(ev["layers_settle_impact"]) + 2.0  # 584.0
    f_settle_start = f_settle_end - 44.0                    # 540.0
    if f < ev["layers_split_start"]:
        return 0.0
    if f <= ev["layers_split_full"]:
        return smoothstep(float(ev["layers_split_start"]), float(ev["layers_split_full"]), f)
    if f <= f_settle_start:
        return 1.0
    if f <= f_settle_end:
        return lerp(1.0, 0.78, smoothstep(f_settle_start, f_settle_end, f))
    return 0.78


def layer_world_x_at(layer_index: int, f: float) -> float:
    c = _vc()
    spec = c.LAYER_SPECS[layer_index]
    ef = explode_factor_at(f)
    return c.STAGE2_ORIGIN[0] + lerp(spec["closed_dx"], spec["open_dx"], ef)


def stage2_bullet_state_at(f: float) -> dict[str, float]:
    """
    Deterministic Stage 2 bold 2.15x bullet trajectory, axial spin, progressive mushrooming [0..1],
    and per-layer tear / net-stretch / foam-cushion weights (V5 30s timing)!
    """
    c = _vc()
    ev = c.EV
    f_b3_end = float(c.BEATS["beat3_layers_labels"][1])  # 582.0
    x_l1 = layer_world_x_at(0, float(ev["hit_l1"]))
    x_l2 = layer_world_x_at(1, float(ev["hit_l2"]))
    x_l3 = layer_world_x_at(2, float(ev["hit_l3"]))
    x_l4 = layer_world_x_at(3, float(ev["hit_l4_mushroom_start"]))
    x_l5 = layer_world_x_at(4, float(ev["hit_l5_net_start"]))
    x_l6 = layer_world_x_at(5, float(ev["foam_cushion_peak"]))

    dt1 = float(ev["hit_l1"]) - f_b3_end
    dt2 = float(ev["hit_l2"] - ev["hit_l1"])
    dt3 = float(ev["hit_l3"] - ev["hit_l2"])
    dt4 = float(ev["hit_l4_mushroom_start"] - ev["hit_l3"])
    s1 = dt1 * 28.0
    s2 = s1 + dt2 * 24.0
    s3 = s2 + dt3 * 18.0
    s4 = s3 + dt4 * 12.0

    if f < f_b3_end:
        bx = x_l1 - 0.14
        spin_deg = 0.0
    elif f <= ev["hit_l1"]:
        u = (f - f_b3_end) / max(1.0, dt1)
        bx = lerp(x_l1 - 0.090, x_l1 - 0.002, u)
        spin_deg = (f - f_b3_end) * 28.0
    elif f <= ev["hit_l2"]:
        u = (f - ev["hit_l1"]) / max(1.0, dt2)
        bx = lerp(x_l1 - 0.002, x_l2 - 0.002, u)
        spin_deg = s1 + (f - ev["hit_l1"]) * 24.0
    elif f <= ev["hit_l3"]:
        u = (f - ev["hit_l2"]) / max(1.0, dt3)
        bx = lerp(x_l2 - 0.002, x_l3 - 0.002, u)
        spin_deg = s2 + (f - ev["hit_l2"]) * 18.0
    elif f <= ev["hit_l4_mushroom_start"]:
        u = (f - ev["hit_l3"]) / max(1.0, dt4)
        bx = lerp(x_l3 - 0.002, x_l4 - 0.003, u)
        spin_deg = s3 + (f - ev["hit_l3"]) * 12.0
    elif f <= ev["hit_l5_net_start"]:
        u = smoothstep(float(ev["hit_l4_mushroom_start"]), float(ev["hit_l5_net_start"]), f)
        bx = lerp(x_l4 - 0.003, x_l5 - 0.004, u)
        spin_deg = s4 + (f - ev["hit_l4_mushroom_start"]) * 6.0 * (1.0 - 0.65 * u)
    elif f <= ev["foam_cushion_peak"]:
        s5 = s4 + float(ev["hit_l5_net_start"] - ev["hit_l4_mushroom_start"]) * 4.05
        u = smoothstep(float(ev["hit_l5_net_start"]), float(ev["foam_cushion_peak"]), f)
        bx = lerp(x_l5 - 0.004, x_l6 - 0.006, u)
        spin_deg = s5 + 180.0 * (1.0 - (1.0 - u) * (1.0 - u))
    elif f <= ev["bullet_dead_stop"] + 24.0:
        s5 = s4 + float(ev["hit_l5_net_start"] - ev["hit_l4_mushroom_start"]) * 4.05
        u = smoothstep(float(ev["foam_cushion_peak"]), float(ev["bullet_dead_stop"]) + 24.0, f)
        bx = lerp(x_l6 - 0.006, x_l6 - 0.012, u)
        spin_deg = s5 + 180.0
    else:
        s5 = s4 + float(ev["hit_l5_net_start"] - ev["hit_l4_mushroom_start"]) * 4.05
        bx = x_l6 - 0.012
        spin_deg = s5 + 180.0

    mush_mid = smoothstep(float(ev["hit_l3"] + 12), float(ev["hit_l4_mushroom_start"] + 28), f)
    mush_flat = smoothstep(float(ev["hit_l4_mushroom_start"] + 6), float(ev["mushroom_peak"]), f)
    tear_l1 = smoothstep(float(ev["hit_l1"] - 4), float(ev["exit_l1"] + 5), f)
    tear_l2 = smoothstep(float(ev["hit_l2"] - 4), float(ev["exit_l2"] + 5), f)
    tear_l3 = smoothstep(float(ev["hit_l3"] - 4), float(ev["exit_l3"] + 6), f)
    dent_l4 = smoothstep(float(ev["hit_l4_mushroom_start"] - 4), float(ev["mushroom_peak"] + 8), f)

    if f <= ev["foam_cushion_peak"]:
        net_stretch = smoothstep(float(ev["hit_l5_net_start"] - 5), float(ev["foam_cushion_peak"]), f)
        foam_dent = smoothstep(float(ev["net_stretch_peak"] - 65), float(ev["foam_cushion_peak"]), f)
    else:
        u_relax = smoothstep(float(ev["foam_cushion_peak"]), float(ev["bullet_dead_stop"] + 24), f)
        net_stretch = lerp(1.0, 0.84, u_relax)
        foam_dent = lerp(1.0, 0.72, u_relax)

    return {
        "x": bx,
        "y": c.STAGE2_IMPACT_YZ[0],
        "z": c.STAGE2_IMPACT_YZ[1],
        "spin_deg": spin_deg,
        "mush_mid": mush_mid,
        "mush_flat": mush_flat,
        "tear_l1": tear_l1,
        "tear_l2": tear_l2,
        "tear_l3": tear_l3,
        "dent_l4": dent_l4,
        "net_stretch": net_stretch,
        "foam_dent": foam_dent,
    }


def target_body_recoil_at(f: float) -> tuple[float, float, float]:
    """Crisp chest jolt on Beat 2B impact (f=255), Beat 6A vest punch (1218) & Beat 6C belly blast (1434)."""
    c = _vc()
    ev = c.EV
    f_b2_end = float(c.BEATS["beat2_bullet_hit"][1])  # 294.0
    if ev["vest_chest_hit"] <= f <= f_b2_end:
        u = smoothstep(float(ev["vest_chest_hit"]), f_b2_end - 6.0, f)
        return (0.042 * u, 0.0, -0.010 * u)
    if f < ev["defender_punch"]:
        return (0.0, 0.0, 0.0)
    dx, dy, dz = 0.0, 0.0, 0.0
    if f <= ev["defender_punch"] + 20.0:
        u = smoothstep(float(ev["defender_punch"]), float(ev["defender_punch"] + 13.0), f)
        dx, dy, dz = 0.068 * u, 0.012 * u, -0.016 * u
    elif f < ev["defender_punch"] + 74.0:
        u_rec = 1.0 - smoothstep(float(ev["defender_punch"] + 20.0), float(ev["defender_punch"] + 74.0), f)
        dx, dy, dz = 0.068 * u_rec, 0.012 * u_rec, -0.016 * u_rec
    f_blast = float(ev.get("belly_blast", 1434))
    if f_blast <= f <= f_blast + 48.0:
        u_in = smoothstep(f_blast, f_blast + 8.0, f)
        u_out = 1.0 - smoothstep(f_blast + 12.0, f_blast + 44.0, f)
        b_env = u_in * u_out
        dx += 0.022 * b_env
        dz += 0.028 * b_env
    return (dx, dy, dz)


def heroic_slug_throw_offset_at(f: float) -> tuple[float, float, float, float, float, float]:
    """Ballistic throw displacement (dx, dy, dz) + tumble (rx, ry, rz deg) after EV['slug_flick']."""
    c = _vc()
    f0 = float(c.EV["slug_flick"])
    if f <= f0:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    dt = (f - f0) / float(c.FPS)
    dx = -1.78 * dt
    dy = -1.05 * dt
    dz = 0.85 * dt - 2.65 * dt * dt
    return (dx, dy, dz, 820.0 * dt, 620.0 * dt, 960.0 * dt)
