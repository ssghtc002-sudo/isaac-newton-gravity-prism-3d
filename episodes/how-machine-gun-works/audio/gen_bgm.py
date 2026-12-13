"""gen_bgm.py — V19 D-Minor Desert Tactical Percussion & Brass Orchestral Score (FluidR3_GM, <= 320 lines)."""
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

import mg_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM base clock => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_machine_gun_works.ogg"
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
    """Zero-dependency Type-1 Standard MIDI File builder (960 ticks/sec)."""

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


def _compose_mg_midi() -> bytes:
    """30.0s D-minor desert tactical percussion + brass orchestral score locked to C.EV."""
    m = _MidiScore()
    CB, CE, TR, ST, HN, BR, TB, TM, TK, DR = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 76, 98),   # Contrabass
        (CE, 42, 74, 76, 98),   # Cello mechanical ostinato
        (TR, 44, 42, 62, 82),   # Tremolo Strings
        (ST, 48, 64, 64, 86),   # String Ensemble 1
        (HN, 60, 44, 74, 92),   # French Horn
        (BR, 61, 82, 78, 96),   # Brass Section
        (TB, 58, 52, 72, 92),   # Tuba low brass weight
        (TM, 47, 48, 86, 114),  # Timpani
        (TK, 116, 76, 86, 114), # Taiko Drum
    ):
        m.setup(ch, prog, pan, vol, ex)
    m.setup(DR, 0, 64, 76, 102)  # GM Percussion (ch 9: snare/toms/cymbals)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_sear, t_lock, t_s1 = ev_s("sear_drop"), ev_s("bolt_lock_shut"), ev_s("shot_1_fire")
    t_gas, t_pist, t_lev = ev_s("gas_port_bleed"), ev_s("piston_kick"), ev_s("feed_lever_pull")
    t_sil0, t_sil1, t_bst = ev_s("bgm_silence_start"), ev_s("bgm_resume"), ev_s("burst_start")
    t_bend, t_open = ev_s("burst_end"), ev_s("bolt_lock_open")

    # ── B1_OPEN_BOLT_FIRE (0.00..10.00s): D-minor mechanical tension & heavy bolt pulse ──
    m.cc_ramp(TR, 11, 0.0, 9.5, 58, 96, 12)
    m.cc_ramp(HN, 11, 0.4, 9.5, 72, 106, 12)
    for t_bar, dur, root in ((0.00, 2.50, 38), (2.50, 2.50, 36), (5.00, 2.50, 34), (7.50, 2.50, 38)):  # D2-C2-Bb1-D2
        m.note(CB, root, t_bar, dur - 0.04, vel=104)
        m.note(TB, root, t_bar, dur - 0.08, vel=88)
        m.chord(ST, (root + 12, root + 19, root + 24), t_bar, dur - 0.04, vel=82)
        m.chord(TR, (root + 19, root + 24, root + 27), t_bar + 0.10, dur - 0.14, vel=76)
        steps = int(dur / 0.1667)
        for k in range(steps):
            tk = t_bar + k * 0.1667
            m.note(CE, root + (0, 7, 12, 7)[k % 4], tk, 0.13, vel=94 if k % 4 == 0 else 76)
            if k % 2 == 0:
                m.note(DR, 38 if k % 4 == 2 else 45, tk, 0.10, vel=78 if k % 4 == 0 else 64)
    m.note(HN, 62, 0.40, 2.00, vel=92)
    m.note(HN, 60, 2.55, 2.20, vel=96)
    m.note(HN, 58, 5.05, 2.25, vel=98)
    m.note(HN, 62, 7.55, 2.15, vel=106)
    for ts, r, v in ((t_sear, 38, 102), (t_lock, 34, 110), (t_s1, 38, 120)):
        m.chord(BR, (r, r + 7, r + 12), ts, 0.45, vel=v)
        m.note(TM, r, ts, 0.70, vel=v)
        m.note(TK, 38, ts, 0.50, vel=min(124, v + 4))

    # ── B2_GAS_PISTON_EJECT (10.00..17.80s): Slow-mo pressurized percussion + low brass swells ──
    m.cc_ramp(TR, 11, 10.0, 17.6, 80, 108, 12)
    m.cc_ramp(BR, 11, 10.0, 17.6, 78, 110, 12)
    for t_bar, dur, root in ((10.00, 2.60, 38), (12.60, 2.60, 41), (15.20, 2.60, 36)):  # D2-F2-C2
        m.note(CB, root, t_bar, dur - 0.04, vel=108)
        m.note(TB, root, t_bar, dur - 0.06, vel=94)
        m.chord(TR, (root + 12, root + 19, root + 24), t_bar, dur - 0.04, vel=90)
        m.chord(ST, (root + 12, root + 15, root + 19), t_bar, dur - 0.04, vel=86)
        for k in range(int(dur / 0.15)):
            tk = t_bar + k * 0.15
            m.note(CE, root + (0, 7, 10, 7)[k % 4], tk, 0.12, vel=96 if k % 4 == 0 else 78)
            if k % 4 == 0:
                m.note(TK, 38, tk, 0.25, vel=96)
            elif k % 2 == 1:
                m.note(DR, 41, tk, 0.10, vel=68)
    m.note(HN, 65, 10.15, 2.30, vel=102)
    m.note(HN, 67, 12.70, 2.30, vel=106)
    m.note(HN, 64, 15.30, 2.25, vel=108)
    for ts, r, v in ((t_gas, 41, 112), (t_pist, 38, 118)):
        m.chord(BR, (r, r + 7, r + 12), ts, 0.42, vel=v)
        m.note(TM, r, ts, 0.65, vel=v)

    # ── B3_BELT_LOOP (17.80..22.55s): Accelerating mechanical percussion & brass crescendo -> Guillotine ──
    for ch, v0, v1 in ((CE, 96, 122), (TR, 92, 124), (BR, 88, 120), (HN, 96, 120)):
        m.cc_ramp(ch, 11, 17.80, t_sil0 - 0.04, v0, v1, 12)
    for t_bar, dur, root in ((17.80, 2.30, 38), (20.10, t_sil0 - 20.14, 45)):  # D2 -> A2 dominant lift
        m.note(CB, root, t_bar, dur - 0.03, vel=112)
        m.note(TB, root, t_bar, dur - 0.03, vel=102)
        m.chord(TR, (root + 12, root + 19, root + 24, root + 27), t_bar, dur - 0.03, vel=104)
        tc, k = t_bar, 0
        while tc < t_bar + dur - 0.04:
            dt = 0.13 if tc < 20.1 else 0.10
            m.note(CE, root + (0, 7, 12, 15)[k % 4], tc, dt * 0.80, vel=min(118, 94 + int((tc - 17.8) * 5.0)))
            m.note(DR, 38 if k % 2 == 0 else 43, tc, 0.08, vel=min(116, 80 + int((tc - 17.8) * 7.0)))
            tc += dt
            k += 1
    m.note(HN, 65, t_lev, 1.40, vel=108)
    m.note(HN, 69, 20.15, t_sil0 - 20.20, vel=116)
    # Accelerating Timpani + Taiko roll straight into exact 22.600s guillotine silence
    tr_t = 20.40
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 20.40) / max(0.1, t_sil0 - 20.44)
        vr = int(72 + 52 * (u ** 1.2))
        m.note(TM, 38 if int(u * 20) % 2 == 0 else 45, tr_t, 0.12, vel=vr)
        if u > 0.22:
            m.note(TK, 38, tr_t, 0.14, vel=min(124, vr + 4))
        tr_t += 0.20 * (0.35 ** u)

    # ── B3 CLIMAX BURST (22.90..25.85s): Towering Full Brass + Taiko + Snare 10 rds/sec Surge ──
    for ch in (CB, CE, TR, ST, HN, BR, TB):
        m.cc_ramp(ch, 11, t_sil1, t_bst + 0.30, 96, 126, 8)
    m.note(CB, 38, t_sil1, 2.95, vel=122)
    m.note(TB, 38, t_bst, 2.90, vel=120)
    m.chord(BR, (38, 45, 50, 57, 62), t_bst, 1.45, vel=126)
    m.chord(BR, (34, 41, 46, 53, 62), t_bst + 1.48, 1.40, vel=124)
    m.chord(ST, (50, 57, 62, 65, 69), t_sil1, 2.95, vel=118)
    m.chord(TR, (62, 69, 74), t_bst, 2.90, vel=116)
    m.note(HN, 69, t_bst, 1.40, vel=122)
    m.note(HN, 74, t_bst + 1.45, 1.40, vel=124)
    tc, k = t_bst, 0
    while tc < t_bend - 0.05:
        m.note(CE, 38 + (0, 7, 12, 7)[k % 4], tc, 0.085, vel=116)
        m.note(DR, 38 if k % 2 == 0 else 45, tc, 0.075, vel=114 if k % 4 == 0 else 96)
        if k % 5 == 0:
            m.note(TM, 38, tc, 0.45, vel=124)
            m.note(TK, 38, tc, 0.38, vel=126)
        tc += 0.100  # Locked directly to 10 rds/sec rhythm!
        k += 1

    # ── B4_OPEN_BOLT_COOL (25.85..29.85s): Open-bolt lock resolution -> sunlit desert D-major/sus4 decay ──
    for ch in (CB, CE, TR, ST, HN, BR, TB):
        m.cc_ramp(ch, 11, t_bend, t_open, 108, 76, 8)
        m.cc_ramp(ch, 11, t_open + 0.40, 29.85, 82, 16, 12)
    m.note(CB, 38, t_bend, 3.90, vel=100)
    m.chord(ST, (50, 57, 62, 66, 69), t_open, 2.70, vel=104)  # Heroic warm D-major resolution
    m.chord(BR, (38, 45, 50, 54, 62), t_open, 2.50, vel=102)
    m.note(HN, 69, t_bend + 0.10, 1.10, vel=98)
    m.note(HN, 66, t_open, 2.40, vel=104)
    m.note(TM, 38, t_open, 0.90, vel=116)
    m.note(TK, 38, t_open, 0.65, vel=112)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo action scoring-stage IR convolution (tight early reflections + warm wide tail)."""
    rng = np.random.default_rng(2026240)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((9.2, 0.44, 0.18), (15.1, 0.17, 0.42), (22.4, 0.34, 0.22), (30.8, 0.20, 0.32),
                       (39.0, 0.26, 0.18), (48.4, 0.16, 0.24)):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4600.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.90) * np.clip((t_ir - 0.018) / 0.030, 0.0, 1.0)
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
            mid_p, raw_p, trim_p = Path(td) / "s.mid", Path(td) / "s.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_mg_midi())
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

    # Gentle 2.4:1 bus glue for tight tactical punch
    win = int(0.24 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.4 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle warm D1 (36.708 Hz) analog sub-foundation swelling into 10 rds/sec burst
    sub_env = 0.18 + 0.34 * np.clip((t - 8.0) / 13.0, 0.0, 1.0) + 0.44 * np.clip((t - t_sil1) / 0.8, 0.0, 1.0)
    sub_env *= 1.0 - 0.72 * np.clip((t - 26.2) / 3.4, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.022)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2-3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # EXACT 300.0 ms TRUE DIGITAL SILENCE (f=1356..1374, peak = 0.00000) with 15 ms cosine tapers
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.015 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.32 * SR) :] *= np.linspace(1.0, 0.0, int(0.32 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.00000 inside silence window
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    if sil_pk != 0.0:
        raise RuntimeError(f"BGM silence breach: peak={sil_pk}")

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM V19] FluidR3_GM Desert Orchestra (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.1f}ms "
        f"silence peak={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
