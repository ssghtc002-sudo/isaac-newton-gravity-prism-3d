"""gen_bgm.py — Real FluidSynth Orchestral Score: Suspense Strings + Timpani -> 350ms Silence -> Solo Cello (<= 240 lines)."""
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

import gastank_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_shoot_car_gas_tank_explode.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 72, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 46])),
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


def _compose_gastank_midi() -> bytes:
    """17.5s D-minor suspense strings + timpani swell -> 350ms silence -> calm minimal solo cello & warm bed."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, TM, HP, VA = 0, 1, 2, 3, 4, 5, 6, 7
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 76, 94),   # Contrabass
        (CE, 42, 66, 86, 98),   # Solo Cello (lead voice after silence!)
        (TR, 44, 42, 70, 88),   # Tremolo Strings
        (ST, 48, 64, 72, 86),   # String Ensemble 1
        (HN, 60, 48, 72, 88),   # French Horn
        (TM, 47, 52, 86, 114),  # Timpani
        (HP, 46, 82, 64, 86),   # Orchestral Harp (minimal liquid-drip harmonics)
        (VA, 41, 74, 68, 86),   # Viola counterline
    ):
        m.setup(ch, prog, pan, vol, ex)

    t_imp = C.EV["bullet_impact"] / C.FPS
    t_sil0 = C.EV["bgm_silence_start"] / C.FPS
    t_res = C.EV["bgm_resume"] / C.FPS
    end_pre = t_sil0 - 0.03

    # ACT 1 (0.00 .. 4.12 s): High-tension D-minor suspense strings + accelerating timpani swell
    m.cc_ramp(TR, 11, 0.02, end_pre, 72, 124, 14)
    m.cc_ramp(ST, 11, 0.02, end_pre, 68, 122, 14)
    m.cc_ramp(HN, 11, 1.40, end_pre, 74, 118, 10)
    m.note(CB, 38, 0.02, 2.08, vel=100)
    m.chord(ST, (50, 57, 62, 65), 0.02, 2.08, vel=84)      # Dm taut suspense
    m.chord(TR, (62, 65, 69), 0.02, 2.08, vel=86)
    m.note(CB, 33, t_imp, end_pre - t_imp, vel=114)
    m.chord(ST, (45, 52, 57, 61, 64), t_imp, end_pre - t_imp, vel=104)  # A7 dominant cliff
    m.chord(TR, (64, 69, 73), t_imp, end_pre - t_imp, vel=108)
    m.note(HN, 62, 0.55, 1.45, vel=92)
    m.note(HN, 64, t_imp + 0.05, end_pre - t_imp - 0.08, vel=112)
    m.note(TM, 38, 0.12, 0.55, vel=96)
    m.note(TM, 38, t_imp, 0.65, vel=116)
    # Accelerating timpani suspense roll into hard digital silence cliff
    tr_t = t_imp + 0.36
    while tr_t < end_pre - 0.03:
        u = (tr_t - (t_imp + 0.36)) / max(0.1, (end_pre - 0.03) - (t_imp + 0.36))
        m.note(TM, 38 if int(u * 14) % 2 == 0 else 45, tr_t, 0.10, vel=int(78 + 46 * u))
        tr_t += 0.16 * (0.42 ** u)

    # ACT 2 & 3 (4.50 .. 17.35 s): Calm minimal solo cello + gentle warm chamber strings & harp droplets
    m.cc_ramp(CE, 11, t_res, t_res + 0.45, 58, 96, 8)
    m.cc_ramp(ST, 11, t_res, 15.80, 44, 66, 12)
    m.cc_ramp(VA, 11, 5.60, 15.80, 46, 70, 10)
    # Sparse warm harmonic pads (Dm9 -> Bbmaj7 -> C6 -> Dm)
    for t0, dur, bn, st_c in (
        (t_res + 0.05, 3.25, 38, (50, 57, 60, 64)),
        (7.90, 3.05, 34, (46, 53, 57, 62)),
        (11.05, 2.35, 36, (48, 55, 57, 64)),
        (13.50, 3.65, 38, (50, 57, 62, 65)),
    ):
        m.note(CB, bn, t0, dur, vel=72)
        m.chord(ST, st_c, t0, dur, vel=58)

    # Expressive calm solo cello melody explaining the science & quiet gasoline leak payoff
    cello_phrase = (
        (t_res + 0.04, 50, 1.35, 84), (t_res + 1.48, 53, 0.95, 82), (t_res + 2.50, 52, 0.85, 80),
        (7.95, 57, 1.30, 88), (9.35, 55, 0.80, 84), (10.22, 53, 0.78, 82),
        (11.08, 52, 1.05, 84), (12.20, 55, 1.15, 86),
        (13.52, 53, 1.10, 84), (14.70, 52, 1.05, 80), (15.82, 50, 1.45, 76),
    )
    for tc, pc, dc, vc in cello_phrase:
        m.note(CE, pc, tc, dc, vel=vc)
    # Gentle viola harmonic counterline during cutaway explanation
    for tv, pv, dv in ((5.80, 62, 1.80), (8.10, 65, 2.20), (11.15, 64, 1.90), (13.60, 62, 2.80)):
        m.note(VA, pv, tv, dv, vel=62)
    # Delicate minimal harp notes mirroring liquid droplets in Beat 2A & Beat 3 leak payoff
    for th, ph in (
        (6.40, 74), (6.95, 69), (8.60, 72), (9.20, 69),
        (13.85, 74), (14.35, 69), (14.88, 65), (15.42, 69), (16.05, 62),
    ):
        m.note(HP, ph, th, 0.90, vel=62)

    for ch in (CB, CE, ST, VA):
        m.cc_ramp(ch, 11, C.DURATION_S - 1.50, C.DURATION_S - 0.12, 82, 12, 12)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    rng = np.random.default_rng(202610)
    ir_n = int(1.60 * SR)
    t_ir = np.linspace(0.0, 1.60, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((12.0, 0.40, 0.18), (19.5, 0.18, 0.36), (28.0, 0.32, 0.22), (38.0, 0.20, 0.30), (51.0, 0.22, 0.16)):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.34
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.34
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.85) * np.clip((t_ir - 0.020) / 0.035, 0.0, 1.0)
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
            mid_p.write_bytes(_compose_gastank_midi())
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
    # Surgical vocal-pocket dip (-3.2 dB around 1.2..3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.2 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 350ms TRUE DIGITAL SILENCE (f=249..270) with clean 14ms tapers outside [s0:s1]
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
    print(f"[BGM] FluidR3_GM Suspense Strings -> {(s1 - s0) / SR * 1000:.0f}ms silence (pk={sil_pk:.5f}) -> Solo Cello (cache={sz_kb:.0f}KB)", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
