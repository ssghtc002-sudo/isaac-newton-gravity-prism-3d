"""gen_bgm.py — S3-13 V5 Dry-Float FluidSynth Tech Thriller (126 BPM Em->E, 5-Act Arc, <= 340 lines)."""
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

import gen_voice as V  # noqa: E402
from studio_spatial_audio import build_room_ir, zero_silence_window  # noqa: E402

SR, TPQ = 48000, 480
TEMPO_US = 476190  # 126.0 BPM Tech Thriller (Em -> E Major)
TICKS_PER_S = TPQ * 1_000_000.0 / float(TEMPO_US)
BEAT_S = TEMPO_US / 1_000_000.0  # 0.476190s
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_laptops_v5.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _u(k: int, seed: float = 0.271) -> float:
    return float((int(k) * 0.6180339887498949 + seed) % 1.0)


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), []
    out.append(v & 0x7F); v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dep Type-1 SMF builder with Bank Select (CC0), Ch9 TR-808, CC1/11/64/74 & PitchBend."""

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
        tj = (lag_ms + (_u(jit_k, 0.37) - 0.5) * 12.0) * 1e-3
        vj = int(round((_u(jit_k + 13, 0.71) - 0.5) * 16.0))
        p, v, t_on = max(0, min(127, int(pitch))), max(16, min(124, int(vel) + vj)), max(0.0, t0 + tj)
        self._add(ch, t_on, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t_on + max(0.032, dur), 10, bytes([0x80 | ch, p, 0]))

    def strum(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 76, spread_ms: float = 14.0, sustain: bool = True, k0: int = 0) -> None:
        if sustain:
            self.cc(ch, 64, 0, max(0.0, t0 - 0.025)); self.cc(ch, 64, 127, t0 + 0.010); self.cc(ch, 64, 0, t0 + max(0.08, dur - 0.030))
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


def _compose_tech_thriller_midi() -> bytes:
    """24.00s S3-13 V5 Tech Thriller (126 BPM Em->E): Marimba/Kalimba 16ths + SynthBass + Spiccato + 808 + Chime Sting."""
    m = _MidiScore()
    MAR, KAL, SBAS, FBAS, PIZ, CEL, TRM, STR, TMP, DRUM, PAD, CHM, RCYM = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
    m.setup(MAR, 12, bank=0, pan=46, vol=88, expr=94, bright=78)
    m.setup(KAL, 108, bank=0, pan=84, vol=82, expr=92, bright=84)
    m.setup(SBAS, 38, bank=0, pan=62, vol=90, expr=96, bright=64)
    m.setup(FBAS, 33, bank=0, pan=66, vol=82, expr=92, bright=60)
    m.setup(PIZ, 45, bank=0, pan=44, vol=90, expr=96, bright=80)
    m.setup(CEL, 42, bank=0, pan=40, vol=90, expr=92, bright=68)
    m.setup(TRM, 44, bank=0, pan=42, vol=80, expr=54, bright=64, bend_ct=-6.0)
    m.setup(STR, 48, bank=0, pan=86, vol=84, expr=58, bright=70, bend_ct=6.0)
    m.setup(TMP, 47, bank=0, pan=50, vol=94, expr=104, bright=74)
    m.setup(DRUM, 25, bank=128, pan=64, vol=76, expr=90, bright=82)  # TR-808 Kit
    m.setup(PAD, 89, bank=0, pan=56, vol=70, expr=52, bright=62)
    m.setup(CHM, 98, bank=0, pan=80, vol=76, expr=88, bright=86)
    m.setup(RCYM, 119, bank=0, pan=64, vol=84, expr=96, bright=78)

    t_hit1 = float(V.EV.get("lap1_hit", 156)) / float(V.FPS)           # 2.60s
    t_flr = 238.0 / float(V.FPS)                                       # 3.97s Li-Po flare
    t_bat = float(V.EV.get("battery_slice", 372)) / float(V.FPS)       # 6.20s
    t_spk = float(V.EV.get("short_spark", 480)) / float(V.FPS)         # 8.00s
    t_fir = float(V.EV.get("fire_jet", 576)) / float(V.FPS)            # 9.60s
    t_rew = float(V.EV.get("rewind_start", 646)) / float(V.FPS)        # 10.77s
    t_stk = float(V.EV.get("stack_start", 708)) / float(V.FPS)         # 11.80s
    t_s2 = float(V.EV.get("shot2_fire", 780)) / float(V.FPS)           # 13.00s
    t_xr = float(V.EV.get("xray_start", 830)) / float(V.FPS)           # 13.83s
    t_sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS) # 18.10s
    t_res = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)         # 18.40s
    t_hst = float(V.EV.get("pack_hoist", 1248)) / float(V.FPS)         # 20.80s
    t_crk = float(V.EV.get("back_crick", 1326)) / float(V.FPS)         # 22.10s
    t_end = 22.75

    # ACT 1 HOOK & THERMAL RUNAWAY (0.48s..t_rew): 0..0.48s silent; Marimba/Kalimba 16ths + SynthBass + 808 -> bVI/bII snap
    m.strum(PAD, (52, 59, 64, 67), t_flr, max(1.2, t_rew - t_flr - 0.08), vel=66, spread_ms=14.0, sustain=False, k0=12)
    m.cc_scurve(PAD, 11, t_flr, t_rew - 0.08, 46, 108, steps=40)
    m.cc_scurve(PAD, 74, t_bat, t_rew - 0.08, 54, 92, steps=32)
    mar_em = (64, 67, 71, 74, 71, 67, 66, 71)
    mar_dk = (64, 67, 70, 71, 70, 67, 64, 60)  # Dark bVI/bII lithium thermal-runaway tension
    kal_em = (76, 71, 74, 79, 76, 71, 74, 78)
    kal_dk = (76, 72, 75, 79, 75, 72, 71, 74)
    tp, k = 0.50, 0
    while tp < t_rew - 0.06:
        step = BEAT_S * (0.25 if tp < t_spk else 0.25)
        dark = tp >= t_flr
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        if k % 2 == 0:
            m.note(MAR, (mar_dk if dark else mar_em)[(k // 2) % 8], tp, step * 1.1, vel=82 + acc, jit_k=20 + k)
        else:
            m.note(KAL, (kal_dk if dark else kal_em)[(k // 2) % 8], tp, step * 1.0, vel=72 + acc // 2, jit_k=80 + k)
        if k % 4 == 0:
            b_root = (36 if (k % 16 == 8) else 40) if dark else (40 if (k % 8 == 0) else 47)
            m.note(SBAS, b_root, tp, step * 2.6, vel=86 + acc // 2, jit_k=140 + k)
            m.note(FBAS, b_root, tp, step * 2.2, vel=78, jit_k=170 + k, lag_ms=4.0)
        elif k % 4 == 2 and tp >= t_hit1:
            m.note(SBAS, 43 if dark else 45, tp, step * 1.5, vel=74, jit_k=195 + k)
        # Crisp TR-808 ticks (hi-hat 42, rim 37, kick 36, snare/clap 38/39)
        if k % 2 == 0:
            m.note(DRUM, 42, tp, 0.05, vel=56 + (10 if k % 4 == 0 else -4), jit_k=210 + k, lag_ms=-2.0)
        if k % 4 == 0:
            m.note(DRUM, 36 if (k % 8 == 0) else (38 if tp >= t_bat else 37), tp, 0.08, vel=72 + acc // 2, jit_k=240 + k, lag_ms=-2.0)
        if dark and k % 4 == 0:
            m.note(CEL, 40 if (k % 8 == 0) else 43, tp, step * 2.8, vel=86, jit_k=270 + k, lag_ms=7.0)
        if tp >= t_spk and k % 8 == 0:
            m.note(TMP, 40 if (k % 16 == 0) else 47, tp, 0.20, vel=88 + (12 if tp >= t_fir else 0), jit_k=295 + k, lag_ms=-2.0)
        if k % 16 == 4 and tp < t_bat:
            m.note(CHM, 76 if (k % 32 == 4) else 79, tp, 0.30, vel=60, jit_k=315 + k)
        tp += step; k += 1

    # ACT 2 REWIND & STACK ESCALATION (t_rew..t_s2): Reverse cymbal + tech arpeggio, brief bass drop -> +2st (F#m) punch!
    m.note(RCYM, 60, t_rew, 0.78, vel=86, jit_k=340)
    for i, ph in enumerate((64, 67, 71, 74, 76, 79, 83)):
        m.note(MAR, ph, t_rew + 0.08 + i * 0.085, 0.22, vel=72 + i * 3, jit_k=350 + i)
        m.note(KAL, ph + 12 if ph < 76 else ph, t_rew + 0.12 + i * 0.085, 0.24, vel=66 + i * 2, jit_k=365 + i)
    tp, k = t_stk, 0
    while tp < t_s2 - 0.10:
        step = BEAT_S * 0.25
        drop_bar = tp < t_stk + 0.46  # Brief tension bass drop on Laptop #1 slam, punch back +2st (F#m)!
        sh = 0 if drop_bar else 2
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        m.note(PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[k % 8] + sh, tp, 0.055, vel=82 + acc, jit_k=390 + k)
        if k % 2 == 1:
            m.note(KAL, (76, 79, 83, 79)[(k // 2) % 4] + sh, tp, 0.09, vel=70, jit_k=420 + k)
        if not drop_bar and k % 4 == 0:
            m.note(SBAS, (40 if (k % 8 == 0) else 47) + sh, tp, step * 2.4, vel=90 + acc // 2, jit_k=445 + k)
            m.note(CEL, (40, 43, 47, 45)[(k // 4) % 4] + sh, tp, step * 2.6, vel=86, jit_k=470 + k, lag_ms=7.0)
        if not drop_bar and k % 2 == 0:
            m.note(DRUM, 36 if (k % 8 == 0) else (39 if (k % 8 == 4) else 42), tp, 0.07, vel=72 + acc // 2, jit_k=495 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 3 X-RAY ALUMINUM SCIENCE (t_xr..t_cresc): Strip 808 drums 1.25s (Marimba/Kalimba/Pizz + pedal), rebuild spiccato!
    t_cresc = t_sil0 - 3.00  # 15.10s
    m.cc_scurve(CEL, 11, t_xr, t_cresc, 66, 98, steps=34)
    m.note(SBAS, 40, t_xr, 1.25, vel=84, jit_k=520)
    tp, k = t_xr, 0
    while tp < t_sil0 - 0.06:
        in_strip = tp < t_xr + 1.25
        step = BEAT_S * (0.25 if tp < t_cresc else 0.22)
        acc = 14 if (k % 4 == 0) else (6 if (k % 4 == 2) else -10)
        if k % 2 == 0:
            m.note(MAR if in_strip else PIZ, (64, 67, 71, 70, 67, 64, 62, 67)[(k // 2) % 8], tp, 0.055, vel=(76 if in_strip else 88) + acc, jit_k=540 + k)
        else:
            m.note(KAL, (76, 79, 82, 79, 76, 74, 71, 74)[(k // 2) % 8], tp, 0.08, vel=70 + acc // 2, jit_k=590 + k)
        if not in_strip and k % 4 == 0:
            m.note(CEL, (40, 40, 43, 47, 46, 43, 42, 40)[(k // 4) % 8], tp, step * 2.5, vel=88 + acc // 2, jit_k=640 + k, lag_ms=7.0)
            m.note(SBAS, 40 if (k % 8 == 0) else 47, tp, step * 2.2, vel=86, jit_k=675 + k)
        if tp >= t_cresc and k % 2 == 0:
            m.note(DRUM, 42 if (k % 4 == 2) else (36 if (k % 8 == 0) else 38), tp, 0.06, vel=68 + min(28, int((tp - t_cresc) * 10.0)), jit_k=705 + k, lag_ms=-2.0)
        if tp >= t_cresc and k % 4 == 0:
            m.note(TMP, 40 if (k % 8 == 0) else 47, tp, 0.16, vel=78 + min(36, int((tp - t_cresc) * 12.0)), jit_k=740 + k, lag_ms=-2.0)
        tp += step; k += 1

    # ACT 4 CLIMAX -> GUILLOTINE (t_cresc..t_sil0): 3s exponential Tremolo + Strings + Timpani -> exact 300ms 0.00000!
    m.strum(TRM, (52, 59, 67, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=84, spread_ms=8.0, sustain=False, k0=780)
    m.strum(STR, (52, 59, 64, 71), t_cresc, t_sil0 - t_cresc - 0.03, vel=82, spread_ms=10.0, sustain=False, k0=790)
    m.cc_scurve(TRM, 11, t_cresc, t_sil0 - 0.03, 48, 124, steps=44)
    m.cc_scurve(STR, 11, t_cresc, t_sil0 - 0.03, 52, 124, steps=44)
    m.cc_scurve(STR, 74, t_cresc, t_sil0 - 0.03, 56, 98, steps=36)
    m.cc_scurve(STR, 1, t_cresc, t_sil0 - 0.03, 20, 62, steps=24)
    m.note(TMP, 47, t_sil0 - 0.12, 0.10, vel=116, jit_k=810, lag_ms=-2.0)

    # ACT 5 PAYOFF BLOOM & STERILE IRONIC CHIME STING (t_res=18.40s..22.75s): E Major Lydian -> deadpan boot-chime crunch!
    m.cc(STR, 11, 102, t_res); m.cc(CEL, 11, 86, t_res); m.cc(TRM, 11, 0, t_res); m.cc(PAD, 11, 0, t_res)
    m.note(TMP, 40, t_res, 0.44, vel=106, jit_k=830)
    m.note(SBAS, 40, t_res, max(1.0, t_hst - t_res - 0.08), vel=90, jit_k=831)
    m.note(FBAS, 40, t_res, max(1.0, t_hst - t_res - 0.08), vel=84, jit_k=832)
    m.strum(STR, (52, 59, 64, 68, 75), t_res + 0.01, 1.85, vel=84, spread_ms=12.0, sustain=False, k0=840)
    m.cc_scurve(STR, 11, t_res + 0.02, t_res + 1.82, 102, 42, steps=32)
    for i, pc in enumerate((64, 68, 71, 75, 76, 80)):
        m.note(CHM, pc, t_res + 0.03 + i * 0.11, 0.44, vel=78 - i * 2, jit_k=855 + i)
    # Deadpan tech-comedy walk-off & ironic sterile chime button landing on back_crick (f1326 / 22.10s)
    for i, (tc, pc) in enumerate(((t_hst + 0.04, 76), (t_hst + 0.34, 80), (t_hst + 0.64, 83), (t_hst + 0.94, 78),
                                  (t_crk, 76), (t_crk + 0.16, 75), (t_crk + 0.34, 76))):
        if tc < t_end - 0.14:
            m.note(CHM, pc, tc, 0.32, vel=74 - i * 3, jit_k=880 + i)
            m.note(MAR, pc - 12, tc + 0.01, 0.16, vel=70 - i * 3, jit_k=895 + i)
            m.note(PIZ, pc - 12, tc, 0.10, vel=66 - i * 2, jit_k=910 + i)
    m.note(FBAS, 45, t_hst, max(0.7, t_crk - t_hst - 0.06), vel=76, jit_k=925)
    m.note(FBAS, 40, t_crk, max(0.45, t_end - t_crk - 0.08), vel=74, jit_k=926)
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

    # Real FDN Plate Reverb (15% wet send, BPF 220Hz-5.2kHz — crisp modern tech-thriller space)
    send = sosfilt(butter(2, [220.0, 5200.0], btype="bandpass", fs=SR, output="sos"), sig, axis=0).astype(np.float32)
    ir = build_room_ir("bgm_plate", sr=SR)
    wet = np.column_stack([fftconvolve(send[:, 0], ir[:, 0], mode="full")[:n], fftconvolve(send[:, 1], ir[:, 1], mode="full")[:n]]).astype(np.float32)
    sig = (sig + 0.15 * wet).astype(np.float32)

    # LR4 Mid-Side Cinema Width: strict MONO <140Hz, unity 140-300Hz, WIDE >300Hz (Side*1.22 + +1.5dB@6kHz)
    m_ch, s_ch = 0.5 * (sig[:, 0] + sig[:, 1]), 0.5 * (sig[:, 0] - sig[:, 1])
    s_lo = sosfiltfilt(butter(2, 140.0, btype="lowpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_hi = sosfiltfilt(butter(2, 300.0, btype="highpass", fs=SR, output="sos"), s_ch).astype(np.float32)
    s_mid = s_ch - s_lo - s_hi
    s_hi = sosfilt(_rbj_hi_shelf_sos(6000.0, 1.5, 0.707), s_hi * 1.22).astype(np.float32)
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
    sig = _render_fluidsynth_v5(_compose_tech_thriller_midi(), CACHE_OGG) if (force_rebuild or not CACHE_OGG.is_file()) else _decode_ogg_f32(CACHE_OGG)
    s0 = int(round((float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)) * SR))
    s1 = int(round((float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)) * SR))
    sil_pk = float(np.max(np.abs(sig[s0:s1])))
    assert sil_pk == 0.0, f"BGM climax silence non-zero: {sil_pk:.6f}"
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(sig * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_bgm] S3-13 V5 Dry-Float Tech Thriller (126 BPM Em->E) -> {BGM_WAV.name} (sil={(s1-s0)/SR*1000:.0f}ms pk={sil_pk:.6f})", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
