"""gen_bgm.py — Real FluidSynth Pulsing Clinical Tension Strings, Pizzicato & Brass Score (<= 330 lines)."""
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

import taser_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_taser_freezes_body.ogg"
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


def _compose_clinical_tension_midi() -> bytes:
    """30.20s E-minor / F# Dorian modern clinical tension strings, pizzicato, marimba & brass swell synced to C.EV."""
    m = _MidiScore()
    CB, PZ, TR, ST, MA, HP, HN, BR, TM = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 98),   # Contrabass clinical sub anchor
        (PZ, 45, 78, 86, 108),  # Crisp Pizzicato Strings ostinato
        (TR, 44, 38, 66, 86),   # Tremolo Strings high-voltage tension
        (ST, 48, 64, 68, 88),   # String Ensemble 1 modern forensic bed
        (MA, 12, 84, 72, 92),   # Marimba surgical clinical pulse
        (HP, 46, 36, 68, 90),   # Orchestral Harp clean lab shimmer
        (HN, 60, 46, 78, 94),   # French Horns tension & NMI swell
        (BR, 61, 80, 74, 92),   # Brass Section climax impact & resolve
        (TM, 47, 52, 86, 112),  # Timpani sharp forensic accents
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_pop, t_zip = ev_s("nitrogen_pop"), ev_s("wire_zip_start")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_arc, t_19, t_xry = ev_s("arc_50kv_strike"), ev_s("pulse_19hz_start"), ev_s("xray_dive")
    t_hrt, t_ext, t_thd, t_cut = ev_s("heart_focus"), ev_s("exterior_pullback"), ev_s("mat_thud"), ev_s("taser_cutoff")

    # ── BEAT 1 (0.00–6.70s): Clinical Trigger & Twin-Dart Launch — Taut Em Pizzicato + Accelerating Tension ──
    m.cc_ramp(TR, 11, 0.0, t_sil0 - 0.04, 54, 118, 14)
    m.cc_ramp(HN, 11, 1.5, t_sil0 - 0.04, 58, 114, 12)
    for t0, t1, bn, tr_c in (
        (0.00, 3.60, 40, (52, 59, 64)),          # Em crisp lab setup
        (3.60, t_sil0 - 0.04, 42, (54, 59, 66)), # F#m/B suspended wire flight crescendo
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=96)
        m.chord(TR, tr_c, t0, dur, vel=86)
        m.note(HN, bn + 19, t0 + 0.20, dur - 0.20, vel=90)
    b1_piz = (52, 59, 64, 59, 55, 59, 62, 59)
    tc, k = 0.06, 0
    while tc < t_sil0 - 0.05:
        step = 0.20 if tc < t_zip else 0.125
        p = b1_piz[k % len(b1_piz)] + (2 if tc >= 3.60 else 0)
        m.note(PZ, p, tc, step * 0.72, vel=106 if k % 4 == 0 else 84)
        if k % 2 == 0:
            m.note(MA, p + 12, tc, 0.12, vel=78)
        tc += step
        k += 1
    for ti, pt, vi in ((0.20, 40, 92), (t_pop, 40, 116), (t_zip, 47, 106)):
        m.note(TM, pt, ti, 0.70, vel=vi)
    # Crisp accelerating snare-like timpani lead right into the 300ms exact silence at 6.70s!
    tr_t = 5.45
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 5.45) / max(0.1, t_sil0 - 5.49)
        m.note(TM, 40 if int(u * 14) % 2 == 0 else 47, tr_t, 0.10, vel=int(64 + 54 * u))
        tr_t += 0.19 * (0.38 ** u)

    # ── BEAT 2 (7.00–15.40s): CLIMAX — 50,000V Contact Arc & 1,200V @ 19Hz Brass + Strings Surge ──
    m.cc_ramp(BR, 11, t_sil1, 15.35, 116, 112, 12)
    m.cc_ramp(HN, 11, t_sil1, 15.35, 118, 112, 12)
    m.cc_ramp(ST, 11, t_sil1, 15.35, 108, 106, 12)
    for t0, t1, bn, br_c, st_c in (
        (t_sil1, 10.65, 40, (40, 47, 52, 59, 64), (52, 59, 64, 67)), # Em high-voltage 50kV surge
        (10.65, 13.10, 36, (36, 43, 48, 55, 60), (48, 55, 60, 64)),  # Cmaj7 voltage drop 1,200V
        (13.10, 15.40, 38, (38, 45, 50, 57, 62), (50, 57, 62, 66)),  # Dsus/D 19Hz lock drive
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=116)
        m.chord(BR, br_c, t0, dur, vel=112)
        m.chord(ST, st_c, t0, dur, vel=106)
        m.note(HN, bn + 24, t0, dur, vel=114)
    tc2, r = t_sil1, 0
    while tc2 < 15.32:
        root = 52 if tc2 < 10.65 else (48 if tc2 < 13.10 else 50)
        m.note(PZ, root + (0, 7, 12, 7)[r % 4], tc2, 0.13, vel=110 if r % 4 == 0 else 88)
        m.note(MA, root + 12 + (0, 3, 7, 3)[r % 4], tc2, 0.10, vel=82)
        tc2 += 0.15
        r += 1
    for ti, pt, vi in ((t_sil1, 40, 124), (t_arc, 47, 118), (10.68, 36, 110), (t_19, 38, 114)):
        m.note(TM, pt, ti, 0.85, vel=vi)

    # ── BEAT 3 (15.40–23.36s): X-Ray NMI Muscle Lock -> Calm Steady Heartbeat Contrast ──
    m.cc_ramp(BR, 11, 15.40, t_hrt, 102, 42, 10)  # Brass recedes gently for intimate heart focus
    m.cc_ramp(ST, 11, 15.40, 23.30, 104, 96, 12)
    m.cc_ramp(HP, 11, t_hrt, 23.30, 78, 106, 10)
    for t0, t1, bn, st_c, hn_p in (
        (15.40, t_hrt, 40, (52, 59, 64, 67), 64),     # Em tense X-ray nerve hijack
        (t_hrt, 23.36, 43, (55, 59, 62, 67), 62),     # Gmaj warm steady calm healthy heart!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=102 if t0 < t_hrt else 88)
        m.chord(ST, st_c, t0, dur, vel=100)
        m.note(HN, hn_p, t0, dur, vel=100 if t0 < t_hrt else 86)
        if t0 < t_hrt:
            m.chord(TR, (52, 59, 64), t0, dur, vel=92)
    # Rapid clinical pizzicato during nerve hijack -> calm 72 BPM harp shimmer during healthy heart!
    tc3, q = 15.40, 0
    while tc3 < t_hrt - 0.08:
        m.note(PZ, 52 + (0, 3, 7, 12)[q % 4], tc3, 0.13, vel=100 if q % 4 == 0 else 82)
        tc3 += 0.16
        q += 1
    hp_t, hq = t_hrt, 0
    hp_notes = (55, 59, 62, 67, 71, 67, 62, 59)
    while hp_t < 23.25:
        m.note(HP, hp_notes[hq % len(hp_notes)], hp_t, 0.42, vel=84)
        hp_t += 0.2083  # Locked neatly to 72 BPM (0.8333s / 4)
        hq += 1
    m.note(TM, 40, t_xry, 0.75, vel=108)

    # ── BEAT 4 (23.36–30.08s): Comedic Stiff Statue Tip-Over, Mat Thud & Crisp 5-Second Unlock Resolve ──
    m.cc_ramp(BR, 11, t_ext, 29.00, 74, 108, 12)
    m.cc_ramp(HN, 11, t_ext, 29.00, 88, 112, 12)
    for t0, t1, bn, st_c, br_c in (
        (t_ext, t_cut, 36, (48, 55, 60, 64), (36, 43, 48)), # C5 stiff plank fall anticipation & comedic thud
        (t_cut, 29.95, 40, (52, 59, 64, 71), (40, 47, 52)), # Em9 clean clinical payoff & muscle unlock!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=102)
        m.chord(ST, st_c, t0, dur, vel=100)
        m.chord(BR, br_c, t0, dur, vel=98)
        m.note(HN, bn + 24, t0, dur, vel=102)
    tc4, s = t_ext, 0
    while tc4 < 29.55:
        root = 48 if tc4 < t_cut else 52
        m.note(PZ, root + (0, 7, 12, 7)[s % 4], tc4, 0.20, vel=94 if s % 4 == 0 else 76)
        if tc4 >= t_cut:
            m.note(HP, root + 12 + (0, 7, 11, 12)[s % 4], tc4, 0.48, vel=82)
        tc4 += 0.22
        s += 1
    for ti, pt, vi in ((t_ext, 36, 98), (t_thd, 36, 122), (t_cut, 40, 110)):
        m.note(TM, pt, ti, 0.85, vel=vi)
    for ch in (BR, HN, ST, CB, PZ, HP, MA):
        m.cc_ramp(ch, 11, 28.60, C.DURATION_S - 0.12, 108, 12, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Crisp clinical studio-hall IR convolution (tight early reflections + smooth diffused tail)."""
    rng = np.random.default_rng(202610)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.5, 0.44, 0.18), (16.2, 0.16, 0.40), (23.4, 0.34, 0.22), (31.0, 0.20, 0.34),
        (39.2, 0.26, 0.18), (47.8, 0.18, 0.25), (56.5, 0.19, 0.14), (66.0, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "taser.mid", Path(td) / "taser.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_clinical_tension_midi())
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

    # Gentle 2.2:1 orchestral bus glue
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.2 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 41.20 Hz E1 sub-foundation under climax 50kV & NMI beats
    sub_env = 0.18 + 0.42 * np.clip((t - t_sil1) / 2.0, 0.0, 1.0) * np.clip((21.5 - t) / 2.5, 0.25, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.018)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=402..420) with 12ms raised-cosine tapers outside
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
        f"[BGM] FluidR3_GM Clinical Tension Strings & Pizzicato Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
