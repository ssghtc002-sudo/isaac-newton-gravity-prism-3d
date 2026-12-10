"""gen_bgm.py — 122 BPM Modern Viral Science Score in D minor / F major (V8 16s, <= 220 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
for p in (str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import silencer_contract as C  # noqa: E402
from studio_audio_dsp import safe_pow  # noqa: E402

SR, BPM = 48000, 122.0
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"

# 8-step (1-bar, 8th-note) bass arp motifs in Hz: Dm -> Bb -> C -> F (D2 -> Bb1 -> C2 -> F2)
_BASS_ARP = (
    (73.42, 73.42, 110.00, 73.42, 87.31, 110.00, 130.81, 110.00),  # Dm  (D2 root)
    (58.27, 58.27,  87.31, 58.27, 73.42,  87.31, 110.00,  87.31),  # Bb  (Bb1 root)
    (65.41, 65.41,  98.00, 65.41, 82.41,  98.00, 130.81,  98.00),  # C   (C2 root)
    (87.31, 87.31, 130.81, 87.31, 110.00, 130.81,  98.00, 110.00), # F   (F2 root, Fmaj9 color)
)
_BASS_VELS = (1.00, 0.56, 0.84, 0.60, 0.92, 0.64, 0.80, 0.62)
_PAD_CHORDS = (
    (146.83, 220.00, 261.63, 329.63, 349.23),  # Dm9
    (116.54, 174.61, 220.00, 261.63, 293.66),  # Bbmaj7
    (130.81, 196.00, 261.63, 293.66, 329.63),  # Cadd9
    ( 87.31, 130.81, 196.00, 220.00, 329.63),  # Fmaj9 resolve
)


def _filt(x: np.ndarray, cut: float | tuple[float, float], btype: str, order: int = 2, causal: bool = False) -> np.ndarray:
    wn = [max(20.0, cut[0]), min(cut[1], SR * 0.48)] if isinstance(cut, tuple) else float(np.clip(cut, 20.0, SR * 0.48))
    sos = butter(order, wn, btype=btype, fs=SR, output="sos")
    return (sosfilt if causal else sosfiltfilt)(sos, x).astype(np.float32)


def _smooth(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    u = np.clip((x - e0) / max(1e-6, e1 - e0), 0.0, 1.0)
    return (u * u * (3.0 - 2.0 * u)).astype(np.float32)


def _build_kick(n_tot: int, eighth_s: float, t_enter: float, t_sil0: float, t_sil1: float, t_clack: float) -> tuple[np.ndarray, np.ndarray]:
    """Tight muted punch kick (95 -> 42 Hz, warm drive) starting right after gunshot (t > 0.65s)."""
    kn, dn = int(0.18 * SR), int(0.11 * SR)
    tk = np.arange(kn, dtype=np.float32) / SR
    ph = np.cumsum(2.0 * np.pi * (42.0 + 53.0 * np.exp(-tk / 0.017)) / SR)
    raw = (np.sin(ph) * (1.0 - np.exp(-tk / 0.0016)) * np.exp(-tk / 0.056)
           + np.sin(2.0 * np.pi * 155.0 * tk) * np.exp(-tk / 0.009) * 0.22) * np.clip((0.18 - tk) / 0.015, 0.0, 1.0)
    unit = _filt(np.tanh(raw * 1.48) / np.tanh(1.48), 275.0, "lowpass", order=3, causal=True)
    kick, duck = np.zeros(n_tot, dtype=np.float32), np.ones(n_tot, dtype=np.float32)
    d_env = (0.38 * np.exp(-(np.arange(dn, dtype=np.float32) / SR) / 0.046)).astype(np.float32)
    pat = (1.00, 0.00, 0.88, 0.44, 0.96, 0.00, 0.86, 0.40)
    for s8 in range(int(C.DURATION_S / eighth_s) + 1):
        th, m = s8 * eighth_s, s8 % 8
        if th <= t_enter or (t_sil0 - 0.14 <= th <= t_sil1 + 0.45) or th >= t_clack - 0.14:
            continue
        vel = ((0.54 if m in (0, 2, 4, 6) else 0.0) * float(np.clip((t_clack - 0.10 - th) / 1.4, 0.25, 1.0))
               if th > t_sil1 else (0.72 if s8 == 3 else (0.0 if (m == 7 and th < 3.80) else pat[m])))
        i0 = int(round(th * SR))
        if vel > 0.0 and i0 < n_tot:
            n = min(kn, n_tot - i0)
            kick[i0 : i0 + n] += unit[:n] * vel
            if vel >= 0.70:
                nd = min(dn, n_tot - i0)
                duck[i0 : i0 + nd] *= 1.0 - d_env[:nd] * vel
    return kick, duck


def _build_ticks(n_tot: int, step16_s: float, chord_s: float, t_enter: float, t_sil0: float, t_sil1: float, rng: np.random.Generator) -> np.ndarray:
    """Crisp high-passed 16th-note science ticks & ghost shakers with balanced stereo ping-pong groove."""
    buf = np.zeros((n_tot, 2), dtype=np.float32)
    hi = _filt(rng.standard_normal(n_tot + SR).astype(np.float32), (5400.0, 11800.0), "bandpass", order=3)
    top = _filt(rng.standard_normal(n_tot + SR).astype(np.float32), 7600.0, "highpass", order=2)
    hi = np.tanh((hi / (float(np.std(hi)) + 1e-6)) * 0.55).astype(np.float32)
    top = np.tanh((top / (float(np.std(top)) + 1e-6)) * 0.55).astype(np.float32)
    vels = (0.72, 0.30, 0.96, 0.36, 0.68, 0.32, 1.00, 0.40, 0.74, 0.30, 0.94, 0.38, 0.70, 0.34, 0.98, 0.44)
    pans = (-0.28, 0.26, -0.44, 0.24, 0.28, -0.26, 0.44, -0.24, -0.30, 0.28, -0.42, 0.26, 0.30, -0.28, 0.42, -0.26)
    nt, ng = int(0.044 * SR), int(0.050 * SR)
    tt, tg = np.arange(nt, dtype=np.float32) / SR, np.arange(ng, dtype=np.float32) / SR
    ping = (np.sin(2.0 * np.pi * 7200.0 * tt) * 0.6 + np.sin(2.0 * np.pi * 9800.0 * tt) * 0.4) * np.exp(-tt / 0.0048) * 0.14
    for s16 in range(int(C.DURATION_S / step16_s) + 1):
        th, m = s16 * step16_s, s16 % 16
        if th < t_enter + 0.05 or (t_sil0 - 0.04 <= th <= t_sil1 + 0.12) or th >= 14.42:
            continue
        macro = (0.66 + 0.20 * ((th - t_enter) / max(1e-5, chord_s - t_enter)) if th < chord_s else
                 (0.94 + 0.22 * float(np.clip((th - chord_s) / max(1e-5, t_sil0 - chord_s), 0.0, 1.0)) if th < t_sil0
                  else 0.46 * float(np.clip((14.42 - th) / 2.0, 0.0, 1.0))))
        i0, off = int(round(th * SR)), (s16 * 1399) % SR
        if m % 2 == 0:
            dec = 0.0125 if m in (2, 6, 10, 14) else 0.0088
            env = (1.0 - np.exp(-tt / 0.0010)) * np.exp(-tt / dec) * np.clip((0.044 - tt) / 0.004, 0.0, 1.0)
            sig = hi[off : off + nt] * env + ping * (1.0 if m in (2, 6, 10, 14) else 0.5)
        else:
            env = (1.0 - np.exp(-tg / 0.0028)) * np.exp(-tg / 0.016) * np.clip((0.050 - tg) / 0.005, 0.0, 1.0)
            sig = (0.55 * hi[off : off + ng] + 0.45 * top[off : off + ng]) * env
        n = min(len(sig), n_tot - i0)
        if i0 >= 0 and n > 0:
            ang, g = (pans[m] + 1.0) * (0.25 * np.pi), vels[m] * macro
            buf[i0 : i0 + n, 0] += sig[:n] * float(g * np.cos(ang))
            buf[i0 : i0 + n, 1] += sig[:n] * float(g * np.sin(ang))
    return buf


def _build_bass(n_tot: int, eighth_s: float, chord_s: float, t_enter: float, t_sil0: float, t_sil1: float, duck: np.ndarray) -> np.ndarray:
    """Filtered triangle+sine 8th-note plucky bass arp (D2->Bb1->C2->F2, strictly < 450 Hz)."""
    bass, ln = np.zeros(n_tot, dtype=np.float32), int(0.27 * SR)
    tn = np.arange(ln, dtype=np.float32) / SR
    tail = np.clip((0.27 - tn) / 0.012, 0.0, 1.0)
    e_body = (1.0 - np.exp(-tn / 0.0025)) * np.exp(-tn / 0.145) * tail
    e_bite = (1.0 - np.exp(-tn / 0.0018)) * np.exp(-tn / 0.038) * tail
    for s8 in range(int(C.DURATION_S / eighth_s) + 1):
        th, m = s8 * eighth_s, s8 % 8
        if th < t_enter + 0.05 or (t_sil0 - 0.04 <= th <= t_sil1 + 0.24) or th >= 14.75:
            continue
        ci = 0 if th < chord_s else (1 if th < 2.0 * chord_s else (2 if th < t_sil0 else 3))
        ph = 2.0 * np.pi * _BASS_ARP[ci][m] * tn
        tri = 0.81 * (np.sin(ph) - np.sin(3.0 * ph) / 9.0 + np.sin(5.0 * ph) / 25.0)
        note = (0.64 * np.sin(ph) + 0.36 * tri) * e_body + (tri + 0.26 * np.sin(2.0 * ph)) * e_bite * 0.46
        if ci == 3 and m in (0, 3):  # Warm F1 sub anchor beneath Beat 4 F2 resolve
            note += np.sin(0.5 * ph) * e_body * 0.34
        gain = _BASS_VELS[m] * (0.78 if s8 == 3 else (0.72 * float(np.clip((14.80 - th) / 1.8, 0.15, 1.0)) if ci == 3 else 1.0))
        i0 = int(round(th * SR))
        n = min(ln, n_tot - i0)
        if n > 0:
            bass[i0 : i0 + n] += note[:n] * gain
    return (_filt(_filt(bass, 390.0, "lowpass", order=4), 36.0, "highpass", order=2) * duck).astype(np.float32)


def _build_pad(n_tot: int, t: np.ndarray, t_b2: float, t_b3: float, t_sil0: float, t_sil1: float, t_clack: float) -> np.ndarray:
    """Lush detuned stereo string/pad blooming in Beats 2-3 -> warm Fmaj9 resolve in Beat 4."""
    pad, pans = np.zeros((n_tot, 2), dtype=np.float32), (-0.48, 0.48, -0.30, 0.30, 0.0)
    spans = ((0, 0.00, t_b2 + 0.65, 0.18, 0.68, 0.48), (1, t_b2 - 0.05, t_b3 + 0.62, 0.72, 0.68, 0.88),
             (2, t_b3 - 0.05, t_sil0 + 0.05, 0.72, 0.04, 1.00), (3, t_sil1 - 0.04, C.DURATION_S, 0.48, 0.50, 1.15))
    for ci, ts, te, fi, fo, lvl in spans:
        i0, i1 = max(0, int(round(ts * SR))), min(n_tot, int(round(te * SR)))
        if i1 <= i0:
            continue
        tw, dur = t[i0:i1] - ts, max(1e-5, te - ts)
        win = _smooth(0.0, fi, tw) * (1.0 - _smooth(dur - fo, dur, tw)) * lvl
        win *= (0.45 + 0.55 * _smooth(0.65, 1.60, t[i0:i1])) if ci == 0 else ((0.42 + 0.58 * _smooth(t_sil1, t_sil1 + 0.90, t[i0:i1])) if ci == 3 else 1.0)
        for vi, f0 in enumerate(_PAD_CHORDS[ci]):
            lfo = np.sin(2.0 * np.pi * (0.24 + 0.05 * vi) * tw + vi * 1.1)
            ph_l = np.cumsum(2.0 * np.pi * f0 * (0.9968 + 0.0008 * lfo) / SR) + vi * 0.7
            ph_r = np.cumsum(2.0 * np.pi * f0 * (1.0032 - 0.0008 * lfo) / SR) + vi * 0.7
            wl = 0.62 * np.sin(ph_l) + 0.24 * np.sin(2.0 * ph_l) + 0.10 * np.sin(3.0 * ph_l) + 0.04 * np.sin(4.0 * ph_l)
            wr = 0.62 * np.sin(ph_r) + 0.24 * np.sin(2.0 * ph_r) + 0.10 * np.sin(3.0 * ph_r) + 0.04 * np.sin(4.0 * ph_r)
            ang = (pans[vi] + 1.0) * (0.25 * np.pi)
            pad[i0:i1, 0] += (0.80 * wl + 0.20 * wr) * win * float(np.cos(ang)) * 0.25
            pad[i0:i1, 1] += (0.80 * wr + 0.20 * wl) * win * float(np.sin(ang)) * 0.25
    shim = _smooth(t_sil1 + 0.12, t_sil1 + 1.10, t) * (1.0 - _smooth(15.20, 15.95, t)) * 0.11
    pad[:, 0] += (np.sin(2.0 * np.pi * 523.25 * t) * 0.55 + np.sin(2.0 * np.pi * 659.25 * t) * 0.45) * shim
    pad[:, 1] += (np.sin(2.0 * np.pi * 523.25 * 1.0025 * t + 0.25) * 0.55 + np.sin(2.0 * np.pi * 659.25 * 0.9975 * t + 0.4) * 0.45) * shim
    breath = 1.0 - 0.11 * (1.0 - _smooth(t_sil0 - 0.10, t_sil1 + 0.05, t)) * (0.5 - 0.5 * np.cos(2.0 * np.pi * (BPM / 60.0) * t))
    clack_dip = 1.0 - 0.18 * np.exp(-((t - t_clack) / 0.18) ** 2)
    for c in range(2):
        ch = _filt(_filt(pad[:, c], 105.0, "highpass", order=2), 1400.0, "lowpass", order=3)
        pad[:, c] = (ch - _filt(ch, (450.0, 3400.0), "bandpass", order=2) * 0.42) * breath * clack_dip
    return pad


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng, n_tot = np.random.default_rng(20261210), int(round(C.DURATION_S * SR))
    t, beat_s = np.arange(n_tot, dtype=np.float32) / SR, 60.0 / BPM
    eighth_s, step16_s, chord_s = beat_s * 0.5, beat_s * 0.25, beat_s * 8.0
    t_enter = max(0.65, C.EV["shot_fire"] / C.FPS + 0.18)
    t_b2, t_b3 = C.BEATS["B2_BAFFLE_TRAP"][0] / C.FPS, C.BEATS["B3_SWIRL_COOL"][0] / C.FPS
    t_sil0, t_sil1, t_clack = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS, C.EV["slide_clack_shut"] / C.FPS

    kick, duck = _build_kick(n_tot, eighth_s, t_enter, t_sil0, t_sil1, t_clack)
    ticks = _build_ticks(n_tot, step16_s, chord_s, t_enter, t_sil0, t_sil1, rng)
    bass = _build_bass(n_tot, eighth_s, chord_s, t_enter, t_sil0, t_sil1, duck)
    pad = _build_pad(n_tot, t, t_b2, t_b3, t_sil0, t_sil1, t_clack)

    u_rise = np.clip((t - 10.35) / max(1e-5, t_sil0 - 10.35), 0.0, 1.0)
    rise_env = safe_pow(u_rise, 2.2) * (1.0 - _smooth(t_sil0 - 0.012, t_sil0 + 0.01, t))
    air = _filt(rng.standard_normal(n_tot).astype(np.float32), (2600.0, 6800.0), "bandpass", order=2)
    riser = (air * 0.36 + np.sin(2.0 * np.pi * (293.66 + 35.97 * u_rise) * t) * 0.14) * rise_env

    stereo = np.empty((n_tot, 2), dtype=np.float32)
    for c in range(2):
        mix_c = kick * 0.54 + bass * 0.42 + ticks[:, c] * 0.44 + pad[:, c] * 0.80 + riser * 0.12
        stereo[:, c] = _filt(np.tanh(mix_c * 1.12) / np.tanh(1.12), 28.0, "highpass", order=2)

    # Exact 300ms smooth-ramped (8ms raised-cosine) silence across bgm_silence_start..bgm_resume
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.008 * SR))
    rcos = lambda n, up: (0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n, dtype=np.float32))) if up else 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, n, dtype=np.float32))))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = rcos(s0 - max(0, s0 - fade), False)
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = rcos(min(n_tot, s1 + fade) - s1, True)
    mute[: int(0.04 * SR)] *= rcos(int(0.04 * SR), True)
    mute[-int(0.48 * SR) :] *= rcos(int(0.48 * SR), False)

    stereo *= mute[:, None]
    stereo *= 0.78 / (float(np.max(np.abs(stereo))) or 1.0)
    if not np.isfinite(stereo).all():
        raise RuntimeError("Non-finite values detected in BGM buffer")
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[BGM] 122 BPM Dm->Bb->C->F score, exact {(s1 - s0) / SR * 1000:.0f}ms mute ({s0 / SR:.2f}s..{s1 / SR:.2f}s) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
