"""goyal_hero_rig_facs.py — Goyal S Mo Signature Hero Rig & 20 Sculpted FACS Shape Keys (Blender 5.3)."""
from __future__ import annotations

from typing import Any
import numpy as np

FACS_KEY_NAMES: tuple[str, ...] = (
    "FACS_Wink_R", "FACS_Wink_L", "FACS_Blink_Both", "FACS_EyeWide_L", "FACS_EyeWide_R",
    "FACS_BrowUp_Inner", "FACS_BrowUp_Outer", "FACS_BrowFurrow", "FACS_Smile_Big",
    "FACS_Smirk_Cheeky", "FACS_JawOpen_Gasp", "FACS_CheekSquint_L", "FACS_CheekSquint_R",
    "FACS_NoseScrunch", "FACS_LipPress", "FACS_LipPart_Teeth", "FACS_LipCornerDown",
    "FACS_NostrilFlare", "FACS_CrossEyed_Squint", "FACS_NeckTension",
)

FACS_PRESETS: dict[str, dict[str, float]] = {
    "neutral": {},
    "focused_brace": {"FACS_BrowFurrow": 0.58, "FACS_LipPress": 0.65, "FACS_CheekSquint_L": 0.28, "FACS_CheekSquint_R": 0.28, "FACS_NeckTension": 0.55, "FACS_NostrilFlare": 0.25},
    "shock_hole": {"FACS_EyeWide_L": 0.85, "FACS_EyeWide_R": 0.85, "FACS_BrowUp_Inner": 0.85, "FACS_BrowUp_Outer": 0.58, "FACS_JawOpen_Gasp": 0.68, "FACS_NostrilFlare": 0.55, "FACS_NeckTension": 0.72},
    "relief_peek_wink_r": {"FACS_Wink_R": 1.0, "FACS_EyeWide_L": 0.22, "FACS_BrowUp_Outer": 0.32, "FACS_BrowUp_Inner": 0.22, "FACS_Smirk_Cheeky": 0.68, "FACS_CheekSquint_R": 0.30, "FACS_LipPart_Teeth": 0.16},
    "relief_smirk_payoff": {"FACS_Smirk_Cheeky": 0.92, "FACS_CheekSquint_L": 0.55, "FACS_CheekSquint_R": 0.38, "FACS_BrowUp_Outer": 0.28, "FACS_NostrilFlare": 0.22, "FACS_Smile_Big": 0.22},
    "big_warm_smile": {"FACS_Smile_Big": 1.0, "FACS_CheekSquint_L": 0.65, "FACS_CheekSquint_R": 0.65, "FACS_BrowUp_Inner": 0.25, "FACS_BrowUp_Outer": 0.35, "FACS_LipPart_Teeth": 0.24},
    "eye_pop_shock": {"FACS_EyeWide_L": 1.0, "FACS_EyeWide_R": 1.0, "FACS_BrowUp_Inner": 0.95, "FACS_BrowUp_Outer": 0.90, "FACS_JawOpen_Gasp": 0.92, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 0.80},
    "deadpan_stare": {"FACS_LipCornerDown": 0.95, "FACS_BrowUp_Inner": 0.82, "FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_LipPress": 0.28},
}


