"""gen_bgm.py — Real FluidSynth C-Minor / G-Phrygian Subterranean Seismic Orchestral Score (exact 300ms silence, <= 345 lines)."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bunker_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_bunker.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _vlq(val: int) -> bytes:
    v = max(0, int(val))
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


class _MidiScore:
    """Zero-dependency Type-1 Standard MIDI File builder (120 BPM => 960 ticks/sec)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * 960.0))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 98) -> None:
        ev = [(1, bytes([0xB0 | ch, 7, vol & 0x7F])), (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 44]))]
        if ch != 9:
            ev.insert(0, (0, bytes([0xC0 | ch, prog & 0x7F])))
        for pr, msg in ev:
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 90) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 86) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 12) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            val = max(0, min(127, int(round(v0 + (v1 - v0) * u))))
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, val]))

    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + (500000).to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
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


def _compose_bunker_seismic_midi() -> bytes:
    """34.0s C-Minor / G-Phrygian Subterranean Seismic Orchestral Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, ST, HN, TB, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 46, 86, 108),  # Contrabass heavy seismic pedal
        (CE, 42, 74, 84, 106),  # Driving Cello 8th/16th subterranean ostinato
        (PZ, 45, 52, 76, 98),   # Pizzicato precision accelerometer ticks
        (TR, 44, 34, 70, 92),   # Tremolo Strings deep geological pressure
        (ST, 48, 68, 76, 98),   # Dramatic String Ensemble
        (HN, 60, 42, 86, 108),  # French Horns dark brass motif
        (TB, 57, 82, 82, 106),  # Trombone subterranean blast slabs
        (TM, 47, 46, 96, 120),  # Timpani seismic strikes
        (TK, 116, 76, 92, 118), # Heavy Taiko concrete impacts
        (DR, 0,  64, 76, 100),  # GM Snare / Kick / Crash percussion
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_exp1, t_dive, t_imp = ev_s("normal_roof_explode"), ev_s("gbu28_dive_start"), ev_s("concrete_impact")
    t_reb, t_fuze, t_air = ev_s("rebar_snap_crunch"), ev_s("tail_fuze_zoom"), ev_s("open_air_drop")
    t_f1, t_f2, t_f3 = ev_s("floor_1_ping"), ev_s("floor_2_ping"), ev_s("floor_3_ping")
    t_arm, t_sil0, t_sil1 = ev_s("fuze_amber_arm"), ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_bnc, t_col = ev_s("wall_shock_bounce"), ev_s("bunker_collapse")

    # ── BEAT 1 (0.00–6.90s): Surface Roof Dud -> GBU-28 Hardened Steel Dive (C-Minor) ──
    m.cc_ramp(TR, 11, 0.0, 6.85, 62, 110, 14)
    m.cc_ramp(HN, 11, 0.2, 6.85, 74, 112, 14)
    for t0, t1, bn, hn_mel in (
        (0.0, 3.50, 36, (48, 55, 51)),   # Cm normal bomb drops onto roof
        (3.50, 6.90, 32, (51, 55, 60)),  # Abmaj7 GBU-28 forged steel alloy reveal
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=106)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=88)
        m.chord(ST, (bn + 12, bn + 15, bn + 19), t0, dur, vel=76)
        for idx, hp in enumerate(hn_mel):
            m.note(HN, hp, t0 + 0.16 + idx * 1.02, 0.90, vel=98)
    b1_pat = (36, 43, 44, 43, 39, 41, 38, 43)
    tc, k = 0.12, 0
    while tc < 6.84:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.17, vel=106 if k % 4 == 0 else 84)
        if k % 2 == 0:
            m.note(DR, 36 if k % 4 == 0 else 37, tc, 0.07, vel=88 if k % 4 == 0 else 70)
        tc += 0.20
        k += 1
    for ti, pt, vi in ((t_exp1, 36, 114), (t_dive, 32, 118)):
        m.note(TM, pt, ti, 0.72, vel=vi)
        m.note(TK, 36, ti, 0.54, vel=vi)

    # ── BEAT 2 (6.90–10.80s): Forged Steel Nose Punches 20+ ft Concrete & Rebar (Fm -> G5) ──
    m.cc_ramp(TB, 11, 6.90, 10.75, 92, 120, 10)
    m.note(CB, 29, 6.90, 3.85, vel=118)  # Deep F1 concrete punch pedal
    m.chord(TR, (41, 48, 53, 56), 6.90, 3.85, vel=100)
    m.chord(TB, (36, 41, 48), t_imp, 2.20, vel=116)
    m.note(HN, 60, t_imp, 1.85, vel=114)
    m.note(HN, 58, t_reb, 1.50, vel=116)
    tc2, q = 6.92, 0
    while tc2 < 10.74:
        m.note(CE, 41 + (0, 7, 8, 7)[q % 4], tc2, 0.14, vel=112 if q % 4 == 0 else 90)
        if q % 2 == 0:
            m.note(DR, 36 if q % 4 == 0 else 38, tc2, 0.06, vel=100 if q % 4 == 0 else 82)
        tc2 += 0.1667
        q += 1
    for ti, pt, vi in ((t_imp, 36, 126), (t_reb, 34, 124)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, 36, ti, 0.62, vel=vi)

    # ── BEAT 3 (10.80–26.00s): Smart Tail Accelerometer & Void-Counting Floors 1 -> 2 -> 3 ──
    m.cc_ramp(TR, 11, 10.80, 25.95, 76, 122, 20)
    m.cc_ramp(HN, 11, 10.80, 25.95, 84, 118, 20)
    for t0, t1, bn, tb_c, hn_p in (
        (10.80, 14.10, 36, (36, 43, 48), 55),  # Cm tail microchip cutaway
        (14.10, 17.80, 34, (34, 41, 46), 58),  # Bb5 concrete -> open air drop
        (17.80, 21.20, 32, (32, 39, 44), 60),  # Ab5 computer counts empty floors
        (21.20, 26.00, 31, (31, 38, 43), 62),  # G-Phrygian Floor 1, 2, 3 countdown tension!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=94)
        m.chord(TB, tb_c, t0, dur * 0.72, vel=100)
        m.note(HN, hn_p, t0, dur, vel=108)
    tc3, r = 10.82, 0
    while tc3 < 25.92:
        root = 36 if tc3 < 14.10 else (34 if tc3 < 17.80 else (32 if tc3 < 21.20 else 31))
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=108 if r % 4 == 0 else 86)
        m.note(PZ, root + 24 + (0, 7, 10, 7)[r % 4], tc3, 0.09, vel=88 if r % 4 == 0 else 70)
        if r % 2 == 0:
            m.note(DR, 38 if r % 4 == 2 else 36, tc3, 0.06, vel=94 if r % 4 == 0 else 76)
        tc3 += 0.1667
        r += 1
    # Escalating orchestral punctuation on Floor 1 -> Floor 2 -> Floor 3!
    for ti, pt, vi in ((t_fuze, 36, 112), (t_air, 34, 114), (t_f1, 36, 116), (t_f2, 38, 120), (t_f3, 41, 124)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(TK, 36, ti, 0.48, vel=vi)

    # ── BEAT 4A (26.00–27.20s): Deep Vault Amber Trigger Roll -> EXACT 300ms 0.00000 Digital Silence ──
    m.cc_ramp(TR, 11, 26.00, t_sil0 - 0.03, 104, 127, 10)
    m.cc_ramp(TB, 11, 26.00, t_sil0 - 0.03, 102, 126, 10)
    m.note(CB, 31, 26.00, t_sil0 - 26.03, vel=120)  # G1 dominant pedal
    m.chord(TR, (43, 44, 50, 55), 26.00, t_sil0 - 26.03, vel=116)
    m.chord(TB, (31, 38, 43, 48), t_arm, t_sil0 - t_arm - 0.02, vel=120)
    tr_t = t_sil0 - 1.55
    while tr_t < t_sil0 - 0.03:
        u = (tr_t - (t_sil0 - 1.55)) / 1.52
        vr = int(74 + 52 * (u ** 1.15))
        m.note(TM, 31 if int(u * 18) % 2 == 0 else 38, tr_t, 0.10, vel=vr)
        m.note(DR, 38, tr_t, 0.05, vel=min(124, vr))
        if u > 0.20:
            m.note(TK, 36, tr_t, 0.10, vel=min(126, vr + 2))
        tr_t += 0.16 * (0.32 ** u)

    # ── BEAT 4B (27.50–33.90s): MASSIVE BURIED VAULT DETONATION & FORTRESS COLLAPSE CLIMAX! ──
    m.cc_ramp(TB, 11, t_sil1, 32.80, 127, 114, 12)
    m.cc_ramp(HN, 11, t_sil1, 32.80, 127, 116, 12)
    m.cc_ramp(ST, 11, t_sil1, 32.80, 124, 112, 12)
    m.note(DR, 49, t_sil1, 2.20, vel=122)  # Massive cymbal crash on detonation
    for t0, t1, bn, st_c, hn_p in (
        (t_sil1, t_col, 36, (48, 55, 60, 63), 60),    # Cm subterranean detonation shockwave
        (t_col, 33.80, 32, (44, 51, 56, 60), 63),     # Ab -> C dark seismic fortress collapse
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=126)
        m.chord(ST, st_c, t0, dur, vel=118)
        m.chord(TB, (bn, bn + 7, bn + 12), t0, dur, vel=124)
        m.note(HN, hn_p, t0, dur, vel=124)
    tc4, s = t_sil1, 0
    while tc4 < 32.90:
        root = 36 if tc4 < t_col else 32
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, 0.14, vel=118 if s % 4 == 0 else 96)
        if s % 2 == 0:
            m.note(DR, 36 if s % 4 == 0 else 38, tc4, 0.07, vel=112 if s % 4 == 0 else 90)
        tc4 += 0.1667
        s += 1
    for ti, pt, vi in ((t_sil1, 36, 127), (t_bnc, 36, 124), (t_col, 32, 127)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, 36, ti, 0.72, vel=vi)
    for ch in (ST, HN, TB, CB, CE, PZ):
        m.cc_ramp(ch, 11, 32.60, C.DURATION_S - 0.08, 112, 8, 14)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm subterranean depth)."""
    rng = np.random.default_rng(202623)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.6, 0.16, 0.42), (25.8, 0.36, 0.22), (33.5, 0.20, 0.34),
        (42.2, 0.28, 0.18), (51.0, 0.18, 0.26), (61.2, 0.22, 0.14), (72.5, 0.14, 0.20),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3800.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 80.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.55) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "bunker.mid", Path(td) / "bunker.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_bunker_seismic_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(SR)
                wf.writeframes(np.clip(out * 32767.0, -32768, 32767).astype(np.int16).tobytes())
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"],
                check=True,
            )
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"],
            check=True,
        )
        with wave.open(str(dec_p), "rb") as wf:
            raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
    out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
    return out


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    t = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / float(C.FPS), C.EV["bgm_resume"] / float(C.FPS)

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.28)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 subterranean sub-foundation under concrete punch & vault collapse
    sub_env = 0.14 + 0.34 * np.clip((t - 6.9) / 8.0, 0.0, 1.0) + 0.52 * np.clip((t - t_sil1) / 1.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.018)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across bgm_silence_start..bgm_resume)
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.50 * SR) :] *= np.linspace(1.0, 0.0, int(0.50 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Seismic C-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
