"""gen_bgm.py — Real FluidSynth Heroic Naval Aviation Strings, Horns & Brass Score (<= 340 lines)."""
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

import arrestor_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_fighter_jet_lands_ship.ogg"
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
              (3, bytes([0xB0 | ch, 11, expr & 0x7F])), (4, bytes([0xB0 | ch, 91, 46]))]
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


def _compose_naval_aviation_midi() -> bytes:
    """34.0s F-minor / C-Phrygian Heroic Naval Aviation orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TP, BR, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 50, 78, 100),  # Contrabass deep carrier anchor
        (CE, 42, 74, 80, 102),  # Driving Cello 16th/8th ostinato
        (TR, 44, 38, 64, 86),   # Tremolo strings glideslope tension
        (ST, 48, 68, 72, 92),   # Heroic String Ensemble
        (HN, 60, 44, 84, 104),  # Soaring French Horns (naval hero motif)
        (TP, 56, 80, 72, 92),   # Orchestral Trumpet crisp stabs
        (BR, 61, 78, 76, 94),   # Full Brass Section
        (TM, 47, 46, 90, 118),  # Timpani
        (TK, 116, 76, 84, 112), # Taiko deck impact
        (DR, 0,  64, 72, 96),   # GM Military Snare / Bass Drum / Crash
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_td, t_str, t_hk = ev_s("tire_touchdown_slam"), ev_s("strut_compress_peak"), ev_s("hook_deck_scrape")
    t_thr, t_ab, t_blt = ev_s("throttle_slam_fwd"), ev_s("afterburner_surge"), ev_s("bolter_tension_surge")
    t_w1, t_w2 = ev_s("wire1_pass"), ev_s("wire2_pass")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_spk, t_dive, t_hyd = ev_s("spark_shower_burst"), ev_s("below_deck_dive"), ev_s("hydraulic_piston_groan")
    t_ret, t_stop, t_idle = ev_s("deck_return_cut"), ev_s("jet_dead_stop"), ev_s("engines_to_idle")

    # ── BEAT 1 (0.00–8.00s): 150 mph Approach & Heavy Tire Deck Slam — F-minor Propulsion ──
    m.cc_ramp(TR, 11, 0.0, 7.95, 64, 102, 14)
    m.cc_ramp(HN, 11, 0.2, 7.95, 76, 108, 14)
    for t0, t1, bn, hn_mel in (
        (0.0, 4.00, 41, (53, 60, 65)),  # Fm soaring glide slope
        (4.0, 8.00, 37, (56, 60, 63)),  # DbMaj7 heavy carrier deck weight
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=100)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=84)
        m.chord(ST, (bn + 12, bn + 15, bn + 19), t0, dur, vel=78)
        for idx, hp in enumerate(hn_mel):
            m.note(HN, hp, t0 + 0.30 + idx * 1.15, 1.05, vel=94)
    b1_pat = (41, 48, 49, 48, 44, 46, 43, 48)
    tc, k = 0.20, 0
    while tc < 7.90:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.19, vel=100 if k % 4 == 0 else 80)
        if k % 2 == 0:
            m.note(DR, 38 if k % 4 == 2 else 36, tc, 0.08, vel=82 if k % 4 == 0 else 66)
        tc += 0.22
        k += 1
    for ti, pt, vi in ((t_td, 41, 122), (t_str, 37, 114), (t_hk, 36, 108)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 41, ti, 0.60, vel=vi)
    m.chord(BR, (41, 48, 53), t_td, 1.40, vel=104)

    # ── BEAT 2 (8.00–19.50s): Full-Throttle Afterburner Bolter Surge & Skipping Wire #1 -> 300ms Silence ──
    m.cc_ramp(TR, 11, 8.00, t_sil0 - 0.04, 92, 125, 18)
    m.cc_ramp(BR, 11, 8.00, t_sil0 - 0.04, 86, 124, 18)
    m.cc_ramp(HN, 11, 8.00, t_sil0 - 0.04, 92, 122, 18)
    for t0, t1, bn, br_c, hn_p in (
        (8.00, 12.00, 41, (41, 48, 53, 56), 60),           # Fm full throttle surge
        (12.00, 15.95, 39, (39, 46, 51, 55), 63),          # Eb heroic bolter skyward lift
        (15.95, 17.85, 37, (37, 44, 49, 53), 61),          # Db risky stern-edge Wire #1
        (17.85, t_sil0 - 0.04, 36, (36, 43, 48, 55), 64),  # C7sus4 razor-edge anticipation
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=98)
        m.chord(BR, br_c, t0, dur, vel=106)
        m.note(HN, hn_p, t0, dur, vel=108)
    tc2, q = 8.00, 0
    while tc2 < t_sil0 - 0.05:
        root = 41 if tc2 < 12.00 else (39 if tc2 < 15.95 else (37 if tc2 < 17.85 else 36))
        step = 0.1667 if tc2 < 15.95 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.84, vel=min(122, 92 + int((tc2 - 8.0) * 3.0)))
        if q % 2 == 0:
            m.note(DR, 38 if q % 4 == 2 else 36, tc2, 0.06, vel=min(110, 78 + int((tc2 - 8.0) * 2.5)))
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_thr, 41, 108), (t_ab, 41, 120), (t_blt, 39, 114), (t_w1, 37, 112), (t_w2, 36, 118)):
        m.note(TM, pt, ti, 0.65, vel=vi)
        m.note(TK, 41, ti, 0.45, vel=vi)
    # Accelerating timpani + snare roll straight into exact 300ms digital silence at t_sil0!
    tr_t = t_sil0 - 2.20
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_sil0 - 2.20)) / 2.16
        vr = int(68 + 56 * (u ** 1.15))
        m.note(TM, 36 if int(u * 20) % 2 == 0 else 43, tr_t, 0.11, vel=vr)
        m.note(DR, 38, tr_t, 0.06, vel=min(120, vr))
        if u > 0.30:
            m.note(TK, 41, tr_t, 0.12, vel=min(124, vr + 2))
        tr_t += 0.20 * (0.34 ** u)

    # ── BEAT 3 (19.80–28.80s): CLIMAX — Wire #3 Snag Sparks & Below-Deck Mk 7 Hydraulic Power ──
    m.cc_ramp(BR, 11, t_sil1, 28.70, 122, 114, 14)
    m.cc_ramp(HN, 11, t_sil1, 28.70, 124, 116, 14)
    m.cc_ramp(ST, 11, t_sil1, 28.70, 116, 108, 14)
    m.note(DR, 49, t_sil1, 1.80, vel=112)  # Crash cymbal on Wire #3 catch!
    for t0, t1, bn, br_c, hn_p, tp_p in (
        (t_sil1, 24.00, 41, (41, 48, 53, 60, 65), 65, 72),  # F5 Heroic Wire #3 Snag
        (24.00, 26.40, 37, (37, 44, 49, 56, 61), 61, 68),   # Db5 Below-Deck 18:1 Sheaves
        (26.40, 28.80, 39, (39, 46, 51, 58, 63), 63, 70),   # Eb5 4,000 PSI Hydraulic Brake
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=120)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=122)
        m.note(TP, tp_p, t0, 1.35, vel=106)
    tc3, r = t_sil1, 0
    while tc3 < 28.72:
        root = 41 if tc3 < 24.00 else (37 if tc3 < 26.40 else 39)
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=114 if r % 4 == 0 else 94)
        if r % 2 == 0:
            m.note(DR, 36 if r % 4 == 0 else 38, tc3, 0.07, vel=102 if r % 4 == 0 else 86)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 41, 126), (t_spk, 48, 120), (t_dive, 37, 122), (t_hyd, 39, 124)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 41, ti, 0.65, vel=vi)

    # ── BEAT 4 (28.80–33.88s): 2-Second 320-Foot Dead Stop — Triumphant Carrier Resolve ──
    m.cc_ramp(BR, 11, 28.80, 32.10, 112, 120, 10)
    m.cc_ramp(HN, 11, 28.80, 32.10, 114, 122, 10)
    for t0, t1, bn, st_c, hn_p, tp_p in (
        (28.80, 30.80, 36, (48, 55, 60, 64), 64, 72),  # C major dominant lift
        (30.80, 33.78, 41, (53, 60, 65, 69), 65, 77),  # F major heroic carrier victory!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=114)
        m.chord(ST, st_c, t0, dur, vel=108)
        m.chord(BR, (bn, bn + 7, bn + 12, bn + 16), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=118)
        m.note(TP, tp_p, t0 + 0.04, 1.50, vel=104)
    for ti, pt, vi in ((t_ret, 36, 114), (t_stop, 41, 124), (t_idle, 41, 106)):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, 41, ti, 0.65, vel=vi)
    m.note(DR, 49, t_stop, 2.00, vel=104)
    for ch in (BR, HN, TP, ST, CB, CE):
        m.cc_ramp(ch, 11, 32.15, C.DURATION_S - 0.12, 116, 12, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202617)
    ir_n = int(1.75 * SR)
    t_ir = np.linspace(0.0, 1.75, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.6, 0.16, 0.40), (25.5, 0.34, 0.22), (33.4, 0.20, 0.34),
        (41.8, 0.28, 0.18), (50.6, 0.18, 0.26), (60.1, 0.21, 0.14), (70.8, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3900.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.55) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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

    # Subtle 43.65 Hz F1 analog sub-foundation under afterburner surge & Wire #3 arrest
    sub_env = 0.20 + 0.42 * np.clip((t - 8.0) / 10.0, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 43.654 * t) * sub_env * 0.020)[:, None]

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
        f"[BGM] FluidR3_GM Naval Aviation F-Minor Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