def upgrade_goyal_hero_rig(rig: Any, body: Any = None) -> dict[str, Any]:
    """Add 34 studio facial/neck/IK control bones (163 -> 197) + dormant IK/Gaze constraints."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    vl = bpy.context.view_layer
    prev_active = vl.objects.active
    if prev_active and getattr(prev_active, "mode", "OBJECT") != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    rig.hide_viewport = False; rig.hide_set(False)
    for o in vl.objects: o.select_set(False)
    rig.select_set(True); vl.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")

    ebs = rig.data.edit_bones
    p_head, p_jaw = ebs.get("head"), ebs.get("jaw") or ebs.get("head")
    p_neck = ebs.get("neck02") or ebs.get("neck01") or p_head
    p_chest = ebs.get("spine01") or ebs.get("spine03") or ebs.get("root")
    bp = lambda name, attr, fb: getattr(ebs[name], attr).copy() if name in ebs else Vector(fb)
    added, facs_names, ik_names = [], [], []

    def reg(name: str, head: Any, tail: Any, parent: Any, bucket: list[str]) -> Any:
        existed = name in ebs
        eb = ebs[name] if existed else ebs.new(name)
        eb.head, eb.tail, eb.use_connect, eb.use_deform = head.copy(), tail.copy(), False, False
        if parent is not None: eb.parent = parent
        if not existed: added.append(name)
        bucket.append(name); return eb

    root_m = reg("CTRL_Root_Master", Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.22, 0.0)), None, ik_names)
    ey_z = bp("eye.L", "head", (0.03, -0.13, 1.64)).z
    reg("CTRL_Look_Target", Vector((0.0, -0.85, ey_z)), Vector((0.0, -0.95, ey_z)), root_m, ik_names)
    fwd = Vector((0.0, -0.018, 0.0))

    for s, t in ((1.0, "L"), (-1.0, "R")):
        wh, eh = bp(f"wrist.{t}", "head", (s * 0.48, -0.20, 1.09)), bp(f"lowerarm01.{t}", "head", (s * 0.35, -0.02, 1.21))
        ah, kh = bp(f"ankle.{t}" if f"ankle.{t}" in ebs else f"foot.{t}", "head", (s * 0.19, -0.02, 0.07)), bp(f"lowerleg01.{t}", "head", (s * 0.15, -0.03, 0.51))
        for bn, h, tl in ((f"IK_Hand.{t}", wh, wh + Vector((0, -0.08, 0))), (f"Pole_Elbow.{t}", eh + Vector((0, 0.34, 0)), eh + Vector((0, 0.42, 0))),
                          (f"IK_Foot.{t}", ah, ah + Vector((0, -0.10, 0))), (f"Pole_Knee.{t}", kh + Vector((0, -0.36, 0)), kh + Vector((0, -0.44, 0)))):
            reg(bn, h, tl, root_m, ik_names)
        ey = bp(f"eye.{t}", "head", (s * 0.030, -0.130, 1.642))
        bi, bm, bo = bp(f"oculi01.{t}", "tail", (s * 0.016, -0.156, 1.664)), bp(f"oculi01.{t}", "head", (s * 0.034, -0.152, 1.663)), bp(f"oculi02.{t}", "head", (s * 0.055, -0.132, 1.649))
        mc = bp(f"levator04.{t}", "tail", (s * 0.028, -0.144, 1.572))
        cl, clt = bp(f"clavicle.{t}", "head", (s * 0.023, -0.028, 1.432)), bp(f"clavicle.{t}", "tail", (s * 0.112, -0.026, 1.448))
        nl = (ey + mc) * 0.5 + Vector((-s * 0.004, -0.014, -0.012))
        for bname, h, tl, par in (
            (f"lid_crease.{t}", ey + Vector((0, -0.022, 0.008)), ey + Vector((0, -0.040, 0.008)), p_head),
            (f"lid_lower_squint.{t}", ey + Vector((0, -0.020, -0.009)), ey + Vector((0, -0.038, -0.009)), p_head),
            (f"brow_inner.{t}", bi, bi + fwd, p_head), (f"brow_mid.{t}", bm, bm + fwd, p_head), (f"brow_outer.{t}", bo, bo + fwd, p_head),
            (f"cheek_squint.{t}", ey + Vector((s * 0.012, -0.014, -0.026)), ey + Vector((s * 0.012, -0.034, -0.026)), p_head),
            (f"nasolabial.{t}", nl, nl + fwd, p_head), (f"nostril_flare.{t}", Vector((s * 0.015, -0.158, 1.601)), Vector((s * 0.015, -0.174, 1.601)), p_head),
            (f"lip_corner_pull.{t}", mc, mc + fwd, p_head), (f"neck_scm.{t}", Vector((s * 0.038, -0.068, 1.555)), Vector((s * 0.018, -0.088, 1.485)), p_neck),
            (f"clavicle_ctrl.{t}", cl + Vector((0, -0.015, 0.025)), clt + Vector((0, -0.015, 0.025)), p_chest),
        ):
            reg(bname, h, tl, par, facs_names)

    ul, ll = bp("oris05", "tail", (0.0, -0.162, 1.576)), bp("oris01", "tail", (0.0, -0.156, 1.570))
    reg("lip_upper_curl", ul + Vector((0, 0, 0.004)), ul + Vector((0, -0.018, 0.004)), p_head, facs_names)
    reg("lip_lower_curl", ll + Vector((0, 0, -0.005)), ll + Vector((0, -0.018, -0.005)), p_jaw, facs_names)
    bpy.ops.object.mode_set(mode="OBJECT")

    for cname, names in (("Studio_FACS_Ctrl", facs_names), ("Studio_IK_Ctrl", ik_names)):
        coll = rig.data.collections.get(cname) or rig.data.collections.new(cname)
        for n in names:
            if n in rig.data.bones: coll.assign(rig.data.bones[n])

    pbs = rig.pose.bones
    for t in ("L", "R"):
        for bn, tn, pn in ((f"lowerarm02.{t}", f"IK_Hand.{t}", f"Pole_Elbow.{t}"), (f"lowerleg02.{t}", f"IK_Foot.{t}", f"Pole_Knee.{t}")):
            if (pb := pbs.get(bn)) is not None:
                con = pb.constraints.get(f"Studio_IK_{t}") or pb.constraints.new("IK")
                con.name, con.target, con.subtarget, con.pole_target, con.pole_subtarget, con.chain_count, con.influence = f"Studio_IK_{t}", rig, tn, rig, pn, 4, 0.0
        if (pe := pbs.get(f"eye.{t}")) is not None:
            con = pe.constraints.get(f"Studio_Look_{t}") or pe.constraints.new("DAMPED_TRACK")
            con.name, con.target, con.subtarget, con.track_axis, con.influence = f"Studio_Look_{t}", rig, "CTRL_Look_Target", "TRACK_Y", 0.0

    if prev_active is not None: vl.objects.active = prev_active
    return {"total_bones": len(rig.data.bones), "added_bones": len(added), "bone_names": facs_names + ik_names}


# ── Vectorized Anatomical FACS Sculpting Engine ─────────────────────────────
def _v3(x: float, y: float, z: float) -> np.ndarray: return np.array((x, y, z), dtype=np.float32)
def _m(w: np.ndarray, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> np.ndarray: return w[:, None] * _v3(dx, dy, dz)
def _cstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray: return 0.5 - 0.5 * np.cos(np.pi * np.clip((x - e0) / (e1 - e0), 0.0, 1.0))

def _cos3(co: np.ndarray, ctr: np.ndarray, rad: tuple[float, float, float]) -> np.ndarray:
    r = np.clip(np.linalg.norm((co - ctr) / np.array(rad, dtype=np.float32), axis=1), 0.0, 1.0)
    return 0.5 * (1.0 + np.cos(np.pi * r))

def _g3(co: np.ndarray, ctr: np.ndarray, sig: tuple[float, float, float]) -> np.ndarray:
    d = (co - ctr) / np.array(sig, dtype=np.float32)
    return np.exp(-0.5 * np.sum(d * d, axis=1))

def _eye_wrap(ref: np.ndarray, delta: np.ndarray, eye_c: np.ndarray, lid_w: np.ndarray) -> np.ndarray:
    """Wrap front eyelid verts smoothly over eyeball curvature (zero cornea poke-through or socket blowup)."""
    r0, v1 = np.linalg.norm(ref - eye_c, axis=1), (ref + delta) - eye_c
    r1 = np.linalg.norm(v1, axis=1)
    r_req = np.where(r0 >= 0.0130, np.maximum(r0, 0.0150), r0)
    m = (lid_w > 0.03) & (v1[:, 1] < -0.002) & (r1 < r_req)
    if np.any(m):
        push = np.minimum(0.0048, (r_req[m] - r1[m]) * _cstep(0.03, 0.55, lid_w[m]))
        delta[m] += (v1[m] / np.maximum(r1[m, None], 1e-6)) * push[:, None]
    return delta

def _dental_guard(ref: np.ndarray, delta: np.ndarray, L: dict[str, np.ndarray]) -> np.ndarray:
    """Prevent outer/front lip vertices from clipping backward into teeth enamel across all mouth shapes."""
    mz, ax = float(L["mouth"][2]), np.abs(ref[:, 0] + delta[:, 0])
    y_teeth = -0.1499 + 0.0155 * np.clip(ax / 0.031, 0.0, 1.25) ** 2
    y_lim = np.minimum(y_teeth - 0.0008, np.maximum(ref[:, 1], y_teeth - 0.0026))
    env = _cos3(ref, L["mouth"] + _v3(0.0, 0.008, 0.0), (0.052, 0.038, 0.034))
    y_new = ref[:, 1] + delta[:, 1]
    hit = (env > 0.02) & (delta[:, 1] > 0.0) & (ref[:, 1] < y_teeth) & (y_new > y_lim) & (np.abs(ref[:, 2] - mz) < 0.025)
    if np.any(hit): delta[hit, 1] -= (y_new[hit] - y_lim[hit]) * np.clip(env[hit] * 3.0, 0.0, 1.0)
    return delta

def _crows_feet(co: np.ndarray, corner: np.ndarray, s: float, amp: float) -> np.ndarray:
    dx, dz = s * (co[:, 0] - corner[0]), co[:, 2] - corner[2]
    r, ang = np.hypot(dx, dz), np.arctan2(dz, np.maximum(dx, 1e-5))
    env = _cstep(0.0015, 0.0075, dx) * (1.0 - _cstep(0.014, 0.026, r)) * (1.0 - _cstep(0.45, 0.88, np.abs(ang))) * (1.0 - _cstep(0.012, 0.024, np.abs(co[:, 1] - corner[1])))
    return -amp * env * np.sin(3.0 * np.pi * (ang / 0.82))

def _nasolabial_y(co: np.ndarray, p0: np.ndarray, p1: np.ndarray, s: float, amp: float) -> np.ndarray:
    seg = p1 - p0; L = float(np.hypot(seg[0], seg[2])) + 1e-6; rx, rz = co[:, 0] - p0[0], co[:, 2] - p0[2]
    u, dp = (rx * seg[0] + rz * seg[2]) / (L * L), (rx * s * abs(seg[2]) + rz * abs(seg[0])) / L
    along = _cstep(-0.10, 0.16, u) * (1.0 - _cstep(0.84, 1.16, u)) * np.exp(-0.5 * ((co[:, 1] - 0.5 * (p0[1] + p1[1])) / 0.018) ** 2)
    return amp * along * (0.75 * np.exp(-0.5 * (dp / 0.0044) ** 2) - np.exp(-0.5 * ((dp - 0.0070) / 0.0058) ** 2))

def _landmarks(rig: Any, body: Any) -> dict[str, np.ndarray]:
    xform, bs = body.matrix_world.inverted() @ rig.matrix_world, rig.data.bones
    def pt(name: str, attr: str, fb: tuple[float, float, float]) -> np.ndarray:
        if (b := bs.get(name)) is None: return _v3(*fb)
        w = xform @ getattr(b, attr); return _v3(w.x, w.y, w.z)
    ecl = pt("eye.L", "head_local", (0.0294, -0.1298, 1.6422)) + _v3(0.001, -0.006, -0.0005)
    ecr = pt("eye.R", "head_local", (-0.0294, -0.1298, 1.6422)) + _v3(-0.001, -0.006, -0.0005)
    ul, ll = pt("oris05", "tail_local", (0.0, -0.1621, 1.5760)), pt("oris01", "tail_local", (0.0, -0.1560, 1.5703))
    return {
        "eye_cl": ecl, "eye_cr": ecr, "ulid_l": ecl + _v3(0, -0.013, 0.007), "ulid_r": ecr + _v3(0, -0.013, 0.007),
        "llid_l": ecl + _v3(0, -0.011, -0.007), "llid_r": ecr + _v3(0, -0.011, -0.007),
        "ecorn_l": ecl + _v3(0.016, -0.004, -0.001), "ecorn_r": ecr + _v3(-0.016, -0.004, -0.001),
        "cheek_l": ecl + _v3(0.011, -0.008, -0.028), "cheek_r": ecr + _v3(-0.011, -0.008, -0.028),
        "bi_l": pt("oculi01.L", "tail_local", (0.016, -0.156, 1.664)), "bi_r": pt("oculi01.R", "tail_local", (-0.016, -0.156, 1.664)),
        "bm_l": pt("oculi01.L", "head_local", (0.034, -0.152, 1.663)), "bm_r": pt("oculi01.R", "head_local", (-0.034, -0.152, 1.663)),
        "bo_l": pt("oculi02.L", "head_local", (0.055, -0.132, 1.649)), "bo_r": pt("oculi02.R", "head_local", (-0.055, -0.132, 1.649)),
        "u_lip": ul, "l_lip": ll, "mouth": 0.5 * (ul + ll),
        "mc_l": pt("levator04.L", "tail_local", (0.0285, -0.1439, 1.5720)), "mc_r": pt("levator04.R", "tail_local", (-0.0285, -0.1439, 1.5720)),
        "chin": pt("special04", "head_local", (0.0, -0.1209, 1.5219)) + _v3(0, -0.028, 0.014), "nose": pt("special03", "tail_local", (0.0, -0.175, 1.606)),
        "ala_l": pt("levator06.L", "tail_local", (0.0159, -0.1497, 1.6069)) + _v3(0, -0.008, -0.006),
        "ala_r": pt("levator06.R", "tail_local", (-0.0159, -0.1497, 1.6069)) + _v3(0, -0.008, -0.006),
        "neck": pt("neck02", "head_local", (0.0, -0.020, 1.527)),
    }


def build_goyal_facs_shapekeys(body: Any, rig: Any) -> list[str]:
    """Build 20 sculpted millimeter-accurate FACS shape keys on `body` (works at 19k or 76k verts)."""
    if not body.data.shape_keys: body.shape_key_add(name="Basis", from_mix=False)
    kbs, n = body.data.shape_keys.key_blocks, len(body.data.vertices)
    basis = np.empty(n * 3, dtype=np.float32); kbs[0].data.foreach_get("co", basis); basis = basis.reshape(-1, 3)

    ref = basis.copy()
    for kb in kbs[1:]:
        if (not kb.name.startswith("FACS_")) and abs(kb.value) > 1e-6:
            buf = np.empty(n * 3, dtype=np.float32); kb.data.foreach_get("co", buf)
            ref += float(kb.value) * (buf.reshape(-1, 3) - basis)

    L = _landmarks(rig, body)
    front = _cstep(-0.082, -0.116, ref[:, 1])
    z_seam = L["mouth"][2] - 0.0022 * np.clip(ref[:, 0] / 0.027, -1.3, 1.3) ** 2
    w_up, w_up_soft = _cstep(z_seam - 0.0024, z_seam + 0.0032, ref[:, 2]), _cstep(z_seam - 0.0036, z_seam + 0.0040, ref[:, 2])
    w_lo, w_lo_soft = 1.0 - w_up, 1.0 - w_up_soft

    def ul_w(k: str, sx: float = 0.0155, sz: float = 0.0095) -> np.ndarray:
        return _g3(ref, L[f"ulid_{k}"], (sx, 0.018, sz)) * _cstep(L[f"eye_c{k}"][2] - 0.004, L[f"eye_c{k}"][2] + 0.004, ref[:, 2]) * front

    def ll_w(k: str, sx: float = 0.0155, sz: float = 0.0085, ctr: np.ndarray | None = None) -> np.ndarray:
        return _g3(ref, L[f"llid_{k}"] if ctr is None else ctr, (sx, 0.018, sz)) * (1.0 - _cstep(L[f"eye_c{k}"][2] - 0.003, L[f"eye_c{k}"][2] + 0.003, ref[:, 2])) * front

    def wink(s: float) -> np.ndarray:
        k = "l" if s > 0 else "r"; wu, wl = ul_w(k), ll_w(k)
        d = _m(wu, dz=-0.0112) + _m(wl, dz=0.0030) + _m(_cos3(ref, L[f"cheek_{k}"], (0.040, 0.032, 0.030)) * front, dy=-0.0022, dz=0.0048) + _m(_cos3(ref, L[f"bo_{k}"], (0.030, 0.028, 0.019)) * front, dz=-0.0030)
        d[:, 1] += _crows_feet(ref, L[f"ecorn_{k}"], s, 0.00078) * front
        return _eye_wrap(ref, d, L[f"eye_c{k}"], np.maximum(wu, wl))

    def wide(s: float) -> np.ndarray:
        k = "l" if s > 0 else "r"; ec, ulc, llc = L[f"eye_c{k}"], L[f"ulid_{k}"], L[f"llid_{k}"]
        wu = _cos3(ref, ulc, (0.021, 0.024, 0.0155)) * _cstep(ec[2] - 0.0025, ec[2] + 0.0040, ref[:, 2]) * front
        w_sulc = _cos3(ref, ulc + _v3(0.0, 0.001, 0.0075), (0.025, 0.025, 0.015)) * _cstep(ec[2] + 0.003, ec[2] + 0.009, ref[:, 2]) * front
        wl = _cos3(ref, llc, (0.0185, 0.022, 0.0115)) * (1.0 - _cstep(ec[2] - 0.0045, ec[2] + 0.0015, ref[:, 2])) * front
        return _eye_wrap(ref, _m(wu, dy=0.0016, dz=0.0046) + _m(w_sulc, dy=0.0007, dz=0.0020) + _m(wl, dy=0.0005, dz=-0.0014), ec, np.maximum(wu, wl))

    def cheek_sq(s: float) -> np.ndarray:
        k = "l" if s > 0 else "r"
        wl = _cos3(ref, L[f"llid_{k}"], (0.024, 0.024, 0.015)) * (1.0 - _cstep(L[f"eye_c{k}"][2] - 0.003, L[f"eye_c{k}"][2] + 0.003, ref[:, 2])) * front
        w_apple = _cos3(ref, L[f"cheek_{k}"] + _v3(s * 0.004, -0.002, 0.004), (0.044, 0.036, 0.034)) * front
        d = _m(w_apple, dx=s * 0.0016, dy=-0.0034, dz=0.0056) + _m(wl, dy=-0.0005, dz=0.0032)
        d[:, 1] += _crows_feet(ref, L[f"ecorn_{k}"], s, 0.00072) * front
        return _eye_wrap(ref, d, L[f"eye_c{k}"], wl)

    deltas: dict[str, np.ndarray] = {
        "FACS_Wink_R": wink(-1.0), "FACS_Wink_L": wink(1.0), "FACS_EyeWide_L": wide(1.0), "FACS_EyeWide_R": wide(-1.0),
        "FACS_CheekSquint_L": cheek_sq(1.0), "FACS_CheekSquint_R": cheek_sq(-1.0),
    }

    d = np.zeros_like(ref)  # 3. Blink_Both
    for k in ("l", "r"):
        wu, wl = ul_w(k), ll_w(k, 0.015, 0.008)
        d = _eye_wrap(ref, d + _m(wu, dz=-0.0105) + _m(wl, dz=0.0016), L[f"eye_c{k}"], np.maximum(wu, wl))
    deltas["FACS_Blink_Both"] = d

    zb = 0.5 * (L["bi_l"][2] + L["bi_r"][2])  # 6-8. Brows + arched organic forehead surprise/worry wrinkles
    z_arch = (ref[:, 2] - zb) - 0.0030 * np.clip(ref[:, 0] / 0.045, -1.3, 1.3) ** 2
    fh_env = _cstep(0.005, 0.015, z_arch) * (1.0 - _cstep(0.034, 0.048, z_arch)) * front
    fh_wave = fh_env * np.sin(2.0 * np.pi * z_arch / 0.0115)
    w_bi_l, w_bi_r = _cos3(ref, L["bi_l"], (0.036, 0.036, 0.028)) * front, _cos3(ref, L["bi_r"], (0.036, 0.036, 0.028)) * front
    w_fh_in = 1.0 - _cstep(0.022, 0.050, np.abs(ref[:, 0]))
    deltas["FACS_BrowUp_Inner"] = _m(np.minimum(1.0, w_bi_l + w_bi_r), dy=-0.0006, dz=0.0068) + _m(w_bi_l, dx=-0.0008) + _m(w_bi_r, dx=0.0008) + _m(fh_wave * w_fh_in, dy=-0.00088) + _m(fh_env * w_fh_in, dz=0.0012)
    w_bo = np.minimum(1.0, (_cos3(ref, L["bo_l"], (0.036, 0.034, 0.024)) + _cos3(ref, L["bo_r"], (0.036, 0.034, 0.024)) + 0.48 * (_cos3(ref, L["bm_l"], (0.028, 0.028, 0.022)) + _cos3(ref, L["bm_r"], (0.028, 0.028, 0.022)))) * front)
    w_fh_out = _cstep(0.012, 0.032, np.abs(ref[:, 0])) * (1.0 - _cstep(0.044, 0.066, np.abs(ref[:, 0])))
    deltas["FACS_BrowUp_Outer"] = _m(w_bo, dy=-0.0004, dz=0.0064) + _m(fh_wave * w_fh_out, dy=-0.00078) + _m(fh_env * w_fh_out, dz=0.0010)
    deltas["FACS_BrowFurrow"] = sum((_m(_cos3(ref, L[f"bi_{k}"], (0.028, 0.028, 0.020)) * front, dx=-s * 0.0036, dz=-0.0030) for s, k in ((1.0, "l"), (-1.0, "r"))), _m(_cos3(ref, _v3(0.0, L["bi_l"][1], zb + 0.003), (0.022, 0.024, 0.018)) * front * np.cos(2.0 * np.pi * ref[:, 0] / 0.0125), dy=0.00085))

    c_u, c_l = 1.0 - _cstep(0.014, 0.030, np.abs(ref[:, 0])), 1.0 - _cstep(0.009, 0.024, np.abs(ref[:, 0]))
    d = _m(_cos3(ref, L["u_lip"], (0.027, 0.022, 0.014)) * c_u * w_up * front, dy=-0.0008, dz=0.0028) + _m(_cos3(ref, L["l_lip"], (0.024, 0.022, 0.015)) * c_l * w_lo * front, dy=-0.0003, dz=-0.0016)
    for s, k in ((1.0, "l"), (-1.0, "r")):  # 9. Smile_Big (fuller warm zygomatic cheek apple + crow's-feet + clean U-arc)
        w_mc = _cos3(ref, L[f"mc_{k}"], (0.033, 0.028, 0.024)) * _cstep(0.004, 0.028, s * ref[:, 0]) * front
        w_apple = _cos3(ref, L[f"cheek_{k}"] + _v3(s * 0.004, -0.002, 0.004), (0.044, 0.036, 0.034)) * front
        wl_s = _cos3(ref, L[f"llid_{k}"], (0.023, 0.023, 0.014)) * (1.0 - _cstep(L[f"eye_c{k}"][2] - 0.003, L[f"eye_c{k}"][2] + 0.003, ref[:, 2])) * front
        d += _m(w_mc, dx=s * 0.0046, dy=0.0024, dz=0.0118) + _m(w_apple, dx=s * 0.0018, dy=-0.0035, dz=0.0060) + _m(wl_s, dy=-0.0004, dz=0.0024)
        d[:, 1] += (_nasolabial_y(ref, L[f"ala_{k}"], L[f"mc_{k}"] + _v3(s * 0.005, 0.0, 0.002), s, 0.0021) + _crows_feet(ref, L[f"ecorn_{k}"], s, 0.00074)) * front
        d = _eye_wrap(ref, d, L[f"eye_c{k}"], wl_s)
    deltas["FACS_Smile_Big"] = _dental_guard(ref, d, L)

    d = (_m(_cos3(ref, L["mc_l"], (0.030, 0.028, 0.023)) * _cstep(0.003, 0.027, ref[:, 0]) * front, dx=0.0035, dy=0.0026, dz=0.0095)
         + _m(_cos3(ref, L["mc_r"], (0.027, 0.026, 0.021)) * _cstep(0.003, 0.027, -ref[:, 0]) * front, dx=-0.0012, dy=0.0016, dz=0.0040)
         + _m(_cos3(ref, L["cheek_l"], (0.038, 0.032, 0.028)) * front, dy=-0.0018, dz=0.0034)
         + _m(_cos3(ref, L["mc_l"] + _v3(0.011, 0.005, 0.004), (0.011, 0.016, 0.011)) * front, dy=0.0010))
    d[:, 1] += _nasolabial_y(ref, L["ala_l"], L["mc_l"] + _v3(0.005, 0.0, 0.002), 1.0, 0.0011) * front
    deltas["FACS_Smirk_Cheeky"] = _dental_guard(ref, d, L)

    w_jaw = np.minimum(1.0, (_cos3(ref, L["l_lip"], (0.038, 0.034, 0.032)) + 0.90 * _cos3(ref, L["chin"], (0.046, 0.040, 0.042))) * w_lo_soft * front)
    chin_arc = 1.0 - _cstep(L["l_lip"][2] - 0.016, L["l_lip"][2] - 0.004, ref[:, 2])
    d = _m(w_jaw, dz=-0.0112) + _m(w_jaw * chin_arc, dy=0.0024) + _m(_cos3(ref, L["u_lip"], (0.025, 0.022, 0.013)) * c_u * w_up_soft * front, dy=-0.0006, dz=0.0020)
    for s, k in ((1.0, "l"), (-1.0, "r")):  # 11. JawOpen_Gasp (natural cheek elongation + rounded oval shock)
        d += _m(_cos3(ref, L[f"mc_{k}"], (0.028, 0.026, 0.024)) * front, dx=-s * 0.0023, dy=0.0008, dz=-0.0044) + _m(_cos3(ref, 0.55 * L[f"cheek_{k}"] + 0.45 * L[f"mc_{k}"], (0.040, 0.034, 0.044)) * front, dx=-s * 0.0014, dy=0.0008, dz=-0.0038)
    deltas["FACS_JawOpen_Gasp"] = _dental_guard(ref, d, L)

    nb = L["nose"] + _v3(0.0, 0.012, 0.016); wn = _g3(ref, nb, (0.018, 0.020, 0.016)) * front
    deltas["FACS_NoseScrunch"] = _m(wn, dz=0.0022) + _m(_g3(ref, L["u_lip"] + _v3(0.0, 0.0, 0.006), (0.018, 0.018, 0.011)) * w_up * front, dz=0.0026) + _m(wn * np.sin(2.0 * np.pi * (ref[:, 2] - nb[2]) / 0.0075), dy=-0.00050)

    wu, wl = _cos3(ref, L["u_lip"], (0.032, 0.024, 0.014)) * w_up * front, _cos3(ref, L["l_lip"], (0.032, 0.024, 0.015)) * w_lo * front
    deltas["FACS_LipPress"] = _dental_guard(ref, _m(wu, dy=0.0015, dz=-0.0014) + _m(wl, dy=0.0014, dz=0.0016) + _m(_cos3(ref, L["chin"], (0.030, 0.028, 0.020)) * front, dy=-0.0010, dz=0.0016), L)
    deltas["FACS_LipPart_Teeth"] = _dental_guard(ref, _m(wu, dy=-0.0008, dz=0.0024) + _m(wl, dy=0.0002, dz=-0.0021), L)
    d_down = _m(_cos3(ref, L["u_lip"], (0.023, 0.020, 0.011)) * c_u * w_up * front, dy=0.0004, dz=-0.0011) + _m(_cos3(ref, L["l_lip"] + _v3(0.0, 0.0, -0.004), (0.023, 0.020, 0.013)) * c_l * w_lo * front, dy=-0.0005, dz=0.0009)
    for s, k in ((1.0, "l"), (-1.0, "r")):  # 17. LipCornerDown (clean flat-line downturned soul-crushed mouth)
        d_down += _m(_cos3(ref, L[f"mc_{k}"], (0.029, 0.026, 0.024)) * front, dx=s * 0.0014, dy=0.0008, dz=-0.0056) + _m(_cos3(ref, L[f"mc_{k}"] + _v3(s * 0.004, 0.004, -0.016), (0.026, 0.026, 0.024)) * front, dy=0.0006, dz=-0.0021)
    deltas["FACS_LipCornerDown"] = _dental_guard(ref, d_down, L)
    deltas["FACS_NostrilFlare"] = sum((_m(_cos3(ref, L[f"ala_{k}"], (0.014, 0.016, 0.013)) * front, dx=s * 0.0018, dy=-0.0008, dz=0.0009) for s, k in ((1.0, "l"), (-1.0, "r"))), np.zeros_like(ref))

    d = _m(_g3(ref, _v3(0.0, L["bi_l"][1], zb - 0.006), (0.014, 0.016, 0.011)) * front, dz=-0.0012)
    for s, k in ((1.0, "l"), (-1.0, "r")):  # 19. CrossEyed_Squint
        wl, wu = ll_w(k, 0.014, 0.008, L[f"llid_{k}"] + _v3(-s * 0.005, 0.0, 0.0)), ul_w(k, 0.014, 0.008)
        d = _eye_wrap(ref, d + _m(wl, dz=0.0024) + _m(wu, dz=-0.0016), L[f"eye_c{k}"], np.maximum(wl, wu))
    deltas["FACS_CrossEyed_Squint"] = d

    nz = L["neck"][2]  # 20. NeckTension (SCM tendon ridges on front neck skin)
    t_u = np.clip((ref[:, 2] - (nz - 0.055)) / 0.105, 0.0, 1.0)
    env = _cstep(nz - 0.065, nz - 0.038, ref[:, 2]) * (1.0 - _cstep(nz + 0.038, nz + 0.065, ref[:, 2]))
    d = _m(_g3(ref, _v3(0.0, -0.090, nz - 0.020), (0.014, 0.022, 0.030)), dy=0.0010)
    for s in (1.0, -1.0):
        w_scm = env * np.exp(-0.5 * ((ref[:, 0] - s * (0.018 + 0.030 * t_u)) / 0.011) ** 2 - 0.5 * ((ref[:, 1] - (-0.088 + 0.024 * t_u)) / 0.026) ** 2)
        d += _m(w_scm, dx=s * 0.0007, dy=-0.0025)
    deltas["FACS_NeckTension"] = d

    for name in FACS_KEY_NAMES:
        kb = kbs.get(name) or body.shape_key_add(name=name, from_mix=False)
        kb.slider_min, kb.slider_max, kb.value = 0.0, 1.5, 0.0
        kb.data.foreach_set("co", np.nan_to_num(basis + deltas[name], nan=0.0).astype(np.float32).ravel())
    body.data.update()
    return list(FACS_KEY_NAMES)


# ── Expression Animation Helpers (Blender 5.3 Slotted Actions) ──────────────

def apply_facs_preset(body: Any, preset_name: str, scale: float = 1.0) -> dict[str, float]:
    """Immediately apply a named FACS preset to `body` without inserting keyframes."""
    if preset_name not in FACS_PRESETS: raise KeyError(f"Unknown FACS preset {preset_name!r}")
    kbs = body.data.shape_keys.key_blocks if body.data.shape_keys else None
    if kbs is None: return {}
    preset, applied = FACS_PRESETS[preset_name], {}
    for name in FACS_KEY_NAMES:
        if (kb := kbs.get(name)) is not None:
            v = max(kb.slider_min, min(kb.slider_max, float(preset.get(name, 0.0)) * float(scale)))
            kb.value, applied[name] = v, v
    return applied


def keyframe_facs_values(body: Any, weights_dict: dict[str, float], frame: int) -> int:
    """Keyframe explicit FACS shape key weights at `frame` with smooth Blender 5.3 Bezier handles."""
    sk = getattr(body.data, "shape_keys", None)
    if sk is None: return 0
    kbs, count, f_int = sk.key_blocks, 0, int(frame)
    for name, raw_val in weights_dict.items():
        if (kb := kbs.get(name)) is not None:
            kb.value = max(kb.slider_min, min(kb.slider_max, float(raw_val)))
            kb.keyframe_insert(data_path="value", frame=f_int); count += 1
    ad = getattr(sk, "animation_data", None)
    if ad is not None and ad.action is not None:
        try:
            from studio_animation import iter_action_fcurves
            fcs = iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        except Exception:
            fcs = [fc for ly in getattr(ad.action, "layers", []) for st in getattr(ly, "strips", [])
                   for bg in getattr(st, "channelbags", []) for fc in getattr(bg, "fcurves", [])]
        for fc in fcs:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == f_int:
                    kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    return count


def keyframe_facs_preset(body: Any, preset_name: str, frame: int, scale: float = 1.0) -> int:
    """Keyframe all 20 FACS shape keys for `preset_name` (zeroing unused keys) at `frame`."""
    if preset_name not in FACS_PRESETS: raise KeyError(f"Unknown FACS preset {preset_name!r}")
    preset = FACS_PRESETS[preset_name]
    return keyframe_facs_values(body, {n: float(preset.get(n, 0.0)) * float(scale) for n in FACS_KEY_NAMES}, frame)
