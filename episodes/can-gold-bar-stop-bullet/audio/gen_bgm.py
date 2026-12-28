"""gen_bgm.py — S3-19 V5 Dry-Float FluidSynth Vault Heist Brass (122 BPM Dm->F, 5-Act Arc, <= 345 lines)."""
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

SR, TPQ, TEMPO_US = 48000, 480, 491803  # 122.0 BPM Vault Heist Brass (Dm -> F Major)
TICKS_PER_S, BEAT_S = TPQ * 1_000_000.0 / float(TEMPO_US), TEMPO_US / 1_000_000.0
BGM_WAV, CACHE_OGG = AUDIO_DIR / "output" / "bgm_stem.wav", AUDIO_DIR / "samples" / "bgm_goldbar_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")

def _u(k: int, seed: float = 0.419) -> float: return float((int(k) * 0.6180339887498949 + seed) % 1.0)

def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), []
    out.append(v & 0x7F); v >>= 7
    while v: out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))

class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 OrchKit, CC1/11/64/74 & PitchBend."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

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

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84, jit_k: int = 0, lag_ms: float = 0.0) -> None:
        tj, vj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3, int(round((_u(jit_k + 13, 0.71) - 0.5) * 16.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v])); self._add(ch, t_on + max(0.032, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 78, spread_ms: float = 14.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.024)); self.cc(ch, 64, 127, t0 + 0.010); self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.028))
        for i, p in enumerate(pitches):
            self.note(ch, p, t0 + i * (spread_ms * 1e-3), dur, vel=vel - i * 2, jit_k=k0 + i * 5)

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


