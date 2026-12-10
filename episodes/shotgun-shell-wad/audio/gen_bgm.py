"""gen_bgm.py — Real FluidSynth G-Minor Cinematic Percussion & Brass-Strings Orchestral Score (<= 315 lines)."""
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

import shotgun_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_shotgun.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 96) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 48])),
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


def _compose_shotgun_gminor_midi() -> bytes:
    """16.0s driving G-minor cinematic percussion & brass-strings orchestral score synced to C.EV."""
    m = _MidiScore()
    # Contrabass, Cello, Staccato Strings, Tremolo Strings, French Horns, Low Brass, Timpani, Taiko, Sub-Brass
    CB, CE, ST, TR, HN, BR, TM, TK, TB = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 80, 98), (CE, 42, 76, 78, 98), (ST, 48, 38, 68, 86),
        (TR, 44, 86, 60, 78), (HN, 60, 44, 76, 90), (BR, 61, 80, 70, 86),
        (TM, 47, 50, 86, 114), (TK, 116, 74, 86, 112), (TB, 58, 64, 62, 82),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_pin, t_pow = ev_s("pin_strike"), ev_s("powder_ignite")
    t_wad, t_mid = ev_s("wad_compress"), ev_s("barrel_mid")
    t_muz, t_pet = ev_s("muzzle_exit"), ev_s("petals_peel")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_spr, t_tum = ev_s("pellet_spread"), ev_s("wad_tumble")

    # ── BEAT 1 (0.00–4.00s): Golden Autumn G-Minor Pulse -> Breech Strike & Ignition ──
    m.cc_ramp(HN, 11, 0.2, t_pow, 68, 104, 12); m.cc_ramp(TR, 11, 0.0, t_pow, 58, 94, 10)
    m.note(CB, 31, 0.00, 2.42, 100); m.note(CB, 38, 2.45, 1.50, 108); m.note(TB, 31, 0.05, 2.35, 76)
    m.chord(TR, (55, 62, 67), 0.35, 3.60, 78)
    b1_ce = (43, 50, 51, 50, 48, 46, 45, 50)
    tc, k = 0.20, 0
    while tc < 3.96:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.16, 102 if k % 4 == 0 else (84 if k % 2 == 0 else 72))
        if k % 2 == 0:
            m.chord(ST, (55, 62) if tc < t_pin else (57, 62), tc, 0.13, 86 if k % 4 == 0 else 70)
        tc += 0.20; k += 1
    m.note(HN, 62, 0.45, 1.90, 88); m.note(HN, 63, t_pin, 1.45, 98); m.note(BR, 43, t_pow, 0.72, 104)
    for ti, pt, pk, vi in ((t_pin, 38, 40, 100), (t_pow, 31, 38, 118)):
        m.note(TM, pt, ti, 0.75, vi); m.note(TK, pk, ti, 0.55, min(124, vi + 2))

    # ── BEAT 2 (4.00–8.00s): Smoothbore Barrel Drive (Eb -> D7) ──
    m.cc_ramp(ST, 11, 4.00, 8.00, 86, 112, 12); m.cc_ramp(HN, 11, 4.00, 8.00, 92, 114, 12)
    for t0, t1, bn, st_c, hn_n in ((4.00, 6.00, 39, (51, 58, 63), 63), (6.00, 8.00, 38, (50, 57, 62), 66)):
        m.note(CB, bn, t0, t1 - t0 - 0.03, 110); m.note(TB, bn, t0, t1 - t0 - 0.03, 88)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, t1 - t0 - 0.03, 92); m.note(HN, hn_n, t0, t1 - t0 - 0.05, 104)
        t_p, j = t0, 0
        while t_p < t1 - 0.04:
            m.note(CE, bn + (0 if j % 4 == 0 else (7 if j % 4 in (1, 3) else 12)), t_p, 0.125, 106 if j % 4 == 0 else 82)
            if j % 2 == 0:
                m.chord(ST, st_c, t_p, 0.11, 94 if j % 4 == 0 else 76)
            t_p += 0.1667; j += 1
    m.chord(BR, (39, 46, 51), t_wad, 1.35, 104); m.chord(BR, (38, 45, 50), t_mid, 1.45, 108)
    for ti, pt, pk, vi in ((t_wad, 39, 38, 116), (5.33, 38, 40, 102), (t_mid, 38, 38, 114), (7.33, 38, 40, 106)):
        m.note(TM, pt, ti, 0.70, vi); m.note(TK, pk, ti, 0.50, min(124, vi + 2))

    # ── BEAT 3 (8.00–12.25s): Muzzle Uncork & 4-Petal Parachute Climb into 333ms Silence ──
    for ch, v0, v1 in ((TR, 98, 124), (BR, 92, 120), (HN, 98, 122)):
        m.cc_ramp(ch, 11, 8.00, t_sil0 - 0.03, v0, v1, 14)
    d3b = t_sil0 - 10.14
    m.note(CB, 31, 8.00, 2.10, 114); m.note(TB, 31, 8.00, 2.10, 96)
    m.note(CB, 32, 10.10, d3b, 118); m.note(TB, 32, 10.10, d3b, 100)
    m.chord(TR, (55, 62, 67, 70), 8.00, 2.10, 104); m.chord(TR, (56, 62, 68, 74), 10.10, d3b, 114)
    m.chord(BR, (31, 43, 50, 55), t_muz, 1.40, 118); m.chord(BR, (32, 44, 50, 56), 10.10, d3b, 116)
    m.note(HN, 67, t_muz, 1.45, 112); m.note(HN, 68, 10.10, d3b, 118)
    tc3, q = 8.00, 0
    while tc3 < t_sil0 - 0.05:
        root = 43 if tc3 < 10.10 else 44
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc3, 0.095, min(120, 94 + int((tc3 - 8.0) * 6)))
        if q % 2 == 0:
            m.chord(ST, (root + 12, root + 19), tc3, 0.09, min(116, 86 + int((tc3 - 8.0) * 7)))
        tc3 += 0.125; q += 1
    for ti, pt, pk, vi in ((t_muz, 31, 38, 124), (t_pet, 38, 40, 118)):
        m.note(TM, pt, ti, 0.85, vi); m.note(TK, pk, ti, 0.60, vi)
    tr_t = 10.20
    while tr_t < t_sil0 - 0.05:
        u = (tr_t - 10.20) / max(0.1, t_sil0 - 10.25)
        vr = int(68 + 56 * (u ** 1.18))
        m.note(TM, 31 if int(u * 18) % 2 == 0 else 38, tr_t, 0.11, vr)
        if u > 0.28:
            m.note(TK, 38, tr_t, 0.13, min(124, vr + 2))
        tr_t += 0.205 * (0.38 ** u)

    # ── BEAT 4 (12.583–15.88s): Heroic 9-Pellet Wall-of-Lead G-Minor Brass & Strings Finale ──
    for ch, v0, v1 in ((BR, 96, 122), (HN, 96, 122), (ST, 92, 116)):
        m.cc_ramp(ch, 11, t_sil1, t_tum + 0.5, v0, v1, 10)
    dur4 = C.DURATION_S - t_sil1 - 0.18
    m.note(CB, 31, t_sil1, dur4, 118); m.note(TB, 31, t_sil1, dur4, 100)
    m.chord(BR, (31, 43, 50, 55), t_sil1, dur4, 118); m.chord(ST, (55, 62, 67, 70, 74), t_sil1, dur4, 112)
    m.chord(CE, (43, 50), t_sil1, dur4, 104)
    m.note(HN, 67, t_sil1, t_tum - t_sil1 + 0.15, 116)
    m.note(HN, 74, t_tum + 0.15, C.DURATION_S - (t_tum + 0.15) - 0.18, 120)
    for ti, pt, pk, vi in ((t_sil1, 31, 38, 122), (t_spr, 38, 40, 116), (t_tum, 31, 38, 114), (14.40, 31, 38, 118)):
        m.note(TM, pt, ti, 0.85, vi); m.note(TK, pk, ti, 0.62, vi)
    for ch in (BR, HN, ST, CB, CE, TB):
        m.cc_ramp(ch, 11, 14.55, C.DURATION_S - 0.12, 114, 16, 10)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(202612)
    ir_n = int(1.70 * SR)
    t_ir = np.linspace(0.0, 1.70, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (11.4, 0.44, 0.18), (18.0, 0.16, 0.42), (25.2, 0.34, 0.21), (32.6, 0.20, 0.34),
        (41.0, 0.28, 0.17), (49.5, 0.18, 0.26), (58.8, 0.21, 0.14), (68.4, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4100.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.60) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "shotgun.mid", Path(td) / "shotgun.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_shotgun_gminor_midi())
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
                ["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "6", str(CACHE_OGG), "-loglevel", "error"],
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

    # Gentle 2.3:1 orchestral bus glue so Beats 1-3 drive tightly while Beat 4 blooms cleanly
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    gr = np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)
    stereo *= gr[:, None]

    # Subtle 49.00 Hz G1 analog sub-foundation under barrel drive & 9-pellet finale
    sub_env = 0.24 + 0.44 * np.clip((t - 3.25) / 5.5, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 1.2, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 48.999 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2-3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 333ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=735..755) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.42 * SR) :] *= np.linspace(1.0, 0.0, int(0.42 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.000000 digital silence

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM] FluidR3_GM G-Minor Orchestral Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
