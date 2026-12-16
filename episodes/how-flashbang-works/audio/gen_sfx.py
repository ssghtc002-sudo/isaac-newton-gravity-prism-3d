"""gen_sfx.py — Studio Real-Foley Engine M84 Flashbang SFX (`studio_sfx_engine`, ZERO synthetic waves, <= 200 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_SRC = EP_ROOT.parents[1] / "src"
for _p in (str(EP_ROOT / "src"), str(REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import flashbang_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _write_wav_int16(path: Path, stereo: np.ndarray) -> float:
    peak = float(np.max(np.abs(stereo))) if len(stereo) else 0.0
    if peak > 0.94:
        stereo = stereo * (0.94 / peak)
        peak = 0.94
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return peak


def build_sfx_stem(out_wav: Path) -> Path:
    """Place 100% genuine recorded CC0 Foley from `assets/sfx_library/` locked +/-1f to `C.EV`."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    ev_s = lambda k: float(C.EV[k]) / float(C.FPS)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 1. Subtle breach-room & internal anatomical ambience (keeps narration crystal clear)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 0.0, 1110.0 / C.FPS, gain=0.014, lo=75.0, hi=420.0, fade_s=0.20, rate=0.62)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 1315.0 / C.FPS, 1430.0 / C.FPS, gain=0.014, lo=80.0, hi=460.0, fade_s=0.14, rate=0.66)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 1651.0 / C.FPS, C.DURATION_S, gain=0.018, lo=75.0, hi=460.0, fade_s=0.22, rate=0.62)
    SFX.place_bed(buf, "underwater_bubbles.wav", 1111.0 / C.FPS, 1314.0 / C.FPS, gain=0.010, lo=60.0, hi=240.0, fade_s=0.18, rate=0.58)
    SFX.place_bed(buf, "underwater_bubbles.wav", 1431.0 / C.FPS, 1650.0 / C.FPS, gain=0.014, lo=65.0, hi=260.0, fade_s=0.18, rate=0.65)

    # 2. Beat 1: Crisp metallic pull-pin yank, spring lever ping, striker click & airy high-band fuse sizzle
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.12, "hp": 1400.0, "pan": -0.22},
            {"name": "gun_click_sear.wav", "offset_ms": 48.0, "gain": 0.62, "rate": 1.24, "hp": 1800.0, "pan": -0.14},
        ),
        ev_s("pin_pull"),
        master_gain=0.78,
        reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.18, "hp": 800.0, "pan": 0.18},
            {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.64, "rate": 1.32, "hp": 2200.0, "pan": 0.24},
            {"name": "metal_impact_clang.wav", "offset_ms": 600.0, "gain": 0.34, "rate": 1.45, "bp": (1800.0, 8200.0), "dur": 0.26, "pan": 0.32},
        ),
        ev_s("lever_snap"),
        master_gain=0.82,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.85, "rate": 1.08, "hp": 1200.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.54, "rate": 1.35, "hp": 2000.0},
        ),
        ev_s("striker_click"),
        master_gain=0.78,
        reverb=0.10,
    )
    fuse_dur = max(1.45, ev_s("fuse_burn_end") - ev_s("fuse_spark"))
    SFX.place_foley(buf, "fire_whoosh_ignite.wav", ev_s("fuse_spark"), gain=0.34, rate=1.42, bp=(2600.0, 9800.0), dur=0.28, fade_in=0.004, fade_out=0.08)
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("fuse_spark"), ev_s("fuse_spark") + fuse_dur, gain=0.24, lo=2800.0, hi=10500.0, fade_s=0.06, xfade_s=0.18, rate=1.18)

    # 3. Beat 2: Magnesium ignition, steel containment ring & cutaway seal (tightened around s3/s4 speech)
    mg_dur = max(1.5, ev_s("cutaway_sealed") - ev_s("magnesium_ignite"))
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.98, "bp": (140.0, 4800.0), "dur": 0.65},
            {"name": "cinema_sub_drop.wav", "offset_ms": 18.0, "gain": 0.42, "rate": 1.15, "lp": 180.0, "dur": 0.55},
        ),
        ev_s("magnesium_ignite"),
        master_gain=0.68,
        reverb=0.14,
    )
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("magnesium_ignite") + 0.08, ev_s("magnesium_ignite") + mg_dur, gain=0.18, lo=2600.0, hi=9600.0, fade_s=0.10, xfade_s=0.22, rate=1.08)
    SFX.place_foley(buf, "metal_impact_clang.wav", ev_s("steel_ring_stress"), gain=0.30, rate=0.90, bp=(320.0, 2200.0), dur=0.45, reverb=0.14)
    SFX.place_foley(buf, "metal_latch_snap.wav", ev_s("cutaway_sealed"), gain=0.72, rate=0.92, bp=(360.0, 6800.0), pan=-0.08, reverb=0.14)

    # 4. Beat 3A: Punchy flashbang crack landing cleanly in 12.93..13.38s pause, tapering fast for s5 narration
    SFX.place_layered(
        buf,
        (
            {"name": "flashbang_bang.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.04, "hp": 65.0, "dur": 0.62, "fade_out": 0.24},
            {"name": "explosion_concussion.wav", "offset_ms": 2.0, "gain": 0.72, "rate": 1.10, "lp": 320.0, "dur": 0.68, "fade_out": 0.28},
            {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.66, "rate": 0.96, "lp": 150.0, "dur": 0.65, "fade_out": 0.25},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 48.0, "gain": 0.34, "rate": 1.20, "bp": (3200.0, 9600.0), "dur": 0.95, "fade_out": 0.30},
        ),
        ev_s("flashbang_detonate") - 0.08,
        master_gain=0.92,
        reverb=0.18,
    )
    SFX.place_foley(buf, "smoke_hiss_vent.wav", ev_s("vent_jets_peak") - 0.18, gain=0.26, rate=1.26, bp=(3000.0, 9200.0), dur=0.75, fade_in=0.05, fade_out=0.26)

    # 5. Beat 3B: Retina dive whoosh in 17.07..17.24s pause + delicate upper-band photoreceptor overload shimmer
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.12, "bp": (360.0, 5400.0), "dur": 0.42},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 45.0, "gain": 0.34, "rate": 1.38, "bp": (2800.0, 9200.0), "dur": 0.48},
        ),
        ev_s("retina_dive") - 0.08,
        master_gain=0.68,
        reverb=0.12,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.36, "rate": 1.48, "bp": (2800.0, 9600.0), "dur": 0.72, "fade_out": 0.26},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 70.0, "gain": 0.07, "rate": 1.16, "bp": (3800.0, 6800.0), "dur": 0.95, "fade_in": 0.18, "fade_out": 0.36},
        ),
        ev_s("retina_overload"),
        master_gain=0.58,
        reverb=0.14,
    )

    # 6. Beat 4A: Sub-focused 175-dB ear slam in speech gaps + gentle tinnitus bloom in 26.52..26.70s pause
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.12, "lp": 260.0, "dur": 0.52, "fade_out": 0.22},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 0.94, "bp": (200.0, 1800.0), "dur": 0.38},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 60.0, "gain": 0.10, "rate": 1.02, "bp": (3800.0, 6600.0), "dur": 0.85, "fade_in": 0.08, "fade_out": 0.35},
        ),
        21.84,
        master_gain=0.72,
        pan=-0.16,
        reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.88, "lp": 240.0, "dur": 0.56, "fade_out": 0.24},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.84, "lp": 160.0, "dur": 0.58, "fade_out": 0.22},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 960.0, "gain": 0.18, "rate": 1.04, "bp": (3600.0, 6400.0), "dur": 0.68, "fade_in": 0.06, "fade_out": 0.28},
        ),
        ev_s("ear_shockwave_hit"),
        master_gain=0.76,
        reverb=0.16,
    )

    # 7. Beat 4B: Crisp inner-ear fluid slosh + clean finale body thud & bounce in post-speech tail
    SFX.place_layered(
        buf,
        (
            {"name": "underwater_bubbles.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.08, "bp": (180.0, 2200.0), "dur": 0.95, "fade_out": 0.25, "pan": -0.28},
            {"name": "water_plunge_submerge.wav", "offset_ms": 95.0, "gain": 0.56, "rate": 1.14, "bp": (160.0, 1800.0), "dur": 0.82, "fade_out": 0.24, "pan": 0.28},
        ),
        ev_s("canal_fluid_slosh"),
        master_gain=0.64,
        reverb=0.12,
    )
    SFX.place_foley(buf, "cinema_whoosh_fast.wav", ev_s("dummy_stumble"), gain=0.34, rate=0.78, bp=(160.0, 1200.0), dur=0.42, pan=-0.12)
    SFX.place_layered(
        buf,
        (
            {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.94, "lp": 2200.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.62, "rate": 1.02, "lp": 140.0, "dur": 0.45},
            {"name": "body_impact_thud.wav", "offset_ms": 215.0, "gain": 0.46, "rate": 1.12, "lp": 1800.0, "dur": 0.35},
        ),
        ev_s("dummy_mat_thud"),
        master_gain=1.08,
        reverb=0.18,
    )

    # Gentle bus soft-clip + export 48kHz 16-bit stereo WAV
    buf = (np.tanh(buf * 1.10) / np.tanh(1.10)).astype(np.float32)
    peak = _write_wav_int16(out_wav, buf)
    print(f"[gen_sfx] Real-Foley stem written: {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
