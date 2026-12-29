"""gen_bgm.py — S3-17 V5 Dry-Float FluidSynth Workshop Industrial/Tactical (128 BPM C#m, 5-Act Arc, <= 345L)."""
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
import p17_contract as C  # noqa: E402
from studio_spatial_audio import build_room_ir, zero_silence_window  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 468750  # 128.0 BPM Workshop Industrial / Tactical (C#m -> dry ironic sting)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S = TEMPO_US / 1_000_000.0  # 0.46875s
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sandbags_v6.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.317) -> float: return float((int(k) * 0.6180339887498949 + seed) % 1.0)
def _ev_s(key: str) -> float: return float(C.EV[key]) / float(C.FPS)


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), []
    out.append(v & 0x7F); v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 kits, CC1/11/64/74 & PitchBend."""

    def __init__(self) -> None: self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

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
        tj, vj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3, int(round((_u(jit_k + 13, 0.71) - 0.5) * 18.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t_on + max(0.035, dur), 10, bytes([0x80 | ch, p, 0]))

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


def _compose_sandbags_tactical_midi() -> bytes:
    """21.80s S3-17 V6 Workshop Industrial/Tactical (128 BPM C#m): Marcato Cello/CBass+Taiko+PowerKit -> 20.66s HARD-CUT."""
    m = _MidiScore()
    CEL, STR, CBAS, PBAS, MGT, PIZ, HRP, TAIK, CBD, DRUM, TRM, TMP, MRB, BSN, GLK, RCYM = range(16)
    for ch, prog, bnk, pan, vol, ex, br, ct in (
        (CEL,  42, 0,   42, 95, 96,  72, -5.0),  # Marcato Cello tactical drive
        (STR,  48, 0,   84, 84, 68,  74,  5.0),  # String Ensemble spiccato/swell
        (CBAS, 43, 0,   62, 95, 98,  62,  0.0),  # Contrabass low C#m anchor
        (PBAS, 34, 0,   60, 92, 98,  78,  0.0),  # Picked Bass industrial pulse
        (MGT,  28, 0,   78, 78, 90,  80,  0.0),  # Muted Electric Guitar chug
        (PIZ,  45, 0,   46, 88, 96,  82,  0.0),  # Crisp Pizzicato range pulse
        (HRP,  46, 0,   80, 78, 90,  78,  0.0),  # Quartz-grain crystalline Harp
        (TAIK, 116, 0,  54, 98, 106, 76,  0.0),  # Industrial Taiko hits
        (CBD,  116, 8,  64, 96, 104, 64,  0.0),  # Concert BD impact punch
        (DRUM, 16, 128, 64, 80, 92,  78,  0.0),  # Power Kit tactical percussion
        (TRM,  44, 0,   40, 82, 52,  66, -6.0),  # Tremolo Strings tension
        (TMP,  47, 0,   50, 96, 104, 74,  0.0),  # Timpani climax & resume slam
        (MRB,  12, 0,   82, 76, 90,  80,  0.0),  # Dry Marimba accents & irony
        (BSN,  70, 0,   56, 96, 102, 76,  0.0),  # Dry ironic Bassoon deadpan sting
        (GLK,  9,  0,   84, 74, 90,  86,  0.0),  # Dry Glockenspiel ironic button
        (RCYM, 119, 0,  64, 84, 96,  78,  0.0),  # Reverse Cymbal transition sweep
    ):
        m.setup(ch, prog, bank=bnk, pan=pan, vol=vol, expr=ex, bright=br, bend_ct=ct)

    t_bh1, t_sb1, t_bsh = _ev_s("brick_hit_1"), _ev_s("sandbag_stop_1"), _ev_s("brick_shatter")
    t_s2, t_xr, t_chk = _ev_s("shot2_fire"), _ev_s("xray_start"), _ev_s("chains_lock")
    t_stp, t_sil0, t_res = _ev_s("bullet_stop"), _ev_s("bgm_silence_start"), _ev_s("bgm_resume")
    t_pour, t_col, t_shk = _ev_s("sand_pour_start"), _ev_s("sack_collapse_end"), _ev_s("hero_shock")
    t_end = 20.66  # Abrupt guillotine BGM hard-cut right at EV["headshot_fire"] = 1240 (20.667s)!

    # ACT 1 HOOK (0.49s..t_s2=6.40s): 0..0.48s silent cold open; 128 BPM C#m tactical groove -> bVI/bII snap @ brick_hit_1
    tp, k = 0.49, 0
    while tp < t_s2 - 0.12:
        step = BEAT_S * (0.50 if tp < t_sb1 else 0.375)
        acc = 16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10)
        chip = tp >= t_bh1
        root = (37 if (k % 8 < 6) else 40) if not chip else (33 if (k % 8 < 4) else 38)  # C#m -> A(bVI)/D(bII)
        m.note(PBAS, root, tp, step * 0.85, vel=84 + acc, jit_k=10 + k, lag_ms=-2.0)
        m.note(MGT, (49, 52, 56, 52, 49, 47, 52, 56)[k % 8] if not chip else (45, 49, 52, 50, 45, 50, 54, 50)[k % 8], tp + 0.007, 0.072, vel=74 + acc, jit_k=40 + k)
        m.note(PIZ, (61, 64, 68, 71, 68, 64, 61, 68)[k % 8], tp, 0.058, vel=76 + acc, jit_k=70 + k)
        if k % 2 == 0:
            m.note(CEL, root + 12, tp, step * 1.15, vel=(84 if not chip else 94) + acc // 2, jit_k=100 + k, lag_ms=7.0)
            m.note(CBAS, root, tp, step * 1.30, vel=86 + acc // 2, jit_k=130 + k, lag_ms=5.0)
        if k % 4 == 0:
            m.note(TAIK, 37 if not chip else 40, tp, 0.16, vel=84 if not chip else 98, jit_k=160 + k, lag_ms=-3.0)
            m.note(DRUM, 36, tp, 0.09, vel=80 + acc // 2, jit_k=180 + k, lag_ms=-2.0)
        elif k % 4 == 2:
            m.note(DRUM, 38 if tp >= t_sb1 else 37, tp, 0.08, vel=74, jit_k=190 + k)
        else:
            m.note(DRUM, 42, tp, 0.05, vel=58, jit_k=200 + k)
        if tp >= t_sb1 and k % 2 == 0:
            m.note(STR, root + 24, tp, 0.090, vel=82 + acc // 2, jit_k=220 + k, lag_ms=6.0)
        tp += step; k += 1
    m.note(CBD, 36, t_bh1, 0.24, vel=106, jit_k=250, lag_ms=-2.0)
    m.note(CBD, 36, t_bsh, 0.22, vel=108, jit_k=251, lag_ms=-2.0)
    m.note(RCYM, 60, t_bsh - 0.12, 0.50, vel=84, jit_k=252)

    # ACT 2 SHOT 2 & BULLET-CAM ESCALATION (6.40s..t_xr=9.017s): 0.28s bass drop for gunshot -> +2st D#m chase!
    tp, k = t_s2 + 0.28, 0
    while tp < t_xr - 0.08:
        step = BEAT_S * 0.375
        sh, acc = 2, (16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10))
        r2 = (37 if (k % 4 == 0) else 44) + sh
        m.note(PIZ, (61, 64, 68, 67, 64, 61, 59, 64)[k % 8] + sh, tp, 0.055, vel=82 + acc, jit_k=310 + k)
        m.note(MGT, (49, 49, 52, 49, 56, 52, 49, 47)[k % 8] + sh, tp + 0.006, 0.068, vel=76 + acc, jit_k=340 + k)
        if k % 2 == 0:
            m.note(PBAS, r2, tp, step * 0.88, vel=90 + acc // 2, jit_k=370 + k, lag_ms=-2.0)
            m.note(CBAS, r2, tp, step * 1.32, vel=90, jit_k=390 + k, lag_ms=5.0)
            m.note(CEL, r2 + 12, tp, step * 1.22, vel=92, jit_k=410 + k, lag_ms=7.0)
        if k % 4 == 0:
            m.note(TAIK, 39, tp, 0.16, vel=98, jit_k=430 + k, lag_ms=-3.0)
            m.note(DRUM, 36, tp, 0.09, vel=84, jit_k=440 + k, lag_ms=-2.0)
        else:
            m.note(DRUM, 38 if (k % 4 == 2) else 42, tp, 0.07, vel=78 if (k % 4 == 2) else 62, jit_k=450 + k)
        tp += step; k += 1

    # ACT 3 X-RAY QUARTZ FRICTION CHAINS (9.017s..t_cresc=12.40s): Strip drums until chains_lock (10.53s) -> Marcato 16ths!
    t_cresc = t_sil0 - 3.00  # 12.400s
    m.cc_scurve(CEL, 11, t_xr, t_cresc, 66, 102, steps=36)
    m.note(CBAS, 37, t_xr, max(1.2, t_chk - t_xr), vel=88, jit_k=500, lag_ms=5.0)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_chk
        step = BEAT_S * (0.375 if in_strip else (0.28 if tp < t_cresc else 0.24))
        acc, sh = (16 if (k % 4 == 0) else (8 if (k % 4 == 2) else -10)), (2 if tp >= t_stp else 0)
        m.note(PIZ, (61, 64, 68, 67, 64, 61, 59, 64)[k % 8] + sh, tp, 0.052, vel=(74 if in_strip else 88) + acc, jit_k=520 + k)
        if in_strip:
            m.note(HRP, (61, 64, 68, 71, 73, 76, 73, 71)[k % 8], tp + 0.01, 0.30, vel=72, jit_k=550 + k)
            if k % 2 == 0:
                m.note(MRB, (61, 68, 64, 71)[(k // 2) % 4], tp + 0.014, 0.14, vel=66, jit_k=570 + k)
        if not in_strip and k % 2 == 0:
            ost = (37, 37, 40, 44, 43, 40, 39, 37)[(k // 2) % 8] + sh
            m.note(CEL, ost + 12, tp, step * 1.15, vel=92 + acc // 2, jit_k=600 + k, lag_ms=7.0)
            m.note(PBAS, ost, tp, step * 0.90, vel=88, jit_k=630 + k, lag_ms=-2.0)
            m.note(CBAS, ost, tp, step * 1.25, vel=86, jit_k=650 + k, lag_ms=5.0)
            if tp < t_stp:
                m.note(HRP, (61, 68, 71, 73)[(k // 2) % 4], tp + 0.01, 0.24, vel=66, jit_k=665 + k)
            else:
                m.note(STR, ost + 24, tp, 0.085, vel=86 + acc // 2, jit_k=675 + k, lag_ms=6.0)
        if tp >= t_cresc and k % 2 == 0:
            vel_r = 78 + min(38, int((tp - t_cresc) * 13.0))
            m.note(TAIK, 37 if (k % 4 == 0) else 44, tp, 0.14, vel=vel_r, jit_k=690 + k, lag_ms=-3.0)
            m.note(TMP, 37 if (k % 4 == 0) else 44, tp, 0.16, vel=vel_r - 4, jit_k=710 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 4 CLIMAX CRESCENDO -> GUILLOTINE (12.40s..15.40s): 3.0s Tremolo + Strings swell -> exact 300ms 0.00000 silence!
    m.strum(TRM, (49, 56, 64, 68), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, k0=730)
    m.strum(STR, (49, 56, 61, 68), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=10.0, k0=740)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 48, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 52, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 58, 100, steps=36)
    m.cc_scurve(STR, 1,  t_cresc, t_sil0 - 0.03, 18, 62,  steps=24)
    m.note(CBD, 36, t_stp, 0.24, vel=106, jit_k=758, lag_ms=-2.0)
    m.note(CBD, 36, t_sil0 - 0.11, 0.09, vel=116, jit_k=760, lag_ms=-2.0)

    # ACT 5 BURST -> SAND DRAIN -> DRY IRONIC STANDOFF STING (15.70s..22.72s)
    m.cc(STR, 11, 98, t_res); m.cc(CEL, 11, 96, t_res); m.cc(TRM, 11, 0, t_res)
    m.note(TMP, 37, t_res, 0.42, vel=110, jit_k=780); m.note(TAIK, 37, t_res, 0.36, vel=104, jit_k=781)
    m.note(CBD, 36, t_res, 0.26, vel=108, jit_k=782)
    tp, k = t_res + 0.04, 0
    while tp < t_col - 0.06:
        draining = tp >= t_pour
        step = BEAT_S * (0.28 if not draining else 0.34)
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        p_lead = (61, 64, 67, 64, 61, 59, 61, 64)[k % 8] if not draining else max(49, 61 - (k % 12))
        m.note(PIZ, p_lead, tp, 0.058, vel=84 + acc, jit_k=800 + k)
        if k % 2 == 0:
            c_root = 37 if not draining else max(32, 42 - (k // 2))
            m.note(CEL, c_root + 12, tp, step * 1.25, vel=90, jit_k=820 + k, lag_ms=7.0)
            m.note(CBAS, c_root, tp, step * 1.25, vel=88, jit_k=840 + k, lag_ms=5.0)
            m.note(PBAS, c_root, tp, step * 0.85, vel=86, jit_k=855 + k, lag_ms=-2.0)
        if not draining and k % 2 == 0:
            m.note(DRUM, 36 if (k % 4 == 0) else 38, tp, 0.08, vel=84, jit_k=870 + k, lag_ms=-2.0)
            if k % 4 == 0: m.note(TAIK, 37, tp, 0.14, vel=96, jit_k=885 + k, lag_ms=-3.0)
        elif draining and k % 4 == 0:
            m.note(DRUM, 37, tp, 0.07, vel=64, jit_k=895 + k)
        tp += step; k += 1

    # Brief eerie deadpan calm after slump (19.53s..20.66s) -> ABRUPT GUILLOTINE HARD-CUT at headshot_fire (20.66s)!
    m.strum(STR, (49, 52, 56, 59), t_col, max(0.4, t_end - t_col - 0.04), vel=58, spread_ms=14.0, k0=905)
    m.cc_scurve(STR, 11, t_col, t_end - 0.04, 64, 48, steps=16)
    ironic = (
        (t_col + 0.02, 37, 61, 73, 0.24, 96), (t_shk + 0.02, 40, 64, 76, 0.22, 92),
        (t_shk + 0.36, 39, 63, 75, 0.20, 88),
    )
    for i, (ti, p_bsn, p_piz, p_glk, dt, vt) in enumerate(ironic):
        if ti < t_end - 0.06:
            m.note(BSN, p_bsn, ti, dt, vel=vt, jit_k=920 + i)
            m.note(CBAS, p_bsn, ti, dt * 0.85, vel=vt - 10, jit_k=935 + i)
            m.note(PIZ, p_piz, ti + 0.11, 0.10, vel=76, jit_k=950 + i)
            m.note(MRB, p_piz - 12, ti + 0.02, 0.12, vel=68, jit_k=965 + i)
            if i == 0:
                m.note(GLK, p_glk, ti + 0.01, 0.18, vel=72, jit_k=980 + i)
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
    sig = (sig + 0.15 * wet).astype(np.float32)
    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid, s_hi = s_ch - s_lo - s_hi, sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.24).astype(np.float32)
    sig = np.column_stack([m_ch + s_mid + s_hi, m_ch - (s_mid + s_hi)]).astype(np.float32)
    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    x_u = up * (0.85 / (float(np.max(np.abs(up))) or 1.0))
    out = resample_poly((np.tanh(1.30 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.30)).astype(np.float32), 1, 2, axis=0)[:n].astype(np.float32)
    return (out * ((10.0 ** (-1.5 / 20.0)) / (float(np.max(np.abs(out))) or 1.0))).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.48s cold-open zero, exact 300ms (f924..942) 0.00000 + 3ms resume, HARD-CUT at 20.66s!"""
    n_tot = int(round(C.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.480, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    zero_silence_window(sig, _ev_s("bgm_silence_start"), _ev_s("bgm_resume"), fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    hc1 = min(n_tot, int(round(20.660 * SR)))
    hc0 = max(0, hc1 - int(round(0.004 * SR)))  # 4ms anti-click guillotine hard-cut right before f1240 gunshot!
    if hc1 > hc0:
        sig[hc0:hc1] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, hc1 - hc0, dtype=np.float32))))[:, None]
    sig[hc1:] = 0.0
    return sig.astype(np.float32)


def _render_fluidsynth_v5(midi_bytes: bytes, out_ogg: Path) -> np.ndarray:
    if not SF2_PATH.is_file(): raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None: raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_p, dsp_p = Path(td) / "score_p17v6.mid", Path(td) / "raw_f32.wav", Path(td) / "dsp_f32.wav"
        mid_p.write_bytes(midi_bytes)
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-r", str(SR), "-g", "0.65", "-o", "audio.file.format=float", "-o", "synth.polyphony=256", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-F", str(raw_p), str(SF2_PATH), str(mid_p)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _, raw_f32 = wavfile.read(str(raw_p))
        sig = _enforce_digital_silences(_cinema_bgm_bus_dsp(np.asarray(raw_f32, dtype=np.float32)))
        wavfile.write(str(dsp_p), SR, sig)
        subprocess.run(["ffmpeg", "-y", "-i", str(dsp_p), "-c:a", "libvorbis", "-q:a", "8", str(out_ogg), "-loglevel", "error"], check=True)
    return sig


def _decode_ogg_f32(ogg_path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        tmp_p = Path(td) / "dec_p17v6.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp_p), "-loglevel", "error"], check=True)
        _, y = wavfile.read(str(tmp_p))
    return _enforce_digital_silences(np.asarray(y, dtype=np.float32))


def generate_bgm(force_rebuild: bool = False) -> Path:
    sig = _render_fluidsynth_v5(_compose_sandbags_tactical_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0, s1 = int(round(_ev_s("bgm_silence_start") * SR)), int(round(_ev_s("bgm_resume") * SR))
    hc1 = int(round(20.660 * SR))
    sil_pk, cut_pk = float(np.max(np.abs(sig[s0:s1]))), float(np.max(np.abs(sig[hc1:])))
    assert sil_pk == 0.0 and cut_pk == 0.0, f"BGM silence non-zero: mid={sil_pk:.6f} cut={cut_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-17 V6 Dry-Float Workshop Tactical ({C.DURATION_S:.2f}s) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f} cut@20.66s pk={cut_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
