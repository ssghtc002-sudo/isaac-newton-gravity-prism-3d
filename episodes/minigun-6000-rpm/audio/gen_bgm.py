"""gen_bgm.py — V19 High-Adrenaline Tactical Action Orchestral Score (FluidR3_GM + Hall Reverb, <= 270 lines)."""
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

import minigun_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM base clock => 960 ticks/sec (events positioned in exact seconds)
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_minigun.ogg"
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

    def setup(self, ch: int, prog: int, pan: int = 64, vol: int = 70, expr: int = 92) -> None:
        for pr, msg in (
            (0, bytes([0xC0 | ch, prog & 0x7F])),
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 42])),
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


def _compose_minigun_midi() -> bytes:
    """16.0s high-adrenaline E-minor tactical action orchestral score synced to C.EV."""
    m = _MidiScore()
    CB, SB, CE, TR, ST, HN, BR, TM, TK, SY = 0, 1, 2, 3, 4, 5, 6, 7, 8, 10
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 76, 98),  # Contrabass
        (SB, 39, 64, 66, 92),  # Synth Bass 2 (tactical industrial pulse)
        (CE, 42, 76, 74, 96),  # Cello staccato/ostinato
        (TR, 44, 42, 64, 84),  # Tremolo Strings
        (ST, 48, 64, 66, 86),  # String Ensemble 1
        (HN, 60, 44, 72, 88),  # French Horn
        (BR, 61, 82, 74, 92),  # Brass Section stabs
        (TM, 47, 50, 84, 112), # Timpani
        (TK, 116, 74, 84, 112),# Taiko Drum
        (SY, 62, 64, 58, 84),  # Synth Brass 1 (climax edge)
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_mot, t_cam = ev_s("motor_spinup"), ev_s("cam_lock")
    t_sil0, t_sil1, t_fin = ev_s("bgm_silence_start"), ev_s("bgm_resume"), ev_s("burst_finale")

    # ── B1_SPINUP (0.00..3.83s): Mechanical E-minor Contrabass + Synth Bass pulse + Cello 16th drive ──
    m.cc_ramp(TR, 11, 0.20, 3.80, 62, 96, 10)
    m.cc_ramp(ST, 11, 0.00, 3.80, 74, 96, 10)
    for t_bar, root, top in ((0.00, 40, 52), (1.92, 36, 48)):  # E2 -> C2
        m.note(CB, root, t_bar, 1.88, vel=106)
        m.chord(ST, (top, top + 7, top + 12), t_bar, 1.88, vel=84)
        m.chord(TR, (top + 7, top + 12, top + 15), t_bar + 0.15, 1.70, vel=80)
        for k in range(12):  # 160ms mechanical pulse
            tk_s = t_bar + k * 0.16
            m.note(SB, root - 12 if (k % 4 == 0) else root, tk_s, 0.12, vel=102 if (k % 4 == 0) else 78)
            m.note(CE, root + (0 if k % 4 == 0 else (7 if k % 2 == 1 else 3)), tk_s, 0.13, vel=96 if (k % 4 == 0) else 80)
    m.note(HN, 59, 0.30, 1.45, vel=92)
    m.note(HN, 60, 1.92, 1.85, vel=98)
    m.note(TM, 40, t_mot, 0.65, vel=104)
    m.note(TK, 42, t_mot, 0.50, vel=108)

    # ── B2_CAM_BREECH (3.85..8.00s): Precision Helical Cam Ostinato (D2 -> B1) + Brass Stabs ──
    m.cc_ramp(CE, 11, 3.85, 8.00, 92, 112, 12)
    m.cc_ramp(HN, 11, 3.85, 8.00, 88, 108, 12)
    for t_bar, dur, root in ((3.84, 2.08, 38), (5.92, 2.08, 35)):  # D2 -> B1
        m.note(CB, root, t_bar, dur - 0.04, vel=108)
        m.chord(TR, (root + 12, root + 19, root + 24), t_bar, dur - 0.04, vel=92)
        m.chord(ST, (root + 12, root + 15, root + 19), t_bar, dur - 0.04, vel=88)
        steps = int(dur / 0.14)
        for k in range(steps):
            tk_s = t_bar + k * 0.14
            m.note(SB, root, tk_s, 0.10, vel=98 if k % 4 == 0 else 76)
            m.note(CE, root + (0, 7, 12, 7)[k % 4], tk_s, 0.11, vel=98 if k % 2 == 0 else 82)
    m.note(HN, 62, 3.90, 1.90, vel=100)
    m.note(HN, 59, 5.95, 1.95, vel=104)
    m.chord(BR, (38, 45, 50), t_cam, 0.42, vel=108)
    m.note(TM, 38, t_cam, 0.70, vel=112)
    m.note(TK, 40, t_cam, 0.55, vel=114)

    # ── B3_MUZZLE_COOL (8.02..11.90s): Accelerating Action Surge + Timpani/Taiko Crescendo -> Guillotine ──
    for ch, v0, v1 in ((TR, 90, 124), (CE, 98, 122), (BR, 82, 118), (HN, 94, 120)):
        m.cc_ramp(ch, 11, 8.00, t_sil0 - 0.04, v0, v1, 14)
    for t_bar, dur, root in ((8.00, 1.95, 40), (9.95, t_sil0 - 9.99, 43)):  # E2 -> G2 tension lift
        m.note(CB, root, t_bar, dur - 0.03, vel=112)
        m.chord(TR, (root + 12, root + 19, root + 24, root + 27), t_bar, dur - 0.03, vel=104)
        m.chord(ST, (root + 12, root + 19, root + 24), t_bar, dur - 0.03, vel=98)
        tc, k = t_bar, 0
        while tc < t_bar + dur - 0.05:
            dt = 0.125 if tc < 10.0 else 0.10
            m.note(SB, root, tc, dt * 0.78, vel=106 if k % 2 == 0 else 86)
            m.note(CE, root + (0, 7, 12, 15)[k % 4], tc, dt * 0.85, vel=min(118, 96 + int((tc - 8.0) * 5.0)))
            tc += dt
            k += 1
    m.note(HN, 64, 8.05, 1.85, vel=108)
    m.note(HN, 67, 10.00, t_sil0 - 10.05, vel=114)
    # Accelerating Taiko + Timpani roll straight into exact 11.933s guillotine silence
    tr_t = 10.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - 10.10) / max(0.1, t_sil0 - 10.14)
        vr = int(68 + 56 * (u ** 1.2))
        m.note(TM, 40 if int(u * 18) % 2 == 0 else 47, tr_t, 0.12, vel=vr)
        if u > 0.25:
            m.note(TK, 40, tr_t, 0.14, vel=min(122, vr + 4))
        tr_t += 0.20 * (0.36 ** u)

    # Synced Brass Stabs + Taiko Punches on Pre-Climax Shots (shot_1..shot_5)
    for sf, root_s, vel_s in ((90, 40, 104), (210, 36, 108), (340, 38, 112), (480, 40, 116), (620, 43, 120)):
        ts = sf / float(C.FPS)
        m.chord(BR, (root_s, root_s + 7, root_s + 12), ts, 0.34, vel=vel_s)
        m.note(TM, root_s, ts, 0.65, vel=vel_s)
        m.note(TK, 40, ts, 0.48, vel=min(124, vel_s + 2))

    # ── B4_SUNSET_HERO (12.27..15.85s): Towering Action Brass + Synth Brass + Full Strings + Taiko Finale ──
    for ch in (CB, SB, CE, TR, ST, HN, BR, SY):
        m.cc_ramp(ch, 11, t_sil1, t_fin + 0.35, 92, 122, 8)
        m.cc_ramp(ch, 11, 15.10, 15.85, 120, 22, 10)
    m.note(CB, 40, t_sil1, 3.55, vel=118)
    m.chord(BR, (40, 47, 52, 59, 64), t_fin, 1.80, vel=122)
    m.chord(BR, (40, 47, 52, 56, 64), t_fin + 1.82, 1.65, vel=124)  # Heroic E-major picardy sunset bloom!
    m.chord(SY, (40, 52, 59), t_fin, 3.40, vel=106)
    m.chord(ST, (52, 59, 64, 67, 71), t_sil1, 1.85, vel=114)
    m.chord(ST, (52, 59, 64, 68, 76), t_fin + 1.82, 1.65, vel=118)
    m.chord(TR, (64, 71, 76), t_fin, 3.40, vel=112)
    m.note(HN, 64, t_fin, 1.10, vel=116)
    m.note(HN, 67, t_fin + 1.12, 0.70, vel=118)
    m.note(HN, 71, t_fin + 1.82, 1.60, vel=122)
    tc, k = t_fin, 0
    while tc < 15.65:
        m.note(SB, 40 if k % 4 != 3 else 43, tc, 0.095, vel=114)
        m.note(CE, 40 + (0, 7, 12, 7)[k % 4], tc, 0.10, vel=112)
        tc += 0.115
        k += 1
    for sf in (740, 805, 870, 935):
        ts = sf / float(C.FPS)
        m.note(TM, 40, ts, 0.70, vel=124)
        m.note(TK, 38, ts, 0.55, vel=126)
    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.26) -> np.ndarray:
    """Stereo action scoring-stage IR convolution (tight early reflections + warm wide tail)."""
    rng = np.random.default_rng(2026134)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in ((9.5, 0.44, 0.18), (15.4, 0.17, 0.41), (22.8, 0.34, 0.22), (30.5, 0.20, 0.32),
                       (38.8, 0.26, 0.18), (48.0, 0.16, 0.24)):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 4600.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.95) * np.clip((t_ir - 0.018) / 0.030, 0.0, 1.0)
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
            mid_p.write_bytes(_compose_minigun_midi())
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
    t_sil0, t_sil1 = C.EV["bgm_silence_start"] / C.FPS, C.EV["bgm_resume"] / C.FPS

    orch = _render_or_load_orchestra(n_tot)
    raw_pk = float(np.max(np.abs(orch)))
    stereo = _concert_hall_reverb(orch, wet=0.26)

    # Gentle 2.4:1 bus glue for tight action punch
    win = int(0.24 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.4 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle warm E1 (41.203 Hz) analog sub-foundation swelling into finale
    sub_env = 0.22 + 0.35 * np.clip((t - 4.0) / 7.5, 0.0, 1.0) + 0.42 * np.clip((t - t_sil1) / 1.5, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 41.203 * t) * sub_env * 0.024)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # EXACT 333 ms TRUE DIGITAL SILENCE (f=716..736, peak = 0.00000) with 15 ms cosine tapers
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.015 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 - fade : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : s1 + fade] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.28 * SR) :] *= np.linspace(1.0, 0.0, int(0.28 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # guarantee bit-exact 0.00000 inside silence window
    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    if sil_pk != 0.0:
        raise RuntimeError(f"BGM silence breach: peak={sil_pk}")

    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(
        f"[BGM V19] FluidR3_GM Action Orchestra (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.0f}ms "
        f"silence peak={sil_pk:.5f}, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
