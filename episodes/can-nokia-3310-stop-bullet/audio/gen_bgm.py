"""gen_bgm.py — S3-21 V6 Dry-Float FluidSynth Workshop Industrial (23.60s, 300ms silence + 22.39s hard-cut, <= 350L)."""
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
import p21_contract as C  # noqa: E402
from studio_spatial_audio import build_room_ir, zero_silence_window  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 468750  # 128.0 BPM Workshop Industrial (Em -> E Major + Glock/8-bit retro Nokia button sting)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S = TEMPO_US / 1_000_000.0  # 0.46875s
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_nokia_v6.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.217) -> float:
    return float((int(k) * 0.6180339887498949 + seed) % 1.0)


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), []
    out.append(v & 0x7F); v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 Power Kit, CC1/11/64/74 & PitchBend."""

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

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 82, jit_k: int = 0, lag_ms: float = 0.0) -> None:
        tj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3
        vj = int(round((_u(jit_k + 13, 0.71) - 0.5) * 18.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t_on + max(0.032, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 78, spread_ms: float = 14.0, k0: int = 0) -> None:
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
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _compose_workshop_nokia_midi() -> bytes:
    """23.60s S3-21 V6 Workshop Industrial (128 BPM Em->E): Marcato Cello/CBass, Taiko, Power Kit & 22.39s Hard-Cut."""
    m = _MidiScore()
    CEL, STR, CBAS, PBAS, MGT, PIZ, MRB, TAIK, CBD, DRUM, TRM, TMP, BRS, GLK, SQ8, RCYM = range(16)
    for ch, prog, bnk, pan, vol, ex, br, ct in (
        (CEL,  42,  0,   42, 94, 94,  72, -5.0),  # Marcato Cello
        (STR,  48,  0,   84, 84, 68,  74,  5.0),  # String Ensemble spiccato / tension / Lydian bloom
        (CBAS, 43,  0,   62, 94, 98,  62,  0.0),  # Contrabass low anchor
        (PBAS, 34,  0,   60, 92, 98,  78,  0.0),  # Picked Bass gritty industrial pulse
        (MGT,  28,  0,   78, 78, 90,  80,  0.0),  # Muted Electric Guitar chug
        (PIZ,  45,  0,   46, 88, 96,  82,  0.0),  # Crisp Pizzicato workshop tick
        (MRB,  12,  0,   80, 76, 90,  80,  0.0),  # Workshop Marimba accent
        (TAIK, 116, 0,   54, 98, 106, 76,  0.0),  # Industrial Taiko hits
        (CBD,  116, 8,   64, 94, 104, 64,  0.0),  # Concert BD punch
        (DRUM, 16,  128, 64, 78, 90,  78,  0.0),  # Power Kit (Ch9!)
        (TRM,  44,  0,   40, 82, 52,  66, -6.0),  # Tremolo Strings tension build
        (TMP,  47,  0,   50, 94, 104, 74,  0.0),  # Timpani crescendo & downbeat
        (BRS,  60,  0,   74, 86, 88,  72,  4.0),  # French Horns E-Lydian relief
        (GLK,  9,   0,   82, 84, 96,  88,  0.0),  # Bright Glockenspiel retro Nokia button
        (SQ8,  80,  0,   50, 68, 86,  76,  0.0),  # Retro 8-bit Square Lead ironic Nokia/Snake sting
        (RCYM, 119, 0,   64, 84, 96,  78,  0.0),  # Reverse Cymbal rewind sweep
    ):
        m.setup(ch, prog, bank=bnk, pan=pan, vol=vol, expr=ex, bright=br, bend_ct=ct)

    t_hit1, t_pcb = _ev_s("single_nokia_hit"), _ev_s("pcb_shred_peak")
    t_rew, t_stk, t_s2 = _ev_s("rewind_start"), _ev_s("stack_start"), _ev_s("shot2_fire")
    t_xr, t_stl = _ev_s("xray_start"), _ev_s("steel_frame_hit")
    t_sil0, t_res = _ev_s("bgm_silence_start"), _ev_s("bgm_resume")
    t_boot, t_cut = _ev_s("boot_chime"), _ev_s("headshot_fire") - 0.010  # Exact 22.3900s abrupt guillotine!

    # ACT 1 HOOK & SINGLE-NOKIA SHRED (0.49s..t_rew=8.18s): 0..0.48s silent cold open; Em industrial drive -> bVI/bII snap
    tp, k = 0.49, 0
    while tp < t_rew - 0.06:
        step = BEAT_S * (0.50 if tp < t_hit1 else 0.375)
        acc = 16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10)
        shred = tp >= t_hit1
        root = (40 if (k % 8 < 6) else 43) if not shred else (36 if (k % 8 < 4) else 41)
        m.note(PBAS, root, tp, step * 0.84, vel=84 + acc, jit_k=10 + k, lag_ms=-2.0)
        m.note(MGT, (52, 55, 59, 55, 52, 50, 55, 59)[k % 8] if not shred else (48, 52, 55, 53, 48, 53, 57, 53)[k % 8], tp + 0.008, 0.072, vel=72 + acc, jit_k=40 + k)
        m.note(PIZ, (64, 67, 71, 74, 71, 67, 64, 71)[k % 8], tp, 0.058, vel=76 + acc, jit_k=70 + k)
        if k % 2 == 0:
            m.note(CEL, root + 12, tp, step * 1.15, vel=(82 if not shred else 94) + acc // 2, jit_k=100 + k, lag_ms=7.0)
            m.note(CBAS, root, tp, step * 1.30, vel=84 + acc // 2, jit_k=130 + k, lag_ms=5.0)
        if k % 4 == 0:
            m.note(TAIK, 40 if not shred else 43, tp, 0.16, vel=(82 if not shred else 98), jit_k=160 + k, lag_ms=-3.0)
            m.note(DRUM, 36, tp, 0.09, vel=78 + acc // 2, jit_k=180 + k, lag_ms=-2.0)
        elif k % 4 == 2:
            m.note(DRUM, 38 if shred else 37, tp, 0.08, vel=74 if shred else 66, jit_k=190 + k)
        else:
            m.note(DRUM, 42, tp, 0.05, vel=58, jit_k=200 + k)
        if shred and k % 2 == 0:
            m.note(STR, root + 24, tp, 0.092, vel=84 + acc // 2, jit_k=220 + k, lag_ms=6.0)
        if tp >= t_pcb and k % 4 == 1:
            m.note(MRB, (64, 67, 70, 67)[(k // 4) % 4], tp, 0.11, vel=70, jit_k=235 + k)
        tp += step; k += 1
    m.note(CBD, 36, t_hit1, 0.24, vel=106, jit_k=250, lag_ms=-2.0)

    # ACT 2 REWIND & 4-NOKIA STACK ESCALATION (8.18s..t_s2=10.77s) + Bullet-Cam 2 pickup (11.08..11.80s)
    m.note(RCYM, 60, t_rew, 0.72, vel=88, jit_k=301)
    for i, pm in enumerate((52, 55, 59, 64, 67, 71, 76)):
        m.note(MRB, pm, t_rew + 0.05 + i * 0.082, 0.24, vel=72 + i * 3, jit_k=310 + i)
    tp, k = t_stk, 0
    while tp < t_s2 - 0.10:
        step, drop_bar = BEAT_S * 0.375, (tp < t_stk + 0.52)
        sh, acc = (0 if drop_bar else 2), (16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10))
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8] + sh, tp, 0.056, vel=82 + acc, jit_k=350 + k)
        m.note(MGT, (52, 52, 55, 52, 59, 55, 52, 50)[k % 8] + sh, tp + 0.006, 0.068, vel=76 + acc, jit_k=380 + k)
        if not drop_bar and k % 2 == 0:
            r2 = (40 if (k % 4 == 0) else 47) + sh
            m.note(PBAS, r2, tp, step * 0.88, vel=90 + acc // 2, jit_k=410 + k, lag_ms=-2.0)
            m.note(CBAS, r2, tp, step * 1.32, vel=90, jit_k=430 + k, lag_ms=5.0)
            m.note(CEL, r2 + 12, tp, step * 1.22, vel=92, jit_k=450 + k, lag_ms=8.0)
        if not drop_bar:
            if k % 4 == 0:
                m.note(TAIK, 42, tp, 0.16, vel=98, jit_k=470 + k, lag_ms=-3.0)
                m.note(DRUM, 36, tp, 0.09, vel=84, jit_k=480 + k, lag_ms=-2.0)
            else:
                m.note(DRUM, 38 if (k % 4 == 2) else 42, tp, 0.07, vel=78 if (k % 4 == 2) else 62, jit_k=490 + k)
        tp += step; k += 1
    m.note(CBAS, 40, t_s2 + 0.30, max(0.35, t_xr - t_s2 - 0.34), vel=86, jit_k=510, lag_ms=4.0)
    for j in range(3):
        tb2 = t_s2 + 0.32 + j * (BEAT_S * 0.50)
        if tb2 < t_xr - 0.05:
            m.note(PBAS, 40 if (j % 2 == 0) else 43, tb2, 0.18, vel=84 + j * 4, jit_k=512 + j)
            if j in (0, 2): m.note(TAIK, 40, tb2, 0.16, vel=88 + j * 4, jit_k=516 + j)

    # ACT 3 X-RAY SHELLS/BATTERIES/STEEL SCIENCE (11.83s..t_cresc=15.30s): Strip drums 1.85s, rebuild Marcato 16ths!
    t_cresc = t_sil0 - 3.00  # 15.30s
    m.cc_scurve(CEL, 11, t_xr, t_cresc, 66, 102, steps=36)
    m.note(CBAS, 40, t_xr, 1.80, vel=88, jit_k=520, lag_ms=5.0)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_xr + 1.85
        step = BEAT_S * (0.375 if in_strip else (0.28 if tp < t_cresc else 0.24))
        acc, sh = (16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10)), (2 if tp >= t_cresc + 1.40 else 0)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8] + sh, tp, 0.052, vel=(74 if in_strip else 88) + acc, jit_k=540 + k)
        if in_strip and k % 2 == 0:
            m.note(MRB, (64, 71, 67, 74)[(k // 2) % 4], tp + 0.015, 0.14, vel=66, jit_k=570 + k)
        if not in_strip and k % 2 == 0:
            ost = (40, 40, 43, 47, 46, 43, 42, 40)[(k // 2) % 8] + sh
            m.note(CEL, ost + 12, tp, step * 1.15, vel=92 + acc // 2, jit_k=600 + k, lag_ms=7.0)
            m.note(PBAS, ost, tp, step * 0.88, vel=88, jit_k=630 + k, lag_ms=-2.0)
            m.note(CBAS, ost, tp, step * 1.24, vel=86, jit_k=650 + k, lag_ms=5.0)
            if tp >= t_stl:
                m.note(STR, ost + 24, tp, 0.085, vel=86 + acc // 2, jit_k=670 + k, lag_ms=6.0)
        if tp >= t_cresc and k % 2 == 0:
            vel_r = 78 + min(38, int((tp - t_cresc) * 13.0))
            m.note(TAIK, 40 if (k % 4 == 0) else 47, tp, 0.14, vel=vel_r, jit_k=690 + k, lag_ms=-3.0)
            m.note(TMP, 40 if (k % 4 == 0) else 47, tp, 0.16, vel=vel_r - 4, jit_k=710 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 4 CLIMAX CRESCENDO -> GUILLOTINE (15.30s..18.30s): 3.0s Tremolo + Strings swell -> exact 300ms 0.00000 silence!
    m.strum(TRM, (52, 59, 67, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, k0=730)
    m.strum(STR, (52, 59, 64, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=10.0, k0=740)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 48, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 52, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 58, 100, steps=36)
    m.cc_scurve(STR, 1,  t_cresc, t_sil0 - 0.03, 18, 62,  steps=24)
    m.note(CBD, 36, t_sil0 - 0.11, 0.09, vel=116, jit_k=760, lag_ms=-2.0)

    # ACT 5 PAYOFF BLOOM & IRONIC GLOCKENSPIEL / 8-BIT RETRO NOKIA BUTTON STING (18.60s..22.88s)
    m.cc(STR, 11, 104, t_res); m.cc(CEL, 11, 90, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 40, t_res, 0.44, vel=108, jit_k=780); m.note(TAIK, 40, t_res, 0.36, vel=102, jit_k=781)
    m.note(CBAS, 40, t_res, max(1.0, t_boot - t_res - 0.10), vel=92, jit_k=782)
    m.strum(STR, (52, 59, 64, 68, 75), t_res + 0.01, 2.05, vel=84, spread_ms=12.0, k0=790)
    m.cc_scurve(STR, 11, t_res + 0.02, t_res + 2.02, 102, 42, steps=34)
    m.strum(BRS, (52, 59, 64, 68), t_res + 0.06, 1.92, vel=80, spread_ms=14.0, k0=800)
    m.cc_scurve(BRS, 11, t_res + 0.06, t_res + 1.94, 90, 36, steps=32)

    # Ironic Glockenspiel + 8-bit Square retro Nokia boot motif cruising happily right into 22.39s abrupt hard-cut!
    retro_boot = (
        (t_boot + 0.01, 76, 0.13, 86), (t_boot + 0.14, 74, 0.13, 82), (t_boot + 0.27, 66, 0.24, 84),
        (t_boot + 0.53, 68, 0.24, 82), (t_boot + 0.79, 73, 0.15, 84), (t_boot + 0.95, 71, 0.16, 86),
        (t_boot + 1.12, 76, 0.15, 92),  # Cheerful climax note guillotined dead at 22.39s!
    )
    for i, (tr, pr, dr, vr) in enumerate(retro_boot):
        if tr < t_cut - 0.04:
            m.note(GLK, pr, tr, dr, vel=vr, jit_k=820 + i, lag_ms=0.0)
            m.note(SQ8, pr, tr + 0.004, dr * 0.82, vel=max(48, vr - 16), jit_k=840 + i, lag_ms=0.0)
            if i % 2 == 0:
                m.note(PIZ, pr - 12, tr, 0.11, vel=72, jit_k=860 + i)
    m.note(CBAS, 40, t_boot, max(0.8, t_cut - t_boot - 0.02), vel=76, jit_k=880)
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
    sig = (sig + 0.15 * wet).astype(np.float32)

    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid = s_ch - s_lo - s_hi
    s_hi = sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.24).astype(np.float32)
    sig = np.column_stack([m_ch + s_mid + s_hi, m_ch - (s_mid + s_hi)]).astype(np.float32)

    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    x_u = up * (0.85 / (float(np.max(np.abs(up))) or 1.0))
    sat = (np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32)
    out = resample_poly(sat, 1, 2, axis=0)[:n].astype(np.float32)
    return (out * ((10.0 ** (-1.5 / 20.0)) / (float(np.max(np.abs(out))) or 1.0))).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.48s cold-open zero, exact 300ms (f1098..1116) 0.00000 + 3ms resume, abrupt 22.39s hard-cut."""
    n_tot = int(round(C.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.480, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    zero_silence_window(sig, _ev_s("bgm_silence_start"), _ev_s("bgm_resume"), fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    c1 = min(n_tot, int(round((_ev_s("headshot_fire") - 0.010) * SR)))  # Exact 22.3900s abrupt guillotine!
    c0 = max(0, c1 - int(round(0.003 * SR)))  # 3ms anti-click ramp right into 22.3900s -> 0.00000 forever after!
    if c1 > c0:
        sig[c0:c1] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, c1 - c0, dtype=np.float32))))[:, None]
    sig[c1:] = 0.0
    return sig.astype(np.float32)


