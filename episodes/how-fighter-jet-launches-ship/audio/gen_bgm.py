"""gen_bgm.py — Real FluidSynth Heroic Naval Aviation Brass, Driving Strings & Taiko Score (<= 335 lines)."""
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

import catapult_contract as C  # noqa: E402

SR, TPQ, BPM = 48000, 480, 132.0
TICKS_PER_SEC = TPQ * (BPM / 60.0)  # 1056 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_fighter_jet_launches_ship.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (132 BPM naval-aviation tempo)."""

    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * TICKS_PER_SEC))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 76, expr: int = 98) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 46])),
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
        us_per_beat = int(round(60_000_000.0 / BPM))
        t0_ev = b"\x00\xFF\x51\x03" + us_per_beat.to_bytes(3, "big") + b"\x00\xFF\x2F\x00"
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


def _compose_naval_aviation_midi() -> bytes:
    """34.0s High-Octane E-Minor / D-Dorian -> E-Major Naval Aviation Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TP, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 80, 100),  # Contrabass
        (CE, 42, 76, 80, 102),  # Driving cello ostinato
        (TR, 44, 38, 62, 84),   # Tremolo strings
        (ST, 48, 70, 68, 88),   # String ensemble
        (HN, 60, 44, 82, 98),   # Soaring French horns
        (TP, 56, 80, 72, 90),   # Heroic solo trumpet fanfare
        (BR, 61, 64, 76, 94),   # Brass section
        (TM, 47, 48, 92, 118),  # Timpani
        (TK, 116, 76, 88, 116), # Naval Taiko
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_lck, t_pin, t_jbd = ev_s("shuttle_lock"), ev_s("holdback_pin"), ev_s("jbd_locked")
    t_ab, t_stm, t_spk = ev_s("afterburner_ignite"), ev_s("steam_valve_open"), ev_s("pressure_spike")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_pst, t_emg, t_bls = ev_s("piston_rocket"), ev_s("deck_emerge"), ev_s("catapult_blast")
    t_wbr, t_lif = ev_s("water_brake_hit"), ev_s("jet_liftoff")

    # ── BEAT 1 (0.00–9.75s): Carrier Deck Lock-In — Crisp E-Minor Ostinato & Naval Horns ──
    m.cc_ramp(HN, 11, 0.2, 9.65, 68, 106, 14)
    m.cc_ramp(TR, 11, 0.0, 9.65, 56, 94, 14)
    for t0, t1, bn, hn_mel in (
        (0.00, 3.65, 40, ((0.30, 52, 1.50), (1.90, 59, 1.55))),       # Em carrier roll
        (3.65, 6.35, 36, ((3.85, 55, 1.10), (5.05, 57, 1.15))),       # Cmaj7 holdback pin
        (6.35, 9.75, 38, ((6.55, 57, 1.40), (8.05, 62, 1.50))),       # Dsus4 JBD rise
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=100)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=80)
        for ht0, hp, hdur in hn_mel:
            m.note(HN, hp, ht0, hdur, vel=94)
    b1_pat = (40, 47, 52, 47, 43, 47, 50, 47)
    tc, k = 0.0, 0
    while tc < 9.68:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=102 if k % 4 == 0 else 80)
        tc += 0.2273  # 132 BPM eighth notes
        k += 1
    for ti, pt, pk, vi in ((0.45, 40, 40, 94), (t_lck, 40, 38, 116), (t_pin, 36, 40, 114), (t_jbd, 38, 38, 118)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(TK, pk, ti, 0.55, vel=vi)
    m.chord(BR, (40, 47, 52), t_lck, 1.20, vel=96)

    # ── BEAT 2 (9.75–19.30s): Full Afterburner -> Below-Deck Steam Pressure Surge -> 300ms Silence ──
    m.cc_ramp(TR, 11, 9.75, t_sil0 - 0.04, 88, 125, 18)
    m.cc_ramp(BR, 11, 9.75, t_sil0 - 0.04, 84, 124, 18)
    m.cc_ramp(HN, 11, 9.75, t_sil0 - 0.04, 92, 122, 18)
    for t0, t1, bn, br_c in (
        (9.75, 13.05, 40, (40, 47, 52, 55)),          # Em afterburner deck shake
        (13.05, 16.50, 36, (36, 43, 48, 55)),         # C5 below-deck steam cylinders
        (16.50, 17.85, 38, (38, 45, 50, 57)),         # D5 pressure climb
        (17.85, t_sil0 - 0.04, 35, (35, 42, 47, 54)), # B7sus4 hair-trigger holdback tension!
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=100)
        m.chord(BR, br_c, t0, dur, vel=106)
        m.note(HN, bn + 24, t0, dur, vel=108)
    tc2, q = 9.75, 0
    while tc2 < t_sil0 - 0.05:
        root = 40 if tc2 < 13.05 else (36 if tc2 < 16.50 else (38 if tc2 < 17.85 else 35))
        step = 0.1515 if tc2 < 16.50 else 0.1136  # 132 BPM triplets -> blazing 16th-note pulse
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.84, vel=min(122, 90 + int((tc2 - 9.75) * 3.8)))
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_ab, 40, 118), (t_stm, 36, 114), (t_spk, 35, 120)):
        m.note(TM, pt, ti, 0.72, vel=vi)
        m.note(TK, 38, ti, 0.52, vel=vi)
    # Accelerating timpani + naval taiko roll straight into the exact 300ms digital silence at 19.30s!
    tr_t = 17.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 17.10) / max(0.1, t_sil0 - 17.14)
        vr = int(70 + 55 * (u ** 1.15))
        m.note(TM, 40 if int(u * 20) % 2 == 0 else 47, tr_t, 0.11, vel=vr)
        if u > 0.22:
            m.note(TK, 38, tr_t, 0.13, vel=min(125, vr + 3))
        tr_t += 0.20 * (0.34 ** u)

    # ── BEAT 3 (19.60–30.17s): CLIMAX — Holdback Pop, Twin Pistons & 0->165 mph Naval Fanfare! ──
    m.cc_ramp(BR, 11, t_sil1, 30.10, 122, 118, 12)
    m.cc_ramp(HN, 11, t_sil1, 30.10, 124, 120, 12)
    m.cc_ramp(TP, 11, t_sil1, 30.10, 114, 122, 12)
    m.cc_ramp(ST, 11, t_sil1, 30.10, 114, 112, 12)
    for t0, t1, bn, br_c, tp_notes in (
        (t_sil1, 23.20, 40, (40, 47, 52, 59, 64), ((t_sil1, 64, 1.35), (21.15, 67, 0.85), (22.05, 69, 1.05))),
        (23.20, 26.80, 36, (36, 43, 48, 55, 60), ((23.25, 71, 1.45), (24.80, 69, 0.85), (25.70, 67, 1.00))),
        (26.80, 30.17, 38, (38, 45, 50, 57, 62), ((26.85, 69, 1.40), (28.35, 71, 0.85), (29.25, 74, 0.88))),
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=122)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 28), t0, dur, vel=112)
        m.note(HN, bn + 24, t0, dur, vel=120)
        for tt0, tp_p, tdur in tp_notes:
            m.note(TP, tp_p, tt0, tdur, vel=112)
    tc3, r = t_sil1, 0
    while tc3 < 30.10:
        root = 40 if tc3 < 23.20 else (36 if tc3 < 26.80 else 38)
        m.note(CE, root + (0, 7, 12, 19)[r % 4], tc3, 0.13, vel=116 if r % 4 == 0 else 94)
        tc3 += 0.1515
        r += 1
    for ti, pt, pk, vi in (
        (t_sil1, 40, 38, 127), (t_pst, 47, 40, 120), (t_emg, 36, 38, 124),
        (t_bls, 38, 40, 122), (28.35, 45, 38, 118),
    ):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, pk, ti, 0.68, vel=vi)

    # ── BEAT 4 (30.17–33.90s): Bow Water-Brake Arrest -> Triumphant E-Major Skyward Leap! ──
    for t0, t1, bn, br_c, st_c, tp_p in (
        (30.17, 31.85, 45, (45, 52, 57, 61, 64), (57, 61, 64, 69), 73), # A major water-brake surge
        (31.85, 33.85, 40, (40, 47, 52, 56, 64), (52, 56, 59, 64), 76), # E major soaring skyward!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=116)
        m.chord(BR, br_c, t0, dur, vel=116)
        m.chord(ST, st_c, t0, dur, vel=114)
        m.note(HN, bn + 24, t0, dur, vel=118)
        m.note(TP, tp_p, t0 + 0.05, dur - 0.08, vel=118)
    for ti, pt, pk, vi in ((t_wbr, 45, 40, 122), (t_lif, 40, 38, 126)):
        m.note(TM, pt, ti, 1.00, vel=vi)
        m.note(TK, pk, ti, 0.72, vel=vi)
    for ch in (BR, HN, TP, ST, CB, CE):
        m.cc_ramp(ch, 11, 32.75, C.DURATION_S - 0.10, 118, 16, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202616)
    ir_n = int(1.65 * SR)
    t_ir = np.linspace(0.0, 1.65, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.6, 0.17, 0.40), (24.5, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.2, 0.28, 0.18), (49.1, 0.18, 0.26), (58.4, 0.21, 0.14), (68.9, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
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
            mid_p, raw_p, trim_p = Path(td) / "jet.mid", Path(td) / "jet.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_naval_aviation_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.27)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 41.20 Hz E1 analog sub-foundation under afterburner & catapult launch
    sub_env = 0.20 + 0.45 * np.clip((t - 9.75) / 9.0, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=1158..1176) with 12ms cosine tapers outside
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
        f"[BGM] FluidR3_GM Naval Aviation Brass & Taiko Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
