"""gen_bgm.py — S3-15 V5 Dry-Float FluidSynth Bowling Retro Funk (116 BPM Em/G, 58% swing, <= 340 lines)."""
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
TEMPO_US = 517241  # 116.0 BPM Bowling Retro Funk (Em/G, 58% swing)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S, SWING_RATIO = TEMPO_US / 1_000_000.0, 0.58
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_bowling_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.319) -> float:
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

    def setup(self, ch: int, prog: int, bank: int = 0, pan: int = 64, vol: int = 86, expr: int = 96, bright: int = 74, bend_ct: float = 0.0) -> None:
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

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84, jit_k: int = 0, lag_ms: float = 0.0) -> None:
        tj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3
        vj = int(round((_u(jit_k + 13, 0.71) - 0.5) * 16.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t_on + max(0.032, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 78, spread_ms: float = 15.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.024)); self.cc(ch, 64, 127, t0 + 0.010); self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.028))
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
                buf.extend(_vlq(tick - prev)); buf.extend(msg); prev = tick
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_bowling_funk_midi() -> bytes:
    """24.00s S3-15 V5 Bowling Retro Funk (116 BPM Em/G, 58% swing): Clav+FunkGtr+Slap+Vibes+Horns -> 300ms Silence -> 7-10 Sting."""
    m = _MidiScore()
    CLV, FGTR, SLAP, VIB, RHD, HRN, BRS, CEL, TRM, DRUM, STR, TMP, BAS2, RCYM = range(14)
    for args in (
        (CLV, 7, 0, 42, 86, 94, 84, 0.0), (FGTR, 28, 8, 86, 82, 92, 82, 0.0), (SLAP, 36, 0, 62, 94, 98, 76, 0.0),
        (VIB, 11, 0, 82, 78, 90, 80, 0.0), (RHD, 4, 0, 48, 74, 88, 68, 0.0), (HRN, 60, 0, 44, 88, 94, 74, -5.0),
        (BRS, 61, 0, 84, 86, 96, 80, 5.0), (CEL, 42, 0, 44, 90, 92, 68, 0.0), (TRM, 44, 0, 38, 80, 52, 66, -6.0),
        (DRUM, 8, 128, 64, 84, 94, 78, 0.0), (STR, 48, 0, 88, 82, 58, 72, 6.0), (TMP, 47, 0, 52, 98, 104, 76, 0.0),
        (BAS2, 43, 0, 60, 90, 94, 60, 0.0), (RCYM, 119, 0, 64, 84, 96, 78, 0.0),
    ):
        m.setup(*args)

    t_hit9, t_x1 = float(V.EV.get("ball_hit_9mm", 234)) / float(V.FPS), float(V.EV.get("xray1_start", 408)) / float(V.FPS)
    t_stp9, t_swap = float(V.EV.get("bullet9_stop", 516)) / float(V.FPS), float(V.EV.get("swap_rifle", 570)) / float(V.FPS)
    t_rf, t_x2 = float(V.EV.get("rifle_fire", 714)) / float(V.FPS), float(V.EV.get("xray2_start", 918)) / float(V.FPS)
    t_sil0, t_res = float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS), float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)
    t_pin7, t_end = 1305.0 / float(V.FPS), 22.80  # 21.750s exact V4_Pin_7 strike!

    # ACT 1 HOOK (0.46s..6.80s): 0..0.46s silent; 116 BPM 58%-swung Em9->Gmaj9 Bowling Retro Funk + brass stab @ f234!
    m.strum(RHD, (52, 55, 59, 66), 0.50, 3.25, vel=70, spread_ms=16.0, k0=1)
    m.strum(RHD, (55, 59, 62, 66), t_hit9, t_x1 - t_hit9 - 0.08, vel=74, spread_ms=14.0, k0=11)
    m.strum(HRN, (52, 59, 64), t_hit9, 0.24, vel=90, spread_ms=6.0, sustain=False, k0=20)
    m.strum(BRS, (64, 67, 71), t_hit9 + 0.01, 0.22, vel=88, spread_ms=6.0, sustain=False, k0=26)
    step8, sw8 = BEAT_S * 0.50, BEAT_S * (SWING_RATIO - 0.50)  # +41.4ms 58% funk swing!
    slap_riff, clav_riff, fgtr_chds = (40, 40, 43, 47, 45, 43, 40, 38), (64, 67, 71, 69, 67, 64, 62, 67), ((64, 67, 71), (67, 71, 74))
    tp, k = 0.50, 0
    while tp < t_x1 - 0.08:
        ts, in_g = tp + (sw8 if (k % 2 == 1) else 0.0), (tp >= t_hit9)
        acc = 14 if (k % 4 == 0) else (8 if (k % 4 == 2) else -8)
        if k % 4 in (0, 1, 3): m.note(CLV, clav_riff[k % 8], ts, 0.095, vel=82 + acc, jit_k=100 + k)
        if k % 4 in (1, 3): m.strum(FGTR, fgtr_chds[1 if in_g else 0], ts, 0.085, vel=76 + acc // 2, spread_ms=8.0, sustain=False, k0=130 + k)
        if k % 4 in (0, 2, 3): m.note(SLAP, slap_riff[k % 8] + (3 if (in_g and k % 8 in (0, 1)) else 0), ts, 0.14 if k % 4 == 0 else 0.09, vel=90 + acc // 2, jit_k=160 + k, lag_ms=2.0)
        if k % 4 == 0: m.note(DRUM, 36, ts, 0.10, vel=88, jit_k=200 + k, lag_ms=-2.0)
        if k % 4 == 2: m.note(DRUM, 38, ts, 0.10, vel=82, jit_k=210 + k)
        m.note(DRUM, 46 if (k % 8 == 7) else 42, ts, 0.07, vel=64 + (10 if k % 2 == 0 else -8), jit_k=220 + k)
        if k % 4 == 0: m.note(VIB, (76, 79, 83, 79)[(k // 4) % 4], ts + 0.01, 0.34, vel=68, jit_k=240 + k)
        tp += step8; k += 1

    # ACT 2 X-RAY #1 SCIENCE (6.80s..9.50s): Strip drums -> Vibes+Clav+CBass -> Gmaj9 relief @ f516 + RCym!
    m.note(BAS2, 40, t_x1, 1.75, vel=86, jit_k=280, lag_ms=6.0)
    m.cc_scurve(VIB, 11, t_x1, t_stp9, 76, 102, steps=28)
    tp, k = t_x1, 0
    while tp < t_stp9 - 0.06:
        ts = tp + (sw8 * 0.65 if (k % 2 == 1) else 0.0)
        m.note(CLV, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8], ts, 0.065, vel=72 + (10 if k % 4 == 0 else -6), jit_k=300 + k)
        if k % 2 == 0: m.note(VIB, (76, 79, 81, 78)[(k // 2) % 4], ts + 0.01, 0.24, vel=68, jit_k=320 + k)
        tp += BEAT_S * 0.375; k += 1
    m.strum(VIB, (67, 71, 74, 78, 83), t_stp9, 0.78, vel=80, spread_ms=14.0, k0=350)
    m.strum(RHD, (55, 59, 62, 66), t_stp9, 0.76, vel=72, spread_ms=16.0, k0=360)
    m.note(RCYM, 60, t_swap - 0.68, 0.66, vel=88, jit_k=370)

    # ACT 3 RIFLE SWAP & MACH THRILLER (9.50s..17.40s): Dark Em horns -> Rifle gap -> +2st F#m drive!
    m.strum(HRN, (40, 47, 52), t_swap, 0.44, vel=94, spread_ms=6.0, sustain=False, k0=400)
    m.strum(BRS, (52, 59, 64), t_swap + 0.01, 0.36, vel=90, spread_ms=6.0, sustain=False, k0=406)
    m.note(TMP, 40, t_swap, 0.28, vel=96, jit_k=412, lag_ms=-2.0)
    t_cresc = t_sil0 - 3.00  # 14.40s
    cel_ost, clv_thr = (40, 40, 43, 40, 47, 46, 43, 42), (64, 67, 70, 67, 64, 62, 64, 67)
    tp, k = t_swap + 0.14, 0
    while tp < t_sil0 - 0.06:
        if t_rf - 0.12 <= tp <= t_rf + 0.26:
            tp += 0.08; continue
        post_rf, in_x2 = (tp >= t_rf + 0.26), (tp >= t_x2)
        sh = 2 if post_rf else 0
        step = BEAT_S * (0.375 if not post_rf else (0.28 if not in_x2 else 0.24))
        sw = (step * 0.14) if (k % 2 == 1 and not in_x2) else 0.0
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(CLV, clv_thr[k % 8] + sh, tp + sw, 0.060, vel=76 + acc, jit_k=440 + k)
        if k % 2 == 0:
            m.note(CEL, cel_ost[(k // 2) % 8] + sh, tp, step * 1.45, vel=(86 if not post_rf else 94) + acc // 2, jit_k=480 + k, lag_ms=7.0)
            m.note(BAS2, (40 if k % 4 == 0 else 47) + sh, tp, step * 1.35, vel=88, jit_k=510 + k, lag_ms=4.0)
            if post_rf and not in_x2: m.note(SLAP, (40 if k % 4 == 0 else 43) + sh, tp + sw, 0.11, vel=86, jit_k=530 + k)
        if not in_x2:
            if k % 4 == 0: m.note(DRUM, 36, tp, 0.09, vel=88, jit_k=550 + k, lag_ms=-2.0)
            if k % 4 == 2: m.note(DRUM, 38, tp, 0.09, vel=84, jit_k=560 + k)
            m.note(DRUM, 42, tp + sw, 0.05, vel=62 + (8 if k % 2 == 0 else -6), jit_k=570 + k)
        if tp >= t_cresc and k % 2 == 0:
            m.note(TMP, (42 if k % 4 == 0 else 49), tp, 0.15, vel=78 + min(38, int((tp - t_cresc) * 13.0)), jit_k=590 + k, lag_ms=-3.0)
        tp += step; k += 1

    # ACT 4 EXPONENTIAL CRESCENDO -> EXACT 300ms GUILLOTINE SILENCE (14.40s..17.40s -> 0.00000 17.40..17.70s!)
    m.strum(TRM, (54, 61, 66, 69), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, sustain=False, k0=640)
    m.strum(STR, (54, 61, 66, 73), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=10.0, sustain=False, k0=650)
    m.strum(HRN, (42, 49, 54, 61), t_cresc + 0.55, t_sil0 - t_cresc - 0.58, vel=82, spread_ms=8.0, sustain=False, k0=660)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 46, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 50, 124, steps=44)
    m.cc_scurve(HRN, 11, t_cresc + 0.55, t_sil0 - 0.03, 54, 122, steps=36)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 56, 102, steps=36)
    m.cc_scurve(STR, 1, t_cresc, t_sil0 - 0.03, 20, 64, steps=24)
    m.note(TMP, 49, t_sil0 - 0.11, 0.09, vel=118, jit_k=680, lag_ms=-2.0)

    # ACT 5 CLEAVE BLOOM -> FUNKY LANE CHASE -> TRIUMPHANT 7-10 SPLIT BRASS STING (17.70s..22.80s!)
    m.cc(STR, 11, 104, t_res); m.cc(HRN, 11, 106, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 40, t_res, 0.45, vel=108, jit_k=700); m.note(DRUM, 49, t_res, 0.55, vel=94, jit_k=701)
    m.strum(BRS, (52, 56, 59, 64), t_res + 0.01, 0.62, vel=94, spread_ms=8.0, sustain=False, k0=710)
    m.strum(STR, (52, 56, 59, 64, 71), t_res + 0.02, 1.65, vel=84, spread_ms=10.0, sustain=False, k0=720)
    m.cc_scurve(STR, 11, t_res + 0.04, t_res + 1.65, 104, 44, steps=30)
    tp, k = t_res + 0.48, 0
    while tp < t_pin7 - 0.10:
        ts = tp + (sw8 if (k % 2 == 1) else 0.0)
        acc = 12 if (k % 4 == 0) else (6 if (k % 4 == 2) else -8)
        m.note(CLV, (64, 68, 71, 76, 73, 71, 68, 64)[k % 8], ts, 0.095, vel=82 + acc, jit_k=750 + k)
        if k % 4 in (1, 3): m.strum(FGTR, (64, 68, 71), ts, 0.085, vel=78, spread_ms=8.0, sustain=False, k0=770 + k)
        if k % 4 in (0, 2, 3): m.note(SLAP, (40, 40, 44, 47, 45, 44, 40, 47)[k % 8], ts, 0.13, vel=90, jit_k=790 + k)
        if k % 4 == 0: m.note(DRUM, 36, ts, 0.09, vel=88, jit_k=810 + k, lag_ms=-2.0)
        if k % 4 == 2: m.note(DRUM, 38, ts, 0.09, vel=84, jit_k=820 + k)
        m.note(DRUM, 42, ts, 0.06, vel=66, jit_k=830 + k)
        if k % 2 == 0: m.note(VIB, (76, 80, 83, 88)[(k // 2) % 4], ts + 0.01, 0.24, vel=74, jit_k=840 + k)
        tp += step8; k += 1

    # Triumphant 7-10 Split Funky Brass Fanfare & Vibraphone Sparkle Sting locked to exact f1305 (21.750s)!
    m.note(DRUM, 49, t_pin7, 0.60, vel=98, jit_k=860); m.note(DRUM, 36, t_pin7, 0.12, vel=96, jit_k=861); m.note(SLAP, 40, t_pin7, 0.22, vel=98, jit_k=862)
    m.strum(HRN, (52, 59, 64), t_pin7, 0.26, vel=94, spread_ms=6.0, sustain=False, k0=870)
    m.strum(BRS, (64, 68, 71, 76), t_pin7, 0.28, vel=96, spread_ms=6.0, sustain=False, k0=876)
    t_btn = t_pin7 + 0.38
    m.note(SLAP, 47, t_pin7 + 0.24, 0.12, vel=86, jit_k=882); m.note(SLAP, 40, t_btn, 0.48, vel=96, jit_k=883); m.note(DRUM, 38, t_btn, 0.12, vel=90, jit_k=884)
    m.strum(HRN, (52, 56, 59, 64), t_btn, max(0.35, t_end - t_btn - 0.10), vel=92, spread_ms=8.0, sustain=False, k0=890)
    m.strum(BRS, (64, 68, 71, 76), t_btn, max(0.35, t_end - t_btn - 0.10), vel=96, spread_ms=8.0, sustain=False, k0=896)
    m.strum(RHD, (52, 56, 59, 66), t_btn, max(0.35, t_end - t_btn - 0.08), vel=74, spread_ms=14.0, k0=902)
    for i, pv in enumerate((71, 76, 80, 83, 88)):
        if (tv := t_pin7 + 0.04 + i * 0.085) < t_end - 0.18:
            m.note(VIB, pv, tv, 0.36, vel=80 - i * 2, jit_k=910 + i)
    return m.to_bytes()


def _rbj_peak_sos(fc: float, gain_db: float, q: float, sr: int = SR) -> np.ndarray:
    a, w0 = 10.0 ** (gain_db / 40.0), 2.0 * math.pi * fc / float(sr)
    alpha = math.sin(w0) / (2.0 * max(0.2, q))
    b0, b1, b2, a0, a1, a2 = 1.0 + alpha * a, -2.0 * math.cos(w0), 1.0 - alpha * a, 1.0 + alpha / a, -2.0 * math.cos(w0), 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _rbj_hi_shelf_sos(fc: float, gain_db: float, q: float = 0.707, sr: int = SR) -> np.ndarray:
    a, w0 = 10.0 ** (gain_db / 40.0), 2.0 * math.pi * fc / float(sr)
    cw, beta = math.cos(w0), 2.0 * math.sqrt(a) * (math.sin(w0) / (2.0 * max(0.2, q)))
    b0, b1, b2 = a * ((a + 1) + (a - 1) * cw + beta), -2 * a * ((a - 1) + (a + 1) * cw), a * ((a + 1) + (a - 1) * cw - beta)
    a0, a1, a2 = (a + 1) - (a - 1) * cw + beta, 2 * ((a - 1) - (a + 1) * cw), (a + 1) - (a - 1) * cw - beta
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _cinema_bgm_bus_dsp(raw: np.ndarray) -> np.ndarray:
    """Post-FluidSynth cinema bus: 32Hz HPF, vocal-pocket EQ, FDN plate IR, M/S width (<140Hz mono), 2x tape sat."""
    n = len(raw)
    sig = sosfilt(butter(4, 32.0, btype="highpass", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(320.0, -1.8, 1.2), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(1500.0, -3.0, 0.9), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_hi_shelf_sos(7500.0, 2.2, 0.707), sig, axis=0).astype(np.float32)

    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_plate", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.16 * wet).astype(np.float32)

    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_out = (s_ch - s_lo - s_hi) + sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.28).astype(np.float32)
    sig = np.column_stack([m_ch + s_out, m_ch - s_out]).astype(np.float32)

    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    x_u = up * (0.85 / (float(np.max(np.abs(up))) or 1.0))
    out = resample_poly((np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32), 1, 2, axis=0)[:n].astype(np.float32)
    return (out * ((10.0 ** (-1.5 / 20.0)) / (float(np.max(np.abs(out))) or 1.0))).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.46s cold-open zero, exact 300ms (f1044..1062) 0.00000 + 3ms resume, outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.460, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    t_sil0 = float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)
    t_res = float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)
    zero_silence_window(sig, t_sil0, t_res, fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    f0, f1 = int(round(22.28 * SR)), int(round(22.85 * SR))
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
            "fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-r", str(SR), "-g", "0.65",
            "-o", "audio.file.format=float", "-o", "synth.polyphony=256",
            "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0",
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
    sig = _render_fluidsynth_v5(_compose_bowling_funk_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0, s1 = int(round((float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)) * SR)), int(round((float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-15 V5 Dry-Float Bowling Retro Funk (116 BPM Em/G, 58% swing) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
