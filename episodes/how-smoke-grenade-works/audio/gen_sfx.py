"""gen_sfx.py — Studio Real-Foley Engine M18 Smoke Grenade SFX (`studio_sfx_engine`, ZERO synth waves, <= 220 lines)."""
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

import smoke_contract as C  # noqa: E402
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
    """Place 100% genuine recorded CC0 Foley from `assets/sfx_library/` locked +/-0f to `C.EV`."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    ev_s = lambda k: float(C.EV[k]) / float(C.FPS)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # 1. Sunlit proving-yard outdoor breeze (Beats 1 & 4) vs muffled internal canister air (Beats 2–3)
    t_cut0, t_cut1 = ev_s("cutaway_open"), ev_s("cutaway_close")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_cut0, gain=0.024, lo=85.0, hi=780.0, fade_s=0.18, rate=0.72)
    SFX.place_bed(buf, "gas_hiss_pressurized.wav", t_cut0, t_cut1, gain=0.012, lo=70.0, hi=360.0, fade_s=0.16, rate=0.58)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_cut1, C.DURATION_S, gain=0.032, lo=90.0, hi=960.0, fade_s=0.20, rate=0.76)

    # 2. Beat 1A–1B: Cotter pin yank -> safety spoon spring ping + concrete bounces -> canister settle clunk (ZERO blast!)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.15, "hp": 340.0, "pan": -0.20},
            {"name": "metal_scrape_slide.wav", "offset_ms": 14.0, "gain": 0.72, "rate": 1.28, "bp": (1400.0, 8200.0), "dur": 0.34, "pan": -0.18},
            {"name": "gun_click_sear.wav", "offset_ms": 58.0, "gain": 0.68, "rate": 1.24, "hp": 1100.0, "pan": -0.12},
        ),
        ev_s("pin_pull"),
        master_gain=0.98,
        reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.20, "hp": 280.0, "pan": 0.16},
            {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.80, "rate": 1.36, "hp": 1400.0, "pan": 0.22},
            {"name": "metal_impact_clang.wav", "offset_ms": 240.0, "gain": 0.56, "rate": 1.48, "bp": (850.0, 7800.0), "dur": 0.38, "pan": 0.26},
            {"name": "metal_impact_clang.wav", "offset_ms": 410.0, "gain": 0.34, "rate": 1.56, "bp": (1100.0, 8200.0), "dur": 0.24, "pan": 0.32},
        ),
        ev_s("spoon_ping"),
        master_gain=1.06,
        reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.06, "lp": 2600.0, "dur": 0.42, "sub_hz": 62.0, "sub_gain": 0.24},
            {"name": "metal_impact_clang.wav", "offset_ms": 22.0, "gain": 0.42, "rate": 0.96, "bp": (260.0, 2200.0), "dur": 0.32},
        ),
        ev_s("canister_clunk"),
        master_gain=0.92,
        pan=0.04,
        reverb=0.16,
    )

    # 3. Beat 1C: 6-coil steel torsion spring uncoils & striker snaps 180 deg onto brass primer -> slow delay fuse sizzle
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.34, "hp": 420.0},
            {"name": "gun_click_sear.wav", "offset_ms": 8.0, "gain": 1.14, "rate": 1.12, "hp": 480.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.88, "rate": 1.30, "hp": 1100.0, "sub_hz": 58.0, "sub_gain": 0.26},
        ),
        ev_s("striker_snap"),
        master_gain=1.08,
        reverb=0.14,
    )
    fuse_end = ev_s("chem_burn_start") + 0.35
    SFX.place_foley(buf, "fire_whoosh_ignite.wav", ev_s("fuse_sizzle"), gain=0.52, rate=1.44, bp=(1500.0, 9800.0), dur=0.38, fade_in=0.004, fade_out=0.08)
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("fuse_sizzle"), fuse_end, gain=0.46, lo=1600.0, hi=10600.0, fade_s=0.06, xfade_s=0.18, rate=1.22)

    # 4. Beat 2: CNC cutaway open -> cool 485C KClO3/sugar burn -> hot organic dye sublimation & foil pressure bulge
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.12, "bp": (480.0, 4600.0), "dur": 0.48},
            {"name": "pneumatic_release.wav", "offset_ms": 22.0, "gain": 0.42, "rate": 1.18, "bp": (720.0, 5400.0), "dur": 0.36},
            {"name": "metal_latch_snap.wav", "offset_ms": 185.0, "gain": 0.54, "rate": 0.96, "hp": 360.0},
        ),
        ev_s("cutaway_open"),
        master_gain=0.86,
        pan=-0.06,
        reverb=0.12,
    )
    SFX.place_foley(buf, "fire_whoosh_ignite.wav", ev_s("chem_burn_start"), gain=0.58, rate=0.92, bp=(260.0, 4400.0), dur=0.88, fade_in=0.04, fade_out=0.22)
    SFX.place_bed(buf, "fire_crackle_loop.wav", ev_s("chem_burn_start"), ev_s("bgm_silence_start") - 0.04, gain=0.44, lo=520.0, hi=6800.0, fade_s=0.14, xfade_s=0.22, rate=0.96)
    SFX.place_bed(buf, "gas_hiss_pressurized.wav", ev_s("dye_sublimate"), ev_s("vent_eruption"), gain=0.46, lo=680.0, hi=7400.0, fade_s=0.18, xfade_s=0.24, rate=1.08)
    # Strained metallic foil bulge hiss leading right into the 300ms silence drop
    SFX.place_foley(buf, "pneumatic_release.wav", ev_s("bgm_silence_start") - 0.06, gain=0.34, rate=1.32, bp=(1600.0, 8800.0), dur=0.32, fade_in=0.04, fade_out=0.04)

    # 5. Beat 3A: HERO CLIMAX — 4 foil burst-tape seals pop/tear open + pressurized 4-port emerald vapor jets erupt!
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.08, "hp": 140.0, "sub_hz": 52.0, "sub_gain": 0.44},
            {"name": "metal_tear_rupture.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 1.38, "bp": (1400.0, 9800.0), "dur": 0.36},
            {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.86, "rate": 0.96, "lp": 190.0, "dur": 0.88},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 14.0, "gain": 1.12, "rate": 1.08, "bp": (260.0, 8600.0), "dur": 3.85},
        ),
        ev_s("vent_eruption"),
        master_gain=1.22,
        reverb=0.22,
    )
    SFX.place_bed(buf, "gas_hiss_pressurized.wav", ev_s("vent_eruption") + 0.04, ev_s("cutaway_close"), gain=0.58, lo=1100.0, hi=9200.0, fade_s=0.10, xfade_s=0.22, rate=1.18)

    # 6. Beat 3B: Hot vapor hits 20C cool yard air -> dense billowing emerald aerosol condensation cloud + cutaway seal
    SFX.place_layered(
        buf,
        (
            {"name": "smoke_hiss_vent.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.16, "bp": (860.0, 9200.0), "dur": 2.10, "pan": 0.14},
            {"name": "wind_rush_freefall.wav", "offset_ms": 40.0, "gain": 0.56, "rate": 1.10, "bp": (420.0, 4800.0), "dur": 1.85, "pan": -0.14},
        ),
        ev_s("cool_air_condense"),
        master_gain=0.92,
        reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.24, "bp": (1200.0, 9600.0), "dur": 1.15, "pan": -0.16},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 30.0, "gain": 0.74, "rate": 0.96, "bp": (520.0, 7400.0), "dur": 1.75, "pan": 0.16},
        ),
        ev_s("dust_condense_burst"),
        master_gain=0.88,
        reverb=0.20,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "lp": 3200.0, "dur": 0.38},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 0.94, "hp": 320.0},
        ),
        ev_s("cutaway_close"),
        master_gain=0.90,
        reverb=0.14,
    )

    # 7. Beat 4 Payoff: Wide crane pull-back as dense billowing emerald colored-dust wall sweeps across proving yard
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.88, "lp": 180.0, "dur": 1.45},
            {"name": "wind_rush_freefall.wav", "offset_ms": 20.0, "gain": 0.86, "rate": 0.86, "bp": (140.0, 3800.0), "dur": 3.90},
        ),
        ev_s("smoke_wall_surge"),
        master_gain=1.06,
        reverb=0.24,
    )
    SFX.place_bed(buf, "smoke_hiss_vent.wav", ev_s("smoke_wall_surge"), C.DURATION_S, gain=0.62, lo=280.0, hi=5400.0, fade_s=0.22, xfade_s=0.28, rate=0.88)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.82, "lp": 160.0, "dur": 1.35},
            {"name": "wind_rush_freefall.wav", "offset_ms": 15.0, "gain": 0.78, "rate": 0.80, "bp": (120.0, 2800.0), "dur": 2.40},
        ),
        ev_s("wall_full_billow"),
        master_gain=0.96,
        reverb=0.26,
    )

    buf = (np.tanh(buf * 1.10) / np.tanh(1.10)).astype(np.float32)
    peak = _write_wav_int16(out_wav, buf)
    print(f"[gen_sfx] Real-Foley stem written: {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
