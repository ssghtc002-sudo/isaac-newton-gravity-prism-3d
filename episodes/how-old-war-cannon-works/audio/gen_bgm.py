"""gen_bgm.py — Real FluidSynth 18th-Century Naval Cello, French Horn, Snare & Timpani Score (<= 335 lines)."""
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

import cannon_contract as C  # noqa: E402

SR, TPQ = 48000, 480  # 120 BPM => 960 ticks/sec
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_how_old_war_cannon_works.ogg"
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

    def setup(self, ch: int, prog: int | None, pan: int = 64, vol: int = 76, expr: int = 96) -> None:
        evs: list[tuple[int, bytes]] = []
        if prog is not None:
            evs.append((0, bytes([0xC0 | ch, prog & 0x7F])))
        evs.extend([
            (1, bytes([0xB0 | ch, 7, vol & 0x7F])),
            (2, bytes([0xB0 | ch, 10, pan & 0x7F])),
            (3, bytes([0xB0 | ch, 11, expr & 0x7F])),
            (4, bytes([0xB0 | ch, 91, 46])),
        ])
        for pr, msg in evs:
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


def _compose_naval_cannon_midi() -> bytes:
    """26.0s 18th-Century Naval C-Minor/Dorian Cello, French Horn, Snare & Timpani score synced to C.EV."""
    m = _MidiScore()
    CB, CE, VA, TR, ST, HN, BR, TM, SN = 0, 1, 2, 3, 4, 5, 6, 7, 9
    for ch, prog, pan, vol, ex in (
        (CB, 43, 52, 80, 98),   # Contrabass
        (CE, 42, 74, 82, 102),  # Baroque/Naval Cello ostinato
        (VA, 41, 46, 68, 86),   # Viola counterpoint
        (TR, 44, 38, 60, 82),   # Tremolo Strings tension
        (ST, 48, 68, 68, 88),   # Full String Ensemble
        (HN, 60, 42, 82, 98),   # Heroic French Horns
        (BR, 61, 82, 72, 90),   # Dramatic Brass Section
        (TM, 47, 50, 90, 118),  # Concert Timpani
        (SN, None, 72, 86, 114), # GM Percussion (Ch 9): Military Field Snare (38), Bass Drum (36)
    ):
        m.setup(ch, prog, pan, vol, ex)

    ev_s = lambda k: C.EV[k] / float(C.FPS)
    t_pram, t_bclk = ev_s("powder_ram_thud"), ev_s("ball_seat_clank")
    t_spk, t_jet, t_flsh, t_prs = ev_s("touchhole_spark"), ev_s("flame_jet_inside"), ev_s("powder_flash"), ev_s("pressure_surge")
    t_sil0, t_sil1 = ev_s("bgm_silence_start"), ev_s("bgm_resume")
    t_muz, t_snc = ev_s("muzzle_exit"), ev_s("sonic_crack")
    t_rec, t_snp, t_stl = ev_s("recoil_start"), ev_s("rope_taut_snap"), ev_s("carriage_settle")

    # ── BEAT 1 (0.00–7.50s): Naval Gun Deck Loading — C Minor Driving Cello, Field Snare Cadence & Low Horns ──
    m.cc_ramp(TR, 11, 0.0, 7.40, 56, 92, 14)
    m.cc_ramp(HN, 11, 0.2, 7.40, 74, 104, 14)
    for t0, t1, bn, hn_p in ((0.0, 3.75, 36, 55), (3.75, 7.50, 32, 56)):  # Cm -> Ab
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=98)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=76)
        m.note(VA, bn + 15, t0 + 0.25, dur - 0.35, vel=82)
        m.note(HN, hn_p, t0 + 0.30, dur - 0.45, vel=94)
    # 18th-century maritime rhythmic cello ostinato (Cm -> Ab)
    b1_c = (36, 43, 48, 43, 39, 43, 46, 43)
    b1_a = (32, 39, 44, 39, 36, 39, 43, 39)
    tc, k = 0.25, 0
    while tc < 7.42:
        pat = b1_c if tc < 3.75 else b1_a
        m.note(CE, pat[k % 8], tc, 0.21, vel=100 if k % 4 == 0 else 80)
        if k % 2 == 0:  # crisp military naval field snare march pulse
            m.note(SN, 38, tc, 0.07, vel=74 if k % 4 == 0 else 56)
            if k % 8 == 6:
                m.note(SN, 38, tc + 0.125, 0.05, vel=64)
        tc += 0.25
        k += 1
    for ti, pt, vi in ((0.30, 36, 94), (t_pram, 36, 112), (t_bclk, 32, 118)):
        m.note(TM, pt, ti, 0.80, vel=vi)
        m.note(SN, 36, ti, 0.25, vel=vi - 6)
    m.chord(HN, (48, 55, 60), t_bclk, 1.10, vel=100)

    # ── BEAT 2 (7.50–16.40s): Slow-Match Touchhole Spark & 1,000x Gas Crescendo -> 300ms Exact Silence ──
    m.cc_ramp(TR, 11, 7.50, t_sil0 - 0.04, 86, 124, 16)
    m.cc_ramp(HN, 11, 7.50, t_sil0 - 0.04, 88, 122, 16)
    m.cc_ramp(BR, 11, 7.50, t_sil0 - 0.04, 78, 120, 16)
    for t0, t1, bn, br_c in (
        (7.50, 11.00, 36, (36, 43, 48, 51)),          # Cm touchhole tension
        (11.00, 13.80, 34, (34, 41, 46, 53)),         # Bb Dorian surge (fire jets inside)
        (13.80, t_sil0 - 0.04, 31, (31, 38, 43, 47)), # G7 dominant pressure peak before silence!
    ):
        dur = max(0.25, t1 - t0 - 0.03)
        m.note(CB, bn, t0, dur, vel=110)
        m.chord(TR, (bn + 12, bn + 19, bn + 24), t0, dur, vel=98)
        m.chord(BR, br_c, t0, dur, vel=104)
        m.note(HN, bn + 24, t0, dur, vel=106)
    tc2, q = 7.50, 0
    while tc2 < t_sil0 - 0.06:
        root = 36 if tc2 < 11.00 else (34 if tc2 < 13.80 else 31)
        step = 0.1667 if tc2 < 12.80 else 0.125
        m.note(CE, root + (0, 7, 12, 7)[q % 4], tc2, step * 0.84, vel=min(122, 88 + int((tc2 - 7.5) * 4.2)))
        tc2 += step
        q += 1
    for ti, pt, vi in ((t_spk, 36, 108), (t_jet, 34, 114), (t_flsh, 31, 120), (t_prs, 31, 122)):
        m.note(TM, pt, ti, 0.65, vel=vi)
    # Accelerating military snare + timpani battle roll straight into exact 300ms digital silence @ 16.40s!
    tr_t = 13.40
    while tr_t < t_sil0 - 0.035:
        u = (tr_t - 13.40) / max(0.1, t_sil0 - 13.435)
        vr = int(66 + 58 * (u ** 1.15))
        m.note(SN, 38, tr_t, 0.06, vel=vr)
        if int(u * 28) % 2 == 0:
            m.note(TM, 36 if int(u * 14) % 2 == 0 else 43, tr_t, 0.11, vel=min(124, vr + 2))
        tr_t += 0.18 * (0.32 ** u)

    # ── BEAT 3 (16.70–21.10s): CLIMAX — Thunderous Cannon Blast & Supersonic Brass/Horn Broadside ──
    m.cc_ramp(BR, 11, t_sil1, 21.05, 120, 114, 10)
    m.cc_ramp(HN, 11, t_sil1, 21.05, 124, 118, 10)
    m.cc_ramp(ST, 11, t_sil1, 21.05, 114, 108, 10)
    for t0, t1, bn, br_c, hn_p in (
        (t_sil1, 19.00, 36, (36, 43, 48, 55, 60), 60), # Heroic C5/Cm broadside roar
        (19.00, 21.10, 32, (32, 39, 44, 51, 56), 56),  # Ab5 supersonic flight swell
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=120)
        m.chord(BR, br_c, t0, dur, vel=118)
        m.chord(ST, (bn + 12, bn + 19, bn + 24, bn + 27), t0, dur, vel=112)
        m.note(HN, hn_p, t0, dur, vel=122)
    tc3, r = t_sil1, 0
    while tc3 < 21.02:
        root = 36 if tc3 < 19.00 else 32
        m.note(CE, root + (0, 7, 12, 7)[r % 4], tc3, 0.14, vel=114 if r % 4 == 0 else 94)
        if r % 2 == 0:
            m.note(SN, 38, tc3, 0.07, vel=96 if r % 4 == 0 else 76)
        tc3 += 0.1667
        r += 1
    for ti, pt, vi in ((t_sil1, 36, 126), (t_muz, 43, 120), (t_snc, 32, 118)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(SN, 36, ti, 0.30, vel=vi)

    # ── BEAT 4 (21.10–25.88s): Carriage Recoil & Hemp Breeching Rope Snap -> Authoritative C5 Naval Resolve ──
    m.cc_ramp(BR, 11, 21.10, 24.40, 106, 116, 10)
    m.cc_ramp(HN, 11, 21.10, 24.40, 108, 120, 10)
    for t0, t1, bn, st_c, hn_p in (
        (21.10, 23.85, 34, (46, 53, 58, 62), 58),  # Bb heavy rolling carriage momentum
        (23.85, 25.82, 36, (48, 55, 60, 67), 60),  # C5 taut hemp-rope arrest & warship cadence resolve!
    ):
        dur = t1 - t0 - 0.04
        m.note(CB, bn, t0, dur, vel=112)
        m.chord(ST, st_c, t0, dur, vel=106)
        m.chord(BR, (bn, bn + 7, bn + 12), t0, dur, vel=108)
        m.note(HN, hn_p, t0, dur, vel=114)
    tc4, s = 21.10, 0
    while tc4 < 25.20:
        root = 34 if tc4 < 23.85 else 36
        m.note(CE, root + (0, 7, 12, 7)[s % 4], tc4, 0.21, vel=102 if s % 4 == 0 else 82)
        if s % 2 == 0:
            m.note(SN, 38, tc4, 0.07, vel=88 if s % 4 == 0 else 66)
        tc4 += 0.25
        s += 1
    for ti, pt, vi in ((t_rec, 34, 116), (t_snp, 36, 124), (t_stl, 36, 104)):
        m.note(TM, pt, ti, 0.90, vel=vi)
        m.note(SN, 36, ti, 0.28, vel=vi)
    for ch in (BR, HN, ST, CB, CE, VA):
        m.cc_ramp(ch, 11, 24.75, C.DURATION_S - 0.10, 112, 12, 12)

    return m.to_bytes()


def _concert_hall_reverb(stereo: np.ndarray, wet: float = 0.27) -> np.ndarray:
    """Stereo concert-hall IR convolution (multi-tap early reflections + warm diffused tail)."""
    rng = np.random.default_rng(177614)
    ir_n = int(1.70 * SR)
    t_ir = np.linspace(0.0, 1.70, ir_n, endpoint=False, dtype=np.float32)
    ir = np.zeros((ir_n, 2), dtype=np.float32)
    for ms, gl, gr in (
        (10.8, 0.44, 0.18), (17.9, 0.16, 0.40), (24.7, 0.34, 0.22), (32.4, 0.20, 0.34),
        (40.8, 0.28, 0.18), (49.5, 0.18, 0.26), (58.9, 0.21, 0.14), (69.2, 0.14, 0.19),
    ):
        ir[int(ms * 1e-3 * SR), 0] += gl * 0.36
        ir[int(ms * 1e-3 * SR), 1] += gr * 0.36
    b_lp, a_lp = butter(2, 3900.0 / (SR * 0.5), btype="low")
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
            mid_p, raw_p, trim_p = Path(td) / "cannon.mid", Path(td) / "cannon.wav", Path(td) / "trim.wav"
            mid_p.write_bytes(_compose_naval_cannon_midi())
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
    win = int(0.26 * SR)
    rms = np.sqrt(np.convolve(np.mean(stereo ** 2, axis=1), np.ones(win, dtype=np.float32) / win, mode="same") + 1e-8)
    thr = 0.055
    stereo *= np.where(rms > thr, (rms / thr) ** (1.0 / 2.3 - 1.0), 1.0).astype(np.float32)[:, None]

    # Subtle 32.70 Hz C1 analog sub-foundation under climax cannon blast & recoil
    sub_env = 0.20 + 0.45 * np.clip((t - 7.5) / 8.5, 0.0, 1.0) + 0.40 * np.clip((t - t_sil1) / 1.8, 0.0, 1.0)
    stereo += (np.sin(2.0 * np.pi * 32.703 * t) * sub_env * 0.020)[:, None]

    # Surgical vocal-pocket dip (-3.5 dB around 1.2–3.2 kHz)
    b_vp, a_vp = butter(2, [1200.0 / (SR * 0.5), 3200.0 / (SR * 0.5)], btype="band")
    dip_k = 1.0 - 10.0 ** (-3.5 / 20.0)
    for ch in range(2):
        stereo[:, ch] -= filtfilt(b_vp, a_vp, stereo[:, ch]).astype(np.float32) * dip_k

    # Exact 300ms TRUE DIGITAL SILENCE (peak == 0.00000 across f=984..1002) with 12ms raised-cosine tapers outside
    s0, s1 = int(round(t_sil0 * SR)), int(round(t_sil1 * SR))
    fade = int(round(0.012 * SR))
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, s0 - max(0, s0 - fade), dtype=np.float32)))
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, min(n_tot, s1 + fade) - s1, dtype=np.float32)))
    mute[: int(0.08 * SR)] *= np.linspace(0.0, 1.0, int(0.08 * SR), dtype=np.float32)
    mute[-int(0.50 * SR) :] *= np.linspace(1.0, 0.0, int(0.50 * SR), dtype=np.float32)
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
        f"[BGM] FluidR3_GM 18th-Century Naval Score (raw_pk={raw_pk:.2f}, "
        f"{(s1 - s0) / SR * 1000:.0f}ms silence, cache={sz_kb:.0f}KB) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
