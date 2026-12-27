"""studio_bullet_cinema.py — S3-01 V38 Cinema Engine (Zero-Gap Bullet-Cam, 144-Seg Ribbed Bullet, Glossy Rims & Roll Baker; <= 330L).

Zero-bpy importable in pure-Python `*_contract.py` & `verify_framing_*.py`; Blender helpers import `bpy`/`bmesh` lazily.
"""
from __future__ import annotations

import math
from typing import Any, Callable


def _clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def _lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def _lv(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
def _ss(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)
def _norm3(v: tuple[float, float, float]) -> tuple[float, float, float]:
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); return (v[0] / n, v[1] / n, v[2] / n) if n > 1e-9 else (0.0, 1.0, 0.0)
def _dist3(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _bullet_cam_frame(
    bp: tuple[float, float, float], fwd: tuple[float, float, float], side_sign: float = 1.0,
    side_off: float = 0.049, back_off: float = 0.146, up_off: float = 0.018,
    lead_off: float = 0.140, lens_bc: float = 31.0, tgt_z: float = 0.002,
    target_pos: tuple[float, float, float] | None = None,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Adaptive S3-01 V38 Rear-3/4 Bullet-Cam (ang_bc=18.5deg, bullet NDC X=-0.26, target@0.5..2.5m inside +0.52..+0.68)."""
    f, s = _norm3(fwd), float(side_sign); r = _norm3((f[1], -f[0], 0.0))
    loc = (bp[0] + r[0] * (s * side_off) - f[0] * back_off, bp[1] + r[1] * (s * side_off) - f[1] * back_off, bp[2] + up_off)
    ang_b = math.atan2(side_off, max(0.04, back_off))
    theta = max(0.02, ang_b - math.atan(0.23 * 10.125 / max(18.0, float(lens_bc))))
    if target_pos is not None:
        dx, dy = target_pos[0] - loc[0], target_pos[1] - loc[1]
        d_fwd, d_in = dx * f[0] + dy * f[1], -(dx * r[0] + dy * r[1]) * s
        if d_fwd > 0.05:
            theta_min = max(0.02, ang_b - math.atan(0.26 * 10.125 / max(18.0, float(lens_bc))))
            theta = max(theta_min, min(theta, math.atan2(max(0.0, d_in), d_fwd)))
    tgt_side = side_off - (back_off + lead_off) * math.tan(theta)
    tgt = (bp[0] + r[0] * (s * tgt_side) + f[0] * lead_off, bp[1] + r[1] * (s * tgt_side) + f[1] * lead_off, bp[2] + tgt_z)
    return loc, tgt


def v38_shot1_cam_blend(
    f: float, gun_loc: tuple[float, float, float], gun_tgt: tuple[float, float, float],
    gun_lens: float, gun_fstop: float, bullet_pos_fn: Callable[[float], tuple[float, float, float]],
    beat1a_end: int, f_fire: int = 2, f_whip0: int = 12, f_whip1: int = 22,
    travel_dir: tuple[float, float, float] = (0.0, 1.0, 0.0), side_sign: float = 1.0,
    lens_bc: float = 31.0, fstop_bc: float = 5.6, side_off: float = 0.049, back_off: float = 0.146, up_off: float = 0.018,
) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    """Zero-gap Shot-1 DNA: f=1..12 punchy Glock fire + spring recoil kick -> f=12..22 whip-blend -> f=22..end Hero Bullet-Cam."""
    _ = beat1a_end; ff = float(f)
    k1 = math.exp(-max(0.0, ff - float(f_fire)) * 0.48) * math.sin(max(0.0, ff - float(f_fire)) * 2.4) if float(f_fire) <= ff <= float(f_whip0 + 2) else 0.0
    u_g = _clamp((ff - 1.0) / float(max(1, f_whip0 - 1)), 0.0, 1.0)
    g_loc = (gun_loc[0] - 0.012 * u_g * side_sign, gun_loc[1] + 0.010 * u_g, gun_loc[2] + 0.004 * u_g + 0.005 * k1)
    g_tgt = (gun_tgt[0], gun_tgt[1] + 0.004 * u_g, gun_tgt[2] + 0.003 * k1); g_foc = _dist3(g_loc, g_tgt)
    if ff <= float(f_whip0): return (g_loc, g_tgt, gun_lens, gun_fstop, max(0.03, g_foc), -1.8 * k1)
    bp = bullet_pos_fn(ff); bc_loc, bc_tgt = _bullet_cam_frame(bp, travel_dir, side_sign, side_off, back_off, up_off, lens_bc=lens_bc)
    w = _ss(float(f_whip0), float(f_whip1), ff); w_t = _ss(float(f_whip0), float(f_whip0) + 0.90 * float(f_whip1 - f_whip0), ff)
    r = _norm3((travel_dir[1], -travel_dir[0], 0.0)); arc = 0.070 * math.sin(math.pi * w) * side_sign; loc = _lv(g_loc, bc_loc, w)
    loc = (loc[0] + r[0] * arc, loc[1] + r[1] * arc, loc[2] + 0.010 * math.sin(math.pi * w))
    foc = _lerp(g_foc, _dist3(bc_loc, bp), _ss(float(f_whip0 + 1), float(f_whip1), ff))
    return (loc, _lv(g_tgt, bc_tgt, w_t), _lerp(gun_lens, lens_bc, w), _lerp(gun_fstop, fstop_bc, w), max(0.03, foc), -3.2 * math.sin(math.pi * w) * side_sign - 1.2 * k1)


def v38_shot2_cam_blend(
    f: float, gun_loc: tuple[float, float, float], gun_tgt: tuple[float, float, float],
    gun_lens: float, gun_fstop: float, bullet_pos_fn: Callable[[float], tuple[float, float, float]],
    f_fire: int, f_whip_delay: int = 7, whip_frames: int = 10,
    travel_dir: tuple[float, float, float] = (0.0, 1.0, 0.0), side_sign: float = 1.0,
    lens_bc: float = 31.0, fstop_bc: float = 5.6, side_off: float = 0.049, back_off: float = 0.146, up_off: float = 0.018,
    target_pos: tuple[float, float, float] | None = None,
) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    """Zero-gap Shot-2 DNA: tight recoil kick at f_fire -> fast 10f whip-blend straight into locked Hero Bullet-Cam Chase."""
    ff, fw0 = float(f), float(f_fire + f_whip_delay); fw1 = fw0 + float(whip_frames)
    k2 = math.exp(-max(0.0, ff - float(f_fire)) * 0.48) * math.sin(max(0.0, ff - float(f_fire)) * 2.4) if float(f_fire) <= ff <= fw0 + 2.0 else 0.0
    g_loc, g_tgt = (gun_loc[0], gun_loc[1], gun_loc[2] + 0.005 * k2), (gun_tgt[0], gun_tgt[1], gun_tgt[2] + 0.003 * k2)
    g_foc = _dist3(g_loc, g_tgt)
    if ff <= fw0: return (g_loc, g_tgt, gun_lens, gun_fstop, max(0.03, g_foc), -1.6 * k2)
    bp = bullet_pos_fn(ff); bc_loc, bc_tgt = _bullet_cam_frame(bp, travel_dir, side_sign, side_off, back_off, up_off, lens_bc=lens_bc, target_pos=target_pos)
    w = _ss(fw0, fw1, ff); w_t = _ss(fw0, fw0 + 0.90 * float(whip_frames), ff)
    r = _norm3((travel_dir[1], -travel_dir[0], 0.0)); arc = 0.060 * math.sin(math.pi * w) * side_sign; loc = _lv(g_loc, bc_loc, w)
    loc = (loc[0] + r[0] * arc, loc[1] + r[1] * arc, loc[2] + 0.010 * math.sin(math.pi * w))
    foc = _lerp(g_foc, _dist3(bc_loc, bp), _ss(fw0 + 1.0, fw1, ff))
    return (loc, _lv(g_tgt, bc_tgt, w_t), _lerp(gun_lens, lens_bc, w), _lerp(gun_fstop, fstop_bc, w), max(0.03, foc), -3.0 * math.sin(math.pi * w) * side_sign - 1.0 * k2)


def v38_damped_shakes(f: float, events: tuple[tuple[float, float], ...]) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Crisp damped physical impact shake `(d_loc, d_tgt)` on hits, slams & bullet stops; zero drift after 10f."""
    ff, lx, ly, lz, tx, ty, tz = float(f), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for f0, amp in events:
        if f0 <= ff <= f0 + 10.0:
            dt = ff - f0; j = math.exp(-dt * 0.42) * math.sin(dt * 2.85) * (1.0 - _ss(f0 + 8.0, f0 + 10.0, ff))
            lx += amp * 0.55 * j; ly -= amp * 0.35 * j; lz += amp * 1.00 * j; tx += amp * 0.28 * j; tz += amp * 0.52 * j
    return (lx, ly, lz), (tx, ty, tz)


def v38_rewind_bank_deg(f: float, rw0: int, rw1: int, peak_deg: float = -4.5) -> float:
    """Smooth Hollywood banked camera roll during Rewind chase (`-4.5 deg * sin(pi*u)`)."""
    ff = float(f)
    return 0.0 if (ff < float(rw0) or ff > float(rw1)) else peak_deg * math.sin(math.pi * _clamp((ff - float(rw0)) / float(max(1, rw1 - rw0)), 0.0, 1.0))


def v38_enhance_orbit_dolly(
    loc: tuple[float, float, float], tgt: tuple[float, float, float], u: float,
    orbit_deg: float = 8.0, dolly_m: float = 0.14, arc_z: float = 0.022,
) -> tuple[float, float, float]:
    """Upgrade static tripod beat to sweeping orbital dolly arc strictly around `tgt` (preserves centered framing)."""
    uu = _clamp(float(u), 0.0, 1.0); s = uu * uu * (3.0 - 2.0 * uu) - 0.5; ang = math.radians(orbit_deg * s)
    ca, sa = math.cos(ang), math.sin(ang); vx, vy, vz = loc[0] - tgt[0], loc[1] - tgt[1], loc[2] - tgt[2]
    rx, ry = vx * ca - vy * sa, vx * sa + vy * ca; rad = math.sqrt(rx * rx + ry * ry + vz * vz)
    sc = max(0.35, (rad - dolly_m * s) / max(1e-6, rad))
    return (tgt[0] + rx * sc, tgt[1] + ry * sc, tgt[2] + vz * sc + arc_z * math.sin(math.pi * uu))


def v38_bullet_hero_scale(
    f: float, flight_windows: list[tuple[int, int]] | tuple[tuple[int, int], ...], hero_scale: float = 1.38, ramp: int = 6,
) -> float:
    """Boost 9mm bullet to iconic S3-01 V38 1.38x macro scale in open-air flight, settling cleanly to 1.00x in X-ray/stops."""
    ff, w = float(f), 0.0
    for fa, fb in flight_windows:
        if fa <= ff <= fb:
            wa = _ss(8.0, 16.0, ff) if fa <= 10 else _ss(float(fa), float(min(fb, fa + ramp)), ff)
            w = max(w, wa * (1.0 - _ss(float(max(fa, fb - ramp)), float(fb), ff)))
    return _lerp(1.0, hero_scale, w)


def diopter_focus_lerp(d0: float, d1: float, u: float) -> float:
    """Physical optical-power (1/d) diopter rack-focus interpolation between `d0` and `d1` (meters)."""
    uu = _clamp(float(u), 0.0, 1.0)
    return 1.0 / max(1e-6, (1.0 - uu) / max(1e-4, float(d0)) + uu / max(1e-4, float(d1)))


def loop_handheld_offset(
    f: float, total_frames: int, lens_mm: float,
    amp_m: float = 0.0022, amp_deg: float = 0.18, active: bool = True,
) -> tuple[tuple[float, float, float], float]:
    """Exact loop-periodic 0.45-0.80Hz handheld breathing `(d_loc_m, d_roll_deg)` scaled by `min(1, 50/lens)`."""
    ff, tf = float(f), int(total_frames)
    if not active or tf <= 2 or ff <= 1.0 or ff >= float(tf): return (0.0, 0.0, 0.0), 0.0
    dur = max(1.0, float(tf) / 60.0)
    k1, k2 = max(1, round(0.45 * dur)), max(2, round(0.62 * dur))
    k3 = max(k2 + 1, round(0.80 * dur))
    ph, sc = 2.0 * math.pi * (ff - 1.0) / float(tf - 1), min(1.0, 50.0 / max(10.0, float(lens_mm)))
    am, ad = float(amp_m) * sc, float(amp_deg) * sc
    s1, s2, s3 = math.sin(k1 * ph), math.sin(k2 * ph), math.sin(k3 * ph)
    return (am * (0.62 * s1 + 0.38 * s3), am * 0.45 * (0.55 * s2 - 0.45 * s1), am * (0.58 * s2 + 0.42 * s3)), ad * (0.65 * s1 - 0.35 * s2)


# --- Blender 5.3 Lazy-Imported Builders (144-Seg Ribbed Bullet, Glossy Rim Rig, Roll Camera) ---
def _make_v38_bullet_mats(bullet_obj: Any, prefix: str = "V38Hero", axis: str = "+Y") -> tuple[Any, Any, Any]:
    """V5 physically-based Copper F0/F82 + RADIAL Tangent jacket, pitted lead base & Noise+AO carbon grooves."""
    import bpy  # type: ignore[import-not-found]
    rad_axis = "X" if axis == "+X" else "Y"
    def _nb(name: str):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m, nt, bs
    def _ao(nt: Any, cs: Any, bs: Any, dist: float, lo: float) -> Any:
        ao, mr, mx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value, mr.clamp = 8, True, dist, True; mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, 1.0
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        nt.links.new(ao.outputs["AO"], mr.inputs["Value"]); nt.links.new(cs, mx.inputs[6]); nt.links.new(mr.outputs["Result"], mx.inputs[7]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"]); return ao.outputs["AO"]
    def _mc(nt: Any, fac: Any, c0: tuple[float, ...], c1: tuple[float, ...]) -> Any:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.clamp_factor = "RGBA", True; nt.links.new(fac, mx.inputs[0]); mx.inputs[6].default_value, mx.inputs[7].default_value = c0, c1; return mx.outputs[2]
    def _bmp(nt: Any, h: Any, bs: Any, st: float, d: float) -> None:
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = st, d; nt.links.new(h, b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bs.inputs["Normal"])
    def _rad_tan(nt: Any, bs: Any) -> None:
        t = nt.nodes.new("ShaderNodeTangent"); t.direction_type, t.axis = "RADIAL", rad_axis
        if "Tangent" in bs.inputs: nt.links.new(t.outputs["Tangent"], bs.inputs["Tangent"])

    m_cu, nt, b_cu = _nb(f"Mat_{prefix}_BulletCopperHero")
    tc, mp, n_p, n_f, n_sm = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise"))
    tc.object, mp.inputs["Scale"].default_value = bullet_obj, ((1.5, 32.0, 32.0) if axis == "+X" else (32.0, 1.5, 32.0)); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_p.inputs["Scale"].default_value, n_p.inputs["Detail"].default_value, n_p.inputs["Roughness"].default_value = 28.0, 7.0, 0.68; nt.links.new(tc.outputs["Object"], n_p.inputs["Vector"])
    n_f.inputs["Scale"].default_value, n_f.inputs["Detail"].default_value, n_f.inputs["Roughness"].default_value = 140.0, 8.0, 0.60; nt.links.new(mp.outputs["Vector"], n_f.inputs["Vector"])
    n_sm.inputs["Scale"].default_value, n_sm.inputs["Detail"].default_value, n_sm.inputs["Roughness"].default_value = 14.0, 4.0, 0.55; nt.links.new(tc.outputs["Object"], n_sm.inputs["Vector"])
    mr_p, ma_p, m_f3, mr_r, mr_c = (nt.nodes.new(t) for t in ("ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMapRange"))
    mr_p.clamp, mr_p.inputs["From Min"].default_value, mr_p.inputs["From Max"].default_value = True, 0.34, 0.74; nt.links.new(n_p.outputs["Fac"], mr_p.inputs["Value"])
    ma_p.operation, ma_p.use_clamp, ma_p.inputs[1].default_value = "MULTIPLY_ADD", True, 0.70; m_f3.operation, m_f3.inputs[1].default_value = "MULTIPLY", 0.30
    nt.links.new(mr_p.outputs["Result"], ma_p.inputs[0]); nt.links.new(n_f.outputs["Fac"], m_f3.inputs[0]); nt.links.new(m_f3.outputs["Value"], ma_p.inputs[2])
    _ao(nt, _mc(nt, ma_p.outputs["Value"], (0.972, 0.694, 0.486, 1.0), (0.440, 0.255, 0.140, 1.0)), b_cu, 0.008, 0.48); b_cu.inputs["Metallic"].default_value = 1.0
    if "Specular Tint" in b_cu.inputs: b_cu.inputs["Specular Tint"].default_value = (0.961, 0.969, 0.942, 1.0)
    if "Anisotropic" in b_cu.inputs: b_cu.inputs["Anisotropic"].default_value = 0.52
    _rad_tan(nt, b_cu)
    mr_c.clamp, mr_c.inputs["From Min"].default_value, mr_c.inputs["From Max"].default_value, mr_c.inputs["To Min"].default_value, mr_c.inputs["To Max"].default_value = True, 0.32, 0.72, 0.0, 0.15
    nt.links.new(n_sm.outputs["Fac"], mr_c.inputs["Value"])
    if "Coat Weight" in b_cu.inputs: nt.links.new(mr_c.outputs["Result"], b_cu.inputs["Coat Weight"]); b_cu.inputs["Coat Roughness"].default_value = 0.10
    mr_r.clamp, mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, 0.12, 0.88, 0.11, 0.24
    nt.links.new(ma_p.outputs["Value"], mr_r.inputs["Value"]); nt.links.new(mr_r.outputs["Result"], b_cu.inputs["Roughness"]); _bmp(nt, n_f.outputs["Fac"], b_cu, 0.16, 0.00016)

    m_ld, ntl, b_ld = _nb(f"Mat_{prefix}_BulletLeadBase")
    tcl, vor, nld, mr_ld = (ntl.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
    tcl.object, vor.inputs["Scale"].default_value, nld.inputs["Scale"].default_value, nld.inputs["Detail"].default_value = bullet_obj, 280.0, 140.0, 6.0
    ntl.links.new(tcl.outputs["Object"], vor.inputs["Vector"]); ntl.links.new(tcl.outputs["Object"], nld.inputs["Vector"])
    _ao(ntl, _mc(ntl, vor.outputs["Distance"], (0.072, 0.070, 0.068, 1.0), (0.125, 0.118, 0.108, 1.0)), b_ld, 0.008, 0.50); b_ld.inputs["Metallic"].default_value = 1.0
    if "Specular Tint" in b_ld.inputs: b_ld.inputs["Specular Tint"].default_value = (0.82, 0.82, 0.84, 1.0)
    if "Coat Weight" in b_ld.inputs: b_ld.inputs["Coat Weight"].default_value = 0.0
    mr_ld.clamp, mr_ld.inputs["From Min"].default_value, mr_ld.inputs["From Max"].default_value, mr_ld.inputs["To Min"].default_value, mr_ld.inputs["To Max"].default_value = True, 0.15, 0.85, 0.32, 0.44
    ntl.links.new(nld.outputs["Fac"], mr_ld.inputs["Value"]); ntl.links.new(mr_ld.outputs["Result"], b_ld.inputs["Roughness"]); _bmp(ntl, vor.outputs["Distance"], b_ld, 0.32, 0.00022)

    m_gr, ntg, b_gr = _nb(f"Mat_{prefix}_BulletGrooveDark")
    tcg, ng, mr_gr, sub_ao, add_gr = (ntg.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath"))
    tcg.object, ng.inputs["Scale"].default_value, ng.inputs["Detail"].default_value = bullet_obj, 160.0, 6.0; ntg.links.new(tcg.outputs["Object"], ng.inputs["Vector"])
    ao_g = _ao(ntg, _mc(ntg, ng.outputs["Fac"], (0.065, 0.042, 0.016, 1.0), (0.115, 0.075, 0.030, 1.0)), b_gr, 0.006, 0.28); b_gr.inputs["Metallic"].default_value = 1.0
    if "Specular Tint" in b_gr.inputs: b_gr.inputs["Specular Tint"].default_value = (0.72, 0.66, 0.56, 1.0)
    if "Anisotropic" in b_gr.inputs: b_gr.inputs["Anisotropic"].default_value = 0.35
    _rad_tan(ntg, b_gr)
    mr_gr.clamp, mr_gr.inputs["From Min"].default_value, mr_gr.inputs["From Max"].default_value, mr_gr.inputs["To Min"].default_value, mr_gr.inputs["To Max"].default_value = True, 0.18, 0.82, 0.38, 0.56
    sub_ao.operation, sub_ao.use_clamp, sub_ao.inputs[0].default_value = "SUBTRACT", True, 1.0
    add_gr.operation, add_gr.use_clamp, add_gr.inputs[1].default_value = "MULTIPLY_ADD", True, 0.05
    ntg.links.new(ng.outputs["Fac"], mr_gr.inputs["Value"]); ntg.links.new(ao_g, sub_ao.inputs[1]); ntg.links.new(sub_ao.outputs["Value"], add_gr.inputs[0]); ntg.links.new(mr_gr.outputs["Result"], add_gr.inputs[2])
    ntg.links.new(add_gr.outputs["Value"], b_gr.inputs["Roughness"]); _bmp(ntg, ng.outputs["Fac"], b_gr, 0.16, 0.00014); return m_cu, m_ld, m_gr


def upgrade_to_v38_hero_bullet(
    bullet: Any, bullet_tracker: Any, col: Any, C: Any, axis: str = "+Y", prefix: str = "V38Hero",
    rim_windows: list[tuple[int, int]] | None = None, add_mushroom_sk: str | None = None, centered_y: bool = True,
) -> dict[str, Any]:
    """Upgrade bullet to S3-01 V38 144-seg 3-groove ribbed golden-copper hero bullet + 3 forward light-linked glossy rims."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    import studio_animation as SA  # type: ignore[import-not-found]

    L, R, tf = float(getattr(C, "BULLET_LEN", 0.0158)), float(getattr(C, "BULLET_RAD", getattr(C, "BULLET_RADIUS", 0.00451))), int(getattr(C, "TOTAL_FRAMES", 1440))
    n_seg, twist, hw_g, bv_g, gd_g, y_off = 144, 2.0 * math.pi / 0.24, 0.00018, 0.00005, 0.00030, (0.5 * L if centered_y else 0.0)
    prof: list[tuple[float, float, int]] = [
        (-1.000 * L, 0.785 * R, 0), (-0.996 * L, 0.822 * R, 0), (-0.988 * L, 0.854 * R, 0), (-0.974 * L, 0.874 * R, 0),
        (-0.938 * L, 0.882 * R, 0), (-0.902 * L, 0.884 * R, 0), (-0.894 * L, 0.904 * R, 0), (-0.884 * L, 0.955 * R, 0),
        (-0.874 * L, 0.992 * R, 0), (-0.866 * L, 1.000 * R, 0), (-0.830 * L, 1.000 * R, 0),
    ]
    for g_frac, x_mid in ((-0.78, -0.700), (-0.62, -0.535), (-0.45, -0.390)):
        gc = g_frac * L
        prof.extend([(gc - hw_g - bv_g, R, 0), (gc - hw_g, R - 0.00004, 2), (gc - hw_g * 0.72, R - gd_g, 2), (gc + hw_g * 0.72, R - gd_g, 2), (gc + hw_g, R - 0.00004, 0), (gc + hw_g + bv_g, R, 0), (x_mid * L, R, 0)])
    prof.extend([(-0.346 * L, 1.000 * R, 0), (-0.340 * L, 0.986 * R, 0)] + [(-0.340 * L * (1.0 - u), max(0.025, 0.986 * (max(0.0, 1.0 - (u ** 2.15)) ** 0.48)) * R, 0) for u in (0.12, 0.25, 0.38, 0.50, 0.62, 0.73, 0.83, 0.91, 0.96, 0.99, 1.00)])
    def _pt(av: float, rad: float, ang: float) -> tuple[float, float, float]:
        c, s = rad * math.cos(ang), rad * math.sin(ang); return (av + y_off, c, s) if axis == "+X" else (c, av + y_off, s)

    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); rings = []
    for av, base_r, _mi in prof:
        rw = (_ss(-0.870 * L, -0.845 * L, av) * (1.0 - _ss(-0.370 * L, -0.346 * L, av))) if base_r >= (R - 0.00005) else 0.0
        rings.append([bm.verts.new(_pt(av, base_r + rw * (-0.000095 * _ss(0.20, 0.46, cs) + 0.000018 * math.exp(-((cs - 0.15) / 0.10) ** 2.0)), a)) for s_i in range(n_seg) for a in (2.0 * math.pi * s_i / float(n_seg),) for cs in (math.cos(6.0 * (a - twist * (av + L))),)])
    for i in range(len(rings) - 1):
        u0, u1, mi = _clamp((prof[i][0] + L) / L, 0.0, 1.0), _clamp((prof[i + 1][0] + L) / L, 0.0, 1.0), prof[i][2]
        for s_i in range(n_seg):
            sn = (s_i + 1) % n_seg
            f = bm.faces.new((rings[i][s_i], rings[i][sn], rings[i + 1][sn], rings[i + 1][s_i]) if axis == "+X" else (rings[i][sn], rings[i][s_i], rings[i + 1][s_i], rings[i + 1][sn]))
            f.smooth, f.material_index = True, mi
            for lp, uv in zip(f.loops, ((u0, s_i / n_seg), (u0, (s_i + 1) / n_seg), (u1, (s_i + 1) / n_seg), (u1, s_i / n_seg))): lp[uv_l].uv = uv
    bm.faces.new(rings[-1] if axis == "+X" else list(reversed(rings[-1]))).smooth = True
    brs = [rings[0]] + [[bm.verts.new(_pt(-L, rad, 2.0 * math.pi * s_i / float(n_seg))) for s_i in range(n_seg)] for rad in (0.72 * R, 0.48 * R, 0.22 * R)]
    for i in range(len(brs) - 1):
        for s_i in range(n_seg):
            sn = (s_i + 1) % n_seg
            f = bm.faces.new((brs[i][sn], brs[i][s_i], brs[i + 1][s_i], brs[i + 1][sn]) if axis == "+X" else (brs[i][s_i], brs[i][sn], brs[i + 1][sn], brs[i + 1][s_i])); f.smooth, f.material_index = True, 1
    fc = bm.faces.new(list(reversed(brs[-1])) if axis == "+X" else brs[-1]); fc.smooth, fc.material_index = True, 1; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mats = _make_v38_bullet_mats(bullet, prefix=prefix, axis=axis); me = bpy.data.meshes.new(f"Mesh_{prefix}_RibbedBullet")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    bm.normal_update(); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)

    sk_mush = None
    if add_mushroom_sk:
        bullet.shape_key_add(name="Basis", from_mix=False); sk_mush = bullet.shape_key_add(name=add_mushroom_sk, from_mix=False)
        for idx, v in enumerate(bullet.data.vertices):
            av = float(v.co.x - y_off) if axis == "+X" else float(v.co.y - y_off)
            uc, wc = (float(v.co.y), float(v.co.z)) if axis == "+X" else (float(v.co.x), float(v.co.z))
            ang, rn = math.atan2(wc, uc), _clamp(math.hypot(uc, wc) / R, 0.0, 1.0)
            da = -0.0028 * (_ss(-0.42 * L, 0.0, av) ** 1.30) * (1.0 + rn * 0.09 * math.sin(5.0 * ang + 1.2))
            rsc = 1.0 + 0.42 * _ss(-0.44 * L, -0.20 * L, av) * (1.0 + 0.09 * math.sin(5.0 * ang + 0.7) + 0.06 * math.cos(7.0 * ang - 1.4))
            sk_mush.data[idx].co = Vector((av + y_off + da, uc * rsc, wc * rsc)) if axis == "+X" else Vector((uc * rsc, av + y_off + da, wc * rsc))

    ll_b = bpy.data.collections.get(f"LL_{prefix}_BulletOnly") or bpy.data.collections.new(f"LL_{prefix}_BulletOnly")
    if bullet.name not in ll_b.objects: ll_b.objects.link(bullet)
    rims, wins = [], rim_windows or [(1, tf)]
    if bullet_tracker is not None:
        # Strictly FORWARD of bullet nose along `axis` so dot(N_rear_base, L) < 0 (zero white glare on flat rear lead cap!).
        def _rl(sd: float, fw: float, up: float) -> tuple[float, float, float]:
            return (fw, -sd, up) if axis == "+X" else (sd, fw, up)
        for nm, loc, rgb, en, sz in (
            (f"L_{prefix}_BulletGoldKey", _rl(0.22, 0.12, 0.16), (1.00, 0.84, 0.50), 1.6, (0.14, 0.06)),
            (f"L_{prefix}_BulletTopStrip", _rl(0.02, 0.14, 0.24), (1.00, 0.96, 0.88), 1.3, (0.04, 0.18)),
            (f"L_{prefix}_BulletCoolRim", _rl(-0.20, 0.12, 0.11), (0.68, 0.88, 1.00), 0.9, (0.10, 0.06)),
            (f"L_{prefix}_BulletRearGraze", _rl(0.11, -0.15, 0.14), (0.86, 0.84, 0.80), 0.22, (0.14, 0.14)),
        ):
            ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sz[0], sz[1], rgb, en
            if hasattr(ld, "spread"): ld.spread = math.radians(48.0)
            if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
            lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = bullet_tracker, Vector(loc), False, False, True
            lo.rotation_euler = (-Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_b
            col.objects.link(lo); SA.keyframe_visibility(lo, wins, total_frames=tf); rims.append(lo)
    return {"mats": mats, "mushroom_sk": sk_mush, "rim_lights": rims}


def add_v38_gun_spec_strip(
    col: Any, gun_objs: list[Any], glock_pos: tuple[float, float, float], z_line: float,
    vis_windows: list[tuple[int, int]], tf: int, prefix: str = "V38",
) -> Any:
    """Dedicated S3-01 V38 overhead glossy SpecStrip light-linked strictly to the Glock (crisp top-bevel glint, zero slide bleach)."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    import studio_animation as SA  # type: ignore[import-not-found]

    ll_g = bpy.data.collections.get(f"LL_{prefix}_GlockSpecOnly") or bpy.data.collections.new(f"LL_{prefix}_GlockSpecOnly")
    for o in gun_objs:
        if o is not None and o.type in ("MESH", "FONT") and o.name not in ll_g.objects: ll_g.objects.link(o)
    ld = bpy.data.lights.new(f"L_{prefix}_GlockSpecStrip_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", 0.40, 0.12, (1.00, 0.95, 0.86), 8.5
    if hasattr(ld, "spread"): ld.spread = math.radians(46.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    lo = bpy.data.objects.new(f"L_{prefix}_GlockSpecStrip", ld); lo.location = Vector((glock_pos[0] + 0.36, glock_pos[1] - 0.08, z_line + 0.56))
    lo.rotation_euler = (Vector((glock_pos[0], glock_pos[1] + 0.02, z_line)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = False, False, True
    if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_g
    col.objects.link(lo); SA.keyframe_visibility(lo, vis_windows, total_frames=tf); return lo


def bake_camera_with_roll(
    cam_obj: Any, cam_pose_fn: Callable[[float], Any], tf: int,
    hard_cuts: tuple[int, ...] | list[int] = (), dense_windows: list[tuple[int, int]] | None = None,
) -> None:
    """Universal Blender 5.3 camera baker supporting `roll_deg`, DoF focus/fstop, VERTICAL gate & CONSTANT cuts."""
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]
    import studio_animation as SA  # type: ignore[import-not-found]

    cam_obj.animation_data_clear(); cam_obj.data.animation_data_clear(); cam_obj.rotation_mode = "QUATERNION"
    cam_obj.data.sensor_fit, cam_obj.data.sensor_width, cam_obj.data.sensor_height = "VERTICAL", 36.0, 36.0
    cuts = {int(c) for c in hard_cuts}
    kfs = SA.collect_adaptive_keyframes(tf, list(hard_cuts), base_step=3, dense_windows=dense_windows or [(1, 86)])
    prev_q, prev_fr = None, None
    for fr in kfs:
        if (fr - 1) in cuts or (prev_fr is not None and any(prev_fr <= c < fr for c in cuts)): prev_q = None
        cp = cam_pose_fn(float(fr))
        if isinstance(cp, dict): loc, tgt, lens, fs, foc, roll = cp["loc"], cp["tgt"], float(cp["lens"]), float(cp["fstop"]), float(cp.get("focus", _dist3(cp["loc"], cp["tgt"]))), float(cp.get("roll_deg", 0.0))
        else: loc, tgt, lens, fs, foc, roll = cp[0], cp[1], float(cp[2]), float(cp[3]), (float(cp[4]) if len(cp) > 4 else _dist3(cp[0], cp[1])), (float(cp[5]) if len(cp) > 5 else 0.0)
        v_loc, v_tgt = Vector(loc), Vector(tgt); fwd = (v_tgt - v_loc).normalized(); q = fwd.to_track_quat("-Z", "Y")
        if abs(roll) > 1e-4: q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ q
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q, prev_fr = q.copy(), fr; cam_obj.location, cam_obj.rotation_quaternion = v_loc, q
        cam_obj.keyframe_insert("location", frame=fr); cam_obj.keyframe_insert("rotation_quaternion", frame=fr)
        cam_obj.data.lens, cam_obj.data.dof.aperture_fstop, cam_obj.data.dof.focus_distance = lens, fs, max(0.03, foc)
        cam_obj.data.keyframe_insert("lens", frame=fr); cam_obj.data.keyframe_insert("dof.aperture_fstop", frame=fr); cam_obj.data.keyframe_insert("dof.focus_distance", frame=fr)
    SA.set_fcurve_interp([cam_obj, cam_obj.data], "BEZIER", handle_type="AUTO_CLAMPED")
    if hard_cuts: SA.set_fcurve_interp([cam_obj, cam_obj.data], "CONSTANT", frames=list(hard_cuts))
