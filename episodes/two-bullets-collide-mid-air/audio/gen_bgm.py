"""gen_bgm.py — Real FluidSynth C-Minor Deep Strings, Sub-Brass & Pulsing Synth-Strings Score (<= 245 lines)."""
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

import collide_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_two_bullets_collide_mid_air.ogg"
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
    def __init__(self) -> None:
        self.tracks: dict[int, list[tuple[int, int, bytes]]] = {}

    def _add(self, ch: int, t_s: float, prio: int, msg: bytes) -> None:
        self.tracks.setdefault(ch, []).append((max(0, int(round(t_s * 960.0))), prio, msg))

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 74, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 48])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 84) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 80) -> None:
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


def _compose_collide_midi() -> bytes:
    """19.5s C-minor high-speed chronography score: pulsing synth-strings + deep strings + sub-brass -> 300ms silence -> lock chord."""
    m = _MidiScore()
    CB, CE, SY1, SY2, TB, HN, TR, TM = 0, 1, 2, 3, 4, 5, 6, 7
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 80, 96),   # Contrabass (deep dark foundation)
        (CE, 42, 68, 84, 96),   # Cello (intense melodic tension & payoff)
        (SY1, 50, 44, 72, 92),  # SynthStrings 1 (high-speed chronography pulse)
        (SY2, 51, 84, 68, 88),  # SynthStrings 2 (wide atmospheric tension)
        (TB, 58, 60, 78, 94),   # Tuba / Sub-Brass (low-end weight on impact & weld)
        (HN, 60, 50, 74, 90),   # French Horn (dramatic metallic swells)
        (TR, 44, 74, 70, 90),   # Tremolo Strings (extreme pressure climb)
        (TM, 47, 54, 84, 112),  # Timpani (impact & pressure cadence)
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_imp = C.EV["impact_slam"] / C.FPS         # 3.700 s
    t_cut = C.EV["cutaway_open_start"] / C.FPS  # 9.400 s
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS  # 13.600 s
    t_res = C.EV["bgm_resume"] / C.FPS          # 13.900 s
    t_hit = C.EV["tray_impact"] / C.FPS         # 17.633 s
    end_pre = t_sil0 - 0.03

    # ACT 1A & 1B (0.02 .. 3.70 s): Taut C-minor chronography pulse building to dead-center impact
    m.note(CB, 36, 0.02, t_imp - 0.05, vel=94)
    m.chord(SY2, (48, 55, 60, 63), 0.02, t_imp - 0.05, vel=76)
    m.cc_ramp(SY2, 11, 0.02, t_imp - 0.04, 66, 112, 10)
    # Pulsing synth-strings 8th-note chronography clock (C3 / G3 / Eb4)
    t_p = 0.06
    idx = 0
    pulse_p = (48, 55, 51, 55, 48, 55, 50, 55)
    while t_p < t_imp - 0.14:
        m.note(SY1, pulse_p[idx % len(pulse_p)], t_p, 0.16, vel=int(72 + 26 * (t_p / t_imp)))
        t_p += 0.24
        idx += 1
    m.note(HN, 55, 1.35, t_imp - 1.40, vel=88)
    m.cc_ramp(HN, 11, 1.35, t_imp - 0.05, 62, 116, 8)
    m.note(TM, 36, 0.10, 0.45, vel=88)

    # ACT 1C (3.70 .. 9.40 s): Impact sub-brass drop + heavy crushing deep strings ostinato
    m.note(TB, 36, t_imp, 2.80, vel=112)
    m.note(CB, 36, t_imp, 2.80, vel=108)
    m.note(TM, 36, t_imp, 0.70, vel=118)
    m.chord(SY2, (48, 55, 60, 63), t_imp, 2.80, vel=96)
    m.note(CB, 32, t_imp + 2.85, t_cut - (t_imp + 2.85), vel=102)  # Ab1 dark shift
    m.note(TB, 32, t_imp + 2.85, t_cut - (t_imp + 2.85), vel=96)
    m.chord(SY2, (44, 51, 56, 60), t_imp + 2.85, t_cut - (t_imp + 2.85), vel=88)
    for tc, pc, dc, vc in (
        (t_imp + 0.12, 60, 1.25, 92), (t_imp + 1.45, 58, 1.20, 88),
        (t_imp + 2.88, 56, 1.35, 92), (t_imp + 4.30, 55, 1.20, 86),
    ):
        m.note(CE, pc, tc, dc, vel=vc)
    t_p = t_imp + 0.18
    while t_p < t_cut - 0.18:
        m.note(SY1, 48 if (int(t_p * 4) % 2 == 0) else 55, t_p, 0.14, vel=78)
        t_p += 0.25

    # ACT 2 (9.40 .. 13.57 s): Cutaway extreme-pressure swell -> accelerating pulse into 300ms silence cliff!
    m.note(CB, 31, t_cut, end_pre - t_cut, vel=112)  # G1 dominant pedal
    m.note(TB, 31, t_cut, end_pre - t_cut, vel=108)
    m.chord(TR, (55, 60, 63, 67), t_cut, end_pre - t_cut, vel=98)
    m.note(HN, 62, t_cut + 0.40, end_pre - t_cut - 0.45, vel=104)
    m.cc_ramp(TR, 11, t_cut, end_pre, 70, 126, 14)
    m.cc_ramp(TB, 11, t_cut, end_pre, 76, 124, 12)
    m.cc_ramp(HN, 11, t_cut + 0.40, end_pre, 72, 122, 12)
    t_r = t_cut + 0.20
    while t_r < end_pre - 0.05:
        u = (t_r - (t_cut + 0.20)) / max(0.2, (end_pre - 0.05) - (t_cut + 0.20))
        m.note(SY1, 55 if int(u * 18) % 2 == 0 else 62, t_r, 0.11, vel=int(78 + 44 * u))
        if u > 0.45:
            m.note(TM, 31 if int(u * 16) % 2 == 0 else 36, t_r, 0.09, vel=int(72 + 48 * u))
        t_r += 0.22 * (0.46 ** u)

    # ACT 3 (13.90 .. 19.35 s): Cold-weld lock chord -> poised gravity drop & solid C-minor resolution
    m.note(CB, 36, t_res, 5.20, vel=96)
    m.note(TB, 36, t_res, 2.35, vel=98)
    m.note(TM, 36, t_res, 0.65, vel=106)
    m.chord(SY2, (48, 55, 60, 67), t_res, 3.60, vel=84)   # Open C5 metallic lock chord
    m.chord(SY2, (48, 55, 60, 63), t_hit, 1.70, vel=72)   # Warm Cm settle on tray impact
    m.note(TM, 36, t_hit, 0.55, vel=92)
    for tc, pc, dc, vc in (
        (t_res + 0.05, 60, 1.40, 88), (t_res + 1.55, 55, 1.10, 84),
        (t_res + 2.75, 51, 0.95, 80), (t_hit, 48, 1.55, 78),
    ):
        m.note(CE, pc, tc, dc, vel=vc)
    for ch in (CB, CE, SY2, TB):
        m.cc_ramp(ch, 11, C.DURATION_S - 1.55, C.DURATION_S - 0.12, 86, 12, 12)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    rng = np.random.default_rng(202604)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((11.0, 0.42, 0.18), (18.5, 0.18, 0.38), (27.0, 0.30, 0.22), (37.5, 0.20, 0.28), (50.0, 0.22, 0.16)):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.34
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.34
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 85.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.90) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.10
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_collide_midi())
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
            subprocess.run(["ffmpeg", "-y", "-i", str(trim_p), "-c:a", "libvorbis", "-q:a", "5", str(CACHE_OGG), "-loglevel", "error"], check=True)
        return out
    if not CACHE_OGG.is_file():
        raise RuntimeError(f"Neither FluidSynth ({SF2_PATH}) nor cache ({CACHE_OGG}) found!")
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    stereo = _concert_hall_reverb(orch, wet=0.24)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (f=816..834) with clean 14ms cosine tapers outside [s0:s1]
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
    stereo[s0:s1, :] = 0.0
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(f"[BGM] FluidR3_GM Deep Strings/Sub-Brass -> {(s1 - s0) / SR * 1000:.0f}ms silence (pk={sil_pk:.5f}) (cache={sz_kb:.0f}KB)", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
