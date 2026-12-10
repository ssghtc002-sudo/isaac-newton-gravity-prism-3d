"""gen_bgm.py — Real FluidSynth C#-Minor Cyber-Engineering Orchestral Score (<= 315 lines)."""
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

import vector_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_vector.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 74, expr: int = 96) -> None:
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


def _compose_cyber_engineering_midi() -> bytes:
    """16.0s C#-minor kinetic cyber-engineering orchestral score synced precisely to C.EV."""
    m = _MidiScore()
    # Contrabass, Staccato Cello, Synth/Elec Bass pulse, Tremolo Violins, Strings, French Horns, Brass, Timpani, Taiko
    CB, CE, SB, TR, ST, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 80, 100), (CE, 42, 76, 80, 100), (SB, 38, 64, 62, 84),
        (TR, 44, 38, 66, 84), (ST, 48, 70, 62, 82), (HN, 60, 44, 74, 88),
        (BR, 61, 82, 72, 86), (TM, 47, 50, 86, 114), (TK, 116, 74, 84, 112),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_s1, t_rev = ev_s("shot1_fire"), ev_s("cam_reveal")
    t_s2, t_bolt, t_sld = ev_s("shot2_ignite"), ev_s("bolt_rear_start"), ev_s("slider_deflect_down")
    t_cw, t_reb = ev_s("counterweight_bottom"), ev_s("spring_rebound")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_b1, t_b2, t_b3 = ev_s("burst_shot_1"), ev_s("burst_shot_2"), ev_s("burst_shot_3")

    # ── BEAT 1 (0.00–4.08s): C#m Kinetic Pulse + Precision Staccato Cello & Synth-Bass Engine ──
    m.cc_ramp(TR, 11, 0.0, t_rev, 62, 96, 10)
    m.cc_ramp(HN, 11, 0.5, t_rev, 70, 98, 10)
    m.note(CB, 37, 0.0, 2.05, vel=102); m.note(CB, 32, 2.05, t_rev - 2.08, vel=106)
    m.chord(TR, (49, 56, 64), 0.45, t_rev - 0.48, vel=82)
    m.chord(ST, (49, 56, 61), 0.45, t_rev - 0.48, vel=76)
    # Driving 16th-pulse bass & staccato cello motif in C# minor (C#-G#-A-G#-F#-E-D#-G#)
    b1_ce = (37, 44, 45, 44, 42, 40, 39, 44)
    tc, k = 0.25, 0
    while tc < t_rev - 0.05:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.145, vel=102 if k % 4 == 0 else (86 if k % 2 == 0 else 74))
        m.note(SB, 37 if tc < 2.05 else 32, tc, 0.135, vel=90 if k % 2 == 0 else 68)
        tc += 0.1875
        k += 1
    m.note(HN, 56, 0.72, 1.32, vel=90); m.note(HN, 57, 2.08, 1.92, vel=96)
    m.chord(BR, (37, 44), t_s1, 0.48, vel=102)
    m.note(TM, 37, t_s1, 0.72, vel=114); m.note(TK, 39, t_s1, 0.50, vel=112)

    # ── BEAT 2 (4.08–8.20s): Sapphire Cutaway Reveal — Mechanical Arpeggio Climb (C#m -> A -> G#) ──
    m.cc_ramp(TR, 11, t_rev, t_s2, 92, 114, 12)
    m.cc_ramp(HN, 11, t_rev, t_s2, 90, 112, 12)
    for t0, t1, bn, tr_c, hn_n in (
        (t_rev, 6.15, 33, (45, 52, 57, 64), 57),      # A major/add9 dark industrial lift
        (6.15, t_s2, 32, (44, 51, 56, 63), 56),       # G# Phrygian dominant coil tension
    ):
        m.note(CB, bn, t0, t1 - t0 - 0.03, vel=108)
        m.chord(TR, tr_c, t0, t1 - t0 - 0.03, vel=94)
        m.chord(ST, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, vel=86)
        m.note(HN, hn_n, t0, t1 - t0 - 0.04, vel=102)
        t_ce, j = t0, 0
        while t_ce < t1 - 0.04:
            p_ce = bn + (0, 7, 12, 7, 8, 7, 5, 7)[j % 8]
            m.note(CE, p_ce, t_ce, 0.125, vel=106 if j % 4 == 0 else 84)
            m.note(SB, bn + (0 if j % 2 == 0 else 12), t_ce, 0.12, vel=88 if j % 4 == 0 else 70)
            t_ce += 0.15625
            j += 1
    m.chord(BR, (33, 40, 45), t_rev, 0.55, vel=98)
    m.chord(BR, (32, 39, 44), 6.15, 1.92, vel=104)
    for ti, pt, pk, vi in ((t_rev, 37, 41, 110), (5.12, 33, 39, 102), (6.15, 32, 39, 114), (7.20, 32, 41, 108)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(TK, pk, ti, 0.50, vel=min(124, vi + 2))

    # ── BEAT 3 (8.20–12.24s): Slow-Mo Bolt Cam & Heavy Tungsten Counterweight Vertical SLAM ──
    for ch, v0, v1 in ((TR, 104, 125), (BR, 90, 122), (HN, 98, 122)):
        m.cc_ramp(ch, 11, t_s2, t_sil0 - 0.03, v0, v1, 14)
    m.note(CB, 37, t_s2, t_cw - t_s2 - 0.02, vel=114); m.note(CB, 38, t_cw, t_sil0 - t_cw - 0.03, vel=118)
    m.chord(TR, (49, 56, 61, 64), t_s2, t_cw - t_s2 - 0.02, vel=106)
    m.chord(TR, (50, 56, 62, 68), t_cw, t_sil0 - t_cw - 0.03, vel=114)
    m.chord(BR, (37, 44, 49), t_s2, 0.85, vel=110); m.chord(BR, (37, 44, 52), t_sld, 0.90, vel=112)
    m.chord(BR, (38, 44, 50, 56), t_cw, t_sil0 - t_cw - 0.04, vel=120)
    m.note(HN, 61, t_bolt, t_cw - t_bolt, vel=110); m.note(HN, 62, t_cw, t_sil0 - t_cw - 0.04, vel=118)
    tc3, q = t_s2, 0
    while tc3 < t_sil0 - 0.05:
        root = 37 if tc3 < t_cw else 38
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc3, 0.10, vel=min(120, 94 + int((tc3 - t_s2) * 6)))
        m.note(SB, root, tc3, 0.095, vel=94 if q % 2 == 0 else 76)
        tc3 += 0.125; q += 1
    for ti, pt, pk, vi in ((t_s2, 37, 39, 118), (t_sld, 32, 41, 112), (t_cw, 37, 39, 126), (t_reb, 44, 41, 112)):
        m.note(TM, pt, ti, 0.78, vel=vi); m.note(TK, pk, ti, 0.58, vel=min(127, vi))
    # Accelerating timpani/taiko crescendo roll straight into exact 333ms digital silence (f=735)
    tr_t = t_cw + 0.12
    while tr_t < t_sil0 - 0.045:
        u = (tr_t - (t_cw + 0.12)) / max(0.1, t_sil0 - (t_cw + 0.16))
        vr = int(70 + 54 * (u ** 1.15))
        m.note(TM, 37 if int(u * 16) % 2 == 0 else 44, tr_t, 0.11, vel=vr)
        if u > 0.25:
            m.note(TK, 39, tr_t, 0.12, vel=min(124, vr + 2))
        tr_t += 0.19 * (0.36 ** u)

    # ── BEAT 4 (12.58–15.90s): 1,200 RPM Level-Burst Heroic Brass & Rhythmic C#m Stabs ──
    for ch, v0, v1 in ((BR, 96, 122), (HN, 96, 122), (ST, 92, 118)):
        m.cc_ramp(ch, 11, t_sil1, t_b3 + 0.20, v0, v1, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.16
    m.note(CB, 37, t_sil1, dur4, vel=118); m.chord(ST, (49, 56, 61, 64, 68), t_sil1, dur4, vel=110)
    m.chord(CE, (49, 56), t_sil1, dur4, vel=104)
    m.note(HN, 61, t_sil1, t_b2 - t_sil1, vel=114); m.note(HN, 68, t_b2, C.DURATION_S - t_b2 - 0.16, vel=120)
    for idx_b, tb in enumerate((t_b1, t_b2, t_b3)):
        dur_stab = 0.58 if idx_b < 2 else (C.DURATION_S - tb - 0.16)
        m.chord(BR, (37, 44, 49, 56) if idx_b < 2 else (37, 44, 49, 56, 61), tb, dur_stab, vel=118 + idx_b * 3)
        m.note(SB, 37, tb, 0.32, vel=112)
        m.note(TM, 37 if idx_b != 1 else 44, tb, 0.72, vel=120 + idx_b * 2)
        m.note(TK, 39, tb, 0.52, vel=122 + idx_b * 2)
    tb_p, r = t_sil1, 0
    while tb_p < C.DURATION_S - 0.35:
        m.note(SB, 37 + (0 if r % 4 != 3 else 7), tb_p, 0.11, vel=102 if r % 2 == 0 else 82)
        tb_p += 0.14167; r += 1
    for ch in (BR, HN, ST, CB, CE, SB):
        m.cc_ramp(ch, 11, t_b3 + 0.55, C.DURATION_S - 0.10, 114, 16, 10)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + tight modern diffused tail)."""
    rng = np.random.default_rng(202645)
    ir_n = int(1.60 * SR)
    t_ir = np.linspace(0.0, 1.60, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.5, 0.44, 0.18), (15.8, 0.16, 0.42), (22.4, 0.35, 0.22), (29.8, 0.20, 0.34),
        (38.1, 0.28, 0.18), (46.5, 0.18, 0.26), (55.0, 0.20, 0.14), (64.4, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.105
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
            mid_p, raw_p, trim_p = Path(td) / "vector.mid", Path(td) / "vector.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_cyber_engineering_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(trim_p), "wb") as wf:
                wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
                wf.writeframes(np.clip(out * 32767.0, -32768, 32767).astype(np.int16).tobytes())
            subprocess.run(["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "6", str(CACHE_OGG), "-loglevel", "error"], check=True)
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor portable cache ({CACHE_OGG}) found!")
    with tempfile.TemporaryDirectory() as td:
        dec_p = Path(td) / "dec.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(CACHE_OGG), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dec_p), "-loglevel", "error"], check=True)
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
    stereo = _concert_hall_reverb(orch, wet=0.26)

    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    stereo *= np.where(rms > 0.055, (rms / 0.055) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 34.648 Hz C#1 analog sub-foundation + surgical vocal-pocket dip (-3.5 dB, 1.2–3.2 kHz)
    sub_env = 0.24 + 0.44 * np.clip((t - 4.08) / 5.5, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 34.648 * t) * sub_env * 0.022)[:, None]
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=735..755) + 12ms raised-cosine tapers
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.07 * SR)] *= np.linspace(0.0, 1.0, int(0.07 * SR), dtype=np.float32)
    mute[-int(0.40 * SR) :] *= np.linspace(1.0, 0.0, int(0.40 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Bit-exact 0.000000 digital silence guarantee

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(f"[BGM] FluidR3_GM C#m Cyber-Engineering Score (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
