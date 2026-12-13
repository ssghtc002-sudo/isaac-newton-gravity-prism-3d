"""gen_bgm.py — Real FluidSynth D-Minor Sunlit Tactical Clockwork Orchestral Score (<= 315 lines)."""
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
for _p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pistol_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_pistol_works.ogg"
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
            (4, bytes([0xB0 | ch, 91, 42])),
        ):
            self._add(ch, 0.0, pr, msg)

    def note(self, ch: int, pitch: int, t0: float, dur: float, vel: int = 86) -> None:
        p, v = max(0, min(127, int(pitch))), max(1, min(127, int(vel)))
        self._add(ch, t0, 20, bytes([0x90 | ch, p, v]))
        self._add(ch, t0 + max(0.03, dur), 10, bytes([0x80 | ch, p, 0]))

    def chord(self, ch: int, pitches: tuple[int, ...], t0: float, dur: float, vel: int = 82) -> None:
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


def _compose_dminor_clockwork_midi() -> bytes:
    """28.0s D-minor sunlit tactical clockwork & ballistic brass score synced to C.EV."""
    m = _MidiScore()
    CB, CE, PZ, MR, TR, VN, HN, BR, TM, TK = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 56, 78, 96), (CE, 42, 72, 78, 98), (PZ, 45, 42, 76, 98),
        (MR, 12, 86, 68, 94), (TR, 44, 36, 64, 84), (VN, 48, 66, 64, 84),
        (HN, 60, 48, 76, 90), (BR, 61, 80, 72, 88), (TM, 47, 52, 84, 110),
        (TK, 116, 74, 84, 112),
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_sear, t_prim, t_ign = ev_s("sear_latch_release"), ev_s("primer_strike"), ev_s("powder_ignite")
    t_bul, t_muz = ev_s("bullet_launch"), ev_s("muzzle_exit")
    t_slide, t_unlk, t_ej = ev_s("slide_kick_back"), ev_s("barrel_unlock"), ev_s("casing_eject")
    t_mag, t_rec, t_lock = ev_s("mag_spring_push"), ev_s("recoil_slide_forward"), ev_s("chamber_lock_shut")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_bonk, t_flr = ev_s("dummy_hat_bonk"), ev_s("hat_floor_hit")

    # ── BEAT 1 (0.00–7.20s): Taut D-Minor Clockwork Tension (Trigger -> Sear -> Primer -> Powder) ──
    m.cc_ramp(TR, 11, 0.0, 7.15, 56, 98, 14)
    m.cc_ramp(HN, 11, 0.4, 7.15, 66, 98, 12)
    m.note(CB, 38, 0.0, 3.80, vel=98)    # D2
    m.note(CB, 34, 3.84, 3.30, vel=106)  # Bb1 tension into primer/powder
    m.chord(TR, (50, 57, 62), 0.20, 3.60, vel=76)
    m.chord(TR, (46, 53, 57, 62), 3.84, 3.30, vel=88)
    m.chord(VN, (50, 57, 65), 0.25, 6.85, vel=72)
    m.note(HN, 62, 0.60, 3.10, vel=82)
    m.note(HN, 65, 3.84, 3.20, vel=94)
    b1_ce = (38, 45, 46, 45, 43, 41, 40, 45)
    tc, k = 0.20, 0
    while tc < 7.12:
        m.note(CE, b1_ce[k % len(b1_ce)], tc, 0.16, vel=96 if k % 4 == 0 else (80 if k % 2 == 0 else 68))
        m.note(PZ, (62, 69, 65, 69)[k % 4], tc, 0.09, vel=88 if k % 2 == 0 else 70)
        m.note(MR, (74, 69, 77, 69)[k % 4], tc, 0.08, vel=76 if k % 4 == 0 else 58)
        tc += 0.25
        k += 1
    m.note(TM, 38, t_sear, 0.45, vel=96)
    m.note(TM, 45, t_prim, 0.55, vel=112); m.note(TK, 38, t_prim, 0.35, vel=106)
    m.chord(BR, (38, 45, 50), t_ign, 1.45, vel=104)
    m.note(TM, 38, t_ign, 0.70, vel=116); m.note(TK, 40, t_ign, 0.48, vel=114)

    # ── BEAT 2 (7.20–17.40s): 35,000 PSI Ballistic Power + High-Energy Recoil & Ejection Cascade ──
    m.cc_ramp(BR, 11, 7.20, 17.30, 90, 116, 16)
    m.cc_ramp(HN, 11, 7.20, 17.30, 92, 118, 16)
    m.cc_ramp(TR, 11, 7.20, 17.30, 90, 112, 16)
    for t0, t1, bn, tr_c, hn_n in (
        (7.20, 10.90, 38, (50, 57, 62, 65), 69),   # Dm ballistic blast
        (10.90, 13.70, 36, (48, 55, 60, 64), 67),  # C driving slide recoil
        (13.70, 17.38, 34, (46, 53, 57, 62), 65),  # Bbmaj7 unlock & brass fling
    ):
        dur_b = max(0.2, t1 - t0 - 0.04)
        m.note(CB, bn, t0, dur_b, vel=110)
        m.chord(TR, tr_c, t0, dur_b, vel=96)
        m.chord(VN, (bn + 12, bn + 19, bn + 24), t0, dur_b, vel=88)
        m.note(HN, hn_n, t0, dur_b, vel=104)
        t_c, j = t0, 0
        while t_c < t1 - 0.06:
            m.note(CE, bn + (0, 7, 12, 7)[j % 4], t_c, 0.12, vel=106 if j % 4 == 0 else 86)
            m.note(PZ, bn + 24 + (0, 7, 12, 15)[j % 4], t_c, 0.075, vel=94 if j % 2 == 0 else 76)
            if j % 2 == 0:
                m.note(MR, bn + 36 + (0, 7, 12, 7)[(j // 2) % 4], t_c, 0.07, vel=76)
            t_c += 0.1667
            j += 1
    m.chord(BR, (38, 45, 50, 57), t_bul, 1.50, vel=120)
    for ti, pt, pk, vi in (
        (t_bul, 38, 38, 124), (t_muz, 45, 40, 114),
        (t_slide, 36, 38, 118), (t_unlk, 34, 41, 108), (t_ej, 41, 38, 112),
    ):
        m.note(TM, pt, ti, 0.55, vel=vi)
        m.note(TK, pk, ti, 0.40, vel=vi)

    # ── BEAT 3 (17.40–23.95s): Magazine Zigzag Spring Climb -> Accelerating Ratchet into 300ms Silence ──
    m.cc_ramp(TR, 11, 17.40, t_sil0 - 0.04, 96, 124, 16)
    m.cc_ramp(BR, 11, 17.40, t_sil0 - 0.04, 88, 122, 16)
    m.cc_ramp(HN, 11, 17.40, t_sil0 - 0.04, 94, 122, 16)
    m.note(CB, 33, 17.40, t_rec - 17.44, vel=112)              # A1 dominant pedal
    m.note(CB, 39, t_rec, t_sil0 - t_rec - 0.04, vel=118)      # Eb2 Phrygian tension into climax!
    m.chord(TR, (45, 52, 57, 61), 17.40, t_rec - 17.44, vel=102)
    m.chord(TR, (51, 57, 63, 69), t_rec, t_sil0 - t_rec - 0.04, vel=114)
    m.chord(BR, (33, 40, 45), t_mag, 1.60, vel=108)
    m.chord(BR, (39, 45, 51, 57), t_rec, t_sil0 - t_rec - 0.04, vel=118)
    m.note(HN, 61, t_mag, t_rec - t_mag - 0.04, vel=108)
    m.note(HN, 69, t_rec, t_sil0 - t_rec - 0.04, vel=118)
    tc3, q = 17.40, 0
    while tc3 < t_sil0 - 0.06:
        rt = 33 if tc3 < t_rec else 39
        vc = min(120, 90 + int((tc3 - 17.4) * 4.5))
        m.note(CE, rt + (0, 7, 12, 7)[q % 4], tc3, 0.095, vel=vc)
        m.note(PZ, rt + 24 + (0, 7, 12, 16)[q % 4], tc3, 0.06, vel=min(116, vc - 4))
        m.note(MR, rt + 36 + (0, 4, 7, 12)[q % 4], tc3, 0.055, vel=min(110, vc - 10))
        tc3 += 0.125
        q += 1
    m.note(TM, 33, t_mag, 0.55, vel=112); m.note(TK, 38, t_mag, 0.40, vel=110)
    m.note(TM, 39, t_rec, 0.65, vel=120); m.note(TK, 38, t_rec, 0.45, vel=122)
    tr_t = t_lock - 0.10
    while tr_t < t_sil0 - 0.04:
        u = (tr_t - (t_lock - 0.10)) / max(0.1, t_sil0 - (t_lock - 0.06))
        vr = int(76 + 48 * (u ** 1.12))
        m.note(TM, 38 if int(u * 14) % 2 == 0 else 45, tr_t, 0.09, vel=vr)
        if u > 0.22:
            m.note(TK, 38, tr_t, 0.10, vel=min(124, vr + 2))
        tr_t += 0.16 * (0.38 ** u)

    # ── BEAT 4 (24.30–27.85s): Triumphant Sunlit D-Major Brass Resolve + Comedic Hat-Pop Button ──
    dur4 = C.DURATION_S - t_sil1 - 0.22
    m.cc_ramp(BR, 11, t_sil1, t_bonk, 98, 122, 10)
    m.cc_ramp(HN, 11, t_sil1, t_bonk, 98, 122, 10)
    m.cc_ramp(VN, 11, t_sil1, t_bonk, 94, 116, 10)
    m.note(CB, 38, t_sil1, dur4, vel=118)
    m.chord(BR, (38, 45, 50, 57), t_sil1, dur4, vel=116)
    m.chord(VN, (50, 57, 62, 66, 69), t_sil1, dur4, vel=110)  # Bright sunlit D-major victory resolve!
    m.note(HN, 62, t_sil1, t_bonk - t_sil1, vel=112)
    m.note(HN, 69, t_bonk, C.DURATION_S - t_bonk - 0.22, vel=120)
    # Playful pizzicato + marimba comedic button on dummy hat bonk & floor hit
    for tp, note_p in ((t_bonk, 74), (t_bonk + 0.14, 78), (t_bonk + 0.28, 81), (t_flr, 74)):
        m.note(PZ, note_p, tp, 0.11, vel=114)
        m.note(MR, note_p, tp, 0.10, vel=110)
    for ti, pt, pk, vi in ((t_sil1, 38, 38, 120), (t_bonk, 45, 40, 120), (t_flr, 38, 38, 124)):
        m.note(TM, pt, ti, 0.50, vel=vi)
        m.note(TK, pk, ti, 0.36, vel=vi)
    for ch in (BR, HN, VN, CB, CE, PZ, MR):
        m.cc_ramp(ch, 11, t_flr + 0.35, C.DURATION_S - 0.12, 112, 16, 10)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.24) -> np.ndarray:
    """Stereo concert-hall IR convolution (tight early reflections + controlled orchestral tail)."""
    rng = np.random.default_rng(202601)
    ir_n = int(1.55 * SR)
    t_ir = np.linspace(0.0, 1.55, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (9.2, 0.44, 0.18), (15.4, 0.16, 0.40), (22.0, 0.34, 0.22), (29.2, 0.20, 0.34),
        (37.0, 0.26, 0.18), (45.2, 0.18, 0.24), (54.8, 0.20, 0.14), (63.8, 0.14, 0.18),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.35
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.35
    b_lp, a_lp = butter(2, 4200.0 / (SR * 0.5), btype="low")
    b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
    tail_env = np.exp(-t_ir * 2.95) * np.clip((t_ir - 0.018) / 0.032, 0.0, 1.0)
    for ch in range(2):
        ir[:, ch] += filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, rng.standard_normal(ir_n))).astype(np.float32) * tail_env * 0.11
    ir /= (np.sqrt(np.mean(ir ** 2)) * 28.0 + 1e-6)
    n = stereo.shape[0]
    wl = fftconvolve(stereo[:, 0], ir[:, 0], mode="full")[:n].astype(np.float32)
    wr = fftconvolve(stereo[:, 1], ir[:, 1], mode="full")[:n].astype(np.float32)
    return np.stack([stereo[:, 0] + (wl * 0.82 + wr * 0.18) * wet, stereo[:, 1] + (wr * 0.82 + wl * 0.18) * wet], axis=1)


def _write_stereo_wav(path: Path, stereo: np.ndarray) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16).tobytes())


