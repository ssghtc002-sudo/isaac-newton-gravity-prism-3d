"""studio_spatial_audio.py — V5 3D Spatial Acoustics, 4x4 Hadamard FDN IRs, Ambience Beds & Bullet-Time DSP (<= 320L)."""
from __future__ import annotations

import math, subprocess, tempfile
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

from studio_audio_dsp import mix_into_buffer

SR = 48000

# (pre_delay_ms, rt60_s, hf_damp_hz, er_ratio, nom_wet, fdn_scale)
ROOM_ACOUSTICS: dict[str, tuple[float, float, float, float, float, float]] = {
    "bedroom":       (6.0,  0.34, 2400.0, 0.65, 0.12, 0.62),
    "studio_loft":   (10.0, 0.52, 4200.0, 0.55, 0.16, 0.82),
    "bowling_alley": (24.0, 1.65, 5600.0, 0.35, 0.26, 1.25),
    "gold_vault":    (12.0, 1.45, 7200.0, 0.40, 0.28, 0.92),
    "outdoor_range": (32.0, 0.78, 2800.0, 0.70, 0.11, 1.38),
    "patio":         (16.0, 0.58, 4400.0, 0.62, 0.14, 0.96),
    "poker_lounge":  (9.0,  0.68, 3000.0, 0.50, 0.17, 0.78),
    "workshop":      (11.0, 0.88, 5000.0, 0.48, 0.20, 0.90),
    "bgm_hall":      (22.0, 1.35, 5200.0, 0.30, 0.18, 1.18),
    "bgm_plate":     (10.0, 0.75, 4800.0, 0.40, 0.15, 0.86),
}

# (primary_wav, fallback_wavs[(wav, rate, weight)], bp_hz, gap_lufs)
ROOM_AMBIENCE_SPECS: dict[str, tuple[str, tuple[tuple[str, float, float], ...], tuple[float, float], float]] = {
    "bedroom":       ("room_tone_bedroom_loop.wav", (("wind_rush_freefall.wav", 0.45, 0.60), ("smoke_hiss_vent.wav", 0.35, 0.40)), (65.0, 1400.0), -30.0),
    "studio_loft":   ("room_tone_studio_loop.wav",  (("machinery_servo.wav", 0.38, 0.55), ("smoke_hiss_vent.wav", 0.55, 0.45)),    (80.0, 2400.0), -29.5),
    "bowling_alley": ("amb_bowling_hall.wav",       (("underwater_rumble.wav", 0.70, 0.55), ("wind_rush_freefall.wav", 0.62, 0.45)), (70.0, 3200.0), -28.0),
    "gold_vault":    ("room_tone_vault_loop.wav",   (("ship_hull_groan.wav", 0.48, 0.55), ("underwater_rumble.wav", 0.50, 0.45)), (45.0, 950.0),  -31.0),
    "outdoor_range": ("amb_outdoor_breeze.wav",     (("wind_rush_freefall.wav", 0.72, 0.70), ("debris_fall_dirt.wav", 0.40, 0.30)), (90.0, 4800.0), -28.5),
    "patio":         ("amb_patio_day.wav",          (("wind_rush_freefall.wav", 0.65, 0.65), ("water_splash_heavy.wav", 0.35, 0.35)), (110.0, 5400.0), -28.5),
    "poker_lounge":  ("amb_casino_lounge.wav",      (("fire_crackle_loop.wav", 0.55, 0.50), ("smoke_hiss_vent.wav", 0.48, 0.50)), (90.0, 2800.0), -29.0),
    "workshop":      ("amb_workshop_hum.wav",       (("machinery_servo.wav", 0.52, 0.55), ("gas_hiss_pressurized.wav", 0.42, 0.45)), (75.0, 3600.0), -29.0),
}

_IR_CACHE: dict[tuple[str, int], np.ndarray] = {}


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = 0.0 if abs(e1 - e0) < 1e-9 else max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _schroeder_allpass(x: np.ndarray, delay: int, g: float = 0.65) -> np.ndarray:
    """Single Schroeder allpass diffuser: H(z) = (-g + z^-D) / (1 - g*z^-D)."""
    n = len(x)
    if delay <= 0 or delay >= n:
        return x.copy()
    w, y = np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32)
    w[:delay], y[:delay] = x[:delay], -g * x[:delay]
    for pos in range(delay, n, delay):
        m = min(delay, n - pos)
        prev = w[pos - delay : pos - delay + m]
        cur = x[pos : pos + m] + g * prev
        w[pos : pos + m], y[pos : pos + m] = cur, prev - g * cur
    return y


