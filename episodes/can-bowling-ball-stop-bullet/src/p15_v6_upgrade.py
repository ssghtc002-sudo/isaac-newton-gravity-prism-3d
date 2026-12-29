"""p15_v6_upgrade.py — S3-15 Bowling Ball V6 Cinema Overhaul (1296f / 21.60s; <= 340L)."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p15_hero_acting as HA, p15_v5_upgrade as V5UP, studio_animation as SA  # noqa: E402
import studio_v4_character as V4CHAR, studio_v6_cinema as V6C, studio_v6_headshot as V6HS  # noqa: E402

_CROUCH_L, _CROUCH_R = (-34.0, 0.0, 4.0, 66.0, -32.0), (-34.0, 0.0, -4.0, 66.0, -32.0)

def _hide_tree(obj: Any) -> None:
    if obj is None: return
    for o in [obj, *getattr(obj, "children_recursive", ())]: V6C._hide_permanently(o)

def _clear_fcs(target: Any, paths: tuple[str, ...], f0: float, f1: float) -> None:
    ad = getattr(target, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
        if any(fc.data_path == dp or fc.data_path.endswith(dp) for dp in paths):
            for idx in reversed([i for i, k in enumerate(fc.keyframe_points) if f0 <= k.co.x <= f1]):
                fc.keyframe_points.remove(fc.keyframe_points[idx], fast=True)
            fc.update()

def _set_vis(obj: Any, wins: list[tuple[int, int]], tf: int) -> None:
    if obj is None: return
    _clear_fcs(obj, ("hide_render", "hide_viewport"), -1e9, 1e9)
    SA.keyframe_visibility(obj, wins, total_frames=tf)

def _hide_pedestal_and_spare_tail(props: dict[str, Any], tf: int) -> dict[str, int]:
    """Hide empty metal pedestal (Goyal holds the ball!) & disable obsolete 1305+ spare scoreboard."""
    hidden = 0
    for nm in ("P15_Ballistic_Cradle", "V4_HeroScoreboard_Screen", "V4_PinBurstSmoke_L", "V4_PinBurstSmoke_R"):
        if (ob := bpy.data.objects.get(nm)) is not None: _hide_tree(ob); hidden += 1
    _hide_tree(props.get("cradle"))
    _set_vis(bpy.data.objects.get("V4_HeroScoreboard_Standby"), [(1, tf)], tf)
    return {"hidden_legacy": hidden}

def _calibrate_head_shield_offset(rig: Any, base_pos: tuple[float, float, float]) -> tuple[float, float, float]:
    """Measure live eye.L/R world coords in crouch pose so eyes peek 5.9cm above Z_BALL_TOP (zero clip)."""
    pq: dict[str, Quaternion] = {}; rig.location = Vector(base_pos)
    for side, leg in (("L", _CROUCH_L), ("R", _CROUCH_R)):
        HA._set_q(rig, f"upperleg01.{side}", leg[0], leg[1], leg[2], 1, pq)
        HA._set_q(rig, f"lowerleg01.{side}", leg[3], 0.0, 0.0, 1, pq); HA._set_q(rig, f"foot.{side}", leg[4], 0.0, 0.0, 1, pq)
    for bn, rx, ry, rz in (("spine05", 3.2, 0.0, 0.0), ("spine04", 3.2, 0.0, 0.0), ("spine03", 3.0, 0.0, 0.0), ("spine02", 2.1, 0.0, 0.0), ("neck01", -4.0, 0.0, 0.0), ("head", -6.5, 0.0, 1.5)):
        HA._set_q(rig, bn, rx, ry, rz, 1, pq)
    bpy.context.view_layer.update()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    if el and er:
        em = 0.5 * ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head))
        return (0.0, max(-0.16, min(0.04, 0.995 - float(em.y))), max(-0.22, min(0.04, 1.408 - float(em.z))))
    return (0.0, -0.065, -0.145)

def _repose_hero_head_shield_and_finale(scene: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Acts 1-5: crouch behind ball holding left/right cheeks cleanly; Beat 6B: shocked non-gore headshot acting."""
    rig, body, eyes, parts = hero.get("rig"), hero.get("body"), hero.get("eyes"), dict(hero.get("parts") or {})
    if rig is None or body is None: return {"v6_hero_keys": 0}
    tf, f_hs = int(C.TOTAL_FRAMES), int(C.EV["headshot_fire"])
    base_pos = tuple((hero.get("pose_info") or {}).get("base_pos") or (0.0, 1.19, -0.08))
    vis_wins = [(1, 396), (559, 912), (1045, 1188), (f_hs, tf)]
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    c_off = _calibrate_head_shield_offset(rig, base_pos); rig.animation_data_clear()

    # Side-cheeks grip around BALL_CENTER_WORLD=(0,0.78,1.24), R=0.109m -> 0 penetration!
    a_sh = HA._ap(0.130, 0.818, 1.212, 0.32, 1.03, 1.02, (7.0, 3.0, 4.0), (-0.060, -0.880, 0.460), (-0.920, -0.160, 0.340))
    a_sht = HA._ap(0.128, 0.816, 1.210, 0.31, 1.02, 1.03, (8.0, 3.5, 4.5), (-0.060, -0.880, 0.460), (-0.920, -0.160, 0.340))
    a_snap = HA._ap(0.285, 0.985, 1.285, 0.40, 1.16, 1.10, (10.5, 5.5, 4.5), (-0.14, -0.78, 0.61), (-0.64, -0.42, 0.64))
    a_blast = (
        ((0.350, 1.060, 1.355), (0.44, 1.22, 1.10), (13.0, -7.5, -5.0), ((-0.16, -0.70, 0.70), (-0.52, -0.58, -0.62))),
        ((-0.335, 1.045, 1.305), (-0.42, 1.21, 1.08), (12.0, 7.0, 4.5), ((0.16, -0.72, 0.67), (0.54, -0.56, -0.62))),
    )
    a_stun = HA._ap(0.305, 1.085, 1.160, 0.42, 1.24, 1.10, (5.5, 2.0, 2.5), (0.06, -0.92, 0.38), (-0.88, 0.18, 0.44))
    a_wait = HA._ap(0.225, 1.125, 0.940, 0.30, 1.25, 1.10, (1.5, -3.0, -1.5), (-0.05, -0.62, -0.78), (-0.96, 0.14, -0.22))
    a_shk = HA._ap(0.275, 1.105, 1.060, 0.36, 1.24, 1.10, (8.0, 4.5, 3.0), (-0.10, -0.82, 0.55), (-0.86, 0.18, 0.46))

    f_br1 = {"FACS_BrowFurrow": 0.56, "FACS_LipPress": 0.48, "FACS_EyeWide_L": 0.12, "FACS_EyeWide_R": 0.12, "FACS_NeckTension": 0.52, "FACS_NostrilFlare": 0.26}
    f_br2 = {"FACS_BrowFurrow": 0.74, "FACS_LipPress": 0.64, "FACS_EyeWide_L": 0.10, "FACS_EyeWide_R": 0.10, "FACS_NeckTension": 0.68, "FACS_NostrilFlare": 0.36}
    f_jlt = {"FACS_BrowFurrow": 0.88, "FACS_LipPress": 0.72, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_NeckTension": 0.84, "FACS_NostrilFlare": 0.52}
    f_rel = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_BrowUp_Inner": 0.48, "FACS_BrowUp_Outer": 0.32, "FACS_JawOpen_Gasp": 0.22}
    f_drd = {"FACS_EyeWide_L": 0.76, "FACS_EyeWide_R": 0.76, "FACS_BrowUp_Inner": 0.90, "FACS_BrowUp_Outer": 0.74, "FACS_JawOpen_Gasp": 0.58, "FACS_NostrilFlare": 0.58, "FACS_NeckTension": 0.78}
    f_bls = {"FACS_EyeWide_L": 0.88, "FACS_EyeWide_R": 0.88, "FACS_BrowUp_Inner": 0.96, "FACS_BrowUp_Outer": 0.84, "FACS_JawOpen_Gasp": 0.76, "FACS_NostrilFlare": 0.72, "FACS_NeckTension": 0.88}
    f_stn = {"FACS_EyeWide_L": 0.54, "FACS_EyeWide_R": 0.54, "FACS_BrowUp_Inner": 0.64, "FACS_BrowUp_Outer": 0.44, "FACS_JawOpen_Gasp": 0.34, "FACS_NostrilFlare": 0.32, "FACS_NeckTension": 0.40}
    facs_hs = {"FACS_EyeWide_L": 0.96, "FACS_EyeWide_R": 0.96, "FACS_BrowUp_Inner": 0.98, "FACS_BrowUp_Outer": 0.88, "FACS_JawOpen_Gasp": 0.84, "FACS_NostrilFlare": 0.76, "FACS_NeckTension": 0.92, "FACS_Blink_Both": 0.0}

    p_sh = dict(spine=(11.5, 0.0, 0.0), neck=(-4.0, 0.0, 0.0), head=(-6.5, 0.0, 1.5), jaw=0.0, eye_p=1.2, eye_yaw=-1.2, lid=(-1.8, 1.0), arm_l=a_sh[0], arm_r=a_sh[1], hand_l="ball_cup", hand_r="ball_cup", leg_l=_CROUCH_L, leg_r=_CROUCH_R, root_off=c_off)
    p_drd = {**p_sh, "spine": (9.5, -0.6, 1.4), "neck": (-3.5, 0.0, 1.0), "head": (-7.2, 1.0, 3.2), "jaw": 5.8, "eye_p": 0.6, "eye_yaw": -2.2, "lid": (-5.0, 1.6), "arm_l": a_sht[0], "arm_r": a_sht[1], "root_off": (c_off[0], c_off[1] + 0.016, c_off[2] + 0.010)}
    p_fln = dict(spine=(-11.5, -3.2, -7.0), neck=(-4.2, 1.4, 3.2), head=(-7.5, 3.0, 7.5), jaw=7.2, eye_p=-2.8, eye_yaw=-2.2, lid=(-5.8, 1.6), arm_l=a_blast[0], arm_r=a_blast[1], hand_l="guard", hand_r="guard", leg_l=HA._FLINCH_LEG_L, leg_r=HA._FLINCH_LEG_R, root_off=(-0.038, 0.125, 0.020))
    p_hs0 = dict(spine=(0.4, 0.0, 2.0), neck=(-0.4, 0.0, 2.2), head=(-0.8, -0.6, 5.0), jaw=2.0, eye_p=-0.8, eye_yaw=4.8, lid=(-2.4, 0.8), arm_l=a_wait[0], arm_r=a_wait[1], hand_l="relaxed", hand_r="relaxed", leg_l=HA._STAND_LEG_L, leg_r=HA._STAND_LEG_R, root_off=(0.0, 0.0, 0.0))

    beats = sorted([b for b in [
        (1, f_br1, {**p_sh, "breath": -0.40}), (42, f_br1, {**p_sh, "breath": 0.35}), (76, f_br1, {**p_sh, "breath": -0.35}),
        (77, f_br1, {**p_sh, "head": (-6.0, 0.4, 2.0), "breath": -0.45}),
        (84, f_br2, {**p_sh, "spine": (12.2, 0.0, 0.4), "head": (-5.6, -0.4, 1.2), "arm_l": a_sht[0], "arm_r": a_sht[1], "breath": -0.75}),
        *HA._blink(118, f_br2, {**p_sh, "spine": (12.6, 0.3, 0.6), "head": (-5.2, -0.5, 0.8), "arm_l": a_sht[0], "arm_r": a_sht[1], "breath": 0.50}),
        (150, f_br2, {**p_sh, "spine": (12.8, -0.2, 0.0), "head": (-5.0, 0.2, 1.4), "arm_l": a_sht[0], "arm_r": a_sht[1], "breath": -0.55}),
        (174, f_br2, {**p_sh, "breath": 0.35}), (175, f_br2, {**p_sh, "arm_l": a_sht[0], "arm_r": a_sht[1], "breath": -0.45}),
        (232, f_br2, {**p_sh, "arm_l": a_sht[0], "arm_r": a_sht[1], "breath": -0.80}),
        (238, f_jlt, {**p_sh, "spine": (9.2, -0.8, -1.2), "head": (-9.0, 1.2, 2.8), "lid": (4.0, 0.6), "arm_l": a_sht[0], "arm_r": a_sht[1], "root_off": (c_off[0], c_off[1] + 0.018, c_off[2] + 0.008), "breath": -1.0}),
        (264, f_rel, {**p_sh, "spine": (10.5, 0.2, 0.5), "head": (-6.0, -0.3, 1.8), "jaw": 2.4, "breath": 0.55}),
        *HA._blink(312, f_rel, {**p_sh, "head": (-5.5, 0.3, 1.2), "jaw": 1.8, "breath": -0.35}),
        (396, f_rel, {**p_sh, "head": (-5.8, 0.0, 1.5), "jaw": 1.4, "breath": 0.30}),
        (559, f_drd, {**p_drd, "jaw": 3.8, "breath": -0.55}), (649, f_drd, {**p_drd, "jaw": 4.4, "breath": -0.65}),
        (660, f_drd, {**p_drd, "head": (-7.8, 1.4, 4.0), "jaw": 6.0, "breath": -0.90}),
        *HA._blink(678, f_drd, {**p_drd, "head": (-8.2, 1.6, 4.8), "jaw": 5.4, "eye_yaw": -3.0, "breath": 0.45}),
        (702, f_drd, {**p_drd, "head": (-8.0, 1.5, 4.4), "jaw": 6.0, "breath": 0.40}),
        (703, f_drd, {**p_drd, "breath": -0.60}), (820, f_drd, {**p_drd, "jaw": 6.4, "breath": -0.80}), (912, f_drd, {**p_drd, "jaw": 6.6, "breath": -0.90}),
        (1045, f_drd, {**p_drd, "jaw": 6.2, "breath": -0.75}), (1054, f_drd, {**p_drd, "jaw": 6.8, "breath": -0.95}),
        (1056, f_bls, {**p_fln, "spine": (-6.5, -2.0, -4.0), "head": (-4.8, 2.0, 5.2), "arm_l": a_snap[0], "arm_r": a_snap[1], "root_off": (-0.018, 0.065, 0.010), "breath": -1.0}),
        (1068, f_bls, {**p_fln, "breath": 0.40}),
        (1096, f_bls, {**p_fln, "spine": (-5.0, -1.5, -3.2), "head": (-1.5, 1.0, 3.6), "eye_p": 4.2, "arm_l": a_stun[0], "arm_r": a_stun[1], "root_off": (-0.022, 0.095, 0.016), "breath": 0.70}),
        *HA._blink(1125, f_stn, {**p_fln, "spine": (-0.5, -0.4, -0.8), "head": (2.0, -0.5, 2.4), "jaw": 4.0, "eye_p": 6.5, "arm_l": a_stun[0], "arm_r": a_stun[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_l": HA._BRACE_LEG_L, "leg_r": HA._BRACE_LEG_R, "root_off": (-0.010, 0.055, 0.012), "breath": -0.45}),
        (1164, f_stn, {**p_hs0, "spine": (4.5, 0.6, 2.4), "head": (5.2, -1.4, 3.8), "jaw": 2.4, "eye_p": 8.0, "breath": -0.40}),
        (1188, f_stn, {**p_hs0, "spine": (3.8, 0.4, 2.0), "head": (4.6, -1.2, 3.4), "jaw": 1.8, "eye_p": 7.6, "breath": 0.35}),
        (f_hs, f_stn, {**p_hs0, "breath": -0.35}), (f_hs + 2, f_stn, {**p_hs0, "jaw": 2.6, "breath": -0.25}),
        (f_hs + 4, facs_hs, {**p_hs0, "spine": (-3.5, 1.5, -2.0), "neck": (-2.5, 1.8, -2.0), "jaw": 8.5, "lid": (-6.2, 1.8), "arm_l": a_shk[0], "arm_r": a_shk[1], "breath": -0.90}),
        (f_hs + 9, facs_hs, {**p_hs0, "spine": (-8.5, 3.0, -4.5), "neck": (-5.5, 3.5, -4.0), "jaw": 10.0, "lid": (-6.5, 2.0), "arm_l": a_shk[0], "arm_r": a_shk[1], "root_off": (0.018, 0.032, 0.006), "breath": -0.95}),
        (min(tf, f_hs + 24), facs_hs, {**p_hs0, "spine": (-5.5, 2.2, -3.2), "neck": (-3.8, 2.4, -2.8), "jaw": 9.2, "lid": (-6.0, 1.8), "arm_l": a_shk[0], "arm_r": a_shk[1], "root_off": (0.012, 0.022, 0.004), "breath": 0.30}),
        (tf, facs_hs, {**p_hs0, "spine": (-5.0, 2.0, -3.0), "neck": (-3.4, 2.2, -2.6), "jaw": 8.8, "lid": (-5.8, 1.8), "arm_l": a_shk[0], "arm_r": a_shk[1], "root_off": (0.010, 0.020, 0.003), "breath": 0.25}),
    ] if b[0] <= tf], key=lambda x: x[0])

    saved_vis = [(o, o.hide_viewport) for o in rig.children_recursive if o is not None]
    try:
        for o, _ in saved_vis: o.hide_viewport = True
        bpy.context.view_layer.update()
        pq: dict[str, Quaternion] = {}
        for fr, facs, kw in beats: HA._key_beat(rig, body, fr, pq, base_pos, facs, **kw)
        cuts = (174, 396, 648, 702, 912, 1188, f_hs - 1)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts)
        for idx, (w0, w1) in enumerate(vis_wins[:-1]): V4CHAR.add_v4_living_micro_motion(rig, w0, w1, breath_amp=0.65, intensity=0.72, seed=21 + idx * 7)
        V5UP._fix_forearm_twist_and_rom(rig, C); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts)
    finally:
        for o, hv in saved_vis: o.hide_viewport = hv

    perm_toks = ("undershirt", "pocket", "tank", "short04", "eyebrow002", "eyelashes01")
    perm_skip = {parts.get("undershirt"), parts.get("pockets")}
    hero_pool: set[Any] = {rig, body, *rig.children_recursive}
    for v in parts.values():
        if isinstance(v, bpy.types.Object): hero_pool.add(v)
        elif isinstance(v, (list, tuple, set)): hero_pool.update(x for x in v if isinstance(x, bpy.types.Object))
    if (hcol := bpy.data.collections.get("P15_Hero_Acting")) is not None:
        hero_pool.update(o for o in hcol.all_objects if o.type != "LIGHT")
    for o in hero_pool:
        if o is None: continue
        if o in perm_skip or (o.type != "CURVES" and any(t in o.name.lower() for t in perm_toks)): _hide_tree(o)
        else: _set_vis(o, vis_wins, tf)
    for lnm in ("L_P15_HairCrownRim", "L_P15_HairSheenKey", "L_P15_HairSideKickL", "L_V5_HeroCoolRim", "L_P15_HeroRim", "L_P15_HeroMagentaRim"):
        _set_vis(bpy.data.objects.get(lnm), vis_wins, tf)
    l_cl = bpy.data.objects.get("L_P15_EyeCatchlight")
    if l_cl is None and (cand := hero.get("eye_catchlight")) is not None:
        try: l_cl = bpy.data.objects.get(cand.name)
        except ReferenceError: l_cl = None
    if l_cl is not None:
        HA._configure_eye_catchlight(scene, None, rig, tuple(C.HERO_EYES_WORLD), eyes, list(parts.get("tear_meniscus") or ()), l_cl, "LL_P15_EyesOnly", tf)
    return {"v6_hero_keys": len(beats), "crouch_off": tuple(round(v, 4) for v in c_off), "vis_wins": vis_wins}


def _upgrade_full_shell_xray_teardown(scene: Any, col: Any, weapons: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Kill circular X-ray lens -> High-Contrast Dark Translucent Shell, Terracotta Core & 1.8x Burnished Copper Bullets."""
    tf, f_hs, x_wins = int(C.TOTAL_FRAMES), int(C.EV["headshot_fire"]), [C.BEATS["2_XRAY_9MM_STOP"], C.BEATS["5A_XRAY_CORE_SNAP"]]
    killed = V6C.kill_circular_xray_lens(scene, extra_keys=("titaniumbezel", "opticrim", "opticalglass", "xray_lensroot"))
    m_null = bpy.data.materials.get("Mat_P15_V6_CutNull") or bpy.data.materials.new("Mat_P15_V6_CutNull")
    m_null.use_nodes = True; nt_n = m_null.node_tree; nt_n.nodes.clear()
    nt_n.links.new(nt_n.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], nt_n.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    if (cb := xray.get("cut_ball") or bpy.data.objects.get("P15_XRay_CutBall")) is not None and cb.type == "MESH" and cb.data:
        if len(cb.data.materials): cb.data.materials[0] = m_null
        for poly in cb.data.polygons:
            if poly.center.x > 0.003: poly.material_index = 0
        _set_vis(cb, x_wins, tf)
    intact_wins = [(1, x_wins[0][0] - 1), (x_wins[0][1] + 1, x_wins[1][0] - 1), (x_wins[1][1] + 1, int(C.EV["ball_explode"]) - 1)]
    _set_vis(bpy.data.objects.get("P15_Ball_Intact"), intact_wins, tf)
    for nm, ws in (("P15_XRay_EntryBore", x_wins), ("P15_XRay_9mmCavity", [x_wins[0]]), ("P15_XRay_556Bore", [x_wins[1]]), ("P15_XRay_FractureVeins", [x_wins[1]])):
        _set_vis(bpy.data.objects.get(nm), ws, tf)
    # Deepened translucent outer shell + rich darker terracotta-bronze core & darker warm slate filler
    m_shell = V6C.make_full_shell_xray_material("Mat_P15_V6_FullShellXRay", tint_rgb=(0.40, 0.44, 0.48), edge_alpha=0.20, core_alpha=0.025)
    bm_s = bmesh.new(); bmesh.ops.create_uvsphere(bm_s, u_segments=64, v_segments=44, radius=float(C.BALL_RAD))
    for f in bm_s.faces: f.smooth = True
    me_s = bpy.data.meshes.new("Mesh_V6_P15_FullBallXRayShell"); me_s.materials.append(m_shell); bm_s.normal_update(); bm_s.to_mesh(me_s); bm_s.free()
    shell_ob = bpy.data.objects.new("V6_P15_FullBallXRayShell", me_s); shell_ob.location, shell_ob.visible_shadow = Vector(C.BALL_CENTER_WORLD), False
    col.objects.link(shell_ob); _set_vis(shell_ob, x_wins, tf)
    m_res = bpy.data.materials.get("Mat_P15_XRay_ResinCore") or m_shell
    bm_d = bmesh.new(); bmesh.ops.create_uvsphere(bm_d, u_segments=48, v_segments=32, radius=0.0802)
    bmesh.ops.delete(bm_d, geom=[v for v in bm_d.verts if v.co.x > 0.0005], context="VERTS")
    for f in bm_d.faces: f.smooth = True
    me_d = bpy.data.meshes.new("Mesh_V6_P15_InnerCoreRearDome"); me_d.materials.append(m_res); bm_d.normal_update(); bm_d.to_mesh(me_d); bm_d.free()
    dome_ob = bpy.data.objects.new("V6_P15_InnerCoreRearDome", me_d); dome_ob.location, dome_ob.visible_shadow = Vector(C.BALL_CENTER_WORLD), False
    col.objects.link(dome_ob); _set_vis(dome_ob, x_wins, tf)
    for mnm, c0, c1, c2 in (
        ("Mat_P15_XRay_ResinCore", (0.082, 0.075, 0.068, 1.0), (0.128, 0.118, 0.108, 1.0), (0.165, 0.152, 0.140, 1.0)),
        ("Mat_P15_XRay_WeightBlock", (0.165, 0.038, 0.012, 1.0), (0.310, 0.064, 0.018, 1.0), (0.380, 0.095, 0.028, 1.0)),
    ):
        if (mt := bpy.data.materials.get(mnm)) and mt.use_nodes and (ao := next((n for n in mt.node_tree.nodes if n.type == "AMBIENT_OCCLUSION"), None)) and ao.inputs["Color"].is_linked:
            if (m1 := ao.inputs["Color"].links[0].from_node).type == "MIX":
                m1.inputs[7].default_value = c2
                if m1.inputs[6].is_linked and (m0 := m1.inputs[6].links[0].from_node).type == "MIX": m0.inputs[6].default_value, m0.inputs[7].default_value = c0, c1
    if (m_cr := bpy.data.materials.get("Mat_P15_XRay_UrethaneCraterRim")) and m_cr.use_nodes:
        for nd in m_cr.node_tree.nodes:
            if nd.type == "MIX" and nd.data_type == "RGBA": nd.inputs[6].default_value, nd.inputs[7].default_value = (0.045, 0.042, 0.038, 1.0), (0.095, 0.088, 0.080, 1.0)
    # Gate diffuse floodlights off ONLY during X-ray windows so cutaway stays deeply contrasted; keep sculptural X-ray spot
    for lnm, ws in (("L_P15_BallKey", [(1, 396), (559, 648), (703, 912), (1045, f_hs - 1)]), ("L_P15_MacroFill", [(1, 396), (559, 648), (703, 912), (1045, f_hs - 1)]), ("L_P15_HeroKey3800K", [(1, 396), (559, 912), (1045, tf)])):
        _set_vis(bpy.data.objects.get(lnm), ws, tf)
    if (xk := bpy.data.objects.get("L_P15_XRayKey")) is not None and xk.data:
        xk.data.animation_data_clear(); xk.data.color, xk.data.energy = (1.0, 0.94, 0.84), 4.5; _set_vis(xk, x_wins, tf)
    # Gleaming burnished copper (0.95,0.38,0.10), Met=0.98, Rgh=0.14 + 1.8x X-ray scale + dedicated copper specular strips
    for mnm in ("Mat_P15_BulletCopperHero", "Mat_P15_556_BulletCopperHero", "Mat_P15_XRay_9mmMushroom"):
        if (mc := bpy.data.materials.get(mnm)) is None or not mc.use_nodes: continue
        nt = mc.node_tree
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX":
                if not nd.inputs[6].is_linked: nd.inputs[6].default_value = (0.95, 0.38, 0.10, 1.0)
                if not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.68, 0.24, 0.055, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                for lk in list(nd.inputs["Roughness"].links): nt.links.remove(lk)
                nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.98, 0.14
                if "Specular Tint" in nd.inputs and not nd.inputs["Specular Tint"].is_linked: nd.inputs["Specular Tint"].default_value = (1.0, 0.72, 0.42, 1.0)
    b9, cap9, b5 = weapons.get("bullet9") or bpy.data.objects.get("Hero_P15_Bullet9"), bpy.data.objects.get("P15_XRay_9mmMushroomCap"), weapons.get("bullet556") or bpy.data.objects.get("Hero_P15_Bullet556")
    for b_ob, (f0, f1), dx_x, sc_x, sc_mul in ((b9, x_wins[0], 0.0055, 1.80, None), (cap9, x_wins[0], 0.0055, None, 1.55), (b5, x_wins[1], 0.0052, 1.80, None)):
        if b_ob is None or not getattr(b_ob, "animation_data", None) or not b_ob.animation_data.action: continue
        for fc in SA.iter_action_fcurves(b_ob.animation_data.action, getattr(b_ob.animation_data, "action_slot", None)):
            if fc.data_path == "location" and fc.array_index == 0:
                for kp in fc.keyframe_points:
                    if f0 <= kp.co.x <= f1: kp.co.y = dx_x
            elif fc.data_path == "scale" and (sc_x is not None or sc_mul is not None):
                for kp in fc.keyframe_points:
                    if f0 <= kp.co.x <= f1: kp.co.y = sc_x if sc_x is not None else kp.co.y * sc_mul
            fc.update()
    ll_xb = bpy.data.collections.get("LL_V6_XRayBulletsOnly") or bpy.data.collections.new("LL_V6_XRayBulletsOnly")
    for bo in (b9, cap9, b5):
        if bo is not None and bo.name not in ll_xb.objects: ll_xb.objects.link(bo)
    tgt_xb = Vector((0.0, float(C.Y_BALL_CENTER) - 0.04, float(C.Z_LINE)))
    for nm, loc, sz, en, rgb in (("L_V6_XRayBulletSpec", (0.26, float(C.Y_BALL_CENTER) - 0.04, float(C.Z_LINE) + 0.16), (0.30, 0.07), 11.0, (1.0, 0.92, 0.76)), ("L_V6_XRayBulletRim", (0.24, float(C.Y_BALL_CENTER) - 0.04, float(C.Z_LINE) - 0.13), (0.26, 0.06), 5.5, (1.0, 0.78, 0.48))):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", sz[0], sz[1], en, rgb
        lo = bpy.data.objects.new(nm, ld); lo.location, lo.visible_camera = Vector(loc), False
        lo.rotation_euler = (tgt_xb - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_xb
        col.objects.link(lo); _set_vis(lo, x_wins, tf)
    return {"killed_lens_objs": killed, "full_shell": shell_ob.name, "core_dome": dome_ob.name}


def _purge_all_blue_and_warm_grade(scene: Any) -> dict[str, int]:
    """Eliminate 100% of blue/cyan glows, rims, shafts, Mach cone cyan, bokeh & cool Kelvin light washes."""
    base_res, warmed_lights, warmed_mats = V6C.purge_all_blue_effects(scene), 0, 0
    for lo in bpy.data.objects:
        if lo.type != "LIGHT" or not lo.data: continue
        ld, nm = lo.data, lo.name.lower()
        if "eyecatchlight" in nm or "eye_catchlight" in nm:
            if getattr(ld, "use_temperature", False): ld.temperature = 5400.0
            ld.color = (1.0, 0.99, 0.97); continue
        if getattr(ld, "use_temperature", False) and float(getattr(ld, "temperature", 4000.0)) > 5200.0:
            ld.temperature = 4100.0 if ("rim" in nm or "gobo" in nm) else 3400.0; warmed_lights += 1
        if ld.color[2] > ld.color[0] * 1.04: ld.color = (1.0, 0.91, 0.78); warmed_lights += 1
    fx_keys = ("cyan", "bokeh", "neon", "mach", "shaft", "plume", "smoke", "dust", "scoring", "masking", "blue")
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree or not any(k in mat.name.lower() for k in fx_keys): continue
        mnm, touched = mat.name.lower(), False
        for nd in mat.node_tree.nodes:
            if nd.type == "EMISSION":
                c = nd.inputs["Color"].default_value
                if c[2] > c[0] * 1.08 or "cyan" in mnm:
                    nd.inputs["Color"].default_value = (1.0, 0.56, 0.16, 1.0) if ("neon" in mnm or "bokeh" in mnm) else (1.0, 0.92, 0.80, 1.0)
                    if "neon" in mnm and nd.inputs["Strength"].default_value < 0.1: nd.inputs["Strength"].default_value = 4.6
                    touched = True
            elif nd.type in ("BSDF_PRINCIPLED", "VOLUME_PRINCIPLED"):
                for sk_nm in ("Color", "Base Color", "Emission Color"):
                    if sk_nm in nd.inputs and nd.inputs[sk_nm].default_value[2] > nd.inputs[sk_nm].default_value[0] * 1.08:
                        nd.inputs[sk_nm].default_value = (0.78, 0.72, 0.64, 1.0) if any(k in mnm for k in ("smoke", "plume", "dust")) else (1.0, 0.80, 0.56, 1.0)
                        touched = True
        if touched: warmed_mats += 1
    if scene.world and scene.world.use_nodes and scene.world.node_tree:
        for nd in scene.world.node_tree.nodes:
            if nd.type == "BACKGROUND" and not nd.inputs["Color"].is_linked and nd.inputs["Color"].default_value[2] > nd.inputs["Color"].default_value[0] * 1.08:
                nd.inputs["Color"].default_value = (0.026, 0.022, 0.018, 1.0)
    return {**base_res, "warmed_lights": warmed_lights, "warmed_mats": warmed_mats}

def _enforce_bulletcam_dof_and_lighting(camera: Any) -> dict[str, int]:
    """Lock camera f/7.1 cleanly across Shot 1 (20..76) & Shot 2 (730..912) Bullet-Cam flight windows."""
    if camera is None or not camera.data: return {"bulletcam_windows": 0}
    wins = [(20, 76), (730, 912)]
    for f0, f1 in wins: _clear_fcs(camera.data, ("dof.aperture_fstop",), float(f0), float(f1))
    n = V6C.enforce_bulletcam_target_visibility(camera, wins, fstop=7.1, restore_fstop=2.8)
    for fr, fs in ((18, 11.0), (78, 2.0), (728, 7.1), (914, 16.0)):
        camera.data.dof.aperture_fstop = fs; camera.data.dof.keyframe_insert("aperture_fstop", frame=fr)
    if (bk := bpy.data.objects.get("L_P15_BallKey")) is not None and bk.data: bk.data.energy = max(34.0, float(bk.data.energy))
    return {"bulletcam_windows": n}

def _build_headshot_twist_finale(scene: Any, col: Any, hero: dict[str, Any], camera: Any, C: Any) -> dict[str, Any]:
    """Invoke shared V6 non-gore headshot twist (f1226..1296), keep head QUATERNION-safe & pin entry/exit marks."""
    tf, f_hs = int(C.TOTAL_FRAMES), int(C.EV["headshot_fire"]); scene.frame_end = tf
    rig = hero.get("rig"); pb_h = rig.pose.bones.get("head") if rig else None
    scene.frame_set(f_hs); bpy.context.view_layer.update()
    q_pre = pb_h.rotation_quaternion.copy() if pb_h else Quaternion((1.0, 0.0, 0.0, 0.0))
    res = V6HS.build_shocking_headshot_twist(scene, col, rig, C.HERO_HEAD_CENTER, f_shot=f_hs, f_end=tf, cam=camera)
    if rig is not None and pb_h is not None:
        e_snaps: list[tuple[int, Quaternion]] = []; prev_q = q_pre.copy()
        for fr in (f_hs + 2, f_hs + 9, min(tf, f_hs + 24), tf):
            scene.frame_set(fr); bpy.context.view_layer.update()
            qn = (q_pre @ pb_h.rotation_euler.to_quaternion()).normalized()
            if prev_q.dot(qn) < 0.0: qn = -qn
            prev_q = qn.copy(); e_snaps.append((fr, qn))
        _clear_fcs(rig, ('pose.bones["head"].rotation_euler',), 0.0, float(tf + 5)); pb_h.rotation_mode = "QUATERNION"
        for fr, qn in e_snaps: pb_h.rotation_quaternion = qn; pb_h.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        scene.frame_set(f_hs + 2); bpy.context.view_layer.update(); m_h0_inv = (rig.matrix_world @ pb_h.matrix).inverted()
        for mnm, f_on in (("V6_HeadEntryMark", f_hs + 3), ("V6_HeadExitMark", f_hs + 5)):
            if (mk := bpy.data.objects.get(mnm)) is None: continue
            rel = m_h0_inv @ mk.matrix_world.copy()
            for fr in (f_on, f_hs + 9, min(tf, f_hs + 24), tf):
                scene.frame_set(fr); bpy.context.view_layer.update(); mw = (rig.matrix_world @ pb_h.matrix) @ rel
                mk.location, mk.rotation_quaternion = mw.to_translation(), mw.to_quaternion()
                mk.keyframe_insert("location", frame=fr); mk.keyframe_insert("rotation_quaternion", frame=fr)
    if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        ll_hb = bpy.data.collections.get("LL_V6_HeadBulletOnly") or bpy.data.collections.new("LL_V6_HeadBulletOnly")
        if hb.name not in ll_hb.objects: ll_hb.objects.link(hb)
        ld = bpy.data.lights.new("L_V6_HeadBulletGold_Data", type="AREA"); ld.shape, ld.size, ld.energy, ld.color = "DISK", 0.28, 36.0, (1.0, 0.86, 0.54)
        lo = bpy.data.objects.new("L_V6_HeadBulletGold", ld); lo.location, lo.visible_camera = Vector((0.36, 0.42, 1.88)), False
        lo.rotation_euler = (Vector(C.HERO_HEAD_CENTER) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_hb
        col.objects.link(lo); _set_vis(lo, [(f_hs, tf)], tf)
    return res

def apply_p15_v6_upgrade(scene: Any, env: dict[str, Any], weapons: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, animatic: bool = False) -> dict[str, Any]:
    """Master S3-15 V6 Cinema Overhaul (1296f): Head-Shield Grip, Full-Shell X-Ray, Zero Blue, f/7.1 & Headshot."""
    _ = (env, animatic); scene.frame_end = int(C.TOTAL_FRAMES)
    v6_col = bpy.data.collections.get("P15_V6_Upgrade") or bpy.data.collections.new("P15_V6_Upgrade")
    if v6_col.name not in scene.collection.children: scene.collection.children.link(v6_col)
    leg_res, hero_res = _hide_pedestal_and_spare_tail(props, int(C.TOTAL_FRAMES)), _repose_hero_head_shield_and_finale(scene, hero, C)
    xray_res, blue_res = _upgrade_full_shell_xray_teardown(scene, v6_col, weapons, xray, C), _purge_all_blue_and_warm_grade(scene)
    dof_res, hs_res = _enforce_bulletcam_dof_and_lighting(camera), _build_headshot_twist_finale(scene, v6_col, hero, camera, C)
    aud1 = V6C.audit_v6_scene(scene, f_bulletcam=48, f_xray=470, f_headshot=int(C.EV["headshot_fire"]))
    aud2 = V6C.audit_v6_scene(scene, f_bulletcam=820, f_xray=996, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[P15 V6 DONE] 1296f | audit1={aud1['passed']} audit2={aud2['passed']} | crouch={hero_res.get('crouch_off')} | killed_lens={len(xray_res['killed_lens_objs'])}", flush=True)
    return {"legacy": leg_res, "hero": hero_res, "xray": xray_res, "blue": blue_res, "dof": dof_res, "headshot": hs_res, "audit_s1": aud1, "audit_s2": aud2}
