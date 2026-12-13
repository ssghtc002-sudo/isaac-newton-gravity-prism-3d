"""gen_bgm.py — Real FluidSynth High-Tension Aerial Dogfight Strings, Pulsing Synth & Brass Score (<= 335 lines)."""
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

import missile_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_heat_seeking_missile_works.ogg"
SF2_PATH = Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")


def _vlq(val: int) -> bytes:
    v, out = max(0, int(val)), [max(0, int(val)) & 0x7F]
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
        for pr, msg in ((0, bytes([0xC0 | ch, prog & 0x7F])), (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
                        (2, bytes([0xB0 | ch, 10, pan & 0x7F])), (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
                        (4, bytes([0xB0 | ch, 91, 44]))):
            self._add(ch, 0.0, pr, msg)
    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))
    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 84) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)
    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 12) -> None:
        for i in range(steps + 1):
            u = i / max(1, steps)
            self._add(ch, t0 + (t1 - t0) * u, 15, bytes([0xB0 | ch, cc & 0x7F, max(0, min(127, int(round(v0 + (v1 - v0) * u))))]))
    def to_bytes(self) -> bytes:
        t0_ev = b"\x00\xFF\x51\x03" + (500000).to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
        chunks = [b"MTrk" + struct.pack(">I", len(t0_ev)) + t0_ev]
        for ch in sorted(self.tracks):
            buf, prev = bytearray(), 0
            for tick, _, msg in sorted(self.tracks[ch], key=lambda x: (x[0], x[1])):
                buf.extend(_vlq(tick - prev)); buf.extend(msg); prev = tick
            buf.extend(b"\x00\xFF\x2F\x00")
            chunks.append(b"MTrk" + struct.pack(">I", len(buf)) + bytes(buf))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TPQ) + b"".join(chunks)


