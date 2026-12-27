"""gen_bgm.py — S3-12 V5 Dry-Float FluidSynth Bedroom Suspense (118 BPM Dm->D, 5-Act Arc, <= 340 lines)."""
from __future__ import annotations

import math, shutil, struct, subprocess, sys, tempfile, wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
from studio_spatial_audio import build_room_ir, zero_silence_window  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 508475  # 118.0 BPM Bedroom Suspense (Dm -> D Major)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S = TEMPO_US / 1_000_000.0  # 0.508475s
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_pillows_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.217) -> float:
    return float((int(k) * 0.6180339887498949 + seed) % 1.0)


def _vlq(val: int) -> bytes:
    v = max(0, int(val))
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 kits, CC1/11/64/74 & PitchBend."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_S))), prio, msg))

    def setup(self, ch: int, prog: int, bank: int = 0, pan: int = 64, vol: int = 86, expr: int = 96, bright: int = 72, bend_ct: float = 0.0) -> None:
        if ch != 9:
            self._add(ch, 0.0, 0, bytes([0xB0 | ch, 0, bank & 0x7F]))
            self._add(ch, 0.0, 1, bytes([0xB0 | ch, 32, 0]))
        self._add(ch, 0.0, 2, bytes([0xC0 | ch, prog & 0x7F]))
        for pr, cc, val in ((3, 7, vol), (4, 10, pan), (5, 11, expr), (6, 74, bright), (7, 91, 0), (8, 93, 0)):
            self._add(ch, 0.0, pr, bytes([0xB0 | ch, cc, max(0, min(127, val))]))
        if abs(bend_ct) > 0.1:
            pb = max(0, min(16383, int(round(8192 + (bend_ct / 200.0) * 8192.0))))
            self._add(ch, 0.0, 9, bytes([0xE0 | ch, pb & 0x7F, (pb >> 7) & 0x7F]))

    def cc(self, ch: int, cc_num: int, val: int, t_s: float) -> None:
        self._add(ch, t_s, 14, bytes([0xB0 | ch, cc_num & 0x7F, max(0, min(127, int(val)))]))

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 82, jit_k: int = 0, lag_ms: float = 0.0) -> None:
        tj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3
        vj = int(round((_u(jit_k + 13, 0.71) - 0.5) * 16.0))
        p, v = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj))
        t_on = max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t_on + max(0.035, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 76, spread_ms: float = 16.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.025))
            self.cc(ch, 64, 127, t0 + 0.010)
            self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.030))
        for i, p in enumerate(pitches):
            self.note(ch, p, t0 + i * (spread_ms * 1e-3), dur, vel=vel - i * 2, jit_k=k0 + i * 5)

    def cc_scurve(self, ch: int, cc_num: int, t0: float, t1: float, v0: int, v1: int, steps: int = 40) -> None:
        for i in range(steps + 1):
            u = i / float(max(1, steps))
            s = u * u * (3.0 - 2.0 * u)
            self.cc(ch, cc_num, int(round(v0 + (v1 - v0) * s)), t0 + (t1 - t0) * u)

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + TEMPO_US.to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
        chunks = [b"MTrk" + struct.pack(">I", len(t0_ev)) + t0_ev]
        for ch in sorted(self.tracks):
            buf, prev = bytearray(), 0
            for tick, _, msg in sorted(self.tracks[ch], key=lambda x: (x[0], x[1])):
                buf.extend(_vlq(tick - prev))
                buf.extend(msg)
                prev = tick
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_bedroom_suspense_midi() -> bytes:
    """24.00s S3-12 V5 Bedroom Suspense (118 BPM Dm->D): Rhodes+Celesta+Pizz+Cello/CBass+Tremolo+Brush+Lullaby."""
    m = _MidiScore()
    RHD1, RHD2, CLS, PIZ, CEL, BAS, TRM, STR, TMP, DRUM, HRP, RCYM = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
    m.setup(RHD1, 4, bank=0, pan=48, vol=86, expr=90, bright=70)
    m.setup(RHD2, 4, bank=8, pan=80, vol=72, expr=86, bright=66, bend_ct=6.0)
    m.setup(CLS, 8, bank=0, pan=84, vol=74, expr=86, bright=80)
    m.setup(PIZ, 45, bank=0, pan=44, vol=94, expr=98, bright=82)
    m.setup(CEL, 42, bank=0, pan=42, vol=90, expr=92, bright=68)
    m.setup(BAS, 43, bank=0, pan=62, vol=92, expr=96, bright=60)
    m.setup(TRM, 44, bank=0, pan=46, vol=78, expr=56, bright=64, bend_ct=-5.0)
    m.setup(STR, 48, bank=0, pan=82, vol=82, expr=60, bright=70, bend_ct=5.0)
    m.setup(TMP, 47, bank=0, pan=52, vol=96, expr=104, bright=74)
    m.setup(DRUM, 40, bank=128, pan=64, vol=74, expr=88, bright=76)  # Brush Kit
    m.setup(HRP, 46, bank=0, pan=78, vol=82, expr=92, bright=76)
    m.setup(RCYM, 119, bank=0, pan=64, vol=84, expr=96, bright=78)

    t_hit1 = float(V.EV.get("pillow1_hit", 296)) / float(V.FPS)        # 4.93s
    t_rew = float(V.EV.get("rewind_start", 382)) / float(V.FPS)        # 6.37s
    t_stk = float(V.EV.get("stack_start", 474)) / float(V.FPS)         # 7.90s
    t_s2 = float(V.EV.get("shot2_fire", 626)) / float(V.FPS)           # 10.43s
    t_xr = float(V.EV.get("xray_start", 702)) / float(V.FPS)           # 11.70s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS) # 18.10s
    t_res = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)         # 18.40s
    t_clk = float(V.EV.get("clock_cut", 1213)) / float(V.FPS)          # 20.22s
    t_duv = float(V.EV.get("blanket_pull", 1296)) / float(V.FPS)       # 21.60s
    t_end = 22.75

    # ACT 1 HOOK (0.48s..t_rew): 0..0.48s strictly silent; open Dm9/Fmaj9 Rhodes + Celesta + Pizz + Brush -> bVI/bII snap
    m.strum(RHD1, (50, 57, 64, 69), 0.50, 2.05, vel=72, spread_ms=18.0, k0=1)
    m.strum(RHD2, (50, 57, 65, 72), 2.58, max(0.8, t_hit1 - 2.64), vel=68, spread_ms=20.0, k0=9)
    # Dark harmonic snap (Bb / Eb bVI-bII) on pillow1_hit (4.93s)
    m.strum(RHD1, (46, 53, 62, 65), t_hit1, max(0.6, t_rew - t_hit1 - 0.08), vel=82, spread_ms=12.0, k0=17)
    m.strum(RHD2, (51, 58, 63, 67), t_hit1 + 0.68, max(0.4, t_rew - t_hit1 - 0.74), vel=76, spread_ms=14.0, k0=23)
    for idx, (dt_c, pc) in enumerate(((0.56, 76), (1.06, 79), (1.58, 81), (2.22, 74), (2.94, 77), (3.80, 76))):
        m.note(CLS, pc, dt_c, 0.38, vel=64, jit_k=idx * 3)
    tp, k = 0.50, 0
    while tp < t_rew - 0.08:
        step = BEAT_S * (0.50 if tp < t_hit1 else 0.375)
        sw = (0.016 if (k % 2 == 1) else 0.0)
        acc = 12 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        piz_seq = (62, 65, 69, 72, 69, 65, 64, 69) if tp < t_hit1 else (62, 65, 70, 69, 65, 63, 62, 58)
        m.note(PIZ, piz_seq[k % 8], tp + sw, 0.065, vel=78 + acc, jit_k=100 + k)
        if k % 2 == 0:
            m.note(BAS, (38 if tp < t_hit1 else 34) if (k % 4 == 0) else 45, tp, step * 1.4, vel=82 + acc // 2, jit_k=150 + k, lag_ms=5.0)
        if k % 2 == 0:
            m.note(DRUM, 36 if (k % 4 == 0) else 40, tp + sw, 0.08, vel=62 + acc, jit_k=200 + k, lag_ms=-2.0)
        if k % 2 == 1:
            m.note(DRUM, 51, tp + sw, 0.12, vel=52, jit_k=220 + k)  # Soft brush ride
        if tp >= t_hit1 and k % 2 == 0:
            m.note(CEL, 38 if (k % 4 == 0) else 41, tp, step * 1.6, vel=84, jit_k=250 + k, lag_ms=8.0)
        tp += step; k += 1

    # ACT 2 REWIND & ESCALATION (t_rew..t_s2): Reverse cymbal + Harp sweep, 1-bar bass drop at setup, +2st (Em) re-entry
    m.note(RCYM, 60, t_rew, 0.72, vel=86, jit_k=301)
    for i, ph in enumerate((50, 57, 62, 65, 69, 74, 77)):
        m.note(HRP, ph, t_rew + 0.08 + i * 0.085, 0.34, vel=72 + i * 3, jit_k=310 + i)
    tp, k = t_stk, 0
    while tp < t_s2 - 0.10:
        step = BEAT_S * 0.375
        sw = 0.014 if (k % 2 == 1) else 0.0
        drop_bar = tp < t_stk + 0.85  # Drop bass 1st bar of stack setup, punch back in +2st (Em)
        sh = 0 if drop_bar else 2
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (62, 65, 69, 68, 65, 62, 60, 65)[k % 8] + sh, tp + sw, 0.060, vel=82 + acc, jit_k=350 + k)
        if not drop_bar and k % 2 == 0:
            m.note(BAS, (38 if (k % 4 == 0) else 45) + sh, tp, step * 1.45, vel=88 + acc // 2, jit_k=390 + k, lag_ms=5.0)
            m.note(CEL, (38, 41, 45, 43)[(k // 2) % 4] + sh, tp, step * 1.65, vel=84, jit_k=410 + k, lag_ms=9.0)
        if not drop_bar:
            m.note(DRUM, 36 if (k % 4 == 0) else (40 if (k % 4 == 2) else 51), tp + sw, 0.09, vel=68 + acc // 2, jit_k=430 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 3 X-RAY SCIENCE (t_xr..t_cresc): Strip drums 2.0s (Celesta + Pizz + CBass pedal), rebuild spiccato 16ths
    t_cresc = t_sil0 - 3.00  # 15.10s
    m.cc_scurve(CEL, 11, t_xr, t_cresc, 68, 98, steps=36)
    m.note(BAS, 38, t_xr, 1.95, vel=84, jit_k=480, lag_ms=6.0)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_xr + 2.00
        step = BEAT_S * (0.375 if in_strip else (0.28 if tp < t_cresc else 0.24))
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (62, 65, 69, 68, 65, 62, 60, 65)[k % 8], tp, 0.055, vel=(74 if in_strip else 86) + acc, jit_k=500 + k)
        if in_strip and k % 2 == 0:
            m.note(CLS, (74, 77, 81, 76)[(k // 2) % 4], tp + 0.02, 0.22, vel=62, jit_k=530 + k)
        if not in_strip and k % 2 == 0:
            m.note(CEL, (38, 38, 41, 45, 44, 41, 40, 38)[(k // 2) % 8], tp, step * 1.4, vel=88 + acc // 2, jit_k=560 + k, lag_ms=8.0)
            m.note(BAS, 38 if (k % 4 == 0) else 45, tp, step * 1.35, vel=86, jit_k=590 + k)
        if tp >= t_cresc and k % 2 == 0:
            m.note(TMP, 38 if (k % 4 == 0) else 45, tp, 0.16, vel=76 + min(38, int((tp - t_cresc) * 13.0)), jit_k=620 + k, lag_ms=-3.0)
        tp += step; k += 1

    # ACT 4 CLIMAX -> GUILLOTINE (t_cresc..t_sil0): 3s exponential Tremolo + Strings + Timpani roll -> exact 300ms 0.00000!
    m.strum(TRM, (50, 57, 65, 69), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, sustain=False, k0=700)
    m.strum(STR, (50, 57, 62, 69), t_cresc, t_sil0 - t_cresc - 0.03, vel=82, spread_ms=10.0, sustain=False, k0=710)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 48, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 52, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 56, 98, steps=36)
    m.cc_scurve(STR, 1, t_cresc, t_sil0 - 0.03, 20, 62, steps=24)
    m.note(TMP, 45, t_sil0 - 0.12, 0.10, vel=116, jit_k=730, lag_ms=-2.0)

    # ACT 5 PAYOFF BLOOM & LULLABY BUTTON STING (t_res=18.40s..22.75s): D Major Lydian relief -> music-box lullaby!
    m.cc(STR, 11, 102, t_res); m.cc(CEL, 11, 88, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 38, t_res, 0.45, vel=106, jit_k=750, lag_ms=0.0)
    m.note(BAS, 38, t_res, max(1.0, t_clk - t_res - 0.06), vel=92, jit_k=751, lag_ms=0.0)
    m.strum(STR, (50, 57, 62, 66, 73), t_res + 0.01, 1.75, vel=84, spread_ms=12.0, sustain=False, k0=760)
    m.cc_scurve(STR, 11, t_res + 0.02, t_res + 1.72, 102, 48, steps=32)
    for i, ph in enumerate((62, 66, 69, 73, 74, 78)):
        m.note(HRP, ph, t_res + 0.03 + i * 0.11, 0.48, vel=80 - i * 2, jit_k=770 + i)
    m.strum(RHD1, (50, 57, 66, 73), t_res + 0.55, max(0.8, t_clk - t_res - 0.60), vel=70, spread_ms=18.0, k0=785)
    m.strum(RHD2, (55, 62, 66, 71), t_clk, max(0.8, t_duv - t_clk - 0.06), vel=68, spread_ms=18.0, k0=795)
    m.strum(RHD1, (50, 57, 62, 66), t_duv, max(0.6, t_end - t_duv - 0.08), vel=64, spread_ms=20.0, k0=805)
    # Cheeky music-box celesta + pizz lullaby button sting (clock check -> duvet sleep)
    for i, (tc, pc) in enumerate(((t_clk + 0.04, 74), (t_clk + 0.36, 78), (t_clk + 0.68, 81), (t_clk + 1.00, 76),
                                  (t_duv + 0.04, 78), (t_duv + 0.38, 76), (t_duv + 0.72, 74))):
        if tc < t_end - 0.18:
            m.note(CLS, pc, tc, 0.34, vel=72 - i * 3, jit_k=820 + i)
            m.note(PIZ, pc - 12, tc + 0.01, 0.12, vel=68 - i * 3, jit_k=840 + i)
    m.note(BAS, 43, t_clk, max(0.7, t_duv - t_clk - 0.06), vel=76, jit_k=860)
    m.note(BAS, 38, t_duv, max(0.6, t_end - t_duv - 0.10), vel=72, jit_k=861)
    m.note(HRP, 74, t_end - 0.36, 0.34, vel=66, jit_k=870)
    return m.to_bytes()


def _rbj_peak_sos(fc: float, gain_db: float, q: float, sr: int = SR) -> np.ndarray:
    a, w0 = 10.0 ** (gain_db / 40.0), 2.0 * math.pi * fc / float(sr)
    alpha = math.sin(w0) / (2.0 * max(0.2, q))
    b0, b1, b2 = 1.0 + alpha * a, -2.0 * math.cos(w0), 1.0 - alpha * a
    a0, a1, a2 = 1.0 + alpha / a, -2.0 * math.cos(w0), 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _rbj_hi_shelf_sos(fc: float, gain_db: float, q: float = 0.707, sr: int = SR) -> np.ndarray:
    a, w0 = 10.0 ** (gain_db / 40.0), 2.0 * math.pi * fc / float(sr)
    cw, beta = math.cos(w0), 2.0 * math.sqrt(a) * (math.sin(w0) / (2.0 * max(0.2, q)))
    b0 = a * ((a + 1) + (a - 1) * cw + beta); b1 = -2 * a * ((a - 1) + (a + 1) * cw); b2 = a * ((a + 1) + (a - 1) * cw - beta)
    a0 = (a + 1) - (a - 1) * cw + beta; a1 = 2 * ((a - 1) - (a + 1) * cw); a2 = (a + 1) - (a - 1) * cw - beta
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _cinema_bgm_bus_dsp(raw: np.ndarray) -> np.ndarray:
    """Post-FluidSynth cinema bus: 32Hz HPF, vocal-pocket EQ, FDN plate IR, M/S width (<140Hz mono), 2x tape sat."""
    n = len(raw)
    sig = sosfilt(butter(4, 32.0, btype="highpass", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(320.0, -1.8, 1.2), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(1500.0, -3.0, 0.9), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_hi_shelf_sos(7500.0, 2.2, 0.707), sig, axis=0).astype(np.float32)

    # Real FDN Plate/Hall Reverb (16% wet send, BPF 220Hz-5.2kHz)
    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_plate", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.16 * wet).astype(np.float32)

    # LR4 Mid-Side Cinema Width: strict MONO <140Hz, unity 140-300Hz, WIDE >300Hz (Side*1.24 + +1.5dB@6kHz)
    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid = s_ch - s_lo - s_hi
    s_hi = sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.24).astype(np.float32)
    s_out = s_mid + s_hi  # s_lo == 0 -> strict mono <140Hz!
    sig = np.column_stack([m_ch + s_out, m_ch - s_out]).astype(np.float32)

    # 2x oversampled asymmetric tape saturation + -1.5 dBFS peak trim
    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    pk_u = float(np.max(np.abs(up))) or 1.0
    x_u = up * (0.85 / pk_u)
    sat = (np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32)
    out = resample_poly(sat, 1, 2, axis=0)[:n].astype(np.float32)
    pk = float(np.max(np.abs(out))) or 1.0
    return (out * ((10.0 ** (-1.5 / 20.0)) / pk)).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.48s cold-open zero, exact 300ms (f1086..1104) 0.00000 + 3ms resume, outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.480, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    t_sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)
    t_res = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)
    zero_silence_window(sig, t_sil0, t_res, fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    f0, f1 = int(round(22.25 * SR)), int(round(22.85 * SR))
    if f1 > f0 and f1 <= n_tot:
        sig[f0:f1] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, f1 - f0, dtype=np.float32))))[:, None]
        sig[f1:] = 0.0
    return sig.astype(np.float32)


def _render_fluidsynth_v5(midi_bytes: bytes, out_ogg: Path) -> np.ndarray:
    if not SF2_PATH.is_file(): raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None: raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_p, dsp_p = Path(td) / "score_v5.mid", Path(td) / "raw_f32.wav", Path(td) / "dsp_f32.wav"
        mid_p.write_bytes(midi_bytes)
        subprocess.run([
            "fluidsynth", "-ni", "-q", "-r", str(SR), "-g", "0.65", "-o", "audio.file.format=float",
            "-o", "synth.polyphony=256", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0",
            "-F", str(raw_p), str(SF2_PATH), str(mid_p),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _, raw_f32 = wavfile.read(str(raw_p))
        sig = _enforce_digital_silences(_cinema_bgm_bus_dsp(np.asarray(raw_f32, dtype=np.float32)))
        wavfile.write(str(dsp_p), SR, sig)
        subprocess.run(["ffmpeg", "-y", "-i", str(dsp_p), "-c:a", "libvorbis", "-q:a", "8", str(out_ogg), "-loglevel", "error"], check=True)
    return sig


def _decode_ogg_f32(ogg_path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        tmp_p = Path(td) / "dec_v5.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp_p), "-loglevel", "error"], check=True)
        _, y = wavfile.read(str(tmp_p))
    return _enforce_digital_silences(np.asarray(y, dtype=np.float32))


def generate_bgm(force_rebuild: bool = False) -> Path:
    sig = _render_fluidsynth_v5(_compose_bedroom_suspense_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-12 V5 Dry-Float Bedroom Suspense (118 BPM Dm->D) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