def _render_or_load_orchestra(n_tot: int) -> np.ndarray:
    """Render live via FluidSynth + FluidR3_GM.sf2 & cache OGG; fallback seamlessly to OGG cache."""
    out = np.zeros((n_tot, 2), dtype=np.float32)
    if shutil.which("fluidsynth") and SF2_PATH.is_file():
        with tempfile.TemporaryDirectory() as td:
            mid_p, raw_p, trim_p = Path(td) / "pistol.mid", Path(td) / "pistol.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_dminor_clockwork_midi())
            subprocess.run(
                ["fluidsynth", "-ni", "-g", "0.85", "-r", str(SR), "-F", str(raw_p), str(SF2_PATH), str(mid_p)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            with wave.open(str(raw_p), "rb") as wf:
                raw_st = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
            out[: min(n_tot, raw_st.shape[0])] = raw_st[: min(n_tot, raw_st.shape[0])]
            CACHE_OGG.parent.mkdir(parents=True, exist_ok=True)
            _write_stereo_wav(trim_p, out)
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
    stereo = _concert_hall_reverb(orch, wet=0.24)

    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    stereo *= np.where(rms > 0.055, (rms / 0.055) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 36.71 Hz D1 sub-foundation under 35,000 PSI recoil & Beat 4 climax
    sub_env = 0.20 + 0.42 * np.clip((t - 7.20) / 8.0, 0.0, 1.0) + 0.36 * np.clip((t - t_sil1) / 1.0, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 36.708 * t) * sub_env * 0.018)[:, None]

    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Bit-exact 300ms TRUE DIGITAL SILENCE (peak == 0.000000 across f=1440..1458) with 12ms cosine tapers outside
    s0, s1, fade = int(round(t_sil0 * SR)), int(round(t_sil1 * SR)), int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.06 * SR)] *= np.linspace(0.0, 1.0, int(0.06 * SR), dtype=np.float32)
    mute[-int(0.42 * SR) :] *= np.linspace(1.0, 0.0, int(0.42 * SR), dtype=np.float32)
    stereo *= mute[:, None]

    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo = np.tanh((stereo * (0.86 / pk)) * 1.04).astype(np.float32)
    stereo[s0:s1, :] = 0.0  # Guarantee bit-exact 0.000000 digital silence
    _write_stereo_wav(BGM_WAV, stereo)

    sz_kb = CACHE_OGG.stat().st_size / 1024.0 if CACHE_OGG.is_file() else 0.0
    print(f"[BGM] FluidR3_GM D-Minor Tactical Score (raw_pk={raw_pk:.2f}, {(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