def _compose_dogfight_midi() -> bytes:
    """34.0s C-minor High-Tension Aerial Dogfight Strings + Pulsing Synth Bass + Brass Score synced to C.EV."""
    m = _MidiScore()
    SB, SP, CE, TR, ST, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (SB, 38, 60, 80, 102),  # Synth Bass 1 (taut tactical pulse)
        (SP, 81, 78, 56, 78),   # Sawtooth Lead/Arp (subdued high-tech IR pulse)
        (CE, 42, 46, 78, 98),   # Cello ostinato
        (TR, 44, 38, 68, 86),   # Tremolo Strings (stratosphere tension)
        (ST, 48, 72, 72, 90),   # String Ensemble (soaring jet glide)
        (HN, 60, 44, 78, 94),   # French Horns
        (BR, 61, 84, 76, 94),   # Brass Section (50-G climax stabs)
        (TM, 47, 50, 90, 118),  # Timpani
        (TK, 116, 74, 88, 116), # Taiko percussion
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_cryo, t_scan, t_lock = ev_s("cryo_cooler_start"), ev_s("seeker_scan_start"), ev_s("wing_shape_lock")
    t_f1, t_rej = ev_s("flare_pop_1"), ev_s("flare_reject_lock")
    t_fin, t_sil0, t_sil1 = ev_s("servo_fins_start"), ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_las, t_blst = ev_s("laser_fuse_ping"), ev_s("tail_blast")

    # ── BEAT 1 (0.00–8.50s): Cryo-Chilled Sapphire Seeker — Icy C-Minor Pulse & Tremolo Strings ──
    m.cc_ramp(TR, 11, 0.0, 8.45, 52, 94, 14)
    m.cc_ramp(SP, 11, 0.0, 8.45, 42, 74, 14)
    for t0, t1, bn, st_c in ((0.0, 4.25, 36, (48, 55, 60, 63)), (4.25, 8.50, 32, (44, 51, 56, 60))):  # Cm -> Ab
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.04, vel=80)
        m.chord(ST, st_c, t0 + 0.15, t1 - t0 - 0.25, vel=74)
    b1_seq = (36, 36, 43, 36, 39, 36, 41, 43)
    tc, k = 0.0, 0
    while tc < 8.40:
        root = b1_seq[k % len(b1_seq)] if tc < 4.25 else (32, 32, 39, 32, 36, 32, 39, 36)[k % 8]
        m.note(SB, root, tc, 0.14, vel=92 if k % 4 == 0 else 72)
        m.note(CE, root + 12, tc, 0.18, vel=86 if k % 4 == 0 else 68)
        if k % 2 == 0:
            m.note(SP, root + 24 + (0, 7, 12, 3)[(k // 2) % 4], tc, 0.10, vel=54)
        tc += 0.20
        k += 1
    for ti, pt, vi in ((0.10, 36, 88), (t_cryo, 32, 102), (ev_s("cryo_frost_chill"), 39, 96)):
        m.note(TM, pt, ti, 0.75, vel=vi)

    # ── BEAT 2 (8.50–15.70s): Diegetic IR Vision & Wing-Shape Lock — Driving 16th Arpeggio & Horns ──
    m.cc_ramp(TR, 11, 8.50, 15.65, 84, 110, 14)
    m.cc_ramp(HN, 11, 8.50, 15.65, 76, 106, 14)
    for t0, t1, bn, hn_p in ((8.50, 11.95, 36, 60), (11.95, 15.70, 34, 62)):  # Cm -> Bb
        dur = t1 - t0 - 0.04
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=94)
        m.chord(ST, (bn + 12, bn + 15, bn + 19, bn + 24), t0, dur, vel=88)
        m.note(HN, hn_p, t0 + 0.10, dur - 0.15, vel=96)
    tc2, q = 8.50, 0
    while tc2 < 15.62:
        bn = 36 if tc2 < 11.95 else 34
        m.note(SB, bn + (0, 0, 7, 12)[q % 4], tc2, 0.11, vel=100 if q % 4 == 0 else 78)
        m.note(CE, bn + 12 + (0, 3, 7, 12)[q % 4], tc2, 0.12, vel=94 if q % 4 == 0 else 76)
        m.note(SP, bn + 24 + (0, 7, 10, 15)[q % 4], tc2, 0.09, vel=64)
        tc2 += 0.1667
        q += 1
    for ti, pt, pk, vi in ((t_scan, 36, 38, 104), (ev_s("ir_vision_enter"), 43, 40, 110), (t_lock, 34, 38, 118)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, pk, ti, 0.55, vel=vi)
    m.chord(BR, (34, 41, 46, 53), t_lock, 1.05, vel=102)

    # ── BEAT 3 (15.70–23.80s): Decoy Flare Salvo & Rejection — Relentless Pursuit Strings & Brass ──
    m.cc_ramp(TR, 11, 15.70, 23.75, 98, 116, 14)
    m.cc_ramp(BR, 11, 15.70, 23.75, 86, 112, 14)
    for t0, t1, bn, br_c in (
        (15.70, 19.90, 41, (41, 48, 53, 56)),   # Fm decoy flare ambush
        (19.90, 23.80, 39, (39, 46, 51, 58)),   # Eb heroic lock-retained surge
    ):
        dur = t1 - t0 - 0.04
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=104)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=98)
        m.chord(BR, br_c, t0, dur, vel=102)
        m.note(HN, bn + 24, t0, dur, vel=104)
    tc3, r = 15.70, 0
    while tc3 < 23.72:
        bn = 41 if tc3 < 19.90 else 39
        m.note(SB, bn + (0, 7, 12, 7)[r % 4], tc3, 0.11, vel=106 if r % 4 == 0 else 84)
        m.note(CE, bn + 12 + (0, 3, 7, 10)[r % 4], tc3, 0.12, vel=102 if r % 4 == 0 else 82)
        if r % 2 == 0:
            m.note(SP, bn + 24 + (0, 7, 12, 15)[(r // 2) % 4], tc3, 0.09, vel=70)
        tc3 += 0.1428
        r += 1
    for ti, pt, pk, vi in ((t_f1, 41, 38, 114), (ev_s("fake_dots_tagged"), 44, 40, 112), (t_rej, 39, 38, 120)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, pk, ti, 0.60, vel=vi)

    # ── BEAT 4A (23.80–28.00s): Fins & Vanes Accelerando Straight Into Exact 300ms Digital Silence ──
    m.cc_ramp(TR, 11, 23.80, t_sil0 - 0.04, 102, 125, 14)
    m.cc_ramp(BR, 11, 23.80, t_sil0 - 0.04, 98, 124, 14)
    for t0, t1, bn, br_c in (
        (23.80, 26.00, 32, (32, 39, 44, 51)),          # Ab drive
        (26.00, t_sil0 - 0.04, 31, (31, 38, 43, 50)),  # G7 dominant tension crunch!
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=112)
        m.chord(BR, br_c, t0, dur, vel=112)
        m.note(HN, bn + 24, t0, dur, vel=110)
    tc4, s = 23.80, 0
    while tc4 < t_sil0 - 0.05:
        bn = 32 if tc4 < 26.00 else 31
        m.note(SB, bn + (0, 7, 12, 7)[s % 4], tc4, 0.09, vel=min(122, 98 + int((tc4 - 23.8) * 5.0)))
        m.note(CE, bn + 12 + (0, 7, 12, 15)[s % 4], tc4, 0.10, vel=min(120, 96 + int((tc4 - 23.8) * 5.0)))
        tc4 += 0.125
        s += 1
    m.note(TM, 32, t_fin, 0.65, vel=114)
    m.note(TK, 38, t_fin, 0.50, vel=114)
    # Accelerating timpani + taiko roll straight into exact 300ms silence at 28.00s!
    tr_t = 26.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 26.10) / max(0.1, t_sil0 - 26.14)
        vr = int(72 + 52 * (u ** 1.15))
        m.note(TM, 31 if int(u * 18) % 2 == 0 else 38, tr_t, 0.11, vel=vr)
        if u > 0.20:
            m.note(TK, 38, tr_t, 0.13, vel=min(125, vr + 2))
        tr_t += 0.20 * (0.34 ** u)

    # ── BEAT 4B (28.30–33.88s): CLIMAX — 50-G Thrust-Vector Brass Roar & Laser Proximity Blast Resolve ──
    m.cc_ramp(BR, 11, t_sil1, 32.80, 122, 118, 10)
    m.cc_ramp(ST, 11, t_sil1, 32.80, 116, 112, 10)
    m.cc_ramp(HN, 11, t_sil1, 32.80, 122, 116, 10)
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, 30.80, 36, (36, 43, 48, 55, 60), 60),  # Thunderous C5 50-G snap turn!
        (30.80, 32.30, 34, (34, 41, 46, 53, 58), 62),   # Bb5 climbing into laser fuse!
        (32.30, 33.80, 36, (36, 43, 48, 55, 67), 67),   # C5 seismic tail detonation & payoff!
    ):
        dur = t1 - t0 - 0.04
        m.chord(BR, br_c, t0, dur, vel=122)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=114)
        m.note(HN, hn_p, t0, dur, vel=122)
    tc5, p = t_sil1, 0
    while tc5 < 32.90:
        bn = 36 if tc5 < 30.80 else (34 if tc5 < 32.30 else 36)
        m.note(SB, bn + (0, 7, 12, 7)[p % 4], tc5, 0.10, vel=118 if p % 4 == 0 else 96)
        m.note(CE, bn + 12 + (0, 7, 12, 7)[p % 4], tc5, 0.11, vel=114 if p % 4 == 0 else 94)
        tc5 += 0.125
        p += 1
    for ti, pt, pk, vi in ((t_sil1, 36, 38, 126), (ev_s("rocket_shriek_peak"), 43, 40, 122),
                           (t_las, 34, 38, 118), (t_blst, 36, 38, 127)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.70, vel=vi)
    for ch in (BR, HN, ST, SB, CE, TR):
        m.cc_ramp(ch, 11, 32.95, C.DURATION_S - 0.08, 116, 12, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + crisp diffused tail)."""
    rng = np.random.default_rng(202606)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.6, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.2, 0.21, 0.14), (68.7, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4000.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.65) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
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
            mid_p, raw_p, trim_p = Path(td) / "missile.mid", Path(td) / "missile.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_dogfight_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.26)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under 50-G climax & detonation
    sub_env = 0.20 + 0.40 * np.clip((t - 15.7) / 8.0, 0.0, 1.0) + 0.45 * np.clip((t - t_sil1) / 1.8, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=1680..1698) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.45 * SR) :] *= np.linspace(1.0, 0.0, int(0.45 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM High-Tension Aerial Strings & Brass Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
