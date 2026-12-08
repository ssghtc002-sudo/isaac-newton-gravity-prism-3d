"""gen_sfx.py — Oppenheimer / Zack D. Films Multi-Layer Cinema Foley (`±1f` to `C.EV`, <= 230 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import nuke_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: float) -> int:
    return int(round((float(frame) / C.FPS) * SR))


def _t(dur: float) -> np.ndarray:
    return np.linspace(0.0, dur, int(dur * SR), endpoint=False, dtype=np.float32)


def _wn(rng: np.random.Generator, n: int) -> np.ndarray:
    return rng.standard_normal(n).astype(np.float32)


def _flt(x: np.ndarray, cut: float | list[float], btype: str, order: int = 3) -> np.ndarray:
    wn = [c / (SR * 0.5) for c in cut] if isinstance(cut, list) else cut / (SR * 0.5)
    b, a = butter(order, wn, btype=btype)
    return filtfilt(b, a, x).astype(np.float32)


def _pan_mix(L: np.ndarray, R: np.ndarray, sig: np.ndarray, idx: int, gain: float = 1.0, pan: float = 0.0, haas: int = 0) -> None:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    mix_into_buffer(L, sig, idx, float(np.cos(ang)) * gain)
    mix_into_buffer(R, sig, idx + haas, float(np.sin(ang)) * gain)


def _ramp(n: int, atk_ms: float = 2.0, rel_ms: float = 8.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na, nr = min(n // 2, max(1, int(atk_ms * 1e-3 * SR))), min(n // 2, max(1, int(rel_ms * 1e-3 * SR)))
    env[:na], env[-nr:] = np.linspace(0.0, 1.0, na, dtype=np.float32), np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return env


def _impact3(dur: float, f0: float, f1: float, rng: np.random.Generator, crack: float = 0.45, sub_k: float = 4.2) -> np.ndarray:
    """3-layer cinema impact: Sub drop (f0->f1) + Mid chest blast + Crisp high air crack."""
    t = _t(dur)
    ph = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 10.5)) / 10.5)
    sub = (np.sin(ph) + 0.24 * np.sin(2.0 * ph)) * np.exp(-t * (sub_k / max(0.25, dur)))
    mid = _flt(_wn(rng, t.size), [200.0, 1850.0], "band") * np.exp(-t * 13.5) * 0.58
    hi = _flt(_wn(rng, t.size), [4200.0, 11800.0], "band") * np.exp(-t * 40.0) * crack
    return (np.tanh((sub * 0.90 + mid + hi) * 1.15) * _ramp(t.size, 1.2, 12.0)).astype(np.float32)


def _chime(freq: float, dur: float, decay: float = 13.0, overtone: float = 2.004) -> np.ndarray:
    t = _t(dur)
    sig = np.sin(2.0 * np.pi * freq * t) + 0.42 * np.sin(2.0 * np.pi * freq * overtone * t) + 0.18 * np.sin(2.0 * np.pi * freq * 3.01 * t)
    return (sig * np.exp(-t * decay) * _ramp(t.size, 1.5, 10.0)).astype(np.float32)


def _geiger_click(rng: np.random.Generator) -> np.ndarray:
    t = _t(0.0045)
    raw = _wn(rng, t.size) * np.exp(-t * 1400.0) + 0.65 * np.sin(2.0 * np.pi * rng.uniform(4600.0, 6800.0) * t) * np.exp(-t * 1650.0)
    return _flt(raw, [1800.0, 10500.0], "band", order=2) * 1.9


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(19450716)
    n_tot = int(round(C.DURATION_S * SR))
    L, R = np.zeros(n_tot, dtype=np.float32), np.zeros(n_tot, dtype=np.float32)
    t_all = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)

    # 1. High-Altitude Drop (f=1..145): Stereo rushing wind + aerodynamic whistle (620->420 Hz) -> eerie vacuum at f=145
    s_frz, s_blast, s_dec = _f2s(C.EV["time_freeze"]), _f2s(C.EV["shell_break_blast"]), _f2s(122)
    bed_l = _flt(_wn(rng, n_tot), [68.0, 420.0], "band") * (1.0 + 0.18 * np.sin(2.0 * np.pi * 0.9 * t_all))
    bed_r = _flt(_wn(rng, n_tot), [72.0, 450.0], "band") * (1.0 + 0.18 * np.sin(2.0 * np.pi * 1.23 * t_all + 1.1))
    air_l, air_r = _flt(_wn(rng, n_tot), [750.0, 3400.0], "band"), _flt(_wn(rng, n_tot), [820.0, 3600.0], "band")
    env_w = np.full(n_tot, 0.015, dtype=np.float32)
    env_w[:s_dec] = np.linspace(0.32, 0.38, s_dec, dtype=np.float32)
    env_w[s_dec:s_frz] = safe_pow(np.linspace(0.38, 0.012, s_frz - s_dec, dtype=np.float32), 1.8)
    env_w[_f2s(C.EV["bgm_silence_start"]) : _f2s(C.EV["xray_race_start"])] = 0.004
    env_w[s_blast:] = np.linspace(0.28, 0.02, n_tot - s_blast, dtype=np.float32)
    L += (bed_l * 0.85 + air_l * 0.35) * env_w
    R += (bed_r * 0.85 + air_r * 0.35) * env_w

    u_dr = np.linspace(0.0, 1.0, s_frz, endpoint=False, dtype=np.float32)
    f_wh = np.where(u_dr < 0.82, 620.0 - 200.0 * (u_dr / 0.82), 420.0 - 260.0 * safe_pow((u_dr - 0.82) / 0.18, 1.6))
    ph_wh = np.cumsum(2.0 * np.pi * f_wh / SR)
    e_wh = np.where(u_dr < 0.84, np.clip(u_dr / 0.08, 0.0, 1.0), safe_pow(np.clip((1.0 - u_dr) / 0.16, 0.0, 1.0), 2.2))
    _pan_mix(L, R, (np.sin(ph_wh) * 0.095 + np.sin(2.0 * ph_wh) * 0.03) * e_wh, 0, gain=0.95, pan=-0.12, haas=18)

    # 2. Altimeter Lock (f=128): Micro-relay click + crisp dual-tone radar chirp (2800 + 3400 Hz)
    for k_a, df in enumerate((0, 9)):
        s_alt, n_rl, ta = _f2s(C.EV["altimeter_pulse"] + df), int(0.006 * SR), _t(0.095)
        _pan_mix(L, R, _flt(_wn(rng, n_rl), 2600.0, "high", order=2) * np.exp(-np.linspace(0, 16, n_rl, dtype=np.float32)) * 0.55, s_alt - 90, gain=0.82, pan=0.05)
        chirp = (np.sin(2.0 * np.pi * 2800.0 * ta) + 0.82 * np.sin(2.0 * np.pi * 3400.0 * ta)) * np.exp(-ta * 14.0) * _ramp(ta.size, 2.0, 12.0)
        _pan_mix(L, R, chirp, s_alt, gain=0.36 if k_a == 0 else 0.28, pan=0.08 if k_a == 0 else -0.08, haas=12)

    # 3. Cutaway Peel (f=148..235): Heavy bolt clunk + pneumatic air-hiss + stereo L->R servo glide
    s_cut, th = _f2s(C.EV["cutaway_open"]), _t(0.48)
    _pan_mix(L, R, _impact3(0.32, 175.0, 56.0, rng, crack=0.45, sub_k=5.5) * 0.65, s_cut, gain=0.92, pan=-0.35, haas=24)
    _pan_mix(L, R, _chime(1380.0, 0.22, 24.0, 2.34) * 0.28, s_cut, gain=0.92, pan=-0.35, haas=24)
    _pan_mix(L, R, _flt(_wn(rng, th.size), [2200.0, 9600.0], "band") * np.exp(-th * 6.8) * _ramp(th.size, 4.0, 30.0), s_cut + _f2s(2), gain=0.38, pan=-0.25, haas=30)
    tsv = _t((C.EV["cutaway_full"] - C.EV["cutaway_open"] - 3) / C.FPS)
    usv = tsv / max(1e-5, float(tsv[-1]))
    ph_sv = np.cumsum(2.0 * np.pi * (310.0 + 185.0 * safe_pow(np.sin(np.pi * usv), 0.8)) / SR)
    servo = (np.sin(ph_sv) * 0.16 + 0.08 * np.sin(3.0 * ph_sv) + _flt(_wn(rng, tsv.size), [620.0, 2900.0], "band") * 0.18) * safe_pow(np.sin(np.pi * usv), 1.1)
    ang_sv = (np.linspace(-0.82, 0.82, tsv.size, dtype=np.float32) + 1.0) * 0.25 * np.pi
    mix_into_buffer(L, servo * np.cos(ang_sv), s_cut + _f2s(3), 0.72)
    mix_into_buffer(R, servo * np.sin(ang_sv), s_cut + _f2s(3), 0.72)
    _pan_mix(L, R, _impact3(0.14, 240.0, 88.0, rng, crack=0.35, sub_k=6.0) * 0.35, _f2s(C.EV["cutaway_full"]), gain=0.75, pan=0.55)

    # 4. Krytron Capacitor Charge (f=220..250: 800->4200 Hz) + Electric Arc + 20-Point Detonation (f=250)
    tk = _t((C.EV["explosives_fire"] - 220) / C.FPS)
    uk = tk / max(1e-5, float(tk[-1]))
    ph_k = np.cumsum(2.0 * np.pi * (800.0 * np.power(4200.0 / 800.0, uk, dtype=np.float32)) / SR)
    kryt = (np.sin(ph_k) * 0.22 + 0.09 * np.sin(2.0 * ph_k) + 0.05 * np.sin(2.0 * np.pi * 120.0 * tk)) * safe_pow(uk, 1.4) * _ramp(tk.size, 8.0, 3.0)
    _pan_mix(L, R, kryt, _f2s(220), gain=0.80, pan=0.0, haas=14)
    s_det, n_arc = _f2s(C.EV["explosives_fire"]), int(0.045 * SR)
    _pan_mix(L, R, _flt(_wn(rng, n_arc), [3600.0, 13500.0], "band") * np.exp(-np.linspace(0, 26, n_arc, dtype=np.float32)) * 0.95, s_det - 140, gain=0.90, pan=0.0, haas=9)
    _pan_mix(L, R, _impact3(1.05, 165.0, 48.0, rng, crack=0.78, sub_k=4.0), s_det, gain=1.02, pan=0.0, haas=20)
    for k_pt, (off_ms, p_pt) in enumerate(((1.5, -0.65), (3.0, 0.65), (4.5, -0.35), (6.0, 0.40))):
        _pan_mix(L, R, _impact3(0.32, 130.0 + k_pt * 12.0, 48.0, rng, crack=0.55, sub_k=5.5) * 0.30, s_det + int(off_ms * 1e-3 * SR), gain=0.70, pan=p_pt)

    # 5. Implosion Compression (f=365..685): 36->95 Hz pressure groan + metallic hull creaks + critical mass lock (f=685)
    tsq = _t((C.EV["critical_mass"] - C.EV["shockwave_start"]) / C.FPS)
    usq = tsq / max(1e-5, float(tsq[-1]))
    ph_sq = np.cumsum(2.0 * np.pi * (36.0 + 59.0 * safe_pow(usq, 1.85)) / SR)
    groan = (np.tanh((np.sin(ph_sq) * 0.72 + np.sin(2.0 * ph_sq) * 0.28 + np.sin(3.0 * ph_sq) * 0.12) * 1.25) * 0.58 + _flt(_wn(rng, tsq.size), [65.0, 240.0], "band") * 0.34) * (0.28 + 0.72 * safe_pow(usq, 1.3)) * _ramp(tsq.size, 40.0, 25.0)
    _pan_mix(L, R, groan, _f2s(C.EV["shockwave_start"]), gain=0.92, pan=0.0, haas=36)
    for cf, f_cr, pan_c in ((425, 540.0, -0.45), (505, 690.0, 0.42), (585, 860.0, -0.32), (640, 1080.0, 0.35)):
        tcr = _t(0.52)
        ph_cr = np.cumsum(2.0 * np.pi * (f_cr * (1.0 + 0.16 * np.sin(2.0 * np.pi * 2.8 * tcr))) / SR)
        creak = (np.sin(ph_cr) + 0.48 * np.sin(ph_cr * 2.41) + _flt(_wn(rng, tcr.size), [f_cr * 0.7, f_cr * 2.4], "band") * 0.35) * safe_pow(np.sin(np.pi * tcr / 0.52), 1.4)
        _pan_mix(L, R, creak * 0.22, _f2s(cf), gain=0.85, pan=pan_c, haas=22)
    _pan_mix(L, R, _impact3(0.85, 118.0, 38.0, rng, crack=0.62, sub_k=4.4), _f2s(C.EV["critical_mass"]), gain=0.98, pan=0.0, haas=18)
    _pan_mix(L, R, _chime(920.0, 0.18, 22.0, 2.71) * 0.24, _f2s(C.EV["critical_mass"]), gain=0.95, pan=0.0, haas=18)

    # 6. Atomic Chain Reaction (f=745..1080): Accelerating Geiger clicks + 1->3->9->27 crystalline chimes + plasma hiss
    tn0 = _t(0.42)
    _pan_mix(L, R, np.sin(np.cumsum(2.0 * np.pi * (580.0 + 920.0 * tn0 / 0.42) / SR)) * np.sin(np.pi * tn0 / 0.42) * 0.20, _f2s(C.EV["first_neutron_fire"]), gain=0.8, pan=-0.25)
    t_g = C.EV["first_neutron_fire"] / C.FPS + 0.10
    while t_g < 1076.0 / C.FPS:
        ug = float(np.clip((t_g - 12.5) / 5.4, 0.0, 1.0))
        _pan_mix(L, R, _geiger_click(rng), int(round(t_g * SR)), gain=0.32 + 0.38 * ug, pan=float(rng.uniform(-0.78, 0.78)))
        t_g += float(0.165 * (0.105 ** ug) * rng.uniform(0.72, 1.28))

    scale = (587.33, 880.00, 1174.66, 1318.51, 1479.98, 1760.00, 2349.32, 2637.02, 2959.96)
    chimes = [(float(C.EV["first_split"]), 0.42, 0.0)]
    chimes += [(C.EV["gen2_split"] + k * 5.0, 0.36, -0.45 + 0.45 * k) for k in range(3)]
    chimes += [(C.EV["gen3_split"] + k * 6.5, 0.30, float(np.sin(k * 1.4) * 0.72)) for k in range(9)]
    chimes += [(982.0 + k * 3.4, 0.24 + 0.005 * k, float(np.sin(k * 2.1) * 0.85)) for k in range(27)]
    for ci, (cf, g_ch, p_ch) in enumerate(chimes):
        _pan_mix(L, R, _chime(scale[min(len(scale) - 1, (ci // 5) + (ci % 3))] * (1.0 + 0.015 * (ci % 4)), 0.24, 15.0 + 0.15 * ci, 2.005), _f2s(cf), gain=g_ch, pan=p_ch, haas=14)

    tpl = _t((1140 - 920) / C.FPS)
    upl = tpl / max(1e-5, float(tpl[-1]))
    e_pl = np.where(upl < 0.65, safe_pow(upl / 0.65, 2.0), safe_pow(np.clip((1.0 - upl) / 0.35, 0.0, 1.0), 1.4))
    mix_into_buffer(L, _flt(_wn(rng, tpl.size), [2000.0, 11800.0], "band") * e_pl * 0.34, _f2s(920), 0.9)
    mix_into_buffer(R, _flt(_wn(rng, tpl.size), [2150.0, 12200.0], "band") * e_pl * 0.34, _f2s(920), 0.9)
    _pan_mix(L, R, _impact3(0.95, 78.0, 42.0, rng, crack=0.12, sub_k=3.4) * 0.45, _f2s(C.EV["stage2_reveal"]), gain=0.85, pan=0.0, haas=40)

    # 7. Light-Speed X-Ray Sweep (f=1460) -> Stage-2 Radial Crush (f=1565..1715) -> Fusion Star Boom (D1+A1+D2+F#2, f=1715)
    tx = _t(1.15)
    ph_x = np.cumsum(2.0 * np.pi * (180.0 * np.power(9200.0 / 180.0, safe_pow(tx / 1.15, 0.72), dtype=np.float32)) / SR)
    x_sig = (np.sin(ph_x) * 0.26 + 0.14 * np.sin(ph_x * 1.5) + _flt(_wn(rng, tx.size), [3800.0, 13800.0], "band") * 0.32) * np.exp(-tx * 2.5) * _ramp(tx.size, 2.0, 20.0)
    _pan_mix(L, R, x_sig, _f2s(C.EV["xray_race_start"]), gain=0.95, pan=-0.18, haas=55)

    tc2 = _t((C.EV["fusion_star_ignite"] - C.EV["xray_wrap_stage2"]) / C.FPS)
    uc2 = tc2 / max(1e-5, float(tc2[-1]))
    ph_c2 = np.cumsum(2.0 * np.pi * (44.0 + 78.0 * safe_pow(uc2, 1.8)) / SR)
    c2_sig = (np.tanh((np.sin(ph_c2) * 0.65 + 0.25 * np.sin(2.5 * ph_c2)) * 1.2) + _flt(_wn(rng, tc2.size), [450.0, 2600.0], "band") * 0.26) * (0.25 + 0.75 * safe_pow(uc2, 1.4)) * _ramp(tc2.size, 15.0, 10.0)
    _pan_mix(L, R, c2_sig * 0.55, _f2s(C.EV["xray_wrap_stage2"]), gain=0.92, pan=0.0, haas=32)

    tst = _t(2.45)
    st_hit = _impact3(2.45, 105.0, 36.71, rng, crack=0.55, sub_k=3.2)
    star_notes = ((36.71, 0.34), (55.00, 0.28), (73.42, 0.32), (92.50, 0.26), (146.83, 0.22), (220.00, 0.16), (369.99, 0.11))
    chord_l = sum(w * np.sin(2.0 * np.pi * f * tst) for f, w in star_notes)
    chord_r = sum(w * np.sin(2.0 * np.pi * f * 1.0035 * tst + 0.4) for f, w in star_notes)
    st_env = np.exp(-tst * 1.05) * _ramp(tst.size, 6.0, 120.0)
    solar = _flt(_wn(rng, tst.size), [280.0, 3600.0], "band") * np.exp(-tst * 1.35) * 0.28
    mix_into_buffer(L, st_hit * 0.88 + np.tanh(chord_l * 1.25) * st_env * 0.46 + solar, _f2s(C.EV["fusion_star_ignite"]), 0.98)
    mix_into_buffer(R, st_hit * 0.88 + np.tanh(chord_r * 1.25) * st_env * 0.46 + solar, _f2s(C.EV["fusion_star_ignite"]) + 28, 0.98)

    # 8. Mid-Air Oppenheimer Detonation: Seam-crack snaps (f=1890..1968) -> Two-Stage 32 Hz Drop + Desert Thunder (f=1970)
    n_sn = int(0.065 * SR)
    for k_sn, (sf, p_sn) in enumerate(((1890, -0.5), (1918, 0.48), (1940, -0.35), (1955, 0.32), (1966, 0.0))):
        snap = _flt(_wn(rng, n_sn), [1800.0, 11500.0], "band") * np.exp(-np.linspace(0, 28, n_sn, dtype=np.float32)) * (0.45 + 0.11 * k_sn)
        _pan_mix(L, R, snap + _chime(1650.0 + k_sn * 260.0, 0.065, 36.0, 2.63) * (0.22 + 0.05 * k_sn), _f2s(sf), gain=0.92, pan=p_sn, haas=12)

    s_b = _f2s(C.EV["shell_break_blast"])
    _pan_mix(L, R, _impact3(2.15, 96.0, 32.0, rng, crack=0.90, sub_k=3.0), s_b, gain=1.08, pan=0.0, haas=24)
    _pan_mix(L, R, _impact3(2.05, 68.0, 32.0, rng, crack=0.35, sub_k=2.4), s_b + int(0.110 * SR), gain=0.94, pan=0.0, haas=70)
    n_th = n_tot - s_b
    t_th = np.linspace(0.0, n_th / SR, n_th, endpoint=False, dtype=np.float32)
    th_env = np.exp(-t_th * 0.95) * _ramp(n_th, 12.0, 180.0) * 0.82
    mix_into_buffer(L, _flt(_wn(rng, n_th), 360.0, "low") * (1.0 + 0.35 * np.sin(2.0 * np.pi * 2.1 * t_th)) * th_env, s_b, 1.0)
    mix_into_buffer(R, _flt(_wn(rng, n_th), 390.0, "low") * (1.0 + 0.35 * np.sin(2.0 * np.pi * 1.75 * t_th + 1.4)) * th_env, s_b + 96, 1.0)

    stereo = np.tanh(np.stack([L, R], axis=1) * 1.12).astype(np.float32)
    stereo[: int(0.025 * SR)] *= np.linspace(0.0, 1.0, int(0.025 * SR), dtype=np.float32)[:, None]
    stereo[-int(0.160 * SR) :] *= np.linspace(1.0, 0.0, int(0.160 * SR), dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[SFX] Wrote Oppenheimer multi-layer Foley stem -> {SFX_WAV.name} ({C.DURATION_S:.2f}s)", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