def _rbj_shelf_sos(fc: float, gain_db: float, q: float = 0.707, kind: str = "low", sr: int = SR) -> np.ndarray:
    """RBJ low/high shelf biquad returned as 1x6 SciPy SOS array."""
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * min(max(20.0, fc), sr * 0.46) / float(sr)
    cw, sw = math.cos(w0), math.sin(w0)
    beta = 2.0 * math.sqrt(a) * (sw / (2.0 * max(0.2, q)))
    s = -1.0 if kind == "low" else 1.0
    b0 = a * ((a + 1) + s * (a - 1) * cw + beta)
    b1 = -2 * s * a * ((a - 1) + s * (a + 1) * cw)
    b2 = a * ((a + 1) + s * (a - 1) * cw - beta)
    a0 = (a + 1) - s * (a - 1) * cw + beta
    a1 = 2 * s * ((a - 1) - s * (a + 1) * cw)
    a2 = (a + 1) - s * (a - 1) * cw - beta
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def zero_silence_window(buf: np.ndarray, t0_s: float, t1_s: float, fade_out_ms: float = 10.0, fade_in_ms: float = 3.0, sr: int = SR) -> np.ndarray:
    """Apply smooth raised-cosine fade into exact `0.00000` silence across `[t0_s, t1_s]`."""
    n = len(buf)
    i0, i1 = max(0, min(n, int(round(t0_s * sr)))), max(0, min(n, int(round(t1_s * sr))))
    i1 = max(i0, i1)
    fo, fi = min(i0, max(0, int(round(fade_out_ms * 1e-3 * sr)))), min(n - i1, max(0, int(round(fade_in_ms * 1e-3 * sr))))
    if fo > 1:
        r = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo, dtype=np.float32)))
        buf[i0 - fo : i0] *= r[:, None] if buf.ndim == 2 else r
    if i1 > i0:
        buf[i0:i1] = 0.0
    if fi > 1:
        r = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi, dtype=np.float32)))
        buf[i1 : i1 + fi] *= r[:, None] if buf.ndim == 2 else r
    return buf


def build_room_ir(room_key: str = "bedroom", sr: int = SR) -> np.ndarray:
    """Cached stereo IR: Pre-delay + 6-tap asymmetric ER + 4x4 Hadamard FDN + 2x Schroeder AP (g=0.65) + 140Hz HPF."""
    key = (str(room_key).strip().lower(), int(sr))
    if key in _IR_CACHE:
        return _IR_CACHE[key]
    pre_ms, rt60, hf_hz, er_ratio, _, fdn_sc = ROOM_ACOUSTICS.get(key[0], ROOM_ACOUSTICS["bedroom"])
    ir_len = min(int(round(max(0.45, rt60 * 1.45) * sr)), int(2.6 * sr))
    pre_n = max(1, int(round(pre_ms * 1e-3 * sr)))

    er = np.zeros((ir_len, 2), dtype=np.float32)
    for ms_l, ms_r, g in ((5.3, 6.7, 0.56), (11.8, 14.1, 0.42), (19.4, 22.9, 0.31), (29.7, 34.3, 0.22), (43.1, 49.2, 0.15), (61.3, 68.7, 0.09)):
        dl, dr = pre_n + int(round(ms_l * fdn_sc * 1e-3 * sr)), pre_n + int(round(ms_r * fdn_sc * 1e-3 * sr))
        if dl < ir_len:
            er[dl, 0] += g; er[dl, 1] += g * 0.22
        if dr < ir_len:
            er[dr, 1] += g; er[dr, 0] += g * 0.22

    delays = [max(256, int(round(ms * fdn_sc * 1e-3 * sr))) for ms in (29.3, 43.9, 67.7, 94.1)]
    gains = np.array([10.0 ** (-3.0 * d / (sr * max(0.18, rt60))) for d in delays], dtype=np.float32)
    lp_a = float(math.exp(-2.0 * math.pi * min(hf_hz, sr * 0.42) / float(sr)))
    H = np.array([[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]], dtype=np.float32) * 0.5
    lines, ptrs, lp_st = [np.zeros(d, dtype=np.float32) for d in delays], [0, 0, 0, 0], np.zeros(4, dtype=np.float32)
    fdn, seed_i = np.zeros((ir_len, 2), dtype=np.float32), min(ir_len - 1, pre_n + int(0.008 * sr))
    for n_i in range(seed_i, ir_len):
        inp = 1.0 if n_i == seed_i else 0.0
        outs = np.array([lines[k][ptrs[k]] for k in range(4)], dtype=np.float32)
        lp_st = (1.0 - lp_a) * outs + lp_a * lp_st
        fb = H @ (lp_st * gains)
        fdn[n_i, 0] = 0.55 * outs[0] + 0.45 * outs[2] - 0.35 * outs[1]
        fdn[n_i, 1] = 0.55 * outs[1] + 0.45 * outs[3] - 0.35 * outs[2]
        for k in range(4):
            lines[k][ptrs[k]] = fb[k] + (inp * (1.0 if k % 2 == 0 else -0.85))
            ptrs[k] = (ptrs[k] + 1) % delays[k]

    for ch, ap_ms in ((0, (5.1, 7.3)), (1, (5.7, 7.9))):
        s = fdn[:, ch]
        for ms in ap_ms:
            s = _schroeder_allpass(s, int(round(ms * 1e-3 * sr)), g=0.65)
        fdn[:, ch] = s

    ir = (er / float(np.sqrt(np.sum(er ** 2) + 1e-12))) * er_ratio + (fdn / float(np.sqrt(np.sum(fdn ** 2) + 1e-12))) * (1.0 - er_ratio)
    ir = sosfilt(butter(2, 140.0, btype="highpass", fs=sr, output="sos"), ir, axis=0).astype(np.float32)
    ir = sosfilt(butter(2, min(hf_hz * 1.15, sr * 0.44), btype="lowpass", fs=sr, output="sos"), ir, axis=0).astype(np.float32)
    ir /= float(np.sqrt(np.mean(np.sum(ir ** 2, axis=0)) + 1e-12))
    _IR_CACHE[key] = ir.astype(np.float32)
    return _IR_CACHE[key]


