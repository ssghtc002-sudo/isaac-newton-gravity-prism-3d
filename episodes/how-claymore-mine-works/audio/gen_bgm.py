"""gen_bgm.py — Real FluidSynth Tactical Woodland Strings, Percussion & Brass Swell Score (<= 330 lines)."""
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

import claymore_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_claymore_mine_works.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 44])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 88) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 84) -> None:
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


def _compose_tactical_woodland_midi() -> bytes:
    """26.0s E-minor / Dorian Crisp Tactical Woodland Strings, Percussion & Brass Swell synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, TR, ST, HN, BR, TM, TK, WB = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10
    for ch, prog, pan, vol, ex in (
        (CB, 43, 50, 78, 98),   # Contrabass
        (CE, 42, 74, 80, 102),  # Cello crisp staccato ostinato
        (PZ, 45, 38, 76, 98),   # Pizzicato tactical strings
        (TR, 44, 46, 62, 84),   # Tremolo strings tension bed
        (ST, 48, 72, 68, 86),   # String ensemble swell
        (HN, 60, 42, 78, 96),   # French horns woodland call
        (BR, 61, 84, 74, 92),   # Brass section directional swell
        (TM, 47, 52, 90, 118),  # Timpani
        (TK, 116, 78, 86, 114), # Tactical Taiko
        (WB, 115, 34, 72, 96),  # Crisp tactical woodblock pulse
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_clk1, t_cap = ev_s("clacker_click_1"), ev_s("blasting_cap_snap")
    t_cut, t_c4, t_nrm = ev_s("cutaway_open"), ev_s("c4_shock_wave"), ev_s("normal_vectors_show")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_ply, t_bkb, t_saf = ev_s("plywood_rip_start"), ev_s("backblast_plume"), ev_s("soldier_safe_payoff")

    # ── BEAT 1 (0.00–7.83s): Crisp Tactical Woodland Reconnaissance — E-minor Pizzicato, Cello & Rim Pulse ──
    m.cc_ramp(TR, 11, 0.0, 7.80, 52, 92, 14)
    m.cc_ramp(HN, 11, 0.5, 7.80, 62, 96, 12)
    for t0, t1, bn, hn_p in ((0.0, 4.10, 40, 52), (4.10, 7.80, 36, 55)):  # Em -> Cmaj7/E stealth tension
        m.note(CB, bn, t0, t1 - t0 - 0.04, vel=94)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.04, vel=76)
        m.note(HN, hn_p, t0 + 0.45, t1 - t0 - 0.60, vel=86)
    b1_ce = (40, 47, 48, 47, 43, 45, 42, 47)
    b1_pz = (52, 59, 64, 59, 55, 57, 54, 59)
    tc, k = 0.125, 0
    while tc < 7.75:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.17, vel=96 if k % 4 == 0 else 76)
        if k % 2 == 0:
            m.note(PZ, b1_pz[(k // 2) % len(b1_pz)], tc, 0.14, vel=90 if k % 4 == 0 else 74)
        if k % 4 == 2:
            m.note(WB, 74 if k % 8 == 2 else 71, tc, 0.07, vel=78)
        tc += 0.25
        k += 1
    for ti, pt, pk, vi in ((t_clk1, 40, 42, 102), (2.75, 47, 40, 92), (t_cap, 36, 40, 114)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(TK, pk, ti, 0.45, vel=vi)

    # ── BEAT 2 (7.83–16.10s): Cutaway C-4 & Curved-Normal Rising Tension -> Exact 300ms Digital Silence ──
    m.cc_ramp(TR, 11, 7.85, t_sil0 - 0.04, 84, 124, 16)
    m.cc_ramp(BR, 11, 8.20, t_sil0 - 0.04, 68, 120, 16)
    m.cc_ramp(HN, 11, 7.85, t_sil0 - 0.04, 84, 122, 16)
    for t0, t1, bn, br_c in (
        (7.85, 11.40, 40, (40, 47, 52, 55)),          # Em crisp mechanical focus
        (11.40, 14.00, 41, (41, 48, 53, 57)),         # Fmaj7/Phrygian curved charge swell
        (14.00, t_sil0 - 0.04, 35, (35, 42, 47, 54)), # B7sus4 hair-trigger climax lead-in
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=100)
        m.chord(BR, br_c, t0, dur, vel=102)
        m.note(HN, bn + 24, t0, dur, vel=106)
    tc2, q = 7.85, 0
    while tc2 < t_sil0 - 0.05:
        root = 40 if tc2 < 11.40 else (41 if tc2 < 14.00 else 35)
        step = 0.1667 if tc2 < 12.60 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.80, vel=min(122, 88 + int((tc2 - 7.85) * 4.2)))
        if q % 2 == 0:
            m.note(PZ, root + 12 + (0, 7, 12, 15)[(q // 2) % 4], tc2, 0.11, vel=94)
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_cut, 40, 106), (t_c4, 47, 114), (t_nrm, 41, 116)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(TK, 40, ti, 0.45, vel=vi)
    # Accelerating tactical timpani + taiko roll straight into the exact 300ms silence at 16.10s
    tr_t = 13.80
    while tr_t < t_sil0 - 0.03:
        u = (tr_t - 13.80) / max(0.1, t_sil0 - 13.83)
        vr = int(70 + 54 * (u ** 1.15))
        m.note(TM, 40 if int(u * 18) % 2 == 0 else 47, tr_t, 0.11, vel=vr)
        if u > 0.22:
            m.note(TK, 40, tr_t, 0.12, vel=min(124, vr + 2))
        tr_t += 0.21 * (0.34 ** u)

    # ── BEAT 3 (16.40–20.80s): CLIMAX — Directional C-4 Brass Swell & Supersonic 60-Deg Fan Drive ──
    m.cc_ramp(BR, 11, t_sil1, 20.70, 120, 114, 10)
    m.cc_ramp(HN, 11, t_sil1, 20.70, 122, 116, 10)
    m.cc_ramp(ST, 11, t_sil1, 20.70, 114, 108, 10)
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, 18.60, 40, (40, 47, 52, 59, 64), 64), # Thunderous E5 directional detonation swell!
        (18.60, 20.80, 38, (38, 45, 50, 57, 62), 62),  # D5/Em Dorian supersonic plywood shred drive
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=120)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 28), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=120)
    tc3, r = t_sil1, 0
    while tc3 < 20.72:
        root = 40 if tc3 < 18.60 else 38
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.13, vel=112 if r % 4 == 0 else 92)
        tc3 += 0.1667
        r += 1
    for ti, pt, pk, vi in ((t_sil1, 40, 40, 126), (17.50, 47, 42, 114), (t_ply, 38, 40, 122), (19.60, 40, 42, 112)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, pk, ti, 0.60, vel=vi)

    # ── BEAT 4 (20.80–25.92s): Rear Backblast Clearance & Covered Soldier Woodland Payoff Resolve ──
    m.cc_ramp(BR, 11, 20.80, 24.40, 104, 112, 10)
    m.cc_ramp(HN, 11, 20.80, 24.40, 106, 114, 10)
    for t0, t1, bn, st_c, hn_p in (
        (20.80, 23.20, 36, (48, 55, 60, 64), 59),  # Cmaj7 backblast reveal
        (23.20, 25.80, 40, (52, 59, 64, 71), 64),  # E5 crisp woodland mission-safe resolve
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=104)
        m.chord(ST, st_c, t0, dur, vel=100)
        m.chord(BR, (bn, bn + 7, bn + 12), t0, dur, vel=98)
        m.note(HN, hn_p, t0, dur, vel=104)
    tc4, s = 20.80, 0
    while tc4 < 25.10:
        root = 36 if tc4 < 23.20 else 40
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, 0.21, vel=90 if s % 4 == 0 else 72)
        if s % 2 == 0:
            m.note(PZ, root + 12 + (0, 7, 12, 7)[(s // 2) % 4], tc4, 0.16, vel=80)
        tc4 += 0.25
        s += 1
    for ti, pt, pk, vi in ((t_bkb, 36, 40, 108), (t_saf, 40, 40, 116)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, pk, ti, 0.55, vel=vi)
    for ch in (BR, HN, ST, CB, CE, PZ):
        m.cc_ramp(ch, 11, 24.50, C.DURATION_S - 0.10, 108, 12, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.25) -> np.ndarray:
    """Open-air woodland studio IR convolution (crisp early reflections + controlled tail)."""
    rng = np.random.default_rng(202613)
    ir_n = int(1.45 * SR)
    t_ir = np.linspace(0.0, 1.45, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.5, 0.44, 0.18), (16.8, 0.16, 0.42), (24.1, 0.32, 0.22),
        (32.5, 0.20, 0.34), (42.0, 0.26, 0.16), (54.4, 0.16, 0.24),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.34
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.34
    b_lp, a_lp = butter(2, 4000.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.90) * np.clip((t_ir - 0.018) / 0.030, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "claymore.mid", Path(td) / "claymore.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_tactical_woodland_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.25)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.24 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 41.20 Hz E1 sub-foundation under climax detonation swell
    sub_env = 0.18 + 0.42 * np.clip((t - 7.85) / 8.0, 0.0, 1.0) + 0.40 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=966..984) with 12ms raised-cosine tapers
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.55 * SR) :] *= np.linspace(1.0, 0.0, int(0.55 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM Tactical Woodland Strings & Brass Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
