"""gen_bgm.py — S3-18 V5 Dry-Float FluidSynth Patio Summer Groove (120 BPM G/Em, 56% Swing, <= 345L)."""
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
TEMPO_US = 500000  # 120.0 BPM Patio Summer Groove (G Major / E Minor, 56% swing)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S = TEMPO_US / 1_000_000.0  # 0.500000s
SWING_8 = (0.56 - 0.50) * BEAT_S  # +30.0ms 56% swing offbeat delay
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sodacans_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.317) -> float: return float((int(k) * 0.6180339887498949 + seed) % 1.0)


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), [max(0, int(val)) & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 Jazz Kit, CC1/11/64/74 & PitchBend."""

    def __init__(self) -> None: self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_S))), prio, msg))

    def setup(self, ch: int, prog: int, bank: int = 0, pan: int = 64, vol: int = 86, expr: int = 96, bright: int = 74, bend_ct: float = 0.0) -> None:
        if ch != 9:
            self._add(ch, 0.0, 0, bytes([0xB0 | ch, 0, bank & 0x7F])); self._add(ch, 0.0, 1, bytes([0xB0 | ch, 32, 0]))
        self._add(ch, 0.0, 2, bytes([0xC0 | ch, prog & 0x7F]))
        for pr, cc, val in ((3, 7, vol), (4, 10, pan), (5, 11, expr), (6, 74, bright), (7, 91, 0), (8, 93, 0)):
            self._add(ch, 0.0, pr, bytes([0xB0 | ch, cc, max(0, min(127, val))]))
        if abs(bend_ct) > 0.1:
            pb = max(0, min(16383, int(round(8192 + (bend_ct / 200.0) * 8192.0))))
            self._add(ch, 0.0, 9, bytes([0xE0 | ch, pb & 0x7F, (pb >> 7) & 0x7F]))

    def cc(self, ch: int, cc_num: int, val: int, t_s: float) -> None:
        self._add(ch, t_s, 14, bytes([0xB0 | ch, cc_num & 0x7F, max(0, min(127, int(val)))]))

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 82, jit_k: int = 0, lag_ms: float = 0.0) -> None:
        t_on = max(0.0, t0 + (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3)
        p, v = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + int(round((_u(jit_k + 13, 0.71) - 0.5) * 16.0))))
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v])); self._add(ch, t_on + max(0.035, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 76, spread_ms: float = 16.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.025)); self.cc(ch, 64, 127, t0 + 0.010); self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.030))
        for i, p in enumerate(pitches): self.note(ch, p, t0 + i * (spread_ms * 1e-3), dur, vel=vel - i * 2, jit_k=k0 + i * 5)

    def cc_scurve(self, ch: int, cc_num: int, t0: float, t1: float, v0: int, v1: int, steps: int = 40) -> None:
        for i in range(steps + 1):
            u = i / float(max(1, steps))
            self.cc(ch, cc_num, int(round(v0 + (v1 - v0) * (u * u * (3.0 - 2.0 * u)))), t0 + (t1 - t0) * u)

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + TEMPO_US.to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
        chunks = [b"MTrk" + struct.pack(">I", len(t0_ev)) + t0_ev]
        for ch in sorted(self.tracks):
            buf, prev = bytearray(), 0
            for tick, _, msg in sorted(self.tracks[ch], key=lambda x: (x[0], x[1])):
                buf.extend(_vlq(tick - prev)); buf.extend(msg); prev = tick
            buf.extend(b"\x00\xFF\x2F\x00"); chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_patio_summer_groove_midi() -> bytes:
    """24.00s S3-18 V5 Patio Summer Groove (120 BPM G/Em, 56% swing): Gtr+Marimba+Kalimba+SteelDrums+Bass+Bassoon."""
    m = _MidiScore()
    NYL, STL, MRM, KLM, SDR, BAS, PIZ, CEL, STR, DRUM, BSN, TMP, TRM, RCYM = range(14)
    for row in ((NYL, 24, 0, 42, 86, 94, 74, 0.0), (STL, 25, 0, 84, 78, 90, 78, 5.0), (MRM, 12, 0, 78, 90, 96, 80, 0.0),
                (KLM, 108, 0, 48, 80, 92, 82, 0.0), (SDR, 114, 0, 86, 84, 94, 84, 0.0), (BAS, 33, 0, 62, 94, 98, 64, 0.0),
                (PIZ, 45, 0, 44, 90, 96, 80, 0.0), (CEL, 42, 0, 40, 88, 90, 68, -4.0), (STR, 48, 0, 82, 82, 62, 70, 5.0),
                (DRUM, 32, 128, 64, 76, 90, 76, 0.0), (BSN, 70, 0, 70, 88, 96, 76, 0.0), (TMP, 47, 0, 52, 96, 104, 74, 0.0),
                (TRM, 44, 0, 44, 78, 54, 64, -5.0), (RCYM, 119, 0, 64, 84, 96, 78, 0.0)):
        m.setup(*row)

    t_hit1 = float(V.EV.get("can1_hit", 204)) / float(V.FPS)            # 3.40s
    t_rew = float(V.EV.get("rewind_start", 436)) / float(V.FPS)         # 7.27s
    t_s2 = float(V.EV.get("shot2_fire", 540)) / float(V.FPS)            # 9.00s
    t_xr = float(V.EV.get("xray_start", 640)) / float(V.FPS)            # 10.67s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1119)) / float(V.FPS)  # 18.65s
    t_res = float(V.EV.get("bgm_resume", 1137)) / float(V.FPS)          # 18.95s
    t_c12 = float(V.EV.get("can12_hero", 1186)) / float(V.FPS)          # 19.77s
    t_pay = float(V.EV.get("payoff_cut", 1255)) / float(V.FPS)          # 20.92s
    t_end = float(V.SUBTITLE_SPEC.get("max_end_s", 22.65))              # 22.65s

    # ACT 1 HOOK (0.48s..t_rew): 0..0.48s strictly silent; Gmaj7/Em9 summer groove -> dark bVI/bII snap at can1_hit!
    m.strum(NYL, (43, 50, 59, 66), 0.50, 1.42, vel=76, spread_ms=16.0, k0=1)
    m.strum(STL, (40, 47, 55, 62), 1.96, max(0.8, t_hit1 - 2.02), vel=74, spread_ms=18.0, k0=9)
    m.strum(NYL, (48, 55, 60, 64), t_hit1, 1.80, vel=84, spread_ms=12.0, k0=17)          # Dark bVI (Cmaj) snap
    m.strum(STL, (41, 48, 57, 64), t_hit1 + 1.84, max(0.6, t_rew - t_hit1 - 1.90), vel=82, spread_ms=13.0, k0=25)  # bII (Fmaj7)
    tp, k = 0.50, 0
    while tp < t_rew - 0.08:
        step = BEAT_S * (0.50 if tp < t_hit1 else 0.375)
        sw = (SWING_8 if tp < t_hit1 else SWING_8 * 0.55) if (k % 2 == 1) else 0.0
        acc = 12 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        if tp < t_hit1:
            mrm_p = (67, 71, 74, 79, 76, 74, 71, 67)[k % 8]
            m.note(MRM, mrm_p, tp + sw, 0.14, vel=82 + acc, jit_k=60 + k)
            if k % 2 == 1:
                m.note(SDR, (74, 79, 76, 71)[(k // 2) % 4], tp + sw, 0.16, vel=72, jit_k=90 + k)
            if k % 4 in (0, 3):
                m.note(KLM, (71, 74, 76, 79)[k % 4], tp + sw, 0.12, vel=68, jit_k=120 + k)
        else:
            m.note(PIZ, (64, 67, 72, 71, 67, 65, 64, 60)[k % 8], tp + sw, 0.065, vel=84 + acc, jit_k=140 + k)
            if k % 2 == 0:
                m.note(CEL, (48 if tp < t_hit1 + 1.84 else 41) if (k % 4 == 0) else 40, tp, step * 1.5, vel=86, jit_k=170 + k, lag_ms=7.0)
            if k % 2 == 1:
                m.note(MRM, (67, 72, 76, 72)[(k // 2) % 4], tp + sw, 0.10, vel=72, jit_k=190 + k)
        if k % 2 == 0:
            b_p = (43 if (k % 4 == 0) else 40) if tp < t_hit1 else (36 if (k % 4 == 0) else 43)
            m.note(BAS, b_p, tp, step * 1.35, vel=84 + acc // 2, jit_k=210 + k, lag_ms=4.0)
            m.note(DRUM, 36 if (k % 4 == 0) else 37, tp + sw, 0.08, vel=68 + acc, jit_k=240 + k, lag_ms=-2.0)
        else:
            m.note(DRUM, 51 if (k % 4 == 1) else 70, tp + sw, 0.10, vel=54, jit_k=260 + k)
        tp += step; k += 1

    # ACT 2 REWIND & ESCALATION (t_rew..t_xr): Reverse cymbal + Steel-Drum rewind sweep -> 1-bar bass drop -> +2st (F#m)!
    m.note(RCYM, 60, t_rew, 0.68, vel=86, jit_k=300)
    for i, ps in enumerate((55, 59, 62, 67, 71, 74, 79)):
        m.note(SDR, ps, t_rew + 0.06 + i * 0.080, 0.28, vel=70 + i * 3, jit_k=310 + i)
    tp, k = t_rew + 0.68, 0
    while tp < t_xr - 0.08:
        if t_s2 - 0.08 <= tp <= t_s2 + 0.14:  # Speech/gunshot-clear pocket for Shot 2 9mm crack!
            tp += 0.06
            continue
        step = BEAT_S * 0.375
        sw = (SWING_8 * 0.50) if (k % 2 == 1) else 0.0
        drop_bar = tp < t_s2
        sh = 0 if drop_bar else 2  # +2st lift (F#m/A) right after Shot 2!
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8] + sh, tp + sw, 0.060, vel=82 + acc, jit_k=350 + k)
        if not drop_bar and k % 2 == 0:
            m.note(BAS, (40 if (k % 4 == 0) else 47) + sh, tp, step * 1.4, vel=88 + acc // 2, jit_k=380 + k, lag_ms=4.0)
            m.note(CEL, (40, 43, 47, 45)[(k // 2) % 4] + sh, tp, step * 1.6, vel=84, jit_k=410 + k, lag_ms=8.0)
            m.note(DRUM, 36 if (k % 4 == 0) else 38, tp + sw, 0.08, vel=72 + acc // 2, jit_k=430 + k, lag_ms=-2.0)
        elif not drop_bar:
            m.note(SDR, (67, 71, 74, 76)[(k // 2) % 4] + sh, tp + sw, 0.12, vel=72, jit_k=450 + k)
        tp += step; k += 1

    # ACT 3 X-RAY HYDRAULIC SCIENCE (t_xr..t_cresc): Strip drums 2.0s (Kalimba+Marimba+Pizz+Bass pedal) -> rebuild 16ths
    t_cresc = t_sil0 - 3.00  # 15.65s
    m.cc_scurve(CEL, 11, t_xr, t_cresc, 66, 98, steps=36)
    m.note(BAS, 40, t_xr, 1.95, vel=84, jit_k=480, lag_ms=5.0)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_xr + 2.00
        step = BEAT_S * (0.375 if in_strip else (0.28 if tp < t_cresc else 0.24))
        sw = (0.010 if (k % 2 == 1) else 0.0) if tp < t_cresc else 0.0
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8], tp + sw, 0.055, vel=(76 if in_strip else 86) + acc, jit_k=500 + k)
        if in_strip and k % 2 == 0:
            m.note(KLM, (76, 79, 83, 78)[(k // 2) % 4], tp + 0.015, 0.18, vel=68, jit_k=530 + k)
            m.note(MRM, (64, 67, 71, 74)[(k // 2) % 4], tp + sw, 0.12, vel=66, jit_k=545 + k)
        if not in_strip and k % 2 == 0:
            m.note(CEL, (40, 40, 43, 47, 46, 43, 42, 40)[(k // 2) % 8], tp, step * 1.4, vel=90 + acc // 2, jit_k=560 + k, lag_ms=8.0)
            m.note(BAS, 40 if (k % 4 == 0) else 47, tp, step * 1.3, vel=86, jit_k=590 + k)
        if not in_strip and k % 2 == 1 and tp < t_cresc:
            m.note(MRM, (67, 71, 74, 71)[(k // 2) % 4], tp + sw, 0.09, vel=68, jit_k=610 + k)
        if tp >= t_cresc and k % 2 == 0:
            m.note(TMP, 40 if (k % 4 == 0) else 47, tp, 0.16, vel=76 + min(38, int((tp - t_cresc) * 13.0)), jit_k=630 + k, lag_ms=-3.0)
        tp += step; k += 1

    # ACT 4 CLIMAX -> GUILLOTINE (t_cresc..t_sil0): 3s exponential Tremolo + Strings + Timpani -> exact 300ms 0.00000!
    m.strum(TRM, (52, 59, 67, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, sustain=False, k0=700)
    m.strum(STR, (52, 59, 64, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=82, spread_ms=10.0, sustain=False, k0=710)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 48, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 52, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 56, 98, steps=36)
    m.cc_scurve(STR, 1, t_cresc, t_sil0 - 0.03, 20, 62, steps=24)
    m.note(TMP, 47, t_sil0 - 0.12, 0.10, vel=116, jit_k=730, lag_ms=-2.0)

    # ACT 5 PAYOFF BLOOM & CHEEKY BASSOON SPLASH STING (t_res=18.95s..22.65s): G-Maj Lydian -> Patio Bassoon comedy!
    m.cc(STR, 11, 102, t_res); m.cc(CEL, 11, 86, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 43, t_res, 0.42, vel=106, jit_k=750, lag_ms=0.0)
    m.note(BAS, 43, t_res, max(0.8, t_c12 - t_res - 0.05), vel=92, jit_k=751, lag_ms=0.0)
    m.strum(STR, (55, 59, 62, 66, 73), t_res + 0.01, 1.55, vel=84, spread_ms=12.0, sustain=False, k0=760)
    m.cc_scurve(STR, 11, t_res + 0.02, t_res + 1.52, 102, 48, steps=32)
    for i, ps in enumerate((67, 71, 74, 78, 79)):
        m.note(SDR, ps, t_res + 0.03 + i * 0.10, 0.40, vel=82 - i * 3, jit_k=770 + i)
    m.strum(NYL, (43, 50, 59, 66), t_c12, max(0.8, t_pay - t_c12 - 0.06), vel=74, spread_ms=18.0, k0=785)
    m.strum(STL, (48, 55, 62, 64), t_pay, 0.90, vel=72, spread_ms=18.0, k0=795)
    m.strum(NYL, (43, 50, 55, 59), t_pay + 0.94, max(0.5, t_end - t_pay - 1.00), vel=70, spread_ms=20.0, k0=805)
    # Cheeky Bassoon + Pizz + Marimba splash button sting across Beat 6A..6B!
    bsn_line = (
        (t_c12 + 0.06, 55, 0.20), (t_c12 + 0.34, 59, 0.18), (t_c12 + 0.62, 62, 0.20), (t_c12 + 0.88, 60, 0.18),
        (t_pay + 0.04, 59, 0.20), (t_pay + 0.32, 57, 0.18), (t_pay + 0.58, 55, 0.22),
        (t_pay + 0.88, 52, 0.18), (t_pay + 1.14, 50, 0.18), (t_pay + 1.40, 55, 0.28),
    )
    for i, (tc, pc, dc) in enumerate(bsn_line):
        if tc < t_end - 0.18:
            sw = SWING_8 * 0.6 if (i % 2 == 1) else 0.0
            m.note(BSN, pc, tc + sw, dc, vel=84 - i * 2, jit_k=820 + i)
            m.note(PIZ, pc + 12, tc + sw + 0.01, 0.12, vel=74 - i * 2, jit_k=840 + i)
            if i % 2 == 0:
                m.note(MRM, pc + 12, tc + 0.12, 0.12, vel=64, jit_k=860 + i)
    m.note(BAS, 48, t_pay, 0.88, vel=78, jit_k=880)
    m.note(BAS, 43, t_pay + 0.94, max(0.5, t_end - t_pay - 1.02), vel=74, jit_k=881)
    m.note(DRUM, 37, t_end - 0.30, 0.06, vel=66, jit_k=885)
    m.note(SDR, 79, t_end - 0.28, 0.26, vel=68, jit_k=886)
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

    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_plate", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.16 * wet).astype(np.float32)

    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid = s_ch - s_lo - s_hi
    s_hi = sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.28).astype(np.float32)
    s_out = s_mid + s_hi  # strict mono <140Hz!
    sig = np.column_stack([m_ch + s_out, m_ch - s_out]).astype(np.float32)

    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    pk_u = float(np.max(np.abs(up))) or 1.0
    x_u = up * (0.85 / pk_u)
    sat = (np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32)
    out = resample_poly(sat, 1, 2, axis=0)[:n].astype(np.float32)
    pk = float(np.max(np.abs(out))) or 1.0
    return (out * ((10.0 ** (-1.5 / 20.0)) / pk)).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.48s cold-open zero, exact 300ms (f1119..1137) 0.00000 + 3ms resume, outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.480, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    t_sil0 = float(V.EV.get("bgm_silence_start", 1119)) / float(V.FPS)
    t_res = float(V.EV.get("bgm_resume", 1137)) / float(V.FPS)
    zero_silence_window(sig, t_sil0, t_res, fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    f0, f1 = int(round(22.30 * SR)), int(round(22.85 * SR))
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
    sig = _render_fluidsynth_v5(_compose_patio_summer_groove_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1119)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1137)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-18 V5 Dry-Float Patio Summer Groove (120 BPM G/Em 56% sw) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