def convolve_room_bus(rev_buf: np.ndarray, room_key: str = "bedroom", sr: int = SR, climax_sil: tuple[float, float] | None = None) -> np.ndarray:
    """Convolve unified stereo reverb bus via `fftconvolve`, optionally zeroing climax silence post-reverb."""
    if len(rev_buf) == 0 or float(np.max(np.abs(rev_buf))) < 1e-8:
        return np.zeros_like(rev_buf, dtype=np.float32)
    ir, n = build_room_ir(room_key, sr=sr), len(rev_buf)
    wet = np.column_stack([fftconvolve(rev_buf[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(rev_buf[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    if climax_sil is not None and climax_sil[1] > climax_sil[0]:
        zero_silence_window(wet, climax_sil[0], climax_sil[1], fade_out_ms=10.0, fade_in_ms=3.0, sr=sr)
    return wet


def build_room_ambience_bed(
    room_key: str, dur_s: float, climax_sil: tuple[float, float] | None = None,
    sr: int = SR, episode_samples_dir: str | Path | None = None, target_lufs: float | None = None,
    enabled: bool = False,
) -> np.ndarray:
    """Build continuous true-stereo room-tone bed (disabled by default -> pure digital silence)."""
    n_tot = int(round(float(dur_s) * sr))
    if not enabled:
        return np.zeros((n_tot, 2), dtype=np.float32)
    from studio_sfx_engine import load_foley, resolve_foley_path

    prim, fallbacks, bp_hz, def_lufs = ROOM_AMBIENCE_SPECS.get(str(room_key).strip().lower(), ROOM_AMBIENCE_SPECS["bedroom"])
    clip = None
    try:
        resolve_foley_path(prim, episode_samples_dir=episode_samples_dir)
        clip = load_foley(prim, bp=bp_hz, fade_in=0.02, fade_out=0.02, episode_samples_dir=episode_samples_dir, auto_trim=False)
    except FileNotFoundError:
        parts = []
        for fn, rate, wt in fallbacks:
            try:
                parts.append((load_foley(fn, rate=rate, bp=bp_hz, fade_in=0.02, fade_out=0.02, episode_samples_dir=episode_samples_dir, auto_trim=False), wt))
            except FileNotFoundError:
                continue
        if parts:
            ln = min(len(c) for c, _ in parts)
            clip = sum(c[:ln] * wt for c, wt in parts).astype(np.float32)
    if clip is None or len(clip) < 256:
        return np.zeros((n_tot, 2), dtype=np.float32)

    xf, pos = min(int(0.28 * sr), len(clip) // 4), 0
    step, bed = max(1, len(clip) - xf), np.zeros((n_tot, 2), dtype=np.float32)
    while pos < n_tot:
        seg = clip.copy()
        if pos > 0 and xf > 1:
            w = np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32)[:, None]
            seg[:xf] *= np.sin(w)
            pn = min(xf, n_tot - pos)
            bed[pos : pos + pn] *= np.cos(w[:pn])
        m = min(len(seg), n_tot - pos)
        bed[pos : pos + m] += seg[:m]
        pos += step

    r_ch = np.roll(bed[:, 1], int(round(1.37 * sr)) % max(1, n_tot))
    r_ch = _schroeder_allpass(_schroeder_allpass(r_ch, int(0.0063 * sr), 0.55), int(0.0097 * sr), 0.55)
    m_b, s_b = 0.5 * (bed[:, 0] + r_ch), 0.5 * (bed[:, 0] - r_ch) * 0.52
    bed = sosfilt(butter(2, 28.0, btype="highpass", fs=sr, output="sos"), np.column_stack([m_b + s_b, m_b - s_b]), axis=0).astype(np.float32)
    bed -= 0.29 * sosfilt(butter(2, [300.0, 3400.0], btype="bandpass", fs=sr, output="sos"), bed, axis=0).astype(np.float32)
    bed *= float(10.0 ** (float(target_lufs if target_lufs is not None else def_lufs) / 20.0)) / float(np.sqrt(np.mean(bed ** 2) + 1e-12))

    fi, fo = min(n_tot // 6, int(0.10 * sr)), min(n_tot // 6, int(0.14 * sr))
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    if climax_sil is not None and climax_sil[1] > climax_sil[0]:
        zero_silence_window(bed, climax_sil[0], climax_sil[1], fade_out_ms=12.0, fade_in_ms=6.0, sr=sr)
    return bed.astype(np.float32)


def world_to_spatial_params(world_pos: Sequence[float], cam_pose_fn: Callable[[float], tuple[Any, ...]], frame_f: float) -> tuple[float, float]:
    """Project 3D world point through `cam_pose_fn(frame_f)` -> `(ndc_x, dist_m)` without `bpy`."""
    from studio_framing_qa import project_world_to_ndc

    loc, tgt, lens_mm, _, _, roll_deg = cam_pose_fn(float(frame_f))
    ndc_x, _, _ = project_world_to_ndc(world_pos, loc, tgt, float(lens_mm), float(roll_deg))
    return (float(np.clip(ndc_x, -1.2, 1.2)), max(0.08, math.dist(tuple(float(v) for v in world_pos), tuple(float(v) for v in loc))))


def place_spatial_cue(
    dry_buf: np.ndarray, rev_buf: np.ndarray | None, sig: np.ndarray, t_s: float,
    gain: float = 1.0, ndc_x: float = 0.0, dist_m: float = 1.5, room_key: str = "bedroom",
    xray_weight: float = 0.0, wet_scale: float = 1.0, sr: int = SR,
) -> None:
    """Place Foley with NDC-X pan, 0.62ms ITD, -4.5dB@3.2kHz ILD, air LPF, +3dB@120Hz proximity & room send."""
    if len(sig) == 0:
        return
    st = np.column_stack([sig, sig]) if sig.ndim == 1 else sig[:, :2].copy()
    d, pan, xw = max(0.12, float(dist_m)), float(np.clip(float(ndc_x) * 0.85, -0.92, 0.92)), float(np.clip(xray_weight, 0.0, 1.0))
    g_dist = float(np.clip((1.0 / d) ** 0.85, 0.22, 1.65))
    fc_air = float(np.clip(18500.0 * math.exp(-0.14 * max(0.0, d - 0.5)), 2400.0, 18500.0))
    if fc_air < 17800.0:
        st = sosfilt(butter(2, fc_air, btype="lowpass", fs=sr, output="sos"), st, axis=0).astype(np.float32)
    prox = max(_smoothstep(0.45, 0.12, d), xw)
    if prox > 0.05:
        st = sosfilt(_rbj_shelf_sos(120.0, 3.0 * prox, 0.707, "low", sr), st, axis=0).astype(np.float32)
    if d < 0.25:
        mc, sc = 0.5 * (st[:, 0] + st[:, 1]), 0.5 * (st[:, 0] - st[:, 1]) * 0.45
        st = np.column_stack([mc + sc, mc - sc]).astype(np.float32)

    ang = (pan + 1.0) * (math.pi * 0.25)
    out = np.column_stack([st[:, 0] * math.cos(ang) * math.sqrt(2.0), st[:, 1] * math.sin(ang) * math.sqrt(2.0)]).astype(np.float32)
    ap = abs(pan)
    if ap > 0.03 and len(out) > 8:
        far, idx = (0 if pan > 0.0 else 1), np.arange(len(out), dtype=np.float32)
        out[:, far] = np.interp(idx - 0.00062 * ap * sr, idx, out[:, far], left=0.0, right=0.0).astype(np.float32)
        out[:, far] = sosfilt(_rbj_shelf_sos(3200.0, -4.5 * ap, 0.707, "high", sr), out[:, far]).astype(np.float32)

    i0 = int(round(float(t_s) * sr))
    mix_into_buffer(dry_buf, out, i0, gain=float(gain) * g_dist)
    if rev_buf is not None and wet_scale > 1e-4:
        nom_wet = ROOM_ACOUSTICS.get(str(room_key).strip().lower(), ROOM_ACOUSTICS["bedroom"])[4]
        send = float(np.clip(nom_wet * (0.25 + 0.75 * ((d / (d + 1.15)) ** 1.35)), 0.02, 0.72)) * float(wet_scale) * (1.0 - 0.95 * xw)
        if send > 1e-4:
            mix_into_buffer(rev_buf, out, i0, gain=float(gain) * g_dist * send)


def rubberband_slowmo_wav(sig: np.ndarray | str | Path, tempo: float = 0.25, pitch: float = 0.65, transients: str = "crisp", sr: int = SR) -> np.ndarray:
    """Time-stretch & pitch-shift real Foley via FFmpeg `rubberband` (zero chipmunk artifacts)."""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        if isinstance(sig, (str, Path)):
            in_p = Path(sig)
        else:
            arr = np.asarray(sig, dtype=np.float32)
            in_p = td_p / "rb_in.wav"
            wavfile.write(str(in_p), sr, np.column_stack([arr, arr]) if arr.ndim == 1 else arr[:, :2])
        out_p = td_p / "rb_out.wav"
        af = f"rubberband=tempo={float(tempo):.4f}:pitch={float(pitch):.4f}:transients={transients}:window=short"
        subprocess.run(["ffmpeg", "-y", "-i", str(in_p), "-af", af, "-ar", str(sr), "-ac", "2", "-c:a", "pcm_f32le", str(out_p), "-loglevel", "error"], check=True)
        _, y = wavfile.read(str(out_p))
    arr_out = np.asarray(y, dtype=np.float32)
    return np.column_stack([arr_out, arr_out]) if arr_out.ndim == 1 else arr_out[:, :2].copy()


def doppler_lpf_sweep(
    sig: np.ndarray, fc_start: float = 18000.0, fc_mid: float = 600.0, fc_end: float = 18000.0,
    pan_start: float = -0.72, pan_end: float = 0.72, rate_start: float = 1.20, rate_end: float = 0.80, sr: int = SR,
) -> np.ndarray:
    """12ms Hann OLA Doppler LPF sweep (`18kHz -> 600Hz -> 18kHz`) + varispeed + stereo pan trajectory."""
    st = np.column_stack([sig, sig]) if sig.ndim == 1 else sig[:, :2].copy()
    if len(st) < 64:
        return st
    up = resample_poly(st, 2, 1, axis=0).astype(np.float32)
    u = np.linspace(0.0, 1.0, len(st), dtype=np.float64)
    pos = np.cumsum(rate_start + (rate_end - rate_start) / (1.0 + np.exp(-8.0 * (u - 0.5)))) * 2.0
    pos = pos[pos < len(up) - 2]
    if len(pos) < 32:
        return st
    xg = np.arange(len(up), dtype=np.float64)
    vs = np.column_stack([CubicSpline(xg, up[:, 0])(pos), CubicSpline(xg, up[:, 1])(pos)]).astype(np.float32)
    win_n = max(64, int(round(0.012 * sr)) & ~1)
    hop, hann, n_out = win_n // 2, np.hanning(win_n).astype(np.float32)[:, None], len(vs)
    out, w_sum = np.zeros((n_out, 2), dtype=np.float32), np.zeros((n_out, 1), dtype=np.float32)
    for start in range(0, max(1, n_out - win_n + 1), hop):
        frac = (start + hop) / float(max(1, n_out))
        fc = float(np.clip((fc_start + (fc_mid - fc_start) * frac * 2.0) if frac <= 0.5 else (fc_mid + (fc_end - fc_mid) * (frac - 0.5) * 2.0), 120.0, sr * 0.46))
        blk = sosfilt(butter(2, fc, btype="lowpass", fs=sr, output="sos"), vs[start : start + win_n], axis=0).astype(np.float32)
        ang = (float(np.clip(pan_start + (pan_end - pan_start) * frac, -0.95, 0.95)) + 1.0) * (math.pi * 0.25)
        blk[:, 0] *= math.cos(ang) * math.sqrt(2.0); blk[:, 1] *= math.sin(ang) * math.sqrt(2.0)
        out[start : start + win_n] += blk * hann; w_sum[start : start + win_n] += hann
    return (out / np.maximum(w_sum, 1e-4)).astype(np.float32)
