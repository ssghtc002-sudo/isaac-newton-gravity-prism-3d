"""gen_bgm.py — Desert Percussion, Low Brass & Cello Ostinato Score (`FluidR3_GM.sf2`, <= 290 lines)."""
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

import cardoor_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_can_car_door_stop_bullet.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 74, expr: int = 94) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 44])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 82) -> None:
        for p in pitches:
            self.note(ch, p, t0, dur, vel)

    def cc_ramp(self, ch: int, cc: int, t0: float, t1: float, v0: int, v1: int, steps: int = 10) -> None:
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


def _compose_desert_score_midi() -> bytes:
    """18.0s Gritty Desert Percussion + Low Brass + Driving Cello Ostinato (D Dorian/Minor -> D5 Rock-Solid Payoff)."""
    m = _MidiScore()
    # Channels: Contrabass(43), Cello(42), Pizz(45), Strings(48), Trombone/LowBrass(57),
    # FrenchHorn(60), BrassSection(61), Timpani(47), Taiko/Tom(116), DrumKit(ch9)
    CB, CE, PZ, ST, TB, HN, BR, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 96), (CE, 42, 74, 82, 98), (PZ, 45, 42, 72, 92),
        (ST, 48, 64, 68, 86), (TB, 57, 46, 80, 94), (HN, 60, 78, 76, 92),
        (BR, 61, 64, 82, 96), (TM, 47, 52, 86, 110), (TK, 116, 68, 84, 108),
    ):
        m.setup(ch, prog, pan, vol, ex)
    m._add(DR, 0.0, 1, bytes([0xB0 | DR, 7, 84]))
    m._add(DR, 0.0, 3, bytes([0xB0 | DR, 11, 104]))

    t_hit = C.EV["door_outer_hit"] / C.FPS
    t_cut = C.EV["cutaway_start"] / C.FPS
    t_exit = C.EV["door_inner_exit"] / C.FPS
    t_pan = C.EV["pan_to_engine"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS

    # ── BEAT 1 (0.00..5.10s): Desert Proving Lane Hook — Gritty Cello Ostinato & Dry Percussion ──
    m.cc_ramp(CE, 11, 0.0, 5.05, 84, 108, 10)
    m.cc_ramp(TB, 11, 0.0, 5.05, 76, 104, 10)
    for t0, dur, bn, st_c in (
        (0.0, 2.50, 38, (50, 57, 62, 65)),   # Dm gritty tension
        (2.52, 2.52, 34, (46, 53, 58, 62)),  # Bb5 myth-bust drop
    ):
        m.note(CB, bn, t0, dur, vel=100)
        m.note(TB, bn + 12, t0, dur, vel=92)
        m.chord(ST, st_c, t0, dur, vel=76)

    cello_pat = (50, 50, 53, 50, 57, 55, 53, 52)  # D3 driving desert ostinato
    tp, k = 0.04, 0
    while tp < 5.05:
        step = 0.165
        p = cello_pat[k % len(cello_pat)]
        m.note(CE, p, tp, 0.135, vel=100 if (k % 4) == 0 else 82)
        if k % 2 == 0:
            m.note(PZ, p + 12, tp, 0.12, vel=76)
            m.note(DR, 42 if (k % 4) else 37, tp, 0.08, vel=74)  # Dry desert rim/hat
        if k % 4 == 0:
            m.note(TK, 43, tp, 0.22, vel=96)
        tp += step
        k += 1
    m.note(TM, 38, t_hit, 0.65, vel=112)
    m.note(HN, 62, t_hit + 0.05, 1.25, vel=98)
    m.note(TM, 34, t_cut, 0.65, vel=106)

    # ── BEAT 2 (5.12..12.80s): Hollow Car Door Cutaway & Punch-Through (Propulsive Cello + Low Brass) ──
    for ch, v0, v1 in ((CE, 94, 118), (TB, 88, 114), (HN, 84, 112), (ST, 80, 108)):
        m.cc_ramp(ch, 11, 5.12, 12.78, v0, v1, 14)
    for t0, t1, bn, br_c in (
        (5.12, 7.65, 38, (38, 45, 50, 57)),   # Dm hollow cavity
        (7.67, 10.20, 36, (36, 43, 48, 55)),  # C5 window motor reveal
        (10.22, 12.78, 33, (33, 40, 45, 52)), # A5 exit punch buildup
    ):
        dur = max(0.2, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=108)
        m.chord(TB, br_c[:3], t0, dur, vel=98)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=88)
        tc, j = t0, 0
        while tc < t1 - 0.05:
            p = bn + 12 + (0 if j % 4 in (0, 2) else (3 if j % 4 == 1 else 7))
            m.note(CE, p, tc, 0.125, vel=104 + (8 if j % 4 == 0 else 0))
            if j % 2 == 0:
                m.note(DR, 45 if j % 4 == 0 else 41, tc, 0.10, vel=88)
            if j % 4 == 0:
                m.note(TK, bn + 5, tc, 0.20, vel=104)
            tc += 0.145
            j += 1
    m.note(TM, 38, t_exit, 0.80, vel=118)
    for th, ph, dh, vh in ((5.30, 65, 1.30, 100), (8.20, 64, 1.20, 104), (10.80, 67, 1.35, 110)):
        m.note(HN, ph, th, dh, vel=vh)

    # ── BEAT 3A (12.82..15.42s): Pan to Open V8 Engine Bay -> Riser into EXACT 300ms Digital Silence ──
    end_a = t_sil0 - 0.03
    for ch, v0, v1 in ((BR, 94, 124), (TB, 98, 124), (HN, 96, 122), (CE, 100, 124)):
        m.cc_ramp(ch, 11, 12.82, end_a, v0, v1, 12)
    m.note(CB, 38, 12.82, end_a - 12.84, vel=116)
    m.chord(BR, (38, 45, 50, 57, 62), 12.82, end_a - 12.84, vel=112)
    m.chord(TB, (38, 45, 50), t_pan, end_a - t_pan - 0.02, vel=114)
    tr_t = 13.45
    while tr_t < end_a - 0.04:
        u = (tr_t - 13.45) / max(0.1, (end_a - 0.04) - 13.45)
        vr = int(84 + 40 * (u ** 1.15))
        m.note(TM, 38 if int(u * 14) % 2 == 0 else 45, tr_t, 0.10, vel=vr)
        m.note(TK, 43, tr_t, 0.12, vel=vr)
        tr_t += 0.15 * (0.42 ** u)

    # ── BEAT 3B (15.75..17.92s): Rock-Solid V8 Engine Block Heavy Brass + Timpani Payoff & Decay ──
    rem = max(0.4, (C.DURATION_S - 0.10) - t_res)
    m.note(CB, 38, t_res, rem, vel=120)
    m.chord(BR, (38, 45, 50, 57, 62), t_res, rem, vel=120)  # Massive D5/D-major iron power chord
    m.chord(TB, (38, 45, 50), t_res, rem, vel=118)
    m.chord(ST, (50, 57, 62, 66, 69), t_res, rem, vel=112)
    m.note(HN, 62, t_res, rem, vel=118)
    m.note(TM, 38, t_res, 0.90, vel=126)
    m.note(TK, 38, t_res + 0.02, 0.70, vel=122)
    m.note(TM, 45, t_res + 0.42, 0.55, vel=106)
    for ch in (BR, TB, ST, HN, CB):
        m.cc_ramp(ch, 11, C.DURATION_S - 1.15, C.DURATION_S - 0.08, 116, 10, 12)
    return m.to_bytes()


