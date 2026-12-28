"""gen_bgm.py — S3-20 V5 Dry-Float FluidSynth Casino Jazz-Noir (114 BPM Em, 62% Swing, 5-Act Arc, <= 340L)."""
from __future__ import annotations

import math, shutil, struct, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path: sys.path.insert(0, _p)

import p20_contract as C  # noqa: E402
from studio_spatial_audio import build_room_ir, zero_silence_window  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 526316  # 114.0 BPM Casino Jazz-Noir (Em -> E Major -> Deadpan 2-7 Em6/9)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S, SWING_RATIO = TEMPO_US / 1_000_000.0, 0.62  # Exact 62% casino jazz-noir eighth-note swing
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_cards_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.239) -> float: return float((int(k) * 0.6180339887498949 + seed) % 1.0)
def _swing_t(t0: float, k8: int) -> float: return t0 + float(k8 // 2) * BEAT_S + (SWING_RATIO * BEAT_S if (k8 % 2 == 1) else 0.0)


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), []
    out.append(v & 0x7F); v >>= 7
    while v: out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 Brush Kit, CC1/11/64/74 & PitchBend."""

    def __init__(self) -> None: self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_S))), prio, msg))

    def setup(self, ch: int, prog: int, bank: int = 0, pan: int = 64, vol: int = 86, expr: int = 96, bright: int = 72, bend_ct: float = 0.0) -> None:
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
        tj, vj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 14.0) * 1e-3, int(round((_u(jit_k + 13, 0.71) - 0.5) * 18.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v])); self._add(ch, t_on + max(0.032, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 74, spread_ms: float = 16.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.025)); self.cc(ch, 64, 127, t0 + 0.010); self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.028))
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


def _compose_casino_jazz_noir_midi() -> bytes:
    """24.00s S3-20 V5 Casino Jazz-Noir (114 BPM Em, 62% Swing): Walking Bass, Jazz Gtr, Rhodes m9, Muted Tpt, Sax, Brush."""
    m = _MidiScore()
    BAS, JGTR, RHD1, RHD2, MTPT, TSAX, PIZ, STR, TMP, DRUM, TRM, VIB, RCYM, CBAS = range(14)
    m.setup(BAS, 32, 0, 62, 94, 98, 62); m.setup(JGTR, 26, 0, 42, 84, 92, 74)
    m.setup(RHD1, 4, 0, 48, 82, 90, 68); m.setup(RHD2, 4, 8, 80, 68, 84, 64, 6.0)
    m.setup(MTPT, 59, 0, 82, 82, 92, 76); m.setup(TSAX, 66, 0, 40, 80, 88, 68)
    m.setup(PIZ, 45, 0, 74, 88, 94, 80); m.setup(STR, 48, 0, 84, 82, 56, 70, 5.0)
    m.setup(TMP, 47, 0, 52, 96, 104, 74); m.setup(DRUM, 40, 128, 64, 78, 92, 76)
    m.setup(TRM, 44, 0, 44, 80, 50, 64, -5.0); m.setup(VIB, 11, 0, 76, 74, 88, 80)
    m.setup(RCYM, 119, 0, 64, 84, 96, 78); m.setup(CBAS, 43, 0, 64, 88, 90, 58)

    t_hit1 = float(C.EV["deck1_hit"]) / float(C.FPS)          # 2.200s
    t_rew = float(C.EV["rewind_start"]) / float(C.FPS)        # 6.600s
    t_stk = float(C.EV["stack_start"]) / float(C.FPS)         # 7.933s
    t_s2 = float(C.EV["shot2_fire"]) / float(C.FPS)           # 12.333s
    t_xr = float(C.EV["xray_start"]) / float(C.FPS)           # 13.100s
    t_sil0 = float(C.EV["bgm_silence_start"]) / float(C.FPS)  # 18.100s
    t_res = float(C.EV["bgm_resume"]) / float(C.FPS)          # 18.400s
    t_rev = float(C.EV["card_reveal"]) / float(C.FPS)         # 20.600s
    t_drp = float(C.EV["cards_drop"]) / float(C.FPS)          # 22.600s
    t_end = 22.90

    # ACT 1 HOOK (0.48s..t_rew=6.60s): 0..0.48s strictly silent; Em9 noir Rhodes + 62%-swung walking bass, guitar, brush & muted tpt!
    m.strum(RHD1, (52, 59, 66, 67, 74), 0.50, max(1.2, t_hit1 - 0.54), vel=72, spread_ms=18.0, k0=1)
    m.strum(RHD2, (48, 55, 62, 66, 71), t_hit1, 2.05, vel=76, spread_ms=14.0, k0=11)  # Dark bVI Cmaj9#11 snap on deck1_hit
    m.strum(RHD1, (47, 54, 57, 63, 66), t_hit1 + 2.10, max(1.0, t_rew - (t_hit1 + 2.16)), vel=74, spread_ms=16.0, k0=21)  # B7#9 noir
    walk_em = (40, 43, 45, 46, 47, 50, 48, 47, 45, 43, 42, 47)
    gtr_em = ((55, 59, 62, 66), (55, 57, 60, 64), (54, 57, 63, 66), (55, 59, 64, 66))
    k8 = 0
    while (tp := _swing_t(0.50, k8)) < t_rew - 0.08:
        is_down, b_idx = (k8 % 2 == 0), (k8 // 2)
        acc = 12 if (b_idx % 4 == 0 and is_down) else (6 if (b_idx % 2 == 0 and is_down) else -10)
        if is_down:
            m.note(BAS, walk_em[b_idx % len(walk_em)], tp, BEAT_S * 0.90, vel=86 + acc // 2, jit_k=30 + k8, lag_ms=4.0)
            m.note(DRUM, 51, tp, 0.16, vel=68 + acc // 2, jit_k=60 + k8, lag_ms=-2.0)  # Jazz ride quarter
            m.note(DRUM, 36 if (b_idx % 2 == 0) else 44, tp, 0.09, vel=62 + acc // 2, jit_k=80 + k8)  # Feather kick / hat foot
            if b_idx % 4 in (1, 3):
                m.note(DRUM, 40, tp + 0.008, 0.12, vel=58 + acc // 2, jit_k=100 + k8)  # Brush snare backbeat
        else:
            m.note(DRUM, 51, tp, 0.12, vel=54, jit_k=120 + k8)  # 62% swung ride skip-beat!
            if b_idx % 2 == 1:
                m.strum(JGTR, gtr_em[(b_idx // 2) % len(gtr_em)], tp, 0.24, vel=68 + acc // 2, spread_ms=11.0, sustain=False, k0=140 + k8)
        k8 += 1
    # Smoky Muted Trumpet noir phrase (0.95..2.05s) + Tenor Sax low counter-line through 5-deck Wild West shred (2.80..6.20s)
    m.cc_scurve(MTPT, 1, 0.90, 2.10, 18, 52, steps=16)
    for dt_t, pt, dr_t, vt in ((0.96, 71, 0.24, 72), (1.30, 74, 0.22, 76), (1.62, 76, 0.36, 78), (2.06, 74, 0.22, 70)):
        m.note(MTPT, pt, dt_t, dr_t, vel=vt, jit_k=180 + pt, lag_ms=6.0)
    m.cc_scurve(TSAX, 1, t_hit1 + 0.40, t_rew - 0.15, 22, 58, steps=24)
    for idx_s, (ts_s, ps, dr_s) in enumerate(((2.85, 59, 0.56), (3.62, 62, 0.48), (4.35, 64, 0.52), (5.05, 63, 0.46), (5.68, 59, 0.62))):
        m.note(TSAX, ps, ts_s, dr_s, vel=72 + (idx_s % 2) * 8, jit_k=210 + idx_s, lag_ms=8.0)

    # ACT 2 REWIND & 8-DECK CLAMP ESCALATION (t_rew=6.60s..t_s2=12.33s): Reverse cymbal + vibe/gtr sweep, 1-bar bass drop -> +2st F#m9!
    m.note(RCYM, 60, t_rew, 0.88, vel=88, jit_k=240)
    for i, pv in enumerate((76, 74, 71, 67, 66, 64, 62, 59)):
        m.note(VIB, pv, t_rew + 0.08 + i * 0.10, 0.30, vel=74 - i * 2, jit_k=250 + i)
        m.note(JGTR, pv - 12, t_rew + 0.10 + i * 0.10, 0.24, vel=68, jit_k=265 + i)
    walk_fsm = (42, 45, 47, 48, 49, 52, 50, 49, 47, 45, 44, 49)  # +2st F#m9 walking bass!
    k8 = 0
    while (tp := _swing_t(t_stk, k8)) < t_s2 - 0.14:
        is_down, b_idx = (k8 % 2 == 0), (k8 // 2)
        drop_bar = tp < t_stk + 0.92  # 1-bar tense bass drop on initial decks, punch back +2st (F#m9)!
        acc = 14 if (b_idx % 4 == 0 and is_down) else (6 if (b_idx % 2 == 0 and is_down) else -10)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k8 % 8] + (0 if drop_bar else 2), tp, 0.060, vel=80 + acc, jit_k=300 + k8)
        if not drop_bar and is_down:
            m.note(BAS, walk_fsm[b_idx % len(walk_fsm)], tp, BEAT_S * 0.88, vel=90 + acc // 2, jit_k=340 + k8, lag_ms=4.0)
            m.note(DRUM, 51, tp, 0.15, vel=72 + acc // 2, jit_k=370 + k8, lag_ms=-2.0)
            m.note(DRUM, 36 if (b_idx % 2 == 0) else 40, tp, 0.10, vel=70 + acc // 2, jit_k=390 + k8)
        elif not drop_bar:
            m.note(DRUM, 51, tp, 0.11, vel=58, jit_k=410 + k8)
            if b_idx % 2 == 0:
                m.strum(JGTR, (57, 61, 64, 68), tp, 0.22, vel=72, spread_ms=10.0, sustain=False, k0=430 + k8)
        k8 += 1
    m.strum(RHD1, (54, 61, 68, 69, 76), t_stk + 0.95, 2.45, vel=76, spread_ms=15.0, k0=460)  # F#m9 Rhodes pad
    m.note(MTPT, 73, float(C.EV["clamp_lock"]) / float(C.FPS) - 0.02, 0.42, vel=84, jit_k=475)  # Muted trumpet clamp accent

    # ACT 3 X-RAY SCIENCE (t_xr=13.10s..t_cresc=15.10s): Strip brush drums 2.0s (CBass pedal + Pizz + Rhodes m9), rebuild!
    t_cresc = t_sil0 - 3.00  # 15.100s
    m.note(CBAS, 40, t_xr, 2.02, vel=86, jit_k=500, lag_ms=6.0)
    m.strum(RHD1, (52, 59, 66, 67), t_xr + 0.04, 1.92, vel=66, spread_ms=20.0, k0=505)
    m.note(TSAX, 52, t_xr + 0.20, 1.75, vel=64, jit_k=512, lag_ms=10.0)
    m.cc_scurve(TSAX, 11, t_xr + 0.20, t_cresc, 54, 88, steps=28)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_xr + 2.00
        step = BEAT_S * (0.375 if in_strip else 0.25)
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8], tp, 0.055, vel=(74 if in_strip else 88) + acc, jit_k=530 + k)
        if not in_strip and k % 2 == 0:
            m.note(BAS, 40 if (k % 4 == 0) else 47, tp, step * 1.45, vel=88 + acc // 2, jit_k=570 + k)
            m.note(CBAS, 40 if (k % 8 == 0) else 43, tp, step * 1.70, vel=86, jit_k=600 + k, lag_ms=7.0)
        if tp >= t_cresc and k % 2 == 0:
            m.note(TMP, 40 if (k % 4 == 0) else 47, tp, 0.15, vel=76 + min(38, int((tp - t_cresc) * 13.0)), jit_k=630 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 4 CLIMAX -> GUILLOTINE (15.10..18.10s): 3s Noir Thriller Tremolo + Strings + Muted Tpt + Sax swell -> 300ms 0.00000!
    m.strum(TRM, (52, 59, 67, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, sustain=False, k0=680)
    m.strum(STR, (52, 59, 64, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=82, spread_ms=10.0, sustain=False, k0=690)
    m.note(MTPT, 71, t_cresc + 0.60, t_sil0 - t_cresc - 0.64, vel=76, jit_k=700)
    m.note(TSAX, 59, t_cresc + 0.40, t_sil0 - t_cresc - 0.44, vel=78, jit_k=701)
    for ch_s in (TRM, STR, MTPT, TSAX):
        m.cc_scurve(ch_s, 11, t_cresc, t_sil0 - 0.03, 46, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 56, 98, steps=36)
    m.cc_scurve(STR, 1, t_cresc, t_sil0 - 0.03, 20, 62, steps=24)
    m.note(TMP, 47, t_sil0 - 0.11, 0.10, vel=116, jit_k=720, lag_ms=-2.0)

    # ACT 5 PAYOFF BLOOM & SMOKY DEADPAN 2-7 FOLD CADENCE STING (t_res=18.40s..22.90s)!
    m.cc(STR, 11, 102, t_res); m.cc(TRM, 11, 0, t_res); m.cc(MTPT, 11, 90, t_res); m.cc(TSAX, 11, 86, t_res)
    m.note(TMP, 40, t_res, 0.44, vel=106, jit_k=740)
    m.note(BAS, 40, t_res, max(0.9, t_rev - t_res - 0.08), vel=92, jit_k=741)
    m.strum(STR, (52, 59, 64, 68, 75), t_res + 0.01, 1.85, vel=84, spread_ms=12.0, sustain=False, k0=750)
    m.cc_scurve(STR, 11, t_res + 0.02, t_res + 1.80, 102, 40, steps=32)
    for i, pv in enumerate((64, 68, 71, 75, 76, 80)):
        m.note(VIB, pv, t_res + 0.03 + i * 0.11, 0.46, vel=78 - i * 2, jit_k=760 + i)
    m.strum(RHD1, (52, 59, 63, 68), t_res + 0.52, max(0.8, t_rev - t_res - 0.56), vel=68, spread_ms=18.0, k0=775)

    # Smoky deadpan 2-7 offsuit fold cadence (Am9 -> B7#9 -> Em6/9 sting at t_rev=20.60s..22.85s, silent before f1380 felt slap!)
    m.strum(RHD2, (45, 52, 59, 60, 64), t_rev, 0.98, vel=68, spread_ms=18.0, k0=790)          # Am9 shrug
    m.strum(RHD1, (47, 54, 57, 63, 66), t_rev + 1.02, 0.78, vel=70, spread_ms=16.0, k0=800)   # B7#9 noir setup
    m.strum(RHD1, (40, 47, 54, 55, 61), t_drp - 0.18, 0.44, vel=68, spread_ms=20.0, k0=810)   # Em6/9 smoky deadpan fold cadence!
    for i, (tb, pb, dr_b) in enumerate(((t_rev, 45, 0.48), (t_rev + 0.50, 44, 0.48), (t_rev + 1.00, 43, 0.44),
                                        (t_rev + 1.44, 42, 0.36), (t_drp - 0.34, 35, 0.16), (t_drp - 0.18, 40, 0.44))):
        m.note(BAS, pb, tb, dr_b, vel=82 - i * 2, jit_k=820 + i, lag_ms=4.0)
    # Wry descending muted trumpet + tenor sax "2-7 offsuit" sigh + swung brush cadence + final jazz guitar button
    for i, (tt, pt, dt_n) in enumerate(((t_rev + 0.08, 71, 0.32), (t_rev + 0.46, 70, 0.28), (t_rev + 0.80, 69, 0.30),
                                        (t_rev + 1.18, 67, 0.36), (t_drp - 0.34, 66, 0.15), (t_drp - 0.18, 64, 0.40))):
        m.note(MTPT, pt, tt, dt_n, vel=76 - i * 3, jit_k=840 + i, lag_ms=5.0)
        if i in (0, 3, 5):
            m.note(TSAX, pt - 12, tt + 0.02, dt_n + 0.06, vel=68 - i * 2, jit_k=855 + i, lag_ms=8.0)
    m.strum(JGTR, (52, 55, 61, 66), t_drp - 0.18, 0.38, vel=70, spread_ms=14.0, sustain=False, k0=870)
    m.note(VIB, 71, t_drp - 0.15, 0.40, vel=64, jit_k=880)
    for k_end in range(6):
        te = _swing_t(t_rev, k_end)
        if te < t_drp - 0.08:
            m.note(DRUM, 51 if (k_end % 2 == 0) else 40, te, 0.14, vel=58 - k_end * 4, jit_k=890 + k_end)
    m.note(DRUM, 51, t_drp - 0.18, 0.34, vel=54, jit_k=905)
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

    # Real FDN Plate Reverb (17% wet send, BPF 220Hz-5.2kHz — smoky jazz lounge shimmer)
    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_plate", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.17 * wet).astype(np.float32)

    # LR4 Mid-Side Cinema Width: strict MONO <140Hz, unity 140-300Hz, WIDE >300Hz (Side*1.26 + +1.5dB@6kHz)
    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid = s_ch - s_lo - s_hi
    s_hi = sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.26).astype(np.float32)
    s_out = s_mid + s_hi  # s_lo == 0 -> strict mono <140Hz!
    sig = np.column_stack([m_ch + s_out, m_ch - s_out]).astype(np.float32)

    # 2x oversampled asymmetric tape saturation + -1.5 dBFS peak trim
    up = resample_poly(sig, 2, 1, axis=0).astype(np.float32)
    pk_u = float(np.max(np.abs(up))) or 1.0
    x_u = up * (0.85 / pk_u)
    sat = (np.tanh(1.32 * x_u + 0.04 * (x_u ** 2)) / math.tanh(1.32)).astype(np.float32)
    out = resample_poly(sat, 1, 2, axis=0)[:n].astype(np.float32)
    pk = float(np.max(np.abs(out))) or 1.0
    return (out * ((10.0 ** (-1.5 / 20.0)) / pk)).astype(np.float32)


def _enforce_digital_silences(sig: np.ndarray) -> np.ndarray:
    """Strictly last: 0..0.48s cold-open zero, exact 300ms (f1086..1104) 0.00000 + 3ms resume, outro fade before f1380."""
    n_tot = int(round(C.DURATION_S * SR))
    sig = np.pad(sig, ((0, n_tot - len(sig)), (0, 0)), mode="constant") if len(sig) < n_tot else sig[:n_tot].copy()
    zero_silence_window(sig, 0.0, 0.480, fade_out_ms=0.0, fade_in_ms=8.0, sr=SR)
    t_sil0 = float(C.EV["bgm_silence_start"]) / float(C.FPS)
    t_res = float(C.EV["bgm_resume"]) / float(C.FPS)
    zero_silence_window(sig, t_sil0, t_res, fade_out_ms=10.0, fade_in_ms=3.0, sr=SR)
    f0, f1 = int(round(22.42 * SR)), int(round(22.90 * SR))
    if f1 > f0 and f1 <= n_tot:
        sig[f0:f1] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, f1 - f0, dtype=np.float32))))[:, None]
        sig[f1:] = 0.0
    return sig.astype(np.float32)


def _render_fluidsynth_v5(midi_bytes: bytes, out_ogg: Path) -> np.ndarray:
    if not SF2_PATH.is_file(): raise FileNotFoundError(f"FluidSynth SoundFont missing: {SF2_PATH}")
    if shutil.which("fluidsynth") is None: raise RuntimeError("`fluidsynth` binary not found in PATH")
    out_ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mid_p, raw_p, dsp_p = Path(td) / "score_p20_v5.mid", Path(td) / "raw_f32.wav", Path(td) / "dsp_f32.wav"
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
        tmp_p = Path(td) / "dec_p20_v5.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(ogg_path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp_p), "-loglevel", "error"], check=True)
        _, y = wavfile.read(str(tmp_p))
    return _enforce_digital_silences(np.asarray(y, dtype=np.float32))


def generate_bgm(force_rebuild: bool = False) -> Path:
    sig = _render_fluidsynth_v5(_compose_casino_jazz_noir_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0 = int(round((float(C.EV["bgm_silence_start"]) / float(C.FPS)) * SR))
    s1 = int(round((float(C.EV["bgm_resume"]) / float(C.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-20 V5 Dry-Float Casino Jazz-Noir (114 BPM Em, 62% Swing) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