def _compose_vault_heist_brass_midi() -> bytes:
    """24.00s S3-19 V5 Vault Heist Brass (122 BPM Dm->F): Horns+Tbn+MutedTpt+CBass+OrchKit+Timp -> 386ms Sil -> Tuba Slump."""
    m = _MidiScore()
    HRN, TBN, MTPT, CBAS, ABAS, PIZ, VBR, TRM, STR, DRUM, TMP, TUB, RCYM, HRP = range(14)
    for args in (
        (HRN, 60, 0, 46, 90, 92, 72, -5.0), (TBN, 57, 0, 78, 88, 92, 74, 5.0), (MTPT, 59, 0, 84, 82, 92, 80, 0.0),
        (CBAS, 43, 0, 60, 94, 96, 58, 0.0), (ABAS, 32, 0, 66, 88, 94, 64, 0.0), (PIZ, 45, 0, 44, 88, 96, 80, 0.0),
        (VBR, 11, 0, 82, 74, 88, 78, 0.0), (TRM, 44, 0, 38, 82, 48, 64, -6.0), (STR, 48, 0, 88, 84, 56, 70, 6.0),
        (DRUM, 48, 128, 64, 82, 92, 76, 0.0), (TMP, 47, 0, 52, 98, 104, 74, 0.0), (TUB, 58, 0, 60, 98, 104, 66, 0.0),
        (RCYM, 119, 0, 64, 84, 96, 78, 0.0), (HRP, 46, 0, 76, 78, 90, 78, 0.0),
    ):
        m.setup(*args)

    t_imp, t_rew = float(V.EV.get("live_impact", 276)) / float(V.FPS), float(V.EV.get("rewind_start", 372)) / float(V.FPS)
    t_rew1, t_nail = float(V.EV.get("rewind_end", 438)) / float(V.FPS), float(V.EV.get("nail_touch", 492)) / float(V.FPS)
    t_sl0, t_xr = float(V.EV.get("slow_impact", 636)) / float(V.FPS), float(V.EV.get("xray_start", 798)) / float(V.FPS)
    t_den, t_stop = float(V.EV.get("density_pulse", 864)) / float(V.FPS), float(V.EV.get("bullet_stop", 1056)) / float(V.FPS)
    t_sil0, t_res = t_stop - 0.286, float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)
    t_arm, t_slp = float(V.EV.get("armor_reveal", 1140)) / float(V.FPS), float(V.EV.get("slump_start", 1272)) / float(V.FPS)
    t_flr, t_bnc, t_end = 1309.0 / float(V.FPS), 1332.0 / float(V.FPS), 22.85

    # ACT 1 HOOK (0.46s..6.20s): 0..0.46s dead silent; sleek Dm Vault Heist groove -> dark bVI/bII brass stab @ f276!
    m.strum(VBR, (50, 57, 62, 65), 0.48, 2.05, vel=68, spread_ms=18.0, k0=1)
    m.strum(VBR, (50, 57, 64, 69), 2.58, max(0.8, t_imp - 2.64), vel=70, spread_ms=18.0, k0=9)
    for i, (tm, pm, dm) in enumerate(((0.62, 69, 0.26), (1.12, 72, 0.18), (1.38, 70, 0.24), (1.88, 69, 0.42),
                                      (2.74, 74, 0.24), (3.18, 72, 0.20), (3.62, 69, 0.34))):
        m.note(MTPT, pm, tm, dm, vel=76 - i * 2, jit_k=20 + i)
    # Dark bVI/bII (Bb -> Eb) vault brass stab right on live_impact (f276 / 4.60s)!
    m.strum(HRN, (46, 53, 58, 62), t_imp, 0.56, vel=94, spread_ms=6.0, sustain=False, k0=40)
    m.strum(TBN, (46, 50, 53), t_imp + 0.01, 0.52, vel=92, spread_ms=6.0, sustain=False, k0=48)
    m.note(TMP, 34, t_imp, 0.36, vel=100, jit_k=54, lag_ms=-2.0)
    m.strum(HRN, (51, 55, 58, 63), t_imp + 0.72, max(0.4, t_rew - t_imp - 0.78), vel=84, spread_ms=8.0, sustain=False, k0=58)
    tp, k = 0.48, 0
    while tp < t_rew - 0.06:
        step = BEAT_S * (0.50 if tp < t_imp else 0.375)
        sw = (0.016 if (k % 2 == 1) else 0.0)
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        piz_seq = (62, 65, 69, 72, 69, 65, 64, 69) if tp < t_imp else (62, 65, 70, 69, 65, 63, 62, 58)
        m.note(PIZ, piz_seq[k % 8], tp + sw, 0.068, vel=80 + acc, jit_k=100 + k)
        if k % 2 == 0:
            root = (38 if tp < t_imp else 34) if (k % 4 == 0) else (45 if tp < t_imp else 39)
            m.note(CBAS, root, tp, step * 1.45, vel=86 + acc // 2, jit_k=140 + k, lag_ms=5.0)
            m.note(ABAS, root + 12, tp + sw, step * 0.95, vel=78, jit_k=170 + k)
        if k % 4 == 0: m.note(DRUM, 36, tp, 0.10, vel=78, jit_k=200 + k, lag_ms=-2.0)
        if k % 4 == 2: m.note(DRUM, 38, tp + sw, 0.09, vel=72, jit_k=215 + k)
        m.note(DRUM, 42, tp + sw, 0.05, vel=54 + (10 if k % 2 == 0 else -6), jit_k=230 + k)
        tp += step; k += 1

    # ACT 2 REWIND & MOHS-2.5 SOFTNESS DISCOVERY (6.20s..10.60s): RCym + Harp -> bass drop @ nail_touch -> Em lift!
    m.note(RCYM, 60, t_rew, 0.88, vel=88, jit_k=280)
    for i, ph in enumerate((50, 57, 62, 65, 69, 74, 77, 81)):
        m.note(HRP, ph, t_rew + 0.06 + i * 0.105, 0.34, vel=72 + i * 2, jit_k=290 + i)
    tp, k = t_rew1 + 0.06, 0
    while tp < t_sl0 - 0.06:
        step = BEAT_S * 0.375
        in_nail = (t_nail <= tp < t_nail + 1.30)  # Drop heavy low-end during fingernail Mohs-2.5 reveal!
        acc = 12 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (62, 65, 69, 68, 65, 62, 60, 65)[k % 8], tp, 0.062, vel=78 + acc, jit_k=320 + k)
        if in_nail and k % 2 == 0:
            m.note(VBR, (74, 77, 81, 76)[(k // 2) % 4], tp + 0.01, 0.26, vel=66, jit_k=350 + k)
            if k % 4 == 0: m.note(MTPT, (69, 70, 69, 65)[(k // 4) % 4], tp + 0.03, 0.22, vel=68, jit_k=370 + k)
        elif not in_nail and k % 2 == 0:
            m.note(CBAS, 38 if (k % 4 == 0) else 45, tp, step * 1.4, vel=86, jit_k=390 + k, lag_ms=5.0)
            m.note(ABAS, 50 if (k % 4 == 0) else 57, tp, step * 0.9, vel=76, jit_k=410 + k)
            if k % 4 == 0: m.note(DRUM, 36, tp, 0.09, vel=76, jit_k=430 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 3 CLAY CRATER & 2.5x DENSITY X-RAY (10.60s..14.40s): Viscous Dm -> +2st Em X-ray pedal + heavy Horns/Tbn!
    m.strum(HRN, (38, 45, 50, 57), t_sl0, 1.35, vel=84, spread_ms=10.0, sustain=False, k0=460)
    m.strum(TBN, (38, 45, 50), t_sl0 + 0.02, 1.20, vel=82, spread_ms=10.0, sustain=False, k0=470)
    m.cc_scurve(HRN, 11, t_sl0, t_xr - 0.08, 64, 102, steps=30)
    m.note(CBAS, 40, t_xr, 1.05, vel=90, jit_k=490, lag_ms=6.0)
    tp, k = t_sl0 + 0.04, 0
    while tp < t_sil0 - 0.05:
        in_xr, in_cresc = (tp >= t_xr), (tp >= t_den)
        sh = 2 if in_xr else 0  # +2st Em lift entering 2.5x density X-ray!
        step = BEAT_S * (0.375 if not in_xr else (0.30 if not in_cresc else 0.24))
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (62, 65, 69, 68, 65, 62, 60, 65)[k % 8] + sh, tp, 0.055, vel=(76 if (in_xr and not in_cresc) else 86) + acc, jit_k=510 + k)
        if not (t_xr <= tp < t_den) and k % 2 == 0:
            m.note(CBAS, (38 if (k % 4 == 0) else 45) + sh, tp, step * 1.4, vel=90 + acc // 2, jit_k=550 + k, lag_ms=5.0)
            m.note(TBN, (38 if (k % 8 == 0) else 41) + sh, tp, step * 1.25, vel=82, jit_k=580 + k, lag_ms=6.0)
        if not in_xr and k % 4 == 0:
            m.note(DRUM, 36 if (k % 8 == 0) else 38, tp, 0.09, vel=78, jit_k=610 + k, lag_ms=-2.0)
        if in_cresc and k % 2 == 0:
            m.note(TMP, (40 if (k % 4 == 0) else 47), tp, 0.15, vel=76 + min(40, int((tp - t_den) * 14.0)), jit_k=640 + k, lag_ms=-3.0)
        tp += step; k += 1

    # ACT 4 EXPONENTIAL BRASS/STRING CRESCENDO (14.40s..17.314s) -> EXACT 0.00000 GUILLOTINE SILENCE!
    c_dur = max(0.8, t_sil0 - t_den - 0.03)
    m.strum(HRN, (40, 47, 52, 59), t_den, c_dur, vel=84, spread_ms=8.0, sustain=False, k0=700)
    m.strum(TBN, (40, 47, 52), t_den + 0.02, c_dur - 0.02, vel=82, spread_ms=8.0, sustain=False, k0=710)
    m.strum(TRM, (52, 59, 64, 67), t_den, c_dur, vel=84, spread_ms=8.0, sustain=False, k0=720)
    m.strum(STR, (52, 59, 64, 71), t_den, c_dur, vel=82, spread_ms=10.0, sustain=False, k0=730)
    for ch_c, v0 in ((HRN, 52), (TBN, 50), (TRM, 46), (STR, 50)):
        m.cc_scurve(ch_c, 11, t_den, t_sil0 - 0.03, v0, 124, steps=44)
    m.cc_scurve(STR, 74, t_den, t_sil0 - 0.03, 56, 102, steps=36)
    m.cc_scurve(STR, 1, t_den, t_sil0 - 0.03, 20, 64, steps=24)
    m.note(TMP, 47, t_sil0 - 0.11, 0.09, vel=118, jit_k=750, lag_ms=-2.0)

    # ACT 5 F-MAJOR GOLDEN BLOOM (17.70s) -> HEAVY P058 TUBA 27-LB SLUMP IRONIC BUTTON STING (19.00s..22.85s)!
    m.cc(STR, 11, 104, t_res); m.cc(HRN, 11, 102, t_res); m.cc(TBN, 11, 94, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 41, t_res, 0.46, vel=108, jit_k=770); m.note(DRUM, 49, t_res, 0.52, vel=90, jit_k=771)
    m.note(CBAS, 41, t_res, max(0.8, t_arm - t_res - 0.05), vel=92, jit_k=772)
    m.strum(HRN, (41, 48, 53, 57), t_res + 0.01, 0.88, vel=92, spread_ms=8.0, sustain=False, k0=780)
    m.strum(STR, (53, 57, 60, 65, 72), t_res + 0.02, 1.25, vel=84, spread_ms=10.0, sustain=False, k0=790)
    m.cc_scurve(STR, 11, t_res + 0.04, t_res + 1.24, 104, 40, steps=28)
    for i, ph in enumerate((65, 69, 72, 76, 77, 81)):
        m.note(HRP, ph, t_res + 0.03 + i * 0.095, 0.42, vel=80 - i * 2, jit_k=805 + i)

    # Heavy comedic P058 Tuba 27-lb chest-armor lumber + Muted Trumpet irony -> floor-slam button sting @ f1309/f1332!
    tuba_walk = (
        (t_arm, 41, 0.42, 92), (t_arm + 0.54, 40, 0.42, 90), (t_arm + 1.08, 39, 0.42, 90),
        (t_arm + 1.62, 38, 0.44, 92), (t_slp, 36, 0.46, 96),
        (t_flr, 29, 0.34, 118),      # Exact f1309 (21.817s) 27-lb bar floor-slam giant F1 Tuba drop!
        (t_bnc, 30, 0.22, 104),      # Exact f1332 (22.200s) ironic Gb1 bounce ->
        (t_bnc + 0.24, 29, 0.36, 108),  # -> final deadpan F1 button cadence!
    )
    for i, (tt, pt, dt, vt) in enumerate(tuba_walk):
        if tt < t_end - 0.08:
            m.note(TUB, pt, tt, min(dt, t_end - tt - 0.05), vel=vt, jit_k=830 + i, lag_ms=0.0 if tt >= t_flr else 4.0)
    m.note(TMP, 41, t_flr, 0.32, vel=106, jit_k=850, lag_ms=0.0)
    m.strum(TBN, (41, 45, 48), t_flr, 0.28, vel=94, spread_ms=6.0, sustain=False, k0=855)
    # Ironic Muted Trumpet "wah-womp" button answering the Tuba slump
    for i, (tm, pm, dm, vm) in enumerate(((t_arm + 0.18, 69, 0.24, 74), (t_arm + 0.72, 68, 0.24, 72),
                                          (t_arm + 1.26, 67, 0.26, 72), (t_bnc + 0.02, 66, 0.20, 82),
                                          (t_bnc + 0.24, 65, 0.34, 84))):
        if tm < t_end - 0.08:
            m.note(MTPT, pm, tm, min(dm, t_end - tm - 0.05), vel=vm, jit_k=870 + i)
    tc, ci = t_arm + 0.26, 0
    while tc < t_flr - 0.14:
        pc = (65, 64, 63, 62, 60, 58, 57)[ci % 7]
        m.note(PIZ, pc, tc, 0.14, vel=76, jit_k=890 + ci)
        if ci % 2 == 0: m.note(VBR, pc + 12, tc + 0.03, 0.20, vel=58, jit_k=910 + ci)
        tc += 0.36; ci += 1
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
    """Post-FluidSynth cinema bus: 32Hz HPF, vocal-pocket EQ, FDN hall IR, M/S width (<140Hz mono), 2x tape sat."""
    n = len(raw)
    sig = sosfilt(butter(4, 32.0, btype="highpass", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(320.0, -1.8, 1.2), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_peak_sos(1500.0, -3.0, 0.9), sig, axis=0).astype(np.float32)
    sig = sosfilt(_rbj_hi_shelf_sos(7500.0, 2.2, 0.707), sig, axis=0).astype(np.float32)

    # Real FDN Concert Hall Reverb (17% wet send, BPF 220Hz-5.2kHz — orchestral brass bloom!)
    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_hall", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.17 * wet).astype(np.float32)

    # LR4 Mid-Side Cinema Width: strict MONO <140Hz, unity 140-300Hz, WIDE >300Hz (Side*1.28 + +1.5dB@6kHz)
    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_out = (s_ch - s_lo - s_hi) + sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.28).astype(np.float32)
    sig = np.column_stack([m_ch + s_out, m_ch - s_out]).astype(np.float32)

    # 2x oversampled asymmetric tape saturation + -1.5 dBFS peak trim
    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    x_u = up * (0.85 / (float(np.max(np.abs(up))) or 1.0))
    out = resample_poly((np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32), 1, 2, axis=0)[:n].astype(np.float32)
    return (out * ((10.0 ** (-1.5 / 20.0)) / (float(np.max(np.abs(out))) or 1.0))).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.46s cold-open zero, exact 386ms (17.314..17.700s incl. f1044..1062) 0.00000 + 3ms resume."""
    n_tot = int(round(V.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.460, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    t_stop = float(V.EV.get("bullet_stop", 1056)) / float(V.FPS)
    t_sil0 = min(float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS), t_stop - 0.286)
    t_res = float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)
    zero_silence_window(sig, t_sil0, t_res, fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    f0, f1 = int(round(22.40 * SR)), int(round(22.92 * SR))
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
    sig = _render_fluidsynth_v5(_compose_vault_heist_brass_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1044)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1062)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-19 V5 Dry-Float Vault Heist Brass (122 BPM Dm->F + Tuba Slump) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
