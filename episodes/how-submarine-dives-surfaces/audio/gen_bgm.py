"""gen_bgm.py — Real FluidSynth Deep Oceanic Strings, Horns & Heroic Surface Breach Score (<= 335 lines)."""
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

import sub_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_submarine_dives_surfaces.ogg"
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
            (4, bytes([0xB0 | ch, 91, 58])),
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


def _compose_submarine_ocean_midi() -> bytes:
    """33.0s D-minor -> D-major Deep Oceanic Strings, Horns & Heroic Surface Breach Score synced to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TB, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 82, 102),  # Contrabass deep ocean swell
        (CE, 42, 74, 80, 96),   # Cello mechanical ballast ostinato
        (TR, 44, 42, 60, 82),   # Tremolo strings abyssal tension
        (ST, 48, 66, 72, 92),   # Wide oceanic string ensemble
        (HN, 60, 44, 82, 98),   # Noble maritime French horns
        (TB, 58, 60, 76, 94),   # Tuba deep hull pressure
        (BR, 61, 80, 78, 96),   # Heroic breach brass section
        (TM, 47, 48, 86, 114),  # Deep concert Timpani
        (TK, 116, 76, 82, 110), # Taiko breach impacts
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_vent, t_erupt, t_flood = ev_s("top_vents_open"), ev_s("air_eruption"), ev_s("seawater_flood")
    t_sub, t_planes = ev_s("submerge_slip"), ev_s("diving_planes_tilt")
    t_slam = ev_s("top_vents_slam")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_surge, t_breach, t_splash = ev_s("buoyant_surge"), ev_s("surface_breach"), ev_s("breach_splashdown")

    # ── BEAT 1 (0.00–7.20s): Sunlit Open Ocean Buoyancy — Wide D-minor/F-major Maritime Strings & Horns ──
    m.cc_ramp(ST, 11, 0.0, 7.15, 68, 96, 14)
    m.cc_ramp(HN, 11, 0.2, 7.15, 66, 98, 14)
    for t0, t1, bn, st_c, hn_p in (
        (0.00, 3.60, 38, (50, 57, 62, 65), 57),  # Dm open sunlit ocean
        (3.60, 7.20, 41, (53, 57, 60, 65), 60),  # Fmaj buoyant air lift
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=92)
        m.chord(ST, st_c, t0, dur, vel=86)
        m.note(HN, hn_p, t0 + 0.30, dur - 0.35, vel=90)
    b1_pat = (38, 45, 50, 45, 41, 48, 53, 48)
    tc, k = 0.25, 0
    while tc < 7.12:
        m.note(CE, b1_pat[k % len(b1_pat)], tc, 0.24, vel=86 if k % 4 == 0 else 70)
        tc += 0.25
        k += 1
    m.note(TM, 38, 0.20, 0.85, vel=88)

    # ── BEAT 2 (7.20–16.80s): Top Vents Open, Foamy Air Erupts, Seawater Floods — Driving Pulse ──
    m.cc_ramp(TR, 11, 7.20, 16.75, 58, 102, 16)
    m.cc_ramp(HN, 11, 7.20, 16.75, 78, 108, 16)
    for t0, t1, bn, hn_p in (
        (7.20, 10.60, 38, 57),   # Dm hydraulic vents opening
        (10.60, 13.20, 34, 58),  # Bb air eruption surge
        (13.20, 16.80, 31, 55),  # Gm heavy seawater flooding in
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=104)
        m.note(TB, bn, t0, dur, vel=96)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=86)
        m.note(HN, hn_p, t0 + 0.12, dur - 0.16, vel=98)
    tc2, q = 7.20, 0
    while tc2 < 16.72:
        root = 38 if tc2 < 10.60 else (34 if tc2 < 13.20 else 31)
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, 0.16, vel=98 if q % 4 == 0 else 78)
        tc2 += 0.1875
        q += 1
    for ti, pt, vi in ((t_vent, 38, 104), (t_erupt, 34, 110), (t_flood, 31, 112)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(TK, 38, ti, 0.65, vel=vi - 4)

    # ── BEAT 3 + BEAT 4A (16.80–27.25s): Submergence Into Dark Abyss -> Vent Slam -> 300ms Silence ──
    m.cc_ramp(TR, 11, 16.80, t_sil0 - 0.04, 84, 125, 18)
    m.cc_ramp(BR, 11, 20.60, t_sil0 - 0.04, 72, 124, 14)
    for t0, t1, bn, br_c, hn_p in (
        (16.80, 20.66, 33, (33, 40, 45, 52), 52),          # Am slipping beneath the waves
        (20.66, 24.72, 34, (34, 41, 46, 53), 50),          # Bbm diving into the dark ocean
        (24.72, t_sil0 - 0.04, 33, (33, 40, 45, 49), 57),  # A7 dominant suspension before blow
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=112)
        m.note(TB, bn, t0, dur, vel=108)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=100)
        m.chord(BR, br_c, t0, dur, vel=102)
        m.note(HN, hn_p, t0, dur, vel=104)
    tc3, r0 = 16.80, 0
    while tc3 < t_sil0 - 0.06:
        root = 33 if tc3 < 20.66 else (34 if tc3 < 24.72 else 33)
        step = 0.25 if tc3 < 24.72 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[r0 % 4], tc3, step * 0.82, vel=min(122, 86 + int((tc3 - 16.8) * 3.5)))
        tc3 += step
        r0 += 1
    for ti, pt, vi in ((t_sub, 33, 108), (t_planes, 34, 112), (t_slam, 33, 120)):
        m.note(TM, pt, ti, 0.85, vel=vi)
        m.note(TK, 38, ti, 0.60, vel=vi)
    tr_t = t_slam + 0.12
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_slam + 0.12)) / max(0.1, t_sil0 - (t_slam + 0.16))
        vr = int(74 + 52 * (u ** 1.15))
        m.note(TM, 38 if int(u * 14) % 2 == 0 else 45, tr_t, 0.11, vel=vr)
        if u > 0.30:
            m.note(TK, 38, tr_t, 0.12, vel=min(125, vr + 2))
        tr_t += 0.20 * (0.38 ** u)

    # ── BEAT 4B (27.55–32.90s): CLIMAX 4,500 PSI Air Blow & Majestic D-Major Surface Breach Swell ──
    m.cc_ramp(BR, 11, t_sil1, 32.30, 124, 116, 14)
    m.cc_ramp(HN, 11, t_sil1, 32.30, 124, 118, 14)
    m.cc_ramp(ST, 11, t_sil1, 32.30, 118, 112, 14)
    for t0, t1, bn, br_c, st_c, hn_p in (
        (t_sil1, t_breach, 38, (38, 45, 50, 57, 62), (50, 57, 62, 66, 74), 62),        # Triumphant D5 air-blow rocket climb
        (t_breach, C.DURATION_S - 0.14, 38, (38, 45, 50, 54, 62, 66), (50, 57, 62, 66, 74), 66),  # Glorious D-major sunlit ocean breach!
    ):
        dur = max(0.3, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=124)
        m.note(TB, bn, t0, dur, vel=120)
        m.chord(BR, br_c, t0, dur, vel=122)
        m.chord(ST, st_c, t0, dur, vel=116)
        m.note(HN, hn_p, t0, dur, vel=124)
    tc4, s = t_sil1, 0
    while tc4 < C.DURATION_S - 0.65:
        m.note(CE, 38 + (0, 7, 12, 16)[s % 4], tc4, 0.14, vel=116 if s % 4 == 0 else 94)
        tc4 += 0.1667
        s += 1
    for ti, pt, pk, vi in (
        (t_sil1, 38, 38, 126), (t_surge, 45, 38, 120),
        (t_breach, 38, 38, 127), (t_splash, 38, 40, 118),
    ):
        m.note(TM, pt, ti, 0.95, vel=vi)
        m.note(TK, pk, ti, 0.72, vel=vi)
    for ch in (BR, HN, ST, CB, TB, CE):
        m.cc_ramp(ch, 11, C.DURATION_S - 0.95, C.DURATION_S - 0.08, 114, 14, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.30) -> np.ndarray:
    """Spacious maritime concert-hall IR convolution (early reflections + oceanic diffused tail)."""
    rng = np.random.default_rng(202615)
    ir_n = int(1.95 * SR)
    t_ir = np.linspace(0.0, 1.95, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (13.0, 0.44, 0.18), (20.8, 0.16, 0.40), (29.2, 0.34, 0.22), (38.0, 0.20, 0.34),
        (47.6, 0.28, 0.18), (58.4, 0.18, 0.26), (70.1, 0.21, 0.14), (82.6, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3500.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 72.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.30) * np.clip((t_ir - 0.022) / 0.038, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "sub.mid", Path(td) / "sub.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_submarine_ocean_midi())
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
    stereo = _concert_hall_reverb(orch, wet=0.30)

    # Gentle 2.3:1 orchestral bus glue
    win = int(0.28 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Deep 36.71 Hz D1 abyssal sub-foundation swelling beneath dive & emergency breach
    sub_env = 0.16 + 0.36 * np.clip((t - 16.8) / 8.0, 0.0, 1.0) + 0.48 * np.clip((t - t_sil1) / 1.4, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.022)[:, None]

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
        f"[BGM] FluidR3_GM Oceanic Strings & Breach Brass Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
