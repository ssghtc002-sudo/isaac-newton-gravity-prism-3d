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

    # 1. Dark concrete breach-room air ambience (softening during internal eye/ear macro chambers)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 0.0, 1110.0 / C.FPS, gain=0.022, lo=75.0, hi=520.0, fade_s=0.20, rate=0.62)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 1315.0 / C.FPS, 1430.0 / C.FPS, gain=0.020, lo=80.0, hi=560.0, fade_s=0.14, rate=0.66)
    SFX.place_bed(buf, "smoke_hiss_vent.wav", 1651.0 / C.FPS, C.DURATION_S, gain=0.024, lo=75.0, hi=540.0, fade_s=0.22, rate=0.62)
    SFX.place_bed(buf, "underwater_bubbles.wav", 1111.0 / C.FPS, 1314.0 / C.FPS, gain=0.014, lo=60.0, hi=260.0, fade_s=0.18, rate=0.58)
    SFX.place_bed(buf, "underwater_bubbles.wav", 1431.0 / C.FPS, 1650.0 / C.FPS, gain=0.018, lo=65.0, hi=300.0, fade_s=0.18, rate=0.65)

    # 2. Beat 1: M84 steel pull-pin yank, spring-loaded spoon lever ping, striker click & 1.5s pyrotechnic fuse sizzle
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "hp": 320.0, "pan": -0.22},
            {"name": "gun_click_sear.wav", "offset_ms": 48.0, "gain": 0.72, "rate": 1.24, "hp": 1100.0, "pan": -0.14},
        ),
        ev_s("pin_pull"),
        master_gain=0.95,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.18, "hp": 260.0, "pan": 0.18},
            {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.76, "rate": 1.32, "hp": 1400.0, "pan": 0.24},
            {"name": "metal_impact_clang.wav", "offset_ms": 340.0, "gain": 0.36, "rate": 1.45, "bp": (900.0, 7800.0), "dur": 0.42, "pan": 0.32},
        ),
        ev_s("lever_snap"),
        master_gain=1.02,
        reverb=0.20,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.08, "hp": 500.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.65, "rate": 1.35, "hp": 1500.0},
        ),
        ev_s("striker_click"),
        master_gain=0.96,
        reverb=0.12,
    )
    fuse_dur = max(1.45, ev_s("fuse_burn_end") - ev_s("fuse_spark"))
    SFX.place_foley(buf, "fire_whoosh_ignite.wav", ev_s("fuse_spark"), gain=0.46, rate=1.42, bp=(1600.0, 9600.0), dur=0.35, fade_in=0.004, fade_out=0.08)
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("fuse_spark"), ev_s("fuse_spark") + fuse_dur, gain=0.52, lo=1400.0, hi=10500.0, fade_s=0.06, xfade_s=0.18, rate=1.18)

    # 3. Beat 2: Violent internal magnesium core ignition, intact steel containment & machined cutaway lock-seal
    mg_dur = max(1.5, ev_s("cutaway_sealed") - ev_s("magnesium_ignite"))
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.96, "bp": (180.0, 6200.0), "dur": 1.15},
            {"name": "cinema_sub_drop.wav", "offset_ms": 18.0, "gain": 0.48, "rate": 1.15, "lp": 220.0, "dur": 0.85},
        ),
        ev_s("magnesium_ignite"),
        master_gain=0.88,
        reverb=0.18,
    )
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("magnesium_ignite") + 0.08, ev_s("magnesium_ignite") + mg_dur, gain=0.42, lo=650.0, hi=8400.0, fade_s=0.10, xfade_s=0.22, rate=1.05)
    SFX.place_foley(buf, "metal_impact_clang.wav", ev_s("steel_ring_stress"), gain=0.40, rate=0.88, bp=(320.0, 3400.0), dur=0.75, reverb=0.18)
    SFX.place_foley(buf, "metal_latch_snap.wav", ev_s("cutaway_sealed"), gain=0.74, rate=0.92, bp=(260.0, 6400.0), pan=-0.08, reverb=0.14)

    # 4. Beat 3A: Deafening 175-dB M84 flashbang crack + concussive chest wave + hot side-vent gas jets
    SFX.place_layered(
        buf,
        (
            {"name": "flashbang_bang.wav", "offset_ms": 0.0, "gain": 1.28, "rate": 1.02, "hp": 55.0},
            {"name": "explosion_concussion.wav", "offset_ms": 2.0, "gain": 0.96, "rate": 1.08, "lp": 3800.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.78, "rate": 0.95, "lp": 160.0, "dur": 1.15},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 38.0, "gain": 0.68, "rate": 1.16, "bp": (950.0, 7200.0), "dur": 1.65},
        ),
        ev_s("flashbang_detonate"),
        master_gain=1.24,
        reverb=0.26,
    )
    SFX.place_foley(buf, "smoke_hiss_vent.wav", ev_s("vent_jets_peak") - 0.25, gain=0.52, rate=1.24, bp=(1100.0, 6800.0), dur=1.20, fade_in=0.05, fade_out=0.28)

    # 5. Beat 3B: Direct Character Eye ECU Flash Whoosh -> 7M-candela Retina Overload & Whiteout Swell
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.06, "bp": (300.0, 6200.0)},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 60.0, "gain": 0.56, "rate": 1.32, "bp": (1200.0, 8800.0), "dur": 1.10},
        ),
        ev_s("retina_dive"),
        master_gain=0.84,
        reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.48, "bp": (1600.0, 9600.0), "dur": 1.55},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 80.0, "gain": 0.14, "rate": 1.15, "bp": (2400.0, 6200.0), "dur": 1.65, "fade_in": 0.25, "fade_out": 0.45},
        ),
        ev_s("retina_overload"),
        master_gain=0.76,
        reverb=0.20,
    )

    # 6. Beat 4A-1 (f=1315): 175-dB Shockwave slamming character's ACTUAL EAR + Beat 4A-2 (f=1528): Eardrum slam + tinnitus
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.12, "lp": 950.0, "dur": 1.10},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.92, "bp": (220.0, 3200.0)},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 90.0, "gain": 0.24, "rate": 1.00, "bp": (2600.0, 5600.0), "dur": 1.60, "fade_in": 0.10, "fade_out": 0.45},
        ),
        1320.0 / float(C.FPS),
        master_gain=0.98,
        pan=-0.16,
        reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.88, "lp": 720.0, "dur": 1.25},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.84, "lp": 180.0, "dur": 0.95},
            {"name": "ear_ring_tinnitus.wav", "offset_ms": 65.0, "gain": 0.28, "rate": 1.04, "bp": (2800.0, 5800.0), "dur": 1.85, "fade_in": 0.08, "fade_out": 0.55},
        ),
        ev_s("ear_shockwave_hit"),
        master_gain=1.14,
        reverb=0.22,
    )

    # 7. Beat 4B: Semicircular canal endolymph liquid slosh + comedic tactical crash-mat body drop & bounce
    SFX.place_layered(
        buf,
        (
            {"name": "underwater_bubbles.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.08, "bp": (220.0, 3200.0), "dur": 1.55, "pan": -0.28},
            {"name": "water_plunge_submerge.wav", "offset_ms": 110.0, "gain": 0.84, "rate": 1.14, "bp": (180.0, 2600.0), "dur": 1.25, "pan": 0.28},
        ),
        ev_s("canal_fluid_slosh"),
        master_gain=0.98,
        reverb=0.16,
    )
    SFX.place_foley(buf, "cinema_whoosh_fast.wav", ev_s("dummy_stumble"), gain=0.46, rate=0.76, bp=(160.0, 1400.0), dur=0.55, pan=-0.12)
    SFX.place_layered(
        buf,
        (
            {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.94, "lp": 2400.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 4.0, "gain": 0.68, "rate": 1.02, "lp": 140.0, "dur": 0.45},
            {"name": "body_impact_thud.wav", "offset_ms": 215.0, "gain": 0.44, "rate": 1.12, "lp": 1800.0, "dur": 0.35},
        ),
        ev_s("dummy_mat_thud"),
        master_gain=1.16,
        reverb=0.20,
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