def _render_fluidsynth_v6(midi_bytes: bytes, out_ogg: Path) -> np.ndarray:
    if not SF2_PATH.is_file(): raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None: raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_p, dsp_p = Path(td) / "score_p21v6.mid", Path(td) / "raw_f32.wav", Path(td) / "dsp_f32.wav"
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
        tmp_p = Path(td) / "dec_p21v6.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp_p), "-loglevel", "error"], check=True)
        _, y = wavfile.read(str(tmp_p))
    return _enforce_digital_silences(np.asarray(y, dtype=np.float32))


def generate_bgm(force_rebuild: bool = False) -> Path:
    sig = _render_fluidsynth_v6(_compose_workshop_nokia_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0, s1 = int(round(_ev_s("bgm_silence_start") * SR)), int(round(_ev_s("bgm_resume") * SR))
    c1 = int(round((_ev_s("headshot_fire") - 0.010) * SR))
    sil_pk, cut_pk = float(np.max(np.abs(sig[s0:s1]))), float(np.max(np.abs(sig[c1:])))
    assert sil_pk == 0.0 and cut_pk == 0.0, f"BGM silence/hard-cut non-zero: sil={sil_pk:.6f} cut={cut_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-21 V6 Dry-Float Workshop Industrial (23.60s, sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f}, hard-cut@22.39s pk={cut_pk:.6f}) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