def _desert_stage_reverb(stereo: np.ndarray, wet: float = 0.22) -> np.ndarray:
    """Tight open-canyon early reflections + controlled warm orchestral glue."""
    rng = np.random.default_rng(202606)
    ir_n = int(1.35 * SR)
    t_ir = np.linspace(0.0, 1.35, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (13.2, 0.40, 0.16), (21.5, 0.18, 0.36), (31.0, 0.30, 0.20),
        (44.2, 0.22, 0.28), (58.0, 0.18, 0.15), (74.5, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.34
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.34
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 3.10) * np.clip((t_ir - 0.022) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache portable .ogg; fallback to cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_desert_score_midi())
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _desert_stage_reverb(orch, wet=0.22)
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.058
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Surgical vocal-pocket dip (-3.4 dB around 1.1..3.3 kHz)
    b_vp, a_vp = butter(2, [1100.0 / (SR * 0.5), 3300.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.4 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (f=927..945) with smooth 14ms cosine tapers outside [s0:s1]
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.014 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.10 * SR)] *= np.linspace(0.0, 1.0, int(0.10 * SR), dtype=np.float32)
    mute[-int(0.32 * SR) :] *= np.linspace(1.0, 0.0, int(0.32 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee exact 0.00000 digital silence across EV window
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM Desert Brass/Cello/Perc (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence pk={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
