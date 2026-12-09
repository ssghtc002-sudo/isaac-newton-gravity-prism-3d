"""gen_sfx.py — V5 Real-Sample Layered Hollywood Sound Design (`±1f` to `C.EV`, <= 300 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, fftconvolve, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import nuke_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: float) -> int:
    return int(round((float(frame) / C.FPS) * SR))


def _t(dur: float) -> np.ndarray:
    return np.linspace(0.0, dur, max(8, int(round(dur * SR))), endpoint=False, dtype=np.float32)


def _wn(rng: np.random.Generator, n: int) -> np.ndarray:
    return rng.standard_normal(n).astype(np.float32)


def _flt(x: np.ndarray, cut: float | list[float], btype: str, order: int = 3) -> np.ndarray:
    wn = [min(0.99, max(1e-4, c / (SR * 0.5))) for c in cut] if isinstance(cut, list) else min(0.99, max(1e-4, cut / (SR * 0.5)))
    b, a = butter(order, wn, btype=btype)
    if x.ndim == 2:
        return np.stack([filtfilt(b, a, x[:, 0]), filtfilt(b, a, x[:, 1])], axis=1).astype(np.float32)
    return filtfilt(b, a, x).astype(np.float32)


def _ramp(n: int, atk_ms: float = 2.0, rel_ms: float = 10.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na, nr = min(n // 2, max(1, int(atk_ms * 1e-3 * SR))), min(n // 2, max(1, int(rel_ms * 1e-3 * SR)))
    env[:na], env[-nr:] = np.linspace(0.0, 1.0, na, dtype=np.float32), np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return env


def _load_wav(name: str, t0: float = 0.0, t1: float | None = None, rate: float = 1.0, rev: bool = False) -> np.ndarray:
    """Load stereo CC0/PD sample, trim lead silence accurately, pitch-shift via np.interp."""
    with wave.open(str(SAMPLES_DIR / name), "rb") as wf:
        ch, sr_in, nf = wf.getnchannels(), wf.getframerate(), wf.getnframes()
        raw = np.frombuffer(wf.readframes(nf), dtype=np.int16).astype(np.float32) / 32768.0
    st = raw.reshape(-1, ch)[:, :2] if ch > 1 else np.stack([raw, raw], axis=1)
    i0 = max(0, int(round(t0 * sr_in)))
    i1 = st.shape[0] if t1 is None else min(st.shape[0], int(round(t1 * sr_in)))
    seg = st[i0 : max(i0 + 8, i1)].copy()
    if rev:
        seg = seg[::-1].copy()
    n_out = max(8, int(round(seg.shape[0] / (float(rate) * (sr_in / float(SR))))))
    xs, ix = np.linspace(0.0, seg.shape[0] - 1, n_out, dtype=np.float64), np.arange(seg.shape[0], dtype=np.float64)
    out = np.stack([np.interp(xs, ix, seg[:, 0]), np.interp(xs, ix, seg[:, 1])], axis=1).astype(np.float32)
    return out * _ramp(out.shape[0], 1.5, 8.0)[:, None]


def _stretch_st(sig: np.ndarray, n_out: int) -> np.ndarray:
    xs, ix = np.linspace(0.0, sig.shape[0] - 1, n_out, dtype=np.float64), np.arange(sig.shape[0], dtype=np.float64)
    return np.stack([np.interp(xs, ix, sig[:, 0]), np.interp(xs, ix, sig[:, 1])], axis=1).astype(np.float32)


def _mix_st(buf: np.ndarray, sig: np.ndarray, idx: int, gain: float = 1.0, pan: float = 0.0, haas: int = 0) -> None:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    gl, gr = float(np.cos(ang)) * gain, float(np.sin(ang)) * gain
    if sig.ndim == 1:
        mix_into_buffer(buf[:, 0], sig, idx, gl); mix_into_buffer(buf[:, 1], sig, idx + haas, gr)
    else:
        mix_into_buffer(buf[:, 0], sig[:, 0], idx, gl * 1.414); mix_into_buffer(buf[:, 1], sig[:, 1], idx + haas, gr * 1.414)


def _sub_punch(dur: float, f0: float, f1: float, k_dec: float = 4.0) -> np.ndarray:
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 11.0)) / 11.0)
    return (np.tanh((np.sin(ph) + 0.22 * np.sin(2.0 * ph)) * 1.2) * np.exp(-t * k_dec) * _ramp(t.size, 1.2, 18.0)).astype(np.float32)


def _chamber_reverb(st: np.ndarray, rng: np.random.Generator, wet: float = 0.24) -> np.ndarray:
    """Tight 0.34s bomb-casing metallic chamber IR for authentic Geiger & armor-fracture echo."""
    ir_n = int(0.34 * SR)
    t_ir = np.linspace(0.0, 0.34, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((6.2, 0.48, 0.24), (11.5, 0.22, 0.44), (18.4, 0.32, 0.26), (27.0, 0.20, 0.28)):
        ir[int(ms * 1e-3 * SR), 0] += gl; ir[int(ms * 1e-3 * SR), 1] += gr
    tail = np.exp(-t_ir * 12.5) * np.clip((t_ir - 0.008) / 0.015, 0.0, 1.0)
    for ch, band in ((0, [420.0, 6200.0]), (1, [460.0, 6400.0])):
        ir[:, ch] += _flt(_wn(rng, ir_n), band, "band", 2) * tail * 0.20
    ir /= (np.sqrt(np.mean(ir ** 2)) * 16.0 + 1e-6)
    n = st.shape[0]
    return np.stack([st[:, 0] + fftconvolve(st[:, 0], ir[:, 0], mode="full")[:n] * wet,
                     st[:, 1] + fftconvolve(st[:, 1], ir[:, 1], mode="full")[:n] * wet], axis=1).astype(np.float32)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(19450716)
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Pre-load all 6 real CC0/PD WAVs with exact transient trimming (zero lead-silence lag!)
    wind_raw = _load_wav("cc0_howling_wind.wav", t0=0.14, t1=7.85, rate=1.0)
    braam_d1 = _load_wav("cc0_sub_braam.wav", t0=0.0, t1=1.72, rate=0.987)        # tuned to exact D1 (36.71 Hz)
    blast_1x = _load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.56, rate=1.0)  # trimmed 0.595s lead -> instant onset
    heavy_1x = _load_wav("pd_explosion_heavy.wav", t0=0.085, t1=2.68, rate=1.0)  # trimmed 0.085s lead -> instant boom
    gun_a1 = _load_wav("pd_gunshot_a.wav", t0=0.0, t1=0.31, rate=1.0)
    gun_a2 = _load_wav("pd_gunshot_a.wav", t0=0.445, t1=0.575, rate=1.0)
    gun_b = _load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.22, rate=1.0)

    # ── 1. DROP (f=1..145): Real pitch-swept howling wind + aero rush -> vacuum freeze + tactical lock ──
    s_frz, s_dec, s_b = _f2s(C.EV["time_freeze"]), _f2s(122), _f2s(C.EV["shell_break_blast"])
    u_dr = np.linspace(0.0, 1.0, s_frz, endpoint=False, dtype=np.float32)
    idx_w = np.cumsum((1.18 - 0.34 * u_dr).astype(np.float64)) % (wind_raw.shape[0] - 2)
    w_ix = np.arange(wind_raw.shape[0], dtype=np.float64)
    drop_w = np.stack([np.interp(idx_w, w_ix, wind_raw[:, 0]), np.interp(idx_w, w_ix, wind_raw[:, 1])], axis=1).astype(np.float32)
    e_dr = np.ones(s_frz, dtype=np.float32)
    e_dr[: int(0.07 * SR)] = np.linspace(0.32, 1.0, int(0.07 * SR), dtype=np.float32)
    e_dr[s_dec:] = safe_pow(np.linspace(1.0, 0.0, s_frz - s_dec, dtype=np.float32), 2.2)
    aero = np.stack([_flt(_wn(rng, s_frz), [95.0, 620.0], "band"), _flt(_wn(rng, s_frz), [105.0, 660.0], "band")], axis=1)
    buf[:s_frz] += (drop_w * 1.18 + aero * 0.28) * e_dr[:, None]

    # Subtle room-tone air bed (drops to dead stillness during 350ms climax vacuum window)
    rt = np.stack([_flt(_wn(rng, n_tot), [55.0, 320.0], "band"), _flt(_wn(rng, n_tot), [58.0, 340.0], "band")], axis=1)
    rt_env = np.full(n_tot, 0.014, dtype=np.float32)
    rt_env[:s_frz] = 0.008
    rt_env[_f2s(C.EV["bgm_silence_start"]) - 480 : _f2s(C.EV["xray_race_start"])] = 0.0004
    buf += rt * rt_env[:, None]

    # Altimeter Lock (f=128): Crisp metallic relay click + warm analog sonar ping (ZERO sine beep!)
    s_alt, tp = _f2s(C.EV["altimeter_pulse"]), _t(0.088)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.028, rate=2.2), 2200.0, "high", 2), s_alt - 160, 0.72, 0.06)
    sonar = (np.sin(2.0 * np.pi * 920.0 * tp) * 0.72 + np.sin(2.0 * np.pi * 1846.0 * tp) * 0.18) * np.exp(-tp * 38.0) * _ramp(tp.size, 1.5, 14.0)
    _mix_st(buf, sonar, s_alt, 0.22, -0.04, 14)

    # ── 2. CUTAWAY PEEL (f=148..235): Real 0.35x steel vault unlatch + nitrogen hiss + L->R hydraulic glide ──
    s_cut, th = _f2s(C.EV["cutaway_open"]), _t(0.46)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.14, rate=0.35), 580.0, "low", 3), s_cut, 1.08, -0.30, 18)
    _mix_st(buf, _sub_punch(0.30, 145.0, 46.0, 6.2), s_cut, 0.54, -0.25)
    _mix_st(buf, _flt(_wn(rng, th.size), [2200.0, 10200.0], "band", 2) * np.exp(-th * 6.4) * _ramp(th.size, 3.0, 32.0), s_cut + _f2s(2), 0.42, -0.20, 24)
    t_hy = _t((C.EV["cutaway_full"] - C.EV["cutaway_open"] - 3) / C.FPS)
    u_hy = t_hy / max(1e-5, float(t_hy[-1]))
    hyd = (_flt(_wn(rng, t_hy.size), [140.0, 780.0], "band") * 0.44 + _flt(_wn(rng, t_hy.size), [1100.0, 2900.0], "band") * 0.14) * safe_pow(np.sin(np.pi * u_hy), 1.1)
    ang_h = (np.linspace(-0.78, 0.78, t_hy.size, dtype=np.float32) + 1.0) * 0.25 * np.pi
    mix_into_buffer(buf[:, 0], hyd * np.cos(ang_h), s_cut + _f2s(3), 0.80)
    mix_into_buffer(buf[:, 1], hyd * np.sin(ang_h), s_cut + _f2s(3), 0.80)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.11, rate=0.48), 720.0, "low", 3), _f2s(C.EV["cutaway_full"]), 0.70, 0.52)

    # ── 3. EXPLOSIVES FIRE (f=226..250): Relay hum -> REAL gun_a1 + blast_1x + 45Hz sub-punch ──
    tk, s_det = _t((C.EV["explosives_fire"] - 226) / C.FPS), _f2s(C.EV["explosives_fire"])
    uk = tk / max(1e-5, float(tk[-1]))
    hum = np.tanh((np.sin(2.0 * np.pi * 120.0 * tk) * 0.55 + np.sin(2.0 * np.pi * 240.0 * tk) * 0.28 + _flt(_wn(rng, tk.size), [480.0, 1600.0], "band") * 0.16) * 1.4)
    _mix_st(buf, hum * safe_pow(uk, 1.5) * _ramp(tk.size, 8.0, 4.0), _f2s(226), 0.28, 0.0)
    _mix_st(buf, _flt(gun_b, 3400.0, "high", 2), s_det - 140, 0.55, 0.0)
    _mix_st(buf, gun_a1, s_det, 0.94, 0.0, 12); _mix_st(buf, blast_1x, s_det, 0.98, 0.0, 18)
    _mix_st(buf, _sub_punch(0.75, 118.0, 45.0, 4.4), s_det, 0.96, 0.0)
    for ms_o, pan_o, smp in ((2.0, -0.68, gun_b), (4.5, 0.68, gun_a2), (7.5, -0.35, gun_b)):
        _mix_st(buf, _flt(smp, [450.0, 7500.0], "band", 2), s_det + int(ms_o * 1e-3 * SR), 0.38, pan_o)

    # ── 4. IMPLOSION COMPRESSION (f=365..685): Hull groans + tungsten crush -> critical_mass lock ──
    s_shk, s_crt = _f2s(C.EV["shockwave_start"]), _f2s(C.EV["critical_mass"])
    n_sq = s_crt - s_shk
    usq = np.linspace(0.0, 1.0, n_sq, endpoint=False, dtype=np.float32)
    bed_sq = _stretch_st(_flt(_load_wav("pd_explosion_heavy.wav", t0=0.28, t1=2.60, rate=0.42), [42.0, 260.0], "band", 2), n_sq)
    ph_sq = np.cumsum(2.0 * np.pi * (38.0 + 48.0 * safe_pow(usq, 1.85)) / SR)
    sub_sq = np.tanh((np.sin(ph_sq) * 0.68 + 0.24 * np.sin(2.0 * ph_sq)) * 1.2)
    buf[s_shk:s_crt] += (bed_sq * 1.35 + sub_sq[:, None] * 0.36) * ((0.28 + 0.72 * safe_pow(usq, 1.35)) * _ramp(n_sq, 45.0, 22.0))[:, None]
    for cf, rate_g, pan_g in ((435, 0.28, -0.42), (520, 0.34, 0.40), (605, 0.42, -0.32)):
        _mix_st(buf, _flt(_load_wav("cc0_howling_wind.wav", t0=1.2, t1=1.9, rate=rate_g), [140.0, 680.0], "band", 2), _f2s(cf), 0.64, pan_g)
    _mix_st(buf, braam_d1[: int(1.05 * SR)] * _ramp(int(1.05 * SR), 2.0, 120.0)[:, None], s_crt, 0.86, 0.0)
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.16, rate=0.40), 680.0, "low", 3), s_crt, 0.96, 0.0)
    _mix_st(buf, _flt(gun_b, 1400.0, "high", 2), s_crt, 0.48, 0.0)

    # ── 5. ATOMIC FISSION CASCADE (f=745..1240): Real Geiger clicks + sub-thumps + Cherenkov surge ──
    s_n0, s_st2 = _f2s(C.EV["first_neutron_fire"]), _f2s(C.EV["stage2_reveal"])
    _mix_st(buf, _flt(_load_wav("pd_gunshot_b.wav", t0=0.0, t1=0.018, rate=2.0), 1800.0, "high", 2), s_n0, 0.60, -0.22)
    _mix_st(buf, _sub_punch(0.18, 92.0, 44.0, 10.0), s_n0, 0.35, -0.20)
    geig_buf = np.zeros((n_tot, 2), dtype=np.float32)
    click_src = _flt(gun_b[: int(0.006 * SR), 0], [1600.0, 9200.0], "band", 2)
    t_g = C.EV["first_neutron_fire"] / C.FPS + 0.08
    while t_g < 1076.0 / C.FPS:
        ug = float(np.clip((t_g - 12.5) / 5.4, 0.0, 1.0))
        n_c = max(16, int(round(click_src.size / float(rng.uniform(1.25, 2.15)))))
        clk = np.interp(np.linspace(0, click_src.size - 1, n_c), np.arange(click_src.size), click_src).astype(np.float32) * _ramp(n_c, 0.3, 1.5)
        _mix_st(geig_buf, clk, int(round(t_g * SR)), 0.58 + 0.52 * ug, float(rng.uniform(-0.82, 0.82)))
        t_g += float(0.165 * (0.105 ** ug) * rng.uniform(0.72, 1.28))
    buf += _chamber_reverb(geig_buf, rng, wet=0.22)

    splits = [(float(C.EV["first_split"]), 0.62, 0.0)] + [(C.EV["gen2_split"] + k * 6.0, 0.56, -0.4 + 0.4 * k) for k in range(3)]
    splits += [(C.EV["gen3_split"] + k * 14.0, 0.54 + 0.03 * k, float(np.sin(k * 1.6) * 0.55)) for k in range(10)]
    for sf, gs, ps in splits:
        _mix_st(buf, _sub_punch(0.24, 72.0, 38.0, 8.5), _f2s(sf), gs, ps)
    tpl = _t((1135 - 915) / C.FPS)
    upl = tpl / max(1e-5, float(tpl[-1]))
    e_pl = np.where(upl < 0.68, safe_pow(upl / 0.68, 2.0), safe_pow(np.clip((1.0 - upl) / 0.32, 0.0, 1.0), 1.4)) * 0.28
    for ch, band, lpf in ((0, [1500.0, 9600.0], 28.0), (1, [1650.0, 9900.0], 31.0)):
        mix_into_buffer(buf[:, ch], _flt(_wn(rng, tpl.size), band, "band", 2) * (0.55 + 1.8 * np.abs(_flt(_wn(rng, tpl.size), lpf, "low", 2))) * e_pl, _f2s(915), 1.0)
    rev_br = _flt(_load_wav("cc0_sub_braam.wav", t0=0.0, t1=0.68, rate=1.05, rev=True), 620.0, "low", 2)
    _mix_st(buf, rev_br * _ramp(rev_br.shape[0], 40.0, 6.0)[:, None], s_st2 - rev_br.shape[0] + 240, 0.62, 0.0)
    _mix_st(buf, _flt(_load_wav("cc0_sub_braam.wav", t0=0.0, t1=1.45, rate=0.78), 520.0, "low", 2), s_st2, 0.96, 0.0)

    # ── 6. LIGHT-SPEED X-RAY RACE (f=1460) -> STAGE-2 CRUSH -> MINIATURE STAR IGNITION (f=1715) ──
    s_xr, s_w2, s_fus = _f2s(C.EV["xray_race_start"]), _f2s(C.EV["xray_wrap_stage2"]), _f2s(C.EV["fusion_star_ignite"])
    tx = _t(1.22)
    ux = tx / max(1e-5, float(tx[-1]))
    xw = _load_wav("cc0_howling_wind.wav", t0=0.40, t1=2.85, rate=1.95)[: tx.size]
    xe = np.exp(-tx * 2.2) * _ramp(tx.size, 3.0, 45.0)
    ang_x = (np.where(ux < 0.55, -0.85 + 1.70 * (ux / 0.55), 0.85 * (1.0 - (ux - 0.55) / 0.45)) + 1.0) * 0.25 * np.pi
    mix_into_buffer(buf[:, 0], (xw[:, 0] * 0.72 + _flt(_wn(rng, tx.size), [380.0, 8800.0], "band", 2) * 0.48) * xe * np.cos(ang_x), s_xr, 1.08)
    mix_into_buffer(buf[:, 1], (xw[:, 1] * 0.72 + _flt(_wn(rng, tx.size), [420.0, 9200.0], "band", 2) * 0.48) * xe * np.sin(ang_x), s_xr, 1.08)
    _mix_st(buf, _sub_punch(0.55, 110.0, 38.0, 5.2), s_xr, 0.74, 0.0)
    for k_a, (df_a, p_a) in enumerate(((0, -0.65), (5, 0.55), (12, -0.25), (20, 0.15))):
        _mix_st(buf, _flt(gun_a1 if k_a % 2 == 0 else gun_a2, 2600.0, "high", 2), s_xr + _f2s(df_a), 0.58 - 0.08 * k_a, p_a)

    n_c2 = s_fus - s_w2
    uc2 = np.linspace(0.0, 1.0, n_c2, endpoint=False, dtype=np.float32)
    c2_st = _stretch_st(_flt(_load_wav("pd_explosion_blast.wav", t0=0.62, t1=1.54, rate=0.40), [55.0, 420.0], "band", 2), n_c2)
    ph_c2 = np.cumsum(2.0 * np.pi * (42.0 + 52.0 * safe_pow(uc2, 1.8)) / SR)
    buf[s_w2:s_fus] += (c2_st * 1.15 + np.tanh(np.sin(ph_c2) * 1.25)[:, None] * 0.34) * ((0.28 + 0.72 * safe_pow(uc2, 1.45)) * _ramp(n_c2, 18.0, 12.0))[:, None]

    # Miniature Star Ignition (f=1715): Massive cc0_sub_braam + pitched-down explosion + cosmic roar
    _mix_st(buf, braam_d1, s_fus, 1.08, 0.0)
    _mix_st(buf, _load_wav("pd_explosion_blast.wav", t0=0.595, t1=1.56, rate=0.68), s_fus, 0.98, 0.0, 16)
    _mix_st(buf, _sub_punch(1.85, 92.0, 36.71, 2.2), s_fus, 0.88, 0.0)
    t_sr = _t(2.40)
    roar = np.stack([_flt(_wn(rng, t_sr.size), [95.0, 2600.0], "band", 2), _flt(_wn(rng, t_sr.size), [105.0, 2800.0], "band", 2)], axis=1)
    _mix_st(buf, roar * (np.exp(-t_sr * 1.05) * _ramp(t_sr.size, 8.0, 140.0))[:, None], s_fus, 0.44, 0.0)

    # ── 7. SHELL FRACTURE & OPPENHEIMER TRINITY DETONATION (f=1890..2100) ──
    crk_buf = np.zeros((n_tot, 2), dtype=np.float32)
    for k_f, (sf, p_f, r_f, src_n, t_s, t_e) in enumerate((
        (1890, -0.55, 1.32, "pd_gunshot_b.wav", 0.0, 0.14), (1918, 0.52, 1.18, "pd_gunshot_a.wav", 0.0, 0.22),
        (1940, -0.38, 1.48, "pd_gunshot_a.wav", 0.445, 0.575), (1955, 0.36, 1.25, "pd_gunshot_b.wav", 0.0, 0.16),
        (1966, 0.0, 1.58, "pd_gunshot_a.wav", 0.0, 0.20),
    )):
        _mix_st(crk_buf, _flt(_load_wav(src_n, t0=t_s, t1=t_e, rate=r_f), 1050.0, "high", 2), _f2s(sf), 0.64 + 0.08 * k_f, p_f)
    buf += _chamber_reverb(crk_buf, rng, wet=0.26)

    # f=1970 OPPENHEIMER TRINITY BLAST: 3-stage monster detonation + wide desert thunder tail
    _mix_st(buf, heavy_1x, s_b, 1.12, 0.0, 14); _mix_st(buf, blast_1x, s_b, 0.92, 0.0, 20); _mix_st(buf, gun_a1, s_b, 0.62, 0.0)
    _mix_st(buf, _load_wav("pd_explosion_heavy.wav", t0=0.085, t1=2.20, rate=0.55), s_b + int(0.065 * SR), 1.08, 0.0, 48)
    _mix_st(buf, _sub_punch(2.05, 88.0, 32.0, 2.0), s_b + int(0.045 * SR), 1.02, 0.0)
    n_th = n_tot - s_b
    t_th = np.linspace(0.0, n_th / SR, n_th, endpoint=False, dtype=np.float32)
    th_env = np.exp(-t_th * 0.88) * _ramp(n_th, 15.0, 190.0) * 0.65
    w_th = _flt(wind_raw[:n_th], 390.0, "low", 3)
    mix_into_buffer(buf[:, 0], (w_th[:, 0] * 0.95 + _flt(_wn(rng, n_th), 340.0, "low", 3) * 0.55) * (1.0 + 0.32 * np.sin(2.0 * np.pi * 1.85 * t_th)) * th_env, s_b, 1.0)
    mix_into_buffer(buf[:, 1], (w_th[:, 1] * 0.95 + _flt(_wn(rng, n_th), 370.0, "low", 3) * 0.55) * (1.0 + 0.32 * np.sin(2.0 * np.pi * 1.48 * t_th + 1.3)) * th_env, s_b + 72, 1.0)

    stereo = np.tanh(buf * 1.05).astype(np.float32)
    stereo[: int(0.025 * SR)] *= np.linspace(0.0, 1.0, int(0.025 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.180 * SR) :] *= np.linspace(1.0, 0.0, int(0.180 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX V5] Real-Sample Hollywood Foley (6 CC0/PD WAVs + Chamber IR) -> {SFX_WAV.name} ({C.DURATION_S:.2f}s)", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
